/**
 * Three.js Architectural 3D Veritas Council Chamber.
 *
 * - Light Newsprint default palette (#FBF8F1 sunlit travertine & warm walnut)
 *   with seamless Evening Edition (#1C1A17 warm brass chamber) synchronization.
 * - Curved semi-circular council table with 5 real 3D human chairs, brass microphones,
 *   seat nameplates, and a central K-Veritas Cryptographic Receipt Obelisk.
 * - Loads MIT rigged `.glb` avatars via `AvatarRegistry` (opt-in or on-demand) over
 *   an instant frame-1 anatomical procedural humanoid so the chamber is immediately alive.
 * - Supports camera presets, OrbitControls, click-to-inspect chairs, live elimination/spawn
 *   choreography, and `prefers-reduced-motion`.
 */

import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { AvatarRegistry, buildProceduralHumanAvatar } from "./avatars.js";

const SEAT_ANGLES = [-1.05, -0.525, 0.0, 0.525, 1.05];
const TABLE_RADIUS = 3.15;
const CHAIR_RADIUS = 4.05;

const THEMES = {
  newsprint: {
    bg: 0xf4efe4,
    fog: 0xf4efe4,
    floor: 0xe9e1d2,
    wall: 0xf7f2e8,
    wood: 0x5c3c24,
    brass: 0xb68d40,
    ambient: 0xfff8ed,
    ambientIntensity: 0.95,
    keyColor: 0xfff2dc,
    keyIntensity: 1.35,
  },
  evening: {
    bg: 0x191714,
    fog: 0x191714,
    floor: 0x221f1b,
    wall: 0x26231e,
    wood: 0x3b2618,
    brass: 0xd4a957,
    ambient: 0xcab89d,
    ambientIntensity: 0.55,
    keyColor: 0xffdeb0,
    keyIntensity: 1.55,
  },
};

export class VeritasCouncilStage {
  constructor(container, { avatarBaseUrl = "", onSeatClick = null } = {}) {
    this.container = container;
    this.onSeatClick = onSeatClick;
    this.reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.avatarRegistry = new AvatarRegistry(avatarBaseUrl);
    this.glbEnabled = false;
    this.activeSeatId = null;
    this.seats = new Map(); // seat_id -> { group, anchor, rig, micGlow, spot, seatIndex, member, animPhase }
    this.obeliskPulse = 0;
    this.clock = new THREE.Clock();
    this.raycaster = new THREE.Raycaster();
    this.pointer = new THREE.Vector2();
    this.camTargetPos = new THREE.Vector3(0, 3.6, 7.1);
    this.camLookTarget = new THREE.Vector3(0, 1.15, 0.2);
    this.isAnimatingCam = false;
    this._rafId = null;

    this._initScene();
    this._buildArchitecture();
    this._bindEvents();
    this._animate();
  }

  _currentThemeKey() {
    return document.documentElement.getAttribute("data-theme") === "evening" ? "evening" : "newsprint";
  }

  _initScene() {
    const t = THEMES[this._currentThemeKey()];
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(t.bg);
    this.scene.fog = new THREE.Fog(t.fog, 14, 30);

    const w = Math.max(320, this.container.clientWidth || 800);
    const h = Math.max(320, this.container.clientHeight || 520);

    this.camera = new THREE.PerspectiveCamera(42, w / h, 0.1, 60);
    this.camera.position.copy(this.camTargetPos);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    this.renderer.setSize(w, h);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.04;

    this.container.innerHTML = "";
    this.container.appendChild(this.renderer.domElement);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.minDistance = 2.6;
    this.controls.maxDistance = 13.5;
    this.controls.maxPolarAngle = Math.PI * 0.48;
    this.controls.target.copy(this.camLookTarget);
    this.controls.update();

    this.ambientLight = new THREE.AmbientLight(t.ambient, t.ambientIntensity);
    this.scene.add(this.ambientLight);

    this.keyLight = new THREE.DirectionalLight(t.keyColor, t.keyIntensity);
    this.keyLight.position.set(4.5, 9.5, 6.2);
    this.keyLight.castShadow = true;
    this.keyLight.shadow.mapSize.set(1024, 1024);
    this.keyLight.shadow.camera.near = 1;
    this.keyLight.shadow.camera.far = 26;
    const d = 7.5;
    this.keyLight.shadow.camera.left = -d;
    this.keyLight.shadow.camera.right = d;
    this.keyLight.shadow.camera.top = d;
    this.keyLight.shadow.camera.bottom = -d;
    this.scene.add(this.keyLight);

    this.fillLight = new THREE.DirectionalLight(0xcde2f5, 0.42);
    this.fillLight.position.set(-6.0, 5.0, -3.5);
    this.scene.add(this.fillLight);
  }

  _buildArchitecture() {
    const t = THEMES[this._currentThemeKey()];

    // Travertine circular chamber floor with subtle inlay rings
    this.floorMat = new THREE.MeshStandardMaterial({ color: t.floor, roughness: 0.85, metalness: 0.04 });
    const floor = new THREE.Mesh(new THREE.CylinderGeometry(11.5, 11.5, 0.2, 64), this.floorMat);
    floor.position.y = -0.1;
    floor.receiveShadow = true;
    this.scene.add(floor);

    this.brassMat = new THREE.MeshStandardMaterial({ color: t.brass, roughness: 0.32, metalness: 0.72 });
    const floorRing = new THREE.Mesh(new THREE.RingGeometry(4.68, 4.76, 64), this.brassMat);
    floorRing.rotation.x = -Math.PI / 2;
    floorRing.position.y = 0.005;
    this.scene.add(floorRing);

    // Semi-circular classical colonnade backdrop
    this.wallMat = new THREE.MeshStandardMaterial({ color: t.wall, roughness: 0.9, metalness: 0.02 });
    const backdrop = new THREE.Mesh(
      new THREE.CylinderGeometry(8.6, 8.6, 5.2, 48, 1, true, Math.PI * 0.65, Math.PI * 0.7),
      new THREE.MeshStandardMaterial({ color: t.wall, roughness: 0.92, side: THREE.BackSide })
    );
    backdrop.position.y = 2.6;
    this.scene.add(backdrop);

    for (let i = -3; i <= 3; i++) {
      const ang = i * 0.36;
      const colX = Math.sin(ang) * 7.8;
      const colZ = -Math.cos(ang) * 7.8;
      const col = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.28, 5.0, 18), this.wallMat);
      col.position.set(colX, 2.5, colZ);
      col.castShadow = true;
      col.receiveShadow = true;
      this.scene.add(col);

      const cap = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.22, 0.68), this.wallMat);
      cap.position.set(colX, 5.0, colZ);
      this.scene.add(cap);
    }

    // Curved walnut council table (extruded arc)
    this.woodMat = new THREE.MeshStandardMaterial({ color: t.wood, roughness: 0.42, metalness: 0.08 });
    const arcShape = new THREE.Shape();
    const innerR = TABLE_RADIUS - 0.56;
    const outerR = TABLE_RADIUS + 0.56;
    const startA = -1.32;
    const endA = 1.32;
    arcShape.absarc(0, 0, outerR, startA + Math.PI / 2, endA + Math.PI / 2, false);
    arcShape.absarc(0, 0, innerR, endA + Math.PI / 2, startA + Math.PI / 2, true);
    arcShape.closePath();

    const tableGeo = new THREE.ExtrudeGeometry(arcShape, {
      depth: 0.12,
      bevelEnabled: true,
      bevelThickness: 0.02,
      bevelSize: 0.02,
      bevelSegments: 2,
      curveSegments: 40,
    });
    tableGeo.rotateX(Math.PI / 2);
    const tableTop = new THREE.Mesh(tableGeo, this.woodMat);
    tableTop.position.y = 0.84;
    tableTop.castShadow = true;
    tableTop.receiveShadow = true;
    this.scene.add(tableTop);

    // Table pedestal legs
    for (const ang of [-1.1, -0.55, 0, 0.55, 1.1]) {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.11, 0.78, 12), this.woodMat);
      leg.position.set(Math.sin(ang) * TABLE_RADIUS, 0.39, -Math.cos(ang) * TABLE_RADIUS);
      leg.castShadow = true;
      this.scene.add(leg);
    }

    // Central K-Veritas Cryptographic Receipt Obelisk
    const plinth = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.72, 0.32, 24), this.wallMat);
    plinth.position.set(0, 0.16, -0.35);
    plinth.receiveShadow = true;
    this.scene.add(plinth);

    this.obeliskMat = new THREE.MeshStandardMaterial({
      color: 0x2b4257,
      emissive: 0x16384d,
      emissiveIntensity: 0.35,
      roughness: 0.22,
      metalness: 0.45,
    });
    this.obelisk = new THREE.Mesh(new THREE.OctahedronGeometry(0.32, 0), this.obeliskMat);
    this.obelisk.scale.set(0.85, 1.8, 0.85);
    this.obelisk.position.set(0, 0.98, -0.35);
    this.obelisk.castShadow = true;
    this.scene.add(this.obelisk);

    const halo = new THREE.Mesh(new THREE.TorusGeometry(0.54, 0.018, 10, 48), this.brassMat);
    halo.rotation.x = Math.PI / 2;
    halo.position.set(0, 0.36, -0.35);
    this.scene.add(halo);
  }

  _buildChairFurniture(seatIndex, member) {
    const ang = SEAT_ANGLES[seatIndex] ?? 0;
    const chairGroup = new THREE.Group();
    const cx = Math.sin(ang) * CHAIR_RADIUS;
    const cz = -Math.cos(ang) * CHAIR_RADIUS;
    chairGroup.position.set(cx, 0, cz);
    chairGroup.rotation.y = -ang;

    const leatherMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(member.primary_color || "#2b4257").multiplyScalar(0.62),
      roughness: 0.65,
      metalness: 0.08,
    });

    const seatMesh = new THREE.Mesh(new THREE.BoxGeometry(0.64, 0.1, 0.6), leatherMat);
    seatMesh.position.set(0, 0.46, 0);
    seatMesh.castShadow = true;
    chairGroup.add(seatMesh);

    const backMesh = new THREE.Mesh(new THREE.BoxGeometry(0.64, 0.78, 0.1), leatherMat);
    backMesh.position.set(0, 0.88, -0.26);
    backMesh.castShadow = true;
    chairGroup.add(backMesh);

    const basePedestal = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.24, 0.44, 12), this.woodMat);
    basePedestal.position.set(0, 0.22, 0);
    chairGroup.add(basePedestal);

    // Desk microphone & active speaker indicator ring on table
    const micGroup = new THREE.Group();
    const mx = Math.sin(ang) * (TABLE_RADIUS + 0.18);
    const mz = -Math.cos(ang) * (TABLE_RADIUS + 0.18);
    micGroup.position.set(mx, 0.86, mz);
    micGroup.rotation.y = -ang;

    const micBase = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.075, 0.03, 14), this.brassMat);
    micGroup.add(micBase);
    const micStem = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.01, 0.28, 8), this.brassMat);
    micStem.position.set(0, 0.14, 0.04);
    micStem.rotation.x = 0.28;
    micGroup.add(micStem);

    const micGlowMat = new THREE.MeshStandardMaterial({
      color: 0xb68d40,
      emissive: 0x000000,
      emissiveIntensity: 0.0,
      roughness: 0.3,
    });
    const micGlow = new THREE.Mesh(new THREE.SphereGeometry(0.028, 12, 12), micGlowMat);
    micGlow.position.set(0, 0.27, 0.08);
    micGroup.add(micGlow);

    // Subtle spotlight over speaker
    const spot = new THREE.PointLight(0xffdfa3, 0.0, 4.5);
    spot.position.set(cx, 2.55, cz + 0.25);

    this.scene.add(chairGroup);
    this.scene.add(micGroup);
    this.scene.add(spot);

    const avatarAnchor = new THREE.Group();
    avatarAnchor.position.set(0, 0.0, 0.04);
    chairGroup.add(avatarAnchor);

    return { chairGroup, avatarAnchor, micGlowMat, spot, ang };
  }

  async syncRoster(roster, { loadRiggedGLB = false } = {}) {
    if (!Array.isArray(roster)) return;
    if (loadRiggedGLB) this.glbEnabled = true;

    for (const member of roster) {
      const seatId = member.seat_id;
      const seatIdx = Number(member.seat_index ?? 0);
      let slot = this.seats.get(seatId);
      if (!slot) {
        const furn = this._buildChairFurniture(seatIdx, member);
        slot = {
          ...furn,
          seatId,
          seatIndex: seatIdx,
          member,
          rig: null,
          generationKey: "",
          spawnTransition: 0,
        };
        this.seats.set(seatId, slot);
      }

      const genKey = `${member.character_name}|${member.generation}|${member.avatar_glb}|${member.primary_color}`;
      const changed = slot.generationKey !== genKey;
      slot.member = member;

      if (changed) {
        slot.generationKey = genKey;
        slot.spawnTransition = 1.0;
        this._mountRig(slot, buildProceduralHumanAvatar(member, seatIdx));
      }

      if (this.glbEnabled && (!slot.rig || !slot.rig.isGLB) && member.avatar_glb) {
        const url = this.avatarRegistry.baseUrl ? `${this.avatarRegistry.baseUrl}${member.avatar_glb}` : "";
        if (url) {
          this.avatarRegistry.loadRiggedGLB(url, member).then((glbRig) => {
            if (glbRig && slot.member.character_name === member.character_name) {
              this._mountRig(slot, glbRig);
            }
          });
        }
      }
    }
  }

  _mountRig(slot, rig) {
    while (slot.avatarAnchor.children.length > 0) {
      slot.avatarAnchor.remove(slot.avatarAnchor.children[0]);
    }
    rig.root.userData.seatId = slot.seatId;
    rig.root.traverse((child) => {
      child.userData.seatId = slot.seatId;
    });
    slot.avatarAnchor.add(rig.root);
    slot.rig = rig;
  }

  async applyCustomGLB(seatId, file) {
    const slot = this.seats.get(seatId);
    if (!slot || !file) return false;
    const rig = await this.avatarRegistry.loadFromFile(file, slot.member);
    if (rig) {
      this._mountRig(slot, rig);
      return true;
    }
    return false;
  }

  enableRiggedGLBs() {
    this.glbEnabled = true;
    const roster = Array.from(this.seats.values()).map((s) => s.member);
    return this.syncRoster(roster, { loadRiggedGLB: true });
  }

  setActiveSpeaker(seatId) {
    this.activeSeatId = seatId;
    this.obeliskPulse = 1.0;
    for (const [sid, slot] of this.seats.entries()) {
      const isActive = sid === seatId;
      slot.micGlowMat.emissive.setHex(isActive ? 0xd94e2a : 0x000000);
      slot.micGlowMat.emissiveIntensity = isActive ? 1.4 : 0.0;
      slot.spot.intensity = isActive ? 1.4 : 0.0;
    }
  }

  triggerEliminationEffect(seatId) {
    const slot = this.seats.get(seatId);
    if (!slot) return;
    slot.micGlowMat.emissive.setHex(0xb91c1c);
    slot.micGlowMat.emissiveIntensity = 2.4;
    slot.spawnTransition = 1.0;
  }

  setCameraPreset(preset) {
    if (preset === "overview") {
      this.camTargetPos.set(0, 3.6, 7.1);
      this.camLookTarget.set(0, 1.15, 0.2);
    } else if (preset === "speaker" && this.activeSeatId && this.seats.has(this.activeSeatId)) {
      const slot = this.seats.get(this.activeSeatId);
      const pos = new THREE.Vector3();
      slot.chairGroup.getWorldPosition(pos);
      this.camLookTarget.set(pos.x, 1.32, pos.z);
      this.camTargetPos.set(pos.x * 0.35, 1.88, pos.z + 2.45);
    } else if (preset === "student" && this.seats.has("student")) {
      const slot = this.seats.get("student");
      const pos = new THREE.Vector3();
      slot.chairGroup.getWorldPosition(pos);
      this.camTargetPos.set(pos.x - 0.55, 1.68, pos.z + 1.05);
      this.camLookTarget.set(-0.5, 1.2, -2.5);
    } else if (preset === "overhead") {
      this.camTargetPos.set(0, 8.8, 3.2);
      this.camLookTarget.set(0, 0.6, -1.6);
    }
    this.isAnimatingCam = true;
  }

  syncTheme() {
    const t = THEMES[this._currentThemeKey()];
    this.scene.background.setHex(t.bg);
    this.scene.fog.color.setHex(t.fog);
    this.floorMat.color.setHex(t.floor);
    this.wallMat.color.setHex(t.wall);
    this.woodMat.color.setHex(t.wood);
    this.brassMat.color.setHex(t.brass);
    this.ambientLight.color.setHex(t.ambient);
    this.ambientLight.intensity = t.ambientIntensity;
    this.keyLight.color.setHex(t.keyColor);
    this.keyLight.intensity = t.keyIntensity;
  }

  _bindEvents() {
    this._onResize = () => {
      const w = Math.max(320, this.container.clientWidth || 800);
      const h = Math.max(320, this.container.clientHeight || 520);
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(w, h);
    };
    window.addEventListener("resize", this._onResize);

    this._onClick = (ev) => {
      if (!this.onSeatClick) return;
      const rect = this.renderer.domElement.getBoundingClientRect();
      this.pointer.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
      this.pointer.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
      this.raycaster.setFromCamera(this.pointer, this.camera);
      const hits = this.raycaster.intersectObjects(this.scene.children, true);
      for (const hit of hits) {
        if (hit.object?.userData?.seatId) {
          this.onSeatClick(hit.object.userData.seatId);
          return;
        }
      }
    };
    this.renderer.domElement.addEventListener("click", this._onClick);

    // Watch documentElement data-theme changes cleanly
    this._themeObs = new MutationObserver(() => this.syncTheme());
    this._themeObs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  }

  _animate() {
    this._rafId = requestAnimationFrame(() => this._animate());
    const dt = Math.min(0.05, this.clock.getDelta());
    const elapsed = this.clock.elapsedTime;

    if (this.isAnimatingCam) {
      const step = this.reducedMotion ? 1.0 : Math.min(1.0, dt * 4.5);
      this.camera.position.lerp(this.camTargetPos, step);
      this.controls.target.lerp(this.camLookTarget, step);
      if (this.camera.position.distanceTo(this.camTargetPos) < 0.04) {
        this.isAnimatingCam = false;
      }
    }

    // Rotate central K-Veritas receipt obelisk gently
    if (!this.reducedMotion) {
      this.obelisk.rotation.y += dt * 0.45;
      this.obelisk.position.y = 0.98 + Math.sin(elapsed * 1.6) * 0.035;
    }
    if (this.obeliskPulse > 0) {
      this.obeliskPulse = Math.max(0, this.obeliskPulse - dt * 1.2);
      this.obeliskMat.emissiveIntensity = 0.35 + this.obeliskPulse * 1.45;
    }

    // Animate seated human figures (breathing, head-tracking active speaker, expressive hand gestures)
    const activeSlot = this.activeSeatId ? this.seats.get(this.activeSeatId) : null;
    for (const [sid, slot] of this.seats.entries()) {
      const rig = slot.rig;
      if (!rig) continue;

      if (slot.spawnTransition > 0) {
        slot.spawnTransition = Math.max(0, slot.spawnTransition - dt * 1.6);
        slot.avatarAnchor.position.z = 0.04 - slot.spawnTransition * 0.65;
      } else {
        slot.avatarAnchor.position.z = 0.04;
      }

      if (this.reducedMotion) continue;

      const isSpeaking = sid === this.activeSeatId;
      const phase = elapsed * 2.1 + slot.seatIndex * 1.3;

      if (rig.bones.torso) {
        const lean = isSpeaking ? 0.09 + Math.sin(elapsed * 3.1) * 0.025 : Math.sin(phase * 0.7) * 0.015;
        rig.bones.torso.rotation.x = rig.baseRotations.torsoX + lean;
      }
      if (rig.bones.head) {
        let targetYaw = 0;
        if (isSpeaking) {
          targetYaw = Math.sin(elapsed * 1.7) * 0.16;
        } else if (activeSlot) {
          const diff = activeSlot.seatIndex - slot.seatIndex;
          targetYaw = Math.max(-0.42, Math.min(0.42, -diff * 0.14));
        }
        rig.bones.head.rotation.y = THREE.MathUtils.lerp(
          rig.bones.head.rotation.y,
          rig.baseRotations.headY + targetYaw,
          dt * 3.5
        );
      }
      if (rig.bones.rightArm && isSpeaking) {
        rig.bones.rightArm.rotation.x = rig.baseRotations.rightArmX - 0.12 + Math.sin(elapsed * 4.4) * 0.14;
      } else if (rig.bones.rightArm) {
        rig.bones.rightArm.rotation.x = THREE.MathUtils.lerp(
          rig.bones.rightArm.rotation.x,
          rig.baseRotations.rightArmX,
          dt * 3.0
        );
      }
    }

    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    if (this._rafId) cancelAnimationFrame(this._rafId);
    window.removeEventListener("resize", this._onResize);
    this.renderer.domElement.removeEventListener("click", this._onClick);
    this._themeObs?.disconnect();
    this.controls.dispose();
    this.renderer.dispose();
  }
}
