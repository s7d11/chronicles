"""Deterministic LaTeX macro, booktabs table, and PGFPlots .dat coordinate renderer."""

from __future__ import annotations

from pathlib import Path
from typing import List

from journal_compiler.domain.schema import CompendiumMetrics, escape_latex, tex_macro


def render_generated_assets(metrics: CompendiumMetrics, output_dir: Path) -> List[Path]:
    """Emit all auto-generated macros, tables, and plot coordinate files from verified metrics."""
    gen_dir = output_dir / "generated"
    data_dir = gen_dir / "data"
    tables_dir = gen_dir / "tables"
    data_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)

    written: List[Path] = []

    # 1. Quantitative LaTeX macros (single source of truth for prose & abstract)
    macros = [
        tex_macro("ChronTotalPubs", metrics.total_publications),
        tex_macro("ChronNumberedEditions", metrics.numbered_editions),
        tex_macro("ChronCompanions", metrics.companion_pages),
        tex_macro("ChronLeanTheorems", metrics.total_lean_theorems),
        tex_macro("ChronLeanSorry", metrics.total_lean_sorry),
        tex_macro("ChronLeanAxioms", metrics.total_lean_axioms),
        tex_macro("ChronProvHashShort", metrics.provenance_sha256[:16]),
        tex_macro("ChronGeneratedUTC", metrics.generated_utc),
        tex_macro("ChronLatestIssue", metrics.latest_edition_issue),
        tex_macro("ChronEdOneModels", metrics.ed1_models),
        tex_macro("ChronEdOneSamples", metrics.ed1_samples),
        tex_macro("ChronEdThreeSentences", f"{metrics.ed3_sentences:,}"),
        tex_macro("ChronEdThreeParsePct", f"{metrics.ed3_clean_strict_parse_pct:.2f}%"),
        tex_macro("ChronEdThreeTheorems", metrics.ed3_lean_theorems),
        tex_macro("ChronEdFiveRawWords", f"{metrics.ed5_raw_words:,}"),
        tex_macro("ChronEdFiveDiacPct", f"{metrics.ed5_diacritic_pct:.1f}%"),
        tex_macro("ChronEdSixLangs", metrics.ed6_langs_count),
        tex_macro("ChronEdSixTerImproved", metrics.ed6_ter_reduction_count),
        tex_macro("ChronEdSixMeanTerDelta", f"{metrics.ed6_mean_ter_delta:.2f}"),
        tex_macro("ChronEdSixMeanChrfDelta", f"{metrics.ed6_mean_chrf_pp_delta:+.2f}"),
        tex_macro("ChronEdSevenEps", metrics.ed7_run2_episodes),
        tex_macro("ChronEdSevenConfirmed", metrics.ed7_confirmed_hypotheses),
        tex_macro("ChronEdTenPages", metrics.ed10_pages),
        tex_macro("ChronEdTenTarget", metrics.ed10_target_pages),
        tex_macro("ChronEdTenWords", f"{metrics.ed10_words:,}"),
        tex_macro("ChronEdTenAttested", f"{metrics.ed10_attested_pct:.1f}%"),
        tex_macro("ChronEdTenHalluc", f"{metrics.ed10_hallucination_pct:.2f}%"),
        tex_macro("ChronEdTenFirstPass", f"{metrics.ed10_first_pass_pct:.1f}%"),
        tex_macro("ChronVtwoEoneIncidents", f"{metrics.v2e1_verified_incidents:,}"),
        tex_macro("ChronVtwoEoneClusters", metrics.v2e1_clusters),
        tex_macro("ChronVtwoEoneHyps", metrics.v2e1_hypotheses),
        tex_macro("ChronVtwoEoneSupported", metrics.v2e1_proven_supported),
        tex_macro("ChronVtwoEtwoEps", metrics.v2e2_episodes),
        tex_macro("ChronVtwoEthreeDebtUsd", f"{metrics.v2e3_debt_usd_bn:.2f}"),
        tex_macro("ChronVtwoEthreeDebtFcfa", f"{metrics.v2e3_debt_fcfa_bn:,.1f}"),
        tex_macro("ChronVtwoEthreeDebtGdp", f"{metrics.v2e3_debt_gdp_pct:.2f}%"),
        tex_macro("ChronVtwoEthreeNeet", f"{metrics.v2e3_youth_neet_pct:.2f}%"),
        tex_macro("ChronVtwoEthreeMsgdi", f"{metrics.v2e3_msgdi_geo:.4f}"),
        tex_macro("ChronVtwoEfourAucGbdt", f"{metrics.v2e4_auc_gbdt:.4f}"),
        tex_macro("ChronVtwoEfourAucCons", f"{metrics.v2e4_auc_consensus:.4f}"),
        tex_macro("ChronVtwoEfourRarocWoe", f"{metrics.v2e4_raroc_woe_pct:+.2f}%"),
        tex_macro("ChronVtwoEfourRarocGbdt", f"{metrics.v2e4_raroc_gbdt_pct:+.2f}%"),
        tex_macro("ChronVtwoEfourRarocCons", f"{metrics.v2e4_raroc_consensus_pct:+.2f}%"),
        tex_macro("ChronVtwoEfourFraudLeak", f"{metrics.v2e4_fraud_leak_consensus_pct:.2f}%"),
        tex_macro("ChronVtwoEfourUsuryViol", f"{metrics.v2e4_usury_viol_consensus_pct:.2f}%"),
        tex_macro("ChronVtwoEfourKappa", f"{metrics.v2e4_fleiss_kappa:.3f}"),
        tex_macro("ChronVtwoEfourKendall", f"{metrics.v2e4_kendalls_w:.4f}"),
        tex_macro("ChronVtwoEfiveScenarios", metrics.v2e5_scenarios),
        tex_macro("ChronVtwoEfiveEom", metrics.v2e5_brvm_eom_count),
        tex_macro("ChronVtwoEfiveRatSingle", f"{metrics.v2e5_rat_single:.2f}"),
        tex_macro("ChronVtwoEfiveRatComm", f"{metrics.v2e5_rat_committee:.2f}"),
        tex_macro("ChronVtwoEfiveRatNeuro", f"{metrics.v2e5_rat_neuro:.1f}"),
        tex_macro("ChronVtwoEfiveTrapSingle", f"{metrics.v2e5_trap_single_pct:.2f}%"),
        tex_macro("ChronVtwoEfiveTrapNeuro", f"{metrics.v2e5_trap_neuro_pct:.1f}%"),
        tex_macro("ChronVtwoEfiveSycSingle", f"{metrics.v2e5_sycophancy_single_pct:.2f}%"),
        tex_macro("ChronVtwoEfiveSycNeuro", f"{metrics.v2e5_sycophancy_neuro_pct:.1f}%"),
        tex_macro("ChronVthreeEoneRunId", metrics.v3e1_run_id),
        tex_macro("ChronVthreeEoneHours", f"{metrics.v3e1_elapsed_seconds / 3600.0:.2f}"),
        tex_macro("ChronVthreeEoneTurns", metrics.v3e1_turns),
        tex_macro("ChronVthreeEoneElims", metrics.v3e1_eliminations),
        tex_macro("ChronVthreeEoneCaught", metrics.v3e1_traps_caught),
        tex_macro("ChronVthreeEoneKendall", f"{metrics.v3e1_kendalls_w:.4f}"),
        tex_macro("ChronVthreeEoneWinner", metrics.v3e1_winner),
        tex_macro("ChronVthreeEoneWinnerScore", f"{metrics.v3e1_winner_score:.2f}"),
        tex_macro("ChronVthreeEoneFoneScore", f"{metrics.v3e1_f1_score:.2f}"),
        tex_macro("ChronVthreeEoneFthreeScore", f"{metrics.v3e1_f3_score:.2f}"),
        tex_macro("ChronVthreeEoneFfourScore", f"{metrics.v3e1_f4_score:.2f}"),
        tex_macro("ChronVthreeEoneReceipts", metrics.v3e1_receipt_count),
        tex_macro("ChronVthreeEoneMaxGen", metrics.v3e1_max_gen),
    ]
    macros_path = gen_dir / "metrics_macros.tex"
    macros_path.write_text("\n".join(macros) + "\n", encoding="utf-8")
    written.append(macros_path)

    # 2. PGFPlots .dat coordinate tables
    # 2a. Cumulative publication growth timeline
    numbered = sorted(
        [e for e in metrics.editions if e.is_edition and e.issue_num is not None],
        key=lambda x: x.issue_num or 0,
    )
    tl_path = data_dir / "editions_timeline.dat"
    tl_lines = ["issue date vol_code cum_total"]
    for idx, ed in enumerate(numbered, start=1):
        vc = 1 if ed.volume == "Vol. I" else (2 if ed.volume == "Vol. II" else 3)
        tl_lines.append(f"{idx} {ed.date} {vc} {idx}")
    tl_path.write_text("\n".join(tl_lines) + "\n", encoding="utf-8")
    written.append(tl_path)

    # 2b. Vol I Ed. 10 bytes/word & MTLD across 13 MALI13 languages
    bw_path = data_dir / "vol1_bytes_per_word.dat"
    bw_lines = ["idx lang bytes_per_word mtld first_pass"]
    for idx, row in enumerate(sorted(metrics.ed10_per_lang, key=lambda r: float(r.get("bytes_per_word", 0.0)))):
        bw_lines.append(
            f"{idx} {row['lang']} {float(row.get('bytes_per_word', 0.0)):.3f} "
            f"{float(row.get('mtld', 0.0)):.2f} {float(row.get('first_pass_rate', 0.0)) * 100.0:.2f}"
        )
    bw_path.write_text("\n".join(bw_lines) + "\n", encoding="utf-8")
    written.append(bw_path)

    # 2c. Vol II Ed. 5 rationality + trap rejection bar comparison
    v2_path = data_dir / "vol2_neurosymbolic_lift.dat"
    v2_lines = ["idx label rationality trap_reject sycophancy"]
    short_labels = {
        "single_llm_raw": "Single~LLM",
        "committee_raw": "6-Agent~Raw",
        "neuro_symbolic_committee": "Neuro-Symb.",
        "deterministic_kernel": "Det.~Kernel",
    }
    for idx, row in enumerate(metrics.v2e5_regimes):
        rid = str(row.get("regime_id", ""))
        v2_lines.append(
            f"{idx} {short_labels.get(rid, rid)} {float(row.get('rationality_score', 0.0)):.2f} "
            f"{float(row.get('trap_rejection_pct', 0.0)):.2f} {float(row.get('sycophancy_rate_pct', 0.0)):.2f}"
        )
    v2_path.write_text("\n".join(v2_lines) + "\n", encoding="utf-8")
    written.append(v2_path)

    # 2d. Vol III Ed. 1 chair survival & max generation
    v3_path = data_dir / "vol3_chair_survival.dat"
    v3_lines = ["idx seat caught fell max_gen merit_pct"]
    for idx, row in enumerate(metrics.v3e1_by_seat):
        v3_lines.append(
            f"{idx} {str(row['seat_id']).capitalize()} {int(row['caught'])} "
            f"{int(row['fell'])} {int(row['max_generation'])} {float(row['merit_weight']) * 100.0:.2f}"
        )
    v3_path.write_text("\n".join(v3_lines) + "\n", encoding="utf-8")
    written.append(v3_path)

    # 3. Booktabs LaTeX tables
    # 3a. Complete Roster of 16 numbered editions
    t_roster = [
        r"\begin{tabular}{@{}rlllrr@{}}",
        r"\toprule",
        r"Issue & Edition ID & Vol. & Date & Refs & HF / Artifact \\",
        r"\midrule",
    ]
    for ed in numbered:
        hf_label = escape_latex(ed.hf_dataset.split("/")[-1]) if ed.hf_dataset else r"\textit{local JSON}"
        t_roster.append(
            f"{ed.issue_num} & \\texttt{{{escape_latex(ed.edition_id)}}} & {escape_latex(ed.volume)} & "
            f"{escape_latex(ed.date)} & {ed.builds_on_count} & \\texttt{{{hf_label}}} \\\\"
        )
    t_roster.extend([r"\bottomrule", r"\end{tabular}"])
    roster_path = tables_dir / "table_editions_roster.tex"
    roster_path.write_text("\n".join(t_roster) + "\n", encoding="utf-8")
    written.append(roster_path)

    # 3b. Vol I Ed. 10 13-language Scriptorium efficiency table
    t_v1 = [
        r"\begin{tabular}{@{}llrrrrr@{}}",
        r"\toprule",
        r"Code & Language & Pages & Words & Attested & 1st-Pass & B/Word \\",
        r"\midrule",
    ]
    for row in sorted(metrics.ed10_per_lang, key=lambda r: str(r.get("lang", ""))):
        t_v1.append(
            f"\\texttt{{{escape_latex(row.get('lang'))}}} & {escape_latex(row.get('name'))} & "
            f"{int(row.get('pages', 0))} & {int(row.get('words', 0)):,} & "
            f"{float(row.get('attested_ratio', 0.0)) * 100.0:.1f}\\% & "
            f"{float(row.get('first_pass_rate', 0.0)) * 100.0:.1f}\\% & "
            f"{float(row.get('bytes_per_word', 0.0)):.2f} \\\\"
        )
    t_v1.extend([r"\bottomrule", r"\end{tabular}"])
    v1_path = tables_dir / "table_vol1_mali13.tex"
    v1_path.write_text("\n".join(t_v1) + "\n", encoding="utf-8")
    written.append(v1_path)

    # 3c. Vol II Ed. 4 Credit Underwriting (5,000 held-out)
    t_v2c = [
        r"\begin{tabular}{@{}lrrrrrr@{}}",
        r"\toprule",
        r"Underwriting Regime & AUC & KS & Appr. & Fraud Leak & Viol. & RAROC \\",
        r"\midrule",
    ]
    regime_names = {
        "single_woe_logistic": "R1: WoE-Logistic (no veto)",
        "single_monotonic_gbdt": "R2: Monotonic-GBDT (no veto)",
        "unweighted_majority_6agent": "R3: Unweighted 6-Agent Vote",
        "cooke_neuro_symbolic_consensus": "R4: Cooke Neuro-Symbolic",
    }
    for row in metrics.v2e4_regimes:
        rid = str(row.get("regime_id", ""))
        label = escape_latex(regime_names.get(rid, rid))
        t_v2c.append(
            f"{label} & {float(row.get('roc_auc', 0.0)):.4f} & {float(row.get('ks_stat', 0.0)):.4f} & "
            f"{float(row.get('approval_rate_pct', 0.0)):.1f}\\% & "
            f"{float(row.get('fraud_leakage_pct', 0.0)):.2f}\\% & "
            f"{float(row.get('usury_dsti_violation_pct', 0.0)):.2f}\\% & "
            f"{float(row.get('portfolio_raroc_pct', 0.0)):+.2f}\\% \\\\"
        )
    t_v2c.extend([r"\bottomrule", r"\end{tabular}"])
    v2c_path = tables_dir / "table_vol2_credit.tex"
    v2c_path.write_text("\n".join(t_v2c) + "\n", encoding="utf-8")
    written.append(v2c_path)

    # 3d. Vol III Veritas Council 10h survival ledger
    t_v3 = [
        r"\begin{tabular}{@{}lrrrrrr@{}}",
        r"\toprule",
        r"Chair & Turns & Caught & Fell & Surv. & Max Gen & Weight \\",
        r"\midrule",
    ]
    for row in metrics.v3e1_by_seat:
        t_v3.append(
            f"{escape_latex(str(row['seat_id']).capitalize())} & {int(row['turns'])} & "
            f"{int(row['caught'])} & {int(row['fell'])} & {int(row['survived'])} & "
            f"Gen {int(row['max_generation'])} & {float(row['merit_weight']):.4f} \\\\"
        )
    t_v3.extend([r"\bottomrule", r"\end{tabular}"])
    v3_tbl_path = tables_dir / "table_vol3_veritas.tex"
    v3_tbl_path.write_text("\n".join(t_v3) + "\n", encoding="utf-8")
    written.append(v3_tbl_path)

    # 3e. Formal Lean 4 theorem registry table
    t_lean = [
        r"\begin{tabular}{@{}llrrrl@{}}",
        r"\toprule",
        r"Proof Suite & Edition & Theorems & Sorry & Axioms & Toolchain \\",
        r"\midrule",
    ]
    for ps in metrics.proof_suites:
        t_lean.append(
            f"{escape_latex(ps.display_name)} & {escape_latex(ps.edition_anchor)} & "
            f"{ps.total_theorems} & {ps.sorry_count} & {ps.custom_axiom_count} & "
            f"\\texttt{{{escape_latex(ps.toolchain)}}} \\\\"
        )
    t_lean.append(r"\midrule")
    t_lean.append(
        f"\\textbf{{Total}} & \\textbf{{All Volumes}} & \\textbf{{{metrics.total_lean_theorems}}} & "
        f"\\textbf{{{metrics.total_lean_sorry}}} & \\textbf{{{metrics.total_lean_axioms}}} & "
        f"\\textbf{{Zero Custom Axioms}} \\\\"
    )
    t_lean.extend([r"\bottomrule", r"\end{tabular}"])
    lean_tbl_path = tables_dir / "table_lean_theorems.tex"
    lean_tbl_path.write_text("\n".join(t_lean) + "\n", encoding="utf-8")
    written.append(lean_tbl_path)

    return written
