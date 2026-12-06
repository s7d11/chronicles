// Traditional Sudano-Sahelian Banco & Toron 3D World Builder (Act 1: Niaréla)

function matFlat(scene, name, hex, emissiveHex = null, alpha = 1.0) {
  const m = new BABYLON.StandardMaterial(name, scene);
  m.diffuseColor = BABYLON.Color3.FromHexString(hex);
  m.specularColor = new BABYLON.Color3(0.05, 0.05, 0.05);
  if (emissiveHex) m.emissiveColor = BABYLON.Color3.FromHexString(emissiveHex).scale(0.5);
  m.alpha = alpha;
  return m;
}

export function buildAct1World(scene, room) {
  scene.clearColor = new BABYLON.Color4(0.11, 0.14, 0.29, 1.0); // Deep dawn indigo

  const hemi = new BABYLON.HemisphericLight("hemi", new BABYLON.Vector3(0.2, 1, -0.4), scene);
  hemi.diffuse = BABYLON.Color3.FromHexString("#E8C48E");
  hemi.groundColor = BABYLON.Color3.FromHexString("#1F2A5C");
  hemi.intensity = 0.78;

  const sun = new BABYLON.DirectionalLight("dawnSun", new BABYLON.Vector3(-0.45, -0.85, 0.35), scene);
  sun.diffuse = BABYLON.Color3.FromHexString("#F2B866");
  sun.intensity = 0.95;

  const banco = matFlat(scene, "banco", "#B98D52");
  const bancoDark = matFlat(scene, "bancoDark", "#7D5B34");
  const laterite = matFlat(scene, "laterite", "#8C3F27");
  const indigoVat = matFlat(scene, "indigoVat", "#1F2A5C", "#2A3A7E");
  const toronWood = matFlat(scene, "toronWood", "#54341C");
  const ochreGlow = matFlat(scene, "ochreGlow", "#D99B32", "#B9801F");
  const riverGreen = matFlat(scene, "riverGreen", "#3F7A5A", "#2C5E44");
  const shadowMat = matFlat(scene, "shadowAlcove", "#0E132B");

  // 1. Platforms (rooftops & subterranean banco vaults)
  for (const p of room.platforms) {
    const w = p.x2 - p.x1;
    const h = 1.6;
    const mesh = BABYLON.MeshBuilder.CreateBox(p.id, { width: w, height: h, depth: 2.6 }, scene);
    mesh.convertToFlatShadedMesh();
    mesh.position.set((p.x1 + p.x2) / 2, p.y - h / 2, 0);
    mesh.material = p.kind.includes("subterranean") ? bancoDark : banco;

    // Sudano-Sahelian parapet & projecting toron timber stubs on background wall
    const backWall = BABYLON.MeshBuilder.CreateBox(p.id + "_back", { width: w, height: 4.4, depth: 0.4 }, scene);
    backWall.convertToFlatShadedMesh();
    backWall.position.set((p.x1 + p.x2) / 2, p.y + 2.2, 1.35);
    backWall.material = p.kind.includes("subterranean") ? laterite : bancoDark;

    for (let tx = p.x1 + 1.0; tx < p.x2 - 0.6; tx += 2.2) {
      const stub = BABYLON.MeshBuilder.CreateCylinder(
        `${p.id}_stub_${tx}`,
        { diameter: 0.14, height: 0.7, tessellation: 6 },
        scene
      );
      stub.rotation.x = Math.PI / 2;
      stub.position.set(tx, p.y + 3.2, 1.05);
      stub.material = toronWood;
    }
  }

  // 2. Interactive Toron Traversal Poles
  for (let i = 0; i < room.toronPoles.length; i++) {
    const tp = room.toronPoles[i];
    const pole = BABYLON.MeshBuilder.CreateCylinder(
      `toron_pole_${i}`,
      { diameter: 0.18, height: 2.4, tessellation: 8 },
      scene
    );
    pole.rotation.x = Math.PI / 2;
    pole.position.set(tp.x, tp.y, 0);
    pole.material = ochreGlow;
  }

  // 3. Indigo Dye-Pit Hatch (transition into underground)
  const hatch = BABYLON.MeshBuilder.CreateBox("dye_pit_hatch", { width: 1.8, height: 0.24, depth: 1.8 }, scene);
  hatch.convertToFlatShadedMesh();
  hatch.position.set(21.6, 1.52, 0);
  hatch.material = indigoVat;

  // 4. Shadow Stealth Alcoves
  for (const alc of room.shadowAlcoves) {
    const arch = BABYLON.MeshBuilder.CreateBox(alc.id, { width: alc.width, height: 2.4, depth: 0.9 }, scene);
    arch.position.set(alc.x, alc.y + 1.2, 0.95);
    arch.material = shadowMat;
  }

  // 5. Subterranean Water Channel beneath Plural Bridge gap
  const water = BABYLON.MeshBuilder.CreateBox("cistern_water", { width: 4.4, height: 0.6, depth: 2.8 }, scene);
  water.position.set(34.8, -4.3, 0);
  water.material = riverGreen;

  // 6. First Bùlon Call-and-Answer Gate (unlocks Knotted Cord when opened)
  const gateBar = BABYLON.MeshBuilder.CreateBox("blon_gate_bar", { width: 0.55, height: 2.8, depth: 1.9 }, scene);
  gateBar.convertToFlatShadedMesh();
  gateBar.position.set(room.blonGate.x, room.blonGate.y + 1.4, 0);
  gateBar.material = ochreGlow;

  const gateLight = new BABYLON.PointLight("gateLight", new BABYLON.Vector3(room.blonGate.x - 0.8, room.blonGate.y + 2.4, -0.8), scene);
  gateLight.diffuse = BABYLON.Color3.FromHexString("#E0AA4A");
  gateLight.intensity = 1.2;
  gateLight.range = 8;

  // 7. Plural Bridge (kaba -> kabaw): 1 stone initially, spawns 3 stepping slabs on -w
  const bridgeStones = [];
  for (let i = 0; i < 3; i++) {
    const stone = BABYLON.MeshBuilder.CreateBox(`kabaw_stone_${i}`, { width: 1.05, height: 0.45, depth: 1.6 }, scene);
    stone.convertToFlatShadedMesh();
    stone.position.set(room.pluralBridge.x1 + 0.6 + i * 1.2, room.pluralBridge.y - 0.22, 0);
    stone.material = ochreGlow;
    stone.isVisible = i === 0; // Singular kaba until -w is triggered!
    bridgeStones.push(stone);
  }

  // 8. Goal Bùlon Archway (Exit toward Grand Marché)
  const goalArch = BABYLON.MeshBuilder.CreateBox("goal_blon", { width: 1.6, height: 3.1, depth: 1.2 }, scene);
  goalArch.position.set(room.goalBlon.x, room.goalBlon.y + 1.55, 0.4);
  goalArch.material = ochreGlow;

  return { gateBar, bridgeStones, hatch, goalArch };
}
