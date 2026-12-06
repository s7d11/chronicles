// Embedded In-Engine 3D CinematicDirector (Orthographic <-> Perspective Handoff)

export class CinematicDirector {
  constructor(rootEl, scene, orthoCamera, cinCamera, audioBus, lessonGraph) {
    this.scene = scene;
    this.orthoCamera = orthoCamera;
    this.cinCamera = cinCamera;
    this.audioBus = audioBus;
    this.lessonGraph = lessonGraph;

    this.active = false;
    this.manifest = null;
    this.elapsed = 0;
    this.firedTracks = new Set();
    this.onComplete = null;
    this.actors = null;

    this.topBar = rootEl.querySelector(".mk-lb-top");
    this.botBar = rootEl.querySelector(".mk-lb-bot");
    this.captionEl = rootEl.querySelector(".mk-cin-caption");
    this.skipBtn = rootEl.querySelector(".mk-cin-skip");

    this.skipBtn.addEventListener("click", () => this.finish());
  }

  play(manifest, actors, onComplete) {
    if (this.active || !manifest) return;
    this.active = true;
    this.manifest = manifest;
    this.actors = actors;
    this.elapsed = 0;
    this.firedTracks.clear();
    this.onComplete = onComplete;

    this.scene.activeCamera = this.cinCamera;
    this.topBar.classList.add("show");
    this.botBar.classList.add("show");
    this.skipBtn.classList.add("show");
    this.captionEl.classList.add("show");
    this.captionEl.textContent = "";
  }

  update(dt) {
    if (!this.active || !this.manifest) return;
    this.elapsed += dt;

    const shots = this.manifest.shots;
    let shotIdx = 0;
    for (let i = 0; i < shots.length; i++) {
      if (this.elapsed >= shots[i].t) shotIdx = i;
    }
    const shot = shots[shotIdx];
    const nextT = shots[shotIdx + 1] ? shots[shotIdx + 1].t : this.manifest.durationSec;
    const alpha = Math.min(1, Math.max(0, (this.elapsed - shot.t) / Math.max(0.01, nextT - shot.t)));
    const ease = alpha * alpha * (3 - 2 * alpha);

    this.cinCamera.fov = (shot.fovDeg * Math.PI) / 180;
    this.cinCamera.position.set(
      shot.from[0] + (shot.to[0] - shot.from[0]) * ease,
      shot.from[1] + (shot.to[1] - shot.from[1]) * ease,
      shot.from[2] + (shot.to[2] - shot.from[2]) * ease
    );
    this.cinCamera.setTarget(new BABYLON.Vector3(shot.lookAt[0], shot.lookAt[1], shot.lookAt[2]));

    for (let i = 0; i < this.manifest.tracks.length; i++) {
      const tr = this.manifest.tracks[i];
      if (!this.firedTracks.has(i) && this.elapsed >= tr.t) {
        this.firedTracks.add(i);
        if (tr.caption) this.captionEl.textContent = tr.caption;
        if (tr.utteranceId) {
          const node = this.lessonGraph.nodes.find((n) => n.id === tr.utteranceId);
          this.audioBus.playVoiceStem(node?.audio, 349.23);
        }
        if (tr.rig === "mama_koro" && this.actors?.elder) {
          this.actors.elder.armOffer.rotation.z = -0.35;
        }
        if (tr.rig === "nsan" && this.actors?.courier) {
          this.actors.courier.beltCord.isVisible = true;
          if (this.actors.elder) this.actors.elder.heldCord.isVisible = false;
        }
      }
    }

    if (this.elapsed >= this.manifest.durationSec) this.finish();
  }

  finish() {
    if (!this.active) return;
    this.active = false;
    this.scene.activeCamera = this.orthoCamera;
    this.topBar.classList.remove("show");
    this.botBar.classList.remove("show");
    this.skipBtn.classList.remove("show");
    this.captionEl.classList.remove("show");
    if (this.actors?.courier) this.actors.courier.beltCord.isVisible = true;
    if (this.actors?.elder) this.actors.elder.heldCord.isVisible = false;
    const cb = this.onComplete;
    this.onComplete = null;
    if (cb) cb();
  }
}
