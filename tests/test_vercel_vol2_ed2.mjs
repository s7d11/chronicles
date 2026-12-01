import test from "node:test";
import assert from "node:assert/strict";

import { HF_REPOS } from "../deploy/vercel/lib/chronicle.js";
import {
  EPISODES_10,
  IMPACT_DIMENSIONS,
  VILLAGE10_CAST,
  VILLAGE_ZONES,
  advanceVol2Ed2Episode,
  assertNoVertexGemini,
  callAdaption,
  callNvidia,
  callOpenRouterFree,
  createInitialVillageState,
  loadVol2Ed2State,
  synthesizeComprehensiveReport,
} from "../deploy/vercel/lib/vol2_ed2_engine.js";
import routerHandler from "../deploy/vercel/api/router.js";
import refreshHandler from "../deploy/vercel/api/vol2-refresh.js";

function makeMockRes() {
  const res = {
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
  return res;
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

test("HF_REPOS includes vol2Ed2 and cast/hubs/episodes invariants hold", () => {
  assert.equal(HF_REPOS.vol2Ed2, "s7d11/chronicles-vol2-ed2");
  assert.equal(VILLAGE10_CAST.length, 10);
  assert.equal(Object.keys(VILLAGE_ZONES).length, 7);
  assert.equal(EPISODES_10.length, 10);
  assert.equal(IMPACT_DIMENSIONS.length, 5);

  const ids = new Set(VILLAGE10_CAST.map((a) => a.id));
  assert.equal(ids.size, 10);
  for (const agent of VILLAGE10_CAST) {
    assert.ok(VILLAGE_ZONES[agent.home_hub], `Invalid home_hub ${agent.home_hub}`);
    assert.equal(assertNoVertexGemini(agent.provider, agent.model_id), true);
  }
});

test("assertNoVertexGemini blocks Vertex/Gemini/openrouter-free but allows Gemma 4 open weights", () => {
  assert.throws(() => assertNoVertexGemini("vertex", "gemma-4-31b-it"), /Vertex/i);
  assert.throws(() => assertNoVertexGemini("nvidia", "google/gemini-2.5-pro"), /Gemini/i);
  assert.throws(() => assertNoVertexGemini("openrouter_free", "google/gemini-2.0-flash:free"), /Gemini/i);
  assert.throws(() => assertNoVertexGemini("openrouter_free", "openrouter/free"), /auto-router/i);
  assert.throws(() => assertNoVertexGemini("openrouter_free", "baidu/ernie-5.5-flash-preview"), /:free/i);

  assert.equal(assertNoVertexGemini("adaption", "gemma-4-31b-it"), true);
  assert.equal(assertNoVertexGemini("adaption", "gemma-4-26b-a4b-it"), true);
  assert.equal(assertNoVertexGemini("openrouter_free", "google/gemma-4-26b-a4b-it:free"), true);
  assert.equal(assertNoVertexGemini("nvidia", "nvidia/nemotron-3.5-super-vl-120b-a12b"), true);
});

test("Provider callers enforce ADOPTION_KEY, NVIDIA_KEY, and OpenRouter response data.model guard", async () => {
  const origFetch = globalThis.fetch;
  const origEnv = {
    NVIDIA_KEY: process.env.NVIDIA_KEY,
    ADOPTION_KEY: process.env.ADOPTION_KEY,
    OPENROUTER: process.env.OPENROUTER,
  };

  try {
    process.env.NVIDIA_KEY = "nv-test-key";
    process.env.ADOPTION_KEY = "ad-test-key";
    process.env.OPENROUTER = "or-test-key";

    const calls = [];
    let orRouteMode = "gemini";
    globalThis.fetch = async (url, init = {}) => {
      calls.push({ url: String(url), headers: init.headers || {}, body: JSON.parse(init.body || "{}") });
      if (String(url).includes("openrouter.ai")) {
        return new Response(
          JSON.stringify({
            model: orRouteMode === "gemini" ? "google/gemini-2.5-flash" : "baidu/ernie-5.5-flash-preview",
            choices: [{ message: { content: "Routed OpenRouter response." } }],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          model: JSON.parse(init.body).model,
          choices: [{ message: { content: "Grounded Mali social impact response." } }],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    };

    const nv = await callNvidia("sys", "user", "mistralai/mistral-large-4-1t-a52b");
    assert.equal(nv.provider, "nvidia");
    assert.equal(nv.text, "Grounded Mali social impact response.");

    const ad = await callAdaption("sys", "user", "gemma-4-31b-it");
    assert.equal(ad.provider, "adaption");
    assert.equal(ad.model_id, "gemma-4-31b-it");
    assert.ok(calls.some((c) => c.url.includes("adaptionlabs.ai") && c.headers.Authorization === "Bearer ad-test-key"));

    await assert.rejects(
      () => callOpenRouterFree("sys", "user", "baidu/ernie-5.5-flash-preview:free"),
      /Gemini/i
    );

    orRouteMode = "ok";
    const orOk = await callOpenRouterFree("sys", "user", "baidu/ernie-5.5-flash-preview:free");
    assert.equal(orOk.provider, "openrouter_free");
    assert.equal(orOk.model_id, "baidu/ernie-5.5-flash-preview");
  } finally {
    globalThis.fetch = origFetch;
    for (const [k, v] of Object.entries(origEnv)) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  }
});

test("10-episode progression builds state, exchanges, impact scores, and comprehensive report", async () => {
  const origFetch = globalThis.fetch;
  const origEnv = {
    HF_KEY: process.env.HF_KEY,
    NVIDIA_KEY: process.env.NVIDIA_KEY,
    ADOPTION_KEY: process.env.ADOPTION_KEY,
    OPENROUTER: process.env.OPENROUTER,
  };

  const hfStore = new Map();
  try {
    process.env.HF_KEY = "hf-test-token";
    process.env.NVIDIA_KEY = "nv-test-key";
    process.env.ADOPTION_KEY = "ad-test-key";
    process.env.OPENROUTER = "or-test-key";

    globalThis.fetch = async (url, init = {}) => {
      const sUrl = String(url);
      if (sUrl.includes(`/datasets/${HF_REPOS.vol2Ed2}/resolve/main/`)) {
        const filePath = sUrl.split("/resolve/main/")[1];
        if (!hfStore.has(filePath)) {
          return new Response("Not Found", { status: 404 });
        }
        return new Response(hfStore.get(filePath), { status: 200 });
      }
      if (sUrl.includes(`/api/datasets/${HF_REPOS.vol2Ed2}/commit/main`)) {
        const files = parseNdjsonCommit(init.body);
        for (const [k, v] of Object.entries(files)) {
          hfStore.set(k, v);
        }
        return new Response(JSON.stringify({ commitUrl: "https://huggingface.co/commit/mock" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      // Provider LLM mock (intentionally simulate OpenRouter failure to test deterministic fallback alongside live calls)
      if (sUrl.includes("openrouter.ai")) {
        return new Response("rate limited", { status: 429 });
      }
      const reqBody = JSON.parse(init.body || "{}");
      return new Response(
        JSON.stringify({
          model: reqBody.model,
          choices: [
            {
              message: {
                content: `Deliberation from ${reqBody.model} prioritizing MALI13 equity and offline resilience.`,
              },
            },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    };

    const initial = await loadVol2Ed2State({ bypassCache: true });
    assert.equal(initial.episode, 0);
    assert.equal(initial.agents.length, 10);

    let lastResult = null;
    for (let ep = 1; ep <= 10; ep++) {
      lastResult = await advanceVol2Ed2Episode({
        episodeNum: ep,
        resetRun: ep === 1,
        persistHf: true,
        minCooldownSec: 0,
      });
      assert.equal(lastResult.ok, true);
      assert.equal(lastResult.episode, ep);
      assert.equal(lastResult.turns_added.length, 3);
    }

    assert.equal(lastResult.completed, true);
    assert.ok(hfStore.has("village_state.json"));
    assert.ok(hfStore.has("exchanges.jsonl"));
    assert.ok(hfStore.has("comprehensive_report.json"));

    const savedState = JSON.parse(hfStore.get("village_state.json"));
    assert.equal(savedState.episode, 10);
    assert.equal(savedState.completed, true);
    assert.equal(savedState.episode_summaries.length, 10);
    assert.ok(savedState.exchange_edges.length >= 24);
    for (const dim of IMPACT_DIMENSIONS) {
      assert.ok(savedState.impact_scores[dim.id] > dim.baseline, `${dim.id} should advance`);
    }

    const savedReport = JSON.parse(hfStore.get("comprehensive_report.json"));
    assert.equal(savedReport.episodes_completed, 10);
    assert.equal(savedReport.provider_audit.vertex_allowed, false);
    assert.equal(savedReport.provider_audit.gemini_allowed, false);
    assert.equal(savedReport.provider_audit.gemma_open_weights_allowed, true);
    assert.ok(savedReport.markdown.includes("Comprehensive Post-Run Report"));
    assert.equal(savedReport.total_exchanges, 30);

    const exchangesLines = hfStore
      .get("exchanges.jsonl")
      .trim()
      .split("\n")
      .map((l) => JSON.parse(l));
    assert.equal(exchangesLines.length, 30);
  } finally {
    globalThis.fetch = origFetch;
    for (const [k, v] of Object.entries(origEnv)) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  }
});

test("Router endpoints and vol2-refresh cron handle vol2-ed2 state, SSE, tick cooldown, auth step, and dual cron", async () => {
  const origFetch = globalThis.fetch;
  const origEnv = {
    HF_KEY: process.env.HF_KEY,
    SWARM_ADMIN_TOKEN: process.env.SWARM_ADMIN_TOKEN,
  };

  const seedState = createInitialVillageState();
  seedState.episode = 1;
  seedState.status = "running";
  seedState.updated_at = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const seedTurn = {
    turn_id: "ep01-t01",
    episode: 1,
    turn_in_episode: 1,
    stage: "peer",
    timestamp: seedState.updated_at,
    agent_id: "v2-linguist-access",
    agent_name: "Oumar",
    role: "MALI13 Linguist & Accessibility Advocate",
    provider: "adaption",
    model_id: "gemma-4-31b-it",
    live_model: false,
    hub_id: "bamako_palaver",
    target_agent_id: "v0-coordinator",
    stance: "PROPOSE",
    message: "Seeded exchange turn",
    impact_deltas: { linguistic_equity: 6 },
  };
  seedState.recent_exchanges = [seedTurn];

  const hfStore = new Map([
    ["village_state.json", JSON.stringify(seedState)],
    ["exchanges.jsonl", JSON.stringify(seedTurn) + "\n"],
    ["comprehensive_report.json", JSON.stringify(synthesizeComprehensiveReport(seedState, { preview: true }))],
  ]);

  try {
    process.env.HF_KEY = "hf-test-token";
    process.env.SWARM_ADMIN_TOKEN = "secret-admin-tok";

    globalThis.fetch = async (url, init = {}) => {
      const sUrl = String(url);
      if (sUrl.includes(`/datasets/${HF_REPOS.vol2Ed2}/resolve/main/`)) {
        const filePath = sUrl.split("/resolve/main/")[1];
        if (!hfStore.has(filePath)) return new Response("Not Found", { status: 404 });
        return new Response(hfStore.get(filePath), { status: 200 });
      }
      if (sUrl.includes(`/api/datasets/${HF_REPOS.vol2Ed2}/commit/main`)) {
        const files = parseNdjsonCommit(init.body);
        for (const [k, v] of Object.entries(files)) hfStore.set(k, v);
        return new Response(JSON.stringify({ commitUrl: "https://huggingface.co/commit/mock" }), { status: 200 });
      }
      // Simulate Vol. II Ed. 1 HF files failing during dual-cron to prove Promise.allSettled isolation
      if (sUrl.includes(HF_REPOS.vol2)) {
        return new Response("Simulated Ed1 outage", { status: 503 });
      }
      return new Response("Not Found", { status: 404 });
    };

    // GET /api/vol2-ed2/state
    const rState = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol2-ed2/state?fresh=1" }), rState);
    assert.equal(rState.statusCode, 200);
    assert.equal(JSON.parse(rState.body).edition_id, "vol-02-no-02");

    // GET /api/vol2-ed2/exchanges
    const rEx = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol2-ed2/exchanges?fresh=1" }), rEx);
    assert.equal(rEx.statusCode, 200);
    assert.equal(JSON.parse(rEx.body).total_turns, 1);

    // GET /api/vol2-ed2/report
    const rRep = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol2-ed2/report?fresh=1" }), rRep);
    assert.equal(rRep.statusCode, 200);
    assert.equal(JSON.parse(rRep.body).ready, false);

    // GET /api/vol2-ed2/stream (SSE)
    const rSse = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol2-ed2/stream?fresh=1" }), rSse);
    assert.equal(rSse.statusCode, 200);
    assert.ok(rSse.headers["content-type"].includes("text/event-stream"));
    assert.ok(rSse.body.includes("event: episode_checkpoint"));

    // GET /api/vol2-ed2/tick -> 405
    const rTickGet = makeMockRes();
    await routerHandler(makeReq({ method: "GET", url: "/api/vol2-ed2/tick" }), rTickGet);
    assert.equal(rTickGet.statusCode, 405);

    // POST /api/vol2-ed2/tick -> cooldown active because seedState.updated_at is "now"
    const rTick = makeMockRes();
    await routerHandler(makeReq({ method: "POST", url: "/api/vol2-ed2/tick", body: {} }), rTick);
    assert.equal(rTick.statusCode, 200);
    assert.equal(JSON.parse(rTick.body).cooldown, true);

    // POST /api/vol2-ed2/step without auth -> 401
    const rStepNoAuth = makeMockRes();
    await routerHandler(makeReq({ method: "POST", url: "/api/vol2-ed2/step", body: {} }), rStepNoAuth);
    assert.equal(rStepNoAuth.statusCode, 401);

    // POST /api/vol2-ed2/step with Bearer auth -> advances to Episode 2
    const rStep = makeMockRes();
    await routerHandler(
      makeReq({
        method: "POST",
        url: "/api/vol2-ed2/step",
        headers: { authorization: "Bearer secret-admin-tok" },
        body: { episode: 2 },
      }),
      rStep
    );
    assert.equal(rStep.statusCode, 200);
    const stepJson = JSON.parse(rStep.body);
    assert.equal(stepJson.ok, true);
    assert.equal(stepJson.episode, 2);

    // Cron /api/vol2-refresh advances Ed2 even if Ed1 rejects via Promise.allSettled
    const rCron = makeMockRes();
    await refreshHandler(
      makeReq({
        method: "GET",
        url: "/api/vol2-refresh",
        headers: { authorization: "Bearer secret-admin-tok" },
      }),
      rCron
    );
    assert.equal(rCron.statusCode, 200);
    const cronJson = JSON.parse(rCron.body);
    assert.equal(cronJson.ok, true);
    assert.equal(cronJson.cron, true);
    assert.equal(cronJson.vol2_ed1.ok, false);
    assert.equal(cronJson.vol2_ed2.ok, true);
    assert.equal(cronJson.vol2_ed2.episode, 3);
  } finally {
    globalThis.fetch = origFetch;
    for (const [k, v] of Object.entries(origEnv)) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  }
});
