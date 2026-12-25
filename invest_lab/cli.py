"""CLI entry point for Volume II, Edition No. 5 (The Bamako Terminal)."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys

from invest_lab.application.pipeline import run_vol2_ed5_pipeline


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run Vol. II, No. 5 (The Bamako Terminal): live BRVM/EOM/GLEIF/Mali portal scrape, "
            "OHADA fiduciary kernel, 4-regime Adaption Labs + NVIDIA Build rationality benchmark, "
            "EN/FR broadsheet dispatches, and zero-local-disk Hugging Face archival."
        )
    )
    parser.add_argument(
        "--live-limit",
        type=int,
        default=24,
        help="Number of stratified benchmark scenarios to query live against LLM providers (default: 24)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=8,
        help="Scenarios per LLM batch prompt (default: 8)",
    )
    parser.add_argument(
        "--offline-fallback",
        action="store_true",
        help="Skip live HTTP/LLM calls and use deterministic/cached fallbacks",
    )
    parser.add_argument(
        "--skip-hf",
        action="store_true",
        help="Skip zero-local-disk Hugging Face dataset upload",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(__file__).resolve().parent.parent
    summary = asyncio.run(
        run_vol2_ed5_pipeline(
            repo_root=repo_root,
            live_limit=args.live_limit,
            batch_size=args.batch_size,
            offline=args.offline_fallback,
            push_hf=not args.skip_hf,
        )
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
