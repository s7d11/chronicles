"""Progressive PDF Journal Binder: binds all standalone IJCAI-27 edition PDFs into one volume.

Uses TeX Live `pdfpages` for lossless vector binding with:
- Cover / Title Page (edition count, volume count, date span, SHA-256 build digest)
- Auto-generated clickable Table of Contents with exact bound page numbers
- Volume Divider Pages (automatically supporting future volumes/editions)
- Consecutive journal page numbering stamped cleanly across every included article
- PDF bookmarks / outline entries for every Volume and every Edition article
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from typing import Any, Dict, List, Sequence

from journal_compiler.domain.schema import escape_latex

_VOLUME_SUBTITLES: Dict[str, str] = {
    "vol-01": "Low-Resource Morphology, Finite-State Grounding, and Zero-Hallucination Generation on MALI13",
    "vol-02": "Neuro-Symbolic Socio-Economic, Sovereign Governance, Credit, and Legal Systems for Mali",
    "vol-03": "Scientific Merit, Integrity, and Cryptographic Experiment Nonrepudiation (K-Veritas)",
}


def _sha256_files(paths: Sequence[Path]) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(p.name.encode("utf-8") + b"|")
        h.update(p.read_bytes())
    return h.hexdigest()


def render_journal_wrapper_tex(papers: Sequence[Dict[str, Any]], *, build_sha: str, generated_utc: str) -> str:
    """Render `journal.tex` binding every compiled edition PDF grouped by volume."""
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for p in papers:
        vol = str(p.get("volume", "vol-01"))
        grouped.setdefault(vol, []).append(p)

    ordered_vols = sorted(grouped.keys())
    dates = sorted(str(p.get("date", "")) for p in papers if p.get("date"))
    date_span = f"{dates[0]} -- {dates[-1]}" if dates else generated_utc[:10]

    body_blocks: List[str] = []
    for vol in ordered_vols:
        v_items = sorted(grouped[vol], key=lambda x: int(x.get("issue_num", 0)))
        v_label = str(v_items[0].get("volume_label") or vol.upper())
        v_sub = _VOLUME_SUBTITLES.get(vol, "Collected Archival Editions")

        body_blocks.append(
            rf"""
% ---------- {v_label} ----------
\clearpage
\thispagestyle{{empty}}
\phantomsection
\addcontentsline{{toc}}{{part}}{{{escape_latex(v_label)}: {escape_latex(v_sub)}}}
\vspace*{{\fill}}
\begin{{center}}
{{\large\scshape The Sebeni Chronicle}}\\[0.75em]
\rule{{0.45\textwidth}}{{0.6pt}}\\[1.1em]
{{\Huge\bfseries {escape_latex(v_label)}}}\\[0.65em]
{{\Large {escape_latex(v_sub)}}}\\[0.9em]
{{\normalsize {len(v_items)} Standalone IJCAI-27 {("Article" if len(v_items) == 1 else "Articles")}}}\\[1.1em]
\rule{{0.45\textwidth}}{{0.6pt}}
\end{{center}}
\vspace*{{\fill}}
\clearpage
"""
        )
        for p in v_items:
            eid = str(p["edition_id"])
            pdf_rel = str(p["abs_pdf_path"])
            toc_title = escape_latex(f"{p.get('vol_issue', eid)} --- {p.get('title', eid)}")
            body_blocks.append(
                rf"""\includepdf[
  pages=-,
  fitpaper=false,
  noautoscale=false,
  scale=0.96,
  pagecommand={{\thispagestyle{{plain}}}},
  addtotoc={{1,section,1,{{{toc_title}}},sec:{eid}}}
]{{{pdf_rel}}}
"""
            )

    return rf"""%%%% The Sebeni Chronicle — Complete Living Archival Journal (Progressive Build)
\documentclass[10pt,letterpaper]{{article}}
\usepackage[utf8]{{inputenc}}
\usepackage[T1]{{fontenc}}
\usepackage{{times}}
\usepackage{{geometry}}
\geometry{{letterpaper,top=0.75in,bottom=0.75in,left=0.75in,right=0.75in}}
\usepackage{{pdfpages}}
\usepackage{{booktabs}}
\usepackage{{xcolor}}
\usepackage[hidelinks,bookmarks=true,bookmarksnumbered=false]{{hyperref}}

\definecolor{{cInk}}{{HTML}}{{1B1917}}
\definecolor{{cRule}}{{HTML}}{{1B4D6E}}
\definecolor{{cMuted}}{{HTML}}{{57524B}}

\hypersetup{{
  pdftitle={{The Sebeni Chronicle — Complete Archival Journal (Volumes I--III)}},
  pdfauthor={{s7d11}},
  pdfsubject={{Collected Standalone IJCAI-27 Edition Articles ({len(papers)} Articles)}}
}}

\title{{The Sebeni Chronicle: Complete Archival Journal}}
\author{{s7d11}}
\date{{{escape_latex(date_span)}}}

\begin{{document}}

% ---------- COVER PAGE ----------
\begin{{titlepage}}
\centering
\vspace*{{0.9in}}
{{\large\scshape\color{{cMuted}} Archival Collected Edition $\cdot$ IJCAI-27 Two-Column Format}}\\[1.4em]
\textcolor{{cRule}}{{\rule{{0.85\textwidth}}{{1.4pt}}}}\\[1.4em]
{{\Huge\bfseries\color{{cInk}} The Sebeni Chronicle}}\\[0.55em]
{{\LARGE Complete Living Archival Journal}}\\[0.5em]
{{\Large Volumes I, II, and III ({len(papers)} Collected Edition Articles)}}\\[1.4em]
\textcolor{{cRule}}{{\rule{{0.85\textwidth}}{{1.4pt}}}}\\[2.0em]
{{\large\bfseries s7d11}}\\[0.35em]
{{\normalsize The Sebeni Chronicle Independent Research Program}}\\[0.2em]
{{\normalsize \texttt{{sebastcode@outlook.com}}}}\\[2.2em]

\begin{{minipage}}{{0.84\textwidth}}
\centering\normalsize
This bound journal volume aggregates every standalone IJCAI-27 article published in
\emph{{The Sebeni Chronicle}} into one continuously paginated, bookmarked archival edition.
As new editions are published to \texttt{{site/data/editions.json}}, running
\texttt{{python3 -m journal\_compiler.cli --all-editions --compile --bind-journal --sync-site}}
progressively appends each article while preserving standalone references, tables,
and vector figures.
\end{{minipage}}

\vfill
\begin{{tabular}}{{@{{}}lr@{{}}}}
\toprule
\textbf{{Build Property}} & \textbf{{Value}} \\
\midrule
Collected Volumes & {len(ordered_vols)} \\
Collected Standalone Articles & {len(papers)} \\
Publication Span & {escape_latex(date_span)} \\
Generated (UTC) & \texttt{{{escape_latex(generated_utc)}}} \\
Bundle SHA-256 Prefix & \texttt{{{escape_latex(build_sha[:16])}}} \\
\bottomrule
\end{{tabular}}\\[1.2em]
{{\small\color{{cMuted}} Crediting Antigravity Team, Adaption Labs, NVIDIA Build, and \texttt{{Gemini 4 Neon-High-Orchestrator}}.}}
\vspace*{{0.4in}}
\end{{titlepage}}

% ---------- TABLE OF CONTENTS ----------
\pagenumbering{{roman}}
\setcounter{{tocdepth}}{{1}}
\tableofcontents
\clearpage

\pagenumbering{{arabic}}
{"".join(body_blocks)}

\end{{document}}
"""


def bind_complete_journal(repo_root: Path, *, sync_site: bool = True) -> Dict[str, Any]:
    """Bind all compiled standalone edition PDFs into one complete paginated Journal PDF."""
    idx_path = repo_root / "site" / "data" / "ijcai_compendium.json"
    if not idx_path.is_file():
        raise FileNotFoundError(f"Missing {idx_path}; run --all-editions --compile --sync-site first.")
    data = json.loads(idx_path.read_text(encoding="utf-8"))
    raw_papers = list(data.get("papers") or [])
    if not raw_papers:
        raise RuntimeError("No standalone papers registered in ijcai_compendium.json.")

    resolved_papers: List[Dict[str, Any]] = []
    pdf_paths: List[Path] = []
    for p in raw_papers:
        abs_pdf = repo_root / "site" / "supplements" / str(p["pdf_url"])
        if not abs_pdf.is_file():
            raise FileNotFoundError(f"Missing standalone PDF: {abs_pdf}")
        pdf_paths.append(abs_pdf)
        resolved_papers.append({**p, "abs_pdf_path": abs_pdf.resolve().as_posix()})

    build_sha = _sha256_files(pdf_paths)
    generated_utc = str(data.get("papers_updated_utc") or data.get("generated_utc") or "")

    out_dir = repo_root / "reports" / "ijcai_papers" / "complete_journal"
    out_dir.mkdir(parents=True, exist_ok=True)
    tex_path = out_dir / "journal.tex"
    tex_path.write_text(
        render_journal_wrapper_tex(resolved_papers, build_sha=build_sha, generated_utc=generated_utc),
        encoding="utf-8",
    )

    ok = True
    log_tail = ""
    # Two passes resolve \tableofcontents page numbers and PDF bookmarks accurately
    for _ in range(2):
        proc = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "journal.tex"],
            cwd=str(out_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            check=False,
        )
        log_tail = (proc.stdout + "\n" + proc.stderr)[-900:]
        if proc.returncode != 0:
            ok = False
            break

    pdf_path = out_dir / "journal.pdf"
    pages = 0
    page_size = "unknown"
    if shutil.which("pdfinfo") and pdf_path.is_file():
        info = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True, check=False).stdout
        for line in info.splitlines():
            if line.startswith("Pages:"):
                val = line.split(":", 1)[1].strip()
                if val.isdigit():
                    pages = int(val)
            elif line.startswith("Page size:"):
                page_size = line.split(":", 1)[1].strip()

    hosted_pdf = repo_root / "site" / "supplements" / "chronicles_complete_journal.pdf"
    if ok and pdf_path.is_file() and sync_site:
        hosted_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf_path, hosted_pdf)
        data["complete_journal"] = {
            "pdf_url": "chronicles_complete_journal.pdf",
            "pages": pages,
            "page_size": page_size,
            "papers_bound": len(resolved_papers),
            "bundle_sha256": build_sha,
            "compiled_ok": True,
        }
        idx_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "compiled_ok": bool(ok and pdf_path.is_file()),
        "pages": pages,
        "page_size": page_size,
        "papers_bound": len(resolved_papers),
        "bundle_sha256": build_sha,
        "pdf_path": str(pdf_path),
        "hosted_pdf": str(hosted_pdf) if (ok and sync_site) else "",
        "log_tail": "" if ok else log_tail,
    }
