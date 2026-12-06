// Voice-First Audio Bus (Bambara .ogg Stem Loader + Light Manding Kora Kumbengo Instrumental)

// Authentic F-major / Kora Sauta-inspired tuning (low calabash bass + high harp cascade)
const BASS_NOTES = [174.61, 130.81, 196.0, 146.83]; // F3, C3, G3, D3
const HARP_PATTERN = [
  523.25, null, 440.0, 587.33,
  392.0,  523.25, null, 440.0,
  698.46, null, 587.33, 523.25,
  440.0,  392.0, 349.23, null,
]; // C5, A4, D5, G4, F5, F4

export class AudioBus {
  constructor() {
    this.ctx = null;
    this.musicGain = null;
    this.koraInput = null;
    this.slowMode = false;
    this.muted = false;
    this.ambientTimer = null;
    this.stepIdx = 0;
  }

  ensureContext() {
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      this.ctx = new AC();

      // Master Kora music bus (ducks -8 dB during Bambara speech)
      this.musicGain = this.ctx.createGain();
      this.musicGain.gain.value = 0.22;
      this.musicGain.connect(this.ctx.destination);

      // Warm calabash gourd body resonance + subtle courtyard echo
      const bodyEq = this.ctx.createBiquadFilter();
      bodyEq.type = "peaking";
      bodyEq.frequency.value = 260;
      bodyEq.Q.value = 1.2;
      bodyEq.gain.value = 3.2;

      const delay = this.ctx.createDelay(0.6);
      delay.delayTime.value = 0.24;
      const fb = this.ctx.createGain();
      fb.gain.value = 0.2;
      const wet = this.ctx.createGain();
      wet.gain.value = 0.26;

      bodyEq.connect(this.musicGain);
      bodyEq.connect(delay);
      delay.connect(fb);
      fb.connect(delay);
      delay.connect(wet);
      wet.connect(this.musicGain);

      this.koraInput = bodyEq;
    }
    if (this.ctx.state === "suspended") this.ctx.resume().catch(() => {});
    return this.ctx;
  }

  pluckKoraString(freq, velocity = 0.22, decaySec = 1.45) {
    if (!this.ctx || !this.koraInput || this.muted || this.ctx.state !== "running") return;
    const now = this.ctx.currentTime;

    // Filter envelope mimics a plucked nylon kora string relaxing on a wooden bridge
    const lpf = this.ctx.createBiquadFilter();
    lpf.type = "lowpass";
    lpf.frequency.setValueAtTime(Math.min(3200, freq * 5.5), now);
    lpf.frequency.exponentialRampToValueAtTime(Math.max(420, freq * 1.6), now + decaySec * 0.65);

    const env = this.ctx.createGain();
    env.gain.setValueAtTime(0.0008, now);
    env.gain.linearRampToValueAtTime(velocity, now + 0.009);
    env.gain.exponentialRampToValueAtTime(0.0008, now + decaySec);

    // Fundamental (triangle) + warm 2nd harmonic (sine) + delicate 3rd harmonic
    const osc1 = this.ctx.createOscillator();
    osc1.type = "triangle";
    osc1.frequency.setValueAtTime(freq, now);

    const osc2 = this.ctx.createOscillator();
    osc2.type = "sine";
    osc2.frequency.setValueAtTime(freq * 2.0, now);
    const g2 = this.ctx.createGain();
    g2.gain.value = 0.26;

    const osc3 = this.ctx.createOscillator();
    osc3.type = "sine";
    osc3.frequency.setValueAtTime(freq * 3.0, now);
    const g3 = this.ctx.createGain();
    g3.gain.value = 0.08;

    osc1.connect(lpf);
    osc2.connect(g2);
    g2.connect(lpf);
    osc3.connect(g3);
    g3.connect(lpf);

    lpf.connect(env);
    env.connect(this.koraInput);

    osc1.start(now);
    osc2.start(now);
    osc3.start(now);
    const stopAt = now + decaySec + 0.04;
    osc1.stop(stopAt);
    osc2.stop(stopAt);
    osc3.stop(stopAt);
  }

  startAmbientKora() {
    if (this.ambientTimer) return;
    const ctx = this.ensureContext();
    if (!ctx) return;

    // Gentle ~90 BPM 16-step Manding kumbengo ostinato
    this.ambientTimer = setInterval(() => {
      if (!this.ctx || this.ctx.state !== "running" || this.muted) return;
      const step = this.stepIdx % 16;
      const bar = Math.floor(this.stepIdx / 16);

      // Left-thumb calabash bass on beats 1 & 9 (plus soft syncopation on step 14)
      if (step === 0) {
        this.pluckKoraString(BASS_NOTES[bar % BASS_NOTES.length], 0.24, 2.0);
      } else if (step === 8) {
        this.pluckKoraString(BASS_NOTES[(bar + 1) % BASS_NOTES.length], 0.18, 1.7);
      } else if (step === 14 && bar % 2 === 1) {
        this.pluckKoraString(BASS_NOTES[0] * 1.5, 0.12, 1.1);
      }

      // Right-hand delicate kora harp cascade
      const note = HARP_PATTERN[step];
      if (note) {
        // Subtle variation every 2nd cycle so it stays organic & hypnotic
        const freq = (bar % 4 === 3 && step === 8) ? 587.33 : note;
        const vel = 0.11 + (step % 4 === 0 ? 0.04 : 0);
        this.pluckKoraString(freq, vel, 1.25);
      }
      this.stepIdx += 1;
    }, 205);
  }

  duckMusic(durationMs = 2400) {
    const ctx = this.ensureContext();
    if (!ctx || !this.musicGain) return;
    const now = ctx.currentTime;
    // -8 dB duck so Bambara speech tones stay crystal clear
    this.musicGain.gain.cancelScheduledValues(now);
    this.musicGain.gain.setValueAtTime(this.musicGain.gain.value, now);
    this.musicGain.gain.linearRampToValueAtTime(0.075, now + 0.08);
    this.musicGain.gain.linearRampToValueAtTime(0.22, now + durationMs / 1000);
  }

  async playVoiceStem(audioUrl, fallbackPitch = 349.23) {
    this.duckMusic(2800);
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
        // Offline fallback
      }
    }
    this.playCueChime(fallbackPitch);
  }

  playCueChime(freq = 392) {
    const ctx = this.ensureContext();
    if (!ctx) return;
    this.pluckKoraString(freq, 0.24, 0.9);
    setTimeout(() => this.pluckKoraString(freq * 1.25, 0.18, 0.85), 90);
  }

  playSundialRewind() {
    const ctx = this.ensureContext();
    if (!ctx) return;
    // Descending kora glissando for sundial rewind
    const notes = [587.33, 523.25, 440.0, 349.23, 261.63];
    notes.forEach((f, i) => setTimeout(() => this.pluckKoraString(f, 0.2, 0.7), i * 55));
  }
}
