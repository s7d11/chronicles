/**
 * Swarm-Sebeni Read-Only Live Stream & Post-Run Replay Observatory Controller.
 *
 * Strictly read-only (matching ~/prima/oversight):
 * - Default mode: Static-First Post-Run Replay (loads sealed Run 1 / Run 2 snapshots at $0 backend cost).
 * - Opt-in Live Stream Mode (?live=1 or Connect Live Stream): connects read-only to Railway
 *   WS /api/swarm-sebeni/ws?since_seq=N (with SSE fallback) to watch Run 1 or Run 2 live.
 * - Campaign Switcher toggles cleanly between Run 1 (Validation · 105 eps) and Run 2 (Extended · 765 eps).
 */

import { VillageRenderer } from "./renderer.js";

const CAMPAIGNS = [
  { id: "run1_validation", label: "Run 1: Validation (105 eps)", staticFile: "ed7_run1_validation.json" },
  { id: "run2_extended", label: "Run 2: Extended Conclusive (765 eps)", staticFile: "ed7_run2_extended.json" },
];

const LANGS = ["bam", "ful", "mey", "bmq", "ses"];
const ARMS = ["arm_a", "arm_b", "arm_c", "arm_d"];

function fmtNum(v, digits = 3) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
  return Number(v).toFixed(digits);
}

export function mountSwarmSebeniObservatory(rootEl) {
  if (!rootEl) return;
  const dataRoot = rootEl.dataset.dataRoot || "../../data";
  const defaultApi = rootEl.dataset.liveOrigin || "";
  const urlParams = new URLSearchParams(window.location.search);
  const initialApi = urlParams.get("api") || defaultApi;
  const autoLive = urlParams.get("live") === "1";

  rootEl.innerHTML = `
    <div class="ss-shell">
      <div class="ss-toolbar">
        <div class="ss-toolbar-group">
          <span class="ss-badge replay" id="ssModeBadge">POST-RUN REPLAY</span>
          <label>Campaign:
            <select class="ss-select" id="ssCampaignSel">
              ${CAMPAIGNS.map((c) => `<option value="${c.id}">${c.label}</option>`).join("")}
            </select>
          </label>
          <label>Lang:
            <select class="ss-select" id="ssLangSel">
              ${LANGS.map((l) => `<option value="${l}">${l.toUpperCase()}</option>`).join("")}
            </select>
          </label>
          <label>Arm:
            <select class="ss-select" id="ssArmSel">
              ${ARMS.map((a) => `<option value="${a}">${a.replace("_", " ").toUpperCase()}</option>`).join("")}
            </select>
          </label>
        </div>
        <div class="ss-toolbar-group">
          <input class="ss-input" id="ssApiInput" type="url" placeholder="https://<railway-domain>" value="${initialApi}" style="width:210px" />
          <button class="ss-btn primary" id="ssLiveBtn" type="button">Connect Live Stream</button>
        </div>
      </div>

      <div class="ss-grid">
        <div class="ss-stage-wrap">
          <div class="ss-cam-bar">
            <span class="ss-cam-meta" id="ssStageMeta">3D SUDANO-SAHELIAN VILLAGE &middot; DRAG TO ORBIT &middot; SCROLL TO ZOOM</span>
            <div class="ss-toolbar-group">
              <button class="ss-btn" data-cam="overview" type="button">Overview</button>
              <button class="ss-btn" data-cam="street" type="button">Street View</button>
              <button class="ss-btn" data-cam="sovereign" type="button">Follow Sovereign</button>
              <button class="ss-btn" data-cam="top" type="button">Top-Down</button>
            </div>
          </div>
          <canvas class="ss-canvas" id="ssCanvas"></canvas>
          <div class="ss-scrubber">
            <button class="ss-btn" id="ssPlayBtn" type="button">Play</button>
            <input id="ssScrub" type="range" min="0" max="0" value="0" />
            <span id="ssFrameInfo">Frame 0 / 0</span>
          </div>
          <div class="ss-legend">
            <span><span class="ss-dot" style="background:#9a6314"></span>Scout</span>
            <span><span class="ss-dot" style="background:#1e5c3a"></span>Artisan / Valid Arc</span>
            <span><span class="ss-dot" style="background:#1b4d6e"></span>Relay / Contract</span>
            <span><span class="ss-dot" style="background:#8c1d24"></span>Planner / FST Reject</span>
            <span><span class="ss-dot" style="background:#f6c945"></span>T3 Sovereign Crown</span>
            <span><span class="ss-dot" style="background:#38b26b"></span>Floating Energy Bars</span>
          </div>
        </div>

        <aside class="ss-sidebar">
          <div>
            <h4 class="ss-panel-title" id="ssCampaignTitle">Campaign Telemetry</h4>
            <div style="font-size:0.76rem;color:var(--ink-muted,#554f47);margin-bottom:8px" id="ssCampaignStatus">Loading sealed replay snapshot...</div>
            <div class="ss-kpis">
              <div class="ss-kpi"><div class="k-lbl">MVR</div><div class="k-val" id="kMvr">—</div><div class="k-sub">Validity Rate</div></div>
              <div class="ss-kpi"><div class="k-lbl">I_MM(M;R)</div><div class="k-val" id="kImm">—</div><div class="k-sub" id="kGamma">γ_t: —</div></div>
              <div class="ss-kpi"><div class="k-lbl">Mantel ρ_top</div><div class="k-val" id="kRho">—</div><div class="k-sub" id="kBlockP">p_blk: —</div></div>
              <div class="ss-kpi"><div class="k-lbl">Dialect D_JS</div><div class="k-val" id="kDjs">—</div><div class="k-sub">bits [0,1]</div></div>
              <div class="ss-kpi"><div class="k-lbl">Contract CFR</div><div class="k-val" id="kCfr">—</div><div class="k-sub" id="kGini">Gini: —</div></div>
              <div class="ss-kpi"><div class="k-lbl">Entropy H(M)</div><div class="k-val" id="kHm">—</div><div class="k-sub" id="kVeff">|V_eff|: —</div></div>
            </div>
          </div>

          <div>
            <h4 class="ss-panel-title">H1–H7 Automated Verdict Scorecard (BY-FDR)</h4>
            <table class="ss-table">
              <thead><tr><th>ID</th><th>Hypothesis</th><th>q_BY</th><th>Verdict</th></tr></thead>
              <tbody id="ssVerdictBody"><tr><td colspan="4">Awaiting completed campaign verdict...</td></tr></tbody>
            </table>
          </div>

          <div>
            <h4 class="ss-panel-title">Recent Broadcast Utterances</h4>
            <table class="ss-table">
              <thead><tr><th>Surface Form</th><th>Intent</th><th>Mode</th><th>FST</th></tr></thead>
              <tbody id="ssArcBody"><tr><td colspan="4">No utterances yet.</td></tr></tbody>
            </table>
          </div>
        </aside>
      </div>
    </div>
  `;

  const canvas = rootEl.querySelector("#ssCanvas");
  const renderer = new VillageRenderer(canvas);
  const modeBadge = rootEl.querySelector("#ssModeBadge");
  const campaignSel = rootEl.querySelector("#ssCampaignSel");
  const langSel = rootEl.querySelector("#ssLangSel");
  const armSel = rootEl.querySelector("#ssArmSel");
  const apiInput = rootEl.querySelector("#ssApiInput");
  const liveBtn = rootEl.querySelector("#ssLiveBtn");
  const playBtn = rootEl.querySelector("#ssPlayBtn");
  const scrub = rootEl.querySelector("#ssScrub");
  const frameInfo = rootEl.querySelector("#ssFrameInfo");
  const statusEl = rootEl.querySelector("#ssCampaignStatus");
  const verdictBody = rootEl.querySelector("#ssVerdictBody");
  const arcBody = rootEl.querySelector("#ssArcBody");

  let campaignData = null;
  let frames = [];
  let frameIdx = 0;
  let playing = false;
  let playTimer = null;
  let liveSocket = null;
  let lastSeq = 0;

  function renderFrameAt(idx) {
    if (!frames.length) {
      renderer.render(null);
      frameInfo.textContent = "Frame 0 / 0";
      return;
    }
    frameIdx = Math.max(0, Math.min(frames.length - 1, idx));
    const fr = frames[frameIdx];
    renderer.render(fr);
    scrub.max = String(Math.max(0, frames.length - 1));
    scrub.value = String(frameIdx);
    frameInfo.textContent = `Frame ${frameIdx + 1} / ${frames.length} (Tick ${fr.tick ?? 0})`;
    const stageMeta = rootEl.querySelector("#ssStageMeta");
    if (stageMeta) {
      const ags = fr.agents || [];
      const pop = ags.length;
      const helpers = ags.filter((a) => a.patron_id !== null && a.patron_id !== undefined).length;
      const dormant = ags.filter((a) => a.dormant).length;
      const maxE = ags[0]?.max_energy || 10;
      const avgEnergy = pop
        ? (ags.reduce((s, a) => s + Number(a.energy ?? 4), 0) / pop).toFixed(1)
        : "—";
      stageMeta.textContent = `${(fr.lang || "—").toUpperCase()} · ${(fr.arm || "—").toUpperCase()} · TICK ${fr.tick ?? 0} · POP ${pop} (+${helpers} SPAWNED · ${dormant} DORMANT) · ENERGY ${avgEnergy}/${maxE}${fr.probe_event ? ` · PROBE: ${fr.probe_event}` : ""}`;
    }

    const m = fr.metrics || {};
    rootEl.querySelector("#kMvr").textContent = fmtNum(m.mvr, 3);
    rootEl.querySelector("#kImm").textContent = fmtNum(m.i_mm, 3);
    rootEl.querySelector("#kGamma").textContent = `γ_t: ${fmtNum(m.gamma_t, 2)}${m.undersampled ? " (!)" : ""}`;
    rootEl.querySelector("#kRho").textContent = fmtNum(m.rho_top, 3);
    rootEl.querySelector("#kBlockP").textContent = `p_blk: ${fmtNum(m.mantel_p_quadrant_block, 3)}`;
    rootEl.querySelector("#kDjs").textContent = fmtNum(m.mean_d_js, 3);
    rootEl.querySelector("#kCfr").textContent = fmtNum(m.cfr, 3);
    rootEl.querySelector("#kGini").textContent = `Gini: ${fmtNum(m.gini, 3)}`;
    rootEl.querySelector("#kHm").textContent = fmtNum(m.h_m, 2);
    rootEl.querySelector("#kVeff").textContent = `|V_eff|: ${fmtNum(m.v_eff, 1)}`;

    const arcs = (fr.arcs || []).slice(0, 6);
    arcBody.innerHTML = arcs.length
      ? arcs
          .map(
            (a) =>
              `<tr><td><code>${a.surface || "—"}</code></td><td>${a.intent || "—"}</td><td>${a.compute_mode || "rule_weight"}</td><td>${a.valid ? "OK" : "DROP"}</td></tr>`
          )
          .join("")
      : `<tr><td colspan="4">No utterances on this tick.</td></tr>`;
  }

  function renderVerdict(verdict) {
    if (!verdict || !verdict.hypotheses) {
      verdictBody.innerHTML = `<tr><td colspan="4">Campaign not yet sealed — run in progress or staged.</td></tr>`;
      return;
    }
    const rows = Object.entries(verdict.hypotheses).map(([hid, info]) => {
      const v = info.verdict || "PENDING";
      return `<tr><td><strong>${hid}</strong></td><td>${info.name}</td><td>${fmtNum(info.q_by, 4)}</td><td><span class="ss-verdict-pill ${v}">${v}</span></td></tr>`;
    });
    verdictBody.innerHTML = rows.join("");
  }

  function selectFeaturedReplay() {
    if (!campaignData) {
      frames = [];
      renderFrameAt(0);
      return;
    }
    const key = `${langSel.value}_${armSel.value}`;
    const replays = campaignData.featured_replays || {};
    frames = replays[key] || Object.values(replays)[0] || [];
    renderFrameAt(0);
  }

  async function loadCampaignReplay(runId) {
    stopLive();
    const spec = CAMPAIGNS.find((c) => c.id === runId) || CAMPAIGNS[0];
    statusEl.textContent = `Loading ${spec.label}...`;
    const apiBase = apiInput.value.trim().replace(/\/$/, "");
    let loaded = null;

    // Static-first: try local sealed snapshot first (0 Railway requests on default load)
    try {
      const resp = await fetch(`${dataRoot}/${spec.staticFile}`, { cache: "no-store" });
      if (resp.ok) loaded = await resp.json();
    } catch (_err) {
      /* fallback below */
    }

    // Optional live API fallback only if user explicitly provided a Railway origin
    if (!loaded && apiBase) {
      try {
        const resp = await fetch(`${apiBase}/api/swarm-sebeni/campaigns/${runId}/state`);
        if (resp.ok) loaded = await resp.json();
      } catch (_err) {
        /* ignore */
      }
    }

    campaignData = loaded;
    if (loaded) {
      statusEl.textContent = `${loaded.status?.toUpperCase() || "SEALED"} · ${loaded.completed_episodes || 0} / ${loaded.total_episodes || 0} episodes`;
      renderVerdict(loaded.verdict);
      selectFeaturedReplay();
    } else {
      statusEl.textContent = `Staged (${spec.label}) — no sealed snapshot yet. Connect to Railway live stream once launched.`;
      renderVerdict(null);
      frames = [];
      renderFrameAt(0);
    }
  }

  function stopLive() {
    if (liveSocket) {
      try {
        liveSocket.close();
      } catch (_e) {
        /* ignore */
      }
      liveSocket = null;
    }
    modeBadge.textContent = "POST-RUN REPLAY";
    modeBadge.className = "ss-badge replay";
    liveBtn.textContent = "Connect Live Stream";
    liveBtn.className = "ss-btn primary";
  }

  function connectLive() {
    const apiBase = apiInput.value.trim().replace(/\/$/, "");
    if (!apiBase) {
      statusEl.textContent = "Enter your Railway API URL (e.g. https://<app>.up.railway.app) to stream live.";
      return;
    }
    stopLive();
    const wsUrl = apiBase.replace(/^http/, "ws") + `/api/swarm-sebeni/ws?since_seq=${lastSeq}`;
    modeBadge.textContent = "LIVE STREAM (READ-ONLY)";
    modeBadge.className = "ss-badge live";
    liveBtn.textContent = "Disconnect Live";
    liveBtn.className = "ss-btn live-on";
    statusEl.textContent = `Connecting read-only to ${apiBase}...`;

    const ws = new WebSocket(wsUrl);
    liveSocket = ws;
    ws.onopen = () => {
      statusEl.textContent = `Connected read-only to Railway live stream (since_seq=${lastSeq}).`;
    };
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.event_seq) lastSeq = Math.max(lastSeq, Number(msg.event_seq));
        if (msg.type === "sim_frame" && msg.data) {
          frames.push(msg.data);
          if (frames.length > 60) frames.shift();
          renderFrameAt(frames.length - 1);
          statusEl.textContent = `LIVE · ${msg.data.run_id} · ${msg.data.ep_id} (Tick ${msg.data.tick})`;
        } else if (msg.type === "campaign_completed" && msg.data?.verdict) {
          renderVerdict(msg.data.verdict);
        } else if (msg.type === "resync_required") {
          statusEl.textContent = "Stream backpressure resyncing...";
          connectLive();
        }
      } catch (_err) {
        /* ignore malformed frame */
      }
    };
    ws.onclose = () => {
      if (liveSocket === ws) {
        stopLive();
      }
    };
  }

  function togglePlay() {
    playing = !playing;
    playBtn.textContent = playing ? "Pause" : "Play";
    if (playTimer) clearInterval(playTimer);
    if (playing) {
      playTimer = setInterval(() => {
        if (!frames.length) return;
        renderFrameAt((frameIdx + 1) % frames.length);
      }, 320);
    }
  }

  campaignSel.addEventListener("change", () => loadCampaignReplay(campaignSel.value));
  langSel.addEventListener("change", selectFeaturedReplay);
  armSel.addEventListener("change", selectFeaturedReplay);
  scrub.addEventListener("input", () => renderFrameAt(Number(scrub.value)));
  playBtn.addEventListener("click", togglePlay);
  liveBtn.addEventListener("click", () => {
    if (liveSocket) stopLive();
    else connectLive();
  });
  rootEl.querySelectorAll("[data-cam]").forEach((btn) => {
    btn.addEventListener("click", () => renderer.setCameraPreset(btn.dataset.cam));
  });

  // Re-render canvas on Light Newsprint <-> Evening Edition theme toggle
  const obs = new MutationObserver(() => renderer.render(renderer.lastFrame));
  obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

  loadCampaignReplay(campaignSel.value).then(() => {
    if (autoLive && initialApi) connectLive();
  });
}
