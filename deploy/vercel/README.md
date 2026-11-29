# The Sebeni Chronicle · Vercel Serverless Primary API

Zero-fixed-cost Vercel Serverless API backing **The Sebeni Chronicle** (`https://s7d11.github.io/chronicles/`) across Volumes I & II without any Google Cloud Run containers or VMs.

## Endpoints
- `GET /` — Service manifest & dataset inventory
- **Edition No. 2 (3D Swarm Theater)**: `/api/health`, `/api/runs`, `/api/edition2.json`, `/api/stream?lang=...`
- **Edition No. 3 (SebeniProofs Observatory)**: `/api/ed3/health`, `/api/ed3/runs`, `/api/ed3/edition3.json`, `/api/ed3/stream?lang=...`
- **Edition No. 4 (Living Lexicon Village)**: `/api/ed4/status`, `/api/ed4/state?lang=...`, `/api/ed4/edition4.json`, `/api/ed4/stream?lang=...`
- **Volume II (Mali Conflict OSINT & Proofs)**:
  - `GET /api/vol2/meta`, `/api/vol2/exchanges`, `/api/vol2/hypotheses`, `/api/vol2/clusters`, `/api/vol2/proofs`, `/api/vol2/predictions`, `/api/vol2/incidents`, `/api/vol2/bundle`
  - `POST /api/vol2/step` (Bearer `SWARM_ADMIN_TOKEN` or `CRON_SECRET`) — runs a live Explorer/Theorist/Arbiter reasoning step via NVIDIA Build / OpenRouter `:free` and commits directly to Hugging Face (`s7d11/chronicles-vol2-mali`)
  - `GET /api/vol2-refresh` — Daily scheduled cron (`0 12 * * *`) triggering `advanceVol2ExchangeStep`

## Required Vercel Environment Variables
Set via `vercel env add` (never committed):
- `HF_KEY`
- `NVIDIA_KEY`
- `OPENROUTER`
- `SWARM_ADMIN_TOKEN`
- `CRON_SECRET`
