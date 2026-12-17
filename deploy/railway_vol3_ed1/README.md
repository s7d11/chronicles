# Railway Deployment — `veritas-ed1-api` (Vol. III, Edition No. 1)

## Service Architecture
- **Runtime**: Python 3.11 slim container running `uvicorn veritas_lab.server:app`
- **Persistent Volume**: Mounted at `/data` (`VERITAS_DATA_DIR=/data`) for crash-safe JSONL ledgers and atomic `checkpoint.json`
- **Public Read-Only Endpoints**:
  - `GET /api/vol3/health`
  - `GET /api/vol3/state`
  - `GET /api/vol3/stream` (SSE with `X-Accel-Buffering: no`)
  - `GET /api/vol3/receipts`
  - `GET /api/vol3/eliminations`
  - `GET /api/vol3/report/{en|fr}`
- **Admin Endpoints (`Authorization: Bearer $SWARM_ADMIN_TOKEN`)**:
  - `POST /api/vol3/admin/start` (defaults to `duration_seconds=36000` for a 10-hour live council)
  - `POST /api/vol3/admin/stop`
  - `POST /api/vol3/admin/swap-seat`
  - `POST /api/vol3/admin/sync-hf`

## Required Railway Environment Variables
- `ADOPTION_KEY`
- `NVIDIA_KEY`
- `HF_KEY`
- `SWARM_ADMIN_TOKEN`
- `VERITAS_DATA_DIR=/data`
- `VERITAS_HF_REPO_ID=s7d11/chronicles-vol3-ed1-veritas`
