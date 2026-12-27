"""pdflatex + bibtex compilation runner and automated PDF quality-assurance checker."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import subprocess
from typing import Dict, List


@dataclass(frozen=True)
class LatexBuildResult:
    ok: bool
    pdf_path: Path
    published_pdf_path: Path
    pages: int
    page_size: str
    undefined_refs: List[str]
    undefined_citations: List[str]
    log_tail: str


def _run_cmd(cmd: List[str], cwd: Path, timeout: int = 180) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout, check=False)


def _inspect_pdf_info(pdf_path: Path) -> Dict[str, str]:
    info: Dict[str, str] = {}
    if not shutil.which("pdfinfo") or not pdf_path.is_file():
        return info
    proc = _run_cmd(["pdfinfo", str(pdf_path)], pdf_path.parent, timeout=30)
    if proc.returncode != 0:
        return info
    for line in proc.stdout.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            info[k.strip()] = v.strip()
    return info


def compile_ijcai_pdf(paper_dir: Path, *, publish_to: Path | None = None) -> LatexBuildResult:
    """Compile `main.tex` via pdflatex -> bibtex -> pdflatex -> pdflatex and audit output."""
    tex_file = paper_dir / "main.tex"
    pdf_path = paper_dir / "main.pdf"
    if not tex_file.is_file():
        raise FileNotFoundError(f"Missing LaTeX entrypoint: {tex_file}")

    sequence = [
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
        ["bibtex", "main"],
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
    ]
    last_out = ""
    ok = True
    for step in sequence:
        proc = _run_cmd(step, paper_dir, timeout=180)
        last_out = (proc.stdout + "\n" + proc.stderr)[-1800:]
        if proc.returncode != 0:
            ok = False
            break

    log_path = paper_dir / "main.log"
    undef_refs: List[str] = []
    undef_cites: List[str] = []
    if log_path.is_file():
        log_text = log_path.read_text(encoding="utf-8", errors="replace")
        undef_refs = sorted(set(re.findall(r"Reference `([^']+)' on page \d+ undefined", log_text)))
        undef_cites = sorted(set(re.findall(r"Citation `([^']+)' on page \d+ undefined", log_text)))

    info = _inspect_pdf_info(pdf_path)
    pages = int(info.get("Pages", "0")) if info.get("Pages", "").isdigit() else 0
    page_size = info.get("Page size", "unknown")

    published_path = publish_to if publish_to is not None else pdf_path
    if ok and pdf_path.is_file() and publish_to is not None:
        publish_to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf_path, publish_to)

    return LatexBuildResult(
        ok=(ok and pdf_path.is_file() and len(undef_refs) == 0 and len(undef_cites) == 0),
        pdf_path=pdf_path,
        published_pdf_path=published_path,
        pages=pages,
        page_size=page_size,
        undefined_refs=undef_refs,
        undefined_citations=undef_cites,
        log_tail=last_out,
    )
