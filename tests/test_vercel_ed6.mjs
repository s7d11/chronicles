import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { fileURLToPath } from "node:url";

import { HF_REPOS } from "../deploy/vercel/lib/chronicle.js";
import {
  computeChrF,
  computeMetricDeltas,
  computeTer,
  corpusBleu,
  evaluateTranslations,
  sentenceSmoothedBleu4,
  tokenizeWords,
} from "../deploy/vercel/lib/ed6_metrics.js";
import {
  AGENT1_SPEC,
  AGENT2_SPEC,
  ED6_LANGS,
  EXCLUDED_NON_SEBENI_LANGS,
  STEP_ORDER,
  advanceVol1Ed6Step,
  assertNoTrainTestLeakage,
  assertNoVertexGemini,
  assertPromptHasNoTargetLeakage,
  assertSupportedEd6Lang,
  callProviderChain,
  createInitialEd6State,
  hasRepetitionLoop,
  sealEd6Experiment,
} from "../deploy/vercel/lib/ed6_engine.js";
import routerHandler from "../deploy/vercel/api/router.js";

function makeMockRes() {
  return {
    statusCode: 200,
    headers: {},
    body: "",
    ended: false,
    status(code) {
      this.statusCode = code;
      return this;
    },
    setHeader(k, v) {
      this.headers[k.toLowerCase()] = v;
    },
    send(payload) {
      this.body = String(payload ?? "");
      return this;
    },
    end(payload) {
      if (payload !== undefined) this.body = String(payload);
      this.ended = true;
      return this;
    },
  };
}

function makeReq({ method = "GET", url = "/", headers = {}, body = undefined } = {}) {
  return {
    method,
    url,
    headers,
    body,
    async *[Symbol.asyncIterator]() {
      if (body !== undefined && typeof body !== "object") {
        yield Buffer.from(String(body), "utf8");
      }
    },
  };
}

function parseNdjsonCommit(rawBody) {
  const out = {};
  for (const line of String(rawBody || "").split(/\r?\n/)) {
    const s = line.trim();
    if (!s) continue;
    const obj = JSON.parse(s);
    if (obj.key === "file" && obj.value?.path) {
      out[obj.value.path] = Buffer.from(obj.value.content, "base64").toString("utf8");
    }
  }
  return out;
}

function makeSyntheticSplit(lang = "bam") {
  const test_verses = Array.from({ length: 10 }, (_, idx) => {
    const n = idx + 1;
    return {
      verse_index: n,
      id: `${lang}-test-${n}`,
      fra_v1: `Au commencement verse francais numero ${n} de paix.`,
      eng_v1: `In the beginning English verse number ${n} of peace.`,
      text: `A daminɛ bamanankan kalansen ${n} ni hɛrɛ ye.`,
    };
  });
  const train_refs = Array.from({ length: 36 }, (_, idx) => {
    const n = idx + 1;
    return {
      verse_index: n,
      id: `${lang}-train-${n}`,
      fra_v1: `Parole de sagesse numero ${n} dans le livre ancien.`,
      eng_v1: `Word of wisdom number ${n} in the ancient book.`,
      text: `Hakili kuma ${n} bɛ sɛbɛn kɔrɔ kɔnɔ ni tɛmɛsira ɲɛ.`,
    };
  });
  return {
    lang,
    name: "Bambara",
    sebeni_code: "bam",
    bible_pairs_config: "bam",
    seed: 4206,
    test_verses,
    train_refs,
    orthography_stats: {
      special_chars: ["ɛ", "ɔ", "ŋ", "ɲ"],
      nfc_clean: true,
    },
  };
}

test("ed6_metrics computes exact match, Chen-Cherry smoothed BLEU-4, chrF, chrF++, TER, and deltas", () => {
  const refs = [
    "A daminɛ la Ala ye sankolo ni dugukolo da.",
    "Hɛrɛ ka kɛ aw ni ɲɔgɔn cɛ tuma bɛɛ.",
  ];
  const exact = evaluateTranslations(refs, refs);
  assert.equal(exact.bleu_1, 100);
  assert.equal(exact.bleu_4, 100);
  assert.equal(exact.smoothed_bleu_4, 100);
  assert.equal(exact.chrf, 100);
  assert.equal(exact.chrf_pp, 100);
  assert.equal(exact.ter, 0);
  assert.equal(exact.length_ratio, 1);

  const empty = evaluateTranslations(["", ""], refs);
  assert.equal(empty.bleu_1, 0);
  assert.equal(empty.smoothed_bleu_4, 0);
  assert.equal(empty.chrf, 0);

  // Unigram-only overlap yields 0 unsmoothed BLEU-4, >0 Chen-Cherry smoothed BLEU-4
  const partialHyp = ["A kɛra sankolo kɔnɔ dugukolo kɛrɛ fɛ."];
  const partialRef = ["A daminɛ la Ala ye sankolo ni dugukolo da."];
  const partialBleu = corpusBleu(partialHyp, partialRef);
  assert.equal(partialBleu.bleu_4, 0);
  assert.ok(partialBleu.smoothed_bleu_4 > 0);
  assert.ok(sentenceSmoothedBleu4(partialHyp[0], partialRef[0]) > 0);

  // Unicode Malian orthography tokens are preserved intact
  const toks = tokenizeWords("Tɔrɔ sɔɔ, hɛrɛ ni ɲɛgɛn!");
  assert.deepEqual(toks, ["Tɔrɔ", "sɔɔ", ",", "hɛrɛ", "ni", "ɲɛgɛn", "!"]);

  // TER block shift reduces edit distance vs pure Levenshtein
  const terShifted = computeTer(["on the mat the cat sat"], ["the cat sat on the mat"]);
  assert.ok(terShifted > 0 && terShifted <= 25, `Expected TER shift <= 25, got ${terShifted}`);

  const chrf = computeChrF(partialHyp, partialRef, { charOrder: 6, wordOrder: 0, beta: 2 });
  const chrfPp = computeChrF(partialHyp, partialRef, { charOrder: 6, wordOrder: 2, beta: 2 });
  assert.ok(chrf > 0 && chrfPp > 0);

  const deltas = computeMetricDeltas(
    { bleu_1: 10, bleu_2: 4, bleu_3: 1, bleu_4: 0, smoothed_bleu_4: 5, mean_sentence_smoothed_bleu_4: 5, chrf: 20, chrf_pp: 18, ter: 80, length_ratio: 0.8 },
    { bleu_1: 22, bleu_2: 11, bleu_3: 6, bleu_4: 3, smoothed_bleu_4: 14, mean_sentence_smoothed_bleu_4: 13, chrf: 35, chrf_pp: 33, ter: 62, length_ratio: 0.96 }
  );
  assert.equal(deltas.smoothed_bleu_4, 9);
  assert.equal(deltas.ter, -18);
  assert.equal(deltas.ter_reduction, 18);
});

test("HF_REPOS.vol1Ed6, 9-language allowlist, non-sebeni exclusions, and zero-Vertex/zero-Gemini policy hold", () => {
  assert.equal(HF_REPOS.vol1Ed6, "s7d11/chronicles-vol1-ed6-rules");
  assert.deepEqual(ED6_LANGS, ["bam", "bmq", "dts", "ffm", "kao", "mwk", "myk", "spp", "taq"]);
  assert.equal(STEP_ORDER.length, 7);

  for (const lang of ED6_LANGS) {
    assert.equal(assertSupportedEd6Lang(lang), lang);
  }
  for (const excluded of EXCLUDED_NON_SEBENI_LANGS) {
    assert.throws(() => assertSupportedEd6Lang(excluded), /excluded/i);
  }

  assert.throws(() => assertNoVertexGemini("vertex", "gemma-4-31b-it"), /Vertex/i);
  assert.throws(() => assertNoVertexGemini("nvidia", "google/gemini-2.5-pro"), /Gemini/i);
  assert.throws(() => assertNoVertexGemini("openrouter_free", "openrouter/free"), /auto-router/i);
  assert.equal(assertNoVertexGemini("adaption", "gemma-4-31b-it"), true);
  assert.equal(assertNoVertexGemini("adaption", "qwen3.8-27b"), true);
  assert.equal(assertNoVertexGemini("nvidia", "mistralai/mistral-large-4-1t-a52b"), true);
  assert.equal(assertNoVertexGemini("nvidia", "nvidia/nemotron-3-ultra-550b-a55b"), true);

  // Verify vercel.json still respects Hobby 1-cron limit
  const vercelCfgPath = fileURLToPath(new URL("../deploy/vercel/vercel.json", import.meta.url));
  const vercelCfg = JSON.parse(fs.readFileSync(vercelCfgPath, "utf8"));
  assert.equal(vercelCfg.crons.length, 1);
});

test("Leakage guard blocks overlapping text, id, source pair, orthography_stats, and prompt leakage", () => {
  const clean = makeSyntheticSplit("bam");
  assert.equal(assertNoTrainTestLeakage(clean), true);

  const leakText = makeSyntheticSplit("bam");
  leakText.train_refs[5].text = leakText.test_verses[0].text;
  assert.throws(() => assertNoTrainTestLeakage(leakText), /leakage/i);

  const leakId = makeSyntheticSplit("bam");
  leakId.train_refs[0].id = leakId.test_verses[2].id;
  assert.throws(() => assertNoTrainTestLeakage(leakId), /overlapping verse id/i);

  const leakSource = makeSyntheticSplit("bam");
  leakSource.train_refs[1].fra_v1 = leakSource.test_verses[1].fra_v1;
  leakSource.train_refs[1].eng_v1 = leakSource.test_verses[1].eng_v1;
  assert.throws(() => assertNoTrainTestLeakage(leakSource), /overlapping \(fra_v1, eng_v1\)/i);

  const leakOrtho = makeSyntheticSplit("bam");
  leakOrtho.orthography_stats.leaked_sample = leakOrtho.test_verses[0].text;
  assert.throws(() => assertNoTrainTestLeakage(leakOrtho), /orthography_stats/i);

  assert.throws(
    () => assertPromptHasNoTargetLeakage(`Translate: ${clean.test_verses[0].text}`, clean.test_verses),
    /Prompt target leakage/i
  );
});

test("Provider fallback chain handles 429 throttle and blocks Vertex/Gemini responses", async () => {
  const origFetch = globalThis.fetch;
  const origEnv = {
    NVIDIA_KEY: process.env.NVIDIA_KEY,
    ADOPTION_KEY: process.env.ADOPTION_KEY,
    OPENROUTER: process.env.OPENROUTER,
  };
  try {
    process.env.NVIDIA_KEY = "nv-test";
    process.env.ADOPTION_KEY = "ad-test";
    process.env.OPENROUTER = "or-test";

    const calledUrls = [];
    globalThis.fetch = async (url, init = {}) => {
      const sUrl = String(url);
      const body = JSON.parse(init.body || "{}");
      calledUrls.push({ url: sUrl, model: body.model });
      // Throttle NVIDIA Build primary & secondary, succeed on Adaption glm-5.3-flash
      if (sUrl.includes("nvidia.com")) {
        return new Response("throttled", { status: 429 });
      }
      return new Response(
        JSON.stringify({
          model: body.model,
          choices: [{ message: { content: "Fallback response from glm-5.3-flash" } }],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    };

    const res = await callProviderChain({
      chain: AGENT2_SPEC.chain,
      systemPrompt: "sys",
      userPrompt: "user",
      startedAt: Date.now(),
    });
    assert.equal(res.live_model, true);
    assert.equal(res.model_id, "glm-5.3-flash");
    assert.equal(calledUrls.length, 3);

    // Block Gemini response on OpenRouter
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          model: "google/gemini-2.5-flash",
          choices: [{ message: { content: "bad" } }],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    await assert.rejects(
      () =>
        callProviderChain({
          chain: [{ provider: "openrouter_free", model_id: "baidu/ernie-5.5-flash-preview:free" }],
          systemPrompt: "sys",
          userPrompt: "user",
          startedAt: Date.now(),
        }),
      /Gemini/i
    );
  } finally {
    globalThis.fetch = origFetch;
    for (const [k, v] of Object.entries(origEnv)) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  }
});

test("7-step granular progression advances baseline -> two-agent induction + signoff -> post_rule and commits HF payload contract", async () => {
  const origFetch = globalThis.fetch;
  const origEnv = {
    HF_KEY: process.env.HF_KEY,
    NVIDIA_KEY: process.env.NVIDIA_KEY,
    ADOPTION_KEY: process.env.ADOPTION_KEY,
  };

  const split = makeSyntheticSplit("bam");
  const hfStore = new Map([
    ["splits/bam.json", JSON.stringify(split)],
    ["state.json", JSON.stringify(createInitialEd6State())],
  ]);
  const promptCaptures = [];

  try {
    process.env.HF_KEY = "hf-test-tok";
    process.env.NVIDIA_KEY = "nv-test-tok";
    process.env.ADOPTION_KEY = "ad-test-tok";

    globalThis.fetch = async (url, init = {}) => {
      const sUrl = String(url);
      if (sUrl.includes(`/datasets/${HF_REPOS.vol1Ed6}/resolve/main/`)) {
        const filePath = sUrl.split("/resolve/main/")[1];
        if (!hfStore.has(filePath)) return new Response("Not Found", { status: 404 });
        return new Response(hfStore.get(filePath), { status: 200 });
      }
      if (sUrl.includes(`/api/datasets/${HF_REPOS.vol1Ed6}/commit/main`)) {
        const files = parseNdjsonCommit(init.body);
        for (const [k, v] of Object.entries(files)) hfStore.set(k, v);
        return new Response(
          JSON.stringify({ commitUrl: `https://huggingface.co/datasets/${HF_REPOS.vol1Ed6}/commit/mock123` }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }

      const body = JSON.parse(init.body || "{}");
      const joinedPrompt = (body.messages || []).map((m) => m.content).join("\n");
      promptCaptures.push({ url: sUrl, model: body.model, prompt: joinedPrompt });

      if (joinedPrompt.includes("Draft concrete orthography")) {
        return new Response(
          JSON.stringify({
            model: body.model,
            choices: [
              {
                message: {
                  content: JSON.stringify({
                    summary: "Agent 1 Bambara rule draft from train_refs 1..18",
                    orthography_notes: ["Preserve ɛ, ɔ, ŋ, ɲ in NFC"],
                    lexical_anchors: [{ source_gloss: "paix", target_form: "hɛrɛ", note: "train_ref" }],
                    morphosyntax_rules: [
                      {
                        id: "R1",
                        category: "orthography",
                        title: "NFC Diacritics",
                        pattern: "ɛ/ɔ",
                        guidance: "Use canonical Bambara ɛ and ɔ.",
                        examples: [],
                      },
                    ],
                    dialogue_message: "Proposed R1 and lexical anchors for Bambara.",
                  }),
                },
              },
            ],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (joinedPrompt.includes("Audit against train_refs 19..36")) {
        return new Response(
          JSON.stringify({
            model: body.model,
            choices: [
              {
                message: {
                  content: JSON.stringify({
                    summary: "Agent 2 critique over train_refs 19..36",
                    amendments: [
                      {
                        action: "add",
                        rule_id: "R2",
                        category: "morphosyntax",
                        title: "Postposition Placement",
                        guidance: "Place postpositions kɔnɔ/ye after noun phrase.",
                        rationale: "Verified on train_refs 19..36",
                      },
                    ],
                    extra_lexical_anchors: [{ source_gloss: "commencement", target_form: "daminɛ", note: "train_ref" }],
                    dialogue_message: "Added R2 postposition placement from train_refs 19..36.",
                  }),
                },
              },
            ],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (joinedPrompt.includes("Verified Bambara (bam) Rules")) {
        return new Response(
          JSON.stringify({
            model: body.model,
            choices: [{ message: { content: "A daminɛ bamanankan kalansen 1 ni hɛrɛ ye." } }],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (joinedPrompt.includes("READY_FOR_ASSESSMENT")) {
        return new Response(
          JSON.stringify({
            model: body.model,
            choices: [{ message: { content: "READY_FOR_ASSESSMENT: Verified consolidated Bambara rulebook." } }],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          model: body.model,
          choices: [{ message: { content: "Bamanankan kalansen daminɛ." } }],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    };

    // Guard: post_rule_a cannot run before induce_signoff READY_FOR_ASSESSMENT
    await assert.rejects(
      () => advanceVol1Ed6Step({ lang: "bam", step: "post_rule_a", persistHf: false }),
      /READY_FOR_ASSESSMENT/i
    );

    let lastRes = null;
    for (const stepName of STEP_ORDER) {
      lastRes = await advanceVol1Ed6Step({ lang: "bam", persistHf: true });
      assert.equal(lastRes.ok, true);
      assert.equal(lastRes.step, stepName);
    }

    assert.equal(lastRes.completed, true);
    assert.equal(lastRes.next_step, null);
    assert.ok(lastRes.hf_receipt);
    assert.ok(lastRes.hf_receipt.commit_url.includes("mock123"));

    // Verify ZERO held-out test_verses target text ever entered any LLM prompt
    for (const cap of promptCaptures) {
      assertPromptHasNoTargetLeakage(cap.prompt, split.test_verses);
    }

    // Verify HF sharded files committed
    assert.ok(hfStore.has("rules/bam/rules.json"));
    assert.ok(hfStore.has("rules/bam/rules.md"));
    assert.ok(hfStore.has("scores/bam.json"));
    assert.ok(hfStore.has("runs/bam.json"));
    assert.ok(hfStore.has("events/bam.jsonl"));

    // Sealing writes consolidated state.json & events.jsonl and locks future steps
    const sealedRes = await sealEd6Experiment({ persistHf: true });
    assert.equal(sealedRes.sealed, true);
    assert.ok(hfStore.has("state.json"));
    assert.ok(hfStore.has("events.jsonl"));
    assert.equal(JSON.parse(hfStore.get("state.json")).run_sealed, true);

    const blockedAfterSeal = await advanceVol1Ed6Step({ lang: "bmq", persistHf: false });
    assert.equal(blockedAfterSeal.ok, false);
    assert.equal(blockedAfterSeal.sealed, true);

    assert.equal(hasRepetitionLoop("kɛ ladi ladi kɛ ladi ladi kɛ ladi ladi kɛ ladi ladi"), true);
    assert.equal(hasRepetitionLoop("Balimaw, aw kɔni welela hɔrɔnya de kama."), false);

    const rulesJson = JSON.parse(hfStore.get("rules/bam/rules.json"));
    assert.equal(rulesJson.lang, "bam");
    assert.equal(rulesJson.gate, "READY_FOR_ASSESSMENT");
    assert.equal(rulesJson.mutual_ready, true);
    assert.equal(rulesJson.rules.length, 2);

    const rulesMd = hfStore.get("rules/bam/rules.md");
    assert.ok(rulesMd.includes("READY_FOR_ASSESSMENT"));
    assert.ok(rulesMd.includes("Postposition Placement"));

    const scoresJson = JSON.parse(hfStore.get("scores/bam.json"));
    assert.equal(scoresJson.lang, "bam");
    assert.equal(scoresJson.verses.length, 10);
    assert.equal(scoresJson.leakage_verified, true);
    assert.ok(scoresJson.deltas.smoothed_bleu_4 > 0);
  } finally {
    globalThis.fetch = origFetch;
    for (const [k, v] of Object.entries(origEnv)) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  }
});

test("Router endpoints serve /api/vol1-ed6/state, lang, stream, tick cooldown, and Bearer step", async () => {
  const origFetch = globalThis.fetch;
  const origEnv = {
    HF_KEY: process.env.HF_KEY,
    SWARM_ADMIN_TOKEN: process.env.SWARM_ADMIN_TOKEN,
  };

  const split = makeSyntheticSplit("bam");
  const hfStore = new Map([
    ["splits/bam.json", JSON.stringify(split)],
    ["state.json", JSON.stringify(createInitialEd6State())],
  ]);

  try {
    process.env.HF_KEY = "hf-test-tok";
    process.env.SWARM_ADMIN_TOKEN = "admin-tok-ed6";

    globalThis.fetch = async (url, init = {}) => {
      const sUrl = String(url);
      if (sUrl.includes(`/datasets/${HF_REPOS.vol1Ed6}/resolve/main/`)) {
        const filePath = sUrl.split("/resolve/main/")[1];
        if (!hfStore.has(filePath)) return new Response("Not Found", { status: 404 });
        return new Response(hfStore.get(filePath), { status: 200 });
      }
      if (sUrl.includes(`/api/datasets/${HF_REPOS.vol1Ed6}/commit/main`)) {
        const files = parseNdjsonCommit(init.body);
        for (const [k, v] of Object.entries(files)) hfStore.set(k, v);
        return new Response(JSON.stringify({ commitUrl: "https://huggingface.co/commit/ok" }), { status: 200 });
      }
      return new Response("Not Found", { status: 404 });
    };

    // Root index advertises /api/vol1-ed6/*
    const rIdx = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api" }), rIdx);
    assert.equal(rIdx.statusCode, 200);
    const idxJson = JSON.parse(rIdx.body);
    assert.ok(idxJson.routes.includes("/api/vol1-ed6/state"));
    assert.equal(idxJson.datasets.vol1Ed6, "s7d11/chronicles-vol1-ed6-rules");

    // GET /api/vol1-ed6/state
    const rState = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol1-ed6/state?fresh=1" }), rState);
    assert.equal(rState.statusCode, 200);
    assert.equal(JSON.parse(rState.body).edition_id, "vol-01-no-06");

    // Excluded non-sebeni language -> 404
    const rExcluded = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol1-ed6/lang?lang=bbo" }), rExcluded);
    assert.equal(rExcluded.statusCode, 404);

    // GET /api/vol1-ed6/tick -> 405
    const rTickGet = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol1-ed6/tick" }), rTickGet);
    assert.equal(rTickGet.statusCode, 405);

    // Public POST /api/vol1-ed6/tick is disabled/locked -> 403
    const rTickLocked = makeMockRes();
    await routerHandler(makeReq({ method: "POST", url: "/api/vol1-ed6/tick", body: { lang: "bam" } }), rTickLocked);
    assert.equal(rTickLocked.statusCode, 403);
    assert.equal(JSON.parse(rTickLocked.body).locked, true);

    // POST /api/vol1-ed6/step without auth -> 401
    const rStepNoAuth = makeMockRes();
    await routerHandler(makeReq({ method: "POST", url: "/api/vol1-ed6/step", body: { lang: "bam" } }), rStepNoAuth);
    assert.equal(rStepNoAuth.statusCode, 401);

    // POST /api/vol1-ed6/step action=launch -> opens single live session
    const rLaunch = makeMockRes();
    await routerHandler(
      makeReq({
        method: "POST",
        url: "/api/vol1-ed6/step",
        headers: { authorization: "Bearer admin-tok-ed6" },
        body: { action: "launch" },
      }),
      rLaunch
    );
    assert.equal(rLaunch.statusCode, 200);
    assert.equal(JSON.parse(rLaunch.body).launched, true);

    // POST /api/vol1-ed6/step advances baseline_a then baseline_b
    const rStepA = makeMockRes();
    await routerHandler(
      makeReq({
        method: "POST",
        url: "/api/vol1-ed6/step",
        headers: { authorization: "Bearer admin-tok-ed6" },
        body: { lang: "bam" },
      }),
      rStepA
    );
    assert.equal(rStepA.statusCode, 200);
    assert.equal(JSON.parse(rStepA.body).step, "baseline_a");

    const rStepB = makeMockRes();
    await routerHandler(
      makeReq({
        method: "POST",
        url: "/api/vol1-ed6/step",
        headers: { authorization: "Bearer admin-tok-ed6" },
        body: { lang: "bam" },
      }),
      rStepB
    );
    assert.equal(rStepB.statusCode, 200);
    const stepJson = JSON.parse(rStepB.body);
    assert.equal(stepJson.step, "baseline_b");
    assert.ok(stepJson.lang_state.scorecard.pre_rule);

    // GET /api/vol1-ed6/lang?lang=bam reflects baseline_b
    const rLang = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol1-ed6/lang?lang=bam&fresh=1" }), rLang);
    assert.equal(rLang.statusCode, 200);
    const langJson = JSON.parse(rLang.body);
    assert.equal(langJson.baseline.verses.length, 10);

    // GET /api/vol1-ed6/stream?lang=bam returns SSE events from sharded events/bam.jsonl
    const rSse = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol1-ed6/stream?lang=bam&fresh=1" }), rSse);
    assert.equal(rSse.statusCode, 200);
    assert.ok(rSse.headers["content-type"].includes("text/event-stream"));
    assert.ok(rSse.body.includes("event: ed6_checkpoint"));
    assert.ok(rSse.body.includes("baseline_a"));
    assert.ok(rSse.body.includes("baseline_b"));

    // Seal via /step action=seal locks future runs & resets (replay-only)
    const rSeal = makeMockRes();
    await routerHandler(
      makeReq({
        method: "POST",
        url: "/api/vol1-ed6/step",
        headers: { authorization: "Bearer admin-tok-ed6" },
        body: { action: "seal" },
      }),
      rSeal
    );
    assert.equal(rSeal.statusCode, 200);
    assert.equal(JSON.parse(rSeal.body).sealed, true);

    const rBlocked = makeMockRes();
    await routerHandler(
      makeReq({
        method: "POST",
        url: "/api/vol1-ed6/step",
        headers: { authorization: "Bearer admin-tok-ed6" },
        body: { lang: "bam", reset: true },
      }),
      rBlocked
    );
    assert.equal(rBlocked.statusCode, 409);
    assert.equal(JSON.parse(rBlocked.body).sealed, true);
  } finally {
    globalThis.fetch = origFetch;
    for (const [k, v] of Object.entries(origEnv)) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  }
});
