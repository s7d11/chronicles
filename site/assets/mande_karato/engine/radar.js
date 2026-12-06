// Live 2D Wolfenstein Automap Radar (Walls, Doors, Alcoves, Sentry & Facing Cone)
import { MAZE_ROWS } from "./maze.js";

export class AutomapRadar {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.cols = MAZE_ROWS[0].length;
    this.rows = MAZE_ROWS.length;
  }

  draw(state) {
    const ctx = this.ctx;
    const w = this.canvas.width;
    const h = this.canvas.height;
    const cw = w / this.cols;
    const ch = h / this.rows;

    ctx.fillStyle = "#0A0E22";
    ctx.fillRect(0, 0, w, h);

    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        const chCell = MAZE_ROWS[r][c];
        if (chCell === "#") ctx.fillStyle = "#3E4A7D";
        else if (chCell === "S") ctx.fillStyle = "#1D2448";
        else if (chCell === "G") ctx.fillStyle = state.gateOpen ? "#3F7A5A" : "#D99B32";
        else if (chCell === "P") ctx.fillStyle = state.partsGateOpen ? "#3F7A5A" : "#D99B32";
        else if (chCell === "W") ctx.fillStyle = state.bridgeActive ? "#B98D52" : "#2D7A5C";
        else if (chCell === "E") ctx.fillStyle = "#F0B85A";
        else ctx.fillStyle = "#182040";
        ctx.fillRect(c * cw + 0.5, r * ch + 0.5, cw - 1, ch - 1);
      }
    }

    // Sentry red dot
    if (state.sentry) {
      ctx.fillStyle = "#E85A47";
      ctx.beginPath();
      ctx.arc((state.sentry.col + 0.5) * cw, (state.sentry.row + 0.5) * ch, 3.2, 0, Math.PI * 2);
      ctx.fill();
    }

    // Player dot + facing cone
    const px = (state.playerCol + 0.5) * cw;
    const py = (state.playerRow + 0.5) * ch;
    ctx.strokeStyle = "rgba(245, 207, 122, 0.7)";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(px, py);
    ctx.lineTo(px + Math.sin(state.yaw) * 10, py + Math.cos(state.yaw) * 10);
    ctx.stroke();

    ctx.fillStyle = "#F5CF7A";
    ctx.beginPath();
    ctx.arc(px, py, 3.2, 0, Math.PI * 2);
    ctx.fill();
  }
}
