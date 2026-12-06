/**
 * Swarm-Sebeni Real 3D Three.js Sudano-Sahelian Village Renderer (Zero-Build ES Module).
 *
 * Features:
 * - True Three.js WebGL 3D world (esm.sh/three@0.170.0 + OrbitControls)
 * - Sunlit Newsprint Sahelian terrain (#f5f1e6) + Evening Edition lantern-lit night (#161412)
 * - Articulated 3D villager characters (tunic, head, swinging arms/legs, Tier 0->3 hats/staff/crown)
 * - Gamified floating Energy Bars + Tier badges above every villager
 * - Dynamic 3D Sudano-Sahelian banco buildings (huts, granaries, courtyard towers + lanterns) rising on claimed plots
 * - 3D resource nodes (clay pits, timber groves, stone outcrops, ochre shrines) & baobab perimeter trees
 * - Parabolic 3D utterance arcs (forest green valid, crimson FST reject pulse, slate contract beam)
 * - Camera presets: Village Overview, Street Level, Top-Down Map, Follow Sovereign
 */

const GRID_SIZE = 16;
const HALF = GRID_SIZE / 2;

const ARCH_COLORS = {
  scout: 0x9a6314,   // Warm ochre
  artisan: 0x1e5c3a, // Forest green
  relay: 0x1b4d6e,   // Deep slate blue
  planner: 0x8c1d24, // Editorial crimson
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

function makeEnergySpriteTexture(THREE, energy, maxEnergy, tier, arch) {
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 44;
  const ctx = c.getContext("2d");
  const ratio = Math.max(0, Math.min(1, Number(energy ?? 10) / Math.max(1, Number(maxEnergy ?? 15))));

  // Dark translucent pill background
  ctx.fillStyle = "rgba(24, 22, 19, 0.82)";
  ctx.beginPath();
  ctx.roundRect(4, 4, 120, 36, 7);
  ctx.fill();

  // Tier label
  ctx.fillStyle = tier >= 3 ? "#f6c945" : tier >= 2 ? "#7cc0eb" : tier >= 1 ? "#6ee09c" : "#d8d0c2";
  ctx.font = "700 13px 'Plus Jakarta Sans', sans-serif";
  ctx.fillText(`T${tier} ${(arch || "").slice(0, 3).toUpperCase()}`, 12, 19);

  // Energy numeric
  ctx.fillStyle = "#fbf8f0";
  ctx.font = "600 11px 'Plus Jakarta Sans', sans-serif";
  ctx.textAlign = "right";
  ctx.fillText(`${Math.round(ratio * 100)}%`, 116, 19);
  ctx.textAlign = "left";

  // Energy bar track
  ctx.fillStyle = "rgba(255,255,255,0.18)";
  ctx.fillRect(12, 25, 104, 8);

  // Energy bar fill (green -> amber -> crimson)
  ctx.fillStyle = ratio > 0.55 ? "#38b26b" : ratio > 0.28 ? "#e09f24" : "#d93842";
  ctx.fillRect(12, 25, Math.max(2, Math.round(104 * ratio)), 8);

  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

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
    this.resourceGroup = null;
    this.arcGroup = null;
    this.quadMeshes = [];
    this.sunLight = null;
    this.hemiLight = null;

    this._initThree();
  }

  _palette() {
    return document.documentElement.getAttribute("data-theme") === "evening"
      ? PALETTE_DARK
      : PALETTE_LIGHT;
  }

  async _initThree() {
    try {
      const THREE = await import("https://esm.sh/three@0.170.0");
      const { OrbitControls } = await import(
        "https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js"
      );
      this.THREE = THREE;
      const pal = this._palette();

      this.scene = new THREE.Scene();
      this.scene.background = new THREE.Color(pal.sky);
      this.scene.fog = new THREE.FogExp2(pal.fog, 0.014);

      const rect = this.canvas.getBoundingClientRect();
      const w = Math.max(320, Math.floor(rect.width || 720));
      const h = Math.max(320, Math.floor(rect.height || 520));

      this.camera = new THREE.PerspectiveCamera(44, w / h, 0.1, 140);
      this.camera.position.set(14.5, 13.5, 15.5);

      this.renderer = new THREE.WebGLRenderer({
        canvas: this.canvas,
        antialias: true,
        powerPreference: "high-performance",
      });
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      this.renderer.setSize(w, h, false);
      this.renderer.shadowMap.enabled = true;
      this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

      this.controls = new OrbitControls(this.camera, this.renderer.domElement);
      this.controls.enableDamping = true;
      this.controls.dampingFactor = 0.07;
      this.controls.maxPolarAngle = Math.PI * 0.46;
      this.controls.minDistance = 5;
      this.controls.maxDistance = 36;
      this.controls.target.set(0, 0.6, 0);

      // Lighting
      this.hemiLight = new THREE.HemisphereLight(pal.hemiSky, pal.hemiGround, 0.95);
      this.scene.add(this.hemiLight);

      this.sunLight = new THREE.DirectionalLight(pal.sunColor, 1.35);
      this.sunLight.position.set(14, 22, 10);
      this.sunLight.castShadow = true;
      this.sunLight.shadow.mapSize.set(1024, 1024);
      this.sunLight.shadow.camera.near = 2;
      this.sunLight.shadow.camera.far = 55;
      this.sunLight.shadow.camera.left = -14;
      this.sunLight.shadow.camera.right = 14;
      this.sunLight.shadow.camera.top = 14;
      this.sunLight.shadow.camera.bottom = -14;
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

    // Outer Sahel desert apron
    const apron = new THREE.Mesh(
      new THREE.CylinderGeometry(18.5, 19.2, 0.6, 48),
      new THREE.MeshStandardMaterial({ color: pal.ground, roughness: 0.96 })
    );
    apron.position.y = -0.35;
    apron.receiveShadow = true;
    this.scene.add(apron);

    // 4 dialect quadrants (each 8x8)
    const qOffsets = [
      [-4, -4],
      [4, -4],
      [-4, 4],
      [4, 4],
    ];
    for (let q = 0; q < 4; q++) {
      const mat = new THREE.MeshStandardMaterial({ color: pal.quads[q], roughness: 0.94 });
      const tile = new THREE.Mesh(new THREE.BoxGeometry(7.92, 0.14, 7.92), mat);
      tile.position.set(qOffsets[q][0], -0.05, qOffsets[q][1]);
      tile.receiveShadow = true;
      this.scene.add(tile);
      this.quadMeshes.push(tile);
    }

    // Subtle 16x16 plot grid overlay
    const grid = new THREE.GridHelper(GRID_SIZE, GRID_SIZE, pal.deed, pal.grid);
    grid.position.y = 0.03;
    grid.material.opacity = 0.28;
    grid.material.transparent = true;
    this.scene.add(grid);

    // Central Palaver Tree (Baobab landmark at origin)
    this._addBaobab(0, 0, 1.15);

    // Perimeter Sahelian Baobabs & Acacia trees
    const treeCoords = [
      [-9.8, -8.5, 0.95], [9.6, -9.0, 1.0], [-10.2, 8.8, 0.9], [10.0, 9.2, 1.05],
      [-10.8, -0.5, 0.85], [10.6, 0.8, 0.85], [0.4, -10.5, 0.9], [-0.8, 10.4, 0.9],
    ];
    for (const [tx, tz, sc] of treeCoords) {
      this._addBaobab(tx, tz, sc);
    }
  }

  _addBaobab(x, z, scale = 1.0) {
    const THREE = this.THREE;
    const g = new THREE.Group();
    const trunk = new THREE.Mesh(
      new THREE.CylinderGeometry(0.22 * scale, 0.44 * scale, 1.5 * scale, 8),
      new THREE.MeshStandardMaterial({ color: 0x6f553b, roughness: 0.92 })
    );
    trunk.position.y = 0.75 * scale;
    trunk.castShadow = true;
    g.add(trunk);

    const canopyMat = new THREE.MeshStandardMaterial({ color: 0x3b6e44, roughness: 0.88 });
    const c1 = new THREE.Mesh(new THREE.DodecahedronGeometry(0.85 * scale, 1), canopyMat);
    c1.scale.set(1.25, 0.65, 1.25);
    c1.position.y = 1.7 * scale;
    c1.castShadow = true;
    g.add(c1);

    const c2 = new THREE.Mesh(new THREE.DodecahedronGeometry(0.6 * scale, 1), canopyMat);
    c2.position.set(0.45 * scale, 1.55 * scale, 0.25 * scale);
    c2.castShadow = true;
    g.add(c2);

    g.position.set(x, 0, z);
    this.scene.add(g);
  }

  _createVillagerMesh(agent) {
    const THREE = this.THREE;
    const group = new THREE.Group();
    const robeColor = ARCH_COLORS[agent.arch] || 0x1b4d6e;
    const robeMat = new THREE.MeshStandardMaterial({ color: robeColor, roughness: 0.75 });
    const skinMat = new THREE.MeshStandardMaterial({ color: 0x5c3a21, roughness: 0.8 });

    // Legs (animated while walking)
    const legGeo = new THREE.CylinderGeometry(0.055, 0.05, 0.34, 6);
    const legL = new THREE.Mesh(legGeo, skinMat);
    legL.position.set(-0.08, 0.17, 0);
    legL.castShadow = true;
    const legR = new THREE.Mesh(legGeo, skinMat);
    legR.position.set(0.08, 0.17, 0);
    legR.castShadow = true;
    group.add(legL, legR);

    // Tunic / Robe torso
    const torso = new THREE.Mesh(new THREE.ConeGeometry(0.21, 0.56, 8), robeMat);
    torso.position.y = 0.54;
    torso.castShadow = true;
    group.add(torso);

    // Arms
    const armGeo = new THREE.CylinderGeometry(0.04, 0.038, 0.32, 6);
    const armL = new THREE.Mesh(armGeo, robeMat);
    armL.position.set(-0.2, 0.58, 0);
    armL.rotation.z = 0.25;
    const armR = new THREE.Mesh(armGeo, robeMat);
    armR.position.set(0.2, 0.58, 0);
    armR.rotation.z = -0.25;
    group.add(armL, armR);

    // Head
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.145, 10, 10), skinMat);
    head.position.y = 0.94;
    head.castShadow = true;
    group.add(head);

    // Tier 1+ Artisan sash / hat
    const sash = new THREE.Mesh(
      new THREE.TorusGeometry(0.14, 0.035, 6, 12),
      new THREE.MeshStandardMaterial({ color: 0xd9a74a, roughness: 0.5 })
    );
    sash.rotation.x = Math.PI / 2;
    sash.position.y = 1.03;
    sash.visible = false;
    group.add(sash);

    // Tier 2+ Architect staff
    const staff = new THREE.Mesh(
      new THREE.CylinderGeometry(0.022, 0.022, 1.15, 6),
      new THREE.MeshStandardMaterial({ color: 0x3b2a1a, roughness: 0.85 })
    );
    staff.position.set(0.27, 0.6, 0.06);
    staff.visible = false;
    group.add(staff);

    // Tier 3 Sovereign golden crown & broadcast ground aura
    const crown = new THREE.Mesh(
      new THREE.ConeGeometry(0.13, 0.2, 6),
      new THREE.MeshStandardMaterial({
        color: 0xf6c945,
        emissive: 0x8a6100,
        emissiveIntensity: 0.45,
        metalness: 0.5,
        roughness: 0.3,
      })
    );
    crown.position.y = 1.16;
    crown.visible = false;
    group.add(crown);

    const aura = new THREE.Mesh(
      new THREE.RingGeometry(0.45, 0.55, 24),
      new THREE.MeshBasicMaterial({ color: 0xf6c945, side: THREE.DoubleSide, transparent: true, opacity: 0.55 })
    );
    aura.rotation.x = -Math.PI / 2;
    aura.position.y = 0.06;
    aura.visible = false;
    group.add(aura);

    // Floating Gamified Energy Bar Sprite
    const tex = makeEnergySpriteTexture(THREE, agent.energy, agent.max_energy, agent.tier, agent.arch);
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false }));
    sprite.position.set(0, 1.55, 0);
    sprite.scale.set(1.35, 0.46, 1);
    group.add(sprite);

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
      lastEnergyBucket: -1,
      lastTier: -1,
      phase: (agent.id * 1.37) % (Math.PI * 2),
    };

    this.scene.add(group);
    return group;
  }

  _updatePlotStructure(plot, ownedSet) {
    const THREE = this.THREE;
    const pal = this._palette();
    const key = `${plot.x}_${plot.z}`;
    const nStruct = Number(plot.n_struct || 0);
    // Backward-compatible derivation for older replay snapshots lacking h_span / v_levels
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
      this.scene.remove(existing);
    }

    const g = new THREE.Group();
    const bancoMat = new THREE.MeshStandardMaterial({ color: pal.banco, roughness: 0.9 });
    const bancoDarkMat = new THREE.MeshStandardMaterial({ color: pal.bancoDark, roughness: 0.88 });
    const thatchMat = new THREE.MeshStandardMaterial({ color: pal.thatch, roughness: 0.92 });
    const timberMat = new THREE.MeshStandardMaterial({ color: 0x4b3621, roughness: 0.9 });

    // Claimed ochre deed plinth
    const plinth = new THREE.Mesh(
      new THREE.BoxGeometry(0.92, 0.08, 0.92),
      new THREE.MeshStandardMaterial({ color: pal.deed, roughness: 0.85 })
    );
    plinth.position.y = 0.05;
    plinth.receiveShadow = true;
    g.add(plinth);

    // --- HORIZONTAL EXPANSION (hSpan 1..4: huts, courtyard wings, granaries, perimeter walls) ---
    if (hSpan >= 1) {
      const hut = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.25, 0.36, 10), bancoMat);
      hut.position.set(-0.22, 0.26, -0.2);
      hut.castShadow = true;
      hut.receiveShadow = true;
      g.add(hut);

      const roof = new THREE.Mesh(new THREE.ConeGeometry(0.28, 0.24, 10), thatchMat);
      roof.position.set(-0.22, 0.56, -0.2);
      roof.castShadow = true;
      g.add(roof);
    }

    if (hSpan >= 2) {
      // Horizontal courtyard wing + perimeter wall
      const wing = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.32, 0.24), bancoMat);
      wing.position.set(0.18, 0.24, -0.24);
      wing.castShadow = true;
      wing.receiveShadow = true;
      g.add(wing);

      const wallN = new THREE.Mesh(new THREE.BoxGeometry(0.88, 0.16, 0.06), bancoDarkMat);
      wallN.position.set(0, 0.16, -0.43);
      g.add(wallN);
    }

    if (hSpan >= 3) {
      // Second granary silo + shaded porch wing on the -X/+Z side
      const silo = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.19, 0.44, 10), bancoDarkMat);
      silo.position.set(-0.26, 0.3, 0.24);
      silo.castShadow = true;
      g.add(silo);

      const siloCap = new THREE.Mesh(new THREE.ConeGeometry(0.21, 0.18, 10), thatchMat);
      siloCap.position.set(-0.26, 0.61, 0.24);
      g.add(siloCap);

      const wallW = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.16, 0.88), bancoDarkMat);
      wallW.position.set(-0.43, 0.16, 0);
      g.add(wallW);
    }

    if (hSpan >= 4) {
      // Full compound walls + horizontal connecting walkways/bridges to adjacent owned plots
      const wallS = new THREE.Mesh(new THREE.BoxGeometry(0.88, 0.18, 0.06), bancoDarkMat);
      wallS.position.set(0, 0.17, 0.43);
      g.add(wallS);
      if (adjE) {
        const bridgeE = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.1, 0.22), bancoMat);
        bridgeE.position.set(0.5, 0.24, 0.0);
        bridgeE.castShadow = true;
        g.add(bridgeE);
      }
      if (adjS) {
        const bridgeS = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.1, 0.45), bancoMat);
        bridgeS.position.set(0.0, 0.24, 0.5);
        bridgeS.castShadow = true;
        g.add(bridgeS);
      }
    }

    // --- VERTICAL EXPANSION (vLevels 1..5: stepped Sudano-Sahelian multi-story banco tower + toron beams) ---
    if (vLevels >= 1) {
      let curY = 0.08;
      for (let lvl = 0; lvl < Math.min(5, vLevels); lvl++) {
        const width = Math.max(0.18, 0.42 - lvl * 0.055);
        const storyH = 0.34;
        const story = new THREE.Mesh(
          new THREE.BoxGeometry(width, storyH, width),
          lvl % 2 === 0 ? bancoDarkMat : bancoMat
        );
        story.position.set(0.18, curY + storyH / 2, 0.18);
        story.castShadow = true;
        story.receiveShadow = true;
        g.add(story);

        // Iconic Djenné toron protruding timber scaffolding poles on stories 2+
        if (lvl >= 1) {
          const poleX = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, width + 0.16, 5), timberMat);
          poleX.rotation.z = Math.PI / 2;
          poleX.position.set(0.18, curY + storyH * 0.72, 0.18);
          g.add(poleX);

          const poleZ = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, width + 0.16, 5), timberMat);
          poleZ.rotation.x = Math.PI / 2;
          poleZ.position.set(0.18, curY + storyH * 0.72, 0.18);
          g.add(poleZ);
        }

        curY += storyH;
      }

      // Rooftop lantern beacon on 3+ story towers; golden Sovereign spire on 5-story towers
      if (vLevels >= 3) {
        const lantern = new THREE.Mesh(
          new THREE.SphereGeometry(vLevels >= 5 ? 0.095 : 0.068, 8, 8),
          new THREE.MeshStandardMaterial({
            color: vLevels >= 5 ? 0xf6c945 : 0xffd27d,
            emissive: vLevels >= 5 ? 0xf59e0b : 0xffa834,
            emissiveIntensity: vLevels >= 5 ? 1.45 : 1.0,
          })
        );
        lantern.position.set(0.18, curY + 0.09, 0.18);
        g.add(lantern);
      }
      if (vLevels >= 5) {
        const spire = new THREE.Mesh(
          new THREE.ConeGeometry(0.11, 0.28, 6),
          new THREE.MeshStandardMaterial({ color: 0xf6c945, metalness: 0.4, roughness: 0.35 })
        );
        spire.position.set(0.18, curY + 0.26, 0.18);
        g.add(spire);
      }
    }

    g.position.set(plot.x - HALF + 0.5, 0, plot.z - HALF + 0.5);
    g.userData = { sig };
    this.scene.add(g);
    this.plotMeshes.set(key, g);
  }

  _updateResources(nodes) {
    const THREE = this.THREE;
    while (this.resourceGroup.children.length) {
      this.resourceGroup.remove(this.resourceGroup.children[0]);
    }
    const kindColor = {
      clay: 0xb55d35,
      timber: 0x2e6b3e,
      stone: 0x6b757d,
      ochre: 0xc98a1e,
    };
    for (const n of nodes || []) {
      const m = new THREE.Mesh(
        new THREE.DodecahedronGeometry(0.24, 0),
        new THREE.MeshStandardMaterial({ color: kindColor[n.kind] || 0x8a7d65, roughness: 0.85 })
      );
      m.position.set(n.x - HALF + 0.5, 0.22, n.z - HALF + 0.5);
      m.castShadow = true;
      this.resourceGroup.add(m);
    }
  }

  _updateArcs(arcs, byId) {
    const THREE = this.THREE;
    const pal = this._palette();
    while (this.arcGroup.children.length) {
      this.arcGroup.remove(this.arcGroup.children[0]);
    }

    for (const arc of arcs || []) {
      const src = byId.get(arc.from);
      const dst = byId.get(arc.to);
      if (!src) continue;
      const sx = src.x - HALF;
      const sz = src.z - HALF;

      if (!arc.valid || !dst || arc.from === arc.to) {
        // Crimson syntax-rejection shockwave ring around rejected speaker
        const ring = new THREE.Mesh(
          new THREE.RingGeometry(0.32, 0.52, 20),
          new THREE.MeshBasicMaterial({
            color: pal.invalidArc,
            side: THREE.DoubleSide,
            transparent: true,
            opacity: 0.85,
          })
        );
        ring.rotation.x = -Math.PI / 2;
        ring.position.set(sx, 0.12, sz);
        this.arcGroup.add(ring);
        continue;
      }

      const dx = dst.x - HALF;
      const dz = dst.z - HALF;
      const dist = Math.hypot(dx - sx, dz - sz);
      const peakY = Math.min(4.2, 1.3 + dist * 0.28);
      const curve = new THREE.QuadraticBezierCurve3(
        new THREE.Vector3(sx, 1.05, sz),
        new THREE.Vector3((sx + dx) / 2, peakY, (sz + dz) / 2),
        new THREE.Vector3(dx, 1.05, dz)
      );
      const isContract = arc.intent === "OFFER_CONTRACT" || arc.intent === "REGIONAL_DIRECTIVE";
      const tubeGeo = new THREE.TubeGeometry(curve, 18, isContract ? 0.045 : 0.028, 6, false);
      const tubeMat = new THREE.MeshBasicMaterial({
        color: isContract ? pal.contractArc : pal.validArc,
        transparent: true,
        opacity: 0.85,
      });
      this.arcGroup.add(new THREE.Mesh(tubeGeo, tubeMat));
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
    const THREE = this.THREE;
    const pal = this._palette();
    this.scene.background = new THREE.Color(pal.sky);
    this.scene.fog = new THREE.FogExp2(pal.fog, 0.014);
    this.hemiLight.color.setHex(pal.hemiSky);
    this.hemiLight.groundColor.setHex(pal.hemiGround);
    this.sunLight.color.setHex(pal.sunColor);
    this.quadMeshes.forEach((m, i) => m.material.color.setHex(pal.quads[i]));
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

      const tier = Number(a.tier || 0);
      ud.sash.visible = tier >= 1;
      ud.staff.visible = tier >= 2;
      ud.crown.visible = tier >= 3;
      ud.aura.visible = tier >= 3;

      // Refresh energy sprite only when tier or energy bucket changes (fast!)
      const energyVal = a.energy !== undefined ? Number(a.energy) : 10.0;
      const eBucket = Math.round(energyVal * 2);
      if (ud.lastEnergyBucket !== eBucket || ud.lastTier !== tier) {
        ud.lastEnergyBucket = eBucket;
        ud.lastTier = tier;
        const oldMap = ud.sprite.material.map;
        ud.sprite.material.map = makeEnergySpriteTexture(
          this.THREE,
          energyVal,
          a.max_energy || 15.0,
          tier,
          a.arch
        );
        ud.sprite.material.needsUpdate = true;
        if (oldMap) oldMap.dispose();
      }
    }

    const plots = frame.plots || [];
    const ownedSet = new Set(plots.map((p) => `${p.x}_${p.z}`));
    for (const p of plots) {
      this._updatePlotStructure(p, ownedSet);
    }

    if (frame.resource_nodes) {
      this._updateResources(frame.resource_nodes);
    }

    this._updateArcs(frame.arcs || [], byId);

    if (this.cameraMode === "sovereign" && agents.length) {
      const best = [...agents].sort((a, b) => (b.tier - a.tier) || (b.wealth - a.wealth))[0];
      this.controls.target.lerp(new this.THREE.Vector3(best.x - HALF, 0.9, best.z - HALF), 0.12);
    }
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    if (!this.ready) return;
    this.clockT += 0.05;

    // Smooth character locomotion + swinging arms/legs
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
        // Gentle idle breathing
        const idle = Math.sin(this.clockT + ud.phase) * 0.06;
        ud.legL.rotation.x = 0;
        ud.legR.rotation.x = 0;
        ud.armL.rotation.x = idle;
        ud.armR.rotation.x = -idle;
      }
      if (ud.aura.visible) {
        ud.aura.rotation.z += 0.02;
      }
    }

    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }
}
