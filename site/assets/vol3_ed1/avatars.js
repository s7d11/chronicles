/**
 * Real 3D Rigged Human Avatar Loader & Procedural Seated Pose Controller.
 *
 * Loads MIT-licensed rigged `.glb` humanoid meshes (`michelle.glb`, `boss-vernington.glb`, `cz.glb`)
 * via Three.js `GLTFLoader` + `SkeletonUtils.clone`, poses bones into a seated council posture,
 * applies per-chair attire tints + desk props, and provides an immediate sculpted anatomical
 * fallback (frame-1 visible with zero network wait) plus local `.glb` drop-in support.
 */

import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import * as SkeletonUtils from "three/addons/utils/SkeletonUtils.js";

const SKIN_TONES = [0x8d5a3b, 0xc89674, 0x6f4329, 0xd8b295, 0x9e6b48];

/**
 * Build an immediate sculpted anatomical human figure (seated posture) so the 3D Chamber
 * looks rich and grounded on frame 1 before or without external `.glb` network fetches.
 */
export function buildProceduralHumanAvatar(member, seatIndex) {
  const root = new THREE.Group();
  root.name = `proc_human_${member.seat_id}`;

  const primaryCol = new THREE.Color(member.primary_color || "#2b4257");
  const accentCol = new THREE.Color(member.accent_color || "#c9a25e");
  const skinCol = new THREE.Color(SKIN_TONES[(seatIndex + (member.generation || 1)) % SKIN_TONES.length]);
  const darkCol = new THREE.Color(0x262422);

  const clothMat = new THREE.MeshStandardMaterial({ color: primaryCol, roughness: 0.72, metalness: 0.06 });
  const accentMat = new THREE.MeshStandardMaterial({ color: accentCol, roughness: 0.45, metalness: 0.25 });
  const skinMat = new THREE.MeshStandardMaterial({ color: skinCol, roughness: 0.62, metalness: 0.02 });
  const hairMat = new THREE.MeshStandardMaterial({ color: darkCol, roughness: 0.85, metalness: 0.04 });

  // Pelvis & seated thighs (seated height y ~ 0.50)
  const pelvis = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.16, 0.28), clothMat);
  pelvis.position.set(0, 0.52, -0.02);
  pelvis.castShadow = true;
  root.add(pelvis);

  for (const side of [-1, 1]) {
    const thigh = new THREE.Mesh(new THREE.CapsuleGeometry(0.075, 0.28, 6, 12), clothMat);
    thigh.rotation.x = Math.PI / 2;
    thigh.position.set(side * 0.1, 0.5, 0.16);
    thigh.castShadow = true;
    root.add(thigh);

    const shin = new THREE.Mesh(new THREE.CapsuleGeometry(0.06, 0.34, 6, 12), clothMat);
    shin.position.set(side * 0.1, 0.26, 0.31);
    shin.castShadow = true;
    root.add(shin);
  }

  // Upper body rig pivot (breathing + leaning forward when speaking)
  const torsoPivot = new THREE.Group();
  torsoPivot.position.set(0, 0.6, -0.02);
  root.add(torsoPivot);

  const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.15, 0.52, 16), clothMat);
  torso.position.set(0, 0.26, 0);
  torso.scale.set(1.12, 1.0, 0.78);
  torso.castShadow = true;
  torsoPivot.add(torso);

  // Lapel / stole / collar accent
  const accentTrim = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.34, 0.24), accentMat);
  accentTrim.position.set(0, 0.33, 0.03);
  torsoPivot.add(accentTrim);

  // Neck + Head Pivot (tracks active speaker)
  const headPivot = new THREE.Group();
  headPivot.position.set(0, 0.56, 0.01);
  torsoPivot.add(headPivot);

  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.06, 0.1, 12), skinMat);
  neck.position.set(0, 0.04, 0);
  headPivot.add(neck);

  const head = new THREE.Mesh(new THREE.SphereGeometry(0.125, 20, 18), skinMat);
  head.position.set(0, 0.16, 0.01);
  head.scale.set(0.92, 1.08, 0.98);
  head.castShadow = true;
  headPivot.add(head);

  const hairCap = new THREE.Mesh(new THREE.SphereGeometry(0.13, 18, 14, 0, Math.PI * 2, 0, Math.PI * 0.58), hairMat);
  hairCap.position.set(0, 0.18, -0.01);
  hairCap.scale.set(0.95, 1.04, 1.0);
  headPivot.add(hairCap);

  // Subtle eyes & glasses for philosopher
  const eyeMat = new THREE.MeshBasicMaterial({ color: 0x1b1917 });
  for (const side of [-1, 1]) {
    const eye = new THREE.Mesh(new THREE.SphereGeometry(0.012, 8, 8), eyeMat);
    eye.position.set(side * 0.042, 0.175, 0.116);
    headPivot.add(eye);
  }
  if (member.prop_type === "glasses_book") {
    const frameMat = new THREE.MeshStandardMaterial({ color: 0xb8860b, metalness: 0.7, roughness: 0.25 });
    for (const side of [-1, 1]) {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.028, 0.004, 8, 18), frameMat);
      ring.position.set(side * 0.042, 0.175, 0.128);
      headPivot.add(ring);
    }
  }

  // Arms (left + right pivots for debate gestures)
  const leftArmPivot = new THREE.Group();
  leftArmPivot.position.set(-0.23, 0.45, 0);
  torsoPivot.add(leftArmPivot);

  const rightArmPivot = new THREE.Group();
  rightArmPivot.position.set(0.23, 0.45, 0);
  torsoPivot.add(rightArmPivot);

  for (const [pivot, side] of [[leftArmPivot, -1], [rightArmPivot, 1]]) {
    const upper = new THREE.Mesh(new THREE.CapsuleGeometry(0.048, 0.22, 6, 10), clothMat);
    upper.position.set(side * 0.02, -0.12, 0.04);
    upper.rotation.x = -0.35;
    upper.castShadow = true;
    pivot.add(upper);

    const fore = new THREE.Mesh(new THREE.CapsuleGeometry(0.04, 0.2, 6, 10), clothMat);
    fore.position.set(side * 0.01, -0.22, 0.19);
    fore.rotation.x = -1.22;
    fore.castShadow = true;
    pivot.add(fore);

    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.042, 10, 10), skinMat);
    hand.position.set(side * 0.01, -0.24, 0.31);
    pivot.add(hand);
  }

  return {
    root,
    isGLB: false,
    bones: {
      torso: torsoPivot,
      head: headPivot,
      leftArm: leftArmPivot,
      rightArm: rightArmPivot,
    },
    baseRotations: {
      torsoX: 0,
      headY: 0,
      leftArmX: 0,
      rightArmX: 0,
    },
  };
}

function findBone(root, patterns) {
  let found = null;
  root.traverse((obj) => {
    if (found || !obj.isBone) return;
    const low = obj.name.toLowerCase();
    for (const pat of patterns) {
      if (low.includes(pat)) {
        found = obj;
        return;
      }
    }
  });
  return found;
}

/**
 * Normalize scale, tint clothing subtly per generation/chair, and pose a rigged GLB humanoid seated.
 */
function configureRiggedGLB(gltfScene, member) {
  const clone = SkeletonUtils.clone(gltfScene);
  const wrapper = new THREE.Group();
  wrapper.add(clone);

  // Measure and normalize standing height to ~1.70 units
  const box = new THREE.Box3().setFromObject(clone);
  const size = new THREE.Vector3();
  box.getSize(size);
  const scale = size.y > 0.05 ? 1.68 / size.y : 1.0;
  clone.scale.setScalar(scale);

  const scaledBox = new THREE.Box3().setFromObject(clone);
  const center = new THREE.Vector3();
  scaledBox.getCenter(center);
  clone.position.x -= center.x;
  clone.position.z -= center.z;
  clone.position.y -= scaledBox.min.y;

  // Apply subtle generational/chair color shift without washing out skin tones
  const tint = new THREE.Color(member.primary_color || "#2b4257");
  clone.traverse((node) => {
    if (node.isMesh) {
      node.castShadow = true;
      node.receiveShadow = true;
      if (node.material) {
        const mats = Array.isArray(node.material) ? node.material : [node.material];
        const clonedMats = mats.map((m) => {
          const copy = m.clone();
          const nameLow = `${node.name} ${copy.name || ""}`.toLowerCase();
          if (copy.color && !nameLow.includes("skin") && !nameLow.includes("head") && !nameLow.includes("face") && !nameLow.includes("eye") && !nameLow.includes("hair")) {
            copy.color.lerp(tint, 0.32);
          }
          return copy;
        });
        node.material = Array.isArray(node.material) ? clonedMats : clonedMats[0];
      }
    }
  });

  // Programmatic seated council pose on standard Mixamo / ReadyPlayerMe / VRM bone names
  const hips = findBone(clone, ["hips", "pelvis"]);
  const spine = findBone(clone, ["spine1", "spine2", "spine"]);
  const head = findBone(clone, ["head"]);
  const leftUpLeg = findBone(clone, ["leftupleg", "thigh_l", "upleg_l", "l_thigh"]);
  const rightUpLeg = findBone(clone, ["rightupleg", "thigh_r", "upleg_r", "r_thigh"]);
  const leftLeg = findBone(clone, ["leftleg", "calf_l", "shin_l", "l_calf"]);
  const rightLeg = findBone(clone, ["rightleg", "calf_r", "shin_r", "r_calf"]);
  const leftArm = findBone(clone, ["leftarm", "upperarm_l", "l_upperarm"]);
  const rightArm = findBone(clone, ["rightarm", "upperarm_r", "r_upperarm"]);
  const leftForeArm = findBone(clone, ["leftforearm", "forearm_l", "l_forearm"]);
  const rightForeArm = findBone(clone, ["rightforearm", "forearm_r", "r_forearm"]);

  if (leftUpLeg && rightUpLeg) {
    leftUpLeg.rotation.x -= 1.38;
    rightUpLeg.rotation.x -= 1.38;
  }
  if (leftLeg && rightLeg) {
    leftLeg.rotation.x += 1.38;
    rightLeg.rotation.x += 1.38;
  }
  if (leftArm && rightArm) {
    leftArm.rotation.z += 0.95;
    rightArm.rotation.z -= 0.95;
    leftArm.rotation.x += 0.35;
    rightArm.rotation.x += 0.35;
  }
  if (leftForeArm && rightForeArm) {
    leftForeArm.rotation.y -= 0.55;
    rightForeArm.rotation.y += 0.55;
  }
  if (hips) {
    // Drop seated hips gently onto the chair cushion
    clone.position.y -= 0.36;
  }

  return {
    root: wrapper,
    isGLB: true,
    bones: {
      torso: spine || hips || clone,
      head: head || spine || clone,
      leftArm: leftArm || null,
      rightArm: rightArm || null,
    },
    baseRotations: {
      torsoX: (spine || hips || clone).rotation.x,
      headY: (head || spine || clone).rotation.y,
      leftArmX: leftArm ? leftArm.rotation.x : 0,
      rightArmX: rightArm ? rightArm.rotation.x : 0,
    },
  };
}

export class AvatarRegistry {
  constructor(baseUrl) {
    this.baseUrl = baseUrl || "";
    this.loader = new GLTFLoader();
    this.cache = new Map();
  }

  async loadRiggedGLB(url, member) {
    if (!url) return null;
    try {
      let baseScene = this.cache.get(url);
      if (!baseScene) {
        const gltf = await this.loader.loadAsync(url);
        baseScene = gltf.scene;
        this.cache.set(url, baseScene);
      }
      return configureRiggedGLB(baseScene, member);
    } catch (_err) {
      return null;
    }
  }

  async loadFromFile(file, member) {
    const objectUrl = URL.createObjectURL(file);
    try {
      const gltf = await this.loader.loadAsync(objectUrl);
      return configureRiggedGLB(gltf.scene, member);
    } finally {
      URL.revokeObjectURL(objectUrl);
    }
  }
}
