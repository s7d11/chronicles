import {
  DATASET_14,
  HF_REPOS,
  MULTI13,
  checkBearerAuth,
  fetchFirestoreDoc,
  fetchHfJson,
  fetchHfJsonl,
  readJsonBody,
  sendJson,
  sendSseEvents,
  setCorsHeaders,
} from "../lib/chronicle.js";
import { advanceVol2ExchangeStep, loadVol2State } from "../lib/vol2_engine.js";
import {
  advanceVol2Ed2Episode,
  loadVol2Ed2Exchanges,
  loadVol2Ed2State,
  synthesizeComprehensiveReport,
} from "../lib/vol2_ed2_engine.js";
import {
  ED6_LANGS,
  advanceVol1Ed6Batch,
  advanceVol1Ed6Step,
  assertSupportedEd6Lang,
  launchEd6Run,
  loadEd6Events,
  loadEd6LangState,
  loadEd6State,
  prepareEd6Reset,
  sealEd6Experiment,
} from "../lib/ed6_engine.js";

function cleanPath(req) {
  const url = new URL(req.url, "https://vercel.local");
  const rawRoute = url.searchParams.get("__route");
  if (rawRoute) return "/" + rawRoute.replace(/^\/+/, "");
  return url.pathname;
}

function getQuery(req) {
  return new URL(req.url, "https://vercel.local").searchParams;
}

export default async function handler(req, res) {
  if (req.method === "OPTIONS") {
    setCorsHeaders(res);
    res.status(204).end();
    return;
  }

  const pathname = cleanPath(req);
  const qs = getQuery(req);
  const bypassCache = qs.get("fresh") === "1";

  try {
    // 0. Service index / health
    if (pathname === "/" || pathname === "/api" || pathname === "/api/index") {
      return sendJson(res, {
        service: "chronicles-vercel-api",
        status: "ok",
        primary_backend: "vercel-serverless",
        datasets: HF_REPOS,
        routes: [
          "/api/health",
          "/api/runs",
          "/api/edition2.json",
          "/api/stream?lang=bam",
          "/api/ed3/health",
          "/api/ed3/runs",
          "/api/ed3/edition3.json",
          "/api/ed3/stream?lang=bam",
          "/api/ed4/status",
          "/api/ed4/state?lang=bam",
          "/api/ed4/edition4.json",
          "/api/ed4/stream?lang=bam",
          "/api/vol2/meta",
          "/api/vol2/exchanges",
          "/api/vol2/bundle",
          "/api/vol2/tick",
          "/api/vol2/step",
          "/api/vol2-ed2/state",
          "/api/vol2-ed2/exchanges",
          "/api/vol2-ed2/report",
          "/api/vol2-ed2/stream",
          "/api/vol2-ed2/tick",
          "/api/vol2-ed2/step",
          "/api/vol1-ed6/state",
          "/api/vol1-ed6/lang?lang=bam",
          "/api/vol1-ed6/stream?lang=bam",
          "/api/vol1-ed6/tick",
          "/api/vol1-ed6/step",
        ],
      });
    }

    // =========================================================================
    // Edition No. 2 Routes
    // =========================================================================
    if (pathname === "/api/health") {
      return sendJson(res, {
        status: "ok",
        backend: "vercel",
        running: false,
        active_lang: null,
        completed_langs: MULTI13,
        pending_langs: [],
        total_langs: MULTI13.length,
        state_repo: HF_REPOS.ed2,
      });
    }

    if (pathname === "/api/runs" || pathname === "/api/latest") {
      const runs = MULTI13.map((lang) => ({
        lang,
        events: 140,
        mtime: 0,
        done: true,
        active: false,
      }));
      if (pathname === "/api/latest") {
        return sendJson(res, { lang: MULTI13[0], runs });
      }
      return sendJson(res, { runs });
    }

    if (pathname === "/api/edition2.json") {
      const data = await fetchHfJson(HF_REPOS.ed2, "site_data/edition2.json", { bypassCache });
      return sendJson(res, data);
    }

    if (pathname === "/api/edition2_events.json") {
      const data = await fetchHfJson(HF_REPOS.ed2, "site_data/edition2_events.json", { bypassCache });
      return sendJson(res, data);
    }

    if (pathname === "/api/stream") {
      const lang = (qs.get("lang") || MULTI13[0]).trim().toLowerCase();
      if (!MULTI13.includes(lang)) {
        return sendJson(res, { error: `Unknown language '${lang}'` }, 404);
      }
      let events = [];
      try {
        events = await fetchHfJsonl(HF_REPOS.ed2, `live/${lang}.jsonl`, { bypassCache });
      } catch (_) {
        const allEv = await fetchHfJson(HF_REPOS.ed2, "site_data/edition2_events.json", { bypassCache });
        events = allEv?.events_by_lang?.[lang] || [];
      }
      return sendSseEvents(res, events, { doneEvent: "done" });
    }

    if (pathname === "/api/admin/trigger" || pathname === "/api/admin/stop") {
      const auth = checkBearerAuth(req);
      if (!auth.ok) return sendJson(res, { error: auth.error }, auth.status);
      return sendJson(res, {
        ok: true,
        backend: "vercel",
        note: "Edition 2 completed all 13 MULTI13 languages and is archived on Hugging Face.",
        state_repo: `https://huggingface.co/datasets/${HF_REPOS.ed2}`,
      });
    }

    // =========================================================================
    // Edition No. 3 Routes
    // =========================================================================
    if (pathname === "/api/ed3/health") {
      return sendJson(res, {
        status: "ok",
        backend: "vercel",
        edition: 3,
        running: false,
        active_lang: null,
        completed_langs: DATASET_14,
        pending_langs: [],
        total_langs: DATASET_14.length,
        state_repo: HF_REPOS.ed3,
      });
    }

    if (pathname === "/api/ed3/runs") {
      const runs = DATASET_14.map((lang) => ({
        lang,
        events: 36,
        mtime: 0,
        done: true,
        active: false,
      }));
      return sendJson(res, { runs });
    }

    if (pathname === "/api/ed3/edition3.json") {
      const data = await fetchHfJson(HF_REPOS.ed3, "site_data/edition3.json", { bypassCache });
      return sendJson(res, data);
    }

    if (pathname === "/api/ed3/edition3_events.json") {
      const data = await fetchHfJson(HF_REPOS.ed3, "site_data/edition3_events.json", { bypassCache });
      return sendJson(res, data);
    }

    if (pathname === "/api/ed3/stream") {
      const lang = (qs.get("lang") || DATASET_14[0]).trim().toLowerCase();
      if (!DATASET_14.includes(lang)) {
        return sendJson(res, { error: `Unknown Edition 3 language '${lang}'` }, 404);
      }
      let events = [];
      try {
        events = await fetchHfJsonl(HF_REPOS.ed3, `live/${lang}.jsonl`, { bypassCache });
      } catch (_) {
        const allEv = await fetchHfJson(HF_REPOS.ed3, "site_data/edition3_events.json", { bypassCache });
        events = allEv?.events_by_lang?.[lang] || [];
      }
      return sendSseEvents(res, events, { doneEvent: "done" });
    }

    if (pathname === "/api/ed3/admin/trigger" || pathname === "/api/ed3/admin/stop") {
      const auth = checkBearerAuth(req);
      if (!auth.ok) return sendJson(res, { error: auth.error }, auth.status);
      return sendJson(res, {
        ok: true,
        backend: "vercel",
        note: "Edition 3 completed all 14 MULTI13 + BBO codes and is archived on Hugging Face.",
        state_repo: `https://huggingface.co/datasets/${HF_REPOS.ed3}`,
      });
    }

    // =========================================================================
    // Edition No. 4 Routes (Living Lexicon Village)
    // =========================================================================
    if (pathname === "/api/ed4/status" || pathname === "/api/ed4/health") {
      const ed4 = await fetchHfJson(HF_REPOS.ed4, "site_data/edition4.json", { bypassCache });
      return sendJson(res, {
        status: "ok",
        backend: "vercel",
        edition: 4,
        running: false,
        launch_lang: ed4.launch_lang || "bam",
        state_repo: HF_REPOS.ed4,
        languages: ed4.languages || {},
      });
    }

    if (pathname === "/api/ed4/edition4.json") {
      const ed4 = await fetchHfJson(HF_REPOS.ed4, "site_data/edition4.json", { bypassCache });
      return sendJson(res, ed4);
    }

    if (pathname === "/api/ed4/edition4_events.json") {
      const ev = await fetchHfJson(HF_REPOS.ed4, "site_data/edition4_events.json", { bypassCache });
      return sendJson(res, ev);
    }

    if (pathname === "/api/ed4/state") {
      const lang = (qs.get("lang") || "bam").trim().toLowerCase();
      if (!MULTI13.includes(lang)) {
        return sendJson(res, { error: `Unknown Edition 4 language '${lang}'` }, 404);
      }
      const fsLang = await fetchFirestoreDoc(`ed4_languages/${lang}`);
      if (fsLang) {
        return sendJson(res, {
          ...fsLang,
          active_agents: fsLang.active_agents_json ? JSON.parse(fsLang.active_agents_json) : [],
          recent_exchanges: fsLang.recent_exchanges_json ? JSON.parse(fsLang.recent_exchanges_json) : [],
          recent_decisions: fsLang.recent_decisions_json ? JSON.parse(fsLang.recent_decisions_json) : [],
        });
      }
      const ed4 = await fetchHfJson(HF_REPOS.ed4, "site_data/edition4.json", { bypassCache });
      return sendJson(res, ed4?.languages?.[lang] || ed4);
    }

    if (pathname === "/api/ed4/stream") {
      const lang = (qs.get("lang") || "bam").trim().toLowerCase();
      if (!MULTI13.includes(lang)) {
        return sendJson(res, { error: `Unknown Edition 4 language '${lang}'` }, 404);
      }
      let events = [];
      try {
        events = await fetchHfJsonl(HF_REPOS.ed4, `edition4/${lang}/events.jsonl`, { bypassCache });
      } catch (_) {
        const allEv = await fetchHfJson(HF_REPOS.ed4, "site_data/edition4_events.json", { bypassCache });
        events = allEv?.events_by_lang?.[lang] || [];
      }
      return sendSseEvents(res, events, { doneEvent: "epoch_checkpoint" });
    }

    // =========================================================================
    // Volume II Routes (Mali OSINT & Mathematical Proofs Primary Backend)
    // =========================================================================
    if (pathname === "/api/vol2/meta") {
      const s = await loadVol2State({ bypassCache });
      return sendJson(res, s.meta);
    }
    if (pathname === "/api/vol2/exchanges") {
      const s = await loadVol2State({ bypassCache });
      return sendJson(res, s.exchanges);
    }
    if (pathname === "/api/vol2/hypotheses") {
      const data = await fetchHfJson(HF_REPOS.vol2, "json/vol2_hypotheses.json", { bypassCache });
      return sendJson(res, data);
    }
    if (pathname === "/api/vol2/clusters") {
      const data = await fetchHfJson(HF_REPOS.vol2, "json/vol2_clusters.json", { bypassCache });
      return sendJson(res, data);
    }
    if (pathname === "/api/vol2/proofs") {
      const data = await fetchHfJson(HF_REPOS.vol2, "json/vol2_proofs.json", { bypassCache });
      return sendJson(res, data);
    }
    if (pathname === "/api/vol2/predictions") {
      const data = await fetchHfJson(HF_REPOS.vol2, "json/vol2_predictions.json", { bypassCache });
      return sendJson(res, data);
    }
    if (pathname === "/api/vol2/incidents") {
      const data = await fetchHfJson(HF_REPOS.vol2, "json/vol2_incidents.json", { bypassCache });
      return sendJson(res, data);
    }
    if (pathname === "/api/vol2/bundle") {
      const [s, incidents] = await Promise.all([
        loadVol2State({ bypassCache }),
        fetchHfJson(HF_REPOS.vol2, "json/vol2_incidents.json", { bypassCache }),
      ]);
      return sendJson(res, {
        backend: "vercel",
        meta: s.meta,
        exchanges: s.exchanges,
        hypotheses: s.hypotheses,
        proofs: s.proofs,
        predictions: s.predictions,
        clusters: s.clusters,
        incidents,
      });
    }
    if (pathname === "/api/vol2/tick") {
      if (req.method !== "POST" && req.method !== "GET") {
        return sendJson(res, { error: "Method not allowed" }, 405);
      }
      const body = req.method === "POST" ? await readJsonBody(req).catch(() => ({})) : {};
      const focusCercle = String(body.cercle || qs.get("cercle") || "").trim();
      const result = await advanceVol2ExchangeStep({
        focusCercle,
        persistHf: true,
        minCooldownSec: 30,
      });
      return sendJson(res, result);
    }
    if (pathname === "/api/vol2/step") {
      if (req.method !== "POST" && req.method !== "GET") {
        return sendJson(res, { error: "Method not allowed" }, 405);
      }
      const auth = checkBearerAuth(req);
      if (!auth.ok) return sendJson(res, { error: auth.error }, auth.status);
      const body = req.method === "POST" ? await readJsonBody(req).catch(() => ({})) : {};
      const focusCercle = String(body.cercle || qs.get("cercle") || "").trim();
      const result = await advanceVol2ExchangeStep({ focusCercle, persistHf: true });
      return sendJson(res, result);
    }

    // =========================================================================
    // Volume II · Edition No. 2 Routes (10-Agent Sahelian AI Social Impact)
    // =========================================================================
    if (pathname === "/api/vol2-ed2/state") {
      const state = await loadVol2Ed2State({ bypassCache });
      return sendJson(res, state);
    }

    if (pathname === "/api/vol2-ed2/exchanges") {
      const [state, turnsAll] = await Promise.all([
        loadVol2Ed2State({ bypassCache }),
        loadVol2Ed2Exchanges({ bypassCache }),
      ]);
      const epFilter = qs.get("episode");
      const turns =
        epFilter !== null && epFilter !== ""
          ? turnsAll.filter((t) => Number(t.episode) === Number(epFilter))
          : turnsAll;
      return sendJson(res, {
        episode: state.episode,
        total_episodes: state.total_episodes || 10,
        total_turns: turns.length,
        turns,
      });
    }

    if (pathname === "/api/vol2-ed2/report") {
      let report = null;
      try {
        report = await fetchHfJson(HF_REPOS.vol2Ed2, "comprehensive_report.json", { bypassCache });
      } catch (_) {}
      const state = await loadVol2Ed2State({ bypassCache });
      if (!report || typeof report !== "object") {
        report =
          state.comprehensive_report ||
          synthesizeComprehensiveReport(state, { preview: !state.completed });
      }
      return sendJson(res, {
        ready: Boolean(state.completed && !report.preview),
        ...report,
      });
    }

    if (pathname === "/api/vol2-ed2/stream") {
      const turnsAll = await loadVol2Ed2Exchanges({ bypassCache });
      const epFilter = qs.get("episode");
      const events =
        epFilter !== null && epFilter !== ""
          ? turnsAll.filter((t) => Number(t.episode) === Number(epFilter))
          : turnsAll;
      return sendSseEvents(res, events, { doneEvent: "episode_checkpoint" });
    }

    if (pathname === "/api/vol2-ed2/tick" || pathname === "/api/vol2-ed2/step") {
      if (req.method !== "POST") {
        return sendJson(res, { error: "Method not allowed; use POST" }, 405);
      }
      const isPrivilegedStep = pathname === "/api/vol2-ed2/step";
      if (isPrivilegedStep) {
        const auth = checkBearerAuth(req);
        if (!auth.ok) return sendJson(res, { error: auth.error }, auth.status);
      }
      const body = await readJsonBody(req).catch(() => ({}));
      const rawEp = body.episode ?? qs.get("episode");
      const episodeNum =
        rawEp !== undefined && rawEp !== null && rawEp !== "" ? Number(rawEp) : null;
      const resetRun = isPrivilegedStep
        ? Boolean(body.reset)
        : Boolean(body.reset) && episodeNum === 1;
      const result = await advanceVol2Ed2Episode({
        episodeNum,
        resetRun,
        persistHf: true,
        minCooldownSec: isPrivilegedStep ? 0 : 15,
      });
      return sendJson(res, result);
    }

    // =========================================================================
    // Volume I · Edition No. 6 Routes (Bible-Pairs Forward Grounding & Rules)
    // =========================================================================
    if (pathname === "/api/vol1-ed6/state") {
      const state = await loadEd6State({ bypassCache });
      return sendJson(res, state);
    }

    if (pathname === "/api/vol1-ed6/lang") {
      const rawLang = (qs.get("lang") || ED6_LANGS[0]).trim().toLowerCase();
      let langCode;
      try {
        langCode = assertSupportedEd6Lang(rawLang);
      } catch (err) {
        return sendJson(res, { error: err.message }, 404);
      }
      const langState = await loadEd6LangState(langCode, { bypassCache });
      return sendJson(res, langState);
    }

    if (pathname === "/api/vol1-ed6/stream") {
      const rawLang = (qs.get("lang") || "").trim().toLowerCase();
      let langFilter = "";
      if (rawLang) {
        try {
          langFilter = assertSupportedEd6Lang(rawLang);
        } catch (err) {
          return sendJson(res, { error: err.message }, 404);
        }
      }
      const allEvents = await loadEd6Events({ lang: langFilter, bypassCache });
      const sinceParam = qs.get("since");
      const sinceSeq = sinceParam !== null && sinceParam !== "" ? Number(sinceParam) : 0;
      const events =
        Number.isFinite(sinceSeq) && sinceSeq > 0
          ? allEvents.filter((ev) => Number(ev?.seq || 0) > sinceSeq)
          : allEvents;
      return sendSseEvents(res, events, { doneEvent: "ed6_checkpoint" });
    }

    if (pathname === "/api/vol1-ed6/tick") {
      if (req.method !== "POST") {
        return sendJson(res, { error: "Method not allowed; use POST" }, 405);
      }
      const curState = await loadEd6State({ bypassCache: true }).catch(() => null);
      return sendJson(
        res,
        {
          ok: false,
          locked: true,
          run_sealed: Boolean(curState?.run_sealed),
          run_mode: curState?.run_mode || "ready",
          error: curState?.run_sealed
            ? "Edition No. 6 run is permanently sealed (replay-only; cannot restart live again)."
            : "Public triggering is disabled; Edition No. 6 runs as one authenticated live session (observe live telemetry or replay).",
        },
        403
      );
    }

    if (pathname === "/api/vol1-ed6/step") {
      if (req.method !== "POST") {
        return sendJson(res, { error: "Method not allowed; use POST" }, 405);
      }
      const auth = checkBearerAuth(req);
      if (!auth.ok) return sendJson(res, { error: auth.error }, auth.status);

      const body = await readJsonBody(req).catch(() => ({}));
      const action = String(body.action || qs.get("action") || "").trim().toLowerCase();

      if (action === "prepare_reset") {
        const resReset = await prepareEd6Reset({ persistHf: true });
        return sendJson(res, resReset, resReset.statusCode || 200);
      }
      if (action === "launch") {
        const resLaunch = await launchEd6Run({ persistHf: true });
        return sendJson(res, resLaunch, resLaunch.statusCode || 200);
      }
      if (action === "seal") {
        const resSeal = await sealEd6Experiment({ persistHf: true });
        return sendJson(res, resSeal, 200);
      }

      const rawLang = String(body.lang || qs.get("lang") || ED6_LANGS[0]).trim().toLowerCase();
      let langCode;
      try {
        langCode = assertSupportedEd6Lang(rawLang);
      } catch (err) {
        return sendJson(res, { error: err.message }, 404);
      }
      const requestedSteps = Array.isArray(body.steps) ? body.steps : null;
      if (requestedSteps && requestedSteps.length) {
        const batchRes = await advanceVol1Ed6Batch({
          lang: langCode,
          steps: requestedSteps.map((s) => String(s).trim()),
          persistHf: true,
        });
        return sendJson(res, batchRes, batchRes.statusCode || 200);
      }

      const requestedStep = body.step || qs.get("step") || null;
      const resetFlag = Boolean(body.reset);
      const result = await advanceVol1Ed6Step({
        lang: langCode,
        step: requestedStep ? String(requestedStep).trim() : null,
        reset: resetFlag,
        persistHf: true,
        minCooldownSec: 0,
      });
      return sendJson(res, result, result.statusCode || 200);
    }

    return sendJson(res, { error: `Unknown route '${pathname}'` }, 404);
  } catch (err) {
    return sendJson(res, { error: err?.message || String(err) }, 500);
  }
}
