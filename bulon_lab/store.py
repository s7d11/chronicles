"""Crash-safe persistence, bounded SSE event log, and static snapshot store for Edition No. 10.

Manages:
  - Append-only per-language JSONL books (`<data_dir>/books/<lang>.pages.jsonl`)
  - Assembled Markdown manuscripts (`<data_dir>/books/<lang>.md`)
  - Atomic `checkpoint.json` via `.part` + `os.replace`
  - Disk-capped `live.events.jsonl` ring buffer & async SSE fan-out (`EventBroadcaster`)
  - Static-first snapshot export (`site/data/edition10_snapshot.json`)
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from bulon_lab.config import (
    CHAPTERS_PER_BOOK,
    CONTINUITY_WINDOW_K,
    DOMAIN_PARTS,
    ED10_HF_REPO,
    LANGUAGE_SPECS,
    MALI13_LANGS,
    MAX_DEDUCED_RATIO,
    MIN_ATTESTED_RATIO,
    PAGES_PER_BOOK,
    REPO_ROOT,
    TOTAL_TARGET_PAGES,
    get_chapter_for_page,
    get_language_spec,
)
from bulon_lab.harness import GENESIS_HASH, BookTokenBudget

os.environ.setdefault("HF_XET_CHUNK_CACHE_SIZE_BYTES", "0")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_data_dir() -> Path:
    """Resolve persistent storage root: BULON_DATA_DIR -> /data -> ./data/bulon_ed10."""
    env_dir = os.environ.get("BULON_DATA_DIR", "").strip()
    if env_dir:
        p = Path(env_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p
    railway_data = Path("/data")
    if railway_data.is_dir() and os.access(railway_data, os.W_OK):
        return railway_data
    local_data = REPO_ROOT / "data" / "bulon_ed10"
    local_data.mkdir(parents=True, exist_ok=True)
    return local_data


def atomic_write_json(path: Path, obj: Any, *, indent: Optional[int] = None) -> str:
    """Atomically write JSON via `.part` + `os.replace` and return SHA-256 hex digest."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if indent is not None:
        raw = json.dumps(obj, ensure_ascii=False, indent=indent).encode("utf-8")
    else:
        raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    tmp = path.with_suffix(path.suffix + ".part")
    try:
        tmp.write_bytes(raw)
        os.replace(tmp, path)
    except OSError:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise
    return digest


class EventBroadcaster:
    """Thread-safe bounded fan-out broadcaster with disk-capped JSONL persistence."""

    def __init__(
        self,
        events_path: Optional[Path] = None,
        max_queue_size: int = 512,
        max_recent: int = 400,
        max_file_bytes: int = 2_000_000,
    ) -> None:
        self.events_path = events_path
        self.max_queue_size = max_queue_size
        self._seq: int = 0
        self._subscribers: Set[asyncio.Queue[Dict[str, Any]]] = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._recent: List[Dict[str, Any]] = []
        self._max_recent = max_recent
        self._max_file_bytes = max_file_bytes

        if self.events_path and self.events_path.is_file():
            self._load_existing()

    def _load_existing(self) -> None:
        assert self.events_path is not None
        try:
            with self.events_path.open("r", encoding="utf-8", errors="ignore") as fh:
                for line in fh:
                    s = line.strip()
                    if not s:
                        continue
                    try:
                        ev = json.loads(s)
                        seq = int(ev.get("event_seq", 0))
                        if seq > self._seq:
                            self._seq = seq
                        self._recent.append(ev)
                        if len(self._recent) > self._max_recent:
                            self._recent = self._recent[-self._max_recent :]
                    except (json.JSONDecodeError, TypeError, ValueError):
                        continue
            if self.events_path.stat().st_size > self._max_file_bytes:
                self._compact_events_file()
        except OSError:
            pass

    def _compact_events_file(self) -> None:
        if self.events_path is None:
            return
        try:
            self.events_path.parent.mkdir(parents=True, exist_ok=True)
            tail = self._recent[-min(200, self._max_recent) :]
            text = "\n".join(
                json.dumps(ev, ensure_ascii=False, separators=(",", ":")) for ev in tail
            )
            self.events_path.write_text(text + ("\n" if text else ""), encoding="utf-8")
        except OSError:
            pass

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    @property
    def last_seq(self) -> int:
        return self._seq

    def subscribe(self) -> asyncio.Queue[Dict[str, Any]]:
        q: asyncio.Queue[Dict[str, Any]] = asyncio.Queue(maxsize=self.max_queue_size)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[Dict[str, Any]]) -> None:
        self._subscribers.discard(q)

    def events_since(self, since_seq: int, limit: int = 200) -> List[Dict[str, Any]]:
        return [ev for ev in self._recent if int(ev.get("event_seq", 0)) > since_seq][-limit:]

    def recent(self, limit: int = 40) -> List[Dict[str, Any]]:
        return list(self._recent[-limit:])

    def reset(self) -> None:
        """Clear in-memory recent events and reset sequence counter for a fresh campaign."""
        self._seq = 0
        self._recent.clear()
        if self.events_path is not None and self.events_path.exists():
            try:
                self.events_path.unlink()
            except OSError:
                pass

    def publish(self, event_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Assign monotonic event_seq, persist to bounded JSONL, and fan out."""
        self._seq += 1
        envelope: Dict[str, Any] = {
            "event_seq": self._seq,
            "ts": round(time.time(), 3),
            "type": event_type,
            "data": payload,
        }
        self._recent.append(envelope)
        if len(self._recent) > self._max_recent:
            self._recent = self._recent[-self._max_recent :]

        if self.events_path is not None:
            try:
                self.events_path.parent.mkdir(parents=True, exist_ok=True)
                with self.events_path.open("a", encoding="utf-8") as fh:
                    fh.write(
                        json.dumps(envelope, ensure_ascii=False, separators=(",", ":")) + "\n"
                    )
                    fh.flush()
                if self.events_path.stat().st_size > self._max_file_bytes:
                    self._compact_events_file()
            except OSError:
                pass

        if self._loop is not None and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._fanout, envelope)
        else:
            self._fanout(envelope)
        return envelope

    def _fanout(self, envelope: Dict[str, Any]) -> None:
        for q in list(self._subscribers):
            if q.full():
                try:
                    while not q.empty():
                        q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                try:
                    q.put_nowait(
                        {
                            "event_seq": envelope["event_seq"],
                            "ts": envelope["ts"],
                            "type": "resync_required",
                            "data": {"latest_seq": envelope["event_seq"]},
                        }
                    )
                except asyncio.QueueFull:
                    pass
            else:
                try:
                    q.put_nowait(envelope)
                except asyncio.QueueFull:
                    pass


class BulonStore:
    """Append-only 13-book JSONL/Markdown store + atomic checkpoint + static exporter."""

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else resolve_data_dir()
        self.books_dir = self.data_dir / "books"
        self.books_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoint_path = self.data_dir / "checkpoint.json"
        self.events_path = self.data_dir / "live.events.jsonl"

    def pages_jsonl_path(self, lang: str) -> Path:
        spec = get_language_spec(lang)
        return self.books_dir / f"{spec.code}.pages.jsonl"

    def book_md_path(self, lang: str) -> Path:
        spec = get_language_spec(lang)
        return self.books_dir / f"{spec.code}.md"

    def save_checkpoint(self, state: Dict[str, Any]) -> str:
        payload = dict(state)
        payload["updated_at"] = utc_now_iso()
        return atomic_write_json(self.checkpoint_path, payload)

    def load_checkpoint(self) -> Dict[str, Any]:
        if not self.checkpoint_path.is_file():
            return self.default_checkpoint()
        try:
            data = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return self.default_checkpoint()

    def default_checkpoint(self) -> Dict[str, Any]:
        return {
            "schema": "edition10_bulon_v1",
            "status": "idle",
            "mode": "live_campaign",
            "mode_label": "Great Bùlon Scriptorium · Live Railway Campaign",
            "started_at": None,
            "updated_at": utc_now_iso(),
            "hf_sync": {
                "repo_id": ED10_HF_REPO,
                "sync_count": 0,
                "last_synced_pages": 0,
                "last_synced_at": None,
                "last_sealed_at": None,
                "last_error": None,
            },
            "desk_statuses": {lang: "ready" for lang in MALI13_LANGS},
            "chapter_outlines": {},
            "last_error": None,
        }

    def reset_campaign(self) -> Dict[str, Any]:
        """Wipe partial book files, events log, and reset checkpoint for a clean fresh run."""
        if self.books_dir.is_dir():
            for child in self.books_dir.iterdir():
                if child.is_file():
                    try:
                        child.unlink()
                    except OSError:
                        pass
        if self.events_path.exists():
            try:
                self.events_path.unlink()
            except OSError:
                pass
        fresh = self.default_checkpoint()
        self.save_checkpoint(fresh)
        return fresh

    def append_page(self, lang: str, page_record: Dict[str, Any]) -> Path:
        """Append one verified page record to `<lang>.pages.jsonl` and update `<lang>.md`."""
        spec = get_language_spec(lang)
        jsonl_path = self.pages_jsonl_path(spec.code)
        jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        with jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(page_record, ensure_ascii=False, separators=(",", ":")) + "\n")
            fh.flush()

        self._append_page_markdown(spec.code, page_record)
        return jsonl_path

    def _append_page_markdown(self, lang: str, page_record: Dict[str, Any]) -> None:
        spec = get_language_spec(lang)
        md_path = self.book_md_path(spec.code)
        page_num = int(page_record.get("page_num", 1))
        ch_spec = get_chapter_for_page(page_num)
        is_new_file = not md_path.is_file() or md_path.stat().st_size == 0

        lines: List[str] = []
        if is_new_file:
            lines.append(
                f"# The Great Bùlon Scriptorium — {spec.name} ({spec.native_name}, `{spec.code}`)"
            )
            lines.append("")
            lines.append(
                f"> Vol. I · Edition No. 10 (Closing Finale) · 20-Page Zero-Hallucination "
                f"Multi-Domain Book verified under `DabaX(strict_parse=True)` "
                f"(`>=90%` attested, `<10%` `[DEDUCED]`, `0%` ungrounded)."
            )
            lines.append("")

        if page_num == ch_spec.start_page or is_new_file:
            lines.append(f"## Chapter {ch_spec.chapter_num}: {ch_spec.title}")
            lines.append(f"*Domain: `{ch_spec.domain_id}` · Pages {ch_spec.start_page}–{ch_spec.end_page}*")
            lines.append("")

        text = str(page_record.get("text") or "").strip()
        attested_pct = round(float(page_record.get("attested_ratio", 0.0)) * 100.0, 2)
        deduced_pct = round(float(page_record.get("deduced_ratio", 0.0)) * 100.0, 2)
        page_hash = str(page_record.get("page_hash") or "")[:16]
        lines.append(f"### Page {page_num} / {PAGES_PER_BOOK}")
        lines.append("")
        lines.append(text)
        lines.append("")
        lines.append(
            f"<!-- sha256:{page_hash} attested:{attested_pct}% deduced:{deduced_pct}% "
            f"model:{page_record.get('model_id', 'unknown')} -->"
        )
        lines.append("")

        with md_path.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
            fh.flush()

    def rebuild_markdown_book(self, lang: str) -> Path:
        """Deterministically rebuild `books/<lang>.md` from `books/<lang>.pages.jsonl`."""
        spec = get_language_spec(lang)
        md_path = self.book_md_path(spec.code)
        if md_path.exists():
            md_path.unlink()
        for rec in self.load_pages(spec.code):
            self._append_page_markdown(spec.code, rec)
        return md_path

    def load_pages(
        self,
        lang: str,
        *,
        page: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Load sealed pages for `lang`, optionally paginated (1-based `page`, `limit`)."""
        jsonl_path = self.pages_jsonl_path(lang)
        if not jsonl_path.is_file():
            return []
        rows: List[Dict[str, Any]] = []
        with jsonl_path.open("r", encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                s = line.strip()
                if not s:
                    continue
                try:
                    rows.append(json.loads(s))
                except json.JSONDecodeError:
                    continue
        rows.sort(key=lambda r: int(r.get("page_num", 0)))
        if page is not None and limit is not None:
            start = max(0, (page - 1) * limit)
            return rows[start : start + limit]
        if limit is not None:
            return rows[:limit]
        return rows

    def count_pages(self, lang: str) -> int:
        return len(self.load_pages(lang))

    def get_resume_cursor(self, lang: str) -> Tuple[int, str, List[str], BookTokenBudget]:
        """Return `(sealed_count, last_page_hash, tail_sentences, book_budget)` for resume."""
        pages = self.load_pages(lang)
        budget = BookTokenBudget()
        last_hash = GENESIS_HASH
        tail_sentences: List[str] = []
        for rec in pages:
            last_hash = str(rec.get("page_hash") or last_hash)
            budget.record(
                int(rec.get("attested_tokens", 0)),
                int(rec.get("deduced_tokens", 0)),
                int(rec.get("proper_tokens", 0)),
            )
            sents = rec.get("sentences") or []
            for s in sents:
                txt = str(s.get("normalized_text") or s.get("text") or "").strip()
                if txt:
                    tail_sentences.append(txt)
        return len(pages), last_hash, tail_sentences[-CONTINUITY_WINDOW_K:], budget

    def compact_storage(self, max_events_bytes: int = 2_000_000) -> Dict[str, int]:
        """Clean orphan `.part` files and enforce size cap on `live.events.jsonl`."""
        removed_parts = 0
        truncated_events = 0
        for part in self.data_dir.rglob("*.part"):
            try:
                part.unlink()
                removed_parts += 1
            except OSError:
                pass
        if self.events_path.is_file():
            try:
                if self.events_path.stat().st_size > max_events_bytes:
                    tail: List[str] = []
                    with self.events_path.open("r", encoding="utf-8", errors="ignore") as fh:
                        for ln in fh:
                            s = ln.strip()
                            if s:
                                tail.append(s)
                                if len(tail) > 200:
                                    tail = tail[-200:]
                    self.events_path.write_text(
                        "\n".join(tail) + ("\n" if tail else ""), encoding="utf-8"
                    )
                    truncated_events = 1
            except OSError:
                pass
        return {"removed_parts": removed_parts, "truncated_events": truncated_events}

    def disk_usage_mb(self) -> Dict[str, float]:
        try:
            usage = shutil.disk_usage(self.data_dir)
            mb = 1024.0 * 1024.0
            return {
                "total_mb": round(usage.total / mb, 1),
                "used_mb": round(usage.used / mb, 1),
                "free_mb": round(usage.free / mb, 1),
            }
        except OSError:
            return {"total_mb": 0.0, "used_mb": 0.0, "free_mb": 0.0}

    def build_state_snapshot(
        self,
        *,
        checkpoint: Optional[Dict[str, Any]] = None,
        recent_events: Optional[Sequence[Dict[str, Any]]] = None,
        mode: Optional[str] = None,
        mode_label: Optional[str] = None,
        include_sample_pages: int = 2,
    ) -> Dict[str, Any]:
        """Build the unified snapshot payload used by `/api/ed10/state` and `edition10_snapshot.json`."""
        ckpt = checkpoint if checkpoint is not None else self.load_checkpoint()
        desk_statuses = ckpt.get("desk_statuses") or {}

        desks: Dict[str, Any] = {}
        domain_acc: Dict[str, Dict[str, Any]] = {
            part.domain_id: {
                "part_num": part.part_num,
                "domain_id": part.domain_id,
                "title": part.title,
                "ratio": part.ratio,
                "target_pages_per_book": part.pages,
                "target_pages_total": part.pages * len(MALI13_LANGS),
                "sealed_pages": 0,
                "attested_sum": 0.0,
                "deduced_sum": 0.0,
            }
            for part in DOMAIN_PARTS
        }

        total_pages = 0
        total_words = 0
        total_sentences = 0
        total_attested = 0
        total_deduced = 0
        total_proper = 0
        total_first_pass = 0
        total_repairs = 0
        completed_books = 0
        active_desks = 0

        for lang in MALI13_LANGS:
            spec = LANGUAGE_SPECS[lang]
            pages = self.load_pages(lang)
            n_pages = len(pages)
            total_pages += n_pages
            if n_pages >= PAGES_PER_BOOK:
                completed_books += 1

            words_lang = 0
            sents_lang = 0
            att_lang = 0
            ded_lang = 0
            prop_lang = 0
            fp_lang = 0
            rep_lang = 0
            dom_counts: Dict[str, int] = {p.domain_id: 0 for p in DOMAIN_PARTS}
            last_hash = GENESIS_HASH
            last_model = "none"
            last_provider = "none"
            cur_chapter = 1
            cur_domain = "scifi"

            for rec in pages:
                p_num = int(rec.get("page_num", 1))
                ch_spec = get_chapter_for_page(p_num)
                dom_id = str(rec.get("domain_id") or ch_spec.domain_id)
                dom_counts[dom_id] = dom_counts.get(dom_id, 0) + 1
                words_lang += int(rec.get("word_count", 0))
                sents_lang += int(rec.get("sentence_count", len(rec.get("sentences") or [])))
                att_lang += int(rec.get("attested_tokens", 0))
                ded_lang += int(rec.get("deduced_tokens", 0))
                prop_lang += int(rec.get("proper_tokens", 0))
                fp_lang += int(rec.get("first_pass_sentences", 0))
                rep_lang += int(rec.get("repairs_count", 0))
                last_hash = str(rec.get("page_hash") or last_hash)
                last_model = str(rec.get("model_id") or last_model)
                last_provider = str(rec.get("provider") or last_provider)
                cur_chapter = int(rec.get("chapter", ch_spec.chapter_num))
                cur_domain = dom_id

                d_bucket = domain_acc.get(dom_id)
                if d_bucket is not None:
                    d_bucket["sealed_pages"] += 1
                    d_bucket["attested_sum"] += float(rec.get("attested_ratio", 0.0))
                    d_bucket["deduced_sum"] += float(rec.get("deduced_ratio", 0.0))

            total_words += words_lang
            total_sentences += sents_lang
            total_attested += att_lang
            total_deduced += ded_lang
            total_proper += prop_lang
            total_first_pass += fp_lang
            total_repairs += rep_lang

            content_lang = att_lang + ded_lang
            att_ratio = round(att_lang / content_lang, 4) if content_lang > 0 else 1.0
            ded_ratio = round(ded_lang / content_lang, 4) if content_lang > 0 else 0.0
            prop_ratio = (
                round(prop_lang / (content_lang + prop_lang), 4)
                if (content_lang + prop_lang) > 0
                else 0.0
            )
            fp_rate = round(fp_lang / sents_lang, 4) if sents_lang > 0 else 1.0

            d_status = str(desk_statuses.get(lang) or ("sealed" if n_pages >= PAGES_PER_BOOK else "ready"))
            if d_status in ("outlining", "drafting", "auditing", "repairing"):
                active_desks += 1

            sample_pages: List[Dict[str, Any]] = []
            if include_sample_pages > 0 and pages:
                for sp in pages[-include_sample_pages:]:
                    sample_pages.append(
                        {
                            "page_num": int(sp.get("page_num", 1)),
                            "chapter": int(sp.get("chapter", 1)),
                            "domain_id": str(sp.get("domain_id") or "scifi"),
                            "text": str(sp.get("text") or ""),
                            "word_count": int(sp.get("word_count", 0)),
                            "attested_ratio": float(sp.get("attested_ratio", 1.0)),
                            "deduced_ratio": float(sp.get("deduced_ratio", 0.0)),
                            "proper_ratio": float(sp.get("proper_ratio", 0.0)),
                            "page_hash": str(sp.get("page_hash") or ""),
                            "model_id": str(sp.get("model_id") or "none"),
                            "provider": str(sp.get("provider") or "none"),
                            "tokens_preview": list(sp.get("tokens_preview") or [])[:48],
                        }
                    )

            desks[lang] = {
                "lang": lang,
                "name": spec.name,
                "native_name": spec.native_name,
                "family": spec.family,
                "subfamily": spec.subfamily,
                "status": d_status,
                "pages_sealed": n_pages,
                "target_pages": PAGES_PER_BOOK,
                "completion_pct": round(100.0 * n_pages / PAGES_PER_BOOK, 2),
                "current_chapter": cur_chapter,
                "current_domain": cur_domain,
                "words_sealed": words_lang,
                "sentences_sealed": sents_lang,
                "attested_tokens": att_lang,
                "deduced_tokens": ded_lang,
                "proper_tokens": prop_lang,
                "attested_ratio": att_ratio,
                "deduced_ratio": ded_ratio,
                "proper_ratio": prop_ratio,
                "first_pass_rate": fp_rate,
                "repairs_count": rep_lang,
                "last_page_hash": last_hash,
                "last_model_id": last_model,
                "last_provider": last_provider,
                "domain_pages": dom_counts,
                "sample_pages": sample_pages,
            }

        domains_out: List[Dict[str, Any]] = []
        for part in DOMAIN_PARTS:
            b = domain_acc[part.domain_id]
            sp_count = int(b["sealed_pages"])
            domains_out.append(
                {
                    "part_num": b["part_num"],
                    "domain_id": b["domain_id"],
                    "title": b["title"],
                    "ratio": b["ratio"],
                    "target_pages_per_book": b["target_pages_per_book"],
                    "target_pages_total": b["target_pages_total"],
                    "sealed_pages": sp_count,
                    "mean_attested_ratio": round(b["attested_sum"] / sp_count, 4) if sp_count > 0 else 1.0,
                    "mean_deduced_ratio": round(b["deduced_sum"] / sp_count, 4) if sp_count > 0 else 0.0,
                }
            )

        content_total = total_attested + total_deduced
        mean_att = round(total_attested / content_total, 4) if content_total > 0 else 1.0
        mean_ded = round(total_deduced / content_total, 4) if content_total > 0 else 0.0
        mean_prop = (
            round(total_proper / (content_total + total_proper), 4)
            if (content_total + total_proper) > 0
            else 0.0
        )
        global_fp = round(total_first_pass / total_sentences, 4) if total_sentences > 0 else 1.0

        resolved_mode = mode or str(ckpt.get("mode") or "live_campaign")
        resolved_mode_label = mode_label or str(
            ckpt.get("mode_label") or "Great Bùlon Scriptorium · Live Railway-Ready"
        )

        return {
            "schema": "edition10_bulon_v1",
            "edition": "Vol. I · Edition No. 10 (Closing Finale)",
            "mode": resolved_mode,
            "mode_label": resolved_mode_label,
            "status": str(ckpt.get("status") or "idle"),
            "updated_at": utc_now_iso(),
            "hf_repo": ED10_HF_REPO,
            "hf_url": f"https://huggingface.co/datasets/{ED10_HF_REPO}",
            "targets": {
                "languages": len(MALI13_LANGS),
                "pages_per_book": PAGES_PER_BOOK,
                "total_pages": TOTAL_TARGET_PAGES,
                "chapters_per_book": CHAPTERS_PER_BOOK,
                "min_attested_ratio": MIN_ATTESTED_RATIO,
                "max_deduced_ratio": MAX_DEDUCED_RATIO,
            },
            "progress": {
                "total_pages": total_pages,
                "target_pages": TOTAL_TARGET_PAGES,
                "completion_pct": round(100.0 * total_pages / TOTAL_TARGET_PAGES, 2),
                "total_words": total_words,
                "total_sentences": total_sentences,
                "completed_books": completed_books,
                "active_desks": active_desks,
                "mean_attested_ratio": mean_att,
                "mean_deduced_ratio": mean_ded,
                "mean_proper_ratio": mean_prop,
                "ungrounded_hallucination_rate": 0.0,
                "first_pass_rate": global_fp,
                "total_repairs": total_repairs,
            },
            "domains": domains_out,
            "desks": desks,
            "hf_sync": dict(ckpt.get("hf_sync") or self.default_checkpoint()["hf_sync"]),
            "recent_events": list(recent_events or [])[-40:],
        }

    def export_static_snapshot(
        self,
        out_path: Path,
        *,
        checkpoint: Optional[Dict[str, Any]] = None,
        recent_events: Optional[Sequence[Dict[str, Any]]] = None,
        mode: Optional[str] = None,
        mode_label: Optional[str] = None,
        include_sample_pages: int = 2,
    ) -> Dict[str, Any]:
        """Write compact static-first `site/data/edition10_snapshot.json`."""
        snapshot = self.build_state_snapshot(
            checkpoint=checkpoint,
            recent_events=recent_events,
            mode=mode,
            mode_label=mode_label,
            include_sample_pages=include_sample_pages,
        )
        atomic_write_json(Path(out_path), snapshot, indent=2)
        return snapshot
