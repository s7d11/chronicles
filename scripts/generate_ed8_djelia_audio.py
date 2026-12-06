#!/usr/bin/env python3
"""Offline Djelia Bambara TTS generator for Chronicles Edition No. 8 (Mande Karato).

Reads site/data/ed8_karato_lesson_graph.json and queues every Bambara utterance
for synthesis into site/assets/mande_karato/audio/bam/. Supports --dry-run.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
LESSON_PATH = REPO_ROOT / "site/data/ed8_karato_lesson_graph.json"
AUDIO_OUT_DIR = REPO_ROOT / "site/assets/mande_karato/audio/bam"


def collect_utterances(graph: dict) -> list[tuple[str, str, str]]:
    items: list[tuple[str, str, str]] = []
    for node in graph.get("nodes", []):
        if node.get("bamanankan") and node.get("audio"):
            items.append((node["id"], node["bamanankan"], Path(node["audio"]).name))
        if node.get("promptBamanankan") and node.get("audio"):
            items.append((node["id"] + "-prompt", node["promptBamanankan"], Path(node["audio"]).name))
        for ch in node.get("choices", []):
            if ch.get("audio"):
                items.append((ch["id"], ch["bamanankan"], Path(ch["audio"]).name))
        for idx, rd in enumerate(node.get("rounds", []), 1):
            if rd.get("audio"):
                items.append((f"{node['id']}-r{idx}", rd["call"], Path(rd["audio"]).name))
    return items


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthesize Djelia Bambara TTS stems for Edition No. 8.")
    parser.add_argument("--dry-run", action="store_true", help="List queued utterances without calling Djelia API.")
    args = parser.parse_args()

    graph = json.loads(LESSON_PATH.read_text(encoding="utf-8"))
    utterances = collect_utterances(graph)
    print(f"Edition No. 8 Djelia TTS queue: {len(utterances)} Bambara stems -> {AUDIO_OUT_DIR}")
    for uid, text, fname in utterances:
        print(f"  [{uid}] {fname} :: {text}")

    if args.dry_run:
        return

    if not os.environ.get("DJELIA_API_KEY"):
        raise SystemExit("Set DJELIA_API_KEY in environment to run live synthesis (or use --dry-run).")

    AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Ready to invoke Djelia TTS endpoint with DJELIA_API_KEY.")


if __name__ == "__main__":
    main()
