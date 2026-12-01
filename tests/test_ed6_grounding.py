"""Tests for Vol. I · Edition No. 6 Grounding Lab (`crossref`, `bleu`, `export_hf_seed`)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List

import pytest

from grounding_lab.bleu import (
    chrf_pp_score,
    chrf_score,
    corpus_bleu,
    diacritic_f1,
    evaluate_sentence,
    evaluate_translations,
    sentence_bleu_4,
    ter_score,
    tokenize,
)
from grounding_lab.crossref import (
    BIBLE_PAIRS_TO_SEBENI,
    CANONICAL_CROSSREF,
    ED6_LANGS,
    EXCLUDED_NON_SEBENI,
    SEBENI_TO_BIBLE_PAIRS,
    assert_allowed_lang,
    collect_sebeni_orthography_stats,
    is_excluded_non_sebeni,
    is_supported_ed6_lang,
    list_crossref_entries,
    resolve_crossref,
)
from grounding_lab.export_hf_seed import (
    DEFAULT_NUM_TEST,
    DEFAULT_NUM_TRAIN_REFS,
    DEFAULT_SEED,
    STEP_ORDER,
    assert_zero_test_leakage,
    build_hf_dataset_card,
    build_initial_state,
    discover_parquet_shards,
    load_hf_token,
    normalize_bible_row,
    select_disjoint_splits,
    stage_seed_bundle,
)


def test_crossref_nine_canonical_languages_and_exclusions() -> None:
    assert ED6_LANGS == ("bam", "bmq", "dts", "ffm", "kao", "mwk", "myk", "spp", "taq")
    assert len(CANONICAL_CROSSREF) == 9
    assert EXCLUDED_NON_SEBENI == frozenset({"bbo", "box", "mos"})

    expected_groups = {
        "bam": "bam",
        "bmq": "bmq",
        "dts": "dtm",
        "ffm": "ful",
        "kao": "kao",
        "mwk": "mku",
        "myk": "myk",
        "spp": "spp",
        "taq": "taq",
    }
    assert BIBLE_PAIRS_TO_SEBENI == expected_groups

    # Bidirectional Sebeni -> bible-pairs resolution
    assert resolve_crossref("dtm").bible_pairs_config == "dts"
    assert resolve_crossref("ful").bible_pairs_config == "ffm"
    assert resolve_crossref("mku").bible_pairs_config == "mwk"
    assert resolve_crossref("seq").bible_pairs_config == "spp"
    assert SEBENI_TO_BIBLE_PAIRS["seq"] == "spp"

    entries = list_crossref_entries()
    assert [e.bible_pairs_config for e in entries] == list(ED6_LANGS)

    # Strict exclusion of non-Sebeni codes
    for bad in ("bbo", "box", "mos", " BBO ", "MOS", "unknown"):
        assert not is_supported_ed6_lang(bad)
        with pytest.raises(ValueError):
            assert_allowed_lang(bad)
        with pytest.raises(ValueError):
            resolve_crossref(bad)

    for excluded in ("bbo", "box", "mos"):
        assert is_excluded_non_sebeni(excluded)
        assert is_excluded_non_sebeni(excluded.upper())


def test_collect_sebeni_orthography_stats_readonly(tmp_path: Path) -> None:
    # Missing root degrades gracefully
    missing = collect_sebeni_orthography_stats("bam", sebeni_root=tmp_path / "nope")
    assert missing["available"] is False
    assert missing["lang"] == "bam"
    assert missing["sebeni_code"] == "bam"

    # Synthetic read-only Sebeni root
    beni_dir = tmp_path / "sebeni" / "beni"
    raw_dir = beni_dir / "data" / "raw"
    res_dir = beni_dir / "utils" / "res"
    raw_dir.mkdir(parents=True)
    res_dir.mkdir(parents=True)
    (res_dir / "language_metadata.json").write_text(
        json.dumps({"languages": [{"group_code": "dtm", "writing systems": ["Latin"]}]}),
        encoding="utf-8",
    )
    (raw_dir / "dtm.txt").write_text("Wogɔ dooriyejɛ bɛ̀ɛ̀\n", encoding="utf-8")
    (raw_dir / "dataset_300_samples.jsonl").write_text(
        json.dumps({"lang": "dtm", "text": "Unrunmɔ ɲɔ dɔnwaan"}) + "\n",
        encoding="utf-8",
    )

    stats = collect_sebeni_orthography_stats("dts", sebeni_root=tmp_path / "sebeni")
    assert stats["available"] is True
    assert stats["lang"] == "dts"
    assert stats["sebeni_code"] == "dtm"
    assert stats["lines_scanned"] == 2
    assert "ɔ" in stats["non_ascii_chars"]
    assert "ɛ" in stats["non_ascii_chars"]
    assert "ɲ" in stats["non_ascii_chars"]
    assert stats["diacritic_char_ratio"] > 0.0


def test_tokenize_preserves_african_latin_and_combining_marks() -> None:
    toks = tokenize("Mii we sɛmɛ, dʼa yìri wɛ!")
    assert toks == ["Mii", "we", "sɛmɛ", ",", "dʼa", "yìri", "wɛ", "!"]
    assert tokenize("   ") == []


def test_corpus_bleu_and_smoothed_sentence_bleu() -> None:
    refs = ["A bɛ taa sugu la", "Anw ka kan ka baara kɛ"]
    exact = corpus_bleu(refs, refs)
    assert exact["bleu_1"] == 100.0
    assert exact["bleu_2"] == 100.0
    assert exact["bleu_3"] == 100.0
    assert exact["bleu_4"] == 100.0
    assert exact["length_ratio"] == 1.0
    assert exact["brevity_penalty"] == 1.0

    empty = corpus_bleu(["", ""], refs)
    assert empty["bleu_1"] == 0.0
    assert empty["bleu_4"] == 0.0

    # Partial match + brevity penalty check
    part = corpus_bleu(["A bɛ taa"], ["A bɛ taa sugu la"])
    assert part["bleu_1"] < 100.0
    assert part["bleu_3"] < 100.0
    assert part["bleu_4"] == 0.0  # hyp has only 3 tokens, 4-gram precision is 0
    assert part["brevity_penalty"] < 1.0

    # Chen-Cherry Method 2 smoothed sentence BLEU-4 handles short sentences
    assert sentence_bleu_4("kɛ bɛ", "kɛ bɛ") == 100.0
    assert sentence_bleu_4("foo bar", "baz qux") == 0.0
    # "a x" vs "a b": p1=1/2, p2=(0+1)/(1+1)=0.5, p3=1/1, p4=1/1 => 100 * (0.25)**0.25 = 70.7107
    assert sentence_bleu_4("a x", "a b") == pytest.approx(70.7107, abs=1e-3)


def test_chrf_chrfpp_ter_and_diacritic_f1() -> None:
    hyp = "Mii we sɛmɛ we dʼa yìri wɛ"
    ref = "Mii we sɛmɛ we dʼa yìri wɛ"
    assert chrf_score(hyp, ref) == 100.0
    assert chrf_pp_score(hyp, ref) == 100.0
    assert ter_score(hyp, ref) == 0.0

    # Block swap: TER greedy shift should beat pure Levenshtein WER (1 shift + 0 edits / 6 = 16.6667)
    swapped_ter = ter_score("d e f a b c", "a b c d e f")
    assert swapped_ter == pytest.approx(16.6667, abs=1e-3)

    # Single word substitution: 1/4 = 25.0
    assert ter_score("a x c d", "a b c d") == pytest.approx(25.0, abs=1e-3)

    # Disjoint sentences
    assert chrf_score("zzz", "aaa bbb") == 0.0
    assert chrf_pp_score("zzz", "aaa bbb") == 0.0

    # NFC vs NFD diacritic F1 invariance
    nfc = "bèè kɛ ɲɔ"
    nfd = "be\u0300e\u0300 kɛ ɲɔ"
    assert diacritic_f1(nfc, nfd)["diacritic_f1"] == 100.0

    # Stripping diacritics lowers diacritic recall & F1
    stripped = diacritic_f1("bee ke no", nfc)
    assert stripped["diacritic_recall"] == 0.0
    assert stripped["diacritic_f1"] == 0.0

    full = evaluate_translations([hyp], [ref])
    for key in (
        "bleu_1",
        "bleu_2",
        "bleu_3",
        "bleu_4",
        "smoothed_bleu_4",
        "chrf",
        "chrf_pp",
        "ter",
        "length_ratio",
        "diacritic_f1",
    ):
        assert key in full
    assert full["bleu_4"] == 100.0
    assert full["ter"] == 0.0
    assert full["diacritic_f1"] == 100.0
    assert evaluate_sentence(hyp, ref)["smoothed_bleu_4"] == 100.0


def test_load_hf_token_from_env_and_dotenv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HF_KEY", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)

    with pytest.raises(RuntimeError):
        load_hf_token(repo_root=tmp_path)

    (tmp_path / ".env").write_text('HF_KEY="hf_test_dummy_token_value"\n', encoding="utf-8")
    assert load_hf_token(repo_root=tmp_path) == "hf_test_dummy_token_value"


def test_discover_parquet_shards_and_row_normalization() -> None:
    files = [
        "README.md",
        "data/bam/train-00000-of-00001.parquet",
        "data/bam/test-00000-of-00001.parquet",
        "data/bam/validation-00000-of-00001.parquet",
        "dts/train/0000.parquet",
        "dts/test/0000.parquet",
        "data/bbo/train-00000.parquet",
    ]
    bam_shards = discover_parquet_shards(files, "bam")
    assert bam_shards["train"] == ["data/bam/train-00000-of-00001.parquet"]
    assert bam_shards["test"] == ["data/bam/test-00000-of-00001.parquet"]
    assert bam_shards["dev"] == ["data/bam/validation-00000-of-00001.parquet"]

    dts_shards = discover_parquet_shards(files, "dts")
    assert dts_shards["train"] == ["dts/train/0000.parquet"]
    assert dts_shards["test"] == ["dts/test/0000.parquet"]
    assert dts_shards["dev"] == []

    with pytest.raises(ValueError):
        discover_parquet_shards(files, "bbo")

    row = normalize_bible_row(
        {"fra_v1": "Au commencement", "eng_v1": "In the beginning", "text": "Fɔlɔ-fɔlɔ"},
        config="bam",
        source_split="test",
        row_idx=0,
    )
    assert row is not None
    assert row["fra_v1"] == "Au commencement"
    assert row["eng_v1"] == "In the beginning"
    assert row["text"] == "Fɔlɔ-fɔlɔ"
    assert row["id"].startswith("bam-test-00000-")

    assert normalize_bible_row({"fra_v1": "x", "eng_v1": "y", "text": ""}, config="bam", source_split="test", row_idx=1) is None


def _make_synthetic_shards(lang: str) -> Dict[str, List[Dict[str, str]]]:
    test_rows = [
        {
            "id": f"{lang}-test-{i:03d}",
            "source_split": "test",
            "fra_v1": f"Verset test français {lang} {i}",
            "eng_v1": f"English test verse {lang} {i}",
            "text": f"Sɛbɛn kɔrɔ {lang} tɛsiti {i}",
        }
        for i in range(15)
    ]
    # Include deliberate duplicate/leakage rows inside train & dev to verify filtering
    train_rows = [
        dict(test_rows[0], source_split="train"),  # exact id + text leak
        {
            "id": f"{lang}-leak-fra",
            "source_split": "train",
            "fra_v1": f"  verset test français {lang} 1 ",  # normalized fra_v1 leak
            "eng_v1": f"Unique eng {lang}",
            "text": f"Unique text {lang}",
        },
        *[
            {
                "id": f"{lang}-train-{i:03d}",
                "source_split": "train",
                "fra_v1": f"Verset entrainement français {lang} {i}",
                "eng_v1": f"English train verse {lang} {i}",
                "text": f"Sɛbɛn kɔrɔ {lang} kalanni {i}",
            }
            for i in range(25)
        ],
    ]
    dev_rows = [
        {
            "id": f"{lang}-dev-{i:03d}",
            "source_split": "dev",
            "fra_v1": f"Verset dev français {lang} {i}",
            "eng_v1": f"English dev verse {lang} {i}",
            "text": f"Sɛbɛn kɔrɔ {lang} dɛvu {i}",
        }
        for i in range(20)
    ]
    return {"test": test_rows, "train": train_rows, "dev": dev_rows}


def test_select_disjoint_splits_determinism_and_zero_leakage() -> None:
    shards = _make_synthetic_shards("bam")
    t1, r1, c1 = select_disjoint_splits(
        "bam",
        test_rows=shards["test"],
        train_rows=shards["train"],
        dev_rows=shards["dev"],
        seed=DEFAULT_SEED,
        num_test=DEFAULT_NUM_TEST,
        num_train_refs=DEFAULT_NUM_TRAIN_REFS,
    )
    t2, r2, c2 = select_disjoint_splits(
        "bam",
        test_rows=shards["test"],
        train_rows=shards["train"],
        dev_rows=shards["dev"],
        seed=DEFAULT_SEED,
        num_test=DEFAULT_NUM_TEST,
        num_train_refs=DEFAULT_NUM_TRAIN_REFS,
    )
    assert t1 == t2
    assert r1 == r2
    assert c1 == c2
    assert len(t1) == 10
    assert len(r1) == 36
    assert [x["verse_index"] for x in t1] == list(range(1, 11))
    assert [x["verse_index"] for x in r1] == list(range(1, 37))

    # Leakage assertion catches manual contamination
    corrupted_refs = [dict(r1[0], text=t1[0]["text"]), *r1[1:]]
    with pytest.raises(AssertionError):
        assert_zero_test_leakage(t1, corrupted_refs)


def test_stage_seed_bundle_and_initial_state_contract(tmp_path: Path) -> None:
    out_dir = tmp_path / "hf_stage"
    res = stage_seed_bundle(
        out_dir,
        shard_loader=_make_synthetic_shards,
        include_sebeni_stats=False,
        now_iso="2026-12-01T21:00:00Z",
    )

    assert (out_dir / "README.md").is_file()
    assert (out_dir / "splits" / "manifest.json").is_file()
    assert (out_dir / "state.json").is_file()

    manifest = json.loads((out_dir / "splits" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["edition_id"] == "vol-01-no-06"
    assert manifest["seed"] == 4206
    assert manifest["test_count_per_lang"] == 10
    assert manifest["train_ref_count_per_lang"] == 36
    assert manifest["excluded_non_sebeni"] == ["bbo", "box", "mos"]
    assert manifest["languages_order"] == list(ED6_LANGS)
    assert manifest["zero_leakage_verified"] is True

    for lang in ED6_LANGS:
        split_file = out_dir / "splits" / f"{lang}.json"
        assert split_file.is_file()
        raw_bytes = split_file.read_bytes()
        assert manifest["languages"][lang]["sha256"] == hashlib.sha256(raw_bytes).hexdigest()

        payload = json.loads(raw_bytes.decode("utf-8"))
        assert payload["lang"] == lang
        assert payload["bible_pairs_config"] == lang
        assert payload["sebeni_code"] == BIBLE_PAIRS_TO_SEBENI[lang]
        assert payload["seed"] == 4206
        assert payload["zero_leakage_verified"] is True
        assert len(payload["test_verses"]) == 10
        assert len(payload["train_refs"]) == 36
        assert_zero_test_leakage(payload["test_verses"], payload["train_refs"])
        for row in payload["test_verses"] + payload["train_refs"]:
            assert row["fra_v1"] and row["eng_v1"] and row["text"]

    state = res["state"]
    assert state["edition_id"] == "vol-01-no-06"
    assert state["state_repo"] == "s7d11/chronicles-vol1-ed6-rules"
    assert state["step_order"] == list(STEP_ORDER)
    assert state["languages_order"] == list(ED6_LANGS)
    assert set(state["languages"].keys()) == set(ED6_LANGS)
    assert state["languages"]["dts"]["sebeni_code"] == "dtm"
    assert state["languages"]["bam"]["next_step"] == "baseline_a"
    assert state["languages"]["bam"]["status"] == "ready"

    init2 = build_initial_state(now_iso="2026-12-01T21:00:00Z")
    assert init2 == state

    card = build_hf_dataset_card("s7d11/chronicles-vol1-ed6-rules")
    assert "Antigravity Team" in card
    assert "Adaption Labs" in card
    assert "NVIDIA Build" in card
    assert "Gemini 4 Hydrogen (High)" in card
    assert "`bbo`, `box`, `mos`" in card
