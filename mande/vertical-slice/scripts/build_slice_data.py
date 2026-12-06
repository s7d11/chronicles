#!/usr/bin/env python3
"""Offline Sebeni -> Babylon.js vertical-slice compiler.

Reads the open Bambara MDF lexicon (sebeni/beni/data/baselines/bam/baseline.dict)
and Sebeni morphotactic grammar (site/data/sebeni_grammar_bam.json) strictly read-only,
and emits static data/lesson_graph.json for the Act 1 Babylon.js vertical slice.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MDF_PATH = Path("/home/seb/sebenx/sebeni/beni/data/baselines/bam/baseline.dict")
GRAM_PATH = ROOT / "site/data/sebeni_grammar_bam.json"
OUT_PATH = Path(__file__).resolve().parents[1] / "data/lesson_graph.json"


def strip_tones(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    ).lower()


def load_mdf_lookup(path: Path, targets: set[str]) -> dict[str, dict]:
    if not path.exists():
        return {}
    raw = path.read_text(encoding="utf-8", errors="replace")
    entries = re.split(r"\n(?=\\lx )", raw)
    found: dict[str, dict] = {}
    for entry in entries:
        m = re.match(r"\\lx\s+(\S+)", entry)
        if not m:
            continue
        lx = m.group(1).strip()
        key = strip_tones(lx)
        if key not in targets or key in found:
            continue
        ps = re.search(r"\\ps\s+(.+)", entry)
        gf = re.search(r"\\gvf?\s+(.+)", entry)
        smf = re.search(r"\\smf\s+(.+)", entry)
        mms = re.findall(r"\\mm\s+(.+)", entry)
        found[key] = {
            "lx": lx,
            "ps": ps.group(1).strip() if ps else "",
            "gf": gf.group(1).strip() if gf else "",
            "smf": smf.group(1).strip() if smf else "",
            "mm": [x.strip() for x in mms],
        }
    return found


def build() -> None:
    targets = {"karankarantɔ", "nsan", "bulon", "kɛnɛ", "kɔnɔ", "dusu", "sɛrɛ", "kaba", "ni", "sɔgɔma"}
    mdf = load_mdf_lookup(MDF_PATH, targets)
    gram = json.loads(GRAM_PATH.read_text(encoding="utf-8")) if GRAM_PATH.exists() else {}
    suff_forms = sorted(
        {m["form"] for m in gram.get("morphemes", []) if m.get("slot") == "SUFF"}
    )

    lesson_graph = {
        "schemaVersion": "1.0.0",
        "lang": "bam",
        "audioPipeline": "djelia-tts-demo",
        "cordUnlockedAfter": "ch1-niarela-blon-01",
        "sebeniSource": {
            "mdfFile": "sebeni/beni/data/baselines/bam/baseline.dict",
            "grammarFile": "site/data/sebeni_grammar_bam.json",
            "attestedSuffixes": suff_forms,
            "dabaxStrictParse": True,
        },
        "nodes": [
            {
                "id": "bam-ch1-01-title",
                "roomId": "ch1-niarela-01",
                "speaker": "Neighbor / Elder",
                "mechanic": "ambient-callout",
                "bamanankan": "Nsan! Kárato!",
                "audio": "audio/bam/djelia_ch1_01_title.ogg",
                "tokens": [
                    {"form": "Nsan", "slot": "STEM", "morphs": ["nsàn"], "gloss": ["Nsan (2nd son)"]},
                    {"form": "Kárato", "slot": "DERIV", "morphs": ["kára", "tɔ"], "gloss": ["reckless", "ST"]},
                ],
                "teaches": ["m:STEM-nsan", "m:STAT-tɔ"],
                "mdfRef": mdf.get("karankarantɔ", {"lx": "kárankarantɔ", "gf": "téméraire"}),
            },
            {
                "id": "bam-ch1-02-clause1",
                "roomId": "ch1-niarela-02",
                "speaker": "Màma Kɔrɔ",
                "mechanic": "cinematic-handoff",
                "bamanankan": "I ni sɔgɔma, Nsan. Kuma-kɔrɔ minɛ ka taa bùlon fɛ.",
                "audio": "audio/bam/djelia_ch1_02_clause1.ogg",
                "tokens": [
                    {"form": "I ni sɔgɔma", "slot": "PART", "morphs": ["i", "ni", "sɔgɔma"], "gloss": ["2SG", "and", "morning"]},
                    {"form": "bùlon", "slot": "STEM", "morphs": ["bùlon"], "gloss": ["vestibule / gatehouse"]},
                ],
                "teaches": ["m:PART-greeting", "m:STEM-bulon"],
                "mdfRef": mdf.get("bulon", {"lx": "bùlon", "gf": "antichambre"}),
            },
            {
                "id": "bam-ch1-03-blon-gate",
                "roomId": "ch1-niarela-03",
                "speaker": "Bùlon Gate-Keeper",
                "mechanic": "call-and-answer",
                "promptBamanankan": "I ni sɔgɔma! Jɔn bɛ bùlon da la?",
                "audio": "audio/bam/djelia_ch1_03_prompt.ogg",
                "choices": [
                    {
                        "id": "ans-correct",
                        "bamanankan": "Nba! Nsan bɛ yan — Màma Kɔrɔ ka kuma bɛ n bolo.",
                        "audio": "audio/bam/djelia_ch1_03_ans_ok.ogg",
                        "correct": True,
                        "tokens": [
                            {"form": "Nba", "slot": "PART", "morphs": ["nba"], "gloss": ["respectful reply"]},
                            {"form": "kuma", "slot": "STEM", "morphs": ["kuma"], "gloss": ["word / testimony"]},
                        ],
                        "feedback": "The heavy banco bar slides open; the Knotted Memory-Cord awakens.",
                    },
                    {
                        "id": "ans-wrong-1",
                        "bamanankan": "Ayi, kaba kelen dɔrɔn.",
                        "audio": "audio/bam/djelia_ch1_03_ans_w1.ogg",
                        "correct": False,
                        "tokens": [
                            {"form": "kaba", "slot": "STEM", "morphs": ["kaba"], "gloss": ["stone"]},
                        ],
                        "feedback": "The keeper chuckles behind the lattice — a pebble rolls out instead of the bar.",
                    },
                    {
                        "id": "ans-wrong-2",
                        "bamanankan": "Sɛrɛ ka sira bɛ tugu.",
                        "audio": "audio/bam/djelia_ch1_03_ans_w2.ogg",
                        "correct": False,
                        "tokens": [
                            {"form": "Sɛrɛ", "slot": "STEM", "morphs": ["sɛ́rɛ"], "gloss": ["Sɛrɛ / order"]},
                        ],
                        "feedback": "The shutter slams briefly — mentioning Sɛrɛ's seal only tightens the bolt.",
                    },
                ],
                "teaches": ["m:PART-nba", "m:STEM-kuma", "m:STEM-bulon"],
                "mdfRef": mdf.get("kɛnɛ", {"lx": "kɛ́nɛ", "gf": "clarté / en public"}),
            },
            {
                "id": "bam-ch1-04-plural-preview",
                "roomId": "ch1-niarela-03",
                "speaker": "Kɔnɔ / Dye-Pit Gate",
                "mechanic": "plural-bridge",
                "bamanankan": "kaba → kabaw",
                "audio": "audio/bam/djelia_ch1_04_kabaw.ogg",
                "tokens": [
                    {"form": "kaba", "slot": "STEM", "morphs": ["kaba"], "gloss": ["stone"]},
                    {"form": "kabaw", "slot": "SUFF", "morphs": ["kaba", "w"], "gloss": ["stone", "PL"]},
                ],
                "teaches": ["m:STEM-kaba", "m:PL-w"],
                "mdfRef": mdf.get("kaba", {"lx": "kàba", "gf": "pierre"}),
            },
        ],
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(lesson_graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(lesson_graph['nodes'])} nodes, {len(mdf)} MDF lookups, {len(suff_forms)} Sebeni suffixes).")


if __name__ == "__main__":
    build()
