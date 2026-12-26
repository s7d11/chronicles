"""Verify bidirectional cross-edition navigation, Chronicle validator, and agent hooks."""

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

from check_chronicle import _compute_reverse_edges, validate_chronicle  # noqa: E402


def _make_html(
    *,
    data_root: str,
    page_id: str,
    theme: str = "newsprint",
    nav_attr: str = 'data-chronicle-nav="1"',
    extra_body: str = "",
) -> str:
    prefix = "" if data_root == "." else f"{data_root}/"
    return (
        f'<!DOCTYPE html><html lang="en" data-theme="{theme}"><head><meta charset="utf-8"/></head>'
        f'<body data-root="{data_root}" data-page-id="{page_id}">'
        f'<div class="sheet"><div class="folio-bar"><button id="themeToggle"></button></div>'
        f'<header class="masthead"></header>'
        f'<nav class="ed-nav" {nav_attr}></nav>'
        f"{extra_body}"
        f'<footer class="colophon"></footer></div>'
        f'<script src="{prefix}assets/chronicle.js"></script></body></html>'
    )


def _seed_minimal_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "site" / "data").mkdir(parents=True)
    (repo / "site" / "assets").mkdir(parents=True)
    (repo / "site" / "editions" / "vol-01-no-01").mkdir(parents=True)
    (repo / "site" / "editions" / "vol-01-no-02").mkdir(parents=True)
    (repo / "site" / "assets" / "chronicle.js").write_text("console.log('ok');\n", encoding="utf-8")

    (repo / "site" / "index.html").write_text(
        _make_html(
            data_root=".",
            page_id="front",
            extra_body='<a href="editions/vol-01-no-02/index.html">Edition No. 2</a>',
        ),
        encoding="utf-8",
    )
    (repo / "site" / "editions" / "vol-01-no-01" / "index.html").write_text(
        _make_html(data_root="../..", page_id="vol-01-no-01"),
        encoding="utf-8",
    )
    (repo / "site" / "editions" / "vol-01-no-02" / "index.html").write_text(
        _make_html(data_root="../..", page_id="vol-01-no-02"),
        encoding="utf-8",
    )
    manifest = [
        {
            "id": "vol-01-no-02",
            "short_title": "Edition No. 2",
            "issue_num": 2,
            "is_edition": True,
            "parent_edition": None,
            "vol_issue": "VOL. I · NO. 2",
            "date": "2026-11-25",
            "title": "Edition No. 2 Title",
            "summary": "Summary 2",
            "url": "editions/vol-01-no-02/index.html",
            "kind": "Lead Edition",
            "tagCls": "api",
            "builds_on": [{"id": "vol-01-no-01", "note": "Builds on Edition No. 1."}],
        },
        {
            "id": "vol-01-no-01",
            "short_title": "Edition No. 1",
            "issue_num": 1,
            "is_edition": True,
            "parent_edition": None,
            "vol_issue": "VOL. I · NO. 1",
            "date": "2026-11-24",
            "title": "Edition No. 1 Title",
            "summary": "Summary 1",
            "url": "editions/vol-01-no-01/index.html",
            "kind": "Lead Edition",
            "tagCls": "sebeni",
            "builds_on": [],
        },
    ]
    (repo / "site" / "data" / "editions.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return repo


def test_editions_manifest_graph_integrity() -> None:
    manifest = json.loads((SITE_DIR / "data" / "editions.json").read_text(encoding="utf-8"))
    assert len(manifest) >= 5
    by_id = {item["id"]: item for item in manifest}

    ed2_refs = {r["id"] for r in by_id["vol-01-no-02"].get("builds_on", [])}
    assert "vol-01-no-01" in ed2_refs
    assert "morphotactics-supplement" in ed2_refs

    rev = _compute_reverse_edges(manifest)
    assert "vol-01-no-02" in rev["vol-01-no-01"]
    assert "vol-01-no-02" in rev["morphotactics-supplement"]
    assert "ed2-theater" in rev["vol-01-no-02"]

    assert "vol-01-no-05" in by_id
    assert "ed5-observatory" in by_id
    ed5 = by_id["vol-01-no-05"]
    assert ed5["is_edition"] is True
    assert ed5["issue_num"] == 6
    assert ed5["parent_edition"] is None
    assert ed5["vol_issue"] == "VOL. I · NO. 5"
    assert ed5["url"] == "editions/vol-01-no-05/index.html"
    ed5_refs = {r["id"] for r in ed5.get("builds_on", [])}
    assert {
        "vol-01-no-01",
        "mali13-leaderboard",
        "vol-01-no-03",
        "vol-01-no-04",
        "morphotactics-supplement",
    }.issubset(ed5_refs)

    ed5_obs = by_id["ed5-observatory"]
    assert ed5_obs["is_edition"] is False
    assert ed5_obs["issue_num"] is None
    assert ed5_obs["parent_edition"] == "vol-01-no-05"
    assert ed5_obs["url"] == "editions/vol-01-no-05/observatory.html"
    assert "vol-01-no-05" in rev["vol-01-no-01"]
    assert "vol-01-no-05" in rev["vol-01-no-04"]
    assert "ed5-observatory" in rev["vol-01-no-05"]

    assert "vol-02-no-02" in by_id
    assert "vol2-ed2-village" in by_id
    vol2_ed2 = by_id["vol-02-no-02"]
    assert vol2_ed2["is_edition"] is True
    assert vol2_ed2["issue_num"] == 7
    assert vol2_ed2["parent_edition"] is None
    assert vol2_ed2["vol_issue"] == "VOL. II · NO. 2"
    assert vol2_ed2["short_title"] == "Vol. II · No. 2"
    assert vol2_ed2["url"] == "editions/vol-02-no-02/index.html"
    vol2_ed2_refs = {r["id"] for r in vol2_ed2.get("builds_on", [])}
    assert {"vol-02-no-01", "vol-01-no-04", "vol-01-no-05"}.issubset(vol2_ed2_refs)

    vol2_village = by_id["vol2-ed2-village"]
    assert vol2_village["is_edition"] is False
    assert vol2_village["issue_num"] is None
    assert vol2_village["parent_edition"] == "vol-02-no-02"
    assert vol2_village["url"] == "editions/vol-02-no-02/village.html"
    assert "vol-02-no-02" in rev["vol-02-no-01"]
    assert "vol-02-no-02" in rev["vol-01-no-04"]
    assert "vol-02-no-02" in rev["vol-01-no-05"]
    assert "vol2-ed2-village" in rev["vol-02-no-02"]

    assert "vol-01-no-06" in by_id
    assert "ed6-grounding" in by_id
    ed6 = by_id["vol-01-no-06"]
    assert ed6["is_edition"] is True
    assert ed6["issue_num"] == 8
    assert ed6["parent_edition"] is None
    assert ed6["vol_issue"] == "VOL. I · NO. 6"
    assert ed6["short_title"] == "Edition No. 6"
    assert ed6["url"] == "editions/vol-01-no-06/index.html"
    ed6_refs = {r["id"] for r in ed6.get("builds_on", [])}
    assert {"vol-01-no-05", "vol-01-no-04", "vol-01-no-01"}.issubset(ed6_refs)

    ed6_lab = by_id["ed6-grounding"]
    assert ed6_lab["is_edition"] is False
    assert ed6_lab["issue_num"] is None
    assert ed6_lab["parent_edition"] == "vol-01-no-06"
    assert ed6_lab["url"] == "editions/vol-01-no-06/grounding.html"
    assert "vol-01-no-06" in rev["vol-01-no-05"]
    assert "vol-01-no-06" in rev["vol-01-no-04"]
    assert "vol-01-no-06" in rev["vol-01-no-01"]
    assert "ed6-grounding" in rev["vol-01-no-06"]

    assert "vol-01-no-07" in by_id
    assert "ed7-arena" in by_id
    ed7 = by_id["vol-01-no-07"]
    assert ed7["is_edition"] is True
    assert ed7["issue_num"] == 9
    assert ed7["parent_edition"] is None
    assert ed7["vol_issue"] == "VOL. I · NO. 7"
    assert ed7["short_title"] == "Edition No. 7"
    assert ed7["url"] == "editions/vol-01-no-07/index.html"
    ed7_refs = {r["id"] for r in ed7.get("builds_on", [])}
    assert {"vol-01-no-06", "vol-01-no-04", "vol-01-no-03", "vol-01-no-02"}.issubset(ed7_refs)

    ed7_obs = by_id["ed7-arena"]
    assert ed7_obs["is_edition"] is False
    assert ed7_obs["issue_num"] is None
    assert ed7_obs["parent_edition"] == "vol-01-no-07"
    assert ed7_obs["url"] == "editions/vol-01-no-07/arena.html"
    assert "vol-01-no-07" in rev["vol-01-no-06"]
    assert "ed7-arena" in rev["vol-01-no-07"]

    assert "vol-01-no-08" in by_id
    assert "ed8-karato-stage" in by_id
    assert "ed8-story-bible" in by_id
    ed8 = by_id["vol-01-no-08"]
    assert ed8["is_edition"] is True
    assert ed8["issue_num"] == 10
    assert ed8["parent_edition"] is None
    assert ed8["vol_issue"] == "VOL. I · NO. 8"
    assert ed8["short_title"] == "Edition No. 8"
    assert ed8["url"] == "editions/vol-01-no-08/index.html"
    ed8_refs = {r["id"] for r in ed8.get("builds_on", [])}
    assert {"vol-01-no-07", "vol-01-no-04", "vol-01-no-03"}.issubset(ed8_refs)
    assert "vol-01-no-08" in rev["vol-01-no-07"]
    assert "ed8-karato-stage" in rev["vol-01-no-08"]
    assert "ed8-story-bible" in rev["vol-01-no-08"]

    assert "vol-01-no-09" in by_id
    assert "ed9-karato-engine" in by_id
    ed9 = by_id["vol-01-no-09"]
    assert ed9["is_edition"] is True
    assert ed9["issue_num"] == 11
    assert ed9["parent_edition"] is None
    assert ed9["vol_issue"] == "VOL. I · NO. 9"
    assert ed9["short_title"] == "Edition No. 9"
    assert ed9["url"] == "editions/vol-01-no-09/index.html"
    ed9_refs = {r["id"] for r in ed9.get("builds_on", [])}
    assert {"vol-01-no-08", "vol-01-no-07", "vol-01-no-03"}.issubset(ed9_refs)

    ed9_stage = by_id["ed9-karato-engine"]
    assert ed9_stage["is_edition"] is False
    assert ed9_stage["issue_num"] is None
    assert ed9_stage["parent_edition"] == "vol-01-no-09"
    assert ed9_stage["url"] == "editions/vol-01-no-09/play.html"
    assert "vol-01-no-09" in rev["vol-01-no-08"]
    assert "ed9-karato-engine" in rev["vol-01-no-09"]

    assert "vol-01-no-10" in by_id
    assert "ed10-bulon-hall" in by_id
    ed10 = by_id["vol-01-no-10"]
    assert ed10["is_edition"] is True
    assert ed10["issue_num"] == 12
    assert ed10["parent_edition"] is None
    assert ed10["vol_issue"] == "VOL. I · NO. 10 (FINALE)"
    assert ed10["short_title"] == "Edition No. 10"
    assert ed10["url"] == "editions/vol-01-no-10/index.html"
    ed10_refs = {r["id"] for r in ed10.get("builds_on", [])}
    assert {
        "vol-01-no-09",
        "vol-01-no-08",
        "vol-01-no-07",
        "vol-01-no-06",
        "vol-01-no-05",
        "vol-01-no-04",
        "vol-01-no-03",
        "vol-01-no-02",
        "vol-01-no-01",
    }.issubset(ed10_refs)

    ed10_hall = by_id["ed10-bulon-hall"]
    assert ed10_hall["is_edition"] is False
    assert ed10_hall["issue_num"] is None
    assert ed10_hall["parent_edition"] == "vol-01-no-10"
    assert ed10_hall["url"] == "editions/vol-01-no-10/bulon.html"
    assert "vol-01-no-10" in rev["vol-01-no-09"]
    assert "ed10-bulon-hall" in rev["vol-01-no-10"]

    assert "vol-02-no-03" in by_id
    assert "vol2-ed3-observatory" in by_id
    v2e3 = by_id["vol-02-no-03"]
    assert v2e3["is_edition"] is True
    assert v2e3["issue_num"] == 13
    assert v2e3["parent_edition"] is None
    assert v2e3["vol_issue"] == "VOL. II · NO. 3"
    assert v2e3["short_title"] == "Vol. II · No. 3"
    assert v2e3["url"] == "editions/vol-02-no-03/index.html"
    v2e3_refs = {r["id"] for r in v2e3.get("builds_on", [])}
    assert {"vol-02-no-02", "vol-02-no-01", "vol-01-no-10", "vol-01-no-03"}.issubset(v2e3_refs)

    v2e3_obs = by_id["vol2-ed3-observatory"]
    assert v2e3_obs["is_edition"] is False
    assert v2e3_obs["issue_num"] is None
    assert v2e3_obs["parent_edition"] == "vol-02-no-03"
    assert v2e3_obs["url"] == "editions/vol-02-no-03/observatory.html"
    assert "vol-02-no-03" in rev["vol-02-no-02"]
    assert "vol-02-no-03" in rev["vol-01-no-10"]
    assert "vol2-ed3-observatory" in rev["vol-02-no-03"]

    assert "vol-02-no-04" in by_id
    assert "vol2-ed4-observatory" in by_id
    v2e4 = by_id["vol-02-no-04"]
    assert v2e4["is_edition"] is True
    assert v2e4["issue_num"] == 14
    assert v2e4["parent_edition"] is None
    assert v2e4["vol_issue"] == "VOL. II · NO. 4"
    assert v2e4["short_title"] == "Vol. II · No. 4"
    assert v2e4["url"] == "editions/vol-02-no-04/index.html"
    v2e4_refs = {r["id"] for r in v2e4.get("builds_on", [])}
    assert {"vol-02-no-03", "vol-02-no-02", "vol-02-no-01", "vol-01-no-10", "vol-01-no-03"}.issubset(v2e4_refs)

    v2e4_obs = by_id["vol2-ed4-observatory"]
    assert v2e4_obs["is_edition"] is False
    assert v2e4_obs["issue_num"] is None
    assert v2e4_obs["parent_edition"] == "vol-02-no-04"
    assert v2e4_obs["url"] == "editions/vol-02-no-04/observatory.html"
    assert "vol-02-no-04" in rev["vol-02-no-03"]
    assert "vol2-ed4-observatory" in rev["vol-02-no-04"]

    v3e1 = by_id["vol-03-no-01"]
    assert v3e1["is_edition"] is True
    assert v3e1["issue_num"] == 15
    assert v3e1["parent_edition"] is None
    assert v3e1["vol_issue"] == "VOL. III · NO. 1"
    assert v3e1["short_title"] == "Vol. III · No. 1"
    assert v3e1["url"] == "editions/vol-03-no-01/index.html"
    v3e1_refs = {r["id"] for r in v3e1.get("builds_on", [])}
    assert {"vol-02-no-04", "vol-02-no-03", "vol-01-no-07"}.issubset(v3e1_refs)

    v3e1_chamber = by_id["vol3-ed1-council"]
    assert v3e1_chamber["is_edition"] is False
    assert v3e1_chamber["issue_num"] is None
    assert v3e1_chamber["parent_edition"] == "vol-03-no-01"
    assert v3e1_chamber["url"] == "editions/vol-03-no-01/council.html"
    assert "vol-03-no-01" in rev["vol-02-no-04"]
    assert "vol3-ed1-council" in rev["vol-03-no-01"]

    v3e1_fr = by_id["vol3-ed1-fr"]
    assert v3e1_fr["is_edition"] is False
    assert v3e1_fr["issue_num"] is None
    assert v3e1_fr["parent_edition"] == "vol-03-no-01"
    assert v3e1_fr["url"] == "editions/vol-03-no-01/fr.html"
    assert "vol3-ed1-fr" in rev["vol-03-no-01"]

    assert "vol-02-no-05" in by_id
    assert "vol2-ed5-fr" in by_id
    assert "vol2-ed5-terminal" in by_id
    v2e5 = by_id["vol-02-no-05"]
    assert v2e5["is_edition"] is True
    assert v2e5["issue_num"] == 16
    assert v2e5["parent_edition"] is None
    assert v2e5["vol_issue"] == "VOL. II · NO. 5"
    assert v2e5["short_title"] == "Vol. II · No. 5"
    assert v2e5["url"] == "editions/vol-02-no-05/index.html"
    v2e5_refs = {r["id"] for r in v2e5.get("builds_on", [])}
    assert {"vol-02-no-04", "vol-02-no-03", "vol-02-no-02"}.issubset(v2e5_refs)

    v2e5_fr = by_id["vol2-ed5-fr"]
    assert v2e5_fr["is_edition"] is False
    assert v2e5_fr["issue_num"] is None
    assert v2e5_fr["parent_edition"] == "vol-02-no-05"
    assert v2e5_fr["url"] == "editions/vol-02-no-05/fr.html"
    assert "vol2-ed5-fr" in rev["vol-02-no-05"]

    v2e5_term = by_id["vol2-ed5-terminal"]
    assert v2e5_term["is_edition"] is False
    assert v2e5_term["issue_num"] is None
    assert v2e5_term["parent_edition"] == "vol-02-no-05"
    assert v2e5_term["url"] == "editions/vol-02-no-05/terminal.html"
    assert "vol-02-no-05" in rev["vol-02-no-04"]
    assert "vol2-ed5-terminal" in rev["vol-02-no-05"]

    numbered = [item for item in manifest if item.get("is_edition") and isinstance(item.get("issue_num"), int)]
    latest = max(numbered, key=lambda x: x["issue_num"])
    assert latest["id"] == "vol-02-no-05"
    front_html = (SITE_DIR / "index.html").read_text(encoding="utf-8")
    assert latest["url"] in front_html
    assert latest["short_title"] in front_html or latest["vol_issue"] in front_html
    assert "editions/vol-01-no-07/index.html" in front_html
    assert "editions/vol-02-no-02/index.html" in front_html
    assert "editionsArchiveBody" in front_html
    assert "archiveFilter" in front_html
    assert "live-ribbon" not in front_html


def test_all_html_pages_wire_cross_edition_nav() -> None:
    manifest = json.loads((SITE_DIR / "data" / "editions.json").read_text(encoding="utf-8"))
    known_ids = {item["id"] for item in manifest} | {"front"}
    html_files = sorted(SITE_DIR.rglob("*.html"))
    assert len(html_files) >= 8

    for html_path in html_files:
        text = html_path.read_text(encoding="utf-8")
        m_root = re.search(r'<body[^>]*\bdata-root="([^"]+)"', text)
        m_id = re.search(r'<body[^>]*\bdata-page-id="([^"]+)"', text)
        assert m_root and m_id
        assert m_id.group(1) in known_ids


def test_check_chronicle_passes_on_repo() -> None:
    errors = validate_chronicle(ROOT, check_git_staged=False, check_node=True)
    assert errors == [], f"Unexpected validator errors: {errors}"


def test_check_chronicle_catches_violations(tmp_path: Path) -> None:
    repo = _seed_minimal_repo(tmp_path)
    assert validate_chronicle(repo, check_git_staged=False, check_node=False) == []

    # 1. Unregistered orphan HTML page
    orphan = repo / "site" / "editions" / "orphan.html"
    orphan.write_text(_make_html(data_root="..", page_id="orphan"), encoding="utf-8")
    errs = validate_chronicle(repo, check_git_staged=False, check_node=False)
    assert any("Orphan HTML" in e for e in errs)
    orphan.unlink()

    # 2. Disconnected publication island + layout contract violation
    supp = repo / "site" / "supplements" / "island.html"
    supp.parent.mkdir(parents=True)
    supp.write_text(_make_html(data_root="..", page_id="island", nav_attr=""), encoding="utf-8")
    manifest = json.loads((repo / "site" / "data" / "editions.json").read_text(encoding="utf-8"))
    manifest.append(
        {
            "id": "island",
            "short_title": "Island",
            "issue_num": None,
            "is_edition": False,
            "parent_edition": None,
            "vol_issue": "ISLAND",
            "date": "2026-11-25",
            "title": "Island",
            "summary": "Disconnected",
            "url": "supplements/island.html",
            "kind": "Supplement",
            "tagCls": "slm",
            "builds_on": [],
        }
    )
    (repo / "site" / "data" / "editions.json").write_text(json.dumps(manifest), encoding="utf-8")
    errs = validate_chronicle(repo, check_git_staged=False, check_node=False)
    assert any("Disconnected publication island" in e for e in errs)
    assert any('data-chronicle-nav="1"' in e for e in errs)

    # 3. Stale Front Page when Edition No. 3 exists
    shutil.rmtree(supp.parent)
    ed3_dir = repo / "site" / "editions" / "vol-01-no-03"
    ed3_dir.mkdir(parents=True)
    (ed3_dir / "index.html").write_text(_make_html(data_root="../..", page_id="vol-01-no-03"), encoding="utf-8")
    manifest.pop()
    manifest.insert(
        0,
        {
            "id": "vol-01-no-03",
            "short_title": "Edition No. 3",
            "issue_num": 3,
            "is_edition": True,
            "parent_edition": None,
            "vol_issue": "VOL. I · NO. 3",
            "date": "2026-11-26",
            "title": "Edition No. 3 Title",
            "summary": "Summary 3",
            "url": "editions/vol-01-no-03/index.html",
            "kind": "Lead Edition",
            "tagCls": "api",
            "builds_on": [{"id": "vol-01-no-02", "note": "Continues Edition No. 2."}],
        },
    )
    (repo / "site" / "data" / "editions.json").write_text(json.dumps(manifest), encoding="utf-8")
    errs = validate_chronicle(repo, check_git_staged=False, check_node=False)
    assert any("latest numbered edition 'vol-01-no-03'" in e for e in errs)


def test_antigravity_pre_commit_hook_protocol() -> None:
    hook = ROOT / ".agents" / "hooks" / "pre_commit_gate.py"
    assert hook.is_file()
    for cmd in ("git status --short", 'git commit -m "Dry check"'):
        payload = json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}})
        res = subprocess.run([sys.executable, str(hook)], input=payload, capture_output=True, text=True, check=True)
        out = json.loads(res.stdout.strip())
        assert out["decision"] == "allow", f"Unexpected deny for {cmd}: {out}"
