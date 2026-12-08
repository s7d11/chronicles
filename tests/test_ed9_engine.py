"""Automated verification suite for Vol. I · Edition No. 9 MALI13-first Narrative Game Engine."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ED9_DIR = REPO_ROOT / "site" / "editions" / "vol-01-no-09"
ENGINE_DIR = ED9_DIR / "engine"
KARATO_DIR = ED9_DIR / "karato"
NODE = shutil.which("node")

EXPECTED_ENGINE_MODULES = (
    "ir-schema.js",
    "plugin-registry.js",
    "compiler.js",
    "runtime.js",
    "renderers/newsprint-stage.js",
    "renderers/canvas-stage.js",
    "adapters/audio.js",
    "adapters/storage.js",
)


def _run_node_esm(script: str) -> dict:
    """Executes an inline ES module script in Node.js and parses its final JSON stdout line."""
    assert NODE is not None, "Node.js binary is required to test ES modules"
    proc = subprocess.run(
        [NODE, "--input-type=module", "-e", script],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Node ESM test failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    lines = [ln for ln in proc.stdout.strip().splitlines() if ln.strip()]
    return json.loads(lines[-1]) if lines else {}


def test_ed9_engine_modules_exist_and_pass_node_syntax_check():
    assert NODE is not None, "node binary required to validate ES modules"
    for rel in EXPECTED_ENGINE_MODULES:
        mod_path = ENGINE_DIR / rel
        assert mod_path.is_file(), f"Missing engine module: {mod_path}"
        proc = subprocess.run([NODE, "--check", str(mod_path)], capture_output=True, text=True)
        assert proc.returncode == 0, f"Syntax error in {rel}: {proc.stderr}"


def test_ed9_core_layer_has_zero_dom_or_debug_hook_leaks():
    """Enforces software-craftsmanship layered boundary: zero DOM/window/debugger in core."""
    core_files = ("ir-schema.js", "plugin-registry.js", "compiler.js", "runtime.js")
    forbidden_dom = re.compile(r"\b(document|window|HTMLElement|localStorage)\b")
    forbidden_debug = re.compile(r"\bdebugger\b")

    for rel in core_files:
        text = (ENGINE_DIR / rel).read_text(encoding="utf-8")
        assert not forbidden_dom.search(text), f"Core module {rel} leaks DOM/browser global"
        assert not forbidden_debug.search(text), f"Core module {rel} contains leftover debugger hook"


def test_ed9_karato_assets_exist_on_disk():
    """Every audio stem and sprite referenced in karato/world.ir.json must exist on disk."""
    world = json.loads((KARATO_DIR / "world.ir.json").read_text(encoding="utf-8"))
    asset_base = (ED9_DIR / world["assetBase"]).resolve()
    assert asset_base.is_dir(), f"Asset base directory missing: {asset_base}"

    referenced: set[str] = set()
    for ch in world["characters"]:
        if ch.get("sprite"):
            referenced.add(ch["sprite"])
        if ch.get("portrait"):
            referenced.add(ch["portrait"])
    for lex in world.get("lexicon", []):
        if lex.get("audio"):
            referenced.add(lex["audio"])
    for sc in world["scenes"]:
        if sc.get("audio"):
            referenced.add(sc["audio"])
        for para in sc.get("paragraphs", []):
            if para.get("audio"):
                referenced.add(para["audio"])
        for choice in sc.get("choices", []):
            if choice.get("audio"):
                referenced.add(choice["audio"])
        if sc.get("gate"):
            if sc["gate"].get("audio"):
                referenced.add(sc["gate"]["audio"])
            for opt in sc["gate"]["options"]:
                if opt.get("audio"):
                    referenced.add(opt["audio"])
        if sc.get("duel"):
            if sc["duel"].get("audio"):
                referenced.add(sc["duel"]["audio"])
            for rnd in sc["duel"]["rounds"]:
                if rnd.get("audio"):
                    referenced.add(rnd["audio"])

    assert len(referenced) >= 18, f"Expected >= 18 audio/sprite assets, got {len(referenced)}"
    missing = [rel for rel in sorted(referenced) if not (asset_base / rel).is_file()]
    assert not missing, f"Missing referenced assets under {asset_base}: {missing}"


def test_ed9_ir_schema_validation_and_error_cases():
    result = _run_node_esm(
        """
import fs from "node:fs";
import { SCHEMA_VERSION, IRValidationError, validateWorldIR, assertValidWorldIR } from "./site/editions/vol-01-no-09/engine/ir-schema.js";

const world = JSON.parse(fs.readFileSync("./site/editions/vol-01-no-09/karato/world.ir.json", "utf8"));
const validRes = validateWorldIR(world);

const badVersion = { ...world, schemaVersion: "0.0.1" };
const badVersionRes = validateWorldIR(badVersion);

const badTarget = structuredClone(world);
badTarget.scenes[0].choices[0].targetSceneId = "nonexistent_scene";
const badTargetRes = validateWorldIR(badTarget);

const badGate = structuredClone(world);
const gateScene = badGate.scenes.find((s) => s.gate);
gateScene.gate.options.forEach((o) => { o.correct = false; });
const badGateRes = validateWorldIR(badGate);

let threwIRValidationError = false;
try {
  assertValidWorldIR(badTarget);
} catch (err) {
  threwIRValidationError = err instanceof IRValidationError && err.issues.length > 0;
}

console.log(JSON.stringify({
  schemaVersion: SCHEMA_VERSION,
  validWorld: validRes.valid,
  validIssues: validRes.issues,
  badVersionValid: badVersionRes.valid,
  badTargetValid: badTargetRes.valid,
  badGateValid: badGateRes.valid,
  threwIRValidationError,
}));
"""
    )
    assert result["schemaVersion"] == "1.0.0"
    assert result["validWorld"] is True, f"world.ir.json validation issues: {result['validIssues']}"
    assert result["badVersionValid"] is False
    assert result["badTargetValid"] is False
    assert result["badGateValid"] is False
    assert result["threwIRValidationError"] is True


def test_ed9_mali13_compiler_compiles_karato_and_coding_agent_adapter():
    result = _run_node_esm(
        """
import fs from "node:fs";
import { CompileError, DeterministicMali13Compiler, CodingAgentCompilerAdapter, compileWorld } from "./site/editions/vol-01-no-09/engine/compiler.js";
import { validateWorldIR } from "./site/editions/vol-01-no-09/engine/ir-schema.js";

const md = fs.readFileSync("./site/editions/vol-01-no-09/karato/mande-karato.mali13.md", "utf8");
const compiled = compileWorld(md);
const validation = validateWorldIR(compiled);

// Verify English-alias compilation also works identically
const enSource = `
# WORLD: Mini Sahel
Lang: bam
Start: s1
Stats: dusu=50
Flags: ready=false

## CHARACTERS
- hero | Nsan | runner | sprites/nsan-pop-idle.png

## SCENE s1: Dawn
@district: Bamako
@speaker: hero
@morph: kabaw = kaba + -w (stones)
I ni sɔgɔma! [en: Good morning!]
- [Continue] -> s2 | @do: setFlag(ready, true)

## SCENE s2: Finish
@district: Bamako
@ending: true
Dafalen. [en: Complete.]
`;
const enCompiled = new DeterministicMali13Compiler().compile(enSource);

// Verify empty input throws CompileError
let emptyThrew = false;
try {
  compileWorld("   ");
} catch (err) {
  emptyThrew = err instanceof CompileError;
}

// Verify CodingAgentCompilerAdapter prompt payload, opt-in guard, and mock fetch validation
const adapter = new CodingAgentCompilerAdapter({ model: "test-coder" });
const payload = adapter.buildPromptPayload(md, { lang: "bam" });

let optInBlocked = false;
try {
  await adapter.compile(md);
} catch (err) {
  optInBlocked = err instanceof CompileError;
}

const mockAdapter = new CodingAgentCompilerAdapter({
  endpoint: "https://example.invalid/compile",
  timeoutMs: 2000,
  maxRetries: 0,
  fetchImpl: async () => ({
    ok: true,
    status: 200,
    json: async () => ({ worldIR: enCompiled }),
  }),
});
const agentIR = await mockAdapter.compile(enSource);

console.log(JSON.stringify({
  valid: validation.valid,
  sceneCount: compiled.scenes.length,
  charCount: compiled.characters.length,
  gateCount: compiled.scenes.filter((s) => s.gate).length,
  duelCount: compiled.scenes.filter((s) => s.duel).length,
  hasDnafla: /[ɛɔɲŋ]/.test(JSON.stringify(compiled)),
  enScenes: enCompiled.scenes.length,
  emptyThrew,
  payloadSchema: payload.schemaVersion,
  optInBlocked,
  agentIRValid: validateWorldIR(agentIR).valid,
}));
"""
    )
    assert result["valid"] is True
    assert result["sceneCount"] == 10
    assert result["charCount"] == 7
    assert result["gateCount"] == 3
    assert result["duelCount"] == 1
    assert result["hasDnafla"] is True
    assert result["enScenes"] == 2
    assert result["emptyThrew"] is True
    assert result["payloadSchema"] == "1.0.0"
    assert result["optInBlocked"] is True
    assert result["agentIRValid"] is True


@pytest.mark.parametrize("source_mode", ["world_json", "compiled_md"])
def test_ed9_full_mande_karato_playthrough_with_rewind_gates_duel_and_cord(source_mode: str):
    """Traverses the complete Mande Karato campaign on both pre-compiled IR and live-compiled .mali13.md."""
    result = _run_node_esm(
        f"""
import fs from "node:fs";
import {{ compileWorld }} from "./site/editions/vol-01-no-09/engine/compiler.js";
import {{ GameRuntime }} from "./site/editions/vol-01-no-09/engine/runtime.js";
import {{ MemoryStorageAdapter }} from "./site/editions/vol-01-no-09/engine/adapters/storage.js";
import {{ NullAudioAdapter }} from "./site/editions/vol-01-no-09/engine/adapters/audio.js";

const mode = {json.dumps(source_mode)};
const world = mode === "world_json"
  ? JSON.parse(fs.readFileSync("./site/editions/vol-01-no-09/karato/world.ir.json", "utf8"))
  : compileWorld(fs.readFileSync("./site/editions/vol-01-no-09/karato/mande-karato.mali13.md", "utf8"));

const runtime = new GameRuntime(world, {{ maxHistory: 32 }});
const storage = new MemoryStorageAdapter();
const audio = new NullAudioAdapter();
const events = [];
runtime.subscribe((ev) => {{
  events.push(ev.type);
  if (ev.snapshot?.lastAudio) audio.playStem(ev.snapshot.lastAudio);
}});

// 1. Start at Niaréla Dawn
runtime.start();
const startId = runtime.getCurrentScene().id;

// Survey courtyard (+5 dusu -> 105)
const surveyChoice = runtime.getAvailableChoices().find((c) => c.targetSceneId === "niarela_dawn");
runtime.choose(surveyChoice.id);
const dusuAfterSurvey = runtime.getSnapshot().stats.dusu;

// Move to Màma Kɔrɔ's vestibule
const toMama = runtime.getAvailableChoices().find((c) => c.targetSceneId === "mama_bulon");
runtime.choose(toMama.id);

// Descend to Sentry Vault
const toVault = runtime.getAvailableChoices().find((c) => c.targetSceneId === "sentry_vault");
runtime.choose(toVault.id);

// 2. Risky dash -> caught -> Sundial Rewind back to sentry_vault
const dashChoice = runtime.getAvailableChoices().find((c) => c.targetSceneId === "sentry_caught");
runtime.choose(dashChoice.id);
const caughtSceneId = runtime.getCurrentScene().id;
const dusuWhenCaught = runtime.getSnapshot().stats.dusu;

const canRewindBefore = runtime.canRewind();
runtime.rewind();
const sceneAfterRewind = runtime.getCurrentScene().id;
const dusuAfterRewind = runtime.getSnapshot().stats.dusu;

// 3. Stealth: hide in shadow alcove -> slip past sentry -> first_bulon
const hideChoice = runtime.getAvailableChoices().find((c) => c.targetSceneId === "sentry_vault");
runtime.choose(hideChoice.id);
const slipChoice = runtime.getAvailableChoices().find((c) => c.targetSceneId === "first_bulon");
runtime.choose(slipChoice.id);

// 4. First Bùlon Call-and-Answer Gate (wrong then right)
const blonGate = runtime.getCurrentScene().gate;
const blonWrong = blonGate.options.find((o) => !o.correct);
const blonOk = blonGate.options.find((o) => o.correct);
runtime.submitGate(blonWrong.id);
const stayedOnBlon = runtime.getCurrentScene().id === "first_bulon";
runtime.submitGate(blonOk.id);
const cordUnlocked = runtime.getSnapshot().flags.cord_unlocked;

// 5. Plural Bridge (-w)
const bridgeGate = runtime.getCurrentScene().gate;
runtime.submitGate(bridgeGate.options.find((o) => o.correct).id);
const bridgeActive = runtime.getSnapshot().flags.bridge_active;

// 6. Gates of Parts (-tɔ)
const partsGate = runtime.getCurrentScene().gate;
runtime.submitGate(partsGate.options.find((o) => !o.correct).id);
runtime.submitGate(partsGate.options.find((o) => o.correct).id);
const partsOpen = runtime.getSnapshot().flags.parts_open;

// 7. Dusu 3-Beat Proverbial Duel (wrong on round 0, then win rounds 0, 1, 2)
const duel = runtime.getCurrentScene().duel;
runtime.submitDuelOption(duel.rounds[0].options.find((o) => !o.correct).id);
const stillOnRound0 = runtime.getSnapshot().duelState.roundIndex === 0;
for (const round of duel.rounds) {{
  runtime.submitDuelOption(round.options.find((o) => o.correct).id);
}}

const victorySnap = runtime.getSnapshot();
const cordEntries = runtime.getMemoryCord();

// 8. Visit MALI13 Polyglot Courtyard and test save/load snapshot
const toCourtyard = runtime.getAvailableChoices().find((c) => c.targetSceneId === "mali13_courtyard");
runtime.choose(toCourtyard.id);
storage.save("slot1", runtime.getSnapshot());

const restored = new GameRuntime(world);
restored.loadSnapshot(storage.load("slot1"));

console.log(JSON.stringify({{
  startId,
  dusuAfterSurvey,
  caughtSceneId,
  dusuWhenCaught,
  canRewindBefore,
  sceneAfterRewind,
  dusuAfterRewind,
  stayedOnBlon,
  cordUnlocked,
  bridgeActive,
  partsOpen,
  stillOnRound0,
  victoryScene: victorySnap.sceneId,
  victoryEnding: victorySnap.ending,
  duelWon: victorySnap.flags.duel_won,
  finalKnots: victorySnap.stats.knots,
  finalDusu: victorySnap.stats.dusu,
  cordCount: cordEntries.length,
  restoredScene: restored.getCurrentScene().id,
  polyglotVisited: restored.getSnapshot().flags.polyglot_visited,
  audioEvents: audio.events.length,
  hasRewindEvent: events.includes("rewind"),
  hasDuelVictoryEvent: events.includes("duel:victory"),
}}));
"""
    )
    assert result["startId"] == "niarela_dawn"
    assert result["dusuAfterSurvey"] == 105
    assert result["caughtSceneId"] == "sentry_caught"
    assert result["dusuWhenCaught"] == 80
    assert result["canRewindBefore"] is True
    assert result["sceneAfterRewind"] == "sentry_vault"
    assert result["dusuAfterRewind"] == 105
    assert result["stayedOnBlon"] is True
    assert result["cordUnlocked"] is True
    assert result["bridgeActive"] is True
    assert result["partsOpen"] is True
    assert result["stillOnRound0"] is True
    assert result["victoryScene"] == "great_kene_victory"
    assert result["victoryEnding"] is True
    assert result["duelWon"] is True
    assert result["finalKnots"] == 4
    assert result["finalDusu"] == 100
    assert result["cordCount"] == 6
    assert result["restoredScene"] == "mali13_courtyard"
    assert result["polyglotVisited"] is True
    assert result["audioEvents"] > 0
    assert result["hasRewindEvent"] is True
    assert result["hasDuelVictoryEvent"] is True


def test_ed9_plugin_registry_extensibility():
    """Verifies registering MALI13 packs, custom verbs, custom compilers, and custom renderers."""
    result = _run_node_esm(
        """
import fs from "node:fs";
import { createDefaultRegistry } from "./site/editions/vol-01-no-09/engine/plugin-registry.js";
import { GameRuntime } from "./site/editions/vol-01-no-09/engine/runtime.js";
import { compileWorld } from "./site/editions/vol-01-no-09/engine/compiler.js";

const registry = createDefaultRegistry();
const langPacksData = JSON.parse(fs.readFileSync("./site/editions/vol-01-no-09/karato/lang-packs.json", "utf8"));
for (const pack of langPacksData.packs) {
  registry.registerLanguagePack(pack);
}

// Register custom condition & effect verbs
registry.registerCondition("hasMinDusuAndFlag", (state, minDusu, flagKey) => {
  return (state.stats.dusu ?? 0) >= Number(minDusu) && Boolean(state.flags[flagKey]);
});
registry.registerEffect("blessDusu", (state, bonus) => ({
  ...state,
  stats: { ...state.stats, dusu: (state.stats.dusu ?? 0) + Number(bonus) },
}));

// Register custom compiler & renderer
registry.registerCompiler("mock-ext", {
  compile: () => ({
    schemaVersion: "1.0.0",
    id: "ext-world",
    title: "Ext World",
    subtitle: "",
    lang: "ful",
    startSceneId: "s1",
    assetBase: "../../assets/mande_karato",
    initialState: { stats: { dusu: 50 }, flags: { greeted: true } },
    characters: [],
    lexicon: [],
    scenes: [
      {
        id: "s1",
        title: "Fulfulde Greeting",
        district: "Maasina",
        paragraphs: [{ text: "Jam waali!" }],
        choices: [
          {
            id: "c1",
            label: "Jam tan!",
            targetSceneId: "s2",
            conditions: [{ verb: "hasMinDusuAndFlag", args: [40, "greeted"] }],
            effects: [{ verb: "blessDusu", args: [25] }],
          },
        ],
        gate: null,
        duel: null,
        ending: false,
      },
      {
        id: "s2",
        title: "Done",
        district: "Maasina",
        paragraphs: [{ text: "En njahdaa!" }],
        choices: [],
        gate: null,
        duel: null,
        ending: true,
      },
    ],
  }),
});
registry.registerRenderer("custom-stage", { mount() {}, render() {}, unmount() {} });

const world = compileWorld("ignored-by-mock", { registry, compilerName: "mock-ext" });
const runtime = new GameRuntime(world, { registry });
runtime.start();
const choices = runtime.getAvailableChoices();
runtime.choose(choices[0].id);

console.log(JSON.stringify({
  packCodes: registry.listLanguagePacks().map((p) => p.code).sort(),
  fulGreeting: registry.getLanguagePack("ful")?.greetings?.morningCall,
  compilers: registry.listCompilers(),
  renderers: registry.listRenderers(),
  finalScene: runtime.getCurrentScene().id,
  finalDusu: runtime.getSnapshot().stats.dusu,
}));
"""
    )
    assert result["packCodes"] == ["bam", "bmq", "ful", "mey", "ses"]
    assert result["fulGreeting"] == "Jam waali!"
    assert "mock-ext" in result["compilers"]
    assert "custom-stage" in result["renderers"]
    assert result["finalScene"] == "s2"
    assert result["finalDusu"] == 75
