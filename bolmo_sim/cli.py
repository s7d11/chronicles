"""CLI for sharded and aggregated zero-inference Bolmo vs subword simulations."""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import beni
from beni.utils.normalize import is_clean_corpus_line

from bench.dataset import _has_diacritic
from bolmo_sim import DATASET_LANGS, LANG_SPECS, LOCKED_MODELS
from bolmo_sim.patch_sim import (
    LoadedTokenizer,
    build_alignment_example,
    load_locked_tokenizers,
    simulate_language,
)
from bolmo_sim.vocab import compute_edition5_budgets

_WORD_RE = re.compile(r"[^\s.,;:!?\"'()\[\]{}<>]+")

_NOISE_WORDS = frozenset(
    {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
        "have", "has", "been", "which", "their", "will", "would", "could", "should",
        "lesson", "translation", "substitution", "identify", "following", "volunteer",
        "yesterday", "talking", "plural", "duals", "feminine", "nouns", "adjectives",
        "describing", "synonyms", "adverb", "preparation", "minor", "changes", "exactly",
        "les", "des", "une", "dans", "pour", "pas", "qui", "que", "sur", "est",
        "sont", "avec", "par", "plus", "tout", "mais", "cette", "comme", "aussi",
        "robe", "coton", "gaze", "rose", "garde", "peuple", "hydravion", "avion",
        "pression", "augmentee", "augmentée", "mange", "epinard", "épinard", "enfants",
        "venus", "ici", "insulte", "nuit", "espace", "remplir", "frapper", "poing",
        "transporter", "train", "oreiller", "empiler", "agent", "dérivation",
        "zhe", "wan", "ge", "jiu", "dui", "yu", "nong", "cun", "ren", "qun", "lai", "shuo", "shi", "quan", "xin", "hang",
    }
)

_RAW_CORPUS_ALIAS: Dict[str, str] = {
    "hsy": "mey",
    "seq": "spp",
    "mlq": "mku",
}


def locate_raw_dir() -> Path:
    candidates: List[Path] = []
    env_dir = os.environ.get("SEBENI_DATA_DIR")
    if env_dir:
        candidates.append(Path(env_dir) / "raw")
    candidates.append(Path(beni.__file__).resolve().parent / "data" / "raw")
    candidates.append(Path("/home/seb/sebenx/sebeni/beni/data/raw"))
    for p in candidates:
        if p.is_dir():
            return p
    raise FileNotFoundError("Could not locate beni/data/raw directory.")


def _load_jsonl_by_lang(path: Path) -> Dict[str, List[str]]:
    by_lang: Dict[str, List[str]] = {}
    if not path.is_file():
        return by_lang
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            obj = json.loads(s)
            lang = str(obj.get("lang", "")).strip()
            txt = str(obj.get("text", "")).strip()
            if lang and txt:
                by_lang.setdefault(lang, []).append(txt)
    return by_lang


def compute_raw_corpus_stats(
    raw_dir: Path,
    *,
    only_stems: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """Stream every *.txt file in raw_dir to measure exact full-corpus byte/char/word stats."""
    per_file: Dict[str, Dict[str, Any]] = {}
    tot_lines = 0
    tot_bytes = 0
    tot_chars = 0
    tot_words = 0
    tot_diac_words = 0

    for txt_path in sorted(raw_dir.glob("*.txt")):
        code = txt_path.stem
        if only_stems is not None and code not in only_stems:
            continue
        lines = 0
        n_bytes = 0
        n_chars = 0
        n_words = 0
        n_diac = 0
        with txt_path.open("r", encoding="utf-8", errors="replace") as f:
            for raw_line in f:
                s = raw_line.rstrip("\r\n")
                if not s.strip():
                    continue
                lines += 1
                n_bytes += len(s.encode("utf-8"))
                n_chars += len(s)
                words = _WORD_RE.findall(s)
                n_words += len(words)
                n_diac += sum(1 for w in words if _has_diacritic(w))
        per_file[code] = {
            "file": txt_path.name,
            "lines": lines,
            "utf8_bytes": n_bytes,
            "chars": n_chars,
            "words": n_words,
            "diacritic_words": n_diac,
            "diacritic_word_pct": round(100.0 * n_diac / max(1, n_words), 2),
            "bytes_per_char": round(n_bytes / max(1, n_chars), 4),
            "bytes_per_word": round(n_bytes / max(1, n_words), 4),
        }
        tot_lines += lines
        tot_bytes += n_bytes
        tot_chars += n_chars
        tot_words += n_words
        tot_diac_words += n_diac

    return {
        "files_count": len(per_file),
        "total_lines": tot_lines,
        "total_utf8_bytes": tot_bytes,
        "total_chars": tot_chars,
        "total_words": tot_words,
        "diacritic_word_pct": round(100.0 * tot_diac_words / max(1, tot_words), 2),
        "bytes_per_char": round(tot_bytes / max(1, tot_chars), 4),
        "bytes_per_word": round(tot_bytes / max(1, tot_words), 4),
        "per_file": per_file,
    }


def _classify_dev_mini_contamination(row_id: str, lang: str, text: str) -> Optional[str]:
    """Flag non-target contamination in bench/data/dev-mini/lm_efficiency.jsonl."""
    if "\ufffd" in text:
        return "literal_replacement_char_U+FFFD"
    low = text.lower()
    words = [w.strip(".,;:!?\"'()[]«»").lower() for w in text.split()]
    noise_hits = [w for w in words if w in _NOISE_WORDS]
    if lang == "bam":
        if any(w in {"zhe", "jiu", "shuo", "quan"} for w in words):
            return "pinyin_chinese_contamination"
        if len(noise_hits) >= 2:
            return "french_ecommerce_contamination"
        return None
    if lang == "mey":
        if len(noise_hits) >= 1 or re.search(r"/[^/]{2,}/", text) or "lesson" in low or not is_clean_corpus_line(text):
            return "english_ipa_textbook_noise"
    if lang == "snk":
        if len(noise_hits) >= 1 or re.search(r"/[^/]{2,}/", text) or "»" in text or not is_clean_corpus_line(text):
            return "french_english_gloss_noise"
    return None


def audit_dev_mini_efficiency(dev_mini_path: Optional[Path] = None) -> Dict[str, Any]:
    """Audit bench/data/dev-mini/lm_efficiency.jsonl for contaminated mey/snk/bam rows."""
    p = dev_mini_path or (Path(__file__).resolve().parent.parent / "bench" / "data" / "dev-mini" / "lm_efficiency.jsonl")
    if not p.is_file():
        return {"total_rows": 0, "clean_rows": 0, "flagged_rows": 0, "flagged_ids_by_lang": {}, "flagged_details": []}

    rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    flagged_by_lang: Dict[str, List[str]] = {}
    details: List[Dict[str, str]] = []
    for r in rows:
        rid = str(r.get("id", ""))
        lang = str(r.get("lang", ""))
        txt = str(r.get("text", ""))
        reason = _classify_dev_mini_contamination(rid, lang, txt)
        if reason:
            flagged_by_lang.setdefault(lang, []).append(rid)
            details.append({"id": rid, "lang": lang, "reason": reason, "preview": txt[:72]})

    return {
        "total_rows": len(rows),
        "clean_rows": len(rows) - len(details),
        "flagged_rows": len(details),
        "flagged_ids_by_lang": flagged_by_lang,
        "flagged_details": details,
    }


def _select_curated_alignments(
    ds300_by_lang: Dict[str, List[str]],
    ds10_by_lang: Dict[str, List[str]],
    tokenizers_map: Dict[str, LoadedTokenizer],
    *,
    runtime_dir: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Select curated representative sentences across all 14 MALI13 + bbo codes."""
    targets = [
        ("bam", "Bambara agglutinative morphology + postposition"),
        ("bmq", "Bomu (Bore) Volta-Congo nasal & tone orthography"),
        ("boz", "Tiéyaxo Bozo high UTF-8 expansion"),
        ("dtm", "Tomo Kan Dogon tone+nasalized vowel cluster"),
        ("ful", "Maasina Fulfulde implosive hooks (ɓ/ɗ/ƴ)"),
        ("hsy", "Hassaniya Arabic Latin-transliteration (ə/ɣ/ṣ)"),
        ("mku", "Konyanka Maninka tonal & vowel length orthography"),
        ("mlq", "Western Maninkakan Latin orthography & suffixation"),
        ("myk", "Mamara Senufo tone+vowel harmony"),
        ("seq", "Supyire Senufo palatal/velar nasals (ɲ/ŋ)"),
        ("ses", "Koyraboro Senni Songhay multi-clause syntax"),
        ("snk", "Soninke geminate & nasal coda compounding"),
        ("taq", "Tamasheq dot-below/ɣ diacritic burst"),
        ("bbo", "Northern Bobo Madaré (OOD control, ɩ/ʋ/ɛ/ɔ)"),
    ]
    alignments: List[Dict[str, Any]] = []
    for lang, note in targets:
        pool = ds10_by_lang.get(lang) or ds300_by_lang.get(lang) or []
        if not pool:
            continue
        # Pick a clean sentence of 5..12 words with diacritics when available
        cands = [
            t for t in pool
            if 5 <= len(_WORD_RE.findall(t)) <= 12 and len(t.encode("utf-8")) <= 110
        ]
        if not cands:
            cands = sorted(pool, key=lambda s: len(s))
        best = max(
            cands[:20],
            key=lambda s: (sum(1 for w in _WORD_RE.findall(s) if _has_diacritic(w)), -abs(len(_WORD_RE.findall(s)) - 8)),
        )
        ex = build_alignment_example(
            sample_id=f"{lang}-curated-01",
            lang_code=lang,
            source=f"dataset_10/300 · {note}",
            text=best,
            tokenizers_map=tokenizers_map,
            runtime_dir=runtime_dir,
        )
        alignments.append(ex)
    return alignments


def run_shard(
    *,
    langs: Sequence[str],
    out_path: Path,
    max_rows: Optional[int] = None,
    raw_dir: Optional[Path] = None,
    hub_dir: Optional[Path] = None,
    runtime_dir: Optional[Path] = None,
    tokenizers_map: Optional[Dict[str, LoadedTokenizer]] = None,
    raw_stats: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run simulation for a subset of languages and write a shard JSON."""
    rdir = raw_dir or locate_raw_dir()
    ds300 = _load_jsonl_by_lang(rdir / "dataset_300_samples.jsonl")
    needed_stems = {_RAW_CORPUS_ALIAS.get(lang, lang) for lang in langs}
    rstats = raw_stats if raw_stats is not None else compute_raw_corpus_stats(rdir, only_stems=needed_stems)
    toks = tokenizers_map if tokenizers_map is not None else load_locked_tokenizers(hub_dir=hub_dir, build_tries=True)

    shard_langs: Dict[str, Any] = {}
    matched_ids: Dict[str, Dict[str, List[int]]] = {}

    for lang in langs:
        texts = ds300.get(lang, [])
        if max_rows is not None:
            texts = texts[:max_rows]
        if not texts:
            raise ValueError(f"No rows for language '{lang}' in {rdir / 'dataset_300_samples.jsonl'}")
        raw_key = _RAW_CORPUS_ALIAS.get(lang, lang)
        rc_info = dict(rstats["per_file"].get(raw_key, {}))
        if raw_key != lang:
            rc_info["alias_note"] = f"Shared raw corpus {raw_key}.txt"
        payload, mids = simulate_language(
            lang,
            texts,
            toks,
            runtime_dir=runtime_dir,
            raw_corpus_stats=rc_info,
        )
        shard_langs[lang] = payload
        matched_ids[lang] = {tk: sorted(id_set) for tk, id_set in mids.items()}

    out_obj = {
        "langs": shard_langs,
        "matched_ids": matched_ids,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_obj


def aggregate_shards(
    *,
    shards_dir: Path,
    out_path: Path,
    raw_dir: Optional[Path] = None,
    hub_dir: Optional[Path] = None,
    runtime_dir: Optional[Path] = None,
    tokenizers_map: Optional[Dict[str, LoadedTokenizer]] = None,
    raw_stats: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Aggregate shard JSON files into static-first site/data/edition5.json."""
    rdir = raw_dir or locate_raw_dir()
    ds300 = _load_jsonl_by_lang(rdir / "dataset_300_samples.jsonl")
    ds10 = _load_jsonl_by_lang(rdir / "dataset_10_samples.jsonl")
    rstats = raw_stats if raw_stats is not None else compute_raw_corpus_stats(rdir)
    dev_mini_audit = audit_dev_mini_efficiency()

    merged_langs: Dict[str, Any] = {}
    union_matched: Dict[str, Set[int]] = {}

    for spath in sorted(shards_dir.glob("*.json")):
        obj = json.loads(spath.read_text(encoding="utf-8"))
        for lang, ldata in (obj.get("langs") or {}).items():
            merged_langs[lang] = ldata
        for lang, tok_map in (obj.get("matched_ids") or {}).items():
            for tk, id_list in tok_map.items():
                union_matched.setdefault(tk, set()).update(int(i) for i in id_list)

    # Order languages canonically
    ordered_langs: Dict[str, Any] = {}
    for code in DATASET_LANGS:
        if code in merged_langs:
            ordered_langs[code] = merged_langs[code]
    for code, ldata in merged_langs.items():
        if code not in ordered_langs:
            ordered_langs[code] = ldata

    toks = tokenizers_map if tokenizers_map is not None else load_locked_tokenizers(
        hub_dir=hub_dir, build_tries=True, trie_keys={"dolma2"}
    )

    # Global trie utilization (union of matched IDs across all languages)
    trie_utilization: Dict[str, Any] = {}
    for tk, ltok in toks.items():
        first_lt = next(
            (ldata.get("trie_utilization", {}).get(tk) for ldata in ordered_langs.values() if ldata.get("trie_utilization", {}).get(tk)),
            None,
        )
        if first_lt is None and ltok.trie is None:
            continue
        v_size = int(first_lt["vocab_size"]) if first_lt else ltok.trie.vocab_size
        usable_entries = int(first_lt["usable_byte_entries"]) if first_lt else ltok.trie.usable_byte_entries
        tot_b = sum(
            ldata.get("trie_utilization", {}).get(tk, {}).get("total_bytes", 0)
            for ldata in ordered_langs.values()
        )
        fb_cnt = sum(
            ldata.get("trie_utilization", {}).get(tk, {}).get("one_byte_fallback_count", 0)
            for ldata in ordered_langs.values()
        )
        weighted_len = sum(
            ldata.get("trie_utilization", {}).get(tk, {}).get("mean_longest_match_bytes", 0.0)
            * ldata.get("trie_utilization", {}).get(tk, {}).get("total_bytes", 0)
            for ldata in ordered_langs.values()
        )
        hist_acc: Counter[str] = Counter()
        per_lang_trie: Dict[str, Any] = {}
        for code, ldata in ordered_langs.items():
            lt = ldata.get("trie_utilization", {}).get(tk)
            if not lt:
                continue
            for hk, hv in (lt.get("match_length_hist") or {}).items():
                hist_acc[hk] += int(hv)
            per_lang_trie[code] = {
                "matched_unique_ids": lt["matched_unique_ids"],
                "active_vocab_utilization_pct": lt["active_vocab_utilization_pct"],
                "dead_weight_pct": lt["dead_weight_pct"],
                "one_byte_fallback_rate": lt["one_byte_fallback_rate"],
                "mean_longest_match_bytes": lt["mean_longest_match_bytes"],
            }

        m_ids = union_matched.get(tk, set())
        active_pct = round(100.0 * len(m_ids) / max(1, v_size), 4)
        fb_rate = round(fb_cnt / max(1, tot_b), 6)
        trie_utilization[tk] = {
            "tokenizer_key": tk,
            "vocab_size": v_size,
            "usable_byte_entries": usable_entries,
            "total_bytes_tested": tot_b,
            "matched_unique_ids": len(m_ids),
            "active_vocab_utilization_pct": active_pct,
            "dead_weight_pct": round(100.0 - active_pct, 4),
            "mean_longest_match_bytes": round(weighted_len / max(1, tot_b), 4),
            "one_byte_fallback_count": fb_cnt,
            "one_byte_fallback_rate": fb_rate,
            "multi_byte_match_rate": round(1.0 - fb_rate, 6),
            "match_length_hist": {k: int(hist_acc.get(k, 0)) for k in ("1", "2", "3", "4", "5", "6+")},
            "per_lang": per_lang_trie,
        }

    # Dataset 300 & Dataset 10 totals
    ds300_sents = sum(ld.get("n_sentences", 0) for ld in ordered_langs.values())
    ds300_bytes = sum(ld.get("utf8_bytes", 0) for ld in ordered_langs.values())
    ds300_chars = sum(ld.get("chars", 0) for ld in ordered_langs.values())
    ds300_words = sum(ld.get("words", 0) for ld in ordered_langs.values())
    ds300_morph = sum(ld.get("morphemes", 0) for ld in ordered_langs.values())

    ds10_rows = [t for rows in ds10.values() for t in rows]
    ds10_bytes = sum(len(t.encode("utf-8")) for t in ds10_sents_list) if (ds10_sents_list := ds10_rows) else 0
    ds10_chars = sum(len(t) for t in ds10_rows)
    ds10_words = sum(len(_WORD_RE.findall(t)) for t in ds10_rows)

    # Verdict matrix
    verdict_counts: Counter[str] = Counter()
    verdict_rows: List[Dict[str, Any]] = []
    for code, ld in ordered_langs.items():
        v = ld.get("verdict") or {}
        status = v.get("status", "Conditional")
        verdict_counts[status] += 1
        regs = ld.get("regimes") or {}
        g4 = regs.get("gemma_4", {})
        s1 = regs.get("bolmo_stage1", {})
        s2_44 = regs.get("bolmo_stage2_c44", {})
        s2_66 = regs.get("bolmo_stage2_c66", {})
        max_shat = max(
            regs.get(k, {}).get("shatter_pct", 0.0)
            for k in ("gemma_4", "glm_5_3_flash", "qwen3_8_27b", "nemotron_3_ultra")
        )
        verdict_rows.append(
            {
                "code": code,
                "name": ld.get("name", code),
                "is_ood": bool(ld.get("is_ood", False)),
                "strict_parse_pct": ld.get("strict_parse_pct", 0.0),
                "diacritic_word_pct": ld.get("diacritic_word_pct", 0.0),
                "bytes_per_char": ld.get("bytes_per_char", 1.0),
                "bytes_per_word": ld.get("bytes_per_word", 1.0),
                "status": status,
                "recommended_regime": v.get("recommended_regime", ""),
                "gemma4_subwords_per_word": g4.get("tokens_per_word", 0.0),
                "gemma4_b_per_tok": g4.get("bytes_per_patch", 0.0),
                "gemma4_diac_pen": g4.get("diacritic_penalty", 1.0),
                "max_peer_shatter_pct": max_shat,
                "stage1_b_per_patch": s1.get("bytes_per_patch", 0.0),
                "stage2_c44_b_per_patch": s2_44.get("bytes_per_patch", 0.0),
                "stage2_c66_b_per_patch": s2_66.get("bytes_per_patch", 0.0),
                "stage2_c44_f1": s2_44.get("boundary_f1", 0.0),
                "stage2_c66_f1": s2_66.get("boundary_f1", 0.0),
                "o_p2_ratio_c66": s2_66.get("o_p2_ratio_vs_gemma4", 1.0),
                "rationale": v.get("rationale", ""),
            }
        )

    alignments = _select_curated_alignments(ds300, ds10, toks, runtime_dir=runtime_dir)

    payload: Dict[str, Any] = {
        "edition": "Vol. I · No. 5",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "models": [
            {
                "key": m.key,
                "display_name": m.display_name,
                "hf_repo_id": m.hf_repo_id,
                "parent_hf_repo_id": m.parent_hf_repo_id,
                "family": m.family,
                "tokenizer_type": m.tokenizer_type,
                "vocab_size": m.vocab_size,
                "d_model": m.d_model,
                "max_ctx": m.max_ctx,
                "tied_embeddings": m.tied_embeddings,
                "cpu_ple_mb": m.cpu_ple_mb,
                "notes": m.notes,
            }
            for m in LOCKED_MODELS
        ],
        "corpus_totals": {
            "dataset_300": {
                "total_rows": ds300_sents,
                "langs_count": len(ordered_langs),
                "total_utf8_bytes": ds300_bytes,
                "total_chars": ds300_chars,
                "total_words": ds300_words,
                "total_morphemes": ds300_morph,
                "bytes_per_char": round(ds300_bytes / max(1, ds300_chars), 4),
                "bytes_per_word": round(ds300_bytes / max(1, ds300_words), 4),
            },
            "dataset_10": {
                "total_rows": len(ds10_rows),
                "langs_count": len(ds10),
                "total_utf8_bytes": ds10_bytes,
                "total_chars": ds10_chars,
                "total_words": ds10_words,
                "bytes_per_char": round(ds10_bytes / max(1, ds10_chars), 4),
                "bytes_per_word": round(ds10_bytes / max(1, ds10_words), 4),
            },
            "raw_corpora": raw_stats,
            "dev_mini": dev_mini_audit,
            "prior_bpb_anchor": {
                "model": "Sebeni-Gemma-4-E2B-GRPO-50",
                "bpb": 3.3373,
                "vram_mb": 1860.3,
                "cpu_ple_mb": 4700.0,
                "source": "runs/mali13/sebeni-gemma-4-e2b-grpo-50/efficiency.json",
            },
        },
        "analytical_budgets": compute_edition5_budgets(),
        "trie_utilization": trie_utilization,
        "languages": ordered_langs,
        "verdict_matrix": {
            "counts": {
                "Go": int(verdict_counts.get("Go", 0)),
                "Conditional": int(verdict_counts.get("Conditional", 0)),
                "No-Go": int(verdict_counts.get("No-Go", 0)),
            },
            "criteria": {
                "Go": "In-domain (not OOD), strict_parse >= 35%, subword pain (Gemma-4 >= 2.0 tok/w OR peer shatter >= 2.0% OR Gemma-4 diac >= 2.1), Stage-2 C=6.6 O(P^2) <= 0.40x, and >= 0.70 patches/morpheme.",
                "Conditional": "OOD/low strict parse (< 35%) OR Stage-2 C=6.6 over-merges short words (< 0.70 patches/morpheme), favoring morpheme-capped C=4.4 B/patch.",
                "No-Go": "Low subword fragmentation (< 1.5 tok/w), < 0.2% shatter, diacritic penalty < 1.4x, and < 3.0 B/patch Stage-2 compression.",
            },
            "rows": verdict_rows,
        },
        "alignments": alignments,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="bolmo_sim", description="Zero-inference Bolmo MALI13 simulator")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_shard = sub.add_parser("shard", help="Run simulation shard for a list of language codes")
    p_shard.add_argument("--langs", required=True, help="Comma-separated language codes (e.g. bam,bmq,taq)")
    p_shard.add_argument("--out", required=True, type=Path, help="Output shard JSON path")
    p_shard.add_argument("--max-rows", type=int, default=None, help="Optional cap per language")

    p_agg = sub.add_parser("aggregate", help="Aggregate shard JSONs into site/data/edition5.json")
    p_agg.add_argument("--shards-dir", required=True, type=Path, help="Directory of shard JSON files")
    p_agg.add_argument("--out", required=True, type=Path, help="Output edition5.json path")

    p_run = sub.add_parser("run", help="Run all 14 languages and aggregate into edition5.json")
    p_run.add_argument("--out", default=Path("site/data/edition5.json"), type=Path, help="Output edition5.json path")
    p_run.add_argument("--max-rows", type=int, default=None, help="Optional cap per language")

    args = parser.parse_args(argv)
    if args.cmd == "shard":
        langs = [s.strip() for s in args.langs.split(",") if s.strip()]
        run_shard(langs=langs, out_path=args.out, max_rows=args.max_rows)
        return 0
    if args.cmd == "aggregate":
        aggregate_shards(shards_dir=args.shards_dir, out_path=args.out)
        return 0
    if args.cmd == "run":
        rdir = locate_raw_dir()
        rstats = compute_raw_corpus_stats(rdir)
        toks = load_locked_tokenizers(build_tries=True)
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            run_shard(
                langs=list(DATASET_LANGS[:7]),
                out_path=tdir / "shard_01.json",
                max_rows=args.max_rows,
                raw_dir=rdir,
                tokenizers_map=toks,
                raw_stats=rstats,
            )
            run_shard(
                langs=list(DATASET_LANGS[7:]),
                out_path=tdir / "shard_02.json",
                max_rows=args.max_rows,
                raw_dir=rdir,
                tokenizers_map=toks,
                raw_stats=rstats,
            )
            aggregate_shards(
                shards_dir=tdir,
                out_path=args.out,
                raw_dir=rdir,
                tokenizers_map=toks,
                raw_stats=rstats,
            )
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
