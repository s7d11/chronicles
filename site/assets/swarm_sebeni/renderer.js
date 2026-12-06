/**
 * Swarm-Sebeni Memory-Optimized 3D Three.js Sudano-Sahelian Village Renderer.
 *
 * RAM / GPU optimizations:
 * - Shared Geometry & Material pool (created once, reused across all 48 agents, 128 plots, 16 nodes)
 * - Cached CanvasTexture energy bars keyed by (tier, arch, 10%-bucket) at compact 96x32px
 * - Strict .dispose() on dynamic parabolic utterance tubes every frame
 * - Signature-guarded resource node updates (only rebuilds on Tick 7,500 shock)
 * - Automatic requestAnimationFrame pause when tab is hidden + capped 1.5x DPR + 512px shadows
 */

const GRID_SIZE = 16;
const HALF = GRID_SIZE / 2;

const ARCH_COLORS = {
  scout: 0x9a6314,
  artisan: 0x1e5c3a,
  relay: 0x1b4d6e,
  planner: 0x8c1d24,
};

const PALETTE_LIGHT = {
  sky: 0xf5f1e6,
  fog: 0xf5f1e6,
  ground: 0xe9dec4,
  quads: [0xefe5ce, 0xe7dbc0, 0xecdfc6, 0xe3d6b8],
  grid: 0x8d816c,
  deed: 0xc28b38,
  banco: 0xd4b27a,
  bancoDark: 0xb08a52,
  thatch: 0x9c7b43,
  sunColor: 0xfff5e0,
  hemiSky: 0xfffaf0,
  hemiGround: 0xb99d72,
  validArc: 0x1e5c3a,
  invalidArc: 0x8c1d24,
  contractArc: 0x1b4d6e,
};

const PALETTE_DARK = {
  sky: 0x161412,
  fog: 0x161412,
  ground: 0x221d17,
  quads: [0x241f18, 0x1f1b15, 0x221d17, 0x1d1914],
  grid: 0x544b3e,
  deed: 0xd4a34a,
  banco: 0x8b6f47,
  bancoDark: 0x6b5333,
  thatch: 0x6f5830,
  sunColor: 0xd8c39e,
  hemiSky: 0x453b2e,
  hemiGround: 0x181410,
  validArc: 0x4ca973,
  invalidArc: 0xe05a63,
  contractArc: 0x5899c4,
};

export class VillageRenderer {
  constructor(canvas) {
    this.canvas = canvas;
    this.lastFrame = null;
    this.THREE = null;
    this.scene = null;
    this.camera = null;
    this.renderer = null;
    this.controls = null;
    this.ready = false;
    this.cameraMode = "overview";
    this.clockT = 0;

    this.agentMeshes = new Map();
    this.plotMeshes = new Map();
    this.energyTexCache = new Map();
    this.lastResourceSig = "";
    this.lastTheme = "";

    this.geo = {};
    this.mat = {};
    this.resourceGroup = null;
    this.arcGroup = null;
    this.quadMeshes = [];
    this.sunLight = null;
    this.hemiLight = null;

    this._initThree();
  }

  _themeName() {
    return document.documentElement.getAttribute("data-theme") === "evening" ? "evening" : "newsprint";
  }

  _palette() {
    return this._themeName() === "evening" ? PALETTE_DARK : PALETTE_LIGHT;
  }

  _getEnergyTexture(energy, maxEnergy, tier, arch) {
    const THREE = this.THREE;
    const ratio = Math.max(0, Math.min(1, Number(energy ?? 10) / Math.max(1, Number(maxEnergy ?? 15))));
    const pct = Math.round(ratio * 10) * 10; // 10% buckets -> small bounded cache
    const shortArch = (arch || "").slice(0, 3).toUpperCase();
    const key = `${tier}_${shortArch}_${pct}`;
    if (this.energyTexCache.has(key)) {
      return this.energyTexCache.get(key);
    }

    const c = document.createElement("canvas");
    c.width = 96;
    c.height = 32;
    const ctx = c.getContext("2d");

    ctx.fillStyle = "rgba(24, 22, 19, 0.84)";
    ctx.fillRect(2, 2, 92, 28);

    ctx.fillStyle = tier >= 3 ? "#f6c945" : tier >= 2 ? "#7cc0eb" : tier >= 1 ? "#6ee09c" : "#d8d0c2";
    ctx.font = "700 10px sans-serif";
    ctx.fillText(`T${tier} ${shortArch}`, 7, 14);

    ctx.fillStyle = "#fbf8f0";
    ctx.textAlign = "right";
    ctx.fillText(`${pct}%`, 89, 14);
    ctx.textAlign = "left";

    ctx.fillStyle = "rgba(255,255,255,0.2)";
    ctx.fillRect(7, 19, 82, 6);
    ctx.fillStyle = pct > 55 ? "#38b26b" : pct > 25 ? "#e09f24" : "#d93842";
    ctx.fillRect(7, 19, Math.max(2, Math.round(82 * (pct / 100))), 6);

    const tex = new THREE.CanvasTexture(c);
    tex.minFilter = THREE.LinearFilter;
    tex.generateMipmaps = false;
    this.energyTexCache.set(key, tex);
    return tex;
  }

  _initSharedPools() {
    const THREE = this.THREE;
    const pal = this._palette();

    // Shared geometries (allocated once, never duplicated)
    this.geo = {
      leg: new THREE.CylinderGeometry(0.05, 0.045, 0.34, 5),
      torso: new THREE.ConeGeometry(0.2, 0.56, 7),
      arm: new THREE.CylinderGeometry(0.036, 0.034, 0.3, 5),
      head: new THREE.SphereGeometry(0.14, 8, 8),
      sash: new THREE.TorusGeometry(0.135, 0.03, 5, 10),
      staff: new THREE.CylinderGeometry(0.02, 0.02, 1.12, 5),
      crown: new THREE.ConeGeometry(0.125, 0.19, 5),
      aura: new THREE.RingGeometry(0.42, 0.52, 16),
      rejectRing: new THREE.RingGeometry(0.32, 0.5, 14),
      resource: new THREE.DodecahedronGeometry(0.22, 0),
      plinth: new THREE.BoxGeometry(0.92, 0.08, 0.92),
      hut: new THREE.CylinderGeometry(0.22, 0.25, 0.36, 8),
      roof: new THREE.ConeGeometry(0.28, 0.24, 8),
      wing: new THREE.BoxGeometry(0.46, 0.32, 0.24),
      wallNS: new THREE.BoxGeometry(0.88, 0.16, 0.06),
      wallEW: new THREE.BoxGeometry(0.06, 0.16, 0.88),
      silo: new THREE.CylinderGeometry(0.16, 0.19, 0.44, 8),
      siloCap: new THREE.ConeGeometry(0.21, 0.18, 8),
      bridgeE: new THREE.BoxGeometry(0.45, 0.1, 0.22),
      bridgeS: new THREE.BoxGeometry(0.22, 0.1, 0.45),
      stories: [0, 1, 2, 3, 4].map((lvl) => {
        const w = Math.max(0.18, 0.42 - lvl * 0.055);
        return new THREE.BoxGeometry(w, 0.34, w);
      }),
      toron: new THREE.CylinderGeometry(0.014, 0.014, 0.48, 4),
      lantern: new THREE.SphereGeometry(0.072, 6, 6),
      spire: new THREE.ConeGeometry(0.11, 0.28, 5),
    };

    // Shared materials (mutated in-place on theme toggle)
    this.mat = {
      skin: new THREE.MeshLambertMaterial({ color: 0x5c3a21 }),
      sash: new THREE.MeshLambertMaterial({ color: 0xd9a74a }),
      staff: new THREE.MeshLambertMaterial({ color: 0x3b2a1a }),
      crown: new THREE.MeshLambertMaterial({ color: 0xf6c945, emissive: 0x6b4b00 }),
      aura: new THREE.MeshBasicMaterial({ color: 0xf6c945, side: THREE.DoubleSide, transparent: true, opacity: 0.5 }),
      deed: new THREE.MeshLambertMaterial({ color: pal.deed }),
      banco: new THREE.MeshLambertMaterial({ color: pal.banco }),
      bancoDark: new THREE.MeshLambertMaterial({ color: pal.bancoDark }),
      thatch: new THREE.MeshLambertMaterial({ color: pal.thatch }),
      timber: new THREE.MeshLambertMaterial({ color: 0x4b3621 }),
      lantern: new THREE.MeshBasicMaterial({ color: 0xffc857 }),
      spire: new THREE.MeshLambertMaterial({ color: 0xf6c945 }),
      validArc: new THREE.MeshBasicMaterial({ color: pal.validArc, transparent: true, opacity: 0.85 }),
      invalidArc: new THREE.MeshBasicMaterial({ color: pal.invalidArc, side: THREE.DoubleSide, transparent: true, opacity: 0.85 }),
      contractArc: new THREE.MeshBasicMaterial({ color: pal.contractArc, transparent: true, opacity: 0.85 }),
      arch: Object.fromEntries(
        Object.entries(ARCH_COLORS).map(([k, col]) => [k, new THREE.MeshLambertMaterial({ color: col })])
      ),
      res: {
        clay: new THREE.MeshLambertMaterial({ color: 0xb55d35 }),
        timber: new THREE.MeshLambertMaterial({ color: 0x2e6b3e }),
        stone: new THREE.MeshLambertMaterial({ color: 0x6b757d }),
        ochre: new THREE.MeshLambertMaterial({ color: 0xc98a1e }),
      },
    };
  }

  async _initThree() {
    try {
      const THREE = await import("https://esm.sh/three@0.170.0");
      const { OrbitControls } = await import(
        "https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js"
      );
      this.THREE = THREE;
      this._initSharedPools();

      const pal = this._palette();
      this.lastTheme = this._themeName();

      this.scene = new THREE.Scene();
      this.scene.background = new THREE.Color(pal.sky);
      this.scene.fog = new THREE.FogExp2(pal.fog, 0.013);

      const rect = this.canvas.getBoundingClientRect();
      const w = Math.max(320, Math.floor(rect.width || 720));
      const h = Math.max(320, Math.floor(rect.height || 520));

      this.camera = new THREE.PerspectiveCamera(44, w / h, 0.1, 120);
      this.camera.position.set(14.5, 13.5, 15.5);

      this.renderer = new THREE.WebGLRenderer({
        canvas: this.canvas,
        antialias: true,
        powerPreference: "low-power",
      });
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
      this.renderer.setSize(w, h, false);
      this.renderer.shadowMap.enabled = true;
      this.renderer.shadowMap.type = THREE.BasicShadowMap;

      this.controls = new OrbitControls(this.camera, this.renderer.domElement);
      this.controls.enableDamping = true;
      this.controls.dampingFactor = 0.08;
      this.controls.maxPolarAngle = Math.PI * 0.46;
      this.controls.minDistance = 5;
      this.controls.maxDistance = 36;
      this.controls.target.set(0, 0.6, 0);

      this.hemiLight = new THREE.HemisphereLight(pal.hemiSky, pal.hemiGround, 1.0);
      this.scene.add(this.hemiLight);

      this.sunLight = new THREE.DirectionalLight(pal.sunColor, 1.25);
      this.sunLight.position.set(14, 22, 10);
      this.sunLight.castShadow = true;
      this.sunLight.shadow.mapSize.set(512, 512);
      this.sunLight.shadow.camera.near = 2;
      this.sunLight.shadow.camera.far = 50;
      this.sunLight.shadow.camera.left = -13;
      this.sunLight.shadow.camera.right = 13;
      this.sunLight.shadow.camera.top = 13;
      this.sunLight.shadow.camera.bottom = -13;
      this.scene.add(this.sunLight);

      this._buildVillageTerrain();

      this.resourceGroup = new THREE.Group();
      this.scene.add(this.resourceGroup);

      this.arcGroup = new THREE.Group();
      this.scene.add(this.arcGroup);

      this.ready = true;
      window.addEventListener("resize", () => this.resize());

      if (this.lastFrame) {
        this.render(this.lastFrame);
      }
      this._animate();
    } catch (err) {
      console.error("Swarm-Sebeni Three.js init failed:", err);
    }
  }

  _buildVillageTerrain() {
    const THREE = this.THREE;
    const pal = this._palette();

    const apron = new THREE.Mesh(
      new THREE.CylinderGeometry(18.5, 19.2, 0.6, 32),
      new THREE.MeshLambertMaterial({ color: pal.ground })
    );
    apron.position.y = -0.35;
    apron.receiveShadow = true;
    this.scene.add(apron);

    const qOffsets = [[-4, -4], [4, -4], [-4, 4], [4, 4]];
    for (let q = 0; q < 4; q++) {
      const tile = new THREE.Mesh(
        new THREE.BoxGeometry(7.92, 0.14, 7.92),
        new THREE.MeshLambertMaterial({ color: pal.quads[q] })
      );
      tile.position.set(qOffsets[q][0], -0.05, qOffsets[q][1]);
      tile.receiveShadow = true;
      this.scene.add(tile);
      this.quadMeshes.push(tile);
    }

    const grid = new THREE.GridHelper(GRID_SIZE, GRID_SIZE, pal.deed, pal.grid);
    grid.position.y = 0.03;
    grid.material.opacity = 0.25;
    grid.material.transparent = true;
    this.scene.add(grid);

    const trunkGeo = new THREE.CylinderGeometry(0.22, 0.42, 1.5, 6);
    const trunkMat = new THREE.MeshLambertMaterial({ color: 0x6f553b });
    const canopyGeo = new THREE.DodecahedronGeometry(0.85, 0);
    const canopyMat = new THREE.MeshLambertMaterial({ color: 0x3b6e44 });

    const treeCoords = [
      [0, 0, 1.1],
      [-9.8, -8.5, 0.95], [9.6, -9.0, 1.0], [-10.2, 8.8, 0.9], [10.0, 9.2, 1.05],
      [-10.8, -0.5, 0.85], [10.6, 0.8, 0.85], [0.4, -10.5, 0.9], [-0.8, 10.4, 0.9],
    ];
    for (const [tx, tz, sc] of treeCoords) {
      const g = new THREE.Group();
      const trunk = new THREE.Mesh(trunkGeo, trunkMat);
      trunk.position.y = 0.75;
      trunk.castShadow = true;
      const c1 = new THREE.Mesh(canopyGeo, canopyMat);
      c1.scale.set(1.25, 0.65, 1.25);
      c1.position.y = 1.7;
      c1.castShadow = true;
      g.add(trunk, c1);
      g.scale.setScalar(sc);
      g.position.set(tx, 0, tz);
      this.scene.add(g);
    }
  }

  _createVillagerMesh(agent) {
    const THREE = this.THREE;
    const group = new THREE.Group();
    const robeMat = this.mat.arch[agent.arch] || this.mat.arch.relay;

    const legL = new THREE.Mesh(this.geo.leg, this.mat.skin);
    legL.position.set(-0.08, 0.17, 0);
    const legR = new THREE.Mesh(this.geo.leg, this.mat.skin);
    legR.position.set(0.08, 0.17, 0);

    const torso = new THREE.Mesh(this.geo.torso, robeMat);
    torso.position.y = 0.54;
    torso.castShadow = true;

    const armL = new THREE.Mesh(this.geo.arm, robeMat);
    armL.position.set(-0.2, 0.58, 0);
    armL.rotation.z = 0.25;
    const armR = new THREE.Mesh(this.geo.arm, robeMat);
    armR.position.set(0.2, 0.58, 0);
    armR.rotation.z = -0.25;

    const head = new THREE.Mesh(this.geo.head, this.mat.skin);
    head.position.y = 0.94;

    const sash = new THREE.Mesh(this.geo.sash, this.mat.sash);
    sash.rotation.x = Math.PI / 2;
    sash.position.y = 1.03;
    sash.visible = false;

    const staff = new THREE.Mesh(this.geo.staff, this.mat.staff);
    staff.position.set(0.26, 0.58, 0.05);
    staff.visible = false;

    const crown = new THREE.Mesh(this.geo.crown, this.mat.crown);
    crown.position.y = 1.15;
    crown.visible = false;

    const aura = new THREE.Mesh(this.geo.aura, this.mat.aura);
    aura.rotation.x = -Math.PI / 2;
    aura.position.y = 0.06;
    aura.visible = false;

    const tex = this._getEnergyTexture(agent.energy, agent.max_energy, agent.tier, agent.arch);
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false }));
    sprite.position.set(0, 1.52, 0);
    sprite.scale.set(1.25, 0.42, 1);

    group.add(legL, legR, torso, armL, armR, head, sash, staff, crown, aura, sprite);

    const wx = (agent.x ?? 8) - HALF;
    const wz = (agent.z ?? 8) - HALF;
    group.position.set(wx, 0.04, wz);

    group.userData = {
      id: agent.id,
      arch: agent.arch,
      legL,
      legR,
      armL,
      armR,
      sash,
      staff,
      crown,
      aura,
      sprite,
      targetX: wx,
      targetZ: wz,
      lastTexKey: "",
      phase: (agent.id * 1.37) % (Math.PI * 2),
    };

    this.scene.add(group);
    return group;
  }

  _updatePlotStructure(plot, ownedSet) {
    const THREE = this.THREE;
    const key = `${plot.x}_${plot.z}`;
    const nStruct = Number(plot.n_struct || 0);
    const hSpan = plot.h_span !== undefined ? Number(plot.h_span) : Math.min(4, Math.ceil(nStruct / 2));
    const vLevels = plot.v_levels !== undefined ? Number(plot.v_levels) : Math.min(5, Math.floor(nStruct / 2) + (nStruct > 0 ? 1 : 0));
    const adjE = ownedSet && ownedSet.has(`${plot.x + 1}_${plot.z}`) ? 1 : 0;
    const adjS = ownedSet && ownedSet.has(`${plot.x}_${plot.z + 1}`) ? 1 : 0;
    const sig = `${hSpan}_${vLevels}_${adjE}_${adjS}`;

    const existing = this.plotMeshes.get(key);
    if (existing && existing.userData.sig === sig) {
      return;
    }
    if (existing) {
      // All geometries/materials inside plots are pooled -> safe lightweight remove
      this.scene.remove(existing);
    }

    const g = new THREE.Group();
    const plinth = new THREE.Mesh(this.geo.plinth, this.mat.deed);
    plinth.position.y = 0.05;
    plinth.receiveShadow = true;
    g.add(plinth);

    if (hSpan >= 1) {
      const hut = new THREE.Mesh(this.geo.hut, this.mat.banco);
      hut.position.set(-0.22, 0.26, -0.2);
      const roof = new THREE.Mesh(this.geo.roof, this.mat.thatch);
      roof.position.set(-0.22, 0.56, -0.2);
      g.add(hut, roof);
    }
    if (hSpan >= 2) {
      const wing = new THREE.Mesh(this.geo.wing, this.mat.banco);
      wing.position.set(0.18, 0.24, -0.24);
      const wallN = new THREE.Mesh(this.geo.wallNS, this.mat.bancoDark);
      wallN.position.set(0, 0.16, -0.43);
      g.add(wing, wallN);
    }
    if (hSpan >= 3) {
      const silo = new THREE.Mesh(this.geo.silo, this.mat.bancoDark);
      silo.position.set(-0.26, 0.3, 0.24);
      const siloCap = new THREE.Mesh(this.geo.siloCap, this.mat.thatch);
      siloCap.position.set(-0.26, 0.61, 0.24);
      const wallW = new THREE.Mesh(this.geo.wallEW, this.mat.bancoDark);
      wallW.position.set(-0.43, 0.16, 0);
      g.add(silo, siloCap, wallW);
    }
    if (hSpan >= 4) {
      const wallS = new THREE.Mesh(this.geo.wallNS, this.mat.bancoDark);
      wallS.position.set(0, 0.17, 0.43);
      g.add(wallS);
      if (adjE) {
        const bridgeE = new THREE.Mesh(this.geo.bridgeE, this.mat.banco);
        bridgeE.position.set(0.5, 0.24, 0.0);
        g.add(bridgeE);
      }
      if (adjS) {
        const bridgeS = new THREE.Mesh(this.geo.bridgeS, this.mat.banco);
        bridgeS.position.set(0.0, 0.24, 0.5);
        g.add(bridgeS);
      }
    }

    if (vLevels >= 1) {
      let curY = 0.08;
      const cap = Math.min(5, vLevels);
      for (let lvl = 0; lvl < cap; lvl++) {
        const story = new THREE.Mesh(this.geo.stories[lvl], lvl % 2 === 0 ? this.mat.bancoDark : this.mat.banco);
        story.position.set(0.18, curY + 0.17, 0.18);
        if (lvl === 0) story.castShadow = true;
        g.add(story);

        if (lvl >= 1) {
          const poleX = new THREE.Mesh(this.geo.toron, this.mat.timber);
          poleX.rotation.z = Math.PI / 2;
          poleX.position.set(0.18, curY + 0.24, 0.18);
          const poleZ = new THREE.Mesh(this.geo.toron, this.mat.timber);
          poleZ.rotation.x = Math.PI / 2;
          poleZ.position.set(0.18, curY + 0.24, 0.18);
          g.add(poleX, poleZ);
        }
        curY += 0.34;
      }
      if (vLevels >= 3) {
        const lantern = new THREE.Mesh(this.geo.lantern, this.mat.lantern);
        lantern.position.set(0.18, curY + 0.08, 0.18);
        g.add(lantern);
      }
      if (vLevels >= 5) {
        const spire = new THREE.Mesh(this.geo.spire, this.mat.spire);
        spire.position.set(0.18, curY + 0.25, 0.18);
        g.add(spire);
      }
    }

    g.position.set(plot.x - HALF + 0.5, 0, plot.z - HALF + 0.5);
    g.userData = { sig };
    this.scene.add(g);
    this.plotMeshes.set(key, g);
  }

  _updateResources(nodes) {
    const sig = (nodes || []).map((n) => `${n.x},${n.z},${n.kind}`).join("|");
    if (sig === this.lastResourceSig) return;
    this.lastResourceSig = sig;

    const THREE = this.THREE;
    while (this.resourceGroup.children.length) {
      this.resourceGroup.remove(this.resourceGroup.children[0]);
    }
    for (const n of nodes || []) {
      const m = new THREE.Mesh(this.geo.resource, this.mat.res[n.kind] || this.mat.res.stone);
      m.position.set(n.x - HALF + 0.5, 0.22, n.z - HALF + 0.5);
      this.resourceGroup.add(m);
    }
  }

  _updateArcs(arcs, byId) {
    const THREE = this.THREE;
    // Dispose dynamic TubeGeometry instances cleanly so GPU RAM never grows!
    while (this.arcGroup.children.length) {
      const child = this.arcGroup.children[0];
      this.arcGroup.remove(child);
      if (child.userData && child.userData.disposeGeo && child.geometry) {
        child.geometry.dispose();
      }
    }

    for (const arc of (arcs || []).slice(0, 8)) {
      const src = byId.get(arc.from);
      const dst = byId.get(arc.to);
      if (!src) continue;
      const sx = src.x - HALF;
      const sz = src.z - HALF;

      if (!arc.valid || !dst || arc.from === arc.to) {
        const ring = new THREE.Mesh(this.geo.rejectRing, this.mat.invalidArc);
        ring.rotation.x = -Math.PI / 2;
        ring.position.set(sx, 0.12, sz);
        this.arcGroup.add(ring);
        continue;
      }

      const dx = dst.x - HALF;
      const dz = dst.z - HALF;
      const dist = Math.hypot(dx - sx, dz - sz);
      const peakY = Math.min(4.0, 1.3 + dist * 0.25);
      const curve = new THREE.QuadraticBezierCurve3(
        new THREE.Vector3(sx, 1.05, sz),
        new THREE.Vector3((sx + dx) / 2, peakY, (sz + dz) / 2),
        new THREE.Vector3(dx, 1.05, dz)
      );
      const isContract = arc.intent === "OFFER_CONTRACT" || arc.intent === "REGIONAL_DIRECTIVE";
      const tubeGeo = new THREE.TubeGeometry(curve, 12, isContract ? 0.042 : 0.025, 5, false);
      const tube = new THREE.Mesh(tubeGeo, isContract ? this.mat.contractArc : this.mat.validArc);
      tube.userData = { disposeGeo: true };
      this.arcGroup.add(tube);
    }
  }

  setCameraPreset(preset) {
    this.cameraMode = preset;
    if (!this.camera || !this.controls) return;
    if (preset === "overview") {
      this.camera.position.set(14.5, 13.5, 15.5);
      this.controls.target.set(0, 0.6, 0);
    } else if (preset === "street") {
      this.camera.position.set(6.5, 3.6, 8.2);
      this.controls.target.set(0, 0.9, 0);
    } else if (preset === "top") {
      this.camera.position.set(0, 23.5, 0.1);
      this.controls.target.set(0, 0, 0);
    } else if (preset === "sovereign" && this.lastFrame?.agents?.length) {
      const best = [...this.lastFrame.agents].sort((a, b) => (b.tier - a.tier) || (b.wealth - a.wealth))[0];
      const bx = best.x - HALF;
      const bz = best.z - HALF;
      this.camera.position.set(bx + 4.5, 4.2, bz + 4.5);
      this.controls.target.set(bx, 0.9, bz);
    }
    this.controls.update();
  }

  applyTheme() {
    if (!this.ready) return;
    const tName = this._themeName();
    if (tName === this.lastTheme) return;
    this.lastTheme = tName;

    const pal = this._palette();
    this.scene.background.setHex(pal.sky);
    this.scene.fog.color.setHex(pal.fog);
    this.hemiLight.color.setHex(pal.hemiSky);
    this.hemiLight.groundColor.setHex(pal.hemiGround);
    this.sunLight.color.setHex(pal.sunColor);
    this.quadMeshes.forEach((m, i) => m.material.color.setHex(pal.quads[i]));
    this.mat.deed.color.setHex(pal.deed);
    this.mat.banco.color.setHex(pal.banco);
    this.mat.bancoDark.color.setHex(pal.bancoDark);
    this.mat.thatch.color.setHex(pal.thatch);
    this.mat.validArc.color.setHex(pal.validArc);
    this.mat.invalidArc.color.setHex(pal.invalidArc);
    this.mat.contractArc.color.setHex(pal.contractArc);
  }

  resize() {
    if (!this.ready) return;
    const rect = this.canvas.getBoundingClientRect();
    const w = Math.max(320, Math.floor(rect.width));
    const h = Math.max(320, Math.floor(rect.height || 520));
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h, false);
  }

  render(frame) {
    this.lastFrame = frame;
    if (!this.ready || !frame) return;
    this.applyTheme();

    const agents = frame.agents || [];
    const byId = new Map();

    for (const a of agents) {
      byId.set(a.id, a);
      let mesh = this.agentMeshes.get(a.id);
      if (!mesh) {
        mesh = this._createVillagerMesh(a);
        this.agentMeshes.set(a.id, mesh);
      }
      const ud = mesh.userData;
      ud.targetX = a.x - HALF;
      ud.targetZ = a.z - HALF;

      // Dormant / exhausted villagers crouch slightly until they recover energy
      mesh.scale.y = a.dormant ? 0.72 : (a.patron_id !== null && a.patron_id !== undefined ? 0.88 : 1.0);

      const tier = Number(a.tier || 0);
      ud.sash.visible = tier >= 1;
      ud.staff.visible = tier >= 2;
      ud.crown.visible = tier >= 3;
      ud.aura.visible = tier >= 3;

      const maxE = Math.max(1, Number(a.max_energy || 10));
      const energyVal = a.energy !== undefined ? Number(a.energy) : 4.0;
      const pct = Math.round(Math.max(0, Math.min(1, energyVal / maxE)) * 10) * 10;
      const tag = a.dormant ? "ZZZ" : a.arch;
      const texKey = `${tier}_${tag}_${pct}`;
      if (ud.lastTexKey !== texKey) {
        ud.lastTexKey = texKey;
        ud.sprite.material.map = this._getEnergyTexture(energyVal, maxE, tier, tag);
        ud.sprite.material.needsUpdate = true;
      }
    }

    // Remove extra agent meshes when switching to a fresh 12-pioneer episode
    for (const [id, mesh] of Array.from(this.agentMeshes.entries())) {
      if (!byId.has(id)) {
        this.scene.remove(mesh);
        if (mesh.userData?.sprite?.material) mesh.userData.sprite.material.dispose();
        this.agentMeshes.delete(id);
      }
    }

    // Remove stale plot meshes when switching episodes
    const plots = frame.plots || [];
    const ownedSet = new Set(plots.map((p) => `${p.x}_${p.z}`));
    for (const [pkey, pmesh] of Array.from(this.plotMeshes.entries())) {
      if (!ownedSet.has(pkey)) {
        this.scene.remove(pmesh);
        this.plotMeshes.delete(pkey);
      }
    }
    for (const p of plots) {
      this._updatePlotStructure(p, ownedSet);
    }

    if (frame.resource_nodes) {
      this._updateResources(frame.resource_nodes);
    }

    // Combine normal utterance arcs with golden domain-spawn beams
    const combinedArcs = [...(frame.arcs || [])];
    for (const sp of frame.spawns || []) {
      combinedArcs.push({
        from: sp.founder_id,
        to: sp.helper_id,
        valid: true,
        intent: "REGIONAL_DIRECTIVE",
      });
    }
    this._updateArcs(combinedArcs, byId);

    if (this.cameraMode === "sovereign" && agents.length) {
      const best = [...agents].sort((a, b) => (b.tier - a.tier) || (b.wealth - a.wealth))[0];
      this.controls.target.lerp(new this.THREE.Vector3(best.x - HALF, 0.9, best.z - HALF), 0.12);
    }
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    if (!this.ready || document.hidden) return;
    this.clockT += 0.05;

    for (const mesh of this.agentMeshes.values()) {
      const ud = mesh.userData;
      const dx = ud.targetX - mesh.position.x;
      const dz = ud.targetZ - mesh.position.z;
      const dist = Math.hypot(dx, dz);

      if (dist > 0.02) {
        mesh.position.x += dx * 0.14;
        mesh.position.z += dz * 0.14;
        mesh.rotation.y = Math.atan2(dx, dz);
        const swing = Math.sin(this.clockT * 2.8 + ud.phase) * 0.45;
        ud.legL.rotation.x = swing;
        ud.legR.rotation.x = -swing;
        ud.armL.rotation.x = -swing * 0.7;
        ud.armR.rotation.x = swing * 0.7;
      } else {
        ud.legL.rotation.x = 0;
        ud.legR.rotation.x = 0;
        ud.armL.rotation.x = 0;
        ud.armR.rotation.x = 0;
      }
      if (ud.aura.visible) {
        ud.aura.rotation.z += 0.02;
      }
    }

    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }
}
