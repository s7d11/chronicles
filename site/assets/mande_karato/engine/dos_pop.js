// 1989 MS-DOS Prince of Persia Observatory — Mande Karato (Edition No. 8)
// Authentic screen-by-screen architectural platforming, isometric-lip banco flagstones,
// loose collapsing slabs, rising bògòlanfini portcullis, triangle-pip HUD & sculpted RGBA sprites.
import { AudioBus } from "./audio.js";
import { MemoryCord } from "./cord.js";
import { ProverbialDuel } from "./duel.js";

const W = 960;
const H = 540;
const FLOOR_Y = [196, 348, 492]; // 3 classic 1989 PoP architectural tiers

function loadSprite(url) {
  const img = new Image();
  img.src = url;
  return img;
}

const ROOMS = [
  {
    id: "room-1-niarela",
    title: "ROOM I · NIARÉLA DAWN COURTYARD",
    sky: ["#161E47", "#3A376E", "#A66549"],
    floors: [
      { tier: 1, x1: 20, x2: 430 },
      { tier: 1, x1: 520, x2: 960 }, // 2-tile PoP leap gap!
      { tier: 2, x1: 20, x2: 960 },
    ],
    arches: [{ x: 110, tier: 1 }, { x: 780, tier: 1 }],
    torches: [{ x: 240, tier: 1 }, { x: 640, tier: 1 }, { x: 470, tier: 2 }],
    npc: { key: "mama", x: 750, tier: 1, name: "Màma Kɔrɔ", spoken: false },
    hint: "Press A/D to run, Shift for careful step, W/Space to leap the courtyard gap and speak with Màma Kɔrɔ (E).",
  },
  {
    id: "room-2-vault",
    title: "ROOM II · SUBTERRANEAN SEAL-KEEPER VAULT",
    sky: ["#0E132B", "#1A2247", "#2B2238"],
    floors: [
      { tier: 1, x1: 0, x2: 330 },
      { tier: 1, x1: 330, x2: 450, loose: true, shake: 0, fallen: false }, // Classic PoP loose slab!
      { tier: 1, x1: 450, x2: 960 },
      { tier: 2, x1: 20, x2: 960 },
    ],
    arches: [{ x: 120, tier: 1 }, { x: 540, tier: 1, shadow: true }, { x: 840, tier: 1 }],
    torches: [{ x: 220, tier: 1 }, { x: 710, tier: 1 }],
    sentry: { x: 680, minX: 490, maxX: 840, dir: -1, speed: 98, tier: 1 },
    hint: "Watch the rattling loose slab! Hold S inside the dark shadow archway to hide while the Seal-Keeper passes.",
  },
  {
    id: "room-3-blon-cistern",
    title: "ROOM III · FIRST BÙLON PORTCULLIS & KABAW CISTERN",
    sky: ["#0D142E", "#192B3D", "#1E4239"],
    floors: [
      { tier: 1, x1: 0, x2: 520 },
      { tier: 1, x1: 710, x2: 960 }, // Cistern gap bridged by kaba -> kabaw (-w)
    ],
    water: { x1: 520, x2: 710, tier: 1 },
    arches: [{ x: 110, tier: 1 }, { x: 430, tier: 1 }],
    torches: [{ x: 260, tier: 1 }, { x: 810, tier: 1 }],
    portcullis: { x: 430, tier: 1, lift: 0, open: false },
    kono: { x: 615, y: 218 },
    hint: "Press E at the carved Bùlon portcullis to answer in Bamanankan (unlocks Knotted Cord), then press E at the cistern for kaba → kabaw!",
  },
  {
    id: "room-4-marche-duel",
    title: "ROOM IV · GRAND MARCHÉ PROVERBIAL DUEL",
    sky: ["#1B1D3C", "#4E3442", "#9A5B32"],
    floors: [{ tier: 1, x1: 20, x2: 920 }],
    arches: [{ x: 140, tier: 1 }, { x: 480, tier: 1 }, { x: 820, tier: 1 }],
    torches: [{ x: 260, tier: 1 }, { x: 480, tier: 1 }, { x: 700, tier: 1 }],
    dusu: { x: 660, tier: 1, pips: 3 },
    hint: "Approach Dusu and press E to begin the classic 1989 1-on-1 Proverbial Duel in Bamanankan!",
  },
];

export async function mountDosPopObservatory(container, options = {}) {
  const dataRoot = options.dataRoot || "../../data";
  const assetRoot = options.assetRoot || "../../assets/mande_karato";

  container.innerHTML = `
    <div class="mk-cabinet mk-fullscreen" style="background:#0A0D1C">
      <div class="mk-progress-bar">
        <div class="mk-milestones">
          <span class="mk-step active" data-r="0" style="cursor:pointer" title="Jump to Room I">I. Niaréla Dawn</span>
          <span class="mk-step" data-r="1" style="cursor:pointer" title="Jump to Room II">II. Loose Slabs &amp; Sentry</span>
          <span class="mk-step" data-r="2" style="cursor:pointer" title="Jump to Room III">III. Bùlon &amp; Kabaw</span>
          <span class="mk-step" data-r="3" style="cursor:pointer" title="Jump to Room IV">IV. Dusu Duel</span>
        </div>
        <div class="mk-knots">
          <span>MS-DOS 1989 PoP MODE &middot;</span>
          <span class="dos-timer" style="font-family:'JetBrains Mono',monospace;color:#F5CF7A">59:59 LEFT</span>
        </div>
      </div>
      <div class="dos-objective" style="background:#19224D;border-bottom:1.5px solid #D99B32;padding:7px 14px;font-size:.82rem;font-weight:700;color:#FFF4D2;display:flex;justify-content:space-between;align-items:center;gap:10px">
        <span class="dos-obj-text">NEXT: Leap the courtyard gap (D + W/Space) → Press E to speak with Màma Kɔrɔ</span>
        <span style="font-size:.72rem;color:#AEB9F2;font-weight:600">A/D Move · W/Space Leap · S Hide · E Interact</span>
      </div>

      <div style="position:relative;width:100%;aspect-ratio:16/9;max-height:calc(100vh - 235px);margin:0 auto;background:#080B18;overflow:hidden">
        <canvas class="dos-canvas" width="${W}" height="${H}" style="width:100%;height:100%;display:block;object-fit:contain"></canvas>
        <div class="mk-banner dos-banner" style="top:14px"></div>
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

      <!-- Classic 1989 MS-DOS Prince of Persia Bottom Status Bar -->
      <div class="mk-wolf-hud" style="grid-template-columns:1fr auto 1fr;padding:8px 16px">
        <div style="display:flex;align-items:center;gap:10px">
          <span style="font-size:.72rem;font-weight:800;letter-spacing:.08em;color:#F5CF7A">NSAN &ldquo;KARATO&rdquo;</span>
          <div class="dos-pips-player" style="display:flex;gap:5px"></div>
        </div>

        <div style="display:flex;gap:6px;align-items:center">
          <button class="mk-btn-sm dos-touch" data-k="left" type="button">&larr;</button>
          <button class="mk-btn-sm dos-touch" data-k="right" type="button">&rarr;</button>
          <button class="mk-btn-sm dos-touch" data-k="jump" type="button">Leap</button>
          <button class="mk-btn-sm dos-touch" data-k="crouch" type="button">Hide</button>
          <button class="mk-btn-sm dos-touch" data-k="act" type="button" style="background:#B9801F;color:#111">E · Speak</button>
        </div>

        <div class="mk-hud-right">
          <div class="dos-pips-rival" style="display:flex;gap:5px;align-items:center;margin-right:8px"></div>
          <button class="mk-cord-btn" type="button" disabled title="Unlocks after clearing the First Bùlon Portcullis">Knotted Cord · Locked</button>
        </div>
      </div>

      <aside class="mk-cord-drawer">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
          <h4 style="margin:0;color:#19224D">Knotted Memory-Cord</h4>
          <button class="mk-btn-sm mk-cord-close" type="button">Close</button>
        </div>
        <label style="font-size:.8rem;display:flex;gap:6px;align-items:center;margin-bottom:10px">
          <input type="checkbox" class="mk-slow-chk"> Slow Listening Mode (0.75&times; Bambara)
        </label>
        <div class="mk-cord-list"></div>
      </aside>
    </div>
  `;

  const cabinet = container.querySelector(".mk-cabinet");
  const canvas = cabinet.querySelector(".dos-canvas");
  const ctx = canvas.getContext("2d");
  const bannerEl = cabinet.querySelector(".dos-banner");
  const timerEl = cabinet.querySelector(".dos-timer");
  const objTextEl = cabinet.querySelector(".dos-obj-text");
  const playerPipsEl = cabinet.querySelector(".dos-pips-player");
  const rivalPipsEl = cabinet.querySelector(".dos-pips-rival");

  const getLiveObjective = () => {
    const r = ROOMS[state.roomIdx];
    if (state.roomIdx === 0) {
      return r.npc.spoken
        ? "NEXT: Walk off the RIGHT edge → Enter Room II (Subterranean Vault)"
        : "NEXT: Leap the courtyard gap (D + W/Space) → Stand near Màma Kɔrɔ & press E";
    }
    if (state.roomIdx === 1) {
      return "NEXT: Leap the rattling loose slab, hide in the dark arch (Hold S) → Exit RIGHT to Room III";
    }
    if (state.roomIdx === 2) {
      if (!r.portcullis.open) return "NEXT: Walk to the ochre Bùlon portcullis → Press E to answer in Bamanankan (unlocks Cord)";
      if (!state.bridgeActive) return "NEXT: Stand by the green cistern water → Press E to invoke kaba → kabaw (-w)";
      return "NEXT: Cross the ochre Kabaw bridge → Exit RIGHT to Room IV (Dusu Duel)";
    }
    return state.duelWon
      ? "COMPLETE! Open the Knotted Memory-Cord (bottom-right) to replay & inspect all Bambara morphemes."
      : "NEXT: Walk up to Dusu → Press E to begin the 3-Beat Proverbial Duel in Bamanankan!";
  };

  // Allow clicking top milestone pills to jump directly to any room
  cabinet.querySelectorAll(".mk-step").forEach((el) => {
    el.addEventListener("click", () => {
      state.roomIdx = Number(el.dataset.r);
      state.x = 90;
      state.y = FLOOR_Y[1];
      state.vx = 0;
      state.vy = 0;
      state.grounded = true;
      updateRoomSteps();
    });
  });

  const lessonGraph = await fetch(`${dataRoot}/ed8_karato_lesson_graph.json`).then((r) => r.json());
  const audioBus = new AudioBus();
  const cord = new MemoryCord(cabinet, lessonGraph, audioBus);

  const sprites = {
    idle: loadSprite(`${assetRoot}/sprites/nsan-pop-idle.png`),
    run: loadSprite(`${assetRoot}/sprites/nsan-pop-run.png`),
    leap: loadSprite(`${assetRoot}/sprites/nsan-pop-leap.png`),
    mama: loadSprite(`${assetRoot}/sprites/mama-koro-sprite.png`),
    sentry: loadSprite(`${assetRoot}/sprites/sentry-sprite.png`),
    dusu: loadSprite(`${assetRoot}/sprites/dusu-sprite.png`),
    kono: loadSprite(`${assetRoot}/sprites/kono-sprite.png`),
  };

  let bannerTimer = null;
  const showBanner = (msg, ms = 4200) => {
    bannerEl.textContent = msg;
    bannerEl.classList.add("show");
    clearTimeout(bannerTimer);
    bannerTimer = setTimeout(() => bannerEl.classList.remove("show"), ms);
  };

  const state = {
    roomIdx: 0,
    x: 110,
    y: FLOOR_Y[1],
    vx: 0,
    vy: 0,
    facing: 1,
    grounded: true,
    crouching: false,
    pips: 4,
    maxPips: 4,
    bridgeActive: false,
    duelWon: false,
    secondsLeft: 3599,
  };

  const renderPips = () => {
    const tri = (filled, color) =>
      `<span style="display:inline-block;width:0;height:0;border-left:7px solid transparent;border-right:7px solid transparent;border-bottom:13px solid ${filled ? color : "#2A3256"}"></span>`;
    playerPipsEl.innerHTML = Array.from({ length: state.maxPips }, (_, i) => tri(i < state.pips, "#E05A47")).join("");
    const room = ROOMS[state.roomIdx];
    if (room.dusu && !state.duelWon) {
      rivalPipsEl.innerHTML = `<span style="font-size:.7rem;color:#F5CF7A;margin-right:4px">DUSU</span>` +
        Array.from({ length: 3 }, (_, i) => tri(i < room.dusu.pips, "#D99B32")).join("");
    } else {
      rivalPipsEl.innerHTML = "";
    }
  };

  const updateRoomSteps = () => {
    cabinet.querySelectorAll(".mk-step").forEach((el) => {
      const idx = Number(el.dataset.r);
      el.classList.remove("active", "done");
      if (idx < state.roomIdx) el.classList.add("done");
      else if (idx === state.roomIdx) el.classList.add("active");
    });
    renderPips();
    showBanner(`${ROOMS[state.roomIdx].title} — ${ROOMS[state.roomIdx].hint}`, 5200);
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

  const duel = new ProverbialDuel(modalEls, audioBus, null, (m) => showBanner(m, 5500));

  const openGateModal = (title, nodeId, onSuccess) => {
    if (modalOpen) return;
    modalOpen = true;
    const node = lessonGraph.nodes.find((n) => n.id === nodeId);
    modalEls.title.textContent = title;
    modalEls.prompt.textContent = node.promptBamanankan || node.bamanankan;
    modalEls.feedback.textContent = "";
    modalEls.choices.innerHTML = "";
    audioBus.playVoiceStem(node.audio, 349.23);

    for (const ch of node.choices) {
      const btn = document.createElement("button");
      btn.className = "mk-choice-btn";
      btn.textContent = ch.bamanankan;
      btn.addEventListener("click", () => {
        audioBus.playVoiceStem(ch.audio, ch.correct ? 523.25 : 210);
        modalEls.feedback.textContent = ch.feedback;
        if (ch.correct) {
          cord.recordExposure(node.id);
          setTimeout(() => {
            modalEls.modal.classList.remove("open");
            modalOpen = false;
            onSuccess();
          }, 750);
        } else {
          state.pips = Math.max(1, state.pips - 1);
          renderPips();
        }
      });
      modalEls.choices.appendChild(btn);
    }
    modalEls.modal.classList.add("open");
  };

  const keys = {};
  const touch = { left: false, right: false, jump: false, crouch: false };
  const clearInputs = () => {
    for (const k of Object.keys(keys)) keys[k] = false;
    touch.left = touch.right = touch.jump = touch.crouch = false;
  };
  window.addEventListener("blur", clearInputs);
  window.addEventListener("pointerup", clearInputs);

  const handleAction = () => {
    audioBus.startAmbientKora();
    const room = ROOMS[state.roomIdx];
    if (room.npc && Math.abs(state.x - room.npc.x) < 110) {
      const n = lessonGraph.nodes.find((x) => x.id === "bam-ch1-02-clause1");
      cord.recordExposure(n.id);
      audioBus.playVoiceStem(n.audio, 349.23);
      room.npc.spoken = true;
      showBanner(`Màma Kɔrɔ: « ${n.bamanankan} » — Head right to enter the subterranean vault!`, 5000);
    } else if (room.portcullis && !room.portcullis.open && Math.abs(state.x - room.portcullis.x) < 110) {
      openGateModal("First Bùlon Portcullis — Call & Answer", "bam-ch1-03-blon-gate", () => {
        room.portcullis.open = true;
        cord.unlockAfterFirstBlon();
        showBanner("Portcullis Raised! Knotted Memory-Cord Unlocked (bottom-right).", 4800);
      });
    } else if (room.water && !state.bridgeActive && state.x > 460 && state.x < 560) {
      state.bridgeActive = true;
      const pNode = lessonGraph.nodes.find((x) => x.id === "bam-ch1-04-plural-bridge");
      cord.recordExposure(pNode.id);
      audioBus.playVoiceStem(pNode.audio, 440);
      showBanner("« kaba → kabaw! » Plural ochre slabs rise across the emerald Niger cistern!", 4500);
    } else if (room.dusu && !state.duelWon && Math.abs(state.x - room.dusu.x) < 150) {
      const dNode = lessonGraph.nodes.find((x) => x.id === "bam-ch2-02-proverbial-duel");
      duel.start(dNode, () => {
        state.duelWon = true;
        room.dusu.pips = 0;
        cord.recordExposure(dNode.id);
        renderPips();
        showBanner("VICTORY! 1989 MS-DOS Observatory Complete — open the Knotted Cord to review your Bamanankan!", 8500);
      });
    }
  };

  window.addEventListener("keydown", (e) => {
    if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"].includes(e.code)) e.preventDefault();
    audioBus.startAmbientKora();
    keys[e.code] = true;
    if (e.code === "KeyE") handleAction();
  });
  window.addEventListener("keyup", (e) => { keys[e.code] = false; });

  cabinet.querySelectorAll(".dos-touch").forEach((btn) => {
    const k = btn.dataset.k;
    btn.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      audioBus.startAmbientKora();
      if (k === "act") handleAction();
      else touch[k] = true;
    });
    btn.addEventListener("pointerup", () => { if (k !== "act") touch[k] = false; });
    btn.addEventListener("pointerleave", () => { if (k !== "act") touch[k] = false; });
  });

  // Intro record & room setup
  const tNode = lessonGraph.nodes.find((x) => x.id === "bam-ch1-01-title");
  cord.recordExposure(tNode.id);
  updateRoomSteps();

  const drawArch = (x, floorY, isShadow) => {
    ctx.save();
    ctx.fillStyle = isShadow ? "#080B18" : "#141933";
    ctx.beginPath();
    ctx.moveTo(x - 44, floorY);
    ctx.lineTo(x - 44, floorY - 102);
    ctx.arc(x, floorY - 102, 44, Math.PI, 0);
    ctx.lineTo(x + 44, floorY);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = isShadow ? "#3C4675" : "#C68D46";
    ctx.lineWidth = 6;
    ctx.stroke();
    ctx.restore();
  };

  const drawFloorSlab = (x1, x2, y, isLoose, shake) => {
    const ox = shake > 0 ? Math.sin(shake * 50) * 3 : 0;
    // Classic 1989 MS-DOS Prince of Persia 3-point isometric-lip stone perspective
    ctx.fillStyle = isLoose ? "#A66A38" : "#B98D52";
    ctx.beginPath();
    ctx.moveTo(x1 + ox, y);
    ctx.lineTo(x2 + ox, y);
    ctx.lineTo(x2 - 14 + ox, y - 16);
    ctx.lineTo(x1 + 14 + ox, y - 16);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = isLoose ? "#734222" : "#7D5B34";
    ctx.fillRect(x1 + ox, y, x2 - x1, 22);
    ctx.strokeStyle = "#3E2A17";
    ctx.lineWidth = 2;
    for (let sx = x1 + 48; sx < x2; sx += 48) {
      ctx.beginPath();
      ctx.moveTo(sx + ox, y);
      ctx.lineTo(sx + ox, y + 22);
      ctx.stroke();
    }
  };

  const drawChar = (img, x, footY, h, flipX = false, alpha = 1.0) => {
    if (!img || !img.complete || img.naturalWidth === 0) return;
    ctx.save();
    ctx.globalAlpha = alpha;
    // Ground contact shadow
    ctx.fillStyle = "rgba(8,10,22,0.45)";
    ctx.beginPath();
    ctx.ellipse(x, footY - 2, h * 0.24, 7, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.translate(x, footY);
    if (flipX) ctx.scale(-1, 1);
    ctx.drawImage(img, -h / 2, -h + 4, h, h);
    ctx.restore();
  };

  let prevTs = performance.now();
  const loop = (ts) => {
    requestAnimationFrame(loop);
    const dt = Math.min(0.05, (ts - prevTs) / 1000);
    prevTs = ts;
    const tSec = ts * 0.001;
    const room = ROOMS[state.roomIdx];

    if (!modalOpen && !duel.active) {
      state.secondsLeft = Math.max(0, state.secondsLeft - dt);
      const mins = Math.floor(state.secondsLeft / 60);
      const secs = Math.floor(state.secondsLeft % 60);
      timerEl.textContent = `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")} LEFT`;

      const left = keys["KeyA"] || keys["ArrowLeft"] || touch.left;
      const right = keys["KeyD"] || keys["ArrowRight"] || touch.right;
      const careful = keys["ShiftLeft"] || keys["ShiftRight"];
      const crouch = keys["KeyS"] || keys["ArrowDown"] || touch.crouch;
      const jump = keys["KeyW"] || keys["Space"] || keys["ArrowUp"] || touch.jump;

      const dir = (right ? 1 : 0) - (left ? 1 : 0);
      if (dir !== 0) state.facing = dir;

      if (state.grounded) {
        state.crouching = Boolean(crouch && dir === 0);
        state.vx = state.crouching ? 0 : dir * (careful ? 110 : 250);
        if (jump) {
          state.vy = -440;
          state.vx = dir !== 0 ? dir * 285 : state.facing * 130;
          state.grounded = false;
          state.crouching = false;
        }
      }

      const prevY = state.y;
      state.vy += 1080 * dt;
      state.x += state.vx * dt;
      state.y += state.vy * dt;

      // Portcullis block
      if (room.portcullis) {
        if (room.portcullis.open && room.portcullis.lift < 110) room.portcullis.lift += 160 * dt;
        if (!room.portcullis.open && state.x > room.portcullis.x - 28) {
          state.x = room.portcullis.x - 28;
          state.vx = 0;
        }
      }

      // Floor & loose-slab landing
      const activeFloors = [...room.floors];
      if (room.water && state.bridgeActive) {
        activeFloors.push({ tier: room.water.tier, x1: room.water.x1, x2: room.water.x2 });
      }
      let landed = false;
      for (const fl of activeFloors) {
        if (fl.fallen) continue;
        const fy = FLOOR_Y[fl.tier];
        if (state.x >= fl.x1 - 12 && state.x <= fl.x2 + 12) {
          if (prevY <= fy + 6 && state.y >= fy && state.vy >= 0) {
            state.y = fy;
            state.vy = 0;
            state.grounded = true;
            landed = true;
            if (fl.loose) {
              fl.shake += dt;
              if (fl.shake > 0.65) {
                fl.fallen = true;
                audioBus.playCueChime(190);
                showBanner("The loose banco slab collapses! Leap across to stay on the upper tier.");
              }
            }
            break;
          }
        }
      }
      if (!landed && state.grounded) {
        const still = activeFloors.some((fl) => !fl.fallen && state.x >= fl.x1 - 12 && state.x <= fl.x2 + 12 && Math.abs(state.y - FLOOR_Y[fl.tier]) < 8);
        if (!still) state.grounded = false;
      }

      // Fell into pit/water -> Sundial rewind to room start
      if (state.y > H + 30) {
        state.pips = Math.max(1, state.pips - 1);
        renderPips();
        audioBus.playSundialRewind();
        state.x = 95;
        state.y = FLOOR_Y[1];
        state.vx = 0;
        state.vy = 0;
        state.grounded = true;
        showBanner("Sundial Rewind · Careful with your footing!");
      }

      // Sentry patrol & shadow alcove stealth
      if (room.sentry) {
        const s = room.sentry;
        s.x += s.dir * s.speed * dt;
        if (s.x >= s.maxX) s.dir = -1;
        if (s.x <= s.minX) s.dir = 1;
        const inShadow = state.crouching && room.arches.some((a) => a.shadow && Math.abs(state.x - a.x) < 42);
        if (!inShadow && Math.abs(state.x - s.x) < 58 && Math.abs(state.y - FLOOR_Y[s.tier]) < 24) {
          state.pips = Math.max(1, state.pips - 1);
          renderPips();
          audioBus.playSundialRewind();
          state.x = 95;
          state.y = FLOOR_Y[1];
          showBanner("Spotted by the Seal-Keeper! Hold S inside the dark shadow archway to stay unseen.");
        }
      }

      // Classic 1989 PoP screen-edge room flips!
      if (state.x >= W - 48 && state.roomIdx < ROOMS.length - 1) {
        state.roomIdx += 1;
        state.x = 72;
        state.y = FLOOR_Y[1];
        state.vx = 0;
        state.vy = 0;
        state.grounded = true;
        updateRoomSteps();
      } else if (state.x <= 44 && state.roomIdx > 0) {
        state.roomIdx -= 1;
        state.x = W - 82;
        state.y = FLOOR_Y[1];
        state.vx = 0;
        state.vy = 0;
        state.grounded = true;
        updateRoomSteps();
      } else if (state.roomIdx === 0 && state.x < 44) {
        state.x = 44;
      } else if (state.roomIdx === ROOMS.length - 1 && state.x > W - 44) {
        state.x = W - 44;
      }
    }

    // === RENDER 1989 MS-DOS ARCHITECTURAL ROOM ===
    const bg = ctx.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, room.sky[0]);
    bg.addColorStop(0.55, room.sky[1]);
    bg.addColorStop(1, room.sky[2]);
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);

    // Subtle Sudano-Sahelian brick grid on rear wall
    ctx.strokeStyle = "rgba(255,220,160,0.06)";
    ctx.lineWidth = 1;
    for (let y = 40; y < H; y += 36) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    }

    // Projecting wooden toron beams along upper masonry
    ctx.fillStyle = "#4D2E18";
    for (let x = 60; x < W; x += 96) ctx.fillRect(x, 120, 12, 12);

    // Arches
    for (const a of room.arches) drawArch(a.x, FLOOR_Y[a.tier], a.shadow);

    // Flickering MS-DOS oil wall torches
    for (const tr of room.torches) {
      const ty = FLOOR_Y[tr.tier] - 88;
      const glow = 44 + Math.sin(tSec * 14 + tr.x) * 6;
      const rg = ctx.createRadialGradient(tr.x, ty, 4, tr.x, ty, glow);
      rg.addColorStop(0, "rgba(255,220,120,0.55)");
      rg.addColorStop(1, "rgba(255,160,50,0)");
      ctx.fillStyle = rg;
      ctx.beginPath(); ctx.arc(tr.x, ty, glow, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#5C3618";
      ctx.fillRect(tr.x - 3, ty, 6, 18);
      ctx.fillStyle = "#FFE082";
      ctx.beginPath(); ctx.arc(tr.x, ty - 4, 5 + Math.sin(tSec * 18) * 1.5, 0, Math.PI * 2); ctx.fill();
    }

    // Emerald cistern water + Plural Bridge slabs
    if (room.water) {
      const wy = FLOOR_Y[room.water.tier];
      ctx.fillStyle = "#245C43";
      ctx.fillRect(room.water.x1, wy + 8, room.water.x2 - room.water.x1, 70);
      if (state.bridgeActive) {
        drawFloorSlab(room.water.x1, room.water.x2, wy, false, 0);
      }
    }

    // Floors & loose slabs
    for (const fl of room.floors) {
      if (!fl.fallen) drawFloorSlab(fl.x1, fl.x2, FLOOR_Y[fl.tier], fl.loose, fl.shake || 0);
    }

    // Rising Bògòlanfini Portcullis Gate
    if (room.portcullis) {
      const gy = FLOOR_Y[room.portcullis.tier] - 118 - room.portcullis.lift;
      ctx.fillStyle = "#C68B29";
      ctx.fillRect(room.portcullis.x - 10, gy, 20, 118);
      ctx.strokeStyle = "#19224D";
      ctx.lineWidth = 3;
      for (let py = gy + 12; py < gy + 114; py += 20) {
        ctx.beginPath(); ctx.moveTo(room.portcullis.x - 10, py); ctx.lineTo(room.portcullis.x + 10, py); ctx.stroke();
      }
    }

    // High-Fidelity Sculpted RGBA Characters (Zero Blocks!)
    if (room.npc) drawChar(sprites.mama, room.npc.x, FLOOR_Y[room.npc.tier], 132, true);
    if (room.sentry) drawChar(sprites.sentry, room.sentry.x, FLOOR_Y[room.sentry.tier], 138, room.sentry.dir < 0);
    if (room.kono) drawChar(sprites.kono, room.kono.x, room.kono.y + Math.sin(tSec * 3) * 6, 72, false);
    if (room.dusu) drawChar(sprites.dusu, room.dusu.x, FLOOR_Y[room.dusu.tier], 136, true);

    // Playable Hero: Nsan "Karato" (Idle / Run / Leap sculpted RGBA sprites)
    const heroImg = !state.grounded ? sprites.leap : Math.abs(state.vx) > 20 ? sprites.run : sprites.idle;
    const heroH = state.crouching ? 104 : 132;
    const heroAlpha = state.crouching && room.arches.some((a) => a.shadow && Math.abs(state.x - a.x) < 42) ? 0.55 : 1.0;
    drawChar(heroImg, state.x, state.y, heroH, state.facing < 0, heroAlpha);

    // Persistent live objective text + on-canvas pulsing [E] & NEXT ROOM -> cues
    objTextEl.textContent = getLiveObjective();
    const drawCuePill = (tx, ty, label) => {
      const bob = Math.sin(tSec * 5) * 4;
      ctx.save();
      ctx.font = "700 13px 'Plus Jakarta Sans', sans-serif";
      const tw = ctx.measureText(label).width + 20;
      ctx.fillStyle = "rgba(15, 20, 42, 0.9)";
      ctx.strokeStyle = "#F5CF7A";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(tx - tw / 2, ty + bob - 14, tw, 26, 13);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#FFF4D2";
      ctx.textAlign = "center";
      ctx.fillText(label, tx, ty + bob + 4);
      ctx.restore();
    };

    if (room.npc && !room.npc.spoken) drawCuePill(room.npc.x, FLOOR_Y[1] - 148, "[E] SPEAK TO MÀMA KƆRƆ");
    if (room.portcullis && !room.portcullis.open) drawCuePill(room.portcullis.x, FLOOR_Y[1] - 148, "[E] ANSWER BÙLON GATE");
    if (room.water && room.portcullis?.open && !state.bridgeActive) drawCuePill(540, FLOOR_Y[1] - 96, "[E] kaba → kabaw (-w)");
    if (room.dusu && !state.duelWon) drawCuePill(room.dusu.x, FLOOR_Y[1] - 152, "[E] PROVERBIAL DUEL");

    const canExitRight =
      (state.roomIdx === 0 && room.npc.spoken) ||
      state.roomIdx === 1 ||
      (state.roomIdx === 2 && state.bridgeActive);
    if (canExitRight) {
      drawCuePill(W - 86, FLOOR_Y[1] - 78, "NEXT ROOM →");
    }
  };
  requestAnimationFrame(loop);
}
