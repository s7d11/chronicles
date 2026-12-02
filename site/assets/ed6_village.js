/**
 * Vol. I · Edition No. 6 — 3D Sahelian Grounding Village (Three.js + OrbitControls).
 * - Matches The Sebeni Chronicle Vol. I No. 4 & Vol. II No. 2 Sahelian Village aesthetic.
 * - Strictly Light Newsprint by default, adapting sky/fog/lanterns for Evening Edition.
 * - Choreographs Agent 1 (Adaption Labs), Agent 2 (NVIDIA Build), BLEU Scorer, and HF Courier
 *   across 4 Grounding Hubs and the 9 overlapping Malian language pavilions.
 */
(function () {
  "use strict";

  const HUBS = [
    { id: "palaver_grounding", label: "Grounding Palaver", x: 0.0, z: 0.0, focus: "Collaborative rulebook drafting & mutual READY gate" },
    { id: "adaption_scriptorium", label: "Adaption Scriptorium (A1)", x: -9.8, z: -2.6, focus: "Agent 1 (Adaption Labs) · train_ref 1..18 & Baseline/Post-Rule" },
    { id: "nvidia_scriptorium", label: "NVIDIA Observatory (A2)", x: 9.8, z: -2.6, focus: "Agent 2 (NVIDIA Build) · train_ref 19..36 & Rule Critique" },
    { id: "split_archive", label: "Held-Out Vault & HF", x: 0.0, z: -10.2, focus: "10 Held-Out Test Verses (Zero-Leakage) + s7d11 HF Upload" },
  ];

  const LANG_STATIONS = [
    { lang: "bam", label: "BAM · Bambara", x: -11.2, z: 6.2 },
    { lang: "bmq", label: "BMQ · Bomu", x: -8.6, z: 8.6 },
    { lang: "dts", label: "DTS · Dogon", x: -5.6, z: 10.3 },
    { lang: "ffm", label: "FFM · Fulfulde", x: -2.0, z: 11.1 },
    { lang: "kao", label: "KAO · Khassonke", x: 1.8, z: 11.1 },
    { lang: "mwk", label: "MWK · Maninkakan", x: 5.4, z: 10.3 },
    { lang: "myk", label: "MYK · Mamara", x: 8.4, z: 8.6 },
    { lang: "spp", label: "SPP · Supyire", x: 10.9, z: 6.2 },
    { lang: "taq", label: "TAQ · Tamasheq", x: 0.0, z: 7.4 },
  ];

  const AGENTS_SPEC = [
    { id: "agent1", tag: "Agent 1 · Adaption", roleKey: "agent1", color: "#1b4d6e", home: "adaption_scriptorium" },
    { id: "agent2", tag: "Agent 2 · NVIDIA", roleKey: "agent2", color: "#8c1d24", home: "nvidia_scriptorium" },
    { id: "scorer", tag: "BLEU / chrF++", roleKey: "scorer", color: "#9a6314", home: "split_archive" },
    { id: "hf_courier", tag: "HF Courier", roleKey: "hf", color: "#1e5c3a", home: "split_archive" },
  ];

  function esc(s) {
    return window.Chronicle
      ? window.Chronicle.esc(s)
      : String(s ?? "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;");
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
          sunColor: 0xffb36b,
          sunInt: 0.72,
          hemiSky: 0x625066,
          hemiGround: 0x2a1f16,
          hemiInt: 0.68,
          lanternInt: 1.45,
        }
      : {
          sky: 0xf4ebd7,
          fog: 0xf1e5cb,
          ground: 0xd9be8c,
          road: 0xc29e68,
          banco: 0xc67c4e,
          thatch: 0xb9934c,
          sunColor: 0xfff1cf,
          sunInt: 1.15,
          hemiSky: 0xfff8e6,
          hemiGround: 0x8c6b43,
          hemiInt: 0.92,
          lanternInt: 0.22,
        };
  }

  function buildArticulatedVillager(THREE, spec) {
    const group = new THREE.Group();
    const robeHex = parseInt(String(spec.color || "#8a5a18").replace("#", ""), 16) || 0x8a5a18;
    const robeMat = new THREE.MeshStandardMaterial({ color: robeHex, roughness: 0.78 });
    const skinMat = new THREE.MeshStandardMaterial({ color: 0x4b2c1a, roughness: 0.72 });
    const isA1 = spec.roleKey === "agent1";
    const isA2 = spec.roleKey === "agent2";
    const isScorer = spec.roleKey === "scorer";
    const accentMat = new THREE.MeshStandardMaterial({
      color: isA1 ? 0xd9e8f5 : isA2 ? 0xf5ecd8 : isScorer ? 0xe8c77a : 0xcbe8d6,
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

    const hatGeo = isA2
      ? new THREE.CylinderGeometry(0.21, 0.21, 0.14, 12)
      : new THREE.CylinderGeometry(0.18, 0.21, 0.11, 10);
    const hat = new THREE.Mesh(hatGeo, accentMat);
    hat.position.y = 1.72;

    group.add(leftLegPivot, rightLegPivot, torso, sash, leftArmPivot, rightArmPivot, head, hat);

    if (isA1 || isA2) {
      const staff = new THREE.Mesh(
        new THREE.CylinderGeometry(0.03, 0.025, 1.7, 6),
        new THREE.MeshStandardMaterial({ color: isA1 ? 0x1b4d6e : 0x8c1d24, roughness: 0.45 })
      );
      staff.position.set(0.05, -0.08, 0.14);
      rightArmPivot.add(staff);
    }

    const ring = new THREE.Mesh(
      new THREE.RingGeometry(0.4, 0.52, 20),
      new THREE.MeshBasicMaterial({ color: robeHex, side: THREE.DoubleSide, transparent: true, opacity: 0.72 })
    );
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.03;
    group.add(ring);

    const scaleMod = isA1 || isA2 ? 1.12 : 1.02;
    group.scale.setScalar(scaleMod);
    group.userData = {
      agentId: spec.id,
      leftLegPivot,
      rightLegPivot,
      leftArmPivot,
      rightArmPivot,
      ring,
      walkPhase: Math.random() * 6.28,
      talkingUntil: 0,
      target: { x: 0, z: 0 },
    };
    return group;
  }

  class Ed6VillageStage {
    constructor(opts) {
      this.$stageBox = opts.stageBox;
      this.$canvas = opts.canvas;
      this.$labelsLayer = opts.labelsLayer;
      this.$speechBubble = opts.speechBubble;
      this.onSelectLang = typeof opts.onSelectLang === "function" ? opts.onSelectLang : () => {};
      this.onSelectAgent = typeof opts.onSelectAgent === "function" ? opts.onSelectAgent : () => {};

      this.THREE = null;
      this.scene = null;
      this.camera = null;
      this.renderer = null;
      this.controls = null;
      this.hemiLight = null;
      this.sunLight = null;
      this.groundMat = null;
      this.roadMat = null;
      this.bancoMat = null;
      this.thatchMat = null;
      this.lanternLights = [];

      this.hubMap = new Map(HUBS.map((h) => [h.id, h]));
      this.langMap = new Map(LANG_STATIONS.map((s) => [s.lang, s]));
      this.agentNodes = new Map();
      this.stationRings = new Map();
      this.stationMeshes = [];
      this.arcLines = [];
      this.agentTagEls = new Map();
      this.langTagEls = new Map();
      this.hubTagEls = new Map();

      this.camPreset = "overview";
      this.motionEnabled = true;
      this.selectedLang = "bam";
      this.selectedAgentId = "agent1";
      this.latestPayload = null;
      this.activeSpeakerId = "agent1";
      this.destroyed = false;

      this._init();
    }

    async _init() {
      await this._initThree();
      this._bindThemeObserver();
      this._bindCanvasClick();
      if (this.latestPayload) {
        this.update(this.latestPayload);
      }
      this._animate();
    }

    async _initThree() {
      try {
        const THREE = await import("https://esm.sh/three@0.170.0");
        const { OrbitControls } = await import("https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js");
        if (this.destroyed) return;
        this.THREE = THREE;
        const pal = getWorldPalette();

        const renderer = new THREE.WebGLRenderer({ canvas: this.$canvas, antialias: true });
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.setSize(Math.max(1, this.$stageBox.clientWidth), Math.max(1, this.$stageBox.clientHeight), false);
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
        camera.position.set(14.5, 21.5, 25.5);

        const controls = new OrbitControls(camera, this.$canvas);
        controls.enableDamping = true;
        controls.target.set(0, 0.3, 1.8);
        controls.maxPolarAngle = Math.PI / 2.1;
        controls.minDistance = 8;
        controls.maxDistance = 52;
        controls.update();

        const hemi = new THREE.HemisphereLight(pal.hemiSky, pal.hemiGround, pal.hemiInt);
        const sun = new THREE.DirectionalLight(pal.sunColor, pal.sunInt);
        sun.position.set(16, 26, 14);
        sun.castShadow = true;
        sun.shadow.mapSize.set(1024, 1024);
        sun.shadow.camera.left = -22;
        sun.shadow.camera.right = 22;
        sun.shadow.camera.top = 22;
        sun.shadow.camera.bottom = -22;
        scene.add(hemi, sun);

        this.renderer = renderer;
        this.scene = scene;
        this.camera = camera;
        this.controls = controls;
        this.hemiLight = hemi;
        this.sunLight = sun;

        this._buildVillageWorld(scene, pal);
        this._buildAgents(scene);

        window.addEventListener("resize", () => {
          if (this.destroyed || !this.$stageBox) return;
          const w = this.$stageBox.clientWidth;
          const h = this.$stageBox.clientHeight;
          if (!w || !h) return;
          camera.aspect = w / h;
          camera.updateProjectionMatrix();
          renderer.setSize(w, h, false);
        });
      } catch (err) {
        console.warn("Ed6 3D Village fallback:", err);
        this.THREE = null;
        if (this.$speechBubble) {
          this.$speechBubble.innerHTML = `<strong>Sahelian Village 3D Notice:</strong> WebGL unavailable here (${esc(err.message)}). All live telemetry, verses, and rulebook feeds remain live on the right.`;
        }
      }
    }

    _buildVillageWorld(scene, pal) {
      const THREE = this.THREE;
      this.groundMat = new THREE.MeshStandardMaterial({ color: pal.ground, roughness: 0.96 });
      const ground = new THREE.Mesh(new THREE.CircleGeometry(35, 48), this.groundMat);
      ground.rotation.x = -Math.PI / 2;
      ground.receiveShadow = true;
      scene.add(ground);

      this.roadMat = new THREE.MeshStandardMaterial({ color: pal.road, roughness: 0.94 });
      this.bancoMat = new THREE.MeshStandardMaterial({ color: pal.banco, roughness: 0.88 });
      this.thatchMat = new THREE.MeshStandardMaterial({ color: pal.thatch, roughness: 0.92 });
      const woodMat = new THREE.MeshStandardMaterial({ color: 0x5c3c20, roughness: 0.85 });
      const leafMat = new THREE.MeshStandardMaterial({ color: 0x3b6e3c, roughness: 0.85 });

      const addPath = (ax, az, bx, bz, width = 1.25) => {
        const dx = bx - ax;
        const dz = bz - az;
        const len = Math.hypot(dx, dz);
        if (len < 0.2) return;
        const pathMesh = new THREE.Mesh(new THREE.PlaneGeometry(width, len), this.roadMat);
        pathMesh.rotation.x = -Math.PI / 2;
        pathMesh.rotation.z = -Math.atan2(dx, dz);
        pathMesh.position.set((ax + bx) / 2, 0.015, (az + bz) / 2);
        pathMesh.receiveShadow = true;
        scene.add(pathMesh);
      };

      addPath(0, 0, -9.8, -2.6, 1.35);
      addPath(0, 0, 9.8, -2.6, 1.35);
      addPath(0, 0, 0, -10.2, 1.35);
      addPath(-9.8, -2.6, 0, -10.2, 1.0);
      addPath(9.8, -2.6, 0, -10.2, 1.0);
      for (const st of LANG_STATIONS) {
        addPath(0, 0, st.x, st.z, 0.95);
      }

      // Landmark Baobab beside Grounding Palaver
      const baobab = new THREE.Group();
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 1.18, 3.5, 12), woodMat);
      trunk.position.y = 1.75;
      trunk.castShadow = true;
      baobab.add(trunk);
      for (const [cx, cy, cz, r] of [[0, 4.0, 0, 2.0], [-1.25, 3.5, 0.65, 1.25], [1.3, 3.6, -0.55, 1.3]]) {
        const crown = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 10), leafMat);
        crown.scale.set(1.15, 0.72, 1.15);
        crown.position.set(cx, cy, cz);
        crown.castShadow = true;
        baobab.add(crown);
      }
      baobab.position.set(-4.2, 0, 2.6);
      scene.add(baobab);

      // 1. Grounding Palaver (0, 0) — Central Rulebook Pavilion
      const palaver = new THREE.Group();
      const pPlinth = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.4, 0.22, 16), this.roadMat);
      pPlinth.position.y = 0.11;
      const pTable = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.05, 0.52, 14), woodMat);
      pTable.position.y = 0.48;
      const ruleFolio = new THREE.Mesh(
        new THREE.BoxGeometry(0.95, 0.12, 0.72),
        new THREE.MeshStandardMaterial({ color: 0xfbf8f0, roughness: 0.7 })
      );
      ruleFolio.position.y = 0.78;
      palaver.add(pPlinth, pTable, ruleFolio);
      for (let i = 0; i < 6; i++) {
        const ang = (i / 6) * Math.PI * 2;
        const post = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.12, 2.15, 8), woodMat);
        post.position.set(Math.cos(ang) * 2.45, 1.1, Math.sin(ang) * 2.45);
        palaver.add(post);
      }
      const pRoof = new THREE.Mesh(new THREE.ConeGeometry(3.35, 1.15, 16), this.thatchMat);
      pRoof.position.y = 2.7;
      pRoof.castShadow = true;
      const pLight = new THREE.PointLight(0xffb45a, pal.lanternInt, 12);
      pLight.position.set(0, 2.0, 0);
      this.lanternLights.push(pLight);
      palaver.add(pRoof, pLight);
      scene.add(palaver);

      // 2. Adaption Scriptorium (-9.8, -2.6)
      const a1Hall = new THREE.Group();
      const a1Box = new THREE.Mesh(new THREE.BoxGeometry(3.1, 2.05, 2.5), this.bancoMat);
      a1Box.position.y = 1.02;
      a1Box.castShadow = true;
      const a1Awning = new THREE.Mesh(
        new THREE.BoxGeometry(3.35, 0.14, 1.1),
        new THREE.MeshStandardMaterial({ color: 0x1b4d6e, roughness: 0.75 })
      );
      a1Awning.position.set(0, 1.85, 1.65);
      const a1Light = new THREE.PointLight(0x88c8ff, pal.lanternInt * 0.7, 9);
      a1Light.position.set(0, 1.9, 1.4);
      this.lanternLights.push(a1Light);
      a1Hall.add(a1Box, a1Awning, a1Light);
      a1Hall.position.set(-9.8, 0, -2.6);
      scene.add(a1Hall);

      // 3. NVIDIA Observatory (9.8, -2.6)
      const a2Hall = new THREE.Group();
      const a2Box = new THREE.Mesh(new THREE.BoxGeometry(3.0, 2.25, 2.5), this.bancoMat);
      a2Box.position.y = 1.12;
      a2Box.castShadow = true;
      const a2Banner = new THREE.Mesh(
        new THREE.PlaneGeometry(1.5, 0.7),
        new THREE.MeshStandardMaterial({ color: 0x8c1d24, side: THREE.DoubleSide })
      );
      a2Banner.position.set(0, 1.8, 1.32);
      const a2Roof = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 2.25, 0.45, 12), this.thatchMat);
      a2Roof.position.y = 2.45;
      const a2Light = new THREE.PointLight(0xffaa55, pal.lanternInt * 0.85, 10);
      a2Light.position.set(0, 1.9, 1.4);
      this.lanternLights.push(a2Light);
      a2Hall.add(a2Box, a2Banner, a2Roof, a2Light);
      a2Hall.position.set(9.8, 0, -2.6);
      scene.add(a2Hall);

      // 4. Held-Out Vault & HF Archive (0, -10.2)
      const vault = new THREE.Group();
      const vPlinth = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.4, 0.25, 16), this.roadMat);
      vPlinth.position.y = 0.12;
      const vGranary = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 1.18, 2.3, 12), this.bancoMat);
      vGranary.position.set(-1.15, 1.15, 0);
      vGranary.castShadow = true;
      const vCap = new THREE.Mesh(new THREE.ConeGeometry(1.3, 0.95, 12), this.thatchMat);
      vCap.position.set(-1.15, 2.75, 0);
      const vTower = new THREE.Mesh(
        new THREE.BoxGeometry(1.6, 2.5, 1.6),
        this.bancoMat
      );
      vTower.position.set(1.2, 1.25, 0);
      vTower.castShadow = true;
      const hfBeacon = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.45, 0),
        new THREE.MeshStandardMaterial({ color: 0x1e5c3a, emissive: 0x113622, roughness: 0.35 })
      );
      hfBeacon.position.set(1.2, 3.05, 0);
      this.hfBeacon = hfBeacon;
      const vLight = new THREE.PointLight(0xffaa55, pal.lanternInt, 12);
      vLight.position.set(0, 2.1, 0.8);
      this.lanternLights.push(vLight);
      vault.add(vPlinth, vGranary, vCap, vTower, hfBeacon, vLight);
      vault.position.set(0, 0, -10.2);
      scene.add(vault);

      // 5. Nine Canonical Language Pavilions along the Southern Crescent
      for (const st of LANG_STATIONS) {
        const g = new THREE.Group();
        const base = new THREE.Mesh(new THREE.CylinderGeometry(1.18, 1.28, 0.18, 14), this.roadMat);
        base.position.y = 0.09;
        const hitMesh = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.15, 1.9, 10), new THREE.MeshBasicMaterial({ visible: false }));
        hitMesh.position.y = 0.95;
        hitMesh.userData = { langCode: st.lang };
        this.stationMeshes.push(hitMesh);

        for (const [px, pz] of [[-0.7, -0.55], [0.7, -0.55], [-0.7, 0.55], [0.7, 0.55]]) {
          const post = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1.45, 6), woodMat);
          post.position.set(px, 0.72, pz);
          g.add(post);
        }
        const canopy = new THREE.Mesh(
          new THREE.BoxGeometry(1.8, 0.1, 1.5),
          new THREE.MeshStandardMaterial({ color: 0x4f6272, roughness: 0.78 })
        );
        canopy.position.y = 1.48;
        canopy.castShadow = true;

        const ring = new THREE.Mesh(
          new THREE.RingGeometry(1.28, 1.46, 22),
          new THREE.MeshBasicMaterial({ color: 0x4f6272, side: THREE.DoubleSide, transparent: true, opacity: 0.85 })
        );
        ring.rotation.x = -Math.PI / 2;
        ring.position.y = 0.03;

        g.add(base, canopy, ring, hitMesh);
        g.position.set(st.x, 0, st.z);
        scene.add(g);
        this.stationRings.set(st.lang, { ring, canopy, group: g });
      }
    }

    _buildAgents(scene) {
      for (const spec of AGENTS_SPEC) {
        const hub = this.hubMap.get(spec.home) || { x: 0, z: 0 };
        const node = buildArticulatedVillager(this.THREE, spec);
        node.position.set(hub.x, 0, hub.z);
        node.userData.target = { x: hub.x, z: hub.z };
        scene.add(node);
        this.agentNodes.set(spec.id, node);
      }
    }

    setCameraPreset(preset) {
      this.camPreset = preset || "overview";
      if (!this.camera || !this.controls) return;
      if (preset === "follow") {
        const node = this.agentNodes.get(this.selectedAgentId) || this.agentNodes.get("agent1");
        if (node) {
          this.controls.target.set(node.position.x, 1.0, node.position.z);
          this.camera.position.set(node.position.x + 6.2, 6.4, node.position.z + 7.2);
        }
      } else if (preset === "selected_lang") {
        const st = this.langMap.get(this.selectedLang) || LANG_STATIONS[0];
        this.controls.target.set(st.x, 0.9, st.z);
        this.camera.position.set(st.x + 5.5, 6.2, st.z + 7.2);
      } else if (this.hubMap.has(preset)) {
        const h = this.hubMap.get(preset);
        this.controls.target.set(h.x, 1.0, h.z);
        this.camera.position.set(h.x + 6.8, 7.2, h.z + 8.6);
      } else {
        this.camera.position.set(14.5, 21.5, 25.5);
        this.controls.target.set(0, 0.3, 1.8);
      }
      this.controls.update();
    }

    setMotionEnabled(enabled) {
      this.motionEnabled = Boolean(enabled);
    }

    focusAgent(agentId) {
      this.selectedAgentId = agentId || "agent1";
      if (this.camPreset === "follow") {
        this.setCameraPreset("follow");
      }
    }

    update(payload) {
      this.latestPayload = payload;
      if (!payload) return;
      this.selectedLang = payload.selectedLang || "bam";

      // Update 9 language station canopy/ring status colors
      const langsSummary = payload.languages || {};
      for (const st of LANG_STATIONS) {
        const ref = this.stationRings.get(st.lang);
        if (!ref) continue;
        const info = langsSummary[st.lang] || {};
        const doneCount = Array.isArray(info.completed_steps) ? info.completed_steps.length : 0;
        const isDone = info.status === "completed" || doneCount >= 7;
        const isRunning = info.status === "running" || (payload.running && st.lang === this.selectedLang);
        const isSelected = st.lang === this.selectedLang;

        let color = 0x4f6272;
        if (isDone) color = 0x1e5c3a;
        else if (isRunning) color = 0x8c1d24;
        else if (doneCount > 0) color = 0x9a6314;

        ref.canopy.material.color.setHex(color);
        ref.ring.material.color.setHex(isSelected ? 0x181613 : color);
        ref.ring.scale.setScalar(isSelected ? 1.18 : 1.0);
      }

      // Choreography based on active or previewed step
      const step = payload.previewStep || payload.activeStep || "idle";
      const activeSt = this.langMap.get(this.selectedLang) || LANG_STATIONS[0];
      const palaver = this.hubMap.get("palaver_grounding");
      const a1Hub = this.hubMap.get("adaption_scriptorium");
      const a2Hub = this.hubMap.get("nvidia_scriptorium");
      const vault = this.hubMap.get("split_archive");

      const targets = {
        agent1: { x: a1Hub.x + 1.6, z: a1Hub.z + 1.9 },
        agent2: { x: a2Hub.x - 1.6, z: a2Hub.z + 1.9 },
        scorer: { x: -2.4, z: -6.4 },
        hf_courier: { x: 2.6, z: -7.8 },
      };
      const arcs = [];
      let speakerId = "agent1";

      if (step === "baseline_a" || step === "baseline_b") {
        targets.agent1 = { x: activeSt.x - 1.35, z: activeSt.z - 1.55 };
        targets.scorer = { x: activeSt.x + 1.45, z: activeSt.z - 1.45 };
        targets.agent2 = { x: a2Hub.x - 1.4, z: a2Hub.z + 1.8 };
        targets.hf_courier = { x: 2.6, z: -7.8 };
        speakerId = step === "baseline_b" ? "scorer" : "agent1";
        arcs.push({ from: "agent1", to: "scorer", color: 0x9a6314 });
        arcs.push({ from: "scorer", to: vault, color: 0x4f6272 });
      } else if (step === "induce_draft") {
        targets.agent1 = { x: palaver.x - 2.2, z: palaver.z + 1.35 };
        targets.agent2 = { x: a2Hub.x - 1.5, z: a2Hub.z + 1.7 };
        targets.scorer = { x: -2.4, z: -6.4 };
        speakerId = "agent1";
        arcs.push({ from: a1Hub, to: "agent1", color: 0x1b4d6e });
        arcs.push({ from: "agent1", to: palaver, color: 0x1b4d6e });
      } else if (step === "induce_critique") {
        targets.agent1 = { x: palaver.x - 2.3, z: palaver.z + 1.2 };
        targets.agent2 = { x: palaver.x + 2.3, z: palaver.z + 1.2 };
        targets.scorer = { x: -2.4, z: -6.4 };
        speakerId = "agent2";
        arcs.push({ from: a2Hub, to: "agent2", color: 0x8c1d24 });
        arcs.push({ from: "agent2", to: "agent1", color: 0x8c1d24 });
      } else if (step === "induce_signoff") {
        targets.agent1 = { x: palaver.x - 2.1, z: palaver.z + 1.25 };
        targets.agent2 = { x: palaver.x + 2.1, z: palaver.z + 1.25 };
        targets.scorer = { x: -2.4, z: -5.4 };
        targets.hf_courier = { x: 2.6, z: -5.8 };
        speakerId = "agent2";
        arcs.push({ from: "agent1", to: "agent2", color: 0x1e5c3a });
        arcs.push({ from: palaver, to: vault, color: 0x1e5c3a });
      } else if (step === "post_rule_a" || step === "post_rule_b" || payload.completed) {
        targets.agent1 = { x: activeSt.x - 1.4, z: activeSt.z - 1.5 };
        targets.agent2 = { x: palaver.x + 2.35, z: palaver.z + 1.25 };
        targets.scorer = { x: palaver.x - 2.35, z: palaver.z + 1.25 };
        targets.hf_courier = { x: vault.x + 2.8, z: vault.z + 2.4 };
        speakerId = step === "post_rule_b" || payload.completed ? "hf_courier" : "agent1";
        arcs.push({ from: palaver, to: activeSt, color: 0x1e5c3a });
        arcs.push({ from: "agent1", to: "scorer", color: 0x1e5c3a });
        arcs.push({ from: "scorer", to: "hf_courier", color: 0x1e5c3a });
      }

      this.activeSpeakerId = speakerId;
      for (const [id, tgt] of Object.entries(targets)) {
        const node = this.agentNodes.get(id);
        if (!node) continue;
        node.userData.target = tgt;
        if (id === speakerId || payload.running) {
          node.userData.talkingUntil = performance.now() + 2600;
        }
      }

      // Draw concurrent telemetry beams to every language actively running in parallel
      const runningLangs = Array.isArray(payload.activeLangs) ? payload.activeLangs : [];
      for (const rl of runningLangs) {
        if (rl === this.selectedLang) continue;
        const lst = this.langMap.get(rl);
        if (lst) {
          arcs.push({ from: a1Hub, to: lst, color: 0x1b4d6e });
          arcs.push({ from: a2Hub, to: lst, color: 0x8c1d24 });
        }
      }

      this._rebuildArcs(arcs);
      this._updateSpeechBubble(payload, step);
    }

    _rebuildArcs(arcs) {
      if (!this.THREE || !this.scene) return;
      while (this.arcLines.length > 0) {
        this.scene.remove(this.arcLines.pop());
      }
      const resolvePt = (ref) => {
        if (typeof ref === "string") {
          const n = this.agentNodes.get(ref);
          if (n) return n.userData.target || n.position;
          const h = this.hubMap.get(ref) || this.langMap.get(ref);
          if (h) return h;
        }
        return ref || { x: 0, z: 0 };
      };
      for (const spec of arcs) {
        const a = resolvePt(spec.from);
        const b = resolvePt(spec.to);
        if (Math.hypot(b.x - a.x, b.z - a.z) < 0.25) continue;
        const midX = (a.x + b.x) / 2;
        const midZ = (a.z + b.z) / 2;
        const curve = new this.THREE.QuadraticBezierCurve3(
          new this.THREE.Vector3(a.x, 1.35, a.z),
          new this.THREE.Vector3(midX, 3.8, midZ),
          new this.THREE.Vector3(b.x, 1.35, b.z)
        );
        const pts = curve.getPoints(20);
        const geom = new this.THREE.BufferGeometry().setFromPoints(pts);
        const mat = new this.THREE.LineBasicMaterial({
          color: spec.color || 0x1b4d6e,
          transparent: true,
          opacity: 0.78,
        });
        const line = new this.THREE.Line(geom, mat);
        this.scene.add(line);
        this.arcLines.push(line);
      }
    }

    _updateSpeechBubble(payload, step) {
      if (!this.$speechBubble) return;
      const langUpper = String(payload.selectedLang || "bam").toUpperCase();
      const speakerLabel = AGENTS_SPEC.find((a) => a.id === this.activeSpeakerId)?.tag || "Grounder";
      const excerpt = payload.speechExcerpt || `Inspecting ${langUpper} linguistic grounding (${step}).`;
      const conc = Array.isArray(payload.activeLangs) && payload.activeLangs.length
        ? ` <span class="tag api" style="margin-left:4px">${payload.activeLangs.length * 2} AGENTS CONCURRENT</span>`
        : payload.runSealed
          ? ` <span class="tag" style="margin-left:4px">SEALED · REPLAY</span>`
          : "";
      const badge = payload.mutualReady
        ? `<span class="tag sebeni" style="margin-left:6px">READY FOR ASSESSMENT</span>`
        : "";
      this.$speechBubble.innerHTML = `
        <strong>${esc(speakerLabel)}</strong> &middot; <code>${esc(langUpper)}</code> (${esc(step)})${conc}${badge}<br/>
        <span>${esc(excerpt)}</span>
      `;
    }

    _bindThemeObserver() {
      const obs = new MutationObserver(() => {
        if (!this.scene || !this.THREE) return;
        const pal = getWorldPalette();
        this.scene.background = new this.THREE.Color(pal.sky);
        this.scene.fog = new this.THREE.FogExp2(pal.fog, 0.014);
        if (this.groundMat) this.groundMat.color.setHex(pal.ground);
        if (this.roadMat) this.roadMat.color.setHex(pal.road);
        if (this.bancoMat) this.bancoMat.color.setHex(pal.banco);
        if (this.thatchMat) this.thatchMat.color.setHex(pal.thatch);
        if (this.hemiLight) {
          this.hemiLight.color.setHex(pal.hemiSky);
          this.hemiLight.groundColor.setHex(pal.hemiGround);
          this.hemiLight.intensity = pal.hemiInt;
        }
        if (this.sunLight) {
          this.sunLight.color.setHex(pal.sunColor);
          this.sunLight.intensity = pal.sunInt;
        }
        for (const l of this.lanternLights) l.intensity = pal.lanternInt;
      });
      obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    }

    _bindCanvasClick() {
      if (!this.$canvas) return;
      this.$canvas.addEventListener("click", (ev) => {
        if (!this.THREE || !this.camera || !this.stationMeshes.length) return;
        const rect = this.$canvas.getBoundingClientRect();
        const mouse = new this.THREE.Vector2(
          ((ev.clientX - rect.left) / Math.max(1, rect.width)) * 2 - 1,
          -((ev.clientY - rect.top) / Math.max(1, rect.height)) * 2 + 1
        );
        const ray = new this.THREE.Raycaster();
        ray.setFromCamera(mouse, this.camera);
        const hits = ray.intersectObjects(this.stationMeshes, false);
        if (hits.length > 0 && hits[0].object?.userData?.langCode) {
          this.onSelectLang(hits[0].object.userData.langCode);
        }
      });
    }

    _updateFloatingLabels() {
      if (!this.THREE || !this.camera || !this.$labelsLayer || !this.$stageBox) return;
      const w = this.$stageBox.clientWidth;
      const h = this.$stageBox.clientHeight;
      if (!w || !h) return;
      const proj = new this.THREE.Vector3();

      const projectToScreen = (x, y, z) => {
        proj.set(x, y, z).project(this.camera);
        if (proj.z > 1) return null;
        return {
          x: (proj.x * 0.5 + 0.5) * w,
          y: (-proj.y * 0.5 + 0.5) * h,
        };
      };

      // Hub tags
      for (const hub of HUBS) {
        let el = this.hubTagEls.get(hub.id);
        if (!el) {
          el = document.createElement("div");
          el.className = "ed6-hub-tag";
          el.textContent = hub.label;
          this.$labelsLayer.appendChild(el);
          this.hubTagEls.set(hub.id, el);
        }
        const pt = projectToScreen(hub.x, 4.15, hub.z);
        if (!pt) {
          el.style.display = "none";
        } else {
          el.style.display = "block";
          el.style.left = `${pt.x}px`;
          el.style.top = `${pt.y}px`;
        }
      }

      // Language station tags
      const langsSummary = (this.latestPayload && this.latestPayload.languages) || {};
      for (const st of LANG_STATIONS) {
        let el = this.langTagEls.get(st.lang);
        if (!el) {
          el = document.createElement("button");
          el.type = "button";
          el.className = "ed6-lang-tag";
          el.addEventListener("click", () => this.onSelectLang(st.lang));
          this.$labelsLayer.appendChild(el);
          this.langTagEls.set(st.lang, el);
        }
        const info = langsSummary[st.lang] || {};
        const doneCount = Array.isArray(info.completed_steps) ? info.completed_steps.length : 0;
        const isDone = info.status === "completed" || doneCount >= 7;
        const isSel = st.lang === this.selectedLang;
        el.className = `ed6-lang-tag${isSel ? " selected" : ""}${isDone ? " done" : ""}`;
        el.textContent = `${st.lang.toUpperCase()}${isDone ? " ✓" : ""}`;
        const pt = projectToScreen(st.x, 1.9, st.z);
        if (!pt) {
          el.style.display = "none";
        } else {
          el.style.display = "block";
          el.style.left = `${pt.x}px`;
          el.style.top = `${pt.y}px`;
        }
      }

      // Agent tags
      for (const spec of AGENTS_SPEC) {
        const node = this.agentNodes.get(spec.id);
        if (!node) continue;
        let el = this.agentTagEls.get(spec.id);
        if (!el) {
          el = document.createElement("button");
          el.type = "button";
          el.className = `ed6-agent-tag role-${spec.roleKey}`;
          el.textContent = spec.tag;
          el.addEventListener("click", () => {
            this.focusAgent(spec.id);
            this.onSelectAgent(spec.id);
          });
          this.$labelsLayer.appendChild(el);
          this.agentTagEls.set(spec.id, el);
        }
        el.classList.toggle("active-speaker", spec.id === this.activeSpeakerId);
        const pt = projectToScreen(node.position.x, 2.25, node.position.z);
        if (!pt) {
          el.style.display = "none";
        } else {
          el.style.display = "block";
          el.style.left = `${pt.x}px`;
          el.style.top = `${pt.y}px`;
        }
      }
    }

    _animate() {
      if (this.destroyed) return;
      requestAnimationFrame(() => this._animate());

      const now = performance.now();
      for (const [, node] of this.agentNodes.entries()) {
        const ud = node.userData;
        const tgt = ud.target || node.position;
        const dx = tgt.x - node.position.x;
        const dz = tgt.z - node.position.z;
        const dist = Math.hypot(dx, dz);

        if (this.motionEnabled && dist > 0.08) {
          const step = Math.min(dist, 0.11);
          node.position.x += (dx / dist) * step;
          node.position.z += (dz / dist) * step;
          node.rotation.y = Math.atan2(dx, dz);
          ud.walkPhase += 0.22;
          const swing = Math.sin(ud.walkPhase) * 0.45;
          ud.leftLegPivot.rotation.x = swing;
          ud.rightLegPivot.rotation.x = -swing;
          ud.leftArmPivot.rotation.x = -swing * 0.7;
          ud.rightArmPivot.rotation.x = swing * 0.7;
        } else if (!this.motionEnabled && dist > 0.08) {
          node.position.x = tgt.x;
          node.position.z = tgt.z;
          ud.leftLegPivot.rotation.x = 0;
          ud.rightLegPivot.rotation.x = 0;
        } else {
          ud.leftLegPivot.rotation.x *= 0.82;
          ud.rightLegPivot.rotation.x *= 0.82;
          ud.leftArmPivot.rotation.x *= 0.82;
          ud.rightArmPivot.rotation.x *= 0.82;
        }

        const talking = ud.talkingUntil > now || ud.agentId === this.activeSpeakerId;
        ud.ring.scale.setScalar(talking ? 1.15 + Math.sin(now * 0.008) * 0.14 : 1.0);
        ud.ring.material.opacity = talking ? 0.92 : 0.45;
      }

      if (this.hfBeacon) {
        this.hfBeacon.rotation.y += 0.015;
      }
      if (this.camPreset === "follow" && this.controls) {
        const node = this.agentNodes.get(this.selectedAgentId);
        if (node) {
          this.controls.target.set(node.position.x, 1.0, node.position.z);
        }
      }
      if (this.controls) this.controls.update();
      if (this.renderer && this.scene && this.camera) {
        this.renderer.render(this.scene, this.camera);
        this._updateFloatingLabels();
      }
    }
  }

  window.Ed6VillageStage = Ed6VillageStage;
})();
