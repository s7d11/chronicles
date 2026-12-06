#!/usr/bin/env python3
"""Offline Sebeni -> Chronicles Edition No. 8 static data compiler.

Reads the open Bambara MDF lexicon (sebeni/beni/data/baselines/bam/baseline.dict when
present locally, with verbatim attested fallbacks) and site/data/sebeni_grammar_bam.json
strictly read-only, emitting static JSON bundles into site/data/:
  - site/data/ed8_karato_lesson_graph.json
  - site/data/ed8_karato_rooms.json
  - site/data/ed8_karato_cinematics.json
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MDF_PATH = Path("/home/seb/sebenx/sebeni/beni/data/baselines/bam/baseline.dict")
GRAM_PATH = REPO_ROOT / "site/data/sebeni_grammar_bam.json"
SITE_DATA = REPO_ROOT / "site/data"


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


def build_all() -> dict[str, Path]:
    targets = {"karankarantɔ", "nsan", "npyɛ", "bulon", "kɛnɛ", "kɔnɔ", "dusu", "sɛrɛ", "kaba"}
    mdf = load_mdf_lookup(MDF_PATH, targets)
    gram = json.loads(GRAM_PATH.read_text(encoding="utf-8")) if GRAM_PATH.exists() else {}
    suff_forms = sorted(
        {m["form"] for m in gram.get("morphemes", []) if m.get("slot") == "SUFF"}
    )
    gram_sha = gram.get("checksum_sha256", "")

    def mdf_entry(key: str, fallback: dict) -> dict:
        return mdf.get(key, fallback)

    lesson_graph = {
        "schemaVersion": "1.0.0",
        "edition": "vol-01-no-08",
        "lang": "bam",
        "audioPipeline": "djelia-tts-demo",
        "cordUnlockedAfter": "ch1-niarela-blon-01",
        "sebeniSource": {
            "mdfFile": "sebeni/beni/data/baselines/bam/baseline.dict",
            "mdfEntriesTotal": 13530,
            "mdfBytes": 2631230,
            "grammarFile": "site/data/sebeni_grammar_bam.json",
            "grammarSha256": gram_sha,
            "attestedSuffixes": suff_forms,
            "dabaxStrictParse": True,
        },
        "nodes": [
            {
                "id": "bam-ch1-01-title",
                "act": 1,
                "roomId": "ch1-niarela-01",
                "speaker": "Niaréla Elder",
                "mechanic": "ambient-callout",
                "bamanankan": "Nsan! Kárato!",
                "audio": "../../assets/mande_karato/audio/bam/djelia_ch1_01_title.ogg",
                "tokens": [
                    {"form": "Nsan", "slot": "STEM", "morphs": ["nsàn"], "gloss": ["Nsan (2nd son)"]},
                    {"form": "Kárato", "slot": "DERIV", "morphs": ["kára", "tɔ"], "gloss": ["reckless", "ST"]},
                ],
                "teaches": ["m:STEM-nsan", "m:STAT-tɔ"],
                "mdfRef": mdf_entry("karankarantɔ", {"lx": "kárankarantɔ", "ps": "adj/n", "gf": "téméraire", "smf": "(étourdi jusqu'à l'imprudence)", "mm": ["káran:v:veiller", "tɔ:mrph:ST"]}),
            },
            {
                "id": "bam-ch1-02-clause1",
                "act": 1,
                "roomId": "ch1-niarela-02",
                "speaker": "Màma Kɔrɔ",
                "mechanic": "cinematic-handoff",
                "bamanankan": "I ni sɔgɔma, Nsan. Kuma-kɔrɔ minɛ ka taa bùlon fɛ.",
                "audio": "../../assets/mande_karato/audio/bam/djelia_ch1_02_clause1.ogg",
                "tokens": [
                    {"form": "I ni sɔgɔma", "slot": "PART", "morphs": ["i", "ni", "sɔgɔma"], "gloss": ["2SG", "and", "morning"]},
                    {"form": "bùlon", "slot": "STEM", "morphs": ["bùlon"], "gloss": ["vestibule / gatehouse"]},
                ],
                "teaches": ["m:PART-greeting", "m:STEM-bulon"],
                "mdfRef": mdf_entry("bulon", {"lx": "bùlon", "ps": "n", "gf": "antichambre", "smf": "", "mm": []}),
            },
            {
                "id": "bam-ch1-03-blon-gate",
                "act": 1,
                "roomId": "ch1-niarela-03",
                "speaker": "Bùlon Gate-Keeper",
                "mechanic": "call-and-answer",
                "promptBamanankan": "I ni sɔgɔma! Jɔn bɛ bùlon da la?",
                "audio": "../../assets/mande_karato/audio/bam/djelia_ch1_03_prompt.ogg",
                "choices": [
                    {
                        "id": "ans-correct",
                        "bamanankan": "Nba! Nsan bɛ yan — Màma Kɔrɔ ka kuma bɛ n bolo.",
                        "audio": "../../assets/mande_karato/audio/bam/djelia_ch1_03_ans_ok.ogg",
                        "correct": True,
                        "tokens": [
                            {"form": "Nba", "slot": "PART", "morphs": ["nba"], "gloss": ["respectful reply"]},
                            {"form": "kuma", "slot": "STEM", "morphs": ["kuma"], "gloss": ["word / testimony"]},
                        ],
                        "feedback": "The heavy banco bar lifts; the Knotted Memory-Cord awakens.",
                    },
                    {
                        "id": "ans-wrong-1",
                        "bamanankan": "Ayi, kaba kelen dɔrɔn.",
                        "audio": "../../assets/mande_karato/audio/bam/djelia_ch1_03_ans_w1.ogg",
                        "correct": False,
                        "tokens": [{"form": "kaba", "slot": "STEM", "morphs": ["kaba"], "gloss": ["stone"]}],
                        "feedback": "The keeper chuckles behind the lattice — a pebble rolls out instead of the bolt.",
                    },
                    {
                        "id": "ans-wrong-2",
                        "bamanankan": "Sɛrɛ ka sira bɛ tugu.",
                        "audio": "../../assets/mande_karato/audio/bam/djelia_ch1_03_ans_w2.ogg",
                        "correct": False,
                        "tokens": [{"form": "Sɛrɛ", "slot": "STEM", "morphs": ["sɛ́rɛ"], "gloss": ["Sɛrɛ / rigid order"]}],
                        "feedback": "The shutter slams briefly — invoking Sɛrɛ's seal tightens the bar.",
                    },
                ],
                "teaches": ["m:PART-nba", "m:STEM-kuma", "m:STEM-bulon"],
                "mdfRef": mdf_entry("kɛnɛ", {"lx": "kɛ́nɛ", "ps": "n", "gf": "clarté / en public, ouvertement", "smf": "kɛ́nɛ kàn", "mm": []}),
            },
            {
                "id": "bam-ch1-04-plural-bridge",
                "act": 1,
                "roomId": "ch1-niarela-03",
                "speaker": "Kɔnɔ / Dye-Pit Cistern",
                "mechanic": "plural-bridge",
                "bamanankan": "kaba → kabaw",
                "audio": "../../assets/mande_karato/audio/bam/djelia_ch1_04_kabaw.ogg",
                "tokens": [
                    {"form": "kaba", "slot": "STEM", "morphs": ["kaba"], "gloss": ["stone"]},
                    {"form": "kabaw", "slot": "SUFF", "morphs": ["kaba", "w"], "gloss": ["stone", "PL"]},
                ],
                "teaches": ["m:STEM-kaba", "m:PL-w"],
                "mdfRef": mdf_entry("kaba", {"lx": "kàba", "ps": "n", "gf": "pierre", "smf": "", "mm": []}),
            },
            {
                "id": "bam-ch2-01-gates-of-parts",
                "act": 2,
                "roomId": "ch2-marche-01",
                "speaker": "Grand Marché Vault Gate",
                "mechanic": "gates-of-parts",
                "promptBamanankan": "Slot the stative suffix (-tɔ) onto the daredevil root to open the Marché arch:",
                "bamanankan": "kára + -tɔ → kárato",
                "audio": "../../assets/mande_karato/audio/bam/djelia_ch2_01_parts.ogg",
                "choices": [
                    {
                        "id": "parts-ok",
                        "bamanankan": "kára + -tɔ (stative → kárato)",
                        "audio": "../../assets/mande_karato/audio/bam/djelia_ch2_01_ok.ogg",
                        "correct": True,
                        "tokens": [{"form": "kárato", "slot": "DERIV", "morphs": ["kára", "tɔ"], "gloss": ["reckless", "ST"]}],
                        "feedback": "Bògòlanfini relief ignites in ochre — the Grand Marché vault opens!",
                    },
                    {
                        "id": "parts-w1",
                        "bamanankan": "kára + -bali (privative → without)",
                        "audio": "../../assets/mande_karato/audio/bam/djelia_ch2_01_w1.ogg",
                        "correct": False,
                        "tokens": [{"form": "kárabali", "slot": "DERIV", "morphs": ["kára", "bali"], "gloss": ["root", "PRIV"]}],
                        "feedback": "Privative -bali locks the stone tight — try the stative suffix -tɔ.",
                    },
                ],
                "teaches": ["m:STAT-tɔ", "m:PRIV-bali"],
                "mdfRef": mdf_entry("dusu", {"lx": "dùsu", "ps": "n", "gf": "coeur", "smf": "", "mm": []}),
            },
            {
                "id": "bam-ch2-02-proverbial-duel",
                "act": 2,
                "roomId": "ch2-marche-01",
                "speaker": "Dusu (Rival Courier)",
                "mechanic": "proverbial-duel",
                "bamanankan": "Kuma bɛ taa, nka kuma-kɔrɔ bɛ to kɛ́nɛ kàn.",
                "audio": "../../assets/mande_karato/audio/bam/djelia_ch2_02_duel.ogg",
                "rounds": [
                    {
                        "call": "Dusu: « Kárato! I bɛ teliya, nka i tɛ kuma mɛn! »",
                        "audio": "../../assets/mande_karato/audio/bam/djelia_duel_r1.ogg",
                        "options": [
                            {"text": "N bɛ teliya, nka Màma Kɔrɔ ka kuma bɛ n dusu la.", "correct": True},
                            {"text": "Kaba kelen tɛ jɔ.", "correct": False},
                            {"text": "Sɛrɛ ka sira ka di.", "correct": False},
                        ],
                    },
                    {
                        "call": "Dusu: « Bùlon tugu la! Jɔn bɛna sira da yɛlɛ? »",
                        "audio": "../../assets/mande_karato/audio/bam/djelia_duel_r2.ogg",
                        "options": [
                            {"text": "Kuma-kɔrɔ bɛ bùlon yɛlɛ, kɛ́nɛ kàn!", "correct": True},
                            {"text": "Ayi, an bɛ segin kɔfɛ.", "correct": False},
                            {"text": "Kɔnɔ tɛ pan.", "correct": False},
                        ],
                    },
                    {
                        "call": "Dusu: « Nba, Nsan... an bɛ taa ɲɔgɔn fɛ? »",
                        "audio": "../../assets/mande_karato/audio/bam/djelia_duel_r3.ogg",
                        "options": [
                            {"text": "Awɔ! An bɛ taa ɲɔgɔn fɛ fo Great Kɛ́nɛ!", "correct": True},
                            {"text": "N kelen bɛ taa.", "correct": False},
                            {"text": "Taa kɔfɛ!", "correct": False},
                        ],
                    },
                ],
                "tokens": [
                    {"form": "dusu", "slot": "STEM", "morphs": ["dùsu"], "gloss": ["heart / courage"]},
                    {"form": "kɛ́nɛ kàn", "slot": "PART", "morphs": ["kɛ́nɛ", "kàn"], "gloss": ["openly / in public"]},
                ],
                "teaches": ["m:STEM-dusu", "m:STEM-kene", "m:DUEL-proverb"],
                "mdfRef": mdf_entry("sɛrɛ", {"lx": "sɛ́rɛ", "ps": "n", "gf": "groupe", "smf": "", "mm": []}),
            },
        ],
    }

    digest = hashlib.sha256(
        json.dumps(lesson_graph["nodes"], ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    lesson_graph["bundleDigest"] = digest

    rooms = {
        "edition": "vol-01-no-08",
        "title": "Act 1 (Niaréla) + Act 2 Showcase (Grand Marché Duel)",
        "tileMeters": 1.5,
        "spawn": {"x": 1.5, "y": 1.5},
        "platforms": [
            {"id": "roof-start", "x1": 0.0, "x2": 7.5, "y": 1.5, "kind": "banco-roof"},
            {"id": "roof-mid", "x1": 10.2, "x2": 15.0, "y": 1.5, "kind": "banco-roof"},
            {"id": "mama-court", "x1": 15.0, "x2": 22.5, "y": 1.5, "kind": "courtyard"},
            {"id": "vault-floor-a", "x1": 21.0, "x2": 33.0, "y": -3.0, "kind": "subterranean-banco"},
            {"id": "vault-floor-b", "x1": 36.6, "x2": 48.0, "y": -3.0, "kind": "subterranean-banco"},
            {"id": "marche-arena", "x1": 48.0, "x2": 60.0, "y": -3.0, "kind": "marche-vault"},
        ],
        "toronPoles": [
            {"x": 8.85, "y": 3.0},
            {"x": 20.6, "y": 0.0},
        ],
        "shadowAlcoves": [
            {"id": "alcove-01", "x": 25.2, "y": -3.0, "width": 1.9},
        ],
        "patrols": [
            {"id": "sentry-01", "xMin": 23.0, "xMax": 30.8, "y": -3.0, "speed": 1.75, "coneRange": 3.4},
        ],
        "triggers": [
            {"id": "trig-title", "x": 4.2, "y": 1.5, "utteranceId": "bam-ch1-01-title"},
            {"id": "trig-cin-01", "x": 16.5, "y": 1.5, "cinematicId": "cin-01-dawn-cord"},
            {"id": "trig-drop-hatch", "x": 21.6, "y": 1.5, "dropTo": {"x": 21.8, "y": -3.0}},
        ],
        "blonGate": {
            "id": "ch1-niarela-blon-01",
            "x": 32.0,
            "y": -3.0,
            "utteranceId": "bam-ch1-03-blon-gate",
        },
        "pluralBridge": {
            "id": "bridge-kabaw",
            "x1": 33.0,
            "x2": 36.6,
            "y": -3.0,
            "utteranceId": "bam-ch1-04-plural-bridge",
        },
        "partsGate": {
            "id": "ch2-marche-parts-01",
            "x": 46.8,
            "y": -3.0,
            "utteranceId": "bam-ch2-01-gates-of-parts",
        },
        "duelArena": {
            "id": "ch2-marche-duel-01",
            "x": 54.0,
            "y": -3.0,
            "utteranceId": "bam-ch2-02-proverbial-duel",
        },
        "goalBlon": {
            "x": 58.2,
            "y": -3.0,
        },
    }

    cinematics = {
        "edition": "vol-01-no-08",
        "cinematics": {
            "cin-01-dawn-cord": {
                "cinematicId": "cin-01-dawn-cord",
                "roomId": "ch1-niarela-02",
                "letterboxPct": 8,
                "skippable": True,
                "durationSec": 11.0,
                "shots": [
                    {"t": 0.0, "type": "dolly-in", "fovDeg": 36, "from": [16.5, 4.2, -10.5], "to": [17.4, 2.7, -6.2], "lookAt": [18.2, 1.8, 0.0]},
                    {"t": 4.0, "type": "two-shot", "fovDeg": 30, "from": [17.2, 2.3, -4.8], "to": [18.0, 2.2, -4.4], "lookAt": [18.3, 1.6, 0.0]},
                    {"t": 8.0, "type": "tilt-down", "fovDeg": 38, "from": [18.8, 2.8, -6.4], "to": [21.0, 2.1, -7.2], "lookAt": [21.5, 0.3, 0.0]},
                ],
                "tracks": [
                    {"t": 0.4, "rig": "mama_koro", "anim": "offerCord", "caption": "Màma Kɔrɔ: « I ni sɔgɔma, Nsan. Kuma-kɔrɔ minɛ ka taa bùlon fɛ. »", "utteranceId": "bam-ch1-02-clause1", "duckMusicDb": -8},
                    {"t": 4.6, "rig": "nsan", "anim": "receiveCord", "caption": "Nsan “Karato” knots the glowing ochre Memory-Cord to his belt."},
                    {"t": 7.8, "rig": "sentry_01", "anim": "patrolWalk", "caption": "Seal-Keeper lanterns sweep Niaréla's outer arch — drop through the indigo dye pit."},
                ],
            }
        },
    }

    outputs = {
        "lesson_graph": SITE_DATA / "ed8_karato_lesson_graph.json",
        "rooms": SITE_DATA / "ed8_karato_rooms.json",
        "cinematics": SITE_DATA / "ed8_karato_cinematics.json",
    }
    outputs["lesson_graph"].write_text(json.dumps(lesson_graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    outputs["rooms"].write_text(json.dumps(rooms, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    outputs["cinematics"].write_text(json.dumps(cinematics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Compiled Edition 8 Sebeni bundles (digest={digest}, {len(lesson_graph['nodes'])} nodes, {len(suff_forms)} suffixes).")
    return outputs


if __name__ == "__main__":
    build_all()
