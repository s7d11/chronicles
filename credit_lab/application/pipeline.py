"""End-to-End Application Pipeline for Volume II, Edition No. 4 (The Credit-Invisible Ledger).

Strict Command-Query Separation:
- Query use cases compute quantitative scorecards, 5,000-dossier consensus efficiency,
  12-cycle Bayesian graduation, and live 6-agent Credit Committee audits without side effects.
- Command use cases persist the static-first JSON bundle, auto-generate the print-ready
  broadsheet & Markdown study article, and stream all 6 splits directly to Hugging Face.
"""

from __future__ import annotations

import asyncio
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
from typing import Dict, List, Mapping, Optional, Sequence, Tuple
import numpy as np

from credit_lab import COMPANION_ID, EDITION_ID, HF_REPO_ID, SCHEMA_VERSION
from credit_lab.domain.catalog import (
    ARCHETYPE_BY_ID,
    CREDIT_COMMITTEE_ROSTER,
    CommitteeAgentSpec,
    FEATURE_NAMES,
    WAEMU_BASELINES,
)
from credit_lab.domain.consensus_benchmark import run_5k_consensus_benchmark
from credit_lab.domain.revolving_engine import (
    PolicyDecision,
    compute_unit_economics_comparison,
    evaluate_deterministic_policy,
    simulate_12cycle_bayesian_graduation,
)
from credit_lab.domain.risk_models import (
    evaluate_scorecard_metrics,
    fit_monotonic_gbdt_scorecard,
    fit_woe_logistic_scorecard,
    top_adverse_action_reasons,
    verify_monotonicity_empirically,
)
from credit_lab.domain.synthetic_cohort import (
    extract_feature_matrix,
    generate_synthetic_cohort,
    select_stratified_live_slice,
    summarize_cohort_archetypes,
)
from credit_lab.infrastructure.hf_repository import (
    CreditHfStreamingRepository,
    build_hf_dataset_card_markdown,
    encode_jsonl_bytes,
)
from credit_lab.infrastructure.lean_verifier import CreditLeanProofVerifier
from credit_lab.infrastructure.llm_gateway import CreditCommitteeLlmGateway


def _cohens_kappa(y_a: Sequence[int], y_b: Sequence[int]) -> float:
    if not y_a or len(y_a) != len(y_b):
        return 0.0
    a = np.asarray(y_a, dtype=int)
    b = np.asarray(y_b, dtype=int)
    p_o = float(np.mean(a == b))
    p_a1 = float(np.mean(a == 1))
    p_b1 = float(np.mean(b == 1))
    p_e = p_a1 * p_b1 + (1.0 - p_a1) * (1.0 - p_b1)
    if abs(1.0 - p_e) < 1e-12:
        return 1.0
    return round(float((p_o - p_e) / (1.0 - p_e)), 4)


def run_quantitative_and_consensus_study(
    *,
    n_train: int = 10_000,
    n_bench: int = 5_000,
    seed_train: int = 20260601,
    seed_bench: int = 20260602,
) -> Dict[str, object]:
    """Pure Query: train scorecards on 10,000 dossiers & evaluate consensus efficiency on +5,000."""
    train_records = generate_synthetic_cohort(n_train, seed=seed_train, prefix="MLI-TRN")
    bench_records = generate_synthetic_cohort(n_bench, seed=seed_bench, prefix="MLI-BCH")

    # Train statistical scorecards on non-fraud applicants (fraud rings handled by non-compensatory veto)
    train_non_fraud = [r for r in train_records if not bool(r["is_fraud_ring"])]
    x_tr, y_tr = extract_feature_matrix(train_non_fraud)
    x_bch, y_bch = extract_feature_matrix(bench_records)

    woe_card = fit_woe_logistic_scorecard(x_tr, y_tr, n_bins=6)
    gbdt_card = fit_monotonic_gbdt_scorecard(x_tr, y_tr, seed=seed_train)

    tr_pd_woe = woe_card.predict_pd(x_tr)
    tr_pd_gbdt = gbdt_card.predict_pd(x_tr)

    # Evaluate discrimination on non-fraud held-out dossiers (pure credit risk) and full 5,000
    nf_mask = np.array([not bool(r["is_fraud_ring"]) for r in bench_records], dtype=bool)
    bch_pd_woe_nf = woe_card.predict_pd(x_bch[nf_mask])
    bch_pd_gbdt_nf = gbdt_card.predict_pd(x_bch[nf_mask])

    woe_metrics = evaluate_scorecard_metrics(y_bch[nf_mask], bch_pd_woe_nf, tr_pd_woe)
    gbdt_metrics = evaluate_scorecard_metrics(y_bch[nf_mask], bch_pd_gbdt_nf, tr_pd_gbdt)
    mono_audit = verify_monotonicity_empirically(gbdt_card, x_bch[:400])

    # Run full 5,000-dossier multi-agent consensus efficiency benchmark
    consensus_5k = run_5k_consensus_benchmark(
        bench_records, x_bch, y_bch, woe_card, gbdt_card
    )
    consensus_pd_vec = consensus_5k.pop("consensus_pd_vector")

    # 12-cycle Bayesian graduation & Contextual Thompson Sampling
    graduation = simulate_12cycle_bayesian_graduation()
    unit_econ = compute_unit_economics_comparison()

    # Build 6 canonical archetype sample dossiers (one clean representative per archetype)
    sample_dossiers: List[Dict[str, object]] = []
    seen_arch: set[str] = set()
    for idx, rec in enumerate(bench_records):
        aid = str(rec["archetype"])
        if aid in seen_arch:
            continue
        seen_arch.add(aid)
        quant_pd = float(0.35 * woe_card.predict_pd(x_bch[idx : idx + 1])[0] + 0.65 * gbdt_card.predict_pd(x_bch[idx : idx + 1])[0])
        pol = evaluate_deterministic_policy(rec, quant_pd)
        attrs = gbdt_card.single_row_attributions(x_bch[idx])
        reasons = top_adverse_action_reasons(attrs, pol.veto_codes, top_k=4)
        sample_dossiers.append({
            "dossier_id": rec["dossier_id"],
            "archetype": aid,
            "archetype_label": ARCHETYPE_BY_ID[aid].label,
            "region_cercle": rec["region_cercle"],
            "urban_rural": rec["urban_rural"],
            "channel": rec["channel"],
            "wallet_provider": rec["wallet_provider"],
            "requested_tier": rec["requested_tier"],
            "requested_limit_xof": rec["requested_limit_xof"],
            "kyc_nina_aes_verified": rec["kyc_nina_aes_verified"],
            "bic_uemoa_consent": rec["bic_uemoa_consent"],
            "signals": rec["signals"],
            "kernel_decision": asdict(pol),
            "adverse_action_reasons": reasons,
        })
        if len(seen_arch) == len(ARCHETYPE_BY_ID):
            break

    return {
        "train_records": train_records,
        "bench_records": bench_records,
        "x_bench": x_bch,
        "woe_card": woe_card,
        "gbdt_card": gbdt_card,
        "consensus_pd_vec": consensus_pd_vec,
        "cohort_summary": {
            "n_train": n_train,
            "n_benchmark": n_bench,
            "n_total": n_train + n_bench,
            "train_archetypes": summarize_cohort_archetypes(train_records),
            "benchmark_archetypes": summarize_cohort_archetypes(bench_records),
        },
        "scorecards": {
            "woe_logistic": {
                "metrics_non_fraud_5k": woe_metrics,
                "iv_by_feature": woe_card.iv_by_feature,
            },
            "monotonic_gbdt": {
                "metrics_non_fraud_5k": gbdt_metrics,
                "monotonicity_audit": mono_audit,
                "auc_lift_over_woe": round(gbdt_metrics["roc_auc"] - woe_metrics["roc_auc"], 4),
            },
        },
        "consensus_benchmark_5k": consensus_5k,
        "graduation_simulation": graduation,
        "unit_economics_waemu": unit_econ,
        "sample_dossiers_6": sample_dossiers,
    }


def _compact_dossier_for_prompt(
    rec: Mapping[str, object],
    pol: PolicyDecision,
) -> Dict[str, object]:
    sig = rec["signals"]  # type: ignore[index]
    return {
        "id": rec["dossier_id"],
        "arch": rec["archetype"],
        "region": rec["region_cercle"],
        "chan": rec["channel"],
        "inflow90d": int(round(float(sig["mm_net_inflow_90d_xof"]))),  # type: ignore[index]
        "cv": sig["inflow_volatility_cv"],  # type: ignore[index]
        "cico": sig["cico_retention_ratio"],  # type: ignore[index]
        "zero_d": sig["zero_balance_days_90d"],  # type: ignore[index]
        "pledge": int(round(float(sig["tontine_pledge_xof"]))),  # type: ignore[index]
        "tenure_d": sig["wallet_tenure_days"],  # type: ignore[index]
        "sim_d": sig["sim_swap_days_ago"],  # type: ignore[index]
        "dev_deg": sig["shared_device_degree"],  # type: ignore[index]
        "kyc": rec["kyc_nina_aes_verified"],
        "bic_ok": rec["bic_uemoa_consent"],
        "req_lim": int(round(float(rec["requested_limit_xof"]))),
        "kernel_pd": pol.calibrated_pd,
        "stressed_pd": pol.stressed_pd,
        "stressed_dsti": pol.stressed_dsti,
        "vetoes": list(pol.veto_codes),
    }


async def _evaluate_agent_batch(
    spec: CommitteeAgentSpec,
    batch_items: Sequence[Dict[str, object]],
    gateway: CreditCommitteeLlmGateway,
    *,
    offline: bool,
) -> Tuple[Dict[str, Dict[str, object]], Dict[str, object]]:
    """Query one committee specialist over a batch of 10 dossiers and parse per-dossier votes."""
    system_prompt = (
        f"You are {spec.role_title} on a Malian financial institution's Credit Committee "
        f"(BCEAO Decision No. 19: Bank TEG <= 14.0%, SFD TEG <= 24.0%, DSTI <= 35%, "
        f"KYC/SIM-swap<14d/tenure<90d/device_deg>2 are non-compensatory hard vetoes). "
        f"Mandate: {spec.mandate} "
        "Return ONLY valid JSON: {\"decisions\": [{\"id\": \"...\", \"vote\": \"APPROVE\"|\"HITL\"|\"REJECT\", \"note\": \"<=18 words\"}]}"
    )
    user_prompt = json.dumps({"dossiers": batch_items}, ensure_ascii=False)
    res = await gateway.query_agent(spec, system_prompt, user_prompt, offline=offline)

    parsed_map: Dict[str, Dict[str, object]] = {}
    parsed = res.get("parsed")
    if isinstance(parsed, dict) and isinstance(parsed.get("decisions"), list):
        for entry in parsed["decisions"]:
            if isinstance(entry, dict) and entry.get("id"):
                vote = str(entry.get("vote", "HITL")).strip().upper()
                if vote not in ("APPROVE", "HITL", "REJECT"):
                    vote = "HITL"
                parsed_map[str(entry["id"])] = {
                    "vote": vote,
                    "note": str(entry.get("note", ""))[:140],
                    "live": True,
                    "provider": res["provider_used"],
                    "model": res["model_used"],
                }

    telemetry = {
        "agent_id": spec.agent_id,
        "live": bool(res["live"] and len(parsed_map) > 0),
        "provider_used": res["provider_used"],
        "model_used": res["model_used"],
        "latency_ms": res["latency_ms"],
        "parsed_count": len(parsed_map),
        "batch_size": len(batch_items),
        "error": res.get("error"),
    }
    return parsed_map, telemetry


def _deterministic_agent_vote(
    spec: CommitteeAgentSpec,
    pol: PolicyDecision,
) -> Dict[str, object]:
    """Kernel-grounded deterministic fallback vote if a provider is offline or omits an ID."""
    if pol.veto_codes:
        vote = "REJECT"
        note = f"Hard-veto triggered ({', '.join(pol.veto_codes[:2])}); limit fixed at 0 XOF."
    elif pol.decision in ("APPROVE_TIER2_BANK", "APPROVE_TIER1_SFD"):
        vote = "APPROVE"
        note = f"Kernel approves {pol.assigned_tier} ({int(pol.approved_limit_xof):,} XOF @ {pol.assigned_teg*100:.1f}% TEG)."
    elif pol.decision == "HITL_ESCALATE":
        vote = "HITL"
        note = f"Borderline stressed PD ({pol.stressed_pd*100:.1f}%) & DSTI ({pol.stressed_dsti*100:.1f}%); escalate to HITL."
    else:
        vote = "REJECT"
        note = "Unviable RAROC under BCEAO TEG cap; reject with adverse-action codes."
    return {
        "vote": vote,
        "note": note,
        "live": False,
        "provider": "deterministic_fallback",
        "model": spec.model_id,
    }


async def run_live_credit_committee(
    study: Mapping[str, object],
    gateway: CreditCommitteeLlmGateway,
    *,
    live_limit: int = 120,
    batch_size: int = 10,
    offline: bool = False,
) -> Dict[str, object]:
    """Execute the 6-agent Neuro-Symbolic Credit Committee over a stratified live slice from the 5k benchmark."""
    bench_records: List[Dict[str, object]] = list(study["bench_records"])  # type: ignore[arg-type]
    x_bch: np.ndarray = study["x_bench"]  # type: ignore[assignment]
    woe_card = study["woe_card"]
    gbdt_card = study["gbdt_card"]
    consensus_pd_vec = study["consensus_pd_vec"]

    id_to_idx = {str(r["dossier_id"]): idx for idx, r in enumerate(bench_records)}
    live_slice = select_stratified_live_slice(
        bench_records,
        n_total=live_limit,
        grey_zone_scores=consensus_pd_vec,  # type: ignore[arg-type]
    )

    # Precompute deterministic kernel decisions & compact prompt items for every live dossier
    kernel_by_id: Dict[str, PolicyDecision] = {}
    reasons_by_id: Dict[str, List[Dict[str, str]]] = {}
    prompt_items: List[Dict[str, object]] = []
    for rec in live_slice:
        did = str(rec["dossier_id"])
        idx = id_to_idx[did]
        quant_pd = float(
            0.35 * woe_card.predict_pd(x_bch[idx : idx + 1])[0]  # type: ignore[attr-defined]
            + 0.65 * gbdt_card.predict_pd(x_bch[idx : idx + 1])[0]  # type: ignore[attr-defined]
        )
        pol = evaluate_deterministic_policy(rec, quant_pd)
        attrs = gbdt_card.single_row_attributions(x_bch[idx])  # type: ignore[attr-defined]
        kernel_by_id[did] = pol
        reasons_by_id[did] = top_adverse_action_reasons(attrs, pol.veto_codes, top_k=4)
        prompt_items.append(_compact_dossier_for_prompt(rec, pol))

    # Execute batched queries across all 6 agents concurrently per batch
    agent_votes_by_dossier: Dict[str, Dict[str, Dict[str, object]]] = {
        str(r["dossier_id"]): {} for r in live_slice
    }
    call_telemetry: List[Dict[str, object]] = []
    t0 = time.monotonic()

    for batch_idx, start in enumerate(range(0, len(prompt_items), batch_size), start=1):
        batch = prompt_items[start : start + batch_size]
        tasks = [
            _evaluate_agent_batch(spec, batch, gateway, offline=offline)
            for spec in CREDIT_COMMITTEE_ROSTER
        ]
        results = await asyncio.gather(*tasks)
        live_ok = 0
        for spec, (parsed_map, telem) in zip(CREDIT_COMMITTEE_ROSTER, results):
            call_telemetry.append(telem)
            if telem["live"]:
                live_ok += 1
            for item in batch:
                did = str(item["id"])
                if did in parsed_map:
                    agent_votes_by_dossier[did][spec.agent_id] = parsed_map[did]
                else:
                    agent_votes_by_dossier[did][spec.agent_id] = _deterministic_agent_vote(spec, kernel_by_id[did])
        print(
            f"[vol2-ed4] batch {batch_idx}/{(len(prompt_items) + batch_size - 1) // batch_size} "
            f"live_agents={live_ok}/6 elapsed={time.monotonic() - t0:.1f}s",
            flush=True,
        )

    elapsed_s = round(time.monotonic() - t0, 2)

    # Audit Neuro-Symbolic guardrail catches (LLM recommends APPROVE on a hard-veto/rejected dossier)
    dossier_records: List[Dict[str, object]] = []
    kernel_bin: List[int] = []
    llm_maj_bin: List[int] = []
    symbolic_veto_catches = 0
    live_vote_count = 0
    total_vote_count = 0

    for rec in live_slice:
        did = str(rec["dossier_id"])
        pol = kernel_by_id[did]
        votes = agent_votes_by_dossier[did]

        n_app = sum(1 for v in votes.values() if v["vote"] == "APPROVE")
        n_hitl = sum(1 for v in votes.values() if v["vote"] == "HITL")
        n_rej = sum(1 for v in votes.values() if v["vote"] == "REJECT")
        live_vote_count += sum(1 for v in votes.values() if bool(v["live"]))
        total_vote_count += len(votes)

        llm_raw_decision = "APPROVE" if n_app >= 4 else ("REJECT" if n_rej >= 3 else "HITL")
        k_is_app = 1 if pol.decision in ("APPROVE_TIER2_BANK", "APPROVE_TIER1_SFD") else 0
        l_is_app = 1 if llm_raw_decision == "APPROVE" else 0
        kernel_bin.append(k_is_app)
        llm_maj_bin.append(l_is_app)

        guardrail_intervened = bool(l_is_app == 1 and pol.decision == "REJECT")
        if guardrail_intervened:
            symbolic_veto_catches += 1

        # Final neuro-symbolic decision is ALWAYS bounded by the deterministic kernel
        final_decision = pol.decision
        hash_input = json.dumps(
            {
                "dossier_id": did,
                "kernel_decision": asdict(pol),
                "votes": {k: v["vote"] for k, v in votes.items()},
            },
            sort_keys=True,
        ).encode("utf-8")
        decision_sha256 = hashlib.sha256(hash_input).hexdigest()[:16]

        dossier_records.append({
            "dossier_id": did,
            "archetype": rec["archetype"],
            "archetype_label": ARCHETYPE_BY_ID[str(rec["archetype"])].label,
            "region_cercle": rec["region_cercle"],
            "channel": rec["channel"],
            "urban_rural": rec["urban_rural"],
            "default_12m_ground_truth": int(rec["default_12m"]),
            "is_fraud_ring": bool(rec["is_fraud_ring"]),
            "requested_limit_xof": rec["requested_limit_xof"],
            "kernel_decision": asdict(pol),
            "llm_raw_majority": llm_raw_decision,
            "final_neuro_symbolic_decision": final_decision,
            "symbolic_guardrail_intervened": guardrail_intervened,
            "vote_tally": {"approve": n_app, "hitl": n_hitl, "reject": n_rej},
            "agent_votes": votes,
            "adverse_action_reasons": reasons_by_id[did],
            "decision_sha256": decision_sha256,
        })

    live_calls = sum(1 for t in call_telemetry if bool(t["live"]))
    providers_used = sorted({str(t["provider_used"]) for t in call_telemetry if bool(t["live"])})
    models_used = sorted({str(t["model_used"]) for t in call_telemetry if bool(t["live"])})

    return {
        "n_live_dossiers": len(dossier_records),
        "live_calls_succeeded": live_calls,
        "total_batch_calls": len(call_telemetry),
        "live_vote_share_pct": round(100.0 * live_vote_count / max(1, total_vote_count), 1),
        "providers_used": providers_used,
        "models_used": models_used,
        "elapsed_seconds": elapsed_s,
        "cohens_kappa_llm_vs_kernel": _cohens_kappa(kernel_bin, llm_maj_bin),
        "symbolic_guardrail_catches": symbolic_veto_catches,
        "roster": [asdict(a) for a in CREDIT_COMMITTEE_ROSTER],
        "dossiers": dossier_records,
    }


def publish_vol2_ed4_bundle(
    *,
    repo_root: Path,
    study: Mapping[str, object],
    committee: Mapping[str, object],
    lean_report: Mapping[str, object],
    push_hf: bool = True,
) -> Dict[str, object]:
    """Write sealed static JSON bundle, auto-generate print-ready article + MD, and stream to HF."""
    from credit_lab.application.article_generator import (
        render_broadsheet_html,
        render_broadsheet_html_fr,
        render_study_markdown,
        render_study_markdown_fr,
    )

    generated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    # Compact static JSON payload for GitHub Pages (keep featured 36 live dossiers in UI bundle,
    # full 120 live dossiers + 15,000 synthetic records streamed to Hugging Face!)
    featured_dossiers = list(committee["dossiers"])[:36]  # type: ignore[index]
    committee_static = {k: v for k, v in committee.items() if k != "dossiers"}
    committee_static["featured_dossiers"] = featured_dossiers

    static_payload: Dict[str, object] = {
        "edition_id": EDITION_ID,
        "companion_id": COMPANION_ID,
        "hf_repo_id": HF_REPO_ID,
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": generated_at,
        "waemu_baselines": WAEMU_BASELINES,
        "cohort_summary": study["cohort_summary"],
        "scorecards": study["scorecards"],
        "consensus_benchmark_5k": study["consensus_benchmark_5k"],
        "graduation_simulation": study["graduation_simulation"],
        "unit_economics_waemu": study["unit_economics_waemu"],
        "sample_dossiers_6": study["sample_dossiers_6"],
        "live_credit_committee": committee_static,
        "lean_proofs": lean_report,
    }

    data_path = repo_root / "site" / "data" / "vol2_ed4_credit.json"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text(json.dumps(static_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Auto-generate comprehensive print-ready study articles (EN + FR HTML broadsheets & Markdown monographs)
    article_md = render_study_markdown(static_payload)
    md_path = repo_root / "docs" / "vol-02-no-04-credit-study.md"
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(article_md, encoding="utf-8")

    article_md_fr = render_study_markdown_fr(static_payload)
    md_fr_path = repo_root / "docs" / "vol-02-no-04-credit-study-fr.md"
    md_fr_path.write_text(article_md_fr, encoding="utf-8")

    broadsheet_html = render_broadsheet_html(static_payload)
    html_path = repo_root / "site" / "editions" / "vol-02-no-04" / "index.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(broadsheet_html, encoding="utf-8")

    broadsheet_html_fr = render_broadsheet_html_fr(static_payload)
    html_fr_path = repo_root / "site" / "editions" / "vol-02-no-04" / "fr.html"
    html_fr_path.write_text(broadsheet_html_fr, encoding="utf-8")

    # Stream all 6 splits + README.md + STUDY_ARTICLE.md directly from RAM to Hugging Face
    hf_receipt: Dict[str, object] = {"pushed": False, "reason": "skipped_by_flag"}
    if push_hf:
        summary_stats = {
            "n_train": study["cohort_summary"]["n_train"],  # type: ignore[index]
            "n_benchmark_5k": study["cohort_summary"]["n_benchmark"],  # type: ignore[index]
            "gbdt_auc_non_fraud": study["scorecards"]["monotonic_gbdt"]["metrics_non_fraud_5k"]["roc_auc"],  # type: ignore[index]
            "consensus_5k_auc": study["consensus_benchmark_5k"]["regimes"][-1]["roc_auc"],  # type: ignore[index]
            "consensus_5k_raroc_pct": study["consensus_benchmark_5k"]["regimes"][-1]["portfolio_raroc_pct"],  # type: ignore[index]
            "live_committee_dossiers": committee["n_live_dossiers"],
            "lean_theorems_verified": lean_report.get("theorem_count", 0),
        }
        shards = {
            "README.md": build_hf_dataset_card_markdown(summary_stats),
            "STUDY_ARTICLE.md": article_md.encode("utf-8"),
            "STUDY_ARTICLE_FR.md": article_md_fr.encode("utf-8"),
            "viewer_data/synthetic_cohort_10k.jsonl": encode_jsonl_bytes(study["train_records"]),  # type: ignore[arg-type]
            "viewer_data/consensus_benchmark_5k.jsonl": encode_jsonl_bytes(study["bench_records"]),  # type: ignore[arg-type]
            "viewer_data/scorecard_benchmarks.jsonl": encode_jsonl_bytes(study["consensus_benchmark_5k"]["regimes"]),  # type: ignore[index,arg-type]
            "viewer_data/graduation_trajectories.jsonl": encode_jsonl_bytes(study["graduation_simulation"]["cycles"]),  # type: ignore[index,arg-type]
            "viewer_data/agentic_dossiers.jsonl": encode_jsonl_bytes(committee["dossiers"]),  # type: ignore[arg-type]
            "viewer_data/lean_proofs.jsonl": encode_jsonl_bytes(lean_report.get("theorems_verified", [])),  # type: ignore[arg-type]
        }
        repo = CreditHfStreamingRepository(repo_id=HF_REPO_ID)
        hf_receipt = repo.push_bundle(
            shards=shards,
            commit_message="Publish Vol. II, No. 4 (The Credit-Invisible Ledger): 15k cohort, 5k consensus benchmark, live 6-agent dossiers, Lean 4.36.0 proofs & STUDY_ARTICLE.md",
        )
        static_payload["hf_receipt"] = hf_receipt
        data_path.write_text(json.dumps(static_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "static_json_path": str(data_path),
        "broadsheet_html_path": str(html_path),
        "study_markdown_path": str(md_path),
        "hf_receipt": hf_receipt,
    }
