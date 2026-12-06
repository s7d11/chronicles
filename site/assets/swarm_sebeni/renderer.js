/**
 * Swarm-Sebeni Newsprint / Evening Edition Village Canvas Renderer (Zero-Build ES Module).
 * Renders the 16x16 plot grid, 4 dialect quadrants, claimed deeds, structures,
 * 48 tiered agents (T0..T3), communication radius rings, forest-green valid arcs,
 * crimson syntax-rejection pulses, and slate contract beams.
 */

const GRID_SIZE = 16;

const PALETTE_LIGHT = {
  bg: "#f5f1e6",
  quads: ["#f5f1e6", "#efe9d8", "#f1ebdc", "#eae3d0"],
  gridLine: "rgba(120, 108, 90, 0.25)",
  quadBorder: "rgba(154, 99, 20, 0.55)",
  ink: "#181613",
  muted: "#554f47",
  deedFill: "rgba(154, 99, 20, 0.16)",
  deedStroke: "#9a6314",
  validArc: "#1e5c3a",
  invalidArc: "#8c1d24",
  contractArc: "#1b4d6e",
  tiers: ["#7d7569", "#1e5c3a", "#1b4d6e", "#8c1d24"],
};

const PALETTE_DARK = {
  bg: "#161412",
  quads: ["#161412", "#1c1916", "#1a1714", "#201c18"],
  gridLine: "rgba(210, 198, 178, 0.14)",
  quadBorder: "rgba(212, 163, 74, 0.45)",
  ink: "#ede6d6",
  muted: "#a99f8e",
  deedFill: "rgba(212, 163, 74, 0.18)",
  deedStroke: "#d4a34a",
  validArc: "#4ca973",
  invalidArc: "#e05a63",
  contractArc: "#5899c4",
  tiers: ["#8b8275", "#4ca973", "#5899c4", "#e05a63"],
};

export class VillageRenderer {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.lastFrame = null;
    this.resize();
    window.addEventListener("resize", () => this.resize());
  }

  resize() {
    const rect = this.canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(320, Math.floor(rect.width));
    const h = Math.max(320, Math.floor(rect.height || 500));
    this.canvas.width = w * dpr;
    this.canvas.height = h * dpr;
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.w = w;
    this.h = h;
    if (this.lastFrame) {
      this.render(this.lastFrame);
    }
  }

  _palette() {
    const theme = document.documentElement.getAttribute("data-theme");
    return theme === "evening" ? PALETTE_DARK : PALETTE_LIGHT;
  }

  render(frame) {
    this.lastFrame = frame;
    const ctx = this.ctx;
    const pal = this._palette();
    const pad = 28;
    const boardSize = Math.min(this.w - pad * 2, this.h - pad * 2);
    const ox = (this.w - boardSize) / 2;
    const oy = (this.h - boardSize) / 2;
    const cell = boardSize / GRID_SIZE;

    ctx.clearRect(0, 0, this.w, this.h);
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, this.w, this.h);

    // 4 dialect quadrants
    const half = boardSize / 2;
    for (let qz = 0; qz < 2; qz++) {
      for (let qx = 0; qx < 2; qx++) {
        const q = qz * 2 + qx;
        ctx.fillStyle = pal.quads[q];
        ctx.fillRect(ox + qx * half, oy + qz * half, half, half);
      }
    }

    // 16x16 grid lines
    ctx.strokeStyle = pal.gridLine;
    ctx.lineWidth = 1;
    for (let i = 0; i <= GRID_SIZE; i++) {
      const gx = ox + i * cell;
      const gz = oy + i * cell;
      ctx.beginPath();
      ctx.moveTo(gx, oy);
      ctx.lineTo(gx, oy + boardSize);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(ox, gz);
      ctx.lineTo(ox + boardSize, gz);
      ctx.stroke();
    }

    // Quadrant dividers
    ctx.strokeStyle = pal.quadBorder;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.moveTo(ox + half, oy);
    ctx.lineTo(ox + half, oy + boardSize);
    ctx.moveTo(ox, oy + half);
    ctx.lineTo(ox + boardSize, oy + half);
    ctx.stroke();
    ctx.setLineDash([]);

    if (!frame) {
      ctx.fillStyle = pal.muted;
      ctx.font = "600 13px 'Plus Jakarta Sans', sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("Awaiting Swarm-Sebeni replay snapshot or live Railway stream...", this.w / 2, this.h / 2);
      return;
    }

    // Claimed plots & structures
    const plots = frame.plots || [];
    for (const p of plots) {
      const px = ox + p.x * cell;
      const pz = oy + p.z * cell;
      ctx.fillStyle = pal.deedFill;
      ctx.fillRect(px + 1, pz + 1, cell - 2, cell - 2);
      ctx.strokeStyle = pal.deedStroke;
      ctx.lineWidth = 1;
      ctx.strokeRect(px + 1, pz + 1, cell - 2, cell - 2);
      if (p.n_struct > 0) {
        const sz = Math.min(cell * 0.55, 5 + p.n_struct * 2);
        ctx.fillStyle = pal.deedStroke;
        ctx.fillRect(px + (cell - sz) / 2, pz + (cell - sz) / 2, sz, sz);
      }
    }

    // Map agent positions
    const agents = frame.agents || [];
    const byId = new Map();
    for (const a of agents) {
      byId.set(a.id, a);
    }

    // Directed utterance & contract arcs
    const arcs = frame.arcs || [];
    for (const arc of arcs) {
      const src = byId.get(arc.from);
      const dst = byId.get(arc.to);
      if (!src) continue;
      const sx = ox + src.x * cell;
      const sy = oy + src.z * cell;

      if (!arc.valid || !dst || arc.from === arc.to) {
        // Local crimson FST rejection pulse
        ctx.strokeStyle = pal.invalidArc;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(sx, sy, cell * 0.45, 0, Math.PI * 2);
        ctx.stroke();
        continue;
      }

      const dx = ox + dst.x * cell;
      const dy = oy + dst.z * cell;
      const isContract = arc.intent === "OFFER_CONTRACT" || arc.intent === "REGIONAL_DIRECTIVE";
      ctx.strokeStyle = isContract ? pal.contractArc : pal.validArc;
      ctx.lineWidth = isContract ? 2.2 : 1.5;
      ctx.beginPath();
      const mx = (sx + dx) / 2;
      const my = (sy + dy) / 2 - 14;
      ctx.moveTo(sx, sy);
      ctx.quadraticCurveTo(mx, my, dx, dy);
      ctx.stroke();
    }

    // Agents (tier-colored markers + Tier 3 Sovereign radius ring)
    const rComm = Number(frame.r_comm || 3.5);
    for (const a of agents) {
      const ax = ox + a.x * cell;
      const ay = oy + a.z * cell;
      const tier = Math.max(0, Math.min(3, Number(a.tier || 0)));

      if (tier >= 3 && rComm < 20) {
        ctx.strokeStyle = "rgba(140, 29, 36, 0.22)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(ax, ay, rComm * cell, 0, Math.PI * 2);
        ctx.stroke();
      }

      const rad = 4.2 + tier * 1.4;
      ctx.fillStyle = pal.tiers[tier];
      ctx.beginPath();
      ctx.arc(ax, ay, rad, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = pal.bg;
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }

    // Header overlay inside board margin
    ctx.fillStyle = pal.ink;
    ctx.font = "700 11px 'Plus Jakarta Sans', sans-serif";
    ctx.textAlign = "left";
    const metaText = `LANG: ${(frame.lang || "—").toUpperCase()}  |  ARM: ${(frame.arm || "—").toUpperCase()}  |  SEED: ${frame.seed ?? "—"}  |  TICK: ${frame.tick ?? 0}`;
    ctx.fillText(metaText, ox, oy - 9);

    if (frame.probe_event) {
      ctx.fillStyle = pal.invalidArc;
      ctx.textAlign = "right";
      ctx.fillText(`PROBE: ${frame.probe_event}`, ox + boardSize, oy - 9);
    }
  }
}
