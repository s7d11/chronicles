// Procedural High-Craft Sudano-Sahelian Textures for Three.js Wolfenstein 3D Corridors

export function makeBancoWallTexture(THREE) {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d");

  // Warm sun-baked banco earth gradient
  const g = ctx.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0, "#8B5E34");
  g.addColorStop(0.55, "#B5834C");
  g.addColorStop(1, "#6C4626");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);

  // Subtle organic mud-brick plaster trowel texture
  for (let i = 0; i < 420; i++) {
    ctx.fillStyle = i % 2 === 0 ? "rgba(65,38,18,0.12)" : "rgba(245,212,158,0.09)";
    ctx.fillRect((i * 47) % 256, (i * 83) % 256, 14 + (i % 18), 5 + (i % 7));
  }

  // Carved Sudano-Sahelian geometric frieze band at top
  ctx.fillStyle = "#1F2A5C";
  ctx.fillRect(0, 24, 256, 22);
  ctx.strokeStyle = "#E0AA4A";
  ctx.lineWidth = 3;
  ctx.beginPath();
  for (let x = 0; x <= 256; x += 32) {
    ctx.moveTo(x, 42);
    ctx.lineTo(x + 16, 28);
    ctx.lineTo(x + 32, 42);
  }
  ctx.stroke();

  // Projecting toron timber pole sockets
  ctx.fillStyle = "#3B2212";
  for (const x of [48, 128, 208]) {
    ctx.beginPath();
    ctx.arc(x, 78, 8, 0, Math.PI * 2);
    ctx.fill();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeBogolanDoorTexture(THREE) {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d");

  ctx.fillStyle = "#C48A28";
  ctx.fillRect(0, 0, 256, 256);

  // Heavy indigo arched frame
  ctx.fillStyle = "#19224D";
  ctx.fillRect(0, 0, 256, 24);
  ctx.fillRect(0, 0, 22, 256);
  ctx.fillRect(234, 0, 22, 256);

  // Bògòlanfini chevron & diamond sacred geometry
  ctx.strokeStyle = "#19224D";
  ctx.lineWidth = 7;
  for (let y = 52; y < 240; y += 44) {
    ctx.beginPath();
    for (let x = 22; x <= 234; x += 36) {
      ctx.moveTo(x, y);
      ctx.lineTo(x + 18, y - 16);
      ctx.lineTo(x + 36, y);
    }
    ctx.stroke();
  }
  ctx.fillStyle = "#F4F2EC";
  for (let y = 64; y < 236; y += 44) {
    for (let x = 36; x < 224; x += 36) ctx.fillRect(x, y, 8, 8);
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeFloorTexture(THREE) {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#463425";
  ctx.fillRect(0, 0, 256, 256);
  ctx.strokeStyle = "#2E2016";
  ctx.lineWidth = 4;
  for (let y = 0; y < 256; y += 64) {
    for (let x = 0; x < 256; x += 64) {
      ctx.fillStyle = (x + y) % 128 === 0 ? "#523D2B" : "#443223";
      ctx.fillRect(x + 2, y + 2, 60, 60);
      ctx.strokeRect(x, y, 64, 64);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(16, 10);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeWaterTexture(THREE) {
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 128;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#275E45";
  ctx.fillRect(0, 0, 128, 128);
  ctx.strokeStyle = "rgba(155, 232, 192, 0.35)";
  ctx.lineWidth = 3;
  for (let y = 14; y < 128; y += 24) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.quadraticCurveTo(32, y - 6, 64, y);
    ctx.quadraticCurveTo(96, y + 6, 128, y);
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}
