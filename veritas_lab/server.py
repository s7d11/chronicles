"""Read-Only Public FastAPI + SSE Live Server & Bearer-Gated Admin API for The Veritas Council."""

from __future__ import annotations

import asyncio
import hmac
import json
import os
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

from veritas_lab.application.orchestrator import VeritasCouncilOrchestrator
from veritas_lab.infrastructure.hf_repository import DEFAULT_HF_REPO_ID, VeritasHFRepository
from veritas_lab.infrastructure.llm_gateway import VeritasLLMGateway
from veritas_lab.infrastructure.store import CouncilStore, EventBroadcaster, utc_now_iso


class StartSessionRequest(BaseModel):
    duration_seconds: int = Field(default=36000, ge=60, le=86400)
    rounds_per_scenario: int = Field(default=2, ge=1, le=4)
    mode: str = Field(default="live_10h")
    sync_to_hf: bool = Field(default=True)
    use_llm_referee: bool = Field(default=True)
    reset_store: bool = Field(default=False)
    pacing_sleep_cap: float = Field(default=25.0, ge=0.0, le=120.0)


class SwapSeatRequest(BaseModel):
    seat_id: str
    character_name: Optional[str] = None
    character_title: Optional[str] = None
    affiliation: Optional[str] = None
    bio: Optional[str] = None
    model_slot: Optional[str] = None


def create_app(
    *,
    data_dir: Optional[str | Path] = None,
    hf_repo_id: Optional[str] = None,
    gateway: Optional[VeritasLLMGateway] = None,
    hf_repo: Optional[VeritasHFRepository] = None,
    admin_token: Optional[str] = None,
    proof_dir: str | Path = "proofs/veritas_council_proofs",
) -> FastAPI:
    resolved_dir = Path(data_dir or os.environ.get("VERITAS_DATA_DIR", "/data" if os.path.isdir("/data") else "data/vol3_ed1"))
    resolved_hf_id = hf_repo_id or os.environ.get("VERITAS_HF_REPO_ID", DEFAULT_HF_REPO_ID)
    resolved_railway_url = os.environ.get("VERITAS_PUBLIC_API_URL", "")

    store = CouncilStore(resolved_dir)
    broadcaster = EventBroadcaster(max_queue_size=128)
    gw = gateway or VeritasLLMGateway()
    hf = hf_repo if hf_repo is not None else (
        VeritasHFRepository(repo_id=resolved_hf_id) if os.environ.get("HF_KEY") else None
    )
    orchestrator = VeritasCouncilOrchestrator(
        store=store,
        gateway=gw,
        broadcaster=broadcaster,
        hf_repo=hf,
        hf_repo_id=resolved_hf_id,
        railway_api_base=resolved_railway_url,
        proof_dir=proof_dir,
    )

    app = FastAPI(
        title="The Sebeni Chronicle — Vol. III Edition No. 1: The Veritas Council API",
        version="3.1.0",
    )
    app.state.store = store
    app.state.broadcaster = broadcaster
    app.state.orchestrator = orchestrator
    app.state.hf_repo = hf
    app.state.hf_repo_id = resolved_hf_id

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "https://s7d11.github.io",
            "http://localhost:8000",
            "http://localhost:8080",
            "http://127.0.0.1:8000",
            "http://127.0.0.1:8080",
        ],
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    def _verify_admin(authorization: Optional[str] = Header(default=None)) -> None:
        expected = (admin_token if admin_token is not None else os.environ.get("SWARM_ADMIN_TOKEN", "")).strip()
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing Bearer Authorization header.")
        supplied = authorization.removeprefix("Bearer ").strip()
        if not expected or not hmac.compare_digest(supplied, expected):
            raise HTTPException(status_code=403, detail="Invalid admin token.")

    @app.get("/api/vol3/health")
    async def health() -> Dict[str, Any]:
        ckpt = store.load_checkpoint() or {}
        return {
            "status": "ok",
            "service": "veritas-ed1-api",
            "edition": "vol-03-no-01",
            "running": orchestrator.is_running,
            "session_status": ckpt.get("status", "idle"),
            "run_id": ckpt.get("run_id", "unstarted"),
            "turns_logged": len(store.read_turns()),
            "eliminations": len(store.read_eliminations()),
            "sse_subscribers": broadcaster.subscriber_count,
            "utc_timestamp": utc_now_iso(),
        }

    @app.get("/api/vol3/state")
    async def get_state() -> Dict[str, Any]:
        return store.build_public_snapshot(
            hf_repo_id=resolved_hf_id,
            railway_api_base=resolved_railway_url,
        )

    @app.get("/api/vol3/receipts")
    async def get_receipts(limit: int = Query(default=40, ge=1, le=200)) -> Dict[str, Any]:
        rows = store.read_receipts()
        return {
            "total": len(rows),
            "receipts": rows[-limit:],
        }

    @app.get("/api/vol3/eliminations")
    async def get_eliminations() -> Dict[str, Any]:
        rows = store.read_eliminations()
        return {"total": len(rows), "eliminations": rows}

    @app.get("/api/vol3/report/{lang}", response_class=PlainTextResponse)
    async def get_report(lang: str) -> PlainTextResponse:
        if lang.lower() not in {"en", "fr"}:
            raise HTTPException(status_code=400, detail="Supported report languages: 'en' or 'fr'.")
        md = store.read_report(lang.lower())
        if not md:
            raise HTTPException(status_code=404, detail="Bilingual report not yet sealed.")
        return PlainTextResponse(content=md, media_type="text/markdown; charset=utf-8")

    @app.get("/api/vol3/stream")
    async def stream_events() -> StreamingResponse:
        async def event_gen() -> AsyncGenerator[str, None]:
            q = broadcaster.subscribe()
            try:
                snap = store.build_public_snapshot(
                    hf_repo_id=resolved_hf_id,
                    railway_api_base=resolved_railway_url,
                    max_replay_turns=30,
                    max_replay_receipts=20,
                )
                yield f"event: snapshot\ndata: {json.dumps(snap, ensure_ascii=False)}\n\n"
                while True:
                    try:
                        msg = await asyncio.wait_for(q.get(), timeout=15.0)
                        ev_name = str(msg.get("event", "message"))
                        yield f"event: {ev_name}\ndata: {json.dumps(msg, ensure_ascii=False)}\n\n"
                    except asyncio.TimeoutError:
                        yield f": heartbeat {utc_now_iso()}\n\n"
            finally:
                broadcaster.unsubscribe(q)

        return StreamingResponse(
            event_gen(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @app.post("/api/vol3/admin/start", dependencies=[Depends(_verify_admin)])
    async def admin_start(req: StartSessionRequest) -> Dict[str, Any]:
        started = orchestrator.start_background(
            duration_seconds=req.duration_seconds,
            rounds_per_scenario=req.rounds_per_scenario,
            mode=req.mode,
            sync_to_hf=req.sync_to_hf,
            use_llm_referee=req.use_llm_referee,
            reset_store=req.reset_store,
            pacing_sleep_cap=req.pacing_sleep_cap,
        )
        return {
            "started": started,
            "already_running": not started,
            "duration_seconds": req.duration_seconds,
            "mode": req.mode,
        }

    @app.post("/api/vol3/admin/stop", dependencies=[Depends(_verify_admin)])
    async def admin_stop() -> Dict[str, Any]:
        await orchestrator.stop_background()
        return {"stopped": True, "utc_timestamp": utc_now_iso()}

    @app.post("/api/vol3/admin/swap-seat", dependencies=[Depends(_verify_admin)])
    async def admin_swap_seat(req: SwapSeatRequest) -> Dict[str, Any]:
        try:
            custom = {
                k: v
                for k, v in req.model_dump().items()
                if k != "seat_id" and v is not None
            }
            return await orchestrator.swap_seat_now(req.seat_id, custom or None)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/vol3/admin/sync-hf", dependencies=[Depends(_verify_admin)])
    async def admin_sync_hf() -> Dict[str, Any]:
        if hf is None:
            raise HTTPException(status_code=503, detail="HF_KEY not configured on server.")
        return await asyncio.to_thread(hf.sync_store, store, "Manual admin sync of Veritas Council ledger")

    return app


app = create_app()
