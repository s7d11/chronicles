"""Volume-organized compiler building all 16 standalone IJCAI-27 per-edition papers."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Dict, List, Optional, Sequence

from journal_compiler.infrastructure.deep_sections import build_deep_appendix_for_edition
from journal_compiler.infrastructure.edition_articles import (
    PaperSpec,
    build_all_paper_specs,
    render_standalone_tex,
)
from journal_compiler.infrastructure.loaders import load_chronicle_sources


def _compile_single_paper(paper_dir: Path, shared_kit_dir: Path, publish_pdf: Optional[Path]) -> Dict[str, Any]:
    env = dict(os.environ)
    env["TEXINPUTS"] = f"{paper_dir.resolve()}:{shared_kit_dir.resolve()}:" + env.get("TEXINPUTS", "")
    env["BSTINPUTS"] = f"{paper_dir.resolve()}:{shared_kit_dir.resolve()}:" + env.get("BSTINPUTS", "")

    cmds = [
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
        ["bibtex", "main"],
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
    ]
    ok = True
    log_tail = ""
    for cmd in cmds:
        proc = subprocess.run(
            cmd,
            cwd=str(paper_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )
        log_tail = (proc.stdout + "\n" + proc.stderr)[-900:]
        if proc.returncode != 0:
            ok = False
            break

    log_path = paper_dir / "main.log"
    undef_refs: List[str] = []
    undef_cites: List[str] = []
    if log_path.is_file():
        ltxt = log_path.read_text(encoding="utf-8", errors="replace")
        undef_refs = sorted(set(re.findall(r"Reference `([^']+)' on page \d+ undefined", ltxt)))
        undef_cites = sorted(set(re.findall(r"Citation `([^']+)' on page \d+ undefined", ltxt)))

    pdf_path = paper_dir / "main.pdf"
    pages = 0
    if shutil.which("pdfinfo") and pdf_path.is_file():
        info = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True, check=False)
        for line in info.stdout.splitlines():
            if line.startswith("Pages:"):
                val = line.split(":", 1)[1].strip()
                if val.isdigit():
                    pages = int(val)

    if ok and pdf_path.is_file() and publish_pdf is not None:
        publish_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf_path, publish_pdf)

    return {
        "ok": bool(ok and pdf_path.is_file() and not undef_refs and not undef_cites),
        "pages": pages,
        "undefined_refs": undef_refs,
        "undefined_citations": undef_cites,
        "pdf_path": str(pdf_path),
        "published_pdf": str(publish_pdf) if (publish_pdf and ok) else "",
        "log_tail": "" if ok else log_tail,
    }


def _dedupe_bib_entries(entries: Sequence[str]) -> str:
    seen: set[str] = set()
    kept: List[str] = []
    for entry in entries:
        m = re.match(r"@\w+\{([^,\s]+)", entry.strip())
        key = m.group(1) if m else entry[:32]
        if key not in seen:
            seen.add(key)
            kept.append(entry.strip())
    return "\n\n".join(kept) + "\n"


def build_edition_papers(
    repo_root: Path,
    *,
    compile_pdf: bool = True,
    sync_site: bool = True,
    volume_filter: Optional[str] = None,
    edition_filter: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate (and optionally compile) standalone IJCAI-27 articles organized by volume."""
    raw_manifest, raw_data, _suites, prov_sha, gen_utc = load_chronicle_sources(repo_root)
    all_specs = build_all_paper_specs(raw_manifest, raw_data)

    selected: List[PaperSpec] = []
    for sp in all_specs:
        if volume_filter and sp.volume_slug != volume_filter:
            continue
        if edition_filter and sp.edition_id != edition_filter:
            continue
        selected.append(sp)

    shared_kit_dir = repo_root / "reports" / "ijcai_compendium"
    base_out = repo_root / "reports" / "ijcai_papers"
    results: List[Dict[str, Any]] = []

    for sp in selected:
        pdir = base_out / sp.volume_slug / sp.edition_id
        (pdir / "tables").mkdir(parents=True, exist_ok=True)
        (pdir / "data").mkdir(parents=True, exist_ok=True)

        deep = build_deep_appendix_for_edition(sp.edition_id, repo_root, raw_data)
        for dat_name, dat_content in (deep.get("extra_dats") or {}).items():
            (pdir / "data" / dat_name).write_text(dat_content + "\n", encoding="utf-8")

        (pdir / "tables" / "main_table.tex").write_text(sp.table_tex + "\n", encoding="utf-8")
        (pdir / "data" / "main_series.dat").write_text(sp.figure_dat + "\n", encoding="utf-8")
        (pdir / "references.bib").write_text(_dedupe_bib_entries(sp.bib_entries), encoding="utf-8")
        (pdir / "main.tex").write_text(render_standalone_tex(sp, extra_tex=str(deep.get("extra_tex") or "")), encoding="utf-8")

        pub_target = (repo_root / "site" / "supplements" / "papers" / sp.volume_slug / f"{sp.edition_id}.pdf") if sync_site else None
        if compile_pdf:
            cres = _compile_single_paper(pdir, shared_kit_dir, pub_target)
        else:
            cres = {"ok": True, "pages": 0, "undefined_refs": [], "undefined_citations": [], "pdf_path": "", "published_pdf": "", "log_tail": ""}

        results.append(
            {
                "edition_id": sp.edition_id,
                "volume": sp.volume_slug,
                "volume_label": sp.volume_label,
                "issue_num": sp.issue_num,
                "vol_issue": sp.vol_issue_label,
                "date": sp.date,
                "title": sp.title,
                "pdf_url": f"papers/{sp.volume_slug}/{sp.edition_id}.pdf",
                "source_dir": f"reports/ijcai_papers/{sp.volume_slug}/{sp.edition_id}",
                "compiled_ok": cres["ok"],
                "pages": cres["pages"],
                "undefined_refs": cres["undefined_refs"],
                "undefined_citations": cres["undefined_citations"],
                "log_tail": cres["log_tail"],
            }
        )

    # Save index manifest inside site/data/ijcai_compendium.json when syncing site
    if sync_site:
        idx_path = repo_root / "site" / "data" / "ijcai_compendium.json"
        if idx_path.is_file():
            data = json.loads(idx_path.read_text(encoding="utf-8"))
        else:
            data = {}
        # Merge updated entries by edition_id so single-edition rebuilds preserve sibling papers
        existing_map = {p["edition_id"]: p for p in (data.get("papers") or [])}
        for r in results:
            existing_map[r["edition_id"]] = {k: v for k, v in r.items() if k != "log_tail"}
        merged = sorted(existing_map.values(), key=lambda x: (x["volume"], x["issue_num"]))
        data["papers"] = merged
        data["papers_count"] = len(merged)
        data["papers_updated_utc"] = gen_utc
        data["papers_provenance_sha256"] = prov_sha
        idx_path.parent.mkdir(parents=True, exist_ok=True)
        idx_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    ok_count = sum(1 for r in results if r["compiled_ok"])
    return {
        "generated_utc": gen_utc,
        "provenance_sha256": prov_sha,
        "total_selected": len(results),
        "compiled_ok_count": ok_count,
        "all_ok": ok_count == len(results),
        "papers": results,
    }
