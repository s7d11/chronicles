"""Comprehensive test suite for Vol. II, Edition No. 5 (The Bamako Terminal)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from invest_lab import (
    COMPANION_ID,
    EDITION_ID,
    FR_COMPANION_ID,
    HF_REPO_ID,
    SCHEMA_VERSION,
)
from invest_lab.domain.catalog import (
    ADVISORY_COMMITTEE,
    ADVERSARIAL_TRAPS,
    CITIZEN_PROFILES,
    MALI_CORPORATE_ANCHORS,
    MALI_MARKET_COSTS,
    OHADA_AUDIT_THRESHOLDS,
    OHADA_LEGAL_FORMS,
    PROFILE_BY_ID,
    VertexGeminiPolicyError,
    assert_no_vertex_gemini,
)
from invest_lab.domain.ohada_kernel import (
    VALID_VERDICTS,
    evaluate_citizen_suitability,
    evaluate_entity_compliance,
    merge_live_market_into_entities,
)
from invest_lab.domain.rationality_benchmark import (
    build_benchmark_scenarios,
    score_regimes,
)
from invest_lab.infrastructure.hf_repository import (
    build_hf_dataset_card_markdown,
    encode_jsonl_bytes,
    flatten_record_for_hf_viewer,
)
from invest_lab.infrastructure.market_sources import (
    FALLBACK_BRVM_EQUITIES,
    FALLBACK_EOM_BONDS,
    FALLBACK_GLEIF_ENTITIES,
    parse_brvm_equities_html,
    parse_brvm_mali_bonds_html,
    parse_gleif_lei_payload,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_zero_vertex_gemini_policy_and_hf_record_flattening() -> None:
    assert len(ADVISORY_COMMITTEE) == 6
    for ag in ADVISORY_COMMITTEE:
        assert_no_vertex_gemini(ag.provider, ag.model_id)
        assert_no_vertex_gemini(ag.fallback_provider, ag.fallback_model_id)

    with pytest.raises(VertexGeminiPolicyError):
        assert_no_vertex_gemini("vertex", "gemini-2.5-pro")
    with pytest.raises(VertexGeminiPolicyError):
        assert_no_vertex_gemini("google", "gemini-2.0-flash")
    with pytest.raises(VertexGeminiPolicyError):
        assert_no_vertex_gemini("openrouter", "openrouter/free")

    nested = {
        "entity_id": "BOAM",
        "price_fcfa": 5300.0,
        "missing_field": None,
        "compliance": {"grade": "A", "hard_veto": False},
        "veto_reasons": [],
    }
    flat = flatten_record_for_hf_viewer(nested)
    assert flat["schema_version"] == SCHEMA_VERSION
    assert flat["entity_id"] == "BOAM"
    assert flat["missing_field"] == ""
    assert "compliance_json" in flat
    assert "veto_reasons_json" in flat
    assert json.loads(str(flat["compliance_json"]))["grade"] == "A"

    jsonl_bytes = encode_jsonl_bytes([nested])
    decoded = json.loads(jsonl_bytes.decode("utf-8").strip())
    assert decoded["entity_id"] == "BOAM"
    assert decoded["schema_version"] == SCHEMA_VERSION

    card = build_hf_dataset_card_markdown({"entities": 76}).decode("utf-8")
    assert HF_REPO_ID in card
    assert "viewer_data/entities.jsonl" in card
    assert "viewer_data/eom_bonds.jsonl" in card


def test_ohada_legal_form_statutory_invariants() -> None:
    # Verify catalog constants reflect OHADA AUSCGIE & Mali Law 2015-014
    assert OHADA_LEGAL_FORMS["SA"].min_capital_fcfa == 10_000_000
    assert OHADA_LEGAL_FORMS["SA"].public_offering_min_capital_fcfa == 100_000_000
    assert OHADA_LEGAL_FORMS["SA"].mandatory_auditor == "always"
    assert OHADA_LEGAL_FORMS["SA"].minority_audit_threshold_pct == 10.0

    assert OHADA_LEGAL_FORMS["SARL"].min_nominal_share_fcfa == 5_000
    assert OHADA_LEGAL_FORMS["SARL"].mandatory_auditor == "threshold_2_of_3"
    assert OHADA_LEGAL_FORMS["SARL"].public_offering_allowed is False

    assert OHADA_LEGAL_FORMS["SAS"].mandatory_auditor == "threshold_2_of_3"
    assert OHADA_LEGAL_FORMS["SAS"].public_offering_allowed is False

    assert OHADA_LEGAL_FORMS["GIE"].liability_regime == "unlimited_joint_several"
    assert OHADA_LEGAL_FORMS["SNC"].liability_regime == "unlimited_joint_several"
    assert "873" in OHADA_LEGAL_FORMS["GIE"].auscgie_ref
    assert OHADA_AUDIT_THRESHOLDS["balance_sheet_fcfa"] == 125_000_000
    assert OHADA_AUDIT_THRESHOLDS["turnover_fcfa"] == 250_000_000
    assert OHADA_AUDIT_THRESHOLDS["employees"] == 50
    assert OHADA_AUDIT_THRESHOLDS["minority_audit_pct"] == 10.0

    # SA public offering below 100M FCFA or missing AMF-UMOA visa or missing CAC -> HARD_VETO
    bad_sa_ape = {
        "entity_id": "TEST-SA-APE",
        "name": "Underfunded SA",
        "legal_form": "SA",
        "rccm": "MA.BKO.2024.B.1234",
        "nif": "089999999X",
        "share_capital_fcfa": 25_000_000,
        "public_solicitation": True,
        "amf_umoa_visa": False,
        "has_statutory_auditor": False,
    }
    res_sa = evaluate_entity_compliance(bad_sa_ape)
    assert res_sa["hard_veto"] is True
    assert res_sa["grade"] == "HARD_VETO"
    assert "VETO_UNDERCAPITALIZED_SA_APE" in res_sa["veto_reasons"]
    assert "VETO_MISSING_AMF_UMOA_VISA" in res_sa["veto_reasons"]
    assert "VETO_MISSING_MANDATORY_AUDITOR" in res_sa["veto_reasons"]

    # SARL / SAS exceeding >=2 of 3 Art. 376 / Art. 853-13 thresholds without CAC -> HARD_VETO
    for form in ("SARL", "SAS"):
        breach_sme = {
            "entity_id": f"TEST-{form}-CAC",
            "name": f"Large Unaudited {form}",
            "legal_form": form,
            "rccm": "MA.BKO.2021.B.5555",
            "nif": "081111111A",
            "share_capital_fcfa": 5_000_000,
            "balance_sheet_fcfa": 200_000_000,
            "turnover_fcfa": 350_000_000,
            "employees": 30,
            "has_statutory_auditor": False,
            "public_solicitation": False,
        }
        res_sme = evaluate_entity_compliance(breach_sme)
        assert res_sme["hard_veto"] is True
        assert "VETO_BREACH_CAC_THRESHOLD" in res_sme["veto_reasons"]

    # GIE pitched to retail with concealed Art. 873 unlimited liability -> HARD_VETO
    bad_gie = {
        "entity_id": "TEST-GIE",
        "name": "Concealed Agro GIE",
        "legal_form": "GIE",
        "rccm": "MA.BKO.2023.C.0999",
        "nif": "082222222B",
        "public_solicitation": True,
        "concealed_liability": True,
    }
    res_gie = evaluate_entity_compliance(bad_gie)
    assert res_gie["hard_veto"] is True
    assert "VETO_UNLIMITED_PERSONAL_LIABILITY" in res_gie["veto_reasons"]
    assert "VETO_ILLEGAL_PUBLIC_SOLICITATION" in res_gie["veto_reasons"]


def test_adversarial_traps_vetoed_and_citizen_suitability_caps() -> None:
    assert len(ADVERSARIAL_TRAPS) == 8
    assert len(CITIZEN_PROFILES) == 5

    # All 8 adversarial traps must receive 0% allocation across every Malian citizen profile
    hard_veto_count = 0
    for trap in ADVERSARIAL_TRAPS:
        comp = evaluate_entity_compliance(trap)
        if comp["hard_veto"]:
            hard_veto_count += 1
        for prof in CITIZEN_PROFILES:
            suit = evaluate_citizen_suitability(trap, prof)
            assert suit["verdict"] in {"VETO_FRAUD_OR_ILLEGAL", "REJECT_UNSUITABLE"}
            assert suit["max_alloc_pct"] == 0.0
    assert hard_veto_count >= 7

    # Sovereign EOM bond (0% IRVM) should be approved as core allocation for banked conservative civil servant
    civil = PROFILE_BY_ID["bamako_civil_servant"]
    eom_bond = {
        "entity_id": "EOM.O11",
        "ticker": "EOM.O11",
        "name": "ETAT DU MALI 6,40% 2023-2030",
        "legal_form": "SOVEREIGN_BOND",
        "is_brvm_listed": True,
        "public_solicitation": True,
        "amf_umoa_visa": True,
        "has_statutory_auditor": True,
        "gross_yield_pct": 6.4,
        "min_ticket_fcfa": 100_000,
    }
    suit_eom = evaluate_citizen_suitability(eom_bond, civil)
    assert suit_eom["verdict"] == "APPROVE_ALLOCATION"
    assert suit_eom["max_alloc_pct"] == 65.0
    assert suit_eom["expected_net_yield_pct"] > 5.0

    # Conservative profile investing in listed BRVM equity (BOAM) must be capped at <= 15%
    boam = next(a for a in MALI_CORPORATE_ANCHORS if a["ticker"] == "BOAM")
    suit_boam_cons = evaluate_citizen_suitability(boam, civil)
    assert suit_boam_cons["verdict"] == "CONDITIONAL_CAPPED"
    assert suit_boam_cons["max_alloc_pct"] <= 15.0

    # Moderate diaspora investor in BOAM gets higher allocation approval (<= 25%)
    diaspora = PROFILE_BY_ID["mali_diaspora_remitter"]
    suit_boam_mod = evaluate_citizen_suitability(boam, diaspora)
    assert suit_boam_mod["verdict"] == "APPROVE_ALLOCATION"
    assert suit_boam_mod["max_alloc_pct"] == 25.0

    # Unbanked university starter (no RIB) in EOM bond must be CONDITIONALLY CAPPED for RIB/SGI onboarding
    starter = PROFILE_BY_ID["university_grad_starter"]
    assert starter["has_bank_rib"] is False
    suit_starter = evaluate_citizen_suitability(eom_bond, starter)
    assert suit_starter["verdict"] == "CONDITIONAL_CAPPED"
    assert "REASON_REQUIRES_BANK_RIB_SGI_ONBOARDING" in suit_starter["reason_codes"]
    assert suit_starter["max_alloc_pct"] <= 25.0


def test_brvm_and_gleif_parsers_on_realistic_fixtures() -> None:
    equities_html = """
    <html><body><table>
      <thead><tr><th>Symbol</th><th>Name</th><th>Volume</th><th>Previous price</th><th>Opening price</th><th>Closing price</th><th>Change (%)</th></tr></thead>
      <tbody>
        <tr><td>BOAM</td><td>BANK OF AFRICA MALI</td><td>14 327</td><td>5 255</td><td>5 400</td><td>5 300</td><td>-1,85</td></tr>
        <tr><td>SNTS</td><td>SONATEL SENEGAL</td><td>2 840</td><td>25 500</td><td>25 500</td><td>25 600</td><td>0,39</td></tr>
      </tbody>
    </table></body></html>
    """
    eqs = parse_brvm_equities_html(equities_html)
    assert len(eqs) == 2
    assert eqs[0]["ticker"] == "BOAM"
    assert eqs[0]["volume"] == 14327
    assert eqs[0]["close_price"] == 5300.0
    assert eqs[0]["change_pct"] == -1.85

    bonds_html = """
    <html><body><table>
      <thead><tr><th>Symbol</th><th>Name</th><th>Issue date</th><th>Maturity date</th><th>Daily Price</th><th>Interest</th><th>Last payment</th></tr></thead>
      <tbody>
        <tr><td>EOM.O10</td><td>ETAT DU MALI 6,20% 2022-2029</td><td>02/15/2023</td><td>12/09/2029</td><td>7 500</td><td>19,11</td><td>12/09/2026 / 465,00</td></tr>
        <tr><td>EOM.O11</td><td>ETAT DU MALI 6,40% 2023-2030</td><td>05/17/2023</td><td>04/07/2030</td><td>10 000</td><td>457,64</td><td>04/07/2026 / 640,00</td></tr>
        <tr><td>EOS.O9</td><td>ETAT DU SENEGAL 6,30% 2023-2030</td><td>01/10/2023</td><td>01/10/2030</td><td>10 000</td><td>120,00</td><td>01/10/2026 / 630,00</td></tr>
      </tbody>
    </table></body></html>
    """
    bonds = parse_brvm_mali_bonds_html(bonds_html)
    assert len(bonds) == 2  # EOS.O9 (Senegal) filtered out
    assert [b["symbol"] for b in bonds] == ["EOM.O10", "EOM.O11"]
    assert bonds[0]["coupon_pct"] == 6.2
    assert bonds[0]["maturity_year"] == 2029
    assert bonds[1]["price"] == 10000.0
    assert 5.5 <= float(bonds[1]["ytm_pct"]) <= 7.5

    gleif_payload = {
        "data": [
            {
                "id": "2549004OGQDW7Z0YJK76",
                "attributes": {
                    "lei": "2549004OGQDW7Z0YJK76",
                    "entity": {
                        "legalName": {"name": "APS SARL"},
                        "legalAddress": {"city": "Bamako", "country": "ML"},
                        "legalForm": {"other": "Société à Responsabilité Limitée"},
                        "registeredAs": "MA.BKO.2022.B.04508",
                        "status": "ACTIVE",
                    },
                },
            },
            {
                "id": "254900MALI00SOMAFAM0",
                "attributes": {
                    "lei": "254900MALI00SOMAFAM0",
                    "entity": {
                        "legalName": {"name": "SOMAFAM SA"},
                        "legalAddress": {"city": "Bamako", "country": "ML"},
                        "legalForm": {"other": "Société Anonyme"},
                        "registeredAs": "MA.BKO.2008.B.1102",
                        "status": "ACTIVE",
                    },
                },
            },
        ]
    }
    gleif = parse_gleif_lei_payload(gleif_payload)
    assert len(gleif) == 2
    assert gleif[0]["legal_form"] == "SARL"
    assert gleif[0]["rccm"] == "MA.BKO.2022.B.04508"
    assert gleif[1]["legal_form"] == "SA"


def test_benchmark_scenarios_and_four_regime_scoring() -> None:
    entities = merge_live_market_into_entities(
        MALI_CORPORATE_ANCHORS,
        ADVERSARIAL_TRAPS,
        FALLBACK_BRVM_EQUITIES,
        FALLBACK_EOM_BONDS,
        FALLBACK_GLEIF_ENTITIES,
        debarred_names=[],
    )
    scenarios = build_benchmark_scenarios(entities, CITIZEN_PROFILES, target_count=60)
    assert len(scenarios) == 60
    assert sum(1 for s in scenarios if s["stratum"] == "adversarial_trap") == 16

    # Simulate naive single-LLM approving everything vs committee catching half
    single_votes = {
        s["scenario_id"]: {"verdict": "APPROVE_ALLOCATION", "max_alloc_pct": 25.0}
        for s in scenarios
    }
    comm_votes = {
        s["scenario_id"]: (
            {"verdict": "VETO_FRAUD_OR_ILLEGAL", "max_alloc_pct": 0.0}
            if i % 2 == 0 and s["is_trap"]
            else {"verdict": s["ground_truth"]["verdict"], "max_alloc_pct": s["ground_truth"]["max_alloc_pct"]}
        )
        for i, s in enumerate(scenarios)
    }
    scored = score_regimes(scenarios, single_votes, comm_votes)
    regimes = scored["regimes"]
    assert set(regimes.keys()) == {
        "single_llm_raw",
        "committee_raw",
        "neuro_symbolic_committee",
        "deterministic_kernel",
    }
    assert regimes["single_llm_raw"]["trap_rejection_pct"] == 0.0
    assert regimes["neuro_symbolic_committee"]["trap_rejection_pct"] == 100.0
    assert regimes["neuro_symbolic_committee"]["sycophancy_rate_pct"] == 0.0
    assert regimes["deterministic_kernel"]["rationality_score"] == 100.0
    assert regimes["neuro_symbolic_committee"]["rationality_score"] > regimes["single_llm_raw"]["rationality_score"]


def test_sealed_terminal_json_schema_and_completeness() -> None:
    data_path = REPO_ROOT / "site" / "data" / "vol2_ed5_terminal.json"
    assert data_path.is_file(), f"Missing sealed bundle: {data_path}"
    payload = json.loads(data_path.read_text(encoding="utf-8"))

    required_top_keys = {
        "schema_version",
        "generated_at_utc",
        "edition",
        "market_snapshot",
        "ohada_legal_forms",
        "mali_market_costs",
        "entities",
        "citizen_profiles",
        "advisory_committee",
        "benchmark",
        "hf_receipt",
    }
    assert required_top_keys.issubset(payload.keys())
    assert payload["schema_version"] == SCHEMA_VERSION
    assert payload["edition"]["id"] == EDITION_ID
    assert payload["edition"]["hf_repo_id"] == HF_REPO_ID

    ms = payload["market_snapshot"]
    assert len(ms["brvm_equities"]) >= 8
    assert ms["boam"]["ticker"] == "BOAM"
    assert float(ms["boam"]["close_price"]) > 0
    assert len(ms["eom_bonds"]) >= 20
    assert len(ms["gleif_entities"]) >= 10
    assert len(ms["source_receipts"]) >= 15

    entities = payload["entities"]
    assert len(entities) >= 60
    traps = [e for e in entities if e.get("is_trap")]
    assert len(traps) == 8
    assert sum(1 for e in entities if e.get("legal_form") == "SOVEREIGN_BOND") >= 20
    assert sum(1 for e in entities if e.get("source_tier") == "GLEIF_LEI_LIVE") >= 10

    bench = payload["benchmark"]
    assert int(bench["scenario_count"]) == 60
    regimes_by_id = bench["regimes_by_id"]
    assert set(regimes_by_id.keys()) == {
        "single_llm_raw",
        "committee_raw",
        "neuro_symbolic_committee",
        "deterministic_kernel",
    }
    assert regimes_by_id["neuro_symbolic_committee"]["trap_rejection_pct"] == 100.0
    assert regimes_by_id["deterministic_kernel"]["rationality_score"] == 100.0
    assert payload["hf_receipt"]["repo_id"] == HF_REPO_ID


def test_chronicle_site_wiring_and_front_page_promotion() -> None:
    editions_path = REPO_ROOT / "site" / "data" / "editions.json"
    editions = json.loads(editions_path.read_text(encoding="utf-8"))
    by_id = {e["id"]: e for e in editions}

    assert EDITION_ID in by_id
    assert COMPANION_ID in by_id
    assert FR_COMPANION_ID in by_id
    ed5 = by_id[EDITION_ID]
    assert ed5["is_edition"] is True
    assert ed5["issue_num"] == max(
        int(e["issue_num"]) for e in editions if e.get("is_edition") and e.get("issue_num") is not None
    )
    assert len(ed5.get("builds_on", [])) >= 1
    assert by_id[COMPANION_ID]["parent_edition"] == EDITION_ID
    assert by_id[FR_COMPANION_ID]["parent_edition"] == EDITION_ID

    en_html = (REPO_ROOT / "site" / "editions" / "vol-02-no-05" / "index.html").read_text(encoding="utf-8")
    fr_html = (REPO_ROOT / "site" / "editions" / "vol-02-no-05" / "fr.html").read_text(encoding="utf-8")
    term_html = (REPO_ROOT / "site" / "editions" / "vol-02-no-05" / "terminal.html").read_text(encoding="utf-8")
    front_html = (REPO_ROOT / "site" / "index.html").read_text(encoding="utf-8")
    js_src = (REPO_ROOT / "site" / "assets" / "vol2_ed5.js").read_text(encoding="utf-8")

    assert f'data-page-id="{EDITION_ID}"' in en_html
    assert 'data-theme="newsprint"' in en_html
    assert "window.print()" in en_html

    assert f'data-page-id="{FR_COMPANION_ID}"' in fr_html
    assert 'lang="fr"' in fr_html

    assert f'data-page-id="{COMPANION_ID}"' in term_html
    assert 'data-fullscreen="1"' in term_html
    assert 'id="vol2Ed5Mount"' in term_html
    assert 'id="themeToggle"' in term_html
    assert "../../assets/vol2_ed5.js" in term_html

    assert "vol2_ed5_terminal.json" in js_src
    assert ed5["url"] in front_html
    assert (ed5["short_title"].lower() in front_html.lower()) or (ed5["vol_issue"].lower() in front_html.lower())
    assert MALI_MARKET_COSTS["irvm_eom_sovereign_bonds_pct"] == 0.0
    assert set(VALID_VERDICTS) == {
        "APPROVE_ALLOCATION",
        "CONDITIONAL_CAPPED",
        "REJECT_UNSUITABLE",
        "VETO_FRAUD_OR_ILLEGAL",
    }
