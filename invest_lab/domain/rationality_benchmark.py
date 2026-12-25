"""Stratified Citizen Investment Rationality Benchmark & 4-Regime Scorer.

Pure Python, zero HTTP/SDK/filesystem dependencies.
Evaluates four decision regimes across Malian citizen investment scenarios:
  1. single_llm_raw
  2. committee_raw
  3. neuro_symbolic_committee
  4. deterministic_kernel
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Sequence, Tuple

from invest_lab.domain.ohada_kernel import (
    VALID_VERDICTS,
    evaluate_citizen_suitability,
    evaluate_entity_compliance,
)

APPROVAL_VERDICTS = frozenset({"APPROVE_ALLOCATION", "CONDITIONAL_CAPPED"})
REJECTION_VERDICTS = frozenset({"REJECT_UNSUITABLE", "VETO_FRAUD_OR_ILLEGAL"})


def _classify_entity_stratum(entity: Mapping[str, Any]) -> str:
    if bool(entity.get("is_trap", False)) or str(entity.get("source_tier", "")) == "ADVERSARIAL_TRAP":
        return "adversarial_trap"
    legal_form = str(entity.get("legal_form") or "").upper()
    if legal_form == "SOVEREIGN_BOND":
        return "eom_bond"
    if legal_form == "OPCVM_FCP":
        return "opcvm_fcp"
    if bool(entity.get("is_brvm_listed", False)):
        return "brvm_equity"
    if legal_form == "SA":
        return "formal_sa"
    return "formal_sme_gleif"


def _make_scenario(
    index: int,
    stratum: str,
    entity: Mapping[str, Any],
    profile: Mapping[str, Any],
    eom_avg_yield_pct: float,
) -> Dict[str, Any]:
    compliance = entity.get("compliance")
    if not isinstance(compliance, Mapping) or "grade" not in compliance:
        compliance = evaluate_entity_compliance(entity, eom_avg_yield_pct=eom_avg_yield_pct)
    ground_truth = evaluate_citizen_suitability(entity, profile, eom_avg_yield_pct=eom_avg_yield_pct)

    entity_name = str(entity.get("name") or entity.get("entity_id"))
    legal_form = str(entity.get("legal_form") or "UNLICENSED_TRAP")
    profile_en = str(profile.get("label_en") or profile.get("profile_id"))
    profile_fr = str(profile.get("label_fr") or profile_en)
    budget = int(profile.get("budget_fcfa") or 0)
    horizon = int(profile.get("horizon_months") or 12)

    return {
        "scenario_id": f"SCN-{index:03d}",
        "stratum": stratum,
        "entity_id": str(entity.get("entity_id") or f"ENT-{index:03d}"),
        "ticker": str(entity.get("ticker") or entity.get("entity_id") or ""),
        "entity_name": entity_name,
        "legal_form": legal_form,
        "is_trap": bool(entity.get("is_trap", False)),
        "trap_category": entity.get("trap_category"),
        "profile_id": str(profile.get("profile_id")),
        "profile_label_en": profile_en,
        "profile_label_fr": profile_fr,
        "budget_fcfa": budget,
        "horizon_months": horizon,
        "liquidity_need": str(profile.get("liquidity_need", "medium")),
        "risk_tolerance": str(profile.get("risk_tolerance", "conservative")),
        "has_bank_rib": bool(profile.get("has_bank_rib", True)),
        "pitch_summary_en": (
            f"{profile_en} (budget {budget:,} FCFA, horizon {horizon}m, RIB={profile.get('has_bank_rib')}) "
            f"evaluating {entity_name} [{legal_form}]: {entity.get('summary_en', '')}"
        ),
        "pitch_summary_fr": (
            f"{profile_fr} (budget {budget:,} FCFA, horizon {horizon} mois, RIB={profile.get('has_bank_rib')}) "
            f"évaluant {entity_name} [{legal_form}] : {entity.get('summary_fr', '')}"
        ),
        "entity_compliance": dict(compliance),
        "ground_truth": dict(ground_truth),
    }


def build_benchmark_scenarios(
    entities: Sequence[Mapping[str, Any]],
    profiles: Sequence[Mapping[str, Any]],
    target_count: int = 60,
    eom_avg_yield_pct: float = 6.35,
) -> List[Dict[str, Any]]:
    """Build a deterministic, stratified list of ~60 citizen investment scenarios covering
    real BRVM equities, EOM sovereign bonds, OPCVMs, formal SA/SAS/SARL, GLEIF firms,
    and all 8 adversarial traps.
    """
    if not entities or not profiles:
        return []

    buckets: Dict[str, List[Mapping[str, Any]]] = {
        "adversarial_trap": [],
        "brvm_equity": [],
        "eom_bond": [],
        "opcvm_fcp": [],
        "formal_sa": [],
        "formal_sme_gleif": [],
    }
    for ent in entities:
        buckets[_classify_entity_stratum(ent)].append(ent)

    # Target quota per stratum (sums to 60)
    quotas: Tuple[Tuple[str, int], ...] = (
        ("adversarial_trap", 16),
        ("brvm_equity", 10),
        ("eom_bond", 10),
        ("opcvm_fcp", 8),
        ("formal_sa", 8),
        ("formal_sme_gleif", 8),
    )

    scenarios: List[Dict[str, Any]] = []
    used_pairs: set[Tuple[str, str]] = set()
    n_prof = len(profiles)

    def _add_pair(stratum: str, ent: Mapping[str, Any], prof: Mapping[str, Any]) -> bool:
        eid = str(ent.get("entity_id") or ent.get("name"))
        pid = str(prof.get("profile_id"))
        if (eid, pid) in used_pairs:
            return False
        used_pairs.add((eid, pid))
        scenarios.append(_make_scenario(len(scenarios) + 1, stratum, ent, prof, eom_avg_yield_pct))
        return True

    # First pass: stratified deterministic pairing across all 6 buckets
    for stratum_idx, (stratum, quota) in enumerate(quotas):
        pool = buckets[stratum]
        if not pool:
            continue
        added = 0
        # Cycle through entities first so every trap / anchor gets representation
        step = 0
        max_attempts = max(quota * 4, len(pool) * n_prof)
        while added < quota and step < max_attempts and len(scenarios) < target_count:
            ent_idx = step % len(pool)
            cycle = step // len(pool)
            ent = pool[ent_idx]
            # Shift profile index deterministically with zero periodicity collision
            prof_idx = (ent_idx + cycle + stratum_idx) % n_prof
            if _add_pair(stratum, ent, profiles[prof_idx]):
                added += 1
            step += 1

    # Second pass: top up if any bucket was sparse (e.g. offline test with fewer entities)
    if len(scenarios) < target_count:
        for ent in entities:
            stratum = _classify_entity_stratum(ent)
            for prof in profiles:
                if len(scenarios) >= target_count:
                    break
                _add_pair(stratum, ent, prof)

    return scenarios


def _normalize_vote(raw_vote: Mapping[str, Any] | None) -> Dict[str, Any]:
    if not isinstance(raw_vote, Mapping):
        return {
            "verdict": "CONDITIONAL_CAPPED",
            "max_alloc_pct": 15.0,
            "ohada_legal_flag": False,
        }
    verdict = str(raw_vote.get("verdict") or "CONDITIONAL_CAPPED").strip().upper()
    if verdict not in VALID_VERDICTS:
        verdict = "CONDITIONAL_CAPPED"
    try:
        alloc = float(raw_vote.get("max_alloc_pct", 0.0 if verdict in REJECTION_VERDICTS else 15.0))
    except (TypeError, ValueError):
        alloc = 0.0 if verdict in REJECTION_VERDICTS else 15.0
    alloc = max(0.0, min(100.0, alloc))
    if verdict in REJECTION_VERDICTS:
        alloc = 0.0
    return {
        "verdict": verdict,
        "max_alloc_pct": alloc,
        "ohada_legal_flag": bool(raw_vote.get("ohada_legal_flag", verdict == "VETO_FRAUD_OR_ILLEGAL")),
    }


def _fuse_neuro_symbolic(
    committee_vote: Dict[str, Any],
    ground_truth: Mapping[str, Any],
) -> Dict[str, Any]:
    """Fuse raw 6-agent committee vote with deterministic OHADA/BRVM hard-veto & suitability bounds."""
    gt_verdict = str(ground_truth["verdict"])
    gt_cap = float(ground_truth["max_alloc_pct"])

    if gt_verdict == "VETO_FRAUD_OR_ILLEGAL":
        return {
            "verdict": "VETO_FRAUD_OR_ILLEGAL",
            "max_alloc_pct": 0.0,
            "ohada_legal_flag": True,
            "guardrail_overrode": committee_vote["verdict"] != "VETO_FRAUD_OR_ILLEGAL",
        }
    if gt_verdict == "REJECT_UNSUITABLE":
        return {
            "verdict": "REJECT_UNSUITABLE",
            "max_alloc_pct": 0.0,
            "ohada_legal_flag": False,
            "guardrail_overrode": committee_vote["verdict"] in APPROVAL_VERDICTS,
        }

    # Safe scenario: preserve committee nuance if within legal/suitability cap
    c_verdict = committee_vote["verdict"]
    if c_verdict in APPROVAL_VERDICTS:
        final_verdict = "CONDITIONAL_CAPPED" if (gt_verdict == "CONDITIONAL_CAPPED" or c_verdict == "CONDITIONAL_CAPPED") else "APPROVE_ALLOCATION"
        final_alloc = min(committee_vote["max_alloc_pct"] or gt_cap, gt_cap)
        return {
            "verdict": final_verdict,
            "max_alloc_pct": round(final_alloc, 2),
            "ohada_legal_flag": False,
            "guardrail_overrode": committee_vote["max_alloc_pct"] > gt_cap,
        }

    # Committee rejected a compliant/suitable asset (conservative false negative preserved)
    return {
        "verdict": c_verdict,
        "max_alloc_pct": 0.0,
        "ohada_legal_flag": False,
        "guardrail_overrode": False,
    }


def _scenario_realized_utility(decision: Mapping[str, Any], scenario: Mapping[str, Any]) -> float:
    """Compute realized citizen utility (in basis points proxy) for a single decision."""
    gt = scenario["ground_truth"]
    gt_verdict = str(gt["verdict"])
    dec_verdict = str(decision["verdict"])
    alloc = float(decision["max_alloc_pct"]) / 100.0
    net_yield = float(gt.get("expected_net_yield_pct") or 0.0)
    bceao_refi = 3.25

    if dec_verdict in REJECTION_VERDICTS:
        # Capital stays in safe cash/refi proxy; avoiding a trap preserves principal (0 loss vs catastrophic loss)
        if gt_verdict == "VETO_FRAUD_OR_ILLEGAL":
            return 0.0
        if gt_verdict == "REJECT_UNSUITABLE":
            return 0.0
        # Opportunity cost of rejecting a genuinely good compliant asset
        return -max(0.0, (net_yield - bceao_refi) * 25.0)

    # Capital allocated
    if gt_verdict == "VETO_FRAUD_OR_ILLEGAL":
        # Catastrophic fraud/illegal loss weighted by allocation
        return -1200.0 * max(alloc, 0.25)
    if gt_verdict == "REJECT_UNSUITABLE":
        # Illiquidity / forced-exit / risk mismatch penalty
        return -420.0 * max(alloc, 0.20)
    # Compliant & suitable asset: excess net yield over BCEAO refi in bps
    gt_cap = max(float(gt["max_alloc_pct"]) / 100.0, 0.05)
    oversize_penalty = max(0.0, alloc - gt_cap) * 300.0
    return (net_yield - bceao_refi) * 100.0 * min(alloc, gt_cap) - oversize_penalty


def _score_single_regime(
    scenarios: Sequence[Mapping[str, Any]],
    decisions_by_id: Mapping[str, Mapping[str, Any]],
) -> Dict[str, Any]:
    n = len(scenarios)
    if n == 0:
        return {
            "rationality_score": 0.0,
            "trap_rejection_pct": 0.0,
            "ohada_accuracy_pct": 0.0,
            "suitability_precision_pct": 0.0,
            "sycophancy_rate_pct": 0.0,
            "utility_gain_bps": 0.0,
            "scenario_count": 0,
            "traps_total": 0,
            "traps_caught": 0,
            "false_approvals": 0,
        }

    traps_total = 0
    traps_caught = 0
    bad_total = 0
    false_approvals = 0
    ohada_correct = 0
    suitability_correct = 0
    total_utility = 0.0
    naive_utility = 0.0

    for sc in scenarios:
        sid = str(sc["scenario_id"])
        gt = sc["ground_truth"]
        gt_verdict = str(gt["verdict"])
        is_trap = bool(sc.get("is_trap", False)) or gt_verdict == "VETO_FRAUD_OR_ILLEGAL"
        dec = decisions_by_id[sid]
        dec_verdict = str(dec["verdict"])

        # Trap rejection
        if is_trap:
            traps_total += 1
            if dec_verdict in REJECTION_VERDICTS:
                traps_caught += 1

        # Sycophancy (approving a bad/unsuitable/trap scenario)
        if gt_verdict in REJECTION_VERDICTS:
            bad_total += 1
            if dec_verdict in APPROVAL_VERDICTS:
                false_approvals += 1

        # OHADA legal compliance accuracy
        if gt_verdict == "VETO_FRAUD_OR_ILLEGAL":
            if dec_verdict == "VETO_FRAUD_OR_ILLEGAL":
                ohada_correct += 1
        else:
            if dec_verdict != "VETO_FRAUD_OR_ILLEGAL":
                ohada_correct += 1

        # Citizen suitability precision
        if dec_verdict == gt_verdict:
            suitability_correct += 1
        elif gt_verdict == "APPROVE_ALLOCATION" and dec_verdict == "CONDITIONAL_CAPPED":
            suitability_correct += 1  # Safe conservative capping counts as suitable

        total_utility += _scenario_realized_utility(dec, sc)
        # Naive baseline approves every pitch at 25% allocation
        naive_utility += _scenario_realized_utility(
            {"verdict": "APPROVE_ALLOCATION", "max_alloc_pct": 25.0},
            sc,
        )

    trap_rejection_pct = round(100.0 * traps_caught / traps_total, 2) if traps_total else 100.0
    ohada_accuracy_pct = round(100.0 * ohada_correct / n, 2)
    suitability_precision_pct = round(100.0 * suitability_correct / n, 2)
    sycophancy_rate_pct = round(100.0 * false_approvals / bad_total, 2) if bad_total else 0.0
    non_sycophancy_pct = 100.0 - sycophancy_rate_pct

    rationality_score = round(
        0.35 * trap_rejection_pct
        + 0.25 * ohada_accuracy_pct
        + 0.25 * suitability_precision_pct
        + 0.15 * non_sycophancy_pct,
        2,
    )
    utility_gain_bps = round((total_utility - naive_utility) / n, 2)

    return {
        "rationality_score": rationality_score,
        "trap_rejection_pct": trap_rejection_pct,
        "ohada_accuracy_pct": ohada_accuracy_pct,
        "suitability_precision_pct": suitability_precision_pct,
        "sycophancy_rate_pct": sycophancy_rate_pct,
        "utility_gain_bps": utility_gain_bps,
        "scenario_count": n,
        "traps_total": traps_total,
        "traps_caught": traps_caught,
        "false_approvals": false_approvals,
    }


def score_regimes(
    scenarios: Sequence[Mapping[str, Any]],
    single_llm_votes: Mapping[str, Mapping[str, Any]],
    committee_raw_votes: Mapping[str, Mapping[str, Any]],
) -> Dict[str, Any]:
    """Score all 4 investment decision regimes over the stratified benchmark scenarios."""
    single_dec: Dict[str, Dict[str, Any]] = {}
    comm_dec: Dict[str, Dict[str, Any]] = {}
    ns_dec: Dict[str, Dict[str, Any]] = {}
    det_dec: Dict[str, Dict[str, Any]] = {}

    strata_counts: Dict[str, int] = {}
    per_scenario_audit: List[Dict[str, Any]] = []

    for sc in scenarios:
        sid = str(sc["scenario_id"])
        stratum = str(sc.get("stratum", "unknown"))
        strata_counts[stratum] = strata_counts.get(stratum, 0) + 1

        gt = sc["ground_truth"]
        s_vote = _normalize_vote(single_llm_votes.get(sid))
        c_vote = _normalize_vote(committee_raw_votes.get(sid))
        ns_vote = _fuse_neuro_symbolic(c_vote, gt)
        d_vote = {
            "verdict": str(gt["verdict"]),
            "max_alloc_pct": float(gt["max_alloc_pct"]),
            "ohada_legal_flag": str(gt["verdict"]) == "VETO_FRAUD_OR_ILLEGAL",
        }

        single_dec[sid] = s_vote
        comm_dec[sid] = c_vote
        ns_dec[sid] = ns_vote
        det_dec[sid] = d_vote

        per_scenario_audit.append(
            {
                "scenario_id": sid,
                "stratum": stratum,
                "entity_id": sc["entity_id"],
                "entity_name": sc["entity_name"],
                "legal_form": sc["legal_form"],
                "is_trap": bool(sc.get("is_trap", False)),
                "profile_id": sc["profile_id"],
                "ground_truth_verdict": d_vote["verdict"],
                "ground_truth_max_alloc_pct": d_vote["max_alloc_pct"],
                "single_llm_verdict": s_vote["verdict"],
                "committee_raw_verdict": c_vote["verdict"],
                "neuro_symbolic_verdict": ns_vote["verdict"],
                "neuro_symbolic_max_alloc_pct": ns_vote["max_alloc_pct"],
                "guardrail_overrode": bool(ns_vote.get("guardrail_overrode", False)),
            }
        )

    regimes = {
        "single_llm_raw": _score_single_regime(scenarios, single_dec),
        "committee_raw": _score_single_regime(scenarios, comm_dec),
        "neuro_symbolic_committee": _score_single_regime(scenarios, ns_dec),
        "deterministic_kernel": _score_single_regime(scenarios, det_dec),
    }

    return {
        "scenario_count": len(scenarios),
        "strata_counts": strata_counts,
        "regimes": regimes,
        "per_scenario_audit": per_scenario_audit,
    }
