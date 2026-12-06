// Mountable Babylon.js Stage & Static Sebeni MDF/Morphotactics Inspector (Edition No. 8)
import { createCourierRig, createElderRig, createDusuRig, createSentryRig, createKonoScout, updateCourierPose } from "./rig.js";
import { buildEd8World } from "./world.js";
import { AudioBus } from "./audio.js";
import { MemoryCord } from "./cord.js";
import { CinematicDirector } from "./cinematic.js";
import { LocomotionController } from "./locomotion.js";
import { ProverbialDuel } from "./duel.js";

export async function mountMandeKaratoStage(container, options = {}) {
  const dataRoot = options.dataRoot || "../../data";
  const fullscreen = Boolean(options.fullscreen);

  container.innerHTML = `
    <div class="mk-stage-shell ${fullscreen ? "mk-fullscreen" : ""}">
      <canvas class="mk-canvas"></canvas>
      <div class="mk-lb mk-lb-top"></div>
      <div class="mk-lb mk-lb-bot"></div>
      <div class="mk-cin-caption"></div>
      <button class="mk-cin-skip" type="button">Skip Cinematic</button>
      <div class="mk-hud-top">
        <div class="mk-pill"><b>Mande Karato</b> · Ed. 8 (<code>bam</code> · 3D Skeletal · Djelia Demo)</div>
        <button class="mk-cord-btn" type="button" disabled title="Unlocks after clearing the first bùlon gate">Knotted Cord · Locked (First Bùlon)</button>
      </div>
      <div class="mk-banner"></div>
      <div class="mk-controls-hint"><b>A/D</b> Run · <b>Shift</b> Step · <b>W/Space</b> Leap · <b>S</b> Shadow · <b>E</b> Interact · <b>R</b> Rewind</div>
      <div class="mk-touch-bar">
        <button class="mk-touch-btn" data-t="left" type="button">&larr;</button>
        <button class="mk-touch-btn" data-t="right" type="button">&rarr;</button>
        <button class="mk-touch-btn" data-t="jump" type="button">Leap</button>
        <button class="mk-touch-btn" data-t="crouch" type="button">Hide</button>
        <button class="mk-touch-btn" data-t="act" type="button">E</button>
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

  const shell = container.querySelector(".mk-stage-shell");
  const bannerEl = shell.querySelector(".mk-banner");
  if (typeof BABYLON === "undefined") {
    bannerEl.textContent = "Babylon.js script unavailable offline — load with network or local babylon.js bundle.";
    bannerEl.classList.add("show");
    return;
  }

  const [room, lessonGraph, cinBundle] = await Promise.all([
    fetch(`${dataRoot}/ed8_karato_rooms.json`).then((r) => r.json()),
    fetch(`${dataRoot}/ed8_karato_lesson_graph.json`).then((r) => r.json()),
    fetch(`${dataRoot}/ed8_karato_cinematics.json`).then((r) => r.json()),
  ]);

  const canvas = shell.querySelector(".mk-canvas");
  const engine = new BABYLON.Engine(canvas, true, { preserveDrawingBuffer: true, stencil: true });
  const scene = new BABYLON.Scene(engine);

  const orthoCam = new BABYLON.FreeCamera("orthoCam", new BABYLON.Vector3(4, 3.0, -14), scene);
  orthoCam.mode = BABYLON.Camera.ORTHOGRAPHIC_CAMERA;
  const updateOrtho = () => {
    const aspect = engine.getRenderWidth() / Math.max(1, engine.getRenderHeight());
    const halfH = 4.6;
    orthoCam.orthoTop = halfH;
    orthoCam.orthoBottom = -halfH;
    orthoCam.orthoLeft = -halfH * aspect;
    orthoCam.orthoRight = halfH * aspect;
  };
  updateOrtho();
  scene.activeCamera = orthoCam;

  const cinCam = new BABYLON.FreeCamera("cinCam", new BABYLON.Vector3(16.5, 4.2, -10.5), scene);
  cinCam.minZ = 0.2;

  const world = buildEd8World(scene, room);
  const courier = createCourierRig(scene, "nsan", world.shadowGen);
  const elder = createElderRig(scene, 19.0, 1.5, world.shadowGen);
  const dusu = createDusuRig(scene, room.duelArena.x + 1.5, room.duelArena.y, world.shadowGen);
  const sentries = room.patrols.map((p) => createSentryRig(scene, p, world.shadowGen));
  const kono = createKonoScout(scene, 33.4, -0.4);

  const audioBus = new AudioBus();
  const cord = new MemoryCord(shell, lessonGraph, audioBus);

  let bannerTimer = null;
  const showBanner = (text, ms = 3600) => {
    bannerEl.textContent = text;
    bannerEl.classList.add("show");
    clearTimeout(bannerTimer);
    bannerTimer = setTimeout(() => bannerEl.classList.remove("show"), ms);
  };

  const controller = new LocomotionController(courier, room, audioBus, showBanner);
  const director = new CinematicDirector(shell, scene, orthoCam, cinCam, audioBus, lessonGraph);

  const modalEls = {
    modal: shell.querySelector(".mk-modal"),
    title: shell.querySelector(".mk-modal-title"),
    prompt: shell.querySelector(".mk-modal-prompt"),
    choices: shell.querySelector(".mk-modal-choices"),
    feedback: shell.querySelector(".mk-modal-fb"),
  };
  let modalOpen = false;
  shell.querySelector(".mk-modal-close").addEventListener("click", () => {
    modalEls.modal.classList.remove("open");
    modalOpen = false;
  });

  const duel = new ProverbialDuel(modalEls, audioBus, dusu, showBanner);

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
          setTimeout(() => {
            modalEls.modal.classList.remove("open");
            modalOpen = false;
            onSuccess();
          }, 850);
        }
      });
      modalEls.choices.appendChild(btn);
    }
    modalEls.modal.classList.add("open");
  };

  const triggerInteract = () => {
    if (director.active || duel.active) return;
    if (!controller.gateOpen && Math.abs(controller.x - room.blonGate.x) < 2.2 && controller.y < 0) {
      openChoiceGate("Bùlon Gate — Call & Answer", room.blonGate.utteranceId, () => {
        controller.gateOpen = true;
        world.gateBar.position.y += 3.1;
        cord.unlockAfterFirstBlon();
        showBanner("Bùlon Gate Opened · Knotted Memory-Cord Unlocked!", 4500);
      });
    } else if (controller.gateOpen && !controller.bridgeActive && Math.abs(controller.x - room.pluralBridge.x1) < 2.2 && controller.y < 0) {
      controller.bridgeActive = true;
      world.bridgeStones.forEach((s) => (s.isVisible = true));
      const pNode = lessonGraph.nodes.find((n) => n.id === room.pluralBridge.utteranceId);
      cord.recordExposure(pNode.id);
      audioBus.playVoiceStem(pNode.audio, 440);
      showBanner("kaba + -w → kabaw! Plural Bridge forged across the cistern.", 4200);
    } else if (!controller.partsGateOpen && Math.abs(controller.x - room.partsGate.x) < 2.2 && controller.y < 0) {
      openChoiceGate("Gates of Parts — Sebeni Morphotactics", room.partsGate.utteranceId, () => {
        controller.partsGateOpen = true;
        world.partsGateBar.position.y += 3.1;
        showBanner("Grand Marché Vault Opened — Dusu awaits ahead!", 4200);
      });
    } else if (!duel.completed && Math.abs(controller.x - room.duelArena.x) < 2.6 && controller.y < 0) {
      const dNode = lessonGraph.nodes.find((n) => n.id === room.duelArena.utteranceId);
      duel.start(dNode, () => cord.recordExposure(dNode.id));
    }
  };

  window.addEventListener("keydown", (e) => {
    if (e.code === "KeyE") triggerInteract();
  });

  // Mobile touch bindings
  shell.querySelectorAll(".mk-touch-btn").forEach((btn) => {
    const key = btn.dataset.t;
    const setVal = (v) => {
      if (key === "act") {
        if (v) triggerInteract();
      } else {
        controller.touch[key] = v;
      }
    };
    btn.addEventListener("pointerdown", () => { audioBus.startAmbientKora(); setVal(true); });
    btn.addEventListener("pointerup", () => setVal(false));
    btn.addEventListener("pointerleave", () => setVal(false));
  });

  const wakeAudio = () => audioBus.startAmbientKora();
  window.addEventListener("keydown", wakeAudio, { once: true });
  shell.addEventListener("pointerdown", wakeAudio, { once: true });

  const firedTriggers = new Set();
  let completed = false;
  let accum = 0;
  const FIXED_DT = 1 / 60;

  showBanner("Act 1 · Dawn at Niaréla — Vault the rooftops toward Màma Kɔrɔ's courtyard.", 4500);

  scene.registerBeforeRender(() => {
    const rawDt = Math.min(0.05, engine.getDeltaTime() / 1000);
    accum += rawDt;
    while (accum >= FIXED_DT) {
      accum -= FIXED_DT;
      if (director.active) {
        director.update(FIXED_DT);
        updateCourierPose(courier, "RECEIVE_CORD", FIXED_DT);
      } else {
        controller.step(FIXED_DT, modalOpen || duel.active);
        updateCourierPose(courier, duel.active ? "DUEL_STANCE" : controller.state, FIXED_DT);

        for (const s of sentries) {
          s.x += s.dir * s.patrol.speed * FIXED_DT;
          if (s.x >= s.patrol.xMax) s.dir = -1;
          if (s.x <= s.patrol.xMin) s.dir = 1;
          s.root.position.x = s.x;
          s.root.scaling.x = s.dir;
          const dx = controller.x - s.x;
          if (dx * s.dir > 0.2 && Math.abs(dx) < s.patrol.coneRange && Math.abs(controller.y - s.patrol.y) < 0.9 && !controller.isHiddenInShadow() && !controller.rewinding) {
            controller.triggerRewind("Spotted by Seal-Keeper Lantern · Hide in Alcove (S)");
          }
        }

        for (const tr of room.triggers) {
          if (firedTriggers.has(tr.id)) continue;
          if (Math.abs(controller.x - tr.x) < 1.1 && Math.abs(controller.y - tr.y) < 1.0) {
            firedTriggers.add(tr.id);
            if (tr.utteranceId) {
              const node = lessonGraph.nodes.find((n) => n.id === tr.utteranceId);
              cord.recordExposure(node.id);
              audioBus.playVoiceStem(node.audio, 392);
              showBanner(`« ${node.bamanankan} »`, 3200);
            } else if (tr.cinematicId) {
              const cNode = lessonGraph.nodes.find((n) => n.id === "bam-ch1-02-clause1");
              cord.recordExposure(cNode.id);
              director.play(cinBundle.cinematics[tr.cinematicId], { courier, elder }, () => {
                showBanner("Step onto the indigo dye-pit hatch to enter subterranean Niaréla.", 4000);
              });
            } else if (tr.dropTo) {
              controller.teleport(tr.dropTo.x, tr.dropTo.y);
              showBanner("Subterranean Niaréla · Hold S in the dark alcove to slip past the sentry.", 4600);
            }
          }
        }

        if (!controller.gateOpen && Math.abs(controller.x - room.blonGate.x) < 1.8 && controller.y < 0) {
          bannerEl.textContent = "Press E — Answer the Bùlon Gate-Keeper in Bamanankan";
          bannerEl.classList.add("show");
        } else if (controller.gateOpen && !controller.bridgeActive && Math.abs(controller.x - room.pluralBridge.x1) < 1.6 && controller.y < 0) {
          bannerEl.textContent = "Press E — Invoke Plural Suffix (-w): kaba → kabaw";
          bannerEl.classList.add("show");
        } else if (!controller.partsGateOpen && Math.abs(controller.x - room.partsGate.x) < 1.8 && controller.y < 0) {
          bannerEl.textContent = "Press E — Assemble Gates of Parts (kára + -tɔ)";
          bannerEl.classList.add("show");
        } else if (!duel.completed && Math.abs(controller.x - room.duelArena.x) < 2.2 && controller.y < 0) {
          bannerEl.textContent = "Press E — Face Dusu in a 3-Beat Proverbial Duel";
          bannerEl.classList.add("show");
        } else if (!completed && Math.abs(controller.x - room.goalBlon.x) < 1.5 && controller.y < 0) {
          completed = true;
          audioBus.playCueChime(659.25);
          showBanner("Edition No. 8 Demo Complete! Open the Knotted Cord (top-right) to review your Sebeni morphemes.", 9000);
        }

        const targetX = controller.x + controller.rig.facing * 1.6;
        const targetY = controller.y + 1.4;
        orthoCam.position.x += (targetX - orthoCam.position.x) * 0.08;
        orthoCam.position.y += (targetY - orthoCam.position.y) * 0.08;
        orthoCam.setTarget(new BABYLON.Vector3(orthoCam.position.x, orthoCam.position.y, 0));
      }
      kono.position.y = -0.4 + Math.sin(performance.now() * 0.003) * 0.08;
    }
  });

  engine.runRenderLoop(() => scene.render());
  window.addEventListener("resize", () => {
    engine.resize();
    updateOrtho();
  });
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
