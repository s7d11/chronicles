"""Delivery CLI Entrypoint for Volume II, Edition No. 3 (`python3 -m governance_lab.cli`)."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Dict

from governance_lab.application.pipeline import (
    _render_markdown_report,
    analyze_governance_panel,
    publish_vol2_ed3_bundle,
    run_three_round_delphi_panel,
)
from governance_lab.infrastructure.hf_repository import (
    HuggingFaceStreamingRepository,
    build_hf_dataset_card_markdown,
    encode_jsonl_bytes,
)
from governance_lab.infrastructure.lean_verifier import LeanProofVerifier
from governance_lab.infrastructure.llm_gateway import AnalystLlmGateway
from governance_lab.infrastructure.official_sources import OfficialMaliCrawler

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_dotenv_into_memory(dotenv_path: Path) -> None:
    """Populate missing environment variables from local .env without printing secrets."""
    if not dotenv_path.is_file():
        return
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        clean_key = key.strip()
        clean_val = val.strip().strip('"').strip("'")
        if clean_key and clean_key not in os.environ:
            os.environ[clean_key] = clean_val


async def execute_full_pipeline() -> Dict[str, object]:
    load_dotenv_into_memory(REPO_ROOT / ".env")

    crawler = OfficialMaliCrawler(timeout_s=16.0, sample_pdfs_per_agency=1)
    crawl_payload = await crawler.crawl_all_in_memory()

    analysis = analyze_governance_panel(crawl_payload)
    gateway = AnalystLlmGateway()
    delphi = await run_three_round_delphi_panel(analysis, gateway)

    lean_verifier = LeanProofVerifier(REPO_ROOT / "proofs" / "mali_gov_proofs")
    lean_verification = lean_verifier.verify_package()

    hf_repo = HuggingFaceStreamingRepository()
    publish_receipt = publish_vol2_ed3_bundle(
        repo_root=REPO_ROOT,
        crawl_payload=crawl_payload,
        analysis=analysis,
        delphi=delphi,
        lean_verification=lean_verification,
        hf_repo=hf_repo,
    )
    return {
        "sources_streamed": len(list(crawl_payload["source_receipts"])),  # type: ignore[arg-type]
        "documents_indexed": len(list(crawl_payload["official_documents"])),  # type: ignore[arg-type]
        "selected_pathway": delphi["kemeny_young_condorcet"]["selected_winner"],  # type: ignore[index]
        "kendalls_w_r3": delphi["rounds_convergence"][-1]["kendalls_w"],  # type: ignore[index]
        "lean_compiled": lean_verification["compiled"],
        "lean_theorems": lean_verification["theorem_count"],
        "publish_receipt": publish_receipt,
    }


async def refresh_delphi_and_proofs() -> Dict[str, object]:
    """Re-run 5-LLM Delphi + Lean 4.36.0 verification over existing crawled bundle & sync to HF."""
    load_dotenv_into_memory(REPO_ROOT / ".env")
    static_path = REPO_ROOT / "site" / "data" / "vol2_ed3.json"
    bundle = json.loads(static_path.read_text(encoding="utf-8"))

    analysis = {
        "debt_clock": bundle["debt_clock"],
        "dual_labor": bundle["dual_labor"],
        "msgdi": bundle["msgdi"],
        "indicator_ledger_60": bundle["indicator_ledger_60"],
        "five_models": bundle["five_models"],
    }
    gateway = AnalystLlmGateway()
    delphi = await run_three_round_delphi_panel(analysis, gateway)

    lean_verifier = LeanProofVerifier(REPO_ROOT / "proofs" / "mali_gov_proofs")
    lean_verification = lean_verifier.verify_package()

    hf_repo = HuggingFaceStreamingRepository()
    summary_stats = {
        "edition_id": bundle["edition_id"],
        "indicators_count": len(bundle["indicator_ledger_60"]),
        "sources_count": len(bundle["sources_catalog"]),
        "documents_indexed": sum(int(r.get("records_streamed", 0)) for r in bundle["source_receipts"]),
        "selected_pathway": delphi["kemeny_young_condorcet"]["selected_winner"],  # type: ignore[index]
        "lean_compiled": lean_verification["compiled"],
        "lean_theorems": lean_verification["theorem_count"],
    }
    hf_receipt = hf_repo.commit_in_memory_files(
        {
            "README.md": build_hf_dataset_card_markdown(summary_stats),
            "viewer_data/delphi_rounds.jsonl": encode_jsonl_bytes(delphi["round1_analyst_briefs"]),  # type: ignore[arg-type]
            "viewer_data/lean_proofs.jsonl": encode_jsonl_bytes(lean_verification["theorems_verified"]),  # type: ignore[arg-type]
        },
        commit_message="Update Vol. II No. 3 live 5-analyst Delphi memos & Lean 4.36.0 proofs",
    )

    bundle["delphi"] = delphi
    bundle["lean_verification"] = lean_verification
    if hf_receipt.get("uploaded"):
        bundle["hf_commit_receipt"] = hf_receipt

    tmp_path = static_path.with_suffix(".json.part")
    tmp_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(static_path)

    report_path = REPO_ROOT / "reports" / "vol2_ed3_mali_governance_report.md"
    report_path.write_text(_render_markdown_report(bundle), encoding="utf-8")

    return {
        "live_analysts": [
            (b["slot_id"], b["provider_used"], b["model_used"], b["live_api"])
            for b in delphi["round1_analyst_briefs"]  # type: ignore[union-attr]
        ],
        "chair_live": (
            delphi["chair_synthesis"]["chair_provider"],  # type: ignore[index]
            delphi["chair_synthesis"]["chair_model"],  # type: ignore[index]
            delphi["chair_synthesis"]["live_api"],  # type: ignore[index]
        ),
        "selected_pathway": delphi["kemeny_young_condorcet"]["selected_winner"],  # type: ignore[index]
        "kendalls_w_r3": delphi["rounds_convergence"][-1]["kendalls_w"],  # type: ignore[index]
        "hf_receipt": hf_receipt,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Vol. II No. 3 Direct-to-HF Governance, Delphi & Lean 4 Pipeline")
    parser.add_argument("--run-all", action="store_true", help="Execute live zero-disk crawl -> 5 models -> Delphi -> Lean -> HF")
    parser.add_argument("--refresh-delphi", action="store_true", help="Refresh 5-LLM Delphi + Lean verification & sync to HF")
    args = parser.parse_args()
    if args.run_all:
        summary = asyncio.run(execute_full_pipeline())
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    elif args.refresh_delphi:
        summary = asyncio.run(refresh_delphi_and_proofs())
        print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
