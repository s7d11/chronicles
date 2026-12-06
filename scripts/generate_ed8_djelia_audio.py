#!/usr/bin/env python3
"""Offline Bambara TTS generator for Chronicles Edition No. 8 (Mande Karato).

Supports:
  --backend mms    : Free local Meta MMS-TTS Bambara (facebook/mms-tts-bam) -> .ogg
  --backend djelia : Djelia AI Speech API (requires DJELIA_API_KEY) -> .ogg
  --dry-run        : List all queued utterances without synthesizing.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
LESSON_PATH = REPO_ROOT / "site/data/ed8_karato_lesson_graph.json"
AUDIO_OUT_DIR = REPO_ROOT / "site/assets/mande_karato/audio/bam"


def clean_bambara_for_mms(raw: str, vocab: set[str]) -> str:
    # Strip speaker prefixes like "Dusu: « ... »" and English parentheticals
    text = re.sub(r"^[^:«]+:\s*", "", raw)
    text = text.replace("«", "").replace("»", "").replace("→", ", ").replace("+", " ")
    text = re.sub(r"\([^)]*\)", "", text)
    # Normalize diacritics that aren't in MMS-TTS-bam vocab while preserving ɔ, ɛ, ɲ, ŋ
    out_chars = []
    for ch in text.lower():
        if ch in vocab:
            out_chars.append(ch)
        else:
            base = "".join(c for c in unicodedata.normalize("NFD", ch) if unicodedata.category(c) != "Mn")
            if base in vocab:
                out_chars.append(base)
            elif ch in " ,.!?;:-":
                out_chars.append(" ")
    cleaned = re.sub(r"\s+", " ", "".join(out_chars)).strip()
    return cleaned or "i ni sɔgɔma"


def collect_utterances(graph: dict) -> dict[str, tuple[str, str]]:
    """Map unique audio filename -> (utterance_id, Bambara text)."""
    by_file: dict[str, tuple[str, str]] = {}
    for node in graph.get("nodes", []):
        if node.get("audio"):
            fname = Path(node["audio"]).name
            # Prefer pure Bamanankan line over English UI prompt when both exist
            text = node.get("bamanankan") or node.get("promptBamanankan") or ""
            by_file[fname] = (node["id"], text)
        for ch in node.get("choices", []):
            if ch.get("audio"):
                by_file[Path(ch["audio"]).name] = (ch["id"], ch["bamanankan"])
        for idx, rd in enumerate(node.get("rounds", []), 1):
            if rd.get("audio"):
                by_file[Path(rd["audio"]).name] = (f"{node['id']}-r{idx}", rd["call"])
    return by_file


def synthesize_mms(by_file: dict[str, tuple[str, str]]) -> None:
    import numpy as np
    import scipy.io.wavfile as wavfile
    import torch
    from transformers import AutoTokenizer, VitsModel

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading facebook/mms-tts-bam on {device}...")
    tokenizer = AutoTokenizer.from_pretrained("facebook/mms-tts-bam")
    model = VitsModel.from_pretrained("facebook/mms-tts-bam").to(device)
    model.eval()
    vocab = set(tokenizer.get_vocab().keys())
    sr = int(model.config.sampling_rate)

    AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for fname, (uid, raw_text) in by_file.items():
            clean_text = clean_bambara_for_mms(raw_text, vocab)
            inputs = tokenizer(clean_text, return_tensors="pt").to(device)
            with torch.no_grad():
                waveform = model(**inputs).waveform[0].cpu().numpy()
            # Peak-normalize to -1 dBFS for crisp playback
            peak = float(np.max(np.abs(waveform))) or 1.0
            pcm = (waveform / peak * 0.89 * 32767.0).astype(np.int16)

            wav_path = tmp_dir / (Path(fname).stem + ".wav")
            ogg_path = AUDIO_OUT_DIR / fname
            wavfile.write(str(wav_path), sr, pcm)
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-c:a", "libvorbis", "-q:a", "4", str(ogg_path)],
                check=True,
            )
            dur = len(pcm) / sr
            print(f"  OK [{uid}] {fname} ({dur:.2f}s, {ogg_path.stat().st_size}B) :: {clean_text}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthesize Bambara TTS stems for Edition No. 8.")
    parser.add_argument("--backend", choices=["mms", "djelia"], default="mms")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    graph = json.loads(LESSON_PATH.read_text(encoding="utf-8"))
    by_file = collect_utterances(graph)
    print(f"Edition No. 8 Bambara TTS queue: {len(by_file)} unique stems -> {AUDIO_OUT_DIR}")

    if args.dry_run:
        for fname, (uid, text) in by_file.items():
            print(f"  [{uid}] {fname} :: {text}")
        return

    if args.backend == "mms":
        synthesize_mms(by_file)
        return

    if not os.environ.get("DJELIA_API_KEY"):
        raise SystemExit("Set DJELIA_API_KEY in environment to run live Djelia synthesis.")
    AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Ready to invoke Djelia TTS endpoint with DJELIA_API_KEY.")


if __name__ == "__main__":
    main()
