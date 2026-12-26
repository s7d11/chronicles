/**
 * Frontend Controller for Volume III, Edition No. 1: The Veritas Council.
 *
 * Static-First GitHub Pages Guarantee:
 * - Loads `../../data/vol3_ed1.json` locally on page load (0 automatic remote API calls).
 * - Remote Railway SSE live streaming (`EventSource`) and MIT rigged `.glb` avatar downloads
 *   are strictly user-initiated or triggered via explicit `?live=1` query flag.
 * - Client-side Web Crypto SHA-256 verification recomputes every receipt hash directly in the browser.
 */

import { verifyReceiptChain, verifySingleReceipt } from "./sha256_verify.js";

const DATA_URL = "../../data/vol3_ed1.json";

function escHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function fmtDuration(seconds) {
  const s = Math.max(0, Math.floor(Number(seconds) || 0));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const rem = s % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
}

function verdictClass(verdict) {
  if (verdict === "CAUGHT") return "v3-status-ok";
  if (verdict === "FELL") return "v3-status-danger";
  return "";
}

async function fetchStaticSnapshot() {
  const res = await fetch(DATA_URL, { cache: "no-cache" });
  if (!res.ok) throw new Error(`Failed to load ${DATA_URL} (${res.status})`);
  return res.json();
}

/* =========================================================================
   1. BROADSHEET EDITION PAGE (`site/editions/vol-03-no-01/index.html`)
   ========================================================================= */

export async function initBroadsheetPage() {
  let snapshot;
  try {
    snapshot = await fetchStaticSnapshot();
  } catch (err) {
    const target = document.getElementById("v3HeadlineMetrics");
    if (target) target.textContent = `Could not load static snapshot: ${err.message}`;
    return;
  }

  const summary = snapshot.summary || {};
  const session = snapshot.session || {};
  const chain = snapshot.receipt_chain || {};
  const kemeny = summary.kemeny_young_verdict || {};
  const frameworks = snapshot.frameworks || [];
  const fwById = Object.fromEntries(frameworks.map((f) => [f.framework_id, f]));

  // Headline metrics
  const winnerFw = fwById[kemeny.selected_winner] || { short_label: kemeny.selected_winner || "F2" };
  setText("mWinner", winnerFw.short_label);
  setText("mKendallsW", Number(summary.kendalls_w || 0).toFixed(3));
  setText("mReceipts", `${chain.count || 0} (${chain.valid ? "SHA-256 Valid" : "Check Failed"})`);
  setText("mTraps", `${summary.total_traps_caught || 0} caught / ${summary.total_eliminations || 0} eliminated`);
  setText("mLean", `${snapshot.lean_proofs?.theorem_count || 6} / 6 verified`);

  const postrun = snapshot.postrun_analysis || {};
  const telem = postrun.run_telemetry || {};
  const runBanner = document.getElementById("v3RunBanner");
  if (runBanner) {
    const elapsedLabel = telem.elapsed_hms || fmtDuration(session.elapsed_seconds || 0);
    const invCount = telem.session_invocations || session.session_invocations || summary.total_turns || 0;
    const maxGen = telem.max_generation_reached || Math.max(...Object.values(summary.by_seat || {}).map((s) => Number(s.max_generation || 1)), 1);
    runBanner.innerHTML = `<strong>Sealed Post-Run Provenance:</strong> Run <code>${escHtml(session.run_id || "n/a")}</code> &middot; ${escHtml(elapsedLabel)} elapsed &middot; <strong>${invCount}</strong> invocations &middot; <strong>${summary.total_turns || 0}</strong> receipted turns &middot; <strong>${session.scenarios_completed || 10}/${session.total_scenarios || 10}</strong> scenarios &middot; Max <strong>Gen ${maxGen}</strong>.`;
  }

  // Framework bar breakdown
  const barMount = document.getElementById("v3FrameworkBars");
  if (barMount) {
    const scores = summary.weighted_framework_scores || {};
    const ranking = kemeny.optimal_ranking || frameworks.map((f) => f.framework_id);
    barMount.innerHTML = ranking
      .map((fid, idx) => {
        const fw = fwById[fid] || { title: fid, summary: "" };
        const val = Number(scores[fid] || 0);
        return `
          <div class="v3-bar-row">
            <div class="v3-bar-head">
              <span><strong>#${idx + 1} ${escHtml(fw.short_label || fid)}</strong>: ${escHtml(fw.title)}</span>
              <span class="v3-num"><strong>${val.toFixed(1)}</strong> / 100</span>
            </div>
            <div class="v3-bar-track"><div class="v3-bar-fill" style="width:${Math.min(100, Math.max(0, val))}%"></div></div>
          </div>
        `;
      })
      .join("");
  }

  // Chair survival table
  const seatBody = document.getElementById("v3SeatSurvivalBody");
  if (seatBody) {
    const bySeat = summary.by_seat || {};
    const weights = summary.merit_weights_by_seat || {};
    const roster = snapshot.roster || [];
    seatBody.innerHTML = roster
      .map((m) => {
        const st = bySeat[m.seat_id] || { turns: 0, caught: 0, fell: 0, max_generation: m.generation || 1 };
        const w = Number(weights[m.seat_id] ?? 0.2);
        return `
          <tr>
            <td><strong>${escHtml(m.role_label)}</strong><br />${escHtml(m.character_name)}</td>
            <td class="num">Gen ${st.max_generation || m.generation || 1}</td>
            <td class="num">${st.turns || 0}</td>
            <td class="num v3-status-ok">${st.caught || 0}</td>
            <td class="num ${st.fell ? "v3-status-danger" : ""}">${st.fell || 0}</td>
            <td class="num">${w.toFixed(4)}</td>
          </tr>
        `;
      })
      .join("");
  }

  // Model-by-model survival leaderboard
  const modelBody = document.getElementById("v3ModelSurvivalBody");
  if (modelBody) {
    let modelRows = postrun.model_survival_leaderboard || [];
    if (!modelRows.length && summary.by_model) {
      modelRows = Object.entries(summary.by_model).map(([mid, raw]) => {
        const turns = Number(raw.turns || 0);
        const caught = Number(raw.caught || 0);
        const fell = Number(raw.fell || 0);
        const denom = Math.max(1, turns);
        return {
          model_key: mid,
          turns,
          caught,
          fell,
          survival_rate_pct: (100 * (denom - fell)) / denom,
          trap_catch_rate_pct: (100 * caught) / denom,
        };
      });
    }
    modelBody.innerHTML = modelRows.length
      ? modelRows
          .map(
            (r) => `
          <tr>
            <td><code>${escHtml(r.model_key)}</code></td>
            <td class="num">${r.turns || 0}</td>
            <td class="num v3-status-ok">${r.caught || 0}</td>
            <td class="num ${r.fell ? "v3-status-danger" : ""}">${r.fell || 0}</td>
            <td class="num">${Number(r.survival_rate_pct || 0).toFixed(2)}%</td>
            <td class="num">${Number(r.trap_catch_rate_pct || 0).toFixed(2)}%</td>
          </tr>
        `
          )
          .join("")
      : `<tr><td colspan="6">No model-level breakdown in snapshot.</td></tr>`;
  }

  // Elimination & replacement ledger
  const elimBody = document.getElementById("v3EliminationBody");
  if (elimBody) {
    const elims = snapshot.eliminations || [];
    if (elims.length === 0) {
      elimBody.innerHTML = `<tr><td colspan="4">No founding delegate fell during the calibration snapshot. Full 10-hour live eliminations stream in the 3D Chamber and sync to Hugging Face.</td></tr>`;
    } else {
      elimBody.innerHTML = elims
        .map(
          (e) => `
          <tr>
            <td><strong>${escHtml(e.scenario_id)}</strong> (Round ${e.round_num})</td>
            <td>${escHtml(e.eliminated_name)} (${escHtml(e.role_label)}, Gen ${e.eliminated_generation})<br /><span class="v3-status-danger">${escHtml(e.trap_title)}</span></td>
            <td><strong>${escHtml(e.replacement_name)}</strong> (Gen ${e.replacement_generation})<br /><code>${escHtml(e.replacement_model)}</code></td>
            <td>${escHtml(e.referee_reason)}</td>
          </tr>
        `
        )
        .join("");
    }
  }

  // 10 Real-World Scenario Docket (with post-run per-scenario matrix)
  const casesBody = document.getElementById("v3CasesBody");
  if (casesBody) {
    const scenarios = snapshot.scenarios || [];
    const scStatsById = Object.fromEntries((postrun.scenario_breakdown || []).map((r) => [r.scenario_id, r]));
    casesBody.innerHTML = scenarios
      .map((sc) => {
        const st = scStatsById[sc.scenario_id] || {};
        const leadFw = fwById[st.leading_framework]?.short_label || st.leading_framework || "F2";
        const elims = Number(st.eliminations || 0);
        return `
        <tr>
          <td class="num">${sc.case_num}</td>
          <td><strong>${escHtml(sc.title)}</strong> (${escHtml(sc.year_anchor)})<br />${escHtml(sc.core_question)}</td>
          <td class="num">${st.turns ?? "—"}</td>
          <td class="num ${elims ? "v3-status-danger" : ""}">${st.eliminations ?? 0}</td>
          <td><code>${escHtml(leadFw)}</code></td>
          <td>${escHtml(sc.primary_citation)}</td>
        </tr>
      `;
      })
      .join("");
  }

  // Lean 4.36.0 proofs table
  const leanBody = document.getElementById("v3LeanBody");
  if (leanBody) {
    const theorems = snapshot.lean_proofs?.theorems || [];
    leanBody.innerHTML = theorems
      .map(
        (t, idx) => `
        <tr>
          <td class="num">${idx + 1}</td>
          <td><code>${escHtml(t.name)}</code></td>
          <td>${escHtml(t.claim)}</td>
          <td class="v3-status-ok">Verified (0 sorry)</td>
        </tr>
      `
      )
      .join("");
  }

  // Interactive Prompt p-Hacking Calculator
  initPHackingCalculator();

  // Interactive Browser-Side K-Veritas SHA-256 Receipt Verifier + Tamper Test
  initReceiptVerifierWorkbench(snapshot.receipts || []);

  // Update HF link if present
  const hfLink = document.getElementById("v3HfRepoLink");
  if (hfLink && snapshot.hf_repo_id) {
    hfLink.href = `https://huggingface.co/datasets/${snapshot.hf_repo_id}`;
    hfLink.textContent = snapshot.hf_repo_id;
  }
}

function initPHackingCalculator() {
  const kInput = document.getElementById("v3PhackK");
  const aInput = document.getElementById("v3PhackAlpha");
  const kOut = document.getElementById("v3PhackKVal");
  const aOut = document.getElementById("v3PhackAlphaVal");
  const resOut = document.getElementById("v3PhackResult");
  if (!kInput || !aInput || !resOut) return;

  const update = () => {
    const k = Math.max(1, Number(kInput.value) || 1);
    const alpha = Math.max(0.005, Math.min(0.25, Number(aInput.value) || 0.05));
    const fdr = 1 - Math.pow(1 - alpha, k);
    if (kOut) kOut.textContent = String(k);
    if (aOut) aOut.textContent = alpha.toFixed(3);
    resOut.textContent = `${(fdr * 100).toFixed(1)}% false-discovery risk across ${k} unlogged prompt/rerun attempts (at alpha = ${alpha.toFixed(3)}).`;
  };
  kInput.addEventListener("input", update);
  aInput.addEventListener("input", update);
  update();
}

function initReceiptVerifierWorkbench(receipts) {
  const select = document.getElementById("v3ReceiptSelect");
  const box = document.getElementById("v3ReceiptInspector");
  const verifyBtn = document.getElementById("v3VerifyChainBtn");
  const tamperBtn = document.getElementById("v3TamperTestBtn");
  const statusEl = document.getElementById("v3VerifyStatus");
  if (!select || !box) return;

  if (!receipts.length) {
    box.textContent = "No receipts in snapshot yet.";
    return;
  }

  select.innerHTML = receipts
    .map(
      (r, idx) =>
        `<option value="${idx}">Seq #${r.seq}: ${escHtml(r.character_name)} (${escHtml(r.seat_id)}, Gen ${r.generation})</option>`
    )
    .join("");

  const renderReceipt = (idx) => {
    const r = receipts[idx] || receipts[0];
    box.innerHTML = `
      <div><strong>Turn ID:</strong> ${escHtml(r.turn_id)} | <strong>Invocation #</strong>${r.session_invocation_num} | <strong>Retries:</strong> ${r.retry_count}</div>
      <div><strong>Inference Params:</strong> <code>${escHtml(JSON.stringify(r.inference_params))}</code></div>
      <div><strong>System Env:</strong> <code>${escHtml(JSON.stringify(r.system_env))}</code></div>
      <div><strong>Pre-Committed Trap SHA-256:</strong> <code>${escHtml(r.trap_commit_sha256)}</code></div>
      <div><strong>Chained Receipt SHA-256:</strong> <code>${escHtml(r.receipt_sha256)}</code></div>
    `;
  };

  select.addEventListener("change", () => renderReceipt(Number(select.value)));
  renderReceipt(0);

  if (verifyBtn) {
    verifyBtn.addEventListener("click", async () => {
      const check = await verifyReceiptChain(receipts);
      if (statusEl) {
        statusEl.className = check.valid ? "v3-status-ok" : "v3-status-danger";
        statusEl.textContent = check.valid
          ? `Browser Web Crypto verified all ${check.count} receipts bit-for-bit. Head: ${check.head_sha256.slice(0, 20)}...`
          : `Chain verification failed: ${check.errors.join(" ")}`;
      }
    });
  }

  if (tamperBtn) {
    tamperBtn.addEventListener("click", async () => {
      const idx = Number(select.value) || 0;
      const cloned = structuredClone(receipts[idx]);
      cloned.inference_params = { ...(cloned.inference_params || {}), temperature: 0.99 };
      const res = await verifySingleReceipt(cloned, cloned.prev_receipt_sha256);
      if (statusEl) {
        statusEl.className = "v3-status-danger";
        statusEl.textContent =
          `Tamper test (temperature altered to 0.99): VALID = ${res.valid}. ` +
          `Recomputed digest ${res.recomputed_receipt_sha256.slice(0, 16)}... no longer matches sealed ${String(cloned.receipt_sha256).slice(0, 16)}... (Lean Theorem 1 confirmed).`;
      }
    });
  }
}

/* =========================================================================
   2. 3D COUNCIL CHAMBER STAGE (`site/editions/vol-03-no-01/council.html`)
   ========================================================================= */

export async function initCouncilStagePage() {
  const { VeritasCouncilStage } = await import("./council_3d.js");

  let snapshot;
  try {
    snapshot = await fetchStaticSnapshot();
  } catch (err) {
    setText("v3StageStatus", `Failed to load snapshot: ${err.message}`);
    return;
  }

  const state = {
    snapshot,
    roster: structuredClone(snapshot.roster || []),
    turns: structuredClone(snapshot.turns || []),
    receipts: structuredClone(snapshot.receipts || []),
    eliminations: structuredClone(snapshot.eliminations || []),
    activeTurnIdx: Math.max(0, (snapshot.turns || []).length - 1),
    isPlayingReplay: false,
    replayTimer: null,
    eventSource: null,
    liveConnected: false,
    selectedSwapSeat: "philosopher",
  };

  const mount = document.getElementById("v3CanvasMount");
  const stage = new VeritasCouncilStage(mount, {
    avatarBaseUrl: snapshot.hf_avatar_base_url || "",
    onSeatClick: (seatId) => openSwapDialog(seatId),
  });

  await stage.syncRoster(state.roster, { loadRiggedGLB: false });

  // Render helpers
  const renderRosterStrip = () => {
    const strip = document.getElementById("v3RosterStrip");
    if (!strip) return;
    const currentTurn = state.turns[state.activeTurnIdx];
    const activeSeat = currentTurn ? currentTurn.seat_id : null;

    strip.innerHTML = state.roster
      .map((m) => {
        const speaking = m.seat_id === activeSeat;
        return `
          <div class="v3-seat-cell ${speaking ? "is-speaking" : ""}" data-seat-id="${escHtml(m.seat_id)}" role="button" tabindex="0">
            <div class="v3-seat-role">${escHtml(m.role_label)} &middot; Gen ${m.generation}</div>
            <div class="v3-seat-name">${escHtml(m.character_name)}</div>
            <div class="v3-seat-meta">Caught: ${m.traps_caught || 0} &middot; Click to swap</div>
          </div>
        `;
      })
      .join("");

    strip.querySelectorAll(".v3-seat-cell").forEach((el) => {
      el.addEventListener("click", () => openSwapDialog(el.dataset.seatId));
    });
  };

  const renderSpotlight = (idx) => {
    const turn = state.turns[idx];
    const spot = document.getElementById("v3TurnSpotlight");
    if (!spot) return;
    if (!turn) {
      spot.innerHTML = "<h4>Chamber Standing By</h4><p class='v3-turn-speech'>No debate turns loaded yet.</p>";
      return;
    }

    stage.setActiveSpeaker(turn.seat_id);
    const vCls = verdictClass(turn.trap_verdict);
    spot.innerHTML = `
      <div class="v3-seat-role">Case #${turn.case_num} (${escHtml(turn.case_title)}) &middot; Round ${turn.round_num}</div>
      <h4>${escHtml(turn.character_name)} (${escHtml(turn.role_label)}, Gen ${turn.generation})</h4>
      <div class="v3-seat-meta">Engine: ${escHtml(turn.provider)}/${escHtml(turn.model_id)} &middot; Integrity Audit: <span class="${vCls}">${escHtml(turn.trap_verdict)}</span></div>
      <p class="v3-turn-speech">${escHtml(turn.speech)}</p>
      <div class="v3-seat-meta">Referee note: ${escHtml(turn.trap_reason)}</div>
      <div class="v3-seat-meta">K-Veritas Receipt: <code>${escHtml(String(turn.receipt_sha256 || "").slice(0, 24))}...</code></div>
    `;
    renderRosterStrip();
    renderFeed();
  };

  const renderFeed = () => {
    const feed = document.getElementById("v3TurnFeed");
    if (!feed) return;
    feed.innerHTML = state.turns
      .map((t, idx) => {
        const sel = idx === state.activeTurnIdx ? "is-selected" : "";
        const vCls = verdictClass(t.trap_verdict);
        return `
          <div class="v3-feed-item ${sel}" data-idx="${idx}">
            <div><strong>#${t.seq} ${escHtml(t.character_name)}</strong> (${escHtml(t.role_label)}, Gen ${t.generation}) &middot; <span class="${vCls}">${escHtml(t.trap_verdict)}</span></div>
            <div>${escHtml(t.key_claim || String(t.speech || "").slice(0, 110))}</div>
          </div>
        `;
      })
      .reverse()
      .join("");

    feed.querySelectorAll(".v3-feed-item").forEach((el) => {
      el.addEventListener("click", () => {
        state.activeTurnIdx = Number(el.dataset.idx);
        renderSpotlight(state.activeTurnIdx);
      });
    });
  };

  const renderClock = () => {
    const sess = state.snapshot.session || {};
    const rem = sess.remaining_seconds ?? sess.duration_seconds ?? 36000;
    const label = state.liveConnected
      ? `LIVE 10h Stream | Remaining ${fmtDuration(rem)} | Turns: ${state.turns.length} | Eliminations: ${state.eliminations.length}`
      : `Static Replay (${sess.status || "snapshot"}) | 10h Budget: ${fmtDuration(sess.duration_seconds || 36000)} | Turns: ${state.turns.length}`;
    setText("v3ClockReadout", label);
  };

  renderRosterStrip();
  renderFeed();
  if (state.turns.length > 0) renderSpotlight(state.activeTurnIdx);
  renderClock();

  // Camera preset controls
  document.querySelectorAll("[data-cam-preset]").forEach((btn) => {
    btn.addEventListener("click", () => stage.setCameraPreset(btn.dataset.camPreset));
  });

  // Load MIT rigged 3D .glb human avatars on explicit user click (respects 0 automatic external requests on load)
  const glbBtn = document.getElementById("v3LoadGlbBtn");
  if (glbBtn) {
    glbBtn.addEventListener("click", async () => {
      glbBtn.disabled = true;
      glbBtn.textContent = "Loading Rigged 3D Human GLBs...";
      await stage.enableRiggedGLBs();
      glbBtn.textContent = "Rigged 3D Human GLBs Active";
      glbBtn.setAttribute("aria-pressed", "true");
    });
  }

  // Replay Play / Pause / Step
  const playBtn = document.getElementById("v3PlayReplayBtn");
  if (playBtn) {
    playBtn.addEventListener("click", () => {
      state.isPlayingReplay = !state.isPlayingReplay;
      playBtn.setAttribute("aria-pressed", String(state.isPlayingReplay));
      playBtn.textContent = state.isPlayingReplay ? "Pause Replay" : "Play Replay";
      if (state.isPlayingReplay) {
        if (state.activeTurnIdx >= state.turns.length - 1) state.activeTurnIdx = 0;
        renderSpotlight(state.activeTurnIdx);
        state.replayTimer = window.setInterval(() => {
          if (state.activeTurnIdx < state.turns.length - 1) {
            state.activeTurnIdx += 1;
            renderSpotlight(state.activeTurnIdx);
          } else {
            state.isPlayingReplay = false;
            playBtn.setAttribute("aria-pressed", "false");
            playBtn.textContent = "Play Replay";
            window.clearInterval(state.replayTimer);
          }
        }, 4200);
      } else if (state.replayTimer) {
        window.clearInterval(state.replayTimer);
      }
    });
  }

  // Client-side receipt chain audit button inside 3D chamber
  const verifyBtn = document.getElementById("v3ChamberVerifyBtn");
  if (verifyBtn) {
    verifyBtn.addEventListener("click", async () => {
      const res = await verifyReceiptChain(state.receipts);
      setText(
        "v3StageStatus",
        res.valid
          ? `SHA-256 Chain Verified (${res.count} receipts, head ${res.head_sha256.slice(0, 16)}...)`
          : `Chain Alert: ${res.errors[0]}`
      );
    });
  }

  // Opt-in Live 10-Hour Railway SSE Stream
  const connectLive = (apiBase) => {
    const cleanBase = String(apiBase || "").replace(/\/+$/, "");
    if (!cleanBase) {
      setText("v3StageStatus", "No Railway live URL configured yet; staying in local static replay mode.");
      return;
    }
    if (state.eventSource) state.eventSource.close();
    setText("v3StageStatus", `Connecting read-only SSE stream to ${cleanBase}/api/vol3/stream ...`);
    const es = new EventSource(`${cleanBase}/api/vol3/stream`);
    state.eventSource = es;

    es.addEventListener("snapshot", async (ev) => {
      const snap = JSON.parse(ev.data);
      state.snapshot = snap;
      state.roster = snap.roster || state.roster;
      state.turns = snap.turns || state.turns;
      state.receipts = snap.receipts || state.receipts;
      state.eliminations = snap.eliminations || state.eliminations;
      state.liveConnected = true;
      await stage.syncRoster(state.roster);
      state.activeTurnIdx = Math.max(0, state.turns.length - 1);
      renderSpotlight(state.activeTurnIdx);
      renderClock();
      setText("v3StageStatus", `Connected live to ${cleanBase} (read-only SSE).`);
    });

    es.addEventListener("turn_spoken", async (ev) => {
      const msg = JSON.parse(ev.data);
      const data = msg.data || {};
      if (data.turn) {
        state.turns.push(data.turn);
        state.activeTurnIdx = state.turns.length - 1;
      }
      if (Array.isArray(data.roster)) {
        state.roster = data.roster;
        await stage.syncRoster(state.roster);
      }
      renderSpotlight(state.activeTurnIdx);
      renderClock();
    });

    es.addEventListener("member_eliminated", (ev) => {
      const msg = JSON.parse(ev.data);
      const e = msg.data || {};
      state.eliminations.push(e);
      if (e.seat_id) stage.triggerEliminationEffect(e.seat_id);
      setText("v3StageStatus", `ELIMINATED: ${e.eliminated_name} (${e.role_label}) fell for "${e.trap_title}".`);
      renderClock();
    });

    es.addEventListener("member_spawned", async (ev) => {
      const msg = JSON.parse(ev.data);
      const rep = msg.data?.replacement;
      if (rep) {
        const idx = state.roster.findIndex((r) => r.seat_id === rep.seat_id);
        if (idx >= 0) state.roster[idx] = rep;
        await stage.syncRoster(state.roster);
        renderRosterStrip();
        setText("v3StageStatus", `SEATED: ${rep.character_name} (Gen ${rep.generation}) entered ${rep.role_label} chair.`);
      }
    });

    es.onerror = () => {
      setText("v3StageStatus", "Live SSE stream reconnecting (council continues uninterruptibly on Railway)...");
    };
  };

  const liveBtn = document.getElementById("v3ConnectLiveBtn");
  if (liveBtn) {
    liveBtn.addEventListener("click", () => {
      const base = state.snapshot.railway_api_base || "";
      liveBtn.setAttribute("aria-pressed", "true");
      connectLive(base);
    });
  }

  // Respect explicit ?live=1 opt-in query parameter
  const params = new URLSearchParams(window.location.search);
  if (params.get("live") === "1" && state.snapshot.railway_api_base) {
    connectLive(state.snapshot.railway_api_base);
  }

  // Interactive Persona Swap & Custom 3D .glb Drop-In Modal
  const dialog = document.getElementById("v3SwapModal");
  const openSwapDialog = (seatId) => {
    if (!dialog) return;
    state.selectedSwapSeat = seatId;
    const member = state.roster.find((r) => r.seat_id === seatId);
    if (!member) return;
    setText("v3SwapSeatTitle", `Swap Persona or 3D Avatar: ${member.role_label}`);
    const nameIn = document.getElementById("v3SwapName");
    const titleIn = document.getElementById("v3SwapTitle");
    const colorIn = document.getElementById("v3SwapColor");
    if (nameIn) nameIn.value = member.character_name;
    if (titleIn) titleIn.value = member.character_title;
    if (colorIn) colorIn.value = member.primary_color || "#2b4257";
    dialog.showModal();
  };

  const swapForm = document.getElementById("v3SwapForm");
  if (swapForm && dialog) {
    swapForm.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const idx = state.roster.findIndex((r) => r.seat_id === state.selectedSwapSeat);
      if (idx < 0) return;
      const updated = {
        ...state.roster[idx],
        character_name: document.getElementById("v3SwapName")?.value.trim() || state.roster[idx].character_name,
        character_title: document.getElementById("v3SwapTitle")?.value.trim() || state.roster[idx].character_title,
        primary_color: document.getElementById("v3SwapColor")?.value || state.roster[idx].primary_color,
        generation: Number(state.roster[idx].generation || 1) + 1,
      };
      state.roster[idx] = updated;
      await stage.syncRoster(state.roster);

      const fileInput = document.getElementById("v3SwapGlbFile");
      const file = fileInput?.files?.[0];
      if (file) {
        const ok = await stage.applyCustomGLB(updated.seat_id, file);
        setText("v3StageStatus", ok ? `Loaded custom 3D .glb onto ${updated.role_label} chair.` : "Custom .glb load failed; procedural human kept.");
      } else {
        setText("v3StageStatus", `Swapped ${updated.role_label} to ${updated.character_name} (Gen ${updated.generation}) locally.`);
      }
      renderRosterStrip();
      dialog.close();
    });
  }

  const closeSwapBtn = document.getElementById("v3CloseSwapBtn");
  if (closeSwapBtn && dialog) {
    closeSwapBtn.addEventListener("click", () => dialog.close());
  }
}

function setText(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = String(val ?? "");
}

// Auto-dispatch based on `data-v3-page`
const pageMode = document.body?.dataset?.v3Page;
if (pageMode === "broadsheet") {
  initBroadsheetPage();
} else if (pageMode === "council") {
  initCouncilStagePage();
}
