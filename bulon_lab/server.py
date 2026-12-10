"""Uninterruptible, Read-Only Public FastAPI + SSE Server for Vol. I · Edition No. 10.

Public Read-Only Surface (zero public pause/stop/interrupt endpoints):
  - `GET /api/ed10/health`
  - `GET /api/ed10/state`
  - `GET /api/ed10/stream`          (Server-Sent Events with Last-Event-ID / since_seq)
  - `GET /api/ed10/books/{lang}`    (paginated read-only manuscript viewer)

Admin-Only Lifecycle Control (Bearer SWARM_ADMIN_TOKEN):
  - `POST /api/ed10/admin/start`
  - `POST /api/ed10/admin/stop`
  - `POST /api/ed10/admin/sync-hf`
"""

from __future__ import annotations

import asyncio
import json
import os
import signal
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from bulon_lab.config import ED10_HF_REPO, LANGUAGE_SPECS, MALI13_LANGS, PAGES_PER_BOOK, SITE_DATA_DIR
from bulon_lab.harness import SebeniHarness
from bulon_lab.providers import BulonProviderRouter
from bulon_lab.store import BulonStore, EventBroadcaster
from bulon_lab.swarm import BulonSwarmOrchestrator


class AdminStartRequest(BaseModel):
    resume: bool = True
    languages: Optional[List[str]] = None
    target_pages_per_book: int = Field(default=PAGES_PER_BOOK, ge=1, le=PAGES_PER_BOOK)


class AdminSyncRequest(BaseModel):
    final_seal: bool = False


def create_app(
    *,
    data_dir: Optional[Path] = None,
    harness: Optional[SebeniHarness] = None,
    router: Optional[BulonProviderRouter] = None,
    hf_api: Optional[Any] = None,
    auto_resume: Optional[bool] = None,
    skip_pacing: bool = False,
) -> FastAPI:
    """FastAPI app factory compatible with `uvicorn bulon_lab.server:create_app --factory`."""
    resolved_auto_resume = (
        auto_resume
        if auto_resume is not None
        else (os.environ.get("BULON_AUTO_RESUME", "1").strip() != "0")
    )
    started_monotonic = time.monotonic()

    store = BulonStore(data_dir=data_dir)
    compaction_stats = store.compact_storage()
    broadcaster = EventBroadcaster(events_path=store.events_path)
    provider_router = router or BulonProviderRouter()
    sebeni_harness = harness or SebeniHarness()
    orchestrator = BulonSwarmOrchestrator(
        store=store,
        broadcaster=broadcaster,
        harness=sebeni_harness,
        router=provider_router,
        hf_api=hf_api,
        skip_pacing=skip_pacing,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        loop = asyncio.get_running_loop()
        broadcaster.bind_loop(loop)

        def _handle_sigterm(*_args: Any) -> None:
            orchestrator.request_stop()

        try:
            signal.signal(signal.SIGTERM, _handle_sigterm)
        except Exception:
            pass

        if resolved_auto_resume and not orchestrator.is_running:
            ckpt = store.load_checkpoint()
            if ckpt.get("status") == "running":
                orchestrator.start_background(export_static_dir=SITE_DATA_DIR)

        yield
        orchestrator.request_stop()

    app = FastAPI(
        title="The Great Bùlon Scriptorium — Edition No. 10 API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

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
    # Public Read-Only Surface (Zero Public Interrupt Controls)
    # ------------------------------------------------------------------

    @app.get("/api/ed10/health")
    async def health() -> Dict[str, Any]:
        ckpt = store.load_checkpoint()
        active_desks = [
            lang
            for lang, st in (ckpt.get("desk_statuses") or {}).items()
            if st in ("outlining", "drafting", "auditing", "repairing")
        ]
        return {
            "status": "ok",
            "service": "bulon-ed10",
            "schema": "edition10_bulon_v1",
            "read_only_public": True,
            "uptime_s": round(time.monotonic() - started_monotonic, 2),
            "ts": round(time.time(), 3),
            "campaign_status": ckpt.get("status", "idle"),
            "is_running": orchestrator.is_running,
            "active_desks": active_desks,
            "languages": list(MALI13_LANGS),
            "last_event_seq": broadcaster.last_seq,
            "last_error": orchestrator.last_error or ckpt.get("last_error"),
            "hf_repo": ED10_HF_REPO,
            "hf_sync": ckpt.get("hf_sync") or {},
            "data_dir": str(store.data_dir),
            "disk": store.disk_usage_mb(),
            "startup_compaction": compaction_stats,
            "providers": {
                "adaption_configured": provider_router.has_adaption_key,
                "nvidia_configured": provider_router.has_nvidia_key,
                "stats": dict(provider_router.stats),
            },
        }

    @app.get("/api/ed10/state")
    async def get_state() -> Dict[str, Any]:
        return store.build_state_snapshot(
            recent_events=broadcaster.recent(40),
            include_sample_pages=2,
        )

    @app.get("/api/ed10/stream")
    async def sse_stream(
        since_seq: int = Query(default=0, ge=0),
        max_events: Optional[int] = Query(default=None, ge=1, le=500),
        last_event_id: Optional[str] = Header(default=None, alias="Last-Event-ID"),
    ) -> StreamingResponse:
        """Read-only SSE live stream with `Last-Event-ID` and `?since_seq=` resync."""
        start_seq = since_seq
        if last_event_id and last_event_id.isdigit():
            start_seq = max(start_seq, int(last_event_id))

        async def _gen():
            sent = 0
            for ev in broadcaster.events_since(start_seq, limit=200):
                yield f"id: {ev['event_seq']}\nevent: {ev['type']}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
                sent += 1
                if max_events is not None and sent >= max_events:
                    return
            q = broadcaster.subscribe()
            try:
                while True:
                    try:
                        ev = await asyncio.wait_for(q.get(), timeout=15.0)
                        yield f"id: {ev['event_seq']}\nevent: {ev['type']}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
                        sent += 1
                        if max_events is not None and sent >= max_events:
                            return
                    except asyncio.TimeoutError:
                        yield f": keepalive {int(time.time())}\n\n"
            finally:
                broadcaster.unsubscribe(q)

        return StreamingResponse(
            _gen(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @app.get("/api/ed10/books/{lang}")
    async def get_book_pages(
        lang: str,
        page: int = Query(default=1, ge=1),
        limit: int = Query(default=10, ge=1, le=50),
    ) -> Dict[str, Any]:
        """Read-only paginated manuscript viewer for any of the 13 MALI13 books."""
        code = lang.strip().lower()
        if code not in LANGUAGE_SPECS:
            raise HTTPException(status_code=404, detail=f"Unknown MALI13 language: {lang!r}")
        spec = LANGUAGE_SPECS[code]
        all_pages = store.load_pages(code)
        total = len(all_pages)
        start = (page - 1) * limit
        sliced = all_pages[start : start + limit]
        return {
            "lang": code,
            "name": spec.name,
            "native_name": spec.native_name,
            "family": spec.family,
            "total_pages": total,
            "target_pages": PAGES_PER_BOOK,
            "page": page,
            "limit": limit,
            "pages": sliced,
        }

    # ------------------------------------------------------------------
    # Admin-Only Lifecycle Endpoints (Bearer SWARM_ADMIN_TOKEN)
    # ------------------------------------------------------------------

    @app.post("/api/ed10/admin/start", dependencies=[Depends(_require_admin)])
    async def admin_start(req: AdminStartRequest = AdminStartRequest()) -> Dict[str, Any]:
        if orchestrator.is_running:
            raise HTTPException(status_code=409, detail="Edition 10 swarm is already running")
        langs = req.languages if req.languages else list(MALI13_LANGS)
        for code in langs:
            if code not in LANGUAGE_SPECS:
                raise HTTPException(status_code=400, detail=f"Unsupported language: {code!r}")
        if not req.resume:
            store.reset_campaign()
            broadcaster.reset()
        orchestrator.start_background(
            languages=langs,
            target_pages_per_book=req.target_pages_per_book,
            export_static_dir=SITE_DATA_DIR,
        )
        return {
            "status": "started",
            "resume": req.resume,
            "languages": langs,
            "target_pages_per_book": req.target_pages_per_book,
        }

    @app.post("/api/ed10/admin/stop", dependencies=[Depends(_require_admin)])
    async def admin_stop() -> Dict[str, Any]:
        orchestrator.request_stop()
        return {"status": "stop_requested", "is_running": orchestrator.is_running}

    @app.post("/api/ed10/admin/sync-hf", dependencies=[Depends(_require_admin)])
    async def admin_sync_hf(req: AdminSyncRequest = AdminSyncRequest()) -> Dict[str, Any]:
        result = await asyncio.to_thread(
            orchestrator.trigger_hf_sync, final_seal=req.final_seal
        )
        return result

    return app
