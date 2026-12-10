# Edition No. 10 — The Great Bùlon Scriptorium (Railway Deployment)

Uninterruptible, read-only public FastAPI + SSE service for **Vol. I · Edition No. 10 (Closing Finale): The Great Bùlon Scriptorium**, authoring **13 separate 20-page books (260 verified pages across MALI13, 1 full page per chapter across 20 chapters)** under the 6-gate deterministic `sebeni` harness and archiving continuously to Hugging Face Hub (`s7d11/chronicles-edition10-library`).

## 1. Persistent Volume

Attach a Railway Volume mounted at `/data` (`BULON_DATA_DIR=/data`).
All append-only per-language JSONL books (`books/<lang>.pages.jsonl`), assembled Markdown manuscripts (`books/<lang>.md`), atomic `checkpoint.json`, and bounded `live.events.jsonl` live under `/data`.

## 2. Environment Variables (Set in Railway Dashboard / CLI — Never Commit `.env`)

- `ADAPTION_API_KEY` (or `ADOPTION_KEY`): Primary Adaption Labs API key (Vol. I top-performer roster).
- `NVIDIA_KEY`: Fallback NVIDIA Build NIM API key.
- `HF_KEY` (or `HF_TOKEN`): Hugging Face Hub write token for `s7d11/chronicles-edition10-library`.
- `SWARM_ADMIN_TOKEN`: Bearer token gating `POST /api/ed10/admin/{start,stop,sync-hf}`.
- `BULON_DATA_DIR`: Persistent storage path (default `/data`).
- `BULON_AUTO_RESUME`: `1` (default) — automatically resumes an in-progress campaign after container restarts.
- `BULON_HF_SYNC_EVERY_PAGES`: Incremental HF checkpoint cadence in sealed pages (default `25`).

## 3. Public Read-Only Surface (Zero Public Interrupt Controls)

- `GET /api/ed10/health` — uptime, active desks, disk usage, HF sync receipt, provider stats.
- `GET /api/ed10/state` — global progress (`X / 260`), 13 language desks (`X / 20`), 5-domain breakdown, harness pass/repair/deduced telemetry.
- `GET /api/ed10/stream` — Server-Sent Events (SSE) live stream (`Last-Event-ID` & `?since_seq=` resync).
- `GET /api/ed10/books/{lang}?page=1&limit=10` — paginated read-only manuscript viewer.

## 4. Admin Lifecycle Controls (`Bearer $SWARM_ADMIN_TOKEN`)

Start or resume the 13-book campaign:
```bash
curl -X POST https://<your-railway-domain>/api/ed10/admin/start \
  -H "Authorization: Bearer $SWARM_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"resume": true}'
```

Trigger an on-demand Hugging Face Hub sync:
```bash
curl -X POST https://<your-railway-domain>/api/ed10/admin/sync-hf \
  -H "Authorization: Bearer $SWARM_ADMIN_TOKEN"
```

Request a clean checkpointed stop:
```bash
curl -X POST https://<your-railway-domain>/api/ed10/admin/stop \
  -H "Authorization: Bearer $SWARM_ADMIN_TOKEN"
```

## 5. Post-HF-Seal Shutdown Guide (Zero Data Loss)

Once all 13 books reach `20 / 20` pages (`260 / 260` total):
1. Verify `GET /api/ed10/state` reports `"status": "sealed_on_hf"` and `"total_pages": 260`, with a non-empty `hf_sync.last_sealed_at` timestamp.
2. Confirm `https://huggingface.co/datasets/s7d11/chronicles-edition10-library` contains:
   - `README.md` (with Dataset Viewer `configs:`)
   - `books/<lang>.md` and `books/<lang>.pages.jsonl` for all 13 MALI13 languages
   - `viewer_data/{books_pages,sentence_telemetry,language_progress,empirical_summary}.jsonl`
   - `reports/vol1_ed10_empirical_analysis.md` and `site_data/edition10_empirical.json`
3. Export the final static snapshot (`site/data/edition10_snapshot.json`) and empirical JSON (`site/data/edition10_empirical.json`) into GitHub Pages.
4. Safely stop or remove the Railway service — GitHub Pages (`bulon.html` and `index.html`) serves static-first snapshots with zero backend calls and links permanently to the Hugging Face archive.
