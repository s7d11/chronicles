// Mande Karato — Act 1 Vertical Slice (Babylon.js + Sebeni + Djelia + Embedded Cinematics)
import { createCourierRig, createElderRig, createSentryRig, createKonoScout, updateCourierPose } from "./rig.js";
import { buildAct1World } from "./world.js";
import { AudioBus } from "./audio.js";
import { MemoryCord } from "./cord.js";
import { CinematicDirector } from "./cinematic.js";
import { LocomotionController } from "./locomotion.js";

async function boot() {
  const [room, lessonGraph, cinManifest] = await Promise.all([
    fetch("data/room_manifest.json").then((r) => r.json()),
    fetch("data/lesson_graph.json").then((r) => r.json()),
    fetch("data/cinematic_manifest.json").then((r) => r.json()),
  ]);

  const canvas = document.getElementById("renderCanvas");
  const engine = new BABYLON.Engine(canvas, true, { preserveDrawingBuffer: true, stencil: true });
  const scene = new BABYLON.Scene(engine);

  // Side-on 2.5D Orthographic Gameplay Camera
  const orthoCam = new BABYLON.FreeCamera("orthoCam", new BABYLON.Vector3(4, 3.0, -14), scene);
  orthoCam.mode = BABYLON.Camera.ORTHOGRAPHIC_CAMERA;
  const updateOrthoBounds = () => {
    const aspect = engine.getRenderWidth() / Math.max(1, engine.getRenderHeight());
    const halfH = 4.6;
    orthoCam.orthoTop = halfH;
    orthoCam.orthoBottom = -halfH;
    orthoCam.orthoLeft = -halfH * aspect;
    orthoCam.orthoRight = halfH * aspect;
  };
  updateOrthoBounds();
  scene.activeCamera = orthoCam;

  // Embedded Perspective Cinematic Camera
  const cinCam = new BABYLON.FreeCamera("cinCam", new BABYLON.Vector3(16.5, 4.2, -10.5), scene);
  cinCam.minZ = 0.2;

  const world = buildAct1World(scene, room);
  const courier = createCourierRig(scene, "nsan");
  const elder = createElderRig(scene, 19.0, 1.5);
  const sentries = room.patrols.map((p) => createSentryRig(scene, p));
  const kono = createKonoScout(scene, 33.4, -0.4);

  const audioBus = new AudioBus();
  const cord = new MemoryCord(lessonGraph, audioBus);
  const bannerEl = document.getElementById("diegeticBanner");
  let bannerTimer = null;
  const showBanner = (text, ms = 3600) => {
    bannerEl.textContent = text;
    bannerEl.classList.add("show");
    clearTimeout(bannerTimer);
    bannerTimer = setTimeout(() => bannerEl.classList.remove("show"), ms);
  };

  const controller = new LocomotionController(courier, room, audioBus, showBanner);
  const director = new CinematicDirector(scene, orthoCam, cinCam, audioBus, lessonGraph);

  // Interactive Bùlon Call-and-Answer Modal
  const gatePanel = document.getElementById("gatePanel");
  const gatePrompt = document.getElementById("gatePrompt");
  const gateChoices = document.getElementById("gateChoices");
  const gateFeedback = document.getElementById("gateFeedback");
  let gateModalOpen = false;

  const openBlonGate = () => {
    if (gateModalOpen || controller.gateOpen) return;
    gateModalOpen = true;
    const node = lessonGraph.nodes.find((n) => n.id === room.blonGate.utteranceId);
    gatePrompt.textContent = node.promptBamanankan;
    gateFeedback.textContent = "";
    gateChoices.innerHTML = "";
    audioBus.playVoiceStem(node.audio, 349.23);

    for (const ch of node.choices) {
      const btn = document.createElement("button");
      btn.className = "choice-btn";
      btn.textContent = ch.bamanankan;
      btn.addEventListener("click", () => {
        audioBus.playVoiceStem(ch.audio, ch.correct ? 523.25 : 220);
        gateFeedback.textContent = ch.feedback;
        if (ch.correct) {
          controller.gateOpen = true;
          world.gateBar.position.y += 3.1;
          cord.recordExposure(node.id);
          cord.unlockAfterFirstBlon();
          setTimeout(() => {
            gatePanel.classList.remove("open");
            gateModalOpen = false;
            showBanner("Bùlon Gate Opened · Knotted Memory-Cord Unlocked!", 4500);
          }, 900);
        }
      });
      gateChoices.appendChild(btn);
    }
    gatePanel.classList.add("open");
  };

  document.getElementById("gateClose").addEventListener("click", () => {
    gatePanel.classList.remove("open");
    gateModalOpen = false;
  });

  // Start ambient kora on first user gesture
  const wakeAudio = () => audioBus.startAmbientKora();
  window.addEventListener("keydown", wakeAudio, { once: true });
  window.addEventListener("pointerdown", wakeAudio, { once: true });

  // Action key E: interact with Bùlon Gate or Plural Bridge (-w)
  window.addEventListener("keydown", (e) => {
    if (e.code !== "KeyE" || director.active) return;
    if (Math.abs(controller.x - room.blonGate.x) < 2.2 && Math.abs(controller.y - room.blonGate.y) < 1.2) {
      openBlonGate();
    } else if (
      controller.gateOpen &&
      !controller.bridgeActive &&
      Math.abs(controller.x - room.pluralBridge.x1) < 2.2 &&
      Math.abs(controller.y - room.pluralBridge.y) < 1.2
    ) {
      controller.bridgeActive = true;
      world.bridgeStones.forEach((s) => (s.isVisible = true));
      const pNode = lessonGraph.nodes.find((n) => n.id === room.pluralBridge.utteranceId);
      cord.recordExposure(pNode.id);
      audioBus.playVoiceStem(pNode.audio, 440);
      showBanner("kaba + -w → kabaw! Plural Bridge forged across the cistern.", 4200);
    }
  });

  const firedTriggers = new Set();
  let sliceCompleted = false;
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
        controller.step(FIXED_DT, gateModalOpen);
        updateCourierPose(courier, controller.state, FIXED_DT);

        // Update Seal-Keeper Sentry Patrols & Stealth Cone Detection
        for (const s of sentries) {
          s.x += s.dir * s.patrol.speed * FIXED_DT;
          if (s.x >= s.patrol.xMax) s.dir = -1;
          if (s.x <= s.patrol.xMin) s.dir = 1;
          s.root.position.x = s.x;
          s.root.scaling.x = s.dir;

          const dx = controller.x - s.x;
          const inFront = dx * s.dir > 0.2 && Math.abs(dx) < s.patrol.coneRange;
          const sameLevel = Math.abs(controller.y - s.patrol.y) < 0.9;
          if (inFront && sameLevel && !controller.isHiddenInShadow() && !controller.rewinding) {
            controller.triggerRewind("Spotted by Seal-Keeper Lantern · Hide in Shadow Alcove (S)");
          }
        }

        // Story Triggers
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
              director.play(cinManifest, { courier, elder }, () => {
                showBanner("Step onto the indigo dye-pit hatch to descend into the underground.", 4000);
              });
            } else if (tr.dropTo) {
              controller.teleport(tr.dropTo.x, tr.dropTo.y);
              showBanner("Subterranean Niaréla · Hold S in the dark alcove to slip past the sentry.", 4600);
            }
          }
        }

        // Context prompts near Bùlon Gate / Plural Bridge / Goal
        if (!controller.gateOpen && Math.abs(controller.x - room.blonGate.x) < 1.8 && controller.y < 0) {
          bannerEl.textContent = "Press E — Answer the Bùlon Gate-Keeper in Bamanankan";
          bannerEl.classList.add("show");
        } else if (controller.gateOpen && !controller.bridgeActive && Math.abs(controller.x - room.pluralBridge.x1) < 1.6 && controller.y < 0) {
          bannerEl.textContent = "Press E — Invoke Plural Suffix (-w): kaba → kabaw";
          bannerEl.classList.add("show");
        } else if (!sliceCompleted && Math.abs(controller.x - room.goalBlon.x) < 1.4 && controller.y < 0) {
          sliceCompleted = true;
          audioBus.playCueChime(659.25);
          showBanner("Act 1 Vertical Slice Complete! Open the Knotted Cord (top-right) to inspect your Sebeni morphemes.", 9000);
        }

        // Smooth orthographic follow camera
        const targetX = controller.x + controller.rig.facing * 1.6;
        const targetY = controller.y + 1.4;
        orthoCam.position.x += (targetX - orthoCam.position.x) * 0.08;
        orthoCam.position.y += (targetY - orthoCam.position.y) * 0.08;
        orthoCam.setTarget(new BABYLON.Vector3(orthoCam.position.x, orthoCam.position.y, 0));
      }

      // Subtle bob for Kɔnɔ kestrel scout
      kono.position.y = -0.4 + Math.sin(performance.now() * 0.003) * 0.08;
    }
  });

  engine.runRenderLoop(() => scene.render());
  window.addEventListener("resize", () => {
    engine.resize();
    updateOrthoBounds();
  });
}

boot().catch((err) => {
  console.error(err);
  const el = document.getElementById("diegeticBanner");
  if (el) {
    el.textContent = "Failed to boot Babylon.js vertical slice: " + err.message;
    el.classList.add("show");
  }
});
