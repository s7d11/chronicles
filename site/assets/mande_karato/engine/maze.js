// 16x10 First-Person Sudano-Sahelian Bamako Underground Labyrinth & Zork Zone Lore

export const TILE_SIZE = 3.2;

// Legend:
// '#' = Sculpted Banco Mud-Brick Wall with Toron Beams
// '.' = Open Courtyard / Subterranean Corridor
// 'S' = Recessed Shadow Stealth Alcove (safe from Sentry lantern)
// 'G' = First Bùlon Call-and-Answer Gate (unlocks Knotted Cord)
// 'W' = Emerald Joliba Cistern Water (becomes passable when Plural Bridge -w is active)
// 'P' = Grand Marché Gates of Parts (kára + -tɔ)
// 'E' = Exit Archway to Grand Marché / Dusk Reckoning
export const MAZE_ROWS = [
  "################",
  "#..#......S....#",
  "#..#..####..##.#",
  "#.....#..#..#..#",
  "###.###..#..G..#",
  "#........#..##W#",
  "#..####..#..##W#",
  "#.....#..S....P#",
  "#..#..#######.E#",
  "################",
];

export const SPAWN_CELL = { col: 1, row: 1, yaw: Math.PI / 2 }; // Facing South into Niaréla Court

export const ENTITIES = {
  mamaKoro: { col: 5, row: 1, sprite: "mama-koro-sprite.png", name: "Màma Kɔrɔ", height: 2.35 },
  sentry: {
    col: 8,
    row: 5,
    minRow: 1.4,
    maxRow: 7.4,
    speed: 1.15,
    sprite: "sentry-sprite.png",
    name: "Seal-Keeper Sentry",
    height: 2.45,
  },
  kono: { col: 13.2, row: 5.5, sprite: "kono-sprite.png", name: "Kɔnɔ (Scout)", height: 1.05, yOffset: 1.35 },
  dusu: { col: 14, row: 8.1, sprite: "dusu-sprite.png", name: "Dusu (Rival)", height: 2.38 },
};

export const ZONES = [
  {
    id: "niarela-court",
    stepIdx: 0,
    title: "Niaréla Dawn Courtyard",
    bounds: [1, 1, 3, 3],
    desc: "Dawn indigo tints the sculpted banco walls above Niaréla. Projecting toron timber poles jut from the mud-brick parapets. To the east lies Màma Kɔrɔ's inner vestibule; a neighbor's voice echoes: « Nsan! Kárato! »",
  },
  {
    id: "mama-vestibule",
    stepIdx: 1,
    title: "Màma Kɔrɔ's Bùlon",
    bounds: [4, 1, 7, 3],
    desc: "Warm lantern smoke curls beneath a curved Sudano-Sahelian archway. Màma Kɔrɔ stands poised in bone-white and ochre robes, holding out the glowing Knotted Memory-Cord.",
  },
  {
    id: "vault-corridor",
    stepIdx: 2,
    title: "Subterranean Seal-Keeper Corridor",
    bounds: [7, 1, 11, 7],
    desc: "Cool earth and indigo dye scent the sunken passages beneath Bamako. A Seal-Keeper lantern sweeps slowly down the corridor—recessed shadow alcoves (S) offer cover if you crouch or type 'hide'.",
  },
  {
    id: "first-blon",
    stepIdx: 3,
    title: "First Bùlon Call-and-Answer Gate",
    bounds: [11, 3, 13, 5],
    desc: "A carved ochre bògòlanfini gate bars the eastern passage. Behind the lattice, the Bùlon Gate-Keeper calls out in Bamanankan: « I ni sɔgɔma! Jɔn bɛ bùlon da la? »",
  },
  {
    id: "cistern-bridge",
    stepIdx: 4,
    title: "Joliba Cistern & Plural Bridge",
    bounds: [12, 5, 14, 7],
    desc: "Emerald Niger water gleams across a flooded culvert. A single stepping stone (kaba) sits short of the far ledge while Kɔnɔ perches overhead—invoking the plural suffix (-w: kabaw) will multiply the stones into a bridge.",
  },
  {
    id: "marche-duel",
    stepIdx: 5,
    title: "Grand Marché Vault & Dusu's Challenge",
    bounds: [13, 7, 14, 8],
    desc: "Ochre bazaar light spills down a sky-well onto carved Morpheme Stones (kára + -tɔ). Beyond the arch stands Dusu in a red-laterite tunic, ready to test your mastery in a 3-beat Proverbial Duel.",
  },
];

export function cellAt(col, row) {
  const r = Math.floor(row);
  const c = Math.floor(col);
  if (r < 0 || r >= MAZE_ROWS.length || c < 0 || c >= MAZE_ROWS[0].length) return "#";
  return MAZE_ROWS[r][c];
}

export function zoneFor(col, row) {
  for (const z of ZONES) {
    const [c1, r1, c2, r2] = z.bounds;
    if (col >= c1 - 0.5 && col <= c2 + 0.5 && row >= r1 - 0.5 && row <= r2 + 0.5) return z;
  }
  return ZONES[2];
}
