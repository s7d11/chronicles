# The Sebeni Chronicle · Vercel Serverless Primary API

Zero-fixed-cost Vercel Serverless API backing **The Sebeni Chronicle** (`https://s7d11.github.io/chronicles/`) across Volumes I & II without any Google Cloud Run containers or VMs.

## Endpoints
- `GET /` — Service manifest & dataset inventory
- **Edition No. 2 (3D Swarm Theater)**: `/api/health`, `/api/runs`, `/api/edition2.json`, `/api/stream?lang=...`
- **Edition No. 3 (SebeniProofs Observatory)**: `/api/ed3/health`, `/api/ed3/runs`, `/api/ed3/edition3.json`, `/api/ed3/stream?lang=...`
- **Edition No. 4 (Living Lexicon Village)**: `/api/ed4/status`, `/api/ed4/state?lang=...`, `/api/ed4/edition4.json`, `/api/ed4/stream?lang=...`
- **Volume I · Edition No. 6 (Forward Grounding & Two-Agent Rule Induction across 9 Malian Languages)**:
  - `GET /api/vol1-ed6/state` — aggregated master `state.json` across `runs/<lang>.json` shards for the 9 canonical `sebeni` × `YazoPi/bible-pairs` languages (`bam`, `bmq`, `dts`, `ffm`, `kao`, `mwk`, `myk`, `spp`, `taq`; strictly excluding `bbo`, `box`, `mos`)
  - `GET /api/vol1-ed6/lang?lang=bam` — per-language live detail (`baseline.verses`, `induction.draft|critique|signoff|dialogue|rules`, `post_rule.verses`, `scorecard`, `rules_json`, `rules_md`, `hf_receipt`)
  - `GET /api/vol1-ed6/stream[?lang=bam&since=N]` — Server-Sent Events stream (`ed6_checkpoint`) from sharded `events/<lang>.jsonl` (or consolidated `events.jsonl`)
  - `POST /api/vol1-ed6/tick` — returns `403` (`locked: true`; public triggering is disabled so visitors observe live telemetry or replay sealed runs)
  - `POST /api/vol1-ed6/step` — Bearer-authenticated (`SWARM_ADMIN_TOKEN` / `CRON_SECRET`) orchestrator endpoint (`prepare_reset`, `launch`, per-language step `{ lang, step }`, and terminal `seal`) enforcing strict run-once immutability once sealed
- **Volume II · Edition No. 1 (Mali Conflict OSINT & Proofs)**:
  - `GET /api/vol2/meta`, `/api/vol2/exchanges`, `/api/vol2/hypotheses`, `/api/vol2/clusters`, `/api/vol2/proofs`, `/api/vol2/predictions`, `/api/vol2/incidents`, `/api/vol2/bundle`
  - `POST /api/vol2/tick` (30s cooldown) & `POST /api/vol2/step` (Bearer `SWARM_ADMIN_TOKEN` or `CRON_SECRET`) — runs a live Explorer/Theorist/Arbiter reasoning step via NVIDIA Build / OpenRouter `:free` and commits directly to Hugging Face (`s7d11/chronicles-vol2-mali`)
- **Volume II · Edition No. 2 (10-Agent Sahelian AI Social Impact Village)**:
  - `GET /api/vol2-ed2/state` — current 10-agent, 7-hub `village_state.json` snapshot (from `VOL2_ED2_STATE_REPO`)
  - `GET /api/vol2-ed2/exchanges[?episode=N]` — exchange transcript ledger from `exchanges.jsonl`
  - `GET /api/vol2-ed2/report` — `comprehensive_report.json` (`json` + `markdown` synthesis, or live preview before Episode 10)
  - `GET /api/vol2-ed2/stream[?episode=N]` — Server-Sent Events stream (`episode_checkpoint`)
  - `POST /api/vol2-ed2/tick` — public 15s-cooldown episode trigger advancing 2 concurrent peers + 1 Chair/Arbiter turn (`< 32s` total) across NVIDIA Build, Adaption Labs (`ADOPTION_KEY`), and explicit OpenRouter `:free` models (strictly blocking Vertex AI, Gemini models, and `openrouter/free` auto-routing while permitting open-weight `gemma-4-31b-it`)
  - `POST /api/vol2-ed2/step` — Bearer-authenticated (`SWARM_ADMIN_TOKEN` / `CRON_SECRET`) episode trigger (`minCooldownSec: 0`, supports `{ reset, episode }`)
- **Shared Hobby Cron**:
  - `GET /api/vol2-refresh` — Daily scheduled cron (`0 12 * * *`, preserving Vercel Hobby 1-cron limit) advancing both `advanceVol2ExchangeStep` (Vol. II Ed. 1) and `advanceVol2Ed2Episode` (Vol. II Ed. 2) via `Promise.allSettled`

## Required Vercel Environment Variables
Set via `vercel env add` (never committed):
- `HF_KEY`
- `NVIDIA_KEY`
- `ADOPTION_KEY` (Adaption Labs API key for `gemma-4-31b-it`, `qwen3.8-27b`, `glm-5.3-flash`)
- `OPENROUTER` (OpenRouter API key for explicit `:free` models only)
- `VOL1_ED6_STATE_REPO` (optional, defaults to `s7d11/chronicles-vol1-ed6-rules`)
- `VOL2_ED2_STATE_REPO` (optional, defaults to `s7d11/chronicles-vol2-ed2`)
- `SWARM_ADMIN_TOKEN`
- `CRON_SECRET`
