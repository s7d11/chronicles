"""Swarm-Sebeni Deterministic Multi-Era Civilization Society Engine.

Implements a 4-era Malian/Sahelian civilization society constrained strictly by
immutable mlsftwrs/sebeni morphotactic FSTs across 5 languages (bam, ful, mey, bmq, ses):

- Four Civilization Eras:
    Era 1: Foraging & Scouting (Nomadic bands)
    Era 2: Agrarian Settlement (Granaries, Wells, permanent city-state borders, demographic growth)
    Era 3: Guilds & Caravan Trade (Guildhalls, inter-city caravans, diplomatic treaties)
    Era 4: Civic Institutions & Governance (Civic Councils, Edicts, Oral Griot Archives)
- 4 Regional City-States (Koulikoro NW, Timbuktu NE, Sikasso SW, Djenné SE)
- 4-Resource Economy: Food, Water, Craft, Knowledge
- Inter-City Diplomacy: NEUTRAL, TRADE_PACT, ALLIANCE, RIVALRY
- Generational Cultural Transmission & Sahelian Drought Shock Probes (H6)
- 4 Ablation Arms:
    Arm A: Full FST + Tiered Civic Institutions
    Arm B: Unconstrained Control (FST disabled)
    Arm C: Flat-Agency Control (all tiers unlocked from Tick 0)
    Arm D: Oracle-Grounded Bound (pre-assigned FST dictionary)
- Optional Layer 2 paced LLM Civic Sovereign deliberation (Adaption -> NVIDIA -> rule_weight)
"""

from __future__ import annotations

import asyncio
import math
import random
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from enum import IntEnum
from pathlib import Path
from typing import Any, Callable, Deque, Dict, List, Optional, Sequence, Tuple

import numpy as np

from swarm_sebeni import AblationArm, SITE_DATA_DIR
from swarm_sebeni.grammar_compiler import SebeniFST
from swarm_sebeni.metrics import (
    gini_coefficient,
    inter_quadrant_jsd,
    mantel_topographic_similarity,
    miller_madow_mi,
    utterance_entropy,
)
from swarm_sebeni.providers import ProviderRouter

GRID_SIZE = 16
INITIAL_AGENTS = 12   # 3 founding nomads per regional band
MAX_AGENTS = 48       # Population ceiling via food/water surplus recruitment
N_AGENTS = MAX_AGENTS
MAX_ENERGY = 10.0
START_ENERGY = 5.0
START_RESOURCES = 1.0


class CivilizationEra(IntEnum):
    FORAGING = 1
    SETTLEMENT = 2
    GUILDS_TRADE = 3
    CIVIC_INSTITUTIONS = 4


ERA_LABELS: Dict[int, str] = {
    1: "Era I · Foraging",
    2: "Era II · Settlement",
    3: "Era III · Guilds & Trade",
    4: "Era IV · Civic Institutions",
}

CITY_SEEDS: Tuple[Dict[str, Any], ...] = (
    {"city_id": 0, "name": "Koulikoro", "region": "NW", "x": 4.0, "z": 4.0},
    {"city_id": 1, "name": "Timbuktu", "region": "NE", "x": 12.0, "z": 4.0},
    {"city_id": 2, "name": "Sikasso", "region": "SW", "x": 4.0, "z": 12.0},
    {"city_id": 3, "name": "Djenné", "region": "SE", "x": 12.0, "z": 12.0},
)

INTENTS: Tuple[str, ...] = (
    "FORAGE_FOOD",
    "DRAW_WATER",
    "FOUND_SETTLEMENT",
    "CRAFT_GOODS",
    "DISPATCH_CARAVAN",
    "PROPOSE_TREATY",
    "TRANSMIT_LORE",
    "ENACT_EDICT",
)
RESPONSES: Tuple[str, ...] = (
    "SHARE_HARVEST",
    "ASSIST_WELL",
    "RATIFY_CHARTER",
    "TRADE_GOODS",
    "SIGN_TREATY",
    "ARCHIVE_LORE",
)
INTENT_TO_BEST_RESP: Dict[int, int] = {
    0: 0,  # FORAGE_FOOD -> SHARE_HARVEST
    1: 1,  # DRAW_WATER -> ASSIST_WELL
    2: 2,  # FOUND_SETTLEMENT -> RATIFY_CHARTER
    3: 3,  # CRAFT_GOODS -> TRADE_GOODS
    4: 3,  # DISPATCH_CARAVAN -> TRADE_GOODS
    5: 4,  # PROPOSE_TREATY -> SIGN_TREATY
    6: 5,  # TRANSMIT_LORE -> ARCHIVE_LORE
    7: 2,  # ENACT_EDICT -> RATIFY_CHARTER
}

ARCHETYPES: Tuple[Dict[str, Any], ...] = (
    {"name": "forager", "tau": 1.30, "eta": 0.18, "speed": 1.25, "energy0": START_ENERGY},
    {"name": "artisan", "tau": 0.90, "eta": 0.25, "speed": 1.00, "energy0": START_ENERGY},
    {"name": "merchant", "tau": 1.00, "eta": 0.22, "speed": 1.15, "energy0": START_ENERGY},
    {"name": "griot", "tau": 0.85, "eta": 0.24, "speed": 0.95, "energy0": START_ENERGY + 0.5},
)


def plot_quadrant(px: int, pz: int) -> int:
    qx = 0 if px < GRID_SIZE // 2 else 1
    qz = 0 if pz < GRID_SIZE // 2 else 1
    return qz * 2 + qx


@dataclass
class CityState:
    city_id: int
    name: str
    region: str
    x: float
    z: float
    era: int = int(CivilizationEra.FORAGING)
    settled: bool = False
    radius: float = 1.6
    food: float = 3.0
    water: float = 3.0
    craft: float = 1.0
    knowledge: float = 0.5
    granaries: int = 0
    wells: int = 0
    guildhalls: int = 0
    councils: int = 0
    edicts: int = 0
    caravans_sent: int = 0
    treaties_active: int = 0
    famine_ticks: int = 0


@dataclass
class DiplomacyEdge:
    city_a: int
    city_b: int
    trust: float = 0.0
    status: str = "NEUTRAL"  # NEUTRAL | TRADE_PACT | ALLIANCE | RIVALRY
    caravans: int = 0
    treaties: int = 0


@dataclass
class AgentState:
    agent_id: int
    archetype: str
    x: float
    z: float
    tier: int
    energy: float
    tau: float
    eta: float
    speed: float
    city_id: int = 0
    resources: float = START_RESOURCES
    wealth: float = 0.0
    merit: float = 0.0
    patron_id: Optional[int] = None
    spawned_helpers: int = 0
    dormant: bool = False
    ping_acks: int = 0
    builds: int = 0
    fulfilled_contracts: int = 0
    valid_emits: int = 0
    total_emits: int = 0
    spatial_hits: int = 0
    spatial_trials: int = 0
    is_novice_cohort: bool = False
    q_emit: np.ndarray = field(default_factory=lambda: np.zeros((1, 1), dtype=np.float64))
    r_dec: np.ndarray = field(default_factory=lambda: np.zeros((1, 1), dtype=np.float64))

    def mvr(self) -> float:
        return self.valid_emits / max(1, self.total_emits)

    def spatial_accuracy(self) -> float:
        return self.spatial_hits / max(1, self.spatial_trials)


@dataclass
class TreatyRecord:
    treaty_id: int
    issuer_id: int
    partner_id: int
    from_city: int
    to_city: int
    kind: str  # "caravan" | "treaty"
    escrow: float
    created_tick: int
    fulfilled: bool = False


class CapabilityProxy:
    """Deterministic civic capability gate (Tier 0 Nomad -> Tier 3 Civic Sovereign)."""

    ACTION_MIN_TIER: Dict[str, int] = {
        "move": 0,
        "forage": 0,
        "drawWater": 0,
        "foundSettlement": 1,
        "buildGranary": 1,
        "craftGoods": 1,
        "dispatchCaravan": 2,
        "proposeTreaty": 2,
        "recruitCitizen": 2,
        "enactEdict": 3,
        "establishCouncil": 3,
        "coordinateAlliance": 3,
    }

    # Actions requiring a valid FST-verified civic utterance in FST-enabled arms
    FST_GATED_ACTIONS = frozenset({"foundSettlement", "proposeTreaty", "enactEdict"})

    def __init__(self, flat_agency: bool = False):
        self.flat_agency = flat_agency

    def check(
        self,
        agent: AgentState,
        action: str,
        *,
        resource_cost: float = 0.0,
        utterance_valid: bool = True,
    ) -> Tuple[bool, str]:
        req_tier = 0 if self.flat_agency else self.ACTION_MIN_TIER.get(action, 0)
        if agent.tier < req_tier:
            return False, f"tier_required:{req_tier}"
        if action in self.FST_GATED_ACTIONS and not utterance_valid:
            return False, "invalid_civic_utterance"
        if agent.resources < resource_cost:
            return False, "insufficient_resources"
        return True, "ok"


class SwarmSebeniSimulator:
    """Seeded deterministic Multi-Era Civilization Society simulator."""

    def __init__(
        self,
        *,
        lang: str,
        arm: AblationArm,
        seed: int,
        fst: Optional[SebeniFST] = None,
        r_comm: float = 3.5,
        n_agents: int = INITIAL_AGENTS,
        max_agents: int = MAX_AGENTS,
        turnover_tick: int = 0,
        shock_tick: int = 0,
        enable_layer2: bool = False,
        provider_router: Optional[ProviderRouter] = None,
        n_candidates: int = 24,
    ):
        self.lang = lang
        self.arm = arm
        self.seed = seed
        self.r_comm = float(r_comm)
        self.n_agents = n_agents
        self.max_agents = max(n_agents, max_agents)
        self.total_spawned: int = 0
        self.turnover_tick = int(turnover_tick)
        self.shock_tick = int(shock_tick)
        self.enable_layer2 = bool(enable_layer2)
        self.provider_router = provider_router

        self.fst = fst or SebeniFST.from_json(SITE_DATA_DIR / f"sebeni_grammar_{lang}.json")
        self.use_fst = arm != AblationArm.ARM_B
        self.flat_agency = arm == AblationArm.ARM_C
        self.oracle_grounded = arm == AblationArm.ARM_D
        self.proxy = CapabilityProxy(flat_agency=self.flat_agency)

        self.rng = random.Random(seed)
        self.np_rng = np.random.default_rng(seed)

        # Build candidate utterance pool (80% FST-valid + 20% invalid distractors)
        self.n_candidates = n_candidates
        self.candidates: List[Tuple[int, ...]] = []
        self.candidate_valid: List[bool] = []
        self.candidate_surfaces: List[str] = []
        all_ids = [int(m["id"]) for m in self.fst.morphemes]

        n_valid_pool = max(len(INTENTS), int(round(n_candidates * 0.8)))
        seen_seqs = set()
        while len(self.candidates) < n_valid_pool:
            seq = tuple(self.fst.sample_valid(self.rng, max_len=4))
            if seq not in seen_seqs:
                seen_seqs.add(seq)
                self.candidates.append(seq)
                self.candidate_valid.append(True)
                self.candidate_surfaces.append(self.fst.render_surface(seq))

        while len(self.candidates) < n_candidates:
            bad = tuple(self.rng.choice(all_ids) for _ in range(self.rng.randint(2, 5)))
            if bad in seen_seqs:
                continue
            is_val = self.fst.validate(bad)
            if not is_val or len(self.candidates) >= n_candidates - 1:
                seen_seqs.add(bad)
                self.candidates.append(bad)
                self.candidate_valid.append(is_val)
                self.candidate_surfaces.append(
                    self.fst.render_surface(bad) if is_val else f"*{bad[0]}_{bad[-1]}"
                )

        # Civilization state
        self.tick: int = 0
        self.cities: List[CityState] = [
            CityState(
                city_id=c["city_id"],
                name=c["name"],
                region=c["region"],
                x=float(c["x"]),
                z=float(c["z"]),
            )
            for c in CITY_SEEDS
        ]
        self.diplomacy: Dict[Tuple[int, int], DiplomacyEdge] = {}
        for i in range(4):
            for j in range(i + 1, 4):
                self.diplomacy[(i, j)] = DiplomacyEdge(city_a=i, city_b=j)

        self.resource_nodes: List[Tuple[int, int, str]] = self._init_resource_nodes(shifted=False)
        self.treaties: List[TreatyRecord] = []
        self._next_treaty_id: int = 1
        self.ticks_to_tier2: Optional[int] = None
        self.total_charter_morphemes: int = 0
        self.total_charters: int = 0
        self.total_caravan_hops: int = 0
        self.total_caravans: int = 0
        self.drought_active: bool = False

        # Historical Chronicle Log (persisted into compact snapshots)
        self.chronicle_log: List[Dict[str, Any]] = []
        self._pending_events: List[Dict[str, Any]] = []

        # Founding population
        self.agents: List[AgentState] = [self._make_agent(i) for i in range(self.n_agents)]

        # Sliding telemetry window (W = 600 recent broadcast utterances for Paninski gamma_t >= 5)
        self.window_utterances: Deque[Tuple[int, ...]] = deque(maxlen=600)
        self.window_msg_ids: Deque[int] = deque(maxlen=600)
        self.window_ref_ids: Deque[int] = deque(maxlen=600)
        self.window_env_feats: Deque[Tuple[float, float, float, float]] = deque(maxlen=600)
        self.window_quads: Deque[int] = deque(maxlen=600)
        self.quadrant_utterances: Dict[int, Deque[Tuple[int, ...]]] = {
            q: deque(maxlen=200) for q in range(4)
        }
        self.city_word_counts: Dict[int, Counter] = {q: Counter() for q in range(4)}
        self.epoch_history: List[Dict[str, Any]] = []
        self.recent_arcs: List[Dict[str, Any]] = []
        self.compute_mode_counts: Counter = Counter()
        self._last_llm_tick: int = -1000

        # Stress-probe tracking (H6)
        self._pre_shock_imm: Optional[float] = None
        self._post_shock_imm_samples: List[float] = []
        self._turnover_done: bool = False
        self._shock_done: bool = False

        self._record_event(
            "founding",
            "Four nomadic bands gather across Koulikoro, Timbuktu, Sikasso, and Djenné.",
        )

    def _record_event(self, kind: str, text: str, city_id: Optional[int] = None) -> None:
        ev = {"tick": self.tick, "kind": kind, "text": text}
        if city_id is not None:
            ev["city_id"] = city_id
        self.chronicle_log.append(ev)
        self._pending_events.append(ev)
        if len(self.chronicle_log) > 120:
            self.chronicle_log = self.chronicle_log[-120:]

    def _init_resource_nodes(self, shifted: bool = False) -> List[Tuple[int, int, str]]:
        nodes: List[Tuple[int, int, str]] = []
        kinds = ("millet", "water", "clay", "timber")
        for idx in range(16):
            rx = self.rng.randint(0, GRID_SIZE - 1)
            rz = self.rng.randint(0, GRID_SIZE - 1)
            if shifted:
                rx = (GRID_SIZE - 1) - rx
                rz = (GRID_SIZE - 1) - rz
            nodes.append((rx, rz, kinds[idx % len(kinds)]))
        return nodes

    def _make_agent(self, aid: int, city_id: Optional[int] = None, novice_cohort: bool = False) -> AgentState:
        arch = ARCHETYPES[aid % len(ARCHETYPES)]
        cid = (aid % 4) if city_id is None else city_id
        city = self.cities[cid]
        x = max(0.5, min(GRID_SIZE - 0.5, city.x + self.rng.uniform(-2.2, 2.2)))
        z = max(0.5, min(GRID_SIZE - 0.5, city.z + self.rng.uniform(-2.2, 2.2)))
        q_mat = np.zeros((len(INTENTS), self.n_candidates), dtype=np.float64)
        r_mat = np.zeros((self.n_candidates, len(RESPONSES)), dtype=np.float64)

        if self.oracle_grounded and not novice_cohort:
            for intent_idx in range(len(INTENTS)):
                q_mat[intent_idx, intent_idx] = 4.0
                r_mat[intent_idx, INTENT_TO_BEST_RESP[intent_idx]] = 4.0

        return AgentState(
            agent_id=aid,
            archetype=arch["name"],
            x=x,
            z=z,
            tier=3 if self.flat_agency else 0,
            energy=float(arch["energy0"]),
            tau=float(arch["tau"]),
            eta=float(arch["eta"]),
            speed=float(arch["speed"]),
            city_id=cid,
            is_novice_cohort=novice_cohort,
            q_emit=q_mat,
            r_dec=r_mat,
        )

    def _edge(self, c1: int, c2: int) -> DiplomacyEdge:
        a, b = (c1, c2) if c1 < c2 else (c2, c1)
        return self.diplomacy[(a, b)]

    def _update_diplomacy_status(self, edge: DiplomacyEdge) -> None:
        prev = edge.status
        if edge.trust >= 0.55 and edge.treaties >= 2:
            edge.status = "ALLIANCE"
        elif edge.trust >= 0.20 and edge.caravans >= 2:
            edge.status = "TRADE_PACT"
        elif edge.trust <= -0.25:
            edge.status = "RIVALRY"
        else:
            edge.status = "NEUTRAL"
        if edge.status != prev and edge.status in ("TRADE_PACT", "ALLIANCE", "RIVALRY"):
            ca = self.cities[edge.city_a].name
            cb = self.cities[edge.city_b].name
            label = edge.status.replace("_", " ").title()
            self._record_event("diplomacy", f"{ca} & {cb} entered {label}.")

    def _check_era_advancement(self, city: CityState) -> None:
        pop = sum(1 for a in self.agents if a.city_id == city.city_id and not a.dormant)
        active_links = sum(
            1
            for e in self.diplomacy.values()
            if (e.city_a == city.city_id or e.city_b == city.city_id)
            and e.status in ("TRADE_PACT", "ALLIANCE")
        )
        city.treaties_active = active_links

        if city.era == CivilizationEra.FORAGING and city.settled and city.granaries >= 1 and city.wells >= 1:
            city.era = int(CivilizationEra.SETTLEMENT)
            city.radius = 2.4
            self._record_event(
                "era",
                f"{city.name} entered Era II (Agrarian Settlement) with Granary & Well.",
                city_id=city.city_id,
            )
        elif (
            city.era == CivilizationEra.SETTLEMENT
            and pop >= 5
            and city.guildhalls >= 1
            and city.craft >= 4.0
        ):
            city.era = int(CivilizationEra.GUILDS_TRADE)
            city.radius = 3.1
            self._record_event(
                "era",
                f"{city.name} entered Era III (Guilds & Caravan Trade).",
                city_id=city.city_id,
            )
        elif (
            city.era == CivilizationEra.GUILDS_TRADE
            and city.councils >= 1
            and city.knowledge >= 5.0
            and active_links >= 1
        ):
            city.era = int(CivilizationEra.CIVIC_INSTITUTIONS)
            city.radius = 3.7
            self._record_event(
                "era",
                f"{city.name} entered Era IV (Civic Institutions & Griot Archives).",
                city_id=city.city_id,
            )

    def _softmax_sample(self, logits: np.ndarray, tau: float) -> int:
        scaled = logits / max(0.15, tau)
        scaled = scaled - np.max(scaled)
        probs = np.exp(scaled)
        total = float(np.sum(probs))
        if not math.isfinite(total) or total <= 0.0:
            return int(self.rng.randrange(len(logits)))
        probs /= total
        return int(self.np_rng.choice(len(logits), p=probs))

    def _update_tier(self, agent: AgentState) -> None:
        if self.flat_agency:
            agent.tier = 3
            return
        mvr = agent.mvr()
        old = agent.tier
        if agent.tier == 0 and agent.ping_acks >= 2 and (not self.use_fst or mvr >= 0.55):
            agent.tier = 1
        if agent.tier == 1 and agent.builds >= 2 and agent.merit >= 4.0 and (not self.use_fst or mvr >= 0.70):
            agent.tier = 2
            if self.ticks_to_tier2 is None:
                self.ticks_to_tier2 = self.tick
        if agent.tier == 2 and agent.fulfilled_contracts >= 2 and agent.merit >= 10.0 and (not self.use_fst or mvr >= 0.78):
            agent.tier = 3
        if agent.tier > old and agent.tier == 3:
            c = self.cities[agent.city_id]
            self._record_event(
                "sovereign",
                f"Citizen #{agent.agent_id} ({agent.archetype}) rose to Tier 3 Civic Sovereign in {c.name}.",
                city_id=c.city_id,
            )

    def _choose_intent(self, agent: AgentState) -> int:
        city = self.cities[agent.city_id]
        if city.food < 2.5:
            return 0  # FORAGE_FOOD
        if city.water < 2.5:
            return 1  # DRAW_WATER
        if not city.settled and agent.tier >= 1:
            return 2  # FOUND_SETTLEMENT
        if agent.tier >= 3 and self.rng.random() < 0.30:
            return 7  # ENACT_EDICT
        if agent.tier >= 2 and self.rng.random() < 0.35:
            return 5 if self.rng.random() < 0.5 else 4  # PROPOSE_TREATY / DISPATCH_CARAVAN
        if agent.archetype == "griot" and self.rng.random() < 0.45:
            return 6  # TRANSMIT_LORE
        if agent.archetype == "artisan" and self.rng.random() < 0.45:
            return 3  # CRAFT_GOODS
        return self.rng.randrange(len(INTENTS))

    def _find_listeners(self, sender: AgentState) -> List[AgentState]:
        listeners: List[AgentState] = []
        r2 = self.r_comm * self.r_comm
        for other in self.agents:
            if other.agent_id == sender.agent_id or other.dormant:
                continue
            dx = other.x - sender.x
            dz = other.z - sender.z
            if dx * dx + dz * dz <= r2:
                listeners.append(other)
        return listeners

    def _move_agent(self, agent: AgentState) -> None:
        if agent.dormant:
            return
        city = self.cities[agent.city_id]
        # Pull gently toward home city or nearest resource node
        tx, tz = city.x, city.z
        if self.resource_nodes and self.rng.random() < 0.45:
            rx, rz, _ = self.rng.choice(self.resource_nodes)
            tx, tz = float(rx), float(rz)
        dx = tx - agent.x
        dz = tz - agent.z
        dist = math.hypot(dx, dz)
        if dist > 0.2:
            step = min(agent.speed * 0.45, dist)
            agent.x = max(0.3, min(GRID_SIZE - 0.3, agent.x + (dx / dist) * step + self.rng.uniform(-0.25, 0.25)))
            agent.z = max(0.3, min(GRID_SIZE - 0.3, agent.z + (dz / dist) * step + self.rng.uniform(-0.25, 0.25)))

    def _apply_turnover_probe(self) -> Dict[str, Any]:
        """Tick turnover probe: replace 25% of elders with fresh novices (cultural transmission H6)."""
        n_replace = max(2, len(self.agents) // 4)
        idxs = self.rng.sample(range(len(self.agents)), n_replace)
        inherited_count = 0
        for idx in idxs:
            old_agent = self.agents[idx]
            cid = old_agent.city_id
            city = self.cities[cid]
            novice = self._make_agent(old_agent.agent_id, city_id=cid, novice_cohort=True)
            # Era IV Oral Griot Archives transfer partial institutional lexicon to novices
            if city.era >= CivilizationEra.CIVIC_INSTITUTIONS and city.knowledge >= 4.0:
                novice.q_emit = old_agent.q_emit * 0.35
                novice.r_dec = old_agent.r_dec * 0.35
                inherited_count += 1
            self.agents[idx] = novice
        self._turnover_done = True
        self._record_event(
            "turnover",
            f"Generational turnover: {n_replace} elders replaced by novices ({inherited_count} tutored by Griot Archives).",
        )
        return {"type": "turnover", "replaced": n_replace, "tutored": inherited_count}

    def _apply_drought_shock_probe(self) -> Dict[str, Any]:
        """Tick shock probe: Sahelian drought shifts fertile/water zones & strains stockpiles (H6)."""
        self.resource_nodes = self._init_resource_nodes(shifted=True)
        self.drought_active = True
        for city in self.cities:
            # Cities with Wells & Granaries lose less during drought
            buffer = min(0.5, 0.12 * (city.wells + city.granaries))
            city.food = max(0.5, city.food * (0.50 + buffer))
            city.water = max(0.5, city.water * (0.45 + buffer))
        if self.epoch_history:
            self._pre_shock_imm = float(self.epoch_history[-1].get("i_mm", 0.1))
        self._shock_done = True
        self._record_event(
            "drought",
            "Sahelian Drought struck: fertile/water zones shifted; cities rely on Granaries, Wells & Alliances.",
        )
        return {"type": "drought_shock", "shifted_nodes": len(self.resource_nodes)}

    def _city_upkeep_and_growth(self) -> None:
        """Periodic civilization upkeep: Food/Water consumption, famine recovery, and surplus growth."""
        for city in self.cities:
            citizens = [a for a in self.agents if a.city_id == city.city_id]
            active_citizens = [a for a in citizens if not a.dormant]
            demand = max(0.4, 0.08 * len(active_citizens))
            if city.food >= demand and city.water >= demand:
                city.food -= demand
                city.water -= demand
                for a in citizens:
                    a.energy = min(MAX_ENERGY, a.energy + 0.35)
                    if a.dormant and a.energy >= 2.5:
                        a.dormant = False
            else:
                city.famine_ticks += 1
                # Allied cities send emergency grain/water aid
                for other in self.cities:
                    if other.city_id == city.city_id:
                        continue
                    edge = self._edge(city.city_id, other.city_id)
                    if edge.status == "ALLIANCE" and other.food > 4.0 and other.water > 4.0:
                        other.food -= 1.0
                        other.water -= 1.0
                        city.food += 1.0
                        city.water += 1.0
                        edge.caravans += 1
                        break
                else:
                    for a in active_citizens:
                        a.energy = max(0.0, a.energy - 0.5)
                        if a.energy <= 0.5:
                            a.dormant = True

            # Surplus demographic growth (settled cities recruit new citizens)
            if (
                city.settled
                and len(self.agents) < self.max_agents
                and city.food >= 5.5
                and city.water >= 5.0
                and len(citizens) < 14
            ):
                city.food -= 2.5
                city.water -= 2.0
                new_id = len(self.agents)
                child = self._make_agent(new_id, city_id=city.city_id)
                # Inherit slight city lexicon bias if city has knowledge
                if active_citizens and city.knowledge >= 2.0:
                    mentor = max(active_citizens, key=lambda x: x.merit)
                    child.patron_id = mentor.agent_id
                    mentor.spawned_helpers += 1
                    child.q_emit = mentor.q_emit * 0.25
                self.agents.append(child)
                self.total_spawned += 1

            self._check_era_advancement(city)

    async def step_async(self) -> Dict[str, Any]:
        """Advance civilization simulation by one tick."""
        self.tick += 1
        probe_event: Optional[Dict[str, Any]] = None

        if self.turnover_tick > 0 and self.tick == self.turnover_tick and not self._turnover_done:
            probe_event = self._apply_turnover_probe()
        if self.shock_tick > 0 and self.tick == self.shock_tick and not self._shock_done:
            probe_event = self._apply_drought_shock_probe()

        if self.tick % 20 == 0:
            self._city_upkeep_and_growth()

        self.recent_arcs = []
        active_sample = [a for a in self.agents if not a.dormant]
        if not active_sample:
            # Emergency revival of founding citizens so civilization can recover
            for a in self.agents[:4]:
                a.dormant = False
                a.energy = 3.0
            active_sample = self.agents[:4]

        k_speakers = min(len(active_sample), 8)
        speakers = self.rng.sample(active_sample, k_speakers)

        for sender in speakers:
            self._move_agent(sender)
            intent_idx = self._choose_intent(sender)
            intent_name = INTENTS[intent_idx]
            city = self.cities[sender.city_id]

            # Choose utterance (Layer 2 LLM Sovereign override when eligible, else Layer 1 tabular)
            compute_mode = "rule_weight"
            if (
                self.enable_layer2
                and self.provider_router is not None
                and sender.tier >= 3
                and intent_idx in (5, 7)
                and (self.tick - self._last_llm_tick) >= 40
            ):
                self._last_llm_tick = self.tick
                top_k = np.argsort(sender.q_emit[intent_idx])[-6:][::-1]
                cand_list = [self.candidate_surfaces[int(i)] for i in top_k]
                decision = await self.provider_router.choose_sovereign_directive(
                    lang=self.lang,
                    intent=intent_name,
                    candidates=cand_list,
                    context_summary=(
                        f"tick={self.tick} city={city.name} era={city.era} "
                        f"food={city.food:.1f} water={city.water:.1f} drought={self.drought_active}"
                    ),
                    fallback_index=0,
                )
                msg_idx = int(top_k[decision.chosen_index % len(top_k)])
                compute_mode = decision.compute_mode
            else:
                msg_idx = self._softmax_sample(sender.q_emit[intent_idx], sender.tau)

            self.compute_mode_counts[compute_mode] += 1
            seq = self.candidates[msg_idx]
            surface = self.candidate_surfaces[msg_idx]
            is_valid = self.candidate_valid[msg_idx]

            sender.total_emits += 1
            if is_valid:
                sender.valid_emits += 1
                self.city_word_counts[city.city_id][surface] += 1

            # Record telemetry window
            self.window_utterances.append(seq)
            self.window_msg_ids.append(msg_idx)
            self.window_ref_ids.append(intent_idx)
            self.window_env_feats.append(
                (
                    sender.x / GRID_SIZE,
                    sender.z / GRID_SIZE,
                    float(city.era) / 4.0,
                    float(intent_idx) / max(1, len(INTENTS) - 1),
                )
            )
            self.window_quads.append(city.city_id)
            self.quadrant_utterances[city.city_id].append(seq)

            # Local FST morphotactic rejection in FST-enabled arms
            if self.use_fst and not is_valid:
                sender.q_emit[intent_idx, msg_idx] -= sender.eta * 0.65
                sender.energy = max(0.0, sender.energy - 0.15)
                continue

            listeners = self._find_listeners(sender)
            if not listeners:
                # Self-sustenance foraging/water when isolated
                if intent_idx == 0:
                    city.food = min(25.0, city.food + 0.35)
                elif intent_idx == 1:
                    city.water = min(25.0, city.water + 0.35)
                continue

            listener = self.rng.choice(listeners)
            resp_idx = self._softmax_sample(listener.r_dec[msg_idx], listener.tau)
            best_resp = INTENT_TO_BEST_RESP[intent_idx]
            comm_success = resp_idx == best_resp

            # Associative Q/R update
            reward = 1.0 if comm_success else -0.30
            sender.q_emit[intent_idx, msg_idx] += sender.eta * reward
            listener.r_dec[msg_idx, resp_idx] += listener.eta * reward
            sender.spatial_trials += 1
            if comm_success:
                sender.spatial_hits += 1
                sender.ping_acks += 1
                listener.ping_acks += 1
                sender.merit += 0.45
                sender.resources = min(15.0, sender.resources + 0.25)

                # Execute civilization world action
                self._apply_civilization_action(sender, listener, intent_idx, is_valid, len(seq))

            self._update_tier(sender)
            self._update_tier(listener)

            if len(self.recent_arcs) < 8:
                self.recent_arcs.append(
                    {
                        "from": sender.agent_id,
                        "to": listener.agent_id,
                        "from_city": sender.city_id,
                        "to_city": listener.city_id,
                        "valid": is_valid,
                        "success": comm_success,
                        "surface": surface,
                        "compute_mode": compute_mode,
                        "intent": intent_name,
                    }
                )

        return {"tick": self.tick, "probe_event": probe_event}

    def _apply_civilization_action(
        self,
        sender: AgentState,
        listener: AgentState,
        intent_idx: int,
        is_valid: bool,
        morpheme_len: int,
    ) -> None:
        city = self.cities[sender.city_id]
        drought_mult = 0.65 if self.drought_active else 1.0

        if intent_idx == 0:  # FORAGE_FOOD
            gain = 0.85 * drought_mult * (1.0 + 0.15 * city.granaries)
            city.food = min(30.0, city.food + gain)
            sender.wealth += 0.35
        elif intent_idx == 1:  # DRAW_WATER
            gain = 0.85 * drought_mult * (1.0 + 0.15 * city.wells)
            city.water = min(30.0, city.water + gain)
            sender.wealth += 0.35
        elif intent_idx == 2:  # FOUND_SETTLEMENT / GRANARY & WELL
            ok, _ = self.proxy.check(sender, "foundSettlement", resource_cost=0.4, utterance_valid=is_valid)
            if ok:
                sender.resources -= 0.4
                sender.builds += 1
                sender.merit += 1.0
                sender.wealth += 0.8
                self.total_charters += 1
                self.total_charter_morphemes += morpheme_len
                if not city.settled:
                    city.settled = True
                    city.granaries += 1
                    city.wells += 1
                    self._record_event("settlement", f"{city.name} founded a permanent settlement!", city_id=city.city_id)
                else:
                    if city.granaries <= city.wells:
                        city.granaries += 1
                    else:
                        city.wells += 1
        elif intent_idx == 3:  # CRAFT_GOODS / GUILDHALL
            ok, _ = self.proxy.check(sender, "craftGoods", resource_cost=0.3, utterance_valid=is_valid)
            if ok:
                sender.resources -= 0.3
                city.craft = min(30.0, city.craft + 0.9)
                sender.builds += 1
                sender.wealth += 0.6
                if city.settled and city.craft >= 3.0 and city.guildhalls < 4:
                    city.guildhalls += 1
        elif intent_idx in (4, 5):  # DISPATCH_CARAVAN / PROPOSE_TREATY
            action = "dispatchCaravan" if intent_idx == 4 else "proposeTreaty"
            ok, _ = self.proxy.check(sender, action, resource_cost=0.5, utterance_valid=is_valid)
            if ok:
                sender.resources -= 0.5
                target_city_id = listener.city_id if listener.city_id != sender.city_id else (sender.city_id + 1) % 4
                target_city = self.cities[target_city_id]
                edge = self._edge(sender.city_id, target_city_id)

                t_rec = TreatyRecord(
                    treaty_id=self._next_treaty_id,
                    issuer_id=sender.agent_id,
                    partner_id=listener.agent_id,
                    from_city=sender.city_id,
                    to_city=target_city_id,
                    kind="caravan" if intent_idx == 4 else "treaty",
                    escrow=0.5,
                    created_tick=self.tick,
                    fulfilled=False,
                )
                self._next_treaty_id += 1
                self.treaties.append(t_rec)

                # Fulfill if utterance valid (or unconstrained control with lower reliability)
                fulfill_prob = 0.90 if is_valid else 0.35
                if self.rng.random() < fulfill_prob:
                    t_rec.fulfilled = True
                    sender.fulfilled_contracts += 1
                    listener.fulfilled_contracts += 1
                    sender.merit += 1.2
                    sender.wealth += 1.1
                    listener.wealth += 0.7
                    if intent_idx == 4:
                        edge.caravans += 1
                        edge.trust = min(1.0, edge.trust + 0.12)
                        city.caravans_sent += 1
                        city.craft = max(0.0, city.craft - 0.3)
                        target_city.craft = min(30.0, target_city.craft + 0.4)
                        city.food = min(30.0, city.food + 0.5)
                        self.total_caravans += 1
                        self.total_caravan_hops += 2
                    else:
                        edge.treaties += 1
                        edge.trust = min(1.0, edge.trust + 0.22)
                        city.knowledge = min(30.0, city.knowledge + 0.5)
                        target_city.knowledge = min(30.0, target_city.knowledge + 0.4)
                else:
                    edge.trust = max(-1.0, edge.trust - 0.18)
                self._update_diplomacy_status(edge)
        elif intent_idx == 6:  # TRANSMIT_LORE (Griot oral tradition)
            city.knowledge = min(30.0, city.knowledge + 0.65)
            sender.merit += 0.5
            listener.merit += 0.3
            # Mild lexical alignment from elder to listener
            if sender.merit > listener.merit:
                listener.q_emit = 0.92 * listener.q_emit + 0.08 * sender.q_emit
        elif intent_idx == 7:  # ENACT_EDICT / CIVIC COUNCIL
            ok, _ = self.proxy.check(sender, "enactEdict", resource_cost=0.6, utterance_valid=is_valid)
            if ok:
                sender.resources -= 0.6
                city.edicts += 1
                city.knowledge = min(30.0, city.knowledge + 0.8)
                if city.councils < 3:
                    city.councils += 1
                sender.merit += 1.5
                sender.wealth += 1.0
                if city.edicts in (1, 5):
                    self._record_event(
                        "edict",
                        f"Civic Sovereign #{sender.agent_id} enacted Edict #{city.edicts} in {city.name}.",
                        city_id=city.city_id,
                    )

    def compute_epoch_metrics(self, n_perms: int = 100) -> Dict[str, Any]:
        """Compute full information-theoretic, spatial dialect, and civilization telemetry."""
        total_emits = sum(a.total_emits for a in self.agents)
        valid_emits = sum(a.valid_emits for a in self.agents)
        mvr = round(valid_emits / max(1, total_emits), 5)

        h_m, v_eff = utterance_entropy(list(self.window_msg_ids))
        mi = miller_madow_mi(
            list(self.window_msg_ids),
            list(self.window_ref_ids),
            n_perms=n_perms,
            seed=self.seed + self.tick,
        )
        mantel = mantel_topographic_similarity(
            list(self.window_utterances),
            list(self.window_env_feats),
            list(self.window_quads),
            n_perms=n_perms,
            seed=self.seed + self.tick + 17,
        )
        jsd = inter_quadrant_jsd({q: list(dq) for q, dq in self.quadrant_utterances.items()})
        gini = gini_coefficient([a.wealth for a in self.agents])

        n_issued = len(self.treaties)
        n_fulfilled = sum(1 for t in self.treaties if t.fulfilled)
        cfr = round(n_fulfilled / max(1, n_issued), 5) if n_issued > 0 else 0.0

        tier_counts = [0, 0, 0, 0]
        for a in self.agents:
            tier_counts[min(3, max(0, a.tier))] += 1
        tier_occ = [round(c / max(1, len(self.agents)), 4) for c in tier_counts]
        n_dormant = sum(1 for a in self.agents if a.dormant)

        if self._shock_done:
            self._post_shock_imm_samples.append(mi["i_mm"])

        shock_recovery = 0.0
        if self._shock_done and self._post_shock_imm_samples:
            base = max(0.05, self._pre_shock_imm or 0.1)
            shock_recovery = round(min(2.0, float(np.mean(self._post_shock_imm_samples)) / base), 5)

        max_era = max(c.era for c in self.cities)
        mean_era = round(sum(c.era for c in self.cities) / 4.0, 3)
        cities_settled = sum(1 for c in self.cities if c.settled)
        treaties_signed = sum(e.treaties for e in self.diplomacy.values())
        caravans_completed = sum(e.caravans for e in self.diplomacy.values())
        alliances_active = sum(1 for e in self.diplomacy.values() if e.status == "ALLIANCE")
        edicts_enacted = sum(c.edicts for c in self.cities)
        food_security = round(
            sum(min(1.0, (c.food + c.water) / 12.0) for c in self.cities) / 4.0, 4
        )
        knowledge_total = round(sum(c.knowledge for c in self.cities), 2)

        row = {
            "tick": self.tick,
            "mvr": mvr,
            "h_m": h_m,
            "v_eff": v_eff,
            "i_mm": mi["i_mm"],
            "gamma_t": mi["gamma_t"],
            "undersampled": mi["undersampled"],
            "mi_p_value": mi["p_value"],
            "rho_top": mantel["rho_top"],
            "mantel_p_unrestricted": mantel["p_unrestricted"],
            "mantel_p_quadrant_block": mantel["p_quadrant_block"],
            "mean_d_js": jsd["mean_d_js"],
            "gini": gini,
            "cfr": cfr,
            "contracts_issued": n_issued,
            "contracts_fulfilled": n_fulfilled,
            "tier_occupancy": tier_occ,
            "population": len(self.agents),
            "spawned_helpers": self.total_spawned,
            "dormant_agents": n_dormant,
            "max_era_reached": max_era,
            "mean_city_era": mean_era,
            "cities_settled": cities_settled,
            "treaties_signed": treaties_signed,
            "caravans_completed": caravans_completed,
            "alliances_active": alliances_active,
            "edicts_enacted": edicts_enacted,
            "food_security_index": food_security,
            "knowledge_total": knowledge_total,
            "mean_deed_morphemes": round(self.total_charter_morphemes / max(1, self.total_charters), 3),
            "mean_relay_hops": round(self.total_caravan_hops / max(1, self.total_caravans), 3),
            "ticks_to_tier2": self.ticks_to_tier2,
            "shock_recovery_score": shock_recovery,
        }
        self.epoch_history.append(row)
        return row

    def snapshot_frame(self) -> Dict[str, Any]:
        """Compact ~2 KB historical civilization snapshot for 2D Parchment Atlas replay."""
        events_out = list(self._pending_events[-6:])
        self._pending_events.clear()

        cities_out = []
        for c in self.cities:
            pop = sum(1 for a in self.agents if a.city_id == c.city_id and not a.dormant)
            top_w = self.city_word_counts[c.city_id].most_common(1)
            cities_out.append(
                {
                    "id": c.city_id,
                    "name": c.name,
                    "region": c.region,
                    "x": c.x,
                    "z": c.z,
                    "era": c.era,
                    "era_label": ERA_LABELS.get(c.era, f"Era {c.era}"),
                    "settled": c.settled,
                    "radius": round(c.radius, 2),
                    "pop": pop,
                    "food": round(c.food, 1),
                    "water": round(c.water, 1),
                    "craft": round(c.craft, 1),
                    "knowledge": round(c.knowledge, 1),
                    "granaries": c.granaries,
                    "wells": c.wells,
                    "guildhalls": c.guildhalls,
                    "councils": c.councils,
                    "edicts": c.edicts,
                    "top_word": top_w[0][0] if top_w else "—",
                }
            )

        relations_out = [
            {
                "a": e.city_a,
                "b": e.city_b,
                "status": e.status,
                "trust": round(e.trust, 2),
                "caravans": e.caravans,
                "treaties": e.treaties,
            }
            for e in self.diplomacy.values()
        ]

        return {
            "tick": self.tick,
            "lang": self.lang,
            "arm": self.arm.value,
            "seed": self.seed,
            "r_comm": self.r_comm,
            "drought_active": self.drought_active,
            "cities": cities_out,
            "relations": relations_out,
            "chronicle_events": events_out,
            "arcs": self.recent_arcs[:6],
            "metrics": self.epoch_history[-1] if self.epoch_history else None,
            "compute_modes": dict(self.compute_mode_counts),
        }

    async def run_episode_async(
        self,
        *,
        total_ticks: int,
        epoch_interval: int = 50,
        frame_interval: int = 100,
        n_perms_final: int = 1000,
        n_perms_epoch: int = 100,
        on_frame: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> Dict[str, Any]:
        """Execute a complete civilization episode and return summary + compact chronicle snapshots."""
        replay_frames: List[Dict[str, Any]] = []
        for _ in range(total_ticks):
            step_info = await self.step_async()
            is_final = self.tick == total_ticks
            if self.tick % 25 == 0:
                await asyncio.sleep(0)
            if self.tick % epoch_interval == 0 or is_final:
                await asyncio.to_thread(
                    self.compute_epoch_metrics,
                    n_perms=n_perms_final if is_final else n_perms_epoch,
                )
            if self.tick % frame_interval == 0 or is_final or step_info.get("probe_event"):
                frame = self.snapshot_frame()
                if step_info.get("probe_event"):
                    frame["probe_event"] = step_info["probe_event"]
                replay_frames.append(frame)
                if on_frame is not None:
                    on_frame(frame)

        top_lex = [
            {
                "surface": self.candidate_surfaces[idx],
                "count": cnt,
                "valid": self.candidate_valid[idx],
            }
            for idx, cnt in Counter(self.window_msg_ids).most_common(12)
        ]

        return {
            "lang": self.lang,
            "arm": self.arm.value,
            "seed": self.seed,
            "r_comm": self.r_comm,
            "total_ticks": total_ticks,
            "fst_checksum": self.fst.checksum_sha256,
            "branching_factor": self.fst.branching_factor,
            "compute_modes": dict(self.compute_mode_counts),
            "final_metrics": self.epoch_history[-1] if self.epoch_history else {},
            "epoch_history": self.epoch_history,
            "chronicle_log": self.chronicle_log,
            "top_lexicon": top_lex,
            "replay_frames": replay_frames,
        }

    def run_episode_sync(self, **kwargs: Any) -> Dict[str, Any]:
        return asyncio.run(self.run_episode_async(**kwargs))
