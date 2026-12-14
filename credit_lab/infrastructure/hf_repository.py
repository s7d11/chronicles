"""Zero-Local-Disk Hugging Face Dataset Streaming Repository Adapter for Vol. II, No. 4.

Streams all 10,000 training records, 5,000 held-out consensus benchmark records,
scorecard benchmarks, 12-cycle graduation trajectories, live 6-agent Credit Committee
dossiers, Lean 4.36.0 proof receipts, and the auto-generated STUDY_ARTICLE.md directly
from io.BytesIO buffers to Hugging Face Datasets (HF_XET_CHUNK_CACHE_SIZE_BYTES=0).
"""

from __future__ import annotations

import io
import json
import os
import time
from typing import Dict, Iterable, Mapping, Optional, Sequence

from huggingface_hub import CommitOperationAdd, HfApi

from credit_lab import HF_REPO_ID, SCHEMA_VERSION

os.environ.setdefault("HF_XET_CHUNK_CACHE_SIZE_BYTES", "0")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")


def flatten_record_for_hf_viewer(record: Mapping[str, object]) -> Dict[str, object]:
    """Serialize nested dicts/lists as *_json strings so HF Dataset Viewer Arrow inference never fails."""
    flat: Dict[str, object] = {"schema_version": SCHEMA_VERSION}
    for key, val in record.items():
        if isinstance(val, (dict, list, tuple)):
            flat[f"{key}_json"] = json.dumps(val, ensure_ascii=False)
        elif val is None:
            flat[key] = ""
        else:
            flat[key] = val
    return flat


def encode_jsonl_bytes(records: Iterable[Mapping[str, object]]) -> bytes:
    lines = [
        json.dumps(flatten_record_for_hf_viewer(rec), ensure_ascii=False)
        for rec in records
    ]
    return ("\n".join(lines) + "\n").encode("utf-8")


def build_hf_dataset_card_markdown(summary_stats: Mapping[str, object]) -> bytes:
    """Build HF Dataset Viewer YAML frontmatter + Markdown documentation."""
    card = f"""---
license: cc-by-4.0
language:
  - en
  - fr
tags:
  - mali
  - waemu
  - credit-scoring
  - alternative-data
  - agentic-ai
  - revolving-credit
  - lean4
configs:
  - config_name: synthetic_cohort_10k
    data_files:
      - split: train
        path: viewer_data/synthetic_cohort_10k.jsonl
  - config_name: consensus_benchmark_5k
    data_files:
      - split: test
        path: viewer_data/consensus_benchmark_5k.jsonl
  - config_name: scorecard_benchmarks
    data_files:
      - split: train
        path: viewer_data/scorecard_benchmarks.jsonl
  - config_name: graduation_trajectories
    data_files:
      - split: train
        path: viewer_data/graduation_trajectories.jsonl
  - config_name: agentic_dossiers
    data_files:
      - split: train
        path: viewer_data/agentic_dossiers.jsonl
  - config_name: lean_proofs
    data_files:
      - split: train
        path: viewer_data/lean_proofs.jsonl
---

# The Sebeni Chronicle — Vol. II, Edition No. 4 (`{HF_REPO_ID}`)

**The Credit-Invisible Ledger: Agentic Zero-History Credit Underwriting & Revolving Card Architecture for Mali.**

- **Schema Version**: `{SCHEMA_VERSION}`
- **Synthetic Benchmark Scale**: `10,000` training/calibration thin-file applicants (`seed=20260601`) + `5,000` strictly held-out consensus efficiency benchmark dossiers (`seed=20260602`) across 6 Malian demographic archetypes.
- **Regulatory Grounding**: BCEAO / UMOA Decision No. 19 (14.0% Bank TEG / 24.0% SFD TEG, effective June 1, 2026), BIC-UEMOA, PI-SPI, GIM-UEMOA, APDP Law n°2013-015, IFRS 9 ECL, Basel II/III 75% retail RW.
- **Formal Proofs**: 8 machine-checked Lean 4.36.0 theorems (`0 sorry`, `0 custom axioms`).
- **Full Study Monograph**: See [`STUDY_ARTICLE.md`](./STUDY_ARTICLE.md) in this repository.
- **Summary**: `{json.dumps(dict(summary_stats), ensure_ascii=False)}`
"""
    return card.encode("utf-8")


class CreditHfStreamingRepository:
    """Streams all JSONL shards + README + STUDY_ARTICLE.md directly from RAM to Hugging Face."""

    def __init__(self, repo_id: str = HF_REPO_ID, token: Optional[str] = None):
        self.repo_id = repo_id
        self.token = (token or os.environ.get("HF_KEY") or os.environ.get("HF_TOKEN") or "").strip()

    def push_bundle(
        self,
        *,
        shards: Mapping[str, bytes],
        commit_message: str,
    ) -> Dict[str, object]:
        if not self.token:
            return {
                "pushed": False,
                "repo_id": self.repo_id,
                "reason": "missing_hf_token",
                "files": sorted(shards.keys()),
            }
        api = HfApi(token=self.token)
        api.create_repo(repo_id=self.repo_id, repo_type="dataset", exist_ok=True, private=False)
        ops = [
            CommitOperationAdd(path_in_repo=path, path_or_fileobj=io.BytesIO(payload))
            for path, payload in shards.items()
        ]
        t0 = time.monotonic()
        info = api.create_commit(
            repo_id=self.repo_id,
            repo_type="dataset",
            operations=ops,
            commit_message=commit_message,
        )
        elapsed_s = round(time.monotonic() - t0, 2)
        return {
            "pushed": True,
            "repo_id": self.repo_id,
            "repo_url": f"https://huggingface.co/datasets/{self.repo_id}",
            "commit_oid": getattr(info, "oid", ""),
            "files": sorted(shards.keys()),
            "total_bytes": sum(len(v) for v in shards.values()),
            "elapsed_seconds": elapsed_s,
        }
