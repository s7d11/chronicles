"""Comprehensive test suite for Vol. II, Edition No. 4 (The Credit-Invisible Ledger)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import numpy as np
import pytest

from credit_lab import EDITION_ID, HF_REPO_ID, SCHEMA_VERSION
from credit_lab.application.article_generator import (
    render_broadsheet_html,
    render_broadsheet_html_fr,
    render_study_markdown,
    render_study_markdown_fr,
)
from credit_lab.application.pipeline import (
    run_live_credit_committee,
    run_quantitative_and_consensus_study,
)
from credit_lab.domain.catalog import (
    CREDIT_COMMITTEE_ROSTER,
    MALIAN_ARCHETYPES,
    WAEMU_BASELINES,
    VertexGeminiPolicyError,
    assert_no_vertex_gemini,
)
from credit_lab.domain.revolving_engine import (
    check_hard_veto_gates,
    compute_ifrs9_ecl,
    compute_revolving_ead,
    compute_unit_economics_comparison,
    evaluate_deterministic_policy,
    simulate_12cycle_bayesian_graduation,
)
from credit_lab.domain.risk_models import (
    fit_monotonic_gbdt_scorecard,
    fit_woe_logistic_scorecard,
    verify_monotonicity_empirically,
)
from credit_lab.domain.synthetic_cohort import (
    extract_feature_matrix,
    generate_synthetic_cohort,
    select_stratified_live_slice,
)
from credit_lab.infrastructure.hf_repository import flatten_record_for_hf_viewer
from credit_lab.infrastructure.lean_verifier import CreditLeanProofVerifier
from credit_lab.infrastructure.llm_gateway import CreditCommitteeLlmGateway

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_zero_vertex_gemini_policy_enforced() -> None:
    for ag in CREDIT_COMMITTEE_ROSTER:
        assert_no_vertex_gemini(ag.provider, ag.model_id)
        assert_no_vertex_gemini(ag.fallback_provider, ag.fallback_model_id)
    with pytest.raises(VertexGeminiPolicyError):
        assert_no_vertex_gemini("vertex", "gemini-2.5-pro")
    with pytest.raises(VertexGeminiPolicyError):
        assert_no_vertex_gemini("openrouter", "openrouter/free")


def test_synthetic_cohort_reproducibility_and_archetypes() -> None:
    c1 = generate_synthetic_cohort(600, seed=42, prefix="T")
    c2 = generate_synthetic_cohort(600, seed=42, prefix="T")
    assert c1 == c2
    assert len(c1) == 600
    seen = {r["archetype"] for r in c1}
    assert seen == {a.archetype_id for a in MALIAN_ARCHETYPES}
    assert all(r["bic_uemoa_file"] == "NONE" for r in c1)


def test_non_compensatory_hard_veto_and_bceao_usury_caps() -> None:
    prime_dossier = {
        "dossier_id": "MLI-TEST-01",
        "archetype": "bamako_salaried_formal",
        "requested_tier": "tier2_bank",
        "requested_limit_xof": 200_000.0,
        "kyc_nina_aes_verified": True,
        "bic_uemoa_consent": True,
        "signals": {
            "mm_net_inflow_90d_xof": 1_800_000.0,
            "inflow_volatility_cv": 0.08,
            "cico_retention_ratio": 0.40,
            "zero_balance_days_90d": 0,
            "airtime_topup_cadence_days": 3.0,
            "utility_bill_ontime_ratio": 1.0,
            "merchant_qr_repeat_ratio": 0.5,
            "tontine_pledge_xof": 40_000.0,
            "tontine_pledge_ratio": 0.2,
            "wallet_tenure_days": 800,
            "sim_swap_days_ago": 400,
            "shared_device_degree": 1,
            "existing_monthly_debt_xof": 20_000.0,
            "existing_dsti_ratio": 0.03,
            "cercle_macro_stress_idx": 0.15,
        },
    }
    ok_dec = evaluate_deterministic_policy(prime_dossier, calibrated_pd=0.018)
    assert ok_dec.decision == "APPROVE_TIER2_BANK"
    assert ok_dec.assigned_teg <= float(WAEMU_BASELINES["bank_teg_cap"]) + 1e-9
    assert ok_dec.approved_limit_xof > 0

    # Trigger SIM-swap hard-veto on the exact same high-cashflow applicant
    veto_dossier = dict(prime_dossier)
    veto_dossier["signals"] = dict(prime_dossier["signals"])
    veto_dossier["signals"]["sim_swap_days_ago"] = 3
    vetoes = check_hard_veto_gates(veto_dossier)
    assert "VETO_SIM_SWAP_RECENT" in vetoes
    rej_dec = evaluate_deterministic_policy(veto_dossier, calibrated_pd=0.005)
    assert rej_dec.decision == "REJECT"
    assert rej_dec.approved_limit_xof == 0.0


def test_revolving_ead_ifrs9_and_bayesian_contraction() -> None:
    ead = compute_revolving_ead(drawn_xof=60_000, limit_xof=100_000, ccf=0.72)
    assert 60_000 <= ead <= 100_000
    ecl12, ecl_lt = compute_ifrs9_ecl(0.05, 0.65, ead, 0.24, stage=1, behavioral_months=24)
    assert 0.0 < ecl12 < ecl_lt

    grad = simulate_12cycle_bayesian_graduation()
    pds = [float(c["posterior_pd"]) for c in grad["cycles"]]  # type: ignore[index]
    assert all(pds[i + 1] < pds[i] for i in range(len(pds) - 1))
    assert grad["graduated_to_tier2_cycle"] is not None

    ue = compute_unit_economics_comparison()
    assert len(ue) == 5
    assert any(r["teg_cap_pct"] == 14.0 for r in ue)
    assert any(r["teg_cap_pct"] == 24.0 for r in ue)


def test_monotonic_gbdt_and_woe_scorecards() -> None:
    cohort = generate_synthetic_cohort(1200, seed=99, prefix="M")
    nf = [r for r in cohort if not bool(r["is_fraud_ring"])]
    x, y = extract_feature_matrix(nf)
    woe = fit_woe_logistic_scorecard(x, y, n_bins=5)
    gbdt = fit_monotonic_gbdt_scorecard(x, y, seed=99)
    mono = verify_monotonicity_empirically(gbdt, x[:150])
    assert mono["strictly_monotone"] is True
    assert mono["monotonicity_violations"] == 0
    assert np.all((woe.predict_pd(x[:20]) > 0) & (woe.predict_pd(x[:20]) < 1))


def test_live_committee_pipeline_with_mock_transport_and_article_gen() -> None:
    study = run_quantitative_and_consensus_study(n_train=1000, n_bench=400, seed_train=11, seed_bench=22)
    assert study["consensus_benchmark_5k"]["n_benchmark_dossiers"] == 400  # type: ignore[index]
    regimes = study["consensus_benchmark_5k"]["regimes"]  # type: ignore[index]
    assert regimes[-1]["fraud_leakage_pct"] == 0.0
    assert regimes[-1]["usury_dsti_violation_pct"] == 0.0

    def _mock_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        user_msg = json.loads(body["messages"][1]["content"])
        decisions = [
            {"id": d["id"], "vote": "REJECT" if d["vetoes"] else "APPROVE", "note": "Mock audit ok."}
            for d in user_msg["dossiers"]
        ]
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json.dumps({"decisions": decisions})}}]},
        )

    gw = CreditCommitteeLlmGateway(
        adaption_key="k",
        nvidia_key="k",
        adaption_pace_seconds=0.0,
        transport=httpx.MockTransport(_mock_handler),
    )
    comm = asyncio.run(run_live_credit_committee(study, gw, live_limit=12, batch_size=6, offline=False))
    assert comm["n_live_dossiers"] == 12
    assert comm["live_calls_succeeded"] == comm["total_batch_calls"]
    assert comm["live_vote_share_pct"] == 100.0

    # Verify HF flattening & auto-generated study article rendering
    flat = flatten_record_for_hf_viewer(comm["dossiers"][0])
    assert flat["schema_version"] == SCHEMA_VERSION
    assert "agent_votes_json" in flat

    lean_mock = {
        "compiled": True,
        "toolchain": "leanprover/lean4:v4.36.0",
        "zero_sorry": True,
        "zero_custom_axioms": True,
        "theorem_count": 8,
        "theorems_verified": [{"file": "MaliCreditProofs/Invariants.lean", "name": "non_compensatory_kyc_fraud_veto", "signature": "..."}],
    }
    payload = {
        "edition_id": EDITION_ID,
        "companion_id": "vol2-ed4-observatory",
        "hf_repo_id": HF_REPO_ID,
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": "2026-12-14T00:00:00Z",
        "waemu_baselines": WAEMU_BASELINES,
        "cohort_summary": study["cohort_summary"],
        "scorecards": study["scorecards"],
        "consensus_benchmark_5k": study["consensus_benchmark_5k"],
        "graduation_simulation": study["graduation_simulation"],
        "unit_economics_waemu": study["unit_economics_waemu"],
        "sample_dossiers_6": study["sample_dossiers_6"],
        "live_credit_committee": {**{k: v for k, v in comm.items() if k != "dossiers"}, "featured_dossiers": comm["dossiers"]},
        "lean_proofs": lean_mock,
    }
    md = render_study_markdown(payload)
    html = render_broadsheet_html(payload)
    md_fr = render_study_markdown_fr(payload)
    html_fr = render_broadsheet_html_fr(payload)
    assert "The Credit-Invisible Ledger" in md
    assert 'data-page-id="vol-02-no-04"' in html
    assert "window.print()" in html
    assert "Le Grand Livre des Invisibles du Crédit" in md_fr
    assert 'data-page-id="vol2-ed4-fr"' in html_fr
    assert 'lang="fr"' in html_fr


def test_lean_proof_package_hygiene() -> None:
    verifier = CreditLeanProofVerifier(REPO_ROOT / "proofs" / "mali_credit_proofs")
    report = verifier.verify_package()
    assert report["zero_sorry"] is True
    assert report["zero_custom_axioms"] is True
    assert int(report["theorem_count"]) == 8
