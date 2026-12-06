# Swarm-Sebeni: Morphotactically-Constrained Multi-Agent Simulation & Emergent Semantics Investigation

> **Status**: Research Specification & Engineering RFC (Phase 0 — Pre-Implementation Blueprint for future *The Sebeni Chronicle · Vol. I, Edition No. 7*)
> **Morphotactic Source**: [`mlsftwrs/sebeni`](https://github.com/mlsftwrs/sebeni) (RobotsMali / `mlsftwrs`, package `beni`, strictly read-only)
> **Backend Runtime**: Persistent **Railway** Python container (FastAPI + WebSocket/SSE) · **Adaption Labs** primary + **NVIDIA Build** rate-limit fallback · Zero Vercel, zero Cloud Run, zero Vertex/Gemini
> **Frontend Runtime**: Zero-build ES Modules (`Three.js`, Light Newsprint default + Evening Edition toggle, static-first GitHub Pages replay + opt-in live Railway stream)
> **Comparative Language Triad**: `bam` (Bambara · Manding) · `ful` (Maasina Fulfulde · Atlantic) · `mey` (Hassaniya Arabic · Semitic/Afroasiatic)

---

## 1. Executive Summary

**Swarm-Sebeni** is a controlled, browser-observable multi-agent investigation exploring whether **functional semantics, referential lexicons, spatial dialects, and hierarchical labor economies** can emerge organically inside a heterogeneous swarm when inter-agent communication is strictly constrained by an **immutable morphotactic grammar**.

Grounded directly in **[`mlsftwrs/sebeni`](https://github.com/mlsftwrs/sebeni)** (*Self-aware morphotactics generation for extremely low-resource Manding languages*), Swarm-Sebeni separates **structural validity** from **semantic utility**:

1. **Fixed Morphotactic Structure**: Every utterance must pass a deterministic finite-state morphotactic filter compiled directly from `mlsftwrs/sebeni`'s `beni/data/baselines/<lang>/` grammars and dictionaries (`DabaX(strict_parse=True)` parity). Invalid utterances are rejected locally before broadcast with an energy penalty.
2. **Ungrounded Semantics**: No dictionary glosses or pre-assigned action bindings are given to baseline agents. Agents must discover stable mappings between valid morphological sequences and spatial coordinates, resource primitives, deeds, and contracts solely through environmental and social feedback.
3. **Environmental Agency & Tiered Capability Gating**: Communicative precision is gamified directly through the Three.js world. Validated exchanges unlock progressively richer Three.js world-building APIs (**Tier 0: Novice** → **Tier 1: Artisan** → **Tier 2: Architect** → **Tier 3: Sovereign**), allowing competent agents to claim land, construct multi-part infrastructure, and hire lower-tier agents via delegated contracts.
4. **3-Language Typological Comparative Study**: Rather than testing a single grammar, the investigation contrasts three typologically distinct Malian languages shipped in `mlsftwrs/sebeni`—**Bambara (`bam`)**, **Maasina Fulfulde (`ful`)**, and **Hassaniya Arabic (`mey`)**—under identical spatial seeds and ablation controls.

---

## 2. Research Questions & Falsifiable Hypotheses

**Primary Research Question**:
> When heterogeneous autonomous agents communicate exclusively through an immutable morphotactic constraint matrix compiled from `mlsftwrs/sebeni`—with ungrounded semantics and capability-gated Three.js agency—do stable referential lexicons, localized dialects, and hierarchical labor divisions emerge without the entropy collapse or drift common in unconstrained MARL communication?

| ID | Hypothesis | Primary Quantitative Metrics | Falsification / Confirmation Criterion |
| :--- | :--- | :--- | :--- |
| **H1 (Anti-Drift Structural Stability)** | Enforcing an immutable `mlsftwrs/sebeni` morphotactic FST prevents utterance entropy collapse and noise drift compared to unconstrained symbol emission. | Morphotactic Validity Rate (`MVR`), Utterance Shannon Entropy $H(M)$, Effective Vocabulary Size $\|V_{\text{eff}}\|$ over $T$ ticks. | Arm A sustains $100\%$ transmitted validity and bounded $H(M)$ while Arm B drifts into high-entropy noise or single-token collapse ($p < 0.01$, Mann-Whitney U across $n \ge 10$ seeds). |
| **H2 (Emergent Semantic Grounding)** | Ungrounded, syntactically valid morpheme sequences acquire measurable referential meaning tied to plots, resources, and Three.js actions. | Referential Mutual Information $I(M; R)$ and Topographic Similarity $\rho_{\text{top}}$ (Mantel correlation between morpheme edit distance and action/spatial distance). | $I(M; R)$ rises over epochs and exceeds permutation-null $99\%$ CI; $\rho_{\text{top}} > 0.25$ with Benjamini-Hochberg $q_{\text{BH}} < 0.05$. |
| **H3 (Capability-Gated Social Hierarchy)** | Gating Three.js constructors (`Tier 0` → `Tier 3`) behind communicative competence induces division of labor and delegated contracting. | Contract Fulfillment Rate (`CFR`), Tier Distribution, and Plot/Wealth Gini Coefficient vs. Flat-Agency Control (Arm C). | Arm A produces significantly higher delegation rate and role specialization than Arm C ($p < 0.05$, Mann-Whitney U). |
| **H4 (Spatial Attenuation & Dialect Formation)** | Finite broadcast radius $R_{\text{comm}}$ and line-of-sight constraints produce localized geographic dialects and multi-hop relay chains. | Inter-quadrant Jensen-Shannon Divergence $D_{\text{JS}}(P_i \| P_j)$ and Mean Relay Hop Count. | $D_{\text{JS}}$ correlates positively with inter-quadrant Euclidean distance ($r > 0.3$) and collapses when $R_{\text{comm}} \to \infty$. |
| **H5 (Morphological Typology Sensitivity)** | Morphological structure across `bam`, `ful`, and `mey` measurably alters convergence speed, syntax rejection rate, and lexicon compositionality. | Ticks-to-Tier-2 convergence, mean morphemes per successful deed, local rejection rate, and $\rho_{\text{top}}$ across languages. | Statistically significant cross-language effect under identical spatial seeds (one-way ANOVA $F$-test, $p < 0.05$), especially between size-matched `ful` and `mey`. |

---

## 3. Experimental Design: 4-Arm Ablations & 3-Language Typological Triad

### 3.1 Controlled 4-Arm Factorial Ablation Matrix

Every language in the study is evaluated across four controlled arms under identical deterministic spatial seeds ($n = 10$ seeds per arm × language for offline statistical sweeps, plus live Railway showcase sessions):

| Arm | `mlsftwrs/sebeni` Morphotactic FST | Semantic Grounding | Three.js Capability Gating | Scientific Role |
| :--- | :--- | :--- | :--- | :--- |
| **Arm A (Full Swarm-Sebeni)** | **Enabled** (immutable FST + `DabaX` parity) | **Ungrounded** (emergent via reward) | **Tiered** (`Tier 0` → `Tier 3`) | Primary experimental condition |
| **Arm B (Unconstrained Control)** | **Disabled** (free token sequences) | **Ungrounded** (emergent via reward) | **Tiered** (`Tier 0` → `Tier 3`) | Isolates `H1` & `H2` (impact of fixed grammar) |
| **Arm C (Flat-Agency Control)** | **Enabled** (immutable FST) | **Ungrounded** (emergent via reward) | **Flat** (all Three.js APIs unlocked at $t=0$) | Isolates `H3` (impact of capability gating) |
| **Arm D (Oracle-Grounded Bound)** | **Enabled** (immutable FST) | **Pre-assigned** fixed dictionary bindings | **Tiered** (`Tier 0` → `Tier 3`) | Efficiency upper bound for `H2` convergence |

### 3.2 Three-Language Comparative Triad (`bam` vs. `ful` vs. `mey`)

Verified directly against [`mlsftwrs/sebeni/beni/data/baselines/`](https://github.com/mlsftwrs/sebeni/tree/main/beni/data/baselines):

| Code | Language & Family | `baseline.dict` | `baseline.gram` | Morphological Profile | Experimental Role |
| :--- | :--- | ---: | ---: | :--- | :--- |
| **`bam`** | **Bambara** *(Manding · Niger-Congo)* | `2.63 MB` | `25.7 KB` | Isolating / lightly agglutinative; analytic TAM particles and compact stems. | Dense Manding anchor; low affix branching baseline. |
| **`ful`** | **Maasina Fulfulde** *(Atlantic · Niger-Congo)* | `372 KB` | `7.5 KB` | Rich **suffixal noun-class** system (~20+ classes) + initial consonant mutation. | Tests whether noun-class suffixes organically align with Three.js entity classes (plots, resources, structures). |
| **`mey`** | **Hassaniya Arabic** *(Semitic · Afroasiatic)* | `359 KB` | `6.2 KB` | **Root-and-pattern / templatic** Semitic morphology + article assimilation (`al-`) & clitic pronouns. | **Size-controlled typological counterpart to `ful`** (~360 KB dict / ~6–7 KB gram), contrasting Semitic prefix/templatic structure against Atlantic noun-class suffixes. |

*Scaling Note*: Compiling all three baselines offline takes `< 3 seconds` (`~200–300 KB` per compiled FST JSON). Only the active language's FST is loaded into memory at runtime. Running 3 languages × 4 arms × 10 seeds = 120 headless runs completes in minutes under the Hybrid associative engine (Section 4.2).

---

## 4. Core Architectural Pillars

### 4.1 The Immutable Morphotactic Protocol (`mlsftwrs/sebeni` Bridge)

Rather than hand-writing ad-hoc toy grammars, Swarm-Sebeni compiles immutable transition matrices directly from `mlsftwrs/sebeni`:

- **Read-Only Source**: Reads `beni/data/baselines/<lang>/baseline.gram` and `baseline.dict` from `mlsftwrs/sebeni` (never modifying `/home/seb/sebenx/sebeni/`).
- **Compiled Browser/Server Artifact (`sebeni_grammar_<lang>.json`)**:
  ```json
  {
    "lang": "bam",
    "source_repo": "https://github.com/mlsftwrs/sebeni",
    "checksum_sha256": "<immutable-hash>",
    "slots": ["PREF", "STEM", "SUFF", "PART"],
    "morphemes": [
      { "id": 0, "form": "ka", "slot": "PART", "pos": "pm", "class_id": "tam" }
    ],
    "transitions": {
      "START": ["PREF", "STEM", "PART"],
      "PREF": ["STEM"],
      "STEM": ["SUFF", "PART", "END"],
      "SUFF": ["SUFF", "END"],
      "PART": ["STEM", "END"]
    },
    "max_morphemes_per_utterance": 6
  }
  ```
- **Deterministic Local Enforcement**: Before any message enters the spatial broadcast channel, `validateUtterance(morphemeIds, grammar)` checks transition legality in `< 0.1 ms` ($O(L)$ where $L \le 6$). Invalid sequences are dropped immediately at the emitter node and incur an energy penalty $-\Delta E_{\text{syntax}}$, ensuring **100% of broadcast traffic is morphotactically valid** in Arms A, C, and D.
- **Server-Side `DabaX` Parity Audit**: The Python test suite and Railway backend periodically verify compiled FST accept/reject decisions against `DabaX(strict_parse=True)` from `mlsftwrs/sebeni/beni/core/morphotactic/dabax.py`.

### 4.2 Hybrid Agent Intelligence Architecture (Option A: Zero-GPU Associative + Paced Remote LLM)

To achieve both **scientific rigor on ungrounded emergence** and **rate-limit-resilient 60 FPS interactivity** without any local GPU or local LLM weights, Swarm-Sebeni uses a two-layer **Hybrid** architecture:

```mermaid
flowchart LR
    subgraph Fast["Layer 1: Zero-GPU Tabular Associative Swarm (1-2 Hz, $0 API)"]
        S["Local Perception State s\n(plot, resource, tier, neighbors)"] --> Q["Emitter Table Q_i(s, m)\n(contextual bandit floats)"]
        Q --> FST["mlsftwrs/sebeni FST\n(< 0.1 ms deterministic)"]
        FST -->|Invalid| PEN["Drop + Energy Penalty"]
        FST -->|Valid| BC["Spatial Broadcast (R_comm)"]
        BC --> R["Receiver Table R_j(m, a)\n(Hebbian update on success)"]
    end

    subgraph Strategic["Layer 2: Paced Remote LLM Sovereigns (Railway Token Bucket)"]
        T23["Tier 2-3 Events\n(Contracts, Disputes, Directives)"] --> RT["Rate-Limit Router"]
        RT -->|"Primary (paced)"| ADP["Adaption Labs API\n(gemma-4-26b/31b, glm-5.3-flash, deepseek-v4-flash)"]
        RT -->|"429 / 5xx Fallback"| NIM["NVIDIA Build NIM\n(nemotron-3.5-lightning-30b / super-vl-120b)"]
        RT -->|"Both Throttled"| RW["Seamless Fallback to Layer 1"]
        ADP --> FST
        NIM --> FST
    end
```

1. **Layer 1 — Zero-GPU Associative Rule-Weight Agents (30–100 Agents, `1–2 Hz`)**:
   - **No local neural weights or GPU required**: each agent stores only two compact float tables (`< 16 KB` RAM per agent) updated in `< 0.05 ms` on plain CPU:
     - **Emitter Policy $Q_i(s, m)$**: selects a candidate morpheme sequence $m$ given discrete local state/goal $s$ via temperature-controlled Boltzmann sampling:
       $$P_i(m \mid s) = \frac{\exp(Q_i(s, m) / \tau_i)}{\sum_{m'} \exp(Q_i(s, m') / \tau_i)}$$
     - **Receiver Decoder $R_j(m, a)$**: maps received valid sequence $m$ to environmental action $a$ (acknowledge, trade, harvest at target, build primitive, accept contract).
     - **Bounded Update Rule** (after outcome reward $r \in \{-0.2, 0, +1.0\}$):
       $$Q_i(s, m) \leftarrow \text{clip}\!\left((1 - \lambda) Q_i(s, m) + \eta_i r,\; -5,\; +5\right)$$
       where $\lambda$ is mild weight decay preventing unbounded drift and $\eta_i$ is agent-specific learning rate.
   - **Heterogeneous Archetypes**: Agents are initialized with diverse parameter profiles—**Scouts** (high $\tau_i$, fast movement), **Artisans** (high $\eta_i$, lower movement cost), **Relays** (extended listening buffer, high ack reward), and **Planners** (contract-preference weights).
2. **Layer 2 — Paced Remote LLM Sovereigns & Negotiators (Railway Only)**:
   - Invoked **only** on high-value Tier 2–3 events (multi-step contract drafting, territorial dispute arbitration, regional macro-directives), never on per-tick Tier 0 chatter.
   - **Primary Provider**: **Adaption Labs** (`ADOPTION_KEY`, `https://api.prod.adaptionlabs.ai/api/v1`) using the existing adaptive pacer (`_pace_adaption_request` / `_push_back_adaption_reset` from `bench/adapters/openai_compat.py`) across fast open-weight models (`gemma-4-26b-a4b-it`, `gemma-4-31b-it`, `glm-5.3-flash`, `deepseek-v4-flash`, `qwen3.8-27b`).
   - **Fallback Provider**: **NVIDIA Build NIM** (`NVIDIA_KEY`, `https://integrate.api.nvidia.com/v1`, e.g., `nvidia/nemotron-3.5-lightning-30b-a3b` or `nvidia/nemotron-3.5-super-vl-120b-a12b`) triggered automatically on Adaption `429`/5xx or RPM budget exhaustion.
   - **Strict Provenance & Guardrails**: Every LLM-proposed utterance still passes through the identical `mlsftwrs/sebeni` FST filter before broadcast and logs `compute_mode: "adaption" | "nvidia" | "rule_weight"`. Zero Vercel, zero Cloud Run, and zero Vertex/Gemini calls.

---

## 5. The Three.js Simulation Environment & Capability Proxy

### 5.1 Spatial Topology, Resources & Communicative Deeds

- **Grid Partitioning**: Continuous Three.js terrain overlaid with a discrete $16 \times 16$ spatial grid (**256 claimable plots**, spatial-hashed for $O(1)$ neighbor lookup).
- **Resource Nodes**: Seeded renewable nodes across quadrants (`clay/banco`, `timber`, `stone`, `water`, `millet`) required for structural builds and energy replenishment.
- **Sensory Attenuation**: Broadcasts propagate strictly within Euclidean radius $R_{\text{comm}}$ (default `3.5` plot units) and unobstructed line-of-sight; agents beyond $R_{\text{comm}}$ require physical travel or relay chains.
- **Communicative Deeds**: Physical presence on a plot is insufficient to claim ownership. An agent must emit a morphotactically valid **claim utterance** while standing on an unclaimed plot with sufficient energy; once validated by the state machine, the plot's `Mesh` updates its border shader to the proprietor's signature hue and records an immutable deed entry.

### 5.2 Tiered Three.js Capability Proxy (`Tier 0` → `Tier 3`)

All scene-graph mutations pass through a strict `CapabilityProxy` checking both **agent tier** and **plot ownership**:

| Socio-Economic Tier | Unlock Requirement | Unlocked Three.js Action Primitives | Societal Role |
| :--- | :--- | :--- | :--- |
| **Tier 0: Novice** | Initial spawn state | `moveTo(x, z)`, `harvest(nodeId)`, `placePrimitive("box")` (unowned/public staging) | **Laborer / Gatherer**: collects raw primitives and learns valid morpheme emissions. |
| **Tier 1: Artisan** | $\ge 3$ verified two-way syntactic exchanges (ping-ack) & MVR $\ge 75\%$ | `claimPlot(plotId, utterance)`, `placePrimitive("cylinder" \| "extrude")`, `applyMaterial(paletteId)` | **Builder**: claims land via valid deeds and builds shelters/walls. |
| **Tier 2: Architect** | Multi-turn spatial reference accuracy $\ge 60\%$ & $\ge 2$ structures built | `placeCustomBufferGeometry(spec)`, `addPointLight(plotId)`, `issueContract(plotId, blueprint, rewardShare)` | **Landowner / Planner**: designs multi-part infrastructure and posts paid build contracts. |
| **Tier 3: Sovereign** | $\ge 3$ fulfilled delegated contracts & multi-agent coordination | `broadcastRegionalDirective(radiusBoost)`, `delegateSubTask(workerIds, contract)`, `composeCompoundStructure(groupSpec)` | **Employer / Leader**: coordinates regional labor economy via Adaption/NVIDIA strategic directives. |

### 5.3 Labor Delegation & Contract Economy

```
[Tier 2/3 Landowner] ──(Valid Task Directive + Reward Escrow)──► [Local Broadcast]
                                                                       │
                                                                       ▼
[Tier 0/1 Agent Parses Directive & Navigates to Target Plot] ──(Executes Three.js Build)──► [CapabilityProxy Verifies]
                                                                                                  │
                                                                    ┌─────────────────────────────┴─────────────────────────────┐
                                                                    ▼                                                           ▼
                                                     [Contract Fulfilled: Escrow Paid]                           [Timeout / Wrong Plot: Escrow Refunded]
                                                     [Worker Score & Tier Progress +]                            [No State Change]
```

### 5.4 Chronicle Visual Language (Light Newsprint First)

To remain visually cohesive with **The Sebeni Chronicle**:
- **Daylight Newsprint Default (`data-theme="newsprint"`)**: Sunlit parchment ground (`#f5f1e6`), ink wireframes (`#181613`), forest-green particle arcs (`#1e5c3a`) for valid broadcasts, crimson local flashes (`#8c1d24`) for FST-rejected utterances, slate beams (`#1b4d6e`) for active labor contracts, and ochre (`#9a6314`) territorial borders.
- **Evening Edition (`data-theme="evening"`)**: Warm dark slate terrain (`#161412`) with glowing `PointLight` emitters unlocked by Tier 2–3 structures, plus `@media (prefers-reduced-motion: reduce)` support.

---

## 6. Quantitative Telemetry, Emergent Lexicon Analysis & Reproducibility

### 6.1 Core Metrics Engine

Computed continuously per epoch (every 25 ticks) and exported as JSON/JSONL:

1. **Morphotactic Validity Rate (`MVR`)**: Fraction of attempted emissions accepted by the `mlsftwrs/sebeni` FST prior to broadcast (`accepted / attempted`).
2. **Utterance Entropy $H(M)$ & Effective Vocabulary $\|V_{\text{eff}}\|$**:
   $$H(M) = -\sum_{m} p(m) \log_2 p(m), \qquad |V_{\text{eff}}| = 2^{H(M)}$$
3. **Referential Mutual Information $I(M; R)$**: Empirical mutual information (with Miller-Madow finite-sample bias correction) between broadcast utterance $m$ and subsequent environmental referent/action $r \in \mathcal{R}$:
   $$I_{\text{MM}}(M; R) = \sum_{m, r} p(m, r) \log_2 \frac{p(m, r)}{p(m)p(r)} - \frac{(|M|-1)(|R|-1)}{2 N \ln 2}$$
4. **Topographic Similarity $\rho_{\text{top}}$**: Spearman Mantel correlation between pairwise Levenshtein morpheme distance $d_{\text{morph}}(m_i, m_j)$ and pairwise referent/spatial distance $d_{\text{env}}(r_i, r_j)$ across recurring utterances ($1{,}000$ permutations for $p$-value).
5. **Socio-Economic Stratification**: Tier histogram (`T0..T3`), Plot/Wealth **Gini Coefficient**, and **Contract Fulfillment Rate (`CFR`)**.
6. **Spatial Dialect Divergence $D_{\text{JS}}$**: Pairwise Jensen-Shannon divergence between quadrant utterance distributions $P_q(m)$ across the four $8 \times 8$ map quadrants.

### 6.2 Real-Time Emergent Lexicon Dashboard

Tracks the top recurring valid morpheme sequences per language and displays:
- **Valid Morpheme Sequence** (with `mlsftwrs/sebeni` slot breakdown, e.g., `STEM + SUFF`)
- **Inferred Empirical Referent** (dominant correlated action/resource/quadrant)
- **Consistency %** ($P(r^* \mid m)$) & sample count $n$
- **Origin / Compute Mode** (`rule_weight`, `adaption`, or `nvidia`)

### 6.3 Reproducibility & Data Archival

- **Deterministic Seeded PRNG**: Every simulation run is uniquely identified by `(lang, arm, seed, grammar_sha256)`.
- **Exportable Trace Schema (JSONL)**: `utterances.jsonl`, `deeds.jsonl`, `contracts.jsonl`, `epoch_metrics.jsonl`, and `lexicon_map.jsonl`.
- **Hugging Face Dataset Archival**: Periodic snapshots archived to `s7d11/chronicles-vol1-ed7-swarm-sebeni` with typed viewer splits, alongside a static replay bundle (`site/data/ed7_swarm_sebeni.json`) for zero-cost GitHub Pages playback.

---

## 7. Infrastructure & Deployment Blueprint (Railway + GitHub Pages)

### 7.1 Persistent Railway Backend (`deploy/railway/`)

*Deployment patterns adapted from the proven stateful Railway architecture in `/home/seb/prima/oversight` (`Dockerfile`, `railway.toml`, bounded `EventBroadcaster`, `/data` volume isolation, and atomic HF offload):*

- **Container & `railway.toml`**:
  - `python:3.11-slim-bookworm`, `ENV PYTHONUNBUFFERED=1`, `SWARM_SEBENI_DATA_DIR=/data`, `EXPOSE 8080`, `.dockerignore` excluding `.venv/`, `/data/`, `/runs/`, `.env*`, `__pycache__/`, `.pytest_cache/`, `docs/`.
  - `railway.toml` configured with `builder = "DOCKERFILE"`, `dockerfilePath = "deploy/railway/Dockerfile"`, `healthcheckPath = "/api/swarm-sebeni/health"`, `healthcheckTimeout = 30`, `restartPolicyType = "ON_FAILURE"`, `restartPolicyMaxRetries = 5`.
  - **WebSocket Proxy Keepalive**: `uvicorn` launched with explicit ping flags so Railway's reverse proxy does not drop idle WebSockets:
    ```dockerfile
    CMD ["sh", "-c", "uvicorn swarm_sebeni.server:app --host 0.0.0.0 --port ${PORT:-8080} --ws-ping-interval 15 --ws-ping-timeout 30"]
    ```
- **Persistent `/data` Volume & Canonical vs. Sandbox Slot Isolation**:
  - Auto-detects writable `/data` mount (`SWARM_SEBENI_DATA_DIR` → `/data` → `./data` local fallback).
  - `/data/runs/canonical/` is written **exclusively** by Bearer-authenticated `POST /api/swarm-sebeni/campaign/start|resume` to protect the immutable 120-run scientific ablation dataset (public viewers watch canonical runs read-only).
  - `/data/runs/live_sandbox/` is written by optional, rate-limited (`20s` cooldown, bounded `10`-session rolling buffer, gated by `SWARM_SEBENI_ENABLE_SANDBOX=1`) public interactive sandbox runs.
  - **Graceful `SIGTERM` Checkpointing**: drains active tick buffers, flushes `.events.jsonl`, and writes `.active_campaign.json` before shutdown/redeploy.
- **Uninterrupted Bounded Telemetry (`EventBroadcaster` + `since_seq` / `Last-Event-ID`)**:
  - Every simulation event gets a monotonic `event_seq`, flushes immediately to `.events.jsonl`, and fans out via `loop.call_soon_threadsafe` into per-subscriber bounded `asyncio.Queue(maxsize=512)` queues.
  - Slow clients trigger a queue drain + `resync_required` frame instead of unbounded RAM growth and reconnect cleanly via `?since_seq=N` or SSE `Last-Event-ID`.
- **Railway-Safe Hugging Face Offload**:
  - Sets `HF_XET_CHUNK_CACHE_SIZE_BYTES=0` and `HF_HUB_DISABLE_PROGRESS_BARS=1` to prevent HF Xet cache exhaustion on Railway container disk; uses atomic `.part` + `os.replace` writes, SHA-256 verification, retry backoff `(5s, 20s, 60s)`, and `SWARM_SEBENI_HF_SYNC=0` for offline testing.
- **API Endpoints** (CORS `*`; Bearer `SWARM_ADMIN_TOKEN` on mutating endpoints):
  - `GET /api/swarm-sebeni/health` — active language (`bam`/`ful`/`mey`), arm (`A`–`D`), tick counter, FST SHA-256, Adaption/NVIDIA rate-limit headroom.
  - `GET /api/swarm-sebeni/state` — full serializable world snapshot for initial Three.js hydration.
  - `WS /ws/live` & `GET /api/swarm-sebeni/stream` (SSE) — live tick deltas with `?since_seq=` / `Last-Event-ID` disk replay.
  - `POST /api/swarm-sebeni/campaign/start|resume` & `POST /api/swarm-sebeni/sandbox/run` — isolated canonical vs. sandbox execution.
- **Environment Variables** (configured on Railway, never committed; dual-alias compatible): `ADAPTION_API_KEY` / `ADOPTION_KEY`, `NVIDIA_KEY`, `HF_TOKEN` / `HF_KEY`, `SWARM_ADMIN_TOKEN`, `SWARM_SEBENI_DATA_DIR=/data`, `SWARM_SEBENI_HF_SYNC=1`, `SWARM_SEBENI_ENABLE_SANDBOX=0`, `SWARM_SEBENI_LANG=bam`, `SWARM_SEBENI_ARM=A`, `SWARM_LLM_MIN_INTERVAL_SEC=15`.

### 7.2 Static-First GitHub Pages Frontend (`site/assets/swarm_sebeni/`)

- **Zero-Build ES Modules**: Pure browser ESM matching all existing Chronicle editions (`vol-01-no-02`, `vol-01-no-04`, `vol-01-no-06`, `vol-02-no-02`), passing `node --check` and `python3 scripts/check_chronicle.py`.
- **Zero Automatic Backend Requests**: Page load replays static JSON (`site/data/ed7_swarm_sebeni.json`) and local Web Worker sandbox at `$0` backend cost; clicking **Connect Railway Live** (or `?live=1`) opens the opt-in WebSocket/SSE stream to Railway.

---

## 8. Phased Implementation Roadmap (Toward Future `Vol. I · Edition No. 7`)

1. **Phase 1 — Morphotactic Compiler & Headless Engine (`swarm_sebeni/`)**
   - Build `grammar_compiler.py` compiling `bam`, `ful`, and `mey` from `mlsftwrs/sebeni` (`beni/data/baselines/`) into SHA-256-locked JSON FSTs with `DabaX(strict_parse=True)` pytest parity.
   - Implement deterministic ECS world (`simulator.py`), `CapabilityProxy`, associative learner, and `metrics.py` (`MVR`, $H(M)$, $I_{\text{MM}}(M; R)$, $\rho_{\text{top}}$, Gini, `CFR`, $D_{\text{JS}}$).
2. **Phase 2 — Multi-Seed 4-Arm × 3-Language Comparative Ablation Sweep**
   - Run 120 seeded headless sweeps (3 languages × 4 arms × 10 seeds) testing `H1`–`H5`, verify statistical significance, and archive bundles to Hugging Face (`s7d11/chronicles-vol1-ed7-swarm-sebeni`) + static replay JSON.
3. **Phase 3 — Persistent Railway Backend & Rate-Limit-Aware Provider Router (`deploy/railway/`)**
   - Build `swarm_sebeni/providers.py` (Adaption Labs primary + `_pace_adaption_request` → NVIDIA Build NIM fallback → rule-weight floor) and FastAPI WebSocket/SSE `server.py`.
   - Deploy to Railway and verify `/api/health`, `/api/state`, `/api/stream`, and rate-limit failover under load.
4. **Phase 4 — Three.js Broadsheet Observatory & `Vol. I · Edition No. 7` Publication**
   - Build zero-build ES Module Three.js renderer (`site/assets/swarm_sebeni/`), Light Newsprint / Evening Edition shaders, interactive ablation switcher, and Emergent Lexicon dashboard.
   - Publish `site/editions/vol-01-no-07/index.html` + `arena.html`, register in `site/data/editions.json`, promote on `site/index.html`, and verify `check_chronicle.py` + `pytest`.

---

## 9. Risks, Threats to Validity & Mitigations

| Risk / Threat to Validity | Mitigation |
| :--- | :--- |
| **Pre-trained LLM lexical leakage** (Adaption/NVIDIA models knowing Bambara/Arabic words) | Keep Layer 1 associative learners 100% ungrounded for `H1`–`H2` ablations; tag every LLM turn with `compute_mode` so purely emergent metrics can be filtered cleanly from LLM-assisted Sovereign turns. |
| **Adaption Labs / NVIDIA Build rate-limit throttling (`HTTP 429`)** | Token-bucket pacing (`SWARM_LLM_MIN_INTERVAL_SEC`), automatic Adaption → NVIDIA failover, and seamless degradation to Layer 1 associative ticks so the simulation never freezes. |
| **Grammar size imbalance (`bam` 2.63 MB vs. `ful` 372 KB / `mey` 359 KB)** | Pair `ful` vs. `mey` as a size-controlled contrast, and normalize `MVR` and vocabulary saturation by each language's compiled FST branching factor. |
| **Browser main-thread jank with 50–100 Three.js agents** | Offload local ECS & FST validation to a dedicated Web Worker (`sim_worker.js`) using instanced Three.js geometries (`InstancedMesh`) and throttled UI telemetry redraws. |
| **Modifying `/home/seb/sebenx/sebeni/` accidentally** | Compiler reads `mlsftwrs/sebeni` baselines strictly read-only (or from versioned GitHub snapshot) and writes all outputs strictly inside `/home/seb/sebenx/chronicles/`. |
