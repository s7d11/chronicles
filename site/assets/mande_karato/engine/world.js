// Sudano-Sahelian Banco, Toron & Bògòlanfini 3D World Builder (Edition No. 8)

function matFlat(scene, name, hex, emissiveHex = null, alpha = 1.0) {
  const m = new BABYLON.StandardMaterial(name, scene);
  m.diffuseColor = BABYLON.Color3.FromHexString(hex);
  m.specularColor = new BABYLON.Color3(0.05, 0.05, 0.05);
  if (emissiveHex) m.emissiveColor = BABYLON.Color3.FromHexString(emissiveHex).scale(0.45);
  m.alpha = alpha;
  return m;
}

function makeBogolanMat(scene, name) {
  const tex = new BABYLON.DynamicTexture(name + "_tex", { width: 128, height: 128 }, scene, false);
  const ctx = tex.getContext();
  ctx.fillStyle = "#B9801F";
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
  tex.update();
  const mat = new BABYLON.StandardMaterial(name, scene);
  mat.diffuseTexture = tex;
  mat.emissiveColor = BABYLON.Color3.FromHexString("#B9801F").scale(0.32);
  mat.specularColor = new BABYLON.Color3(0.06, 0.06, 0.06);
  return mat;
}

export function buildEd8World(scene, room) {
  scene.clearColor = new BABYLON.Color4(0.11, 0.14, 0.29, 1.0);

  const hemi = new BABYLON.HemisphericLight("hemi", new BABYLON.Vector3(0.2, 1, -0.4), scene);
  hemi.diffuse = BABYLON.Color3.FromHexString("#E8C48E");
  hemi.groundColor = BABYLON.Color3.FromHexString("#1F2A5C");
  hemi.intensity = 0.78;

  const sun = new BABYLON.DirectionalLight("dawnSun", new BABYLON.Vector3(-0.45, -0.85, 0.35), scene);
  sun.position = new BABYLON.Vector3(24, 18, -12);
  sun.diffuse = BABYLON.Color3.FromHexString("#F2B866");
  sun.intensity = 0.95;

  const shadowGen = new BABYLON.ShadowGenerator(1024, sun);
  shadowGen.useBlurExponentialShadowMap = true;

  const banco = matFlat(scene, "banco", "#B98D52");
  const bancoDark = matFlat(scene, "bancoDark", "#7D5B34");
  const laterite = matFlat(scene, "laterite", "#8C3F27");
  const indigoVat = matFlat(scene, "indigoVat", "#1F2A5C", "#2A3A7E");
  const toronWood = matFlat(scene, "toronWood", "#54341C");
  const ochreGlow = matFlat(scene, "ochreGlow", "#D99B32", "#B9801F");
  const riverGreen = matFlat(scene, "riverGreen", "#3F7A5A", "#2C5E44");
  const shadowMat = matFlat(scene, "shadowAlcove", "#0E132B");
  const bogolanMat = makeBogolanMat(scene, "bogolanGate");

  for (const p of room.platforms) {
    const w = p.x2 - p.x1;
    const h = 1.6;
    const mesh = BABYLON.MeshBuilder.CreateBox(p.id, { width: w, height: h, depth: 2.6 }, scene);
    mesh.convertToFlatShadedMesh();
    mesh.position.set((p.x1 + p.x2) / 2, p.y - h / 2, 0);
    mesh.material = p.kind.includes("subterranean") || p.kind.includes("marche") ? bancoDark : banco;
    mesh.receiveShadows = true;

    const backWall = BABYLON.MeshBuilder.CreateBox(p.id + "_back", { width: w, height: 4.5, depth: 0.4 }, scene);
    backWall.convertToFlatShadedMesh();
    backWall.position.set((p.x1 + p.x2) / 2, p.y + 2.25, 1.35);
    backWall.material = p.kind.includes("marche") ? banco : (p.kind.includes("subterranean") ? laterite : bancoDark);

    for (let tx = p.x1 + 1.0; tx < p.x2 - 0.6; tx += 2.2) {
      const stub = BABYLON.MeshBuilder.CreateCylinder(`${p.id}_stub_${tx}`, { diameter: 0.14, height: 0.7, tessellation: 6 }, scene);
      stub.rotation.x = Math.PI / 2;
      stub.position.set(tx, p.y + 3.2, 1.05);
      stub.material = toronWood;
    }
  }

  // Toron poles
  for (let i = 0; i < room.toronPoles.length; i++) {
    const tp = room.toronPoles[i];
    const pole = BABYLON.MeshBuilder.CreateCylinder(`toron_pole_${i}`, { diameter: 0.18, height: 2.4, tessellation: 8 }, scene);
    pole.rotation.x = Math.PI / 2;
    pole.position.set(tp.x, tp.y, 0);
    pole.material = ochreGlow;
  }

  // Indigo Dye-Pit Hatch
  const hatch = BABYLON.MeshBuilder.CreateBox("dye_pit_hatch", { width: 1.8, height: 0.24, depth: 1.8 }, scene);
  hatch.convertToFlatShadedMesh();
  hatch.position.set(21.6, 1.52, 0);
  hatch.material = indigoVat;

  // Shadow Stealth Alcoves
  for (const alc of room.shadowAlcoves) {
    const arch = BABYLON.MeshBuilder.CreateBox(alc.id, { width: alc.width, height: 2.4, depth: 0.9 }, scene);
    arch.position.set(alc.x, alc.y + 1.2, 0.95);
    arch.material = shadowMat;
  }

  // Subterranean Niger water under Plural Bridge
  const water = BABYLON.MeshBuilder.CreateBox("cistern_water", { width: 4.4, height: 0.6, depth: 2.8 }, scene);
  water.position.set(34.8, -4.3, 0);
  water.material = riverGreen;

  // First Bùlon Call-and-Answer Gate (Bògòlanfini texture)
  const gateBar = BABYLON.MeshBuilder.CreateBox("blon_gate_bar", { width: 0.58, height: 2.8, depth: 1.9 }, scene);
  gateBar.convertToFlatShadedMesh();
  gateBar.position.set(room.blonGate.x, room.blonGate.y + 1.4, 0);
  gateBar.material = bogolanMat;

  // Plural Bridge (kaba -> kabaw)
  const bridgeStones = [];
  for (let i = 0; i < 3; i++) {
    const stone = BABYLON.MeshBuilder.CreateBox(`kabaw_stone_${i}`, { width: 1.05, height: 0.45, depth: 1.6 }, scene);
    stone.convertToFlatShadedMesh();
    stone.position.set(room.pluralBridge.x1 + 0.6 + i * 1.2, room.pluralBridge.y - 0.22, 0);
    stone.material = ochreGlow;
    stone.isVisible = i === 0;
    bridgeStones.push(stone);
  }

  // Act 2 Showcase: Gates of Parts (-tɔ / -bali)
  const partsGateBar = BABYLON.MeshBuilder.CreateBox("parts_gate_bar", { width: 0.58, height: 2.8, depth: 1.9 }, scene);
  partsGateBar.convertToFlatShadedMesh();
  partsGateBar.position.set(room.partsGate.x, room.partsGate.y + 1.4, 0);
  partsGateBar.material = bogolanMat;

  // Sky-well warm light shaft over Grand Marché Duel Courtyard
  const duelLight = new BABYLON.PointLight("duelLight", new BABYLON.Vector3(room.duelArena.x, room.duelArena.y + 3.2, -1.5), scene);
  duelLight.diffuse = BABYLON.Color3.FromHexString("#F0B85A");
  duelLight.intensity = 1.4;
  duelLight.range = 12;

  const goalArch = BABYLON.MeshBuilder.CreateBox("goal_blon", { width: 1.6, height: 3.1, depth: 1.2 }, scene);
  goalArch.position.set(room.goalBlon.x, room.goalBlon.y + 1.55, 0.4);
  goalArch.material = ochreGlow;

  return { shadowGen, gateBar, partsGateBar, bridgeStones, hatch, goalArch };
}
