"""Comprehensive test suite for Vol. I · Edition No. 10 (The Great Bùlon Scriptorium).

Covers:
  1. MALI13 config, 200-page 5-domain blueprint, Story-Bible [PROPER] whitelist, Ed. 6 rulebooks.
  2. All 6 deterministic Sebeni harness gates across all 13 MALI13 languages, including strict
     <10% [DEDUCED] cap enforcement and >=10% rejection, 0% ungrounded hallucinations,
     anti-loop repetition, confusable-peer drift, repair delta telemetry, and SHA-256 page chain.
  3. Provider router (Adaption Labs primary -> NVIDIA Build NIM fallback, zero Vertex/Gemini).
  4. Mocked 4-role writing swarm + targeted repair + crash-safe checkpoint resume + stop-on-seal.
  5. Mocked Hugging Face Hub archival (`s7d11/chronicles-edition10-library`) & Dataset Viewer card.
  6. FastAPI read-only public surface, 401/403 admin gate, paginated book viewer, and SSE stream.
  7. Empirical analysis pipeline (`bulon_lab/analysis.py`) & static JSON artifact contracts.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
import pytest
from fastapi.testclient import TestClient

from bulon_lab.analysis import (
    apply_by_fdr,
    compute_cliffs_delta,
    compute_js_divergence,
    compute_mattr,
    compute_mtld,
    run_empirical_analysis,
)
from bulon_lab.config import (
    CHAPTER_SPECS,
    DOMAIN_PARTS,
    ED10_HF_REPO,
    LANGUAGE_SPECS,
    MALI13_LANGS,
    MAX_DEDUCED_RATIO,
    MIN_ATTESTED_RATIO,
    PAGES_PER_BOOK,
    PROPER_NOUN_WHITELIST_SHA256,
    PROPER_NOUN_WHITELIST_VERSION,
    SITE_DATA_DIR,
    TOTAL_TARGET_PAGES,
    get_chapter_for_page,
    get_domain_for_page,
    is_whitelisted_proper_noun,
    load_ed6_rulebook,
)
from bulon_lab.harness import (
    GENESIS_HASH,
    BookTokenBudget,
    SebeniHarness,
    compute_byte_efficiency,
    compute_page_hash,
)
from bulon_lab.hf_sync import build_ed10_hf_bundle, sync_ed10_to_hf
from bulon_lab.providers import (
    ADAPTION_ROLE_MODELS,
    NVIDIA_ROLE_MODELS,
    BulonProviderRouter,
    GenerationResponse,
    SwarmRole,
    reset_provider_cooldowns,
)
from bulon_lab.server import create_app
from bulon_lab.store import BulonStore, EventBroadcaster
from bulon_lab.swarm import BulonSwarmOrchestrator, split_candidate_sentences


@pytest.fixture(scope="module")
def harness() -> SebeniHarness:
    h = SebeniHarness()
    h.warmup_languages()
    return h


def _pick_attested_stems(harness: SebeniHarness, lang: str, count: int = 12) -> List[str]:
    """Deterministically select strictly attested single-word tokens for `lang`."""
    idx = harness._backend.get_lexicon_index(lang)
    picked: List[str] = []
    for stem in idx.sorted_stems:
        if len(stem) >= 3 and stem.isalpha():
            res = harness.verify_sentence(lang, stem)
            if res.admitted and res.attested_count >= 1 and res.deduced_count == 0:
                picked.append(stem)
            if len(picked) >= count:
                break
    return picked


def _find_deduced_compound(harness: SebeniHarness, lang: str, stems: List[str]) -> str:
    """Find a hyphenated two-stem compound that passes `deduce_token` and is not attested."""
    for i in range(len(stems)):
        for j in range(i + 1, len(stems)):
            cand = f"{stems[i]}-{stems[j]}"
            if harness.deduce_token(lang, cand) is not None:
                # Confirm DabaX treats it as deduced (not already attested)
                res = harness.verify_sentence(lang, cand)
                if any(t.classification == "DEDUCED" for t in res.tokens):
                    return cand
    pytest.skip(f"No non-attested deduced compound found for {lang}")


# ---------------------------------------------------------------------------
# 1. Config & Blueprint Tests
# ---------------------------------------------------------------------------

def test_config_mali13_blueprint_and_whitelist() -> None:
    assert len(MALI13_LANGS) == 13
    assert set(LANGUAGE_SPECS.keys()) == set(MALI13_LANGS)
    assert PAGES_PER_BOOK == 20
    assert TOTAL_TARGET_PAGES == 260
    assert len(CHAPTER_SPECS) == 20
    assert len(DOMAIN_PARTS) == 5
    assert round(sum(p.ratio for p in DOMAIN_PARTS), 6) == 1.0
    assert sum(p.pages for p in DOMAIN_PARTS) == 20
    assert get_domain_for_page(1).domain_id == "scifi"
    assert get_domain_for_page(8).domain_id == "scifi"
    assert get_domain_for_page(9).domain_id == "ecology"
    assert get_domain_for_page(12).domain_id == "jurisprudence"
    assert get_domain_for_page(15).domain_id == "medicine"
    assert get_domain_for_page(18).domain_id == "algorithms"
    assert get_chapter_for_page(20).chapter_num == 20

    assert PROPER_NOUN_WHITELIST_VERSION == "1.0.0"
    assert len(PROPER_NOUN_WHITELIST_SHA256) == 64
    assert is_whitelisted_proper_noun("Bamako")
    assert is_whitelisted_proper_noun("Bùlon")
    assert not is_whitelisted_proper_noun("quantum")

    assert load_ed6_rulebook("bam").available is True
    for missing_lang in ("boz", "mey", "ses", "snk"):
        rb = load_ed6_rulebook(missing_lang)
        assert rb.available is False
        assert rb.ed6_code is None


# ---------------------------------------------------------------------------
# 2. All 6 Deterministic Harness Gates Across All 13 MALI13 Languages
# ---------------------------------------------------------------------------

def test_harness_gate1_hygiene_and_foreign_script_block(harness: SebeniHarness) -> None:
    norm, errs = harness.check_gate1_hygiene("bam", "")
    assert norm == "" and errs and errs[0].gate == "gate1_hygiene"

    _, errs_cyr = harness.check_gate1_hygiene("bam", "an bɛ привет")
    assert errs_cyr and errs_cyr[0].reason == "foreign_script_leakage"

    _, errs_cjk = harness.check_gate1_hygiene("ful", "neɗɗo 世界")
    assert errs_cjk and errs_cjk[0].reason == "foreign_script_leakage"

    # NFD -> NFC normalization succeeds cleanly
    norm_ok, errs_ok = harness.check_gate1_hygiene("bam", "an b\u025b taa")
    assert not errs_ok and "ɛ" in norm_ok


@pytest.mark.parametrize("lang", MALI13_LANGS)
def test_harness_all_13_languages_admit_attested_and_reject_ungrounded(
    harness: SebeniHarness, lang: str
) -> None:
    stems = _pick_attested_stems(harness, lang, count=8)
    assert len(stems) >= 4, f"Expected attested stems for {lang}"

    good_sent = "Bamako " + " ".join(stems[:6]) + "."
    res_good = harness.verify_sentence(lang, good_sent)
    assert res_good.admitted is True, f"{lang} rejected attested sentence: {res_good.failures}"
    assert res_good.attested_ratio >= MIN_ATTESTED_RATIO
    assert res_good.deduced_ratio < MAX_DEDUCED_RATIO
    assert res_good.proper_count >= 1
    assert res_good.rejected_count == 0

    bank = harness.sample_chapter_lexicon_bank(lang, chapter_num=1, count=48)
    assert len(bank["content_stems"]) >= 8

    bad_sent = " ".join(stems[:4]) + " quantum orbital."
    res_bad = harness.verify_sentence(lang, bad_sent)
    assert res_bad.admitted is False
    assert res_bad.rejected_count >= 1
    assert any(f.gate == "gate2_dabax" and len(f.lexicon_hints) >= 1 for f in res_bad.failures)

    hint_fixed = harness.apply_hint_substitution(lang, bad_sent, res_bad)
    assert hint_fixed is not None
    assert harness.verify_sentence(lang, hint_fixed).admitted is True


def test_harness_strict_deduced_cap_under_10pct_and_rejection_at_or_above_10pct(
    harness: SebeniHarness,
) -> None:
    stems = _pick_attested_stems(harness, "bam", count=14)
    deduced_tok = _find_deduced_compound(harness, "bam", stems)

    # 10 attested + 1 deduced => 1/11 = 9.09% < 10% -> ADMITTED
    under_cap_sent = " ".join(stems[:10]) + f" {deduced_tok}."
    res_ok = harness.verify_sentence("bam", under_cap_sent)
    assert res_ok.admitted is True, f"Expected <10% deduced admission: {res_ok.failures}"
    assert res_ok.deduced_count == 1
    assert res_ok.deduced_ratio < MAX_DEDUCED_RATIO
    assert res_ok.attested_ratio >= MIN_ATTESTED_RATIO
    assert any(t.classification == "DEDUCED" and t.deduction_rule for t in res_ok.tokens)

    # 5 attested + 1 deduced => 1/6 = 16.67% >= 10% -> REJECTED
    over_cap_sent = " ".join(stems[:5]) + f" {deduced_tok}."
    res_fail = harness.verify_sentence("bam", over_cap_sent)
    assert res_fail.admitted is False
    assert any(f.gate == "gate2_deduced_cap" for f in res_fail.failures)

    # Cumulative BookTokenBudget enforcement
    budget = BookTokenBudget(attested_count=9, deduced_count=0)
    assert budget.can_admit(1, 0) is True
    assert budget.can_admit(0, 1) is False  # 1/10 == 0.10 -> strictly < 0.10 violated!
    # 8 attested + 1 deduced in budget + (10 attested, 1 deduced) in sentence => 2/20 == 10.0% >= 10%
    res_budget_fail = harness.verify_sentence(
        "bam",
        under_cap_sent,
        book_budget=BookTokenBudget(attested_count=8, deduced_count=1),
    )
    assert res_budget_fail.admitted is False
    assert any(f.gate == "gate2_deduced_cap" for f in res_budget_fail.failures)


def test_harness_gate3_repetition_continuity_and_gate6_sha256_chain(
    harness: SebeniHarness,
) -> None:
    stems = _pick_attested_stems(harness, "bam", count=12)
    s1 = "Bamako " + " ".join(stems[:5]) + "."
    s2 = "Mopti " + " ".join(stems[5:10]) + "."

    # Exact repeat exceeds 0.55 similarity ceiling
    rep = harness.verify_sentence("bam", s1, prev_sentences=[s1])
    assert rep.admitted is False
    assert any(f.gate == "gate3_repetition" for f in rep.failures)

    # Gate 4/5 repair delta & byte telemetry
    delta = harness.compute_repair_delta("bam", "Bamako quantum " + stems[0], s1)
    assert delta.edit_distance >= 1
    bt = compute_byte_efficiency(s1)
    assert bt.utf8_bytes > 0 and bt.bytes_per_word > 0

    # Gate 6 SHA-256 page chain
    page1 = harness.verify_page("bam", 1, 1, [s1, s2], prev_hash=GENESIS_HASH)
    assert page1.admitted is True
    expected_h1 = compute_page_hash(GENESIS_HASH, "bam", 1, 1, page1.text)
    assert page1.page_hash == expected_h1


# ---------------------------------------------------------------------------
# 3. Provider Router Tests (Zero Vertex/Gemini, Mocked Transport)
# ---------------------------------------------------------------------------

def test_provider_router_no_vertex_and_nvidia_fallback() -> None:
    reset_provider_cooldowns()
    all_models = [
        m
        for pool in (*ADAPTION_ROLE_MODELS.values(), *NVIDIA_ROLE_MODELS.values())
        for m in pool
    ]
    assert all("gemini" not in m.lower() and "vertex" not in m.lower() for m in all_models)

    seen_hosts: List[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_hosts.append(request.url.host)
        if "adaptionlabs" in request.url.host:
            return httpx.Response(429, headers={"x-ratelimit-reset": "0"}, json={"error": "rate_limit"})
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "an bɛ laban ka taa."}}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 6},
            },
        )

    router = BulonProviderRouter(
        adaption_key="test-adaption",
        nvidia_key="test-nvidia",
        min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    )
    resp = asyncio.run(
        router.generate(SwarmRole.DOMAIN_SCRIBE, "sys", "usr", skip_pacing=True)
    )
    assert resp.ok is True
    assert resp.provider == "nvidia"
    assert resp.fallback_reason == "adaption_429"
    assert router.stats["adaption_429"] == 1
    assert router.stats["nvidia_ok"] == 1
    assert any("adaptionlabs" in h for h in seen_hosts)
    assert any("nvidia" in h for h in seen_hosts)
    reset_provider_cooldowns()

    # Regression: sequential paced calls must NOT skip Adaption, and <think> tags must be stripped
    def ok_think_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "<think>brief</think>\nBamako kɛnɛ."}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 8},
            },
        )

    paced_router = BulonProviderRouter(
        adaption_key="test-adaption",
        nvidia_key="test-nvidia",
        min_interval_s=0.02,
        transport=httpx.MockTransport(ok_think_handler),
    )

    async def _two_sequential_calls() -> Tuple[GenerationResponse, GenerationResponse]:
        r_a = await paced_router.generate(SwarmRole.REPAIR_SCRIBE, "s", "u", skip_pacing=False)
        r_b = await paced_router.generate(SwarmRole.REPAIR_SCRIBE, "s", "u", skip_pacing=False)
        return r_a, r_b

    ra, rb = asyncio.run(_two_sequential_calls())
    assert ra.provider == "adaption" and rb.provider == "adaption"
    assert ra.text == "Bamako kɛnɛ." and "<think>" not in rb.text
    reset_provider_cooldowns()


# ---------------------------------------------------------------------------
# 4. Mocked 4-Role Swarm, Repair Loop, Checkpoint Resume & Stop-on-Seal
# ---------------------------------------------------------------------------

class _FakeRouter:
    """Deterministic in-memory router exercising Outliner, Scribe, and Repair Scribe."""

    def __init__(self, stems_by_lang: Dict[str, List[str]]) -> None:
        self.stems_by_lang = stems_by_lang
        self.repair_calls = 0
        self.has_adaption_key = True
        self.has_nvidia_key = True
        self.stats = {"adaption_ok": 0, "nvidia_ok": 0}

    async def outline_chapter(self, lang: str, chapter_spec: Any, **_kwargs: Any) -> GenerationResponse:
        return GenerationResponse(
            text="1. Opening beat\n2. Second beat",
            provider="adaption",
            model_id="nemotron-SEA-LION-v4.8-120b-a12b",
            role="master_griot",
            latency_ms=10.0,
        )

    async def draft_page(self, lang: str, chapter_spec: Any, page_num: int, *_args: Any, **_kwargs: Any) -> GenerationResponse:
        stems = self.stems_by_lang[lang]
        offset = (page_num - 1) * 8
        s_ok = "Bamako " + " ".join(stems[offset : offset + 4]) + "."
        # Intentionally include one failing sentence on page 1 to trigger Repair Scribe
        if page_num == 1:
            s_bad = "Mopti quantum " + " ".join(stems[offset + 4 : offset + 6]) + "."
            text = f"{s_ok}\n{s_bad}"
        else:
            s_ok2 = "Joliba " + " ".join(stems[offset + 4 : offset + 8]) + "."
            text = f"{s_ok}\n{s_ok2}"
        self.stats["adaption_ok"] += 1
        return GenerationResponse(
            text=text,
            provider="adaption",
            model_id="glm-5.3-flash",
            role="domain_scribe",
            latency_ms=15.0,
        )

    async def repair_sentence(self, lang: str, *_args: Any, **_kwargs: Any) -> GenerationResponse:
        self.repair_calls += 1
        stems = self.stems_by_lang[lang]
        repaired = "Mopti " + " ".join(stems[4:8]) + "."
        return GenerationResponse(
            text=repaired,
            provider="adaption",
            model_id="qwen3.8-27b",
            role="repair_scribe",
            latency_ms=12.0,
        )


class _MockHfApi:
    def __init__(self) -> None:
        self.created_repos: List[str] = []
        self.uploads: List[Dict[str, Any]] = []
        self.last_files: List[str] = []
        self.last_readme: str = ""

    def create_repo(self, **kwargs: Any) -> None:
        self.created_repos.append(str(kwargs.get("repo_id")))

    def upload_folder(self, **kwargs: Any) -> None:
        folder = Path(kwargs["folder_path"])
        self.last_files = sorted(
            str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file()
        )
        readme = folder / "README.md"
        self.last_readme = readme.read_text(encoding="utf-8") if readme.is_file() else ""
        self.uploads.append(
            {
                "repo_id": kwargs.get("repo_id"),
                "commit_message": kwargs.get("commit_message"),
                "file_count": len(self.last_files),
            }
        )


def test_swarm_repair_resume_and_hf_seal(tmp_path: Path, harness: SebeniHarness) -> None:
    stems = {"bam": _pick_attested_stems(harness, "bam", count=20)}
    store = BulonStore(data_dir=tmp_path / "data")
    broadcaster = EventBroadcaster(events_path=store.events_path)
    fake_router = _FakeRouter(stems)
    mock_hf = _MockHfApi()

    # Phase 1: Seal page 1 (with 1 targeted repair), then stop
    orch1 = BulonSwarmOrchestrator(
        store=store,
        broadcaster=broadcaster,
        harness=harness,
        router=fake_router,  # type: ignore[arg-type]
        hf_sync_every_pages=10,
        hf_api=mock_hf,
        sentences_per_page=2,
        min_sentences_per_page=2,
        skip_pacing=True,
    )
    ckpt1 = asyncio.run(
        orch1.run_campaign(languages=["bam"], target_pages_per_book=1, export_static_dir=None)
    )
    assert ckpt1["status"] == "sealed_on_hf"
    assert fake_router.repair_calls >= 1
    pages1 = store.load_pages("bam")
    assert len(pages1) == 1
    assert pages1[0]["repairs_count"] >= 1
    assert store.book_md_path("bam").is_file()

    # Phase 2: Resume on same store toward target_pages_per_book=2 (no page 1 duplication)
    orch2 = BulonSwarmOrchestrator(
        store=store,
        broadcaster=broadcaster,
        harness=harness,
        router=fake_router,  # type: ignore[arg-type]
        hf_sync_every_pages=10,
        hf_api=mock_hf,
        sentences_per_page=2,
        min_sentences_per_page=2,
        skip_pacing=True,
    )
    ckpt2 = asyncio.run(
        orch2.run_campaign(languages=["bam"], target_pages_per_book=2, export_static_dir=None)
    )
    assert ckpt2["status"] == "sealed_on_hf"
    pages2 = store.load_pages("bam")
    assert len(pages2) == 2
    assert pages2[1]["page_num"] == 2
    assert pages2[1]["prev_hash"] == pages2[0]["page_hash"]
    assert ED10_HF_REPO in mock_hf.created_repos
    assert len(mock_hf.uploads) >= 2
    assert "books/bam.md" in mock_hf.last_files
    assert "books/bam.pages.jsonl" in mock_hf.last_files
    assert "viewer_data/books_pages.jsonl" in mock_hf.last_files
    assert "viewer_data/sentence_telemetry.jsonl" in mock_hf.last_files
    assert "viewer_data/language_progress.jsonl" in mock_hf.last_files
    assert "viewer_data/empirical_summary.jsonl" in mock_hf.last_files
    for cfg in ("books_pages", "sentence_telemetry", "language_progress", "empirical_summary"):
        assert f"config_name: {cfg}" in mock_hf.last_readme


# ---------------------------------------------------------------------------
# 5. FastAPI Read-Only Surface, Admin Gate (401/403), & SSE Stream
# ---------------------------------------------------------------------------

def test_server_read_only_surface_admin_gate_and_sse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, harness: SebeniHarness
) -> None:
    monkeypatch.setenv("SWARM_ADMIN_TOKEN", "secret-ed10-token")
    mock_hf = _MockHfApi()
    app = create_app(
        data_dir=tmp_path / "srv_data",
        harness=harness,
        hf_api=mock_hf,
        auto_resume=False,
        skip_pacing=True,
    )

    # Confirm zero public write/interrupt routes outside /api/ed10/admin/*
    for route in app.routes:
        methods = getattr(route, "methods", set()) or set()
        path = getattr(route, "path", "")
        if "POST" in methods or "DELETE" in methods or "PUT" in methods:
            assert path.startswith("/api/ed10/admin/"), f"Unexpected public write route: {path}"

    with TestClient(app) as client:
        r_health = client.get("/api/ed10/health")
        assert r_health.status_code == 200
        h_data = r_health.json()
        assert h_data["read_only_public"] is True
        assert h_data["hf_repo"] == ED10_HF_REPO

        r_state = client.get("/api/ed10/state")
        assert r_state.status_code == 200
        s_data = r_state.json()
        assert s_data["schema"] == "edition10_bulon_v1"
        assert len(s_data["desks"]) == 13
        assert len(s_data["domains"]) == 5

        r_book = client.get("/api/ed10/books/bam?page=1&limit=5")
        assert r_book.status_code == 200
        assert r_book.json()["lang"] == "bam"
        assert client.get("/api/ed10/books/invalid_lang").status_code == 404

        # Admin endpoints reject unauthenticated (401) and bad token (403)
        for ep in ("/api/ed10/admin/start", "/api/ed10/admin/stop", "/api/ed10/admin/sync-hf"):
            assert client.post(ep).status_code == 401
            assert client.post(ep, headers={"Authorization": "Bearer wrong"}).status_code == 403

        # Valid admin token works
        r_sync = client.post(
            "/api/ed10/admin/sync-hf",
            headers={"Authorization": "Bearer secret-ed10-token"},
            json={"final_seal": False},
        )
        assert r_sync.status_code == 200
        assert r_sync.json()["ok"] is True

        r_stop = client.post(
            "/api/ed10/admin/stop",
            headers={"Authorization": "Bearer secret-ed10-token"},
        )
        assert r_stop.status_code == 200
        assert r_stop.json()["status"] == "stop_requested"

        # Store reset_campaign cleanly wipes partial book JSONL/MD and resets checkpoint
        app.state.store.append_page("bam", {"page_num": 1, "text": "Bamako.", "page_hash": "a" * 64})
        assert app.state.store.count_pages("bam") == 1
        app.state.store.reset_campaign()
        assert app.state.store.count_pages("bam") == 0

        # SSE stream emits valid event envelopes and exits cleanly when bounded via max_events
        app.state.broadcaster.publish("page_sealed", {"lang": "bam", "page_num": 1, "total_pages": 1})
        app.state.broadcaster.publish("hf_synced", {"repo_id": ED10_HF_REPO, "total_pages": 1, "final_seal": False})
        r_sse = client.get("/api/ed10/stream?since_seq=0&max_events=2")
        assert r_sse.status_code == 200
        lines = r_sse.text.splitlines()
        assert any(ln.startswith("event: ") for ln in lines)
        data_lines = [ln for ln in lines if ln.startswith("data: ")]
        assert len(data_lines) == 2
        payload = json.loads(data_lines[0][len("data: ") :])
        assert "event_seq" in payload and "type" in payload and "data" in payload


# ---------------------------------------------------------------------------
# 6. Empirical Analysis & Static Snapshot Contract Tests
# ---------------------------------------------------------------------------

def test_empirical_analysis_and_static_json_contracts(tmp_path: Path) -> None:
    assert compute_mtld(["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k"]) > 0
    assert 0.0 < compute_mattr(["a", "b", "c", "a", "b"]) <= 1.0
    assert compute_js_divergence({"A": 90, "D": 10}, {"A": 90, "D": 10}) == 0.0
    assert compute_js_divergence({"A": 100}, {"D": 100}) == 1.0
    cd = compute_cliffs_delta([0.08, 0.07, 0.09], [0.02, 0.03, 0.01])
    assert cd["delta"] == 1.0 and cd["magnitude"] == "large"
    adj = apply_by_fdr([0.001, 0.05, 0.5])
    assert len(adj) == 3 and all(0.0 <= p <= 1.0 for p in adj)

    store = BulonStore(data_dir=tmp_path / "emp_data")
    out_json = tmp_path / "emp.json"
    out_md = tmp_path / "emp.md"
    rep = run_empirical_analysis(
        store,
        mode="verified_baseline",
        out_json_path=out_json,
        out_md_path=out_md,
    )
    assert rep["schema"] == "edition10_empirical_v1"
    assert len(rep["per_language"]) == 13
    assert len(rep["per_domain"]) == 5
    assert out_json.is_file() and out_md.is_file()

    # Verify committed static-first JSON files parse cleanly & obey 13x20=260 schema
    snap = json.loads((SITE_DATA_DIR / "edition10_snapshot.json").read_text(encoding="utf-8"))
    emp = json.loads((SITE_DATA_DIR / "edition10_empirical.json").read_text(encoding="utf-8"))
    assert snap["schema"] == "edition10_bulon_v1"
    assert snap["targets"]["pages_per_book"] == 20
    assert snap["targets"]["total_pages"] == 260
    assert len(snap["desks"]) == 13
    assert len(snap["domains"]) == 5
    assert snap["progress"]["ungrounded_hallucination_rate"] == 0.0
    assert emp["schema"] == "edition10_empirical_v1"
    assert emp["corpus_totals"]["target_pages"] == 260
    assert len(emp["per_language"]) == 13
    assert len(emp["per_domain"]) == 5
    assert emp["corpus_totals"]["ungrounded_hallucination_rate"] == 0.0
    assert split_candidate_sentences("1. First line.\n2. Second line.") == ["First line.", "Second line."]
