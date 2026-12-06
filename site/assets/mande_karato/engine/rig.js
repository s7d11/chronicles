// Option A: Stylized Flat-Shaded 3D Skeletal-Hierarchy Rigs (Edition No. 8)

function makeFlatMat(scene, name, hex, emissiveHex = null) {
  const mat = new BABYLON.StandardMaterial(name, scene);
  mat.diffuseColor = BABYLON.Color3.FromHexString(hex);
  mat.specularColor = new BABYLON.Color3(0.08, 0.08, 0.08);
  if (emissiveHex) {
    mat.emissiveColor = BABYLON.Color3.FromHexString(emissiveHex).scale(0.45);
  }
  return mat;
}

function flatBox(name, opts, scene, mat, parent, shadowGen = null) {
  const mesh = BABYLON.MeshBuilder.CreateBox(name, opts, scene);
  mesh.convertToFlatShadedMesh();
  mesh.material = mat;
  mesh.parent = parent;
  if (shadowGen) shadowGen.addShadowCaster(mesh);
  return mesh;
}

export function createCourierRig(scene, name = "nsan", shadowGen = null) {
  const root = new BABYLON.TransformNode(name + "_root", scene);
  const pelvis = new BABYLON.TransformNode(name + "_pelvis", scene);
  pelvis.parent = root;
  pelvis.position.y = 0.88;

  const skin = makeFlatMat(scene, name + "_skin", "#5C3824");
  const indigo = makeFlatMat(scene, name + "_indigo", "#1F2A5C");
  const ochre = makeFlatMat(scene, name + "_ochre", "#D49A3A", "#B9801F");
  const trouser = makeFlatMat(scene, name + "_trouser", "#181C2E");
  const leather = makeFlatMat(scene, name + "_leather", "#6E3B23");

  const torso = new BABYLON.TransformNode(name + "_torso", scene);
  torso.parent = pelvis;
  flatBox(name + "_chest", { width: 0.36, height: 0.56, depth: 0.24 }, scene, indigo, torso, shadowGen).position.y = 0.28;
  flatBox(name + "_trim", { width: 0.38, height: 0.08, depth: 0.26 }, scene, ochre, torso, shadowGen).position.y = 0.04;
  flatBox(name + "_satchel", { width: 0.14, height: 0.24, depth: 0.28 }, scene, leather, torso, shadowGen).position.set(-0.18, 0.16, 0.06);

  const beltCord = BABYLON.MeshBuilder.CreateTorus(name + "_cord", { diameter: 0.18, thickness: 0.04, tessellation: 10 }, scene);
  beltCord.convertToFlatShadedMesh();
  beltCord.material = ochre;
  beltCord.parent = pelvis;
  beltCord.position.set(0.18, 0.02, -0.1);
  beltCord.isVisible = false;

  const head = new BABYLON.TransformNode(name + "_head", scene);
  head.parent = torso;
  head.position.y = 0.62;
  flatBox(name + "_skull", { width: 0.24, height: 0.26, depth: 0.24 }, scene, skin, head, shadowGen).position.y = 0.12;
  flatBox(name + "_hair", { width: 0.25, height: 0.1, depth: 0.25 }, scene, trouser, head, shadowGen).position.y = 0.24;

  const armL = new BABYLON.TransformNode(name + "_armL", scene);
  armL.parent = torso;
  armL.position.set(0, 0.5, 0.18);
  flatBox(name + "_uArmL", { width: 0.12, height: 0.44, depth: 0.12 }, scene, indigo, armL, shadowGen).position.y = -0.2;

  const armR = new BABYLON.TransformNode(name + "_armR", scene);
  armR.parent = torso;
  armR.position.set(0, 0.5, -0.18);
  flatBox(name + "_uArmR", { width: 0.12, height: 0.44, depth: 0.12 }, scene, indigo, armR, shadowGen).position.y = -0.2;

  const legL = new BABYLON.TransformNode(name + "_legL", scene);
  legL.parent = pelvis;
  legL.position.set(0, 0, 0.08);
  flatBox(name + "_uLegL", { width: 0.15, height: 0.84, depth: 0.15 }, scene, trouser, legL, shadowGen).position.y = -0.42;

  const legR = new BABYLON.TransformNode(name + "_legR", scene);
  legR.parent = pelvis;
  legR.position.set(0, 0, -0.08);
  flatBox(name + "_uLegR", { width: 0.15, height: 0.84, depth: 0.15 }, scene, trouser, legR, shadowGen).position.y = -0.42;

  return { root, bones: { pelvis, torso, head, armL, armR, legL, legR }, beltCord, facing: 1, animTime: 0 };
}

export function createElderRig(scene, x, y, shadowGen = null) {
  const root = new BABYLON.TransformNode("mama_koro_root", scene);
  root.position.set(x, y, 0.15);

  const skin = makeFlatMat(scene, "elder_skin", "#5A3623");
  const bone = makeFlatMat(scene, "elder_bone", "#EFECE3");
  const ochre = makeFlatMat(scene, "elder_ochre", "#C88E2B", "#B9801F");

  flatBox("elder_robe", { width: 0.48, height: 1.38, depth: 0.36 }, scene, bone, root, shadowGen).position.y = 0.69;
  flatBox("elder_shawl", { width: 0.52, height: 0.32, depth: 0.38 }, scene, ochre, root, shadowGen).position.y = 1.16;
  flatBox("elder_head", { width: 0.25, height: 0.26, depth: 0.25 }, scene, skin, root, shadowGen).position.y = 1.54;
  flatBox("elder_wrap", { width: 0.28, height: 0.16, depth: 0.28 }, scene, ochre, root, shadowGen).position.y = 1.66;

  const armOffer = new BABYLON.TransformNode("elder_arm", scene);
  armOffer.parent = root;
  armOffer.position.set(-0.22, 1.18, 0);
  flatBox("elder_arm_mesh", { width: 0.42, height: 0.12, depth: 0.12 }, scene, bone, armOffer, shadowGen).position.x = -0.18;

  const heldCord = BABYLON.MeshBuilder.CreateTorus("elder_cord", { diameter: 0.22, thickness: 0.05, tessellation: 12 }, scene);
  heldCord.convertToFlatShadedMesh();
  heldCord.material = ochre;
  heldCord.parent = armOffer;
  heldCord.position.set(-0.4, -0.04, 0);

  return { root, armOffer, heldCord };
}

export function createDusuRig(scene, x, y, shadowGen = null) {
  const root = new BABYLON.TransformNode("dusu_root", scene);
  root.position.set(x, y, 0.05);
  const skin = makeFlatMat(scene, "dusu_skin", "#5E3A26");
  const tunic = makeFlatMat(scene, "dusu_tunic", "#8C3F27");
  const sash = makeFlatMat(scene, "dusu_sash", "#E0AA4A");
  const pants = makeFlatMat(scene, "dusu_pants", "#1D2238");

  flatBox("dusu_body", { width: 0.38, height: 0.6, depth: 0.26 }, scene, tunic, root, shadowGen).position.y = 1.15;
  flatBox("dusu_sash_m", { width: 0.4, height: 0.1, depth: 0.28 }, scene, sash, root, shadowGen).position.y = 0.92;
  flatBox("dusu_legs", { width: 0.3, height: 0.84, depth: 0.22 }, scene, pants, root, shadowGen).position.y = 0.42;
  flatBox("dusu_head", { width: 0.24, height: 0.26, depth: 0.24 }, scene, skin, root, shadowGen).position.y = 1.62;
  return { root, baseX: x };
}

export function createSentryRig(scene, patrol, shadowGen = null) {
  const root = new BABYLON.TransformNode(patrol.id + "_root", scene);
  root.position.set(patrol.xMin, patrol.y, 0.05);

  const cloak = makeFlatMat(scene, patrol.id + "_cloak", "#2E2A38");
  const trim = makeFlatMat(scene, patrol.id + "_trim", "#8C3F27");
  const lanternMat = makeFlatMat(scene, patrol.id + "_lan", "#F4C257", "#E0AA4A");

  flatBox(patrol.id + "_body", { width: 0.44, height: 1.48, depth: 0.34 }, scene, cloak, root, shadowGen).position.y = 0.74;
  flatBox(patrol.id + "_sash", { width: 0.46, height: 0.14, depth: 0.36 }, scene, trim, root, shadowGen).position.y = 1.05;
  flatBox(patrol.id + "_helm", { width: 0.28, height: 0.28, depth: 0.28 }, scene, cloak, root, shadowGen).position.y = 1.64;

  const lantern = flatBox(patrol.id + "_lantern", { width: 0.16, height: 0.24, depth: 0.16 }, scene, lanternMat, root);
  lantern.position.set(0.38, 1.05, -0.12);

  const cone = BABYLON.MeshBuilder.CreateCylinder(
    patrol.id + "_cone",
    { diameterTop: 0.15, diameterBottom: 2.2, height: patrol.coneRange, tessellation: 12 },
    scene
  );
  cone.rotation.z = Math.PI / 2;
  cone.position.set(0.4 + patrol.coneRange / 2, 0.9, -0.12);
  const coneMat = new BABYLON.StandardMaterial(patrol.id + "_coneMat", scene);
  coneMat.emissiveColor = BABYLON.Color3.FromHexString("#E0AA4A");
  coneMat.alpha = 0.22;
  coneMat.backFaceCulling = false;
  cone.material = coneMat;
  cone.parent = root;

  const light = new BABYLON.PointLight(patrol.id + "_pt", new BABYLON.Vector3(0.45, 1.1, -0.4), scene);
  light.diffuse = BABYLON.Color3.FromHexString("#F0B85A");
  light.intensity = 1.1;
  light.range = 7;
  light.parent = root;

  return { root, patrol, dir: 1, x: patrol.xMin };
}

export function createKonoScout(scene, x, y) {
  const root = new BABYLON.TransformNode("kono_scout", scene);
  root.position.set(x, y, -0.15);
  const bodyMat = makeFlatMat(scene, "kono_mat", "#B98D52");
  const wingMat = makeFlatMat(scene, "kono_wing", "#593B1E");
  flatBox("kono_body", { width: 0.24, height: 0.14, depth: 0.14 }, scene, bodyMat, root);
  flatBox("kono_wing_mesh", { width: 0.18, height: 0.08, depth: 0.34 }, scene, wingMat, root).position.y = 0.04;
  return root;
}

export function updateCourierPose(rig, state, dt) {
  rig.animTime += dt;
  const t = rig.animTime;
  const b = rig.bones;
  rig.root.scaling.x = rig.facing;

  b.pelvis.position.y = 0.88;
  b.torso.rotation.z = 0;
  b.armL.rotation.z = 0;
  b.armR.rotation.z = 0;
  b.legL.rotation.z = 0;
  b.legR.rotation.z = 0;

  if (state === "RUN") {
    const s = Math.sin(t * 13);
    b.pelvis.position.y = 0.88 + Math.abs(Math.cos(t * 13)) * 0.07;
    b.torso.rotation.z = -0.18;
    b.legL.rotation.z = s * 0.72;
    b.legR.rotation.z = -s * 0.72;
    b.armL.rotation.z = -s * 0.65;
    b.armR.rotation.z = s * 0.65;
  } else if (state === "CAREFUL_STEP") {
    const s = Math.sin(t * 6);
    b.torso.rotation.z = -0.06;
    b.legL.rotation.z = s * 0.3;
    b.legR.rotation.z = -s * 0.3;
    b.armL.rotation.z = -s * 0.2;
    b.armR.rotation.z = s * 0.2;
  } else if (state === "LEAP") {
    b.torso.rotation.z = -0.26;
    b.legL.rotation.z = 0.65;
    b.legR.rotation.z = -0.5;
    b.armL.rotation.z = 0.95;
    b.armR.rotation.z = -0.45;
  } else if (state === "CROUCH_SHADOW") {
    b.pelvis.position.y = 0.52;
    b.torso.rotation.z = -0.42;
    b.legL.rotation.z = 0.55;
    b.legR.rotation.z = -0.35;
  } else if (state === "RECEIVE_CORD" || state === "DUEL_STANCE") {
    b.torso.rotation.z = -0.12;
    b.armL.rotation.z = 0.8 + Math.sin(t * 4) * 0.1;
    b.armR.rotation.z = 0.55 - Math.sin(t * 4) * 0.1;
  } else {
    b.pelvis.position.y = 0.88 + Math.sin(t * 2.4) * 0.02;
    b.armL.rotation.z = Math.sin(t * 2.4) * 0.05;
    b.armR.rotation.z = -Math.sin(t * 2.4) * 0.05;
  }
}
