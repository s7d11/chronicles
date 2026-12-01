"""Deterministic HF seeder for Vol. I · Edition No. 6 (`s7d11/chronicles-vol1-ed6-rules`).

Reads `HF_KEY` (or `HF_TOKEN`) from environment or `.env` without printing secrets,
downloads `YazoPi/bible-pairs` parquet test/train/dev shards for the 9 canonical
Sebeni-overlapping languages (`bam, bmq, dts, ffm, kao, mwk, myk, spp, taq`),
deterministically selects (seed=4206) 10 held-out test verses and 36 disjoint
train/dev reference verses per language with strict zero-test-leakage checks,
collects optional read-only Sebeni orthography stats, and seeds the HF dataset repo.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from grounding_lab.crossref import (
    DEFAULT_SEBENI_ROOT,
    ED6_LANGS,
    EXCLUDED_NON_SEBENI,
    assert_allowed_lang,
    collect_sebeni_orthography_stats,
    resolve_crossref,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE_REPO = "YazoPi/bible-pairs"
DEFAULT_TARGET_REPO = os.environ.get("VOL1_ED6_STATE_REPO", "s7d11/chronicles-vol1-ed6-rules")
DEFAULT_SEED = 4206
DEFAULT_NUM_TEST = 10
DEFAULT_NUM_TRAIN_REFS = 36
ORCHESTRATOR_MODEL = "Gemini 4 Hydrogen (High)"

STEP_ORDER: Tuple[str, ...] = (
    "baseline_a",
    "baseline_b",
    "induce_draft",
    "induce_critique",
    "induce_signoff",
    "post_rule_a",
    "post_rule_b",
)

_WS_RE = re.compile(r"\s+")
_SPLIT_ALIASES: Dict[str, str] = {
    "test": "test",
    "train": "train",
    "dev": "dev",
    "validation": "dev",
    "valid": "dev",
    "val": "dev",
}


def load_hf_token(repo_root: Path = REPO_ROOT) -> str:
    """Resolve HF_KEY / HF_TOKEN from environment or `.env` without logging or printing secrets."""
    for env_name in ("HF_KEY", "HF_TOKEN"):
        val = (os.environ.get(env_name) or "").strip()
        if val:
            return val

    env_path = repo_root / ".env"
    if env_path.is_file():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            if key.startswith("export "):
                key = key[7:].strip()
            val = val.strip().strip('"').strip("'")
            if key in {"HF_KEY", "HF_TOKEN"} and val:
                os.environ.setdefault(key, val)
                return val

    raise RuntimeError("Missing HF_KEY / HF_TOKEN in environment or repository .env")


def _norm_key(text: Optional[str]) -> str:
    nfc = unicodedata.normalize("NFC", str(text or ""))
    return _WS_RE.sub(" ", nfc).strip().lower()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text: str) -> str:
    return _sha256_bytes(text.encode("utf-8"))


def _write_json(path: Path, payload: Any) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return raw


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def discover_parquet_shards(repo_files: Sequence[str], config: str) -> Dict[str, List[str]]:
    """Classify `.parquet` shards in a repo file listing for `config` into test/train/dev."""
    cfg = assert_allowed_lang(config)
    shards: Dict[str, List[str]] = {"test": [], "train": [], "dev": []}
    cfg_token_re = re.compile(rf"(?:^|[/_\-.]){re.escape(cfg)}(?:$|[/_\-.])", re.IGNORECASE)

    for rel_path in sorted(repo_files):
        if not rel_path.lower().endswith(".parquet"):
            continue
        parts = [p.lower() for p in rel_path.split("/") if p]
        if not parts:
            continue
        if not any(cfg_token_re.search(seg) for seg in parts):
            continue

        matched_split: Optional[str] = None
        # Check directory names first (e.g. `<cfg>/validation/0000.parquet`), then filename tokens
        for seg in parts[:-1]:
            if seg in _SPLIT_ALIASES:
                matched_split = _SPLIT_ALIASES[seg]
                break
        if matched_split is None:
            stem = parts[-1].rsplit(".", 1)[0]
            for tok in re.split(r"[/_\-.]+", stem):
                if tok in _SPLIT_ALIASES:
                    matched_split = _SPLIT_ALIASES[tok]
                    break

        if matched_split is not None:
            shards[matched_split].append(rel_path)

    return shards


def _read_parquet_rows(local_path: Path) -> List[Dict[str, Any]]:
    """Read a local parquet shard into a list of dicts."""
    try:
        import pyarrow.parquet as pq  # type: ignore

        return pq.read_table(local_path).to_pylist()
    except ImportError:
        pass

    try:
        import pandas as pd  # type: ignore

        return pd.read_parquet(local_path).to_dict(orient="records")
    except ImportError:
        pass

    try:
        from datasets import Dataset  # type: ignore

        return Dataset.from_parquet(str(local_path)).to_list()
    except ImportError as exc:
        raise RuntimeError(
            "Reading YazoPi/bible-pairs parquet shards requires `pyarrow`, `pandas`, or `datasets`."
        ) from exc


def _first_nonempty(row: Dict[str, Any], candidates: Sequence[str]) -> str:
    for key in candidates:
        val = row.get(key)
        if val is not None:
            s = unicodedata.normalize("NFC", str(val)).strip()
            if s:
                return s
    return ""


def normalize_bible_row(
    row: Dict[str, Any],
    *,
    config: str,
    source_split: str,
    row_idx: int,
) -> Optional[Dict[str, str]]:
    """Normalize a raw `YazoPi/bible-pairs` record to `{id, source_split, fra_v1, eng_v1, text}`."""
    text = _first_nonempty(row, ("text", "target", "sentence"))
    fra_v1 = _first_nonempty(row, ("fra_v1", "fra", "fr"))
    eng_v1 = _first_nonempty(row, ("eng_v1", "eng", "en"))
    if not (text and fra_v1 and eng_v1):
        return None

    raw_id = _first_nonempty(row, ("id", "verse_id", "vref", "ref"))
    if not raw_id:
        book = _first_nonempty(row, ("book", "book_id"))
        chap = _first_nonempty(row, ("chapter",))
        verse = _first_nonempty(row, ("verse",))
        if book and chap and verse:
            raw_id = f"{book}.{chap}.{verse}"
        else:
            digest = _sha256_text(f"{_norm_key(eng_v1)}|{_norm_key(fra_v1)}|{_norm_key(text)}")[:12]
            raw_id = f"{config}-{source_split}-{row_idx:05d}-{digest}"

    return {
        "id": raw_id,
        "source_split": source_split,
        "fra_v1": fra_v1,
        "eng_v1": eng_v1,
        "text": text,
    }


def load_bible_pairs_shards(
    config: str,
    *,
    source_repo: str = DEFAULT_SOURCE_REPO,
    token: Optional[str] = None,
) -> Dict[str, List[Dict[str, str]]]:
    """Download `test`, `train`, and `dev` parquet shards for `config` from Hugging Face Hub."""
    cfg = assert_allowed_lang(config)
    from huggingface_hub import HfApi, hf_hub_download

    api = HfApi(token=token)
    revision = "main"
    repo_files = api.list_repo_files(repo_id=source_repo, repo_type="dataset")
    shards = discover_parquet_shards(repo_files, cfg)

    if not any(shards.values()):
        try:
            convert_files = api.list_repo_files(
                repo_id=source_repo,
                repo_type="dataset",
                revision="refs/convert/parquet",
            )
            convert_shards = discover_parquet_shards(convert_files, cfg)
            if any(convert_shards.values()):
                shards = convert_shards
                revision = "refs/convert/parquet"
        except Exception:
            pass

    out: Dict[str, List[Dict[str, str]]] = {"test": [], "train": [], "dev": []}
    if any(shards.values()):
        for split_name in ("test", "train", "dev"):
            row_idx = 0
            for rel_path in shards[split_name]:
                local_file = hf_hub_download(
                    repo_id=source_repo,
                    repo_type="dataset",
                    filename=rel_path,
                    revision=revision,
                    token=token,
                )
                for raw_row in _read_parquet_rows(Path(local_file)):
                    norm = normalize_bible_row(
                        raw_row,
                        config=cfg,
                        source_split=split_name,
                        row_idx=row_idx,
                    )
                    row_idx += 1
                    if norm is not None:
                        out[split_name].append(norm)
        return out

    # Fallback: use `datasets.load_dataset` if the upstream repo has no prebuilt parquet shards
    from datasets import load_dataset  # type: ignore

    ds_dict = load_dataset(source_repo, name=cfg, token=token)
    for raw_split, ds in ds_dict.items():
        mapped = _SPLIT_ALIASES.get(str(raw_split).lower())
        if mapped is None:
            continue
        for idx, raw_row in enumerate(ds):
            norm = normalize_bible_row(dict(raw_row), config=cfg, source_split=mapped, row_idx=idx)
            if norm is not None:
                out[mapped].append(norm)
    return out


def assert_zero_test_leakage(
    test_verses: Sequence[Dict[str, Any]],
    train_refs: Sequence[Dict[str, Any]],
) -> None:
    """Assert strict zero overlap between `test_verses` and `train_refs` across id/text/fra_v1/eng_v1."""
    test_ids: Set[str] = set()
    test_texts: Set[str] = set()
    test_fras: Set[str] = set()
    test_engs: Set[str] = set()

    for idx, item in enumerate(test_verses):
        rid = str(item.get("id") or "").strip()
        txt = _norm_key(item.get("text"))
        fra = _norm_key(item.get("fra_v1"))
        eng = _norm_key(item.get("eng_v1"))
        if not (rid and txt and fra and eng):
            raise ValueError(f"test_verses[{idx}] has empty required fields")
        if rid in test_ids or txt in test_texts or fra in test_fras or eng in test_engs:
            raise ValueError(f"Duplicate verse detected inside test_verses at index {idx}")
        test_ids.add(rid)
        test_texts.add(txt)
        test_fras.add(fra)
        test_engs.add(eng)

    train_ids: Set[str] = set()
    train_texts: Set[str] = set()
    for idx, item in enumerate(train_refs):
        rid = str(item.get("id") or "").strip()
        txt = _norm_key(item.get("text"))
        fra = _norm_key(item.get("fra_v1"))
        eng = _norm_key(item.get("eng_v1"))
        if not (rid and txt and fra and eng):
            raise ValueError(f"train_refs[{idx}] has empty required fields")
        if rid in test_ids or txt in test_texts or fra in test_fras or eng in test_engs:
            raise AssertionError(f"Test leakage detected at train_refs[{idx}] (id={rid})")
        if rid in train_ids or txt in train_texts:
            raise ValueError(f"Duplicate verse detected inside train_refs at index {idx}")
        train_ids.add(rid)
        train_texts.add(txt)


def _collect_unique_rows(
    rows: Sequence[Dict[str, str]],
    *,
    default_split: str,
    excluded_ids: Optional[Set[str]] = None,
    excluded_texts: Optional[Set[str]] = None,
    excluded_fras: Optional[Set[str]] = None,
    excluded_engs: Optional[Set[str]] = None,
) -> Tuple[List[Dict[str, str]], int]:
    """Stably sort, deduplicate, and filter rows against optional held-out exclusion sets."""
    sorted_rows = sorted(
        rows,
        key=lambda r: (
            str(r.get("source_split", "")),
            str(r.get("id", "")),
            str(r.get("eng_v1", "")),
            str(r.get("fra_v1", "")),
            str(r.get("text", "")),
        ),
    )
    seen_ids: Set[str] = set()
    seen_texts: Set[str] = set()
    seen_fras: Set[str] = set()
    seen_engs: Set[str] = set()
    clean: List[Dict[str, str]] = []
    filtered = 0

    for row in sorted_rows:
        rid = str(row.get("id") or "").strip()
        txt_k = _norm_key(row.get("text"))
        fra_k = _norm_key(row.get("fra_v1"))
        eng_k = _norm_key(row.get("eng_v1"))
        if not (rid and txt_k and fra_k and eng_k):
            continue
        if (
            (excluded_ids and rid in excluded_ids)
            or (excluded_texts and txt_k in excluded_texts)
            or (excluded_fras and fra_k in excluded_fras)
            or (excluded_engs and eng_k in excluded_engs)
        ):
            filtered += 1
            continue
        if rid in seen_ids or txt_k in seen_texts or fra_k in seen_fras or eng_k in seen_engs:
            continue
        seen_ids.add(rid)
        seen_texts.add(txt_k)
        seen_fras.add(fra_k)
        seen_engs.add(eng_k)
        clean.append(
            {
                "id": rid,
                "source_split": str(row.get("source_split") or default_split),
                "fra_v1": str(row["fra_v1"]),
                "eng_v1": str(row["eng_v1"]),
                "text": str(row["text"]),
            }
        )
    return clean, filtered


def select_disjoint_splits(
    config: str,
    *,
    test_rows: Sequence[Dict[str, str]],
    train_rows: Sequence[Dict[str, str]],
    dev_rows: Sequence[Dict[str, str]],
    seed: int = DEFAULT_SEED,
    num_test: int = DEFAULT_NUM_TEST,
    num_train_refs: int = DEFAULT_NUM_TRAIN_REFS,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, int]]:
    """Deterministically sample `num_test` held-out test verses and `num_train_refs` disjoint train/dev refs."""
    cfg = assert_allowed_lang(config)

    clean_test, _ = _collect_unique_rows(test_rows, default_split="test")
    if len(clean_test) < num_test:
        raise RuntimeError(
            f"[{cfg}] Insufficient clean held-out test examples: found {len(clean_test)}, need {num_test}"
        )

    rng_test = random.Random(f"{seed}:{cfg}:test")
    rng_test.shuffle(clean_test)
    selected_test = clean_test[:num_test]
    test_verses: List[Dict[str, Any]] = [
        {"verse_index": idx + 1, **item} for idx, item in enumerate(selected_test)
    ]

    held_ids = {item["id"] for item in selected_test}
    held_texts = {_norm_key(item["text"]) for item in selected_test}
    held_fras = {_norm_key(item["fra_v1"]) for item in selected_test}
    held_engs = {_norm_key(item["eng_v1"]) for item in selected_test}

    clean_refs, leakage_filtered = _collect_unique_rows(
        list(train_rows) + list(dev_rows),
        default_split="train",
        excluded_ids=held_ids,
        excluded_texts=held_texts,
        excluded_fras=held_fras,
        excluded_engs=held_engs,
    )
    if len(clean_refs) < num_train_refs:
        raise RuntimeError(
            f"[{cfg}] Insufficient disjoint train/dev reference examples: found {len(clean_refs)}, need {num_train_refs}"
        )

    rng_refs = random.Random(f"{seed}:{cfg}:train_refs")
    rng_refs.shuffle(clean_refs)
    selected_refs = clean_refs[:num_train_refs]
    train_refs: List[Dict[str, Any]] = [
        {"verse_index": idx + 1, **item} for idx, item in enumerate(selected_refs)
    ]

    assert_zero_test_leakage(test_verses, train_refs)
    counts = {
        "test_verses": len(test_verses),
        "train_refs": len(train_refs),
        "test_pool_size": len(clean_test),
        "train_dev_pool_size": len(clean_refs),
        "leakage_filtered_count": leakage_filtered,
    }
    return test_verses, train_refs, counts


def build_initial_state(
    *,
    repo_id: str = DEFAULT_TARGET_REPO,
    seed: int = DEFAULT_SEED,
    langs: Sequence[str] = ED6_LANGS,
    now_iso: Optional[str] = None,
) -> Dict[str, Any]:
    """Build initial Episode/Step-0 `state.json` matching the `/api/vol1-ed6/*` contract."""
    ts = now_iso or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ordered_langs = [assert_allowed_lang(code) for code in langs]
    languages_map: Dict[str, Dict[str, Any]] = {}

    for lang in ordered_langs:
        entry = resolve_crossref(lang)
        languages_map[lang] = {
            "lang": lang,
            "name": entry.name,
            "sebeni_code": entry.sebeni_group,
            "bible_pairs_config": entry.bible_pairs_config,
            "status": "ready",
            "current_step": None,
            "completed_steps": [],
            "next_step": STEP_ORDER[0],
            "baseline_ready": False,
            "rules_ready": False,
            "mutual_ready": False,
            "post_rule_ready": False,
            "pre_rule_scores": None,
            "post_rule_scores": None,
            "deltas": None,
            "hf_receipt": None,
            "split_path": f"splits/{lang}.json",
            "updated_at": ts,
        }

    return {
        "edition_id": "vol-01-no-06",
        "vol_issue": "VOL. I · NO. 6",
        "title": "Forward Grounding & Two-Agent Rule Induction across 9 Malian Languages",
        "orchestrator_model": ORCHESTRATOR_MODEL,
        "state_repo": repo_id,
        "seed": seed,
        "languages_order": ordered_langs,
        "active_lang": ordered_langs[0] if ordered_langs else "bam",
        "step_order": list(STEP_ORDER),
        "languages": languages_map,
        "updated_at": ts,
    }


def build_hf_dataset_card(repo_id: str, *, source_repo: str = DEFAULT_SOURCE_REPO, seed: int = DEFAULT_SEED) -> str:
    """Render the Hugging Face dataset card (`README.md`) for `s7d11/chronicles-vol1-ed6-rules`."""
    rows = []
    for lang in ED6_LANGS:
        entry = resolve_crossref(lang)
        rows.append(
            f"| `{entry.bible_pairs_config}` | `{entry.sebeni_group}` | {entry.name} | {entry.family} | 10 | 36 |"
        )
    table = "\n".join(rows)

    return f"""---
license: cc-by-4.0
task_categories:
  - translation
language:
  - bm
  - bmq
  - dts
  - ffm
  - kao
  - mwk
  - myk
  - spp
  - taq
tags:
  - mali
  - sebeni-chronicle
  - bible-pairs
  - rule-induction
  - forward-grounding
---

# The Sebeni Chronicle · Vol. I, Edition No. 6: Linguistic Rule Induction & Grounding

Dataset & live state repository (`{repo_id}`) for **Vol. I · Edition No. 6** of *The Sebeni Chronicle*.

## Grounding & Anti-Leakage Contract

- **Source Parallel Corpus**: [`{source_repo}`](https://huggingface.co/datasets/{source_repo})
- **Deterministic Seed**: `{seed}`
- **Per-Language Split**: `10` held-out `test_verses` (`fra_v1`, `eng_v1`, `text`) + `36` strictly disjoint `train_refs` from `train`/`dev` shards (verified zero overlap on ID, normalized target `text`, `fra_v1`, and `eng_v1`).
- **Excluded Non-Sebeni Codes**: `bbo`, `box`, `mos` are strictly excluded.

## Canonical 9 Overlapping Malian Languages

| `bible-pairs` Config | Sebeni Group | Language | Family | Held-Out Test | Disjoint Train Refs |
| --- | --- | --- | --- | ---: | ---: |
{table}

## Repository Layout

- `splits/<lang>.json` — 10 held-out test verses, 36 disjoint train/dev references, and read-only Sebeni orthography stats.
- `splits/manifest.json` — SHA-256 checksums, language cross-reference, and anti-leakage verification summary.
- `state.json` — Live progression state across the 7 granular steps (`baseline_a` -> `post_rule_b`).
- `rules/<lang>/rules.json` & `rules/<lang>/rules.md` — Two-agent induced orthographic/morphosyntactic rulebooks.
- `scores/<lang>.json` & `events.jsonl` — Before-vs-after BLEU-1..4, Chen-Cherry smoothed BLEU-4, chrF, chrF++, TER, length ratio, and event log.

## Attribution

Built by **s7d11** with **Antigravity Team**, **Adaption Labs**, **NVIDIA Build**, and **`{ORCHESTRATOR_MODEL}`**.
"""


def stage_seed_bundle(
    out_dir: Path,
    *,
    shard_loader: Optional[Callable[[str], Dict[str, List[Dict[str, str]]]]] = None,
    source_repo: str = DEFAULT_SOURCE_REPO,
    target_repo: str = DEFAULT_TARGET_REPO,
    seed: int = DEFAULT_SEED,
    num_test: int = DEFAULT_NUM_TEST,
    num_train_refs: int = DEFAULT_NUM_TRAIN_REFS,
    include_sebeni_stats: bool = True,
    sebeni_root: Optional[Path] = None,
    token: Optional[str] = None,
    now_iso: Optional[str] = None,
) -> Dict[str, Any]:
    """Build and write `README.md`, `splits/<lang>.json`, `splits/manifest.json`, and `state.json` locally."""
    ts = now_iso or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    loader = shard_loader or (
        lambda cfg: load_bible_pairs_shards(cfg, source_repo=source_repo, token=token)
    )

    manifest_langs: Dict[str, Dict[str, Any]] = {}
    for lang in ED6_LANGS:
        entry = resolve_crossref(lang)
        shards = loader(lang)
        test_verses, train_refs, counts = select_disjoint_splits(
            lang,
            test_rows=shards.get("test") or [],
            train_rows=shards.get("train") or [],
            dev_rows=shards.get("dev") or [],
            seed=seed,
            num_test=num_test,
            num_train_refs=num_train_refs,
        )

        if include_sebeni_stats:
            ortho_stats = collect_sebeni_orthography_stats(lang, sebeni_root=sebeni_root)
        else:
            ortho_stats = {
                "lang": entry.bible_pairs_config,
                "sebeni_code": entry.sebeni_group,
                "writing_systems": list(entry.writing_systems),
                "available": False,
            }

        split_payload: Dict[str, Any] = {
            "edition_id": "vol-01-no-06",
            "lang": entry.bible_pairs_config,
            "name": entry.name,
            "sebeni_code": entry.sebeni_group,
            "bible_pairs_config": entry.bible_pairs_config,
            "source_dataset": source_repo,
            "seed": seed,
            "generated_at": ts,
            "counts": counts,
            "zero_leakage_verified": True,
            "orthography_stats": ortho_stats,
            "test_verses": test_verses,
            "train_refs": train_refs,
        }
        split_rel = f"splits/{lang}.json"
        raw_bytes = _write_json(out_path / split_rel, split_payload)

        manifest_langs[lang] = {
            "lang": entry.bible_pairs_config,
            "name": entry.name,
            "sebeni_code": entry.sebeni_group,
            "bible_pairs_config": entry.bible_pairs_config,
            "family": entry.family,
            "split_path": split_rel,
            "sha256": _sha256_bytes(raw_bytes),
            "test_verses": counts["test_verses"],
            "train_refs": counts["train_refs"],
            "test_pool_size": counts["test_pool_size"],
            "train_dev_pool_size": counts["train_dev_pool_size"],
            "leakage_filtered_count": counts["leakage_filtered_count"],
            "orthography_stats": ortho_stats,
        }

    manifest_payload: Dict[str, Any] = {
        "edition_id": "vol-01-no-06",
        "state_repo": target_repo,
        "source_dataset": source_repo,
        "seed": seed,
        "test_count_per_lang": num_test,
        "train_ref_count_per_lang": num_train_refs,
        "excluded_non_sebeni": sorted(EXCLUDED_NON_SEBENI),
        "languages_order": list(ED6_LANGS),
        "zero_leakage_verified": True,
        "generated_at": ts,
        "languages": manifest_langs,
    }
    _write_json(out_path / "splits" / "manifest.json", manifest_payload)

    state_payload = build_initial_state(repo_id=target_repo, seed=seed, langs=ED6_LANGS, now_iso=ts)
    _write_json(out_path / "state.json", state_payload)
    _write_text(out_path / "README.md", build_hf_dataset_card(target_repo, source_repo=source_repo, seed=seed))

    return {
        "out_dir": str(out_path),
        "manifest": manifest_payload,
        "state": state_payload,
    }


def export_to_huggingface(
    *,
    source_repo: str = DEFAULT_SOURCE_REPO,
    target_repo: str = DEFAULT_TARGET_REPO,
    seed: int = DEFAULT_SEED,
    num_test: int = DEFAULT_NUM_TEST,
    num_train_refs: int = DEFAULT_NUM_TRAIN_REFS,
    include_sebeni_stats: bool = True,
    sebeni_root: Optional[Path] = None,
    out_dir: Optional[Path] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Download shards, build deterministic splits, and push seed bundle to Hugging Face Hub."""
    token: Optional[str] = None
    if not dry_run:
        token = load_hf_token()
    else:
        try:
            token = load_hf_token()
        except RuntimeError:
            token = None

    def _run_in_dir(stage_path: Path) -> Dict[str, Any]:
        result = stage_seed_bundle(
            stage_path,
            source_repo=source_repo,
            target_repo=target_repo,
            seed=seed,
            num_test=num_test,
            num_train_refs=num_train_refs,
            include_sebeni_stats=include_sebeni_stats,
            sebeni_root=sebeni_root,
            token=token,
        )
        if not dry_run:
            from huggingface_hub import HfApi

            api = HfApi(token=token)
            api.create_repo(repo_id=target_repo, repo_type="dataset", exist_ok=True, private=False)
            commit_info = api.upload_folder(
                repo_id=target_repo,
                repo_type="dataset",
                folder_path=str(stage_path),
                commit_message=f"Seed Vol. I Ed. 6 splits (seed={seed}, 9 langs x 10 test / 36 train_refs) and initial state.json",
            )
            result["repo_url"] = f"https://huggingface.co/datasets/{target_repo}"
            result["commit_url"] = getattr(commit_info, "commit_url", None) or result["repo_url"]
        return result

    if out_dir is not None:
        return _run_in_dir(Path(out_dir))

    with tempfile.TemporaryDirectory(prefix="ed6_hf_seed_") as tmp:
        return _run_in_dir(Path(tmp))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python3 -m grounding_lab.export_hf_seed",
        description="Seed s7d11/chronicles-vol1-ed6-rules on Hugging Face from YazoPi/bible-pairs.",
    )
    parser.add_argument("--source-repo", default=DEFAULT_SOURCE_REPO)
    parser.add_argument("--repo-id", default=DEFAULT_TARGET_REPO)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--num-test", type=int, default=DEFAULT_NUM_TEST)
    parser.add_argument("--num-train-refs", type=int, default=DEFAULT_NUM_TRAIN_REFS)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--no-sebeni-stats", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    res = export_to_huggingface(
        source_repo=args.source_repo,
        target_repo=args.repo_id,
        seed=args.seed,
        num_test=args.num_test,
        num_train_refs=args.num_train_refs,
        include_sebeni_stats=not args.no_sebeni_stats,
        out_dir=args.out_dir,
        dry_run=args.dry_run,
    )
    langs_summary = res["manifest"]["languages"]
    print(
        f"[ed6-grounding] Staged {len(langs_summary)} languages (seed={args.seed}, "
        f"{args.num_test} test / {args.num_train_refs} train_refs each, zero_leakage=True)"
    )
    if args.dry_run:
        print(f"[ed6-grounding] Dry run complete -> {res['out_dir']}")
    else:
        print(f"[ed6-grounding] Pushed HF seed bundle -> {res.get('repo_url')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
