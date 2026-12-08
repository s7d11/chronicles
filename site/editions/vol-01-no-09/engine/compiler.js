/**
 * MALI13-First Natural-Language Instruction Compiler & Coding-Agent Compiler Adapter.
 * Layer 2 (Application / Compiler): zero DOM dependencies, deterministic browser/Node
 * compilation of `.mali13.md` specs into validated WorldIR v1.0.0 JSON.
 */

import { SCHEMA_VERSION, assertValidWorldIR } from "./ir-schema.js";

export class CompileError extends Error {
  /**
   * @param {string} message
   * @param {{ line?: number, detail?: string }} [meta]
   */
  constructor(message, meta = {}) {
    super(message);
    this.name = "CompileError";
    this.line = meta.line ?? null;
    this.detail = meta.detail ?? "";
  }
}

function slugify(text) {
  return String(text || "world")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "") || "world";
}

function stripInlineGlosses(raw) {
  const glossParts = [];
  const cleaned = String(raw || "").replace(/\[(en|fr):\s*([^\]]+)\]/gi, (_, lang, content) => {
    glossParts.push(`${lang.toLowerCase()}: ${content.trim()}`);
    return "";
  });
  return {
    text: cleaned.replace(/\s+/g, " ").trim(),
    gloss: glossParts.join(" · "),
  };
}

function parseKeyValueMap(raw, mode) {
  const out = {};
  const parts = String(raw || "").split(",").map((s) => s.trim()).filter(Boolean);
  for (const part of parts) {
    const eqIdx = part.indexOf("=");
    if (eqIdx === -1) {
      continue;
    }
    const key = part.slice(0, eqIdx).trim();
    const valRaw = part.slice(eqIdx + 1).trim();
    if (!key) {
      continue;
    }
    if (mode === "number") {
      const num = Number(valRaw);
      out[key] = Number.isFinite(num) ? num : 0;
    } else {
      const lowered = valRaw.toLowerCase();
      out[key] = lowered === "true" || lowered === "1" || lowered === "ɔwɔ";
    }
  }
  return out;
}

function splitTopLevel(raw, delimiter = ";") {
  const result = [];
  let current = "";
  let depth = 0;
  for (let i = 0; i < raw.length; i += 1) {
    const ch = raw[i];
    if (ch === "(") depth += 1;
    else if (ch === ")" && depth > 0) depth -= 1;
    if (ch === delimiter && depth === 0) {
      if (current.trim()) result.push(current.trim());
      current = "";
    } else {
      current += ch;
    }
  }
  if (current.trim()) result.push(current.trim());
  return result;
}

function parseVerbExpr(expr, kind) {
  const trimmed = expr.trim();
  if (!trimmed) {
    return null;
  }

  // Call syntax: verb(arg1, arg2)
  const callMatch = trimmed.match(/^([A-Za-z_][A-Za-z0-9_-]*)\((.*)\)$/);
  if (callMatch) {
    const verb = callMatch[1];
    const argBody = callMatch[2].trim();
    const args = argBody
      ? argBody.split(",").map((a) => a.trim().replace(/^["']|["']$/g, ""))
      : [];
    return { verb, args };
  }

  if (kind === "effect") {
    const addMatch = trimmed.match(/^([A-Za-z_][A-Za-z0-9_-]*)\s*([+-])=\s*(-?\d+(?:\.\d+)?)$/);
    if (addMatch) {
      const sign = addMatch[2] === "-" ? -1 : 1;
      return { verb: "addStat", args: [addMatch[1], sign * Number(addMatch[3])] };
    }
    const assignMatch = trimmed.match(/^([A-Za-z_][A-Za-z0-9_-]*)\s*=\s*(.+)$/);
    if (assignMatch) {
      const rhs = assignMatch[2].trim();
      if (/^(true|false|ɔwɔ|ayi)$/i.test(rhs)) {
        return { verb: "setFlag", args: [assignMatch[1], /^(true|ɔwɔ)$/i.test(rhs)] };
      }
      if (/^-?\d+(?:\.\d+)?$/.test(rhs)) {
        return { verb: "setStat", args: [assignMatch[1], Number(rhs)] };
      }
      return { verb: "setFlag", args: [assignMatch[1], true] };
    }
  } else if (kind === "condition") {
    const cmpMatch = trimmed.match(/^([A-Za-z_][A-Za-z0-9_-]*)\s*(>=|<=)\s*(-?\d+(?:\.\d+)?)$/);
    if (cmpMatch) {
      return {
        verb: cmpMatch[2] === ">=" ? "statAtLeast" : "statAtMost",
        args: [cmpMatch[1], Number(cmpMatch[3])],
      };
    }
    if (trimmed.startsWith("!")) {
      return { verb: "notFlag", args: [trimmed.slice(1).trim()] };
    }
    const eqMatch = trimmed.match(/^([A-Za-z_][A-Za-z0-9_-]*)\s*=\s*(true|false)$/i);
    if (eqMatch) {
      return {
        verb: eqMatch[2].toLowerCase() === "true" ? "hasFlag" : "notFlag",
        args: [eqMatch[1]],
      };
    }
  }

  const tokens = trimmed.split(/\s+/);
  if (tokens.length === 1 && kind === "condition") {
    return { verb: "hasFlag", args: [tokens[0]] };
  }
  return { verb: tokens[0], args: tokens.slice(1) };
}

function parseVerbList(raw, kind) {
  if (!raw || !raw.trim()) {
    return [];
  }
  const chunks = raw.includes(";") ? splitTopLevel(raw, ";") : splitTopLevel(raw, ",");
  return chunks.map((chunk) => parseVerbExpr(chunk, kind)).filter(Boolean);
}

function parsePipeDirectives(segments) {
  const meta = { audio: "", feedback: "", conditions: [], effects: [] };
  for (const seg of segments) {
    const trimmed = seg.trim();
    if (!trimmed) continue;
    const match = trimmed.match(/^@([A-Za-zɛɔɲŋƐƆƝŊ_-]+)\s*:\s*(.*)$/);
    if (!match) continue;
    const key = match[1].toLowerCase();
    const val = match[2].trim();
    if (key === "kan" || key === "audio") {
      meta.audio = val;
    } else if (key === "fb" || key === "feedback") {
      meta.feedback = val;
    } else if (key === "ni" || key === "if") {
      meta.conditions.push(...parseVerbList(val, "condition"));
    } else if (key === "kɛ" || key === "do") {
      meta.effects.push(...parseVerbList(val, "effect"));
    }
  }
  return meta;
}

function parseMorphemeLine(raw) {
  // Format: form = m1 + m2 (gloss)
  const match = raw.match(/^([^=]+)=\s*([^(]+?)(?:\(([^)]+)\))?\s*$/);
  if (!match) {
    return { form: raw.trim(), morphs: [raw.trim()], gloss: "" };
  }
  const form = match[1].trim();
  const morphs = match[2].split("+").map((m) => m.trim()).filter(Boolean);
  const gloss = (match[3] || "").trim();
  return { form, morphs, gloss };
}

function parseActors(raw) {
  return String(raw || "")
    .split(";")
    .map((s) => s.trim())
    .filter(Boolean)
    .map((item) => {
      const m = item.match(/^([A-Za-z0-9_-]+)(?:@(\d+(?:\.\d+)?),(\d+(?:\.\d+)?))?$/);
      if (!m) return null;
      return {
        characterId: m[1],
        x: m[2] !== undefined ? Number(m[2]) : 50,
        y: m[3] !== undefined ? Number(m[3]) : 62,
      };
    })
    .filter(Boolean);
}

function createEmptyScene(id, title, index) {
  return {
    id,
    title: title || id,
    district: "",
    milestoneIndex: index,
    speakerId: undefined,
    audio: undefined,
    stage: { sky: ["#f4ebd9", "#e5c99f"], actors: [], props: [] },
    paragraphs: [],
    morphemes: [],
    choices: [],
    gate: null,
    duel: null,
    ending: false,
    _endingExplicit: false,
  };
}

export class DeterministicMali13Compiler {
  /**
   * Compiles a MALI13-first natural-language `.mali13.md` specification into
   * a validated WorldIR v1.0.0 JSON object.
   * @param {string} source
   * @param {{ assetBase?: string, id?: string }} [opts]
   */
  compile(source, opts = {}) {
    if (typeof source !== "string" || source.trim().length === 0) {
      throw new CompileError("Source text must be a non-empty MALI13 specification");
    }

    const lines = source.replace(/\r\n/g, "\n").split("\n");
    const world = {
      schemaVersion: SCHEMA_VERSION,
      id: opts.id || "",
      title: "",
      subtitle: "",
      lang: "bam",
      startSceneId: "",
      assetBase: opts.assetBase || "../../assets/mande_karato",
      initialState: { stats: {}, flags: {} },
      characters: [],
      lexicon: [],
      scenes: [],
    };

    let section = "header";
    let currentScene = null;
    let currentGate = null;
    let currentDuel = null;
    let currentRound = null;

    const finalizeScene = () => {
      currentGate = null;
      currentDuel = null;
      currentRound = null;
    };

    for (let i = 0; i < lines.length; i += 1) {
      const lineNo = i + 1;
      const rawLine = lines[i];
      const line = rawLine.trim();
      if (!line || line.startsWith("<!--") || line.startsWith("```")) {
        continue;
      }

      // World title header
      const worldHeader = line.match(/^#\s+(?:DUNIYA|WORLD)\s*:\s*(.+)$/i);
      if (worldHeader) {
        world.title = worldHeader[1].trim();
        if (!world.id) {
          world.id = slugify(world.title);
        }
        section = "header";
        continue;
      }

      // Cast section
      if (/^##\s+(?:MƆGƆW|CHARACTERS)\b/i.test(line)) {
        finalizeScene();
        currentScene = null;
        section = "characters";
        continue;
      }

      // Lexicon section
      if (/^##\s+(?:DAƝƐW|LEXICON)\b/i.test(line)) {
        finalizeScene();
        currentScene = null;
        section = "lexicon";
        continue;
      }

      // Scene heading
      const sceneMatch = line.match(/^##\s+(?:YƆRƆ|SCENE)\s+([A-Za-z0-9_-]+)(?:\s*[:—-]\s*(.+))?$/i);
      if (sceneMatch) {
        finalizeScene();
        const sceneId = sceneMatch[1].trim();
        const sceneTitle = (sceneMatch[2] || sceneId).trim();
        currentScene = createEmptyScene(sceneId, sceneTitle, world.scenes.length);
        world.scenes.push(currentScene);
        section = "scene";
        continue;
      }

      // Gate subheading inside a scene
      const gateMatch = line.match(/^###\s+(?:DA|GATE)\s+([A-Za-z0-9_-]+)(?:\s*[:—-]\s*(.+))?$/i);
      if (gateMatch) {
        if (!currentScene) {
          throw new CompileError("Gate declared outside of a scene", { line: lineNo });
        }
        currentDuel = null;
        currentRound = null;
        currentGate = {
          id: gateMatch[1].trim(),
          mechanic: "morphotactic",
          title: (gateMatch[2] || gateMatch[1]).trim(),
          prompt: "",
          promptGloss: "",
          audio: "",
          successSceneId: "",
          options: [],
        };
        currentScene.gate = currentGate;
        section = "gate";
        continue;
      }

      // Duel subheading inside a scene
      const duelMatch = line.match(/^###\s+(?:KƐLƐ|DUEL)\s+([A-Za-z0-9_-]+)(?:\s*[:—-]\s*(.+))?$/i);
      if (duelMatch) {
        if (!currentScene) {
          throw new CompileError("Duel declared outside of a scene", { line: lineNo });
        }
        currentGate = null;
        currentRound = null;
        currentDuel = {
          id: duelMatch[1].trim(),
          opponentId: "dusu",
          title: (duelMatch[2] || duelMatch[1]).trim(),
          intro: "",
          audio: "",
          victorySceneId: "",
          victoryEffects: [],
          rounds: [],
        };
        currentScene.duel = currentDuel;
        section = "duel";
        continue;
      }

      // Header key-value directives
      if (section === "header") {
        const kv = line.match(/^([A-Za-zɛɔɲŋƐƆƝŊ_-]+)\s*:\s*(.+)$/);
        if (kv) {
          const key = kv[1].toLowerCase();
          const val = kv[2].trim();
          if (key === "kan" || key === "lang") world.lang = val.toLowerCase();
          else if (key === "daminɛ" || key === "start") world.startSceneId = val;
          else if (key === "sɛbɛn" || key === "subtitle") world.subtitle = val;
          else if (key === "fɛn-yɔrɔ" || key === "assetbase") world.assetBase = val;
          else if (key === "id" || key === "tɔgɔ-dɔn") world.id = val;
          else if (key === "jate" || key === "stats") world.initialState.stats = parseKeyValueMap(val, "number");
          else if (key === "taamasyɛn" || key === "flags") world.initialState.flags = parseKeyValueMap(val, "boolean");
        }
        continue;
      }

      // Character rows
      if (section === "characters" && line.startsWith("-")) {
        const cols = line.slice(1).split("|").map((c) => c.trim());
        if (cols.length >= 2) {
          const charObj = {
            id: cols[0],
            name: cols[1],
            role: cols[2] || "",
            sprite: cols[3] || "",
          };
          if (cols[4]) {
            charObj.portrait = cols[4];
          }
          world.characters.push(charObj);
        }
        continue;
      }

      // Lexicon rows
      if (section === "lexicon" && line.startsWith("-")) {
        const cols = line.slice(1).split("|").map((c) => c.trim());
        if (cols.length >= 2) {
          world.lexicon.push({
            id: cols[0],
            form: cols[1],
            morphs: cols[2] ? cols[2].split("+").map((m) => m.trim()).filter(Boolean) : [cols[1]],
            gloss: cols[3] || "",
            speaker: cols[4] || "",
            text: cols[5] || cols[1],
            audio: cols[6] || "",
            mdfRef: cols[7] || "",
          });
        }
        continue;
      }

      // Gate directives & options
      if (section === "gate" && currentGate) {
        const optMatch = line.match(/^(?:-\s*)?(ok|err)\s*:\s*(.+)$/i);
        if (optMatch) {
          const isCorrect = optMatch[1].toLowerCase() === "ok";
          const segments = optMatch[2].split("|");
          const { text, gloss } = stripInlineGlosses(segments[0]);
          const meta = parsePipeDirectives(segments.slice(1));
          currentGate.options.push({
            id: `${currentGate.id}_opt_${currentGate.options.length + 1}`,
            label: text,
            gloss,
            audio: meta.audio || undefined,
            correct: isCorrect,
            feedback: meta.feedback || (isCorrect ? "A ɲɛna!" : "A ma bɛn — segin k'a lajɛ."),
            effects: meta.effects,
          });
          continue;
        }
        const dir = line.match(/^@([A-Za-zɛɔɲŋƐƆƝŊ_-]+)\s*:\s*(.+)$/);
        if (dir) {
          const key = dir[1].toLowerCase();
          const val = dir[2].trim();
          if (key === "mechanic" || key === "fɛɛrɛ") currentGate.mechanic = val;
          else if (key === "prompt" || key === "ɲininkali") {
            const parsed = stripInlineGlosses(val);
            currentGate.prompt = parsed.text;
            currentGate.promptGloss = parsed.gloss;
          } else if (key === "kan" || key === "audio") currentGate.audio = val;
          else if (key === "success" || key === "ɲɛtaa") currentGate.successSceneId = val;
        }
        continue;
      }

      // Duel directives, rounds & options
      if (section === "duel" && currentDuel) {
        const optMatch = line.match(/^(?:-\s*)?(ok|err)\s*:\s*(.+)$/i);
        if (optMatch) {
          if (!currentRound) {
            throw new CompileError("Duel option declared before any @round:", { line: lineNo });
          }
          const isCorrect = optMatch[1].toLowerCase() === "ok";
          const segments = optMatch[2].split("|");
          const { text, gloss } = stripInlineGlosses(segments[0]);
          const meta = parsePipeDirectives(segments.slice(1));
          currentRound.options.push({
            id: `${currentDuel.id}_r${currentDuel.rounds.length}_opt_${currentRound.options.length + 1}`,
            text,
            gloss,
            correct: isCorrect,
            feedback: meta.feedback || (isCorrect ? "Ntalen bɛnna!" : "O tɛ ntalen kɔnɔ."),
          });
          continue;
        }
        const dir = line.match(/^@([A-Za-zɛɔɲŋƐƆƝŊ_-]+)\s*:\s*(.+)$/);
        if (dir) {
          const key = dir[1].toLowerCase();
          const val = dir[2].trim();
          if (key === "opponent" || key === "kɛlɛɲɔgɔn") currentDuel.opponentId = val;
          else if (key === "intro" || key === "daminɛ") currentDuel.intro = stripInlineGlosses(val).text;
          else if (key === "kan" || key === "audio") {
            if (currentRound) currentRound.audio = val;
            else currentDuel.audio = val;
          } else if (key === "victory" || key === "se") currentDuel.victorySceneId = val;
          else if (key === "kɛ" || key === "do") currentDuel.victoryEffects.push(...parseVerbList(val, "effect"));
          else if (key === "round" || key === "kɛlɛ-kelen") {
            const segments = val.split("|");
            const { text, gloss } = stripInlineGlosses(segments[0]);
            const meta = parsePipeDirectives(segments.slice(1));
            currentRound = {
              call: text,
              callGloss: gloss,
              audio: meta.audio || undefined,
              options: [],
            };
            currentDuel.rounds.push(currentRound);
          }
        }
        continue;
      }

      // Scene directives, choices, and prose paragraphs
      if (section === "scene" && currentScene) {
        const choiceMatch = line.match(/^-\s*\[([^\]]+)\]\s*->\s*([A-Za-z0-9_-]+)(.*)$/);
        if (choiceMatch) {
          const { text, gloss } = stripInlineGlosses(choiceMatch[1]);
          const targetSceneId = choiceMatch[2].trim();
          const rest = choiceMatch[3] || "";
          const segments = rest.split("|").slice(1);
          const meta = parsePipeDirectives(segments);
          currentScene.choices.push({
            id: `${currentScene.id}_c${currentScene.choices.length + 1}`,
            label: text,
            gloss: gloss || undefined,
            targetSceneId,
            audio: meta.audio || undefined,
            conditions: meta.conditions,
            effects: meta.effects,
          });
          continue;
        }

        const dir = line.match(/^@([A-Za-zɛɔɲŋƐƆƝŊ_-]+)\s*:\s*(.+)$/);
        if (dir) {
          const key = dir[1].toLowerCase();
          const val = dir[2].trim();
          if (key === "sigiyɔrɔ" || key === "district") currentScene.district = val;
          else if (key === "milestone" || key === "sira") currentScene.milestoneIndex = Number(val) || 0;
          else if (key === "mɔgɔ" || key === "speaker") currentScene.speakerId = val;
          else if (key === "kan" || key === "audio") currentScene.audio = val;
          else if (key === "kɔlɔ" || key === "palette") {
            currentScene.stage.sky = val.split(",").map((c) => c.trim()).filter(Boolean);
          } else if (key === "actors" || key === "mɔgɔw") {
            currentScene.stage.actors = parseActors(val);
          } else if (key === "props" || key === "fɛnw") {
            currentScene.stage.props = val.split(",").map((p) => p.trim()).filter(Boolean);
          } else if (key === "sebeni" || key === "morph") {
            const morph = parseMorphemeLine(val);
            currentScene.morphemes.push(morph);
            // Also index into world.lexicon if not already present so `knot(id)` can resolve it
            const lexId = slugify(morph.form);
            if (!world.lexicon.some((e) => e.id === lexId)) {
              world.lexicon.push({
                id: lexId,
                form: morph.form,
                morphs: morph.morphs,
                gloss: morph.gloss,
                speaker: currentScene.speakerId || "",
                text: morph.form,
                audio: currentScene.audio || "",
                mdfRef: "",
              });
            }
          } else if (key === "ending" || key === "laban") {
            currentScene.ending = /^(true|1|ɔwɔ)$/i.test(val);
            currentScene._endingExplicit = true;
          }
          continue;
        }

        // Prose paragraph (with optional trailing `| @kan: audio`)
        const segments = line.split("|");
        const { text, gloss } = stripInlineGlosses(segments[0]);
        const meta = parsePipeDirectives(segments.slice(1));
        if (text) {
          const para = { text };
          if (gloss) para.gloss = gloss;
          if (meta.audio) para.audio = meta.audio;
          currentScene.paragraphs.push(para);
        }
      }
    }

    if (!world.startSceneId && world.scenes.length > 0) {
      world.startSceneId = world.scenes[0].id;
    }

    // Infer ending flag when not explicitly set and strip internal compiler marker
    for (const scene of world.scenes) {
      if (!scene._endingExplicit) {
        scene.ending = scene.choices.length === 0 && !scene.gate && !scene.duel;
      }
      delete scene._endingExplicit;
      if (scene.speakerId && scene.stage.actors.length === 0) {
        scene.stage.actors = [{ characterId: scene.speakerId, x: 50, y: 62 }];
      }
    }

    assertValidWorldIR(world);
    return world;
  }
}

/**
 * Opt-in Coding-Agent Compiler Adapter: wraps an external LLM/coding-agent HTTP endpoint
 * behind a bounded timeout (`AbortController`), capped retry count, and mandatory
 * `assertValidWorldIR` verification gate. Never invoked automatically on page load.
 */
export class CodingAgentCompilerAdapter {
  /**
   * @param {{
   *   endpoint?: string,
   *   apiKey?: string,
   *   model?: string,
   *   timeoutMs?: number,
   *   maxRetries?: number,
   *   fetchImpl?: typeof fetch
   * }} [config]
   */
  constructor(config = {}) {
    this.endpoint = config.endpoint || "";
    this.apiKey = config.apiKey || "";
    this.model = config.model || "coding-agent-mali13";
    this.timeoutMs = Number.isFinite(config.timeoutMs) ? config.timeoutMs : 15000;
    this.maxRetries = Number.isFinite(config.maxRetries) ? Math.max(0, config.maxRetries) : 1;
    this._fetch = config.fetchImpl || (typeof fetch === "function" ? fetch.bind(globalThis) : null);
  }

  /**
   * Pure query: builds the deterministic prompt contract for a coding-agent compiler.
   * Safe to inspect statically at $0 cost.
   */
  buildPromptPayload(source, opts = {}) {
    const targetLang = opts.lang || "bam";
    return {
      schemaVersion: SCHEMA_VERSION,
      model: this.model,
      targetLang,
      systemPrompt: [
        `You are a MALI13-first Narrative Game Compiler targeting WorldIR v${SCHEMA_VERSION}.`,
        "Translate natural-language Malian language instructions into strict JSON matching WorldIR v1.0.0.",
        "Preserve DNAFLA orthography (ɛ, ɔ, ɲ, ŋ) and never invent unknown scene references.",
      ].join(" "),
      userPrompt: String(source || ""),
    };
  }

  async compile(source, opts = {}) {
    if (!this.endpoint) {
      throw new CompileError("CodingAgentCompilerAdapter requires an explicit endpoint URL (opt-in only)");
    }
    if (!this._fetch) {
      throw new CompileError("No fetch implementation available for CodingAgentCompilerAdapter");
    }

    const payload = this.buildPromptPayload(source, opts);
    let lastError = null;

    for (let attempt = 0; attempt <= this.maxRetries; attempt += 1) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), this.timeoutMs);
      try {
        const headers = { "Content-Type": "application/json" };
        if (this.apiKey) {
          headers.Authorization = `Bearer ${this.apiKey}`;
        }
        const response = await this._fetch(this.endpoint, {
          method: "POST",
          headers,
          body: JSON.stringify(payload),
          signal: controller.signal,
        });
        if (!response.ok) {
          throw new CompileError(`Coding-agent compiler HTTP ${response.status}`);
        }
        const data = await response.json();
        const ir = data && data.worldIR ? data.worldIR : data;
        return assertValidWorldIR(ir);
      } catch (err) {
        lastError = err;
        if (err && err.name === "IRValidationError") {
          throw err;
        }
      } finally {
        clearTimeout(timer);
      }
    }

    throw new CompileError(
      `Coding-agent compilation failed after ${this.maxRetries + 1} attempt(s): ${lastError?.message || "unknown error"}`
    );
  }
}

/**
 * Convenience entry point: compiles MALI13 source using the deterministic compiler
 * (or a named compiler registered in `opts.registry`).
 */
export function compileWorld(source, opts = {}) {
  if (opts.registry && opts.compilerName) {
    const custom = opts.registry.getCompiler(opts.compilerName);
    if (!custom) {
      throw new CompileError(`Compiler '${opts.compilerName}' is not registered`);
    }
    return custom.compile(source, opts);
  }
  const compiler = new DeterministicMali13Compiler();
  return compiler.compile(source, opts);
}
