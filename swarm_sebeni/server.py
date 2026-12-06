"""Persistent Railway FastAPI Headless Server for Swarm-Sebeni Civilization Society.

Read-only public surface:
- Exposes health (with disk & error telemetry), campaign status, sealed states, and episode replays.
- Automatically compacts /data on startup so the volume never exhausts disk space (ENOSPC).
- Supports automated startup resume of interrupted campaigns when auto_resume=True.
- Zero public write/sandbox triggers; campaign start/stop require Bearer SWARM_ADMIN_TOKEN.
"""

from __future__ import annotations

import asyncio
import json
import os
import signal
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from swarm_sebeni import CAMPAIGN_PROFILES, LANGUAGES, LANGUAGE_META, SITE_DATA_DIR
from swarm_sebeni.campaign import CampaignOrchestrator
from swarm_sebeni.providers import ProviderRouter
from swarm_sebeni.store import CampaignStore
from swarm_sebeni.telemetry import EventBroadcaster


class CampaignStartRequest(BaseModel):
    run_id: str = "run1_validation"
    resume: bool = True
    max_episodes: Optional[int] = None
    ticks_override: Optional[int] = None


def create_app(
    *,
    data_dir: Optional[Path] = None,
    fst_dir: Path = SITE_DATA_DIR,
    provider_router: Optional[ProviderRouter] = None,
    auto_resume: bool = False,
) -> FastAPI:
    store = CampaignStore(data_dir=data_dir)
    compaction_stats = store.compact_storage()
    broadcaster = EventBroadcaster(events_path=store.runs_dir / "live.events.jsonl")
    router = provider_router or ProviderRouter()
    orchestrator = CampaignOrchestrator(
        store=store,
        broadcaster=broadcaster,
        provider_router=router,
        fst_dir=fst_dir,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        loop = asyncio.get_running_loop()
        broadcaster.bind_loop(loop)

        def _handle_sigterm(*_args):
            orchestrator.request_stop()

        try:
            signal.signal(signal.SIGTERM, _handle_sigterm)
        except Exception:
            pass

        # Automated resume on Railway startup if a campaign was interrupted mid-run
        if auto_resume and not orchestrator.is_running:
            for candidate_id in ("run2_extended", "run1_validation"):
                ckpt = store.load_checkpoint(candidate_id)
                if ckpt and ckpt.get("status") == "running" and ckpt.get("schema") == "civilization_society_v2":
                    orchestrator.start_background(
                        candidate_id,
                        resume=True,
                        export_static_dir=SITE_DATA_DIR,
                    )
                    break

        yield
        orchestrator.request_stop()

    app = FastAPI(
        title="Swarm-Sebeni Civilization Society Railway API",
        version="2.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    # Expose internals for testing
    app.state.store = store
    app.state.broadcaster = broadcaster
    app.state.orchestrator = orchestrator

    def _require_admin(authorization: Optional[str] = Header(default=None)) -> None:
        expected = os.environ.get("SWARM_ADMIN_TOKEN", "").strip()
        if not expected:
            raise HTTPException(status_code=503, detail="SWARM_ADMIN_TOKEN not configured")
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing Bearer token")
        token = authorization.split(" ", 1)[1].strip()
        if token != expected:
            raise HTTPException(status_code=403, detail="Invalid admin token")

    # ------------------------------------------------------------------
    # Public Read-Only Endpoints (Headless Telemetry & Snapshot Replay)
    # ------------------------------------------------------------------
    @app.get("/api/swarm-sebeni/health")
    async def health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "service": "swarm-sebeni",
            "schema": "civilization_society_v2",
            "ts": round(time.time(), 3),
            "languages": list(LANGUAGES),
            "active_run_id": orchestrator.active_run_id,
            "is_running": orchestrator.is_running,
            "last_error": orchestrator.last_error,
            "last_event_seq": broadcaster.last_seq,
            "data_dir": str(store.data_dir),
            "disk": store.disk_usage_mb(),
            "startup_compaction": compaction_stats,
            "providers": {
                "adaption_configured": bool(router.adaption_key),
                "nvidia_configured": bool(router.nvidia_key),
                "stats": dict(router.stats),
            },
        }

    @app.get("/api/swarm-sebeni/campaigns")
    async def list_campaigns() -> Dict[str, Any]:
        """List both Run 1 (Validation) and Run 2 (Extended Conclusive) status & replay info."""
        items = []
        for run_id, prof in CAMPAIGN_PROFILES.items():
            ckpt = store.load_checkpoint(run_id)
            items.append({
                "run_id": run_id,
                "schema": ckpt.get("schema", "legacy") if ckpt else None,
                "title": prof.title,
                "description": prof.description,
                "status": ckpt.get("status", "not_started") if ckpt else "not_started",
                "completed_episodes": ckpt.get("completed_episodes", 0) if ckpt else 0,
                "total_episodes": ckpt.get("total_episodes", 0) if ckpt else 0,
                "current_episode": ckpt.get("current_episode") if ckpt else None,
                "has_verdict": bool(ckpt and ckpt.get("verdict")),
                "last_error": ckpt.get("last_error") if ckpt else None,
            })
        return {
            "languages": LANGUAGE_META,
            "active_run_id": orchestrator.active_run_id,
            "is_running": orchestrator.is_running,
            "campaigns": items,
        }

    @app.get("/api/swarm-sebeni/campaigns/{run_id}/state")
    async def get_campaign_state(run_id: str) -> Dict[str, Any]:
        ckpt = store.load_checkpoint(run_id)
        if not ckpt:
            raise HTTPException(status_code=404, detail=f"No saved state for campaign {run_id!r}")
        return ckpt

    @app.get("/api/swarm-sebeni/campaigns/{run_id}/episodes/{ep_id}/replay")
    async def get_episode_replay(run_id: str, ep_id: str) -> Dict[str, Any]:
        ep = store.load_episode(run_id, ep_id)
        if not ep:
            raise HTTPException(status_code=404, detail=f"Episode {ep_id!r} not found in {run_id!r}")
        return ep

    @app.get("/api/swarm-sebeni/stream")
    async def sse_stream(
        since_seq: int = Query(default=0, ge=0),
        last_event_id: Optional[str] = Header(default=None, alias="Last-Event-ID"),
    ):
        """Read-only milestone SSE stream with Last-Event-ID / since_seq resync."""
        start_seq = since_seq
        if last_event_id and last_event_id.isdigit():
            start_seq = max(start_seq, int(last_event_id))

        async def _gen():
            for ev in broadcaster.events_since(start_seq, limit=200):
                yield f"id: {ev['event_seq']}\nevent: {ev['type']}\ndata: {json.dumps(ev)}\n\n"
            q = broadcaster.subscribe()
            try:
                while True:
                    try:
                        ev = await asyncio.wait_for(q.get(), timeout=15.0)
                        yield f"id: {ev['event_seq']}\nevent: {ev['type']}\ndata: {json.dumps(ev)}\n\n"
                    except asyncio.TimeoutError:
                        yield f": keepalive {int(time.time())}\n\n"
            finally:
                broadcaster.unsubscribe(q)

        return StreamingResponse(_gen(), media_type="text/event-stream")

    @app.websocket("/api/swarm-sebeni/ws")
    async def ws_stream(websocket: WebSocket, since_seq: int = Query(default=0, ge=0)):
        """Read-only milestone WebSocket stream with ?since_seq=N resync."""
        await websocket.accept()
        for ev in broadcaster.events_since(since_seq, limit=200):
            await websocket.send_json(ev)
        q = broadcaster.subscribe()
        try:
            while True:
                try:
                    ev = await asyncio.wait_for(q.get(), timeout=20.0)
                    await websocket.send_json(ev)
                except asyncio.TimeoutError:
                    await websocket.send_json({"type": "ping", "ts": round(time.time(), 3)})
        except WebSocketDisconnect:
            pass
        finally:
            broadcaster.unsubscribe(q)

    # ------------------------------------------------------------------
    # Admin-Only Campaign Controls (Bearer SWARM_ADMIN_TOKEN)
    # ------------------------------------------------------------------
    @app.post("/api/swarm-sebeni/campaign/start", dependencies=[Depends(_require_admin)])
    async def start_campaign(req: CampaignStartRequest) -> Dict[str, Any]:
        if req.run_id not in CAMPAIGN_PROFILES:
            raise HTTPException(status_code=400, detail=f"Unknown run_id {req.run_id!r}")
        if orchestrator.is_running:
            raise HTTPException(status_code=409, detail=f"Campaign {orchestrator.active_run_id} already running")
        orchestrator.start_background(
            req.run_id,
            resume=req.resume,
            max_episodes=req.max_episodes,
            ticks_override=req.ticks_override,
            export_static_dir=SITE_DATA_DIR,
        )
        return {"status": "started", "run_id": req.run_id, "resume": req.resume}

    @app.post("/api/swarm-sebeni/campaign/stop", dependencies=[Depends(_require_admin)])
    async def stop_campaign() -> Dict[str, Any]:
        orchestrator.request_stop()
        return {"status": "stop_requested", "active_run_id": orchestrator.active_run_id}

    return app


app = create_app(auto_resume=os.environ.get("SWARM_AUTO_RESUME", "1").strip() != "0")
