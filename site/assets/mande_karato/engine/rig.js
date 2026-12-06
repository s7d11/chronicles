// Option A: Sculpted Faceted Low-Poly 3D Skeletal-Hierarchy Rigs (Babylon.js)
// Articulated 2-segment limbs (shoulder->elbow->hand, hip->knee->foot), flared indigo tunic,
// animated cloth scarf, sculpted Sudano-Sahelian garments, and rim-lit flat shading.

function makeFlatMat(scene, name, hex, emissiveHex = null, emissiveScale = 0.35) {
  const mat = new BABYLON.StandardMaterial(name, scene);
  mat.diffuseColor = BABYLON.Color3.FromHexString(hex);
  mat.specularColor = new BABYLON.Color3(0.08, 0.07, 0.06);
  mat.specularPower = 24;
  if (emissiveHex) {
    mat.emissiveColor = BABYLON.Color3.FromHexString(emissiveHex).scale(emissiveScale);
  }
  return mat;
}

function flatCyl(name, opts, scene, mat, parent, shadowGen = null) {
  const mesh = BABYLON.MeshBuilder.CreateCylinder(name, { tessellation: 7, ...opts }, scene);
  mesh.convertToFlatShadedMesh();
  mesh.material = mat;
  mesh.parent = parent;
  if (shadowGen) shadowGen.addShadowCaster(mesh);
  return mesh;
}

function flatIco(name, radius, scene, mat, parent, shadowGen = null, subdivisions = 1) {
  const mesh = BABYLON.MeshBuilder.CreateIcoSphere(name, { radius, subdivisions, flat: true }, scene);
  mesh.material = mat;
  mesh.parent = parent;
  if (shadowGen) shadowGen.addShadowCaster(mesh);
  return mesh;
}

function makeBogolanTrimMat(scene, name) {
  const tex = new BABYLON.DynamicTexture(name + "_tex", { width: 128, height: 64 }, scene, false);
  const ctx = tex.getContext();
  ctx.fillStyle = "#D49A3A";
  ctx.fillRect(0, 0, 128, 64);
  ctx.strokeStyle = "#19224D";
  ctx.lineWidth = 5;
  ctx.beginPath();
  for (let x = 0; x <= 128; x += 16) {
    ctx.moveTo(x, 12);
    ctx.lineTo(x + 8, 32);
    ctx.lineTo(x + 16, 12);
  }
  ctx.stroke();
  ctx.fillStyle = "#F4F2EC";
  for (let x = 6; x < 128; x += 16) ctx.fillRect(x, 44, 4, 8);
  tex.update();
  const mat = new BABYLON.StandardMaterial(name, scene);
  mat.diffuseTexture = tex;
  mat.emissiveColor = BABYLON.Color3.FromHexString("#B9801F").scale(0.22);
  mat.specularColor = new BABYLON.Color3(0.05, 0.05, 0.05);
  return mat;
}

export function createCourierRig(scene, name = "nsan", shadowGen = null) {
  const root = new BABYLON.TransformNode(name + "_root", scene);
  const pelvis = new BABYLON.TransformNode(name + "_pelvis", scene);
  pelvis.parent = root;
  pelvis.position.y = 0.94;

  const skin = makeFlatMat(scene, name + "_skin", "#623A24");
  const indigo = makeFlatMat(scene, name + "_indigo", "#1F2D63", "#1F2A5C", 0.14);
  const indigoDark = makeFlatMat(scene, name + "_indigoDark", "#141D42");
  const trimMat = makeBogolanTrimMat(scene, name + "_bogolan");
  const ochre = makeFlatMat(scene, name + "_ochre", "#E0AA4A", "#D99B32", 0.5);
  const leather = makeFlatMat(scene, name + "_leather", "#7A4024");
  const hairMat = makeFlatMat(scene, name + "_hair", "#12131E");

  // Pelvis / flared tunic skirt
  const hipSkirt = flatCyl(name + "_skirt", { diameterTop: 0.34, diameterBottom: 0.46, height: 0.34 }, scene, indigo, pelvis, shadowGen);
  hipSkirt.position.y = -0.08;
  const skirtHem = flatCyl(name + "_hem", { diameterTop: 0.45, diameterBottom: 0.48, height: 0.07 }, scene, trimMat, pelvis, shadowGen);
  skirtHem.position.y = -0.25;

  // Torso (athletic tapered chest + shoulders + satchel strap)
  const torso = new BABYLON.TransformNode(name + "_torso", scene);
  torso.parent = pelvis;
  torso.position.y = 0.06;

  const chest = flatCyl(name + "_chest", { diameterTop: 0.44, diameterBottom: 0.31, height: 0.54 }, scene, indigo, torso, shadowGen);
  chest.position.y = 0.27;
  chest.scaling.z = 0.72;

  const collar = flatCyl(name + "_collar", { diameterTop: 0.26, diameterBottom: 0.34, height: 0.08 }, scene, trimMat, torso, shadowGen);
  collar.position.y = 0.53;

  // Diagonal leather courier satchel + pouch
  const strap = BABYLON.MeshBuilder.CreateBox(name + "_strap", { width: 0.06, height: 0.58, depth: 0.31 }, scene);
  strap.convertToFlatShadedMesh();
  strap.material = leather;
  strap.parent = torso;
  strap.position.set(0.02, 0.28, 0);
  strap.rotation.z = 0.42;

  const pouch = BABYLON.MeshBuilder.CreateBox(name + "_pouch", { width: 0.22, height: 0.22, depth: 0.14 }, scene);
  pouch.convertToFlatShadedMesh();
  pouch.material = leather;
  pouch.parent = pelvis;
  pouch.position.set(-0.2, 0.0, 0.14);
  if (shadowGen) shadowGen.addShadowCaster(pouch);

  // Flowing indigo scarf tail (animated by velocity/wind)
  const scarf = new BABYLON.TransformNode(name + "_scarf", scene);
  scarf.parent = torso;
  scarf.position.set(-0.16, 0.5, 0);
  const scarf1 = BABYLON.MeshBuilder.CreateBox(name + "_sc1", { width: 0.34, height: 0.07, depth: 0.16 }, scene);
  scarf1.convertToFlatShadedMesh();
  scarf1.material = ochre;
  scarf1.parent = scarf;
  scarf1.position.set(-0.15, -0.04, 0);

  // Knotted Memory-Cord on belt
  const beltCord = BABYLON.MeshBuilder.CreateTorus(name + "_cord", { diameter: 0.19, thickness: 0.045, tessellation: 12 }, scene);
  beltCord.convertToFlatShadedMesh();
  beltCord.material = ochre;
  beltCord.parent = pelvis;
  beltCord.position.set(0.2, 0.03, -0.14);
  beltCord.isVisible = false;

  // Neck + Sculpted Faceted Head
  const head = new BABYLON.TransformNode(name + "_head", scene);
  head.parent = torso;
  head.position.y = 0.58;
  flatCyl(name + "_neck", { diameterTop: 0.13, diameterBottom: 0.15, height: 0.1 }, scene, skin, head).position.y = 0.04;
  const skull = flatIco(name + "_skull", 0.145, scene, skin, head, shadowGen, 1);
  skull.position.y = 0.19;
  skull.scaling.set(0.95, 1.12, 0.92);
  const hair = flatIco(name + "_hair", 0.15, scene, hairMat, head, shadowGen, 1);
  hair.position.set(-0.02, 0.25, 0);
  hair.scaling.set(1.02, 0.72, 1.0);

  // 2-Segment Articulated Arms (Shoulder -> Elbow -> Hand)
  const makeArm = (side, zOff) => {
    const sh = new BABYLON.TransformNode(`${name}_sh_${side}`, scene);
    sh.parent = torso;
    sh.position.set(0, 0.48, zOff);
    flatIco(`${name}_shCap_${side}`, 0.08, scene, indigo, sh, shadowGen, 1);
    flatCyl(`${name}_uArm_${side}`, { diameterTop: 0.13, diameterBottom: 0.1, height: 0.28 }, scene, indigo, sh, shadowGen).position.y = -0.14;

    const elb = new BABYLON.TransformNode(`${name}_elb_${side}`, scene);
    elb.parent = sh;
    elb.position.y = -0.28;
    flatCyl(`${name}_fArm_${side}`, { diameterTop: 0.095, diameterBottom: 0.075, height: 0.26 }, scene, skin, elb, shadowGen).position.y = -0.13;
    flatIco(`${name}_hand_${side}`, 0.055, scene, skin, elb, shadowGen, 1).position.y = -0.27;
    return { sh, elb };
  };
  const armL = makeArm("L", 0.19);
  const armR = makeArm("R", -0.19);

  // 2-Segment Articulated Legs (Hip -> Knee -> Foot/Sandal)
  const makeLeg = (side, zOff) => {
    const hip = new BABYLON.TransformNode(`${name}_hip_${side}`, scene);
    hip.parent = pelvis;
    hip.position.set(0, -0.08, zOff);
    flatCyl(`${name}_thigh_${side}`, { diameterTop: 0.17, diameterBottom: 0.13, height: 0.42 }, scene, indigoDark, hip, shadowGen).position.y = -0.21;

    const knee = new BABYLON.TransformNode(`${name}_knee_${side}`, scene);
    knee.parent = hip;
    knee.position.y = -0.42;
    flatCyl(`${name}_shin_${side}`, { diameterTop: 0.12, diameterBottom: 0.09, height: 0.4 }, scene, skin, knee, shadowGen).position.y = -0.2;
    const foot = BABYLON.MeshBuilder.CreateBox(`${name}_foot_${side}`, { width: 0.22, height: 0.07, depth: 0.11 }, scene);
    foot.convertToFlatShadedMesh();
    foot.material = leather;
    foot.parent = knee;
    foot.position.set(0.05, -0.41, 0);
    if (shadowGen) shadowGen.addShadowCaster(foot);
    return { hip, knee };
  };
  const legL = makeLeg("L", 0.1);
  const legR = makeLeg("R", -0.1);

  return {
    root,
    bones: { pelvis, torso, head, scarf, armL, armR, legL, legR },
    beltCord,
    facing: 1,
    animTime: 0,
  };
}

export function createElderRig(scene, x, y, shadowGen = null) {
  const root = new BABYLON.TransformNode("mama_koro_root", scene);
  root.position.set(x, y, 0.18);

  const skin = makeFlatMat(scene, "elder_skin", "#5E3722");
  const bone = makeFlatMat(scene, "elder_bone", "#F2EFE6");
  const ochre = makeFlatMat(scene, "elder_ochre", "#D49A3A", "#B9801F", 0.4);
  const trim = makeBogolanTrimMat(scene, "elder_trim");

  // Sculpted flowing grand boubou silhouette
  flatCyl("elder_robe", { diameterTop: 0.4, diameterBottom: 0.72, height: 1.38, tessellation: 8 }, scene, bone, root, shadowGen).position.y = 0.69;
  flatCyl("elder_shawl", { diameterTop: 0.48, diameterBottom: 0.58, height: 0.38, tessellation: 8 }, scene, ochre, root, shadowGen).position.y = 1.15;
  flatCyl("elder_hem", { diameterTop: 0.71, diameterBottom: 0.74, height: 0.08, tessellation: 8 }, scene, trim, root).position.y = 0.05;

  const head = flatIco("elder_head", 0.145, scene, skin, root, shadowGen, 1);
  head.position.y = 1.54;
  head.scaling.set(0.95, 1.1, 0.95);

  const wrap = flatCyl("elder_wrap", { diameterTop: 0.34, diameterBottom: 0.28, height: 0.19, tessellation: 8 }, scene, ochre, root, shadowGen);
  wrap.position.set(0.02, 1.66, 0);
  wrap.rotation.z = -0.12;

  const armOffer = new BABYLON.TransformNode("elder_arm", scene);
  armOffer.parent = root;
  armOffer.position.set(-0.22, 1.2, 0);
  const sleeve = flatCyl("elder_sleeve", { diameterTop: 0.14, diameterBottom: 0.22, height: 0.44 }, scene, bone, armOffer, shadowGen);
  sleeve.rotation.z = Math.PI / 2;
  sleeve.position.x = -0.2;
  flatIco("elder_hand", 0.06, scene, skin, armOffer, shadowGen, 1).position.set(-0.44, -0.02, 0);

  const heldCord = BABYLON.MeshBuilder.CreateTorus("elder_cord", { diameter: 0.24, thickness: 0.055, tessellation: 14 }, scene);
  heldCord.convertToFlatShadedMesh();
  heldCord.material = ochre;
  heldCord.parent = armOffer;
  heldCord.position.set(-0.48, -0.06, 0);

  const cordGlow = new BABYLON.PointLight("elderCordGlow", new BABYLON.Vector3(-0.48, -0.06, -0.25), scene);
  cordGlow.diffuse = BABYLON.Color3.FromHexString("#F0B85A");
  cordGlow.intensity = 0.85;
  cordGlow.range = 4.5;
  cordGlow.parent = armOffer;

  return { root, armOffer, heldCord };
}

export function createDusuRig(scene, x, y, shadowGen = null) {
  const root = new BABYLON.TransformNode("dusu_root", scene);
  root.position.set(x, y, 0.05);
  const skin = makeFlatMat(scene, "dusu_skin", "#623B26");
  const tunic = makeFlatMat(scene, "dusu_tunic", "#8C3F27", "#8C3F27", 0.15);
  const sash = makeFlatMat(scene, "dusu_sash", "#E0AA4A", "#B9801F", 0.3);
  const pants = makeFlatMat(scene, "dusu_pants", "#1A2038");

  flatCyl("dusu_skirt", { diameterTop: 0.34, diameterBottom: 0.46, height: 0.44 }, scene, tunic, root, shadowGen).position.y = 0.82;
  flatCyl("dusu_chest", { diameterTop: 0.44, diameterBottom: 0.32, height: 0.52 }, scene, tunic, root, shadowGen).position.y = 1.24;
  flatCyl("dusu_sash_m", { diameterTop: 0.37, diameterBottom: 0.38, height: 0.1 }, scene, sash, root, shadowGen).position.y = 0.98;
  flatCyl("dusu_legL", { diameterTop: 0.15, diameterBottom: 0.1, height: 0.76 }, scene, pants, root, shadowGen).position.set(0, 0.38, 0.1);
  flatCyl("dusu_legR", { diameterTop: 0.15, diameterBottom: 0.1, height: 0.76 }, scene, pants, root, shadowGen).position.set(0, 0.38, -0.1);
  const hd = flatIco("dusu_head", 0.145, scene, skin, root, shadowGen, 1);
  hd.position.y = 1.66;
  hd.scaling.set(0.95, 1.12, 0.95);
  return { root, baseX: x };
}

export function createSentryRig(scene, patrol, shadowGen = null) {
  const root = new BABYLON.TransformNode(patrol.id + "_root", scene);
  root.position.set(patrol.xMin, patrol.y, 0.05);

  const cloak = makeFlatMat(scene, patrol.id + "_cloak", "#252336");
  const trim = makeFlatMat(scene, patrol.id + "_trim", "#8C3F27");
  const brass = makeFlatMat(scene, patrol.id + "_brass", "#B9801F");
  const lanternMat = makeFlatMat(scene, patrol.id + "_lan", "#FFE08A", "#F0B85A", 0.95);

  flatCyl(patrol.id + "_cloak_m", { diameterTop: 0.38, diameterBottom: 0.62, height: 1.48, tessellation: 8 }, scene, cloak, root, shadowGen).position.y = 0.74;
  flatCyl(patrol.id + "_mantle", { diameterTop: 0.44, diameterBottom: 0.56, height: 0.28, tessellation: 8 }, scene, trim, root, shadowGen).position.y = 1.26;
  flatCyl(patrol.id + "_hood", { diameterTop: 0.18, diameterBottom: 0.34, height: 0.34, tessellation: 7 }, scene, cloak, root, shadowGen).position.y = 1.64;

  // Lantern arm + hanging brass lantern
  const staff = flatCyl(patrol.id + "_arm", { diameterTop: 0.07, diameterBottom: 0.07, height: 0.55 }, scene, brass, root);
  staff.rotation.z = Math.PI / 2;
  staff.position.set(0.32, 1.18, -0.1);
  flatCyl(patrol.id + "_lantern", { diameterTop: 0.14, diameterBottom: 0.18, height: 0.26, tessellation: 6 }, scene, lanternMat, root).position.set(0.56, 1.04, -0.1);

  const cone = BABYLON.MeshBuilder.CreateCylinder(
    patrol.id + "_cone",
    { diameterTop: 0.14, diameterBottom: 2.3, height: patrol.coneRange, tessellation: 14 },
    scene
  );
  cone.rotation.z = Math.PI / 2;
  cone.position.set(0.56 + patrol.coneRange / 2, 0.94, -0.1);
  const coneMat = new BABYLON.StandardMaterial(patrol.id + "_coneMat", scene);
  coneMat.emissiveColor = BABYLON.Color3.FromHexString("#E0AA4A");
  coneMat.alpha = 0.18;
  coneMat.backFaceCulling = false;
  cone.material = coneMat;
  cone.parent = root;

  const light = new BABYLON.PointLight(patrol.id + "_pt", new BABYLON.Vector3(0.58, 1.08, -0.35), scene);
  light.diffuse = BABYLON.Color3.FromHexString("#F4BE5E");
  light.intensity = 1.25;
  light.range = 8;
  light.parent = root;

  return { root, patrol, dir: 1, x: patrol.xMin };
}

export function createKonoScout(scene, x, y) {
  const root = new BABYLON.TransformNode("kono_scout", scene);
  root.position.set(x, y, -0.15);
  const bodyMat = makeFlatMat(scene, "kono_mat", "#C69354");
  const wingMat = makeFlatMat(scene, "kono_wing", "#593B1E");
  const b = flatCyl("kono_body", { diameterTop: 0.12, diameterBottom: 0.16, height: 0.28 }, scene, bodyMat, root);
  b.rotation.z = Math.PI / 2.4;
  flatIco("kono_head", 0.08, scene, bodyMat, root, null, 1).position.set(0.12, 0.08, 0);
  const wings = BABYLON.MeshBuilder.CreateBox("kono_wings", { width: 0.18, height: 0.05, depth: 0.46 }, scene);
  wings.convertToFlatShadedMesh();
  wings.material = wingMat;
  wings.parent = root;
  wings.position.y = 0.04;
  return root;
}

export function updateCourierPose(rig, state, dt) {
  rig.animTime += dt;
  const t = rig.animTime;
  const b = rig.bones;
  rig.root.scaling.x = rig.facing;

  // Baseline reset
  b.pelvis.position.y = 0.94;
  b.torso.rotation.z = 0;
  b.head.rotation.z = 0;
  b.scarf.rotation.z = 0.15 + Math.sin(t * 3.2) * 0.08;
  b.armL.sh.rotation.z = 0; b.armL.elb.rotation.z = 0.25;
  b.armR.sh.rotation.z = 0; b.armR.elb.rotation.z = 0.25;
  b.legL.hip.rotation.z = 0; b.legL.knee.rotation.z = 0;
  b.legR.hip.rotation.z = 0; b.legR.knee.rotation.z = 0;

  if (state === "RUN") {
    const s = Math.sin(t * 13);
    const c = Math.cos(t * 13);
    b.pelvis.position.y = 0.92 + Math.abs(c) * 0.08;
    b.torso.rotation.z = -0.22;
    b.head.rotation.z = 0.14;
    b.scarf.rotation.z = 0.45 + Math.sin(t * 18) * 0.18;
    b.legL.hip.rotation.z = s * 0.78;
    b.legL.knee.rotation.z = s < 0 ? -0.95 * Math.abs(s) : -0.15;
    b.legR.hip.rotation.z = -s * 0.78;
    b.legR.knee.rotation.z = s > 0 ? -0.95 * Math.abs(s) : -0.15;
    b.armL.sh.rotation.z = -s * 0.72;
    b.armL.elb.rotation.z = 0.75;
    b.armR.sh.rotation.z = s * 0.72;
    b.armR.elb.rotation.z = 0.75;
  } else if (state === "CAREFUL_STEP") {
    const s = Math.sin(t * 6.5);
    b.torso.rotation.z = -0.08;
    b.legL.hip.rotation.z = s * 0.34;
    b.legL.knee.rotation.z = -0.22;
    b.legR.hip.rotation.z = -s * 0.34;
    b.legR.knee.rotation.z = -0.22;
    b.armL.sh.rotation.z = -s * 0.24;
    b.armR.sh.rotation.z = s * 0.24;
  } else if (state === "LEAP") {
    b.torso.rotation.z = -0.28;
    b.head.rotation.z = 0.16;
    b.scarf.rotation.z = 0.65 + Math.sin(t * 20) * 0.12;
    b.legL.hip.rotation.z = 0.75;
    b.legL.knee.rotation.z = -0.65;
    b.legR.hip.rotation.z = -0.58;
    b.legR.knee.rotation.z = -0.52;
    b.armL.sh.rotation.z = 1.15;
    b.armL.elb.rotation.z = 0.35;
    b.armR.sh.rotation.z = -0.55;
    b.armR.elb.rotation.z = 0.45;
  } else if (state === "CROUCH_SHADOW") {
    b.pelvis.position.y = 0.56;
    b.torso.rotation.z = -0.44;
    b.head.rotation.z = 0.28;
    b.legL.hip.rotation.z = 0.95;
    b.legL.knee.rotation.z = -1.35;
    b.legR.hip.rotation.z = 0.45;
    b.legR.knee.rotation.z = -1.1;
    b.armL.sh.rotation.z = 0.3;
    b.armR.sh.rotation.z = 0.3;
  } else if (state === "RECEIVE_CORD" || state === "DUEL_STANCE") {
    b.torso.rotation.z = -0.1;
    b.armL.sh.rotation.z = 0.72 + Math.sin(t * 3.5) * 0.08;
    b.armL.elb.rotation.z = 0.45;
    b.armR.sh.rotation.z = 0.56 - Math.sin(t * 3.5) * 0.08;
    b.armR.elb.rotation.z = 0.45;
  } else {
    b.pelvis.position.y = 0.94 + Math.sin(t * 2.4) * 0.025;
    b.armL.sh.rotation.z = Math.sin(t * 2.4) * 0.06;
    b.armR.sh.rotation.z = -Math.sin(t * 2.4) * 0.06;
  }
}
