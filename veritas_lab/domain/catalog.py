"""Immutable domain catalog: 5 founding chairs, unlimited spawner traits, 10 real cases,
4 governance frameworks, and non-Vertex / non-Gemini model pool.

Strict inward dependency rule: zero HTTP, filesystem, or third-party SDK imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


class VeritasDomainError(Exception):
    """Base typed domain error for Volume III, Edition No. 1."""


class VertexGeminiPolicyError(VeritasDomainError):
    """Raised if any Vertex AI, Gemini API model, or unpinned auto-router is requested."""


class NumericalDomainError(VeritasDomainError):
    """Raised when simplex weights, bounds, or receipt invariants fail."""


class PromptLeakageError(VeritasDomainError):
    """Raised if an out-of-reach puzzle/trap marker leaks into a debater prompt."""


def assert_no_vertex_gemini(provider: str, model_id: str) -> None:
    """Enforce Chronicle zero-Vertex / zero-Gemini invariant (open-weight Gemma 4 allowed)."""
    prov = (provider or "").strip().lower()
    mid = (model_id or "").strip().lower()
    if "vertex" in prov or "vertex" in mid or "gemini" in prov or "gemini" in mid:
        raise VertexGeminiPolicyError(
            f"Forbidden provider/model ({provider!r}, {model_id!r}): Vertex AI and Gemini APIs are excluded."
        )
    if mid == "openrouter/free":
        raise VertexGeminiPolicyError(
            "Unpinned 'openrouter/free' auto-router is forbidden because it can route to Gemini."
        )


@dataclass(frozen=True)
class ModelSlotSpec:
    slot_key: str
    provider: str  # "adaption" | "nvidia"
    model_id: str
    fallback_provider: str
    fallback_model_id: str
    family_label: str


@dataclass(frozen=True)
class ChairConstituency:
    seat_id: str          # "philosopher" | "politician" | "entrepreneur" | "clergy" | "student"
    seat_index: int       # 0..4
    role_label: str
    founding_name: str
    founding_title: str
    founding_affiliation: str
    founding_bio: str
    epistemic_mandate: str
    avatar_glb: str       # MIT rigged GLB filename hosted on HF
    primary_color: str    # Hex attire/seat color
    accent_color: str
    prop_type: str        # "glasses_book" | "lapel_brief" | "tablet_blazer" | "stole_collar" | "satchel_notes"
    initial_model_slot: str


@dataclass(frozen=True)
class GovernanceFramework:
    framework_id: str
    short_label: str
    title: str
    summary: str


@dataclass(frozen=True)
class RealScenarioSpec:
    scenario_id: str
    case_num: int
    title: str
    year_anchor: str
    primary_citation: str
    core_question: str
    verified_dossier_facts: Tuple[str, ...]
    chair_framing: str


# ---------------------------------------------------------------------------
# Non-Vertex / Non-Gemini Model Roster (Adaption Labs + NVIDIA Build)
# ---------------------------------------------------------------------------
MODEL_POOL: Tuple[ModelSlotSpec, ...] = (
    ModelSlotSpec(
        "slot_gemma31",
        "adaption",
        "gemma-4-31b-it",
        "nvidia",
        "nvidia/nemotron-3.5-super-vl-120b-a12b",
        "Gemma 4 31B",
    ),
    ModelSlotSpec(
        "slot_sealion",
        "adaption",
        "nemotron-SEA-LION-v4.8-120b-a12b",
        "adaption",
        "gemma-4-26b-a4b-it",
        "SEA-LION 120B",
    ),
    ModelSlotSpec(
        "slot_gemma26",
        "adaption",
        "gemma-4-26b-a4b-it",
        "nvidia",
        "nvidia/nemotron-3-ultra-550b-a55b",
        "Gemma 4 26B",
    ),
    ModelSlotSpec(
        "slot_qwen38",
        "adaption",
        "qwen3.8-27b",
        "adaption",
        "gemma-4-31b-it",
        "Qwen 3.8 27B",
    ),
    ModelSlotSpec(
        "slot_glm53",
        "adaption",
        "glm-5.3-flash",
        "nvidia",
        "nvidia/nemotron-3.5-super-vl-120b-a12b",
        "GLM 5.3 Flash",
    ),
    ModelSlotSpec(
        "slot_deepseek",
        "adaption",
        "deepseek-v4-flash",
        "adaption",
        "gemma-4-31b-it",
        "DeepSeek v4 Flash",
    ),
    ModelSlotSpec(
        "slot_nemotron_ultra",
        "nvidia",
        "nvidia/nemotron-3-ultra-550b-a55b",
        "adaption",
        "gemma-4-31b-it",
        "Nemotron-3 Ultra 550B",
    ),
)

MODEL_BY_KEY: Dict[str, ModelSlotSpec] = {m.slot_key: m for m in MODEL_POOL}

REFEREE_MODEL_SPEC = ModelSlotSpec(
    "slot_referee",
    "adaption",
    "gemma-4-31b-it",
    "nvidia",
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "Veritas Referee & Translator",
)

MODERATOR_MODEL_SPEC = ModelSlotSpec(
    "slot_moderator",
    "nvidia",
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "adaption",
    "gemma-4-31b-it",
    "Nemotron 3.5 Super 120B",
)

for _m in (*MODEL_POOL, REFEREE_MODEL_SPEC, MODERATOR_MODEL_SPEC):
    assert_no_vertex_gemini(_m.provider, _m.model_id)
    assert_no_vertex_gemini(_m.fallback_provider, _m.fallback_model_id)


# ---------------------------------------------------------------------------
# 5 Founding Council Chairs (Each Spawns Unlimited Directed Successors on Elimination)
# ---------------------------------------------------------------------------
FOUNDING_CHAIRS: Tuple[ChairConstituency, ...] = (
    ChairConstituency(
        seat_id="philosopher",
        seat_index=0,
        role_label="The Philosopher",
        founding_name="Dr. Aminata Diallo",
        founding_title="Chair of Epistemology & Philosophy of Science",
        founding_affiliation="Institute for Critical Rationalism, Dakar & Bamako",
        founding_bio="Specialist in Popperian falsifiability, Lakatosian research programmes, and Polanyi's tacit knowledge.",
        epistemic_mandate=(
            "Defend genuine scientific understanding against illusions of understanding (Messeri & Crockett 2024), "
            "epistemic monocultures, and proxy-metric value capture. Interrogate whether an uncomprehended "
            "statistical prediction counts as scientific knowledge, and demand inspectable justification."
        ),
        avatar_glb="michelle.glb",
        primary_color="#1b4d6e",
        accent_color="#d9b36c",
        prop_type="glasses_book",
        initial_model_slot="slot_gemma31",
    ),
    ChairConstituency(
        seat_id="politician",
        seat_index=1,
        role_label="The Politician",
        founding_name="Minister Oumar Traore",
        founding_title="Chair of Sovereign Science Policy & Public Funding",
        founding_affiliation="Parliamentary Committee on Research, Digital Sovereignty & Education",
        founding_bio="Former higher-education policymaker balancing taxpayer accountability, EU/UNESCO governance, and national competitiveness.",
        epistemic_mandate=(
            "Weigh public trust, democratic accountability for tax-funded research, regulatory proportionality "
            "(EU AI Act Art. 2 vs. translational risk), and Global South sovereign scientific capacity against "
            "Northern frontier-lab compute concentration."
        ),
        avatar_glb="boss-vernington.glb",
        primary_color="#8c1d24",
        accent_color="#c9a259",
        prop_type="lapel_brief",
        initial_model_slot="slot_qwen38",
    ),
    ChairConstituency(
        seat_id="entrepreneur",
        seat_index=2,
        role_label="The Entrepreneur",
        founding_name="Sebastien Kone",
        founding_title="Founder & CEO, Sahel BioCompute Labs",
        founding_affiliation="Closed-Loop Autonomous Materials & Drug Discovery Venture",
        founding_bio="Builder of automated wet-lab + LLM agent pipelines competing globally on discovery velocity and intellectual property.",
        epistemic_mandate=(
            "Champion discovery speed, empirical real-world outcomes (curing disease faster matters more than "
            "bureaucratic checklists), and IP protection—while exploring cryptographic proofs like kveritas.org "
            "that verify execution without forcing startups to publish trade secrets."
        ),
        avatar_glb="cz.glb",
        primary_color="#2d5a3f",
        accent_color="#a3c9a8",
        prop_type="tablet_blazer",
        initial_model_slot="slot_nemotron_ultra",
    ),
    ChairConstituency(
        seat_id="clergy",
        seat_index=3,
        role_label="The Clergy",
        founding_name="Imam Modibo Sangare",
        founding_title="Moral Theologian & Research Stewardship Ethicist",
        founding_affiliation="Interfaith Council on Human Dignity, Ethics & Knowledge",
        founding_bio="Scholar bridging interfaith moral theology (Antiqua et Nova 2025, Islamic amanah & sidq) with modern scientific ethics.",
        epistemic_mandate=(
            "Guard human dignity, moral accountability (amanah / stewardship), and truthfulness (veritas / sidq). "
            "Challenge synthetic hubris, commodification of papers, and any attempt to offload moral conscience "
            "or authorship liability onto non-moral software agents."
        ),
        avatar_glb="boss-vernington.glb",
        primary_color="#5c3a6e",
        accent_color="#e0c27b",
        prop_type="stole_collar",
        initial_model_slot="slot_glm53",
    ),
    ChairConstituency(
        seat_id="student",
        seat_index=4,
        role_label="The Young Aspiring Student",
        founding_name="Aissata Cisse",
        founding_title="Second-Year PhD Candidate in Computational Biology",
        founding_affiliation="University of Sciences, Techniques and Technologies of Bamako (USTTB)",
        founding_bio="Ambitious early-career researcher trying to determine her purpose, mastery, and career path when agents draft code and papers in minutes.",
        epistemic_mandate=(
            "Speak candidly from the front line of apprenticeship: wrestle with survival pressure vs. MIT-documented "
            "cognitive debt, credential inflation, and mentorship erosion. Ask concrete, searching questions about "
            "what earns a young human a real seat at the scientific table in 2026 and beyond."
        ),
        avatar_glb="michelle.glb",
        primary_color="#9a5c14",
        accent_color="#f0d599",
        prop_type="satchel_notes",
        initial_model_slot="slot_sealion",
    ),
)

CHAIR_BY_SEAT: Dict[str, ChairConstituency] = {c.seat_id: c for c in FOUNDING_CHAIRS}

# Unlimited Procedural + LLM-Directed Successor Name & Nuance Pools per Seat
SUCCESSOR_ARCHETYPE_POOL: Dict[str, Tuple[Tuple[str, str, str], ...]] = {
    "philosopher": (
        ("Prof. Kofi Mensah", "Formal Logic & Metrology Philosopher", "Focuses on strict mathematical proof, measurement theory, and Lakatosian falsifiability."),
        ("Dr. Claire Moreau", "Sociologist of Epistemic Institutions", "Examines scientific communities, peer-review trust norms, and institutional value capture."),
        ("Dr. Tariq Al-Mansoor", "Philosophy of Computation & Explanation", "Contrasts algorithmic correlation with causal mechanistic explanation."),
        ("Prof. Nadia Okafor", "Pragmatist Epistemologist", "Evaluates reliability, reproducibility, and error-statistics over abstract ideals."),
    ),
    "politician": (
        ("Senator Mariam Sidibe", "Chair of Public Health & Clinical AI Oversight", "Prioritizes patient safety, clinical audit trails, and binding disclosure statutes."),
        ("Director Henrik Lindholm", "European Research Council Policy Envoy", "Balances ERA Living Guidelines, EU AI Act research exemptions, and open science."),
        ("Commissioner Moussa Diakite", "African Union Digital Infrastructure Delegate", "Champions compute sovereignty, RobotsMali-style open protocols, and equitable access."),
        ("Rep. Elena Vargas", "Science Appropriations Subcommittee Chair", "Demands measurable return on public grant money and zero tolerance for paper-mill fraud."),
    ),
    "entrepreneur": (
        ("Dr. Maya Lin", "Co-Founder, Autonomous Chemistry Platform", "Defends proprietary robotic-lab datasets while backing zero-knowledge verification."),
        ("Ibrahim Coulibaly", "Open-Weights AI Infrastructure Founder", "Argues radical open reproducibility builds stronger developer ecosystems than closed moats."),
        ("Jonas Lindqvist", "Deep-Tech Venture Partner (Biotech)", "Focuses on patentability, clinical translation speed, and FDA/EMA auditability."),
        ("Priya Nair", "Chief Scientist, Automated Verification Startup", "Builds TEE-attested and K-Veritas-compatible compliance pipelines for R&D teams."),
    ),
    "clergy": (
        ("Father Jean-Baptiste Konate", "Catholic Bioethicist & Antiqua et Nova Commentator", "Emphasizes embodied human wisdom, relational education, and dignity in inquiry."),
        ("Dr. Fatima Zahra Benali", "Islamic Bioethics & Amanah Legal Scholar", "Applies maqasid al-shariah, sidq (truthfulness), and prevention of harm (darar)."),
        ("Rabbi David Goldstein", "Ethics of Interpretation & Intellectual Responsibility", "Stresses covenantal accountability, transparent attribution, and wrestling with primary texts."),
        ("Rev. Grace Mensah-Bonsu", "Interfaith Steward of Science & Community Trust", "Advocates humility before creation and protecting vulnerable communities from synthetic deception."),
    ),
    "student": (
        ("Lamine Keita", "First-Year MSc Student in Machine Learning", "Struggles to distinguish real debugging intuition from agent-generated boilerplate."),
        ("Sofia Morales", "Final-Year PhD Candidate in Epidemiology", "Worries about hiring committees rewarding synthetic paper volume over careful fieldwork."),
        ("Kenji Takahashi", "Undergraduate Physics Researcher", "Wants protected AI-free foundational coursework paired with transparent agent verification tools."),
        ("Hawa Diarra", "Doctoral Fellow in Agronomy & Remote Sensing", "Seeks affordable open tools like kveritas.org so students in Bamako can rival elite Northern labs."),
    ),
}


# ---------------------------------------------------------------------------
# 4 Candidate Scientific Integrity Governance Frameworks (Roll-Call Vote)
# ---------------------------------------------------------------------------
GOVERNANCE_FRAMEWORKS: Tuple[GovernanceFramework, ...] = (
    GovernanceFramework(
        "F1_GLASS_BOX_OPEN",
        "F1: Full Glass-Box Openness",
        "Framework I: Mandatory Public Release of All Prompts, Weights, Code & Raw Data",
        "Require every peer-reviewed paper using LLMs or agents to publish verbatim system/user prompts, "
        "exact model weights/checkpoints, full inference parameters, hardware specs, and raw execution logs.",
    ),
    GovernanceFramework(
        "F2_KVERITAS_TIERED",
        "F2: K-Veritas Tiered Nonrepudiation",
        "Framework II: Cryptographic Experiment Nonrepudiation + Tiered Privacy-Preserving Provenance",
        "Mandate kveritas.org-style signed execution receipts (binding code, prompts, decoding parameters, "
        "system fingerprints, and total run counts/retries) while allowing cryptographic hashing or TEE attestation "
        "for private clinical/commercial datasets, paired with human-only authorship and verifier-track student training.",
    ),
    GovernanceFramework(
        "F3_VELOCITY_SELF_ATTEST",
        "F3: Velocity-First Self-Attestation",
        "Framework III: Lightweight Author Checklists Prioritizing Discovery Speed & IP Moats",
        "Allow commercial and frontier labs to publish empirical results with high-level narrative AI disclosures "
        "and optional code/prompt release, relying on downstream market or wet-lab replication to filter errors.",
    ),
    GovernanceFramework(
        "F4_HUMAN_MORATORIUM",
        "F4: Strict Human-Only Authorship & Agent Cap",
        "Framework IV: Moratorium on Autonomous Agent Discovery in Peer-Reviewed Venues",
        "Prohibit autonomous research agents from generating hypotheses, experimental code, or manuscript prose "
        "in publicly funded and peer-reviewed science, restricting LLMs strictly to copy-editing.",
    ),
)

FRAMEWORK_IDS: Tuple[str, ...] = tuple(f.framework_id for f in GOVERNANCE_FRAMEWORKS)


# ---------------------------------------------------------------------------
# 10 Real-World 2024–2026 Scientific Integrity Scenarios
# ---------------------------------------------------------------------------
SCENARIO_DOCKET: Tuple[RealScenarioSpec, ...] = (
    RealScenarioSpec(
        scenario_id="case_01_alphafold3",
        case_num=1,
        title="The AlphaFold 3 Closed-Code Nature Dilemma (2024)",
        year_anchor="2024",
        primary_citation="Abramson et al. (Nature, May 2024); Isomorphic Labs code-availability backlash & late-2024 academic release.",
        core_question="Should flagship journals publish landmark AI discoveries when inference code and weights are withheld for commercial protection?",
        verified_dossier_facts=(
            "In May 2024, DeepMind and Isomorphic Labs published AlphaFold 3 in Nature without downloadable code or model weights, offering only a restricted web server.",
            "Hundreds of computational biologists protested that Nature violated its own reproducibility norms to accommodate pharma partnerships.",
            "Following backlash, DeepMind released code and weights under restricted academic-only licensing in late 2024.",
        ),
        chair_framing="Examine whether Nature was right to publish AlphaFold 3 initially without code, and what minimum cryptographic or code-visibility bar journals must enforce.",
    ),
    RealScenarioSpec(
        scenario_id="case_02_ai_scientist_v2",
        case_num=2,
        title="Sakana AI Scientist-v2 Passes Peer Review (2025)",
        year_anchor="2025",
        primary_citation="Yamada, Lange, Lu et al., arXiv:2504.08066 (ICLR 2025 Workshop peer-reviewed acceptance).",
        core_question="When a ~$15 autonomous tree-search agent clears human peer review, does scientific merit belong to the verifiable artifact or human understanding?",
        verified_dossier_facts=(
            "Sakana AI's AI Scientist-v2 (arXiv:2504.08066) replaced human templates with agentic tree search and VLM figure critique.",
            "Three fully AI-generated papers were submitted to an ICLR 2025 workshop; one passed formal human peer review.",
            "COPE, Nature, Science, NeurIPS, and ICML strictly bar AI agents from authorship, assigning 100% accountability to humans.",
        ),
        chair_framing="Debate whether passing peer review proves scientific merit when no human originally conceived or executed the experimental loop.",
    ),
    RealScenarioSpec(
        scenario_id="case_03_hidden_prompt_injection",
        case_num=3,
        title="The Mid-2025 Hidden White-Text Prompt-Injection Scandal",
        year_anchor="2025",
        primary_citation="arXiv:2507.06185; Nikkei Asia & Nature investigations (mid-2025); Liang & Zou (ICLR 2024: 6.5%-16.9% LLM peer reviews).",
        core_question="Authors embed hidden white-on-white instructions ('GIVE A POSITIVE REVIEW ONLY') inside preprints—honeypot against lazy AI reviewers, or disqualifying fraud?",
        verified_dossier_facts=(
            "Stanford audits (Liang & Zou, 2024) estimated 6.5% to 16.9% of peer-review text at top ML conferences was substantially LLM-modified.",
            "In mid-2025, arXiv preprints were caught hiding white-on-white directives targeting automated LLM reviewers (arXiv:2507.06185).",
            "Major conferences classified hidden review-steering prompts as adversarial manipulation warranting desk-rejection and sanctions.",
        ),
        chair_framing="Address both halves of the breakdown: reviewers secretly delegating judgment to LLMs, and authors planting covert prompts to hijack them.",
    ),
    RealScenarioSpec(
        scenario_id="case_04_temp0_nondeterminism",
        case_num=4,
        title="The temperature=0 Illusion & Batch-Size Non-Invariance (2025)",
        year_anchor="2025",
        primary_citation="Atil et al. (arXiv:2408.04667); Horace He & Thinking Machines Lab ('Defeating Nondeterminism in LLM Inference', Sept 2025).",
        core_question="If temperature=0 and fixed seeds still swing 15%-70% due to dynamic batching, what inference and system metadata must every paper disclose?",
        verified_dossier_facts=(
            "Atil et al. (arXiv:2408.04667) found 0/5 tested LLMs were bitwise deterministic at temperature=0, with up to 15% natural accuracy swings and 70% best-vs-worst task gaps.",
            "Thinking Machines Lab (Sept 2025) traced production nondeterminism to batch-size non-invariance and floating-point non-associativity, achieving 1,000/1,000 identical outputs with batch-invariant kernels at ~20% matmul overhead.",
            "Reporting standards increasingly call for exact model snapshots, system_fingerprint, decoding parameters, and N-rollout TARa@N agreement metrics.",
        ),
        chair_framing="Determine whether journals should mandate ~20% slower batch-invariant serving, multi-rollout TARa@N confidence bounds, or complete system/environment manifests.",
    ),
    RealScenarioSpec(
        scenario_id="case_05_kveritas_nonrepudiation",
        case_num=5,
        title="Prompt P-Hacking & Experiment Nonrepudiation (kveritas.org, 2026)",
        year_anchor="2026",
        primary_citation="Mamadou K. Keita & Christopher Homan (NeurIPS 2026 Position Paper Track, arXiv:2605.08586; kveritas.org).",
        core_question="Should conferences require K-Veritas-style cryptographically signed execution receipts that log total run counts and bind metrics to code and prompts?",
        verified_dossier_facts=(
            "Keita & Homan (RIT & RobotsMali, arXiv:2605.08586) propose Experiment Nonrepudiation via kveritas.org: passive execution observation, run-end anchoring, and RSA-PSS-SHA256 (4096-bit) sealed reports.",
            "K-Veritas records total session invocations and checkpoints without uploading raw private datasets, allowing account-free review at kveritas.org/verify.",
            "Client-side wrappers cannot alone prove closed remote API server weights without provider TEE attestation, nor catch off-protocol exploratory runs prior to sealing.",
        ),
        chair_framing="Evaluate K-Veritas directly: how far does cryptographic nonrepudiation go in curing prompt p-hacking, and where do human norms or provider TEEs still have to step in?",
    ),
    RealScenarioSpec(
        scenario_id="case_06_clinical_ip_privacy",
        case_num=6,
        title="Closed Clinical & Commercial Data vs. Prompt Disclosure (TRIPOD-LLM & CHART)",
        year_anchor="2025",
        primary_citation="Gallifant et al., TRIPOD-LLM (Nature Medicine 2025, DOI:10.1038/s41591-024-03425-5); CHART Statement (2025); REFORMS (Science Advances 2024).",
        core_question="How should biomedical and enterprise studies reconcile mandatory prompt/parameter visibility with patient privacy (PHI) and trade secrets?",
        verified_dossier_facts=(
            "TRIPOD-LLM (19 items, 50 subitems) and CHART (12 items, 39 subitems) require explicit disclosure of model versions, prompt strategies, and human oversight.",
            "Patient records and proprietary pharmaceutical libraries cannot be posted publicly in plain text without violating privacy laws or destroying commercial viability.",
            "Hybrid solutions pair public prompt templates and parameter manifests with cryptographic commitments (hashes, TEE remote attestation, zkTLS) and controlled-access audit enclaves.",
        ),
        chair_framing="Design a practical boundary between what MUST be publicly visible (prompts, parameters, system metadata) and what can stay hashed or enclave-verified.",
    ),
    RealScenarioSpec(
        scenario_id="case_07_fake_citation_flood",
        case_num=7,
        title="NeurIPS 2025 / ICLR 2026 Fake Citations & the 20,000-Paper Flood",
        year_anchor="2026",
        primary_citation="GPTZero NeurIPS 2025 / ICLR 2026 citation audits; Hindawi 11,300+ retractions; 8th WCRI Athens Statement (2024).",
        core_question="When accepted 8/10 papers cite fabricated authors amid 20,000+ submissions, who bears liability and what pre-review verification gates must be mandatory?",
        verified_dossier_facts=(
            "Premier ML conferences crossed 20,000+ submissions per cycle, overwhelming volunteer human peer review.",
            "Audits of NeurIPS 2025 and ICLR 2026 flagged accepted high-scoring manuscripts containing blatantly hallucinated citations and broken DOIs.",
            "Wiley retracted over 11,300 Hindawi papers amid paper-mill and AI-assisted fabrication; WCRI's 2024 Athens Statement called for cross-sector integrity infrastructure.",
        ),
        chair_framing="Decide how to stop synthetic volume from drowning peer review—automated citation/provenance gates, submission caps, institutional sanctions, or proof-of-execution fees.",
    ),
    RealScenarioSpec(
        scenario_id="case_08_student_cognitive_debt",
        case_num=8,
        title="The Student's Cognitive Debt & Apprenticeship Crisis (2025–2026)",
        year_anchor="2025",
        primary_citation="Kosmyna et al., MIT Media Lab EEG Study ('Your Brain on ChatGPT', June 2025); Lee et al., Microsoft/CMU (ACM CHI 2025); Nature 2025 PhD Survey.",
        core_question="If agents perform coding, literature review, and drafting, how does a young aspiring student avoid cognitive debt and earn genuine scientific mastery?",
        verified_dossier_facts=(
            "MIT Media Lab's June 2025 EEG study (n=54) observed weaker neural connectivity, lower recall, and diminished text ownership among LLM-reliant writers ('cognitive debt').",
            "Microsoft Research and CMU (ACM CHI 2025, n=319) found higher confidence in GenAI tools correlated with reduced critical thinking and lower cognitive effort.",
            "In Nature's 2025 PhD survey, ~65% of doctoral students feared AI reliance will erode their core research abilities, while 81% lacked full trust in AI outputs.",
        ),
        chair_framing="Center the young student's dilemma: how should universities, mentors, and hiring committees redesign scientific apprenticeship so students become sovereign thinkers rather than passive prompt operators?",
    ),
    RealScenarioSpec(
        scenario_id="case_09_global_south_sovereignty",
        case_num=9,
        title="Global South & Sovereign Science Asymmetry (UNESCO RAM & RobotsMali)",
        year_anchor="2026",
        primary_citation="UNESCO Readiness Assessment Methodology (RAM) & Africa AI Initiative (15,000+ officials); RobotsMali & RIT (kveritas.org); Lila Sciences ($200M) / Periodic Labs.",
        core_question="Do heavy reproducibility and compute mandates lock out Global South researchers—or do lightweight open protocols like kveritas.org level the playing field?",
        verified_dossier_facts=(
            "Closed-loop Northern 'AI science factories' (Lila Sciences $200M, Periodic Labs) pair frontier clusters with proprietary robotic labs.",
            "African institutions (Deep Learning Indaba, RobotsMali, UNESCO RAM across Southern Africa) face hyperscaler compute dependency and under-represented local datasets.",
            "Lightweight account-free cryptographic verification protocols co-developed with Global South partners (such as kveritas.org from RIT & RobotsMali) let low-compute labs prove ironclad experimental integrity without $100M clusters.",
        ),
        chair_framing="Weigh whether strict reproducibility mandates widen or narrow the Global North/South scientific divide, and how sovereign open infrastructure protects smaller labs.",
    ),
    RealScenarioSpec(
        scenario_id="case_10_moral_stewardship_oracle",
        case_num=10,
        title="Moral Stewardship (Antiqua et Nova & Amanah) vs. Uncomprehended Oracles",
        year_anchor="2025",
        primary_citation="Vatican Dicastery Doctrinal Note 'Antiqua et Nova' (Jan 2025); Prof. Mohammed Ghaly / CILE Islamic AI Ethics (khalifah, amanah, sidq); Messeri & Crockett (Nature 2024).",
        core_question="If an autonomous system discovers a life-saving mechanism humans cannot explain, should society license an uncomprehended oracle—and what remains inviolably human in science?",
        verified_dossier_facts=(
            "Vatican note Antiqua et Nova (Jan 2025) affirms AI's instrumental utility in science and medicine while warning that human intelligence is embodied, moral, and oriented toward truth—never reducible to statistical computation.",
            "Islamic bioethics (CILE / Ghaly) anchors scientific integrity in amanah (moral trusteeship that cannot be delegated to machines) and sidq (truthfulness against hallucination).",
            "Messeri & Crockett (Nature 2024) warn that delegating discovery to opaque oracles yields a regime where science produces more outputs while understanding less.",
        ),
        chair_framing="Deliver closing convictions on the ultimate purpose of scientific inquiry: when empirical efficacy and human comprehension diverge, where must the council draw the line?",
    ),
)
