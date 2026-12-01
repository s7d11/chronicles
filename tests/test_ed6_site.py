"""Tests for Vol. I · Edition No. 6 broadsheet, Grounding Lab UI, editions.json, and JS/CSS contracts."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT / "site"
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from check_chronicle import validate_chronicle  # noqa: E402

CANONICAL_9_LANGS = ["bam", "bmq", "dts", "ffm", "kao", "mwk", "myk", "spp", "taq"]
EXCLUDED_LANGS = ["bbo", "box", "mos"]


def test_ed6_html_dom_and_attribution_contracts() -> None:
    ed6_index = SITE_DIR / "editions" / "vol-01-no-06" / "index.html"
    ed6_lab = SITE_DIR / "editions" / "vol-01-no-06" / "grounding.html"

    assert ed6_index.is_file()
    assert ed6_lab.is_file()

    idx_txt = ed6_index.read_text(encoding="utf-8")
    lab_txt = ed6_lab.read_text(encoding="utf-8")

    # Broadsheet (non-fullscreen) vs Grounding Lab (fullscreen)
    assert 'data-fullscreen="1"' not in idx_txt.split("id=\"ed6GroundingMount\"")[0]
    assert '<header class="masthead">' in idx_txt
    assert 'data-page-id="vol-01-no-06"' in idx_txt
    assert 'data-fullscreen="1"' in lab_txt
    assert 'data-page-id="ed6-grounding"' in lab_txt

    for page_name, txt in (("vol-01-no-06/index.html", idx_txt), ("vol-01-no-06/grounding.html", lab_txt)):
        assert '<html lang="en" data-theme="newsprint">' in txt, page_name
        assert 'data-root="../.."' in txt, page_name
        assert 'class="sheet"' in txt, page_name
        assert 'class="folio-bar"' in txt, page_name
        assert 'id="themeToggle"' in txt, page_name
        assert 'data-chronicle-nav="1"' in txt, page_name
        assert '<footer class="colophon">' in txt, page_name
        assert "../../assets/favicon-32x32.png" in txt, page_name
        assert "../../assets/favicon-192x192.png" in txt, page_name
        assert "../../assets/apple-touch-icon.png" in txt, page_name
        assert "../../favicon.ico" in txt, page_name
        assert "../../assets/chronicle.js" in txt, page_name
        assert "../../assets/ed6_village.js" in txt, page_name
        assert "../../assets/ed6_grounding.css" in txt, page_name
        assert "../../assets/ed6_grounding.js" in txt, page_name
        assert 'id="ed6GroundingMount"' in txt, page_name
        assert 'data-live-origin="https://chronicles-api.vercel.app"' in txt, page_name

        # Required credits
        for credit in ("Antigravity Team", "Adaption Labs", "NVIDIA Build", "Gemini 4 Hydrogen (High)", "S7D11"):
            assert re.search(re.escape(credit), txt, re.IGNORECASE), f"Missing '{credit}' in {page_name}"
        assert "neon-high-orchestrator" not in txt.lower()


def test_ed6_js_and_css_live_contracts() -> None:
    css_path = SITE_DIR / "assets" / "ed6_grounding.css"
    js_path = SITE_DIR / "assets" / "ed6_grounding.js"
    village_js_path = SITE_DIR / "assets" / "ed6_village.js"
    chron_js_path = SITE_DIR / "assets" / "chronicle.js"
    assert css_path.is_file()
    assert js_path.is_file()
    assert village_js_path.is_file()
    assert chron_js_path.is_file()

    css_txt = css_path.read_text(encoding="utf-8")
    js_txt = js_path.read_text(encoding="utf-8")
    village_txt = village_js_path.read_text(encoding="utf-8")
    chron_txt = chron_js_path.read_text(encoding="utf-8")

    assert "Ed6VillageStage" in village_txt
    assert "three@0.170.0" in village_txt
    assert "palaver_grounding" in village_txt
    for lang in CANONICAL_9_LANGS:
        assert f'lang: "{lang}"' in village_txt

    # CSS contracts: Evening theme support, tabular-nums, reduced motion, responsive mobile
    assert '[data-theme="evening"]' in css_txt
    assert ".ed6-village-stage" in css_txt
    assert "tabular-nums" in css_txt
    assert "prefers-reduced-motion" in css_txt
    assert "@media (max-width: 600px)" in css_txt

    # JS contracts: live API endpoints, 9 canonical languages, 7 steps, all required UI controls & metrics
    assert "https://chronicles-api.vercel.app" in js_txt
    assert "ed6VillageCanvas" in js_txt
    assert "Ed6VillageStage" in js_txt
    assert "/api/vol1-ed6/state" in js_txt
    assert "/api/vol1-ed6/lang" in js_txt
    assert "/api/vol1-ed6/stream" in js_txt
    assert "/api/vol1-ed6/tick" in js_txt
    assert "EventSource" in js_txt
    assert "s7d11/chronicles-vol1-ed6-rules" in js_txt

    for lang in CANONICAL_9_LANGS:
        assert f'"{lang}"' in js_txt
    for bad in EXCLUDED_LANGS:
        assert f'"{bad}"' not in js_txt

    for step in (
        "baseline_a",
        "baseline_b",
        "induce_draft",
        "induce_critique",
        "induce_signoff",
        "post_rule_a",
        "post_rule_b",
    ):
        assert step in js_txt

    for control_label in (
        "Run Live Experiment",
        "Run Next Step",
        "Reset Lang",
        "Observe Live Stream",
        "READY FOR ASSESSMENT",
        "BLEU-4",
        "Smoothed BLEU",
        "BLEU-1",
        "chrF",
        "chrF++",
        "TER",
    ):
        assert control_label in js_txt

    assert "liveEd6Factbox" in chron_txt
    assert "/api/vol1-ed6/state" in chron_txt

    if shutil.which("node"):
        for target_js in (js_path, village_js_path, chron_js_path):
            proc = subprocess.run(["node", "--check", str(target_js)], capture_output=True, text=True)
            assert proc.returncode == 0, proc.stderr


def test_ed6_editions_manifest_and_front_promotion() -> None:
    manifest = json.loads((SITE_DIR / "data" / "editions.json").read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in manifest}

    assert "vol-01-no-06" in by_id
    assert "ed6-grounding" in by_id

    ed6 = by_id["vol-01-no-06"]
    assert ed6["is_edition"] is True
    assert ed6["issue_num"] == 8
    assert ed6["parent_edition"] is None
    assert ed6["url"] == "editions/vol-01-no-06/index.html"
    assert {"vol-01-no-05", "vol-01-no-04", "vol-01-no-01"}.issubset({r["id"] for r in ed6["builds_on"]})

    lab = by_id["ed6-grounding"]
    assert lab["is_edition"] is False
    assert lab["issue_num"] is None
    assert lab["parent_edition"] == "vol-01-no-06"
    assert lab["url"] == "editions/vol-01-no-06/grounding.html"

    front_html = (SITE_DIR / "index.html").read_text(encoding="utf-8")
    assert "editions/vol-01-no-06/index.html" in front_html
    assert "editions/vol-01-no-06/grounding.html" in front_html
    assert "editions/vol-02-no-02/index.html" in front_html
    assert "liveEd6Factbox" in front_html
    assert "liveVol2Ed2Factbox" in front_html

    errors = validate_chronicle(ROOT, check_git_staged=False, check_node=True)
    assert errors == [], f"Chronicle validation errors: {errors}"
