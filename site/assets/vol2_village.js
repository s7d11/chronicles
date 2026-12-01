/**
 * Vol. II · Edition No. 2 — Mali AI Social Impact Village (Three.js 3D World & Vercel 10-Episode Runner).
 * - Strictly Light Newsprint by default (honoring Evening Edition via data-theme="evening")
 * - Static-first GitHub Pages replay from ../../data/vol2_ed2.json (0 automatic remote requests on load)
 * - Opt-in Connect Vercel Live, Run Next Episode (Vercel), and Run 10 Episodes Live (Vercel) stepper
 * - Strict zero Vertex AI / zero Gemini APIs policy (open-weight gemma-4-31b-it via Adaption Labs allowed)
 */

const DEFAULT_HUBS = [
  { id: "bamako_palaver", label: "Bamako Palaver", x: 0.0, z: 0.0, focus: "National AI coordination & public policy" },
  { id: "griot_archive", label: "Griot Archive", x: -9.5, z: -4.5, focus: "Oral heritage, consent & cultural preservation" },
  { id: "market_sugu", label: "Market Sugu", x: 9.5, z: 3.5, focus: "Informal commerce, mobile money & trader agency" },
  { id: "millet_pastoral", label: "Millet & Pastoral", x: -10.5, z: 6.5, focus: "Agropastoral forecasting & rural resilience" },
  { id: "radio_school", label: "Radio School", x: 0.5, z: 10.5, focus: "MALI13 voice literacy & community radio" },
  { id: "compute_forge", label: "Compute Forge", x: 10.0, z: -6.5, focus: "Solar edge compute, bandwidth & energy cost" },
  { id: "toguna_ethics", label: "Toguna Ethics", x: -1.0, z: -9.5, focus: "Data sovereignty, governance & safety adjudication" },
];

const DEFAULT_AGENTS = [
  { id: "v0-coordinator", short_id: "v0", name: "Amadou", role: "Village Coordinator", role_key: "coordinator", provider: "nvidia", model_id: "mistralai/mistral-large-4-1t-a52b", home_hub: "bamako_palaver", current_hub: "bamako_palaver", x: 0.0, z: 0.0, color: "#1b4d6e", voice: "Measured civic convener", turns_spoken: 0 },
  { id: "v1-griot-custodian", short_id: "v1", name: "Kadiatou", role: "Griot & Oral Custodian", role_key: "griot", provider: "nvidia", model_id: "nvidia/nemotron-3.5-lightning-30b-a3b", home_hub: "griot_archive", current_hub: "griot_archive", x: -9.5, z: -4.5, color: "#9a6314", voice: "Custodian of oral memory", turns_spoken: 0 },
  { id: "v2-linguist-access", short_id: "v2", name: "Oumar", role: "MALI13 Linguist", role_key: "linguist", provider: "adaption", model_id: "gemma-4-31b-it", home_hub: "radio_school", current_hub: "radio_school", x: 0.5, z: 10.5, color: "#1e5c3a", voice: "MALI13 speech & orthography advocate", turns_spoken: 0 },
  { id: "v3-market-trader", short_id: "v3", name: "Aminata", role: "Market Sugu Trader", role_key: "trader", provider: "openrouter_free", model_id: "baidu/ernie-5.5-flash-preview:free", home_hub: "market_sugu", current_hub: "market_sugu", x: 9.5, z: 3.5, color: "#8c1d24", voice: "Pragmatic merchant", turns_spoken: 0 },
  { id: "v4-agro-pastoral", short_id: "v4", name: "Ibrahim", role: "Agro-Pastoralist", role_key: "pastoralist", provider: "nvidia", model_id: "nvidia/nemotron-3.5-bolt-e4b", home_hub: "millet_pastoral", current_hub: "millet_pastoral", x: -10.5, z: 6.5, color: "#6b5a2b", voice: "Dryland farmer & herder", turns_spoken: 0 },
  { id: "v5-radio-educator", short_id: "v5", name: "Mariam", role: "Radio Educator", role_key: "educator", provider: "adaption", model_id: "qwen3.8-27b", home_hub: "radio_school", current_hub: "radio_school", x: 1.8, z: 10.8, color: "#2d6b5e", voice: "Rural radio pedagogue", turns_spoken: 0 },
  { id: "v6-civic-journalist", short_id: "v6", name: "Seydou", role: "Civic Journalist", role_key: "journalist", provider: "openrouter_free", model_id: "recursive/flint-v1.0:free", home_hub: "bamako_palaver", current_hub: "bamako_palaver", x: 1.4, z: 0.9, color: "#4f4941", voice: "Fact-checking reporter", turns_spoken: 0 },
  { id: "v7-compute-economist", short_id: "v7", name: "Boubacar", role: "Compute Economist", role_key: "economist", provider: "nvidia", model_id: "stepfun-ai/step-5-preview", home_hub: "compute_forge", current_hub: "compute_forge", x: 10.0, z: -6.5, color: "#2b4d66", voice: "Energy & unit-cost analyst", turns_spoken: 0 },
  { id: "v8-governance-jurist", short_id: "v8", name: "Fatoumata", role: "Governance Jurist", role_key: "jurist", provider: "adaption", model_id: "glm-5.3-flash", home_hub: "toguna_ethics", current_hub: "toguna_ethics", x: -1.0, z: -9.5, color: "#5c2f4a", voice: "Constitutional & data-rights jurist", turns_spoken: 0 },
  { id: "v9-supervl-arbiter", short_id: "v9", name: "Super-VL 120B Arbiter", role: "Council Adjudicator", role_key: "arbiter", provider: "nvidia", model_id: "nvidia/nemotron-3.5-super-vl-120b-a12b", home_hub: "toguna_ethics", current_hub: "toguna_ethics", x: 0.5, z: -9.5, color: "#8c1d24", voice: "Evidence & impact adjudicator", turns_spoken: 0 },
];

const IMPACT_AXES = [
  { id: "linguistic_equity", label: "Linguistic Equity", baseline: 42 },
  { id: "offline_accessibility", label: "Offline Accessibility", baseline: 38 },
  { id: "economic_agency", label: "Economic Agency", baseline: 45 },
  { id: "data_sovereignty", label: "Data Sovereignty", baseline: 34 },
  { id: "information_safety", label: "Information Safety", baseline: 40 },
];

function humanizeKey(raw) {
  const s = String(raw || "");
  if (s === "openrouter_free") return "OpenRouter :free";
  if (s === "nvidia") return "NVIDIA Build";
  if (s === "adaption") return "Adaption Labs";
  return s.replaceAll("_", " ").replace(/\b\w/g, (ch) => ch.toUpperCase());
}

function esc(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function getWorldPalette() {
  const isEvening = document.documentElement.getAttribute("data-theme") === "evening";
  return isEvening
    ? {
        sky: 0x1b1615,
        fog: 0x1e1715,
        ground: 0x3b2e23,
        road: 0x4b3c2d,
        banco: 0x875438,
        thatch: 0x735b32,
        water: 0x1e4054,
        sunColor: 0xffb36b,
        sunInt: 0.72,
        hemiSky: 0x625066,
        hemiGround: 0x2a1f16,
        hemiInt: 0.68,
        lanternInt: 1.5,
      }
    : {
        sky: 0xf4ebd7,
        fog: 0xf1e5cb,
        ground: 0xd9be8c,
        road: 0xc29e68,
        banco: 0xc67c4e,
        thatch: 0xb9934c,
        water: 0x3a7c96,
        sunColor: 0xfff1cf,
        sunInt: 1.15,
        hemiSky: 0xfff8e6,
        hemiGround: 0x8c6b43,
        hemiInt: 0.92,
        lanternInt: 0.25,
      };
}

function buildArticulatedVillager(THREE, agent) {
  const group = new THREE.Group();
  const robeHex = parseInt(String(agent.color || "#8a5a18").replace("#", ""), 16) || 0x8a5a18;
  const robeMat = new THREE.MeshStandardMaterial({ color: robeHex, roughness: 0.78 });
  const skinMat = new THREE.MeshStandardMaterial({ color: 0x4b2c1a, roughness: 0.72 });
  const isCoord = agent.role_key === "coordinator";
  const isArbiter = agent.role_key === "arbiter";
  const accentMat = new THREE.MeshStandardMaterial({
    color: isCoord ? 0xd9a441 : isArbiter ? 0xf5ecd8 : 0xe8ddc2,
    roughness: 0.65,
  });

  const legGeo = new THREE.CylinderGeometry(0.08, 0.07, 0.56, 8);
  const leftLegPivot = new THREE.Group();
  leftLegPivot.position.set(-0.13, 0.56, 0);
  const leftLegMesh = new THREE.Mesh(legGeo, accentMat);
  leftLegMesh.position.y = -0.28;
  leftLegPivot.add(leftLegMesh);

  const rightLegPivot = new THREE.Group();
  rightLegPivot.position.set(0.13, 0.56, 0);
  const rightLegMesh = new THREE.Mesh(legGeo, accentMat);
  rightLegMesh.position.y = -0.28;
  rightLegPivot.add(rightLegMesh);

  const scaleMod = isCoord ? 1.13 : isArbiter ? 1.12 : 1.0;
  const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.34, 0.86, 10), robeMat);
  torso.position.y = 0.95;
  torso.castShadow = true;

  const sash = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.25, 0.14, 10), accentMat);
  sash.position.y = 1.29;

  const armGeo = new THREE.CylinderGeometry(0.065, 0.055, 0.56, 8);
  const leftArmPivot = new THREE.Group();
  leftArmPivot.position.set(-0.31, 1.3, 0);
  const leftArmMesh = new THREE.Mesh(armGeo, robeMat);
  leftArmMesh.position.y = -0.24;
  leftArmPivot.add(leftArmMesh);

  const rightArmPivot = new THREE.Group();
  rightArmPivot.position.set(0.31, 1.3, 0);
  const rightArmMesh = new THREE.Mesh(armGeo, robeMat);
  rightArmMesh.position.y = -0.24;
  rightArmPivot.add(rightArmMesh);

  const head = new THREE.Mesh(new THREE.SphereGeometry(0.2, 12, 10), skinMat);
  head.position.y = 1.56;
  head.castShadow = true;

  const hatGeo = isArbiter
    ? new THREE.CylinderGeometry(0.21, 0.21, 0.15, 12)
    : new THREE.CylinderGeometry(0.18, 0.21, 0.12, 10);
  const hat = new THREE.Mesh(hatGeo, accentMat);
  hat.position.y = 1.72;

  group.add(leftLegPivot, rightLegPivot, torso, sash, leftArmPivot, rightArmPivot, head, hat);

  if (isCoord || isArbiter) {
    const staff = new THREE.Mesh(
      new THREE.CylinderGeometry(0.03, 0.025, 1.75, 6),
      new THREE.MeshStandardMaterial({ color: isCoord ? 0xcfa144 : 0x8c1d24, roughness: 0.45 })
    );
    staff.position.set(0.05, -0.1, 0.14);
    rightArmPivot.add(staff);
  }

  const ring = new THREE.Mesh(
    new THREE.RingGeometry(0.38, 0.48, 20),
    new THREE.MeshBasicMaterial({ color: robeHex, side: THREE.DoubleSide, transparent: true, opacity: 0.72 })
  );
  ring.rotation.x = -Math.PI / 2;
  ring.position.y = 0.03;
  group.add(ring);

  group.scale.setScalar(scaleMod);
  group.userData = {
    agentId: agent.id,
    leftLegPivot,
    rightLegPivot,
    leftArmPivot,
    rightArmPivot,
    ring,
    walkPhase: Math.random() * 6.28,
    talkingUntil: 0,
    pathQueue: [],
  };
  group.position.set(Number(agent.x || 0), 0, Number(agent.z || 0));
  return group;
}

class MaliAiVillageWorld {
  constructor(mountEl, opts = {}) {
    this.root = mountEl;
    this.dataPrefix = (opts.dataPrefix || "../../data").replace(/\/$/, "");
    this.liveOrigin = (opts.liveOrigin || "").replace(/\/$/, "");
    this.fullscreen = Boolean(opts.fullscreen);

    this.state = null;
    this.report = null;
    this.hubMap = new Map(DEFAULT_HUBS.map((h) => [h.id, h]));
    this.selectedEpisode = 0; // 0 = all/latest
    this.selectedAgentId = "v0-coordinator";
    this.activeTab = "transcript";
    this.camPreset = "overview";

    this.events = [];
    this.cursor = 0;
    this.playing = true;
    this.speed = 1.6;
    this._stepAcc = 0;

    this.liveConnected = false;
    this.runningLiveJob = false;
    this.cancelLiveRun = false;
    this.sse = null;

    this.THREE = null;
    this.agentNodes = new Map();
    this.arcLines = [];
    this.projectiles = [];
    this.pulseRings = [];
    this.lanternLights = [];
    this.floatingBubbles = []; // { agentId, text, until }
    this.lastBubble = "Loading static Mali AI Social Impact Village snapshot...";

    this._mountDom();
    this._init();
  }

  _mountDom() {
    this.root.innerHTML = `
      <div class="v2v-telemetry-bar" id="v2vTelemetryBar">
        <div class="v2v-progress-box">
          <div class="v2v-progress-head">
            <span id="v2vRunHeadline">Sahelian Village Council</span>
            <span id="v2vEpProgressTxt">Episode 0 / 10</span>
          </div>
          <div class="v2v-progress-track">
            <div class="v2v-progress-fill" id="v2vEpProgressBar" style="width:0%"></div>
          </div>
        </div>
        <div class="v2v-stat-card"><div class="v2v-stat-lbl">Overall Impact Index</div><div class="v2v-stat-val" id="v2vStatIndex">--</div></div>
        <div class="v2v-stat-card"><div class="v2v-stat-lbl">Exchanges Logged</div><div class="v2v-stat-val" id="v2vStatExchanges">0</div></div>
        <div class="v2v-stat-card"><div class="v2v-stat-lbl">Hubs &amp; Villagers</div><div class="v2v-stat-val" id="v2vStatCast">7 hubs &bull; 10 agents</div></div>
        <div class="v2v-stat-card"><div class="v2v-stat-lbl">Provider Policy</div><div class="v2v-stat-val" id="v2vStatPolicy">0 Vertex / 0 Gemini</div></div>
      </div>

      <div class="v2v-scorecard-grid" id="v2vScorecardGrid"></div>

      <div class="v2v-ep-ribbon" id="v2vEpRibbon">
        <strong>10 EPISODES:</strong>
        <span style="color:var(--ink-muted)">Loading episode catalog...</span>
      </div>

      <div class="v2v-main-grid ${this.fullscreen ? "fullscreen" : ""}">
        <div class="v2v-toolbar">
          <div class="v2v-toolbar-group">
            <button type="button" id="v2vPlayBtn">Pause</button>
            <button type="button" id="v2vReplayBtn">Replay</button>
            <select id="v2vSpeedSel" aria-label="Playback speed">
              <option value="0.9">Slow (0.9x)</option>
              <option value="1.6" selected>Normal (1.6x)</option>
              <option value="3.2">Fast (3.2x)</option>
            </select>
            <select id="v2vCamSel" aria-label="Camera preset">
              <option value="overview">View: Full Village (7 Hubs)</option>
              <option value="bamako_palaver">Hub: Bamako Palaver</option>
              <option value="griot_archive">Hub: Griot Archive</option>
              <option value="market_sugu">Hub: Market Sugu</option>
              <option value="millet_pastoral">Hub: Millet &amp; Pastoral</option>
              <option value="radio_school">Hub: Radio School</option>
              <option value="compute_forge">Hub: Compute Forge</option>
              <option value="toguna_ethics">Hub: Toguna Ethics</option>
              <option value="follow">Follow Selected Villager</option>
            </select>
          </div>
          <div class="v2v-toolbar-group">
            <button type="button" id="v2vConnectLiveBtn">Connect Vercel Live</button>
            <button type="button" id="v2vRunNextBtn">Run Next Episode (Vercel)</button>
            <button type="button" class="primary-run-btn" id="v2vRun10Btn">Run 10 Episodes Live (Vercel)</button>
          </div>
        </div>

        <div class="v2v-stepper-banner" id="v2vStepperBanner">
          <span id="v2vModeStatus">Static-First Replay (<code>vol2_ed2.json</code> &bull; 0 remote requests)</span>
          <span id="v2vStepperProgress">Ready</span>
        </div>

        <div class="v2v-stage-col">
          <div class="v2v-stage-box" id="v2vStageBox">
            <canvas id="v2vCanvas"></canvas>
            <div class="v2v-labels-layer" id="v2vLabelsLayer"></div>
            <div class="v2v-speech-bubble" id="v2vSpeechBubble">Loading Mali AI Social Impact Village...</div>
          </div>

          <div class="v2v-scrub-row">
            <span>Transcript Scrubber:</span>
            <input type="range" id="v2vScrub" min="0" max="0" value="0" />
            <span id="v2vCursorTxt">0 / 0</span>
          </div>
        </div>

        <aside class="v2v-side-panel">
          <div class="v2v-tabs">
            <button type="button" class="v2v-tab-btn active" data-tab="transcript">Transcript Ledger</button>
            <button type="button" class="v2v-tab-btn" data-tab="verdicts">Episode Verdicts</button>
            <button type="button" class="v2v-tab-btn" data-tab="cast">10-Agent Cast</button>
          </div>
          <div class="v2v-tab-body" id="v2vTabBody">Loading exchanges...</div>
        </aside>
      </div>

      <section class="v2v-report-panel" id="v2vReportPanel">
        <div class="v2v-report-head">
          <div class="v2v-report-title-wrap">
            <h3 id="v2vReportTitle">Comprehensive Post-Run Report</h3>
          </div>
          <div class="v2v-report-actions">
            <button type="button" id="v2vDownloadMdBtn">Download Report (.md)</button>
            <button type="button" id="v2vDownloadJsonBtn">Download Report (.json)</button>
          </div>
        </div>
        <div id="v2vReportBody">Awaiting comprehensive report data from <code>vol2_ed2.json</code> or Vercel live run...</div>
      </section>
    `;

    this.$stageBox = this.root.querySelector("#v2vStageBox");
    this.$canvas = this.root.querySelector("#v2vCanvas");
    this.$labelsLayer = this.root.querySelector("#v2vLabelsLayer");
    this.$bubble = this.root.querySelector("#v2vSpeechBubble");
    this.$tabBody = this.root.querySelector("#v2vTabBody");
    this.$scrub = this.root.querySelector("#v2vScrub");
    this.$cursorTxt = this.root.querySelector("#v2vCursorTxt");
    this.$playBtn = this.root.querySelector("#v2vPlayBtn");
    this.$replayBtn = this.root.querySelector("#v2vReplayBtn");
    this.$speedSel = this.root.querySelector("#v2vSpeedSel");
    this.$camSel = this.root.querySelector("#v2vCamSel");
    this.$connectLiveBtn = this.root.querySelector("#v2vConnectLiveBtn");
    this.$runNextBtn = this.root.querySelector("#v2vRunNextBtn");
    this.$run10Btn = this.root.querySelector("#v2vRun10Btn");
    this.$stepperBanner = this.root.querySelector("#v2vStepperBanner");
    this.$modeStatus = this.root.querySelector("#v2vModeStatus");
    this.$stepperProgress = this.root.querySelector("#v2vStepperProgress");
    this.$epRibbon = this.root.querySelector("#v2vEpRibbon");
    this.$scorecardGrid = this.root.querySelector("#v2vScorecardGrid");
    this.$reportBody = this.root.querySelector("#v2vReportBody");
    this.$reportTitle = this.root.querySelector("#v2vReportTitle");

    this.$playBtn.addEventListener("click", () => {
      this.playing = !this.playing;
      this.$playBtn.textContent = this.playing ? "Pause" : "Play";
    });
    this.$replayBtn.addEventListener("click", () => {
      this.seekTo(0);
      this.playing = true;
      this.$playBtn.textContent = "Pause";
    });
    this.$speedSel.addEventListener("change", () => {
      this.speed = Number(this.$speedSel.value) || 1.6;
    });
    this.$camSel.addEventListener("change", () => {
      this.camPreset = this.$camSel.value;
      this._applyCameraPreset();
    });
    this.$scrub.addEventListener("input", () => {
      this.playing = false;
      this.$playBtn.textContent = "Play";
      this.seekTo(Number(this.$scrub.value));
    });
    this.$connectLiveBtn.addEventListener("click", () => {
      if (this.liveConnected) this._disconnectLive();
      else this._connectVercelLive();
    });
    this.$runNextBtn.addEventListener("click", () => this._runNextEpisodeVercel());
    this.$run10Btn.addEventListener("click", () => {
      if (this.runningLiveJob) {
        this.cancelLiveRun = true;
      } else {
        this._run10EpisodesVercel();
      }
    });
    this.root.querySelector("#v2vDownloadMdBtn").addEventListener("click", () => this._downloadReport("md"));
    this.root.querySelector("#v2vDownloadJsonBtn").addEventListener("click", () => this._downloadReport("json"));

    this.root.querySelectorAll(".v2v-tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.root.querySelectorAll(".v2v-tab-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        this.activeTab = btn.getAttribute("data-tab") || "transcript";
        this._renderSideTab();
      });
    });
  }

  async _init() {
    await this._initThreeScene();
    await this._loadStaticReplay();
    this._bindThemeObserver();
    this._bindCanvasClick();
    if (new URLSearchParams(window.location.search).get("live") === "1" && this.liveOrigin) {
      await this._connectVercelLive();
    }
    this._lastFrame = performance.now();
    this._animate();
  }

  async _initThreeScene() {
    try {
      const THREE = await import("https://esm.sh/three@0.170.0");
      const { OrbitControls } = await import("https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js");
      this.THREE = THREE;
      const pal = getWorldPalette();

      const renderer = new THREE.WebGLRenderer({ canvas: this.$canvas, antialias: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(this.$stageBox.clientWidth, this.$stageBox.clientHeight, false);
      renderer.shadowMap.enabled = true;

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(pal.sky);
      scene.fog = new THREE.FogExp2(pal.fog, 0.014);

      const camera = new THREE.PerspectiveCamera(
        44,
        Math.max(1, this.$stageBox.clientWidth) / Math.max(1, this.$stageBox.clientHeight),
        0.1,
        160
      );
      camera.position.set(15.5, 22.5, 24.5);

      const controls = new OrbitControls(camera, this.$canvas);
      controls.enableDamping = true;
      controls.target.set(0, 0.5, 0.4);
      controls.maxPolarAngle = Math.PI / 2.1;
      controls.minDistance = 8;
      controls.maxDistance = 52;
      controls.update();

      const hemi = new THREE.HemisphereLight(pal.hemiSky, pal.hemiGround, pal.hemiInt);
      const sun = new THREE.DirectionalLight(pal.sunColor, pal.sunInt);
      sun.position.set(18, 28, 14);
      sun.castShadow = true;
      sun.shadow.mapSize.set(1024, 1024);
      sun.shadow.camera.left = -24;
      sun.shadow.camera.right = 24;
      sun.shadow.camera.top = 24;
      sun.shadow.camera.bottom = -24;
      scene.add(hemi, sun);

      this.renderer = renderer;
      this.scene = scene;
      this.camera = camera;
      this.controls = controls;
      this.hemiLight = hemi;
      this.sunLight = sun;

      this._buildSahelian7HubVillage(scene, pal);

      window.addEventListener("resize", () => {
        const w = this.$stageBox.clientWidth;
        const h = this.$stageBox.clientHeight;
        if (!w || !h) return;
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h, false);
      });
    } catch (err) {
      console.warn("Three.js WebGL unavailable:", err);
      this.THREE = null;
    }
  }

  _buildSahelian7HubVillage(scene, pal) {
    const THREE = this.THREE;
    this.groundMat = new THREE.MeshStandardMaterial({ color: pal.ground, roughness: 0.96 });
    const ground = new THREE.Mesh(new THREE.CircleGeometry(36, 48), this.groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);

    this.roadMat = new THREE.MeshStandardMaterial({ color: pal.road, roughness: 0.94 });
    const roadPairs = [
      ["bamako_palaver", "griot_archive"],
      ["bamako_palaver", "market_sugu"],
      ["bamako_palaver", "millet_pastoral"],
      ["bamako_palaver", "radio_school"],
      ["bamako_palaver", "compute_forge"],
      ["bamako_palaver", "toguna_ethics"],
      ["griot_archive", "toguna_ethics"],
      ["compute_forge", "toguna_ethics"],
      ["market_sugu", "radio_school"],
      ["millet_pastoral", "radio_school"],
    ];
    for (const [a, b] of roadPairs) {
      const ha = this.hubMap.get(a);
      const hb = this.hubMap.get(b);
      if (!ha || !hb) continue;
      const dx = hb.x - ha.x;
      const dz = hb.z - ha.z;
      const len = Math.hypot(dx, dz);
      const pathMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.35, len), this.roadMat);
      pathMesh.rotation.x = -Math.PI / 2;
      pathMesh.rotation.z = -Math.atan2(dx, dz);
      pathMesh.position.set((ha.x + hb.x) / 2, 0.015, (ha.z + hb.z) / 2);
      pathMesh.receiveShadow = true;
      scene.add(pathMesh);
    }

    this.bancoMat = new THREE.MeshStandardMaterial({ color: pal.banco, roughness: 0.88 });
    this.thatchMat = new THREE.MeshStandardMaterial({ color: pal.thatch, roughness: 0.92 });
    const woodMat = new THREE.MeshStandardMaterial({ color: 0x5c3c20, roughness: 0.85 });
    const leafMat = new THREE.MeshStandardMaterial({ color: 0x3b6e3c, roughness: 0.85 });

    // Landmark Baobab near Bamako Palaver (-3.4, 2.8)
    const baobab = new THREE.Group();
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 1.25, 3.6, 12), woodMat);
    trunk.position.y = 1.8;
    trunk.castShadow = true;
    baobab.add(trunk);
    for (const [cx, cy, cz, r] of [
      [0, 4.1, 0, 2.1],
      [-1.3, 3.6, 0.7, 1.3],
      [1.4, 3.7, -0.6, 1.4],
    ]) {
      const crown = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 10), leafMat);
      crown.scale.set(1.15, 0.72, 1.15);
      crown.position.set(cx, cy, cz);
      crown.castShadow = true;
      baobab.add(crown);
    }
    baobab.position.set(-3.6, 0, 2.6);
    scene.add(baobab);

    // 1. Bamako Palaver (0, 0)
    const palaver = new THREE.Group();
    const pPlinth = new THREE.Mesh(new THREE.CylinderGeometry(3.1, 3.3, 0.22, 16), this.roadMat);
    pPlinth.position.y = 0.11;
    pPlinth.receiveShadow = true;
    const pTable = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.0, 0.5, 14), woodMat);
    pTable.position.y = 0.46;
    palaver.add(pPlinth, pTable);
    for (let i = 0; i < 6; i++) {
      const ang = (i / 6) * Math.PI * 2;
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.12, 2.1, 8), woodMat);
      post.position.set(Math.cos(ang) * 2.4, 1.1, Math.sin(ang) * 2.4);
      palaver.add(post);
    }
    const pRoof = new THREE.Mesh(new THREE.ConeGeometry(3.2, 1.1, 16), this.thatchMat);
    pRoof.position.y = 2.65;
    pRoof.castShadow = true;
    palaver.add(pRoof);
    scene.add(palaver);

    // 2. Toguna Ethics (-1, -9.5)
    const toguna = new THREE.Group();
    const tPlinth = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.4, 0.25, 16), this.roadMat);
    tPlinth.position.y = 0.12;
    toguna.add(tPlinth);
    for (let i = 0; i < 8; i++) {
      const ang = (i / 8) * Math.PI * 2;
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.14, 1.9, 8), woodMat);
      post.position.set(Math.cos(ang) * 2.5, 1.05, Math.sin(ang) * 2.5);
      toguna.add(post);
    }
    const tRoof = new THREE.Mesh(new THREE.CylinderGeometry(3.35, 3.45, 0.65, 16), this.thatchMat);
    tRoof.position.y = 2.25;
    const tBanner = new THREE.Mesh(
      new THREE.PlaneGeometry(1.1, 0.6),
      new THREE.MeshStandardMaterial({ color: 0x8c1d24, side: THREE.DoubleSide })
    );
    tBanner.position.set(0, 1.9, 2.65);
    const tLight = new THREE.PointLight(0xffaa55, pal.lanternInt, 12);
    tLight.position.set(0, 1.8, 0);
    this.lanternLights.push(tLight);
    toguna.add(tRoof, tBanner, tLight);
    toguna.position.set(-1.0, 0, -9.5);
    scene.add(toguna);

    // 3. Griot Archive (-9.5, -4.5)
    const griot = new THREE.Group();
    const gHall = new THREE.Mesh(new THREE.BoxGeometry(2.9, 2.1, 2.5), this.bancoMat);
    gHall.position.y = 1.05;
    gHall.castShadow = true;
    const gCap = new THREE.Mesh(new THREE.ConeGeometry(1.4, 1.0, 10), this.thatchMat);
    gCap.position.set(1.9, 1.8, 0.4);
    const gGran = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.72, 1.35, 10), this.bancoMat);
    gGran.position.set(1.9, 0.67, 0.4);
    const gLight = new THREE.PointLight(0xff9944, pal.lanternInt, 10);
    gLight.position.set(0, 1.8, 1.4);
    this.lanternLights.push(gLight);
    griot.add(gHall, gGran, gCap, gLight);
    griot.position.set(-9.5, 0, -4.5);
    scene.add(griot);

    // 4. Market Sugu (9.5, 3.5)
    const canopyColors = [0x1b4d6e, 0x8c1d24, 0x9a6314];
    [
      [8.2, 2.3, 0],
      [10.8, 2.7, 1],
      [9.4, 5.2, 2],
    ].forEach(([sx, sz, ci]) => {
      const stall = new THREE.Group();
      for (const [px, pz] of [[-0.85, -0.65], [0.85, -0.65], [-0.85, 0.65], [0.85, 0.65]]) {
        const p = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1.6, 6), woodMat);
        p.position.set(px, 0.8, pz);
        stall.add(p);
      }
      const tarp = new THREE.Mesh(
        new THREE.BoxGeometry(2.0, 0.08, 1.6),
        new THREE.MeshStandardMaterial({ color: canopyColors[ci], roughness: 0.75 })
      );
      tarp.position.y = 1.6;
      tarp.castShadow = true;
      stall.add(tarp);
      stall.position.set(sx, 0, sz);
      scene.add(stall);
    });

    // 5. Millet & Pastoral (-10.5, 6.5)
    const stalkMat = new THREE.MeshStandardMaterial({ color: 0x7c8f3c, roughness: 0.9 });
    for (let gx = -13.5; gx <= -8.0; gx += 1.05) {
      for (let gz = 4.2; gz <= 8.8; gz += 1.05) {
        const stalk = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 1.0, 5), stalkMat);
        stalk.position.set(gx, 0.5, gz);
        scene.add(stalk);
      }
    }
    const barn = new THREE.Mesh(new THREE.CylinderGeometry(0.8, 0.9, 1.4, 10), this.bancoMat);
    barn.position.set(-12.2, 0.7, 6.2);
    const barnCap = new THREE.Mesh(new THREE.ConeGeometry(1.05, 0.85, 10), this.thatchMat);
    barnCap.position.set(-12.2, 1.82, 6.2);
    scene.add(barn, barnCap);

    // 6. Radio School (0.5, 10.5)
    const radio = new THREE.Group();
    const school = new THREE.Mesh(new THREE.BoxGeometry(3.0, 1.95, 2.2), this.bancoMat);
    school.position.y = 0.97;
    school.castShadow = true;
    const mast = new THREE.Mesh(
      new THREE.CylinderGeometry(0.06, 0.09, 4.4, 8),
      new THREE.MeshStandardMaterial({ color: 0x4f4941, metalness: 0.4, roughness: 0.5 })
    );
    mast.position.set(1.75, 2.2, 0);
    const dish = new THREE.Mesh(
      new THREE.TorusGeometry(0.32, 0.05, 6, 12),
      new THREE.MeshStandardMaterial({ color: 0x1b4d6e })
    );
    dish.position.set(1.75, 4.25, 0);
    radio.add(school, mast, dish);
    radio.position.set(0.5, 0, 10.5);
    scene.add(radio);

    // 7. Compute Forge (10.0, -6.5)
    const forge = new THREE.Group();
    const kiln = new THREE.Mesh(new THREE.BoxGeometry(2.4, 1.6, 2.1), this.bancoMat);
    kiln.position.y = 0.8;
    kiln.castShadow = true;
    const panel = new THREE.Mesh(
      new THREE.BoxGeometry(2.1, 0.08, 1.3),
      new THREE.MeshStandardMaterial({ color: 0x173c58, roughness: 0.35, metalness: 0.4 })
    );
    panel.position.set(0, 1.95, 0);
    panel.rotation.x = 0.35;
    const ember = new THREE.PointLight(0xff6b2b, 1.15, 9);
    ember.position.set(0, 1.1, 1.2);
    this.lanternLights.push(ember);
    forge.add(kiln, panel, ember);
    forge.position.set(10.0, 0, -6.5);
    scene.add(forge);

    // Niger River strip along southern edge
    this.waterMat = new THREE.MeshStandardMaterial({ color: pal.water, roughness: 0.22, metalness: 0.15 });
    const river = new THREE.Mesh(new THREE.PlaneGeometry(66, 5.5), this.waterMat);
    river.rotation.x = -Math.PI / 2;
    river.position.set(0, 0.04, 17.8);
    scene.add(river);
  }

  _bindThemeObserver() {
    const obs = new MutationObserver(() => {
      if (!this.THREE || !this.scene) return;
      const pal = getWorldPalette();
      this.scene.background = new this.THREE.Color(pal.sky);
      this.scene.fog.color = new this.THREE.Color(pal.fog);
      if (this.groundMat) this.groundMat.color.setHex(pal.ground);
      if (this.roadMat) this.roadMat.color.setHex(pal.road);
      if (this.bancoMat) this.bancoMat.color.setHex(pal.banco);
      if (this.thatchMat) this.thatchMat.color.setHex(pal.thatch);
      if (this.waterMat) this.waterMat.color.setHex(pal.water);
      if (this.sunLight) {
        this.sunLight.color.setHex(pal.sunColor);
        this.sunLight.intensity = pal.sunInt;
      }
      if (this.hemiLight) {
        this.hemiLight.color.setHex(pal.hemiSky);
        this.hemiLight.groundColor.setHex(pal.hemiGround);
        this.hemiLight.intensity = pal.hemiInt;
      }
      this.lanternLights.forEach((lt) => {
        lt.intensity = pal.lanternInt;
      });
    });
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  }

  _bindCanvasClick() {
    this.$canvas.addEventListener("click", (evt) => {
      if (!this.THREE || !this.camera) return;
      const rect = this.$canvas.getBoundingClientRect();
      const ndc = new this.THREE.Vector2(
        ((evt.clientX - rect.left) / rect.width) * 2 - 1,
        -((evt.clientY - rect.top) / rect.height) * 2 + 1
      );
      const ray = new this.THREE.Raycaster();
      ray.setFromCamera(ndc, this.camera);
      const hits = ray.intersectObjects(Array.from(this.agentNodes.values()), true);
      if (hits.length > 0) {
        let cur = hits[0].object;
        while (cur && !cur.userData?.agentId) cur = cur.parent;
        if (cur?.userData?.agentId) {
          this.selectAgent(cur.userData.agentId);
        }
      }
    });
  }

  selectAgent(agentId) {
    this.selectedAgentId = agentId;
    if (this.camPreset === "follow") this._applyCameraPreset();
    this._renderSideTab();
  }

  _applyCameraPreset() {
    if (!this.camera || !this.controls) return;
    if (this.camPreset === "follow") {
      const node = this.agentNodes.get(this.selectedAgentId);
      if (node) {
        this.controls.target.set(node.position.x, 1.1, node.position.z);
        this.camera.position.set(node.position.x + 6.5, 6.2, node.position.z + 7.5);
      }
    } else if (this.hubMap.has(this.camPreset)) {
      const h = this.hubMap.get(this.camPreset);
      this.controls.target.set(h.x, 1.0, h.z);
      this.camera.position.set(h.x + 6.5, 7.2, h.z + 8.5);
    } else {
      this.camera.position.set(15.5, 22.5, 24.5);
      this.controls.target.set(0, 0.5, 0.4);
    }
    this.controls.update();
  }

  async _loadStaticReplay() {
    try {
      const res = await fetch(`${this.dataPrefix}/vol2_ed2.json`, { cache: "no-store" });
      if (res.ok) {
        const data = await res.json();
        this._applyState(data, "Static-First Replay (vol2_ed2.json · 0 remote requests)");
        return;
      }
      this._applyFallbackSeed(`Awaiting ${this.dataPrefix}/vol2_ed2.json (HTTP ${res.status})`);
    } catch (err) {
      this._applyFallbackSeed(`Awaiting ${this.dataPrefix}/vol2_ed2.json (${err.message})`);
    }
  }

  _applyFallbackSeed(reason) {
    this.state = {
      edition_id: "vol-02-no-02",
      vol_issue: "VOL. II · NO. 2",
      status: "ready",
      episode: 0,
      total_episodes: 10,
      completed: false,
      hubs: DEFAULT_HUBS,
      agents: DEFAULT_AGENTS,
      episodes_catalog: [],
      impact_scores: Object.fromEntries(IMPACT_AXES.map((a) => [a.id, a.baseline])),
      impact_dimensions: IMPACT_AXES.map((a) => ({ ...a, score: a.baseline, delta: 0 })),
      exchange_edges: [],
      recent_exchanges: [],
      episode_summaries: [],
      comprehensive_report: null,
    };
    this.$modeStatus.textContent = reason;
    this._syncAgentsFromState(this.state);
    this._renderAllPanels();
  }

  _applyState(data, modeMsg = null) {
    if (!data || typeof data !== "object") return;
    this.state = data;
    const ep = Number(data.episode ?? 0);
    const totalEp = Number(data.total_episodes ?? 10);
    if (data.comprehensive_report) {
      this.report = data.comprehensive_report;
    } else if (!data.completed && ep < totalEp) {
      this.report = null;
    }
    if (Array.isArray(data.hubs) && data.hubs.length) {
      this.hubMap = new Map(data.hubs.map((h) => [h.id, h]));
    }
    this._syncAgentsFromState(data);
    this._syncExchangeArcs(data);

    const allExchanges = Array.isArray(data.recent_exchanges) ? data.recent_exchanges : [];
    this.events = this.selectedEpisode > 0
      ? allExchanges.filter((e) => Number(e.episode) === this.selectedEpisode)
      : allExchanges.slice();
    this.$scrub.max = String(this.events.length);

    if (modeMsg) {
      this.$modeStatus.textContent = modeMsg;
    }
    this._renderAllPanels();
    this.seekTo(this.events.length > 0 ? this.events.length : 0);
  }

  _syncAgentsFromState(st) {
    const agents = (st.agents && st.agents.length) ? st.agents : DEFAULT_AGENTS;
    if (this.agentNodes.size === 0 && this.THREE && this.scene) {
      const perHub = {};
      for (const ag of agents) {
        const h = ag.current_hub || ag.home_hub || "bamako_palaver";
        perHub[h] = perHub[h] || [];
        perHub[h].push(ag);
      }
      for (const [hid, grp] of Object.entries(perHub)) {
        const base = this.hubMap.get(hid) || { x: 0, z: 0 };
        grp.forEach((ag, idx) => {
          const ang = (idx / Math.max(1, grp.length)) * Math.PI * 2;
          const rad = grp.length > 1 ? 1.25 : 0.25;
          const px = ag.x != null ? Number(ag.x) : base.x + Math.cos(ang) * rad;
          const pz = ag.z != null ? Number(ag.z) : base.z + Math.sin(ang) * rad;
          const node = buildArticulatedVillager(this.THREE, { ...ag, x: px, z: pz });
          this.scene.add(node);
          this.agentNodes.set(ag.id, node);
        });
      }
    } else {
      const perHub = {};
      for (const ag of agents) {
        const h = ag.current_hub || ag.home_hub || "bamako_palaver";
        perHub[h] = perHub[h] || [];
        perHub[h].push(ag);
      }
      for (const [hid, grp] of Object.entries(perHub)) {
        const base = this.hubMap.get(hid) || { x: 0, z: 0 };
        grp.forEach((ag, idx) => {
          const node = this.agentNodes.get(ag.id);
          if (!node) return;
          const ang = (idx / Math.max(1, grp.length)) * Math.PI * 2;
          const rad = grp.length > 1 ? 1.25 : 0.25;
          const tx = ag.x != null ? Number(ag.x) : base.x + Math.cos(ang) * rad;
          const tz = ag.z != null ? Number(ag.z) : base.z + Math.sin(ang) * rad;
          if (Math.hypot(tx - node.position.x, tz - node.position.z) > 0.3) {
            node.userData.pathQueue = [{ x: tx, z: tz }];
          }
        });
      }
    }
    if (!agents.some((a) => a.id === this.selectedAgentId) && agents[0]) {
      this.selectedAgentId = agents[0].id;
    }
  }

  _syncExchangeArcs(st) {
    if (!this.THREE || !this.scene) return;
    while (this.arcLines.length > 0) {
      const line = this.arcLines.pop();
      this.scene.remove(line);
    }
    const edges = (st.exchange_edges || []).filter(
      (e) => this.selectedEpisode === 0 || Number(e.episode) === this.selectedEpisode
    );
    const recentEdges = edges.slice(-16);
    for (const ed of recentEdges) {
      const fromNode = this.agentNodes.get(ed.from_agent);
      const toNode = this.agentNodes.get(ed.to_agent);
      const src = fromNode
        ? { x: fromNode.position.x, z: fromNode.position.z }
        : this.hubMap.get(ed.from_hub) || { x: 0, z: 0 };
      const dst = toNode
        ? { x: toNode.position.x, z: toNode.position.z }
        : this.hubMap.get(ed.to_hub) || { x: 0, z: 0 };
      if (Math.hypot(dst.x - src.x, dst.z - src.z) < 0.2) continue;

      const midX = (src.x + dst.x) / 2;
      const midZ = (src.z + dst.z) / 2;
      const curve = new this.THREE.QuadraticBezierCurve3(
        new this.THREE.Vector3(src.x, 1.35, src.z),
        new this.THREE.Vector3(midX, 3.6, midZ),
        new this.THREE.Vector3(dst.x, 1.35, dst.z)
      );
      const pts = curve.getPoints(18);
      const geom = new this.THREE.BufferGeometry().setFromPoints(pts);
      const stanceUp = String(ed.stance || "").toUpperCase();
      const color = stanceUp === "CHALLENGE" || stanceUp === "CAUTION" || stanceUp === "RISK" ? 0x8c1d24 : 0x1b4d6e;
      const mat = new this.THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.65 });
      const line = new this.THREE.Line(geom, mat);
      this.scene.add(line);
      this.arcLines.push(line);
    }
  }

  _renderAllPanels() {
    this._renderTelemetryBar();
    this._renderScorecard();
    this._renderEpisodeRibbon();
    this._renderSideTab();
    this._renderComprehensiveReport();
  }

  _renderTelemetryBar() {
    const st = this.state || {};
    const ep = Number(st.episode ?? 0);
    const totalEp = Number(st.total_episodes ?? 10);
    const pct = Math.min(100, Math.max(0, (ep / Math.max(1, totalEp)) * 100));
    const scores = st.impact_scores || {};
    const vals = Object.values(scores).map(Number).filter((n) => !Number.isNaN(n));
    const reportMatchesState = Boolean(
      this.report
      && this.report.overall_index != null
      && Number(this.report.episodes_completed ?? ep) === ep
    );
    const overall = reportMatchesState
      ? Number(this.report.overall_index)
      : vals.length
        ? vals.reduce((a, b) => a + b, 0) / vals.length
        : 0;
    const exCount = reportMatchesState && this.report.total_exchanges != null
      ? Number(this.report.total_exchanges)
      : (st.recent_exchanges || []).length || 0;
    const nHubs = (st.hubs || []).length || 7;
    const nAgents = (st.agents || []).length || 10;

    this.root.querySelector("#v2vEpProgressTxt").textContent = `Episode ${ep} / ${totalEp}`;
    this.root.querySelector("#v2vEpProgressBar").style.width = `${pct.toFixed(1)}%`;
    this.root.querySelector("#v2vStatIndex").textContent = `${overall.toFixed(1)} / 100`;
    this.root.querySelector("#v2vStatExchanges").textContent = String(exCount);
    this.root.querySelector("#v2vStatCast").textContent = `${nHubs} hubs · ${nAgents} agents`;
  }

  _renderScorecard() {
    const st = this.state || {};
    let activeScores = st.impact_scores || {};
    if (this.selectedEpisode > 0 && Array.isArray(st.episode_summaries)) {
      const epSum = st.episode_summaries.find((s) => Number(s.episode) === this.selectedEpisode);
      if (epSum && epSum.impact_scores_after) {
        activeScores = epSum.impact_scores_after;
      }
    }
    const dimLookup = new Map((st.impact_dimensions || []).map((d) => [d.id, d]));

    this.$scorecardGrid.innerHTML = IMPACT_AXES.map((axis) => {
      const d = dimLookup.get(axis.id) || {};
      const base = Number(d.baseline ?? axis.baseline);
      const val = Number(activeScores[axis.id] ?? d.score ?? base);
      const delta = val - base;
      const cls = val >= 68 ? "axis-high" : val >= 50 ? "axis-mid" : "axis-low";
      const deltaSign = delta >= 0 ? "+" : "";
      return `
        <div class="v2v-axis-card ${cls}">
          <div class="v2v-axis-head">
            <span>${esc(d.label || axis.label)}</span>
            <span class="v2v-axis-score">${val.toFixed(0)}</span>
          </div>
          <div class="v2v-axis-bar"><span style="width:${Math.min(100, Math.max(0, val)).toFixed(1)}%"></span></div>
          <div class="v2v-axis-sub">Baseline ${base} &bull; ${deltaSign}${delta.toFixed(0)} pts</div>
        </div>
      `;
    }).join("");
  }

  _renderEpisodeRibbon() {
    const st = this.state || {};
    const catalog = st.episodes_catalog || [];
    const summaries = st.episode_summaries || [];
    const completedSet = new Set(summaries.map((s) => Number(s.episode)));
    const totalEp = Number(st.total_episodes || 10);

    const pills = [
      `<button type="button" class="v2v-ep-pill ${this.selectedEpisode === 0 ? "active" : ""}" data-ep="0">All (${completedSet.size}/${totalEp})</button>`,
    ];
    for (let ep = 1; ep <= totalEp; ep++) {
      const cat = catalog.find((c) => Number(c.episode) === ep);
      const done = completedSet.has(ep);
      const titleHint = cat ? ` title="${esc(cat.title)}"` : "";
      pills.push(
        `<button type="button" class="v2v-ep-pill ${done ? "completed" : ""} ${this.selectedEpisode === ep ? "active" : ""}" data-ep="${ep}"${titleHint}>Ep ${ep}${done ? " ✓" : ""}</button>`
      );
    }

    this.$epRibbon.innerHTML = `<strong style="margin-right:4px">10 EPISODES:</strong>${pills.join("")}`;
    this.$epRibbon.querySelectorAll(".v2v-ep-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.selectedEpisode = Number(btn.getAttribute("data-ep") || 0);
        this._applyState(this.state);
      });
    });
  }

  seekTo(idx) {
    this.cursor = Math.max(0, Math.min(idx, this.events.length));
    this.$scrub.value = String(this.cursor);
    this.$cursorTxt.textContent = `${this.cursor} / ${this.events.length}`;
    if (this.cursor > 0) {
      const ev = this.events[this.cursor - 1];
      this._applyTurnVisual(ev, true);
    } else {
      const epTxt = this.selectedEpisode > 0 ? `Episode ${this.selectedEpisode}` : "All Episodes";
      this.$bubble.innerHTML = `<strong>Mali AI Social Impact Village (${esc(epTxt)})</strong><br/><span>Press Play, select an Episode pill, or run Vercel Live episodes above.</span>`;
    }
    this._renderSideTab();
  }

  _applyTurnVisual(turn, animateFx = true) {
    if (!turn) return;
    const modelTag = turn.model_id || "";
    const liveBadge = turn.live_model === true ? "live" : turn.live_model === false ? "static" : "";
    const isChair = turn.stage === "chair" || turn.stage === "synthesis";
    this.lastBubble = `<strong>[Ep ${turn.episode} &middot; ${esc(turn.stage || "turn")}] ${esc(turn.agent_name)}</strong> <small>(${esc(turn.provider)} &middot; <code>${esc(modelTag)}</code>${liveBadge ? ` &middot; ${liveBadge}` : ""})</small><br/><span>${esc(turn.message)}</span>`;
    this.$bubble.innerHTML = this.lastBubble;

    const node = this.agentNodes.get(turn.agent_id);
    if (node) {
      node.userData.talkingUntil = performance.now() + 2800;
      const hub = this.hubMap.get(turn.hub_id);
      const turnIdx = Number(turn.turn_in_episode || 1);
      if (hub && Math.hypot(hub.x - node.position.x, hub.z - node.position.z) > 2.4) {
        node.userData.pathQueue = [{ x: hub.x + ((turnIdx % 3) - 1) * 0.9, z: hub.z + ((turnIdx % 2) ? 0.8 : -0.8) }];
      }
    }

    this.floatingBubbles = this.floatingBubbles.filter((b) => b.agentId !== turn.agent_id && b.until > performance.now());
    this.floatingBubbles.push({
      agentId: turn.agent_id,
      text: `${turn.stance ? `[${turn.stance}] ` : ""}${String(turn.message || "").slice(0, 72)}...`,
      until: performance.now() + 3600,
    });

    if (animateFx && this.THREE && this.scene) {
      const src = node ? { x: node.position.x, z: node.position.z } : this.hubMap.get(turn.hub_id);
      const tgtNode = turn.target_agent_id ? this.agentNodes.get(turn.target_agent_id) : null;
      const dst = tgtNode ? { x: tgtNode.position.x, z: tgtNode.position.z } : this.hubMap.get("toguna_ethics");
      if (src && dst && Math.hypot(dst.x - src.x, dst.z - src.z) > 0.3) {
        this._spawnProjectile(src, dst, isChair ? 0x8c1d24 : 0x1b4d6e);
      }
      if (isChair && src) {
        this._spawnPulseRing(src.x, src.z, 0x1e5c3a);
      }
    }
  }

  _spawnProjectile(src, dst, hexColor) {
    if (!src || !dst || !this.THREE || !this.scene) return;
    const orb = new this.THREE.Mesh(
      new this.THREE.SphereGeometry(0.22, 10, 8),
      new this.THREE.MeshBasicMaterial({ color: hexColor })
    );
    this.scene.add(orb);
    this.projectiles.push({ mesh: orb, src, dst, t: 0 });
  }

  _spawnPulseRing(x, z, hexColor) {
    if (!this.THREE || !this.scene) return;
    const mesh = new this.THREE.Mesh(
      new this.THREE.RingGeometry(0.45, 0.72, 24),
      new this.THREE.MeshBasicMaterial({ color: hexColor, side: this.THREE.DoubleSide, transparent: true, opacity: 0.9 })
    );
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.set(x, 0.08, z);
    this.scene.add(mesh);
    this.pulseRings.push({ mesh, age: 0 });
  }

  _renderSideTab() {
    const st = this.state || {};
    if (this.activeTab === "transcript") {
      const visible = this.events.slice(0, this.cursor || this.events.length).slice(-36).reverse();
      if (!visible.length) {
        this.$tabBody.innerHTML = `<div class="v2v-log-card">No exchanges yet for this view. Click <strong>Run Next Episode (Vercel)</strong> or <strong>Run 10 Episodes Live (Vercel)</strong> to stream live deliberations.</div>`;
        return;
      }
      this.$tabBody.innerHTML = visible.map((ev) => {
        const cls = ev.stage === "chair" || ev.stage === "synthesis" ? "kind-synthesis" : "kind-peer";
        const modeTag = ev.live_model === true ? "live" : ev.live_model === false ? "static" : "";
        return `
          <div class="v2v-log-card ${cls}">
            <div style="display:flex;justify-content:space-between;gap:6px;font-weight:700">
              <span>Ep ${ev.episode}.${ev.turn_in_episode} &middot; ${esc(ev.agent_name)}</span>
              <span style="font-size:0.72rem;color:var(--ink-muted)"><code>${esc(ev.provider)}</code>${modeTag ? ` &middot; ${modeTag}` : ""}</span>
            </div>
            <div style="font-size:0.75rem;color:var(--ink-soft);margin-top:2px">Hub: <code>${esc(ev.hub_id)}</code> &bull; Model: <code>${esc(ev.model_id || "")}</code> &bull; Stance: <strong>${esc(ev.stance || "-")}</strong></div>
            <div style="margin-top:4px">${esc(ev.message)}</div>
          </div>
        `;
      }).join("");
      return;
    }

    if (this.activeTab === "verdicts") {
      const sums = (st.episode_summaries || []).filter(
        (s) => this.selectedEpisode === 0 || Number(s.episode) === this.selectedEpisode
      );
      if (!sums.length) {
        this.$tabBody.innerHTML = `<div class="v2v-log-card">No episode verdicts recorded yet.</div>`;
        return;
      }
      this.$tabBody.innerHTML = sums.slice().reverse().map((s) => `
        <div class="v2v-log-card kind-verdict">
          <div style="display:flex;justify-content:space-between;font-weight:700">
            <span>Ep ${s.episode}: ${esc(s.title)}</span>
            <span class="tag sebeni">${esc(s.verdict)}</span>
          </div>
          <div style="font-size:0.76rem;color:var(--ink-soft);margin:3px 0">${esc(s.hub_label || s.hub_id)} &bull; Chair: <code>${esc(s.chair_agent)}</code></div>
          <div style="margin-top:4px">${esc(s.synthesis)}</div>
          ${Array.isArray(s.recommendations) && s.recommendations.length
            ? `<ul style="margin:6px 0 0;padding-left:18px;font-size:0.78rem">${s.recommendations.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`
            : ""}
        </div>
      `).join("");
      return;
    }

    const agents = st.agents || DEFAULT_AGENTS;
    this.$tabBody.innerHTML = agents.map((ag) => `
      <div class="v2v-log-card" style="cursor:pointer" data-pick-agent="${esc(ag.id)}">
        <div style="display:flex;justify-content:space-between;font-weight:700">
          <span>${esc(ag.name)} &mdash; <small>${esc(ag.role)}</small></span>
          <code>${esc(ag.provider)}</code>
        </div>
        <div style="font-size:0.75rem;color:var(--ink-muted);margin-top:2px">Model: <code>${esc(ag.model_id)}</code> &bull; Hub: <code>${esc(ag.current_hub || ag.home_hub)}</code> &bull; Turns: ${Number(ag.turns_spoken || 0)}</div>
        ${ag.last_utterance ? `<div style="margin-top:4px;font-size:0.78rem;color:var(--ink-soft)">&ldquo;${esc(ag.last_utterance)}&rdquo;</div>` : ""}
      </div>
    `).join("");

    this.$tabBody.querySelectorAll("[data-pick-agent]").forEach((el) => {
      el.addEventListener("click", () => this.selectAgent(el.getAttribute("data-pick-agent")));
    });
  }

  _renderComprehensiveReport() {
    const r = this.report || (this.state && this.state.comprehensive_report);
    if (!r) {
      const ep = Number((this.state && this.state.episode) || 0);
      this.$reportTitle.textContent = "Comprehensive Post-Run Report (Pending Episode 10)";
      this.$reportBody.innerHTML = `
        <p style="margin:0;color:var(--ink-muted)">Currently at <strong>Episode ${ep} / 10</strong>. Complete Episode 10 via static snapshot or click <strong>Run 10 Episodes Live (Vercel)</strong> above to generate the full 5-axis findings, policy recommendations, risk register, provider compliance audit, and downloadable Markdown/JSON report.</p>
      `;
      return;
    }

    const readableVerdict = humanizeKey(r.overall_verdict || "ADJUDICATED");
    this.$reportTitle.textContent = `${r.title || "Comprehensive Post-Run Report"} — ${readableVerdict} (${Number(r.overall_index || 0).toFixed(1)}/100)`;
    const pa = r.provider_audit || {};
    const findings = r.dimension_findings || [];
    const recs = r.policy_recommendations || [];
    const risks = r.risk_register || [];
    const verdicts = r.episode_verdicts || [];
    const providersList = Array.isArray(pa.providers_used) && pa.providers_used.length
      ? pa.providers_used.map(humanizeKey).join(", ")
      : "NVIDIA Build, Adaption Labs, OpenRouter :free";

    this.$reportBody.innerHTML = `
      <div class="v2v-report-meta">
        <span><strong>Edition:</strong> ${esc(r.vol_issue || "VOL. II · NO. 2")}</span>
        <span><strong>Status:</strong> ${r.preview ? "In-Progress Preview" : "Completed"} (${r.episodes_completed ?? 10}/${r.total_episodes ?? 10} Episodes)</span>
        <span><strong>Exchanges:</strong> ${r.total_exchanges ?? 0}</span>
        <span><strong>Index:</strong> ${Number(r.overall_index || 0).toFixed(1)} / 100 (${esc(r.overall_verdict || "ADJUDICATED")})</span>
        <span><strong>Generated:</strong> ${esc(r.generated_at || "")}</span>
        <span><strong>Orchestrator:</strong> ${esc(r.orchestrator_model || "Gemini 4 Hydrogen (High)")}</span>
      </div>
      <div class="flow-card good" style="margin-bottom:12px">
        <strong>Executive Summary:</strong> ${esc(r.executive_summary || "")}
      </div>
      ${findings.length ? `
        <h4 class="v2v-report-subhead">Five-Axis Social Impact Scorecard</h4>
        <div class="table-wrap" style="margin-bottom:12px">
          <table>
            <thead>
              <tr>
                <th>Dimension</th>
                <th class="num">Baseline</th>
                <th class="num">Final</th>
                <th class="num">Delta</th>
                <th>Deliberative Finding</th>
              </tr>
            </thead>
            <tbody>
              ${findings.map((f) => `
                <tr>
                  <td><strong>${esc(f.label)}</strong></td>
                  <td class="num">${f.baseline}</td>
                  <td class="num"><strong>${f.final_score}</strong></td>
                  <td class="num"><span class="tag sebeni">${f.delta >= 0 ? "+" : ""}${f.delta}</span></td>
                  <td>${esc(f.finding)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      ` : ""}
      <div class="v2v-report-cols">
        <div class="v2v-report-box">
          <h4>Policy Recommendations</h4>
          ${recs.map((p) => {
            const hubObj = this.hubMap instanceof Map ? this.hubMap.get(p.hub_id) : null;
            const hubLabel = (hubObj && hubObj.label) || humanizeKey(p.hub_id);
            return `<div class="v2v-report-item"><span class="tag api">${esc(p.priority)}</span> <strong>${esc(p.title)}</strong> <span class="v2v-muted">(${esc(hubLabel)})</span><br/><span class="v2v-muted">${esc(p.action)}</span></div>`;
          }).join("") || "No recommendations"}
        </div>
        <div class="v2v-report-box">
          <h4>Risk Register &amp; Mitigations</h4>
          ${risks.map((rk) => {
            const sevUp = String(rk.severity || "").toUpperCase();
            const sevCls = sevUp === "HIGH" ? "slm" : "api";
            return `<div class="v2v-report-item"><span class="tag ${sevCls}">${esc(rk.severity)}</span> <strong>${esc(humanizeKey(rk.dimension))}</strong>: ${esc(rk.risk)}<br/><span style="color:var(--forest)">Mitigation: ${esc(rk.mitigation)}</span></div>`;
          }).join("") || "No open risks"}
        </div>
        <div class="v2v-report-box">
          <h4>Provider &amp; Zero-Vertex Governance Audit</h4>
          <div class="v2v-report-item">
            <strong>Vertex AI Allowed:</strong> <span class="tag">${pa.vertex_allowed ? "Yes" : "No (Blocked)"}</span><br/>
            <strong>Gemini APIs Allowed:</strong> <span class="tag">${pa.gemini_allowed ? "Yes" : "No (Blocked)"}</span><br/>
            <strong>Open-Weight Gemma 4 Allowed:</strong> <span class="tag sebeni">${pa.gemma_open_weights_allowed !== false ? "Yes (Adaption Labs)" : "No"}</span>
          </div>
          <div class="v2v-report-item">
            <strong>Providers Used:</strong> ${esc(providersList)}<br/>
            <strong>Live Model Turns:</strong> ${pa.live_turns ?? 0} &bull; <strong>Fallback Turns:</strong> ${pa.fallback_turns ?? 0}
          </div>
        </div>
      </div>
      ${verdicts.length ? `
        <h4 class="v2v-report-subhead" style="margin-top:14px">10-Episode Synthesis Ledger</h4>
        <div class="table-wrap" style="margin-bottom:0">
          <table>
            <thead><tr><th class="num">Ep</th><th>Episode Theme</th><th>Village Hub</th><th>Verdict</th><th>Adjudicated Synthesis</th></tr></thead>
            <tbody>
              ${verdicts.map((v) => {
                const hubObj = this.hubMap instanceof Map ? this.hubMap.get(v.hub_id) : null;
                const hubLabel = (hubObj && hubObj.label) || humanizeKey(v.hub_id);
                return `<tr><td class="num">${v.episode}</td><td><strong>${esc(v.title)}</strong></td><td>${esc(hubLabel)}</td><td><span class="tag sebeni">${esc(v.verdict)}</span></td><td>${esc(v.synthesis)}</td></tr>`;
              }).join("")}
            </tbody>
          </table>
        </div>
      ` : ""}
    `;
  }

  _downloadReport(fmt) {
    const r = this.report || (this.state && this.state.comprehensive_report) || this.state;
    if (!r) return;
    const isMd = fmt === "md";
    const content = isMd
      ? (r.markdown || `# Vol. II · No. 2 Mali AI Social Impact Village Report\n\nEpisode: ${(this.state && this.state.episode) || 0}/10\n`)
      : JSON.stringify(r, null, 2);
    const blob = new Blob([content], { type: isMd ? "text/markdown;charset=utf-8" : "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = isMd ? "vol2_ed2_mali_ai_impact_report.md" : "vol2_ed2_comprehensive_report.json";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  async _connectVercelLive() {
    if (!this.liveOrigin) return;
    this.liveConnected = true;
    this.$connectLiveBtn.classList.add("active-btn");
    this.$connectLiveBtn.textContent = "Vercel Live Connected";
    this.$modeStatus.textContent = `Fetching live Vercel state from ${this.liveOrigin}...`;
    try {
      const [stRes, repRes] = await Promise.all([
        fetch(`${this.liveOrigin}/api/vol2-ed2/state?fresh=1`, { cache: "no-store" }),
        fetch(`${this.liveOrigin}/api/vol2-ed2/report?fresh=1`, { cache: "no-store" }),
      ]);
      let pendingRep = null;
      if (repRes.ok) {
        const repJson = await repRes.json();
        if (repJson && repJson.ready !== false && repJson.overall_index != null) {
          pendingRep = repJson;
        }
      }
      if (stRes.ok) {
        const stJson = await stRes.json();
        if (pendingRep && (stJson.completed || Number(pendingRep.episodes_completed ?? -1) === Number(stJson.episode ?? 0))) {
          this.report = pendingRep;
        } else if (!stJson.comprehensive_report && !stJson.completed) {
          this.report = null;
        }
        this._applyState(stJson, `Vercel Live Connected (${this.liveOrigin})`);
      }
    } catch (err) {
      this.$modeStatus.textContent = `Vercel live sync warning: ${err.message}`;
    }
  }

  _disconnectLive() {
    this.liveConnected = false;
    this.cancelLiveRun = true;
    if (this.sse) {
      this.sse.close();
      this.sse = null;
    }
    this.$connectLiveBtn.classList.remove("active-btn");
    this.$connectLiveBtn.textContent = "Connect Vercel Live";
    this.$modeStatus.textContent = "Static-First Replay (vol2_ed2.json)";
  }

  async _postTickWithCooldownWait(payload, label) {
    for (let attempt = 0; attempt < 4; attempt++) {
      if (this.cancelLiveRun) return null;
      const res = await fetch(`${this.liveOrigin}/api/vol2-ed2/tick`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const json = await res.json();
      if (json && json.cooldown) {
        const waitSec = Math.max(2, Number(json.retry_after_sec || 15));
        for (let s = waitSec; s > 0; s--) {
          if (this.cancelLiveRun) return null;
          this.$stepperProgress.textContent = `${label} (cooldown ${s}s...)`;
          await sleep(1000);
        }
        continue;
      }
      if (!res.ok) {
        throw new Error(json?.error || `HTTP ${res.status}`);
      }
      return json;
    }
    throw new Error("Vercel tick cooldown retry limit reached");
  }

  async _runNextEpisodeVercel() {
    if (!this.liveOrigin || this.runningLiveJob) return;
    this.runningLiveJob = true;
    this.cancelLiveRun = false;
    this.$runNextBtn.disabled = true;
    this.$stepperBanner.classList.add("running");
    const curEp = Number((this.state && this.state.episode) || 0);
    const targetEp = curEp >= 10 ? 1 : curEp + 1;
    this.$stepperProgress.textContent = `Running Episode ${targetEp} / 10 on Vercel...`;
    try {
      const payload = curEp >= 10 ? { reset: true, episode: 1 } : { episode: targetEp };
      const out = await this._postTickWithCooldownWait(payload, `Episode ${targetEp} / 10`);
      if (out) {
        if (out.comprehensive_report) this.report = out.comprehensive_report;
        if (out.state) this._applyState(out.state, `Vercel Live · Episode ${out.episode} / 10 completed`);
        this.$stepperProgress.textContent = `Episode ${out.episode} / 10 done`;
      }
    } catch (err) {
      this.$stepperProgress.textContent = `Error: ${err.message}`;
    } finally {
      this.runningLiveJob = false;
      this.$runNextBtn.disabled = false;
      this.$stepperBanner.classList.remove("running");
    }
  }

  async _run10EpisodesVercel() {
    if (!this.liveOrigin || this.runningLiveJob) return;
    this.runningLiveJob = true;
    this.cancelLiveRun = false;
    this.liveConnected = true;
    this.$connectLiveBtn.classList.add("active-btn");
    this.$connectLiveBtn.textContent = "Vercel Live Connected";
    this.$runNextBtn.disabled = true;
    this.$run10Btn.textContent = "Cancel 10-Ep Run";
    this.$stepperBanner.classList.remove("done");
    this.$stepperBanner.classList.add("running");

    try {
      for (let ep = 1; ep <= 10; ep++) {
        if (this.cancelLiveRun) break;
        this.$stepperProgress.textContent = `Episode ${ep} / 10`;
        this.$modeStatus.textContent = `Running Episode ${ep} / 10 live on Vercel (${this.liveOrigin})...`;
        const out = await this._postTickWithCooldownWait({ episode: ep, reset: ep === 1 }, `Episode ${ep} / 10`);
        if (!out || this.cancelLiveRun) break;
        if (out.comprehensive_report) this.report = out.comprehensive_report;
        if (out.state) this._applyState(out.state, `Vercel Live · Episode ${ep} / 10`);
      }
      if (!this.cancelLiveRun) {
        try {
          const repRes = await fetch(`${this.liveOrigin}/api/vol2-ed2/report?fresh=1`, { cache: "no-store" });
          if (repRes.ok) {
            const rep = await repRes.json();
            if (rep && rep.overall_index != null) this.report = rep;
          }
        } catch (_) {}
        this._renderComprehensiveReport();
        this.$stepperBanner.classList.add("done");
        this.$stepperProgress.textContent = "Episode 10 / 10 Complete (Report Ready)";
        this.$modeStatus.textContent = "Vercel 10-Episode Run Complete";
      } else {
        this.$stepperProgress.textContent = "Run cancelled";
      }
    } catch (err) {
      this.$stepperProgress.textContent = `Failed: ${err.message}`;
    } finally {
      this.runningLiveJob = false;
      this.$runNextBtn.disabled = false;
      this.$run10Btn.textContent = "Run 10 Episodes Live (Vercel)";
      this.$stepperBanner.classList.remove("running");
    }
  }

  _updateOverlayLabels() {
    if (!this.THREE || !this.camera) return;
    const w = this.$stageBox.clientWidth;
    const h = this.$stageBox.clientHeight;
    if (!w || !h) return;
    const now = performance.now();
    const minY = 20;
    const maxY = Math.max(minY + 40, h - (w < 640 ? 96 : 114));
    const clampX = (x) => Math.max(54, Math.min(w - 54, x));
    const clampY = (y) => Math.max(minY, Math.min(maxY, y));
    const placed = [];

    const placeNonOverlapping = (x, y, minDx = 112, minDy = 26) => {
      let cx = clampX(x);
      let cy = clampY(y);
      for (let pass = 0; pass < 8; pass++) {
        let collided = false;
        for (const p of placed) {
          if (Math.abs(cx - p.x) < minDx && Math.abs(cy - p.y) < minDy) {
            const nextY = cy >= p.y ? p.y + minDy : p.y - minDy;
            cy = clampY(nextY >= maxY ? p.y - minDy : nextY <= minY ? p.y + minDy : nextY);
            collided = true;
          }
        }
        if (!collided) break;
      }
      placed.push({ x: cx, y: cy });
      return { x: cx, y: cy };
    };

    let html = "";

    for (const hub of this.hubMap.values()) {
      const vec = new this.THREE.Vector3(hub.x, 4.1, hub.z).project(this.camera);
      if (vec.z > 1) continue;
      const rawX = (vec.x * 0.5 + 0.5) * w;
      const rawY = (-vec.y * 0.5 + 0.5) * h;
      const pos = placeNonOverlapping(rawX, rawY, 136, 26);
      html += `<div class="v2v-zone-badge" style="left:${pos.x.toFixed(1)}px;top:${pos.y.toFixed(1)}px">${esc(hub.label)}</div>`;
    }

    const agentsById = new Map(((this.state && this.state.agents) || DEFAULT_AGENTS).map((a) => [a.id, a]));
    for (const [aid, node] of this.agentNodes.entries()) {
      const vec = new this.THREE.Vector3(node.position.x, 2.25, node.position.z).project(this.camera);
      if (vec.z > 1) continue;
      const rawX = (vec.x * 0.5 + 0.5) * w;
      const rawY = (-vec.y * 0.5 + 0.5) * h;
      const pos = placeNonOverlapping(rawX, rawY, 108, 28);
      const ag = agentsById.get(aid) || {};
      const roleCls = ag.role_key === "coordinator" ? "role-coordinator" : ag.role_key === "arbiter" ? "role-arbiter" : "";
      const selCls = aid === this.selectedAgentId ? "selected" : "";
      const label = ag.name ? `${ag.short_id || ""} ${ag.name}`.trim() : aid;
      html += `<button type="button" class="v2v-agent-tag ${roleCls} ${selCls}" data-lbl-agent="${esc(aid)}" style="left:${pos.x.toFixed(1)}px;top:${pos.y.toFixed(1)}px">${esc(label)}</button>`;
      const fb = this.floatingBubbles.find((b) => b.agentId === aid && b.until > now);
      if (fb) {
        const bx = clampX(pos.x);
        const by = Math.max(minY, pos.y - 26);
        html += `<div class="v2v-zone-badge" style="left:${bx.toFixed(1)}px;top:${by.toFixed(1)}px;max-width:210px;overflow:hidden;text-overflow:ellipsis;border-color:var(--crimson)">${esc(fb.text)}</div>`;
      }
    }

    this.$labelsLayer.innerHTML = html;
    this.$labelsLayer.querySelectorAll("[data-lbl-agent]").forEach((b) => {
      b.addEventListener("click", () => this.selectAgent(b.getAttribute("data-lbl-agent")));
    });
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    const now = performance.now();
    const dt = Math.min(0.08, (now - this._lastFrame) / 1000);
    this._lastFrame = now;

    if (this.playing && !this.runningLiveJob && this.cursor < this.events.length) {
      this._stepAcc += dt * this.speed;
      if (this._stepAcc >= 1.0) {
        this._stepAcc = 0;
        const ev = this.events[this.cursor];
        this.cursor += 1;
        this.$scrub.value = String(this.cursor);
        this.$cursorTxt.textContent = `${this.cursor} / ${this.events.length}`;
        this._applyTurnVisual(ev, true);
        this._renderSideTab();
      }
    }

    for (const [aid, node] of this.agentNodes.entries()) {
      const ud = node.userData;
      const q = ud.pathQueue || [];
      if (q.length > 0) {
        const tgt = q[0];
        const dx = tgt.x - node.position.x;
        const dz = tgt.z - node.position.z;
        const dist = Math.hypot(dx, dz);
        if (dist < 0.14) {
          q.shift();
        } else {
          const step = Math.min(dist, dt * 4.2);
          node.position.x += (dx / dist) * step;
          node.position.z += (dz / dist) * step;
          node.rotation.y = Math.atan2(dx, dz);
          ud.walkPhase += dt * 9.5;
          const swing = Math.sin(ud.walkPhase) * 0.55;
          ud.leftLegPivot.rotation.x = swing;
          ud.rightLegPivot.rotation.x = -swing;
          ud.leftArmPivot.rotation.x = -swing * 0.7;
          ud.rightArmPivot.rotation.x = swing * 0.7;
        }
      } else {
        ud.leftLegPivot.rotation.x *= 0.85;
        ud.rightLegPivot.rotation.x *= 0.85;
        if (ud.talkingUntil > now) {
          const gest = Math.sin(now * 0.01) * 0.45;
          ud.rightArmPivot.rotation.x = -0.5 + gest;
          ud.leftArmPivot.rotation.x = -0.35 - gest * 0.5;
        } else {
          ud.leftArmPivot.rotation.x *= 0.85;
          ud.rightArmPivot.rotation.x *= 0.85;
        }
      }
      ud.ring.visible = aid === this.selectedAgentId || ud.talkingUntil > now;
    }

    for (let i = this.projectiles.length - 1; i >= 0; i--) {
      const p = this.projectiles[i];
      p.t += dt * 1.4;
      if (p.t >= 1) {
        this.scene.remove(p.mesh);
        this.projectiles.splice(i, 1);
      } else {
        p.mesh.position.set(
          p.src.x + (p.dst.x - p.src.x) * p.t,
          1.2 + Math.sin(p.t * Math.PI) * 2.5,
          p.src.z + (p.dst.z - p.src.z) * p.t
        );
      }
    }

    for (let i = this.pulseRings.length - 1; i >= 0; i--) {
      const pr = this.pulseRings[i];
      pr.age += dt;
      if (pr.age >= 1.1) {
        this.scene.remove(pr.mesh);
        this.pulseRings.splice(i, 1);
      } else {
        const s = 1 + pr.age * 4.5;
        pr.mesh.scale.set(s, s, s);
        pr.mesh.material.opacity = Math.max(0, 0.9 * (1 - pr.age / 1.1));
      }
    }

    if (this.camPreset === "follow" && this.agentNodes.has(this.selectedAgentId) && this.controls) {
      const n = this.agentNodes.get(this.selectedAgentId);
      this.controls.target.lerp(new this.THREE.Vector3(n.position.x, 1.1, n.position.z), 0.12);
    }

    if (this.controls) this.controls.update();
    if (this.renderer && this.scene && this.camera) {
      this.renderer.render(this.scene, this.camera);
      this._updateOverlayLabels();
    }
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const mount = document.getElementById("vol2VillageMount");
  if (!mount) return;
  new MaliAiVillageWorld(mount, {
    fullscreen: mount.getAttribute("data-fullscreen") === "1",
    dataPrefix: mount.getAttribute("data-prefix") || "../../data",
    liveOrigin: mount.getAttribute("data-live-origin") || "",
  });
});
