"""Bounded Real-Time Telemetry Broadcaster (EventBroadcaster + since_seq replay).

Adapted from ~/prima/oversight's proven Railway streaming architecture:
- Monotonic event_seq per campaign stream
- Immediate append-only flush to /data/runs/<run_id>/.events.jsonl
- Per-subscriber bounded asyncio.Queue(maxsize=512)
- Slow clients receive a clean queue drain + resync_required frame and reconnect
  via ?since_seq=N (WebSocket) or Last-Event-ID (SSE).
"""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


class EventBroadcaster:
    """Thread-safe bounded fan-out broadcaster with JSONL persistence & resync."""

    def __init__(self, events_path: Optional[Path] = None, max_queue_size: int = 512):
        self.events_path = events_path
        self.max_queue_size = max_queue_size
        self._seq: int = 0
        self._subscribers: Set[asyncio.Queue] = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._recent: List[Dict[str, Any]] = []
        self._max_recent = 2000

        if self.events_path and self.events_path.is_file():
            self._load_existing_seq()

    def _load_existing_seq(self) -> None:
        assert self.events_path is not None
        try:
            with self.events_path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                        seq = int(ev.get("event_seq", 0))
                        if seq > self._seq:
                            self._seq = seq
                        self._recent.append(ev)
                    except json.JSONDecodeError:
                        continue
            if len(self._recent) > self._max_recent:
                self._recent = self._recent[-self._max_recent :]
        except OSError:
            pass

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    @property
    def last_seq(self) -> int:
        return self._seq

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=self.max_queue_size)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subscribers.discard(q)

    def events_since(self, since_seq: int, limit: int = 400) -> List[Dict[str, Any]]:
        """Return persisted events with event_seq > since_seq."""
        if self.events_path and self.events_path.is_file():
            out: List[Dict[str, Any]] = []
            try:
                with self.events_path.open("r", encoding="utf-8") as fh:
                    for line in fh:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            ev = json.loads(line)
                            if int(ev.get("event_seq", 0)) > since_seq:
                                out.append(ev)
                        except json.JSONDecodeError:
                            continue
                return out[-limit:] if len(out) > limit else out
            except OSError:
                pass
        return [ev for ev in self._recent if int(ev.get("event_seq", 0)) > since_seq][-limit:]

    def publish(self, event_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Assign monotonic event_seq, flush to JSONL, and fan out non-blockingly."""
        self._seq += 1
        envelope = {
            "event_seq": self._seq,
            "ts": round(time.time(), 3),
            "type": event_type,
            "data": payload,
        }
        self._recent.append(envelope)
        if len(self._recent) > self._max_recent:
            self._recent = self._recent[-self._max_recent :]

        if self.events_path is not None:
            self.events_path.parent.mkdir(parents=True, exist_ok=True)
            with self.events_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(envelope, ensure_ascii=False) + "\n")
                fh.flush()

        if self._loop is not None and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._fanout, envelope)
        else:
            self._fanout(envelope)
        return envelope

    def _fanout(self, envelope: Dict[str, Any]) -> None:
        for q in list(self._subscribers):
            if q.full():
                # Drain stale items and push resync_required sentinel
                try:
                    while not q.empty():
                        q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                try:
                    q.put_nowait({
                        "event_seq": envelope["event_seq"],
                        "ts": envelope["ts"],
                        "type": "resync_required",
                        "data": {"latest_seq": envelope["event_seq"]},
                    })
                except asyncio.QueueFull:
                    pass
            else:
                try:
                    q.put_nowait(envelope)
                except asyncio.QueueFull:
                    pass
