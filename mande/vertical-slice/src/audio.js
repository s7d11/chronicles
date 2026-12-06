// Voice-First Audio Bus (Djelia Demo .ogg Loader + Web Audio Kora/Tone Fallback)

export class AudioBus {
  constructor() {
    this.ctx = null;
    this.musicGain = null;
    this.slowMode = false;
    this.ambientStarted = false;
  }

  ensureContext() {
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      this.ctx = new AC();
      this.musicGain = this.ctx.createGain();
      this.musicGain.gain.value = 0.14;
      this.musicGain.connect(this.ctx.destination);
    }
    if (this.ctx.state === "suspended") this.ctx.resume().catch(() => {});
    return this.ctx;
  }

  startAmbientKora() {
    if (this.ambientStarted) return;
    const ctx = this.ensureContext();
    if (!ctx) return;
    this.ambientStarted = true;
    const scale = [220, 246.94, 293.66, 329.63, 392.0, 440.0];
    let step = 0;
    setInterval(() => {
      if (!this.ctx || this.ctx.state !== "running") return;
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = "triangle";
      osc.frequency.value = scale[step % scale.length];
      step += (step % 3 === 0 ? 2 : 1);
      const now = this.ctx.currentTime;
      g.gain.setValueAtTime(0.001, now);
      g.gain.exponentialRampToValueAtTime(0.18, now + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0008, now + 1.15);
      osc.connect(g);
      g.connect(this.musicGain);
      osc.start(now);
      osc.stop(now + 1.2);
    }, 1150);
  }

  duckMusic(durationMs = 2200) {
    const ctx = this.ensureContext();
    if (!ctx || !this.musicGain) return;
    const now = ctx.currentTime;
    // -8 dB duck (~0.4x amplitude)
    this.musicGain.gain.cancelScheduledValues(now);
    this.musicGain.gain.setValueAtTime(this.musicGain.gain.value, now);
    this.musicGain.gain.linearRampToValueAtTime(0.055, now + 0.08);
    this.musicGain.gain.linearRampToValueAtTime(0.14, now + durationMs / 1000);
  }

  async playVoiceStem(audioUrl, fallbackPitch = 330) {
    this.duckMusic(2400);
    // Try pre-rendered Djelia .ogg stem first
    if (audioUrl) {
      try {
        const res = await fetch(audioUrl, { method: "HEAD" });
        if (res.ok) {
          const el = new Audio(audioUrl);
          el.playbackRate = this.slowMode ? 0.75 : 1.0;
          await el.play();
          return;
        }
      } catch (_) {
        // Offline / not yet synthesized — fall through to tonal cue
      }
    }
    this.playCueChime(fallbackPitch);
  }

  playCueChime(freq = 392) {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, now);
    osc.frequency.exponentialRampToValueAtTime(freq * 1.25, now + 0.16);
    g.gain.setValueAtTime(0.001, now);
    g.gain.exponentialRampToValueAtTime(0.16, now + 0.02);
    g.gain.exponentialRampToValueAtTime(0.001, now + 0.42);
    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.45);
  }

  playSundialRewind() {
    const ctx = this.ensureContext();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(520, now);
    osc.frequency.exponentialRampToValueAtTime(220, now + 0.45);
    g.gain.setValueAtTime(0.16, now);
    g.gain.exponentialRampToValueAtTime(0.001, now + 0.48);
    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.5);
  }
}
