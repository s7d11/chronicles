/**
 * 2D Canvas Sudano-Sahelian Scene Renderer (Delivery layer).
 * Renders Newsprint/Evening-Edition adobe architecture, Sahelian sky gradients,
 * sculpted character sprites from `world.assetBase`, and district typography.
 */

export class CanvasStageRenderer {
  /**
   * @param {{ width?: number, height?: number }} [options]
   */
  constructor(options = {}) {
    this._width = options.width || 640;
    this._height = options.height || 300;
    this._container = null;
    this._canvas = null;
    this._ctx = null;
    this._runtime = null;
    this._unsub = null;
    this._spriteCache = new Map();
  }

  mount(container, runtime) {
    this.unmount();
    this._container = container;
    this._runtime = runtime;

    const canvas = document.createElement("canvas");
    canvas.width = this._width;
    canvas.height = this._height;
    canvas.className = "m13-scene-canvas";
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "Mande Karato Sudano-Sahelian scene illustration");
    container.replaceChildren(canvas);

    this._canvas = canvas;
    this._ctx = canvas.getContext("2d");
    this._unsub = runtime.subscribe((event) => {
      if (event && event.snapshot) {
        this.render(event.snapshot);
      }
    });
    this.render(runtime.getSnapshot());
    return this;
  }

  unmount() {
    if (this._unsub) {
      this._unsub();
      this._unsub = null;
    }
    if (this._container) {
      this._container.replaceChildren();
    }
    this._container = null;
    this._canvas = null;
    this._ctx = null;
    this._runtime = null;
  }

  render(snapshot) {
    if (!this._ctx || !this._runtime) {
      return;
    }
    const ctx = this._ctx;
    const w = this._width;
    const h = this._height;
    const world = this._runtime.getWorld();
    const scene = this._runtime.getCurrentScene();
    if (!scene) {
      return;
    }

    const isEvening =
      typeof document !== "undefined" &&
      document.documentElement?.getAttribute("data-theme") === "evening";

    // Sky gradient (Light Newsprint warm parchment by default)
    const skyColors =
      Array.isArray(scene.stage?.sky) && scene.stage.sky.length >= 2
        ? scene.stage.sky
        : isEvening
          ? ["#241f1b", "#3a2e25"]
          : ["#f5ecd8", "#dfbe8f"];

    const grad = ctx.createLinearGradient(0, 0, 0, h);
    grad.addColorStop(0, isEvening ? "#221d18" : skyColors[0]);
    grad.addColorStop(1, isEvening ? "#3a2e24" : skyColors[1]);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    // Sahelian sun / sundial disc
    ctx.save();
    ctx.beginPath();
    ctx.arc(w * 0.82, h * 0.24, 30, 0, Math.PI * 2);
    ctx.fillStyle = isEvening ? "rgba(218, 174, 96, 0.35)" : "rgba(182, 114, 42, 0.22)";
    ctx.fill();
    ctx.strokeStyle = isEvening ? "#d8a85c" : "#8b4d1d";
    ctx.lineWidth = 1.25;
    ctx.stroke();
    ctx.restore();

    // Sudano-Sahelian adobe silhouette & arches
    const horizonY = Math.round(h * 0.72);
    ctx.fillStyle = isEvening ? "#4b382a" : "#c69968";
    ctx.fillRect(0, horizonY - 46, w, 46);

    // Toron timber beams & adobe battlements
    ctx.fillStyle = isEvening ? "#37281e" : "#a87747";
    for (let x = 22; x < w; x += 64) {
      ctx.fillRect(x, horizonY - 62, 18, 16);
      ctx.fillRect(x + 6, horizonY - 38, 6, 4);
    }

    // Ground courtyard
    ctx.fillStyle = isEvening ? "#2d231b" : "#e9d7b7";
    ctx.fillRect(0, horizonY, w, h - horizonY);
    ctx.strokeStyle = isEvening ? "#6e553f" : "#7a5330";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(0, horizonY);
    ctx.lineTo(w, horizonY);
    ctx.stroke();

    // Draw actors (sprites from assetBase or engraved fallback medallion)
    const actors = Array.isArray(scene.stage?.actors) ? scene.stage.actors : [];
    for (const actor of actors) {
      const charDef = world.characters.find((c) => c.id === actor.characterId);
      if (!charDef) continue;
      const rawX = Number(actor.x);
      const rawY = Number(actor.y);
      const px = rawX <= 1 ? rawX * w : (rawX / 100) * w;
      const py = rawY <= 1 ? rawY * h : (rawY / 100) * h;
      this._drawActor(ctx, world.assetBase, charDef, px, py, isEvening);
    }

    // Newsprint engraved border & district plate
    ctx.strokeStyle = isEvening ? "#8b7355" : "#2e241b";
    ctx.lineWidth = 2;
    ctx.strokeRect(6, 6, w - 12, h - 12);

    ctx.fillStyle = isEvening ? "rgba(24, 19, 15, 0.82)" : "rgba(247, 241, 227, 0.9)";
    ctx.fillRect(14, 14, Math.min(340, w - 28), 34);
    ctx.strokeStyle = isEvening ? "#8b7355" : "#4a3828";
    ctx.lineWidth = 1;
    ctx.strokeRect(14, 14, Math.min(340, w - 28), 34);

    ctx.fillStyle = isEvening ? "#f0e4cc" : "#221a12";
    ctx.font = "600 13px Georgia, serif";
    ctx.fillText(scene.district || scene.title, 24, 36);

    // Knotted Memory-Cord & Turn ledger badge
    const knotsCount = Array.isArray(snapshot.memoryCord) ? snapshot.memoryCord.length : 0;
    const badge = `Knots: ${knotsCount} · Turn ${snapshot.turn}`;
    ctx.font = "500 11px ui-monospace, monospace";
    const metrics = ctx.measureText(badge);
    const bx = w - metrics.width - 28;
    ctx.fillStyle = isEvening ? "rgba(24, 19, 15, 0.82)" : "rgba(247, 241, 227, 0.9)";
    ctx.fillRect(bx - 8, h - 34, metrics.width + 16, 20);
    ctx.fillStyle = isEvening ? "#e6d2a8" : "#2c2218";
    ctx.fillText(badge, bx, h - 20);
  }

  _drawActor(ctx, assetBase, charDef, px, py, isEvening) {
    const spriteRel = charDef.sprite || "";
    const url = spriteRel ? `${String(assetBase || "").replace(/\/+$/, "")}/${spriteRel.replace(/^\/+/, "")}` : "";
    const cached = url ? this._getSpriteImage(url) : null;

    if (cached && cached.complete && cached.naturalWidth > 0) {
      const targetH = 128;
      const ratio = cached.naturalWidth / cached.naturalHeight;
      const targetW = Math.round(targetH * ratio);
      ctx.drawImage(cached, Math.round(px - targetW / 2), Math.round(py - targetH / 2), targetW, targetH);
    } else {
      ctx.save();
      ctx.beginPath();
      ctx.arc(px, py - 10, 26, 0, Math.PI * 2);
      ctx.fillStyle = isEvening ? "#5c4330" : "#8b4d1d";
      ctx.fill();
      ctx.fillStyle = "#f9f3e4";
      ctx.font = "700 16px Georgia, serif";
      ctx.textAlign = "center";
      ctx.fillText(charDef.name.slice(0, 1).toUpperCase(), px, py - 4);
      ctx.restore();
    }

    ctx.save();
    ctx.font = "600 12px Georgia, serif";
    ctx.textAlign = "center";
    ctx.fillStyle = isEvening ? "#f4ead5" : "#221910";
    ctx.fillText(charDef.name, px, py + 76);
    ctx.restore();
  }

  _getSpriteImage(url) {
    if (typeof Image === "undefined") {
      return null;
    }
    if (this._spriteCache.has(url)) {
      return this._spriteCache.get(url);
    }
    const img = new Image();
    img.onload = () => {
      if (this._runtime) {
        this.render(this._runtime.getSnapshot());
      }
    };
    img.src = url;
    this._spriteCache.set(url, img);
    return img;
  }
}
