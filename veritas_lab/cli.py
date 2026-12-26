"""CLI runner for The Veritas Council (avatar mirroring, calibration smoke, static export & live run)."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict

from veritas_lab.application.bilingual_report import render_bilingual_reports
from veritas_lab.application.orchestrator import VeritasCouncilOrchestrator
from veritas_lab.application.postrun_compiler import compile_postrun_bundle
from veritas_lab.domain.catalog import SCENARIO_DOCKET
from veritas_lab.infrastructure.hf_repository import DEFAULT_HF_REPO_ID, VeritasHFRepository
from veritas_lab.infrastructure.lean_verifier import verify_lean_proofs
from veritas_lab.infrastructure.llm_gateway import VeritasLLMGateway, _load_dotenv_if_present
from veritas_lab.infrastructure.store import CouncilStore


def _export_site_and_reports(
    store: CouncilStore,
    snapshot: Dict[str, Any],
    *,
    site_json_path: Path,
    reports_dir: Path,
) -> None:
    site_json_path.parent.mkdir(parents=True, exist_ok=True)
    site_json_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    reports_dir.mkdir(parents=True, exist_ok=True)
    en_md, fr_md = render_bilingual_reports(snapshot)
    store.save_bilingual_reports(en_md, fr_md)
    (reports_dir / "vol3_ed1_veritas_council_en.md").write_text(en_md, encoding="utf-8")
    (reports_dir / "vol3_ed1_veritas_council_fr.md").write_text(fr_md, encoding="utf-8")


async def _run_calibration(args: argparse.Namespace) -> None:
    _load_dotenv_if_present()
    data_dir = Path(args.data_dir)
    store = CouncilStore(data_dir)
    gateway = VeritasLLMGateway(adaption_pace_seconds=1.2)
    hf_repo = VeritasHFRepository(repo_id=args.hf_repo) if (args.sync_hf and os.environ.get("HF_KEY")) else None

    orch = VeritasCouncilOrchestrator(
        store=store,
        gateway=gateway,
        hf_repo=hf_repo,
        hf_repo_id=args.hf_repo,
        railway_api_base=args.railway_api_base,
    )
    selected_scenarios = list(SCENARIO_DOCKET[: max(1, min(len(SCENARIO_DOCKET), int(args.scenarios)))])
    snapshot = await orch.run_session(
        duration_seconds=max(180, int(args.duration_seconds)),
        scenarios=selected_scenarios,
        rounds_per_scenario=max(1, int(args.rounds)),
        mode="calibration_snapshot",
        sync_to_hf=bool(args.sync_hf and hf_repo is not None),
        use_llm_referee=not args.no_llm_referee,
        reset_store=bool(args.reset),
        pacing_sleep_cap=0.0,
    )
    _export_site_and_reports(
        store,
        snapshot,
        site_json_path=Path(args.site_json),
        reports_dir=Path(args.reports_dir),
    )
    summary = snapshot["summary"]
    chain = snapshot["receipt_chain"]
    print(
        json.dumps(
            {
                "status": snapshot["session"]["status"],
                "turns": summary["total_turns"],
                "traps_caught": summary["total_traps_caught"],
                "eliminations": summary["total_eliminations"],
                "winner": summary["kemeny_young_verdict"]["selected_winner"],
                "kendalls_w": summary["kendalls_w"],
                "receipt_chain_valid": chain["valid"],
                "receipt_count": chain["count"],
                "lean_verified": snapshot["lean_proofs"].get("verified"),
                "site_json": args.site_json,
            },
            indent=2,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="The Veritas Council (Vol. III, Edition No. 1) CLI")
    parser.add_argument("--mirror-avatars", action="store_true", help="Mirror MIT .glb avatars in memory to HF dataset")
    parser.add_argument("--calibration-smoke", action="store_true", help="Run live calibration debate and export site JSON + EN/FR reports")
    parser.add_argument("--compile-postrun", action="store_true", help="Pull sealed HF 10h ledger and compile site JSON, EN/FR Markdown reports, and FR broadsheet HTML")
    parser.add_argument("--push-reports-hf", action="store_true", help="When used with --compile-postrun, also push enriched STUDY_REPORT_{EN,FR}.md back to HF")
    parser.add_argument("--verify-lean", action="store_true", help="Run Lean 4.36.0 proof verification and print manifest")
    parser.add_argument("--hf-repo", default=DEFAULT_HF_REPO_ID)
    parser.add_argument("--data-dir", default="data/vol3_ed1_calibration")
    parser.add_argument("--site-json", default="site/data/vol3_ed1.json")
    parser.add_argument("--reports-dir", default="reports")
    parser.add_argument("--railway-api-base", default="")
    parser.add_argument("--scenarios", type=int, default=2)
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--duration-seconds", type=int, default=900)
    parser.add_argument("--sync-hf", action="store_true")
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--no-llm-referee", action="store_true")
    args = parser.parse_args()

    _load_dotenv_if_present()

    if args.verify_lean:
        print(json.dumps(verify_lean_proofs(), indent=2))
        return

    if args.mirror_avatars:
        repo = VeritasHFRepository(repo_id=args.hf_repo)
        res = repo.mirror_mit_avatars()
        print(json.dumps(res, indent=2))
        return

    if args.calibration_smoke:
        asyncio.run(_run_calibration(args))
        return

    if args.compile_postrun:
        repo_root = Path(__file__).resolve().parents[1]
        res = compile_postrun_bundle(
            repo_root=repo_root,
            hf_repo_id=args.hf_repo,
            site_json_path=Path(args.site_json),
            reports_dir=Path(args.reports_dir),
            push_reports_hf=bool(args.push_reports_hf),
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
