"""Incremental & Final Hugging Face Hub Archival for Vol. I · Edition No. 10.

Archives all 13 MALI13 books (`books/<lang>.md`, `books/<lang>.pages.jsonl`),
strictly-typed Dataset Viewer splits (`books_pages`, `sentence_telemetry`,
`language_progress`, `empirical_summary`), empirical analysis reports, and a
complete Dataset Card (`README.md`) to `s7d11/chronicles-edition10-library`.
"""

from __future__ import annotations

import json
import os
import random
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from bulon_lab.analysis import run_empirical_analysis
from bulon_lab.config import ED10_HF_REPO, LANGUAGE_SPECS, MALI13_LANGS, PAGES_PER_BOOK, TOTAL_TARGET_PAGES
from bulon_lab.store import BulonStore, atomic_write_json, utc_now_iso


def render_ed10_hf_card(
    counts: Dict[str, int],
    *,
    repo_id: str = ED10_HF_REPO,
    total_pages: int = 0,
    final_seal: bool = False,
) -> str:
    """Render Hugging Face Dataset Card (`README.md`) with Dataset Viewer `configs:`."""
    chronicle_url = "https://s7d11.github.io/chronicles/"
    github_url = "https://github.com/s7d11/chronicles"
    status_badge = (
        f"Sealed Complete ({total_pages:,} / {TOTAL_TARGET_PAGES:,} pages)"
        if final_seal
        else f"Live Checkpoint ({total_pages:,} / {TOTAL_TARGET_PAGES:,} pages)"
    )
    return f"""---
pretty_name: "The Sebeni Chronicle — Vol. I · Edition No. 10 (Closing Finale): The Great Bùlon Scriptorium"
license: mit
language:
  - multilingual
  - bm
  - ff
  - ar
task_categories:
  - text-generation
  - other
tags:
  - mali
  - african-languages
  - mali13
  - computational-linguistics
  - morphotactics
  - zero-hallucination
  - multi-agent
  - sebeni-chronicle
configs:
  - config_name: books_pages
    default: true
    data_files:
      - split: train
        path: viewer_data/books_pages.jsonl
  - config_name: sentence_telemetry
    data_files:
      - split: train
        path: viewer_data/sentence_telemetry.jsonl
  - config_name: language_progress
    data_files:
      - split: train
        path: viewer_data/language_progress.jsonl
  - config_name: empirical_summary
    data_files:
      - split: train
        path: viewer_data/empirical_summary.jsonl
---

# The Sebeni Chronicle — Vol. I · Edition No. 10 (Closing Finale): The Great Bùlon Scriptorium

> **Archive Status:** {status_badge}  
> - **Chronicle Front Page:** [{chronicle_url}]({chronicle_url})
> - **Edition No. 10 Closing Dispatch:** [{chronicle_url}editions/vol-01-no-10/]({chronicle_url}editions/vol-01-no-10/)
> - **Three.js Great Bùlon Hall:** [{chronicle_url}editions/vol-01-no-10/bulon.html]({chronicle_url}editions/vol-01-no-10/bulon.html)
> - **Source Repository:** [{github_url}]({github_url})

## About This Corpus

**Vol. I · Edition No. 10 (Closing Finale)** authors **13 separate 20-page multi-domain books** (`260` verified pages across all 13 Malian national languages, `MALI13`: `bam`, `bmq`, `boz`, `dtm`, `ful`, `kao`, `mey`, `mku`, `myk`, `ses`, `snk`, `spp`, `taq`; 1 full page for every chapter across all 20 chapters).

Every book follows a locked **5-Domain Blueprint (`8 / 3 / 3 / 3 / 3` chapters)**:
- **Part I — Sahelian Speculative Sci-Fi (40% · 8 pages · Chapters 1–8):** *The Iron Meridian of the Niger*
- **Part II — Ecology, Hydrology & Agronomic Engineering (15% · 3 pages · Chapters 9–11)**
- **Part III — Civic Jurisprudence & Oral Governance (15% · 3 pages · Chapters 12–14)**
- **Part IV — Community Medicine & Public Health (15% · 3 pages · Chapters 15–17)**
- **Part V — Algorithmic Thinking & Applied Crafts (15% · 3 pages · Chapters 18–20)**

Every sentence passes a **6-Gate Deterministic `sebeni` Harness**:
1. **DNAFLA NFC & Homoglyph Hygiene**
2. **Strict `DabaX(strict_parse=True)`** (`>= 90%` attested baseline lexicon + strictly `< 10%` deterministic `[DEDUCED]` pattern coinage + locked Story-Bible `[PROPER]` whitelist + `0%` ungrounded hallucinations)
3. **Previous-Sentence Continuity, Anti-Loop Ceiling (`<= 0.55`), & `CONFUSABLE_PEERS` Drift Guard**
4. **Targeted Repair Loop (`<= 3` retries with `DabaX` failure traces)**
5. **Formal `MER`/`MCS`/`UWEC` & Edition No. 5 Byte/Diacritic Efficiency Telemetry**
6. **Cryptographic SHA-256 Page Chain**

## Dataset Viewer Configurations

| Config | Rows | Description |
| --- | ---: | --- |
| `books_pages` *(default)* | {counts['books_pages']} | Sealed page-level texts across all 13 MALI13 books with SHA-256 chain hashes, ratios, and model provenance. |
| `sentence_telemetry` | {counts['sentence_telemetry']} | Sentence-level `DabaX` audit metrics, `[DEDUCED]` derivations, `MER`/`MCS`/`UWEC` deltas, and byte efficiency. |
| `language_progress` | {counts['language_progress']} | Per-language book progress across all 13 MALI13 languages (`X / 20` pages). |
| `empirical_summary` | {counts['empirical_summary']} | Per-language empirical linguistic efficiency, MTLD/MATTR, anti-drift $D_{{JS}}$, and Ed. 5 byte metrics. |

## Standalone Markdown Books

Assembled human-readable Markdown manuscripts are archived under `books/<lang>.md` (`books/bam.md` through `books/taq.md`) alongside raw append-only `books/<lang>.pages.jsonl`.

## Credits

- **Antigravity Team** ([Google Antigravity for Science](https://antigravity.google/use-cases/science/))
- **Adaption Labs** ([docs.adaptionlabs.ai](https://docs.adaptionlabs.ai/))
- **NVIDIA Build** ([build.nvidia.com](https://build.nvidia.com/))
- **`Gemini 4 Neon-High-Orchestrator`**

## Citation (BibTeX)

```bibtex
@misc{{s7d11_sebeni_chronicle_vol1_ed10_2026,
  author       = {{s7d11}},
  title        = {{The Sebeni Chronicle, Vol. I · Edition No. 10 (Closing Finale): The Great Bùlon Scriptorium — 13 Zero-Hallucination 20-Page Books Across MALI13}},
  year         = {{2026}},
  howpublished = {{\\url{{{chronicle_url}editions/vol-01-no-10/}}}},
  note         = {{Dataset: \\url{{https://huggingface.co/datasets/{repo_id}}}}}
}}
```
"""


def _dump_jsonl(path: Path, rows: List[Dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(rows)


def build_ed10_hf_bundle(
    store: BulonStore,
    stage_dir: Path,
    *,
    repo_id: str = ED10_HF_REPO,
    final_seal: bool = False,
    empirical_report: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Stage `books/`, `viewer_data/`, `site_data/`, `reports/`, and `README.md` under `stage_dir`."""
    stage = Path(stage_dir)
    books_dst = stage / "books"
    viewer_dst = stage / "viewer_data"
    site_dst = stage / "site_data"
    reports_dst = stage / "reports"
    books_dst.mkdir(parents=True, exist_ok=True)
    viewer_dst.mkdir(parents=True, exist_ok=True)
    site_dst.mkdir(parents=True, exist_ok=True)
    reports_dst.mkdir(parents=True, exist_ok=True)

    snapshot = store.build_state_snapshot(
        mode="sealed_on_hf" if final_seal else None,
        include_sample_pages=2,
    )
    atomic_write_json(site_dst / "edition10_snapshot.json", snapshot, indent=2)

    empirical = empirical_report
    if empirical is None:
        empirical = run_empirical_analysis(
            store,
            mode="sealed_campaign" if final_seal else "verified_baseline",
            out_json_path=site_dst / "edition10_empirical.json",
            out_md_path=reports_dst / "vol1_ed10_empirical_analysis.md",
        )
    else:
        atomic_write_json(site_dst / "edition10_empirical.json", empirical, indent=2)

    page_rows: List[Dict[str, Any]] = []
    sent_rows: List[Dict[str, Any]] = []
    prog_rows: List[Dict[str, Any]] = []
    emp_rows: List[Dict[str, Any]] = []

    for lang in MALI13_LANGS:
        spec = LANGUAGE_SPECS[lang]
        jsonl_src = store.pages_jsonl_path(lang)
        md_src = store.book_md_path(lang)
        if jsonl_src.is_file():
            shutil.copy2(jsonl_src, books_dst / f"{lang}.pages.jsonl")
        if md_src.is_file():
            shutil.copy2(md_src, books_dst / f"{lang}.md")

        desk = snapshot["desks"][lang]
        prog_rows.append(
            {
                "lang": lang,
                "name": spec.name,
                "native_name": spec.native_name,
                "family": spec.family,
                "subfamily": spec.subfamily,
                "pages_sealed": int(desk["pages_sealed"]),
                "target_pages": PAGES_PER_BOOK,
                "completion_pct": float(desk["completion_pct"]),
                "words_sealed": int(desk["words_sealed"]),
                "sentences_sealed": int(desk["sentences_sealed"]),
                "attested_ratio": float(desk["attested_ratio"]),
                "deduced_ratio": float(desk["deduced_ratio"]),
                "proper_ratio": float(desk["proper_ratio"]),
                "first_pass_rate": float(desk["first_pass_rate"]),
                "repairs_count": int(desk["repairs_count"]),
                "last_page_hash": str(desk["last_page_hash"]),
            }
        )

        for rec in store.load_pages(lang):
            bt = rec.get("byte_telemetry") or {}
            page_rows.append(
                {
                    "lang": lang,
                    "chapter": int(rec.get("chapter", 1)),
                    "page_num": int(rec.get("page_num", 1)),
                    "domain_id": str(rec.get("domain_id") or "scifi"),
                    "text": str(rec.get("text") or ""),
                    "word_count": int(rec.get("word_count", 0)),
                    "sentence_count": int(rec.get("sentence_count", len(rec.get("sentences") or []))),
                    "attested_ratio": float(rec.get("attested_ratio", 1.0)),
                    "deduced_ratio": float(rec.get("deduced_ratio", 0.0)),
                    "proper_ratio": float(rec.get("proper_ratio", 0.0)),
                    "repairs_count": int(rec.get("repairs_count", 0)),
                    "bytes_per_word": float(bt.get("bytes_per_word", 0.0)),
                    "nfc_nfd_penalty": float(bt.get("nfc_nfd_penalty", 0.0)),
                    "model_id": str(rec.get("model_id") or "none"),
                    "provider": str(rec.get("provider") or "none"),
                    "prev_hash": str(rec.get("prev_hash") or ""),
                    "page_hash": str(rec.get("page_hash") or ""),
                    "sealed_at": str(rec.get("sealed_at") or ""),
                }
            )
            for s_idx, s in enumerate(rec.get("sentences") or [], start=1):
                rt = s.get("repair_telemetry") or {}
                sbt = s.get("byte_telemetry") or {}
                deduced_rules = [
                    str(t.get("deduction_rule"))
                    for t in (s.get("tokens") or [])
                    if t.get("classification") == "DEDUCED" and t.get("deduction_rule")
                ]
                sent_rows.append(
                    {
                        "lang": lang,
                        "chapter": int(rec.get("chapter", 1)),
                        "page_num": int(rec.get("page_num", 1)),
                        "domain_id": str(rec.get("domain_id") or "scifi"),
                        "sentence_idx": s_idx,
                        "text": str(s.get("normalized_text") or s.get("text") or ""),
                        "attested_ratio": float(s.get("attested_ratio", 1.0)),
                        "deduced_ratio": float(s.get("deduced_ratio", 0.0)),
                        "proper_ratio": float(s.get("proper_ratio", 0.0)),
                        "morpheme_density": float(s.get("morpheme_density", 1.0)),
                        "continuity_overlap": float(s.get("continuity_overlap", 0.0)),
                        "max_repetition_sim": float(s.get("max_repetition_sim", 0.0)),
                        "deduction_rules": "; ".join(deduced_rules),
                        "mer": float(rt.get("mer", 0.0)) if isinstance(rt, dict) else 0.0,
                        "mcs": float(rt.get("mcs", 1.0)) if isinstance(rt, dict) else 1.0,
                        "uwec_delta": float(rt.get("uwec_delta", 0.0)) if isinstance(rt, dict) else 0.0,
                        "bytes_per_word": float(sbt.get("bytes_per_word", 0.0)),
                    }
                )

    for row in empirical.get("per_language") or []:
        emp_rows.append(
            {
                "lang": str(row["lang"]),
                "name": str(row["name"]),
                "family": str(row["family"]),
                "pages": int(row["pages"]),
                "words": int(row["words"]),
                "attested_ratio": float(row["attested_ratio"]),
                "deduced_ratio": float(row["deduced_ratio"]),
                "first_pass_rate": float(row["first_pass_rate"]),
                "mean_retries": float(row["mean_retries"]),
                "mtld": float(row["mtld"]),
                "mattr": float(row["mattr"]),
                "morpheme_djs": float(row["morpheme_djs"]),
                "peer_drift_events": int(row["peer_drift_events"]),
                "bytes_per_word": float(row["bytes_per_word"]),
                "nfc_nfd_penalty": float(row["nfc_nfd_penalty"]),
                "bolmo_patch_ratio": float(row["bolmo_patch_ratio"]),
            }
        )

    counts = {
        "books_pages": _dump_jsonl(viewer_dst / "books_pages.jsonl", page_rows),
        "sentence_telemetry": _dump_jsonl(viewer_dst / "sentence_telemetry.jsonl", sent_rows),
        "language_progress": _dump_jsonl(viewer_dst / "language_progress.jsonl", prog_rows),
        "empirical_summary": _dump_jsonl(viewer_dst / "empirical_summary.jsonl", emp_rows),
    }

    total_pages = int(snapshot["progress"]["total_pages"])
    card_md = render_ed10_hf_card(
        counts,
        repo_id=repo_id,
        total_pages=total_pages,
        final_seal=final_seal,
    )
    (stage / "README.md").write_text(card_md, encoding="utf-8")

    return {
        "repo_id": repo_id,
        "total_pages": total_pages,
        "final_seal": final_seal,
        "counts": counts,
        "staged_at": utc_now_iso(),
    }


def _upload_folder_with_retry(
    api: Any,
    *,
    repo_id: str,
    folder_path: str,
    commit_message: str,
    attempts: int = 4,
) -> None:
    last_exc: Optional[Exception] = None
    for attempt in range(attempts):
        try:
            api.upload_folder(
                repo_id=repo_id,
                repo_type="dataset",
                folder_path=folder_path,
                commit_message=commit_message,
            )
            return
        except Exception as exc:
            last_exc = exc
            if attempt + 1 >= attempts:
                break
            time.sleep(min(15.0, (2.0 ** attempt) + random.uniform(0.2, 1.2)))
    assert last_exc is not None
    raise last_exc


def sync_ed10_to_hf(
    store: BulonStore,
    *,
    repo_id: str = ED10_HF_REPO,
    token: Optional[str] = None,
    final_seal: bool = False,
    api: Optional[Any] = None,
    empirical_report: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build staged bundle and upload to Hugging Face Hub (`s7d11/chronicles-edition10-library`)."""
    if os.environ.get("BULON_HF_SYNC", "1").strip() == "0" and api is None:
        return {"ok": False, "skipped": True, "reason": "BULON_HF_SYNC=0", "repo_id": repo_id}

    resolved_token = (
        token
        if token is not None
        else (os.environ.get("HF_KEY") or os.environ.get("HF_TOKEN") or "")
    ).strip()

    if api is None and not resolved_token:
        return {"ok": False, "skipped": True, "reason": "missing_hf_token", "repo_id": repo_id}

    if api is None:
        from huggingface_hub import HfApi

        api = HfApi(token=resolved_token)

    api.create_repo(repo_id=repo_id, repo_type="dataset", private=False, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        bundle_meta = build_ed10_hf_bundle(
            store,
            stage,
            repo_id=repo_id,
            final_seal=final_seal,
            empirical_report=empirical_report,
        )
        tag = "Final seal" if final_seal else "Incremental checkpoint"
        msg = (
            f"Edition 10 Great Bulon {tag}: "
            f"{bundle_meta['total_pages']}/{TOTAL_TARGET_PAGES} verified pages"
        )
        _upload_folder_with_retry(
            api,
            repo_id=repo_id,
            folder_path=str(stage),
            commit_message=msg,
        )
        return {
            "ok": True,
            "skipped": False,
            "repo_id": repo_id,
            "total_pages": bundle_meta["total_pages"],
            "final_seal": final_seal,
            "counts": bundle_meta["counts"],
            "synced_at": utc_now_iso(),
        }
