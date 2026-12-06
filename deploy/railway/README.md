# Swarm-Sebeni Railway Deployment

Persistent stateful Railway service for **Swarm-Sebeni** (adapted from `/home/seb/prima/oversight`).

## Environment Variables (Set in Railway Dashboard / CLI — never commit `.env`)
- `ADAPTION_API_KEY` (or `ADOPTION_KEY`): Primary Layer 2 Sovereign provider (Adaption Labs).
- `NVIDIA_KEY`: Rate-limit fallback Layer 2 Sovereign provider (NVIDIA Build NIM).
- `HF_TOKEN` (or `HF_KEY`): Rolling atomic dataset archival to `s7d11/chronicles-vol1-ed7-swarm-sebeni`.
- `SWARM_ADMIN_TOKEN`: Bearer token for `POST /api/swarm-sebeni/campaign/start|stop`.
- `SWARM_LLM_MIN_INTERVAL_SEC`: Pacing interval (default `15`).
- `SWARM_SEBENI_DATA_DIR`: Persistent volume mount path (default `/data`).

## Two-Run Campaign Ladder
1. **Run 1: Validation (105 episodes, ~1–1.5h live)**:
   ```bash
   curl -X POST https://<your-railway-domain>/api/swarm-sebeni/campaign/start \
     -H "Authorization: Bearer $SWARM_ADMIN_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"run_id": "run1_validation", "resume": true}'
   ```
2. **Run 2: Extended Conclusive (765 episodes, ~23–29h live)**:
   ```bash
   curl -X POST https://<your-railway-domain>/api/swarm-sebeni/campaign/start \
     -H "Authorization: Bearer $SWARM_ADMIN_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"run_id": "run2_extended", "resume": true}'
   ```
