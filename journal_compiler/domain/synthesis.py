"""Pure cross-volume synthesis & metric aggregation across all 16 Chronicle editions."""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Sequence, Tuple

from journal_compiler.domain.schema import (
    CompendiumMetrics,
    EditionEntry,
    ProofSuiteStats,
    VolumeRollup,
    classify_volume,
    extract_hf_repo_from_text,
)


def normalize_editions(raw_manifest: Sequence[Mapping[str, Any]]) -> Tuple[EditionEntry, ...]:
    """Convert raw `editions.json` records into sorted immutable `EditionEntry` tuples."""
    entries: List[EditionEntry] = []
    for item in raw_manifest:
        eid = str(item["id"])
        is_ed = bool(item.get("is_edition", False))
        summary = str(item.get("summary", ""))
        hf = extract_hf_repo_from_text(summary) or extract_hf_repo_from_text(str(item.get("title", "")))
        entries.append(
            EditionEntry(
                edition_id=eid,
                short_title=str(item.get("short_title", eid)),
                vol_issue=str(item.get("vol_issue", "")),
                volume=classify_volume(eid, is_ed),
                date=str(item.get("date", "")),
                title=str(item.get("title", "")),
                summary=summary,
                url=str(item.get("url", "")),
                kind=str(item.get("kind", "")),
                is_edition=is_ed,
                issue_num=int(item["issue_num"]) if isinstance(item.get("issue_num"), int) else None,
                parent_edition=str(item["parent_edition"]) if item.get("parent_edition") else None,
                builds_on_count=len(item.get("builds_on") or []),
                hf_dataset=hf,
            )
        )
    # Sort numbered editions first by issue_num ascending, then companions by date/id
    entries.sort(key=lambda e: (0 if e.is_edition else 1, e.issue_num or 999, e.date, e.edition_id))
    return tuple(entries)


def compute_volume_rollups(editions: Sequence[EditionEntry]) -> Tuple[VolumeRollup, ...]:
    """Summarize numbered editions, companions, and publication date spans per volume."""
    buckets: Dict[str, List[EditionEntry]] = {}
    for e in editions:
        key = e.volume if e.volume in ("Vol. I", "Vol. II", "Vol. III") else "Cross-Volume"
        buckets.setdefault(key, []).append(e)

    ordered_keys = [k for k in ("Vol. I", "Vol. II", "Vol. III", "Cross-Volume") if k in buckets]
    out: List[VolumeRollup] = []
    for k in ordered_keys:
        items = buckets[k]
        dates = sorted(x.date for x in items if x.date)
        out.append(
            VolumeRollup(
                volume=k,
                numbered_count=sum(1 for x in items if x.is_edition),
                companion_count=sum(1 for x in items if not x.is_edition),
                date_start=dates[0] if dates else "",
                date_end=dates[-1] if dates else "",
            )
        )
    return tuple(out)


def summarize_ed6_grounding(ed6_json: Mapping[str, Any]) -> Tuple[Tuple[Dict[str, object], ...], int, float, float]:
    """Extract per-language TER and chrF++ deltas for Edition No. 6 (9 overlapping languages)."""
    langs_map = ed6_json.get("langs") or {}
    rows: List[Dict[str, object]] = []
    ter_deltas: List[float] = []
    chrf_deltas: List[float] = []
    ter_improved = 0

    for code in sorted(langs_map.keys()):
        obj = langs_map[code] or {}
        base_s = ((obj.get("baseline") or {}).get("scores") or {})
        post_s = ((obj.get("post_rule") or {}).get("scores") or {})
        base_ter = float(base_s.get("ter") or 0.0)
        post_ter = float(post_s.get("ter") or 0.0)
        base_chrf = float(base_s.get("chrf_pp") or 0.0)
        post_chrf = float(post_s.get("chrf_pp") or 0.0)
        d_ter = round(post_ter - base_ter, 2)
        d_chrf = round(post_chrf - base_chrf, 2)
        ter_deltas.append(d_ter)
        chrf_deltas.append(d_chrf)
        if d_ter < 0:
            ter_improved += 1
        rows.append(
            {
                "lang": str(code),
                "name": str(obj.get("name", code)),
                "base_ter": round(base_ter, 2),
                "post_ter": round(post_ter, 2),
                "delta_ter": d_ter,
                "base_chrf_pp": round(base_chrf, 2),
                "post_chrf_pp": round(post_chrf, 2),
                "delta_chrf_pp": d_chrf,
            }
        )
    mean_d_ter = round(sum(ter_deltas) / len(ter_deltas), 2) if ter_deltas else 0.0
    mean_d_chrf = round(sum(chrf_deltas) / len(chrf_deltas), 2) if chrf_deltas else 0.0
    return tuple(rows), ter_improved, mean_d_ter, mean_d_chrf


def synthesize_compendium(
    *,
    raw_manifest: Sequence[Mapping[str, Any]],
    raw_data: Mapping[str, Mapping[str, Any]],
    proof_suites: Sequence[ProofSuiteStats],
    provenance_sha256: str,
    generated_utc: str,
) -> CompendiumMetrics:
    """Build the complete immutable `CompendiumMetrics` snapshot from verified data dicts."""
    editions = normalize_editions(raw_manifest)
    rollups = compute_volume_rollups(editions)
    numbered = [e for e in editions if e.is_edition and e.issue_num is not None]
    latest = max(numbered, key=lambda e: e.issue_num or 0) if numbered else editions[0]

    lb = raw_data.get("leaderboard", {})
    ed3 = raw_data.get("edition3", {})
    ed5 = raw_data.get("edition5", {})
    ed6 = raw_data.get("vol1_ed6", {})
    ed7 = raw_data.get("ed7_run2_extended", {})
    ed10 = raw_data.get("edition10_empirical", {})
    v2e1 = raw_data.get("vol2_meta", {})
    v2e2 = raw_data.get("vol2_ed2", {})
    v2e3 = raw_data.get("vol2_ed3", {})
    v2e4 = raw_data.get("vol2_ed4_credit", {})
    v2e5 = raw_data.get("vol2_ed5_terminal", {})
    v3e1 = raw_data.get("vol3_ed1", {})

    # Vol I metrics
    ed3_global = ed3.get("global_metrics") or {}
    ed5_raw = ((ed5.get("corpus_totals") or {}).get("raw_corpora") or {})
    ed6_rows, ed6_ter_impr, ed6_mean_ter_d, ed6_mean_chrf_d = summarize_ed6_grounding(ed6)

    ed7_hyps = ((ed7.get("verdict") or {}).get("hypotheses") or {})
    ed7_confirmed = sum(1 for h in ed7_hyps.values() if isinstance(h, Mapping) and str(h.get("verdict", "")).upper() == "CONFIRMED")

    ed10_tot = ed10.get("corpus_totals") or {}
    ed10_langs = tuple(ed10.get("per_language") or [])

    # Vol II metrics
    v2e3_debt = v2e3.get("debt_clock") or {}
    v2e3_labor = v2e3.get("dual_labor") or {}
    v2e3_series = ((v2e3.get("msgdi") or {}).get("annual_series") or [])
    v2e3_latest = v2e3_series[-1] if v2e3_series else {}
    v2e3_winner = str((((v2e3.get("delphi") or {}).get("kemeny_young_condorcet") or {}).get("selected_winner")) or "P1_AUDIT_FIRST_SOVEREIGN_FUND")

    v2e4_cb = v2e4.get("consensus_benchmark_5k") or {}
    v2e4_reg_list = list(v2e4_cb.get("regimes") or [])
    v2e4_by_id = {str(r.get("regime_id", "")): r for r in v2e4_reg_list}
    r_woe = v2e4_by_id.get("single_woe_logistic", {})
    r_gbdt = v2e4_by_id.get("single_monotonic_gbdt", {})
    r_cons = v2e4_by_id.get("cooke_neuro_symbolic_consensus", {})

    v2e5_bench = v2e5.get("benchmark") or {}
    v2e5_regs = v2e5_bench.get("regimes_by_id") or {}
    b_single = v2e5_regs.get("single_llm_raw", {})
    b_comm = v2e5_regs.get("committee_raw", {})
    b_neuro = v2e5_regs.get("neuro_symbolic_committee", {})
    v2e5_ordered_regs = tuple(
        {"regime_id": rid, **dict(v2e5_regs.get(rid) or {})}
        for rid in ("single_llm_raw", "committee_raw", "neuro_symbolic_committee", "deterministic_kernel")
        if rid in v2e5_regs
    )

    # Vol III metrics
    v3_sess = v3e1.get("session") or {}
    v3_sum = v3e1.get("summary") or {}
    v3_chain = v3e1.get("receipt_chain") or {}
    v3_scores = v3_sum.get("weighted_framework_scores") or {}
    v3_verdict = v3_sum.get("kemeny_young_verdict") or {}
    v3_winner = str(v3_verdict.get("selected_winner") or "F2_KVERITAS_TIERED")
    v3_by_seat_map = v3_sum.get("by_seat") or {}
    v3_weights = v3_sum.get("merit_weights_by_seat") or {}
    v3_seat_rows: List[Dict[str, object]] = []
    max_gen = 1
    for seat in ("philosopher", "politician", "entrepreneur", "clergy", "student"):
        st = v3_by_seat_map.get(seat) or {}
        mg = int(st.get("max_generation", 1))
        max_gen = max(max_gen, mg)
        v3_seat_rows.append(
            {
                "seat_id": seat,
                "turns": int(st.get("turns", 0)),
                "caught": int(st.get("caught", 0)),
                "fell": int(st.get("fell", 0)),
                "survived": int(st.get("survived", 0)),
                "max_generation": mg,
                "merit_weight": round(float(v3_weights.get(seat, 0.2)), 4),
            }
        )

    total_lean_theorems = sum(ps.total_theorems for ps in proof_suites)
    total_lean_sorry = sum(ps.sorry_count for ps in proof_suites)
    total_lean_axioms = sum(ps.custom_axiom_count for ps in proof_suites)

    return CompendiumMetrics(
        total_publications=len(editions),
        numbered_editions=len(numbered),
        companion_pages=len(editions) - len(numbered),
        total_lean_theorems=total_lean_theorems,
        total_lean_sorry=total_lean_sorry,
        total_lean_axioms=total_lean_axioms,
        provenance_sha256=provenance_sha256,
        generated_utc=generated_utc,
        latest_edition_id=latest.edition_id,
        latest_edition_issue=latest.issue_num or 0,
        ed1_models=len(lb.get("models") or []),
        ed1_samples=int(lb.get("total_samples") or 0),
        ed3_sentences=int(ed3.get("total_sentences") or 0),
        ed3_clean_strict_parse_pct=round(float(ed3_global.get("mean_clean_strict_parse_pct") or 0.0), 2),
        ed3_lean_theorems=len(ed3.get("lean_theorems") or []),
        ed5_raw_words=int(ed5_raw.get("total_words") or 0),
        ed5_diacritic_pct=round(float(ed5_raw.get("diacritic_word_pct") or 0.0), 2),
        ed6_langs_count=len(ed6_rows),
        ed6_ter_reduction_count=ed6_ter_impr,
        ed6_mean_ter_delta=ed6_mean_ter_d,
        ed6_mean_chrf_pp_delta=ed6_mean_chrf_d,
        ed7_run2_episodes=int(ed7.get("completed_episodes") or 0),
        ed7_confirmed_hypotheses=ed7_confirmed,
        ed10_pages=int(ed10_tot.get("total_pages") or 0),
        ed10_target_pages=int(ed10_tot.get("target_pages") or 260),
        ed10_words=int(ed10_tot.get("total_words") or 0),
        ed10_attested_pct=round(float(ed10_tot.get("mean_attested_ratio") or 0.0) * 100.0, 2),
        ed10_hallucination_pct=round(float(ed10_tot.get("ungrounded_hallucination_rate") or 0.0) * 100.0, 2),
        ed10_first_pass_pct=round(float(ed10_tot.get("mean_first_pass_rate") or 0.0) * 100.0, 2),
        v2e1_raw_records=int(v2e1.get("total_raw_records") or 0),
        v2e1_verified_incidents=int(v2e1.get("total_verified_incidents") or 0),
        v2e1_clusters=int(v2e1.get("total_clusters") or 0),
        v2e1_hypotheses=int(v2e1.get("total_hypotheses") or 0),
        v2e1_proven_supported=int(v2e1.get("proven_or_supported_count") or 0),
        v2e2_episodes=int(v2e2.get("total_episodes") or 10),
        v2e3_debt_usd_bn=round(float(v2e3_debt.get("total_debt_usd_bn") or 0.0), 3),
        v2e3_debt_fcfa_bn=round(float(v2e3_debt.get("total_debt_fcfa_bn") or 0.0), 2),
        v2e3_debt_gdp_pct=round(float(v2e3_debt.get("debt_to_gdp_pct") or 0.0), 2),
        v2e3_youth_neet_pct=round(float(v2e3_labor.get("youth_neet_pct") or 0.0), 2),
        v2e3_msgdi_geo=round(float(v2e3_latest.get("msgdi_geometric") or 0.0), 4),
        v2e3_delphi_winner=v2e3_winner,
        v2e4_auc_gbdt=round(float(r_gbdt.get("roc_auc") or 0.0), 4),
        v2e4_auc_consensus=round(float(r_cons.get("roc_auc") or 0.0), 4),
        v2e4_raroc_woe_pct=round(float(r_woe.get("portfolio_raroc_pct") or 0.0), 2),
        v2e4_raroc_gbdt_pct=round(float(r_gbdt.get("portfolio_raroc_pct") or 0.0), 2),
        v2e4_raroc_consensus_pct=round(float(r_cons.get("portfolio_raroc_pct") or 0.0), 2),
        v2e4_fraud_leak_consensus_pct=round(float(r_cons.get("fraud_leakage_pct") or 0.0), 2),
        v2e4_usury_viol_consensus_pct=round(float(r_cons.get("usury_dsti_violation_pct") or 0.0), 2),
        v2e4_fleiss_kappa=round(float(v2e4_cb.get("fleiss_kappa") or 0.0), 4),
        v2e4_kendalls_w=round(float(v2e4_cb.get("kendalls_w") or 0.0), 4),
        v2e5_scenarios=int(v2e5_bench.get("n_scenarios") or 60),
        v2e5_brvm_eom_count=24,
        v2e5_rat_single=round(float(b_single.get("rationality_score") or 0.0), 2),
        v2e5_rat_committee=round(float(b_comm.get("rationality_score") or 0.0), 2),
        v2e5_rat_neuro=round(float(b_neuro.get("rationality_score") or 0.0), 2),
        v2e5_trap_single_pct=round(float(b_single.get("trap_rejection_pct") or 0.0), 2),
        v2e5_trap_neuro_pct=round(float(b_neuro.get("trap_rejection_pct") or 0.0), 2),
        v2e5_sycophancy_single_pct=round(float(b_single.get("sycophancy_rate_pct") or 0.0), 2),
        v2e5_sycophancy_neuro_pct=round(float(b_neuro.get("sycophancy_rate_pct") or 0.0), 2),
        v3e1_run_id=str(v3_sess.get("run_id") or "veritas-live"),
        v3e1_elapsed_seconds=int(v3_sess.get("elapsed_seconds") or 0),
        v3e1_turns=int(v3_sum.get("total_turns") or 0),
        v3e1_eliminations=int(v3_sum.get("total_eliminations") or 0),
        v3e1_traps_caught=int(v3_sum.get("total_traps_caught") or 0),
        v3e1_kendalls_w=round(float(v3_sum.get("kendalls_w") or 0.0), 4),
        v3e1_winner=v3_winner,
        v3e1_winner_score=round(float(v3_scores.get(v3_winner) or 0.0), 2),
        v3e1_f1_score=round(float(v3_scores.get("F1_GLASS_BOX_OPEN") or 0.0), 2),
        v3e1_f3_score=round(float(v3_scores.get("F3_VELOCITY_SELF_ATTEST") or 0.0), 2),
        v3e1_f4_score=round(float(v3_scores.get("F4_HUMAN_MORATORIUM") or 0.0), 2),
        v3e1_receipt_count=int(v3_chain.get("count") or 0),
        v3e1_receipt_valid=bool(v3_chain.get("valid", False)),
        v3e1_max_gen=max_gen,
        editions=editions,
        volume_rollups=rollups,
        proof_suites=tuple(proof_suites),
        ed10_per_lang=ed10_langs,
        ed6_per_lang=ed6_rows,
        v2e4_regimes=tuple(v2e4_reg_list),
        v2e5_regimes=v2e5_ordered_regs,
        v3e1_by_seat=tuple(v3_seat_rows),
    )
