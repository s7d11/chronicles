"""Verification suite for the automated IJCAI-27 archival journal compiler and README parity."""

from __future__ import annotations

import ast
import json
from pathlib import Path
import subprocess

from journal_compiler.application.builder import build_compendium
from journal_compiler.domain.schema import classify_volume, escape_latex, tex_macro
from journal_compiler.domain.synthesis import compute_volume_rollups, normalize_editions

ROOT = Path(__file__).resolve().parents[1]


def test_domain_layer_clean_architecture_isolation() -> None:
    forbidden = {"os", "pathlib", "subprocess", "urllib", "httpx", "requests", "shutil", "zipfile"}
    domain_dir = ROOT / "journal_compiler" / "domain"
    py_files = sorted(domain_dir.glob("*.py"))
    assert len(py_files) >= 2
    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden, f"{py_file.name} imports {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in forbidden, f"{py_file.name} imports {node.module}"


def test_latex_escaping_and_macro_generation() -> None:
    assert escape_latex("A & B 100% #1_ok") == r"A \& B 100\% \#1\_ok"
    assert tex_macro("ChronTest", "42%") == r"\newcommand{\ChronTest}{42\%}"
    assert classify_volume("vol-01-no-07", True) == "Vol. I"
    assert classify_volume("vol-02-no-05", True) == "Vol. II"
    assert classify_volume("vol-03-no-01", True) == "Vol. III"
    assert classify_volume("ijcai-compendium", False) == "Supplement"


def test_volume_rollups_from_live_manifest() -> None:
    raw = json.loads((ROOT / "site" / "data" / "editions.json").read_text(encoding="utf-8"))
    entries = normalize_editions(raw)
    rollups = {r.volume: r for r in compute_volume_rollups(entries)}
    assert rollups["Vol. I"].numbered_count == 10
    assert rollups["Vol. II"].numbered_count == 5
    assert rollups["Vol. III"].numbered_count == 1


def test_ijcai27_compendium_build_and_pdf_integrity() -> None:
    result = build_compendium(ROOT, compile_pdf=True, sync_site=True, allow_kit_download=False)
    assert result["pdf_compiled"] is True, result.get("log_tail")
    assert result["numbered_editions"] == 16
    assert result["total_lean_theorems"] >= 34
    assert result["undefined_refs"] == []
    assert result["undefined_citations"] == []
    assert "612 x 792" in result["pdf_page_size"]
    assert result["pdf_pages"] >= 7

    hosted_pdf = ROOT / "site" / "supplements" / "chronicles_ijcai27_compendium.pdf"
    assert hosted_pdf.is_file() and hosted_pdf.stat().st_size > 100_000

    site_json = json.loads((ROOT / "site" / "data" / "ijcai_compendium.json").read_text(encoding="utf-8"))
    assert site_json["compile_ok"] is True
    assert site_json["totals"]["numbered_editions"] == 16


def test_readme_documents_all_numbered_editions_and_ijcai_compendium() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    manifest = json.loads((ROOT / "site" / "data" / "editions.json").read_text(encoding="utf-8"))
    for item in manifest:
        if item.get("is_edition") or item["id"] == "ijcai-compendium":
            assert item["id"] in readme or item["url"] in readme, (
                f"README.md omits {item['id']} ({item['url']})"
            )


def test_ijcai_supplement_newsprint_dom_contract() -> None:
    html = (ROOT / "site" / "supplements" / "ijcai-compendium.html").read_text(encoding="utf-8")
    for required in (
        'data-theme="newsprint"',
        'data-root=".."',
        'data-page-id="ijcai-compendium"',
        'id="themeToggle"',
        'data-chronicle-nav="1"',
        '<header class="masthead">',
        '<footer class="colophon">',
        '../assets/chronicle.js',
        'chronicles_ijcai27_compendium.pdf',
        'cPapersByVolume',
    ):
        assert required in html, f"Missing {required} in ijcai-compendium.html"


def test_standalone_volume_papers_are_distinct_and_complete() -> None:
    import hashlib

    papers_root = ROOT / "site" / "supplements" / "papers"
    pdfs = sorted(papers_root.rglob("*.pdf"))
    assert len(pdfs) == 16, f"Expected 16 standalone PDFs, found {len(pdfs)}"

    digests = set()
    for pdf in pdfs:
        blob = pdf.read_bytes()
        assert len(blob) > 30_000, f"PDF too small: {pdf}"
        digests.add(hashlib.sha256(blob).hexdigest())
    assert len(digests) == 16, "Duplicate standalone PDFs detected (TEXINPUTS shadowing bug)!"

    site_json = json.loads((ROOT / "site" / "data" / "ijcai_compendium.json").read_text(encoding="utf-8"))
    assert len(site_json.get("papers") or []) == 16
    assert all(p.get("compiled_ok") is True for p in site_json["papers"])


def test_complete_bound_journal_pdf() -> None:
    bound = ROOT / "site" / "supplements" / "chronicles_complete_journal.pdf"
    assert bound.is_file() and bound.stat().st_size > 200_000

    site_json = json.loads((ROOT / "site" / "data" / "ijcai_compendium.json").read_text(encoding="utf-8"))
    cj = site_json.get("complete_journal") or {}
    assert cj.get("compiled_ok") is True
    assert cj.get("papers_bound") == 16
    assert int(cj.get("pages") or 0) >= 36
    assert "612 x 792" in str(cj.get("page_size") or "")
