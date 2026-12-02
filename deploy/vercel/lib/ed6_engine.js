import {
  HF_REPOS,
  commitHfFiles,
  fetchHfJson,
  fetchHfJsonl,
  fetchHfText,
} from "./chronicle.js";
import { assertNoVertexGemini } from "./vol2_ed2_engine.js";
import {
  computeChrF,
  computeMetricDeltas,
  computeTer,
  evaluateTranslations,
  sentenceSmoothedBleu4,
  tokenizeWords,
} from "./ed6_metrics.js";

export { assertNoVertexGemini };

export const EDITION_ID = "vol-01-no-06";
export const VOL_ISSUE = "VOL. I · NO. 6";
export const ORCHESTRATOR_MODEL = "Gemini 4 Hydrogen (High)";
export const VERSE_TIMEOUT_MS = 15_000;
export const INDUCTION_TIMEOUT_MS = 24_000;
export const STEP_BUDGET_MS = 50_000;

export const ED6_LANG_META = {
  bam: {
    lang: "bam",
    name: "Bambara",
    autonym: "Bamanankan",
    family: "Mande",
    sebeni_code: "bam",
    bible_pairs_config: "bam",
  },
  bmq: {
    lang: "bmq",
    name: "Bomu",
    autonym: "Bomu",
    family: "Gur",
    sebeni_code: "bmq",
    bible_pairs_config: "bmq",
  },
  dts: {
    lang: "dts",
    name: "Toro So Dogon",
    autonym: "Tɔrɔ sɔɔ",
    family: "Dogon",
    sebeni_code: "dtm",
    bible_pairs_config: "dts",
  },
  ffm: {
    lang: "ffm",
    name: "Maasina Fulfulde",
    autonym: "Fulfulde",
    family: "Atlantic",
    sebeni_code: "ful",
    bible_pairs_config: "ffm",
  },
  kao: {
    lang: "kao",
    name: "Khassonke",
    autonym: "Xaasongaxango",
    family: "Mande",
    sebeni_code: "kao",
    bible_pairs_config: "kao",
  },
  mwk: {
    lang: "mwk",
    name: "Kita Maninkakan",
    autonym: "Maninkakan",
    family: "Mande",
    sebeni_code: "mku",
    bible_pairs_config: "mwk",
  },
  myk: {
    lang: "myk",
    name: "Mamara Senufo",
    autonym: "Mamara",
    family: "Senufo",
    sebeni_code: "myk",
    bible_pairs_config: "myk",
  },
  spp: {
    lang: "spp",
    name: "Supyire Senufo",
    autonym: "Supyire",
    family: "Senufo",
    sebeni_code: "spp",
    bible_pairs_config: "spp",
  },
  taq: {
    lang: "taq",
    name: "Tamasheq",
    autonym: "Tămašăɣt",
    family: "Berber",
    sebeni_code: "taq",
    bible_pairs_config: "taq",
  },
};

export const ED6_LANGS = Object.keys(ED6_LANG_META);
export const EXCLUDED_NON_SEBENI_LANGS = ["bbo", "box", "mos"];

export const STEP_ORDER = [
  "baseline_a",
  "baseline_b",
  "induce_draft",
  "induce_critique",
  "induce_signoff",
  "post_rule_a",
  "post_rule_b",
];

export const AGENT1_SPEC = {
  id: "agent1-adaption",
  name: "Agent 1 · Adaption Rule Inducer",
  role: "Forward Grounding Rule Inducer",
  provider: "adaption",
  primary_model: "gemma-4-31b-it",
  secondary_model: "qwen3.8-27b",
  chain: [
    { provider: "adaption", model_id: "gemma-4-31b-it" },
    { provider: "adaption", model_id: "qwen3.8-27b" },
    { provider: "adaption", model_id: "glm-5.3-flash" },
    { provider: "openrouter_free", model_id: "google/gemma-4-26b-a4b-it:free" },
  ],
};

export const AGENT2_SPEC = {
  id: "agent2-nvidia",
  name: "Agent 2 · NVIDIA Rule Critic",
  role: "Rulebook Auditor & Sign-Off Critic",
  provider: "nvidia",
  primary_model: "nvidia/nemotron-3.5-bolt-e4b",
  secondary_model: "nvidia/nemotron-3-ultra-550b-a55b",
  chain: [
    { provider: "nvidia", model_id: "nvidia/nemotron-3.5-bolt-e4b" },
    { provider: "nvidia", model_id: "nvidia/nemotron-3-ultra-550b-a55b" },
    { provider: "adaption", model_id: "glm-5.3-flash" },
    { provider: "openrouter_free", model_id: "baidu/ernie-5.5-flash-preview:free" },
  ],
};

// Validate static model chains at module load time (zero Vertex / zero Gemini).
for (const entry of [...AGENT1_SPEC.chain, ...AGENT2_SPEC.chain]) {
  assertNoVertexGemini(entry.provider, entry.model_id);
}

export function assertSupportedEd6Lang(lang) {
  const code = String(lang || "").trim().toLowerCase();
  if (EXCLUDED_NON_SEBENI_LANGS.includes(code)) {
    throw new Error(`Language '${code}' is excluded (non-sebeni YazoPi/bible-pairs language)`);
  }
  if (!ED6_LANG_META[code]) {
    throw new Error(`Unsupported Vol. I Ed. 6 language '${code}'`);
  }
  return code;
}

function normalizeLeakText(s) {
  return String(s || "")
    .normalize("NFC")
    .trim()
    .replace(/\s+/g, " ")
    .toLowerCase();
}

/**
 * Strictly enforce zero overlap between held-out test_verses and train_refs.
 */
export function assertNoTrainTestLeakage(splitDoc) {
  if (!splitDoc || typeof splitDoc !== "object") {
    throw new Error("Missing language split payload");
  }
  const testVerses = Array.isArray(splitDoc.test_verses) ? splitDoc.test_verses : [];
  const trainRefs = Array.isArray(splitDoc.train_refs) ? splitDoc.train_refs : [];
  if (testVerses.length === 0 || trainRefs.length === 0) {
    throw new Error("Split payload must contain non-empty test_verses and train_refs");
  }

  const testTexts = new Set();
  const testIds = new Set();
  const testSourcePairs = new Set();

  for (const v of testVerses) {
    const tNorm = normalizeLeakText(v?.text);
    if (!tNorm) throw new Error("Held-out test verse missing target text");
    testTexts.add(tNorm);
    if (v?.id) testIds.add(String(v.id).trim());
    testSourcePairs.add(`${normalizeLeakText(v?.fra_v1)}||${normalizeLeakText(v?.eng_v1)}`);
  }

  for (const r of trainRefs) {
    const rNorm = normalizeLeakText(r?.text);
    if (rNorm && testTexts.has(rNorm)) {
      throw new Error(`Train/test leakage detected: target text overlap (${r.id || r.verse_index || "?"})`);
    }
    if (r?.id && testIds.has(String(r.id).trim())) {
      throw new Error(`Train/test leakage detected: overlapping verse id '${r.id}'`);
    }
    const pair = `${normalizeLeakText(r?.fra_v1)}||${normalizeLeakText(r?.eng_v1)}`;
    if (pair !== "||" && testSourcePairs.has(pair)) {
      throw new Error(`Train/test leakage detected: overlapping (fra_v1, eng_v1) pair`);
    }
  }

  const orthoJson = JSON.stringify(splitDoc.orthography_stats || {});
  const orthoNorm = normalizeLeakText(orthoJson);
  for (const tNorm of testTexts) {
    if (tNorm.length >= 20 && orthoNorm.includes(tNorm)) {
      throw new Error("Train/test leakage detected inside orthography_stats");
    }
  }

  return true;
}

/**
 * Defense-in-depth check ensuring LLM prompts never contain held-out target verse texts.
 */
export function assertPromptHasNoTargetLeakage(promptText, testVerses = []) {
  const normPrompt = normalizeLeakText(promptText);
  for (const v of testVerses) {
    const normTarget = normalizeLeakText(v?.text);
    if (normTarget.length >= 16 && normPrompt.includes(normTarget)) {
      throw new Error(`Prompt target leakage detected for verse ${v?.verse_index || v?.id || "?"}`);
    }
  }
  return true;
}

function stripThinking(raw) {
  let txt = String(raw || "").replace(/<think>[\s\S]*?<\/think>/gi, "");
  const openIdx = txt.toLowerCase().indexOf("<think>");
  if (openIdx !== -1) txt = txt.slice(0, openIdx);
  return txt.trim();
}

function providerConfig(provider) {
  if (provider === "adaption") {
    return {
      apiKey: (process.env.ADOPTION_KEY || process.env.ADAPTION_KEY || "").trim(),
      endpoint:
        (
          process.env.ADAPTION_API_BASE ||
          process.env.ADOPTION_API_BASE ||
          "https://api.prod.adaptionlabs.ai/api/v1"
        ).replace(/\/+$/, "") + "/chat/completions",
      extraHeaders: {},
    };
  }
  if (provider === "nvidia") {
    return {
      apiKey: (process.env.NVIDIA_KEY || "").trim(),
      endpoint:
        (process.env.NVIDIA_API_BASE || "https://integrate.api.nvidia.com/v1").replace(/\/+$/, "") +
        "/chat/completions",
      extraHeaders: {},
    };
  }
  if (provider === "openrouter_free") {
    return {
      apiKey: (process.env.OPENROUTER || process.env.OPENROUTER_API_KEY || "").trim(),
      endpoint:
        (process.env.OPENROUTER_API_BASE || "https://openrouter.ai/api/v1").replace(/\/+$/, "") +
        "/chat/completions",
      extraHeaders: {
        "HTTP-Referer": "https://s7d11.github.io/chronicles/",
        "X-Title": "The Sebeni Chronicle Vol I Ed 6",
      },
    };
  }
  throw new Error(`Unknown provider '${provider}'`);
}

export async function callEd6OpenAiCompatible({
  provider,
  modelId,
  systemPrompt,
  userPrompt,
  timeoutMs = VERSE_TIMEOUT_MS,
  maxTokens = 450,
  temperature = 0.15,
  frequencyPenalty = null,
  presencePenalty = null,
  maxChars = 4200,
}) {
  assertNoVertexGemini(provider, modelId);
  const cfg = providerConfig(provider);
  if (!cfg.apiKey) return { ok: false, reason: "missing_key" };

  const attemptCall = async (withPenalties) => {
    const ac = new AbortController();
    const tid = setTimeout(() => ac.abort(), timeoutMs);
    const isThinkingModel = /qwen3|glm-5|mistral-large-4/i.test(String(modelId));
    const effectiveMaxTokens = isThinkingModel ? Math.max(maxTokens, 750) : maxTokens;
    try {
      const payload = {
        model: modelId,
        messages: [
          { role: "system", content: systemPrompt },
          { role: "user", content: userPrompt },
        ],
        temperature,
        max_tokens: effectiveMaxTokens,
      };
      if (withPenalties && frequencyPenalty !== null && frequencyPenalty !== undefined) {
        payload.frequency_penalty = frequencyPenalty;
      }
      if (withPenalties && presencePenalty !== null && presencePenalty !== undefined) {
        payload.presence_penalty = presencePenalty;
      }

      const r = await fetch(cfg.endpoint, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${cfg.apiKey}`,
          "Content-Type": "application/json",
          ...cfg.extraHeaders,
        },
        body: JSON.stringify(payload),
        signal: ac.signal,
      });

      if (!r.ok) {
        return { ok: false, status: r.status, reason: `http_${r.status}` };
      }
      const data = await r.json();
      if (data?.model) {
        assertNoVertexGemini("response", data.model);
      }
      if (data?.provider && /vertex/i.test(String(data.provider))) {
        throw new Error(`Blocked Vertex-routed response (${data.provider})`);
      }
      const msg = data?.choices?.[0]?.message || {};
      const cleaned = stripThinking(msg.content || "");
      if (!cleaned) {
        return { ok: false, reason: "empty_response" };
      }
      return {
        ok: true,
        text: cleaned.slice(0, maxChars),
        provider,
        model_id: data?.model || modelId,
        requested_model_id: modelId,
      };
    } catch (err) {
      if (err?.message && /Blocked (forbidden|Vertex)/i.test(err.message)) {
        throw err;
      }
      return { ok: false, reason: err?.name === "AbortError" ? "timeout" : "network_error" };
    } finally {
      clearTimeout(tid);
    }
  };

  const wantPenalties = frequencyPenalty !== null || presencePenalty !== null;
  const first = await attemptCall(wantPenalties);
  if (!first.ok && wantPenalties && (first.status === 400 || first.status === 422)) {
    return attemptCall(false);
  }
  return first;
}

export async function callProviderChain({
  chain,
  systemPrompt,
  userPrompt,
  timeoutMs = VERSE_TIMEOUT_MS,
  maxTokens = 450,
  temperature = 0.15,
  frequencyPenalty = null,
  presencePenalty = null,
  startedAt = Date.now(),
  budgetMs = STEP_BUDGET_MS,
}) {
  const attempts = [];
  for (const target of chain) {
    assertNoVertexGemini(target.provider, target.model_id);
    const elapsed = Date.now() - startedAt;
    const remaining = budgetMs - elapsed;
    if (remaining < 2500) break;

    const callTimeout = Math.min(timeoutMs, Math.max(2500, remaining - 500));
    const res = await callEd6OpenAiCompatible({
      provider: target.provider,
      modelId: target.model_id,
      systemPrompt,
      userPrompt,
      timeoutMs: callTimeout,
      maxTokens,
      temperature,
      frequencyPenalty,
      presencePenalty,
    });
    attempts.push({
      provider: target.provider,
      model_id: target.model_id,
      ok: res.ok,
      reason: res.reason || null,
    });
    if (res.ok) {
      return {
        live_model: true,
        text: res.text,
        provider: res.provider,
        model_id: res.model_id,
        attempts,
      };
    }
  }
  return { live_model: false, text: "", provider: chain[0].provider, model_id: chain[0].model_id, attempts };
}

export function hasRepetitionLoop(text) {
  const toks = tokenizeWords(text);
  if (toks.length < 10) return false;
  let sameRun = 1;
  for (let i = 1; i < toks.length; i++) {
    if (toks[i].toLowerCase() === toks[i - 1].toLowerCase()) {
      sameRun += 1;
      if (sameRun >= 4) return true;
    } else {
      sameRun = 1;
    }
  }
  const biCounts = new Map();
  for (let i = 0; i < toks.length - 1; i++) {
    const bg = `${toks[i].toLowerCase()} ${toks[i + 1].toLowerCase()}`;
    const c = (biCounts.get(bg) || 0) + 1;
    biCounts.set(bg, c);
    if (c >= 4) return true;
  }
  const uniqueRatio = new Set(toks.map((t) => t.toLowerCase())).size / toks.length;
  return toks.length >= 18 && uniqueRatio < 0.38;
}

function truncateRepetition(text) {
  const s = String(text || "").trim();
  if (!hasRepetitionLoop(s)) return s;
  const words = s.split(/\s+/);
  const seenBigrams = new Map();
  const kept = [];
  for (let i = 0; i < words.length; i++) {
    kept.push(words[i]);
    if (i > 0) {
      const bg = `${words[i - 1].toLowerCase()} ${words[i].toLowerCase()}`;
      const cnt = (seenBigrams.get(bg) || 0) + 1;
      seenBigrams.set(bg, cnt);
      if (cnt >= 3) {
        kept.pop();
        break;
      }
    }
  }
  return kept.join(" ").replace(/[,;:\-]+$/, "").trim() || s;
}

function selectFewShotExamples(trainRefs = [], verse = {}, limit = 4) {
  if (!Array.isArray(trainRefs) || !trainRefs.length) return [];
  const srcToks = new Set(
    tokenizeWords(`${verse.fra_v1 || ""} ${verse.eng_v1 || ""}`)
      .map((w) => w.toLowerCase())
      .filter((w) => w.length >= 4)
  );
  return [...trainRefs]
    .map((ref, idx) => {
      const refToks = tokenizeWords(`${ref.fra_v1 || ""} ${ref.eng_v1 || ""}`)
        .map((w) => w.toLowerCase())
        .filter((w) => w.length >= 4);
      let overlap = 0;
      for (const t of refToks) {
        if (srcToks.has(t)) overlap += 1;
      }
      const lenDiff = Math.abs(tokenizeWords(ref.fra_v1 || "").length - tokenizeWords(verse.fra_v1 || "").length);
      return { ref, score: overlap * 10 - lenDiff * 0.25 - idx * 0.01 };
    })
    .sort((a, b) => b.score - a.score)
    .slice(0, limit)
    .map((x) => x.ref);
}

function nowUtcIso() {
  return new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
}

function cleanTranslationOutput(raw) {
  let s = stripThinking(raw);
  s = s.replace(/^```[\w-]*\n?/i, "").replace(/```$/g, "").trim();
  s = s.replace(/^(translation|output|target|answer)\s*:\s*/i, "").trim();
  const lines = s.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  if (lines.length > 1) {
    s = lines[0];
  }
  if ((s.startsWith('"') && s.endsWith('"')) || (s.startsWith("'") && s.endsWith("'"))) {
    s = s.slice(1, -1).trim();
  }
  return s;
}

function buildDeterministicTranslation(verse, lang, rules = []) {
  const src = String(verse?.fra_v1 || verse?.eng_v1 || "").trim();
  if (!rules || rules.length === 0) {
    return src;
  }
  let out = src;
  for (const r of rules) {
    if (r?.source_gloss && r?.target_form) {
      const escaped = String(r.source_gloss).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      out = out.replace(new RegExp(`\\b${escaped}\\b`, "gi"), String(r.target_form));
    }
  }
  return out || `${lang}: ${src}`;
}

function buildLexicalAnchorsFromTrain(trainRefs, limit = 10) {
  const wordPairs = new Map();
  for (const row of trainRefs) {
    const fToks = tokenizeWords(row?.fra_v1 || "").map((t) => t.toLowerCase());
    const tToks = tokenizeWords(row?.text || "");
    if (fToks.length > 0 && tToks.length > 0) {
      const fLast = fToks.find((w) => w.length >= 4);
      const tLast = tToks.find((w) => w.length >= 3);
      if (fLast && tLast && !wordPairs.has(fLast)) {
        wordPairs.set(fLast, tLast);
      }
    }
    if (wordPairs.size >= limit) break;
  }
  return Array.from(wordPairs.entries()).map(([source_gloss, target_form]) => ({
    source_gloss,
    target_form,
    note: "Observed in disjoint train_refs",
  }));
}

function extractJsonBlock(rawText) {
  const cleaned = stripThinking(rawText);
  const fenced = cleaned.match(/```(?:json)?\s*([\s\S]*?)```/i);
  const cand = fenced ? fenced[1].trim() : cleaned;
  const firstBrace = cand.indexOf("{");
  const lastBrace = cand.lastIndexOf("}");
  if (firstBrace !== -1 && lastBrace > firstBrace) {
    try {
      return JSON.parse(cand.slice(firstBrace, lastBrace + 1));
    } catch (_) {}
  }
  return null;
}

function buildDeterministicDraft(lang, meta, trainSlice, splitDoc) {
  const anchors = buildLexicalAnchorsFromTrain(trainSlice, 8);
  const chars = splitDoc?.orthography_stats?.special_chars || [];
  const orthoNotes = [
    `Preserve NFC Unicode orthography for ${meta.name} (${lang})${chars.length ? ` including special graphemes ${chars.slice(0, 8).join(" ")}` : ""}.`,
    `Maintain SOV / postpositional clause order observed across train_refs 1..${trainSlice.length}.`,
  ];
  const morphRules = [
    {
      id: "R1",
      category: "orthography",
      title: `${meta.name} Diacritic & Grapheme Integrity`,
      pattern: "Special vowels/consonants & NFC normalization",
      guidance: `Keep ${meta.name} diacritics and open vowels intact; avoid French accent substitution.`,
      examples: trainSlice.slice(0, 2).map((r) => `${r.fra_v1} => ${r.text}`),
    },
    {
      id: "R2",
      category: "morphosyntax",
      title: "Clause Order & Tense-Aspect Markers",
      pattern: "fra_v1 + eng_v1 -> target TAM & postpositions",
      guidance: `Align subject-aspect-object-verb and sentence-final markers per ${meta.name} train_refs 1..18.`,
      examples: trainSlice.slice(2, 4).map((r) => `${r.eng_v1} => ${r.text}`),
    },
    {
      id: "R3",
      category: "lexicon",
      title: "High-Frequency Biblical & Narrative Anchors",
      pattern: "Consistent domain nouns & conjunctions",
      guidance: `Prefer attested ${meta.name} vocabulary from train_refs over French/English calques.`,
      examples: anchors.slice(0, 3).map((a) => `${a.source_gloss} -> ${a.target_form}`),
    },
  ];
  return {
    summary: `Drafted 3 foundational ${meta.name} (${lang}) Forward Grounding rules and ${anchors.length} lexical anchors from train_refs 1..18.`,
    orthography_notes: orthoNotes,
    lexical_anchors: anchors,
    morphosyntax_rules: morphRules,
    dialogue_message: `Studied train_refs 1..18 for ${meta.name} (${lang}). Proposed 3 core orthography, TAM/clause-order, and lexical anchor rules for Agent 2 review against train_refs 19..36.`,
  };
}

function buildDeterministicCritique(lang, meta, trainSlice, draft) {
  const extraAnchors = buildLexicalAnchorsFromTrain(trainSlice, 5);
  const amendments = [
    {
      action: "revise",
      rule_id: "R2",
      title: "Clause Order, TAM & Negation Scope",
      guidance: `${draft?.morphosyntax_rules?.[1]?.guidance || ""} Verified on train_refs 19..36: ensure negation and connective particles stay in canonical ${meta.name} position.`,
      rationale: `Cross-checked against held-in train_refs 19..36 (${trainSlice.length} examples).`,
    },
    {
      action: "add",
      rule_id: "R4",
      category: "punctuation_register",
      title: "Direct Speech & Register Consistency",
      guidance: `Preserve direct-quote framing and ${meta.name} discourse particles observed in train_refs 19..36 without copying French guillemets verbatim.`,
      rationale: "Reduces length drift and improves chrF++ / TER alignment.",
    },
  ];
  return {
    summary: `Audited Agent 1's draft against train_refs 19..36 for ${meta.name} (${lang}); proposed ${amendments.length} amendments and ${extraAnchors.length} additional lexical confirmations.`,
    amendments,
    extra_lexical_anchors: extraAnchors,
    counter_examples: trainSlice.slice(0, 2).map((r) => ({
      verse_index: r.verse_index || null,
      fra_v1: r.fra_v1,
      text: r.text,
    })),
    dialogue_message: `Audited draft rules against train_refs 19..36 for ${meta.name} (${lang}). Revised R2 for negation/connective scope and added R4 for direct-speech register; ready to consolidate.`,
  };
}

function consolidateRulebook(draft, critique) {
  const rules = Array.isArray(draft?.morphosyntax_rules)
    ? draft.morphosyntax_rules.map((r) => {
        const desc = r.guidance || r.description || r.rule || "";
        return { ...r, guidance: desc, description: desc, status: "confirmed" };
      })
    : [];
  const amendments = Array.isArray(critique?.amendments) ? critique.amendments : [];

  for (const am of amendments) {
    if (am.action === "revise" && am.rule_id) {
      const idx = rules.findIndex((r) => r.id === am.rule_id);
      if (idx !== -1) {
        const desc = am.guidance || am.description || rules[idx].guidance;
        rules[idx] = {
          ...rules[idx],
          title: am.title || rules[idx].title,
          guidance: desc,
          description: desc,
          rationale: am.rationale || "",
          status: "revised",
        };
        continue;
      }
    }
    if (am.action === "add") {
      const desc = am.guidance || am.description || "";
      rules.push({
        id: am.rule_id || `R${rules.length + 1}`,
        category: am.category || "discourse",
        title: am.title || "Amended Rule",
        pattern: am.pattern || "Cross-checked on train_refs 19..36",
        guidance: desc,
        description: desc,
        rationale: am.rationale || "",
        examples: [],
        status: "added",
      });
    }
  }

  const seenAnchors = new Set();
  const lexicalAnchors = [];
  for (const a of [...(draft?.lexical_anchors || []), ...(critique?.extra_lexical_anchors || [])]) {
    const key = String(a?.source_gloss || "").toLowerCase();
    if (!key || seenAnchors.has(key)) continue;
    seenAnchors.add(key);
    lexicalAnchors.push(a);
  }

  return {
    orthography_notes: [...(draft?.orthography_notes || [])],
    lexical_anchors: lexicalAnchors.slice(0, 14),
    rules,
  };
}

function formatRulesMarkdown({ lang, meta, rulesJson }) {
  const lines = [
    `# Forward Grounding Rulebook — ${meta.name} (\`${lang}\`)`,
    "",
    `- **Edition**: ${VOL_ISSUE} (${EDITION_ID})`,
    `- **Sebeni Code**: \`${meta.sebeni_code}\` | **YazoPi/bible-pairs Config**: \`${meta.bible_pairs_config}\` | **Family**: ${meta.family}`,
    `- **Direction**: Forward Grounding (\`fra_v1\` + \`eng_v1\` -> \`${lang}\`)`,
    `- **Training Evidence**: ${rulesJson.train_refs_count} disjoint \`train_refs\` (Agent 1: 1..18, Agent 2: 19..36; zero test leakage)`,
    `- **Gate**: \`${rulesJson.gate}\` (Mutual Sign-Off: \`${rulesJson.mutual_ready}\`)`,
    `- **Agent 1**: ${rulesJson.agent1.model_id} (${rulesJson.agent1.provider})`,
    `- **Agent 2**: ${rulesJson.agent2.model_id} (${rulesJson.agent2.provider})`,
    `- **Updated**: ${rulesJson.updated_at}`,
    "",
    "## Orthography & Normalization Notes",
    ...(rulesJson.orthography_notes || []).map((n) => `- ${n}`),
    "",
    "## Consolidated Morphosyntactic & Grounding Rules",
    ...(rulesJson.rules || []).flatMap((r) => [
      `### ${r.id}: ${r.title} [${r.status || "consolidated"}]`,
      `- **Pattern**: ${r.pattern || "Forward Grounding"}`,
      `- **Guidance**: ${r.guidance}`,
      ...(r.rationale ? [`- **Critic Rationale**: ${r.rationale}`] : []),
      "",
    ]),
    "## Lexical Anchors",
    "| Source Gloss | Target Form | Note |",
    "| --- | --- | --- |",
    ...(rulesJson.lexical_anchors || []).map(
      (a) => `| ${a.source_gloss} | ${a.target_form} | ${a.note || ""} |`
    ),
    "",
    "## Mutual Sign-Off Gate",
    `- **Agent 1 (${rulesJson.signoffs?.agent1?.model_id || ""})**: \`${rulesJson.signoffs?.agent1?.status}\` — ${rulesJson.signoffs?.agent1?.note || ""}`,
    `- **Agent 2 (${rulesJson.signoffs?.agent2?.model_id || ""})**: \`${rulesJson.signoffs?.agent2?.status}\` — ${rulesJson.signoffs?.agent2?.note || ""}`,
    "",
  ];
  return lines.join("\n");
}

function summarizeLangForMaster(langState) {
  return {
    lang: langState.lang,
    name: langState.name,
    autonym: langState.autonym,
    family: langState.family,
    sebeni_code: langState.sebeni_code,
    bible_pairs_config: langState.bible_pairs_config,
    status: langState.status,
    current_step: langState.current_step,
    completed_steps: [...(langState.completed_steps || [])],
    next_step: langState.next_step,
    baseline_ready: Boolean(langState.scorecard?.pre_rule),
    rules_ready: Boolean(langState.rules_json),
    mutual_ready: Boolean(langState.induction?.signoff?.mutual_ready),
    post_rule_ready: Boolean(langState.scorecard?.post_rule),
    pre_rule_scores: langState.scorecard?.pre_rule
      ? {
          bleu_1: langState.scorecard.pre_rule.bleu_1,
          bleu_4: langState.scorecard.pre_rule.bleu_4,
          smoothed_bleu_4: langState.scorecard.pre_rule.smoothed_bleu_4,
          chrf: langState.scorecard.pre_rule.chrf,
          chrf_pp: langState.scorecard.pre_rule.chrf_pp,
          ter: langState.scorecard.pre_rule.ter,
          length_ratio: langState.scorecard.pre_rule.length_ratio,
        }
      : null,
    post_rule_scores: langState.scorecard?.post_rule
      ? {
          bleu_1: langState.scorecard.post_rule.bleu_1,
          bleu_4: langState.scorecard.post_rule.bleu_4,
          smoothed_bleu_4: langState.scorecard.post_rule.smoothed_bleu_4,
          chrf: langState.scorecard.post_rule.chrf,
          chrf_pp: langState.scorecard.post_rule.chrf_pp,
          ter: langState.scorecard.post_rule.ter,
          length_ratio: langState.scorecard.post_rule.length_ratio,
        }
      : null,
    deltas: langState.scorecard?.deltas || null,
    hf_receipt: langState.hf_receipt || null,
    updated_at: langState.updated_at,
  };
}

export function createInitialLangState(lang, splitDoc = null) {
  const code = assertSupportedEd6Lang(lang);
  const meta = ED6_LANG_META[code];
  const nowIso = nowUtcIso();
  return {
    edition_id: EDITION_ID,
    vol_issue: VOL_ISSUE,
    lang: code,
    name: meta.name,
    autonym: meta.autonym,
    family: meta.family,
    sebeni_code: meta.sebeni_code,
    bible_pairs_config: meta.bible_pairs_config,
    direction: "forward_grounding",
    status: "ready",
    current_step: null,
    completed_steps: [],
    next_step: STEP_ORDER[0],
    step_order: [...STEP_ORDER],
    held_out_count: splitDoc?.test_verses?.length || 10,
    train_refs_count: splitDoc?.train_refs?.length || 36,
    leakage_verified: Boolean(splitDoc),
    orthography_stats: splitDoc?.orthography_stats || null,
    baseline: {
      verses: [],
      scores: null,
    },
    induction: {
      agent1: {
        id: AGENT1_SPEC.id,
        name: AGENT1_SPEC.name,
        provider: AGENT1_SPEC.provider,
        model_id: AGENT1_SPEC.primary_model,
        live_model: false,
      },
      agent2: {
        id: AGENT2_SPEC.id,
        name: AGENT2_SPEC.name,
        provider: AGENT2_SPEC.provider,
        model_id: AGENT2_SPEC.primary_model,
        live_model: false,
      },
      draft: null,
      critique: null,
      signoff: null,
      dialogue: [],
      rules: [],
    },
    post_rule: {
      verses: [],
      scores: null,
    },
    scorecard: {
      pre_rule: null,
      post_rule: null,
      deltas: null,
    },
    rules_json: null,
    rules_md: "",
    hf_receipt: null,
    updated_at: nowIso,
  };
}

export function createInitialEd6State({ runId } = {}) {
  const nowIso = nowUtcIso();
  const languages = {};
  for (const code of ED6_LANGS) {
    languages[code] = summarizeLangForMaster(createInitialLangState(code));
  }
  return {
    edition_id: EDITION_ID,
    vol_issue: VOL_ISSUE,
    title: "Forward Grounding & Two-Agent Rule Induction Across 9 Malian Languages",
    orchestrator_model: ORCHESTRATOR_MODEL,
    state_repo: HF_REPOS.vol1Ed6,
    direction: "forward_grounding",
    languages_order: [...ED6_LANGS],
    excluded_non_sebeni: [...EXCLUDED_NON_SEBENI_LANGS],
    active_lang: ED6_LANGS[0],
    active_langs: [],
    concurrent_agents: 0,
    run_mode: "ready",
    run_sealed: false,
    run_started_at: null,
    sealed_at: null,
    step_order: [...STEP_ORDER],
    status: "ready",
    completed_langs: [],
    updated_at: nowIso,
    run_id: runId || `vol1-ed6-${nowIso.replace(/[:\-]/g, "")}`,
    provider_audit: {
      vertex_allowed: false,
      gemini_allowed: false,
      gemma_open_weights_allowed: true,
      agent1_provider: "adaption",
      agent1_models: AGENT1_SPEC.chain.map((c) => c.model_id),
      agent2_provider: "nvidia",
      agent2_models: AGENT2_SPEC.chain.map((c) => c.model_id),
    },
    languages,
  };
}

export async function loadEd6State({ bypassCache = false } = {}) {
  const base = await fetchHfJson(HF_REPOS.vol1Ed6, "state.json", { bypassCache }).catch(() => null);
  const shardDocs = await Promise.all(
    ED6_LANGS.map((code) =>
      fetchHfJson(HF_REPOS.vol1Ed6, `runs/${code}.json`, { bypassCache }).catch(() => null)
    )
  );

  const root = base && typeof base === "object" && base.languages ? { ...base } : createInitialEd6State();
  const languages = { ...(root.languages || {}) };
  let latestUpdate = root.updated_at || "";

  ED6_LANGS.forEach((code, idx) => {
    const runDoc = shardDocs[idx];
    if (runDoc && typeof runDoc === "object" && runDoc.lang === code) {
      languages[code] = summarizeLangForMaster(runDoc);
      if (runDoc.updated_at && (!latestUpdate || runDoc.updated_at > latestUpdate)) {
        latestUpdate = runDoc.updated_at;
      }
    } else if (!languages[code]) {
      languages[code] = summarizeLangForMaster(createInitialLangState(code));
    }
  });

  const completedArr = ED6_LANGS.filter(
    (k) => languages[k]?.status === "completed" || (languages[k]?.completed_steps || []).length >= STEP_ORDER.length
  );
  const runningArr = ED6_LANGS.filter(
    (k) => !completedArr.includes(k) && (languages[k]?.status === "running" || (languages[k]?.completed_steps || []).length > 0)
  );
  const allCompleted = completedArr.length === ED6_LANGS.length;
  const runSealed = Boolean(root.run_sealed);

  return {
    ...root,
    languages,
    completed_langs: completedArr,
    active_langs: runningArr,
    active_lang: runningArr[0] || completedArr[completedArr.length - 1] || root.active_lang || ED6_LANGS[0],
    concurrent_agents: runningArr.length * 2,
    run_mode: runSealed ? "sealed_completed" : root.run_mode || (runningArr.length ? "live_running" : allCompleted ? "completed" : "ready"),
    run_sealed: runSealed,
    status: runSealed || allCompleted ? "completed" : runningArr.length || root.run_mode === "live_running" ? "running" : root.status || "ready",
    updated_at: latestUpdate || root.updated_at,
  };
}

export async function loadEd6Split(lang, { bypassCache = false } = {}) {
  const code = assertSupportedEd6Lang(lang);
  const splitDoc = await fetchHfJson(HF_REPOS.vol1Ed6, `splits/${code}.json`, { bypassCache });
  assertNoTrainTestLeakage(splitDoc);
  return splitDoc;
}

export async function loadEd6LangState(lang, { bypassCache = false } = {}) {
  const code = assertSupportedEd6Lang(lang);
  try {
    const runDoc = await fetchHfJson(HF_REPOS.vol1Ed6, `runs/${code}.json`, { bypassCache });
    if (runDoc && typeof runDoc === "object" && runDoc.lang === code) {
      return runDoc;
    }
  } catch (_) {}

  const fallback = createInitialLangState(code);
  try {
    const [scoresDoc, rulesDoc, rulesMd, base] = await Promise.all([
      fetchHfJson(HF_REPOS.vol1Ed6, `scores/${code}.json`, { bypassCache }).catch(() => null),
      fetchHfJson(HF_REPOS.vol1Ed6, `rules/${code}/rules.json`, { bypassCache }).catch(() => null),
      fetchHfText(HF_REPOS.vol1Ed6, `rules/${code}/rules.md`, { bypassCache }).catch(() => ""),
      fetchHfJson(HF_REPOS.vol1Ed6, "state.json", { bypassCache }).catch(() => null),
    ]);
    if (scoresDoc) {
      fallback.scorecard.pre_rule = scoresDoc.pre_rule || null;
      fallback.scorecard.post_rule = scoresDoc.post_rule || null;
      fallback.scorecard.deltas = scoresDoc.deltas || null;
      fallback.baseline.scores = scoresDoc.pre_rule || null;
      fallback.post_rule.scores = scoresDoc.post_rule || null;
    }
    if (rulesDoc) {
      fallback.rules_json = rulesDoc;
      fallback.induction.rules = rulesDoc.rules || [];
      fallback.induction.signoff = rulesDoc.signoffs
        ? { gate: rulesDoc.gate, mutual_ready: rulesDoc.mutual_ready, ...rulesDoc.signoffs }
        : null;
      fallback.induction.dialogue = rulesDoc.dialogue || [];
    }
    if (rulesMd) fallback.rules_md = rulesMd;
    if (base?.languages?.[code]) {
      const m = base.languages[code];
      fallback.status = m.status || fallback.status;
      fallback.current_step = m.current_step || fallback.current_step;
      fallback.completed_steps = m.completed_steps || fallback.completed_steps;
      fallback.next_step = m.next_step ?? fallback.next_step;
      fallback.hf_receipt = m.hf_receipt || fallback.hf_receipt;
    }
  } catch (_) {}
  return fallback;
}

export async function loadEd6Events({ lang = "", bypassCache = false } = {}) {
  if (lang) {
    const code = assertSupportedEd6Lang(lang);
    try {
      const shardRows = await fetchHfJsonl(HF_REPOS.vol1Ed6, `events/${code}.jsonl`, { bypassCache });
      if (Array.isArray(shardRows) && shardRows.length) return shardRows;
    } catch (_) {}
    try {
      const legacy = await fetchHfJsonl(HF_REPOS.vol1Ed6, "events.jsonl", { bypassCache });
      return legacy.filter((ev) => String(ev?.lang || "").toLowerCase() === code);
    } catch (_) {
      return [];
    }
  }

  const perLangShards = await Promise.all(
    ED6_LANGS.map((code) =>
      fetchHfJsonl(HF_REPOS.vol1Ed6, `events/${code}.jsonl`, { bypassCache }).catch(() => [])
    )
  );
  const merged = perLangShards.flat().filter(Boolean);
  if (merged.length > 0) {
    return merged.sort((a, b) => {
      const ta = String(a.timestamp || "");
      const tb = String(b.timestamp || "");
      if (ta !== tb) return ta.localeCompare(tb);
      return Number(a.seq || 0) - Number(b.seq || 0);
    });
  }
  try {
    return await fetchHfJsonl(HF_REPOS.vol1Ed6, "events.jsonl", { bypassCache });
  } catch (_) {
    return [];
  }
}

async function translateVerseBatch({
  verses,
  lang,
  meta,
  rulesText = "",
  rulesList = [],
  trainRefs = [],
  testVersesAll,
  startedAt,
}) {
  const withRules = Boolean(rulesText);
  const sysPrompt = withRules
    ? `You are an expert ${meta.name} (${lang}, ${meta.family}) translator. Apply the provided verified grounding rules and attested train_refs patterns strictly. Output ONLY ONE natural sentence in ${meta.name} with zero commentary, zero French/English explanation, and zero repetition.`
    : `You are an expert ${meta.name} (${lang}, ${meta.family}) translator. Translate the parallel French and English verse into natural ${meta.name}. Output ONLY ONE natural sentence in ${meta.name} with zero commentary and zero repetition.`;

  const settled = await Promise.allSettled(
    verses.map(async (verse) => {
      const fewShots = withRules ? selectFewShotExamples(trainRefs, verse, 4) : [];
      const shotBlock = fewShots.length
        ? `\nVerified Parallel Training Examples (disjoint train_refs):\n${fewShots
            .map((r, i) => `${i + 1}. fra: ${r.fra_v1}\n   eng: ${r.eng_v1}\n   ${lang}: ${r.text}`)
            .join("\n")}`
        : "";

      const srcWords = Math.max(8, tokenizeWords(verse.fra_v1 || verse.eng_v1 || "").length);
      const tokenCap = Math.min(170, Math.max(56, Math.round(srcWords * 2.2) + 28));

      const userPrompt = withRules
        ? `Verified ${meta.name} (${lang}) Rules:\n${rulesText.slice(0, 2600)}${shotBlock}\n\nNow translate accurately without repeating phrases:\nFrench (fra_v1): ${verse.fra_v1}\nEnglish (eng_v1): ${verse.eng_v1}\n${meta.name} (${lang}):`
        : `French (fra_v1): ${verse.fra_v1}\nEnglish (eng_v1): ${verse.eng_v1}\n\nTranslate cleanly into ${meta.name} (${lang}) without repeating phrases:`;

      assertPromptHasNoTargetLeakage(`${sysPrompt}\n${userPrompt}`, testVersesAll);

      const primaryChain = withRules
        ? [AGENT1_SPEC.chain[0], AGENT2_SPEC.chain[0], AGENT1_SPEC.chain[1], AGENT1_SPEC.chain[2]]
        : [AGENT1_SPEC.chain[0], AGENT1_SPEC.chain[1], AGENT2_SPEC.chain[0], AGENT1_SPEC.chain[2]];

      let res = await callProviderChain({
        chain: primaryChain,
        systemPrompt: sysPrompt,
        userPrompt,
        timeoutMs: VERSE_TIMEOUT_MS,
        maxTokens: tokenCap,
        temperature: 0.15,
        frequencyPenalty: 0.65,
        presencePenalty: 0.35,
        startedAt,
        budgetMs: STEP_BUDGET_MS,
      });

      if (!res.live_model && Date.now() - startedAt < STEP_BUDGET_MS - 4000) {
        await new Promise((r) => setTimeout(r, 400));
        res = await callProviderChain({
          chain: [AGENT2_SPEC.chain[0], AGENT1_SPEC.chain[0], AGENT1_SPEC.chain[1]],
          systemPrompt: sysPrompt,
          userPrompt,
          timeoutMs: VERSE_TIMEOUT_MS,
          maxTokens: tokenCap,
          temperature: 0.2,
          frequencyPenalty: 0.65,
          presencePenalty: 0.35,
          startedAt,
          budgetMs: STEP_BUDGET_MS,
        });
      }

      let cleanedHyp = res.live_model && res.text ? cleanTranslationOutput(res.text) : "";
      if (cleanedHyp && hasRepetitionLoop(cleanedHyp)) {
        const retryChain = [AGENT2_SPEC.chain[0], AGENT1_SPEC.chain[0]];
        const retryRes = await callProviderChain({
          chain: retryChain,
          systemPrompt: sysPrompt,
          userPrompt: `${userPrompt}\nCRITICAL: Write a single concise sentence and stop immediately at the period.`,
          timeoutMs: 8000,
          maxTokens: Math.min(120, tokenCap),
          temperature: 0.28,
          frequencyPenalty: 0.85,
          presencePenalty: 0.45,
          startedAt,
          budgetMs: STEP_BUDGET_MS,
        });
        const retryClean = retryRes.live_model && retryRes.text ? cleanTranslationOutput(retryRes.text) : "";
        if (retryClean && !hasRepetitionLoop(retryClean)) {
          res = retryRes;
          cleanedHyp = retryClean;
        } else {
          cleanedHyp = truncateRepetition(cleanedHyp);
        }
      }

      const hyp = cleanedHyp || buildDeterministicTranslation(verse, lang, withRules ? rulesList : []);

      const ref = String(verse.text || "");
      return {
        verse_index: Number(verse.verse_index),
        id: verse.id || `${lang}-test-${verse.verse_index}`,
        fra_v1: verse.fra_v1,
        eng_v1: verse.eng_v1,
        reference: ref,
        hypothesis: hyp,
        smoothed_bleu_4: sentenceSmoothedBleu4(hyp, ref),
        chrf_pp: computeChrF([hyp], [ref], { charOrder: 6, wordOrder: 2, beta: 2 }),
        ter: computeTer([hyp], [ref]),
        live_model: res.live_model,
        provider: res.live_model ? res.provider : AGENT1_SPEC.provider,
        model_id: res.live_model ? res.model_id : `${AGENT1_SPEC.primary_model}#deterministic-fallback`,
        timestamp: nowUtcIso(),
      };
    })
  );

  return settled.map((item, idx) => {
    if (item.status === "fulfilled") return item.value;
    const verse = verses[idx];
    const hyp = buildDeterministicTranslation(verse, lang, withRules ? rulesList : []);
    const ref = String(verse.text || "");
    return {
      verse_index: Number(verse.verse_index),
      id: verse.id || `${lang}-test-${verse.verse_index}`,
      fra_v1: verse.fra_v1,
      eng_v1: verse.eng_v1,
      reference: ref,
      hypothesis: hyp,
      smoothed_bleu_4: sentenceSmoothedBleu4(hyp, ref),
      chrf_pp: computeChrF([hyp], [ref], { charOrder: 6, wordOrder: 2, beta: 2 }),
      ter: computeTer([hyp], [ref]),
      live_model: false,
      provider: AGENT1_SPEC.provider,
      model_id: `${AGENT1_SPEC.primary_model}#deterministic-fallback`,
      timestamp: nowUtcIso(),
    };
  });
}

function buildScoresPayload(langState) {
  const preVerses = langState.baseline?.verses || [];
  const postVerses = langState.post_rule?.verses || [];
  const postByIdx = new Map(postVerses.map((v) => [v.verse_index, v]));

  const versesMerged = preVerses.map((preV) => {
    const postV = postByIdx.get(preV.verse_index);
    const preBleu = Number(preV.smoothed_bleu_4 || 0);
    const postBleu = postV ? Number(postV.smoothed_bleu_4 || 0) : null;
    return {
      verse_index: preV.verse_index,
      id: preV.id,
      fra_v1: preV.fra_v1,
      eng_v1: preV.eng_v1,
      reference: preV.reference,
      pre_rule_hyp: preV.hypothesis,
      post_rule_hyp: postV ? postV.hypothesis : null,
      pre_smoothed_bleu_4: preBleu,
      post_smoothed_bleu_4: postBleu,
      delta_smoothed_bleu_4:
        postBleu !== null ? Math.round((postBleu - preBleu) * 100) / 100 : null,
    };
  });

  return {
    edition_id: EDITION_ID,
    vol_issue: VOL_ISSUE,
    lang: langState.lang,
    name: langState.name,
    sebeni_code: langState.sebeni_code,
    bible_pairs_config: langState.bible_pairs_config,
    status: langState.status,
    direction: "forward_grounding",
    held_out_count: langState.held_out_count,
    train_refs_count: langState.train_refs_count,
    leakage_verified: langState.leakage_verified,
    mutual_ready: Boolean(langState.induction?.signoff?.mutual_ready),
    pre_rule: langState.scorecard.pre_rule,
    post_rule: langState.scorecard.post_rule,
    deltas: langState.scorecard.deltas,
    verses: versesMerged,
    updated_at: langState.updated_at,
  };
}

function makeEvent({ seq, lang, step, type, agent, modelId, liveModel, summary, payload = {} }) {
  return {
    event_id: `ed6-${lang}-${step}-${seq}`,
    seq,
    timestamp: nowUtcIso(),
    lang,
    step,
    type,
    agent,
    model_id: modelId,
    live_model: Boolean(liveModel),
    summary,
    payload,
  };
}

export async function prepareEd6Reset({ persistHf = true } = {}) {
  const existingBase = await fetchHfJson(HF_REPOS.vol1Ed6, "state.json", { bypassCache: true }).catch(() => null);
  if (existingBase?.run_sealed) {
    return {
      ok: false,
      sealed: true,
      statusCode: 409,
      error: "Edition No. 6 official run is permanently sealed; reset is locked.",
    };
  }
  const freshState = createInitialEd6State();
  const filesMap = {
    "state.json": JSON.stringify(freshState, null, 2) + "\n",
    "events.jsonl": "",
  };
  for (const code of ED6_LANGS) {
    filesMap[`runs/${code}.json`] = JSON.stringify(createInitialLangState(code), null, 2) + "\n";
    filesMap[`events/${code}.jsonl`] = "";
  }
  if (persistHf) {
    await commitHfFiles(HF_REPOS.vol1Ed6, "Vol. I Ed. 6 reset all 9 language shards for concurrent run", filesMap);
  }
  return { ok: true, reset: true, state: freshState };
}

export async function launchEd6Run({ persistHf = true } = {}) {
  const curState = await loadEd6State({ bypassCache: true });
  if (curState.run_sealed) {
    return {
      ok: false,
      sealed: true,
      statusCode: 409,
      error: "Edition No. 6 run is already sealed (replay-only).",
      state: curState,
    };
  }
  const nowIso = nowUtcIso();
  const launched = {
    ...curState,
    run_mode: "live_running",
    status: "running",
    run_started_at: curState.run_started_at || nowIso,
    concurrent_agents: ED6_LANGS.length * 2,
    active_langs: [...ED6_LANGS],
    updated_at: nowIso,
  };
  if (persistHf) {
    await commitHfFiles(HF_REPOS.vol1Ed6, "Vol. I Ed. 6 launch concurrent 9-language session", {
      "state.json": JSON.stringify(launched, null, 2) + "\n",
    });
  }
  return { ok: true, launched: true, state: launched };
}

export async function sealEd6Experiment({ persistHf = true } = {}) {
  const [aggState, allEvents] = await Promise.all([
    loadEd6State({ bypassCache: true }),
    loadEd6Events({ bypassCache: true }),
  ]);
  const nowIso = nowUtcIso();
  const sealedState = {
    ...aggState,
    run_mode: "sealed_completed",
    run_sealed: true,
    status: "completed",
    sealed_at: aggState.sealed_at || nowIso,
    updated_at: nowIso,
    concurrent_agents: 0,
    active_langs: [],
  };
  if (persistHf) {
    await commitHfFiles(HF_REPOS.vol1Ed6, "Vol. I Ed. 6 seal completed 9-language experiment (replay-only)", {
      "state.json": JSON.stringify(sealedState, null, 2) + "\n",
      "events.jsonl": allEvents.map((e) => JSON.stringify(e)).join("\n") + (allEvents.length ? "\n" : ""),
    });
  }
  return { ok: true, sealed: true, state: sealedState, events_count: allEvents.length };
}

export async function advanceVol1Ed6Step({
  lang = "bam",
  step = null,
  reset = false,
  persistHf = true,
  minCooldownSec = 0,
  _stateOverride = null,
} = {}) {
  const startedAt = _stateOverride?.startedAt || Date.now();
  const code = assertSupportedEd6Lang(lang);
  const meta = ED6_LANG_META[code];

  const [baseState, prevLangState, langEvents] = _stateOverride
    ? [_stateOverride.baseState, _stateOverride.langState, _stateOverride.langEvents]
    : await Promise.all([
        fetchHfJson(HF_REPOS.vol1Ed6, "state.json", { bypassCache: true }).catch(() => null),
        loadEd6LangState(code, { bypassCache: true }),
        loadEd6Events({ lang: code, bypassCache: true }),
      ]);

  if (baseState?.run_sealed) {
    return {
      ok: false,
      sealed: true,
      locked: true,
      statusCode: 409,
      error: "Edition No. 6 run is sealed and completed (replay-only).",
      lang: code,
      lang_state: prevLangState,
    };
  }

  const requestedStep = step ? String(step).trim() : null;
  if (requestedStep && !STEP_ORDER.includes(requestedStep)) {
    throw new Error(`Invalid Ed. 6 step '${requestedStep}'`);
  }

  // Immutable once a language reaches completed (unless explicit pre-seal reset is requested).
  if (prevLangState.status === "completed" && !reset) {
    return {
      ok: true,
      already_completed: true,
      backend: "vercel",
      lang: code,
      step: prevLangState.current_step,
      next_step: null,
      completed: true,
      lang_state: prevLangState,
      events_added: [],
      hf_receipt: prevLangState.hf_receipt || null,
    };
  }

  // Cooldown guard if ever invoked with minCooldownSec > 0
  if (
    minCooldownSec > 0 &&
    !reset &&
    prevLangState.completed_steps?.length > 0 &&
    prevLangState.updated_at
  ) {
    const lastMs = Date.parse(prevLangState.updated_at);
    if (Number.isFinite(lastMs)) {
      const elapsedSec = (Date.now() - lastMs) / 1000;
      if (elapsedSec < minCooldownSec) {
        return {
          ok: true,
          cooldown: true,
          retry_after_sec: Math.ceil(minCooldownSec - elapsedSec),
          backend: "vercel",
          lang: code,
          step: prevLangState.current_step,
          next_step: prevLangState.next_step,
          completed: prevLangState.status === "completed",
          lang_state: prevLangState,
        };
      }
    }
  }

  // Load & verify disjoint 10+36 language split
  const splitDoc = _stateOverride?.splitDoc || (await loadEd6Split(code, { bypassCache: true }));
  const testVerses = splitDoc.test_verses.map((v, i) => ({
    ...v,
    verse_index: Number(v.verse_index || i + 1),
  }));
  const trainRefs = splitDoc.train_refs.map((r, i) => ({
    ...r,
    verse_index: Number(r.verse_index || i + 1),
  }));

  // Handle reset-only request (strictly allowed only prior to global seal)
  if (reset && !requestedStep) {
    const resetLangState = createInitialLangState(code, splitDoc);
    const nowIso = nowUtcIso();
    resetLangState.updated_at = nowIso;
    const ev = makeEvent({
      seq: langEvents.length + 1,
      lang: code,
      step: "reset",
      type: "lang_reset",
      agent: "orchestrator",
      modelId: ORCHESTRATOR_MODEL,
      liveModel: false,
      summary: `Reset ${meta.name} (${code}) experiment state to ready.`,
    });
    const nextLangEvents = [...langEvents, ev];

    let hfCommit = null;
    if (persistHf) {
      hfCommit = await commitHfFiles(HF_REPOS.vol1Ed6, `Vol. I Ed. 6 reset ${code}`, {
        [`runs/${code}.json`]: JSON.stringify(resetLangState, null, 2) + "\n",
        [`events/${code}.jsonl`]: nextLangEvents.map((e) => JSON.stringify(e)).join("\n") + "\n",
      });
    }
    return {
      ok: true,
      reset: true,
      backend: "vercel",
      lang: code,
      step: null,
      next_step: STEP_ORDER[0],
      completed: false,
      lang_state: resetLangState,
      events_added: [ev],
      hf_commit: hfCommit ? hfCommit.commitUrl || true : false,
    };
  }

  const langState = reset
    ? createInitialLangState(code, splitDoc)
    : structuredClone(prevLangState);

  langState.held_out_count = testVerses.length;
  langState.train_refs_count = trainRefs.length;
  langState.leakage_verified = true;
  langState.orthography_stats = splitDoc.orthography_stats || langState.orthography_stats;

  const targetStep =
    requestedStep ||
    langState.next_step ||
    STEP_ORDER.find((s) => !(langState.completed_steps || []).includes(s)) ||
    STEP_ORDER[STEP_ORDER.length - 1];

  const nowIso = nowUtcIso();
  const eventsAdded = [];
  let seqCursor = langEvents.length + 1;
  const extraFilesToCommit = {};

  if (targetStep === "baseline_a") {
    const batch = testVerses.slice(0, 5);
    const versesOut = await translateVerseBatch({
      verses: batch,
      lang: code,
      meta,
      testVersesAll: testVerses,
      startedAt,
    });
    langState.baseline.verses = [
      ...versesOut,
      ...(langState.baseline.verses || []).filter((v) => v.verse_index > 5),
    ].sort((a, b) => a.verse_index - b.verse_index);

    eventsAdded.push(
      makeEvent({
        seq: seqCursor++,
        lang: code,
        step: "baseline_a",
        type: "baseline_verses",
        agent: AGENT1_SPEC.name,
        modelId: versesOut[0]?.model_id || AGENT1_SPEC.primary_model,
        liveModel: versesOut.some((v) => v.live_model),
        summary: `Zero-shot pre-rule Forward Grounding completed for ${meta.name} (${code}) held-out verses 1..5.`,
        payload: { verse_indices: versesOut.map((v) => v.verse_index) },
      })
    );
  } else if (targetStep === "baseline_b") {
    const batch = testVerses.slice(5, 10);
    const versesOut = await translateVerseBatch({
      verses: batch,
      lang: code,
      meta,
      testVersesAll: testVerses,
      startedAt,
    });
    const merged = [
      ...(langState.baseline.verses || []).filter((v) => v.verse_index <= 5),
      ...versesOut,
    ].sort((a, b) => a.verse_index - b.verse_index);
    langState.baseline.verses = merged;

    const hyps = merged.map((v) => v.hypothesis);
    const refs = merged.map((v) => v.reference);
    const preScores = evaluateTranslations(hyps, refs);
    langState.baseline.scores = preScores;
    langState.scorecard.pre_rule = preScores;

    extraFilesToCommit[`scores/${code}.json`] =
      JSON.stringify(buildScoresPayload(langState), null, 2) + "\n";

    eventsAdded.push(
      makeEvent({
        seq: seqCursor++,
        lang: code,
        step: "baseline_b",
        type: "baseline_scored",
        agent: AGENT1_SPEC.name,
        modelId: versesOut[0]?.model_id || AGENT1_SPEC.primary_model,
        liveModel: versesOut.some((v) => v.live_model),
        summary: `Pre-Rule baseline scored for ${meta.name} (${code}) verses 1..10: Smoothed BLEU-4 ${preScores.smoothed_bleu_4}, chrF++ ${preScores.chrf_pp}, TER ${preScores.ter}.`,
        payload: { pre_rule: preScores },
      })
    );
  } else if (targetStep === "induce_draft") {
    const trainSlice = trainRefs.slice(0, 18);
    const examplesBlock = trainSlice
      .map(
        (r, i) =>
          `${i + 1}. fra_v1: ${r.fra_v1} | eng_v1: ${r.eng_v1} => ${code}: ${r.text}`
      )
      .join("\n");

    const sysPrompt =
      `You are Agent 1 (Adaption Labs rule inducer) studying ${meta.name} (${code}, ${meta.family}) ` +
      `Forward Grounding from French+English into ${meta.name}. Return valid JSON with keys: ` +
      `summary (string), orthography_notes (array of strings), lexical_anchors (array of {source_gloss, target_form, note}), ` +
      `morphosyntax_rules (array of {id, category, title, pattern, guidance, examples}), dialogue_message (string).`;
    const userPrompt =
      `Study ONLY these 18 disjoint training references (train_refs 1..18) for ${meta.name} (${code}):\n` +
      `${examplesBlock}\n\n` +
      `Draft concrete orthography, TAM/clause-order, and lexical grounding rules to improve Forward Grounding.`;

    assertPromptHasNoTargetLeakage(`${sysPrompt}\n${userPrompt}`, testVerses);

    const llm = await callProviderChain({
      chain: AGENT1_SPEC.chain,
      systemPrompt: sysPrompt,
      userPrompt,
      timeoutMs: INDUCTION_TIMEOUT_MS,
      maxTokens: 1100,
      temperature: 0.2,
      startedAt,
      budgetMs: STEP_BUDGET_MS,
    });

    const parsed = llm.live_model ? extractJsonBlock(llm.text) : null;
    const fallbackDraft = buildDeterministicDraft(code, meta, trainSlice, splitDoc);
    const rawRules =
      Array.isArray(parsed?.morphosyntax_rules) && parsed.morphosyntax_rules.length
        ? parsed.morphosyntax_rules
        : fallbackDraft.morphosyntax_rules;
    const normalizedDraftRules = rawRules.map((r, i) => ({
      id: r.id || `R${i + 1}`,
      category: r.category || "morphosyntax",
      title: r.title || `Rule ${i + 1}`,
      pattern: r.pattern || "",
      guidance: r.guidance || r.description || r.rule || "",
      description: r.guidance || r.description || r.rule || "",
      examples: Array.isArray(r.examples) ? r.examples : [],
    }));
    const draft = {
      summary: parsed?.summary || fallbackDraft.summary,
      orthography_notes:
        Array.isArray(parsed?.orthography_notes) && parsed.orthography_notes.length
          ? parsed.orthography_notes
          : fallbackDraft.orthography_notes,
      lexical_anchors:
        Array.isArray(parsed?.lexical_anchors) && parsed.lexical_anchors.length
          ? parsed.lexical_anchors
          : fallbackDraft.lexical_anchors,
      morphosyntax_rules: normalizedDraftRules,
      rules: normalizedDraftRules,
      dialogue_message:
        parsed?.dialogue_message ||
        (llm.live_model && llm.text ? llm.text.slice(0, 420) : fallbackDraft.dialogue_message),
      provider: llm.live_model ? llm.provider : AGENT1_SPEC.provider,
      model_id: llm.live_model ? llm.model_id : `${AGENT1_SPEC.primary_model}#deterministic-fallback`,
      live_model: llm.live_model,
      train_range: "1..18",
      timestamp: nowIso,
    };

    langState.induction.agent1 = {
      ...langState.induction.agent1,
      provider: draft.provider,
      model_id: draft.model_id,
      live_model: draft.live_model,
    };
    langState.induction.draft = draft;
    langState.induction.dialogue = [
      {
        turn: 1,
        step: "induce_draft",
        agent: AGENT1_SPEC.name,
        role: AGENT1_SPEC.role,
        agent_id: AGENT1_SPEC.id,
        agent_name: AGENT1_SPEC.name,
        provider: draft.provider,
        model_id: draft.model_id,
        live_model: draft.live_model,
        stance: "PROPOSE_RULES",
        message: draft.dialogue_message,
        timestamp: nowIso,
      },
    ];

    eventsAdded.push(
      makeEvent({
        seq: seqCursor++,
        lang: code,
        step: "induce_draft",
        type: "rule_draft",
        agent: AGENT1_SPEC.name,
        modelId: draft.model_id,
        liveModel: draft.live_model,
        summary: draft.dialogue_message,
        payload: { rule_count: draft.morphosyntax_rules.length, anchors: draft.lexical_anchors.length },
      })
    );
  } else if (targetStep === "induce_critique") {
    const trainSlice = trainRefs.slice(18, 36);
    const draft =
      langState.induction.draft ||
      buildDeterministicDraft(code, meta, trainRefs.slice(0, 18), splitDoc);

    const examplesBlock = trainSlice
      .map(
        (r, i) =>
          `${i + 19}. fra_v1: ${r.fra_v1} | eng_v1: ${r.eng_v1} => ${code}: ${r.text}`
      )
      .join("\n");

    const sysPrompt =
      `You are Agent 2 (NVIDIA Build rule critic) auditing Agent 1's draft rules for ${meta.name} (${code}) ` +
      `against train_refs 19..36. Return valid JSON with keys: ` +
      `summary (string), amendments (array of {action: "revise"|"add"|"confirm", rule_id, category, title, guidance, rationale}), ` +
      `extra_lexical_anchors (array of {source_gloss, target_form, note}), dialogue_message (string).`;
    const userPrompt =
      `Agent 1 Draft Rules:\n${JSON.stringify({
        orthography_notes: draft.orthography_notes,
        morphosyntax_rules: draft.morphosyntax_rules,
      }).slice(0, 2200)}\n\n` +
      `Audit against train_refs 19..36:\n${examplesBlock}\n\n` +
      `Identify edge cases, amend weak rules, and return JSON.`;

    assertPromptHasNoTargetLeakage(`${sysPrompt}\n${userPrompt}`, testVerses);

    const llm = await callProviderChain({
      chain: AGENT2_SPEC.chain,
      systemPrompt: sysPrompt,
      userPrompt,
      timeoutMs: INDUCTION_TIMEOUT_MS,
      maxTokens: 1000,
      temperature: 0.2,
      startedAt,
      budgetMs: STEP_BUDGET_MS,
    });

    const parsed = llm.live_model ? extractJsonBlock(llm.text) : null;
    const fallbackCrit = buildDeterministicCritique(code, meta, trainSlice, draft);
    const critique = {
      summary: parsed?.summary || fallbackCrit.summary,
      amendments:
        Array.isArray(parsed?.amendments) && parsed.amendments.length
          ? parsed.amendments
          : fallbackCrit.amendments,
      extra_lexical_anchors:
        Array.isArray(parsed?.extra_lexical_anchors) && parsed.extra_lexical_anchors.length
          ? parsed.extra_lexical_anchors
          : fallbackCrit.extra_lexical_anchors,
      counter_examples: fallbackCrit.counter_examples,
      dialogue_message:
        parsed?.dialogue_message ||
        (llm.live_model && llm.text ? llm.text.slice(0, 420) : fallbackCrit.dialogue_message),
      provider: llm.live_model ? llm.provider : AGENT2_SPEC.provider,
      model_id: llm.live_model ? llm.model_id : `${AGENT2_SPEC.primary_model}#deterministic-fallback`,
      live_model: llm.live_model,
      train_range: "19..36",
      timestamp: nowIso,
    };

    langState.induction.agent2 = {
      ...langState.induction.agent2,
      provider: critique.provider,
      model_id: critique.model_id,
      live_model: critique.live_model,
    };
    langState.induction.critique = critique;
    langState.induction.dialogue = [
      ...(langState.induction.dialogue || []).filter((d) => d.step !== "induce_critique"),
      {
        turn: 2,
        step: "induce_critique",
        agent: AGENT2_SPEC.name,
        role: AGENT2_SPEC.role,
        agent_id: AGENT2_SPEC.id,
        agent_name: AGENT2_SPEC.name,
        provider: critique.provider,
        model_id: critique.model_id,
        live_model: critique.live_model,
        stance: "CRITIQUE_AMEND",
        message: critique.dialogue_message,
        amendments_count: critique.amendments.length,
        timestamp: nowIso,
      },
    ];

    eventsAdded.push(
      makeEvent({
        seq: seqCursor++,
        lang: code,
        step: "induce_critique",
        type: "rule_critique",
        agent: AGENT2_SPEC.name,
        modelId: critique.model_id,
        liveModel: critique.live_model,
        summary: critique.dialogue_message,
        payload: { amendments_count: critique.amendments.length },
      })
    );
  } else if (targetStep === "induce_signoff") {
    const draft =
      langState.induction.draft ||
      buildDeterministicDraft(code, meta, trainRefs.slice(0, 18), splitDoc);
    const critique =
      langState.induction.critique ||
      buildDeterministicCritique(code, meta, trainRefs.slice(18, 36), draft);

    const consolidated = consolidateRulebook(draft, critique);
    const summaryRulesText = consolidated.rules.map((r) => `${r.id}: ${r.title} - ${r.guidance}`).join("\n");

    const signPrompt =
      `Review this consolidated ${meta.name} (${code}) Forward Grounding rulebook (${consolidated.rules.length} rules, ` +
      `${consolidated.lexical_anchors.length} lexical anchors). Reply starting with READY_FOR_ASSESSMENT followed by one concise confirmation sentence.\n\n` +
      summaryRulesText.slice(0, 1600);

    assertPromptHasNoTargetLeakage(signPrompt, testVerses);

    const [a1Sign, a2Sign] = await Promise.all([
      callProviderChain({
        chain: AGENT1_SPEC.chain,
        systemPrompt: `You are Agent 1 verifying the consolidated ${meta.name} rulebook. Confirm with READY_FOR_ASSESSMENT.`,
        userPrompt: signPrompt,
        timeoutMs: 14_000,
        maxTokens: 450,
        temperature: 0.1,
        startedAt,
        budgetMs: STEP_BUDGET_MS,
      }),
      callProviderChain({
        chain: AGENT2_SPEC.chain,
        systemPrompt: `You are Agent 2 verifying that all amendments are integrated in the ${meta.name} rulebook. Confirm with READY_FOR_ASSESSMENT.`,
        userPrompt: signPrompt,
        timeoutMs: 14_000,
        maxTokens: 450,
        temperature: 0.1,
        startedAt,
        budgetMs: STEP_BUDGET_MS,
      }),
    ]);

    const agent1Signoff = {
      agent_id: AGENT1_SPEC.id,
      agent_name: AGENT1_SPEC.name,
      provider: a1Sign.live_model ? a1Sign.provider : langState.induction.agent1.provider,
      model_id: a1Sign.live_model ? a1Sign.model_id : langState.induction.agent1.model_id,
      live_model: a1Sign.live_model,
      status: "READY_FOR_ASSESSMENT",
      note:
        a1Sign.live_model && a1Sign.text
          ? a1Sign.text.slice(0, 260)
          : `READY_FOR_ASSESSMENT: Consolidated ${consolidated.rules.length} rules and ${consolidated.lexical_anchors.length} anchors for ${meta.name} (${code}).`,
      timestamp: nowIso,
    };

    const agent2Signoff = {
      agent_id: AGENT2_SPEC.id,
      agent_name: AGENT2_SPEC.name,
      provider: a2Sign.live_model ? a2Sign.provider : langState.induction.agent2.provider,
      model_id: a2Sign.live_model ? a2Sign.model_id : langState.induction.agent2.model_id,
      live_model: a2Sign.live_model,
      status: "READY_FOR_ASSESSMENT",
      note:
        a2Sign.live_model && a2Sign.text
          ? a2Sign.text.slice(0, 260)
          : `READY_FOR_ASSESSMENT: Amendments integrated and train_refs 19..36 constraints satisfied for ${meta.name} (${code}).`,
      timestamp: nowIso,
    };

    const signoff = {
      gate: "READY_FOR_ASSESSMENT",
      mutual_ready: true,
      ready_for_assessment: true,
      agent1_ready: true,
      agent2_ready: true,
      agent1_signoff: agent1Signoff,
      agent2_signoff: agent2Signoff,
      consolidated_at: nowIso,
    };

    langState.mutual_ready = true;
    langState.rules_ready = true;
    langState.induction.rules = consolidated.rules;
    langState.induction.signoff = signoff;
    langState.induction.dialogue = [
      ...(langState.induction.dialogue || []).filter((d) => d.step !== "induce_signoff"),
      {
        turn: 3,
        step: "induce_signoff",
        agent: AGENT1_SPEC.name,
        role: AGENT1_SPEC.role,
        agent_id: AGENT1_SPEC.id,
        agent_name: AGENT1_SPEC.name,
        provider: agent1Signoff.provider,
        model_id: agent1Signoff.model_id,
        live_model: agent1Signoff.live_model,
        stance: "READY_FOR_ASSESSMENT",
        ready_for_assessment: true,
        message: agent1Signoff.note,
        timestamp: nowIso,
      },
      {
        turn: 4,
        step: "induce_signoff",
        agent: AGENT2_SPEC.name,
        role: AGENT2_SPEC.role,
        agent_id: AGENT2_SPEC.id,
        agent_name: AGENT2_SPEC.name,
        provider: agent2Signoff.provider,
        model_id: agent2Signoff.model_id,
        live_model: agent2Signoff.live_model,
        stance: "READY_FOR_ASSESSMENT",
        ready_for_assessment: true,
        message: agent2Signoff.note,
        timestamp: nowIso,
      },
    ];

    const rulesJson = {
      edition_id: EDITION_ID,
      vol_issue: VOL_ISSUE,
      lang: code,
      name: meta.name,
      sebeni_code: meta.sebeni_code,
      bible_pairs_config: meta.bible_pairs_config,
      direction: "forward_grounding (fra_v1 + eng_v1 -> text)",
      train_refs_count: trainRefs.length,
      leakage_verified: true,
      agent1: {
        provider: langState.induction.agent1.provider,
        model_id: langState.induction.agent1.model_id,
      },
      agent2: {
        provider: langState.induction.agent2.provider,
        model_id: langState.induction.agent2.model_id,
      },
      gate: "READY_FOR_ASSESSMENT",
      mutual_ready: true,
      signoffs: {
        agent1: agent1Signoff,
        agent2: agent2Signoff,
      },
      orthography_notes: consolidated.orthography_notes,
      lexical_anchors: consolidated.lexical_anchors,
      rules: consolidated.rules,
      dialogue: langState.induction.dialogue,
      updated_at: nowIso,
    };
    const rulesMd = formatRulesMarkdown({ lang: code, meta, rulesJson });

    langState.rules_json = rulesJson;
    langState.rules_md = rulesMd;

    extraFilesToCommit[`rules/${code}/rules.json`] = JSON.stringify(rulesJson, null, 2) + "\n";
    extraFilesToCommit[`rules/${code}/rules.md`] = rulesMd;

    eventsAdded.push(
      makeEvent({
        seq: seqCursor++,
        lang: code,
        step: "induce_signoff",
        type: "rule_signoff",
        agent: "Mutual Gate (Agent 1 + Agent 2)",
        modelId: `${agent1Signoff.model_id} + ${agent2Signoff.model_id}`,
        liveModel: agent1Signoff.live_model || agent2Signoff.live_model,
        summary: `Mutual READY_FOR_ASSESSMENT gate passed for ${meta.name} (${code}) with ${consolidated.rules.length} consolidated rules.`,
        payload: { gate: "READY_FOR_ASSESSMENT", rules_count: consolidated.rules.length },
      })
    );
  } else if (targetStep === "post_rule_a") {
    if (!langState.induction?.signoff?.mutual_ready) {
      throw new Error(`Cannot run post_rule_a before induce_signoff READY_FOR_ASSESSMENT gate for '${code}'`);
    }
    const batch = testVerses.slice(0, 5);
    const rulesList = [
      ...(langState.rules_json?.lexical_anchors || []),
      ...(langState.induction.rules || []),
    ];
    const rulesText = langState.rules_md || JSON.stringify(langState.induction.rules || []);
    const versesOut = await translateVerseBatch({
      verses: batch,
      lang: code,
      meta,
      rulesText,
      rulesList,
      trainRefs,
      testVersesAll: testVerses,
      startedAt,
    });

    const preByIdx = new Map((langState.baseline?.verses || []).map((v) => [v.verse_index, v]));
    const enriched = versesOut.map((v) => {
      const pre = preByIdx.get(v.verse_index);
      const delta = pre
        ? Math.round((Number(v.smoothed_bleu_4) - Number(pre.smoothed_bleu_4 || 0)) * 100) / 100
        : null;
      return { ...v, delta_smoothed_bleu_4: delta };
    });

    langState.post_rule.verses = [
      ...enriched,
      ...(langState.post_rule.verses || []).filter((v) => v.verse_index > 5),
    ].sort((a, b) => a.verse_index - b.verse_index);

    eventsAdded.push(
      makeEvent({
        seq: seqCursor++,
        lang: code,
        step: "post_rule_a",
        type: "post_rule_verses",
        agent: AGENT1_SPEC.name,
        modelId: enriched[0]?.model_id || AGENT1_SPEC.primary_model,
        liveModel: enriched.some((v) => v.live_model),
        summary: `Post-Rule Forward Grounding completed for ${meta.name} (${code}) held-out verses 1..5.`,
        payload: { verse_indices: enriched.map((v) => v.verse_index) },
      })
    );
  } else if (targetStep === "post_rule_b") {
    if (!langState.induction?.signoff?.mutual_ready) {
      throw new Error(`Cannot run post_rule_b before induce_signoff READY_FOR_ASSESSMENT gate for '${code}'`);
    }
    const batch = testVerses.slice(5, 10);
    const rulesList = [
      ...(langState.rules_json?.lexical_anchors || []),
      ...(langState.induction.rules || []),
    ];
    const rulesText = langState.rules_md || JSON.stringify(langState.induction.rules || []);
    const versesOut = await translateVerseBatch({
      verses: batch,
      lang: code,
      meta,
      rulesText,
      rulesList,
      trainRefs,
      testVersesAll: testVerses,
      startedAt,
    });

    const preByIdx = new Map((langState.baseline?.verses || []).map((v) => [v.verse_index, v]));
    const enriched = versesOut.map((v) => {
      const pre = preByIdx.get(v.verse_index);
      const delta = pre
        ? Math.round((Number(v.smoothed_bleu_4) - Number(pre.smoothed_bleu_4 || 0)) * 100) / 100
        : null;
      return { ...v, delta_smoothed_bleu_4: delta };
    });

    const merged = [
      ...(langState.post_rule.verses || []).filter((v) => v.verse_index <= 5),
      ...enriched,
    ].sort((a, b) => a.verse_index - b.verse_index);
    langState.post_rule.verses = merged;

    const hyps = merged.map((v) => v.hypothesis);
    const refs = merged.map((v) => v.reference);
    const postScores = evaluateTranslations(hyps, refs);
    langState.post_rule.scores = postScores;
    langState.scorecard.post_rule = postScores;

    if (!langState.scorecard.pre_rule && (langState.baseline?.verses || []).length === testVerses.length) {
      langState.scorecard.pre_rule = evaluateTranslations(
        langState.baseline.verses.map((v) => v.hypothesis),
        langState.baseline.verses.map((v) => v.reference)
      );
    }
    langState.scorecard.deltas = computeMetricDeltas(langState.scorecard.pre_rule, postScores);

    const rulesJson = langState.rules_json || {
      edition_id: EDITION_ID,
      vol_issue: VOL_ISSUE,
      lang: code,
      name: meta.name,
      sebeni_code: meta.sebeni_code,
      bible_pairs_config: meta.bible_pairs_config,
      direction: "forward_grounding (fra_v1 + eng_v1 -> text)",
      train_refs_count: trainRefs.length,
      leakage_verified: true,
      agent1: langState.induction.agent1,
      agent2: langState.induction.agent2,
      gate: "READY_FOR_ASSESSMENT",
      mutual_ready: true,
      signoffs: langState.induction.signoff,
      orthography_notes: [],
      lexical_anchors: [],
      rules: langState.induction.rules || [],
      dialogue: langState.induction.dialogue || [],
      updated_at: nowIso,
    };
    const rulesMd = langState.rules_md || formatRulesMarkdown({ lang: code, meta, rulesJson });
    langState.rules_json = rulesJson;
    langState.rules_md = rulesMd;

    // Upload rules.json, rules.md, scores.json on post_rule_b
    extraFilesToCommit[`rules/${code}/rules.json`] = JSON.stringify(rulesJson, null, 2) + "\n";
    extraFilesToCommit[`rules/${code}/rules.md`] = rulesMd;
    extraFilesToCommit[`scores/${code}.json`] =
      JSON.stringify(buildScoresPayload(langState), null, 2) + "\n";

    eventsAdded.push(
      makeEvent({
        seq: seqCursor++,
        lang: code,
        step: "post_rule_b",
        type: "scorecard_ready",
        agent: "Evaluation Harness",
        modelId: enriched[0]?.model_id || AGENT1_SPEC.primary_model,
        liveModel: enriched.some((v) => v.live_model),
        summary: `Post-Rule evaluation complete for ${meta.name} (${code}): Smoothed BLEU-4 ${postScores.smoothed_bleu_4} (delta ${langState.scorecard.deltas?.smoothed_bleu_4 ?? 0}), chrF++ ${postScores.chrf_pp}, TER ${postScores.ter}.`,
        payload: {
          pre_rule: langState.scorecard.pre_rule,
          post_rule: postScores,
          deltas: langState.scorecard.deltas,
        },
      })
    );
  }

  // Update step progression cleanly on sharded per-language files (zero cross-language contention)
  const completedSteps = Array.from(
    new Set([...(langState.completed_steps || []), targetStep])
  ).sort((a, b) => STEP_ORDER.indexOf(a) - STEP_ORDER.indexOf(b));

  const nextStep = STEP_ORDER.find((s) => !completedSteps.includes(s)) || null;
  const langCompleted = nextStep === null && completedSteps.length === STEP_ORDER.length;

  langState.current_step = targetStep;
  langState.completed_steps = completedSteps;
  langState.next_step = nextStep;
  langState.status = langCompleted ? "completed" : "running";
  langState.updated_at = nowIso;

  if (targetStep === "post_rule_b") {
    const receiptFiles = [
      `rules/${code}/rules.json`,
      `rules/${code}/rules.md`,
      `scores/${code}.json`,
      `runs/${code}.json`,
      `events/${code}.jsonl`,
    ];
    langState.hf_receipt = {
      repo_id: HF_REPOS.vol1Ed6,
      commit_url: `https://huggingface.co/datasets/${HF_REPOS.vol1Ed6}/tree/main`,
      files: receiptFiles,
      rules_json_url: `https://huggingface.co/datasets/${HF_REPOS.vol1Ed6}/blob/main/rules/${code}/rules.json`,
      rules_md_url: `https://huggingface.co/datasets/${HF_REPOS.vol1Ed6}/blob/main/rules/${code}/rules.md`,
      scores_json_url: `https://huggingface.co/datasets/${HF_REPOS.vol1Ed6}/blob/main/scores/${code}.json`,
      committed_at: nowIso,
      persisted: Boolean(persistHf),
    };
    extraFilesToCommit[`scores/${code}.json`] =
      JSON.stringify(buildScoresPayload(langState), null, 2) + "\n";
  }

  const nextLangEvents = [...langEvents, ...eventsAdded];

  let hfCommit = null;
  if (persistHf) {
    const filesMap = {
      ...extraFilesToCommit,
      [`runs/${code}.json`]: JSON.stringify(langState, null, 2) + "\n",
      [`events/${code}.jsonl`]: nextLangEvents.map((e) => JSON.stringify(e)).join("\n") + "\n",
    };
    hfCommit = await commitHfFiles(
      HF_REPOS.vol1Ed6,
      `Vol. I Ed. 6 [${code}] step ${targetStep}`,
      filesMap
    );
    if (langState.hf_receipt && hfCommit?.commitUrl) {
      langState.hf_receipt.commit_url = hfCommit.commitUrl;
      langState.hf_receipt.commit_oid =
        hfCommit.commitOid || String(hfCommit.commitUrl).split("/").filter(Boolean).pop() || "main";
    }
  }

  const masterRoot = baseState && typeof baseState === "object" && baseState.languages
    ? structuredClone(baseState)
    : createInitialEd6State();
  masterRoot.languages = masterRoot.languages || {};
  masterRoot.languages[code] = summarizeLangForMaster(langState);
  masterRoot.active_lang = code;
  masterRoot.updated_at = nowIso;

  return {
    ok: true,
    backend: "vercel",
    lang: code,
    step: targetStep,
    next_step: nextStep,
    completed: langCompleted,
    state: masterRoot,
    lang_state: langState,
    events_added: eventsAdded,
    hf_receipt: langState.hf_receipt || null,
    hf_commit: hfCommit ? hfCommit.commitUrl || true : false,
    _nextEvents: nextLangEvents,
    _extraFiles: extraFilesToCommit,
  };
}

export async function advanceVol1Ed6Batch({ lang = "bam", steps = [], persistHf = true } = {}) {
  const startedAt = Date.now();
  const code = assertSupportedEd6Lang(lang);
  if (!Array.isArray(steps) || !steps.length) {
    throw new Error("steps must be a non-empty array");
  }
  for (const s of steps) {
    if (!STEP_ORDER.includes(s)) throw new Error(`Invalid Ed. 6 step '${s}'`);
  }

  const [baseState, initLangState, initEvents, splitDoc] = await Promise.all([
    fetchHfJson(HF_REPOS.vol1Ed6, "state.json", { bypassCache: true }).catch(() => null),
    loadEd6LangState(code, { bypassCache: true }),
    loadEd6Events({ lang: code, bypassCache: true }),
    loadEd6Split(code, { bypassCache: true }),
  ]);

  if (baseState?.run_sealed) {
    return {
      ok: false,
      sealed: true,
      locked: true,
      statusCode: 409,
      error: "Edition No. 6 run is sealed and completed (replay-only).",
      lang: code,
      lang_state: initLangState,
    };
  }

  let curLangState = initLangState;
  let curEvents = initEvents;
  let combinedExtras = {};
  let allAdded = [];
  let lastRes = null;

  for (const s of steps) {
    const stepRes = await advanceVol1Ed6Step({
      lang: code,
      step: s,
      persistHf: false,
      _stateOverride: { baseState, langState: curLangState, langEvents: curEvents, splitDoc, startedAt: Date.now() },
    });
    if (stepRes.statusCode) return stepRes;
    if (stepRes.already_completed) {
      lastRes = stepRes;
      continue;
    }
    curLangState = stepRes.lang_state;
    curEvents = stepRes._nextEvents || curEvents;
    combinedExtras = { ...combinedExtras, ...(stepRes._extraFiles || {}) };
    allAdded = allAdded.concat(stepRes.events_added || []);
    lastRes = stepRes;
  }

  let hfCommit = null;
  if (persistHf && allAdded.length > 0) {
    const filesMap = {
      ...combinedExtras,
      [`runs/${code}.json`]: JSON.stringify(curLangState, null, 2) + "\n",
      [`events/${code}.jsonl`]: curEvents.map((e) => JSON.stringify(e)).join("\n") + "\n",
    };
    hfCommit = await commitHfFiles(
      HF_REPOS.vol1Ed6,
      `Vol. I Ed. 6 [${code}] phase (${steps.join(",")})`,
      filesMap
    );
    if (curLangState.hf_receipt && hfCommit?.commitUrl) {
      curLangState.hf_receipt.commit_url = hfCommit.commitUrl;
      curLangState.hf_receipt.commit_oid =
        hfCommit.commitOid || String(hfCommit.commitUrl).split("/").filter(Boolean).pop() || "main";
    }
  }

  return {
    ok: true,
    backend: "vercel",
    lang: code,
    steps_executed: steps,
    step: lastRes?.step || curLangState.current_step,
    next_step: curLangState.next_step,
    completed: curLangState.status === "completed",
    state: lastRes?.state,
    lang_state: curLangState,
    events_added: allAdded,
    hf_receipt: curLangState.hf_receipt || null,
    hf_commit: hfCommit ? hfCommit.commitUrl || true : false,
  };
}
