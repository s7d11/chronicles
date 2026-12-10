"""Lean 4.36.0 Proof Build & Hygiene Verifier Adapter.

Wraps `/home/seb/.elan/bin/lake build` with a strict timeout and statically audits
every `.lean` source file to guarantee zero `sorry` placeholders and zero custom `axiom`s.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional

DEFAULT_LAKE_BIN = Path("/home/seb/.elan/bin/lake")
_SORRY_TOKEN_RE = re.compile(r"\bsorry\b")
_AXIOM_DECL_RE = re.compile(r"^\s*axiom\s+", flags=re.M)
_LINE_COMMENT_RE = re.compile(r"--.*$", flags=re.M)
_BLOCK_COMMENT_RE = re.compile(r"/-.*?-/", flags=re.S)


def strip_lean_comments(lean_source: str) -> str:
    no_block = _BLOCK_COMMENT_RE.sub("", lean_source)
    return _LINE_COMMENT_RE.sub("", no_block)


class LeanProofVerifier:
    """Executes `lake build` and audits `.lean` theorems for zero `sorry` / zero `axiom`."""

    def __init__(self, project_dir: Path, timeout_seconds: float = 60.0):
        self.project_dir = project_dir
        self.timeout_seconds = timeout_seconds

    def resolve_lake_binary(self) -> Optional[str]:
        if DEFAULT_LAKE_BIN.is_file():
            return str(DEFAULT_LAKE_BIN)
        return shutil.which("lake")

    def verify_package(self) -> Dict[str, object]:
        lean_files = sorted(self.project_dir.rglob("*.lean"))
        sorry_hits: List[str] = []
        axiom_hits: List[str] = []
        theorems: List[Dict[str, str]] = []

        thm_re = re.compile(r"^\s*theorem\s+([A-Za-z0-9_']+)\s*(.*?)\s*:=\s*by", flags=re.M | re.S)

        for lf in lean_files:
            if ".lake" in lf.parts:
                continue
            raw = lf.read_text(encoding="utf-8")
            clean = strip_lean_comments(raw)
            rel = str(lf.relative_to(self.project_dir))
            if _SORRY_TOKEN_RE.search(clean):
                sorry_hits.append(rel)
            if _AXIOM_DECL_RE.search(clean):
                axiom_hits.append(rel)
            for match in thm_re.finditer(clean):
                theorems.append({
                    "file": rel,
                    "name": match.group(1),
                    "signature": " ".join(match.group(2).split())[:320],
                })

        lake_bin = self.resolve_lake_binary()
        if not lake_bin:
            return {
                "compiled": False,
                "toolchain": "Static-only: lake binary not found",
                "zero_sorry": len(sorry_hits) == 0,
                "zero_custom_axioms": len(axiom_hits) == 0,
                "theorems_verified": theorems,
            }

        t0 = time.monotonic()
        proc = subprocess.run(
            [lake_bin, "build"],
            cwd=str(self.project_dir),
            capture_output=True,
            text=True,
            timeout=self.timeout_seconds,
            check=False,
        )
        elapsed_ms = round((time.monotonic() - t0) * 1000.0, 1)
        compiled_ok = (proc.returncode == 0) and (len(sorry_hits) == 0) and (len(axiom_hits) == 0)

        return {
            "compiled": compiled_ok,
            "return_code": proc.returncode,
            "elapsed_ms": elapsed_ms,
            "toolchain": (self.project_dir / "lean-toolchain").read_text(encoding="utf-8").strip(),
            "zero_sorry": len(sorry_hits) == 0,
            "zero_custom_axioms": len(axiom_hits) == 0,
            "sorry_files": sorry_hits,
            "axiom_files": axiom_hits,
            "theorem_count": len(theorems),
            "theorems_verified": theorems,
            "stdout": (proc.stdout or "").strip()[-800:],
            "stderr": (proc.stderr or "").strip()[-800:],
        }
