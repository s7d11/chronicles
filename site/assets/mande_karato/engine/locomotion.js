// 60 Hz Deterministic Prince-of-Persia Locomotion FSM + 3s Sundial Rewind Ring Buffer

const GRAVITY = -22.0;
const MAX_HISTORY = 180;

export class LocomotionController {
  constructor(rig, room, audioBus, onBanner) {
    this.rig = rig;
    this.room = room;
    this.audioBus = audioBus;
    this.onBanner = onBanner;

    this.x = room.spawn.x;
    this.y = room.spawn.y;
    this.vx = 0;
    this.vy = 0;
    this.grounded = true;
    this.state = "IDLE";
    this.gateOpen = false;
    this.partsGateOpen = false;
    this.bridgeActive = false;

    this.history = [];
    this.rewinding = false;
    this.keys = {};
    this.touch = { left: false, right: false, jump: false, crouch: false };

    window.addEventListener("keydown", (e) => {
      this.keys[e.code] = true;
      if (e.code === "KeyR" && !this.rewinding) this.triggerRewind("Sundial Rewind");
    });
    window.addEventListener("keyup", (e) => {
      this.keys[e.code] = false;
    });
  }

  teleport(x, y) {
    this.x = x;
    this.y = y;
    this.vx = 0;
    this.vy = 0;
    this.grounded = true;
    this.history = [];
  }

  triggerRewind(reason = "Sundial Rewind") {
    if (this.history.length < 15) return;
    this.rewinding = true;
    this.state = "REWIND";
    this.audioBus.playSundialRewind();
    this.onBanner(reason + " · Stepping back…");
  }

  getActivePlatforms() {
    const list = [...this.room.platforms];
    if (this.bridgeActive) {
      list.push({
        id: "bridge-kabaw-solid",
        x1: this.room.pluralBridge.x1,
        x2: this.room.pluralBridge.x2,
        y: this.room.pluralBridge.y,
      });
    }
    return list;
  }

  isHiddenInShadow() {
    if (this.state !== "CROUCH_SHADOW") return false;
    return this.room.shadowAlcoves.some(
      (a) => Math.abs(this.x - a.x) <= a.width * 0.55 && Math.abs(this.y - a.y) < 0.6
    );
  }

  step(dt, paused) {
    if (paused) return;

    if (this.rewinding) {
      for (let i = 0; i < 4 && this.history.length > 1; i++) this.history.pop();
      const snap = this.history[this.history.length - 1];
      if (snap) {
        this.x = snap.x;
        this.y = snap.y;
        this.rig.facing = snap.facing;
      }
      if (this.history.length <= 2) {
        this.rewinding = false;
        this.vx = 0;
        this.vy = 0;
        this.grounded = true;
        this.state = "IDLE";
      }
      this.rig.root.position.set(this.x, this.y, 0);
      return;
    }

    const left = this.keys["KeyA"] || this.keys["ArrowLeft"] || this.touch.left;
    const right = this.keys["KeyD"] || this.keys["ArrowRight"] || this.touch.right;
    const careful = this.keys["ShiftLeft"] || this.keys["ShiftRight"];
    const crouch = this.keys["KeyS"] || this.keys["ArrowDown"] || this.touch.crouch;
    const jump = this.keys["KeyW"] || this.keys["Space"] || this.keys["ArrowUp"] || this.touch.jump;

    const moveDir = (right ? 1 : 0) - (left ? 1 : 0);
    if (moveDir !== 0) this.rig.facing = moveDir;

    if (this.grounded) {
      if (crouch && moveDir === 0) {
        this.vx = 0;
        this.state = "CROUCH_SHADOW";
      } else if (moveDir !== 0) {
        this.vx = moveDir * (careful ? 2.1 : 4.8);
        this.state = careful ? "CAREFUL_STEP" : "RUN";
      } else {
        this.vx = 0;
        this.state = "IDLE";
      }

      if (jump) {
        this.vy = 9.2;
        this.vx = moveDir !== 0 ? moveDir * 5.4 : this.rig.facing * 2.2;
        this.grounded = false;
        this.state = "LEAP";
      }
    } else {
      this.state = "LEAP";
      for (const tp of this.room.toronPoles) {
        if (Math.hypot(this.x - tp.x, this.y + 1.2 - tp.y) < 0.85 && this.vy < 1.5) {
          this.vy = 8.4;
          this.vx = this.rig.facing * 4.9;
        }
      }
    }

    const prevY = this.y;
    this.vy += GRAVITY * dt;
    this.x += this.vx * dt;
    this.y += this.vy * dt;

    if (!this.gateOpen && this.y < 0.0 && this.x > this.room.blonGate.x - 0.55) {
      this.x = this.room.blonGate.x - 0.55;
      this.vx = 0;
    }
    if (!this.partsGateOpen && this.y < 0.0 && this.x > this.room.partsGate.x - 0.55) {
      this.x = this.room.partsGate.x - 0.55;
      this.vx = 0;
    }
    if (this.x < 0.4) this.x = 0.4;

    let landed = false;
    for (const p of this.getActivePlatforms()) {
      if (this.x >= p.x1 - 0.15 && this.x <= p.x2 + 0.15) {
        if (prevY >= p.y - 0.08 && this.y <= p.y && this.vy <= 0) {
          this.y = p.y;
          this.vy = 0;
          this.grounded = true;
          landed = true;
          break;
        }
      }
    }
    if (!landed && this.grounded) {
      const stillOn = this.getActivePlatforms().some(
        (p) => this.x >= p.x1 - 0.15 && this.x <= p.x2 + 0.15 && Math.abs(this.y - p.y) < 0.12
      );
      if (!stillOn) this.grounded = false;
    }

    if (this.y < -6.2) {
      this.triggerRewind("Missed Leap · Sundial Rewind");
      return;
    }

    if (this.grounded) {
      this.history.push({ x: this.x, y: this.y, facing: this.rig.facing });
      if (this.history.length > MAX_HISTORY) this.history.shift();
    }

    this.rig.root.position.set(this.x, this.y, 0);
  }
}
