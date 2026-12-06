#!/usr/bin/env python3
"""Offline Djelia AI Speech (Bambara TTS) generator for the vertical-slice demo.

Reads data/lesson_graph.json and synthesizes .ogg/.wav voice stems into audio/bam/.
Requires DJELIA_API_KEY in the environment when running live synthesis; supports
--dry-run to inspect every Bambara utterance queued for Djelia.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

SLICE_DIR = Path(__file__).resolve().parents[1]
LESSON_PATH = SLICE_DIR / "data/lesson_graph.json"


def collect_utterances(graph: dict) -> list[tuple[str, str, str]]:
    items: list[tuple[str, str, str]] = []
    for node in graph.get("nodes", []):
        if "bamanankan" in node and "audio" in node:
            items.append((node["id"], node["bamanankan"], node["audio"]))
        if "promptBamanankan" in node and "audio" in node:
            items.append((node["id"] + "-prompt", node["promptBamanankan"], node["audio"]))
        for ch in node.get("choices", []):
            items.append((ch["id"], ch["bamanankan"], ch["audio"]))
    return items


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Djelia Bambara TTS stems for Act 1 vertical slice.")
    parser.add_argument("--dry-run", action="store_true", help="Print utterances without calling Djelia API.")
    args = parser.parse_args()

    graph = json.loads(LESSON_PATH.read_text(encoding="utf-8"))
    utterances = collect_utterances(graph)
    print(f"Queued {len(utterances)} Bambara utterances for Djelia TTS:")
    for uid, text, rel_audio in utterances:
        print(f"  [{uid}] -> {rel_audio} :: {text}")

    if args.dry_run:
        return

    api_key = os.environ.get("DJELIA_API_KEY")
    if not api_key:
        raise SystemExit("Set DJELIA_API_KEY in your environment to synthesize live Djelia stems (or pass --dry-run).")

    # Placeholder hook for the official Djelia Python SDK / REST endpoint:
    # from djelia import Djelia
    # client = Djelia(api_key=api_key)
    # for uid, text, rel_audio in utterances:
    #     out = SLICE_DIR / rel_audio
    #     out.parent.mkdir(parents=True, exist_ok=True)
    #     audio_bytes = client.tts.synthesize(text=text, language="bam")
    #     out.write_bytes(audio_bytes)
    print("Djelia synthesis hook ready — wire official Djelia SDK endpoint when API key is configured.")


if __name__ == "__main__":
    main()
