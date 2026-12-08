/**
 * WorldIR v1.0.0 schema validator (Domain layer — zero DOM or I/O dependencies).
 * Enforces versioned contract integrity and cross-reference invariants across
 * scenes, characters, choices, morphotactic gates, and proverbial duels.
 */

export const SCHEMA_VERSION = "1.0.0";

export class IRValidationError extends Error {
  /**
   * @param {string} message
   * @param {Array<{ path: string, message: string }>} issues
   */
  constructor(message, issues = []) {
    super(message);
    this.name = "IRValidationError";
    this.issues = Object.freeze(issues.map((item) => Object.freeze({ ...item })));
  }
}

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function isNonEmptyString(value) {
  return typeof value === "string" && value.trim().length > 0;
}

function validateVerbList(list, basePath, issues) {
  if (!Array.isArray(list)) {
    issues.push({ path: basePath, message: "must be an array" });
    return;
  }
  list.forEach((entry, idx) => {
    const entryPath = `${basePath}[${idx}]`;
    if (!isPlainObject(entry)) {
      issues.push({ path: entryPath, message: "must be an object { verb, args }" });
      return;
    }
    if (!isNonEmptyString(entry.verb)) {
      issues.push({ path: `${entryPath}.verb`, message: "must be a non-empty string" });
    }
    if (!Array.isArray(entry.args) && !isPlainObject(entry.args)) {
      issues.push({ path: `${entryPath}.args`, message: "must be an array or object" });
    }
  });
}

function validateCharacters(characters, issues) {
  const charIds = new Set();
  if (!Array.isArray(characters)) {
    issues.push({ path: "characters", message: "must be an array" });
    return charIds;
  }
  characters.forEach((char, idx) => {
    const base = `characters[${idx}]`;
    if (!isPlainObject(char)) {
      issues.push({ path: base, message: "must be an object" });
      return;
    }
    if (!isNonEmptyString(char.id)) {
      issues.push({ path: `${base}.id`, message: "must be a non-empty string" });
    } else if (charIds.has(char.id)) {
      issues.push({ path: `${base}.id`, message: `duplicate character id '${char.id}'` });
    } else {
      charIds.add(char.id);
    }
    if (!isNonEmptyString(char.name)) {
      issues.push({ path: `${base}.name`, message: "must be a non-empty string" });
    }
    if (typeof char.role !== "string") {
      issues.push({ path: `${base}.role`, message: "must be a string" });
    }
    if (char.sprite !== undefined && char.sprite !== null && typeof char.sprite !== "string") {
      issues.push({ path: `${base}.sprite`, message: "must be a string when provided" });
    }
  });
  return charIds;
}

function validateLexicon(lexicon, issues) {
  if (lexicon === undefined) {
    return;
  }
  if (!Array.isArray(lexicon)) {
    issues.push({ path: "lexicon", message: "must be an array when provided" });
    return;
  }
  const seen = new Set();
  lexicon.forEach((entry, idx) => {
    const base = `lexicon[${idx}]`;
    if (!isPlainObject(entry)) {
      issues.push({ path: base, message: "must be an object" });
      return;
    }
    if (!isNonEmptyString(entry.id)) {
      issues.push({ path: `${base}.id`, message: "must be a non-empty string" });
    } else if (seen.has(entry.id)) {
      issues.push({ path: `${base}.id`, message: `duplicate lexicon id '${entry.id}'` });
    } else {
      seen.add(entry.id);
    }
    if (!isNonEmptyString(entry.form)) {
      issues.push({ path: `${base}.form`, message: "must be a non-empty string" });
    }
    if (!Array.isArray(entry.morphs)) {
      issues.push({ path: `${base}.morphs`, message: "must be an array" });
    }
  });
}

function validateGate(gate, basePath, sceneIds, issues) {
  if (!isPlainObject(gate)) {
    issues.push({ path: basePath, message: "must be an object or null" });
    return;
  }
  for (const field of ["id", "mechanic", "title", "prompt", "successSceneId"]) {
    if (!isNonEmptyString(gate[field])) {
      issues.push({ path: `${basePath}.${field}`, message: "must be a non-empty string" });
    }
  }
  if (isNonEmptyString(gate.successSceneId) && !sceneIds.has(gate.successSceneId)) {
    issues.push({
      path: `${basePath}.successSceneId`,
      message: `references unknown scene '${gate.successSceneId}'`,
    });
  }
  if (!Array.isArray(gate.options) || gate.options.length === 0) {
    issues.push({ path: `${basePath}.options`, message: "must be a non-empty array" });
    return;
  }
  const optIds = new Set();
  let hasCorrect = false;
  gate.options.forEach((opt, idx) => {
    const optPath = `${basePath}.options[${idx}]`;
    if (!isPlainObject(opt)) {
      issues.push({ path: optPath, message: "must be an object" });
      return;
    }
    if (!isNonEmptyString(opt.id)) {
      issues.push({ path: `${optPath}.id`, message: "must be a non-empty string" });
    } else if (optIds.has(opt.id)) {
      issues.push({ path: `${optPath}.id`, message: `duplicate gate option id '${opt.id}'` });
    } else {
      optIds.add(opt.id);
    }
    if (!isNonEmptyString(opt.label)) {
      issues.push({ path: `${optPath}.label`, message: "must be a non-empty string" });
    }
    if (typeof opt.correct !== "boolean") {
      issues.push({ path: `${optPath}.correct`, message: "must be a boolean" });
    } else if (opt.correct) {
      hasCorrect = true;
    }
    if (opt.effects !== undefined) {
      validateVerbList(opt.effects, `${optPath}.effects`, issues);
    }
  });
  if (!hasCorrect) {
    issues.push({ path: `${basePath}.options`, message: "must include at least one correct option" });
  }
}

function validateDuel(duel, basePath, sceneIds, issues) {
  if (!isPlainObject(duel)) {
    issues.push({ path: basePath, message: "must be an object or null" });
    return;
  }
  for (const field of ["id", "opponentId", "title", "victorySceneId"]) {
    if (!isNonEmptyString(duel[field])) {
      issues.push({ path: `${basePath}.${field}`, message: "must be a non-empty string" });
    }
  }
  if (isNonEmptyString(duel.victorySceneId) && !sceneIds.has(duel.victorySceneId)) {
    issues.push({
      path: `${basePath}.victorySceneId`,
      message: `references unknown scene '${duel.victorySceneId}'`,
    });
  }
  if (duel.victoryEffects !== undefined) {
    validateVerbList(duel.victoryEffects, `${basePath}.victoryEffects`, issues);
  }
  if (!Array.isArray(duel.rounds) || duel.rounds.length === 0) {
    issues.push({ path: `${basePath}.rounds`, message: "must be a non-empty array" });
    return;
  }
  duel.rounds.forEach((round, rIdx) => {
    const rPath = `${basePath}.rounds[${rIdx}]`;
    if (!isPlainObject(round)) {
      issues.push({ path: rPath, message: "must be an object" });
      return;
    }
    if (!isNonEmptyString(round.call)) {
      issues.push({ path: `${rPath}.call`, message: "must be a non-empty string" });
    }
    if (!Array.isArray(round.options) || round.options.length === 0) {
      issues.push({ path: `${rPath}.options`, message: "must be a non-empty array" });
      return;
    }
    const optIds = new Set();
    let hasCorrect = false;
    round.options.forEach((opt, oIdx) => {
      const oPath = `${rPath}.options[${oIdx}]`;
      if (!isPlainObject(opt)) {
        issues.push({ path: oPath, message: "must be an object" });
        return;
      }
      if (!isNonEmptyString(opt.id)) {
        issues.push({ path: `${oPath}.id`, message: "must be a non-empty string" });
      } else if (optIds.has(opt.id)) {
        issues.push({ path: `${oPath}.id`, message: `duplicate duel option id '${opt.id}'` });
      } else {
        optIds.add(opt.id);
      }
      if (!isNonEmptyString(opt.text)) {
        issues.push({ path: `${oPath}.text`, message: "must be a non-empty string" });
      }
      if (typeof opt.correct !== "boolean") {
        issues.push({ path: `${oPath}.correct`, message: "must be a boolean" });
      } else if (opt.correct) {
        hasCorrect = true;
      }
    });
    if (!hasCorrect) {
      issues.push({ path: `${rPath}.options`, message: "must include at least one correct option" });
    }
  });
}

function validateScenes(scenes, issues) {
  const sceneIds = new Set();
  if (!Array.isArray(scenes) || scenes.length === 0) {
    issues.push({ path: "scenes", message: "must be a non-empty array" });
    return sceneIds;
  }

  scenes.forEach((scene, idx) => {
    if (!isPlainObject(scene)) {
      issues.push({ path: `scenes[${idx}]`, message: "must be an object" });
      return;
    }
    if (!isNonEmptyString(scene.id)) {
      issues.push({ path: `scenes[${idx}].id`, message: "must be a non-empty string" });
    } else if (sceneIds.has(scene.id)) {
      issues.push({ path: `scenes[${idx}].id`, message: `duplicate scene id '${scene.id}'` });
    } else {
      sceneIds.add(scene.id);
    }
  });

  scenes.forEach((scene, idx) => {
    if (!isPlainObject(scene)) {
      return;
    }
    const base = `scenes[${idx}]`;
    if (!isNonEmptyString(scene.title)) {
      issues.push({ path: `${base}.title`, message: "must be a non-empty string" });
    }
    if (typeof scene.district !== "string") {
      issues.push({ path: `${base}.district`, message: "must be a string" });
    }
    if (!Array.isArray(scene.paragraphs)) {
      issues.push({ path: `${base}.paragraphs`, message: "must be an array" });
    } else {
      scene.paragraphs.forEach((para, pIdx) => {
        if (!isPlainObject(para) || !isNonEmptyString(para.text)) {
          issues.push({ path: `${base}.paragraphs[${pIdx}].text`, message: "must be a non-empty string" });
        }
      });
    }
    if (!Array.isArray(scene.choices)) {
      issues.push({ path: `${base}.choices`, message: "must be an array" });
    } else {
      const choiceIds = new Set();
      scene.choices.forEach((choice, cIdx) => {
        const cPath = `${base}.choices[${cIdx}]`;
        if (!isPlainObject(choice)) {
          issues.push({ path: cPath, message: "must be an object" });
          return;
        }
        if (!isNonEmptyString(choice.id)) {
          issues.push({ path: `${cPath}.id`, message: "must be a non-empty string" });
        } else if (choiceIds.has(choice.id)) {
          issues.push({ path: `${cPath}.id`, message: `duplicate choice id '${choice.id}'` });
        } else {
          choiceIds.add(choice.id);
        }
        if (!isNonEmptyString(choice.label)) {
          issues.push({ path: `${cPath}.label`, message: "must be a non-empty string" });
        }
        if (!isNonEmptyString(choice.targetSceneId)) {
          issues.push({ path: `${cPath}.targetSceneId`, message: "must be a non-empty string" });
        } else if (!sceneIds.has(choice.targetSceneId)) {
          issues.push({
            path: `${cPath}.targetSceneId`,
            message: `references unknown scene '${choice.targetSceneId}'`,
          });
        }
        if (choice.conditions !== undefined) {
          validateVerbList(choice.conditions, `${cPath}.conditions`, issues);
        }
        if (choice.effects !== undefined) {
          validateVerbList(choice.effects, `${cPath}.effects`, issues);
        }
      });
    }
    if (scene.gate !== null && scene.gate !== undefined) {
      validateGate(scene.gate, `${base}.gate`, sceneIds, issues);
    }
    if (scene.duel !== null && scene.duel !== undefined) {
      validateDuel(scene.duel, `${base}.duel`, sceneIds, issues);
    }
    if (typeof scene.ending !== "boolean") {
      issues.push({ path: `${base}.ending`, message: "must be a boolean" });
    }
  });

  return sceneIds;
}

/**
 * Pure query: validates a WorldIR v1.0.0 payload without mutating it.
 * @param {unknown} ir
 * @returns {{ valid: boolean, issues: Array<{ path: string, message: string }> }}
 */
export function validateWorldIR(ir) {
  const issues = [];
  if (!isPlainObject(ir)) {
    return { valid: false, issues: [{ path: "$", message: "WorldIR must be a JSON object" }] };
  }
  if (ir.schemaVersion !== SCHEMA_VERSION) {
    issues.push({
      path: "schemaVersion",
      message: `expected '${SCHEMA_VERSION}', got '${String(ir.schemaVersion)}'`,
    });
  }
  for (const field of ["id", "title", "lang", "startSceneId"]) {
    if (!isNonEmptyString(ir[field])) {
      issues.push({ path: field, message: "must be a non-empty string" });
    }
  }
  if (!isPlainObject(ir.initialState)) {
    issues.push({ path: "initialState", message: "must be an object { stats, flags }" });
  } else {
    if (!isPlainObject(ir.initialState.stats)) {
      issues.push({ path: "initialState.stats", message: "must be an object" });
    } else {
      for (const [k, v] of Object.entries(ir.initialState.stats)) {
        if (typeof v !== "number" || !Number.isFinite(v)) {
          issues.push({ path: `initialState.stats.${k}`, message: "must be a finite number" });
        }
      }
    }
    if (!isPlainObject(ir.initialState.flags)) {
      issues.push({ path: "initialState.flags", message: "must be an object" });
    } else {
      for (const [k, v] of Object.entries(ir.initialState.flags)) {
        if (typeof v !== "boolean") {
          issues.push({ path: `initialState.flags.${k}`, message: "must be a boolean" });
        }
      }
    }
  }

  validateCharacters(ir.characters, issues);
  validateLexicon(ir.lexicon, issues);
  const sceneIds = validateScenes(ir.scenes, issues);

  if (isNonEmptyString(ir.startSceneId) && !sceneIds.has(ir.startSceneId)) {
    issues.push({
      path: "startSceneId",
      message: `references unknown scene '${ir.startSceneId}'`,
    });
  }

  return { valid: issues.length === 0, issues };
}

/**
 * Validates WorldIR and throws IRValidationError with full issue diagnostics on failure.
 * @param {unknown} ir
 */
export function assertValidWorldIR(ir) {
  const result = validateWorldIR(ir);
  if (!result.valid) {
    const summary = result.issues
      .slice(0, 5)
      .map((i) => `${i.path}: ${i.message}`)
      .join("; ");
    throw new IRValidationError(`Invalid WorldIR (${result.issues.length} issue(s)): ${summary}`, result.issues);
  }
  return ir;
}
