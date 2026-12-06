"""Automated verification suite for The Sebeni Chronicle Vol. I, Edition No. 8 (Mande Karato)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SITE = REPO_ROOT / "site"
ED8_DIR = SITE / "editions/vol-01-no-08"
ASSETS_DIR = SITE / "assets/mande_karato"


def test_ed8_sebeni_data_cross_references():
    lesson = json.loads((SITE / "data/ed8_karato_lesson_graph.json").read_text(encoding="utf-8"))
    rooms = json.loads((SITE / "data/ed8_karato_rooms.json").read_text(encoding="utf-8"))
    cins = json.loads((SITE / "data/ed8_karato_cinematics.json").read_text(encoding="utf-8"))

    assert lesson["edition"] == "vol-01-no-08"
    assert lesson["lang"] == "bam"
    assert lesson["audioPipeline"] == "djelia-tts-demo"
    assert lesson["cordUnlockedAfter"] == rooms["blonGate"]["id"]
    assert len(lesson["sebeniSource"]["attestedSuffixes"]) >= 15

    node_ids = {n["id"] for n in lesson["nodes"]}
    for key in ("blonGate", "pluralBridge", "partsGate", "duelArena"):
        assert rooms[key]["utteranceId"] in node_ids, f"Missing utterance for {key}"

    for tr in rooms["triggers"]:
        if "utteranceId" in tr:
            assert tr["utteranceId"] in node_ids
        if "cinematicId" in tr:
            assert tr["cinematicId"] in cins["cinematics"]

    for cin in cins["cinematics"].values():
        assert len(cin["shots"]) >= 3
        for tk in cin["tracks"]:
            if "utteranceId" in tk:
                assert tk["utteranceId"] in node_ids


def test_ed8_plates_are_valid_jpegs():
    plates_dir = ASSETS_DIR / "plates"
    jpegs = sorted(plates_dir.glob("*.jpg"))
    assert len(jpegs) == 8, f"Expected 8 plates, found {len(jpegs)}"
    for p in jpegs:
        assert p.read_bytes()[:3] == b"\xff\xd8\xff", f"Invalid JPEG header: {p.name}"


def test_ed8_sculpted_sprites_are_valid_pngs():
    sprites_dir = ASSETS_DIR / "sprites"
    expected = {
        "nsan-portrait.png",
        "nsan-pop-idle.png",
        "nsan-pop-run.png",
        "nsan-pop-leap.png",
        "mama-koro-sprite.png",
        "sentry-sprite.png",
        "dusu-sprite.png",
        "kono-sprite.png",
    }
    found = {p.name for p in sprites_dir.glob("*.png")}
    assert expected.issubset(found), f"Missing sculpted sprites: {expected - found}"
    for name in expected:
        raw = (sprites_dir / name).read_bytes()
        assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {name}"


def test_ed8_engine_js_syntax():
    node = shutil.which("node")
    assert node is not None, "node binary required to validate ES modules"
    modules = sorted((ASSETS_DIR / "engine").glob("*.js"))
    assert len(modules) == 10, f"Expected 10 engine modules, found {len(modules)}"
    for mod in modules:
        proc = subprocess.run([node, "--check", str(mod)], capture_output=True, text=True)
        assert proc.returncode == 0, f"Syntax error in {mod.name}: {proc.stderr}"


def test_ed8_pages_and_bible_svgs():
    expected_pages = {
        "index.html": "vol-01-no-08",
        "play.html": "ed8-karato-stage",
        "dos.html": "ed8-dos-observatory",
        "bible.html": "ed8-story-bible",
    }
    for fname, page_id in expected_pages.items():
        html = (ED8_DIR / fname).read_text(encoding="utf-8")
        assert 'data-theme="newsprint"' in html
        assert f'data-page-id="{page_id}"' in html
        assert 'id="themeToggle"' in html
        assert 'data-chronicle-nav="1"' in html
        assert "../../assets/chronicle.js" in html

    bible_html = (ED8_DIR / "bible.html").read_text(encoding="utf-8")
    assert 'class="ed-subnav"' in bible_html
    svgs = re.findall(r"<svg\b.*?</svg>", bible_html, re.S)
    assert len(svgs) == 3
    for svg in svgs:
        ET.fromstring(svg)
    imgs = re.findall(r'src="(\.\./\.\./assets/mande_karato/plates/[^"]+)"', bible_html)
    assert len(imgs) == 8
    for rel in imgs:
        assert (ED8_DIR / rel).is_file(), f"Missing plate referenced in bible.html: {rel}"


def test_ed8_registered_and_promoted():
    editions = json.loads((SITE / "data/editions.json").read_text(encoding="utf-8"))
    by_id = {e["id"]: e for e in editions}
    assert "vol-01-no-08" in by_id
    assert by_id["vol-01-no-08"]["issue_num"] == 10
    assert by_id["ed8-karato-stage"]["parent_edition"] == "vol-01-no-08"
    assert by_id["ed8-story-bible"]["parent_edition"] == "vol-01-no-08"

    front = (SITE / "index.html").read_text(encoding="utf-8")
    assert "editions/vol-01-no-08/index.html" in front
    assert "Edition No. 8" in front
