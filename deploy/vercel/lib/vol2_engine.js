import {
  HF_REPOS,
  commitHfFiles,
  fetchFirestoreDoc,
  fetchHfJson,
  fetchHfJsonl,
} from "./chronicle.js";

const ROLES = ["Explorer", "Theorist", "Explorer", "Arbiter"];

const AGENT_DIRECTORY = {
  Explorer: {
    agent_id: "explorer_hawkes",
    agent_name: "Hawkes-Explorer",
    nvidia_model: "qwen/qwen2.5-72b-instruct",
    or_model: "meta-llama/llama-3.3-70b-instruct:free",
  },
  Theorist: {
    agent_id: "theorist_kl_markov",
    agent_name: "Entropy-Theorist",
    nvidia_model: "deepseek-ai/deepseek-r1-distill-qwen-32b",
    or_model: "qwen/qwen-2.5-72b-instruct:free",
  },
  Arbiter: {
    agent_id: "arbiter_fdr",
    agent_name: "BH-FDR-Arbiter",
    nvidia_model: "meta/llama-3.3-70b-instruct",
    or_model: "google/gemma-3-27b-it:free",
  },
};

export async function loadVol2State({ bypassCache = false } = {}) {
  const [metaHf, exchangesHf, hypHf, proofsHf, predHf, clustersHf, fsMeta, fsEx] =
    await Promise.all([
      fetchHfJson(HF_REPOS.vol2, "json/vol2_meta.json", { bypassCache }),
      fetchHfJson(HF_REPOS.vol2, "json/vol2_exchanges.json", { bypassCache }),
      fetchHfJson(HF_REPOS.vol2, "json/vol2_hypotheses.json", { bypassCache }),
      fetchHfJson(HF_REPOS.vol2, "json/vol2_proofs.json", { bypassCache }),
      fetchHfJson(HF_REPOS.vol2, "json/vol2_predictions.json", { bypassCache }),
      fetchHfJson(HF_REPOS.vol2, "json/vol2_clusters.json", { bypassCache }),
      fetchFirestoreDoc("vol2_meta/overview"),
      fetchFirestoreDoc("vol2_exchanges/latest"),
    ]);

  const useFsMeta =
    fsMeta && String(fsMeta.updated_at || "") > String(metaHf.updated_at || "");
  const useFsEx =
    fsEx && String(fsEx.updated_at || "") > String(exchangesHf.updated_at || "");

  return {
    meta: useFsMeta ? fsMeta : metaHf,
    exchanges: useFsEx ? fsEx : exchangesHf,
    hypotheses: hypHf,
    proofs: proofsHf,
    predictions: predHf,
    clusters: clustersHf,
  };
}

async function callReasoningModel(systemPrompt, userPrompt, spec) {
  const nvidiaKey = (process.env.NVIDIA_KEY || "").trim();
  const orKey = (process.env.OPENROUTER || process.env.OPENROUTER_API_KEY || "").trim();

  if (nvidiaKey) {
    const ac = new AbortController();
    const tid = setTimeout(() => ac.abort(), 14_000);
    try {
      const r = await fetch("https://integrate.api.nvidia.com/v1/chat/completions", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${nvidiaKey}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          model: spec.nvidia_model,
          messages: [
            { role: "system", content: systemPrompt },
            { role: "user", content: userPrompt },
          ],
          temperature: 0.25,
          max_tokens: 280,
        }),
        signal: ac.signal,
      });
      if (r.ok) {
        const j = await r.json();
        const text = j?.choices?.[0]?.message?.content?.trim();
        if (text) return { text, model_id: spec.nvidia_model };
      }
    } catch (_) {
    } finally {
      clearTimeout(tid);
    }
  }

  if (orKey) {
    const ac = new AbortController();
    const tid = setTimeout(() => ac.abort(), 14_000);
    try {
      const r = await fetch("https://openrouter.ai/api/v1/chat/completions", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${orKey}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          model: spec.or_model,
          messages: [
            { role: "system", content: systemPrompt },
            { role: "user", content: userPrompt },
          ],
          temperature: 0.25,
          max_tokens: 280,
        }),
        signal: ac.signal,
      });
      if (r.ok) {
        const j = await r.json();
        const text = j?.choices?.[0]?.message?.content?.trim();
        if (text) return { text, model_id: spec.or_model };
      }
    } catch (_) {
    } finally {
      clearTimeout(tid);
    }
  }

  return null;
}

export async function advanceVol2ExchangeStep({ focusCercle = "", persistHf = true } = {}) {
  const [meta, exchangesHf, hypHf, proofs, predictions, historyRows] = await Promise.all([
    fetchHfJson(HF_REPOS.vol2, "json/vol2_meta.json", { bypassCache: true }),
    fetchHfJson(HF_REPOS.vol2, "json/vol2_exchanges.json", { bypassCache: true }),
    fetchHfJson(HF_REPOS.vol2, "json/vol2_hypotheses.json", { bypassCache: true }),
    fetchHfJson(HF_REPOS.vol2, "json/vol2_proofs.json", { bypassCache: true }),
    fetchHfJson(HF_REPOS.vol2, "json/vol2_predictions.json", { bypassCache: true }),
    fetchHfJsonl(HF_REPOS.vol2, "data/exchanges.jsonl", { bypassCache: true }),
  ]);

  const turns = historyRows.length ? historyRows : (exchangesHf.turns || []);
  const lastTurn = turns.length ? turns[turns.length - 1] : null;
  const nextTurnIndex = Number(lastTurn?.turn_index || 0) + 1;
  const roleBadge = ROLES[(nextTurnIndex - 1) % ROLES.length];
  const spec = AGENT_DIRECTORY[roleBadge];

  const sortedProofs = [...proofs].sort(
    (a, b) => (b.kl_actor_nats + b.kl_tactic_nats) - (a.kl_actor_nats + a.kl_tactic_nats)
  );
  const picked =
    (focusCercle && sortedProofs.find((p) => p.cercle_id === focusCercle)) ||
    sortedProofs[(nextTurnIndex - 1) % Math.max(1, sortedProofs.length)] ||
    proofs[0];
  const pred = predictions.find((p) => p.cercle_id === picked?.cercle_id) || predictions[0];
  const matchingHyp =
    hypHf.find((h) => h.cercle_id === picked?.cercle_id && h.origin === "agent_open") ||
    hypHf.find((h) => h.cercle_id === picked?.cercle_id) ||
    hypHf[0];

  const metricsSummary = {
    cercle_id: picked?.cercle_id || "kidal",
    cercle_name: picked?.cercle_name || "Kidal",
    events: picked?.event_count || 0,
    hawkes_alpha_beta: Number(picked?.hawkes_branching_ratio || 0).toFixed(4),
    kl_actor_nats: Number(picked?.kl_actor_nats || 0).toFixed(4),
    kl_tactic_nats: Number(picked?.kl_tactic_nats || 0).toFixed(4),
    te_inflow_bits: Number(picked?.te_inflow_bits || 0).toFixed(4),
    risk_7d_prob: pred ? Number(pred.risk_7d_prob).toFixed(3) : "0.000",
    target_hyp: matchingHyp?.hyp_id || "",
  };

  const sysPrompt =
    "You are a quantitative conflict statistician for The Sebeni Chronicle Vol. II. " +
    "Cite the exact observed numbers provided (never invent data). Keep response to 2 concise analytical sentences.";
  const userPrompt =
    `Role: ${roleBadge} (${spec.agent_name}). ` +
    `Prior turn (${lastTurn?.role_badge || "None"}): ${String(lastTurn?.message || "Initial sector check").slice(0, 220)}. ` +
    `Observed sector telemetry for ${metricsSummary.cercle_name}: ` +
    `events=${metricsSummary.events}, branching_n=${metricsSummary.hawkes_alpha_beta}, ` +
    `KL_actor=${metricsSummary.kl_actor_nats} nats, KL_tactic=${metricsSummary.kl_tactic_nats} nats, ` +
    `TE_inflow=${metricsSummary.te_inflow_bits} bits, 7d_hazard=${metricsSummary.risk_7d_prob}. ` +
    `Target hypothesis: ${metricsSummary.target_hyp}.`;

  const llm = await callReasoningModel(sysPrompt, userPrompt, spec);
  const nowIso = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const verdictAfter =
    roleBadge === "Arbiter"
      ? matchingHyp?.verdict || (Number(metricsSummary.hawkes_alpha_beta) >= 0.45 ? "PROVEN" : "SUPPORTED")
      : "";

  const newTurn = {
    turn_index: nextTurnIndex,
    timestamp: nowIso,
    agent_id: spec.agent_id,
    agent_name: spec.agent_name,
    model_id: llm ? llm.model_id : "deterministic-verifier",
    role_badge: roleBadge,
    target_hyp_id: metricsSummary.target_hyp,
    message: llm
      ? llm.text
      : `${roleBadge} audit for ${metricsSummary.cercle_name}: n=${metricsSummary.events}, Hawkes branching=${metricsSummary.hawkes_alpha_beta}, D_KL(actor)=${metricsSummary.kl_actor_nats} nats, TE_inflow=${metricsSummary.te_inflow_bits} bits, 7d hazard=${metricsSummary.risk_7d_prob}.`,
    math_refs: {
      focus: metricsSummary.cercle_id,
      kl_actor: Number(metricsSummary.kl_actor_nats),
      te_bits: Number(metricsSummary.te_inflow_bits),
      p7d: Number(metricsSummary.risk_7d_prob),
    },
    verdict_after: verdictAfter,
  };

  const nextTurns = [...turns, newTurn];
  const nextExchangesDoc = {
    exchange_id: "latest",
    sweep_id: exchangesHf.sweep_id || meta.sweep_id || "vercel-api",
    updated_at: nowIso,
    topic: exchangesHf.topic || "Mali multi-agent proof & BH-FDR adjudication",
    open_hyp_ids: exchangesHf.open_hyp_ids || [],
    turns: nextTurns.slice(-24),
  };

  const nextMeta = {
    ...meta,
    updated_at: nowIso,
    agent_exchanges: nextTurns.slice(-24),
  };

  let hfCommit = null;
  if (persistHf) {
    const jsonlBody = nextTurns.map((t) => JSON.stringify(t)).join("\n") + "\n";
    hfCommit = await commitHfFiles(
      HF_REPOS.vol2,
      `Vercel API Vol II exchange turn #${nextTurnIndex} (${roleBadge} -> ${metricsSummary.cercle_id})`,
      {
        "json/vol2_meta.json": JSON.stringify(nextMeta, null, 2) + "\n",
        "json/vol2_exchanges.json": JSON.stringify(nextExchangesDoc, null, 2) + "\n",
        "data/exchanges.jsonl": jsonlBody,
      }
    );
  }

  return {
    ok: true,
    backend: "vercel",
    turn: newTurn,
    total_turns: nextTurns.length,
    hf_commit: hfCommit ? hfCommit.commitUrl || true : false,
  };
}
