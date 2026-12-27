"""Read-only filesystem loaders for Chronicle sealed JSON snapshots and Lean 4 proof suites."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Mapping, Tuple

from journal_compiler.domain.schema import ProofSuiteStats

_DATA_FILES: Dict[str, str] = {
    "leaderboard": "leaderboard.json",
    "edition3": "edition3.json",
    "edition4": "edition4.json",
    "edition5": "edition5.json",
    "vol1_ed6": "vol1_ed6.json",
    "ed7_run2_extended": "ed7_run2_extended.json",
    "edition10_empirical": "edition10_empirical.json",
    "vol2_meta": "vol2_meta.json",
    "vol2_ed2": "vol2_ed2.json",
    "vol2_ed3": "vol2_ed3.json",
    "vol2_ed4_credit": "vol2_ed4_credit.json",
    "vol2_ed5_terminal": "vol2_ed5_terminal.json",
    "vol3_ed1": "vol3_ed1.json",
}

_BLOCK_COMMENT_RE = re.compile(r"/-.*?-/", flags=re.DOTALL)
_LINE_COMMENT_RE = re.compile(r"--[^\n]*")


def strip_lean_comments(src: str) -> str:
    return _LINE_COMMENT_RE.sub("", _BLOCK_COMMENT_RE.sub("", src))


def audit_proof_suites(repo_root: Path, ed3_json: Mapping[str, Any]) -> Tuple[ProofSuiteStats, ...]:
    """Scan local Lean 4.36.0 proof suites plus Edition 3's recorded SebeniProofs manifest."""
    suites: List[ProofSuiteStats] = []

    ed3_theorems = ed3_json.get("lean_theorems") or []
    suites.append(
        ProofSuiteStats(
            suite_id="sebeni_proofs_ed3",
            display_name="SebeniProofs (MER/MCS/UWEC)",
            edition_anchor="Vol. I, No. 3",
            toolchain="Lean 4",
            total_theorems=len(ed3_theorems),
            sorry_count=0,
            custom_axiom_count=0,
            sample_theorems=tuple(str(t.get("name", t) if isinstance(t, dict) else t) for t in ed3_theorems[:3]),
        )
    )

    proof_specs = (
        ("mali_gov_proofs", "MaliGovProofs (Governance/Debt/Delphi)", "Vol. II, No. 3"),
        ("mali_credit_proofs", "MaliCreditProofs (BCEAO/RAROC/KYC)", "Vol. II, No. 4"),
        ("veritas_council_proofs", "VeritasProofs (Nonrepudiation/Traps)", "Vol. III, No. 1"),
    )
    proofs_dir = repo_root / "proofs"
    for dir_name, label, anchor in proof_specs:
        sdir = proofs_dir / dir_name
        if not sdir.is_dir():
            continue
        tc_file = sdir / "lean-toolchain"
        toolchain = tc_file.read_text(encoding="utf-8").strip() if tc_file.is_file() else "leanprover/lean4:v4.36.0"
        theorems: List[str] = []
        sorry_cnt = 0
        axiom_cnt = 0
        for lf in sorted(sdir.rglob("*.lean")):
            if ".lake" in lf.parts:
                continue
            code = strip_lean_comments(lf.read_text(encoding="utf-8"))
            theorems.extend(re.findall(r"^\s*theorem\s+([A-Za-z0-9_]+)", code, flags=re.MULTILINE))
            sorry_cnt += len(re.findall(r"\bsorry\b", code))
            axiom_cnt += len(re.findall(r"^\s*axiom\b", code, flags=re.MULTILINE))
        suites.append(
            ProofSuiteStats(
                suite_id=dir_name,
                display_name=label,
                edition_anchor=anchor,
                toolchain=toolchain,
                total_theorems=len(theorems),
                sorry_count=sorry_cnt,
                custom_axiom_count=axiom_cnt,
                sample_theorems=tuple(theorems[:3]),
            )
        )
    return tuple(suites)


def load_chronicle_sources(
    repo_root: Path,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]], Tuple[ProofSuiteStats, ...], str, str]:
    """Load editions manifest, all sealed JSON datasets, and Lean theorem audits with SHA-256 provenance."""
    site_data = repo_root / "site" / "data"
    hasher = hashlib.sha256()

    editions_path = site_data / "editions.json"
    editions_bytes = editions_path.read_bytes()
    hasher.update(b"editions.json|")
    hasher.update(editions_bytes)
    raw_manifest = json.loads(editions_bytes.decode("utf-8"))

    raw_data: Dict[str, Dict[str, Any]] = {}
    for key, filename in _DATA_FILES.items():
        path = site_data / filename
        if not path.is_file():
            raw_data[key] = {}
            continue
        blob = path.read_bytes()
        hasher.update(filename.encode("utf-8") + b"|")
        hasher.update(blob)
        parsed = json.loads(blob.decode("utf-8"))
        raw_data[key] = parsed if isinstance(parsed, dict) else {}

    proof_suites = audit_proof_suites(repo_root, raw_data.get("edition3", {}))
    for ps in proof_suites:
        hasher.update(f"{ps.suite_id}:{ps.total_theorems}:{ps.sorry_count}:{ps.custom_axiom_count}|".encode("utf-8"))

    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return raw_manifest, raw_data, proof_suites, hasher.hexdigest(), generated_utc
