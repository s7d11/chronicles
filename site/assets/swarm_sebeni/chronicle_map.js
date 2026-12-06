/**
 * Swarm-Sebeni 2D Parchment Civilization Atlas & Era Chronicle Ledger.
 *
 * Strictly static-first, zero Three.js, zero manual stream-connect UI:
 * - Automatically loads sealed static snapshots (ed7_run1_validation.json / ed7_run2_extended.json)
 *   at $0 backend cost (0 automatic remote requests on GitHub Pages load).
 * - When ?live=1 is present in the URL, automatically fetches the active Railway campaign state
 *   read-only in the background without any manual Connect button.
 */

const CAMPAIGNS = [
  { id: "run2_extended", label: "Run 2: Extended Conclusive (765 eps)", staticFile: "ed7_run2_extended.json" },
  { id: "run1_validation", label: "Run 1: Validation (105 eps)", staticFile: "ed7_run1_validation.json" },
];

const LANGS = ["bam", "ful", "mey", "bmq", "ses"];
const ARMS = ["arm_a", "arm_b", "arm_c", "arm_d"];
const ERA_ROMAN = { 1: "I", 2: "II", 3: "III", 4: "IV" };

function fmtNum(v, digits = 3) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
  return Number(v).toFixed(digits);
}

function isEveningTheme() {
  return document.documentElement.getAttribute("data-theme") === "evening";
}

function palette() {
  if (isEveningTheme()) {
    return {
      bg: "#181512",
      grid: "rgba(210, 195, 165, 0.10)",
      river: "rgba(70, 130, 160, 0.28)",
      ink: "#efe9dc",
      muted: "#b8ae9c",
      accent: "#d8a24a",
      alliance: "#4db87a",
      trade: "#d8a24a",
      rivalry: "#d95b5b",
      neutral: "rgba(184, 174, 156, 0.22)",
      cityFill: "#24201b",
      droughtTint: "rgba(190, 90, 40, 0.14)",
    };
  }
  return {
    bg: "#f5f1e6",
    grid: "rgba(90, 78, 60, 0.12)",
    river: "rgba(27, 77, 110, 0.18)",
    ink: "#181613",
    muted: "#5c5346",
    accent: "#9a6314",
    alliance: "#1e5c3a",
    trade: "#9a6314",
    rivalry: "#8c1d24",
    neutral: "rgba(92, 83, 70, 0.22)",
    cityFill: "#fbf8f0",
    droughtTint: "rgba(160, 75, 25, 0.10)",
  };
}

function drawParchmentMap(canvas, frame) {
  if (!canvas) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const rect = canvas.getBoundingClientRect();
  const w = Math.max(320, Math.round(rect.width || 720));
  const h = Math.max(320, Math.round(rect.height || 440));
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
    canvas.width = w * dpr;
    canvas.height = h * dpr;
  }
  const ctx = canvas.getContext("2d");
  ctx.save();
  ctx.scale(dpr, dpr);

  const pal = palette();
  ctx.fillStyle = pal.bg;
  ctx.fillRect(0, 0, w, h);

  if (frame && frame.drought_active) {
    ctx.fillStyle = pal.droughtTint;
    ctx.fillRect(0, 0, w, h);
  }

  // Subtle Niger River bend & Sahelian parchment grid
  ctx.strokeStyle = pal.grid;
  ctx.lineWidth = 1;
  const pad = 42;
  const mapW = w - pad * 2;
  const mapH = h - pad * 2;
  for (let i = 0; i <= 4; i++) {
    const x = pad + (mapW * i) / 4;
    const y = pad + (mapH * i) / 4;
    ctx.beginPath();
    ctx.moveTo(x, pad);
    ctx.lineTo(x, h - pad);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(pad, y);
    ctx.lineTo(w - pad, y);
    ctx.stroke();
  }

  // Stylized Niger River arc
  ctx.strokeStyle = pal.river;
  ctx.lineWidth = 14;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(pad + mapW * 0.08, pad + mapH * 0.72);
  ctx.bezierCurveTo(
    pad + mapW * 0.35,
    pad + mapH * 0.42,
    pad + mapW * 0.58,
    pad + mapH * 0.18,
    pad + mapW * 0.92,
    pad + mapH * 0.36
  );
  ctx.stroke();

  // Map world coordinates (0..16) -> canvas coordinates
  const toXY = (wx, wz) => [
    pad + (Number(wx) / 16.0) * mapW,
    pad + (Number(wz) / 16.0) * mapH,
  ];

  if (!frame || !Array.isArray(frame.cities) || frame.cities.length === 0) {
    ctx.fillStyle = pal.muted;
    ctx.font = '600 13px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.textAlign = "center";
    ctx.fillText("Awaiting sealed civilization chronicle snapshot...", w / 2, h / 2);
    ctx.restore();
    return;
  }

  const cityById = new Map();
  for (const c of frame.cities) {
    cityById.set(c.id, c);
  }

  // 1. Diplomatic & Caravan Lines
  const rels = Array.isArray(frame.relations) ? frame.relations : [];
  for (const r of rels) {
    const ca = cityById.get(r.a);
    const cb = cityById.get(r.b);
    if (!ca || !cb) continue;
    const [x1, y1] = toXY(ca.x, ca.z);
    const [x2, y2] = toXY(cb.x, cb.z);

    ctx.save();
    if (r.status === "ALLIANCE") {
      ctx.strokeStyle = pal.alliance;
      ctx.lineWidth = 3;
      ctx.setLineDash([]);
    } else if (r.status === "TRADE_PACT") {
      ctx.strokeStyle = pal.trade;
      ctx.lineWidth = 2.2;
      ctx.setLineDash([7, 4]);
    } else if (r.status === "RIVALRY") {
      ctx.strokeStyle = pal.rivalry;
      ctx.lineWidth = 2;
      ctx.setLineDash([2, 4]);
    } else {
      ctx.strokeStyle = pal.neutral;
      ctx.lineWidth = 1.2;
      ctx.setLineDash([3, 6]);
    }
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();

    if (r.status !== "NEUTRAL") {
      const mx = (x1 + x2) / 2;
      const my = (y1 + y2) / 2;
      ctx.fillStyle = pal.bg;
      const label = `${r.status.replace("_", " ")} · ${r.caravans || 0}c`;
      ctx.font = '600 10px "Plus Jakarta Sans", system-ui, sans-serif';
      const tw = ctx.measureText(label).width + 10;
      ctx.fillRect(mx - tw / 2, my - 9, tw, 17);
      ctx.fillStyle =
        r.status === "ALLIANCE"
          ? pal.alliance
          : r.status === "TRADE_PACT"
            ? pal.trade
            : pal.rivalry;
      ctx.textAlign = "center";
      ctx.fillText(label, mx, my + 3);
    }
    ctx.restore();
  }

  // 2. City-States with concentric Era rings & dialect labels
  for (const c of frame.cities) {
    const [cx, cy] = toXY(c.x, c.z);
    const era = Math.max(1, Math.min(4, Number(c.era || 1)));
    const baseR = 20 + era * 9;

    // Concentric Era rings
    for (let ring = 1; ring <= era; ring++) {
      ctx.beginPath();
      ctx.arc(cx, cy, 18 + ring * 9, 0, Math.PI * 2);
      ctx.strokeStyle =
        ring === era ? pal.alliance : "rgba(154, 99, 20, 0.35)";
      ctx.lineWidth = ring === era ? 2 : 1;
      ctx.stroke();
    }

    // Core city medallion
    ctx.beginPath();
    ctx.arc(cx, cy, 18, 0, Math.PI * 2);
    ctx.fillStyle = pal.cityFill;
    ctx.fill();
    ctx.strokeStyle = pal.ink;
    ctx.lineWidth = 1.8;
    ctx.stroke();

    // Era Roman numeral inside medallion
    ctx.fillStyle = pal.ink;
    ctx.font = '700 13px "Newsreader", Georgia, serif';
    ctx.textAlign = "center";
    ctx.fillText(ERA_ROMAN[era] || String(era), cx, cy + 5);

    // City name & population above
    ctx.font = '700 12px "Newsreader", Georgia, serif';
    ctx.fillText(`${c.name} (${c.region}) · pop ${c.pop}`, cx, cy - baseR - 7);

    // Dominant FST dialect word below
    ctx.fillStyle = pal.muted;
    ctx.font = '600 10.5px "Plus Jakarta Sans", system-ui, sans-serif';
    ctx.fillText(`“${c.top_word || "—"}”`, cx, cy + baseR + 14);
  }

  // Top-left stamp
  ctx.fillStyle = pal.muted;
  ctx.font = '700 10.5px "Plus Jakarta Sans", system-ui, sans-serif';
  ctx.textAlign = "left";
  const stamp = `TICK ${frame.tick || 0} · ${(frame.lang || "bam").toUpperCase()} · ${(frame.arm || "arm_a").replace("_", " ").toUpperCase()}${frame.drought_active ? " · SAHELIAN DROUGHT" : ""}`;
  ctx.fillText(stamp, 14, 22);

  ctx.restore();
}

export function mountCivilizationAtlas(rootEl) {
  if (!rootEl) return;
  const dataRoot = rootEl.dataset.dataRoot || "../../data";
  const apiOrigin = rootEl.dataset.liveOrigin || "";

  rootEl.innerHTML = `
    <div class="ss-shell">
      <div class="ss-toolbar">
        <div class="ss-toolbar-group">
          <span class="ss-badge replay" id="ssModeBadge">STATIC CHRONICLE ATLAS</span>
          <label>Campaign:
            <select class="ss-select" id="ssCampaignSel">
              ${CAMPAIGNS.map((c) => `<option value="${c.id}">${c.label}</option>`).join("")}
            </select>
          </label>
          <label>Language:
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
          <span class="ss-status-pill" id="ssRunPill">Loading snapshot...</span>
        </div>
      </div>

      <div class="ss-grid">
        <div class="ss-stage-wrap">
          <div class="ss-cam-bar">
            <span class="ss-cam-meta">2D PARCHMENT CIVILIZATION ATLAS &middot; FOUR REGIONAL CITY-STATES &middot; ERA I&ndash;IV</span>
            <span class="ss-cam-meta" id="ssEraBadge">Era I &middot; Foraging</span>
          </div>
          <canvas class="ss-canvas" id="ssCanvas"></canvas>
          <div class="ss-scrubber">
            <button class="ss-btn" id="ssPlayBtn" type="button">Play</button>
            <input id="ssScrub" type="range" min="0" max="0" value="0" />
            <span id="ssFrameInfo">Epoch 0 / 0</span>
          </div>
          <div class="ss-legend">
            <span><span class="ss-dot" style="background:#1e5c3a"></span>Alliance</span>
            <span><span class="ss-dot" style="background:#9a6314"></span>Trade Pact</span>
            <span><span class="ss-dot" style="background:#8c1d24"></span>Rivalry</span>
            <span><span class="ss-dot" style="background:#1b4d6e"></span>Niger River Basin</span>
          </div>

          <div style="margin-top:14px">
            <h4 class="ss-panel-title">City-State Economy &amp; Institutional Ledger</h4>
            <table class="ss-table">
              <thead>
                <tr><th>City</th><th>Era</th><th>Pop</th><th>Food</th><th>Water</th><th>Craft</th><th>Lore</th><th>Dialect Anchor</th></tr>
              </thead>
              <tbody id="ssCityBody"><tr><td colspan="8">Loading cities...</td></tr></tbody>
            </table>
          </div>
        </div>

        <aside class="ss-sidebar">
          <div>
            <h4 class="ss-panel-title" id="ssCampaignTitle">Civilization Telemetry</h4>
            <div style="font-size:0.76rem;color:var(--ink-muted,#554f47);margin-bottom:8px" id="ssCampaignStatus">Loading sealed snapshot...</div>
            <div class="ss-kpis">
              <div class="ss-kpi"><div class="k-lbl">MVR</div><div class="k-val" id="kMvr">—</div><div class="k-sub">FST Validity</div></div>
              <div class="ss-kpi"><div class="k-lbl">I_MM(M;R)</div><div class="k-val" id="kImm">—</div><div class="k-sub" id="kGamma">γ_t: —</div></div>
              <div class="ss-kpi"><div class="k-lbl">Mantel ρ_top</div><div class="k-val" id="kRho">—</div><div class="k-sub" id="kBlockP">p_blk: —</div></div>
              <div class="ss-kpi"><div class="k-lbl">Dialect D_JS</div><div class="k-val" id="kDjs">—</div><div class="k-sub">inter-city bits</div></div>
              <div class="ss-kpi"><div class="k-lbl">Treaty CFR</div><div class="k-val" id="kCfr">—</div><div class="k-sub" id="kGini">Gini: —</div></div>
              <div class="ss-kpi"><div class="k-lbl">Max Era</div><div class="k-val" id="kEra">—</div><div class="k-sub" id="kTreaties">Treaties: —</div></div>
            </div>
          </div>

          <div>
            <h4 class="ss-panel-title">H1&ndash;H7 Automated Verdict Scorecard (BY-FDR)</h4>
            <table class="ss-table">
              <thead><tr><th>ID</th><th>Hypothesis</th><th>q_BY</th><th>Verdict</th></tr></thead>
              <tbody id="ssVerdictBody"><tr><td colspan="4">Awaiting completed campaign verdict...</td></tr></tbody>
            </table>
          </div>

          <div>
            <h4 class="ss-panel-title">Historical Chronicle Ledger</h4>
            <ul class="ss-chronicle-list" id="ssChronicleList">
              <li>Awaiting historical records...</li>
            </ul>
          </div>
        </aside>
      </div>
    </div>
  `;

  const elCampaign = rootEl.querySelector("#ssCampaignSel");
  const elLang = rootEl.querySelector("#ssLangSel");
  const elArm = rootEl.querySelector("#ssArmSel");
  const elBadge = rootEl.querySelector("#ssModeBadge");
  const elRunPill = rootEl.querySelector("#ssRunPill");
  const elEraBadge = rootEl.querySelector("#ssEraBadge");
  const elCanvas = rootEl.querySelector("#ssCanvas");
  const elPlay = rootEl.querySelector("#ssPlayBtn");
  const elScrub = rootEl.querySelector("#ssScrub");
  const elFrameInfo = rootEl.querySelector("#ssFrameInfo");
  const elStatus = rootEl.querySelector("#ssCampaignStatus");
  const elCityBody = rootEl.querySelector("#ssCityBody");
  const elVerdictBody = rootEl.querySelector("#ssVerdictBody");
  const elChronicleList = rootEl.querySelector("#ssChronicleList");

  let campaignData = null;
  let lastGoodVerdict = null;
  let frames = [];
  let frameIdx = 0;
  let playing = false;
  let playTimer = null;
  let refreshTimer = null;

  function renderMetrics(m) {
    if (!m) return;
    rootEl.querySelector("#kMvr").textContent = fmtNum(m.mvr, 3);
    rootEl.querySelector("#kImm").textContent = fmtNum(m.i_mm, 3);
    rootEl.querySelector("#kGamma").textContent = `γ_t: ${fmtNum(m.gamma_t, 2)}`;
    rootEl.querySelector("#kRho").textContent = fmtNum(m.rho_top, 3);
    rootEl.querySelector("#kBlockP").textContent = `p_blk: ${fmtNum(m.mantel_p_quadrant_block, 3)}`;
    rootEl.querySelector("#kDjs").textContent = fmtNum(m.mean_d_js, 3);
    rootEl.querySelector("#kCfr").textContent = fmtNum(m.cfr, 3);
    rootEl.querySelector("#kGini").textContent = `Gini: ${fmtNum(m.gini, 3)}`;
    rootEl.querySelector("#kEra").textContent = m.max_era_reached ? `Era ${ERA_ROMAN[m.max_era_reached] || m.max_era_reached}` : "—";
    rootEl.querySelector("#kTreaties").textContent = `Treaties: ${m.treaties_signed ?? 0}`;
  }

  function renderVerdict(verdict) {
    if (!verdict || !verdict.hypotheses) {
      elVerdictBody.innerHTML = '<tr><td colspan="4">Awaiting completed campaign verdict...</td></tr>';
      return;
    }
    const rows = Object.entries(verdict.hypotheses).map(([hid, h]) => {
      const cls =
        h.verdict === "CONFIRMED"
          ? "ss-verdict-ok"
          : h.verdict === "FALSIFIED"
            ? "ss-verdict-no"
            : "ss-verdict-pend";
      return `<tr><td><strong>${hid}</strong></td><td>${h.name}</td><td>${fmtNum(h.q_by, 4)}</td><td class="${cls}">${h.verdict}</td></tr>`;
    });
    elVerdictBody.innerHTML = rows.join("");
  }

  function renderCities(cities) {
    if (!Array.isArray(cities) || cities.length === 0) {
      elCityBody.innerHTML = '<tr><td colspan="8">No city-state records in this snapshot.</td></tr>';
      return;
    }
    elCityBody.innerHTML = cities
      .map(
        (c) =>
          `<tr><td><strong>${c.name}</strong></td><td>${ERA_ROMAN[c.era] || c.era}</td><td>${c.pop}</td><td>${fmtNum(c.food, 1)}</td><td>${fmtNum(c.water, 1)}</td><td>${fmtNum(c.craft, 1)}</td><td>${fmtNum(c.knowledge, 1)}</td><td><code>${c.top_word || "—"}</code></td></tr>`
      )
      .join("");
  }

  function renderChronicle(events) {
    if (!Array.isArray(events) || events.length === 0) {
      elChronicleList.innerHTML = "<li>No chronicle milestones recorded yet.</li>";
      return;
    }
    elChronicleList.innerHTML = events
      .slice(-14)
      .reverse()
      .map((ev) => `<li><span class="ss-tick">T${ev.tick}</span> ${ev.text}</li>`)
      .join("");
  }

  function showFrame(idx) {
    if (!frames.length) {
      drawParchmentMap(elCanvas, null);
      elFrameInfo.textContent = "Epoch 0 / 0";
      return;
    }
    frameIdx = Math.max(0, Math.min(frames.length - 1, idx));
    const f = frames[frameIdx];
    elScrub.max = String(frames.length - 1);
    elScrub.value = String(frameIdx);
    elFrameInfo.textContent = `Epoch ${frameIdx + 1} / ${frames.length} (Tick ${f.tick || 0})`;
    const maxEra = Array.isArray(f.cities) ? Math.max(...f.cities.map((c) => Number(c.era || 1))) : 1;
    elEraBadge.textContent = `Max Era ${ERA_ROMAN[maxEra] || maxEra}${f.drought_active ? " · Drought Active" : ""}`;
    drawParchmentMap(elCanvas, f);
    renderCities(f.cities);
    if (f.metrics) renderMetrics(f.metrics);

    // Accumulate chronicle events up to frameIdx
    const allEvs = [];
    for (let i = 0; i <= frameIdx; i++) {
      if (Array.isArray(frames[i].chronicle_events)) {
        allEvs.push(...frames[i].chronicle_events);
      }
    }
    if (allEvs.length > 0) {
      renderChronicle(allEvs);
    }
  }

  function selectFeaturedReplay() {
    if (!campaignData) return;
    const key = `${elLang.value}_${elArm.value}`;
    const replays = campaignData.featured_replays || {};
    const chronicles = campaignData.featured_chronicles || {};
    const chosenKey = replays[key] ? key : Object.keys(replays)[0];
    frames = chosenKey && Array.isArray(replays[chosenKey]) ? replays[chosenKey] : [];
    if (chosenKey && Array.isArray(chronicles[chosenKey])) {
      renderChronicle(chronicles[chosenKey]);
    }
    showFrame(frames.length ? frames.length - 1 : 0);

    // Also reflect matching episode summary metrics if available
    const sums = campaignData.episode_summaries || [];
    const match = sums.find((s) => s.lang === elLang.value && s.arm === elArm.value);
    if (match && match.final_metrics) {
      renderMetrics(match.final_metrics);
    }
  }

  function applyCampaignData(data, meta, modeLabel, badgeCls) {
    campaignData = data;
    if (data && data.verdict && data.verdict.hypotheses) {
      lastGoodVerdict = data.verdict;
    }
    const done = data.completed_episodes || 0;
    const tot = data.total_episodes || 0;
    const st = (data.status || "completed").toUpperCase();
    elBadge.textContent = modeLabel;
    elBadge.className = `ss-badge ${badgeCls}`;
    elRunPill.textContent = `${st} · ${done}/${tot} eps`;
    elStatus.textContent = `${data.title || meta.label} — ${done}/${tot} episodes (${st})${data.current_episode ? ` · active: ${data.current_episode}` : ""}.`;
    renderVerdict(data.verdict || lastGoodVerdict);
    selectFeaturedReplay();
  }

  function stopAutoRefresh() {
    if (refreshTimer) {
      clearInterval(refreshTimer);
      refreshTimer = null;
    }
  }

  async function fetchLiveState(runId, meta, silent = false) {
    if (!apiOrigin) return false;
    try {
      const resp = await fetch(`${apiOrigin}/api/swarm-sebeni/campaigns/${runId}/state`);
      if (!resp.ok) return false;
      const liveData = await resp.json();
      const isRunning = liveData.status === "running";
      applyCampaignData(
        liveData,
        meta,
        isRunning ? "LIVE AUTOMATED RUN" : "SEALED LIVE SNAPSHOT",
        isRunning ? "live" : "replay"
      );
      if (!isRunning) {
        stopAutoRefresh();
      }
      return true;
    } catch (_err) {
      if (!silent && !campaignData) {
        elRunPill.textContent = "Snapshot pending";
      }
      return false;
    }
  }

  async function loadCampaign(runId) {
    stopAutoRefresh();
    lastGoodVerdict = null;
    const meta = CAMPAIGNS.find((c) => c.id === runId) || CAMPAIGNS[0];
    elStatus.textContent = `Loading ${meta.label}...`;
    elRunPill.textContent = "Loading...";

    let loadedStatic = false;
    try {
      const resp = await fetch(`${dataRoot}/${meta.staticFile}`);
      if (resp.ok) {
        const staticData = await resp.json();
        loadedStatic = true;
        applyCampaignData(staticData, meta, "STATIC CHRONICLE ATLAS", "replay");
      }
    } catch (_err) {
      loadedStatic = false;
    }

    // Automatically sync active or missing snapshots from Railway (no manual Connect button)
    const shouldSyncLive =
      Boolean(apiOrigin) &&
      (!loadedStatic || (campaignData && campaignData.status === "running"));
    if (shouldSyncLive) {
      const ok = await fetchLiveState(runId, meta, loadedStatic);
      if (ok && campaignData && campaignData.status === "running") {
        refreshTimer = setInterval(() => {
          fetchLiveState(runId, meta, true);
        }, 20000);
      } else if (!ok && !loadedStatic) {
        campaignData = null;
        frames = [];
        elRunPill.textContent = "Snapshot pending";
        elStatus.textContent = `No snapshot available yet for ${meta.label}.`;
        renderVerdict(null);
        showFrame(0);
      }
    }
  }

  function stopPlayback() {
    playing = false;
    elPlay.textContent = "Play";
    if (playTimer) {
      clearInterval(playTimer);
      playTimer = null;
    }
  }

  elPlay.addEventListener("click", () => {
    if (!frames.length) return;
    if (playing) {
      stopPlayback();
    } else {
      playing = true;
      elPlay.textContent = "Pause";
      if (frameIdx >= frames.length - 1) frameIdx = 0;
      playTimer = setInterval(() => {
        if (frameIdx >= frames.length - 1) {
          stopPlayback();
          return;
        }
        showFrame(frameIdx + 1);
      }, 650);
    }
  });

  elScrub.addEventListener("input", () => {
    stopPlayback();
    showFrame(Number(elScrub.value));
  });

  elCampaign.addEventListener("change", () => {
    stopPlayback();
    loadCampaign(elCampaign.value);
  });
  elLang.addEventListener("change", () => {
    stopPlayback();
    selectFeaturedReplay();
  });
  elArm.addEventListener("change", () => {
    stopPlayback();
    selectFeaturedReplay();
  });

  window.addEventListener("resize", () => showFrame(frameIdx));
  const themeObserver = new MutationObserver(() => showFrame(frameIdx));
  themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

  loadCampaign(elCampaign.value);
}
