"""Tests for Vol. II · Edition No. 2 (Mali AI Social Impact Village) Python CLI, schema, policy guards & site wiring."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from conflict_lab.ed2_village import (
    EPISODES_10,
    HF_REPO_ID,
    IMPACT_DIMENSIONS,
    ORCHESTRATOR_MODEL,
    VILLAGE10_CAST,
    VILLAGE_ZONES,
    assert_no_vertex_gemini,
    build_static_bundle,
    create_initial_village_state,
    main as ed2_main,
)

ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT / "site"


def test_village10_roster_and_zones() -> None:
    assert HF_REPO_ID == "s7d11/chronicles-vol2-ed2"
    assert ORCHESTRATOR_MODEL == "Gemini 4 Hydrogen (High)"
    assert len(VILLAGE_ZONES) == 7
    assert len(IMPACT_DIMENSIONS) == 5
    assert {d["id"] for d in IMPACT_DIMENSIONS} == {
        "linguistic_equity",
        "offline_accessibility",
        "economic_agency",
        "data_sovereignty",
        "information_safety",
    }

    assert len(VILLAGE10_CAST) == 10
    short_ids = [a["short_id"] for a in VILLAGE10_CAST]
    assert short_ids == [f"v{i}" for i in range(10)]
    providers = {a["provider"] for a in VILLAGE10_CAST}
    assert providers == {"nvidia", "adaption", "openrouter_free"}

    for agent in VILLAGE10_CAST:
        assert agent["home_hub"] in VILLAGE_ZONES
        assert assert_no_vertex_gemini(agent["provider"], agent["model_id"]) is True

    gemma_linguist = next(a for a in VILLAGE10_CAST if a["id"] == "v2-linguist-access")
    assert gemma_linguist["provider"] == "adaption"
    assert gemma_linguist["model_id"] == "gemma-4-31b-it"


def test_episodes_10_curriculum() -> None:
    assert len(EPISODES_10) == 10
    assert [ep["episode"] for ep in EPISODES_10] == list(range(1, 11))
    agent_ids = {a["id"] for a in VILLAGE10_CAST}
    dim_ids = {d["id"] for d in IMPACT_DIMENSIONS}

    for ep in EPISODES_10:
        assert ep["hub_id"] in VILLAGE_ZONES
        assert len(ep["peer_agents"]) == 2
        for pid in ep["peer_agents"]:
            assert pid in agent_ids
        assert ep["chair_agent"] in agent_ids
        assert ep["chair_agent"] not in ep["peer_agents"]
        assert set(ep["focus_dimensions"]).issubset(dim_ids)
        assert set(ep["impact_deltas"].keys()) == dim_ids
        assert ep["verdict"]
        assert len(ep["recommendations"]) >= 1


def test_assert_no_vertex_gemini_guard() -> None:
    assert assert_no_vertex_gemini("adaption", "gemma-4-31b-it") is True
    assert assert_no_vertex_gemini("adaption", "gemma-4-26b-a4b-it") is True
    assert assert_no_vertex_gemini("openrouter_free", "google/gemma-4-31b-it:free") is True
    assert assert_no_vertex_gemini("nvidia", "mistralai/mistral-large-4-1t-a52b") is True

    for bad_provider, bad_model in (
        ("vertex", "gemma-4-31b-it"),
        ("vertex_ai", "mistralai/mistral-large"),
        ("adaption", "gemini-2.5-flash"),
        ("nvidia", "google/gemini-3.5-pro"),
        ("openrouter_free", "google/gemini-2.0-flash-exp:free"),
        ("openrouter_free", "openrouter/free"),
        ("openrouter_free", "baidu/ernie-5.5-flash-preview"),
    ):
        with pytest.raises(ValueError):
            assert_no_vertex_gemini(bad_provider, bad_model)


def test_initial_state_and_build_static_cli(tmp_path: Path) -> None:
    init_state = create_initial_village_state()
    assert init_state["edition_id"] == "vol-02-no-02"
    assert init_state["episode"] == 0
    assert init_state["total_episodes"] == 10
    assert init_state["completed"] is False
    assert init_state["comprehensive_report"] is None
    assert len(init_state["hubs"]) == 7
    assert len(init_state["agents"]) == 10
    assert len(init_state["episodes_catalog"]) == 10

    out_json = tmp_path / "vol2_ed2.json"
    out_report = tmp_path / "vol2_ed2_report.md"
    rc = ed2_main(["build-static", "--out-json", str(out_json), "--out-report", str(out_report)])
    assert rc == 0
    assert out_json.is_file()
    assert out_report.is_file()

    state = json.loads(out_json.read_text(encoding="utf-8"))
    assert state["edition_id"] == "vol-02-no-02"
    assert state["vol_issue"] == "VOL. II · NO. 2"
    assert state["orchestrator_model"] == "Gemini 4 Hydrogen (High)"
    assert state["state_repo"] == "s7d11/chronicles-vol2-ed2"
    assert state["status"] == "completed"
    assert state["episode"] == 10
    assert state["total_episodes"] == 10
    assert state["completed"] is True
    assert len(state["hubs"]) == 7
    assert len(state["agents"]) == 10
    assert len(state["episodes_catalog"]) == 10
    assert len(state["episode_summaries"]) == 10
    assert len(state["recent_exchanges"]) == 30
    assert len(state["impact_dimensions"]) == 5

    report = state["comprehensive_report"]
    assert isinstance(report, dict)
    assert report["edition_id"] == "vol-02-no-02"
    assert report["episodes_completed"] == 10
    assert report["total_episodes"] == 10
    assert report["total_exchanges"] == 30
    assert report["overall_index"] > 65
    assert report["overall_verdict"] == "CONDITIONAL_SOVEREIGN_ADOPTION"
    assert report["provider_audit"]["vertex_allowed"] is False
    assert report["provider_audit"]["gemini_allowed"] is False
    assert report["provider_audit"]["gemma_open_weights_allowed"] is True
    assert len(report["dimension_findings"]) == 5
    assert len(report["policy_recommendations"]) == 5
    assert len(report["risk_register"]) == 3
    assert len(report["episode_verdicts"]) == 10

    md_text = out_report.read_text(encoding="utf-8")
    assert "# Comprehensive Post-Run Report: Social Impact of AI in Societies Like Mali" in md_text
    assert "Gemini 4 Hydrogen (High)" in md_text
    assert "Five-Axis Social Impact Scorecard" in md_text

    # Calling build_static_bundle directly produces identical deterministic output
    out_json2 = tmp_path / "vol2_ed2_2.json"
    out_report2 = tmp_path / "vol2_ed2_report_2.md"
    build_static_bundle(out_json=out_json2, out_report=out_report2)
    assert out_json2.read_text(encoding="utf-8") == out_json.read_text(encoding="utf-8")
    assert out_report2.read_text(encoding="utf-8") == md_text


def test_site_vol2_ed2_json_cleanliness() -> None:
    json_path = SITE_DIR / "data" / "vol2_ed2.json"
    report_path = ROOT / "reports" / "vol2_ed2_mali_ai_impact_report.md"
    assert json_path.is_file(), f"Missing static bundle: {json_path}"
    assert report_path.is_file(), f"Missing markdown report: {report_path}"

    raw = json_path.read_text(encoding="utf-8")
    for secret_prefix in ("AIzaSy", "nvapi-", "hf_", "sk-or-v1-"):
        assert secret_prefix not in raw, f"Unexpected secret prefix '{secret_prefix}' in {json_path}"

    data = json.loads(raw)
    assert data["edition_id"] == "vol-02-no-02"
    assert data["episode"] == 10
    assert data["completed"] is True
    assert data["orchestrator_model"] == "Gemini 4 Hydrogen (High)"
    assert len(data["agents"]) == 10
    assert len(data["hubs"]) == 7
    assert len(data["episode_summaries"]) == 10
    assert data["comprehensive_report"] is not None

    for agent in data["agents"]:
        assert assert_no_vertex_gemini(agent["provider"], agent["model_id"]) is True
    for turn in data["recent_exchanges"]:
        base_model = str(turn["model_id"]).split("#", 1)[0]
        assert assert_no_vertex_gemini(turn["provider"], base_model) is True


def test_model_attribution_and_static_first_js() -> None:
    ed2_index = SITE_DIR / "editions" / "vol-02-no-02" / "index.html"
    ed2_village = SITE_DIR / "editions" / "vol-02-no-02" / "village.html"
    ed5_index = SITE_DIR / "editions" / "vol-01-no-05" / "index.html"
    ed5_obs = SITE_DIR / "editions" / "vol-01-no-05" / "observatory.html"
    ed1_vol2 = SITE_DIR / "editions" / "vol-02-no-01" / "index.html"
    village_js = SITE_DIR / "assets" / "vol2_village.js"

    for path in (ed2_index, ed2_village, ed5_index, ed5_obs, ed1_vol2, village_js):
        assert path.is_file(), f"Expected site file missing: {path}"

    for hydrogen_page in (ed2_index, ed2_village, ed5_index, ed5_obs):
        txt = hydrogen_page.read_text(encoding="utf-8")
        assert re.search(r"gemini 4 hydrogen \(high\)", txt, re.IGNORECASE), (
            f"Missing 'Gemini 4 Hydrogen (High)' attribution in {hydrogen_page}"
        )
        assert "neon-high-orchestrator" not in txt.lower(), (
            f"Legacy Neon-High-Orchestrator attribution must not appear on {hydrogen_page}"
        )

    vol2_ed1_txt = ed1_vol2.read_text(encoding="utf-8")
    assert "gemini 4 neon-high-orchestrator" in vol2_ed1_txt.lower()

    js_txt = village_js.read_text(encoding="utf-8")
    assert "vol2_ed2.json" in js_txt
    assert "_loadStaticReplay" in js_txt
    assert "Connect Vercel Live" in js_txt
    assert "Run Next Episode (Vercel)" in js_txt
    assert "Run 10 Episodes Live (Vercel)" in js_txt
    assert "/api/vol2-ed2/tick" in js_txt
    # Static-first guard: initial load calls _loadStaticReplay and gates live connect on ?live=1
    assert 'get("live") === "1"' in js_txt or "live=1" in js_txt
    # Website report must render formatted HTML tables/cards, never raw markdown <pre>
    assert "v2v-report-md" not in js_txt
    assert "<pre" not in js_txt.lower()
    assert "Five-Axis Social Impact Scorecard" in js_txt
    assert "10-Episode Synthesis Ledger" in js_txt
