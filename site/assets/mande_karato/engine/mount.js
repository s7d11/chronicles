// Mountable Three.js Wolfenstein 3D + Zork Stage & Static Sebeni Inspector (Edition No. 8)
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js";
import { MAZE_ROWS, TILE_SIZE, SPAWN_CELL, ENTITIES, ZONES, cellAt, zoneFor } from "./maze.js";
import { buildWolfensteinWorld } from "./world3d.js";
import { AutomapRadar } from "./radar.js";
import { ZorkConsole } from "./zork.js";
import { AudioBus } from "./audio.js";
import { MemoryCord } from "./cord.js";
import { ProverbialDuel } from "./duel.js";

const COMPASS_DIRS = ["S", "SE", "E", "NE", "N", "NW", "W", "SW"];

export async function mountMandeKaratoStage(container, options = {}) {
  const dataRoot = options.dataRoot || "../../data";
  const assetRoot = options.assetRoot || "../../assets/mande_karato";
  const fullscreen = Boolean(options.fullscreen);

  container.innerHTML = `
    <div class="mk-cabinet ${fullscreen ? "mk-fullscreen" : ""}">
      <!-- 1. Top Mission Progress Line -->
      <div class="mk-progress-bar">
        <div class="mk-milestones">
          <span class="mk-step active" data-s="0">1. Niaréla</span>
          <span class="mk-step" data-s="1">2. Màma Kɔrɔ</span>
          <span class="mk-step" data-s="2">3. Sentry Vault</span>
          <span class="mk-step" data-s="3">4. First Bùlon</span>
          <span class="mk-step" data-s="4">5. Kabaw Bridge</span>
          <span class="mk-step" data-s="5">6. Dusu Duel</span>
        </div>
        <div class="mk-knots" title="Testimony Knots Collected">
          KNOTS:
          <span class="mk-knot-dot" data-k="0"></span>
          <span class="mk-knot-dot" data-k="1"></span>
          <span class="mk-knot-dot" data-k="2"></span>
          <span class="mk-knot-dot" data-k="3"></span>
        </div>
      </div>
      <div class="mk-objective-strip" style="background:#19224D;border-bottom:1.5px solid #D99B32;padding:6px 14px;font-size:.8rem;font-weight:700;color:#FFF4D2;display:flex;justify-content:space-between;align-items:center;gap:10px">
        <span class="mk-obj-text">NEXT: Move forward (W / ↑) &amp; turn East (D / →) into Màma Kɔrɔ's courtyard</span>
        <span style="font-size:.7rem;color:#AEB9F2;font-weight:600">Follow the 2D Radar (top-left) · Press E or click golden chips</span>
      </div>

      <!-- 2. Split Wolfenstein 3D Viewport + Zork Console -->
      <div class="mk-split">
        <div class="mk-viewport-wrap">
          <canvas class="mk-canvas"></canvas>
          <div class="mk-radar-box"><canvas class="mk-radar-canvas" width="132" height="100"></canvas></div>
          <div class="mk-compass">FACING · S</div>
          <div class="mk-lb mk-lb-top"></div>
          <div class="mk-lb mk-lb-bot"></div>
          <div class="mk-cin-caption"></div>
          <button class="mk-cin-skip" type="button">Skip Cutscene</button>
          <div class="mk-dpad">
            <div></div><button data-mv="fwd" type="button">&uarr;</button><div></div>
            <button data-mv="left" type="button">&larr;</button>
            <button data-mv="back" type="button">&darr;</button>
            <button data-mv="right" type="button">&rarr;</button>
          </div>
          <div class="mk-modal">
            <div class="mk-modal-card">
              <h4 class="mk-modal-title"></h4>
              <div class="mk-modal-prompt"></div>
              <div class="mk-modal-choices"></div>
              <div class="mk-modal-fb"></div>
              <div style="text-align:right;margin-top:8px"><button class="mk-btn-sm mk-modal-close" type="button">Step Back</button></div>
            </div>
          </div>
        </div>

        <div class="mk-zork-panel">
          <div class="mk-zork-head"><span>Zork · Bamanankan Console</span><span>WASD / Type</span></div>
          <div class="mk-zork-log"></div>
          <div class="mk-chips"></div>
          <form class="mk-zork-form">
            <input class="mk-zork-input" type="text" placeholder="Type: look, hide, speak, nba, kabaw, karato..." autocomplete="off" />
            <button class="mk-zork-send" type="submit">Go</button>
          </form>
        </div>
      </div>

      <!-- 3. Classic Wolfenstein 3D Bottom Status HUD -->
      <div class="mk-wolf-hud">
        <div class="mk-hud-metric">
          <div class="mk-hud-label"><span>DUSU · ENERGY / COMPOSURE</span><span class="mk-energy-val">100%</span></div>
          <div class="mk-energy-track"><div class="mk-energy-fill"></div></div>
        </div>

        <div class="mk-portrait-frame">
          <img class="mk-portrait-img" src="${assetRoot}/sprites/nsan-portrait.png" alt="Nsan Karato portrait" />
          <div class="mk-portrait-meta">
            <b>Nsan &ldquo;Karato&rdquo;</b>
            <span class="mk-zone-name">Niaréla Dawn Courtyard</span>
            <div><span class="mk-stealth-pill">CLEAR</span></div>
          </div>
        </div>

        <div class="mk-hud-right">
          <button class="mk-btn-sm mk-hide-btn" type="button">Hide (H)</button>
          <button class="mk-cord-btn" type="button" disabled title="Unlocks after clearing the First Bùlon Gate">Knotted Cord · Locked</button>
        </div>
      </div>

      <aside class="mk-cord-drawer">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
          <h4 style="margin:0;color:#19224D">Knotted Memory-Cord</h4>
          <button class="mk-btn-sm mk-cord-close" type="button">Close</button>
        </div>
        <label style="font-size:.8rem;display:flex;gap:6px;align-items:center;margin-bottom:10px">
          <input type="checkbox" class="mk-slow-chk"> Slow Listening Mode (0.75&times; Djelia)
        </label>
        <div class="mk-cord-list"></div>
      </aside>
    </div>
  `;

  const cabinet = container.querySelector(".mk-cabinet");
  const canvas = cabinet.querySelector(".mk-canvas");
  const radarCanvas = cabinet.querySelector(".mk-radar-canvas");
  const compassEl = cabinet.querySelector(".mk-compass");
  const energyFill = cabinet.querySelector(".mk-energy-fill");
  const energyVal = cabinet.querySelector(".mk-energy-val");
  const zoneNameEl = cabinet.querySelector(".mk-zone-name");
  const stealthPill = cabinet.querySelector(".mk-stealth-pill");
  const objTextEl = cabinet.querySelector(".mk-obj-text");

  const updateObjectiveBanner = () => {
    if (!state.cinPlayed) {
      objTextEl.textContent = "NEXT: Walk South (W/↑), then East (D/→) to meet Màma Kɔrɔ in the inner courtyard";
    } else if (!state.gateOpen) {
      objTextEl.textContent = "NEXT: Slip past the patrolling sentry (press H to hide) → Reach the golden Bùlon Gate (East) & press E / 'nba'";
    } else if (!state.bridgeActive) {
      objTextEl.textContent = "NEXT: Walk East to the green cistern water → Press E or click 'Invoke -w: kaba → kabaw'";
    } else if (!state.partsGateOpen) {
      objTextEl.textContent = "NEXT: Cross the cistern bridge South → At the Grand Marché Gate press E or click 'Slot -tɔ: kára + -tɔ'";
    } else if (!state.duelWon) {
      objTextEl.textContent = "NEXT: Step forward to Dusu → Press E or click 'Face Dusu (Proverbial Duel)'";
    } else {
      objTextEl.textContent = "COMPLETE! All 4 Testimony Knots collected — open the Knotted Memory-Cord (bottom-right) to inspect your Bambara.";
    }
  };

  const [lessonGraph] = await Promise.all([
    fetch(`${dataRoot}/ed8_karato_lesson_graph.json`).then((r) => r.json()),
  ]);

  const world = buildWolfensteinWorld(THREE, canvas, `${assetRoot}/sprites`);
  const radar = new AutomapRadar(radarCanvas);
  const audioBus = new AudioBus();
  const cord = new MemoryCord(cabinet, lessonGraph, audioBus);

  const state = {
    playerCol: SPAWN_CELL.col,
    playerRow: SPAWN_CELL.row,
    yaw: SPAWN_CELL.yaw,
    energy: 100,
    hidden: false,
    gateOpen: false,
    bridgeActive: false,
    partsGateOpen: false,
    duelWon: false,
    cinPlayed: false,
    cinActive: false,
    cinTimer: 0,
    knotsLit: 0,
    maxStep: 0,
    lastZoneId: null,
    sentry: { col: ENTITIES.sentry.col, row: ENTITIES.sentry.row, dir: 1 },
    cooldownSpot: 0,
  };

  const setEnergy = (val) => {
    state.energy = Math.max(0, Math.min(100, val));
    energyVal.textContent = `${Math.round(state.energy)}%`;
    energyFill.style.width = `${state.energy}%`;
    energyFill.classList.remove("mid", "low");
    if (state.energy <= 35) energyFill.classList.add("low");
    else if (state.energy <= 65) energyFill.classList.add("mid");
  };

  const lightKnot = (count) => {
    state.knotsLit = Math.max(state.knotsLit, count);
    cabinet.querySelectorAll(".mk-knot-dot").forEach((d) => {
      if (Number(d.dataset.k) < state.knotsLit) d.classList.add("lit");
    });
  };

  const updateProgress = (stepIdx) => {
    state.maxStep = Math.max(state.maxStep, stepIdx);
    cabinet.querySelectorAll(".mk-step").forEach((el) => {
      const idx = Number(el.dataset.s);
      el.classList.remove("active", "done");
      if (idx < state.maxStep) el.classList.add("done");
      else if (idx === state.maxStep) el.classList.add("active");
    });
  };

  const setStealthUI = (mode) => {
    stealthPill.className = "mk-stealth-pill" + (mode === "HIDDEN" ? " hidden" : mode === "ALERT" ? " alert" : "");
    stealthPill.textContent = mode;
  };

  const modalEls = {
    modal: cabinet.querySelector(".mk-modal"),
    title: cabinet.querySelector(".mk-modal-title"),
    prompt: cabinet.querySelector(".mk-modal-prompt"),
    choices: cabinet.querySelector(".mk-modal-choices"),
    feedback: cabinet.querySelector(".mk-modal-fb"),
  };
  let modalOpen = false;
  cabinet.querySelector(".mk-modal-close").addEventListener("click", () => {
    modalEls.modal.classList.remove("open");
    modalOpen = false;
  });

  const zork = new ZorkConsole(cabinet, (cmd) => handleCommand(cmd));
  const duel = new ProverbialDuel(modalEls, audioBus, null, (msg) => zork.log(msg, "bam"));

  const openChoiceGate = (titleText, nodeId, onSuccess) => {
    if (modalOpen) return;
    modalOpen = true;
    const node = lessonGraph.nodes.find((n) => n.id === nodeId);
    modalEls.title.textContent = titleText;
    modalEls.prompt.textContent = node.promptBamanankan || node.bamanankan;
    modalEls.feedback.textContent = "";
    modalEls.choices.innerHTML = "";
    audioBus.playVoiceStem(node.audio, 349.23);

    for (const ch of node.choices) {
      const btn = document.createElement("button");
      btn.className = "mk-choice-btn";
      btn.textContent = ch.bamanankan;
      btn.addEventListener("click", () => {
        audioBus.playVoiceStem(ch.audio, ch.correct ? 523.25 : 220);
        modalEls.feedback.textContent = ch.feedback;
        if (ch.correct) {
          cord.recordExposure(node.id);
          setEnergy(state.energy + 15);
          setTimeout(() => {
            modalEls.modal.classList.remove("open");
            modalOpen = false;
            onSuccess();
          }, 750);
        } else {
          setEnergy(state.energy - 10);
        }
      });
      modalEls.choices.appendChild(btn);
    }
    modalEls.modal.classList.add("open");
  };

  // First-person embedded cinematic (cin-01-dawn-cord)
  const lbTop = cabinet.querySelector(".mk-lb-top");
  const lbBot = cabinet.querySelector(".mk-lb-bot");
  const cinCap = cabinet.querySelector(".mk-cin-caption");
  const cinSkip = cabinet.querySelector(".mk-cin-skip");

  const endCinematic = () => {
    if (!state.cinActive) return;
    state.cinActive = false;
    lbTop.classList.remove("show");
    lbBot.classList.remove("show");
    cinCap.classList.remove("show");
    cinSkip.classList.remove("show");
    lightKnot(1);
    updateProgress(2);
    zork.log("Màma Kɔrɔ: « I ni sɔgɔma, Nsan. Kuma-kɔrɔ minɛ ka taa bùlon fɛ. »", "bam");
    zork.log("You receive the glowing ochre Memory-Cord. Head east into the patrolled vault—use shadow alcoves (S) or type 'hide' when the sentry passes.");
    refreshChips();
  };
  cinSkip.addEventListener("click", endCinematic);

  const startDawnCinematic = () => {
    if (state.cinPlayed) return;
    state.cinPlayed = true;
    state.cinActive = true;
    state.cinTimer = 0;
    lbTop.classList.add("show");
    lbBot.classList.add("show");
    cinCap.classList.add("show");
    cinSkip.classList.add("show");
    cinCap.textContent = "Màma Kɔrɔ: « I ni sɔgɔma, Nsan. Kuma-kɔrɔ minɛ ka taa bùlon fɛ. »";
    const cNode = lessonGraph.nodes.find((n) => n.id === "bam-ch1-02-clause1");
    cord.recordExposure(cNode.id);
    audioBus.playVoiceStem(cNode.audio, 349.23);
  };

  const refreshChips = () => {
    const chips = [
      { label: "Look", cmd: "look" },
      { label: state.hidden ? "Stand Up" : "Hide (Stealth)", cmd: "hide" },
    ];
    if (!state.gateOpen && Math.hypot(state.playerCol - 12, state.playerRow - 4) < 2.2) {
      chips.push({ label: "Speak: Nba! (Open Bùlon)", cmd: "nba", sebeni: true });
    }
    if (state.gateOpen && !state.bridgeActive && Math.hypot(state.playerCol - 14, state.playerRow - 5) < 2.5) {
      chips.push({ label: "Invoke -w: kaba → kabaw", cmd: "kabaw", sebeni: true });
    }
    if (!state.partsGateOpen && Math.hypot(state.playerCol - 14, state.playerRow - 7) < 2.2) {
      chips.push({ label: "Slot -tɔ: kára + -tɔ", cmd: "karato", sebeni: true });
    }
    if (state.partsGateOpen && !state.duelWon && Math.hypot(state.playerCol - 14, state.playerRow - 8) < 2.4) {
      chips.push({ label: "Face Dusu (Proverbial Duel)", cmd: "duel", sebeni: true });
    }
    if (cord.unlocked) chips.push({ label: "Open Knotted Cord", cmd: "cord", sebeni: true });
    zork.setChips(chips);
  };

  const handleCommand = (raw) => {
    audioBus.startAmbientKora();
    const cmd = raw.toLowerCase().trim();
    const z = zoneFor(state.playerCol, state.playerRow);

    if (cmd === "look" || cmd === "l" || cmd === "examine") {
      zork.log(`[${z.title}] ${z.desc}`);
      return;
    }
    if (cmd === "hide" || cmd === "crouch") {
      state.hidden = !state.hidden;
      setStealthUI(state.hidden ? "HIDDEN" : "CLEAR");
      zork.log(state.hidden ? "You press low into the banco shadows. Your breathing steadies." : "You rise smoothly from the shadows.");
      refreshChips();
      return;
    }
    if (cmd === "cord") {
      if (!cord.unlocked) {
        zork.log("The Knotted Memory-Cord unlocks right after you clear the First Bùlon Gate.", "warn");
      } else {
        cabinet.querySelector(".mk-cord-btn").click();
      }
      return;
    }
    if (cmd.includes("nba") || cmd.includes("sɔgɔma") || cmd === "speak") {
      if (!state.gateOpen && Math.hypot(state.playerCol - 12, state.playerRow - 4) < 2.5) {
        openChoiceGate("First Bùlon Gate — Call & Answer", "bam-ch1-03-blon-gate", () => {
          state.gateOpen = true;
          if (world.blonGateMesh) world.blonGateMesh.position.y += 3.2;
          cord.unlockAfterFirstBlon();
          lightKnot(2);
          updateProgress(4);
          zork.log("The heavy bògòlanfini gate rises! Your Knotted Memory-Cord is now unlocked.", "bam");
          refreshChips();
        });
      } else {
        zork.log("Your voice echoes softly down the mud-brick corridor. Move closer to Màma Kɔrɔ, a Bùlon gate, or Dusu.");
      }
      return;
    }
    if (cmd.includes("kabaw") || cmd.includes("-w") || cmd.includes("bridge")) {
      if (!state.bridgeActive && Math.hypot(state.playerCol - 14, state.playerRow - 5) < 3.0) {
        state.bridgeActive = true;
        world.bridgeSlabs.forEach((s) => (s.visible = true));
        const pNode = lessonGraph.nodes.find((n) => n.id === "bam-ch1-04-plural-bridge");
        cord.recordExposure(pNode.id);
        audioBus.playVoiceStem(pNode.audio, 440);
        lightKnot(3);
        updateProgress(5);
        zork.log("« kaba → kabaw! » Plural ochre stepping slabs rise across the emerald Joliba cistern.", "bam");
        refreshChips();
      } else {
        zork.log("Approach the emerald cistern water (eastern corridor) to invoke the plural bridge (-w).");
      }
      return;
    }
    if (cmd.includes("karato") || cmd.includes("-tɔ") || cmd.includes("parts")) {
      if (!state.partsGateOpen && Math.hypot(state.playerCol - 14, state.playerRow - 7) < 2.6) {
        openChoiceGate("Grand Marché — Gates of Parts", "bam-ch2-01-gates-of-parts", () => {
          state.partsGateOpen = true;
          if (world.partsGateMesh) world.partsGateMesh.position.y += 3.2;
          zork.log("« kára + -tɔ → kárato! » The Grand Marché vault opens—Dusu awaits ahead.", "bam");
          refreshChips();
        });
      } else {
        zork.log("Stand before the Grand Marché carved Morpheme Gate to slot kára + -tɔ.");
      }
      return;
    }
    if (cmd.includes("duel") || cmd.includes("dusu")) {
      if (!state.duelWon && Math.hypot(state.playerCol - 14, state.playerRow - 8) < 2.8) {
        const dNode = lessonGraph.nodes.find((n) => n.id === "bam-ch2-02-proverbial-duel");
        duel.start(dNode, () => {
          state.duelWon = true;
          cord.recordExposure(dNode.id);
          lightKnot(4);
          updateProgress(6);
          setEnergy(100);
          zork.log("All 4 Testimony Knots glow! Edition No. 8 Wolfenstein + Zork Demo Complete—open the Knotted Cord to inspect your Sebeni morphemes.", "bam");
          refreshChips();
        });
      } else {
        zork.log("Pass through the Grand Marché vault to face Dusu in a Proverbial Duel.");
      }
      return;
    }
    zork.log("Commands: look, hide, speak, nba, kabaw, karato, duel, cord (or move with WASD / arrows).");
  };

  cabinet.querySelector(".mk-hide-btn").addEventListener("click", () => handleCommand("hide"));

  // Movement & Collision (Wolfenstein 3D smooth first-person)
  const keys = {};
  const dpad = { fwd: false, back: false, left: false, right: false };
  let dragging = false;
  let lastX = 0;

  const clearAllInputs = () => {
    for (const k of Object.keys(keys)) keys[k] = false;
    dpad.fwd = dpad.back = dpad.left = dpad.right = false;
    dragging = false;
  };

  window.addEventListener("blur", clearAllInputs);
  document.addEventListener("visibilitychange", clearAllInputs);
  window.addEventListener("pointerup", clearAllInputs);
  window.addEventListener("pointercancel", clearAllInputs);
  zork.input.addEventListener("focus", clearAllInputs);

  window.addEventListener("keydown", (e) => {
    if (document.activeElement === zork.input) return;
    if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.code)) {
      e.preventDefault();
    }
    keys[e.code] = true;
    if (e.code === "KeyH") handleCommand("hide");
    if (e.code === "KeyE") {
      if (!state.gateOpen && Math.hypot(state.playerCol - 12, state.playerRow - 4) < 2.2) handleCommand("nba");
      else if (state.gateOpen && !state.bridgeActive && Math.hypot(state.playerCol - 14, state.playerRow - 5) < 2.5) handleCommand("kabaw");
      else if (!state.partsGateOpen && Math.hypot(state.playerCol - 14, state.playerRow - 7) < 2.2) handleCommand("karato");
      else if (state.partsGateOpen && !state.duelWon && Math.hypot(state.playerCol - 14, state.playerRow - 8) < 2.4) handleCommand("duel");
    }
  });
  window.addEventListener("keyup", (e) => { keys[e.code] = false; });

  cabinet.querySelectorAll(".mk-dpad button").forEach((btn) => {
    const dir = btn.dataset.mv;
    btn.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      e.stopPropagation();
      audioBus.startAmbientKora();
      clearAllInputs();
      dpad[dir] = true;
    });
    btn.addEventListener("pointerup", (e) => { e.stopPropagation(); dpad[dir] = false; });
    btn.addEventListener("pointerleave", () => { dpad[dir] = false; });
    btn.addEventListener("pointercancel", () => { dpad[dir] = false; });
  });

  // Mouse-drag look on 3D canvas
  canvas.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 && e.pointerType === "mouse") return;
    audioBus.startAmbientKora();
    dragging = true;
    lastX = e.clientX;
  });
  window.addEventListener("pointermove", (e) => {
    if (!dragging || state.cinActive || modalOpen || duel.active) return;
    const dx = Math.max(-60, Math.min(60, e.clientX - lastX));
    state.yaw -= dx * 0.0055;
    lastX = e.clientX;
  });

  const canWalk = (c, r) => {
    const cell = cellAt(c, r);
    if (cell === "#") return false;
    if (cell === "G" && !state.gateOpen) return false;
    if (cell === "W" && !state.bridgeActive) return false;
    if (cell === "P" && !state.partsGateOpen) return false;
    return true;
  };

  // Intro Zork log
  const titleNode = lessonGraph.nodes.find((n) => n.id === "bam-ch1-01-title");
  cord.recordExposure(titleNode.id);
  zork.log("MANDE KARATO · Bamako Underground (Wolfenstein 3D + Zork Edition)", "cmd");
  zork.log(ZONES[0].desc);
  refreshChips();

  let lastW = 0;
  let lastH = 0;
  const resize = () => {
    const rect = canvas.parentElement.getBoundingClientRect();
    const w = Math.max(240, Math.round(rect.width));
    const h = Math.max(240, Math.round(rect.height));
    if (w === lastW && h === lastH) return;
    lastW = w;
    lastH = h;
    world.renderer.setSize(w, h, false);
    world.camera.aspect = w / h;
    world.camera.updateProjectionMatrix();
  };
  resize();
  window.addEventListener("resize", resize);
  if (window.ResizeObserver) {
    new ResizeObserver(resize).observe(canvas.parentElement);
  }

  let prevTs = performance.now();
  const animate = (ts) => {
    requestAnimationFrame(animate);
    const dt = Math.min(0.05, (ts - prevTs) / 1000);
    prevTs = ts;
    const tSec = ts * 0.001;

    // Subtle lantern flicker & character breathing
    world.flickeringLights.forEach((lt, i) => {
      lt.intensity = 1.85 + Math.sin(tSec * 7 + i * 2.1) * 0.28;
    });
    Object.values(world.actors).forEach((a, i) => {
      a.sprite.position.y = a.baseY + Math.sin(tSec * 2.6 + i) * 0.04;
    });

    if (state.cinActive) {
      state.cinTimer += dt;
      const alpha = Math.min(1, state.cinTimer / 4.2);
      const ease = alpha * alpha * (3 - 2 * alpha);
      const mx = ENTITIES.mamaKoro.col * TILE_SIZE;
      const mz = ENTITIES.mamaKoro.row * TILE_SIZE;
      world.camera.position.set(mx - (2.8 - ease * 1.15), 1.65, mz + (1.2 - ease * 0.9));
      world.camera.lookAt(mx, 1.48, mz);
      if (state.cinTimer >= 5.2) endCinematic();
    } else if (!modalOpen && !duel.active) {
      const turn = ((keys["KeyA"] || keys["ArrowLeft"] || dpad.left) ? 1 : 0) - ((keys["KeyD"] || keys["ArrowRight"] || dpad.right) ? 1 : 0);
      const fwd = ((keys["KeyW"] || keys["ArrowUp"] || dpad.fwd) ? 1 : 0) - ((keys["KeyS"] || keys["ArrowDown"] || dpad.back) ? 1 : 0);

      state.yaw += turn * 2.15 * dt;
      if (fwd !== 0) {
        if (state.hidden) { state.hidden = false; setStealthUI("CLEAR"); }
        const spd = 2.35 * dt;
        const nc = state.playerCol + Math.sin(state.yaw) * fwd * spd;
        const nr = state.playerRow + Math.cos(state.yaw) * fwd * spd;
        if (canWalk(nc + Math.sign(nc - state.playerCol) * 0.22, state.playerRow)) state.playerCol = nc;
        if (canWalk(state.playerCol, nr + Math.sign(nr - state.playerRow) * 0.22)) state.playerRow = nr;
      }

      // Sentry patrol & lantern detection
      state.sentry.row += state.sentry.dir * ENTITIES.sentry.speed * dt;
      if (state.sentry.row >= ENTITIES.sentry.maxRow) state.sentry.dir = -1;
      if (state.sentry.row <= ENTITIES.sentry.minRow) state.sentry.dir = 1;
      const sx = state.sentry.col * TILE_SIZE;
      const sz = state.sentry.row * TILE_SIZE;
      world.actors.sentry.sprite.position.set(sx, world.actors.sentry.baseY + Math.sin(tSec * 4) * 0.05, sz);
      if (world.actors.sentry.shadow) world.actors.sentry.shadow.position.set(sx, 0.02, sz);
      world.sentryLight.position.set(sx, 1.8, sz);

      if (state.cooldownSpot > 0) state.cooldownSpot -= dt;
      const distSentry = Math.hypot(state.playerCol - state.sentry.col, state.playerRow - state.sentry.row);
      const inAlcove = cellAt(state.playerCol, state.playerRow) === "S";
      if (distSentry < 1.55 && !state.hidden && !inAlcove && state.cooldownSpot <= 0) {
        state.cooldownSpot = 2.6;
        setEnergy(state.energy - 25);
        setStealthUI("ALERT");
        audioBus.playSundialRewind();
        zork.log("A Seal-Keeper lantern sweeps across you (-25% Energy)! Sundial Rewind pulls you back to safety—press H or type 'hide' in an alcove.", "warn");
        state.playerCol = 5.5;
        state.playerRow = 1.5;
        setTimeout(() => setStealthUI("CLEAR"), 1200);
      }

      // Trigger Màma Kɔrɔ embedded first-person cutscene
      if (!state.cinPlayed && Math.hypot(state.playerCol - ENTITIES.mamaKoro.col, state.playerRow - ENTITIES.mamaKoro.row) < 1.75) {
        startDawnCinematic();
      }

      // Zone change detection -> Zork prose + Progress Line
      const curZone = zoneFor(state.playerCol, state.playerRow);
      if (curZone.id !== state.lastZoneId) {
        state.lastZoneId = curZone.id;
        zoneNameEl.textContent = curZone.title;
        updateProgress(curZone.stepIdx);
        zork.log(`[${curZone.title}] ${curZone.desc}`);
        refreshChips();
      }

      // Update first-person camera (with subtle crouch lowering & head-bob)
      const eyeY = (state.hidden ? 1.02 : 1.62) + (fwd !== 0 ? Math.sin(tSec * 10) * 0.045 : 0);
      const px = state.playerCol * TILE_SIZE;
      const pz = state.playerRow * TILE_SIZE;
      world.camera.position.set(px, eyeY, pz);
      world.camera.lookAt(px + Math.sin(state.yaw) * 4, eyeY, pz + Math.cos(state.yaw) * 4);
      world.playerLantern.position.set(px, eyeY + 0.25, pz);

      const deg = (((state.yaw * 180) / Math.PI) % 360 + 360) % 360;
      compassEl.textContent = `FACING · ${COMPASS_DIRS[Math.round(deg / 45) % 8]}`;
    }

    radar.draw(state);
    updateObjectiveBanner();
    world.renderer.render(world.scene, world.camera);
  };
  requestAnimationFrame(animate);
}

export async function mountSebeniInspector(el, dataRoot = "../../data") {
  if (!el) return;
  const graph = await fetch(`${dataRoot}/ed8_karato_lesson_graph.json`).then((r) => r.json());
  const suffs = (graph.sebeniSource?.attestedSuffixes || []).map((s) => `<code>-${s}</code>`).join(" ");
  const cards = graph.nodes
    .map((n) => {
      const line = n.bamanankan || n.promptBamanankan || "";
      const toks = (n.tokens || []).map((t) => `<span class="mk-morph-pill">${t.form} (${t.morphs.join("+")})</span>`).join(" ");
      const mdf = n.mdfRef ? `<div class="mk-mdf-ref"><code>\\lx ${n.mdfRef.lx}</code> · ${n.mdfRef.gf}</div>` : "";
      return `<div class="mk-inspector-card"><h4>${n.speaker} · <code>${n.mechanic}</code></h4><div style="font-weight:700;margin-bottom:4px">${line}</div><div>${toks}</div>${mdf}</div>`;
    })
    .join("");
  el.innerHTML = `
    <p style="font-size:.88rem;margin-bottom:8px"><strong>Static Bundle Digest:</strong> <code>${graph.bundleDigest}</code> &bull; <strong>MDF Lexicon:</strong> 13,530 entries (2.63 MB) &bull; <strong>19 Attested Bambara Suffixes:</strong> ${suffs}</p>
    <div class="mk-inspector-grid">${cards}</div>
  `;
}
