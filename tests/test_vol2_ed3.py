"""F.I.R.S.T. Unit, Architectural Seam, Delphi, and Lean 4.36.0 Verification Tests for Vol. II · No. 3."""

from __future__ import annotations

import ast
import asyncio
import io
import json
from pathlib import Path

import httpx
import numpy as np
import openpyxl
import pytest

from governance_lab.domain.catalog import (
    ANALYST_ROSTER,
    CANDIDATE_PATHWAYS,
    DELPHI_CHAIR_SPEC,
    MACRO_PILLARS,
    MSGDI_60_CATALOG,
    OFFICIAL_SOURCES,
    SUBDOMAINS,
    NumericalDomainError,
    VertexGeminiPolicyError,
    assert_no_vertex_gemini,
)
from governance_lab.domain.delphi_math import (
    compute_cooke_performance_weights,
    compute_kendalls_w,
    degroot_delphi_round_step,
    pool_logarithmic,
    solve_kemeny_young_ranking,
)
from governance_lab.domain.econometric_models import fit_all_five_models
from governance_lab.domain.indicator_math import (
    aggregate_geometric,
    aggregate_linear,
    cartwright_field_bottleneck_bounds,
    compute_debt_clock_parameters,
    compute_dual_labor_diagnostics,
    compute_shannon_entropy_weights,
    evaluate_msgdi_panel,
    normalize_goalpost,
    solve_benefit_of_doubt_scores,
)
from governance_lab.infrastructure.hf_repository import (
    build_hf_dataset_card_markdown,
    encode_jsonl_bytes,
)
from governance_lab.infrastructure.lean_verifier import LeanProofVerifier, strip_lean_comments
from governance_lab.infrastructure.llm_gateway import (
    AnalystLlmGateway,
    parse_json_object,
    strip_reasoning_tags,
)
from governance_lab.infrastructure.official_sources import (
    parse_pdf_excerpt_in_memory,
    parse_xlsx_summary_in_memory,
    stream_bytes_bounded,
)

ROOT = Path(__file__).resolve().parent.parent


def _synthetic_raw_panel() -> tuple[list[int], dict[int, dict[str, float]]]:
    years = list(range(2015, 2027))
    panel: dict[int, dict[str, float]] = {}
    for idx, yr in enumerate(years):
        drift = (idx - 10) * 0.015
        row: dict[str, float] = {}
        for sp in MSGDI_60_CATALOG:
            span = sp.upper_goalpost - sp.lower_goalpost
            val = sp.baseline_2025 + sp.polarity * drift * span * 0.12
            row[sp.code] = float(min(sp.upper_goalpost, max(sp.lower_goalpost, val)))
        panel[yr] = row
    return years, panel


def test_clean_architecture_domain_has_zero_infrastructure_imports() -> None:
    forbidden_prefixes = ("httpx", "huggingface_hub", "pypdf", "openpyxl", "subprocess", "governance_lab.infrastructure")
    domain_dir = ROOT / "governance_lab" / "domain"
    for py_file in sorted(domain_dir.glob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(forbidden_prefixes), f"{py_file.name} imports {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(forbidden_prefixes), f"{py_file.name} imports {node.module}"


def test_zero_vertex_and_zero_gemini_policy_enforced() -> None:
    with pytest.raises(VertexGeminiPolicyError):
        assert_no_vertex_gemini("vertex", "gemma-4-31b-it")
    with pytest.raises(VertexGeminiPolicyError):
        assert_no_vertex_gemini("google", "gemini-2.5-pro")
    with pytest.raises(VertexGeminiPolicyError):
        assert_no_vertex_gemini("openrouter", "openrouter/free")

    for spec in (*ANALYST_ROSTER, DELPHI_CHAIR_SPEC):
        assert_no_vertex_gemini(spec.provider, spec.model_id)
        assert_no_vertex_gemini(spec.fallback_provider, spec.fallback_model_id)


def test_catalog_contains_14_official_sources_and_60_valid_indicators() -> None:
    assert len(OFFICIAL_SOURCES) == 14
    homepages = {s.homepage_url for s in OFFICIAL_SOURCES}
    assert "https://www.bvg-mali.org/" in homepages
    assert "https://sgg-mali.ml/fr/accueil.html" in homepages

    assert len(MSGDI_60_CATALOG) == 60
    codes = [sp.code for sp in MSGDI_60_CATALOG]
    assert len(set(codes)) == 60
    for sp in MSGDI_60_CATALOG:
        assert sp.pillar_id in MACRO_PILLARS
        assert sp.subdomain_id in SUBDOMAINS
        assert sp.polarity in (-1, 1)
        assert sp.lower_goalpost < sp.upper_goalpost
        norm = normalize_goalpost(sp.baseline_2025, sp)
        assert 0.02 <= norm <= 1.0


def test_cartwright_field_bounds_and_bod_dea_scale_invariance() -> None:
    scores = [0.22, 0.71, 0.58, 0.84]
    weights = [0.25, 0.25, 0.25, 0.25]
    cf = cartwright_field_bottleneck_bounds(scores, weights)
    assert cf["geometric"] < cf["linear"]
    assert cf["cf_lower_bound"] - 1e-9 <= cf["bottleneck_penalty"] <= cf["cf_upper_bound"] + 1e-9

    with pytest.raises(NumericalDomainError):
        aggregate_geometric([0.0, 0.5], [0.5, 0.5])
    with pytest.raises(NumericalDomainError):
        aggregate_linear([0.4, 0.6], [-0.2, 0.5])
    with pytest.raises(NumericalDomainError):
        aggregate_linear([0.4, 0.6], [0.5])

    mat = np.array(
        [
            [0.45, 0.52, 0.48, 0.60],
            [0.50, 0.61, 0.55, 0.66],
            [0.38, 0.70, 0.44, 0.59],
            [0.54, 0.65, 0.62, 0.72],
        ],
        dtype=np.float64,
    )
    w_ent = compute_shannon_entropy_weights(mat)
    assert w_ent.shape == (4,)
    assert abs(float(w_ent.sum()) - 1.0) < 1e-9

    bod_orig = solve_benefit_of_doubt_scores(mat)
    scaled_mat = mat * np.array([[2.5, 0.4, 7.0, 1.3]])
    bod_scaled = solve_benefit_of_doubt_scores(scaled_mat)
    assert np.allclose(bod_orig, bod_scaled, atol=1e-5)
    assert np.all((bod_orig > 0.0) & (bod_orig <= 1.0 + 1e-7))


def test_debt_clock_dual_labor_and_five_econometric_models() -> None:
    years, panel = _synthetic_raw_panel()
    latest = panel[2025]

    dc = compute_debt_clock_parameters(latest, anchor_year=2025)
    assert dc.total_debt_fcfa_bn > 5000
    assert dc.accrual_fcfa_per_second > 0
    assert 0.0 < dc.debt_to_gdp_pct < dc.uemoa_ceiling_pct

    dl = compute_dual_labor_diagnostics(latest)
    assert dl["youth_neet_pct"] > 25.0
    assert dl["headline_unemployment_pct"] < 5.0
    assert dl["quality_adjusted_employment_index"] < dl["headline_employment_rate"]
    assert dl["informality_illusion_gap"] > 0.25

    msgdi = evaluate_msgdi_panel(years, panel, monte_carlo_draws=200)
    assert len(msgdi["annual_series"]) == len(years)

    models = fit_all_five_models(years, panel)
    expected_keys = {
        "model_a_state_space",
        "model_b_hartwick_mining",
        "model_c_bvg_deterrence",
        "model_d_dea_labor",
        "model_e_bohn_debt",
    }
    assert set(models.keys()) == expected_keys
    for m_out in models.values():
        assert float(m_out["backcast_mae"]) >= 0.0
        forecasts = m_out["pathway_2030_index_forecast"]
        assert set(forecasts.keys()) == {pw.pathway_id for pw in CANDIDATE_PATHWAYS}


def test_delphi_cooke_degroot_contraction_logop_commutativity_and_kemeny() -> None:
    weights = compute_cooke_performance_weights([0.08, 0.14, 0.09, 0.11, 0.12], [0.20, 0.24, 0.19, 0.21, 0.22])
    assert len(weights) == 5
    assert abs(sum(weights) - 1.0) < 1e-4

    r1 = np.array(
        [
            [0.74, 0.45, 0.41, 0.66],
            [0.68, 0.54, 0.39, 0.63],
            [0.79, 0.40, 0.44, 0.69],
            [0.71, 0.48, 0.46, 0.65],
            [0.73, 0.43, 0.42, 0.68],
        ],
        dtype=np.float64,
    )
    r2 = degroot_delphi_round_step(r1, weights, [0.35, 0.35, 0.35, 0.35, 0.35])
    assert float(np.max(np.ptp(r2, axis=0))) < float(np.max(np.ptp(r1, axis=0)))

    # LogOP external Bayesianity / commutativity with geometric index
    pillar_weights = np.array([0.25, 0.25, 0.25, 0.25])
    pooled_pillars = pool_logarithmic(r1, weights)
    geo_of_pooled = float(np.exp(np.dot(pillar_weights, np.log(pooled_pillars))))
    analyst_geos = np.exp(np.log(r1) @ pillar_weights)
    pooled_of_geos = float(np.exp(np.dot(np.asarray(weights) / sum(weights), np.log(analyst_geos))))
    assert abs(geo_of_pooled - pooled_of_geos) < 1e-9

    rankings = [
        ["P1", "P4", "P2", "P3"],
        ["P1", "P4", "P2", "P3"],
        ["P1", "P4", "P3", "P2"],
        ["P1", "P4", "P3", "P2"],
        ["P1", "P4", "P2", "P3"],
    ]
    ky = solve_kemeny_young_ranking(["P1", "P2", "P3", "P4"], rankings, weights)
    assert ky["selected_winner"] == "P1"
    assert ky["is_strict_condorcet_winner"] is True
    assert compute_kendalls_w(np.array([[1, 3, 4, 2], [1, 3, 4, 2], [1, 4, 3, 2]])) > 0.8


def test_in_memory_zero_disk_parsers_and_mocked_llm_gateway() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "ITIE_Revenues"
    ws.append(["Mine", "Gold_kg", "State_FCFA_bn"])
    ws.append(["Loulo-Gounkoto", 19800, 214.5])
    buf = io.BytesIO()
    wb.save(buf)
    xlsx_meta = parse_xlsx_summary_in_memory(buf.getvalue())
    assert xlsx_meta["sheet_names"] == ["ITIE_Revenues"]
    assert any("Loulo-Gounkoto" in row for row in xlsx_meta["preview_rows"])

    assert parse_pdf_excerpt_in_memory(b"not-a-pdf")["page_count"] == 0
    assert len(encode_jsonl_bytes([{"a": 1}, {"b": 2}]).splitlines()) == 2
    card = build_hf_dataset_card_markdown({"indicators_count": 60, "sources_count": 14})
    assert b'"indicators_count": 60' in card and b"DBnomics" in card

    assert strip_reasoning_tags("<think>hidden chain</think>{\"ok\": 1}") == '{"ok": 1}'
    assert parse_json_object("<think>draft</think>\n```json\n{\"winner\": \"P1\"}\n```") == {"winner": "P1"}

    async def _exercise_async_adapters() -> None:
        def stream_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, content=b"A" * 2048)

        async with httpx.AsyncClient(transport=httpx.MockTransport(stream_handler)) as client:
            payload, sha, status = await stream_bytes_bounded(client, "https://www.bvg-mali.org/test.pdf", max_bytes=512)
            assert status == 200
            assert len(payload) == 512
            assert len(sha) == 64

        def llm_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": '<think>model check</think>{"diagnosis": "verified", "pathway_adjustments": {"P1_AUDIT_FIRST_SOVEREIGN_FUND": 0.02}}'
                            }
                        }
                    ]
                },
            )

        gw = AnalystLlmGateway(
            adaption_key="test-key",
            nvidia_key="test-key",
            adaption_pace_seconds=0.0,
            transport=httpx.MockTransport(llm_handler),
        )
        obj, meta = await gw.invoke_analyst_json(ANALYST_ROSTER[0], "sys", "usr")
        assert meta["live_api"] is True
        assert obj is not None and obj["diagnosis"] == "verified"

    asyncio.run(_exercise_async_adapters())


def test_lean_4_36_proofs_compile_with_zero_sorry_and_zero_axioms() -> None:
    assert "sorry" not in strip_lean_comments("-- sorry in comment\n/- sorry in block -/\ntheorem ok : True := trivial")
    verifier = LeanProofVerifier(ROOT / "proofs" / "mali_gov_proofs")
    res = verifier.verify_package()
    assert res["compiled"] is True, f"Lean build failed: {res}"
    assert res["return_code"] == 0
    assert res["zero_sorry"] is True
    assert res["zero_custom_axioms"] is True
    assert res["theorem_count"] == 8


def test_published_vol2_ed3_static_bundle_and_pages() -> None:
    bundle_path = ROOT / "site" / "data" / "vol2_ed3.json"
    assert bundle_path.is_file()
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))

    assert bundle["edition_id"] == "vol-02-no-03"
    assert bundle["companion_id"] == "vol2-ed3-observatory"
    assert bundle["zero_local_disk_crawl"] is True
    assert len(bundle["sources_catalog"]) == 14
    assert len(bundle["source_receipts"]) == 14
    assert len(bundle["indicator_ledger_60"]) == 60
    assert bundle["lean_verification"]["compiled"] is True
    assert bundle["lean_verification"]["theorem_count"] == 8
    assert bundle["delphi"]["kemeny_young_condorcet"]["selected_winner"] in {
        pw.pathway_id for pw in CANDIDATE_PATHWAYS
    }

    ed_html = (ROOT / "site" / "editions" / "vol-02-no-03" / "index.html").read_text(encoding="utf-8")
    obs_html = (ROOT / "site" / "editions" / "vol-02-no-03" / "observatory.html").read_text(encoding="utf-8")
    css_txt = (ROOT / "site" / "assets" / "vol2_ed3.css").read_text(encoding="utf-8")
    js_txt = (ROOT / "site" / "assets" / "vol2_ed3.js").read_text(encoding="utf-8")

    assert 'data-theme="newsprint"' in ed_html
    assert 'data-page-id="vol-02-no-03"' in ed_html
    assert 'data-theme="newsprint"' in obs_html
    assert 'data-page-id="vol2-ed3-observatory"' in obs_html
    assert 'data-fullscreen="1"' in obs_html

    # Gemini Frontend Design contract checks
    for html_doc in (ed_html, obs_html):
        assert 'class="kicker"' not in html_doc
        assert 'class="section-kicker"' not in html_doc
        assert 'class="nav-badge"' not in html_doc
        assert "&mdash;" not in html_doc
        assert "—" not in html_doc

    assert "tabular-nums" in css_txt
    assert "JetBrains Mono" not in css_txt
    assert "transition: all" not in css_txt
    assert "prefers-reduced-motion: reduce" in css_txt
    assert 'font-size="10"' not in js_txt
    assert "&mdash;" not in js_txt
