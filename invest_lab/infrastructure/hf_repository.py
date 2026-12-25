"""Zero-Local-Disk Hugging Face Dataset Streaming Repository Adapter for Vol. II, No. 5.

Streams all Mali corporate entities, live BRVM equities, 24 EOM sovereign bonds,
citizen investment benchmark scenarios, 6-agent evaluations, live source receipts,
README.md Dataset Card, and STUDY_ARTICLE.md directly from io.BytesIO buffers to
Hugging Face Datasets (`s7d11/chronicles-vol2-ed5-bamako-terminal`) with
HF_XET_CHUNK_CACHE_SIZE_BYTES=0.
"""

from __future__ import annotations

import io
import json
import os
import time
from typing import Dict, Iterable, Mapping, Optional, Sequence

from huggingface_hub import CommitOperationAdd, HfApi

os.environ.setdefault("HF_XET_CHUNK_CACHE_SIZE_BYTES", "0")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")

DEFAULT_HF_REPO_ID = "s7d11/chronicles-vol2-ed5-bamako-terminal"
DEFAULT_SCHEMA_VERSION = "2.5.0"


def _resolve_constants() -> tuple[str, str]:
    try:
        import invest_lab  # type: ignore[import-not-found]

        repo_id = str(getattr(invest_lab, "HF_REPO_ID", DEFAULT_HF_REPO_ID))
        schema_ver = str(getattr(invest_lab, "SCHEMA_VERSION", DEFAULT_SCHEMA_VERSION))
        return repo_id, schema_ver
    except Exception:  # noqa: BLE001
        return DEFAULT_HF_REPO_ID, DEFAULT_SCHEMA_VERSION


def flatten_record_for_hf_viewer(record: Mapping[str, object]) -> Dict[str, object]:
    """Serialize nested dicts/lists as *_json strings so HF Dataset Viewer Arrow inference never fails."""
    _, schema_version = _resolve_constants()
    flat: Dict[str, object] = {"schema_version": schema_version}
    for key, val in record.items():
        if isinstance(val, (dict, list, tuple)):
            flat[f"{key}_json"] = json.dumps(val, ensure_ascii=False)
        elif val is None:
            flat[key] = ""
        else:
            flat[key] = val
    return flat


def encode_jsonl_bytes(records: Iterable[Mapping[str, object]]) -> bytes:
    """Encode an iterable of records into Arrow-safe UTF-8 JSONL bytes in memory."""
    rec_list = list(records)
    if not rec_list:
        _, schema_version = _resolve_constants()
        rec_list = [{"schema_version": schema_version, "status": "empty_split"}]
    lines = [
        json.dumps(flatten_record_for_hf_viewer(rec), ensure_ascii=False)
        for rec in rec_list
    ]
    return ("\n".join(lines) + "\n").encode("utf-8")


def build_hf_dataset_card_markdown(summary_stats: Mapping[str, object]) -> bytes:
    """Build HF Dataset Viewer YAML frontmatter + Markdown documentation."""
    repo_id, schema_version = _resolve_constants()
    card = f"""---
license: cc-by-4.0
language:
  - en
  - fr
tags:
  - mali
  - waemu
  - brvm
  - ohada
  - corporate-intelligence
  - agentic-ai
  - investment-rationality
  - sovereign-bonds
configs:
  - config_name: entities
    data_files:
      - split: train
        path: viewer_data/entities.jsonl
  - config_name: brvm_equities
    data_files:
      - split: train
        path: viewer_data/brvm_equities.jsonl
  - config_name: eom_bonds
    data_files:
      - split: train
        path: viewer_data/eom_bonds.jsonl
  - config_name: benchmark_scenarios
    data_files:
      - split: test
        path: viewer_data/benchmark_scenarios.jsonl
  - config_name: agent_evaluations
    data_files:
      - split: test
        path: viewer_data/agent_evaluations.jsonl
  - config_name: source_receipts
    data_files:
      - split: train
        path: viewer_data/source_receipts.jsonl
---

# The Sebeni Chronicle — Vol. II, Edition No. 5 (`{repo_id}`)

**The Bamako Terminal: Mali Corporate Intelligence, OHADA Legal-Form Verification & Agentic Citizen Investment Rationality.**

- **Schema Version**: `{schema_version}`
- **Live Market & Registry Grounding**: BRVM equities (`BOAM` + WAEMU peers), 24 `EOM.*` État du Mali sovereign bonds, 17 GLEIF LEI Mali (`ML`) corporate entities with `MA.BKO.*` RCCM numbers, OpenSanctions World Bank debarred screening, and SHA-256 receipts across Malian institutional portals (`API-Mali`, `DGI`, `ARMDS`, `ITIE-Mali`, `Mining Cadastre`, `BVG`, `SGG`, `CCIM`, `SGI/SGO Mali`, `AMF-UMOA`).
- **OHADA AUSCGIE & BRVM Fiduciary Guardrails**: Deterministic verification of `S.A.`, `S.A.S.`, `S.A.R.L.`, `S.A.R.L.U.`, `GIE` (Art. 873 unlimited liability), Art. 376/853-13 statutory audit thresholds, Art. 159 minority management audit rights, and AMF-UMOA public-solicitation *visa* requirements.
- **Multi-Provider LLM Benchmark**: Adaption Labs + NVIDIA Build 6-agent advisory committee evaluated across 4 decision regimes against 8 adversarial fraud/legal trap cases.
- **Full Study Monograph**: See [`STUDY_ARTICLE.md`](./STUDY_ARTICLE.md) in this repository.
- **Summary**: `{json.dumps(dict(summary_stats), ensure_ascii=False)}`
"""
    return card.encode("utf-8")


class InvestHfStreamingRepository:
    """Streams all JSONL shards + README + STUDY_ARTICLE.md directly from RAM to Hugging Face."""

    def __init__(self, repo_id: Optional[str] = None, token: Optional[str] = None):
        default_repo, _ = _resolve_constants()
        self.repo_id = repo_id or default_repo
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


def _as_record_list(value: object) -> Sequence[Mapping[str, object]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, Mapping)]
    return []


def push_vol2_ed5_to_hf(
    bundle: Mapping[str, object],
    article_md: str,
    *,
    article_fr_md: Optional[str] = None,
    repo_id: Optional[str] = None,
    token: Optional[str] = None,
    commit_message: str = "Publish Vol. II No. 5 (The Bamako Terminal) dataset & study",
) -> Dict[str, object]:
    """Build all Arrow-safe in-memory shards from a sealed Vol. II No. 5 bundle and push to HF."""
    market_snapshot = bundle.get("market_snapshot") if isinstance(bundle.get("market_snapshot"), Mapping) else {}
    benchmark = bundle.get("benchmark") if isinstance(bundle.get("benchmark"), Mapping) else {}

    entities = _as_record_list(bundle.get("entities"))
    brvm_equities = _as_record_list(market_snapshot.get("brvm_equities") or bundle.get("brvm_equities"))
    eom_bonds = _as_record_list(market_snapshot.get("eom_bonds") or bundle.get("eom_bonds"))
    benchmark_scenarios = _as_record_list(benchmark.get("scenarios") or bundle.get("benchmark_scenarios"))
    agent_evaluations = _as_record_list(benchmark.get("agent_evaluations") or bundle.get("agent_evaluations"))
    source_receipts = _as_record_list(market_snapshot.get("source_receipts") or bundle.get("source_receipts"))

    summary_stats: Dict[str, object] = {
        "generated_at_utc": bundle.get("generated_at_utc", ""),
        "entities_count": len(entities),
        "brvm_equities_count": len(brvm_equities),
        "eom_bonds_count": len(eom_bonds),
        "benchmark_scenarios_count": len(benchmark_scenarios),
        "agent_evaluations_count": len(agent_evaluations),
        "source_receipts_count": len(source_receipts),
        "live_sources_ok": sum(1 for r in source_receipts if r.get("live")),
    }

    shards: Dict[str, bytes] = {
        "README.md": build_hf_dataset_card_markdown(summary_stats),
        "STUDY_ARTICLE.md": (article_md or "").encode("utf-8"),
        "viewer_data/entities.jsonl": encode_jsonl_bytes(entities),
        "viewer_data/brvm_equities.jsonl": encode_jsonl_bytes(brvm_equities),
        "viewer_data/eom_bonds.jsonl": encode_jsonl_bytes(eom_bonds),
        "viewer_data/benchmark_scenarios.jsonl": encode_jsonl_bytes(benchmark_scenarios),
        "viewer_data/agent_evaluations.jsonl": encode_jsonl_bytes(agent_evaluations),
        "viewer_data/source_receipts.jsonl": encode_jsonl_bytes(source_receipts),
        "vol2_ed5_terminal.json": json.dumps(bundle, ensure_ascii=False, indent=2).encode("utf-8"),
    }
    if article_fr_md:
        shards["STUDY_ARTICLE_FR.md"] = article_fr_md.encode("utf-8")

    repo = InvestHfStreamingRepository(repo_id=repo_id, token=token)
    return repo.push_bundle(shards=shards, commit_message=commit_message)
