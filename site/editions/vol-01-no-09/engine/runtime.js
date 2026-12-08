/**
 * Pure, immutable-transition Interactive Narrative Game Runtime.
 * Layer 3 (Domain / Application): zero DOM dependencies.
 * Manages scenes, flags/stats, Knotted Memory-Cord, bounded Sundial Rewind stack,
 * morphotactic gates, proverbial duels, and an event bus.
 */

import { assertValidWorldIR } from "./ir-schema.js";
import { createDefaultRegistry } from "./plugin-registry.js";

export class RuntimeError extends Error {
  constructor(message) {
    super(message);
    this.name = "RuntimeError";
  }
}

function deepClone(value) {
  return JSON.parse(JSON.stringify(value));
}

function createInitialState(world) {
  return {
    worldId: world.id,
    schemaVersion: world.schemaVersion,
    started: false,
    sceneId: world.startSceneId,
    turn: 0,
    stats: { ...world.initialState.stats },
    flags: { ...world.initialState.flags },
    memoryCord: [],
    visitedScenes: [],
    duelState: null,
    lastFeedback: null,
    lastAudio: null,
    log: [],
    ending: false,
  };
}

function buildDuelStateForScene(scene) {
  if (!scene || !scene.duel) {
    return null;
  }
  return {
    duelId: scene.duel.id,
    roundIndex: 0,
    totalRounds: scene.duel.rounds.length,
    resolved: false,
    lastOutcome: null,
  };
}

export class GameRuntime {
  /**
   * @param {object} worldIR
   * @param {{ registry?: import("./plugin-registry.js").PluginRegistry, maxHistory?: number, maxLogEntries?: number }} [options]
   */
  constructor(worldIR, options = {}) {
    assertValidWorldIR(worldIR);
    this._world = deepClone(worldIR);
    this._sceneIndex = new Map(this._world.scenes.map((scene) => [scene.id, scene]));
    this._registry = options.registry || createDefaultRegistry();
    this._maxHistory = Number.isInteger(options.maxHistory) && options.maxHistory > 0 ? options.maxHistory : 32;
    this._maxLogEntries =
      Number.isInteger(options.maxLogEntries) && options.maxLogEntries > 0 ? options.maxLogEntries : 120;
    this._listeners = new Set();
    this._history = [];
    this._state = createInitialState(this._world);
  }

  // --- Queries (pure, zero side effects) ---

  getWorld() {
    return deepClone(this._world);
  }

  getSnapshot() {
    return deepClone({
      ...this._state,
      historyDepth: this._history.length,
    });
  }

  getCurrentScene() {
    const scene = this._sceneIndex.get(this._state.sceneId);
    return scene ? deepClone(scene) : null;
  }

  getAvailableChoices() {
    const scene = this._sceneIndex.get(this._state.sceneId);
    if (!scene || !Array.isArray(scene.choices)) {
      return [];
    }
    return scene.choices
      .filter((choice) => this._areConditionsMet(choice.conditions))
      .map((choice) => deepClone(choice));
  }

  getMemoryCord() {
    return deepClone(this._state.memoryCord);
  }

  canRewind() {
    return this._history.length > 0;
  }

  // --- Event Bus ---

  subscribe(listener) {
    if (typeof listener !== "function") {
      throw new TypeError("Event listener must be a function");
    }
    this._listeners.add(listener);
    return () => {
      this._listeners.delete(listener);
    };
  }

  // --- Commands (state transitions) ---

  start() {
    this._history = [];
    const startScene = this._requireScene(this._world.startSceneId);
    const initial = createInitialState(this._world);
    this._state = this._enterScene(
      { ...initial, started: true },
      startScene,
      { type: "start", message: `Started '${this._world.title}'` }
    );
    const snapshot = this.getSnapshot();
    this._emit({ type: "start", snapshot });
    this._emit({ type: "scene:enter", scene: deepClone(startScene), snapshot });
    return snapshot;
  }

  reset() {
    this._history = [];
    this._state = createInitialState(this._world);
    const snapshot = this.getSnapshot();
    this._emit({ type: "reset", snapshot });
    return snapshot;
  }

  choose(choiceId) {
    const scene = this._requireScene(this._state.sceneId);
    const choice = scene.choices.find((item) => item.id === choiceId);
    if (!choice) {
      throw new RuntimeError(`Choice '${choiceId}' not found in scene '${scene.id}'`);
    }
    if (!this._areConditionsMet(choice.conditions)) {
      throw new RuntimeError(`Choice '${choiceId}' conditions are not satisfied`);
    }

    this._pushHistory();
    let nextState = this._applyEffects(this._state, choice.effects);
    const targetScene = this._requireScene(choice.targetSceneId);
    nextState = {
      ...nextState,
      turn: nextState.turn + 1,
      lastFeedback: null,
      lastAudio: choice.audio || targetScene.audio || null,
    };
    this._state = this._enterScene(nextState, targetScene, {
      type: "choice",
      choiceId: choice.id,
      message: choice.label,
    });

    const snapshot = this.getSnapshot();
    this._emit({ type: "choice", choice: deepClone(choice), snapshot });
    this._emit({ type: "scene:enter", scene: deepClone(targetScene), snapshot });
    return snapshot;
  }

  submitGate(optionId) {
    const scene = this._requireScene(this._state.sceneId);
    if (!scene.gate) {
      throw new RuntimeError(`Scene '${scene.id}' does not have an active gate`);
    }
    const gate = scene.gate;
    const option = gate.options.find((opt) => opt.id === optionId);
    if (!option) {
      throw new RuntimeError(`Gate option '${optionId}' not found in gate '${gate.id}'`);
    }

    this._pushHistory();
    let nextState = this._applyEffects(this._state, option.effects);
    nextState = {
      ...nextState,
      turn: nextState.turn + 1,
      lastFeedback: {
        kind: option.correct ? "success" : "error",
        text: option.feedback || "",
        audio: option.audio || null,
      },
      lastAudio: option.audio || null,
    };

    if (option.correct) {
      const targetScene = this._requireScene(gate.successSceneId);
      this._state = this._enterScene(nextState, targetScene, {
        type: "gate:pass",
        gateId: gate.id,
        optionId: option.id,
        message: `${gate.title}: ${option.label}`,
      });
      const snapshot = this.getSnapshot();
      this._emit({ type: "gate:pass", gate: deepClone(gate), option: deepClone(option), snapshot });
      this._emit({ type: "scene:enter", scene: deepClone(targetScene), snapshot });
      return snapshot;
    }

    this._state = this._appendLog(nextState, {
      type: "gate:fail",
      gateId: gate.id,
      optionId: option.id,
      message: option.feedback || option.label,
    });
    const snapshot = this.getSnapshot();
    this._emit({ type: "gate:fail", gate: deepClone(gate), option: deepClone(option), snapshot });
    return snapshot;
  }

  submitDuelOption(optionId) {
    const scene = this._requireScene(this._state.sceneId);
    if (!scene.duel) {
      throw new RuntimeError(`Scene '${scene.id}' does not have an active duel`);
    }
    const duel = scene.duel;
    const duelState = this._state.duelState || buildDuelStateForScene(scene);
    const round = duel.rounds[duelState.roundIndex];
    if (!round) {
      throw new RuntimeError(`Duel '${duel.id}' has no active round at index ${duelState.roundIndex}`);
    }
    const option = round.options.find((opt) => opt.id === optionId);
    if (!option) {
      throw new RuntimeError(`Duel option '${optionId}' not found in round ${duelState.roundIndex}`);
    }

    this._pushHistory();
    let nextState = {
      ...this._state,
      turn: this._state.turn + 1,
      lastFeedback: {
        kind: option.correct ? "success" : "error",
        text: option.feedback || "",
        audio: round.audio || duel.audio || null,
      },
      lastAudio: round.audio || duel.audio || null,
    };

    if (!option.correct) {
      nextState = {
        ...nextState,
        duelState: { ...duelState, lastOutcome: "fail" },
      };
      this._state = this._appendLog(nextState, {
        type: "duel:round-fail",
        duelId: duel.id,
        roundIndex: duelState.roundIndex,
        message: option.feedback || option.text,
      });
      const snapshot = this.getSnapshot();
      this._emit({
        type: "duel:round-fail",
        duel: deepClone(duel),
        roundIndex: duelState.roundIndex,
        option: deepClone(option),
        snapshot,
      });
      return snapshot;
    }

    const nextRoundIndex = duelState.roundIndex + 1;
    if (nextRoundIndex < duel.rounds.length) {
      const nextRound = duel.rounds[nextRoundIndex];
      nextState = {
        ...nextState,
        duelState: {
          ...duelState,
          roundIndex: nextRoundIndex,
          lastOutcome: "pass",
        },
        lastAudio: nextRound.audio || nextState.lastAudio,
      };
      this._state = this._appendLog(nextState, {
        type: "duel:round-pass",
        duelId: duel.id,
        roundIndex: duelState.roundIndex,
        message: option.text,
      });
      const snapshot = this.getSnapshot();
      this._emit({
        type: "duel:round-pass",
        duel: deepClone(duel),
        roundIndex: duelState.roundIndex,
        option: deepClone(option),
        snapshot,
      });
      return snapshot;
    }

    // All rounds cleared — apply victory effects and transition to victorySceneId
    nextState = this._applyEffects(nextState, duel.victoryEffects);
    nextState = {
      ...nextState,
      duelState: { ...duelState, resolved: true, lastOutcome: "victory" },
    };
    const victoryScene = this._requireScene(duel.victorySceneId);
    this._state = this._enterScene(nextState, victoryScene, {
      type: "duel:victory",
      duelId: duel.id,
      message: `${duel.title}: victory`,
    });
    const snapshot = this.getSnapshot();
    this._emit({ type: "duel:victory", duel: deepClone(duel), snapshot });
    this._emit({ type: "scene:enter", scene: deepClone(victoryScene), snapshot });
    return snapshot;
  }

  rewind() {
    if (this._history.length === 0) {
      throw new RuntimeError("Sundial Rewind unavailable: history stack is empty");
    }
    this._state = this._history.pop();
    const snapshot = this.getSnapshot();
    this._emit({ type: "rewind", snapshot });
    return snapshot;
  }

  loadSnapshot(snap) {
    if (!snap || typeof snap !== "object") {
      throw new RuntimeError("Snapshot must be a non-null object");
    }
    if (snap.worldId !== this._world.id) {
      throw new RuntimeError(`Snapshot worldId '${snap.worldId}' does not match '${this._world.id}'`);
    }
    this._requireScene(snap.sceneId);
    this._history = [];
    this._state = deepClone({
      worldId: this._world.id,
      schemaVersion: this._world.schemaVersion,
      started: Boolean(snap.started),
      sceneId: snap.sceneId,
      turn: Number(snap.turn) || 0,
      stats: { ...(snap.stats || {}) },
      flags: { ...(snap.flags || {}) },
      memoryCord: Array.isArray(snap.memoryCord) ? snap.memoryCord : [],
      visitedScenes: Array.isArray(snap.visitedScenes) ? snap.visitedScenes : [snap.sceneId],
      duelState: snap.duelState || null,
      lastFeedback: snap.lastFeedback || null,
      lastAudio: snap.lastAudio || null,
      log: Array.isArray(snap.log) ? snap.log.slice(-this._maxLogEntries) : [],
      ending: Boolean(snap.ending),
    });
    const snapshot = this.getSnapshot();
    this._emit({ type: "load", snapshot });
    return snapshot;
  }

  // --- Internal Pure Helpers ---

  _requireScene(sceneId) {
    const scene = this._sceneIndex.get(sceneId);
    if (!scene) {
      throw new RuntimeError(`Unknown scene '${sceneId}'`);
    }
    return scene;
  }

  _areConditionsMet(conditions) {
    if (!Array.isArray(conditions) || conditions.length === 0) {
      return true;
    }
    return conditions.every((cond) =>
      this._registry.evaluateCondition(cond.verb, cond.args, this._state)
    );
  }

  _applyEffects(state, effects) {
    if (!Array.isArray(effects) || effects.length === 0) {
      return state;
    }
    return effects.reduce(
      (acc, eff) => this._registry.applyEffect(eff.verb, eff.args, acc, this._world),
      state
    );
  }

  _appendLog(state, entry) {
    const nextLog = [...state.log, entry];
    const bounded = nextLog.length > this._maxLogEntries
      ? nextLog.slice(nextLog.length - this._maxLogEntries)
      : nextLog;
    return { ...state, log: bounded };
  }

  _enterScene(state, scene, logEntry) {
    const visited = state.visitedScenes.includes(scene.id)
      ? state.visitedScenes
      : [...state.visitedScenes, scene.id];
    const nextState = {
      ...state,
      sceneId: scene.id,
      visitedScenes: visited,
      duelState: buildDuelStateForScene(scene),
      lastAudio: scene.audio || state.lastAudio,
      ending: Boolean(scene.ending),
    };
    return this._appendLog(nextState, logEntry);
  }

  _pushHistory() {
    this._history.push(deepClone(this._state));
    if (this._history.length > this._maxHistory) {
      this._history.shift();
    }
  }

  _emit(event) {
    for (const listener of this._listeners) {
      listener(event);
    }
  }
}
