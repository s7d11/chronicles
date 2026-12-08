# Vol. I · Edition No. 9 — MALI13-First Interactive Narrative Game Engine Architecture

> **Status:** Locked Specification v1.0.0  
> **Edition:** `vol-01-no-09` (`issue_num: 11`, `VOL. I · NO. 9`)  
> **Companion Stage:** `ed9-karato-engine` (`site/editions/vol-01-no-09/play.html`, `data-fullscreen="1"`)  
> **Reference Game:** *Mande Karato* (cleanly re-developed in natural-language Bambara-first `.mali13.md`, reusing Edition No. 8's 14 pre-rendered `facebook/mms-tts-bam` `.ogg` audio stems and sculpted sprites)  
> **Standards:** Layered Architecture (System Context → Logical → Runtime → Deployment), Clean Code & Deep Modules (`software-craftsmanship`, `CODING_STANDARDS.md`), Static-First GitHub Pages & Light Newsprint Contract (`AGENTS.md`)

---

## 1. System Context & Architecturally Significant Requirements (ASRs)

### 1.1 Purpose & Actors
Edition No. 8 proved that computational morphology (`mlsftwrs/sebeni`) can power playable Bambara immersion, but its two observatories (`mount.js` and `dos_pop.js`) hardcoded room geometry, dialogue logic, and DOM wiring directly in imperative scripts. **Edition No. 9** separates **authoring**, **compilation**, **simulation**, and **presentation** into a lightweight, extensible, web-deployable interactive-narrative game engine driven by **MALI13-first natural-language instructions**.

| Actor / External System | Role | Boundary |
|---|---|---|
| **MALI13 Narrative Author** | Writes worlds, scenes, gates, and duels in natural-language `.mali13.md` (Bambara-first, extensible to any MALI13 language). | Layer 1 (`karato/mande-karato.mali13.md`) |
| **Coding Agent / LLM Compiler** | Optional build-time or opt-in compiler transforming arbitrary natural-language MALI13 specs into validated `WorldIR v1.0.0`. | Layer 2 (`CodingAgentCompilerAdapter`) |
| **Browser Player** | Plays *Mande Karato* (or edits/recompiles live in the Studio) on GitHub Pages with zero backend calls by default. | Layer 3 (Renderers + Audio/Storage Adapters) |
| **Sebeni Lexicon & Audio Assets** | Read-only static assets from Edition No. 8 (`site/assets/mande_karato/audio/bam/*.ogg`, `sprites/*.png`, `site/data/sebeni_grammar_bam.json`). | Infrastructure (Static HTTP / relative paths) |
| **Automated Test Runner (Node / Pytest)** | Verifies schema, compiler, runtime determinism, and Chronicle layout gates headless without a browser. | Headless ES Module execution + `scripts/check_chronicle.py` |

### 1.2 Architecturally Significant Requirements (ASRs / NFRs)
1. **Static-First Zero-Backend Default:** Page load MUST issue `0` external API/Cloud Run calls. The deterministic rule-compiler and pre-compiled `karato/world.ir.json` run 100% client-side on GitHub Pages. Any remote coding-agent endpoint is strictly opt-in behind an explicit user action with bounded timeouts (`AbortController`).
2. **Zero Build-Step Portability:** All engine modules under `site/editions/vol-01-no-09/engine/` MUST be standard native ES Modules (`.js`) with zero npm/bundler dependencies, passing `node --check` and running identically in modern browsers and Node.js (`>=18`).
3. **Deterministic Simulation:** Given an identical `WorldIR`, initial state, and sequence of player commands, `GameRuntime` MUST produce bit-for-bit identical state snapshots across browser and headless Node.js runs.
4. **Strict Dependency Inversion:** Domain modules (`ir-schema.js`, `plugin-registry.js`, `compiler.js`, `runtime.js`) MUST NEVER import `window`, `document`, `Audio`, `localStorage`, or `IndexedDB`. All browser APIs live behind adapters (`adapters/audio.js`, `adapters/storage.js`) and renderers (`renderers/*.js`).
5. **Versioned Contracts:** Every `WorldIR` payload and persisted save snapshot carries an explicit `schemaVersion: "1.0.0"` field. Unknown or invalid shapes fail fast with typed errors (`IRValidationError`, `CompileError`), never silent `null` smuggling.
6. **Chronicle Visual & Asset Continuity:** Default `<html lang="en" data-theme="newsprint">`, full `AGENTS.md` DOM shell, and direct reuse of Edition No. 8's 14 Bambara `.ogg` stems (`../../assets/mande_karato/audio/bam/djelia_*.ogg`) and sculpted RGBA sprites (`../../assets/mande_karato/sprites/*.png`).

---

## 2. Logical / Layered Architecture

Dependencies point strictly inward toward the **Domain Core** (`ir-schema.js`, `plugin-registry.js`, `runtime.js`).

```mermaid
flowchart TB
  subgraph L1["Layer 1: MALI13-First Natural-Language Spec"]
    SRC["karato/mande-karato.mali13.md<br/>(Bambara-first + optional glosses)"]
    LP["karato/lang-packs.json<br/>(bam + extensible MALI13 packs)"]
  end

  subgraph L2["Layer 2: Instruction-to-IR Compiler Core"]
    DET["DeterministicMali13Compiler<br/>(Browser &amp; Node, zero-backend)"]
    AGT["CodingAgentCompilerAdapter<br/>(Pluggable LLM / Agent compiler)"]
    SCH["ir-schema.js<br/>(WorldIR v1.0.0 Validator)"]
  end

  subgraph L3["Layer 3: Deterministic Game Runtime &amp; Plugins"]
    REG["plugin-registry.js<br/>(Language Packs, Verbs, Renderers, Compilers)"]
    RT["runtime.js<br/>(Pure CQS State Machine + Rewind + Event Bus)"]
  end

  subgraph L4["Layer 4: Delivery &amp; Infrastructure Adapters"]
    R1["renderers/newsprint-stage.js<br/>(Broadsheet Interactive Fiction + Cord)"]
    R2["renderers/canvas-stage.js<br/>(2D Sudano-Sahelian Architectural Stage)"]
    AUD["adapters/audio.js<br/>(14 MMS-TTS .ogg Stems + Kora)"]
    STO["adapters/storage.js<br/>(Versioned Save + Memory-Cord Persistence)"]
  end

  SRC --> DET
  SRC --> AGT
  LP --> REG
  DET --> SCH
  AGT --> SCH
  DET --> REG
  AGT --> REG
  SCH --> RT
  REG --> RT
  R1 --> RT
  R2 --> RT
  R1 --> AUD
  R2 --> AUD
  R1 --> STO
  R2 --> STO
```

### 2.1 File Layout (Locked Paths)

```text
site/editions/vol-01-no-09/
├── index.html                          # Edition No. 9 Lead Broadsheet Dispatch + Architecture Report
├── play.html                           # Fullscreen Playable Stage + Live MALI13 Studio (data-fullscreen="1", id: ed9-karato-engine)
├── engine/
│   ├── ir-schema.js                    # WorldIR v1.0.0 schema, validator, typed IRValidationError
│   ├── plugin-registry.js              # Extensibility registry + built-in MALI13 `bam` pack & core verbs
│   ├── compiler.js                     # DeterministicMali13Compiler + CodingAgentCompilerAdapter + compileWorld()
│   ├── runtime.js                      # Pure deterministic GameRuntime state machine (zero DOM)
│   ├── renderers/
│   │   ├── newsprint-stage.js          # Light Newsprint / Evening Edition interactive-narrative renderer
│   │   └── canvas-stage.js             # 2D Canvas Sudano-Sahelian room/sprite renderer
│   └── adapters/
│       ├── audio.js                    # BrowserAudioAdapter (14 .ogg stems + Kora) & NullAudioAdapter
│       └── storage.js                  # BrowserStorageAdapter (localStorage/IndexedDB) & MemoryStorageAdapter
└── karato/
    ├── mande-karato.mali13.md          # Canonical Bambara-first natural-language Mande Karato script
    ├── world.ir.json                   # Pre-compiled & validated WorldIR v1.0.0 bundle for instant static load
    └── lang-packs.json                 # MALI13 language-pack definitions (`bam` + extensible `ful`, `ses`, `mey`, `bmq` hooks)
```

### 2.2 Reused Edition No. 8 Static Assets (Read-Only)
All paths resolve relative to `site/editions/vol-01-no-09/` via `assetBase = "../../assets/mande_karato"`:
- **14 Bambara MMS-TTS `.ogg` Stems** (`../../assets/mande_karato/audio/bam/`):
  1. `djelia_ch1_01_title.ogg` — *"Nsan! Kárato!"*
  2. `djelia_ch1_02_clause1.ogg` — *"I ni sɔgɔma, Nsan. Kuma-kɔrɔ minɛ ka taa bùlon fɛ."*
  3. `djelia_ch1_03_prompt.ogg` — *"I ni sɔgɔma! Jɔn bɛ bùlon da la?"*
  4. `djelia_ch1_03_ans_ok.ogg` — *"Nba! Nsan bɛ yan — Màma Kɔrɔ ka kuma bɛ n bolo."*
  5. `djelia_ch1_03_ans_w1.ogg` — *"Ayi, kaba kelen dɔrɔn."*
  6. `djelia_ch1_03_ans_w2.ogg` — *"Sɛrɛ ka sira bɛ tugu."*
  7. `djelia_ch1_04_kabaw.ogg` — *"kaba → kabaw"*
  8. `djelia_ch2_01_parts.ogg` — *"kára + -tɔ → kárato"*
  9. `djelia_ch2_01_ok.ogg` — *"kára + -tɔ (stative → kárato)"*
  10. `djelia_ch2_01_w1.ogg` — *"kára + -bali (privative → without)"*
  11. `djelia_ch2_02_duel.ogg` — *"Kuma bɛ taa, nka kuma-kɔrɔ bɛ to kɛ́nɛ kàn."*
  12. `djelia_duel_r1.ogg` — *"Kárato! I bɛ teliya, nka i tɛ kuma mɛn!"*
  13. `djelia_duel_r2.ogg` — *"Bùlon tugu la! Jɔn bɛna sira da yɛlɛ?"*
  14. `djelia_duel_r3.ogg` — *"Nba, Nsan... an bɛ taa ɲɔgɔn fɛ?"*
- **Sculpted RGBA Sprites** (`../../assets/mande_karato/sprites/`): `nsan-portrait.png`, `nsan-pop-idle.png`, `nsan-pop-run.png`, `nsan-pop-leap.png`, `mama-koro-sprite.png`, `sentry-sprite.png`, `dusu-sprite.png`, `kono-sprite.png`.
- **Sebeni Grammar Reference:** `../../data/sebeni_grammar_bam.json`.

---

## 3. Layer 1: MALI13-First Natural-Language Instruction Spec (`.mali13.md`)

`.mali13.md` is a human-readable, markdown-structured, **Bambara-first** natural-language specification. Authors write narrative prose, dialogue, choices, morphotactic gates, and proverbial duels using natural Bambara section headings and inline directives (with English/French aliases supported by language packs so multilingual authors and coding agents interoperate seamlessly).

### 3.1 Grammar & Directive Conventions

| Concept | Bambara-First Keyword | Aliases (Fallback) | Syntax Example |
|---|---|---|---|
| World Header | `# DUNIYA:` | `# WORLD:` | `# DUNIYA: Mande Karato` |
| Metadata KV | `Kan:`, `Daminɛ:`, `Sɛbɛn:` | `Lang:`, `Start:`, `Subtitle:` | `Kan: bam` / `Daminɛ: niarela-dawn` |
| Initial Stats | `Jate:` | `Stats:` | `Jate: dusu=100, knots=0` |
| Initial Flags | `Taamasyɛn:` | `Flags:` | `Taamasyɛn: cord_unlocked=false, hidden=false` |
| Cast Section | `## MƆGƆW` | `## CHARACTERS` | `- nsan \| Nsan "Karato" \| protagonist \| sprites/nsan-pop-idle.png \| sprites/nsan-portrait.png` |
| Scene Block | `## YƆRƆ <id>:` | `## SCENE <id>:` | `## YƆRƆ niarela-dawn: Niaréla Sɔgɔma` |
| Scene Metadata | `@sigiyɔrɔ`, `@mɔgɔ`, `@kan`, `@kɔnɔna`, `@kɔlɔ` | `@district`, `@speaker`, `@audio`, `@stage`, `@palette` | `@kan: audio/bam/djelia_ch1_01_title.ogg` |
| Bilingual Gloss | `[en: ...]` / `[fr: ...]` | — | `I ni sɔgɔma, Nsan. [en: Good morning, Nsan.]` |
| Morpheme Tag | `@sebeni:` | `@morph:` | `@sebeni: kárato = kára + -tɔ (ST: reckless/daredevil)` |
| Choice Line | `- [<label>] -> <target>` | same | `- [Nba! Nsan bɛ yan] -> kabaw-cistern \| @kan: audio/bam/djelia_ch1_03_ans_ok.ogg \| @kɛ: setFlag(gate_open,true); addStat(dusu,15); knot(bam-ch1-03-blon-gate)` |
| Condition Clause | `@ni:` | `@if:` | `@ni: hasFlag(gate_open)` or `@ni: statAtLeast(dusu, 20)` |
| Effect Clause | `@kɛ:` | `@do:` | `@kɛ: setFlag(cord_unlocked, true); addStat(knots, 1)` |
| Morphotactic Gate | `### DA <id>:` | `### GATE <id>:` | Declares a call-and-answer / morpheme-slot puzzle with `ok:` and `err:` options + feedback |
| Proverbial Duel | `### KƐLƐ <id>:` | `### DUEL <id>:` | Declares multi-round call-and-response duel (`@round:` + `ok:` / `err:` responses) |

### 3.2 Canonical `.mali13.md` Excerpt
```markdown
# DUNIYA: Mande Karato
Kan: bam
Daminɛ: niarela-dawn
Jate: dusu=100, knots=0
Taamasyɛn: cord_unlocked=false, hidden=false, gate_open=false, bridge_active=false, parts_open=false, duel_won=false

## MƆGƆW
- nsan | Nsan "Karato" | protagonist | sprites/nsan-pop-idle.png | sprites/nsan-portrait.png
- mama | Màma Kɔrɔ | mentor | sprites/mama-koro-sprite.png
- sentry | Seal-Keeper Sentry | patrol | sprites/sentry-sprite.png
- kono | Kɔnɔ | scout | sprites/kono-sprite.png
- dusu | Dusu | rival | sprites/dusu-sprite.png

## YƆRƆ niarela-dawn: Niaréla Dawn Courtyard
@sigiyɔrɔ: Niaréla (Act 1 · Dawn)
@mɔgɔ: mama
@kan: audio/bam/djelia_ch1_01_title.ogg
@kɔlɔ: #161E47, #3A376E, #A66549
@sebeni: kárato = kára + -tɔ (ST: reckless / daredevil)

Nsan! Kárato! [en: Nsan! Daredevil!]
I ni sɔgɔma, Nsan. Kuma-kɔrɔ minɛ ka taa bùlon fɛ. [en: Good morning, Nsan. Take the living testimony and head to the gatehouse.]

- [Taa Màma Kɔrɔ fɛ (Receive the Cord)] -> sentry-vault | @kan: audio/bam/djelia_ch1_02_clause1.ogg | @kɛ: addStat(knots,1); knot(bam-ch1-02-clause1)
```

---

## 4. Locked World IR JSON Schema (`schemaVersion: "1.0.0"`)

Both `DeterministicMali13Compiler` and `CodingAgentCompilerAdapter` MUST emit objects conforming strictly to `WorldIR v1.0.0`. `validateWorldIR(ir)` in `ir-schema.js` enforces every invariant below.

```json
{
  "schemaVersion": "1.0.0",
  "id": "mande-karato",
  "title": "Mande Karato",
  "subtitle": "The Silenced Testimony — Bambara Immersion",
  "lang": "bam",
  "startSceneId": "niarela-dawn",
  "assetBase": "../../assets/mande_karato",
  "initialState": {
    "stats": { "dusu": 100, "knots": 0 },
    "flags": {
      "cord_unlocked": false,
      "hidden": false,
      "gate_open": false,
      "bridge_active": false,
      "parts_open": false,
      "duel_won": false
    }
  },
  "characters": [
    {
      "id": "nsan",
      "name": "Nsan \"Karato\"",
      "role": "protagonist",
      "sprite": "sprites/nsan-pop-idle.png",
      "portrait": "sprites/nsan-portrait.png"
    }
  ],
  "lexicon": [
    {
      "id": "bam-ch1-01-title",
      "form": "Kárato",
      "morphs": ["kára", "-tɔ"],
      "gloss": "reckless / daredevil (ST)",
      "speaker": "Niaréla Elder",
      "text": "Nsan! Kárato!",
      "audio": "audio/bam/djelia_ch1_01_title.ogg",
      "mdfRef": "\\lx kárankarantɔ — téméraire"
    }
  ],
  "scenes": [
    {
      "id": "niarela-dawn",
      "title": "Niaréla Dawn Courtyard",
      "district": "Niaréla (Act 1 · Dawn)",
      "milestoneIndex": 0,
      "speakerId": "mama",
      "audio": "audio/bam/djelia_ch1_01_title.ogg",
      "stage": {
        "sky": ["#161E47", "#3A376E", "#A66549"],
        "actors": [
          { "characterId": "nsan", "x": 0.22, "y": 0.72 },
          { "characterId": "mama", "x": 0.72, "y": 0.72 }
        ],
        "props": ["blon-arch", "torch", "courtyard-gap"]
      },
      "paragraphs": [
        {
          "text": "Nsan! Kárato!",
          "gloss": "Nsan! Daredevil!",
          "audio": "audio/bam/djelia_ch1_01_title.ogg"
        }
      ],
      "morphemes": [
        {
          "form": "Kárato",
          "morphs": ["kára", "-tɔ"],
          "gloss": "reckless + ST"
        }
      ],
      "choices": [
        {
          "id": "ch-take-cord",
          "label": "Taa Màma Kɔrɔ fɛ",
          "gloss": "Step to Màma Kɔrɔ and take the Cord",
          "targetSceneId": "sentry-vault",
          "audio": "audio/bam/djelia_ch1_02_clause1.ogg",
          "conditions": [],
          "effects": [
            { "verb": "addStat", "args": { "key": "knots", "delta": 1 } },
            { "verb": "knot", "args": { "lexiconId": "bam-ch1-02-clause1" } }
          ]
        }
      ],
      "gate": null,
      "duel": null,
      "ending": false
    }
  ]
}
```

### 4.1 Gate & Duel Sub-Schemas (Optional Fields on `Scene`)
- **`gate`** (`null` or object):
  ```json
  {
    "id": "gate-first-blon",
    "mechanic": "call-and-answer",
    "title": "First Bùlon Gate",
    "prompt": "I ni sɔgɔma! Jɔn bɛ bùlon da la?",
    "promptGloss": "Good morning! Who stands at the gatehouse?",
    "audio": "audio/bam/djelia_ch1_03_prompt.ogg",
    "successSceneId": "kabaw-cistern",
    "options": [
      {
        "id": "ans-correct",
        "label": "Nba! Nsan bɛ yan — Màma Kɔrɔ ka kuma bɛ n bolo.",
        "gloss": "Respectful reply! Nsan is here — I carry Màma Kɔrɔ's testimony.",
        "audio": "audio/bam/djelia_ch1_03_ans_ok.ogg",
        "correct": true,
        "feedback": "The heavy banco bar lifts; the Knotted Memory-Cord awakens.",
        "effects": [
          { "verb": "setFlag", "args": { "key": "gate_open", "value": true } },
          { "verb": "setFlag", "args": { "key": "cord_unlocked", "value": true } },
          { "verb": "addStat", "args": { "key": "dusu", "delta": 15 } },
          { "verb": "addStat", "args": { "key": "knots", "delta": 1 } },
          { "verb": "knot", "args": { "lexiconId": "bam-ch1-03-blon-gate" } }
        ]
      }
    ]
  }
  ```
- **`duel`** (`null` or object):
  ```json
  {
    "id": "duel-dusu",
    "opponentId": "dusu",
    "title": "Grand Marché Proverbial Duel",
    "intro": "Kuma bɛ taa, nka kuma-kɔrɔ bɛ to kɛ́nɛ kàn.",
    "audio": "audio/bam/djelia_ch2_02_duel.ogg",
    "victorySceneId": "great-kene-finale",
    "victoryEffects": [
      { "verb": "setFlag", "args": { "key": "duel_won", "value": true } },
      { "verb": "addStat", "args": { "key": "knots", "delta": 1 } },
      { "verb": "knot", "args": { "lexiconId": "bam-ch2-02-proverbial-duel" } }
    ],
    "rounds": [
      {
        "call": "Dusu: « Kárato! I bɛ teliya, nka i tɛ kuma mɛn! »",
        "callGloss": "Daredevil! You move fast, but you do not listen to words!",
        "audio": "audio/bam/djelia_duel_r1.ogg",
        "options": [
          { "id": "r1-ok", "text": "N bɛ teliya, nka Màma Kɔrɔ ka kuma bɛ n dusu la.", "gloss": "I move fast, yet Màma Kɔrɔ's words live in my heart.", "correct": true, "feedback": "Dusu nods — your cadence holds." }
        ]
      }
    ]
  }
  ```

### 4.2 Mandatory `validateWorldIR(ir)` Invariants
1. `ir.schemaVersion === "1.0.0"`.
2. Non-empty strings for `id`, `title`, `lang`, `startSceneId`.
3. `scenes` is a non-empty array with unique `scene.id` values; `startSceneId` exists in `scenes`.
4. Every `choice.targetSceneId`, `gate.successSceneId`, and `duel.victorySceneId` resolves to an existing `scene.id`.
5. Every `scene.speakerId`, `stage.actors[].characterId`, and `duel.opponentId` (when non-null) resolves to an existing `character.id`.
6. Every `gate.options` has at least one `correct: true` option; every `duel.rounds[]` has at least one `correct: true` option.
7. Every `conditions[]` and `effects[]` entry has a non-empty string `verb` and an object `args`.

---

## 5. Locked Module Exports & Interfaces (Zero-Ambiguity Contract)

`engine-dev`, `karato-author`, and `chronicle-pub` build directly against these exact exports.

### 5.1 `engine/ir-schema.js`
```js
export const SCHEMA_VERSION = "1.0.0";
export class IRValidationError extends Error {
  /** @param {string} message @param {Array<{path:string, message:string}>} issues */
  constructor(message, issues = []) {}
}
/** @returns {{ valid: boolean, issues: Array<{path:string, message:string}> }} */
export function validateWorldIR(ir) {}
/** @throws {IRValidationError} @returns {object} validated IR */
export function assertValidWorldIR(ir) {}
```

### 5.2 `engine/plugin-registry.js`
```js
export class PluginRegistry {
  registerLanguagePack(pack) {}    // { code, name, keywords, normalizeText(s), validateMorpheme?(form, morphs) }
  getLanguagePack(code) {}         // returns pack or throws Error (no silent null)
  listLanguagePacks() {}           // returns string[] of registered ISO codes

  registerCondition(verb, fn) {}   // fn(state, args, ctx) => boolean
  evaluateCondition(cond, state, ctx) {}

  registerEffect(verb, fn) {}      // fn(state, args, ctx) => void (mutates cloned draft state)
  applyEffect(effect, draftState, ctx) {}

  registerCompiler(id, adapter) {} // { id, kind, compile(source, opts) => Promise<CompileResult> }
  getCompiler(id) {}
  listCompilers() {}

  registerRenderer(id, factory) {} // factory(options) => RendererContract
  getRenderer(id) {}
  listRenderers() {}
}

export const BAM_LANGUAGE_PACK = { code: "bam", /* Bambara + EN/FR aliases, NFC tone-strip normalizer */ };
export function createDefaultRegistry() {} // pre-loads BAM_LANGUAGE_PACK + core conditions/effects
```
**Built-in Condition Verbs:** `hasFlag({ key })`, `notFlag({ key })`, `statAtLeast({ key, value })`, `statAtMost({ key, value })`, `hasKnot({ lexiconId })`.  
**Built-in Effect Verbs:** `setFlag({ key, value })`, `addStat({ key, delta, min?, max? })`, `setStat({ key, value })`, `knot({ lexiconId })`, `log({ text, tone? })`.

### 5.3 `engine/compiler.js`
```js
export class CompileError extends Error {
  constructor(message, diagnostics = []) {}
}
export class DeterministicMali13Compiler {
  constructor(registry) {}
  /** @returns {Promise<{ ok: boolean, ir: object|null, diagnostics: Array<{line:number, severity:string, message:string}>, provenance: object }>} */
  async compile(sourceText, options = {}) {}
}
export class CodingAgentCompilerAdapter {
  /** @param {{ id?: string, registry: PluginRegistry, invokeAgent: (promptPayload, signal) => Promise<string|object>, timeoutMs?: number, maxRetries?: number }} config */
  constructor(config) {}
  buildPromptPayload(sourceText, options = {}) {}
  async compile(sourceText, options = {}) {}
}
export async function compileWorld(sourceText, { registry, compilerId = "deterministic-mali13", lang = "bam", assetBase } = {}) {}
```
*Design rule:* `CodingAgentCompilerAdapter` MUST enforce `timeoutMs` (default `15000` via `AbortController`) and bounded `maxRetries` (default `1`, never blind retry), and MUST pass every returned candidate through `validateWorldIR(ir)` before returning `ok: true`.

### 5.4 `engine/runtime.js`
Pure, zero-DOM deterministic state machine obeying **Command-Query Separation (CQS)**:
```js
export class GameRuntime {
  /** @param {object} worldIR @param {{ registry?: PluginRegistry, maxHistory?: number }} [options] */
  constructor(worldIR, options = {}) {}

  // --- Queries (pure, zero side effects) ---
  getWorld() {}                  // returns validated WorldIR
  getSnapshot() {}               // returns deep-cloned serializable snapshot { schemaVersion, worldId, sceneId, stats, flags, knots, log, activeDuel, completed, stepCount }
  getCurrentScene() {}           // returns current scene object
  getAvailableChoices() {}       // returns choices filtered by registry conditions
  getMemoryCord() {}             // returns array of collected lexicon entries
  canRewind() {}                 // boolean

  // --- Commands (mutate state, emit event, return void or transition receipt) ---
  start() {}                     // initializes state at startSceneId and notifies subscribers
  choose(choiceId) {}            // validates availability, applies effects, transitions scene, pushes undo frame
  submitGate(optionId) {}        // evaluates gate option; on correct applies effects & advances to successSceneId
  submitDuelOption(optionId) {}  // evaluates active duel round; advances round or completes duel to victorySceneId
  rewind() {}                    // pops last history frame (Sundial Rewind, bounded by maxHistory=32)
  reset() {}                     // restores initialState at startSceneId
  loadSnapshot(snapshot) {}      // validates schemaVersion + worldId + sceneId and restores state

  // --- Subscriptions ---
  subscribe(listener) {}         // listener(event) where event = { type, snapshot, detail }; returns unsubscribe()
}
```

### 5.5 `engine/renderers/newsprint-stage.js` & `engine/renderers/canvas-stage.js`
Both renderers implement the exact same `RendererContract`:
```js
export class NewsprintStageRenderer {
  constructor({ audioAdapter, storageAdapter, showGlosses = false } = {}) {}
  mount(container, runtime) {}
  render(snapshot) {}
  setShowGlosses(enabled) {}
  unmount() {}
}

export class CanvasStageRenderer {
  constructor({ audioAdapter, storageAdapter, width = 960, height = 540 } = {}) {}
  mount(container, runtime) {}
  render(snapshot) {}
  unmount() {}
}
```

### 5.6 `engine/adapters/audio.js` & `engine/adapters/storage.js`
```js
// adapters/audio.js
export class BrowserAudioAdapter {
  constructor({ assetBase = "../../assets/mande_karato" } = {}) {}
  resolveUrl(relPath) {}
  async playStem(relPath, { fallbackPitch = 349.23 } = {}) {}
  playChime(freq = 392) {}
  playRewind() {}
  setSlowMode(enabled) {}
  setMuted(enabled) {}
  startAmbientKora() {}
  stopAmbientKora() {}
}
export class NullAudioAdapter { /* headless no-op recording played stems for tests */ }

// adapters/storage.js
export class BrowserStorageAdapter {
  constructor({ namespace = "sebeni_ed9_engine_v1" } = {}) {}
  save(worldId, snapshot) {}     // checks schemaVersion === "1.0.0"
  load(worldId) {}               // returns validated snapshot or null if absent
  clear(worldId) {}
}
export class MemoryStorageAdapter { /* in-memory Map implementation for headless tests */ }
```

---

## 6. Runtime / Interaction Flow

1. **Static Boot (0 network API calls):** Page loads `karato/world.ir.json` (and optionally `karato/mande-karato.mali13.md` for the live Studio editor) via relative `fetch()`.
2. **Runtime Instantiation:** `createDefaultRegistry()` → `new GameRuntime(worldIR, { registry })` → `runtime.start()`.
3. **Renderer Attachment:** Either `NewsprintStageRenderer` or `CanvasStageRenderer` (or both switched live via a stage toggle) calls `mount(container, runtime)` and subscribes to `runtime.subscribe(...)`.
4. **Player Action Loop:** User clicks a choice / gate option / duel reply → Renderer calls `runtime.choose(...)` / `runtime.submitGate(...)` / `runtime.submitDuelOption(...)` → `GameRuntime` validates invariants, clones & mutates state, records bounded history (`maxHistory: 32`), emits `{ type, snapshot, detail }` → Renderer updates DOM/Canvas, `BrowserAudioAdapter.playStem(...)` plays the corresponding `.ogg` stem (ducking Kora if active), and `BrowserStorageAdapter.save(...)` persists the versioned snapshot.
5. **Live Authoring / Recompile Loop (Studio):** Author edits `.mali13.md` in the live editor and clicks **Compile & Run** → `DeterministicMali13Compiler.compile(source)` validates and emits a fresh `WorldIR v1.0.0` → Engine mounts a new `GameRuntime(ir)` immediately with zero backend latency.

---

## 7. Extensibility Contract (Layer 4)

Adding a new MALI13 language (e.g., Fulfulde `ful`, Koyraboro Senni `ses`, Hassaniya `mey`, Bomu `bmq`), a new mechanic, a new renderer, or a new coding-agent compiler requires **zero modifications** to `ir-schema.js` or `runtime.js`:

1. **New MALI13 Language Pack:** Call `registry.registerLanguagePack({ code: "ful", name: "Fulfulde", keywords: { ... }, normalizeText })`. The compiler automatically recognizes its native headings/directives while preserving `WorldIR v1.0.0` compatibility.
2. **New Mechanic Verbs:** Call `registry.registerCondition("stealthClear", ...)` and `registry.registerEffect("triggerAlert", ...)`. Any `.mali13.md` script can immediately invoke `@ni: stealthClear()` and `@kɛ: triggerAlert()`.
3. **New Renderer:** Call `registry.registerRenderer("threejs-3d", (opts) => new ThreeStageRenderer(opts))`. It consumes the exact same `GameRuntime` snapshots and commands.
4. **New Coding-Agent Compiler:** Instantiate `new CodingAgentCompilerAdapter({ id: "antigravity-agent", registry, invokeAgent })` and call `registry.registerCompiler(...)`. Because `validateWorldIR(ir)` gates every output, malformed LLM JSON can never corrupt the runtime.

---

## 8. Physical / Deployment Architecture & Chronicle Compliance

- **Target Host:** Static GitHub Pages (`site/`). Zero server processes, zero secrets, zero automatic remote calls.
- **Edition Registration (`site/data/editions.json`):**
  - Lead Edition: `id: "vol-01-no-09"`, `short_title: "Edition No. 9"`, `issue_num: 11`, `is_edition: true`, `parent_edition: null`, `vol_issue: "VOL. I · NO. 9"`, `url: "editions/vol-01-no-09/index.html"`, `builds_on`: `vol-01-no-08`, `vol-01-no-07`, `vol-01-no-03`.
  - Companion Fullscreen Stage: `id: "ed9-karato-engine"`, `short_title: "Karato Engine Studio"`, `issue_num: null`, `is_edition: false`, `parent_edition: "vol-01-no-09"`, `vol_issue: "MALI13 ENGINE STUDIO"`, `url: "editions/vol-01-no-09/play.html"`, `builds_on`: `vol-01-no-09`, `ed8-karato-stage`.
- **Front Page Promotion (`site/index.html`):** Promote `vol-01-no-09` (`Edition No. 9`, `editions/vol-01-no-09/index.html`) as the Lead Dispatch while keeping Edition No. 8 and all prior issues intact in the Archive ledger.
- **Verification Gates:**
  1. `node --check` on every `.js` file under `site/editions/vol-01-no-09/engine/`.
  2. Headless Node.js + `pytest` unit/integration tests verifying: `validateWorldIR`, `DeterministicMali13Compiler` round-trip on `karato/mande-karato.mali13.md`, `CodingAgentCompilerAdapter` mock contract & timeout/validation rejection, `GameRuntime` full playthrough + Sundial Rewind determinism, and Layer 4 extensibility (custom `ful` language pack + custom verb).
  3. `python3 scripts/check_chronicle.py` passing with 0 errors.
  4. `/home/seb/sebenx/bin/python3 -m pytest -q tests/` passing with 0 failures.
