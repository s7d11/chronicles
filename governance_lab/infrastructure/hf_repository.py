"""Zero-Local-Disk Hugging Face Dataset Streaming Repository Adapter.

Pushes all crawled official metadata, 60-indicator annual panels, 5-model diagnostics,
3-round Delphi records, and Lean 4.36.0 proof receipts straight from io.BytesIO buffers
to Hugging Face Datasets (HF_XET_CHUNK_CACHE_SIZE_BYTES=0 -> 0 bytes cached locally).
"""

from __future__ import annotations

import io
import json
import os
import time
from typing import Dict, Iterable, Mapping, Optional, Sequence

from huggingface_hub import CommitOperationAdd, HfApi

from governance_lab import HF_REPO_ID, SCHEMA_VERSION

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
  - fr
  - en
tags:
  - mali
  - governance
  - public-debt
  - employment
  - extractive-industries
  - delphi-panel
  - lean4
configs:
  - config_name: macro_panel_60
    data_files:
      - split: train
        path: viewer_data/macro_panel_60.jsonl
  - config_name: official_documents
    data_files:
      - split: train
        path: viewer_data/official_documents.jsonl
  - config_name: source_receipts
    data_files:
      - split: train
        path: viewer_data/source_receipts.jsonl
  - config_name: delphi_rounds
    data_files:
      - split: train
        path: viewer_data/delphi_rounds.jsonl
  - config_name: lean_proofs
    data_files:
      - split: train
        path: viewer_data/lean_proofs.jsonl
---

# The Sebeni Chronicle — Vol. II, Edition No. 3 (`{HF_REPO_ID}`)

**Proper Governance, Live Sovereign Debt, Employment/Youth-NEET, Extractive Sovereignty & Human Development in Mali (`2010–2026`).**

- **Schema Version**: `{SCHEMA_VERSION}`
- **Official Malian Portals Streamed (`verify=True`, Zero Local Disk)**: BVG Mali, SGG / Journal Officiel, ITIE Mali, ARMDS, OCLEI, INSTAT Mali (NADA), DGB Open Budget, MEF/DNDP Public Debt, BCEAO, ONEF, ANPE/MENEFP.
- **Multilateral Benchmarks**: World Bank (`GOV_WGI_*`, WDI, IDS Debt, ILOSTAT), IMF WEO `2025-04` (via DBnomics), UNDP `HDR25`.
- **Summary**: `{json.dumps(dict(summary_stats), ensure_ascii=False)}`
"""
    return card.encode("utf-8")


class HuggingFaceStreamingRepository:
    """Commits in-memory BytesIO shards atomically to Hugging Face Datasets with capped backoff."""

    def __init__(self, repo_id: str = HF_REPO_ID, token: Optional[str] = None):
        self.repo_id = repo_id
        self.token = (token if token is not None else (os.environ.get("HF_KEY") or os.environ.get("HF_TOKEN") or "")).strip()

    def commit_in_memory_files(
        self,
        files_by_repo_path: Mapping[str, bytes],
        commit_message: str,
    ) -> Dict[str, object]:
        if not self.token:
            return {"uploaded": False, "reason": "missing_hf_token", "repo_id": self.repo_id}

        api = HfApi(token=self.token)
        backoffs = (3.0, 10.0, 25.0)
        last_err = ""

        for attempt, delay in enumerate(backoffs):
            try:
                api.create_repo(repo_id=self.repo_id, repo_type="dataset", private=False, exist_ok=True)
                operations = [
                    CommitOperationAdd(
                        path_in_repo=repo_path,
                        path_or_fileobj=io.BytesIO(raw_bytes),
                    )
                    for repo_path, raw_bytes in files_by_repo_path.items()
                ]
                commit_info = api.create_commit(
                    repo_id=self.repo_id,
                    repo_type="dataset",
                    operations=operations,
                    commit_message=commit_message,
                )
                return {
                    "uploaded": True,
                    "repo_id": self.repo_id,
                    "commit_url": str(getattr(commit_info, "commit_url", "")),
                    "oid": str(getattr(commit_info, "oid", "")),
                    "files_committed": list(files_by_repo_path.keys()),
                    "total_bytes": sum(len(b) for b in files_by_repo_path.values()),
                }
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {str(exc)[:180]}"
                if attempt < len(backoffs) - 1:
                    time.sleep(delay)

        return {"uploaded": False, "reason": last_err, "repo_id": self.repo_id}
