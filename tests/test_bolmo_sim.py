"""Unit and integration tests for bolmo_sim (vocab, trie, patch_sim, cli) with zero neural inference."""

from __future__ import annotations

import json
from pathlib import Path

from tokenizers import Tokenizer
from tokenizers.models import BPE
from tokenizers.pre_tokenizers import ByteLevel as ByteLevelPreTokenizer
from tokenizers.decoders import ByteLevel as ByteLevelDecoder

from bolmo_sim import DATASET_LANGS, LOCKED_MODELS
from bolmo_sim.cli import aggregate_shards, audit_dev_mini_efficiency, run_shard
from bolmo_sim.patch_sim import coarsen_patches, dabax_morpheme_spans, encode_with_byte_spans, load_locked_tokenizers
from bolmo_sim.trie import BYTE_TO_UNICODE, ReversedByteTrie, discover_cached_tokenizer_json
from bolmo_sim.vocab import (
    VOCAB_SIZE,
    bolmo_expanded_budget,
    bolmo_ngram_hash_budget,
    bolmo_pure_byte_budget,
    compute_edition5_budgets,
    decode_id,
    decode_text,
    encode_bytes,
    encode_special,
    encode_text,
    subword_embedding_budget,
)


def _write_synthetic_bytelevel_tokenizer(path: Path) -> Path:
    """Create a tiny valid ByteLevel BPE tokenizer.json for deterministic offline testing."""
    vocab = {"<pad>": 0, "<bos>": 1, "<eos>": 2}
    idx = 3
    for b in range(256):
        vocab[BYTE_TO_UNICODE[b]] = idx
        idx += 1
    # Multi-byte merges: "ba", "ma", "kɛ"
    for word in ("ba", "ma", "kɛ", "ɲɔ"):
        bs = word.encode("utf-8")
        tok_s = "".join(BYTE_TO_UNICODE[b] for b in bs)
        if tok_s not in vocab:
            vocab[tok_s] = idx
            idx += 1

    tok = Tokenizer(BPE(vocab=vocab, merges=[("b", "a"), ("m", "a")]))
    tok.pre_tokenizer = ByteLevelPreTokenizer(add_prefix_space=False)
    tok.decoder = ByteLevelDecoder()
    tok.add_special_tokens(["<pad>", "<bos>", "<eos>"])
    tok.save(str(path))
    return path


def test_bolmo_520_vocab_codec_roundtrip():
    assert VOCAB_SIZE == 520
    # Special tokens: 0..3 non-end, 260..263 boundary-end
    for i, sp in enumerate(("<pad>", "<bos>", "<eos>", "<bpe_token_end>")):
        assert encode_special(i, is_end=False) == i
        assert encode_special(i, is_end=True) == 260 + i
        d0 = decode_id(i)
        d1 = decode_id(260 + i)
        assert not d0.is_end and d0.special_token == sp and d0.byte_val is None
        assert d1.is_end and d1.special_token == sp and d1.byte_val is None

    # UTF-8 bytes: 4..259 non-end, 264..519 boundary-end
    text = "dăɣ-kɛ ɓɛ"
    raw = text.encode("utf-8")
    ends = {2, 4, len(raw) - 1}
    ids = encode_text(text, end_offsets=ends)
    assert len(ids) == len(raw)
    assert ids[0] == raw[0] + 4
    assert ids[2] == raw[2] + 264
    assert all(0 <= x < 520 for x in ids)

    decoded_str, decoded_ends = decode_text(ids)
    assert decoded_str == text
    assert decoded_ends == sorted(ends)


def test_closed_form_embedding_budgets():
    pure = bolmo_pure_byte_budget(d_model=2048)
    assert pure.total_embed_params == 1040 * 2048  # 2,129,920
    assert pure.bf16_bytes == pure.total_embed_params * 2

    exp = bolmo_expanded_budget(d_model=2048, subword_vocab_size=100_278)
    assert exp.total_embed_params == (1040 + 100_278) * 2048  # 207,499,264
    parent = subword_embedding_budget(
        budget_id="dolma2",
        label="Dolma2",
        model_ref="dolma2",
        vocab_size=100_278,
        d_model=2048,
        tied=False,
    )
    assert parent.total_embed_params - exp.total_embed_params == (100_278 - 1040) * 2048  # 203,239,424
    assert exp.lm_head_reduction_pct_vs_dolma2 == 99.48

    h = bolmo_ngram_hash_budget(d_model=2048, b_hash=32_768, d_hash=512, k_orders=6)
    assert h.total_embed_params == (520 + 6 * 32_768) * 512 + 520 * 2048

    budgets = compute_edition5_budgets()
    assert len(budgets) >= 8
    assert len(LOCKED_MODELS) == 5


def test_reversed_byte_trie_on_synthetic_tokenizer(tmp_path: Path):
    tok_path = _write_synthetic_bytelevel_tokenizer(tmp_path / "tokenizer.json")
    trie = ReversedByteTrie.from_tokenizer_json(tok_path)
    assert trie.vocab_size >= 259
    res, matched = trie.analyze_texts(["bama kɛ"])
    assert res.total_bytes == len("bama kɛ".encode("utf-8"))
    assert res.mean_longest_match_bytes > 1.0
    assert 0.0 < res.active_vocab_utilization_pct < 100.0
    assert len(matched) == res.matched_unique_ids


def test_coarsen_patches_heals_utf8_and_hits_compression():
    text = "dăɣ-ăddunya suɓaaɓe ɲɔgɔn"
    raw = text.encode("utf-8")
    # Worst-case Stage-1 cuts at every single byte (including mid-UTF8 cuts)
    every_byte_ends = list(range(len(raw)))
    for c_target in (4.4, 6.6):
        patches = coarsen_patches(raw, every_byte_ends, c_target)
        assert patches[0][0] == 0 and patches[-1][1] == len(raw)
        for s, e in patches:
            # Every patch must decode cleanly as valid UTF-8
            raw[s:e].decode("utf-8", errors="strict")
        actual_bpp = len(raw) / len(patches)
        assert actual_bpp >= 3.8


def test_dev_mini_audit_flags_contaminated_rows():
    audit = audit_dev_mini_efficiency()
    assert audit["total_rows"] == 260
    flagged = audit["flagged_ids_by_lang"]
    assert "bam-eff-0004" in flagged.get("bam", [])
    assert "bam-eff-0011" in flagged.get("bam", [])
    assert "bam-eff-0016" in flagged.get("bam", [])
    assert len(flagged.get("mey", [])) >= 12
    assert len(flagged.get("snk", [])) >= 10


def test_cached_tokenizers_and_mini_shard_aggregate(tmp_path: Path):
    dolma_path = discover_cached_tokenizer_json("allenai/dolma2-tokenizer")
    if dolma_path is None:
        return  # Skip full cache integration if running without local HF cache

    toks = load_locked_tokenizers(build_tries=True, trie_keys={"dolma2"})
    shard1 = tmp_path / "shards" / "s1.json"
    shard2 = tmp_path / "shards" / "s2.json"
    out_json = tmp_path / "edition5.json"

    run_shard(langs=["bam", "taq"], out_path=shard1, max_rows=3, tokenizers_map=toks)
    run_shard(langs=["bbo", "hsy"], out_path=shard2, max_rows=3, tokenizers_map=toks)
    payload = aggregate_shards(shards_dir=tmp_path / "shards", out_path=out_json, tokenizers_map=toks)

    assert out_json.is_file()
    assert set(payload.keys()) >= {
        "edition",
        "generated_at",
        "models",
        "corpus_totals",
        "analytical_budgets",
        "trie_utilization",
        "languages",
        "verdict_matrix",
        "alignments",
    }
    assert len(payload["models"]) == 5
    assert set(payload["languages"].keys()) == {"bam", "taq", "bbo", "hsy"}
    assert len(DATASET_LANGS) == 14


def test_published_edition5_json_has_all_14_alignments():
    ed5_path = Path(__file__).resolve().parent.parent / "site" / "data" / "edition5.json"
    if not ed5_path.is_file():
        return
    data = json.loads(ed5_path.read_text(encoding="utf-8"))
    langs_present = set((data.get("languages") or {}).keys())
    align_langs = {a.get("lang") for a in (data.get("alignments") or []) if a.get("lang")}
    assert langs_present == set(DATASET_LANGS)
    assert align_langs == set(DATASET_LANGS)
