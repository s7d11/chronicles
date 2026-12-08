/**
 * Web Audio & Bambara MMS-TTS `.ogg` Speech Stem Adapter (Infrastructure layer).
 * Static-first: loads pre-rendered `.ogg` stems relative to `assetBase` and synthesizes
 * lightweight Web Audio feedback chimes and optional Manding Kora ambient plucks.
 */

export class BrowserAudioAdapter {
  /**
   * @param {{ assetBase?: string, muted?: boolean, slowMode?: boolean }} [options]
   */
  constructor(options = {}) {
    this._assetBase = String(options.assetBase || "../../assets/mande_karato").replace(/\/+$/, "");
    this._muted = Boolean(options.muted);
    this._slowMode = Boolean(options.slowMode);
    this._activeAudio = null;
    this._ctx = null;
    this._koraTimer = null;
  }

  resolveUrl(relPath) {
    const clean = String(relPath || "").trim();
    if (!clean) {
      return "";
    }
    if (/^(https?:|data:|blob:|\/|\.\.\/)/.test(clean)) {
      return clean;
    }
    return `${this._assetBase}/${clean.replace(/^\/+/, "")}`;
  }

  setSlowMode(enabled) {
    this._slowMode = Boolean(enabled);
    if (this._activeAudio) {
      this._activeAudio.playbackRate = this._slowMode ? 0.78 : 1.0;
    }
  }

  setMuted(muted) {
    this._muted = Boolean(muted);
    if (this._muted && this._activeAudio) {
      this._activeAudio.pause();
    }
    if (this._muted) {
      this.stopAmbientKora();
    }
  }

  playStem(relPath) {
    if (this._muted || !relPath || typeof Audio === "undefined") {
      return null;
    }
    const url = this.resolveUrl(relPath);
    if (!url) {
      return null;
    }
    if (this._activeAudio) {
      this._activeAudio.pause();
    }
    const audio = new Audio(url);
    audio.playbackRate = this._slowMode ? 0.78 : 1.0;
    this._activeAudio = audio;
    const playPromise = audio.play();
    if (playPromise && typeof playPromise.catch === "function") {
      playPromise.catch(() => {});
    }
    return audio;
  }

  playChime(kind = "ok") {
    if (this._muted) return;
    const ctx = this._ensureContext();
    if (!ctx) return;
    const freqs = kind === "ok" ? [392, 523.25] : [246.94, 220];
    freqs.forEach((freq, idx) => {
      this._pluck(ctx, freq, ctx.currentTime + idx * 0.09, 0.22, 0.08);
    });
  }

  playRewind() {
    if (this._muted) return;
    const ctx = this._ensureContext();
    if (!ctx) return;
    [523.25, 440, 349.23].forEach((freq, idx) => {
      this._pluck(ctx, freq, ctx.currentTime + idx * 0.07, 0.18, 0.07);
    });
  }

  startAmbientKora() {
    if (this._muted || this._koraTimer !== null) return;
    const ctx = this._ensureContext();
    if (!ctx) return;
    // Manding pentatonic scale frequencies (C4, D4, E4, G4, A4, C5)
    const scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25];
    let step = 0;
    this._koraTimer = setInterval(() => {
      if (this._muted) return;
      const freq = scale[step % scale.length];
      step += 1;
      this._pluck(ctx, freq, ctx.currentTime, 0.45, 0.035);
    }, 950);
  }

  stopAmbientKora() {
    if (this._koraTimer !== null) {
      clearInterval(this._koraTimer);
      this._koraTimer = null;
    }
  }

  _ensureContext() {
    if (this._ctx) {
      return this._ctx;
    }
    const AudioCtx =
      typeof window !== "undefined" ? window.AudioContext || window.webkitAudioContext : null;
    if (!AudioCtx) {
      return null;
    }
    this._ctx = new AudioCtx();
    return this._ctx;
  }

  _pluck(ctx, freq, startTime, duration, peakGain) {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(freq, startTime);
    gain.gain.setValueAtTime(0.0001, startTime);
    gain.gain.exponentialRampToValueAtTime(peakGain, startTime + 0.015);
    gain.gain.exponentialRampToValueAtTime(0.0001, startTime + duration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(startTime);
    osc.stop(startTime + duration + 0.02);
  }
}

export class NullAudioAdapter {
  constructor() {
    this.events = [];
    this.slowMode = false;
    this.muted = false;
  }

  resolveUrl(relPath) {
    return String(relPath || "");
  }

  playStem(relPath) {
    this.events.push({ type: "stem", relPath });
    return null;
  }

  playChime(kind = "ok") {
    this.events.push({ type: "chime", kind });
  }

  playRewind() {
    this.events.push({ type: "rewind" });
  }

  setSlowMode(enabled) {
    this.slowMode = Boolean(enabled);
  }

  setMuted(muted) {
    this.muted = Boolean(muted);
  }

  startAmbientKora() {
    this.events.push({ type: "kora:start" });
  }

  stopAmbientKora() {
    this.events.push({ type: "kora:stop" });
  }
}
