import {
  HF_REPOS,
  commitHfFiles,
  fetchHfJson,
  fetchHfJsonl,
} from "./chronicle.js";

export const PROVIDER_TIMEOUT_MS = 11_000;
export const TOTAL_EPISODES = 10;
export const ORCHESTRATOR_MODEL = "Gemini 4 Hydrogen (High)";

const STANCES = ["PROPOSE", "CHALLENGE", "GROUND", "SYNTHESIZE", "CONSENSUS"];

export const VILLAGE_ZONES = {
  bamako_palaver: {
    id: "bamako_palaver",
    label: "Bamako Palaver Baobab",
    x: 0.0,
    z: 0.0,
    focus: "civic_deliberation",
  },
  griot_archive: {
    id: "griot_archive",
    label: "Griot Oral Archive",
    x: -9.5,
    z: -4.5,
    focus: "cultural_memory",
  },
  market_sugu: {
    id: "market_sugu",
    label: "Sugu Market & Mobile Money",
    x: 9.5,
    z: 3.5,
    focus: "livelihoods",
  },
  millet_pastoral: {
    id: "millet_pastoral",
    label: "Millet & Pastoral Commons",
    x: -10.5,
    z: 6.5,
    focus: "climate_resilience",
  },
  radio_school: {
    id: "radio_school",
    label: "Community Radio & School",
    x: 0.5,
    z: 10.5,
    focus: "offline_literacy",
  },
  compute_forge: {
    id: "compute_forge",
    label: "Solar Compute Forge",
    x: 10.0,
    z: -6.5,
    focus: "sovereign_infra",
  },
  toguna_ethics: {
    id: "toguna_ethics",
    label: "Toguna Ethics & Data Council",
    x: -1.0,
    z: -9.5,
    focus: "governance",
  },
};

const HUB_KEYS = Object.keys(VILLAGE_ZONES);

export const IMPACT_DIMENSIONS = [
  { id: "linguistic_equity", label: "Linguistic Equity", baseline: 42 },
  { id: "offline_accessibility", label: "Offline & Low-Bandwidth Access", baseline: 38 },
  { id: "economic_agency", label: "Economic Agency", baseline: 45 },
  { id: "data_sovereignty", label: "Data & Compute Sovereignty", baseline: 34 },
  { id: "information_safety", label: "Information Safety & Civic Trust", baseline: 40 },
];

export const VILLAGE10_CAST = [
  {
    id: "v0-coordinator",
    short_id: "v0",
    name: "Amadou",
    role: "Coordinator & Village Chair",
    role_key: "coordinator",
    provider: "nvidia",
    model_id: "mistralai/mistral-large-4-1t-a52b",
    home_hub: "bamako_palaver",
    color: "#9a5b13",
    voice: "Bambara / French",
  },
  {
    id: "v1-griot-custodian",
    short_id: "v1",
    name: "Kadiatou",
    role: "Griot & Oral Archive Custodian",
    role_key: "griot",
    provider: "nvidia",
    model_id: "nvidia/nemotron-3.5-lightning-30b-a3b",
    home_hub: "griot_archive",
    color: "#7a2e22",
    voice: "Bambara / Soninke",
  },
  {
    id: "v2-linguist-access",
    short_id: "v2",
    name: "Oumar",
    role: "MALI13 Linguist & Accessibility Advocate",
    role_key: "linguist",
    provider: "adaption",
    model_id: "gemma-4-31b-it",
    home_hub: "radio_school",
    color: "#1f6f5c",
    voice: "Bambara / Fulfulde / Songhay",
  },
  {
    id: "v3-market-trader",
    short_id: "v3",
    name: "Aminata",
    role: "Sugu Market Trader & Mobile Money Agent",
    role_key: "trader",
    provider: "openrouter_free",
    model_id: "baidu/ernie-5.5-flash-preview:free",
    home_hub: "market_sugu",
    color: "#b55d19",
    voice: "Bambara / Dioula",
  },
  {
    id: "v4-agro-pastoral",
    short_id: "v4",
    name: "Ibrahim",
    role: "Agro-Pastoralist & Rainfall Commons Lead",
    role_key: "pastoralist",
    provider: "nvidia",
    model_id: "nvidia/nemotron-3.5-bolt-e4b",
    home_hub: "millet_pastoral",
    color: "#4a6b28",
    voice: "Fulfulde / Tamasheq",
  },
  {
    id: "v5-radio-educator",
    short_id: "v5",
    name: "Mariam",
    role: "Community Radio & Literacy Educator",
    role_key: "educator",
    provider: "adaption",
    model_id: "qwen3.8-27b",
    home_hub: "radio_school",
    color: "#2f5b88",
    voice: "Bambara / Dogon",
  },
  {
    id: "v6-civic-journalist",
    short_id: "v6",
    name: "Seydou",
    role: "Civic Journalist & Fact-Checker",
    role_key: "journalist",
    provider: "openrouter_free",
    model_id: "recursive/flint-v1.0:free",
    home_hub: "bamako_palaver",
    color: "#6b3b75",
    voice: "French / Bambara",
  },
  {
    id: "v7-compute-economist",
    short_id: "v7",
    name: "Boubacar",
    role: "Local Compute & Energy Economist",
    role_key: "economist",
    provider: "nvidia",
    model_id: "stepfun-ai/step-5-preview",
    home_hub: "compute_forge",
    color: "#3a4d5c",
    voice: "Soninke / French",
  },
  {
    id: "v8-governance-jurist",
    short_id: "v8",
    name: "Fatoumata",
    role: "Customary & Digital Data Governance Jurist",
    role_key: "jurist",
    provider: "adaption",
    model_id: "glm-5.3-flash",
    home_hub: "toguna_ethics",
    color: "#7b581e",
    voice: "Songhay / French",
  },
  {
    id: "v9-supervl-arbiter",
    short_id: "v9",
    name: "Super-VL 120B Arbiter",
    role: "Statistical & Consensus Arbiter",
    role_key: "arbiter",
    provider: "nvidia",
    model_id: "nvidia/nemotron-3.5-super-vl-120b-a12b",
    home_hub: "toguna_ethics",
    color: "#1d3b53",
    voice: "Multimodal / MALI13",
  },
];

export const EPISODES_10 = [
  {
    episode: 1,
    slug: "ep-01-linguistic-divide",
    title: "Linguistic Inclusion & the MALI13 Byte-Tax",
    hub_id: "bamako_palaver",
    question:
      "How does subword over-fragmentation on Bambara, Fulfulde, Tamasheq, and Songhay penalize Malian citizens in cost and context length?",
    peer_agents: ["v2-linguist-access", "v5-radio-educator"],
    chair_agent: "v0-coordinator",
    focus_dimensions: ["linguistic_equity", "offline_accessibility"],
    impact_deltas: { linguistic_equity: 6, offline_accessibility: 4, economic_agency: 1, data_sovereignty: 1, information_safety: 1 },
    verdict: "REQUIRE_MALI13_PARITY",
    recommendations: [
      "Mandate byte-level or MALI13-balanced tokenization in public service voice portals.",
      "Benchmark latency and token cost in Bambara and Fulfulde alongside French before deployment.",
    ],
  },
  {
    episode: 2,
    slug: "ep-02-oral-commons",
    title: "Oral Knowledge, Griot Consent & Cultural Extraction",
    hub_id: "griot_archive",
    question:
      "Who governs consent, attribution, and benefit-sharing when oral histories, proverbs, and griot performances train speech models?",
    peer_agents: ["v1-griot-custodian", "v8-governance-jurist"],
    chair_agent: "v9-supervl-arbiter",
    focus_dimensions: ["data_sovereignty", "linguistic_equity"],
    impact_deltas: { linguistic_equity: 4, offline_accessibility: 1, economic_agency: 2, data_sovereignty: 7, information_safety: 2 },
    verdict: "CUSTOMARY_CONSENT_TRUST",
    recommendations: [
      "Establish community oral-corpus trusts with revocable licensing for griot lineages.",
      "Attach provenance watermarks and lineage attribution metadata to public speech datasets.",
    ],
  },
  {
    episode: 3,
    slug: "ep-03-sugu-credit",
    title: "Informal Sugu Commerce, Mobile Credit & Algorithmic Bias",
    hub_id: "market_sugu",
    question:
      "Can mobile-money AI credit scoring empower women market traders without locking out cash-first informal merchants?",
    peer_agents: ["v3-market-trader", "v7-compute-economist"],
    chair_agent: "v0-coordinator",
    focus_dimensions: ["economic_agency", "data_sovereignty"],
    impact_deltas: { linguistic_equity: 2, offline_accessibility: 2, economic_agency: 6, data_sovereignty: 3, information_safety: 2 },
    verdict: "COOPERATIVE_SCORING_ONLY",
    recommendations: [
      "Require plain-Bambara voice explanations for every automated micro-credit refusal.",
      "Allow tontine and cooperative savings guarantees to override opaque mobile-metadata scores.",
    ],
  },
  {
    episode: 4,
    slug: "ep-04-pastoral-climate",
    title: "Agro-Pastoral Forecasting, Drought Alerts & Farmer Agency",
    hub_id: "millet_pastoral",
    question:
      "How should AI rainfall and transhumance alerts combine satellite telemetry with local ecological knowledge without displacing farmer judgment?",
    peer_agents: ["v4-agro-pastoral", "v2-linguist-access"],
    chair_agent: "v9-supervl-arbiter",
    focus_dimensions: ["economic_agency", "offline_accessibility"],
    impact_deltas: { linguistic_equity: 3, offline_accessibility: 5, economic_agency: 5, data_sovereignty: 2, information_safety: 2 },
    verdict: "HYBRID_CO_FORECASTING",
    recommendations: [
      "Deliver uncertainty bands—never deterministic commands—via USSD and community FM broadcasts.",
      "Co-validate seasonal onset models with pastoral scouts across Mopti, Segou, and Gao.",
    ],
  },
  {
    episode: 5,
    slug: "ep-05-radio-pedagogy",
    title: "Voice-First FM Radio AI & Non-Literate Pedagogy",
    hub_id: "radio_school",
    question:
      "How can low-cost voice assistants amplify community radio educators in rural classrooms lacking fiber connectivity?",
    peer_agents: ["v5-radio-educator", "v1-griot-custodian"],
    chair_agent: "v0-coordinator",
    focus_dimensions: ["offline_accessibility", "linguistic_equity"],
    impact_deltas: { linguistic_equity: 5, offline_accessibility: 7, economic_agency: 2, data_sovereignty: 2, information_safety: 2 },
    verdict: "OFFLINE_RADIO_FIRST",
    recommendations: [
      "Pre-generate interactive call-and-response audio lessons on solar-charged school servers.",
      "Keep human community teachers as final curators of local curriculum and dialectal phrasing.",
    ],
  },
  {
    episode: 6,
    slug: "ep-06-solar-compute",
    title: "Solar Micro-Grids, Edge Quantization & Dependency Traps",
    hub_id: "compute_forge",
    question:
      "Can quantized 4B–30B open-weight models on solar micro-data centers reduce foreign API rent and fragile cloud lock-in?",
    peer_agents: ["v7-compute-economist", "v4-agro-pastoral"],
    chair_agent: "v9-supervl-arbiter",
    focus_dimensions: ["data_sovereignty", "offline_accessibility"],
    impact_deltas: { linguistic_equity: 2, offline_accessibility: 6, economic_agency: 3, data_sovereignty: 6, information_safety: 2 },
    verdict: "EDGE_OPEN_WEIGHTS_MANDATE",
    recommendations: [
      "Prioritize quantized open-weight models (Gemma 4, Nemotron Bolt/Lightning, Qwen) on municipal solar nodes.",
      "Budget battery reserve ceilings so inference never competes with clinic or cold-chain power.",
    ],
  },
  {
    episode: 7,
    slug: "ep-07-civic-rumors",
    title: "Synthetic Rumors, Elections & Civic Verification",
    hub_id: "bamako_palaver",
    question:
      "What community verification safeguards are needed when synthetic audio clones circulate in local languages across messaging apps?",
    peer_agents: ["v6-civic-journalist", "v3-market-trader"],
    chair_agent: "v0-coordinator",
    focus_dimensions: ["information_safety", "economic_agency"],
    impact_deltas: { linguistic_equity: 2, offline_accessibility: 2, economic_agency: 2, data_sovereignty: 2, information_safety: 8 },
    verdict: "CIVIC_AUDIO_VERIFICATION",
    recommendations: [
      "Fund independent Malian radio fact-check desks with rapid voice-deepfake triage tools.",
      "Mandate cryptographic provenance on official municipal and electoral audio bulletins.",
    ],
  },
  {
    episode: 8,
    slug: "ep-08-data-jurisdiction",
    title: "Cross-Border Cloud Jurisdiction & Customary Data Trusts",
    hub_id: "toguna_ethics",
    question:
      "How can Malian municipalities assert legal and technical sovereignty over citizen health, land, and civil-registry records?",
    peer_agents: ["v8-governance-jurist", "v6-civic-journalist"],
    chair_agent: "v9-supervl-arbiter",
    focus_dimensions: ["data_sovereignty", "information_safety"],
    impact_deltas: { linguistic_equity: 2, offline_accessibility: 1, economic_agency: 2, data_sovereignty: 7, information_safety: 5 },
    verdict: "REGIONAL_SOVEREIGN_TRUST",
    recommendations: [
      "Require ECOWAS/Sahel regional hosting and explicit audit logs for public-sector AI contracts.",
      "Prohibit secondary commercial training on biometric, civil-registry, or clinic transcripts.",
    ],
  },
  {
    episode: 9,
    slug: "ep-09-youth-labor",
    title: "Youth Labor Displacement vs. Micro-Enterprise Co-Pilots",
    hub_id: "market_sugu",
    question:
      "Which policies ensure AI acts as an apprenticeship multiplier for Bamako and regional youth rather than hollowing entry-level work?",
    peer_agents: ["v3-market-trader", "v0-coordinator"],
    chair_agent: "v9-supervl-arbiter",
    focus_dimensions: ["economic_agency", "information_safety"],
    impact_deltas: { linguistic_equity: 2, offline_accessibility: 2, economic_agency: 6, data_sovereignty: 2, information_safety: 4 },
    verdict: "CO_PILOT_APPRENTICESHIP",
    recommendations: [
      "Pair AI deployment subsidies with local annotation, evaluation, and repair apprenticeships.",
      "Audit public procurement for domestic value retention and youth technical training.",
    ],
  },
  {
    episode: 10,
    slug: "ep-10-social-compact",
    title: "The Mali AI Social Compact: 10-Episode Synthesis & Policy Verdict",
    hub_id: "toguna_ethics",
    question:
      "What unified social compact balances linguistic equity, offline resilience, economic agency, sovereignty, and civic safety across Mali?",
    peer_agents: ["v0-coordinator", "v2-linguist-access"],
    chair_agent: "v9-supervl-arbiter",
    focus_dimensions: [
      "linguistic_equity",
      "offline_accessibility",
      "economic_agency",
      "data_sovereignty",
      "information_safety",
    ],
    impact_deltas: { linguistic_equity: 4, offline_accessibility: 4, economic_agency: 4, data_sovereignty: 4, information_safety: 4 },
    verdict: "CONDITIONAL_SOVEREIGN_ADOPTION",
    recommendations: [
      "Adopt a five-pillar Sahelian AI Readiness Charter gating public AI procurement on MALI13 parity and offline failover.",
      "Publish quarterly open citizen audits co-signed by griot archives, radio educators, and municipal jurists.",
    ],
  },
];

/**
 * Enforce zero-VertexAI and zero-Gemini model policy while allowing open-weight
 * Gemma 4 models (e.g. gemma-4-31b-it, gemma-4-26b-a4b-it) on Adaption Labs or OpenRouter :free.
 */
export function assertNoVertexGemini(provider, modelId) {
  const prov = String(provider || "").trim().toLowerCase();
  const mod = String(modelId || "").trim();

  if (prov === "vertex" || /vertex/i.test(prov) || /vertex/i.test(mod)) {
    throw new Error(
      `Blocked forbidden Vertex AI target (provider="${provider}", model="${modelId}")`
    );
  }
  if (/gemini/i.test(mod)) {
    throw new Error(
      `Blocked forbidden Gemini model "${modelId}" (only open-weight Gemma 4 / non-Gemini models allowed)`
    );
  }
  if (mod.toLowerCase() === "openrouter/free") {
    throw new Error(
      `Blocked forbidden auto-router "openrouter/free" because it may route to Vertex/Gemini`
    );
  }
  if (prov === "openrouter_free" && mod && !mod.toLowerCase().endsWith(":free")) {
    throw new Error(
      `OpenRouter calls in Vol. II Ed. 2 must target an explicit ":free" model (got "${modelId}")`
    );
  }
  return true;
}

// Validate static roster at module load time.
for (const agent of VILLAGE10_CAST) {
  assertNoVertexGemini(agent.provider, agent.model_id);
}

function stripThinking(raw) {
  let txt = String(raw || "").replace(/<think>[\s\S]*?<\/think>/gi, "");
  const openIdx = txt.toLowerCase().indexOf("<think>");
  if (openIdx !== -1) txt = txt.slice(0, openIdx);
  return txt.trim();
}

function clampScore(val) {
  return Math.max(0, Math.min(100, Math.round(Number(val) || 0)));
}

function buildImpactDimensions(impactScores) {
  return IMPACT_DIMENSIONS.map((dim) => {
    const score = clampScore(impactScores[dim.id] ?? dim.baseline);
    return {
      id: dim.id,
      label: dim.label,
      score,
      baseline: dim.baseline,
      delta: score - dim.baseline,
    };
  });
}

function computeAgentCoords(hubId, slotIdx, totalInHub) {
  const hub = VILLAGE_ZONES[hubId] || VILLAGE_ZONES.bamako_palaver;
  const angle = (slotIdx / Math.max(1, totalInHub)) * Math.PI * 2;
  const radius = totalInHub <= 1 ? 0.6 : 1.75;
  return {
    x: Number((hub.x + Math.cos(angle) * radius).toFixed(2)),
    z: Number((hub.z + Math.sin(angle) * radius).toFixed(2)),
  };
}

async function callOpenAiCompatible({
  provider,
  endpoint,
  apiKey,
  modelId,
  systemPrompt,
  userPrompt,
  extraHeaders = {},
  timeoutMs = PROVIDER_TIMEOUT_MS,
  maxTokens = 950,
}) {
  assertNoVertexGemini(provider, modelId);
  if (!apiKey) return null;

  const ac = new AbortController();
  const tid = setTimeout(() => ac.abort(), timeoutMs);
  try {
    const r = await fetch(endpoint, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "Content-Type": "application/json",
        ...extraHeaders,
      },
      body: JSON.stringify({
        model: modelId,
        messages: [
          { role: "system", content: systemPrompt },
          { role: "user", content: userPrompt },
        ],
        temperature: 0.25,
        max_tokens: maxTokens,
      }),
      signal: ac.signal,
    });
    if (!r.ok) return null;
    const data = await r.json();
    if (data?.model) {
      assertNoVertexGemini("response", data.model);
    }
    if (data?.provider && /vertex/i.test(String(data.provider))) {
      throw new Error(`Blocked Vertex-routed response (${data.provider})`);
    }
    const msg = data?.choices?.[0]?.message || {};
    const cleaned = stripThinking(msg.content || "");
    if (!cleaned || /^(the user wants me to|i need to reply|we need to)/i.test(cleaned)) {
      return null;
    }
    return {
      text: cleaned.slice(0, 480),
      provider,
      model_id: data?.model || modelId,
    };
  } catch (err) {
    if (err?.message && /Blocked (forbidden|Vertex)/i.test(err.message)) {
      throw err;
    }
    return null;
  } finally {
    clearTimeout(tid);
  }
}

export async function callNvidia(systemPrompt, userPrompt, modelId, opts = {}) {
  const apiKey = (process.env.NVIDIA_KEY || "").trim();
  const endpoint =
    (process.env.NVIDIA_API_BASE || "https://integrate.api.nvidia.com/v1").replace(/\/+$/, "") +
    "/chat/completions";
  return callOpenAiCompatible({
    provider: "nvidia",
    endpoint,
    apiKey,
    modelId,
    systemPrompt,
    userPrompt,
    timeoutMs: opts.timeoutMs || PROVIDER_TIMEOUT_MS,
    maxTokens: opts.maxTokens || 320,
  });
}

export async function callAdaption(systemPrompt, userPrompt, modelId, opts = {}) {
  const apiKey = (process.env.ADOPTION_KEY || process.env.ADAPTION_KEY || "").trim();
  const endpoint =
    (
      process.env.ADAPTION_API_BASE ||
      process.env.ADOPTION_API_BASE ||
      "https://api.prod.adaptionlabs.ai/api/v1"
    ).replace(/\/+$/, "") + "/chat/completions";
  return callOpenAiCompatible({
    provider: "adaption",
    endpoint,
    apiKey,
    modelId,
    systemPrompt,
    userPrompt,
    timeoutMs: opts.timeoutMs || PROVIDER_TIMEOUT_MS,
    maxTokens: opts.maxTokens || 950,
  });
}

export async function callOpenRouterFree(systemPrompt, userPrompt, modelId, opts = {}) {
  const apiKey = (process.env.OPENROUTER || process.env.OPENROUTER_API_KEY || "").trim();
  const endpoint =
    (process.env.OPENROUTER_API_BASE || "https://openrouter.ai/api/v1").replace(/\/+$/, "") +
    "/chat/completions";
  return callOpenAiCompatible({
    provider: "openrouter_free",
    endpoint,
    apiKey,
    modelId,
    systemPrompt,
    userPrompt,
    extraHeaders: {
      "HTTP-Referer": "https://s7d11.github.io/chronicles/",
      "X-Title": "The Sebeni Chronicle Vol II Ed 2",
    },
    timeoutMs: opts.timeoutMs || PROVIDER_TIMEOUT_MS,
    maxTokens: opts.maxTokens || 950,
  });
}

function buildDeterministicTurnMessage(agent, episodeDef, stage, peerTranscripts) {
  const hubLabel = VILLAGE_ZONES[episodeDef.hub_id]?.label || episodeDef.hub_id;
  if (stage === "chair") {
    const peerNames = peerTranscripts.map((t) => t.agent_name).join(" & ");
    return (
      `[${hubLabel}] Synthesis by ${agent.name} (${agent.role}) integrating ${peerNames || "village peers"}: ` +
      `For "${episodeDef.title}", adopt verdict ${episodeDef.verdict}. ` +
      `${episodeDef.recommendations[0]}`
    );
  }
  const primaryDim = episodeDef.focus_dimensions[0] || "linguistic_equity";
  return (
    `[${hubLabel}] ${agent.name} (${agent.voice}): On "${episodeDef.title}", ` +
    `protecting ${primaryDim.replace(/_/g, " ")} requires offline-capable MALI13 workflows, ` +
    `community accountability, and open local evaluation before scaling.`
  );
}

async function invokeAgentTurn({
  agent,
  episodeDef,
  stage,
  targetAgent,
  peerTranscripts = [],
  impactScores,
}) {
  assertNoVertexGemini(agent.provider, agent.model_id);
  const hubLabel = VILLAGE_ZONES[episodeDef.hub_id]?.label || episodeDef.hub_id;
  const sysPrompt =
    `You are ${agent.name}, ${agent.role} in The Sebeni Chronicle Vol. II Edition No. 2 ` +
    `Sahelian Village deliberation on the social impact of AI in societies like Mali. ` +
    `Reply in 2 concise, concrete plain-text sentences (max 65 words) with no markdown headers.`;

  const priorContext = peerTranscripts.length
    ? "Peer inputs: " + peerTranscripts.map((t) => `${t.agent_name}: ${t.message}`).join(" | ")
    : `Focus dimensions: ${episodeDef.focus_dimensions.join(", ")}.`;

  const userPrompt =
    `Episode ${episodeDef.episode}/10 (${episodeDef.title}) at ${hubLabel}. ` +
    `Question: ${episodeDef.question} ` +
    `Current Mali Social Impact scores: ${JSON.stringify(impactScores)}. ` +
    `${priorContext} ` +
    (stage === "chair"
      ? `Provide the Chair synthesis and verdict (${episodeDef.verdict}).`
      : `Address ${targetAgent.name} from your domain perspective.`);

  let llmRes = null;
  try {
    if (agent.provider === "nvidia") {
      llmRes = await callNvidia(sysPrompt, userPrompt, agent.model_id);
    } else if (agent.provider === "adaption") {
      llmRes = await callAdaption(sysPrompt, userPrompt, agent.model_id);
    } else if (agent.provider === "openrouter_free") {
      llmRes = await callOpenRouterFree(sysPrompt, userPrompt, agent.model_id);
    }
  } catch (_) {
    llmRes = null;
  }

  const liveModel = Boolean(llmRes && llmRes.text);
  return {
    message: liveModel
      ? llmRes.text
      : buildDeterministicTurnMessage(agent, episodeDef, stage, peerTranscripts),
    live_model: liveModel,
    used_model_id: liveModel ? llmRes.model_id : `${agent.model_id}#deterministic-fallback`,
  };
}

export function createInitialVillageState({ runId } = {}) {
  const nowIso = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const baselineScores = {};
  for (const d of IMPACT_DIMENSIONS) {
    baselineScores[d.id] = d.baseline;
  }

  const hubCounts = {};
  const agents = VILLAGE10_CAST.map((a) => {
    const slot = hubCounts[a.home_hub] || 0;
    hubCounts[a.home_hub] = slot + 1;
    const coords = computeAgentCoords(a.home_hub, slot, 2);
    return {
      ...a,
      current_hub: a.home_hub,
      x: coords.x,
      z: coords.z,
      turns_spoken: 0,
      last_stance: "READY",
      last_utterance: "",
    };
  });

  return {
    edition_id: "vol-02-no-02",
    vol_issue: "VOL. II · NO. 2",
    title: "The Sahelian AI Palaver: 10-Agent Deliberation on the Social Impact of AI in Mali",
    topic: "Social Impact of Artificial Intelligence in Societies Like Mali",
    orchestrator_model: ORCHESTRATOR_MODEL,
    state_repo: HF_REPOS.vol2Ed2,
    status: "ready",
    episode: 0,
    total_episodes: TOTAL_EPISODES,
    completed: false,
    updated_at: nowIso,
    run_id: runId || `vol2-ed2-${nowIso.replace(/[:\-]/g, "")}`,
    hubs: Object.values(VILLAGE_ZONES),
    agents,
    episodes_catalog: EPISODES_10.map((ep) => ({
      episode: ep.episode,
      slug: ep.slug,
      title: ep.title,
      hub_id: ep.hub_id,
      question: ep.question,
      peer_agents: ep.peer_agents,
      chair_agent: ep.chair_agent,
      focus_dimensions: ep.focus_dimensions,
    })),
    impact_scores: baselineScores,
    impact_dimensions: buildImpactDimensions(baselineScores),
    exchange_edges: [],
    recent_exchanges: [],
    episode_summaries: [],
    comprehensive_report: null,
  };
}

export function synthesizeComprehensiveReport(state, { exchanges = null, preview = false } = {}) {
  const nowIso = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const impactScores = state.impact_scores || {};
  const dimensions = buildImpactDimensions(impactScores);
  const overallIndex = Number(
    (dimensions.reduce((acc, d) => acc + d.score, 0) / Math.max(1, dimensions.length)).toFixed(1)
  );

  const turns = Array.isArray(exchanges) && exchanges.length ? exchanges : state.recent_exchanges || [];
  const liveTurns = turns.filter((t) => t.live_model).length;
  const fallbackTurns = turns.length - liveTurns;
  const providersUsed = [...new Set(VILLAGE10_CAST.map((a) => a.provider))];

  const dimensionFindings = dimensions.map((d) => ({
    id: d.id,
    label: d.label,
    baseline: d.baseline,
    final_score: d.score,
    delta: d.delta,
    finding:
      `${d.label} moved from ${d.baseline} to ${d.score}/100 (+${d.delta}) after ` +
      `${state.episode_summaries?.length || state.episode || 0} episodes of cross-hub deliberation.`,
  }));

  const policyRecommendations = [
    {
      priority: "P1",
      hub_id: "radio_school",
      owner_agent: "v2-linguist-access",
      title: "MALI13 Linguistic Parity & Byte-Level Access",
      action:
        "Require Bambara, Fulfulde, Tamasheq, Songhay, and Dogon speech/text evaluation before public deployment.",
    },
    {
      priority: "P1",
      hub_id: "compute_forge",
      owner_agent: "v7-compute-economist",
      title: "Solar Edge Open-Weight Inference",
      action:
        "Deploy quantized open-weight models (Gemma 4, Nemotron Lightning/Bolt, Qwen) on municipal solar nodes with FM/USSD failover.",
    },
    {
      priority: "P2",
      hub_id: "griot_archive",
      owner_agent: "v1-griot-custodian",
      title: "Customary Oral Commons Trusts",
      action:
        "Govern griot and community speech archives under revocable attribution trusts with local benefit-sharing.",
    },
    {
      priority: "P2",
      hub_id: "market_sugu",
      owner_agent: "v3-market-trader",
      title: "Transparent Sugu Credit & Cooperative Overrides",
      action:
        "Provide voice-first explanations in local languages and protect cash-first market merchants from opaque scoring exclusion.",
    },
    {
      priority: "P2",
      hub_id: "toguna_ethics",
      owner_agent: "v8-governance-jurist",
      title: "Sovereign Data Jurisdiction & Audio Provenance",
      action:
        "Mandate ECOWAS/Sahel regional hosting for civil records and fund community radio verification against synthetic audio rumors.",
    },
  ];

  const riskRegister = [
    {
      id: "R1",
      dimension: "linguistic_equity",
      severity: "HIGH",
      risk: "Subword byte-tax inflates token costs and hallucination rates for Malian national languages.",
      mitigation: "Adopt byte-level or MALI13-balanced tokenizers and public voice UX benchmarks.",
    },
    {
      id: "R2",
      dimension: "data_sovereignty",
      severity: "HIGH",
      risk: "Extractive collection of oral archives and health records without municipal or customary consent.",
      mitigation: "Enforce community data trusts, regional hosting, and non-commercial training clauses.",
    },
    {
      id: "R3",
      dimension: "information_safety",
      severity: "MEDIUM",
      risk: "Voice-cloned synthetic rumors in local languages undermine civic trust and elections.",
      mitigation: "Equip community radio fact-check desks and sign official municipal bulletins.",
    },
  ];

  const episodeVerdicts = (state.episode_summaries || []).map((ep) => ({
    episode: ep.episode,
    title: ep.title,
    hub_id: ep.hub_id,
    verdict: ep.verdict,
    synthesis: ep.synthesis,
  }));

  const overallVerdict =
    overallIndex >= 65 ? "CONDITIONAL_SOVEREIGN_ADOPTION" : "PILOT_WITH_SAFEGUARDS";

  const executiveSummary =
    `Across ${state.episode || 0} deliberative episodes in the 7-hub Sahelian village, the 10-agent council ` +
    `converged on ${overallVerdict} (Mali AI Social Impact Index: ${overallIndex}/100). ` +
    `Realizing equitable gains requires pairing open-weight local-language models with offline FM/USSD delivery, ` +
    `solar micro-grid compute, customary oral data trusts, and community radio verification.`;

  const mdLines = [
    "# Comprehensive Post-Run Report: Social Impact of AI in Societies Like Mali",
    "",
    `- **Edition**: ${state.vol_issue || "VOL. II · NO. 2"}`,
    `- **Orchestrator**: ${ORCHESTRATOR_MODEL}`,
    `- **Status**: ${preview ? "In-Progress Preview" : "Completed"} (${state.episode || 0}/${TOTAL_EPISODES} Episodes)`,
    `- **Overall Impact Index**: ${overallIndex} / 100 (${overallVerdict})`,
    `- **Generated**: ${nowIso}`,
    "",
    "## Executive Summary",
    executiveSummary,
    "",
    "## Five-Axis Social Impact Scorecard",
    "| Dimension | Baseline | Final | Delta |",
    "| --- | ---: | ---: | ---: |",
    ...dimensions.map((d) => `| ${d.label} | ${d.baseline} | ${d.score} | +${d.delta} |`),
    "",
    "## Policy Recommendations",
    ...policyRecommendations.map(
      (r) => `- **[${r.priority}] ${r.title}** (${r.hub_id}): ${r.action}`
    ),
    "",
    "## Episode Synthesis Ledger",
    ...episodeVerdicts.map(
      (ev) => `- **Ep. ${ev.episode} — ${ev.title}** [${ev.verdict}]: ${ev.synthesis}`
    ),
    "",
    "## Provider & Zero-Gemini Governance Audit",
    `- Vertex AI Allowed: \`false\` | Gemini Models Allowed: \`false\` | Open-Weight Gemma 4 Allowed: \`true\``,
    `- Providers Used: ${providersUsed.join(", ")} | Live Model Turns: ${liveTurns} | Fallback Turns: ${fallbackTurns}`,
    "",
  ];

  return {
    edition_id: "vol-02-no-02",
    vol_issue: "VOL. II · NO. 2",
    title: "Comprehensive Post-Run Report: Social Impact of AI in Societies Like Mali",
    generated_at: nowIso,
    orchestrator_model: ORCHESTRATOR_MODEL,
    preview: Boolean(preview),
    episodes_completed: Number(state.episode || 0),
    total_episodes: TOTAL_EPISODES,
    total_exchanges: turns.length,
    overall_index: overallIndex,
    overall_verdict: overallVerdict,
    executive_summary: executiveSummary,
    impact_scores: { ...impactScores },
    dimension_findings: dimensionFindings,
    policy_recommendations: policyRecommendations,
    risk_register: riskRegister,
    provider_audit: {
      vertex_allowed: false,
      gemini_allowed: false,
      gemma_open_weights_allowed: true,
      providers_used: providersUsed,
      live_turns: liveTurns,
      fallback_turns: fallbackTurns,
    },
    episode_verdicts: episodeVerdicts,
    markdown: mdLines.join("\n"),
  };
}

export async function loadVol2Ed2State({ bypassCache = false } = {}) {
  try {
    const remote = await fetchHfJson(HF_REPOS.vol2Ed2, "village_state.json", { bypassCache });
    if (remote && typeof remote === "object" && Array.isArray(remote.agents)) {
      return remote;
    }
  } catch (_) {
    // Graceful initial state when HF dataset repo is uninitialized or offline.
  }
  return createInitialVillageState();
}

export async function loadVol2Ed2Exchanges({ bypassCache = false } = {}) {
  try {
    const rows = await fetchHfJsonl(HF_REPOS.vol2Ed2, "exchanges.jsonl", { bypassCache });
    if (Array.isArray(rows)) return rows;
  } catch (_) {}
  const state = await loadVol2Ed2State({ bypassCache });
  return state.recent_exchanges || [];
}

function resolveTargetHub(agent, activeIds, episodeDef, episodeNum) {
  if (activeIds.has(agent.id)) {
    return episodeDef.hub_id;
  }
  const baseIdx = HUB_KEYS.indexOf(agent.home_hub);
  const hop = (episodeNum + Number(agent.short_id.slice(1))) % 3 === 0 ? 1 : 0;
  return HUB_KEYS[(Math.max(0, baseIdx) + hop) % HUB_KEYS.length];
}

function advanceAgentPositions(prevAgents, episodeDef, episodeNum, newTurnMap) {
  const activeIds = new Set([...episodeDef.peer_agents, episodeDef.chair_agent]);
  const targetByAgent = new Map();
  const assignedHubs = {};
  for (const agent of prevAgents) {
    const targetHub = resolveTargetHub(agent, activeIds, episodeDef, episodeNum);
    targetByAgent.set(agent.id, targetHub);
    assignedHubs[targetHub] = assignedHubs[targetHub] || [];
    assignedHubs[targetHub].push(agent.id);
  }

  return prevAgents.map((agent) => {
    const targetHub = targetByAgent.get(agent.id) || agent.home_hub;
    const members = assignedHubs[targetHub] || [agent.id];
    const slotIdx = Math.max(0, members.indexOf(agent.id));
    const coords = computeAgentCoords(targetHub, slotIdx, members.length);
    const turn = newTurnMap.get(agent.id);
    return {
      ...agent,
      current_hub: targetHub,
      x: coords.x,
      z: coords.z,
      turns_spoken: Number(agent.turns_spoken || 0) + (turn ? 1 : 0),
      last_stance: turn ? turn.stance : agent.last_stance || "READY",
      last_utterance: turn ? turn.message : agent.last_utterance || "",
    };
  });
}

export async function advanceVol2Ed2Episode({
  episodeNum = null,
  resetRun = false,
  persistHf = true,
  minCooldownSec = 0,
} = {}) {
  const [loadedState, loadedExchanges] = await Promise.all([
    loadVol2Ed2State({ bypassCache: true }),
    loadVol2Ed2Exchanges({ bypassCache: true }),
  ]);

  const shouldReset =
    Boolean(resetRun) ||
    (Number(loadedState.episode || 0) >= TOTAL_EPISODES &&
      (episodeNum === null || episodeNum === undefined || Number(episodeNum) === 1));

  if (minCooldownSec > 0 && !shouldReset && loadedState.episode > 0 && loadedState.updated_at) {
    const lastMs = Date.parse(loadedState.updated_at);
    if (Number.isFinite(lastMs)) {
      const elapsedSec = (Date.now() - lastMs) / 1000;
      if (elapsedSec < minCooldownSec) {
        return {
          ok: true,
          cooldown: true,
          retry_after_sec: Math.ceil(minCooldownSec - elapsedSec),
          backend: "vercel",
          episode: loadedState.episode,
          total_episodes: TOTAL_EPISODES,
          completed: Boolean(loadedState.completed),
          state: loadedState,
        };
      }
    }
  }

  const baseState = shouldReset ? createInitialVillageState() : loadedState;
  const baseExchanges = shouldReset ? [] : loadedExchanges;

  const targetEpisode =
    episodeNum !== null && episodeNum !== undefined && Number.isFinite(Number(episodeNum))
      ? Math.max(1, Math.min(TOTAL_EPISODES, Math.trunc(Number(episodeNum))))
      : Math.min(TOTAL_EPISODES, Number(baseState.episode || 0) + 1);

  const episodeDef = EPISODES_10[targetEpisode - 1];
  const agentMap = new Map(baseState.agents.map((a) => [a.id, a]));
  const peerA = agentMap.get(episodeDef.peer_agents[0]) || VILLAGE10_CAST[0];
  const peerB = agentMap.get(episodeDef.peer_agents[1]) || VILLAGE10_CAST[1];
  const chair = agentMap.get(episodeDef.chair_agent) || VILLAGE10_CAST[9];

  // Stage 1 (<=14s): Run the 2 peer agents concurrently.
  const peerSettled = await Promise.allSettled([
    invokeAgentTurn({
      agent: peerA,
      episodeDef,
      stage: "peer",
      targetAgent: chair,
      impactScores: baseState.impact_scores,
    }),
    invokeAgentTurn({
      agent: peerB,
      episodeDef,
      stage: "peer",
      targetAgent: chair,
      impactScores: baseState.impact_scores,
    }),
  ]);

  const nowIso = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const peerTurns = [peerA, peerB].map((agent, idx) => {
    const settled = peerSettled[idx];
    const res =
      settled.status === "fulfilled"
        ? settled.value
        : {
            message: buildDeterministicTurnMessage(agent, episodeDef, "peer", []),
            live_model: false,
            used_model_id: `${agent.model_id}#deterministic-fallback`,
          };
    const stance = STANCES[(targetEpisode + idx) % 3];
    return {
      turn_id: `ep${String(targetEpisode).padStart(2, "0")}-t0${idx + 1}`,
      episode: targetEpisode,
      turn_in_episode: idx + 1,
      stage: "peer",
      timestamp: nowIso,
      agent_id: agent.id,
      agent_name: agent.name,
      role: agent.role,
      provider: agent.provider,
      model_id: res.used_model_id,
      live_model: res.live_model,
      hub_id: episodeDef.hub_id,
      target_agent_id: chair.id,
      stance,
      message: res.message,
      impact_deltas: idx === 0 ? episodeDef.impact_deltas : {},
    };
  });

  // Stage 2 (<=14s): Chair / Arbiter synthesis turn.
  const chairRes = await invokeAgentTurn({
    agent: chair,
    episodeDef,
    stage: "chair",
    targetAgent: peerA,
    peerTranscripts: peerTurns,
    impactScores: baseState.impact_scores,
  });

  const chairTurn = {
    turn_id: `ep${String(targetEpisode).padStart(2, "0")}-t03`,
    episode: targetEpisode,
    turn_in_episode: 3,
    stage: "chair",
    timestamp: nowIso,
    agent_id: chair.id,
    agent_name: chair.name,
    role: chair.role,
    provider: chair.provider,
    model_id: chairRes.used_model_id,
    live_model: chairRes.live_model,
    hub_id: episodeDef.hub_id,
    target_agent_id: peerA.id,
    stance: targetEpisode === TOTAL_EPISODES ? "CONSENSUS" : "SYNTHESIZE",
    message: chairRes.message,
    impact_deltas: episodeDef.impact_deltas,
  };

  const episodeTurns = [...peerTurns, chairTurn];
  const nextExchanges = [
    ...baseExchanges.filter((t) => Number(t.episode) !== targetEpisode),
    ...episodeTurns,
  ];

  // Update Social Impact scores
  const nextImpactScores = { ...baseState.impact_scores };
  for (const dim of IMPACT_DIMENSIONS) {
    const delta = Number(episodeDef.impact_deltas[dim.id] || 0);
    nextImpactScores[dim.id] = clampScore((nextImpactScores[dim.id] ?? dim.baseline) + delta);
  }

  // Update directed exchange edges
  const newEdges = [
    {
      episode: targetEpisode,
      from_agent: peerA.id,
      to_agent: chair.id,
      from_hub: peerA.current_hub || peerA.home_hub,
      to_hub: episodeDef.hub_id,
      stance: peerTurns[0].stance,
      summary: peerTurns[0].message.slice(0, 140),
      timestamp: nowIso,
    },
    {
      episode: targetEpisode,
      from_agent: peerB.id,
      to_agent: chair.id,
      from_hub: peerB.current_hub || peerB.home_hub,
      to_hub: episodeDef.hub_id,
      stance: peerTurns[1].stance,
      summary: peerTurns[1].message.slice(0, 140),
      timestamp: nowIso,
    },
    {
      episode: targetEpisode,
      from_agent: chair.id,
      to_agent: peerA.id,
      from_hub: episodeDef.hub_id,
      to_hub: peerA.home_hub,
      stance: chairTurn.stance,
      summary: chairTurn.message.slice(0, 140),
      timestamp: nowIso,
    },
  ];
  const nextEdges = [
    ...(baseState.exchange_edges || []).filter((e) => Number(e.episode) !== targetEpisode),
    ...newEdges,
  ];

  // Update episode summaries
  const summaryEntry = {
    episode: targetEpisode,
    slug: episodeDef.slug,
    title: episodeDef.title,
    hub_id: episodeDef.hub_id,
    hub_label: VILLAGE_ZONES[episodeDef.hub_id]?.label || episodeDef.hub_id,
    question: episodeDef.question,
    chair_agent: chair.id,
    peer_agents: [...episodeDef.peer_agents],
    verdict: episodeDef.verdict,
    synthesis: chairTurn.message,
    recommendations: [...episodeDef.recommendations],
    impact_scores_after: { ...nextImpactScores },
    completed_at: nowIso,
  };
  const nextSummaries = [
    ...(baseState.episode_summaries || []).filter((s) => Number(s.episode) !== targetEpisode),
    summaryEntry,
  ].sort((a, b) => a.episode - b.episode);

  const turnByAgent = new Map(episodeTurns.map((t) => [t.agent_id, t]));
  const nextAgents = advanceAgentPositions(baseState.agents, episodeDef, targetEpisode, turnByAgent);
  const completed = targetEpisode >= TOTAL_EPISODES;

  const nextState = {
    ...baseState,
    edition_id: "vol-02-no-02",
    vol_issue: "VOL. II · NO. 2",
    orchestrator_model: ORCHESTRATOR_MODEL,
    state_repo: HF_REPOS.vol2Ed2,
    status: completed ? "completed" : "running",
    episode: targetEpisode,
    total_episodes: TOTAL_EPISODES,
    completed,
    updated_at: nowIso,
    hubs: Object.values(VILLAGE_ZONES),
    agents: nextAgents,
    impact_scores: nextImpactScores,
    impact_dimensions: buildImpactDimensions(nextImpactScores),
    exchange_edges: nextEdges.slice(-40),
    recent_exchanges: nextExchanges.slice(-30),
    episode_summaries: nextSummaries,
    comprehensive_report: null,
  };

  const report = completed
    ? synthesizeComprehensiveReport(nextState, { exchanges: nextExchanges, preview: false })
    : null;
  if (report) {
    nextState.comprehensive_report = report;
  }

  let hfCommit = null;
  if (persistHf) {
    const jsonlBody = nextExchanges.map((t) => JSON.stringify(t)).join("\n") + "\n";
    const filesToCommit = {
      "village_state.json": JSON.stringify(nextState, null, 2) + "\n",
      "exchanges.jsonl": jsonlBody,
      "comprehensive_report.json":
        JSON.stringify(
          report || synthesizeComprehensiveReport(nextState, { exchanges: nextExchanges, preview: true }),
          null,
          2
        ) + "\n",
    };
    hfCommit = await commitHfFiles(
      HF_REPOS.vol2Ed2,
      `Vol. II Ed. 2 Episode ${targetEpisode}/${TOTAL_EPISODES} (${episodeDef.hub_id})`,
      filesToCommit
    );
  }

  return {
    ok: true,
    backend: "vercel",
    episode: targetEpisode,
    total_episodes: TOTAL_EPISODES,
    completed,
    turns_added: episodeTurns,
    state: nextState,
    comprehensive_report: report,
    hf_commit: hfCommit ? hfCommit.commitUrl || true : false,
  };
}
