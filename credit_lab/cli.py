"""CLI entry point for Volume II, Edition No. 4 (The Credit-Invisible Ledger)."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys

from credit_lab.application.pipeline import (
    publish_vol2_ed4_bundle,
    run_live_credit_committee,
    run_quantitative_and_consensus_study,
)
from credit_lab.infrastructure.lean_verifier import CreditLeanProofVerifier
from credit_lab.infrastructure.llm_gateway import (
    CreditCommitteeLlmGateway,
    load_dotenv_into_env,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Vol. II, No. 4: 15k synthetic cohort, 5k consensus benchmark, live 6-agent committee, Lean 4 proofs, HF archival & auto-generated study article."
    )
    parser.add_argument("--n-train", type=int, default=10_000, help="Training cohort size (default: 10000)")
    parser.add_argument("--n-bench", type=int, default=5_000, help="Held-out consensus benchmark size (default: 5000)")
    parser.add_argument("--live-limit", type=int, default=120, help="Stratified live LLM dossier count (default: 120)")
    parser.add_argument("--batch-size", type=int, default=10, help="Dossiers per LLM batch prompt (default: 10)")
    parser.add_argument("--offline-fallback", action="store_true", help="Skip live LLM HTTP calls and use deterministic kernel fallback")
    parser.add_argument("--skip-hf", action="store_true", help="Skip Hugging Face zero-local-disk upload")
    return parser.parse_args(argv)


async def _run_async(args: argparse.Namespace, repo_root: Path) -> dict[str, object]:
    load_dotenv_into_env(repo_root)

    study = run_quantitative_and_consensus_study(
        n_train=args.n_train,
        n_bench=args.n_bench,
    )
    gateway = CreditCommitteeLlmGateway()
    committee = await run_live_credit_committee(
        study,
        gateway,
        live_limit=args.live_limit,
        batch_size=args.batch_size,
        offline=args.offline_fallback,
    )
    lean_verifier = CreditLeanProofVerifier(repo_root / "proofs" / "mali_credit_proofs")
    lean_report = lean_verifier.verify_package()

    receipt = publish_vol2_ed4_bundle(
        repo_root=repo_root,
        study=study,
        committee=committee,
        lean_report=lean_report,
        push_hf=not args.skip_hf,
    )
    return {
        "cohort_total": study["cohort_summary"]["n_total"],  # type: ignore[index]
        "consensus_5k_regimes": [
            {
                "regime": r["regime_id"],
                "auc": r["roc_auc"],
                "raroc_pct": r["portfolio_raroc_pct"],
                "fraud_leak_pct": r["fraud_leakage_pct"],
            }
            for r in study["consensus_benchmark_5k"]["regimes"]  # type: ignore[index]
        ],
        "live_committee": {
            "n_live_dossiers": committee["n_live_dossiers"],
            "live_calls_succeeded": committee["live_calls_succeeded"],
            "total_batch_calls": committee["total_batch_calls"],
            "live_vote_share_pct": committee["live_vote_share_pct"],
            "cohens_kappa": committee["cohens_kappa_llm_vs_kernel"],
            "symbolic_guardrail_catches": committee["symbolic_guardrail_catches"],
        },
        "lean_proofs": {
            "compiled": lean_report.get("compiled"),
            "theorem_count": lean_report.get("theorem_count"),
            "zero_sorry": lean_report.get("zero_sorry"),
            "zero_custom_axioms": lean_report.get("zero_custom_axioms"),
        },
        "receipt": receipt,
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(__file__).resolve().parent.parent
    summary = asyncio.run(_run_async(args, repo_root))
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
