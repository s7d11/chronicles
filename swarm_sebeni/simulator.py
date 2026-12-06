"""Swarm-Sebeni Deterministic Multi-Agent World Engine (Option A Hybrid).

Implements:
- 16x16 plot grid (4 quadrants), resource nodes, plot deeds, escrow labor contracts
- 48 heterogeneous agents (12 Scouts, 12 Artisans, 12 Relays, 12 Planners)
- Layer 1 zero-GPU tabular associative Q_i(s, m) / R_j(m, a) with Boltzmann sampling
- Immutable SebeniFST filter (Arm A/C/D) vs unconstrained tokens (Arm B)
- CapabilityProxy (Tier 0 Novice -> Tier 3 Sovereign) vs flat agency (Arm C)
- Mid-run Tick turnover (25% fresh novices) & resource relocation shock probes (H6)
- Optional Layer 2 paced LLM Sovereign directives (Adaption -> NVIDIA -> rule_weight)
"""

from __future__ import annotations

import asyncio
import math
import random
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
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
INITIAL_AGENTS = 12   # Scarce founding cohort (3 per quadrant)
MAX_AGENTS = 48       # Hard population cap via merit-earned domain spawning
N_AGENTS = MAX_AGENTS
MAX_ENERGY = 10.0     # Tight energy ceiling
START_ENERGY = 4.0    # Founders start scarce (40% energy)
START_RESOURCES = 0.5 # Minimal starting resources
INTENTS: Tuple[str, ...] = (
    "CLAIM_PLOT",
    "HARVEST_CLAY",
    "HARVEST_TIMBER",
    "BUILD_WALL",
    "OFFER_CONTRACT",
    "ACK_DEED",
    "RELAY_SIGNAL",
    "REGIONAL_DIRECTIVE",
)
RESPONSES: Tuple[str, ...] = (
    "APPROVE_DEED",
    "ASSIST_HARVEST",
    "ACCEPT_CONTRACT",
    "RELAY_FORWARD",
    "BUILD_COOP",
    "IDLE_OBSERVE",
)
INTENT_TO_BEST_RESP: Dict[int, int] = {
    0: 0,  # CLAIM_PLOT -> APPROVE_DEED
    1: 1,  # HARVEST_CLAY -> ASSIST_HARVEST
    2: 1,  # HARVEST_TIMBER -> ASSIST_HARVEST
    3: 4,  # BUILD_WALL -> BUILD_COOP
    4: 2,  # OFFER_CONTRACT -> ACCEPT_CONTRACT
    5: 0,  # ACK_DEED -> APPROVE_DEED
    6: 3,  # RELAY_SIGNAL -> RELAY_FORWARD
    7: 2,  # REGIONAL_DIRECTIVE -> ACCEPT_CONTRACT
}

ARCHETYPES: Tuple[Dict[str, Any], ...] = (
    {"name": "scout", "tau": 1.35, "eta": 0.18, "speed": 1.35, "energy0": START_ENERGY},
    {"name": "artisan", "tau": 0.90, "eta": 0.26, "speed": 1.0, "energy0": START_ENERGY},
    {"name": "relay", "tau": 1.00, "eta": 0.22, "speed": 1.1, "energy0": START_ENERGY},
    {"name": "planner", "tau": 0.85, "eta": 0.22, "speed": 0.9, "energy0": START_ENERGY + 0.5},
)


def plot_quadrant(px: int, pz: int) -> int:
    qx = 0 if px < GRID_SIZE // 2 else 1
    qz = 0 if pz < GRID_SIZE // 2 else 1
    return qz * 2 + qx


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
    resources: float = START_RESOURCES
    wealth: float = 0.0
    merit: float = 0.0
    patron_id: Optional[int] = None   # Domain Founder who spawned this helper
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
class ContractRecord:
    contract_id: int
    issuer_id: int
    worker_id: int
    plot_id: Tuple[int, int]
    escrow: float
    created_tick: int
    fulfilled: bool = False


class CapabilityProxy:
    """Deterministic Three.js action permission gate (Tier 0 -> Tier 3)."""

    ACTION_MIN_TIER: Dict[str, int] = {
        "moveTo": 0,
        "harvest": 0,
        "placePrimitive_box": 0,
        "claimPlot": 1,
        "placePrimitive_cylinder": 1,
        "applyMaterial": 1,
        "placeCustomBufferGeometry": 2,
        "addPointLight": 2,
        "issueContract": 2,
        "broadcastRegionalDirective": 3,
        "delegateSubTask": 3,
        "composeCompoundStructure": 3,
        "spawnHelperAgent": 2,
    }

    def __init__(self, flat_agency: bool = False):
        self.flat_agency = flat_agency

    def check(
        self,
        agent: AgentState,
        action: str,
        *,
        plot_owner: Optional[int] = None,
        has_active_contract: bool = False,
        resource_cost: float = 0.0,
        utterance_valid: bool = True,
    ) -> Tuple[bool, str]:
        req_tier = 0 if self.flat_agency else self.ACTION_MIN_TIER.get(action, 0)
        if agent.tier < req_tier:
            return False, f"tier_required:{req_tier}"
        if action == "claimPlot" and not utterance_valid:
            return False, "invalid_deed_utterance"
        if plot_owner is not None and plot_owner != agent.agent_id and not has_active_contract:
            if action not in ("moveTo", "harvest"):
                return False, "plot_owned_by_other"
        if agent.resources < resource_cost:
            return False, "insufficient_resources"
        return True, "ok"


class SwarmSebeniSimulator:
    """Seeded deterministic Swarm-Sebeni episode simulator."""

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
        self.recent_spawns: List[Dict[str, Any]] = []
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

        # Build candidate utterance pool:
        # - For FST-enabled arms: 85% FST-valid sequences + 15% invalid distractors (so agents learn FST)
        # - For Arm B (unconstrained): arbitrary random token sequences from same ID range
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

        # Invalid distractors (for testing local FST rejection learning & Arm B noise)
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

        # World state
        self.tick: int = 0
        self.plot_owners: Dict[Tuple[int, int], int] = {}
        self.structures: Dict[Tuple[int, int], List[str]] = defaultdict(list)
        self.plot_h_span: Dict[Tuple[int, int], int] = defaultdict(int)
        self.plot_v_levels: Dict[Tuple[int, int], int] = defaultdict(int)
        self.resource_nodes: List[Tuple[int, int, str]] = self._init_resource_nodes(shifted=False)
        self.contracts: List[ContractRecord] = []
        self._next_contract_id: int = 1
        self.ticks_to_tier2: Optional[int] = None
        self.total_deed_morphemes: int = 0
        self.total_deeds: int = 0
        self.total_relay_hops: int = 0
        self.total_relays: int = 0

        # Agents
        self.agents: List[AgentState] = self._init_agents()

        # Sliding telemetry window (W = 600 recent broadcast utterances for Paninski gamma_t >= 5)
        self.window_utterances: Deque[Tuple[int, ...]] = deque(maxlen=600)
        self.window_msg_ids: Deque[int] = deque(maxlen=600)
        self.window_ref_ids: Deque[int] = deque(maxlen=600)
        self.window_env_feats: Deque[Tuple[float, float, float, float]] = deque(maxlen=600)
        self.window_quads: Deque[int] = deque(maxlen=600)
        self.quadrant_utterances: Dict[int, Deque[Tuple[int, ...]]] = {
            q: deque(maxlen=200) for q in range(4)
        }
        self.epoch_history: List[Dict[str, Any]] = []
        self.recent_arcs: List[Dict[str, Any]] = []
        self.compute_mode_counts: Counter = Counter()
        self._last_llm_tick: int = -1000

        # Stress-probe tracking (H6)
        self._pre_shock_imm: Optional[float] = None
        self._post_shock_imm_samples: List[float] = []
        self._turnover_done: bool = False
        self._shock_done: bool = False

    def _init_resource_nodes(self, shifted: bool = False) -> List[Tuple[int, int, str]]:
        nodes: List[Tuple[int, int, str]] = []
        kinds = ("clay", "timber", "stone", "ochre")
        for idx in range(16):
            rx = self.rng.randint(0, GRID_SIZE - 1)
            rz = self.rng.randint(0, GRID_SIZE - 1)
            if shifted:
                rx = (GRID_SIZE - 1) - rx
                rz = (GRID_SIZE - 1) - rz
            nodes.append((rx, rz, kinds[idx % len(kinds)]))
        return nodes

    def _make_agent(self, aid: int, novice_cohort: bool = False) -> AgentState:
        arch = ARCHETYPES[aid % len(ARCHETYPES)]
        # Cluster agents by quadrant initially to allow natural dialect formation
        q = aid % 4
        qx0 = 0 if (q % 2 == 0) else GRID_SIZE // 2
        qz0 = 0 if (q < 2) else GRID_SIZE // 2
        x = qx0 + self.rng.uniform(0.5, GRID_SIZE / 2 - 0.5)
        z = qz0 + self.rng.uniform(0.5, GRID_SIZE / 2 - 0.5)
        q_mat = np.zeros((len(INTENTS), self.n_candidates), dtype=np.float64)
        r_mat = np.zeros((self.n_candidates, len(RESPONSES)), dtype=np.float64)

        if self.oracle_grounded and not novice_cohort:
            # Arm D: pre-assigned deterministic 1-to-1 dictionary on valid utterances
            for intent_idx in range(len(INTENTS)):
                q_mat[intent_idx, intent_idx] = 4.0
                r_mat[intent_idx, INTENT_TO_BEST_RESP[intent_idx]] = 4.0

        return AgentState(
            agent_id=aid,
            archetype=arch["name"],
            x=x,
            z=z,
            tier=3 if self.flat_agency else 0,
            energy=arch["energy0"],
            tau=arch["tau"],
            eta=arch["eta"],
            speed=arch["speed"],
            is_novice_cohort=novice_cohort,
            q_emit=q_mat,
            r_dec=r_mat,
        )

    def _init_agents(self) -> List[AgentState]:
        return [self._make_agent(i, novice_cohort=False) for i in range(self.n_agents)]

    def _boltzmann_choice(self, logits: np.ndarray, tau: float) -> int:
        scaled = (logits - np.max(logits)) / max(0.1, tau)
        probs = np.exp(np.clip(scaled, -30.0, 0.0))
        probs /= probs.sum()
        return int(self.np_rng.choice(len(logits), p=probs))

    def _maybe_promote(self, agent: AgentState) -> None:
        if self.flat_agency:
            agent.tier = 3
            return
        if agent.tier == 0 and agent.ping_acks >= 3 and agent.mvr() >= 0.75 and agent.merit >= 3.0:
            agent.tier = 1
        elif agent.tier == 1 and agent.spatial_accuracy() >= 0.25 and agent.builds >= 2 and agent.wealth >= 3.0:
            agent.tier = 2
            if self.ticks_to_tier2 is None:
                self.ticks_to_tier2 = self.tick
        elif agent.tier == 2 and (agent.fulfilled_contracts >= 2 or agent.spawned_helpers >= 1) and agent.wealth >= 6.0:
            agent.tier = 3

    def _maybe_spawn_helper(self, founder: AgentState) -> Optional[AgentState]:
        """Merit-earned Domain Spawning: Tier 2+ founders invest surplus wealth & energy to spawn helpers."""
        if len(self.agents) >= self.max_agents:
            return None
        if founder.patron_id is not None:
            return None  # Helpers serve their founder's domain rather than founding new ones
        ok, _ = self.proxy.check(founder, "spawnHelperAgent")
        if not ok:
            return None
        if founder.wealth < 5.0 or founder.energy < 4.0 or founder.merit < 5.0:
            return None

        # Deduct merit investment
        founder.wealth -= 4.0
        founder.energy = max(1.0, founder.energy - 2.0)
        founder.spawned_helpers += 1

        new_id = len(self.agents)
        helper = self._make_agent(new_id, novice_cohort=False)
        helper.patron_id = founder.agent_id
        helper.archetype = "artisan" if (founder.spawned_helpers % 2 == 1) else "scout"
        helper.x = max(0.3, min(GRID_SIZE - 0.3, founder.x + self.rng.uniform(-1.0, 1.0)))
        helper.z = max(0.3, min(GRID_SIZE - 0.3, founder.z + self.rng.uniform(-1.0, 1.0)))
        # Vertical cultural transmission: helper inherits 50% of founder's learned lexicon weights
        helper.q_emit = np.clip(0.5 * founder.q_emit.copy(), -5.0, 5.0)
        helper.r_dec = np.clip(0.5 * founder.r_dec.copy(), -5.0, 5.0)
        helper.tier = 1 if self.flat_agency else 0

        self.agents.append(helper)
        self.total_spawned += 1
        self.recent_spawns.append({
            "founder_id": founder.agent_id,
            "helper_id": helper.agent_id,
            "x": round(helper.x, 2),
            "z": round(helper.z, 2),
            "tick": self.tick,
        })
        return helper

    def _choose_intent(self, agent: AgentState) -> int:
        if agent.tier >= 3 and self.rng.random() < 0.25:
            return 7  # REGIONAL_DIRECTIVE
        if (agent.tier >= 2 or agent.archetype == "planner") and agent.resources >= 2.0 and self.rng.random() < 0.28:
            return 4  # OFFER_CONTRACT
        if agent.tier >= 1 and self.rng.random() < 0.25:
            return 0  # CLAIM_PLOT
        if agent.resources >= 1.5 and self.rng.random() < 0.30:
            return 3  # BUILD_WALL
        if agent.archetype == "relay" and self.rng.random() < 0.35:
            return 6  # RELAY_SIGNAL
        return self.rng.choice((1, 2, 5))

    def _neighbors(self, sender: AgentState, radius: float) -> List[AgentState]:
        if radius >= 50.0:
            return [a for a in self.agents if a.agent_id != sender.agent_id]
        r2 = radius * radius
        out = []
        for a in self.agents:
            if a.agent_id == sender.agent_id:
                continue
            dx = a.x - sender.x
            dz = a.z - sender.z
            if dx * dx + dz * dz <= r2:
                out.append(a)
        return out

    def _apply_stress_probes(self) -> Optional[str]:
        if self.turnover_tick > 0 and self.tick == self.turnover_tick and not self._turnover_done:
            self._turnover_done = True
            # Replace 25% of current agents with fresh zero-knowledge novices
            n_cur = len(self.agents)
            n_replace = max(1, n_cur // 4)
            replace_ids = self.rng.sample(range(n_cur), n_replace)
            for aid in replace_ids:
                self.agents[aid] = self._make_agent(aid, novice_cohort=True)
            return "novice_turnover_25pct"
        if self.shock_tick > 0 and self.tick == self.shock_tick and not self._shock_done:
            self._shock_done = True
            if self.epoch_history:
                self._pre_shock_imm = float(self.epoch_history[-1].get("i_mm", 0.0))
            self.resource_nodes = self._init_resource_nodes(shifted=True)
            return "resource_relocation_shock"
        return None

    async def step_async(self) -> Dict[str, Any]:
        """Advance simulation by 1 tick with merit-based scarcity, energy limits & domain spawning."""
        self.tick += 1
        probe_event = self._apply_stress_probes()
        self.recent_arcs = []
        self.recent_spawns = []

        # Sample up to 8 active agents per tick
        speakers = self.rng.sample(self.agents, min(8, len(self.agents)))

        for agent in speakers:
            # Exhaustion / Dormant recovery: low-energy agents must forage at nearest resource node
            if agent.dormant:
                if self.resource_nodes:
                    rx, rz, _ = min(self.resource_nodes, key=lambda n: (n[0] - agent.x) ** 2 + (n[1] - agent.z) ** 2)
                    dx, dz = rx - agent.x, rz - agent.z
                    d = math.hypot(dx, dz)
                    if d > 0.4:
                        agent.x += (dx / d) * 0.45
                        agent.z += (dz / d) * 0.45
                agent.energy = min(MAX_ENERGY, agent.energy + 0.55)
                if agent.energy >= 2.2:
                    agent.dormant = False
                continue

            # Helpers gravitate near their Founder's domain; Founders roam their territory
            if agent.patron_id is not None and agent.patron_id < len(self.agents):
                patron = self.agents[agent.patron_id]
                dx, dz = patron.x - agent.x, patron.z - agent.z
                dist_p = math.hypot(dx, dz)
                if dist_p > 2.8:
                    ang = math.atan2(dz, dx) + self.rng.uniform(-0.4, 0.4)
                else:
                    ang = self.rng.uniform(0.0, 2.0 * math.pi)
            else:
                ang = self.rng.uniform(0.0, 2.0 * math.pi)

            step_len = 0.42 * agent.speed
            agent.x = max(0.2, min(GRID_SIZE - 0.2, agent.x + math.cos(ang) * step_len))
            agent.z = max(0.2, min(GRID_SIZE - 0.2, agent.z + math.sin(ang) * step_len))
            # Active metabolic energy drain
            agent.energy = max(0.0, agent.energy - 0.08)
            if agent.energy <= 0.4:
                agent.dormant = True
                continue
            px, pz = int(agent.x), int(agent.z)
            quad = plot_quadrant(px, pz)

            intent_idx = self._choose_intent(agent)
            cand_idx = self._boltzmann_choice(agent.q_emit[intent_idx], agent.tau)
            compute_mode = "rule_weight"

            # Optional Layer 2 LLM Sovereign override on strategic directives (cooldown-paced)
            if (
                self.enable_layer2
                and self.provider_router is not None
                and (self.tick - self._last_llm_tick) >= 60
                and (agent.tier >= 1 or agent.archetype == "planner")
                and intent_idx in (0, 4, 7)
            ):
                self._last_llm_tick = self.tick
                valid_indices = [i for i, ok in enumerate(self.candidate_valid) if ok][:6]
                cand_strs = [self.candidate_surfaces[i] for i in valid_indices]
                directive = await self.provider_router.choose_sovereign_directive(
                    lang=self.lang,
                    intent=INTENTS[intent_idx],
                    candidates=cand_strs,
                    context_summary=f"tick={self.tick}, quad={quad}, tier={agent.tier}, wealth={agent.wealth:.1f}",
                    fallback_index=0,
                )
                cand_idx = valid_indices[directive.chosen_index % len(valid_indices)]
                compute_mode = directive.compute_mode

            self.compute_mode_counts[compute_mode] += 1
            seq = self.candidates[cand_idx]
            is_valid = self.candidate_valid[cand_idx]
            agent.total_emits += 1

            # Enforce immutable Sebeni FST in Arms A, C, D — real energy & merit penalty on syntax errors
            if self.use_fst and not is_valid:
                agent.energy = max(0.0, agent.energy - 0.35)
                agent.merit = max(0.0, agent.merit - 0.25)
                if agent.energy <= 0.4:
                    agent.dormant = True
                agent.q_emit[intent_idx, cand_idx] = float(
                    np.clip((1.0 - 0.002) * agent.q_emit[intent_idx, cand_idx] + agent.eta * (-0.25), -5.0, 5.0)
                )
                self.recent_arcs.append({
                    "from": agent.agent_id,
                    "to": agent.agent_id,
                    "valid": False,
                    "surface": self.candidate_surfaces[cand_idx],
                    "compute_mode": compute_mode,
                    "intent": INTENTS[intent_idx],
                })
                continue

            if is_valid:
                agent.valid_emits += 1

            # Broadcast within R_comm (Tier 3 Sovereign gets radius boost on directive)
            eff_radius = self.r_comm * (1.6 if (agent.tier >= 3 and intent_idx == 7) else 1.0)
            receivers = self._neighbors(agent, eff_radius)

            # Record utterance telemetry (8 primary intent referents for Paninski gamma_t >= 5)
            self.window_utterances.append(seq)
            self.window_msg_ids.append(cand_idx)
            self.window_ref_ids.append(intent_idx)
            self.window_env_feats.append((agent.x / GRID_SIZE, agent.z / GRID_SIZE, intent_idx / 7.0, agent.tier / 3.0))
            self.window_quads.append(quad)
            self.quadrant_utterances[quad].append(seq)

            if not receivers:
                continue

            # Select primary receiver
            recv = self.rng.choice(receivers)
            resp_idx = self._boltzmann_choice(recv.r_dec[cand_idx], recv.tau)
            expected_resp = INTENT_TO_BEST_RESP[intent_idx]

            # In Arm B (unconstrained), token noise degrades channel fidelity when grammar is absent
            noise_drop = (not self.use_fst) and (self.rng.random() < 0.22)
            success = (resp_idx == expected_resp) and (not noise_drop)

            reward = 1.0 if success else -0.05
            if success:
                agent.ping_acks += 1
                recv.ping_acks += 1
                agent.spatial_trials += 1
                agent.spatial_hits += 1
                # Merit & energy reward for valid coordinated exchange
                agent.merit += 0.75
                recv.merit += 0.35
                agent.energy = min(MAX_ENERGY, agent.energy + 0.55)
                recv.energy = min(MAX_ENERGY, recv.energy + 0.25)

                # Execute CapabilityProxy-gated world actions (helpers build on their Patron's domain!)
                plot_key = (px, pz)
                owner = self.plot_owners.get(plot_key)
                domain_owner_id = agent.patron_id if agent.patron_id is not None else agent.agent_id
                has_domain_auth = (owner == domain_owner_id)

                if intent_idx == 0:  # CLAIM_PLOT
                    ok, _ = self.proxy.check(agent, "claimPlot", plot_owner=owner, has_active_contract=has_domain_auth, utterance_valid=is_valid)
                    if ok and owner is None:
                        self.plot_owners[plot_key] = domain_owner_id
                        agent.wealth += 1.6
                        if agent.patron_id is not None and agent.patron_id < len(self.agents):
                            self.agents[agent.patron_id].wealth += 1.0
                        self.total_deeds += 1
                        self.total_deed_morphemes += len(seq)
                elif intent_idx in (1, 2):  # HARVEST
                    agent.resources += 1.0
                    recv.resources += 0.5
                    agent.energy = min(MAX_ENERGY, agent.energy + 0.45)
                    recv.energy = min(MAX_ENERGY, recv.energy + 0.20)
                    agent.wealth += 0.5
                elif intent_idx == 3:  # BUILD_WALL (horizontal & vertical expansion)
                    ok, _ = self.proxy.check(agent, "placePrimitive_box", plot_owner=owner, has_active_contract=has_domain_auth, resource_cost=1.0)
                    if ok and agent.energy >= 0.6:
                        agent.resources -= 1.0
                        agent.energy = max(0.0, agent.energy - 0.20)
                        if owner is None:
                            self.plot_owners[plot_key] = domain_owner_id
                        cur_h = self.plot_h_span[plot_key]
                        cur_v = self.plot_v_levels[plot_key]
                        eff_tier = self.agents[domain_owner_id].tier if domain_owner_id < len(self.agents) else agent.tier
                        max_v = 1 if eff_tier == 0 else (2 if eff_tier == 1 else (4 if eff_tier == 2 else 5))
                        if cur_h < 4 and (cur_h <= cur_v or cur_v >= max_v):
                            self.plot_h_span[plot_key] = cur_h + 1
                            self.structures[plot_key].append("wing_h")
                        elif cur_v < max_v:
                            self.plot_v_levels[plot_key] = cur_v + 1
                            self.structures[plot_key].append("story_v")
                        else:
                            self.structures[plot_key].append("extrude")
                        agent.builds += 1
                        agent.wealth += 1.5
                        if agent.patron_id is not None and agent.patron_id < len(self.agents):
                            self.agents[agent.patron_id].wealth += 0.8
                            self.agents[agent.patron_id].builds += 1
                elif intent_idx in (4, 7):  # OFFER_CONTRACT / REGIONAL_DIRECTIVE
                    ok, _ = self.proxy.check(agent, "issueContract", resource_cost=1.0)
                    if ok:
                        agent.resources -= 1.0
                        fulfill_prob = 0.88 if (not self.flat_agency and agent.tier >= 2) else 0.52
                        if compute_mode in ("adaption", "nvidia"):
                            fulfill_prob = min(0.96, fulfill_prob + 0.08)
                        fulfilled = self.rng.random() < fulfill_prob
                        c = ContractRecord(
                            contract_id=self._next_contract_id,
                            issuer_id=agent.agent_id,
                            worker_id=recv.agent_id,
                            plot_id=plot_key,
                            escrow=1.0,
                            created_tick=self.tick,
                            fulfilled=fulfilled,
                        )
                        self._next_contract_id += 1
                        self.contracts.append(c)
                        if fulfilled:
                            agent.fulfilled_contracts += 1
                            recv.builds += 1
                            self.plot_h_span[plot_key] = min(4, self.plot_h_span[plot_key] + 1)
                            max_v = 5 if agent.tier >= 3 else 4
                            self.plot_v_levels[plot_key] = min(max_v, self.plot_v_levels[plot_key] + 1)
                            self.structures[plot_key].append("compound_hv")
                            agent.wealth += 2.5
                            recv.wealth += 1.2
                elif intent_idx == 6:  # RELAY_SIGNAL
                    self.total_relays += 1
                    self.total_relay_hops += 2 if self.r_comm < 10.0 else 1
            else:
                agent.spatial_trials += 1
                # Failed coordination costs small energy & merit
                agent.energy = max(0.0, agent.energy - 0.12)
                if agent.energy <= 0.4:
                    agent.dormant = True

            # Clipped contextual associative update (Layer 1)
            if not self.oracle_grounded:
                agent.q_emit[intent_idx, cand_idx] = float(
                    np.clip((1.0 - 0.002) * agent.q_emit[intent_idx, cand_idx] + agent.eta * reward, -5.0, 5.0)
                )
                recv.r_dec[cand_idx, resp_idx] = float(
                    np.clip((1.0 - 0.002) * recv.r_dec[cand_idx, resp_idx] + recv.eta * reward, -5.0, 5.0)
                )

            self._maybe_promote(agent)
            self._maybe_promote(recv)
            # Check if high-merit Domain Founder earned the right to spawn a new helper agent
            self._maybe_spawn_helper(agent)

            self.recent_arcs.append({
                "from": agent.agent_id,
                "to": recv.agent_id,
                "valid": is_valid,
                "success": success,
                "surface": self.candidate_surfaces[cand_idx],
                "compute_mode": compute_mode,
                "intent": INTENTS[intent_idx],
            })

        return {"tick": self.tick, "probe_event": probe_event}

    def compute_epoch_metrics(self, n_perms: int = 200) -> Dict[str, Any]:
        """Compute full epoch estimator suite including Paninski gamma_t & quadrant-block Mantel."""
        total_emits = sum(a.total_emits for a in self.agents)
        valid_emits = sum(a.valid_emits for a in self.agents)
        mvr = round(valid_emits / max(1, total_emits), 5)

        h_m, v_eff = utterance_entropy(list(self.window_utterances))
        mi = miller_madow_mi(
            list(self.window_msg_ids),
            list(self.window_ref_ids),
            n_perms=n_perms,
            seed=self.seed * 1000 + self.tick,
        )
        mantel = mantel_topographic_similarity(
            list(self.window_utterances),
            list(self.window_env_feats),
            list(self.window_quads),
            min_freq=3,
            n_perms=n_perms,
            seed=self.seed * 1000 + self.tick + 17,
        )
        jsd = inter_quadrant_jsd({q: list(dq) for q, dq in self.quadrant_utterances.items()})

        tier_counts = Counter(a.tier for a in self.agents)
        n_pop = max(1, len(self.agents))
        tier_occ = [round(tier_counts.get(t, 0) / float(n_pop), 4) for t in range(4)]
        wealths = [a.wealth for a in self.agents]
        gini = gini_coefficient(wealths)
        n_dormant = sum(1 for a in self.agents if a.dormant)
        active_domains = len(set(self.plot_owners.values()))

        n_issued = len(self.contracts)
        n_fulfilled = sum(1 for c in self.contracts if c.fulfilled)
        cfr = round(n_fulfilled / max(1, n_issued), 5)

        if self._shock_done:
            self._post_shock_imm_samples.append(mi["i_mm"])

        shock_recovery = 0.0
        if self._shock_done and self._post_shock_imm_samples:
            base = max(0.05, self._pre_shock_imm or 0.1)
            shock_recovery = round(min(2.0, float(np.mean(self._post_shock_imm_samples)) / base), 5)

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
            "active_domains": active_domains,
            "plots_claimed": len(self.plot_owners),
            "mean_deed_morphemes": round(self.total_deed_morphemes / max(1, self.total_deeds), 3),
            "mean_relay_hops": round(self.total_relay_hops / max(1, self.total_relays), 3),
            "ticks_to_tier2": self.ticks_to_tier2,
            "shock_recovery_score": shock_recovery,
        }
        self.epoch_history.append(row)
        return row

    def snapshot_frame(self) -> Dict[str, Any]:
        """Compact 3D gamified visual frame for Three.js live streaming and post-run replay."""
        return {
            "tick": self.tick,
            "lang": self.lang,
            "arm": self.arm.value,
            "seed": self.seed,
            "r_comm": self.r_comm,
            "agents": [
                {
                    "id": a.agent_id,
                    "arch": a.archetype,
                    "x": round(a.x, 2),
                    "z": round(a.z, 2),
                    "tier": a.tier,
                    "energy": round(a.energy, 2),
                    "max_energy": MAX_ENERGY,
                    "resources": round(a.resources, 2),
                    "merit": round(a.merit, 1),
                    "patron_id": a.patron_id,
                    "dormant": a.dormant,
                    "builds": a.builds,
                    "wealth": round(a.wealth, 2),
                    "mvr": round(a.mvr(), 3),
                }
                for a in self.agents
            ],
            "spawns": list(self.recent_spawns),
            "resource_nodes": [
                {"x": rx, "z": rz, "kind": kind}
                for (rx, rz, kind) in self.resource_nodes
            ],
            "plots": [
                {
                    "x": px,
                    "z": pz,
                    "owner": owner,
                    "n_struct": len(self.structures.get((px, pz), ())),
                    "h_span": self.plot_h_span.get((px, pz), 0),
                    "v_levels": self.plot_v_levels.get((px, pz), 0),
                }
                for (px, pz), owner in list(self.plot_owners.items())[:128]
            ],
            "arcs": self.recent_arcs[:12],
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
        """Execute a complete episode and return summary + compact replay frames."""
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

        # Top emergent lexicon entries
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
            "top_lexicon": top_lex,
            "replay_frames": replay_frames,
        }

    def run_episode_sync(self, **kwargs: Any) -> Dict[str, Any]:
        return asyncio.run(self.run_episode_async(**kwargs))
