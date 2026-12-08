/**
 * Extensibility Plugin Registry (Domain / Application boundary — zero DOM dependencies).
 * Supports registering MALI13 language packs, condition verbs, effect verbs,
 * compiler backends, and stage renderers without modifying core runtime logic.
 */

export const BAM_LANGUAGE_PACK = Object.freeze({
  code: "bam",
  name: "Bamanankan (Bambara)",
  orthography: "DNAFLA",
  ui: Object.freeze({
    rewind: "Tile-kɔsegin (Sundial Rewind)",
    memoryCord: "Hákili-juru (Memory-Cord)",
    glossToggle: "Bayɛlɛma (Glosses)",
    audioPlay: "Lamɛn (Listen)",
    slowAudio: "Dɔɔnin-dɔɔnin (0.78×)",
    gateSubmit: "Jabi (Answer)",
    duelTitle: "Ntalen Kɛlɛ (Proverbial Duel)",
    endingBadge: "Dafalen (Complete)",
    choicesHeading: "Sugandiliw (Choices)",
  }),
  keywords: Object.freeze({
    world: ["DUNIYA", "WORLD"],
    lang: ["Kan", "Lang"],
    start: ["Daminɛ", "Start"],
    subtitle: ["Sɛbɛn", "Subtitle"],
    assetBase: ["Fɛn-yɔrɔ", "AssetBase"],
    stats: ["Jate", "Stats"],
    flags: ["Taamasyɛn", "Flags"],
    characters: ["MƆGƆW", "CHARACTERS"],
    scene: ["YƆRƆ", "SCENE"],
    gate: ["DA", "GATE"],
    duel: ["KƐLƐ", "DUEL"],
    district: ["sigiyɔrɔ", "district"],
    speaker: ["mɔgɔ", "speaker"],
    audio: ["kan", "audio"],
    palette: ["kɔlɔ", "palette"],
    morph: ["sebeni", "morph"],
    condition: ["ni", "if"],
    effect: ["kɛ", "do"],
    feedback: ["fb", "feedback"],
  }),
  morphRules: Object.freeze({
    pluralSuffix: "-w",
    participleSuffix: "-tɔ",
    orthographyChars: Object.freeze(["ɛ", "ɔ", "ɲ", "ŋ"]),
  }),
});

function requireNonEmptyString(value, label) {
  if (typeof value !== "string" || value.trim().length === 0) {
    throw new TypeError(`${label} must be a non-empty string`);
  }
}

export class PluginRegistry {
  constructor() {
    this._languagePacks = new Map();
    this._conditions = new Map();
    this._effects = new Map();
    this._compilers = new Map();
    this._renderers = new Map();
  }

  registerLanguagePack(pack) {
    if (!pack || typeof pack !== "object") {
      throw new TypeError("Language pack must be an object");
    }
    requireNonEmptyString(pack.code, "pack.code");
    requireNonEmptyString(pack.name, "pack.name");
    this._languagePacks.set(pack.code.toLowerCase(), Object.freeze({ ...pack, code: pack.code.toLowerCase() }));
    return this;
  }

  getLanguagePack(code) {
    requireNonEmptyString(code, "language code");
    return this._languagePacks.get(code.toLowerCase()) || null;
  }

  listLanguagePacks() {
    return Array.from(this._languagePacks.values());
  }

  registerCondition(verb, predicateFn) {
    requireNonEmptyString(verb, "condition verb");
    if (typeof predicateFn !== "function") {
      throw new TypeError(`Condition handler for '${verb}' must be a function`);
    }
    this._conditions.set(verb, predicateFn);
    return this;
  }

  evaluateCondition(verb, args, state) {
    const handler = this._conditions.get(verb);
    if (!handler) {
      throw new Error(`Unknown condition verb '${verb}'`);
    }
    const callArgs = Array.isArray(args) ? args : args && typeof args === "object" ? [args] : [];
    return Boolean(handler(state, ...callArgs));
  }

  registerEffect(verb, reducerFn) {
    requireNonEmptyString(verb, "effect verb");
    if (typeof reducerFn !== "function") {
      throw new TypeError(`Effect handler for '${verb}' must be a function`);
    }
    this._effects.set(verb, reducerFn);
    return this;
  }

  applyEffect(verb, args, state, world) {
    const handler = this._effects.get(verb);
    if (!handler) {
      throw new Error(`Unknown effect verb '${verb}'`);
    }
    const callArgs = Array.isArray(args) ? args : args && typeof args === "object" ? [args] : [];
    return handler(state, ...callArgs, world);
  }

  registerCompiler(name, compiler) {
    requireNonEmptyString(name, "compiler name");
    if (!compiler || typeof compiler.compile !== "function") {
      throw new TypeError(`Compiler '${name}' must expose a compile(source, opts) method`);
    }
    this._compilers.set(name, compiler);
    return this;
  }

  getCompiler(name) {
    requireNonEmptyString(name, "compiler name");
    return this._compilers.get(name) || null;
  }

  listCompilers() {
    return Array.from(this._compilers.keys());
  }

  registerRenderer(name, rendererFactory) {
    requireNonEmptyString(name, "renderer name");
    if (typeof rendererFactory !== "function" && (!rendererFactory || typeof rendererFactory.mount !== "function")) {
      throw new TypeError(`Renderer '${name}' must be a factory function or mountable renderer object`);
    }
    this._renderers.set(name, rendererFactory);
    return this;
  }

  getRenderer(name) {
    requireNonEmptyString(name, "renderer name");
    return this._renderers.get(name) || null;
  }

  listRenderers() {
    return Array.from(this._renderers.keys());
  }
}

function parseBoolArg(raw, fallback = true) {
  if (typeof raw === "boolean") {
    return raw;
  }
  if (typeof raw === "string") {
    const lowered = raw.trim().toLowerCase();
    if (lowered === "true" || lowered === "1" || lowered === "ɔwɔ") {
      return true;
    }
    if (lowered === "false" || lowered === "0" || lowered === "ayi") {
      return false;
    }
  }
  return fallback;
}

function parseNumArg(raw, label) {
  const num = Number(raw);
  if (!Number.isFinite(num)) {
    throw new TypeError(`Numeric argument for ${label} must be finite, got '${raw}'`);
  }
  return num;
}

/**
 * Creates a PluginRegistry preloaded with the Bambara (bam) language pack and
 * the canonical core condition & effect verbs.
 */
export function createDefaultRegistry() {
  const registry = new PluginRegistry();
  registry.registerLanguagePack(BAM_LANGUAGE_PACK);

  // Core conditions (pure queries over immutable state; accept positional or named object args)
  registry.registerCondition("hasFlag", (state, flagOrObj) => {
    const key = flagOrObj && typeof flagOrObj === "object" ? (flagOrObj.key ?? flagOrObj.flag) : flagOrObj;
    return Boolean(state.flags[key]);
  });
  registry.registerCondition("notFlag", (state, flagOrObj) => {
    const key = flagOrObj && typeof flagOrObj === "object" ? (flagOrObj.key ?? flagOrObj.flag) : flagOrObj;
    return !state.flags[key];
  });
  registry.registerCondition("statAtLeast", (state, statOrObj, minVal) => {
    const isObj = statOrObj && typeof statOrObj === "object";
    const key = isObj ? (statOrObj.key ?? statOrObj.stat) : statOrObj;
    const threshold = isObj ? (statOrObj.value ?? statOrObj.min) : minVal;
    const current = Number(state.stats[key] ?? 0);
    return current >= parseNumArg(threshold, "statAtLeast");
  });
  registry.registerCondition("statAtMost", (state, statOrObj, maxVal) => {
    const isObj = statOrObj && typeof statOrObj === "object";
    const key = isObj ? (statOrObj.key ?? statOrObj.stat) : statOrObj;
    const threshold = isObj ? (statOrObj.value ?? statOrObj.max) : maxVal;
    const current = Number(state.stats[key] ?? 0);
    return current <= parseNumArg(threshold, "statAtMost");
  });
  registry.registerCondition("hasKnot", (state, knotOrObj) => {
    const id = knotOrObj && typeof knotOrObj === "object" ? (knotOrObj.lexiconId ?? knotOrObj.id) : knotOrObj;
    return state.memoryCord.some((entry) => entry.id === id);
  });

  // Core effects (pure state transformers returning next state; accept positional or named object args)
  registry.registerEffect("setFlag", (state, flagOrObj, rawValue = true) => {
    const isObj = flagOrObj && typeof flagOrObj === "object";
    const key = String(isObj ? (flagOrObj.key ?? flagOrObj.flag) : flagOrObj);
    const val = isObj ? (flagOrObj.value ?? true) : rawValue;
    return {
      ...state,
      flags: { ...state.flags, [key]: parseBoolArg(val, true) },
    };
  });

  registry.registerEffect("addStat", (state, statOrObj, delta) => {
    const isObj = statOrObj && typeof statOrObj === "object";
    const key = String(isObj ? (statOrObj.key ?? statOrObj.stat) : statOrObj);
    const amount = isObj ? (statOrObj.delta ?? statOrObj.value) : delta;
    const prev = Number(state.stats[key] ?? 0);
    const nextVal = prev + parseNumArg(amount, "addStat");
    return {
      ...state,
      stats: { ...state.stats, [key]: nextVal },
    };
  });

  registry.registerEffect("setStat", (state, statOrObj, value) => {
    const isObj = statOrObj && typeof statOrObj === "object";
    const key = String(isObj ? (statOrObj.key ?? statOrObj.stat) : statOrObj);
    const nextVal = isObj ? statOrObj.value : value;
    return {
      ...state,
      stats: { ...state.stats, [key]: parseNumArg(nextVal, "setStat") },
    };
  });

  registry.registerEffect("knot", (state, knotOrObj, ...rest) => {
    const world = rest.length > 0 && rest[rest.length - 1] && Array.isArray(rest[rest.length - 1].scenes)
      ? rest[rest.length - 1]
      : null;
    const isObj = knotOrObj && typeof knotOrObj === "object";
    const id = String(isObj ? (knotOrObj.lexiconId ?? knotOrObj.id) : knotOrObj);
    if (state.memoryCord.some((entry) => entry.id === id)) {
      return state;
    }
    const formArg = isObj ? knotOrObj.form : rest[0];
    const glossArg = isObj ? knotOrObj.gloss : rest[1];
    const lexEntry = world && Array.isArray(world.lexicon)
      ? world.lexicon.find((item) => item.id === id)
      : null;
    const entry = lexEntry
      ? {
          id: lexEntry.id,
          form: lexEntry.form,
          morphs: [...lexEntry.morphs],
          gloss: lexEntry.gloss || "",
          speaker: lexEntry.speaker || "",
          text: lexEntry.text || "",
          audio: lexEntry.audio || "",
          mdfRef: lexEntry.mdfRef || "",
        }
      : {
          id,
          form: typeof formArg === "string" && formArg ? formArg : id,
          morphs: [],
          gloss: typeof glossArg === "string" ? glossArg : "",
          speaker: "",
          text: "",
          audio: "",
          mdfRef: "",
        };
    return {
      ...state,
      memoryCord: [...state.memoryCord, entry],
    };
  });

  registry.registerEffect("log", (state, msgOrObj, ...rest) => {
    const isObj = msgOrObj && typeof msgOrObj === "object";
    let message;
    if (isObj) {
      message = String(msgOrObj.text ?? msgOrObj.message ?? "");
    } else {
      // Strip trailing world argument injected by applyEffect
      const parts = rest.length > 0 && rest[rest.length - 1] && Array.isArray(rest[rest.length - 1].scenes)
        ? [msgOrObj, ...rest.slice(0, -1)]
        : [msgOrObj, ...rest];
      message = parts.filter((p) => p !== undefined && p !== null).join(", ");
    }
    return {
      ...state,
      log: [...state.log, { type: "effect", message }],
    };
  });

  return registry;
}
