"""Volume II · Edition No. 2: Mali AI Social Impact Village (10 Agents × 7 Hubs × 10 Episodes).

Provides:
- Canonical 10-agent roster (`VILLAGE10_CAST`, v0–v9) and 7 Sahelian village hubs (`VILLAGE_ZONES`)
- 10-episode curriculum (`EPISODES_10`) deliberating the social impact of AI in societies like Mali
- 5 Social Impact dimensions (`linguistic_equity`, `offline_accessibility`, `economic_agency`,
  `data_sovereignty`, `information_safety`)
- Strict `assert_no_vertex_gemini(provider, model_id)` guard (blocks Vertex AI & Gemini models
  while allowing open-weight `gemma-4-31b-it` via Adaption Labs and OpenRouter `:free`)
- 1-to-1 schema parity with `deploy/vercel/lib/vol2_ed2_engine.js` and `site/assets/vol2_village.js`
- CLI subcommands: `init-hf`, `run-vercel-10`, and `build-static`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
HF_REPO_ID = os.environ.get("VOL2_ED2_STATE_REPO", "s7d11/chronicles-vol2-ed2")
DEFAULT_VERCEL_ORIGIN = "https://chronicles-api.vercel.app"
TOTAL_EPISODES = 10
ORCHESTRATOR_MODEL = "Gemini 4 Hydrogen (High)"

STANCES: Tuple[str, ...] = ("PROPOSE", "CHALLENGE", "GROUND", "SYNTHESIZE", "CONSENSUS")

VILLAGE_ZONES: Dict[str, Dict[str, Any]] = {
    "bamako_palaver": {
        "id": "bamako_palaver",
        "label": "Bamako Palaver Baobab",
        "x": 0.0,
        "z": 0.0,
        "focus": "civic_deliberation",
    },
    "griot_archive": {
        "id": "griot_archive",
        "label": "Griot Oral Archive",
        "x": -9.5,
        "z": -4.5,
        "focus": "cultural_memory",
    },
    "market_sugu": {
        "id": "market_sugu",
        "label": "Sugu Market & Mobile Money",
        "x": 9.5,
        "z": 3.5,
        "focus": "livelihoods",
    },
    "millet_pastoral": {
        "id": "millet_pastoral",
        "label": "Millet & Pastoral Commons",
        "x": -10.5,
        "z": 6.5,
        "focus": "climate_resilience",
    },
    "radio_school": {
        "id": "radio_school",
        "label": "Community Radio & School",
        "x": 0.5,
        "z": 10.5,
        "focus": "offline_literacy",
    },
    "compute_forge": {
        "id": "compute_forge",
        "label": "Solar Compute Forge",
        "x": 10.0,
        "z": -6.5,
        "focus": "sovereign_infra",
    },
    "toguna_ethics": {
        "id": "toguna_ethics",
        "label": "Toguna Ethics & Data Council",
        "x": -1.0,
        "z": -9.5,
        "focus": "governance",
    },
}

HUB_KEYS: Tuple[str, ...] = tuple(VILLAGE_ZONES.keys())

IMPACT_DIMENSIONS: Tuple[Dict[str, Any], ...] = (
    {"id": "linguistic_equity", "label": "Linguistic Equity", "baseline": 42},
    {"id": "offline_accessibility", "label": "Offline & Low-Bandwidth Access", "baseline": 38},
    {"id": "economic_agency", "label": "Economic Agency", "baseline": 45},
    {"id": "data_sovereignty", "label": "Data & Compute Sovereignty", "baseline": 34},
    {"id": "information_safety", "label": "Information Safety & Civic Trust", "baseline": 40},
)

VILLAGE10_CAST: Tuple[Dict[str, Any], ...] = (
    {
        "id": "v0-coordinator",
        "short_id": "v0",
        "name": "Amadou",
        "role": "Coordinator & Village Chair",
        "role_key": "coordinator",
        "provider": "nvidia",
        "model_id": "mistralai/mistral-large-4-1t-a52b",
        "home_hub": "bamako_palaver",
        "color": "#9a5b13",
        "voice": "Bambara / French",
    },
    {
        "id": "v1-griot-custodian",
        "short_id": "v1",
        "name": "Kadiatou",
        "role": "Griot & Oral Archive Custodian",
        "role_key": "griot",
        "provider": "nvidia",
        "model_id": "nvidia/nemotron-3.5-lightning-30b-a3b",
        "home_hub": "griot_archive",
        "color": "#7a2e22",
        "voice": "Bambara / Soninke",
    },
    {
        "id": "v2-linguist-access",
        "short_id": "v2",
        "name": "Oumar",
        "role": "MALI13 Linguist & Accessibility Advocate",
        "role_key": "linguist",
        "provider": "adaption",
        "model_id": "gemma-4-31b-it",
        "home_hub": "radio_school",
        "color": "#1f6f5c",
        "voice": "Bambara / Fulfulde / Songhay",
    },
    {
        "id": "v3-market-trader",
        "short_id": "v3",
        "name": "Aminata",
        "role": "Sugu Market Trader & Mobile Money Agent",
        "role_key": "trader",
        "provider": "openrouter_free",
        "model_id": "baidu/ernie-5.5-flash-preview:free",
        "home_hub": "market_sugu",
        "color": "#b55d19",
        "voice": "Bambara / Dioula",
    },
    {
        "id": "v4-agro-pastoral",
        "short_id": "v4",
        "name": "Ibrahim",
        "role": "Agro-Pastoralist & Rainfall Commons Lead",
        "role_key": "pastoralist",
        "provider": "nvidia",
        "model_id": "nvidia/nemotron-3.5-bolt-e4b",
        "home_hub": "millet_pastoral",
        "color": "#4a6b28",
        "voice": "Fulfulde / Tamasheq",
    },
    {
        "id": "v5-radio-educator",
        "short_id": "v5",
        "name": "Mariam",
        "role": "Community Radio & Literacy Educator",
        "role_key": "educator",
        "provider": "adaption",
        "model_id": "qwen3.8-27b",
        "home_hub": "radio_school",
        "color": "#2f5b88",
        "voice": "Bambara / Dogon",
    },
    {
        "id": "v6-civic-journalist",
        "short_id": "v6",
        "name": "Seydou",
        "role": "Civic Journalist & Fact-Checker",
        "role_key": "journalist",
        "provider": "openrouter_free",
        "model_id": "recursive/flint-v1.0:free",
        "home_hub": "bamako_palaver",
        "color": "#6b3b75",
        "voice": "French / Bambara",
    },
    {
        "id": "v7-compute-economist",
        "short_id": "v7",
        "name": "Boubacar",
        "role": "Local Compute & Energy Economist",
        "role_key": "economist",
        "provider": "nvidia",
        "model_id": "stepfun-ai/step-5-preview",
        "home_hub": "compute_forge",
        "color": "#3a4d5c",
        "voice": "Soninke / French",
    },
    {
        "id": "v8-governance-jurist",
        "short_id": "v8",
        "name": "Fatoumata",
        "role": "Customary & Digital Data Governance Jurist",
        "role_key": "jurist",
        "provider": "adaption",
        "model_id": "glm-5.3-flash",
        "home_hub": "toguna_ethics",
        "color": "#7b581e",
        "voice": "Songhay / French",
    },
    {
        "id": "v9-supervl-arbiter",
        "short_id": "v9",
        "name": "Super-VL 120B Arbiter",
        "role": "Statistical & Consensus Arbiter",
        "role_key": "arbiter",
        "provider": "nvidia",
        "model_id": "nvidia/nemotron-3.5-super-vl-120b-a12b",
        "home_hub": "toguna_ethics",
        "color": "#1d3b53",
        "voice": "Multimodal / MALI13",
    },
)

EPISODES_10: Tuple[Dict[str, Any], ...] = (
    {
        "episode": 1,
        "slug": "ep-01-linguistic-divide",
        "title": "Linguistic Inclusion & the MALI13 Byte-Tax",
        "hub_id": "bamako_palaver",
        "question": (
            "How does subword over-fragmentation on Bambara, Fulfulde, Tamasheq, and Songhay "
            "penalize Malian citizens in cost and context length?"
        ),
        "peer_agents": ["v2-linguist-access", "v5-radio-educator"],
        "chair_agent": "v0-coordinator",
        "focus_dimensions": ["linguistic_equity", "offline_accessibility"],
        "impact_deltas": {
            "linguistic_equity": 6,
            "offline_accessibility": 4,
            "economic_agency": 1,
            "data_sovereignty": 1,
            "information_safety": 1,
        },
        "verdict": "REQUIRE_MALI13_PARITY",
        "recommendations": [
            "Mandate byte-level or MALI13-balanced tokenization in public service voice portals.",
            "Benchmark latency and token cost in Bambara and Fulfulde alongside French before deployment.",
        ],
    },
    {
        "episode": 2,
        "slug": "ep-02-oral-commons",
        "title": "Oral Knowledge, Griot Consent & Cultural Extraction",
        "hub_id": "griot_archive",
        "question": (
            "Who governs consent, attribution, and benefit-sharing when oral histories, proverbs, "
            "and griot performances train speech models?"
        ),
        "peer_agents": ["v1-griot-custodian", "v8-governance-jurist"],
        "chair_agent": "v9-supervl-arbiter",
        "focus_dimensions": ["data_sovereignty", "linguistic_equity"],
        "impact_deltas": {
            "linguistic_equity": 4,
            "offline_accessibility": 1,
            "economic_agency": 2,
            "data_sovereignty": 7,
            "information_safety": 2,
        },
        "verdict": "CUSTOMARY_CONSENT_TRUST",
        "recommendations": [
            "Establish community oral-corpus trusts with revocable licensing for griot lineages.",
            "Attach provenance watermarks and lineage attribution metadata to public speech datasets.",
        ],
    },
    {
        "episode": 3,
        "slug": "ep-03-sugu-credit",
        "title": "Informal Sugu Commerce, Mobile Credit & Algorithmic Bias",
        "hub_id": "market_sugu",
        "question": (
            "Can mobile-money AI credit scoring empower women market traders without locking out "
            "cash-first informal merchants?"
        ),
        "peer_agents": ["v3-market-trader", "v7-compute-economist"],
        "chair_agent": "v0-coordinator",
        "focus_dimensions": ["economic_agency", "data_sovereignty"],
        "impact_deltas": {
            "linguistic_equity": 2,
            "offline_accessibility": 2,
            "economic_agency": 6,
            "data_sovereignty": 3,
            "information_safety": 2,
        },
        "verdict": "COOPERATIVE_SCORING_ONLY",
        "recommendations": [
            "Require plain-Bambara voice explanations for every automated micro-credit refusal.",
            "Allow tontine and cooperative savings guarantees to override opaque mobile-metadata scores.",
        ],
    },
    {
        "episode": 4,
        "slug": "ep-04-pastoral-climate",
        "title": "Agro-Pastoral Forecasting, Drought Alerts & Farmer Agency",
        "hub_id": "millet_pastoral",
        "question": (
            "How should AI rainfall and transhumance alerts combine satellite telemetry with local "
            "ecological knowledge without displacing farmer judgment?"
        ),
        "peer_agents": ["v4-agro-pastoral", "v2-linguist-access"],
        "chair_agent": "v9-supervl-arbiter",
        "focus_dimensions": ["economic_agency", "offline_accessibility"],
        "impact_deltas": {
            "linguistic_equity": 3,
            "offline_accessibility": 5,
            "economic_agency": 5,
            "data_sovereignty": 2,
            "information_safety": 2,
        },
        "verdict": "HYBRID_CO_FORECASTING",
        "recommendations": [
            "Deliver uncertainty bands—never deterministic commands—via USSD and community FM broadcasts.",
            "Co-validate seasonal onset models with pastoral scouts across Mopti, Segou, and Gao.",
        ],
    },
    {
        "episode": 5,
        "slug": "ep-05-radio-pedagogy",
        "title": "Voice-First FM Radio AI & Non-Literate Pedagogy",
        "hub_id": "radio_school",
        "question": (
            "How can low-cost voice assistants amplify community radio educators in rural classrooms "
            "lacking fiber connectivity?"
        ),
        "peer_agents": ["v5-radio-educator", "v1-griot-custodian"],
        "chair_agent": "v0-coordinator",
        "focus_dimensions": ["offline_accessibility", "linguistic_equity"],
        "impact_deltas": {
            "linguistic_equity": 5,
            "offline_accessibility": 7,
            "economic_agency": 2,
            "data_sovereignty": 2,
            "information_safety": 2,
        },
        "verdict": "OFFLINE_RADIO_FIRST",
        "recommendations": [
            "Pre-generate interactive call-and-response audio lessons on solar-charged school servers.",
            "Keep human community teachers as final curators of local curriculum and dialectal phrasing.",
        ],
    },
    {
        "episode": 6,
        "slug": "ep-06-solar-compute",
        "title": "Solar Micro-Grids, Edge Quantization & Dependency Traps",
        "hub_id": "compute_forge",
        "question": (
            "Can quantized 4B–30B open-weight models on solar micro-data centers reduce foreign API "
            "rent and fragile cloud lock-in?"
        ),
        "peer_agents": ["v7-compute-economist", "v4-agro-pastoral"],
        "chair_agent": "v9-supervl-arbiter",
        "focus_dimensions": ["data_sovereignty", "offline_accessibility"],
        "impact_deltas": {
            "linguistic_equity": 2,
            "offline_accessibility": 6,
            "economic_agency": 3,
            "data_sovereignty": 6,
            "information_safety": 2,
        },
        "verdict": "EDGE_OPEN_WEIGHTS_MANDATE",
        "recommendations": [
            "Prioritize quantized open-weight models (Gemma 4, Nemotron Bolt/Lightning, Qwen) on municipal solar nodes.",
            "Budget battery reserve ceilings so inference never competes with clinic or cold-chain power.",
        ],
    },
    {
        "episode": 7,
        "slug": "ep-07-civic-rumors",
        "title": "Synthetic Rumors, Elections & Civic Verification",
        "hub_id": "bamako_palaver",
        "question": (
            "What community verification safeguards are needed when synthetic audio clones circulate "
            "in local languages across messaging apps?"
        ),
        "peer_agents": ["v6-civic-journalist", "v3-market-trader"],
        "chair_agent": "v0-coordinator",
        "focus_dimensions": ["information_safety", "economic_agency"],
        "impact_deltas": {
            "linguistic_equity": 2,
            "offline_accessibility": 2,
            "economic_agency": 2,
            "data_sovereignty": 2,
            "information_safety": 8,
        },
        "verdict": "CIVIC_AUDIO_VERIFICATION",
        "recommendations": [
            "Fund independent Malian radio fact-check desks with rapid voice-deepfake triage tools.",
            "Mandate cryptographic provenance on official municipal and electoral audio bulletins.",
        ],
    },
    {
        "episode": 8,
        "slug": "ep-08-data-jurisdiction",
        "title": "Cross-Border Cloud Jurisdiction & Customary Data Trusts",
        "hub_id": "toguna_ethics",
        "question": (
            "How can Malian municipalities assert legal and technical sovereignty over citizen health, "
            "land, and civil-registry records?"
        ),
        "peer_agents": ["v8-governance-jurist", "v6-civic-journalist"],
        "chair_agent": "v9-supervl-arbiter",
        "focus_dimensions": ["data_sovereignty", "information_safety"],
        "impact_deltas": {
            "linguistic_equity": 2,
            "offline_accessibility": 1,
            "economic_agency": 2,
            "data_sovereignty": 7,
            "information_safety": 5,
        },
        "verdict": "REGIONAL_SOVEREIGN_TRUST",
        "recommendations": [
            "Require ECOWAS/Sahel regional hosting and explicit audit logs for public-sector AI contracts.",
            "Prohibit secondary commercial training on biometric, civil-registry, or clinic transcripts.",
        ],
    },
    {
        "episode": 9,
        "slug": "ep-09-youth-labor",
        "title": "Youth Labor Displacement vs. Micro-Enterprise Co-Pilots",
        "hub_id": "market_sugu",
        "question": (
            "Which policies ensure AI acts as an apprenticeship multiplier for Bamako and regional "
            "youth rather than hollowing entry-level work?"
        ),
        "peer_agents": ["v3-market-trader", "v0-coordinator"],
        "chair_agent": "v9-supervl-arbiter",
        "focus_dimensions": ["economic_agency", "information_safety"],
        "impact_deltas": {
            "linguistic_equity": 2,
            "offline_accessibility": 2,
            "economic_agency": 6,
            "data_sovereignty": 2,
            "information_safety": 4,
        },
        "verdict": "CO_PILOT_APPRENTICESHIP",
        "recommendations": [
            "Pair AI deployment subsidies with local annotation, evaluation, and repair apprenticeships.",
            "Audit public procurement for domestic value retention and youth technical training.",
        ],
    },
    {
        "episode": 10,
        "slug": "ep-10-social-compact",
        "title": "The Mali AI Social Compact: 10-Episode Synthesis & Policy Verdict",
        "hub_id": "toguna_ethics",
        "question": (
            "What unified social compact balances linguistic equity, offline resilience, economic "
            "agency, sovereignty, and civic safety across Mali?"
        ),
        "peer_agents": ["v0-coordinator", "v2-linguist-access"],
        "chair_agent": "v9-supervl-arbiter",
        "focus_dimensions": [
            "linguistic_equity",
            "offline_accessibility",
            "economic_agency",
            "data_sovereignty",
            "information_safety",
        ],
        "impact_deltas": {
            "linguistic_equity": 4,
            "offline_accessibility": 4,
            "economic_agency": 4,
            "data_sovereignty": 4,
            "information_safety": 4,
        },
        "verdict": "CONDITIONAL_SOVEREIGN_ADOPTION",
        "recommendations": [
            "Adopt a five-pillar Sahelian AI Readiness Charter gating public AI procurement on MALI13 parity and offline failover.",
            "Publish quarterly open citizen audits co-signed by griot archives, radio educators, and municipal jurists.",
        ],
    },
)


def assert_no_vertex_gemini(provider: str, model_id: str) -> bool:
    """Enforce zero-VertexAI and zero-Gemini model policy.

    Allows open-weight Gemma 4 models (e.g. `gemma-4-31b-it`, `gemma-4-26b-a4b-it`)
    via Adaption Labs or explicit OpenRouter `:free` endpoints alongside NVIDIA Build.
    """
    prov = str(provider or "").strip().lower()
    mod = str(model_id or "").strip()

    if prov == "vertex" or re.search(r"vertex", prov, re.IGNORECASE) or re.search(r"vertex", mod, re.IGNORECASE):
        raise ValueError(f'Blocked forbidden Vertex AI target (provider="{provider}", model="{model_id}")')
    if re.search(r"gemini", mod, re.IGNORECASE) or re.search(r"gemini", prov, re.IGNORECASE):
        raise ValueError(
            f'Blocked forbidden Gemini model "{model_id}" (only open-weight Gemma 4 / non-Gemini models allowed)'
        )
    if mod.lower() == "openrouter/free":
        raise ValueError('Blocked forbidden auto-router "openrouter/free" because it may route to Vertex/Gemini')
    if prov == "openrouter_free" and mod and not mod.lower().endswith(":free"):
        raise ValueError(f'OpenRouter calls in Vol. II Ed. 2 must target an explicit ":free" model (got "{model_id}")')
    return True


for _cast_member in VILLAGE10_CAST:
    assert_no_vertex_gemini(_cast_member["provider"], _cast_member["model_id"])


def load_repo_dotenv(repo_root: Path = REPO_ROOT) -> None:
    """Load `.env` variables from repository root into `os.environ` without overwriting existing vars."""
    env_path = repo_root / ".env"
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clamp_score(val: Any) -> int:
    try:
        return max(0, min(100, int(round(float(val)))))
    except (TypeError, ValueError):
        return 0


def build_impact_dimensions(impact_scores: Dict[str, Any]) -> List[Dict[str, Any]]:
    dims: List[Dict[str, Any]] = []
    for dim in IMPACT_DIMENSIONS:
        score = _clamp_score(impact_scores.get(dim["id"], dim["baseline"]))
        dims.append(
            {
                "id": dim["id"],
                "label": dim["label"],
                "score": score,
                "baseline": dim["baseline"],
                "delta": score - dim["baseline"],
            }
        )
    return dims


def _compute_agent_coords(hub_id: str, slot_idx: int, total_in_hub: int) -> Dict[str, float]:
    hub = VILLAGE_ZONES.get(hub_id) or VILLAGE_ZONES["bamako_palaver"]
    angle = (slot_idx / max(1, total_in_hub)) * math.pi * 2.0
    radius = 0.6 if total_in_hub <= 1 else 1.75
    return {
        "x": round(hub["x"] + math.cos(angle) * radius, 2),
        "z": round(hub["z"] + math.sin(angle) * radius, 2),
    }


def create_initial_village_state(
    *,
    run_id: Optional[str] = None,
    now_iso: Optional[str] = None,
    state_repo: str = HF_REPO_ID,
) -> Dict[str, Any]:
    """Create a clean Episode-0 initial `village_state.json` matching the Vercel/frontend schema."""
    ts = now_iso or _utc_now_iso()
    baseline_scores = {d["id"]: d["baseline"] for d in IMPACT_DIMENSIONS}

    hub_counts: Dict[str, int] = {}
    agents: List[Dict[str, Any]] = []
    for spec in VILLAGE10_CAST:
        home_hub = spec["home_hub"]
        slot = hub_counts.get(home_hub, 0)
        hub_counts[home_hub] = slot + 1
        coords = _compute_agent_coords(home_hub, slot, 2)
        agents.append(
            {
                **spec,
                "current_hub": home_hub,
                "x": coords["x"],
                "z": coords["z"],
                "turns_spoken": 0,
                "last_stance": "READY",
                "last_utterance": "",
            }
        )

    return {
        "edition_id": "vol-02-no-02",
        "vol_issue": "VOL. II · NO. 2",
        "title": "The Sahelian AI Palaver: 10-Agent Deliberation on the Social Impact of AI in Mali",
        "topic": "Social Impact of Artificial Intelligence in Societies Like Mali",
        "orchestrator_model": ORCHESTRATOR_MODEL,
        "state_repo": state_repo,
        "status": "ready",
        "episode": 0,
        "total_episodes": TOTAL_EPISODES,
        "completed": False,
        "updated_at": ts,
        "run_id": run_id or f"vol2-ed2-{ts.replace(':', '').replace('-', '')}",
        "hubs": list(VILLAGE_ZONES.values()),
        "agents": agents,
        "episodes_catalog": [
            {
                "episode": ep["episode"],
                "slug": ep["slug"],
                "title": ep["title"],
                "hub_id": ep["hub_id"],
                "question": ep["question"],
                "peer_agents": list(ep["peer_agents"]),
                "chair_agent": ep["chair_agent"],
                "focus_dimensions": list(ep["focus_dimensions"]),
            }
            for ep in EPISODES_10
        ],
        "impact_scores": baseline_scores,
        "impact_dimensions": build_impact_dimensions(baseline_scores),
        "exchange_edges": [],
        "recent_exchanges": [],
        "episode_summaries": [],
        "comprehensive_report": None,
    }


def synthesize_comprehensive_report(
    state: Dict[str, Any],
    *,
    exchanges: Optional[Sequence[Dict[str, Any]]] = None,
    preview: bool = False,
    now_iso: Optional[str] = None,
) -> Dict[str, Any]:
    """Synthesize `comprehensive_report.json` + Markdown report from village state."""
    ts = now_iso or state.get("updated_at") or _utc_now_iso()
    impact_scores = dict(state.get("impact_scores") or {})
    dimensions = build_impact_dimensions(impact_scores)
    overall_index = round(sum(d["score"] for d in dimensions) / max(1, len(dimensions)), 1)

    turns = list(exchanges) if exchanges is not None else list(state.get("recent_exchanges") or [])
    live_turns = sum(1 for t in turns if t.get("live_model"))
    fallback_turns = len(turns) - live_turns
    providers_used: List[str] = []
    for member in VILLAGE10_CAST:
        if member["provider"] not in providers_used:
            providers_used.append(member["provider"])

    episodes_done = int(state.get("episode") or 0)
    summary_count = len(state.get("episode_summaries") or []) or episodes_done

    dimension_findings = [
        {
            "id": d["id"],
            "label": d["label"],
            "baseline": d["baseline"],
            "final_score": d["score"],
            "delta": d["delta"],
            "finding": (
                f"{d['label']} moved from {d['baseline']} to {d['score']}/100 (+{d['delta']}) "
                f"after {summary_count} episodes of cross-hub deliberation."
            ),
        }
        for d in dimensions
    ]

    policy_recommendations = [
        {
            "priority": "P1",
            "hub_id": "radio_school",
            "owner_agent": "v2-linguist-access",
            "title": "MALI13 Linguistic Parity & Byte-Level Access",
            "action": (
                "Require Bambara, Fulfulde, Tamasheq, Songhay, and Dogon speech/text evaluation "
                "before public deployment."
            ),
        },
        {
            "priority": "P1",
            "hub_id": "compute_forge",
            "owner_agent": "v7-compute-economist",
            "title": "Solar Edge Open-Weight Inference",
            "action": (
                "Deploy quantized open-weight models (Gemma 4, Nemotron Lightning/Bolt, Qwen) on "
                "municipal solar nodes with FM/USSD failover."
            ),
        },
        {
            "priority": "P2",
            "hub_id": "griot_archive",
            "owner_agent": "v1-griot-custodian",
            "title": "Customary Oral Commons Trusts",
            "action": (
                "Govern griot and community speech archives under revocable attribution trusts with "
                "local benefit-sharing."
            ),
        },
        {
            "priority": "P2",
            "hub_id": "market_sugu",
            "owner_agent": "v3-market-trader",
            "title": "Transparent Sugu Credit & Cooperative Overrides",
            "action": (
                "Provide voice-first explanations in local languages and protect cash-first market "
                "merchants from opaque scoring exclusion."
            ),
        },
        {
            "priority": "P2",
            "hub_id": "toguna_ethics",
            "owner_agent": "v8-governance-jurist",
            "title": "Sovereign Data Jurisdiction & Audio Provenance",
            "action": (
                "Mandate ECOWAS/Sahel regional hosting for civil records and fund community radio "
                "verification against synthetic audio rumors."
            ),
        },
    ]

    risk_register = [
        {
            "id": "R1",
            "dimension": "linguistic_equity",
            "severity": "HIGH",
            "risk": "Subword byte-tax inflates token costs and hallucination rates for Malian national languages.",
            "mitigation": "Adopt byte-level or MALI13-balanced tokenizers and public voice UX benchmarks.",
        },
        {
            "id": "R2",
            "dimension": "data_sovereignty",
            "severity": "HIGH",
            "risk": "Extractive collection of oral archives and health records without municipal or customary consent.",
            "mitigation": "Enforce community data trusts, regional hosting, and non-commercial training clauses.",
        },
        {
            "id": "R3",
            "dimension": "information_safety",
            "severity": "MEDIUM",
            "risk": "Voice-cloned synthetic rumors in local languages undermine civic trust and elections.",
            "mitigation": "Equip community radio fact-check desks and sign official municipal bulletins.",
        },
    ]

    episode_verdicts = [
        {
            "episode": ep["episode"],
            "title": ep["title"],
            "hub_id": ep["hub_id"],
            "verdict": ep["verdict"],
            "synthesis": ep["synthesis"],
        }
        for ep in (state.get("episode_summaries") or [])
    ]

    overall_verdict = "CONDITIONAL_SOVEREIGN_ADOPTION" if overall_index >= 65 else "PILOT_WITH_SAFEGUARDS"
    executive_summary = (
        f"Across {episodes_done} deliberative episodes in the 7-hub Sahelian village, the 10-agent council "
        f"converged on {overall_verdict} (Mali AI Social Impact Index: {overall_index}/100). "
        "Realizing equitable gains requires pairing open-weight local-language models with offline FM/USSD delivery, "
        "solar micro-grid compute, customary oral data trusts, and community radio verification."
    )

    md_lines = [
        "# Comprehensive Post-Run Report: Social Impact of AI in Societies Like Mali",
        "",
        f"- **Edition**: {state.get('vol_issue') or 'VOL. II · NO. 2'}",
        f"- **Orchestrator**: {ORCHESTRATOR_MODEL}",
        f"- **Status**: {'In-Progress Preview' if preview else 'Completed'} ({episodes_done}/{TOTAL_EPISODES} Episodes)",
        f"- **Overall Impact Index**: {overall_index} / 100 ({overall_verdict})",
        f"- **Generated**: {ts}",
        "",
        "## Executive Summary",
        executive_summary,
        "",
        "## Five-Axis Social Impact Scorecard",
        "| Dimension | Baseline | Final | Delta |",
        "| --- | ---: | ---: | ---: |",
        *[f"| {d['label']} | {d['baseline']} | {d['score']} | +{d['delta']} |" for d in dimensions],
        "",
        "## Policy Recommendations",
        *[f"- **[{r['priority']}] {r['title']}** ({r['hub_id']}): {r['action']}" for r in policy_recommendations],
        "",
        "## Episode Synthesis Ledger",
        *[
            f"- **Ep. {ev['episode']} — {ev['title']}** [{ev['verdict']}]: {ev['synthesis']}"
            for ev in episode_verdicts
        ],
        "",
        "## Provider & Zero-Gemini Governance Audit",
        "- Vertex AI Allowed: `false` | Gemini Models Allowed: `false` | Open-Weight Gemma 4 Allowed: `true`",
        f"- Providers Used: {', '.join(providers_used)} | Live Model Turns: {live_turns} | Fallback Turns: {fallback_turns}",
        "",
    ]

    return {
        "edition_id": "vol-02-no-02",
        "vol_issue": "VOL. II · NO. 2",
        "title": "Comprehensive Post-Run Report: Social Impact of AI in Societies Like Mali",
        "generated_at": ts,
        "orchestrator_model": ORCHESTRATOR_MODEL,
        "preview": bool(preview),
        "episodes_completed": episodes_done,
        "total_episodes": TOTAL_EPISODES,
        "total_exchanges": len(turns),
        "overall_index": overall_index,
        "overall_verdict": overall_verdict,
        "executive_summary": executive_summary,
        "impact_scores": impact_scores,
        "dimension_findings": dimension_findings,
        "policy_recommendations": policy_recommendations,
        "risk_register": risk_register,
        "provider_audit": {
            "vertex_allowed": False,
            "gemini_allowed": False,
            "gemma_open_weights_allowed": True,
            "providers_used": providers_used,
            "live_turns": live_turns,
            "fallback_turns": fallback_turns,
        },
        "episode_verdicts": episode_verdicts,
        "markdown": "\n".join(md_lines),
    }


def _build_deterministic_turn_message(
    agent: Dict[str, Any],
    episode_def: Dict[str, Any],
    stage: str,
    peer_turns: Sequence[Dict[str, Any]],
) -> str:
    hub_label = VILLAGE_ZONES.get(episode_def["hub_id"], {}).get("label", episode_def["hub_id"])
    if stage == "chair":
        peer_names = " & ".join(t["agent_name"] for t in peer_turns) or "village peers"
        return (
            f"[{hub_label}] Synthesis by {agent['name']} ({agent['role']}) integrating {peer_names}: "
            f"For \"{episode_def['title']}\", adopt verdict {episode_def['verdict']}. "
            f"{episode_def['recommendations'][0]}"
        )
    primary_dim = (episode_def["focus_dimensions"][0] if episode_def["focus_dimensions"] else "linguistic_equity")
    return (
        f"[{hub_label}] {agent['name']} ({agent['voice']}): On \"{episode_def['title']}\", "
        f"protecting {primary_dim.replace('_', ' ')} requires offline-capable MALI13 workflows, "
        "community accountability, and open local evaluation before scaling."
    )


def _resolve_target_hub(agent: Dict[str, Any], active_ids: set[str], episode_def: Dict[str, Any], episode_num: int) -> str:
    if agent["id"] in active_ids:
        return episode_def["hub_id"]
    home = agent["home_hub"]
    base_idx = HUB_KEYS.index(home) if home in HUB_KEYS else 0
    hop = 1 if (episode_num + int(agent["short_id"][1:])) % 3 == 0 else 0
    return HUB_KEYS[(base_idx + hop) % len(HUB_KEYS)]


def _advance_agent_positions(
    prev_agents: Sequence[Dict[str, Any]],
    episode_def: Dict[str, Any],
    episode_num: int,
    turn_by_agent: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    active_ids = set(episode_def["peer_agents"]) | {episode_def["chair_agent"]}
    target_by_agent: Dict[str, str] = {}
    assigned_hubs: Dict[str, List[str]] = {}

    for agent in prev_agents:
        target_hub = _resolve_target_hub(agent, active_ids, episode_def, episode_num)
        target_by_agent[agent["id"]] = target_hub
        assigned_hubs.setdefault(target_hub, []).append(agent["id"])

    out: List[Dict[str, Any]] = []
    for agent in prev_agents:
        target_hub = target_by_agent.get(agent["id"], agent["home_hub"])
        members = assigned_hubs.get(target_hub, [agent["id"]])
        slot_idx = members.index(agent["id"]) if agent["id"] in members else 0
        coords = _compute_agent_coords(target_hub, slot_idx, len(members))
        turn = turn_by_agent.get(agent["id"])
        out.append(
            {
                **agent,
                "current_hub": target_hub,
                "x": coords["x"],
                "z": coords["z"],
                "turns_spoken": int(agent.get("turns_spoken") or 0) + (1 if turn else 0),
                "last_stance": turn["stance"] if turn else (agent.get("last_stance") or "READY"),
                "last_utterance": turn["message"] if turn else (agent.get("last_utterance") or ""),
            }
        )
    return out


def build_static_baseline_state(
    *,
    now_iso: str = "2026-12-01T10:00:00Z",
    run_id: str = "vol2-ed2-static-baseline",
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Deterministically simulate all 10 episodes offline for CI & GitHub Pages baseline."""
    state = create_initial_village_state(run_id=run_id, now_iso=now_iso)
    all_exchanges: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []
    summaries: List[Dict[str, Any]] = []
    impact_scores = dict(state["impact_scores"])
    agents = list(state["agents"])

    for ep_idx, ep_def in enumerate(EPISODES_10):
        ep_num = ep_def["episode"]
        ep_ts = f"2026-12-01T10:{ep_idx:02d}:00Z"
        agent_map = {a["id"]: a for a in agents}
        peer_a = agent_map[ep_def["peer_agents"][0]]
        peer_b = agent_map[ep_def["peer_agents"][1]]
        chair = agent_map[ep_def["chair_agent"]]

        for ag in (peer_a, peer_b, chair):
            assert_no_vertex_gemini(ag["provider"], ag["model_id"])

        peer_turns: List[Dict[str, Any]] = []
        for idx, peer in enumerate((peer_a, peer_b)):
            stance = STANCES[(ep_num + idx) % 3]
            msg = _build_deterministic_turn_message(peer, ep_def, "peer", [])
            peer_turns.append(
                {
                    "turn_id": f"ep{ep_num:02d}-t0{idx + 1}",
                    "episode": ep_num,
                    "turn_in_episode": idx + 1,
                    "stage": "peer",
                    "timestamp": ep_ts,
                    "agent_id": peer["id"],
                    "agent_name": peer["name"],
                    "role": peer["role"],
                    "provider": peer["provider"],
                    "model_id": f"{peer['model_id']}#deterministic-static",
                    "live_model": False,
                    "hub_id": ep_def["hub_id"],
                    "target_agent_id": chair["id"],
                    "stance": stance,
                    "message": msg,
                    "impact_deltas": dict(ep_def["impact_deltas"]) if idx == 0 else {},
                }
            )

        chair_msg = _build_deterministic_turn_message(chair, ep_def, "chair", peer_turns)
        chair_turn = {
            "turn_id": f"ep{ep_num:02d}-t03",
            "episode": ep_num,
            "turn_in_episode": 3,
            "stage": "chair",
            "timestamp": ep_ts,
            "agent_id": chair["id"],
            "agent_name": chair["name"],
            "role": chair["role"],
            "provider": chair["provider"],
            "model_id": f"{chair['model_id']}#deterministic-static",
            "live_model": False,
            "hub_id": ep_def["hub_id"],
            "target_agent_id": peer_a["id"],
            "stance": "CONSENSUS" if ep_num == TOTAL_EPISODES else "SYNTHESIZE",
            "message": chair_msg,
            "impact_deltas": dict(ep_def["impact_deltas"]),
        }

        ep_turns = [*peer_turns, chair_turn]
        all_exchanges.extend(ep_turns)

        for dim in IMPACT_DIMENSIONS:
            dim_id = dim["id"]
            delta = int(ep_def["impact_deltas"].get(dim_id, 0))
            impact_scores[dim_id] = _clamp_score(impact_scores[dim_id] + delta)

        edges.extend(
            [
                {
                    "episode": ep_num,
                    "from_agent": peer_a["id"],
                    "to_agent": chair["id"],
                    "from_hub": peer_a.get("current_hub") or peer_a["home_hub"],
                    "to_hub": ep_def["hub_id"],
                    "stance": peer_turns[0]["stance"],
                    "summary": peer_turns[0]["message"][:140],
                    "timestamp": ep_ts,
                },
                {
                    "episode": ep_num,
                    "from_agent": peer_b["id"],
                    "to_agent": chair["id"],
                    "from_hub": peer_b.get("current_hub") or peer_b["home_hub"],
                    "to_hub": ep_def["hub_id"],
                    "stance": peer_turns[1]["stance"],
                    "summary": peer_turns[1]["message"][:140],
                    "timestamp": ep_ts,
                },
                {
                    "episode": ep_num,
                    "from_agent": chair["id"],
                    "to_agent": peer_a["id"],
                    "from_hub": ep_def["hub_id"],
                    "to_hub": peer_a["home_hub"],
                    "stance": chair_turn["stance"],
                    "summary": chair_turn["message"][:140],
                    "timestamp": ep_ts,
                },
            ]
        )

        summaries.append(
            {
                "episode": ep_num,
                "slug": ep_def["slug"],
                "title": ep_def["title"],
                "hub_id": ep_def["hub_id"],
                "hub_label": VILLAGE_ZONES[ep_def["hub_id"]]["label"],
                "question": ep_def["question"],
                "chair_agent": chair["id"],
                "peer_agents": list(ep_def["peer_agents"]),
                "verdict": ep_def["verdict"],
                "synthesis": chair_turn["message"],
                "recommendations": list(ep_def["recommendations"]),
                "impact_scores_after": dict(impact_scores),
                "completed_at": ep_ts,
            }
        )

        turn_by_agent = {t["agent_id"]: t for t in ep_turns}
        agents = _advance_agent_positions(agents, ep_def, ep_num, turn_by_agent)

    final_ts = "2026-12-01T10:09:00Z"
    final_state: Dict[str, Any] = {
        **state,
        "status": "completed",
        "episode": TOTAL_EPISODES,
        "total_episodes": TOTAL_EPISODES,
        "completed": True,
        "updated_at": final_ts,
        "agents": agents,
        "impact_scores": impact_scores,
        "impact_dimensions": build_impact_dimensions(impact_scores),
        "exchange_edges": edges[-40:],
        "recent_exchanges": all_exchanges[-30:],
        "episode_summaries": summaries,
        "comprehensive_report": None,
    }
    final_state["comprehensive_report"] = synthesize_comprehensive_report(
        final_state, exchanges=all_exchanges, preview=False, now_iso=final_ts
    )
    return final_state, all_exchanges


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def build_static_bundle(
    *,
    out_json: str | Path = REPO_ROOT / "site" / "data" / "vol2_ed2.json",
    out_report: str | Path = REPO_ROOT / "reports" / "vol2_ed2_mali_ai_impact_report.md",
) -> Dict[str, Any]:
    """Generate deterministic 10-episode static baseline JSON + Markdown report."""
    state, _exchanges = build_static_baseline_state()
    json_path = Path(out_json)
    report_path = Path(out_report)
    _write_json(json_path, state)
    md = str((state.get("comprehensive_report") or {}).get("markdown") or "")
    _write_text(report_path, md)
    return state


def _build_hf_dataset_card(repo_id: str) -> str:
    return f"""---
license: cc-by-4.0
task_categories:
  - text-generation
tags:
  - mali
  - ai-social-impact
  - multi-agent
  - sebeni-chronicle
configs:
  - config_name: exchanges
    data_files: "exchanges.jsonl"
    default: true
---

# The Sebeni Chronicle · Vol. II, Edition No. 2: Mali AI Social Impact Village

Live state and multi-provider deliberation dataset for `{repo_id}` (10 articulated agents × 7 Sahelian hubs × 10 episodes on the social impact of AI in societies like Mali).

- **Providers**: NVIDIA Build, Adaption Labs (`gemma-4-31b-it`, `qwen3.8-27b`, `glm-5.3-flash`), OpenRouter `:free` (strict zero-Vertex / zero-Gemini guard).
- **Orchestrator Attribution**: `{ORCHESTRATOR_MODEL}` · Antigravity Team · `s7d11`.
"""


def init_hf_dataset(
    *,
    repo_id: str = HF_REPO_ID,
    staging_dir: Optional[str | Path] = None,
) -> str:
    """Create `s7d11/chronicles-vol2-ed2` on HF Hub and upload clean initial Episode-0 files."""
    load_repo_dotenv()
    token = (os.environ.get("HF_KEY") or os.environ.get("HF_TOKEN") or "").strip()
    if not token:
        raise RuntimeError("Missing HF_KEY / HF_TOKEN in environment")

    from huggingface_hub import HfApi

    init_state = create_initial_village_state(state_repo=repo_id)
    preview_report = synthesize_comprehensive_report(init_state, exchanges=[], preview=True)

    with tempfile.TemporaryDirectory(prefix="vol2_ed2_hf_") as tmp:
        stage = Path(staging_dir) if staging_dir else Path(tmp)
        stage.mkdir(parents=True, exist_ok=True)
        _write_json(stage / "village_state.json", init_state)
        _write_text(stage / "exchanges.jsonl", "")
        _write_json(stage / "comprehensive_report.json", preview_report)
        _write_text(stage / "README.md", _build_hf_dataset_card(repo_id))

        api = HfApi(token=token)
        api.create_repo(repo_id=repo_id, repo_type="dataset", exist_ok=True, private=False)
        api.upload_folder(
            repo_id=repo_id,
            repo_type="dataset",
            folder_path=str(stage),
            commit_message="Initialize Vol. II Ed. 2 Mali AI Social Impact Village state",
        )
    return f"https://huggingface.co/datasets/{repo_id}"


def run_vercel_10_episodes(
    *,
    vercel_origin: str = DEFAULT_VERCEL_ORIGIN,
    out_json: str | Path = REPO_ROOT / "site" / "data" / "vol2_ed2.json",
    out_report: str | Path = REPO_ROOT / "reports" / "vol2_ed2_mali_ai_impact_report.md",
    timeout_sec: float = 75.0,
    start_episode: int = 1,
) -> Dict[str, Any]:
    """Drive Episodes 1..10 sequentially against Vercel `/api/vol2-ed2/step` and persist outputs."""
    load_repo_dotenv()
    token = (os.environ.get("SWARM_ADMIN_TOKEN") or os.environ.get("CRON_SECRET") or "").strip()
    if not token:
        raise RuntimeError("Missing SWARM_ADMIN_TOKEN (or CRON_SECRET) in environment / .env")

    base = vercel_origin.rstrip("/")
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    with httpx.Client(timeout=timeout_sec, follow_redirects=True) as client:
        for ep in range(max(1, int(start_episode)), TOTAL_EPISODES + 1):
            payload = None
            for attempt in range(3):
                try:
                    resp = client.post(
                        f"{base}/api/vol2-ed2/step",
                        headers=headers,
                        json={"episode": ep, "reset": ep == 1},
                    )
                except httpx.TimeoutException:
                    resp = None
                if resp is not None and resp.status_code == 200:
                    payload = resp.json()
                    break
                if resp is None or resp.status_code in {502, 503, 504}:
                    cur = client.get(f"{base}/api/vol2-ed2/state?fresh=1")
                    if cur.status_code == 200 and int((cur.json() or {}).get("episode") or 0) >= ep:
                        payload = {"ok": True, "turns_added": []}
                        break
                    if attempt < 2:
                        continue
                if resp is not None:
                    resp.raise_for_status()
            if not payload or not payload.get("ok"):
                raise RuntimeError(f"Vercel step episode {ep} failed: {payload}")
            print(
                f"[vol2-ed2] Episode {ep}/{TOTAL_EPISODES} completed "
                f"(turns={len(payload.get('turns_added') or [])})",
                flush=True,
            )

        state_resp = client.get(f"{base}/api/vol2-ed2/state?fresh=1")
        state_resp.raise_for_status()
        state = state_resp.json()

        report_resp = client.get(f"{base}/api/vol2-ed2/report?fresh=1")
        report_resp.raise_for_status()
        report = report_resp.json()

    if isinstance(report, dict) and report.get("overall_index") is not None:
        clean_report = {k: v for k, v in report.items() if k != "ready"}
        state["comprehensive_report"] = clean_report
    else:
        clean_report = state.get("comprehensive_report") or synthesize_comprehensive_report(state, preview=False)
        state["comprehensive_report"] = clean_report

    _write_json(Path(out_json), state)
    _write_text(Path(out_report), str(clean_report.get("markdown") or ""))
    return state


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python3 -m conflict_lab.ed2_village",
        description="Vol. II · Edition No. 2 Mali AI Social Impact Village CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-hf", help="Create s7d11/chronicles-vol2-ed2 HF dataset and upload initial files.")
    p_init.add_argument("--repo-id", default=HF_REPO_ID)

    p_run = sub.add_parser(
        "run-vercel-10",
        help="Drive Episodes 1..10 sequentially on Vercel /api/vol2-ed2/step and save site/data/vol2_ed2.json + report.",
    )
    p_run.add_argument("--vercel-origin", default=DEFAULT_VERCEL_ORIGIN)
    p_run.add_argument("--out-json", default=str(REPO_ROOT / "site" / "data" / "vol2_ed2.json"))
    p_run.add_argument("--out-report", default=str(REPO_ROOT / "reports" / "vol2_ed2_mali_ai_impact_report.md"))
    p_run.add_argument("--start-episode", type=int, default=1)

    p_static = sub.add_parser(
        "build-static",
        help="Deterministically generate 10-episode static baseline site/data/vol2_ed2.json and report.",
    )
    p_static.add_argument("--out-json", default=str(REPO_ROOT / "site" / "data" / "vol2_ed2.json"))
    p_static.add_argument("--out-report", default=str(REPO_ROOT / "reports" / "vol2_ed2_mali_ai_impact_report.md"))

    args = parser.parse_args(argv)
    if args.command == "init-hf":
        url = init_hf_dataset(repo_id=args.repo_id)
        print(f"[vol2-ed2] Initialized HF dataset: {url}", flush=True)
        return 0
    if args.command == "run-vercel-10":
        state = run_vercel_10_episodes(
            vercel_origin=args.vercel_origin,
            out_json=args.out_json,
            out_report=args.out_report,
            start_episode=args.start_episode,
        )
        print(
            f"[vol2-ed2] Completed {state.get('episode')}/{state.get('total_episodes')} episodes -> {args.out_json}",
            flush=True,
        )
        return 0
    if args.command == "build-static":
        state = build_static_bundle(out_json=args.out_json, out_report=args.out_report)
        print(
            f"[vol2-ed2] Built static baseline ({state.get('episode')}/{state.get('total_episodes')} episodes) -> {args.out_json}",
            flush=True,
        )
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
