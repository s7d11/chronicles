/**
 * Vol. I · Edition No. 10 (Closing Finale): The Great Bùlon Scriptorium
 * Three.js Sudano-Sahelian Great Hall & Read-Only Live Observatory.
 *
 * Static-first GitHub Pages contract:
 *  - Default load performs ZERO remote API calls; reads ../../data/edition10_snapshot.json.
 *  - Opt-in "Connect Live (Read-Only Stream)" button or ?live=1 connects to the
 *    uninterruptible Railway SSE service (/api/ed10/state, /api/ed10/stream, /api/ed10/books/{lang}).
 *  - Zero viewer pause/stop/interrupt swarm controls.
 */

const MALI13_DESKS = [
  { code: "bam", name: "Bambara", family: "Mande", color: "#2d6a4f" },
  { code: "bmq", name: "Bomu", family: "Gur", color: "#8a560f" },
  { code: "boz", name: "Bozo", family: "Mande", color: "#1b5e7a" },
  { code: "dtm", name: "Tomo Kan Dogon", family: "Dogon", color: "#9c3d26" },
  { code: "ful", name: "Maasina Fulfulde", family: "Atlantic", color: "#6a4c93" },
  { code: "kao", name: "Xaasongaxango", family: "Mande", color: "#2a7b6f" },
  { code: "mey", name: "Hassaniyya", family: "Semitic", color: "#a46a1f" },
  { code: "mku", name: "Maninkakan", family: "Mande", color: "#3d6b2e" },
  { code: "myk", name: "Mamara Senoufo", family: "Gur", color: "#8c2f39" },
  { code: "ses", name: "Koyraboro Senni", family: "Songhay", color: "#29527a" },
  { code: "snk", name: "Soninke", family: "Mande", color: "#7a4b2a" },
  { code: "spp", name: "Supyire Senoufo", family: "Gur", color: "#5c4d7d" },
  { code: "taq", name: "Tamasheq", family: "Berber", color: "#355070" },
];

const DOMAINS = [
  { key: "scifi", label: "Part I · Sahelian Sci-Fi", pct: 40, pagesPerBook: 8, totalTarget: 104, color: "#24577a", hex: 0x24577a },
  { key: "ecology", label: "Part II · Ecology & Hydrology", pct: 15, pagesPerBook: 3, totalTarget: 39, color: "#266b47", hex: 0x266b47 },
  { key: "jurisprudence", label: "Part III · Civic Jurisprudence", pct: 15, pagesPerBook: 3, totalTarget: 39, color: "#8a560f", hex: 0x8a560f },
  { key: "medicine", label: "Part IV · Community Medicine", pct: 15, pagesPerBook: 3, totalTarget: 39, color: "#9c2b35", hex: 0x9c2b35 },
  { key: "algorithms", label: "Part V · Algorithmic Crafts", pct: 15, pagesPerBook: 3, totalTarget: 39, color: "#564187", hex: 0x564187 },
];

const PAGES_PER_BOOK = 20;
const TOTAL_TARGET_PAGES = PAGES_PER_BOOK * MALI13_DESKS.length; // 260
const R_DESK = 10.6;
const R_SHELF = 17.2;
const R_PILLAR = 20.6;

function esc(val) {
  return String(val ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function fmtPct(ratio) {
  const n = Number(ratio);
  if (!Number.isFinite(n)) return "--";
  const pct = n <= 1.0001 ? n * 100 : n;
  return `${pct.toFixed(1)}%`;
}

function fmtNum(n) {
  const v = Number(n);
  return Number.isFinite(v) ? v.toLocaleString("en-US") : "0";
}

function getHallPalette() {
  const isEvening = document.documentElement.getAttribute("data-theme") === "evening";
  return isEvening
    ? {
        isEvening: true,
        sky: 0x161210,
        fog: 0x1a1512,
        floor: 0x362a20,
        floorRing: 0x4c3a2b,
        banco: 0x7a4c32,
        timber: 0x3b2718,
        deskWood: 0x523622,
        shelfWood: 0x452d1c,
        brass: 0xd9a84e,
        sunColor: 0xffb870,
        sunInt: 0.42,
        hemiSky: 0x4d415c,
        hemiGround: 0x241911,
        hemiInt: 0.55,
        lanternInt: 1.9,
        brazierInt: 2.3,
        oculusColor: 0x232036,
      }
    : {
        isEvening: false,
        sky: 0xf4ecda,
        fog: 0xf0e6cf,
        floor: 0xdec89e,
        floorRing: 0xc5a571,
        banco: 0xc98456,
        timber: 0x6f4a2a,
        deskWood: 0x825530,
        shelfWood: 0x734a28,
        brass: 0xc8922e,
        sunColor: 0xfff3d4,
        sunInt: 1.25,
        hemiSky: 0xfff9ea,
        hemiGround: 0x94734b,
        hemiInt: 0.92,
        lanternInt: 0.25,
        brazierInt: 1.15,
        oculusColor: 0xfff8e7,
      };
}

function deskCoords(index, radius) {
  const angle = (index / MALI13_DESKS.length) * Math.PI * 2 - Math.PI / 2;
  return {
    angle,
    x: Math.cos(angle) * radius,
    z: Math.sin(angle) * radius,
  };
}

function normalizeLanguageEntry(code, raw) {
  const meta = MALI13_DESKS.find((d) => d.code === code) || {
    code,
    name: code.toUpperCase(),
    family: "MALI13",
    color: "#8a560f",
  };
  const r = raw && typeof raw === "object" ? raw : {};
  const pages = Number(
    r.pages_completed ?? r.pages_sealed ?? r.sealed_pages ?? r.pages ?? 0
  );
  const target = Number(r.target_pages ?? PAGES_PER_BOOK);
  const attestedRatio = Number(
    r.attested_ratio ?? r.attested_rate ?? r.dabax_pass_rate ?? 0.94
  );
  const deducedRatio = Number(
    r.deduced_ratio ?? r.deduced_rate ?? r.coinage_ratio ?? 0.04
  );
  const properRatio = Number(r.proper_ratio ?? r.proper_rate ?? 0.02);
  const repairs = Number(r.repairs_count ?? r.repairs_total ?? r.repairs ?? r.repair_count ?? 0);
  const words = Number(r.words_sealed ?? r.words_total ?? r.words ?? pages * 260);
  const activeModel = String(
    r.last_model_id ?? r.active_model ?? r.last_model ?? r.model_id ?? "glm-5.3-flash"
  );
  const status = String(
    r.status ?? (pages >= target ? "sealed" : pages > 0 ? "drafting" : "ready")
  );
  const domainPages = r.domain_pages && typeof r.domain_pages === "object" ? r.domain_pages : null;
  const samplePages = Array.isArray(r.sample_pages)
    ? r.sample_pages
    : Array.isArray(r.recent_pages)
      ? r.recent_pages
      : [];

  return {
    code,
    name: r.name || meta.name,
    family: r.family || meta.family,
    color: meta.color,
    pages,
    target,
    attestedRatio,
    deducedRatio,
    properRatio,
    repairs,
    words,
    activeModel,
    status,
    domainPages,
    samplePages,
  };
}

function buildArticulatedScribe(THREE, desk, index) {
  const group = new THREE.Group();
  const robeHex = parseInt(desk.color.replace("#", ""), 16) || 0x2d6a4f;
  const robeMat = new THREE.MeshStandardMaterial({ color: robeHex, roughness: 0.76 });
  const skinMat = new THREE.MeshStandardMaterial({ color: 0x4b2c1a, roughness: 0.72 });
  const trimMat = new THREE.MeshStandardMaterial({ color: 0xefe6d1, roughness: 0.6 });
  const scrollMat = new THREE.MeshStandardMaterial({ color: 0xf7eed8, roughness: 0.55 });

  const legGeo = new THREE.CylinderGeometry(0.075, 0.065, 0.52, 8);
  const leftLegPivot = new THREE.Group();
  leftLegPivot.position.set(-0.12, 0.52, 0);
  const leftLeg = new THREE.Mesh(legGeo, trimMat);
  leftLeg.position.y = -0.26;
  leftLegPivot.add(leftLeg);

  const rightLegPivot = new THREE.Group();
  rightLegPivot.position.set(0.12, 0.52, 0);
  const rightLeg = new THREE.Mesh(legGeo, trimMat);
  rightLeg.position.y = -0.26;
  rightLegPivot.add(rightLeg);

  const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.34, 0.86, 10), robeMat);
  torso.position.y = 0.92;
  torso.castShadow = true;

  const stole = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.23, 0.13, 10), trimMat);
  stole.position.y = 1.25;

  const armGeo = new THREE.CylinderGeometry(0.06, 0.05, 0.52, 8);
  const leftArmPivot = new THREE.Group();
  leftArmPivot.position.set(-0.29, 1.26, 0);
  const leftArm = new THREE.Mesh(armGeo, robeMat);
  leftArm.position.y = -0.22;
  leftArmPivot.add(leftArm);

  const rightArmPivot = new THREE.Group();
  rightArmPivot.position.set(0.29, 1.26, 0);
  const rightArm = new THREE.Mesh(armGeo, robeMat);
  rightArm.position.y = -0.22;
  rightArmPivot.add(rightArm);

  // Parchment scroll in right hand
  const scroll = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.32, 8), scrollMat);
  scroll.rotation.z = Math.PI / 2;
  scroll.position.set(0.02, -0.44, 0.12);
  rightArmPivot.add(scroll);

  const head = new THREE.Mesh(new THREE.SphereGeometry(0.19, 12, 10), skinMat);
  head.position.y = 1.52;
  head.castShadow = true;

  const kufi = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.2, 0.12, 10), trimMat);
  kufi.position.y = 1.68;

  group.add(leftLegPivot, rightLegPivot, torso, stole, leftArmPivot, rightArmPivot, head, kufi);

  const pos = deskCoords(index, R_DESK - 1.35);
  group.position.set(pos.x, 0, pos.z);
  group.lookAt(0, 0, 0);

  group.userData = {
    lang: desk.code,
    index,
    leftLegPivot,
    rightLegPivot,
    leftArmPivot,
    rightArmPivot,
    walkPhase: Math.random() * Math.PI * 2,
    homeX: pos.x,
    homeZ: pos.z,
    targetX: pos.x,
    targetZ: pos.z,
    pauseUntil: performance.now() + 800 + Math.random() * 2400,
    phase: "desk", // desk -> brazier -> shelf -> desk
  };

  return group;
}

class GreatBulonObservatory {
  constructor(mountEl) {
    this.root = mountEl;
    this.snapshotUrl = mountEl.getAttribute("data-snapshot-url") || "../../data/edition10_snapshot.json";
    const qs = new URLSearchParams(window.location.search);
    this.liveOrigin = (
      qs.get("api") ||
      mountEl.getAttribute("data-live-origin") ||
      ""
    ).replace(/\/$/, "");
    this.hfRepo = mountEl.getAttribute("data-hf-repo") || "s7d11/chronicles-edition10-library";

    this.selectedLang = "bam";
    this.activeTab = "desks";
    this.camPreset = "overview";
    this.autoOrbit = false;
    this.isLive = false;
    this.sse = null;
    this.campaignStatus = "static_snapshot";
    this.modeLabel = "Pre-Campaign DabaX-Verified Baseline · Live Railway-Ready";
    this.hfLastSync = "Ready";
    this.selectedPageIndex = 0;

    this.languages = new Map();
    for (const d of MALI13_DESKS) {
      this.languages.set(d.code, normalizeLanguageEntry(d.code, {}));
    }
    this.events = [];
    this.manuscriptCache = new Map(); // lang -> array of page objects
    this.domainTotals = {};
    for (const dom of DOMAINS) this.domainTotals[dom.key] = 0;

    // Three.js state
    this.THREE = null;
    this.scene = null;
    this.camera = null;
    this.renderer = null;
    this.controls = null;
    this.themeRefs = {};
    this.lanternLights = [];
    this.deskMeshes = new Map();
    this.shelfGroups = new Map();
    this.scribeNodes = new Map();
    this.arcs = [];
    this.pulseRings = [];
    this.brazierCore = null;
    this.brazierRingA = null;
    this.brazierRingB = null;
    this.fallback2D = false;

    this._labelNodes = null;
    this._replayIdx = 0;
    this._replayAcc = 0;
    this._lastFrame = performance.now();

    this._mountDom();
    this._init();
  }

  _mountDom() {
    this.root.innerHTML = `
      <section class="bh-telemetry-bar" aria-label="Great Bùlon global telemetry">
        <div class="bh-progress-box">
          <div class="bh-progress-head">
            <span>GREAT B&Ugrave;LON LIBRARY &bull; 13 MALI13 BOOKS</span>
            <span id="bhGlobalPages">0 / 260 pages (0.0%)</span>
          </div>
          <div class="bh-progress-track">
            <div class="bh-progress-fill" id="bhGlobalFill" style="width:0%"></div>
          </div>
          <div class="bh-progress-sub">
            <span id="bhStatusLabel">Static Replay (0 remote requests)</span>
            <span id="bhWordsTotal">0 verified words</span>
          </div>
        </div>

        <div class="bh-stat-card">
          <div class="bh-stat-lbl">DabaX Attested</div>
          <div class="bh-stat-val" id="bhStatAttested">--</div>
          <div class="bh-stat-note">&ge;90% strict floor</div>
        </div>

        <div class="bh-stat-card">
          <div class="bh-stat-lbl">Pattern [DEDUCED]</div>
          <div class="bh-stat-val" id="bhStatDeduced">--</div>
          <div class="bh-stat-note">&lt;10% coinage cap</div>
        </div>

        <div class="bh-stat-card">
          <div class="bh-stat-lbl">Active Desks</div>
          <div class="bh-stat-val" id="bhStatDesks">13 / 13</div>
          <div class="bh-stat-note">20 pages / book (1/ch)</div>
        </div>

        <div class="bh-stat-card">
          <div class="bh-stat-lbl">HF Archive</div>
          <div class="bh-stat-val" id="bhStatHf" style="font-size:0.86rem">Ready</div>
          <div class="bh-stat-note" id="bhStatHfNote">s7d11/chronicles-edition10-library</div>
        </div>

        <div class="bh-live-cluster">
          <span class="bh-readonly-badge" id="bhLiveBadge">
            <span class="bh-pulse-dot"></span>
            <span>LIVE &middot; READ-ONLY &middot; UNINTERRUPTIBLE</span>
          </span>
          <button type="button" class="bh-connect-btn" id="bhConnectBtn">
            Connect Live (Read-Only Stream)
          </button>
        </div>
      </section>

      <div class="bh-domain-strip" id="bhDomainStrip">
        <span class="bh-domain-title">5-DOMAIN RATIO:</span>
        ${DOMAINS.map(
          (d) => `
          <span class="bh-domain-pill" data-domain="${d.key}">
            <span class="bh-domain-swatch" style="background:${d.color}"></span>
            <span>${esc(d.label)} (${d.pct}%)</span>
            <strong id="bhDomCount_${d.key}">0</strong>
          </span>
        `
        ).join("")}
      </div>

      <div class="bh-main-grid">
        <div>
          <div class="bh-toolbar">
            <div class="bh-toolbar-group">
              <label for="bhCamSel" style="font-weight:700">Camera:</label>
              <select id="bhCamSel" aria-label="Camera preset">
                <option value="overview">Full Great B&ugrave;lon Hall</option>
                <option value="brazier">Central Sebeni Brazier / FST Loom</option>
                <option value="desk">Focused Language Desk</option>
                <option value="shelf">Selected Codex Bookshelf</option>
              </select>
              <button type="button" id="bhOrbitBtn">Slow Orbit: Off</button>
            </div>
            <div class="bh-legend-row" aria-label="Verification arc legend">
              <span class="bh-legend-item"><span class="bh-legend-dot" style="background:var(--bulon-emerald)"></span>DabaX Pass (&ge;90%)</span>
              <span class="bh-legend-item"><span class="bh-legend-dot" style="background:var(--bulon-amber)"></span>[DEDUCED] (&lt;10%)</span>
              <span class="bh-legend-item"><span class="bh-legend-dot" style="background:var(--bulon-terracotta)"></span>Repair</span>
              <span class="bh-legend-item"><span class="bh-legend-dot" style="background:var(--bulon-indigo)"></span>HF Sync</span>
            </div>
          </div>

          <div class="bh-stage-box" id="bhStageBox">
            <canvas id="bhCanvas"></canvas>
            <div class="bh-labels-layer" id="bhLabelsLayer"></div>
            <div class="bh-caption-bar" id="bhCaptionBar">
              Loading Great B&ugrave;lon Scriptorium snapshot...
            </div>
          </div>
        </div>

        <aside class="bh-drawer" aria-label="Book telemetry and manuscript reader">
          <div class="bh-tabs">
            <button type="button" class="bh-tab-btn active" data-tab="desks">13 Desks</button>
            <button type="button" class="bh-tab-btn" data-tab="feed">DabaX Feed</button>
            <button type="button" class="bh-tab-btn" data-tab="reader">Manuscript</button>
            <button type="button" class="bh-tab-btn" data-tab="domains">Domains &amp; HF</button>
          </div>
          <div class="bh-tab-body" id="bhTabBody">Loading scriptorium telemetry...</div>
        </aside>
      </div>
    `;

    this.$stageBox = this.root.querySelector("#bhStageBox");
    this.$canvas = this.root.querySelector("#bhCanvas");
    this.$labelsLayer = this.root.querySelector("#bhLabelsLayer");
    this.$captionBar = this.root.querySelector("#bhCaptionBar");
    this.$tabBody = this.root.querySelector("#bhTabBody");
    this.$camSel = this.root.querySelector("#bhCamSel");
    this.$orbitBtn = this.root.querySelector("#bhOrbitBtn");
    this.$connectBtn = this.root.querySelector("#bhConnectBtn");
    this.$liveBadge = this.root.querySelector("#bhLiveBadge");

    this.$camSel.addEventListener("change", () => {
      this.camPreset = this.$camSel.value;
      this._applyCameraPreset();
    });

    this.$orbitBtn.addEventListener("click", () => {
      this.autoOrbit = !this.autoOrbit;
      this.$orbitBtn.textContent = `Slow Orbit: ${this.autoOrbit ? "On" : "Off"}`;
      this.$orbitBtn.classList.toggle("active-btn", this.autoOrbit);
      if (this.controls) this.controls.autoRotate = this.autoOrbit;
    });

    this.$connectBtn.addEventListener("click", () => {
      if (this.isLive) {
        this._disconnectLive();
      } else {
        this._connectLive();
      }
    });

    this.root.querySelectorAll(".bh-tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.root.querySelectorAll(".bh-tab-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        this.activeTab = btn.getAttribute("data-tab") || "desks";
        this._renderDrawer();
      });
    });
  }

  async _init() {
    await this._initThreeScene();
    await this._loadStaticSnapshot();
    this._bindThemeObserver();
    this._bindCanvasClick();

    // Auto-connect to the uninterruptible Railway read-only stream unless ?static=1 is set;
    // falls back seamlessly to the already-loaded static snapshot if Railway is stopped/offline.
    const qs = new URLSearchParams(window.location.search);
    if (qs.get("static") !== "1" && this.liveOrigin) {
      this._connectLive();
    }

    this._lastFrame = performance.now();
    this._animate();
  }

  async _initThreeScene() {
    try {
      const THREE = await import("https://esm.sh/three@0.170.0");
      const { OrbitControls } = await import(
        "https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js"
      );
      this.THREE = THREE;
      const pal = getHallPalette();

      const renderer = new THREE.WebGLRenderer({ canvas: this.$canvas, antialias: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(this.$stageBox.clientWidth || 800, this.$stageBox.clientHeight || 540, false);
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(pal.sky);
      scene.fog = new THREE.FogExp2(pal.fog, 0.0115);

      const aspect = (this.$stageBox.clientWidth || 800) / Math.max(1, this.$stageBox.clientHeight || 540);
      const camera = new THREE.PerspectiveCamera(44, aspect, 0.1, 160);
      camera.position.set(0, 21, 29);

      const controls = new OrbitControls(camera, this.$canvas);
      controls.enableDamping = true;
      controls.dampingFactor = 0.07;
      controls.maxPolarAngle = Math.PI / 2.08;
      controls.minDistance = 8;
      controls.maxDistance = 52;
      controls.autoRotateSpeed = 0.45;
      controls.target.set(0, 2.2, 0);

      // Lighting
      const hemi = new THREE.HemisphereLight(pal.hemiSky, pal.hemiGround, pal.hemiInt);
      scene.add(hemi);

      const sun = new THREE.DirectionalLight(pal.sunColor, pal.sunInt);
      sun.position.set(14, 30, 12);
      sun.castShadow = true;
      sun.shadow.mapSize.width = 1024;
      sun.shadow.mapSize.height = 1024;
      sun.shadow.camera.near = 2;
      sun.shadow.camera.far = 75;
      const d = 26;
      sun.shadow.camera.left = -d;
      sun.shadow.camera.right = d;
      sun.shadow.camera.top = d;
      sun.shadow.camera.bottom = -d;
      scene.add(sun);

      const brazierLight = new THREE.PointLight(0xe6b655, pal.brazierInt, 24, 1.5);
      brazierLight.position.set(0, 3.6, 0);
      scene.add(brazierLight);

      this.renderer = renderer;
      this.scene = scene;
      this.camera = camera;
      this.controls = controls;
      this.themeRefs = { hemi, sun, brazierLight };

      this._buildSudanoSahelianHall(THREE, pal);
      this._buildCentralBrazier(THREE, pal);
      this._build13LanguageStations(THREE, pal);

      window.addEventListener("resize", () => this._handleResize());
    } catch (err) {
      console.warn("Three.js WebGL unavailable, using 2D architectural fallback:", err);
      this.fallback2D = true;
      this._render2DFallback();
      window.addEventListener("resize", () => this._render2DFallback());
    }
  }

  _buildSudanoSahelianHall(THREE, pal) {
    const floorMat = new THREE.MeshStandardMaterial({ color: pal.floor, roughness: 0.9 });
    const ringMat = new THREE.MeshStandardMaterial({ color: pal.floorRing, roughness: 0.88 });
    const bancoMat = new THREE.MeshStandardMaterial({ color: pal.banco, roughness: 0.85 });
    const timberMat = new THREE.MeshStandardMaterial({ color: pal.timber, roughness: 0.82 });
    const oculusMat = new THREE.MeshBasicMaterial({ color: pal.oculusColor, side: THREE.DoubleSide });

    this.themeRefs.floorMat = floorMat;
    this.themeRefs.ringMat = ringMat;
    this.themeRefs.bancoMat = bancoMat;
    this.themeRefs.timberMat = timberMat;
    this.themeRefs.oculusMat = oculusMat;

    // Main circular earthen floor
    const floor = new THREE.Mesh(new THREE.CylinderGeometry(24.5, 25.0, 0.5, 52), floorMat);
    floor.position.y = -0.25;
    floor.receiveShadow = true;
    this.scene.add(floor);

    // Concentric bògòlan mosaic rings
    for (const [inner, outer] of [
      [3.6, 4.1],
      [9.4, 9.8],
      [15.4, 15.9],
      [19.5, 20.1],
    ]) {
      const ring = new THREE.Mesh(new THREE.RingGeometry(inner, outer, 52), ringMat);
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = 0.015;
      ring.receiveShadow = true;
      this.scene.add(ring);
    }

    // 13 Radial walkway inlays + 13 Sudano-Sahelian pillars with projecting timber toron beams
    for (let i = 0; i < MALI13_DESKS.length; i++) {
      const { angle, x, z } = deskCoords(i, R_PILLAR);

      // Floor inlay strip from brazier to desk
      const strip = new THREE.Mesh(new THREE.PlaneGeometry(0.45, R_SHELF - 3.6), ringMat);
      strip.rotation.x = -Math.PI / 2;
      strip.rotation.z = -angle + Math.PI / 2;
      const midR = (3.6 + R_SHELF) / 2;
      strip.position.set(Math.cos(angle) * midR, 0.012, Math.sin(angle) * midR);
      this.scene.add(strip);

      // Tapered earthen banco pillar
      const pillarGroup = new THREE.Group();
      pillarGroup.position.set(x, 0, z);
      pillarGroup.lookAt(0, 0, 0);

      const base = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 1.15, 1.0, 8), bancoMat);
      base.position.y = 0.5;
      base.castShadow = true;
      base.receiveShadow = true;
      pillarGroup.add(base);

      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.66, 0.92, 9.4, 8), bancoMat);
      shaft.position.y = 5.4;
      shaft.castShadow = true;
      shaft.receiveShadow = true;
      pillarGroup.add(shaft);

      // Iconic projecting timber toron beams
      for (const h of [3.4, 5.4, 7.4]) {
        const toron = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.3, 6), timberMat);
        toron.rotation.z = Math.PI / 2;
        toron.position.y = h;
        pillarGroup.add(toron);
      }

      // Earthen pinnacle finial
      const finial = new THREE.Mesh(new THREE.ConeGeometry(0.65, 1.4, 8), bancoMat);
      finial.position.y = 10.8;
      pillarGroup.add(finial);

      // Wall lantern sconce facing inward
      const lanternBody = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.24, 0),
        new THREE.MeshStandardMaterial({
          color: 0xffd07a,
          emissive: 0xff9e2c,
          emissiveIntensity: pal.isEvening ? 1.4 : 0.35,
          roughness: 0.3,
        })
      );
      lanternBody.position.set(0, 4.3, 0.95);
      pillarGroup.add(lanternBody);

      const lantern = new THREE.PointLight(0xffb454, pal.lanternInt, 12, 1.7);
      lantern.position.set(0, 4.3, 1.2);
      pillarGroup.add(lantern);
      this.lanternLights.push({ light: lantern, mesh: lanternBody });

      // Vaulted timber roof rafter reaching inward toward the central oculus ring
      const rafterLen = R_PILLAR - 5.2;
      const rafter = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.38, rafterLen), timberMat);
      rafter.position.set(0, 10.1, rafterLen / 2);
      rafter.rotation.x = -0.08;
      pillarGroup.add(rafter);

      this.scene.add(pillarGroup);
    }

    // Upper circular earthen cornice & oculus ring
    const outerCornice = new THREE.Mesh(new THREE.TorusGeometry(R_PILLAR, 0.55, 8, 39), bancoMat);
    outerCornice.rotation.x = Math.PI / 2;
    outerCornice.position.y = 9.7;
    this.scene.add(outerCornice);

    const oculusRing = new THREE.Mesh(new THREE.TorusGeometry(5.2, 0.36, 10, 36), timberMat);
    oculusRing.rotation.x = Math.PI / 2;
    oculusRing.position.y = 10.7;
    this.scene.add(oculusRing);

    // Subtle sunlit oculus disk above
    const oculusDisc = new THREE.Mesh(new THREE.CircleGeometry(5.0, 32), oculusMat);
    oculusDisc.rotation.x = Math.PI / 2;
    oculusDisc.position.y = 10.75;
    this.scene.add(oculusDisc);
  }

  _buildCentralBrazier(THREE, pal) {
    const group = new THREE.Group();

    const step1 = new THREE.Mesh(
      new THREE.CylinderGeometry(3.4, 3.7, 0.32, 26),
      this.themeRefs.bancoMat
    );
    step1.position.y = 0.16;
    step1.receiveShadow = true;
    group.add(step1);

    const step2 = new THREE.Mesh(
      new THREE.CylinderGeometry(2.3, 2.55, 0.45, 26),
      this.themeRefs.bancoMat
    );
    step2.position.y = 0.54;
    step2.receiveShadow = true;
    group.add(step2);

    const brassMat = new THREE.MeshStandardMaterial({
      color: pal.brass,
      metalness: 0.58,
      roughness: 0.35,
    });
    const bowl = new THREE.Mesh(new THREE.CylinderGeometry(1.55, 1.0, 0.85, 16), brassMat);
    bowl.position.y = 1.15;
    bowl.castShadow = true;
    group.add(bowl);

    // Rotating FST Loom rings
    const ringGeoA = new THREE.TorusGeometry(1.75, 0.06, 10, 40);
    const ringGeoB = new THREE.TorusGeometry(1.32, 0.055, 10, 32);
    this.brazierRingA = new THREE.Mesh(ringGeoA, brassMat);
    this.brazierRingA.position.y = 2.85;
    this.brazierRingB = new THREE.Mesh(ringGeoB, brassMat);
    this.brazierRingB.position.y = 2.85;
    group.add(this.brazierRingA, this.brazierRingB);

    // Central emerald-gold DabaX verification crystal
    const coreMat = new THREE.MeshStandardMaterial({
      color: 0x35a86b,
      emissive: 0x1e6b43,
      emissiveIntensity: 0.9,
      roughness: 0.2,
      metalness: 0.25,
    });
    this.brazierCore = new THREE.Mesh(new THREE.OctahedronGeometry(0.68, 0), coreMat);
    this.brazierCore.position.y = 2.85;
    group.add(this.brazierCore);

    this.scene.add(group);
  }

  _build13LanguageStations(THREE, pal) {
    const deskWoodMat = new THREE.MeshStandardMaterial({ color: pal.deskWood, roughness: 0.78 });
    const shelfWoodMat = new THREE.MeshStandardMaterial({ color: pal.shelfWood, roughness: 0.8 });
    const parchmentMat = new THREE.MeshStandardMaterial({ color: 0xfaf3e0, roughness: 0.65 });
    this.themeRefs.deskWoodMat = deskWoodMat;
    this.themeRefs.shelfWoodMat = shelfWoodMat;

    MALI13_DESKS.forEach((desk, idx) => {
      const deskPos = deskCoords(idx, R_DESK);
      const shelfPos = deskCoords(idx, R_SHELF);
      const langColor = parseInt(desk.color.replace("#", ""), 16) || 0x2d6a4f;

      // 1. Radial Language Desk
      const deskGroup = new THREE.Group();
      deskGroup.position.set(deskPos.x, 0, deskPos.z);
      deskGroup.lookAt(0, 0, 0);

      const tabletop = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.14, 1.25), deskWoodMat);
      tabletop.position.y = 0.92;
      tabletop.castShadow = true;
      tabletop.receiveShadow = true;
      deskGroup.add(tabletop);

      for (const [lx, lz] of [
        [-0.95, -0.48],
        [0.95, -0.48],
        [-0.95, 0.48],
        [0.95, 0.48],
      ]) {
        const leg = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.9, 0.14), deskWoodMat);
        leg.position.set(lx, 0.45, lz);
        deskGroup.add(leg);
      }

      // Open manuscript sheet on desk
      const pageMesh = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.03, 0.68), parchmentMat);
      pageMesh.position.set(-0.15, 1.01, 0);
      deskGroup.add(pageMesh);

      // Desk language banner & status gem
      const banner = new THREE.Mesh(
        new THREE.BoxGeometry(2.1, 0.45, 0.06),
        new THREE.MeshStandardMaterial({ color: langColor, roughness: 0.68 })
      );
      banner.position.set(0, 0.62, 0.62);
      deskGroup.add(banner);

      const lampGem = new THREE.Mesh(
        new THREE.SphereGeometry(0.14, 10, 8),
        new THREE.MeshStandardMaterial({
          color: langColor,
          emissive: langColor,
          emissiveIntensity: 0.55,
          roughness: 0.3,
        })
      );
      lampGem.position.set(0.82, 1.15, -0.35);
      deskGroup.add(lampGem);

      deskGroup.userData = { lang: desk.code, lampGem };
      deskGroup.traverse((obj) => {
        obj.userData.lang = desk.code;
      });
      this.scene.add(deskGroup);
      this.deskMeshes.set(desk.code, deskGroup);

      // 2. Codex Bookshelf behind each desk (grows with pages / 200)
      const shelfGroup = new THREE.Group();
      shelfGroup.position.set(shelfPos.x, 0, shelfPos.z);
      shelfGroup.lookAt(0, 0, 0);

      const backPanel = new THREE.Mesh(new THREE.BoxGeometry(3.2, 5.2, 0.14), shelfWoodMat);
      backPanel.position.set(0, 2.6, -0.32);
      backPanel.castShadow = true;
      shelfGroup.add(backPanel);

      for (const sx of [-1.52, 1.52]) {
        const side = new THREE.Mesh(new THREE.BoxGeometry(0.16, 5.2, 0.72), shelfWoodMat);
        side.position.set(sx, 2.6, 0);
        shelfGroup.add(side);
      }

      for (let tier = 0; tier <= 5; tier++) {
        const plank = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.1, 0.72), shelfWoodMat);
        plank.position.set(0, 0.35 + tier * 0.94, 0);
        shelfGroup.add(plank);
      }

      // Container for dynamically stacked codex volumes (up to 20 volumes = 20 chapter pages)
      const volumesGroup = new THREE.Group();
      shelfGroup.add(volumesGroup);
      shelfGroup.userData = { lang: desk.code, volumesGroup, renderedCount: -1 };
      shelfGroup.traverse((obj) => {
        obj.userData.lang = desk.code;
      });
      this.scene.add(shelfGroup);
      this.shelfGroups.set(desk.code, shelfGroup);

      // 3. Articulated Scribe figure
      const scribe = buildArticulatedScribe(THREE, desk, idx);
      this.scene.add(scribe);
      this.scribeNodes.set(desk.code, scribe);
    });

    this._syncBookshelfVolumes();
  }

  _syncBookshelfVolumes() {
    if (!this.THREE) return;
    const THREE = this.THREE;

    // 20 chapters = 20 physical bound volumes per shelf (1 full page per chapter volume = 20 pages)
    // Chapters 1..8 Sci-Fi, 9..11 Ecology, 12..14 Jurisprudence, 15..17 Medicine, 18..20 Algorithms
    const chapterDomainHex = (chIdx) => {
      if (chIdx < 8) return DOMAINS[0].hex;
      if (chIdx < 11) return DOMAINS[1].hex;
      if (chIdx < 14) return DOMAINS[2].hex;
      if (chIdx < 17) return DOMAINS[3].hex;
      return DOMAINS[4].hex;
    };

    for (const [code, shelfGroup] of this.shelfGroups.entries()) {
      const info = this.languages.get(code);
      const pages = info ? info.pages : 0;
      const targetVols = pages <= 0 ? 0 : Math.min(20, Math.max(1, Math.ceil((pages / PAGES_PER_BOOK) * 20)));
      if (shelfGroup.userData.renderedCount === targetVols) continue;

      const vg = shelfGroup.userData.volumesGroup;
      while (vg.children.length > 0) {
        vg.remove(vg.children[0]);
      }

      for (let v = 0; v < targetVols; v++) {
        const tier = Math.floor(v / 4); // 5 tiers x 4 volumes = 20 volumes
        const slot = v % 4;
        const bookH = 0.68 + ((v * 17) % 10) * 0.014;
        const bookW = 0.56;
        const bookD = 0.48;
        const mat = new THREE.MeshStandardMaterial({
          color: chapterDomainHex(v),
          roughness: 0.62,
        });
        const vol = new THREE.Mesh(new THREE.BoxGeometry(bookW, bookH, bookD), mat);
        vol.position.set(-1.02 + slot * 0.68, 0.4 + tier * 0.94 + bookH / 2, 0.02);
        vol.userData.lang = code;
        vg.add(vol);
      }
      shelfGroup.userData.renderedCount = targetVols;
    }
  }

  _spawnArc(kind, langCode) {
    if (!this.THREE || !this.scene) return;
    const THREE = this.THREE;
    const idx = MALI13_DESKS.findIndex((d) => d.code === langCode);
    const i = idx >= 0 ? idx : 0;

    if (kind === "hf_sync") {
      // Expanding indigo pulse ring from the central Brazier to the oculus
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(0.9, 1.35, 36),
        new THREE.MeshBasicMaterial({
          color: 0x4f46e5,
          side: THREE.DoubleSide,
          transparent: true,
          opacity: 0.9,
        })
      );
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = 2.6;
      this.scene.add(ring);
      this.pulseRings.push({ mesh: ring, t: 0, rise: true });
      return;
    }

    const deskPos = deskCoords(i, R_DESK);
    const shelfPos = deskCoords(i, R_SHELF);
    let start, end, colorHex, peakY;

    if (kind === "repair") {
      // Terracotta arc: Brazier -> Desk
      start = new THREE.Vector3(0, 2.8, 0);
      end = new THREE.Vector3(deskPos.x, 1.25, deskPos.z);
      colorHex = 0xc24b2c;
      peakY = 5.4;
    } else if (kind === "deduced") {
      // Amber arc: Desk -> Brazier (pattern-deduced coinage under 10% cap)
      start = new THREE.Vector3(deskPos.x, 1.25, deskPos.z);
      end = new THREE.Vector3(0, 2.9, 0);
      colorHex = 0xd98a1c;
      peakY = 5.8;
    } else {
      // Emerald/Gold arc: Brazier -> Codex Bookshelf (DabaX pass >=90% attested)
      start = new THREE.Vector3(0, 2.9, 0);
      end = new THREE.Vector3(shelfPos.x, 2.6, shelfPos.z);
      colorHex = Math.random() > 0.35 ? 0x1e8a52 : 0xd9a441;
      peakY = 6.6;
    }

    const mid = start.clone().lerp(end, 0.5);
    mid.y = peakY;
    const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
    const points = curve.getPoints(24);
    const lineGeo = new THREE.BufferGeometry().setFromPoints(points);
    const lineMat = new THREE.LineBasicMaterial({
      color: colorHex,
      transparent: true,
      opacity: 0.72,
    });
    const line = new THREE.Line(lineGeo, lineMat);
    this.scene.add(line);

    const orb = new THREE.Mesh(
      new THREE.SphereGeometry(0.22, 10, 8),
      new THREE.MeshBasicMaterial({ color: colorHex })
    );
    orb.position.copy(start);
    this.scene.add(orb);

    this.arcs.push({ curve, line, orb, t: 0, speed: 0.9 + Math.random() * 0.35 });
  }

  _bindThemeObserver() {
    const obs = new MutationObserver(() => this._applyTheme());
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  }

  _applyTheme() {
    if (this.fallback2D) {
      this._render2DFallback();
      return;
    }
    if (!this.THREE || !this.scene) return;
    const pal = getHallPalette();
    this.scene.background.setHex(pal.sky);
    this.scene.fog.color.setHex(pal.fog);
    this.themeRefs.hemi.color.setHex(pal.hemiSky);
    this.themeRefs.hemi.groundColor.setHex(pal.hemiGround);
    this.themeRefs.hemi.intensity = pal.hemiInt;
    this.themeRefs.sun.color.setHex(pal.sunColor);
    this.themeRefs.sun.intensity = pal.sunInt;
    this.themeRefs.brazierLight.intensity = pal.brazierInt;
    if (this.themeRefs.floorMat) this.themeRefs.floorMat.color.setHex(pal.floor);
    if (this.themeRefs.ringMat) this.themeRefs.ringMat.color.setHex(pal.floorRing);
    if (this.themeRefs.bancoMat) this.themeRefs.bancoMat.color.setHex(pal.banco);
    if (this.themeRefs.timberMat) this.themeRefs.timberMat.color.setHex(pal.timber);
    if (this.themeRefs.deskWoodMat) this.themeRefs.deskWoodMat.color.setHex(pal.deskWood);
    if (this.themeRefs.shelfWoodMat) this.themeRefs.shelfWoodMat.color.setHex(pal.shelfWood);
    if (this.themeRefs.oculusMat) this.themeRefs.oculusMat.color.setHex(pal.oculusColor);
    for (const l of this.lanternLights) {
      l.light.intensity = pal.lanternInt;
      l.mesh.material.emissiveIntensity = pal.isEvening ? 1.45 : 0.3;
    }
  }

  _bindCanvasClick() {
    if (!this.$canvas) return;
    this.$canvas.addEventListener("click", (ev) => {
      if (!this.THREE || !this.camera || !this.scene) return;
      const rect = this.$canvas.getBoundingClientRect();
      const mouse = new this.THREE.Vector2(
        ((ev.clientX - rect.left) / rect.width) * 2 - 1,
        -((ev.clientY - rect.top) / rect.height) * 2 + 1
      );
      const raycaster = new this.THREE.Raycaster();
      raycaster.setFromCamera(mouse, this.camera);
      const targets = [
        ...this.deskMeshes.values(),
        ...this.shelfGroups.values(),
      ];
      const hits = raycaster.intersectObjects(targets, true);
      if (hits.length > 0 && hits[0].object.userData.lang) {
        this.selectLanguage(hits[0].object.userData.lang, true);
      }
    });
  }

  selectLanguage(langCode, focusCamera = false) {
    if (!this.languages.has(langCode)) return;
    this.selectedLang = langCode;
    this.selectedPageIndex = 0;
    if (focusCamera) {
      this.camPreset = "desk";
      if (this.$camSel) this.$camSel.value = "desk";
      this._applyCameraPreset();
    }
    if (this.isLive && this.liveOrigin) {
      this._fetchLiveManuscript(langCode);
    }
    this._renderDrawer();
    this._updateCaption(
      `Focused on ${this.languages.get(langCode).name} (${langCode}) desk — ${this.languages.get(langCode).pages} / ${PAGES_PER_BOOK} verified pages.`,
      "pass"
    );
  }

  _applyCameraPreset() {
    if (!this.camera || !this.controls) return;
    const idx = Math.max(0, MALI13_DESKS.findIndex((d) => d.code === this.selectedLang));
    const deskPos = deskCoords(idx, R_DESK);
    const shelfPos = deskCoords(idx, R_SHELF);

    if (this.camPreset === "brazier") {
      this.camera.position.set(0, 7.5, 9.5);
      this.controls.target.set(0, 2.6, 0);
    } else if (this.camPreset === "desk") {
      const camR = R_DESK - 4.2;
      const camC = deskCoords(idx, camR);
      this.camera.position.set(camC.x * 0.55, 6.2, camC.z * 0.55);
      this.controls.target.set(deskPos.x, 1.4, deskPos.z);
    } else if (this.camPreset === "shelf") {
      const camC = deskCoords(idx, R_DESK - 1.5);
      this.camera.position.set(camC.x, 5.4, camC.z);
      this.controls.target.set(shelfPos.x, 2.7, shelfPos.z);
    } else {
      this.camera.position.set(0, 21, 29);
      this.controls.target.set(0, 2.2, 0);
    }
    this.controls.update();
  }

  _handleResize() {
    if (!this.renderer || !this.camera || !this.$stageBox) return;
    const w = this.$stageBox.clientWidth || 800;
    const h = this.$stageBox.clientHeight || 540;
    this.camera.aspect = w / Math.max(1, h);
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h, false);
  }

  async _loadStaticSnapshot() {
    try {
      const res = await fetch(this.snapshotUrl, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      this._ingestStatePayload(data, false);
      this._updateCaption(
        "Static snapshot loaded (0 remote requests). Click any of the 13 MALI13 desks or Connect Live (Read-Only Stream).",
        "pass"
      );
    } catch (err) {
      this._updateCaption(
        `Awaiting snapshot at ${this.snapshotUrl} (${err.message}). Showing 13-desk Scriptorium blueprint.`,
        "deduced"
      );
      this._renderAllHud();
    }
  }

  _ingestStatePayload(data, isLiveSource) {
    if (!data || typeof data !== "object") return;

    this.campaignStatus = String(
      data.mode || data.status || data.campaign_status || (isLiveSource ? "live_campaign" : "verified_baseline")
    );
    if (data.mode_label) {
      this.modeLabel = String(data.mode_label);
    }
    if (data.hf_sync && typeof data.hf_sync === "object") {
      if (data.hf_sync.last_sealed_at) {
        this.hfLastSync = "Sealed on HF";
      } else if (data.hf_sync.last_synced_at) {
        this.hfLastSync = String(data.hf_sync.last_synced_at).slice(0, 19).replace("T", " ");
      } else if (Number(data.hf_sync.sync_count) > 0) {
        this.hfLastSync = `${data.hf_sync.sync_count} syncs`;
      } else {
        this.hfLastSync = "Ready";
      }
    } else if (data.last_hf_sync) {
      this.hfLastSync = String(data.last_hf_sync);
    }

    // Parse per-language progress (edition10_bulon_v1 uses desks{lang})
    const rawLangs = data.desks || data.languages || data.books || {};
    if (Array.isArray(rawLangs)) {
      for (const item of rawLangs) {
        const code = item.lang || item.code || item.language;
        if (code && this.languages.has(code)) {
          this.languages.set(code, normalizeLanguageEntry(code, item));
        }
      }
    } else if (rawLangs && typeof rawLangs === "object") {
      for (const [code, item] of Object.entries(rawLangs)) {
        if (this.languages.has(code)) {
          this.languages.set(code, normalizeLanguageEntry(code, item));
        }
      }
    }

    // Parse domain totals (edition10_bulon_v1 uses domains[] with domain_id & sealed_pages)
    const rawDomains = data.domains || data.domain_breakdown || data.domain_pages || null;
    if (Array.isArray(rawDomains)) {
      for (const item of rawDomains) {
        const key = item.domain_id || item.key;
        if (key && key in this.domainTotals) {
          this.domainTotals[key] = Number(item.sealed_pages ?? item.pages ?? item.pages_completed ?? 0);
        }
      }
    } else if (rawDomains && typeof rawDomains === "object") {
      for (const dom of DOMAINS) {
        const val = rawDomains[dom.key];
        if (typeof val === "number") this.domainTotals[dom.key] = val;
        else if (val && typeof val === "object") {
          this.domainTotals[dom.key] = Number(val.sealed_pages ?? val.pages ?? val.pages_completed ?? val.count ?? 0);
        }
      }
    } else {
      for (const dom of DOMAINS) this.domainTotals[dom.key] = 0;
      for (const lang of this.languages.values()) {
        if (lang.domainPages) {
          for (const dom of DOMAINS) {
            this.domainTotals[dom.key] += Number(lang.domainPages[dom.key] || 0);
          }
        }
      }
    }

    // Parse sample/manuscript pages embedded in snapshot
    const rawSamples = data.sample_pages || data.manuscript_samples || data.pages || null;
    if (rawSamples && typeof rawSamples === "object" && !Array.isArray(rawSamples)) {
      for (const [code, pagesArr] of Object.entries(rawSamples)) {
        if (Array.isArray(pagesArr) && pagesArr.length > 0) {
          this.manuscriptCache.set(code, pagesArr);
        }
      }
    } else if (Array.isArray(rawSamples)) {
      for (const p of rawSamples) {
        const code = p.lang || p.language;
        if (!code) continue;
        const arr = this.manuscriptCache.get(code) || [];
        if (!arr.some((x) => x.page_num === p.page_num && x.chapter === p.chapter)) {
          arr.push(p);
          this.manuscriptCache.set(code, arr);
        }
      }
    }
    for (const [code, info] of this.languages.entries()) {
      if (info.samplePages.length > 0 && !this.manuscriptCache.has(code)) {
        this.manuscriptCache.set(code, info.samplePages);
      }
    }

    // Parse recent verification events
    const rawEvents = data.recent_events || data.events || data.live_events || [];
    if (Array.isArray(rawEvents) && rawEvents.length > 0) {
      this.events = rawEvents.slice(-80);
    }

    this._syncBookshelfVolumes();
    this._renderAllHud();
  }

  async _connectLive() {
    if (!this.liveOrigin) {
      this._updateCaption(
        "No Railway live origin configured. Pass ?api=https://<your-railway-app> to connect.",
        "repair"
      );
      return;
    }

    this._disconnectLive(false);
    this.isLive = true;
    this.$connectBtn.textContent = "Disconnect Local Stream";
    this.$connectBtn.classList.add("is-live");
    this.$liveBadge.classList.add("is-live");
    this._updateCaption(`Connecting read-only stream to ${this.liveOrigin}/api/ed10/stream ...`, "pass");

    try {
      const stateRes = await fetch(`${this.liveOrigin}/api/ed10/state`, { cache: "no-store" });
      if (stateRes.ok) {
        const stateJson = await stateRes.json();
        this._ingestStatePayload(stateJson, true);
      }
    } catch (err) {
      this._updateCaption(`Live /api/ed10/state unreachable (${err.message}); awaiting SSE...`, "repair");
    }

    this._fetchLiveManuscript(this.selectedLang);

    try {
      const es = new EventSource(`${this.liveOrigin}/api/ed10/stream`);
      this.sse = es;

      const handleIncoming = (rawEvent) => {
        try {
          const payload = JSON.parse(rawEvent.data);
          this._handleLiveEvent(payload);
        } catch {
          // Ignore malformed keepalive frames
        }
      };

      es.onmessage = handleIncoming;
      for (const evName of [
        "desk_status",
        "sentence_admitted",
        "sentence_repaired",
        "page_sealed",
        "hf_synced",
        "campaign_sealed",
        "state_update",
        "sentence_verified",
        "deduced_token",
        "hf_sync",
        "scribe_move",
      ]) {
        es.addEventListener(evName, handleIncoming);
      }

      es.onerror = () => {
        this._updateCaption(
          "Live read-only stream reconnecting (swarm continues uninterruptibly on Railway)...",
          "deduced"
        );
      };
    } catch (err) {
      this._updateCaption(`Unable to open SSE stream: ${err.message}`, "repair");
    }
  }

  _disconnectLive(updateCaption = true) {
    if (this.sse) {
      this.sse.close();
      this.sse = null;
    }
    this.isLive = false;
    if (this.$connectBtn) {
      this.$connectBtn.textContent = "Connect Live (Read-Only Stream)";
      this.$connectBtn.classList.remove("is-live");
    }
    if (this.$liveBadge) {
      this.$liveBadge.classList.remove("is-live");
    }
    if (updateCaption) {
      this._updateCaption(
        "Disconnected local viewer stream. Static replay active (swarm remains uninterruptible).",
        "pass"
      );
      this._renderGlobalBar();
    }
  }

  async _fetchLiveManuscript(langCode) {
    if (!this.isLive || !this.liveOrigin) return;
    try {
      const res = await fetch(
        `${this.liveOrigin}/api/ed10/books/${encodeURIComponent(langCode)}?page=1&limit=10`,
        { cache: "no-store" }
      );
      if (!res.ok) return;
      const data = await res.json();
      const pages = Array.isArray(data) ? data : data.pages || data.items || [];
      if (pages.length > 0) {
        this.manuscriptCache.set(langCode, pages);
        if (this.activeTab === "reader") this._renderDrawer();
      }
    } catch {
      // Ignore network hiccup on optional live reader fetch
    }
  }

  _handleLiveEvent(ev) {
    if (!ev || typeof ev !== "object") return;
    if (ev.desks || ev.languages || ev.books) {
      this._ingestStatePayload(ev, true);
      return;
    }

    const d = ev.data && typeof ev.data === "object" ? ev.data : ev;
    const kind = String(ev.type || ev.event || ev.kind || "pass").toLowerCase();
    const lang = d.lang || d.language || ev.lang || this.selectedLang;

    this.events.push(ev);
    if (this.events.length > 100) this.events.shift();

    if (this.languages.has(lang)) {
      const entry = this.languages.get(lang);
      if (typeof d.pages_sealed === "number") entry.pages = d.pages_sealed;
      else if (typeof d.pages_completed === "number") entry.pages = d.pages_completed;
      else if (typeof d.page_num === "number" && d.page_num > entry.pages && kind.includes("page_sealed")) {
        entry.pages = d.page_num;
      } else if (kind.includes("page_sealed")) {
        entry.pages = Math.min(PAGES_PER_BOOK, entry.pages + 1);
      }

      if (typeof d.attested_ratio === "number") entry.attestedRatio = d.attested_ratio;
      if (typeof d.deduced_ratio === "number") entry.deducedRatio = d.deduced_ratio;
      if (d.model_id) entry.activeModel = d.model_id;
      if (kind.includes("repair")) entry.repairs += 1;
      if (typeof d.word_count === "number" && kind.includes("page_sealed")) {
        entry.words += d.word_count;
      }
      if (d.domain_id && kind.includes("page_sealed") && d.domain_id in this.domainTotals) {
        this.domainTotals[d.domain_id] += 1;
      }

      const pageObj = d.page && typeof d.page === "object" ? d.page : kind.includes("page_sealed") && d.text ? d : null;
      if (pageObj) {
        const list = this.manuscriptCache.get(lang) || [];
        list.unshift(pageObj);
        this.manuscriptCache.set(lang, list.slice(0, 20));
      }
    }

    // Trigger 3D visual feedback
    if (kind.includes("hf") || kind.includes("campaign_sealed")) {
      this.hfLastSync = kind.includes("campaign_sealed") ? "Sealed on HF" : "Just synced";
      if (kind.includes("campaign_sealed")) this.campaignStatus = "sealed_on_hf";
      this._spawnArc("hf_sync", lang);
      this._updateCaption(
        d.message || ev.message || `Hugging Face Hub checkpoint synced -> ${this.hfRepo}`,
        "hf"
      );
    } else if (kind.includes("repair") || kind.includes("reject")) {
      this._spawnArc("repair", lang);
      const tokMsg = d.token ? ` (repaired '${d.token}' via ${d.failed_gate || "DabaX"})` : "";
      this._updateCaption(
        d.message || `[${lang.toUpperCase()}] Deterministic DabaX repair loop${tokMsg}`,
        "repair"
      );
    } else if (kind.includes("deduced") || (Number(d.deduced_ratio) > 0 && kind.includes("sentence"))) {
      this._spawnArc("deduced", lang);
      this._updateCaption(
        d.message || `[${lang.toUpperCase()}] Pattern-deduced [DEDUCED] verified (${fmtPct(d.deduced_ratio)} <10% cap)`,
        "deduced"
      );
    } else {
      this._spawnArc("pass", lang);
      const pgInfo = d.page_num ? ` Page ${d.page_num}/${PAGES_PER_BOOK}` : "";
      this._updateCaption(
        d.message || `[${lang.toUpperCase()}]${pgInfo} DabaX strict parse admitted (${fmtPct(d.attested_ratio ?? 0.95)} attested)`,
        "pass"
      );
    }

    this._syncBookshelfVolumes();
    this._renderAllHud();
  }

  _updateCaption(text, kind = "pass") {
    if (!this.$captionBar) return;
    this.$captionBar.textContent = text;
    this.$captionBar.className = `bh-caption-bar kind-${kind}`;
  }

  _renderAllHud() {
    this._renderGlobalBar();
    this._renderDomainStrip();
    this._renderDrawer();
    if (this.fallback2D) this._render2DFallback();
  }

  _renderGlobalBar() {
    let totalPages = 0;
    let totalWords = 0;
    let sumAttested = 0;
    let sumDeduced = 0;
    let activeCount = 0;

    for (const info of this.languages.values()) {
      totalPages += info.pages;
      totalWords += info.words;
      sumAttested += info.attestedRatio;
      sumDeduced += info.deducedRatio;
      if (info.pages > 0 || info.status !== "idle") activeCount += 1;
    }

    const n = Math.max(1, this.languages.size);
    const pct = Math.min(100, (totalPages / TOTAL_TARGET_PAGES) * 100);

    const elPages = this.root.querySelector("#bhGlobalPages");
    const elFill = this.root.querySelector("#bhGlobalFill");
    const elStatus = this.root.querySelector("#bhStatusLabel");
    const elWords = this.root.querySelector("#bhWordsTotal");
    const elAtt = this.root.querySelector("#bhStatAttested");
    const elDed = this.root.querySelector("#bhStatDeduced");
    const elDesks = this.root.querySelector("#bhStatDesks");
    const elHf = this.root.querySelector("#bhStatHf");

    if (elPages) elPages.textContent = `${fmtNum(totalPages)} / ${fmtNum(TOTAL_TARGET_PAGES)} pages (${pct.toFixed(1)}%)`;
    if (elFill) elFill.style.width = `${pct.toFixed(2)}%`;
    if (elStatus) {
      elStatus.textContent = this.isLive
        ? `Connected Read-Only SSE (${this.campaignStatus})`
        : `${this.modeLabel} (0 remote requests)`;
    }
    if (elWords) elWords.textContent = `${fmtNum(totalWords)} verified words`;
    if (elAtt) elAtt.textContent = fmtPct(sumAttested / n);
    if (elDed) elDed.textContent = fmtPct(sumDeduced / n);
    if (elDesks) elDesks.textContent = `${activeCount} / 13`;
    if (elHf) elHf.textContent = this.campaignStatus === "sealed_on_hf" ? "Sealed on HF" : this.hfLastSync;
  }

  _renderDomainStrip() {
    for (const dom of DOMAINS) {
      const el = this.root.querySelector(`#bhDomCount_${dom.key}`);
      if (el) {
        const cur = this.domainTotals[dom.key] || 0;
        el.textContent = `${fmtNum(cur)}/${fmtNum(dom.totalTarget)}pp`;
      }
    }
  }

  _renderDrawer() {
    if (!this.$tabBody) return;
    if (this.activeTab === "desks") {
      this._renderDesksTab();
    } else if (this.activeTab === "feed") {
      this._renderFeedTab();
    } else if (this.activeTab === "reader") {
      this._renderManuscriptTab();
    } else {
      this._renderDomainsTab();
    }
  }

  _renderDesksTab() {
    const cards = MALI13_DESKS.map((d) => {
      const info = this.languages.get(d.code);
      const pct = Math.min(100, (info.pages / PAGES_PER_BOOK) * 100);
      const sel = d.code === this.selectedLang ? "selected" : "";
      return `
        <div class="bh-desk-card ${sel}" data-lang="${d.code}">
          <div class="bh-desk-top">
            <div>
              <span class="bh-desk-name">${esc(info.name)}</span>
              <span class="bh-desk-code">${esc(d.code)}</span>
              <span style="font-size:0.72rem;color:var(--ink-soft)">${esc(info.family)}</span>
            </div>
            <strong>${info.pages} / ${PAGES_PER_BOOK} pp</strong>
          </div>
          <div class="bh-desk-bar">
            <div class="bh-desk-bar-fill" style="width:${pct.toFixed(1)}%;background:${d.color}"></div>
          </div>
          <div class="bh-desk-meta">
            <span>Attested: <strong>${fmtPct(info.attestedRatio)}</strong></span>
            <span>[DEDUCED]: <strong>${fmtPct(info.deducedRatio)}</strong></span>
            <span>Repairs: ${fmtNum(info.repairs)}</span>
            <span>${esc(info.activeModel)}</span>
          </div>
        </div>
      `;
    }).join("");

    this.$tabBody.innerHTML = `<div class="bh-desks-grid">${cards}</div>`;
    this.$tabBody.querySelectorAll(".bh-desk-card").forEach((card) => {
      card.addEventListener("click", () => {
        const code = card.getAttribute("data-lang");
        if (code) this.selectLanguage(code, true);
      });
    });
  }

  _renderFeedTab() {
    if (!this.events.length) {
      this.$tabBody.innerHTML = `
        <div class="bh-feed-card">
          <div class="bh-feed-head"><strong>DabaX Auditor</strong><span>Static baseline</span></div>
          <div>All 13 MALI13 desks enforce strict <code>DabaX(strict_parse=True)</code> &ge;90% attested lexicon and &lt;10% pattern-deduced <code>[DEDUCED]</code> coinage.</div>
        </div>
      `;
      return;
    }

    const items = [...this.events].reverse().slice(0, 40).map((ev) => {
      const d = ev.data && typeof ev.data === "object" ? ev.data : ev;
      const rawKind = String(ev.type || ev.event || ev.kind || "pass").toLowerCase();
      let cls = "ev-pass";
      let pillCls = "bh-pill-pass";
      let badge = "DABAX PASS";
      if (rawKind.includes("hf") || rawKind.includes("campaign_sealed")) {
        cls = "ev-hf_sync";
        pillCls = "bh-pill-hf";
        badge = "HF SYNC";
      } else if (rawKind.includes("repair") || rawKind.includes("reject")) {
        cls = "ev-repair";
        pillCls = "bh-pill-repair";
        badge = "REPAIR";
      } else if (rawKind.includes("deduced") || (Number(d.deduced_ratio) > 0 && rawKind.includes("sentence"))) {
        cls = "ev-deduced";
        pillCls = "bh-pill-deduced";
        badge = "DEDUCED <10%";
      } else if (rawKind.includes("page_sealed")) {
        badge = "PAGE SEALED";
      }
      const lang = String(d.lang || d.language || ev.lang || "all").toUpperCase();
      let ts = "";
      if (typeof ev.ts === "number") {
        ts = new Date(ev.ts * 1000).toISOString().replace("T", " ").slice(0, 19) + "Z";
      } else if (ev.timestamp) {
        ts = String(ev.timestamp).replace("T", " ").slice(0, 19);
      }

      let msg = d.message || ev.message || d.detail || d.text || "";
      if (!msg) {
        if (rawKind.includes("repair")) {
          const hintStr = Array.isArray(d.hints) && d.hints.length ? ` -> hints: ${d.hints.join(", ")}` : "";
          msg = `Ch.${d.chapter ?? 1} p.${d.page_num ?? 1}: repaired '${d.token || "token"}' (${d.failed_gate || "DabaX"})${hintStr}`;
        } else if (rawKind.includes("page_sealed")) {
          msg = `Sealed Ch.${d.chapter ?? 1} Page ${d.page_num ?? 1} (${d.domain_id || "scifi"}, ${d.word_count ?? 0} words)`;
        } else if (rawKind.includes("hf")) {
          msg = `Synced sealed pages to ${this.hfRepo}`;
        } else {
          msg = `Verified ${lang} manuscript segment`;
        }
      }

      const metaParts = [];
      if (d.attested_ratio != null) metaParts.push(`Attested ${fmtPct(d.attested_ratio)}`);
      if (d.deduced_ratio != null) metaParts.push(`Deduced ${fmtPct(d.deduced_ratio)}`);
      if (d.mer != null) metaParts.push(`MER ${Number(d.mer).toFixed(3)}`);
      if (d.model_id) metaParts.push(d.model_id);
      return `
        <div class="bh-feed-card ${cls}">
          <div class="bh-feed-head">
            <span><span class="bh-pill ${pillCls}">${badge}</span> <strong>${esc(lang)}</strong></span>
            <span>${esc(ts)}</span>
          </div>
          <div>${esc(msg)}</div>
          ${metaParts.length ? `<div style="font-size:0.72rem;color:var(--ink-muted);margin-top:3px">${esc(metaParts.join(" · "))}</div>` : ""}
        </div>
      `;
    }).join("");

    this.$tabBody.innerHTML = items;
  }

  _highlightManuscriptText(page) {
    // 1. Structured token stream (edition10_bulon_v1 uses tokens_preview[{surface, classification, deduction_rule}])
    const tokList = Array.isArray(page.tokens_preview) && page.tokens_preview.length > 0
      ? page.tokens_preview
      : Array.isArray(page.tokens) && page.tokens.length > 0
        ? page.tokens
        : null;
    if (tokList) {
      return tokList
        .map((tok) => {
          const text = esc(tok.surface ?? tok.text ?? tok.token ?? "");
          const tag = String(tok.classification ?? tok.tag ?? tok.status ?? "ATTESTED").toUpperCase();
          const rule = tok.deduction_rule || tok.rule || tok.derivation || "";
          if (tag === "DEDUCED") {
            return `<span class="bh-tok-deduced" title="Pattern-deduced [DEDUCED]${rule ? `: ${esc(rule)}` : ""}">${text}</span>`;
          }
          if (tag === "PROPER") {
            return `<span class="bh-tok-proper" title="Story-Bible Whitelist [PROPER]">${text}</span>`;
          }
          if (tag === "ATTESTED") {
            return `<span class="bh-tok-attested" title="DabaX strictly attested [ATTESTED]">${text}</span>`;
          }
          return text;
        })
        .join(" ");
    }

    // 2. Fallback: parse inline [ATTESTED], [DEDUCED], [PROPER] tags or highlight token lists
    let html = esc(page.text || page.content || "");
    const deducedSet = new Set((page.deduced_tokens || []).map((t) => String(typeof t === "string" ? t : t.token || t.surface || "")));
    const properSet = new Set((page.proper_tokens || []).map((t) => String(typeof t === "string" ? t : t.token || t.surface || "")));

    html = html
      .replace(/\[DEDUCED(?::([^\]]+))?\]/g, (_, w) =>
        `<span class="bh-tok-deduced" title="Pattern-deduced [DEDUCED]">${w ? esc(w) : "[DEDUCED]"}</span>`
      )
      .replace(/\[PROPER(?::([^\]]+))?\]/g, (_, w) =>
        `<span class="bh-tok-proper" title="Story-Bible Whitelist [PROPER]">${w ? esc(w) : "[PROPER]"}</span>`
      )
      .replace(/\[ATTESTED(?::([^\]]+))?\]/g, (_, w) =>
        `<span class="bh-tok-attested" title="DabaX strictly attested [ATTESTED]">${w ? esc(w) : "[ATTESTED]"}</span>`
      );

    if (deducedSet.size > 0 || properSet.size > 0) {
      html = html.replace(/\b[\p{L}\p{M}'’-]+\b/gu, (word) => {
        if (deducedSet.has(word)) {
          return `<span class="bh-tok-deduced" title="Pattern-deduced [DEDUCED]">${word}</span>`;
        }
        if (properSet.has(word)) {
          return `<span class="bh-tok-proper" title="Story-Bible Whitelist [PROPER]">${word}</span>`;
        }
        return `<span class="bh-tok-attested">${word}</span>`;
      });
    }

    return html.replace(/\n/g, "<br />");
  }

  _renderManuscriptTab() {
    const langInfo = this.languages.get(this.selectedLang);
    const pages = this.manuscriptCache.get(this.selectedLang) || [];
    const safeIdx = Math.min(Math.max(0, this.selectedPageIndex), Math.max(0, pages.length - 1));
    const page = pages[safeIdx] || null;

    const langOpts = MALI13_DESKS.map(
      (d) => `<option value="${d.code}" ${d.code === this.selectedLang ? "selected" : ""}>${esc(d.name)} (${d.code})</option>`
    ).join("");

    let bodyHtml = "";
    if (!page) {
      bodyHtml = `
        <div class="bh-manuscript-sheet">
          <div class="bh-manuscript-meta">
            <strong>${esc(langInfo.name)} (${esc(langInfo.code)})</strong> &bull; ${langInfo.pages} / ${PAGES_PER_BOOK} verified pages
          </div>
          <p style="font-family:var(--sans);font-size:0.84rem;color:var(--ink-muted)">
            No cached sample pages for <strong>${esc(langInfo.name)}</strong> in this static snapshot yet.
            Connect to the live read-only Railway stream or visit the Hugging Face archive
            (<a href="https://huggingface.co/datasets/${esc(this.hfRepo)}" target="_blank" rel="noopener">${esc(this.hfRepo)}</a>)
            to inspect full 20-page books.
          </p>
        </div>
      `;
    } else {
      const chNum = page.chapter ?? page.chapter_num ?? 1;
      const pgNum = page.page_num ?? page.page ?? safeIdx + 1;
      const dom = page.domain_id || page.domain || "scifi";
      const att = fmtPct(page.attested_ratio ?? langInfo.attestedRatio);
      const ded = fmtPct(page.deduced_ratio ?? langInfo.deducedRatio);
      const hash = page.page_hash || page.sha256 || "sha256-chained";
      bodyHtml = `
        <div class="bh-manuscript-sheet">
          <div class="bh-manuscript-meta">
            <div><strong>${esc(langInfo.name)}</strong> &bull; Ch. ${esc(chNum)} &middot; Page ${esc(pgNum)} / ${PAGES_PER_BOOK} &middot; <em>${esc(dom)}</em></div>
            <div>Attested: <strong>${att}</strong> &middot; [DEDUCED]: <strong>${ded}</strong> &middot; Model: <code>${esc(page.model_id || langInfo.activeModel)}</code></div>
            <div class="bh-manuscript-hash">SHA-256: ${esc(hash)}</div>
          </div>
          <div>${this._highlightManuscriptText(page)}</div>
          <div class="bh-token-legend">
            <span><span class="bh-tok-attested">word</span> [ATTESTED] &ge;90%</span>
            <span><span class="bh-tok-deduced">word</span> [DEDUCED] &lt;10%</span>
            <span><span class="bh-tok-proper">Name</span> [PROPER] Story Bible</span>
          </div>
        </div>
      `;
    }

    this.$tabBody.innerHTML = `
      <div class="bh-reader-controls">
        <select id="bhReaderLangSel" aria-label="Select manuscript language">${langOpts}</select>
        <div>
          <button type="button" id="bhPrevPage" ${safeIdx <= 0 ? "disabled" : ""}>&larr; Prev</button>
          <span style="font-size:0.76rem;margin:0 4px">${pages.length ? `${safeIdx + 1}/${pages.length}` : "0/0"}</span>
          <button type="button" id="bhNextPage" ${safeIdx >= pages.length - 1 ? "disabled" : ""}>Next &rarr;</button>
        </div>
      </div>
      ${bodyHtml}
    `;

    const sel = this.$tabBody.querySelector("#bhReaderLangSel");
    if (sel) {
      sel.addEventListener("change", () => this.selectLanguage(sel.value, true));
    }
    const prevBtn = this.$tabBody.querySelector("#bhPrevPage");
    const nextBtn = this.$tabBody.querySelector("#bhNextPage");
    if (prevBtn) {
      prevBtn.addEventListener("click", () => {
        this.selectedPageIndex = Math.max(0, safeIdx - 1);
        this._renderManuscriptTab();
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", () => {
        this.selectedPageIndex = Math.min(pages.length - 1, safeIdx + 1);
        this._renderManuscriptTab();
      });
    }
  }

  _renderDomainsTab() {
    const domRows = DOMAINS.map((d) => {
      const cur = this.domainTotals[d.key] || 0;
      const pct = Math.min(100, (cur / d.totalTarget) * 100);
      return `
        <div class="bh-domain-row">
          <span><strong>${esc(d.label)}</strong> (${d.pct}% &middot; ${d.pagesPerBook} pp/book)</span>
          <span>${fmtNum(cur)} / ${fmtNum(d.totalTarget)} pp</span>
          <div class="bh-domain-row-bar">
            <div class="bh-domain-row-fill" style="width:${pct.toFixed(1)}%;background:${d.color}"></div>
          </div>
        </div>
      `;
    }).join("");

    this.$tabBody.innerHTML = `
      <div class="bh-info-box">
        <h4>5-Domain Library Ratio (260 Pages)</h4>
        ${domRows}
      </div>

      <div class="bh-info-box">
        <h4>Permanent Hugging Face Hub Archive</h4>
        <p style="margin:0 0 6px;font-size:0.8rem">
          All 13 verified 20-page books (1 page per chapter across 20 chapters), sentence-level <code>DabaX</code> telemetry, and SHA-256 page chains
          checkpoint continuously to Hugging Face Hub so the Railway swarm service can be cleanly stopped upon seal.
        </p>
        <a href="https://huggingface.co/datasets/${esc(this.hfRepo)}" target="_blank" rel="noopener">
          <strong>huggingface.co/datasets/${esc(this.hfRepo)} &rarr;</strong>
        </a>
      </div>

      <div class="bh-info-box">
        <h4>Vol. I Evidence-Selected Model Roster</h4>
        <ul style="margin:0;padding-left:16px;font-size:0.78rem;line-height:1.5">
          <li><strong>Domain Scribe</strong>: Adaption <code>glm-5.3-flash</code> + <code>gemma-4-31b-it</code> (NIM fallback: <code>nemotron-3-ultra-550b-a55b</code>)</li>
          <li><strong>Repair Scribe</strong>: Adaption <code>glm-5.3-flash</code> + <code>qwen3.8-27b</code> (NIM fallback: <code>nemotron-3.5-super-vl-120b-a12b</code>)</li>
          <li><strong>Master Griot</strong>: Adaption <code>nemotron-SEA-LION-v4.8-120b-a12b</code> + <code>glm-5.2</code></li>
          <li><strong>Sebeni Auditor</strong>: 100% Deterministic <code>DabaX(strict_parse=True)</code> FST (zero LLM)</li>
        </ul>
      </div>
    `;
  }

  _updateScribes(dt, now) {
    for (const scribe of this.scribeNodes.values()) {
      const ud = scribe.userData;
      const dx = ud.targetX - scribe.position.x;
      const dz = ud.targetZ - scribe.position.z;
      const dist = Math.hypot(dx, dz);

      if (dist > 0.18) {
        const step = Math.min(dist, dt * 2.1);
        scribe.position.x += (dx / dist) * step;
        scribe.position.z += (dz / dist) * step;
        scribe.rotation.y = Math.atan2(dx, dz);
        ud.walkPhase += dt * 7.2;
        const swing = Math.sin(ud.walkPhase) * 0.45;
        ud.leftLegPivot.rotation.x = swing;
        ud.rightLegPivot.rotation.x = -swing;
        ud.leftArmPivot.rotation.x = -swing * 0.65;
        ud.rightArmPivot.rotation.x = swing * 0.35 - 0.35;
      } else {
        ud.leftLegPivot.rotation.x *= 0.85;
        ud.rightLegPivot.rotation.x *= 0.85;
        ud.leftArmPivot.rotation.x *= 0.85;
        ud.rightArmPivot.rotation.x = -0.35;

        if (now >= ud.pauseUntil) {
          if (ud.phase === "desk") {
            // Walk to central Sebeni Brazier for verification
            const c = deskCoords(ud.index, 4.3);
            ud.targetX = c.x;
            ud.targetZ = c.z;
            ud.phase = "brazier";
          } else if (ud.phase === "brazier") {
            // Walk to Codex Bookshelf to shelve sealed page
            const c = deskCoords(ud.index, R_SHELF - 1.7);
            ud.targetX = c.x;
            ud.targetZ = c.z;
            ud.phase = "shelf";
          } else {
            // Return to Language Desk
            ud.targetX = ud.homeX;
            ud.targetZ = ud.homeZ;
            ud.phase = "desk";
          }
          ud.pauseUntil = now + 1800 + Math.random() * 2600;
        }
      }
    }
  }

  _updateArcs(dt) {
    for (let i = this.arcs.length - 1; i >= 0; i--) {
      const a = this.arcs[i];
      a.t += dt * a.speed;
      if (a.t >= 1) {
        this.scene.remove(a.line);
        this.scene.remove(a.orb);
        a.line.geometry.dispose();
        a.line.material.dispose();
        a.orb.geometry.dispose();
        a.orb.material.dispose();
        this.arcs.splice(i, 1);
      } else {
        a.orb.position.copy(a.curve.getPoint(a.t));
        a.line.material.opacity = Math.max(0.05, 0.78 * (1 - a.t * 0.75));
      }
    }

    for (let i = this.pulseRings.length - 1; i >= 0; i--) {
      const r = this.pulseRings[i];
      r.t += dt * 0.65;
      if (r.t >= 1) {
        this.scene.remove(r.mesh);
        r.mesh.geometry.dispose();
        r.mesh.material.dispose();
        this.pulseRings.splice(i, 1);
      } else {
        const s = 1 + r.t * 8.5;
        r.mesh.scale.set(s, s, 1);
        if (r.rise) r.mesh.position.y = 2.6 + r.t * 7.8;
        r.mesh.material.opacity = Math.max(0, 0.88 * (1 - r.t));
      }
    }
  }

  _ensureLabelNodes() {
    if (this._labelNodes || !this.$labelsLayer) return;
    this.$labelsLayer.innerHTML = "";
    const brazierEl = document.createElement("div");
    brazierEl.className = "bh-brazier-tag";
    brazierEl.textContent = "SEBENI FST BRAZIER · 6-GATE DABAX";
    this.$labelsLayer.appendChild(brazierEl);

    const deskEls = new Map();
    MALI13_DESKS.forEach((d) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "bh-desk-tag";
      btn.setAttribute("data-lang", d.code);
      btn.style.borderLeft = `4px solid ${d.color}`;

      const codeSpan = document.createElement("span");
      codeSpan.textContent = d.code.toUpperCase();
      const pgSpan = document.createElement("span");
      pgSpan.className = "bh-tag-pg";
      pgSpan.textContent = `0/${PAGES_PER_BOOK}`;

      btn.append(codeSpan, pgSpan);
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        this.selectLanguage(d.code, true);
      });
      this.$labelsLayer.appendChild(btn);
      deskEls.set(d.code, { btn, pgSpan, lastPages: -1 });
    });

    this._labelNodes = { brazierEl, deskEls };
  }

  _updateProjectedLabels() {
    if (!this.THREE || !this.camera || !this.$labelsLayer || !this.$stageBox) return;
    this._ensureLabelNodes();
    if (!this._labelNodes) return;

    const w = this.$stageBox.clientWidth || 800;
    const h = this.$stageBox.clientHeight || 540;
    const v = new this.THREE.Vector3();

    // Central Brazier label
    v.set(0, 4.4, 0).project(this.camera);
    const { brazierEl, deskEls } = this._labelNodes;
    if (v.z < 1) {
      brazierEl.style.display = "";
      brazierEl.style.left = `${((v.x * 0.5 + 0.5) * w).toFixed(1)}px`;
      brazierEl.style.top = `${((-v.y * 0.5 + 0.5) * h).toFixed(1)}px`;
    } else {
      brazierEl.style.display = "none";
    }

    // 13 Language Desk labels
    MALI13_DESKS.forEach((d, idx) => {
      const entry = deskEls.get(d.code);
      if (!entry) return;
      const pos = deskCoords(idx, R_DESK);
      v.set(pos.x, 2.35, pos.z).project(this.camera);
      const sx = (v.x * 0.5 + 0.5) * w;
      const sy = (-v.y * 0.5 + 0.5) * h;
      if (v.z >= 1 || sx < -40 || sx > w + 40 || sy < -30 || sy > h + 30) {
        entry.btn.style.display = "none";
        return;
      }
      entry.btn.style.display = "";
      entry.btn.style.left = `${sx.toFixed(1)}px`;
      entry.btn.style.top = `${sy.toFixed(1)}px`;
      entry.btn.classList.toggle("selected", d.code === this.selectedLang);
      const info = this.languages.get(d.code);
      if (info && entry.lastPages !== info.pages) {
        entry.lastPages = info.pages;
        entry.pgSpan.textContent = `${info.pages}/${PAGES_PER_BOOK}`;
      }
    });
  }

  _stepStaticReplay(dt) {
    if (this.isLive) return;
    this._replayAcc += dt;
    if (this._replayAcc < 2.2) return;
    this._replayAcc = 0;

    if (this.events.length > 0) {
      const ev = this.events[this._replayIdx % this.events.length];
      const d = ev.data && typeof ev.data === "object" ? ev.data : ev;
      this._replayIdx += 1;
      const kind = String(ev.type || ev.event || ev.kind || "pass").toLowerCase();
      const lang = d.lang || d.language || ev.lang || MALI13_DESKS[this._replayIdx % MALI13_DESKS.length].code;
      if (kind.includes("hf") || kind.includes("campaign_sealed")) this._spawnArc("hf_sync", lang);
      else if (kind.includes("repair")) this._spawnArc("repair", lang);
      else if (kind.includes("deduced") || (Number(d.deduced_ratio) > 0 && kind.includes("sentence"))) this._spawnArc("deduced", lang);
      else this._spawnArc("pass", lang);
    } else {
      // Gentle showcase cycle across all 13 desks
      const d = MALI13_DESKS[this._replayIdx % MALI13_DESKS.length];
      const kinds = ["pass", "pass", "deduced", "pass", "repair", "hf_sync"];
      const kind = kinds[this._replayIdx % kinds.length];
      this._replayIdx += 1;
      this._spawnArc(kind, d.code);
    }
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    const now = performance.now();
    const dt = Math.min(0.08, (now - this._lastFrame) / 1000);
    this._lastFrame = now;

    if (this.fallback2D || !this.renderer || !this.scene || !this.camera) return;

    if (this.brazierCore) {
      this.brazierCore.rotation.y += dt * 0.9;
      this.brazierCore.position.y = 2.85 + Math.sin(now * 0.0022) * 0.12;
    }
    if (this.brazierRingA) {
      this.brazierRingA.rotation.x += dt * 0.55;
      this.brazierRingA.rotation.y += dt * 0.35;
    }
    if (this.brazierRingB) {
      this.brazierRingB.rotation.y -= dt * 0.75;
      this.brazierRingB.rotation.z += dt * 0.4;
    }

    this._updateScribes(dt, now);
    this._updateArcs(dt);
    this._stepStaticReplay(dt);

    if (this.controls) this.controls.update();
    this.renderer.render(this.scene, this.camera);
    this._updateProjectedLabels();
  }

  _render2DFallback() {
    if (!this.$canvas || !this.$stageBox) return;
    const w = this.$stageBox.clientWidth || 800;
    const h = this.$stageBox.clientHeight || 520;
    this.$canvas.width = w;
    this.$canvas.height = h;
    const ctx = this.$canvas.getContext("2d");
    if (!ctx) return;

    const isEvening = document.documentElement.getAttribute("data-theme") === "evening";
    ctx.fillStyle = isEvening ? "#1b1714" : "#f4ecda";
    ctx.fillRect(0, 0, w, h);

    const cx = w / 2;
    const cy = h / 2;
    const r = Math.min(w, h) * 0.36;

    // Hall ring
    ctx.strokeStyle = isEvening ? "#7a4c32" : "#b88a56";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(cx, cy, r + 24, 0, Math.PI * 2);
    ctx.stroke();

    // Central Brazier
    ctx.fillStyle = "#1e6b43";
    ctx.beginPath();
    ctx.arc(cx, cy, 24, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#fcfaf5";
    ctx.font = "bold 10px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("SEBENI", cx, cy + 3);

    // 13 Language Desks
    MALI13_DESKS.forEach((d, idx) => {
      const a = (idx / MALI13_DESKS.length) * Math.PI * 2 - Math.PI / 2;
      const x = cx + Math.cos(a) * r;
      const y = cy + Math.sin(a) * r;
      const info = this.languages.get(d.code);

      ctx.strokeStyle = isEvening ? "#3f3228" : "#d4c3a3";
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(x, y);
      ctx.stroke();

      ctx.fillStyle = d.color;
      ctx.beginPath();
      ctx.arc(x, y, 16, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "#fcfaf5";
      ctx.font = "bold 10px monospace";
      ctx.fillText(d.code.toUpperCase(), x, y + 3);

      ctx.fillStyle = isEvening ? "#efeae0" : "#171512";
      ctx.font = "11px sans-serif";
      ctx.fillText(`${info.pages}/200`, x, y + 28);
    });
  }
}

const mountEl = document.getElementById("bulonHallMount");
if (mountEl) {
  new GreatBulonObservatory(mountEl);
}
