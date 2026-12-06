// Three.js First-Person Wolfenstein 3D World + High-Fidelity Sculpted RGBA Character Billboards
import { MAZE_ROWS, TILE_SIZE, ENTITIES } from "./maze.js";
import { makeBancoWallTexture, makeBogolanDoorTexture, makeFloorTexture, makeWaterTexture } from "./textures.js";

export function buildWolfensteinWorld(THREE, canvas, spriteBaseUrl) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#141B3E");
  scene.fog = new THREE.FogExp2("#141B3E", 0.068);

  const camera = new THREE.PerspectiveCamera(68, 16 / 10, 0.12, 48);

  // Warm dawn + cool indigo subterranean ambient
  const hemi = new THREE.HemisphereLight("#F2CFA0", "#1E2859", 1.05);
  scene.add(hemi);

  const playerLantern = new THREE.PointLight("#F4BE62", 2.2, 13.5, 1.4);
  scene.add(playerLantern);

  const bancoTex = makeBancoWallTexture(THREE);
  const doorTex = makeBogolanDoorTexture(THREE);
  const floorTex = makeFloorTexture(THREE);
  const waterTex = makeWaterTexture(THREE);

  const wallMat = new THREE.MeshStandardMaterial({ map: bancoTex, roughness: 0.9, metalness: 0.04 });
  const doorMat = new THREE.MeshStandardMaterial({ map: doorTex, emissive: new THREE.Color("#B9801F"), emissiveIntensity: 0.18, roughness: 0.7 });
  const floorMat = new THREE.MeshStandardMaterial({ map: floorTex, roughness: 0.95 });
  const ceilMat = new THREE.MeshStandardMaterial({ color: "#191E3A", roughness: 1.0 });
  const waterMat = new THREE.MeshStandardMaterial({ map: waterTex, emissive: new THREE.Color("#2D6B4F"), emissiveIntensity: 0.35, roughness: 0.25 });
  const woodMat = new THREE.MeshStandardMaterial({ color: "#4D2E18", roughness: 0.9 });
  const bridgeMat = new THREE.MeshStandardMaterial({ color: "#D99B32", emissive: new THREE.Color("#B9801F"), emissiveIntensity: 0.25, roughness: 0.6 });

  const cols = MAZE_ROWS[0].length;
  const rows = MAZE_ROWS.length;
  const wallH = 3.1;

  // Floor & Vault Ceiling
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(cols * TILE_SIZE, rows * TILE_SIZE), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.position.set((cols * TILE_SIZE) / 2 - TILE_SIZE / 2, 0, (rows * TILE_SIZE) / 2 - TILE_SIZE / 2);
  scene.add(floor);

  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(cols * TILE_SIZE, rows * TILE_SIZE), ceilMat);
  ceil.rotation.x = Math.PI / 2;
  ceil.position.set((cols * TILE_SIZE) / 2 - TILE_SIZE / 2, wallH, (rows * TILE_SIZE) / 2 - TILE_SIZE / 2);
  scene.add(ceil);

  const wallGeo = new THREE.BoxGeometry(TILE_SIZE, wallH, TILE_SIZE);
  const toronGeo = new THREE.CylinderGeometry(0.07, 0.07, TILE_SIZE + 0.45, 6);
  toronGeo.rotateZ(Math.PI / 2);

  let blonGateMesh = null;
  let partsGateMesh = null;
  const bridgeSlabs = [];
  const flickeringLights = [];

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const ch = MAZE_ROWS[r][c];
      const wx = c * TILE_SIZE;
      const wz = r * TILE_SIZE;

      if (ch === "#") {
        const m = new THREE.Mesh(wallGeo, wallMat);
        m.position.set(wx, wallH / 2, wz);
        scene.add(m);
        if ((r + c) % 3 === 0) {
          const pole = new THREE.Mesh(toronGeo, woodMat);
          pole.position.set(wx, wallH - 0.55, wz);
          scene.add(pole);
        }
      } else if (ch === "G") {
        blonGateMesh = new THREE.Mesh(new THREE.BoxGeometry(TILE_SIZE, wallH, 0.35), doorMat);
        blonGateMesh.position.set(wx, wallH / 2, wz);
        scene.add(blonGateMesh);
        const lt = new THREE.PointLight("#F0B85A", 2.0, 9.5);
        lt.position.set(wx, 2.5, wz - 0.6);
        scene.add(lt);
        flickeringLights.push(lt);
      } else if (ch === "P") {
        partsGateMesh = new THREE.Mesh(new THREE.BoxGeometry(TILE_SIZE, wallH, 0.35), doorMat);
        partsGateMesh.position.set(wx, wallH / 2, wz);
        scene.add(partsGateMesh);
        const lt = new THREE.PointLight("#F0B85A", 2.0, 9.5);
        lt.position.set(wx, 2.5, wz - 0.6);
        scene.add(lt);
        flickeringLights.push(lt);
      } else if (ch === "W") {
        const water = new THREE.Mesh(new THREE.PlaneGeometry(TILE_SIZE, TILE_SIZE), waterMat);
        water.rotation.x = -Math.PI / 2;
        water.position.set(wx, 0.03, wz);
        scene.add(water);
        const slab = new THREE.Mesh(new THREE.BoxGeometry(TILE_SIZE * 0.72, 0.24, TILE_SIZE * 0.72), bridgeMat);
        slab.position.set(wx, 0.12, wz);
        slab.visible = false;
        scene.add(slab);
        bridgeSlabs.push(slab);
      } else if (ch === "E") {
        const goalLt = new THREE.PointLight("#FFE08A", 2.8, 11);
        goalLt.position.set(wx, 2.3, wz);
        scene.add(goalLt);
        flickeringLights.push(goalLt);
      } else if (ch === "." && (r * 7 + c * 3) % 11 === 0) {
        const lanLt = new THREE.PointLight("#F0B250", 1.6, 8.5);
        lanLt.position.set(wx, 2.45, wz);
        scene.add(lanLt);
        flickeringLights.push(lanLt);
      }
    }
  }

  // Load High-Fidelity Sculpted RGBA Character Billboards (Wolfenstein 3D / DOOM style)
  const texLoader = new THREE.TextureLoader();
  const makeBillboard = (def) => {
    const tex = texLoader.load(`${spriteBaseUrl}/${def.sprite}`);
    tex.colorSpace = THREE.SRGBColorSpace;
    const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, alphaTest: 0.08 });
    const sp = new THREE.Sprite(mat);
    sp.scale.set(def.height, def.height, 1);
    const baseY = (def.yOffset || 0) + def.height * 0.5;
    sp.position.set(def.col * TILE_SIZE, baseY, def.row * TILE_SIZE);
    scene.add(sp);

    // Subtle ground contact shadow disc beneath standing characters
    if (!def.yOffset) {
      const sh = new THREE.Mesh(
        new THREE.CircleGeometry(0.68, 16),
        new THREE.MeshBasicMaterial({ color: 0x050712, transparent: true, opacity: 0.42 })
      );
      sh.rotation.x = -Math.PI / 2;
      sh.position.set(def.col * TILE_SIZE, 0.02, def.row * TILE_SIZE);
      scene.add(sh);
      return { sprite: sp, shadow: sh, baseY, def };
    }
    return { sprite: sp, shadow: null, baseY, def };
  };

  const actors = {
    mamaKoro: makeBillboard(ENTITIES.mamaKoro),
    sentry: makeBillboard(ENTITIES.sentry),
    kono: makeBillboard(ENTITIES.kono),
    dusu: makeBillboard(ENTITIES.dusu),
  };

  const sentryLight = new THREE.PointLight("#F4B858", 2.2, 8.5);
  scene.add(sentryLight);

  return {
    renderer,
    scene,
    camera,
    playerLantern,
    blonGateMesh,
    partsGateMesh,
    bridgeSlabs,
    flickeringLights,
    actors,
    sentryLight,
  };
}
