// Sculpted Sudano-Sahelian Banco, Curved Bùlon Arches, Toron Poles & Sky-Well Sunbeams (Edition No. 8)

function matFlat(scene, name, hex, emissiveHex = null, alpha = 1.0) {
  const m = new BABYLON.StandardMaterial(name, scene);
  m.diffuseColor = BABYLON.Color3.FromHexString(hex);
  m.specularColor = new BABYLON.Color3(0.06, 0.05, 0.04);
  if (emissiveHex) m.emissiveColor = BABYLON.Color3.FromHexString(emissiveHex).scale(0.45);
  m.alpha = alpha;
  return m;
}

function makeBogolanMat(scene, name) {
  const tex = new BABYLON.DynamicTexture(name + "_tex", { width: 128, height: 128 }, scene, false);
  const ctx = tex.getContext();
  ctx.fillStyle = "#C68B29";
  ctx.fillRect(0, 0, 128, 128);
  ctx.strokeStyle = "#19224D";
  ctx.lineWidth = 6;
  for (let y = 16; y < 128; y += 32) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    for (let x = 0; x <= 128; x += 32) {
      ctx.lineTo(x + 16, y - 10);
      ctx.lineTo(x + 32, y);
    }
    ctx.stroke();
  }
  ctx.fillStyle = "#F4F2EC";
  for (let y = 26; y < 128; y += 32) {
    for (let x = 12; x < 128; x += 32) ctx.fillRect(x, y, 8, 4);
  }
  tex.update();
  const mat = new BABYLON.StandardMaterial(name, scene);
  mat.diffuseTexture = tex;
  mat.emissiveColor = BABYLON.Color3.FromHexString("#B9801F").scale(0.32);
  mat.specularColor = new BABYLON.Color3(0.06, 0.06, 0.06);
  return mat;
}

function createSudanoButtress(scene, name, x, y, z, height, mat) {
  const pillar = BABYLON.MeshBuilder.CreateCylinder(
    name,
    { diameterTop: 0.42, diameterBottom: 0.72, height, tessellation: 6 },
    scene
  );
  pillar.convertToFlatShadedMesh();
  pillar.position.set(x, y + height / 2, z);
  pillar.material = mat;

  // Rounded Sudano-Sahelian pinnacle cap
  const cap = BABYLON.MeshBuilder.CreateIcoSphere(name + "_cap", { radius: 0.24, subdivisions: 1, flat: true }, scene);
  cap.position.set(x, y + height + 0.14, z);
  cap.scaling.y = 1.45;
  cap.material = mat;
}

function createSculptedArch(scene, name, cx, baseY, z, span, height, mat, voidMat) {
  const half = span / 2;
  createSudanoButtress(scene, name + "_pL", cx - half, baseY, z, height, mat);
  createSudanoButtress(scene, name + "_pR", cx + half, baseY, z, height, mat);

  // Curved mud-brick arch ring (7 faceted voussoirs)
  const segs = 7;
  for (let i = 0; i <= segs; i++) {
    const a = (Math.PI * i) / segs;
    const vx = cx + Math.cos(a) * half;
    const vy = baseY + height - 0.1 + Math.sin(a) * (half * 0.75);
    const v = BABYLON.MeshBuilder.CreateBox(`${name}_v_${i}`, { width: 0.56, height: 0.48, depth: 0.65 }, scene);
    v.convertToFlatShadedMesh();
    v.position.set(vx, vy, z);
    v.rotation.z = a - Math.PI / 2;
    v.material = mat;
  }

  // Deep recessed shadow doorway interior
  const interior = BABYLON.MeshBuilder.CreateBox(name + "_void", { width: span - 0.35, height: height + half * 0.5, depth: 0.35 }, scene);
  interior.position.set(cx, baseY + (height + half * 0.4) / 2, z + 0.18);
  interior.material = voidMat;
}

function createSkyWellBeam(scene, name, x, y, angleZ = -0.28) {
  const beam = BABYLON.MeshBuilder.CreateCylinder(
    name,
    { diameterTop: 0.9, diameterBottom: 3.1, height: 9.5, tessellation: 10 },
    scene
  );
  beam.position.set(x, y + 4.0, 0.35);
  beam.rotation.z = angleZ;
  const mat = new BABYLON.StandardMaterial(name + "_mat", scene);
  mat.emissiveColor = BABYLON.Color3.FromHexString("#F2BE68");
  mat.alpha = 0.11;
  mat.backFaceCulling = false;
  mat.disableLighting = true;
  beam.material = mat;
}

function createHangingLantern(scene, name, x, y, z, brassMat, flameMat) {
  const cord = BABYLON.MeshBuilder.CreateCylinder(name + "_c", { diameter: 0.04, height: 1.1, tessellation: 5 }, scene);
  cord.position.set(x, y + 0.55, z);
  cord.material = brassMat;
  const lamp = BABYLON.MeshBuilder.CreateCylinder(name + "_l", { diameterTop: 0.16, diameterBottom: 0.22, height: 0.3, tessellation: 6 }, scene);
  lamp.convertToFlatShadedMesh();
  lamp.position.set(x, y, z);
  lamp.material = flameMat;
  const pt = new BABYLON.PointLight(name + "_pt", new BABYLON.Vector3(x, y - 0.1, z - 0.3), scene);
  pt.diffuse = BABYLON.Color3.FromHexString("#F4B858");
  pt.intensity = 1.05;
  pt.range = 9;
}

export function buildEd8World(scene, room) {
  scene.clearColor = new BABYLON.Color4(0.09, 0.13, 0.28, 1.0);
  scene.fogMode = BABYLON.Scene.FOGMODE_EXP2;
  scene.fogDensity = 0.014;
  scene.fogColor = new BABYLON.Color3(0.11, 0.15, 0.3);

  const hemi = new BABYLON.HemisphericLight("hemi", new BABYLON.Vector3(0.2, 1, -0.4), scene);
  hemi.diffuse = BABYLON.Color3.FromHexString("#F2CFA0");
  hemi.groundColor = BABYLON.Color3.FromHexString("#1F2A5C");
  hemi.intensity = 0.72;

  const sun = new BABYLON.DirectionalLight("dawnSun", new BABYLON.Vector3(-0.48, -0.82, 0.32), scene);
  sun.position = new BABYLON.Vector3(24, 19, -12);
  sun.diffuse = BABYLON.Color3.FromHexString("#F7C26B");
  sun.intensity = 1.08;

  const shadowGen = new BABYLON.ShadowGenerator(1024, sun);
  shadowGen.useBlurExponentialShadowMap = true;

  const banco = matFlat(scene, "banco", "#C29456");
  const bancoWarm = matFlat(scene, "bancoWarm", "#A97843");
  const bancoDark = matFlat(scene, "bancoDark", "#75522F");
  const laterite = matFlat(scene, "laterite", "#8C3F27");
  const indigoVat = matFlat(scene, "indigoVat", "#1F2D63", "#2A3D82", 1.0);
  const toronWood = matFlat(scene, "toronWood", "#4D2E18");
  const ochreGlow = matFlat(scene, "ochreGlow", "#E0AA4A", "#C88E2B", 1.0);
  const awningOchre = matFlat(scene, "awningOchre", "#D49635");
  const riverGreen = matFlat(scene, "riverGreen", "#3F7A5A", "#2C5E44", 0.92);
  const shadowMat = matFlat(scene, "shadowAlcove", "#0B0F24");
  const bogolanMat = makeBogolanMat(scene, "bogolanGate");
  const brassMat = matFlat(scene, "brassMat", "#6E4B23");
  const flameMat = matFlat(scene, "flameMat", "#FFE394", "#F4B858", 1.0);
  const escarpMat = matFlat(scene, "escarpMat", "#262D56", "#3E3254", 1.0);

  // 1. Distant Dawn Sky Backdrop + Kuluba Sandstone Escarpment & Granary Silhouettes (Parallax)
  const skyTex = new BABYLON.DynamicTexture("dawnSkyTex", { width: 64, height: 256 }, scene, false);
  const sctx = skyTex.getContext();
  const grad = sctx.createLinearGradient(0, 0, 0, 256);
  grad.addColorStop(0.0, "#141B42");
  grad.addColorStop(0.45, "#2F3568");
  grad.addColorStop(0.76, "#8C5447");
  grad.addColorStop(1.0, "#DFA055");
  sctx.fillStyle = grad;
  sctx.fillRect(0, 0, 64, 256);
  skyTex.update();
  const skyMat = new BABYLON.StandardMaterial("dawnSkyMat", scene);
  skyMat.emissiveTexture = skyTex;
  skyMat.disableLighting = true;
  const skyPlane = BABYLON.MeshBuilder.CreatePlane("dawnSky", { width: 96, height: 28 }, scene);
  skyPlane.position.set(28, 7.5, 11.5);
  skyPlane.material = skyMat;

  // Kuluba cliff mesas & Sudano-Sahelian towers in far parallax
  for (let i = 0; i < 8; i++) {
    const mesa = BABYLON.MeshBuilder.CreateCylinder(
      `kuluba_mesa_${i}`,
      { diameterTop: 6 + (i % 3) * 2.5, diameterBottom: 11 + (i % 2) * 3, height: 6.5 + (i % 3) * 2.2, tessellation: 5 },
      scene
    );
    mesa.convertToFlatShadedMesh();
    mesa.position.set(-2 + i * 9.5, 3.2, 8.8);
    mesa.material = escarpMat;
  }

  // 2. Platforms with Sculpted Sudano-Sahelian Buttresses, Parapets & Projecting Toron Beams
  for (const p of room.platforms) {
    const w = p.x2 - p.x1;
    const h = 1.65;
    const isUnder = p.kind.includes("subterranean") || p.kind.includes("marche");

    const floor = BABYLON.MeshBuilder.CreateBox(p.id, { width: w, height: h, depth: 2.8 }, scene);
    floor.convertToFlatShadedMesh();
    floor.position.set((p.x1 + p.x2) / 2, p.y - h / 2, 0);
    floor.material = isUnder ? bancoDark : banco;
    floor.receiveShadows = true;

    // Warm lip curb along front edge for crisp Prince-of-Persia readability
    const curb = BABYLON.MeshBuilder.CreateBox(p.id + "_curb", { width: w, height: 0.14, depth: 0.24 }, scene);
    curb.convertToFlatShadedMesh();
    curb.position.set((p.x1 + p.x2) / 2, p.y - 0.06, -1.32);
    curb.material = isUnder ? bancoWarm : ochreGlow;

    const backWall = BABYLON.MeshBuilder.CreateBox(p.id + "_back", { width: w, height: 4.8, depth: 0.45 }, scene);
    backWall.convertToFlatShadedMesh();
    backWall.position.set((p.x1 + p.x2) / 2, p.y + 2.4, 1.45);
    backWall.material = p.kind.includes("marche") ? bancoWarm : (isUnder ? laterite : bancoDark);

    // Periodic Sudano-Sahelian buttresses & projecting toron timber poles
    for (let bx = p.x1 + 1.2; bx < p.x2 - 0.6; bx += 3.6) {
      createSudanoButtress(scene, `${p.id}_but_${bx}`, bx, p.y, 1.15, 4.4, isUnder ? bancoDark : bancoWarm);
    }
    for (let tx = p.x1 + 0.9; tx < p.x2 - 0.6; tx += 1.9) {
      for (const ty of [2.5, 3.6]) {
        const stub = BABYLON.MeshBuilder.CreateCylinder(`${p.id}_stub_${tx}_${ty}`, { diameter: 0.13, height: 0.85, tessellation: 6 }, scene);
        stub.rotation.x = Math.PI / 2;
        stub.position.set(tx, p.y + ty, 1.02);
        stub.material = toronWood;
      }
    }
  }

  // 3. Sculpted Curved Bùlon Archways (Màma Kɔrɔ courtyard, First Bùlon, Grand Marché Entrance)
  createSculptedArch(scene, "arch_mama", 19.0, 1.5, 0.95, 2.5, 2.5, banco, shadowMat);
  createSculptedArch(scene, "arch_blon", room.blonGate.x, room.blonGate.y, 0.95, 2.4, 2.5, bancoWarm, shadowMat);
  createSculptedArch(scene, "arch_marche", room.partsGate.x, room.partsGate.y, 0.95, 2.6, 2.6, banco, shadowMat);
  createSculptedArch(scene, "arch_goal", room.goalBlon.x, room.goalBlon.y, 0.75, 2.4, 2.6, ochreGlow, shadowMat);

  // 4. Woven Ochre Market Awnings over Grand Marché Duel Courtyard
  for (let ax = 49.5; ax <= 57.0; ax += 3.6) {
    const awn = BABYLON.MeshBuilder.CreateBox(`marche_awning_${ax}`, { width: 2.8, height: 0.1, depth: 2.2 }, scene);
    awn.convertToFlatShadedMesh();
    awn.position.set(ax, -3.0 + 3.55, 0.3);
    awn.rotation.x = 0.24;
    awn.material = awningOchre;
  }

  // 5. Golden Sky-Well Volumetric Sunbeams & Hanging Oil Lanterns
  createSkyWellBeam(scene, "beam_mama", 18.2, 1.5, -0.26);
  createSkyWellBeam(scene, "beam_cistern", 34.8, -3.0, -0.22);
  createSkyWellBeam(scene, "beam_marche", 53.6, -3.0, -0.24);

  createHangingLantern(scene, "lan_1", 23.2, -0.1, 0.4, brassMat, flameMat);
  createHangingLantern(scene, "lan_2", 31.2, -0.1, 0.4, brassMat, flameMat);
  createHangingLantern(scene, "lan_3", 45.6, -0.1, 0.4, brassMat, flameMat);
  createHangingLantern(scene, "lan_4", 53.8, 0.2, 0.4, brassMat, flameMat);

  // 6. Interactive Toron Traversal Poles
  for (let i = 0; i < room.toronPoles.length; i++) {
    const tp = room.toronPoles[i];
    const pole = BABYLON.MeshBuilder.CreateCylinder(`toron_pole_${i}`, { diameter: 0.19, height: 2.5, tessellation: 8 }, scene);
    pole.rotation.x = Math.PI / 2;
    pole.position.set(tp.x, tp.y, 0);
    pole.material = ochreGlow;
  }

  // 7. Indigo Dye-Pit Hatch
  const hatch = BABYLON.MeshBuilder.CreateCylinder("dye_pit_hatch", { diameter: 2.0, height: 0.28, tessellation: 8 }, scene);
  hatch.convertToFlatShadedMesh();
  hatch.position.set(21.6, 1.54, 0);
  hatch.material = indigoVat;

  // 8. Recessed Arched Shadow Stealth Alcoves
  for (const alc of room.shadowAlcoves) {
    createSculptedArch(scene, alc.id + "_arch", alc.x, alc.y, 0.9, alc.width, 2.2, bancoDark, shadowMat);
  }

  // 9. Emerald Niger Water Channel beneath Plural Bridge
  const water = BABYLON.MeshBuilder.CreateBox("cistern_water", { width: 4.8, height: 0.7, depth: 3.0 }, scene);
  water.position.set(34.8, -4.3, 0);
  water.material = riverGreen;

  // 10. Interactive Bògòlanfini Morpheme Gates & Plural Bridge (kaba -> kabaw)
  const gateBar = BABYLON.MeshBuilder.CreateBox("blon_gate_bar", { width: 0.56, height: 2.8, depth: 1.8 }, scene);
  gateBar.convertToFlatShadedMesh();
  gateBar.position.set(room.blonGate.x, room.blonGate.y + 1.4, 0);
  gateBar.material = bogolanMat;

  const bridgeStones = [];
  for (let i = 0; i < 3; i++) {
    const stone = BABYLON.MeshBuilder.CreateCylinder(`kabaw_stone_${i}`, { diameterTop: 1.08, diameterBottom: 0.88, height: 0.48, tessellation: 6 }, scene);
    stone.convertToFlatShadedMesh();
    stone.position.set(room.pluralBridge.x1 + 0.6 + i * 1.2, room.pluralBridge.y - 0.24, 0);
    stone.material = ochreGlow;
    stone.isVisible = i === 0;
    bridgeStones.push(stone);
  }

  const partsGateBar = BABYLON.MeshBuilder.CreateBox("parts_gate_bar", { width: 0.56, height: 2.8, depth: 1.8 }, scene);
  partsGateBar.convertToFlatShadedMesh();
  partsGateBar.position.set(room.partsGate.x, room.partsGate.y + 1.4, 0);
  partsGateBar.material = bogolanMat;

  // 11. Subtle Floating Dawn Dust Motes (Atmospheric Polish)
  const moteMat = matFlat(scene, "moteMat", "#F7CE76", "#F7CE76", 0.7);
  for (let i = 0; i < 28; i++) {
    const mote = BABYLON.MeshBuilder.CreateIcoSphere(`mote_${i}`, { radius: 0.045, subdivisions: 0, flat: true }, scene);
    mote.position.set(2 + (i * 2.1) % 56, -2.2 + (i * 1.7) % 6.2, -0.6 + (i % 3) * 0.5);
    mote.material = moteMat;
  }

  return { shadowGen, gateBar, partsGateBar, bridgeStones, hatch };
}
