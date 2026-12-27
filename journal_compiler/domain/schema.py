"""Immutable domain schema and LaTeX-safe formatting utilities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import unicodedata

_LATEX_REPLACEMENTS: Tuple[Tuple[str, str], ...] = (
    ("\\", r"\textbackslash{}"),
    ("&", r"\&"),
    ("%", r"\%"),
    ("$", r"\$"),
    ("#", r"\#"),
    ("_", r"\_"),
    ("{", r"\{"),
    ("}", r"\}"),
    ("~", r"\textasciitilde{}"),
    ("^", r"\textasciicircum{}"),
    ("—", "---"),
    ("–", "--"),
    ("·", r"$\cdot$"),
    ("×", r"$\times$"),
    ("≥", r"$\ge$"),
    ("≤", r"$\le$"),
    ("ρ", r"$\rho$"),
    ("κ", r"$\kappa$"),
    ("χ", r"$\chi$"),
    ("Φ", r"$\Phi$"),
    ("ɛ", "e"),
    ("ɔ", "o"),
    ("ɲ", "ny"),
    ("ŋ", "ng"),
    ("ù", r"\`{u}"),
    ("é", r"\'{e}"),
    ("è", r"\`{e}"),
    ("ê", r"\^{e}"),
    ("à", r"\`{a}"),
    ("É", r"\'{E}"),
)


def escape_latex(text: object) -> str:
    """Escape plain text cleanly for pdflatex without corrupting math or punctuation."""
    s = unicodedata.normalize("NFC", str(text if text is not None else ""))
    # Map extended Latin letters before NFC so combining tones compose cleanly (e.g. Kɛ́nɛ -> Kénɛ -> Kéne)
    for src, dst in (("ɛ", "e"), ("ɔ", "o"), ("Ɛ", "E"), ("Ɔ", "O"), ("ɲ", "ny"), ("Ɲ", "Ny"), ("ŋ", "ng"), ("Ŋ", "Ng")):
        s = s.replace(src, dst)
    s = unicodedata.normalize("NFC", s)
    # Strip any remaining standalone combining diacritics unsupported by pdflatex T1
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    # Replace backslash first via placeholder to avoid double-escaping later replacements
    out = s.replace("\\", "\x00BACKSLASH\x00")
    for src, dst in _LATEX_REPLACEMENTS[1:]:
        out = out.replace(src, dst)
    return out.replace("\x00BACKSLASH\x00", r"\textbackslash{}")


def tex_macro(name: str, value: object) -> str:
    """Emit a deterministic LaTeX \\newcommand line (alphanumeric macro names only)."""
    clean_name = "".join(ch for ch in name if ch.isalpha())
    if not clean_name:
        raise ValueError(f"Invalid LaTeX macro name: {name!r}")
    return rf"\newcommand{{\{clean_name}}}{{{escape_latex(value)}}}"


def classify_volume(edition_id: str, is_edition: bool) -> str:
    """Map an editions.json ID onto its canonical Chronicle volume label."""
    eid = str(edition_id or "")
    if eid.startswith("vol-01-") or eid.startswith("ed"):
        return "Vol. I"
    if eid.startswith("vol-02-") or eid.startswith("vol2-"):
        return "Vol. II"
    if eid.startswith("vol-03-") or eid.startswith("vol3-"):
        return "Vol. III"
    return "Edition" if is_edition else "Supplement"


def extract_hf_repo_from_text(text: str) -> Optional[str]:
    """Extract first `s7d11/...` Hugging Face dataset repo slug from text if present."""
    marker = "s7d11/"
    idx = text.find(marker)
    if idx < 0:
        return None
    tail = text[idx:]
    chars: List[str] = []
    for ch in tail:
        if ch.isalnum() or ch in "/-_.":
            chars.append(ch)
        else:
            break
    slug = "".join(chars).rstrip(".,;:)")
    return slug if "/" in slug and len(slug) > len(marker) else None


@dataclass(frozen=True)
class EditionEntry:
    edition_id: str
    short_title: str
    vol_issue: str
    volume: str
    date: str
    title: str
    summary: str
    url: str
    kind: str
    is_edition: bool
    issue_num: Optional[int]
    parent_edition: Optional[str]
    builds_on_count: int
    hf_dataset: Optional[str]


@dataclass(frozen=True)
class ProofSuiteStats:
    suite_id: str
    display_name: str
    edition_anchor: str
    toolchain: str
    total_theorems: int
    sorry_count: int
    custom_axiom_count: int
    sample_theorems: Tuple[str, ...]


@dataclass(frozen=True)
class VolumeRollup:
    volume: str
    numbered_count: int
    companion_count: int
    date_start: str
    date_end: str


@dataclass(frozen=True)
class CompendiumMetrics:
    total_publications: int
    numbered_editions: int
    companion_pages: int
    total_lean_theorems: int
    total_lean_sorry: int
    total_lean_axioms: int
    provenance_sha256: str
    generated_utc: str
    latest_edition_id: str
    latest_edition_issue: int
    # Vol I
    ed1_models: int
    ed1_samples: int
    ed3_sentences: int
    ed3_clean_strict_parse_pct: float
    ed3_lean_theorems: int
    ed5_raw_words: int
    ed5_diacritic_pct: float
    ed6_langs_count: int
    ed6_ter_reduction_count: int
    ed6_mean_ter_delta: float
    ed6_mean_chrf_pp_delta: float
    ed7_run2_episodes: int
    ed7_confirmed_hypotheses: int
    ed10_pages: int
    ed10_target_pages: int
    ed10_words: int
    ed10_attested_pct: float
    ed10_hallucination_pct: float
    ed10_first_pass_pct: float
    # Vol II
    v2e1_raw_records: int
    v2e1_verified_incidents: int
    v2e1_clusters: int
    v2e1_hypotheses: int
    v2e1_proven_supported: int
    v2e2_episodes: int
    v2e3_debt_usd_bn: float
    v2e3_debt_fcfa_bn: float
    v2e3_debt_gdp_pct: float
    v2e3_youth_neet_pct: float
    v2e3_msgdi_geo: float
    v2e3_delphi_winner: str
    v2e4_auc_gbdt: float
    v2e4_auc_consensus: float
    v2e4_raroc_woe_pct: float
    v2e4_raroc_gbdt_pct: float
    v2e4_raroc_consensus_pct: float
    v2e4_fraud_leak_consensus_pct: float
    v2e4_usury_viol_consensus_pct: float
    v2e4_fleiss_kappa: float
    v2e4_kendalls_w: float
    v2e5_scenarios: int
    v2e5_brvm_eom_count: int
    v2e5_rat_single: float
    v2e5_rat_committee: float
    v2e5_rat_neuro: float
    v2e5_trap_single_pct: float
    v2e5_trap_neuro_pct: float
    v2e5_sycophancy_single_pct: float
    v2e5_sycophancy_neuro_pct: float
    # Vol III
    v3e1_run_id: str
    v3e1_elapsed_seconds: int
    v3e1_turns: int
    v3e1_eliminations: int
    v3e1_traps_caught: int
    v3e1_kendalls_w: float
    v3e1_winner: str
    v3e1_winner_score: float
    v3e1_f1_score: float
    v3e1_f3_score: float
    v3e1_f4_score: float
    v3e1_receipt_count: int
    v3e1_receipt_valid: bool
    v3e1_max_gen: int
    # Table payloads
    editions: Tuple[EditionEntry, ...]
    volume_rollups: Tuple[VolumeRollup, ...]
    proof_suites: Tuple[ProofSuiteStats, ...]
    ed10_per_lang: Tuple[Dict[str, object], ...]
    ed6_per_lang: Tuple[Dict[str, object], ...]
    v2e4_regimes: Tuple[Dict[str, object], ...]
    v2e5_regimes: Tuple[Dict[str, object], ...]
    v3e1_by_seat: Tuple[Dict[str, object], ...]
