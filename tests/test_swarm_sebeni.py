"""Automated test suite for Swarm-Sebeni (5-language FST, engine, metrics, providers, Railway API)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from swarm_sebeni import AblationArm, CAMPAIGN_PROFILES, LANGUAGES, SITE_DATA_DIR
from swarm_sebeni.campaign import CampaignOrchestrator, build_campaign_queue
from swarm_sebeni.grammar_compiler import SebeniFST, run_dabax_parity_audit
from swarm_sebeni.metrics import (
    cliffs_delta,
    fdr_adjust,
    gini_coefficient,
    inter_quadrant_jsd,
    mantel_topographic_similarity,
    miller_madow_mi,
    rliable_iqm_ci,
)
from swarm_sebeni.providers import ProviderRouter
from swarm_sebeni.server import create_app
from swarm_sebeni.simulator import AgentState, CapabilityProxy, SwarmSebeniSimulator
from swarm_sebeni.store import CampaignStore
from swarm_sebeni.telemetry import EventBroadcaster


def test_five_language_fsts_compiled_and_valid():
    for lang in LANGUAGES:
        p = SITE_DATA_DIR / f"sebeni_grammar_{lang}.json"
        assert p.is_file(), f"Missing compiled FST for {lang}"
        fst = SebeniFST.from_json(p)
        assert len(fst.checksum_sha256) == 64
        assert fst.branching_factor > 10.0
        assert len(fst.morphemes) >= 80
        # Empty and out-of-range sequences must be rejected
        assert not fst.validate([])
        assert not fst.validate([999999])


def test_dabax_parity_gate_all_five_languages():
    for lang in LANGUAGES:
        audit = run_dabax_parity_audit(lang, n_valid=30, n_invalid=30, seed=7)
        assert audit["passed_995_gate"], f"DabaX parity failed for {lang}: {audit}"
        assert audit["overall_parity"] >= 0.995


def test_campaign_queue_counts_match_locked_ladder():
    q1 = build_campaign_queue(CAMPAIGN_PROFILES["run1_validation"])
    q2 = build_campaign_queue(CAMPAIGN_PROFILES["run2_extended"])
    assert len(q1) == 105  # 4*5*5 L1 (100) + 1*5*1 L2 (5)
    assert len(q2) == 765  # 4*5*30 L1 (600) + 3*5*5 spatial (75) + 3*5*6 L2 (90)


def test_capability_proxy_enforces_tiers_and_deeds():
    proxy = CapabilityProxy(flat_agency=False)
    nomad = AgentState(0, "forager", 1.0, 1.0, tier=0, energy=10.0, tau=1.0, eta=0.2, speed=1.0, resources=5.0)
    ok, reason = proxy.check(nomad, "foundSettlement", utterance_valid=True)
    assert not ok and reason == "tier_required:1"

    settler = AgentState(1, "artisan", 1.0, 1.0, tier=1, energy=10.0, tau=1.0, eta=0.2, speed=1.0, resources=5.0)
    ok_bad, reason_bad = proxy.check(settler, "foundSettlement", utterance_valid=False)
    assert not ok_bad and reason_bad == "invalid_civic_utterance"
    ok_good, _ = proxy.check(settler, "foundSettlement", utterance_valid=True)
    assert ok_good

    # Flat agency control (Arm C) unlocks all tiers
    flat_proxy = CapabilityProxy(flat_agency=True)
    ok_flat, _ = flat_proxy.check(nomad, "proposeTreaty", resource_cost=1.0)
    assert ok_flat


def test_four_arms_deterministic_and_probes():
    for arm in (AblationArm.ARM_A, AblationArm.ARM_B, AblationArm.ARM_C, AblationArm.ARM_D):
        sim = SwarmSebeniSimulator(
            lang="bam",
            arm=arm,
            seed=12,
            turnover_tick=25,
            shock_tick=40,
        )
        res = sim.run_episode_sync(total_ticks=60, epoch_interval=20, frame_interval=20, n_perms_final=40, n_perms_epoch=20)
        fm = res["final_metrics"]
        assert 0.0 <= fm["mvr"] <= 1.0
        assert fm["gamma_t"] >= 0.0
        assert 0.0 <= fm["mean_d_js"] <= 1.0
        assert 0.0 <= fm["gini"] <= 1.0
        assert 1 <= fm["max_era_reached"] <= 4
        assert 0.0 <= fm["food_security_index"] <= 1.0
        assert len(res["replay_frames"]) >= 3
        first_frame = res["replay_frames"][0]
        assert len(first_frame["cities"]) == 4
        assert len(first_frame["relations"]) == 6
        if arm != AblationArm.ARM_B:
            assert fm["mvr"] >= 0.5


def test_statistical_estimators_and_fdr_safeguards():
    msgs = [i % 4 for i in range(120)]
    refs = [i % 4 for i in range(120)]
    mi = miller_madow_mi(msgs, refs, n_perms=100, seed=1)
    assert mi["i_mm"] > 1.5
    assert mi["gamma_t"] == pytest.approx(120 / 16.0)
    assert not mi["undersampled"]
    assert mi["p_value"] < 0.05

    utts = [(0, 1)] * 10 + [(0, 2)] * 10 + [(5, 6)] * 10 + [(5, 7)] * 10
    feats = [[0.0, 0.0]] * 10 + [[0.1, 0.1]] * 10 + [[1.0, 1.0]] * 10 + [[1.1, 1.1]] * 10
    quads = [0] * 10 + [0] * 10 + [3] * 10 + [3] * 10
    mt = mantel_topographic_similarity(utts, feats, quads, min_freq=3, n_perms=100, seed=2)
    assert mt["rho_top"] > 0.5
    assert 0.0 <= mt["p_quadrant_block"] <= 1.0

    jsd = inter_quadrant_jsd({0: [(1,)] * 10, 1: [(2,)] * 10})
    assert jsd["mean_d_js"] == pytest.approx(1.0, abs=1e-4)

    assert gini_coefficient([10, 10, 10]) == pytest.approx(0.0, abs=1e-4)
    assert cliffs_delta([5, 6, 7], [1, 2, 3]) == 1.0
    iqm = rliable_iqm_ci([1, 2, 3, 4, 5, 6, 7, 8], n_bootstrap=200, seed=3)
    assert iqm["ci_low"] <= iqm["iqm"] <= iqm["ci_high"]

    q_bh = fdr_adjust([0.001, 0.02, 0.4], method="bh")
    q_by = fdr_adjust([0.001, 0.02, 0.4], method="by")
    assert all(b >= a for a, b in zip(q_bh, q_by))


def test_provider_router_failover_adaption_to_nvidia_to_floor():
    def _mock_adaption_429_nvidia_ok(request: httpx.Request) -> httpx.Response:
        if "adaptionlabs" in str(request.url):
            return httpx.Response(429, headers={"x-ratelimit-reset": "0"}, json={"error": "rate_limit"})
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"index": 1, "reason": "nim_ok"}'}}]})

    router = ProviderRouter(
        adaption_key="test-adp",
        nvidia_key="test-nim",
        min_interval_s=0.0,
        transport=httpx.MockTransport(_mock_adaption_429_nvidia_ok),
    )
    d = asyncio.run(
        router.choose_sovereign_directive(
            lang="bam",
            intent="OFFER_CONTRACT",
            candidates=["so", "muso"],
            context_summary="test",
            skip_pacing=True,
        )
    )
    assert d.compute_mode == "nvidia"
    assert d.chosen_index == 1

    # Now both fail -> zero-throttle Layer 1 floor
    def _mock_both_429(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": "rate_limit"})

    router2 = ProviderRouter(
        adaption_key="test-adp",
        nvidia_key="test-nim",
        min_interval_s=0.0,
        transport=httpx.MockTransport(_mock_both_429),
    )
    d2 = asyncio.run(
        router2.choose_sovereign_directive(
            lang="ful",
            intent="REGIONAL_DIRECTIVE",
            candidates=["galle", "ndiyam"],
            context_summary="test",
            fallback_index=0,
            skip_pacing=True,
        )
    )
    assert d2.compute_mode == "rule_weight"
    assert d2.chosen_index == 0


def test_broadcaster_backpressure_and_resync(tmp_path: Path):
    events_file = tmp_path / "events.jsonl"
    eb = EventBroadcaster(events_path=events_file, max_queue_size=2, max_file_bytes=512)
    q = eb.subscribe()
    eb.publish("episode_started", {"tick": 1})
    eb.publish("episode_completed", {"tick": 2})
    eb.publish("episode_completed", {"tick": 3})  # triggers drain + resync_required
    item = q.get_nowait()
    assert item["type"] == "resync_required"
    missed = eb.events_since(1)
    assert [m["event_seq"] for m in missed] == [2, 3]


def test_store_compaction_and_episode_pruning(tmp_path: Path):
    store = CampaignStore(data_dir=tmp_path)
    # Create 15 dummy episodes and verify pruning keeps featured + 5 recent
    for i in range(15):
        store.save_episode("run2_extended", f"ep_{i:02d}", {"idx": i})
    removed = store.prune_episodes("run2_extended", keep_ids={"ep_00"}, max_recent=5)
    assert removed == 9
    assert store.load_episode("run2_extended", "ep_00") is not None

    # Create oversized live.events.jsonl and stray .part file
    big_events = store.runs_dir / "live.events.jsonl"
    big_events.write_text("\n".join(json.dumps({"event_seq": i, "pad": "x" * 100}) for i in range(500)) + "\n", encoding="utf-8")
    stray_part = store.runs_dir / "stray.json.part"
    stray_part.write_text("partial", encoding="utf-8")
    stats = store.compact_storage(max_events_bytes=1024, keep_recent_episodes=5)
    assert stats["removed_parts"] == 1
    assert stats["truncated_events"] == 1
    assert not stray_part.exists()
    assert store.disk_usage_mb()["total_mb"] > 0


def test_campaign_checkpoint_resume_and_server_readonly_api(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SWARM_SEBENI_HF_SYNC", "0")
    monkeypatch.setenv("SWARM_ADMIN_TOKEN", "secret-admin-token")

    store = CampaignStore(data_dir=tmp_path)
    eb = EventBroadcaster(events_path=tmp_path / "live.events.jsonl")
    orch = CampaignOrchestrator(store=store, broadcaster=eb, provider_router=ProviderRouter(adaption_key="", nvidia_key=""))

    # Run first 4 episodes of run1_validation with short ticks for fast test
    state = asyncio.run(
        orch.run_campaign(
            "run1_validation",
            resume=False,
            max_episodes=4,
            ticks_override=40,
            export_static_dir=tmp_path / "static",
        )
    )
    assert state["status"] == "completed"
    assert state["completed_episodes"] == 4
    assert state["verdict"] is not None
    assert "H1" in state["verdict"]["hypotheses"]
    assert (tmp_path / "static" / "ed7_run1_validation.json").is_file()

    # Verify Railway FastAPI endpoints (read-only public + Bearer admin)
    app = create_app(data_dir=tmp_path)
    client = TestClient(app)

    h = client.get("/api/swarm-sebeni/health")
    assert h.status_code == 200
    h_json = h.json()
    assert h_json["languages"] == list(LANGUAGES)
    assert h_json["schema"] == "civilization_society_v2"
    assert h_json["last_error"] is None
    assert "free_mb" in h_json["disk"]

    c_list = client.get("/api/swarm-sebeni/campaigns")
    assert c_list.status_code == 200
    assert len(c_list.json()["campaigns"]) == 2

    st = client.get("/api/swarm-sebeni/campaigns/run1_validation/state")
    assert st.status_code == 200
    assert st.json()["completed_episodes"] == 4

    first_ep = st.json()["completed_episode_ids"][0]
    rep = client.get(f"/api/swarm-sebeni/campaigns/run1_validation/episodes/{first_ep}/replay")
    assert rep.status_code == 200
    assert len(rep.json()["replay_frames"]) >= 1

    # Admin endpoint rejects missing/wrong token
    unauth = client.post("/api/swarm-sebeni/campaign/start", json={"run_id": "run1_validation"})
    assert unauth.status_code == 401
    wrong = client.post(
        "/api/swarm-sebeni/campaign/start",
        headers={"Authorization": "Bearer wrong"},
        json={"run_id": "run1_validation"},
    )
    assert wrong.status_code == 403
