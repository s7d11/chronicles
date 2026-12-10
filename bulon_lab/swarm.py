"""4-Role Multi-Agent Writing Swarm Orchestrator for Vol. I · Edition No. 10.

Coordinates 13 language desks (`MALI13_LANGS`) inside The Great Bùlon Scriptorium:
  1. Master Griot (Outliner)        — 10-page chapter beats aligned to Canon
  2. Domain Scribe (Paragraph-Batch) — drafts candidate sentences per page
  3. Sebeni Auditor (Deterministic)  — 6-gate `SebeniHarness` (`>=90%` attested, `<10%` `[DEDUCED]`)
  4. Repair Scribe (`<=3` retries)   — targeted repair with `DabaX` traces & lexicon hints

Supports crash-safe checkpoint resume, periodic Hugging Face Hub sync, and clean
stop-on-seal (`260 / 260` pages -> `"sealed_on_hf"`).
"""

from __future__ import annotations

import asyncio
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from bulon_lab.analysis import run_empirical_analysis
from bulon_lab.config import (
    CANONICAL_PROPER_NOUNS,
    CONTINUITY_WINDOW_K,
    ED10_HF_REPO,
    MALI13_LANGS,
    MIN_SENTENCES_PER_PAGE,
    PAGES_PER_BOOK,
    REPO_ROOT,
    SITE_DATA_DIR,
    TARGET_SENTENCES_PER_PAGE,
    get_chapter_for_page,
    load_ed6_rulebook,
)
from bulon_lab.harness import (
    BookTokenBudget,
    PageAuditResult,
    SebeniHarness,
    SentenceAuditResult,
)
from bulon_lab.hf_sync import sync_ed10_to_hf
from bulon_lab.providers import BulonProviderRouter
from bulon_lab.store import BulonStore, EventBroadcaster, utc_now_iso

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_LEADING_NUM_RE = re.compile(r"^\s*(?:\d+[.)]\s*|[-*•]\s*)")


def split_candidate_sentences(raw_text: str) -> List[str]:
    """Split paragraph-batched LLM output into clean individual candidate sentences."""
    if not raw_text:
        return []
    out: List[str] = []
    for chunk in _SENTENCE_SPLIT_RE.split(raw_text.strip()):
        cleaned = _LEADING_NUM_RE.sub("", chunk).strip()
        if cleaned and len(cleaned) >= 3:
            out.append(cleaned)
    return out


class BulonSwarmOrchestrator:
    """Crash-safe 4-role multi-agent book-writing orchestrator across MALI13."""

    def __init__(
        self,
        *,
        store: BulonStore,
        broadcaster: EventBroadcaster,
        harness: Optional[SebeniHarness] = None,
        router: Optional[BulonProviderRouter] = None,
        hf_sync_every_pages: Optional[int] = None,
        hf_api: Optional[Any] = None,
        max_repair_retries: int = 1,
        sentences_per_page: int = TARGET_SENTENCES_PER_PAGE,
        min_sentences_per_page: int = MIN_SENTENCES_PER_PAGE,
        skip_pacing: bool = False,
        on_hf_sync: Optional[Callable[..., Dict[str, Any]]] = None,
    ) -> None:
        self.store = store
        self.broadcaster = broadcaster
        self.harness = harness or SebeniHarness()
        self.router = router or BulonProviderRouter()
        self.hf_sync_every_pages = (
            int(hf_sync_every_pages)
            if hf_sync_every_pages is not None
            else int(os.environ.get("BULON_HF_SYNC_EVERY_PAGES", "13"))
        )
        self._hf_api = hf_api
        self.max_repair_retries = max(0, int(max_repair_retries))
        self.sentences_per_page = max(1, int(sentences_per_page))
        self.min_sentences_per_page = max(1, int(min_sentences_per_page))
        self.skip_pacing = skip_pacing
        self._hf_sync_fn = on_hf_sync or sync_ed10_to_hf

        self._task: Optional[asyncio.Task[Any]] = None
        self._stop_requested: bool = False
        self.last_error: Optional[str] = None
        self._pages_since_hf_sync: int = 0

    @property
    def is_running(self) -> bool:
        return self._task is not None and not self._task.done()

    def request_stop(self) -> None:
        self._stop_requested = True

    def start_background(
        self,
        *,
        languages: Sequence[str] = MALI13_LANGS,
        target_pages_per_book: int = PAGES_PER_BOOK,
        export_static_dir: Optional[Path] = SITE_DATA_DIR,
    ) -> asyncio.Task[Any]:
        if self.is_running:
            raise RuntimeError("Bulon swarm campaign is already running")
        self._stop_requested = False
        self.last_error = None
        loop = asyncio.get_running_loop()
        self._task = loop.create_task(
            self.run_campaign(
                languages=languages,
                target_pages_per_book=target_pages_per_book,
                export_static_dir=export_static_dir,
            )
        )
        return self._task

    def _update_desk_status(
        self,
        ckpt: Dict[str, Any],
        lang: str,
        status: str,
        *,
        chapter: int,
        page_num: int,
        domain_id: str,
        model_id: str = "none",
        provider: str = "none",
    ) -> None:
        ckpt.setdefault("desk_statuses", {})[lang] = status
        self.broadcaster.publish(
            "desk_status",
            {
                "lang": lang,
                "status": status,
                "chapter": chapter,
                "page_num": page_num,
                "domain_id": domain_id,
                "model_id": model_id,
                "provider": provider,
            },
        )

    async def _ensure_chapter_beats(
        self,
        ckpt: Dict[str, Any],
        lang: str,
        chapter_num: int,
        page_num: int,
        rulebook_summary: str,
    ) -> List[str]:
        ch_spec = get_chapter_for_page(page_num)
        key = f"{lang}:part{ch_spec.part_num}"
        outlines = ckpt.setdefault("chapter_outlines", {})
        if key in outlines and isinstance(outlines[key], list) and outlines[key]:
            return list(outlines[key])

        self._update_desk_status(
            ckpt,
            lang,
            "outlining",
            chapter=chapter_num,
            page_num=page_num,
            domain_id=ch_spec.domain_id,
        )
        resp = await self.router.outline_chapter(
            lang,
            ch_spec,
            rulebook_text=rulebook_summary,
            skip_pacing=self.skip_pacing,
        )
        beats: List[str] = []
        if resp.ok and resp.text:
            for line in resp.text.splitlines():
                cleaned = _LEADING_NUM_RE.sub("", line).strip()
                if cleaned:
                    beats.append(cleaned)
        if not beats:
            beats = [f"{ch_spec.title}: {ch_spec.summary_beat}"]
        outlines[key] = beats[:10]
        self.store.save_checkpoint(ckpt)
        return list(outlines[key])

    async def _author_and_seal_page(
        self,
        ckpt: Dict[str, Any],
        lang: str,
        page_num: int,
        prev_hash: str,
        tail_sentences: List[str],
        book_budget: BookTokenBudget,
        *,
        max_page_attempts: int = 3,
    ) -> Optional[Tuple[Dict[str, Any], PageAuditResult]]:
        """Run Domain Scribe -> Sebeni Auditor -> Repair Scribe (`<=2` + hint safety net) for one page."""
        ch_spec = get_chapter_for_page(page_num)
        rulebook = load_ed6_rulebook(lang)
        lexicon_bank = await asyncio.to_thread(
            self.harness.sample_chapter_lexicon_bank,
            lang,
            ch_spec.chapter_num,
            96,
        )
        beats = await self._ensure_chapter_beats(
            ckpt, lang, ch_spec.chapter_num, page_num, rulebook.rules_summary
        )
        part_beat = beats[(ch_spec.chapter_num - 1) % max(1, len(beats))]
        beat = f"{ch_spec.summary_beat} ({part_beat})"
        anchors = tuple(ch_spec.title.split())

        admitted_sentences: List[SentenceAuditResult] = []
        working_tail = list(tail_sentences[-CONTINUITY_WINDOW_K:])
        # Track tentative tokens for this page so cumulative budget is respected
        shadow_budget = BookTokenBudget(
            attested_count=book_budget.attested_count,
            deduced_count=book_budget.deduced_count,
            proper_count=book_budget.proper_count,
        )

        first_pass_count = 0
        repairs_count = 0
        last_model_id = "none"
        last_provider = "none"

        for _attempt in range(max_page_attempts):
            if self._stop_requested:
                return None

            lexicon_bank = await asyncio.to_thread(
                self.harness.sample_chapter_lexicon_bank,
                lang,
                ch_spec.chapter_num + _attempt * 23,
                96,
            )
            self._update_desk_status(
                ckpt,
                lang,
                "drafting",
                chapter=ch_spec.chapter_num,
                page_num=page_num,
                domain_id=ch_spec.domain_id,
            )
            draft_resp = await self.router.draft_page(
                lang,
                ch_spec,
                page_num,
                working_tail,
                outline_beat=beat,
                rulebook_text=rulebook.rules_summary,
                proper_nouns=CANONICAL_PROPER_NOUNS,
                lexicon_bank=lexicon_bank,
                skip_pacing=self.skip_pacing,
            )
            if not draft_resp.ok or not draft_resp.text:
                continue
            last_model_id = draft_resp.model_id
            last_provider = draft_resp.provider

            candidates = split_candidate_sentences(draft_resp.text)
            for cand in candidates:
                if self._stop_requested:
                    return None
                if len(admitted_sentences) >= self.sentences_per_page:
                    break

                self._update_desk_status(
                    ckpt,
                    lang,
                    "auditing",
                    chapter=ch_spec.chapter_num,
                    page_num=page_num,
                    domain_id=ch_spec.domain_id,
                    model_id=last_model_id,
                    provider=last_provider,
                )
                audit = self.harness.verify_sentence(
                    lang,
                    cand,
                    prev_sentences=working_tail,
                    chapter_anchors=anchors,
                    book_budget=shadow_budget,
                )
                retries_used = 0
                draft0 = cand

                if audit.admitted:
                    first_pass_count += 1
                elif audit.rejected_count > 0:
                    # Targeted repair loop strictly for ungrounded/non-DabaX tokens (skip pure duplicate lines in 0ms)
                    current_cand = cand
                    current_audit = audit
                    for retry_num in range(1, self.max_repair_retries + 1):
                        if self._stop_requested:
                            return None
                        self._update_desk_status(
                            ckpt,
                            lang,
                            "repairing",
                            chapter=ch_spec.chapter_num,
                            page_num=page_num,
                            domain_id=ch_spec.domain_id,
                            model_id=last_model_id,
                            provider=last_provider,
                        )
                        traces = [f.to_dict() for f in current_audit.failures]
                        rep_resp = await self.router.repair_sentence(
                            lang,
                            current_cand,
                            traces,
                            working_tail,
                            rulebook_text=rulebook.rules_summary,
                            lexicon_bank=lexicon_bank,
                            skip_pacing=self.skip_pacing,
                        )
                        retries_used = retry_num
                        repairs_count += 1
                        if not rep_resp.ok or not rep_resp.text:
                            continue
                        repaired_sents = split_candidate_sentences(rep_resp.text)
                        current_cand = repaired_sents[0] if repaired_sents else rep_resp.text.strip()
                        current_audit = self.harness.verify_sentence(
                            lang,
                            current_cand,
                            prev_sentences=working_tail,
                            chapter_anchors=anchors,
                            book_budget=shadow_budget,
                            draft0_text=draft0,
                        )
                        first_fail = traces[0] if traces else {}
                        self.broadcaster.publish(
                            "sentence_repaired",
                            {
                                "lang": lang,
                                "chapter": ch_spec.chapter_num,
                                "page_num": page_num,
                                "sentence_idx": len(admitted_sentences) + 1,
                                "attempt": retry_num,
                                "admitted": current_audit.admitted,
                                "failed_gate": first_fail.get("gate", "gate2_dabax"),
                                "token": first_fail.get("token", ""),
                                "hints": first_fail.get("lexicon_hints", []),
                                "mer": (
                                    current_audit.repair_telemetry.mer
                                    if current_audit.repair_telemetry
                                    else 0.0
                                ),
                                "uwec_delta": (
                                    current_audit.repair_telemetry.uwec_delta
                                    if current_audit.repair_telemetry
                                    else 0.0
                                ),
                            },
                        )
                        if current_audit.admitted:
                            audit = current_audit
                            break
                    else:
                        # Final deterministic DabaX hint substitution on LLM-authored syntax if only ungrounded tokens remain
                        hint_cand = self.harness.apply_hint_substitution(
                            lang, current_cand, current_audit
                        )
                        if hint_cand is not None:
                            hint_audit = self.harness.verify_sentence(
                                lang,
                                hint_cand,
                                prev_sentences=working_tail,
                                chapter_anchors=anchors,
                                book_budget=shadow_budget,
                                draft0_text=draft0,
                            )
                            if hint_audit.admitted:
                                current_audit = hint_audit
                                repairs_count += 1
                        audit = current_audit

                if audit.admitted:
                    admitted_sentences.append(audit)
                    shadow_budget.record(
                        audit.attested_count, audit.deduced_count, audit.proper_count
                    )
                    working_tail.append(audit.normalized_text)
                    working_tail = working_tail[-CONTINUITY_WINDOW_K:]
                    self.broadcaster.publish(
                        "sentence_admitted",
                        {
                            "lang": lang,
                            "chapter": ch_spec.chapter_num,
                            "page_num": page_num,
                            "domain_id": ch_spec.domain_id,
                            "sentence_idx": len(admitted_sentences),
                            "text": audit.normalized_text,
                            "attested_ratio": audit.attested_ratio,
                            "deduced_ratio": audit.deduced_ratio,
                            "proper_ratio": audit.proper_ratio,
                            "retries": retries_used,
                            "tokens": [
                                {
                                    "surface": t.surface,
                                    "classification": t.classification,
                                    "deduction_rule": t.deduction_rule,
                                }
                                for t in audit.tokens[:24]
                            ],
                        },
                    )

            if len(admitted_sentences) >= self.min_sentences_per_page:
                break

        if len(admitted_sentences) < self.min_sentences_per_page:
            return None

        # Final deterministic Gate 6 page verification + SHA-256 chain
        admitted_texts = [s.normalized_text for s in admitted_sentences]
        page_audit = self.harness.verify_page(
            lang,
            ch_spec.chapter_num,
            page_num,
            admitted_texts,
            prev_hash=prev_hash,
            prior_page_tail=tail_sentences,
            chapter_anchors=anchors,
            book_budget=book_budget,
        )
        if not page_audit.admitted:
            return None

        # Preserve per-sentence repair_telemetry from the repair loop
        sent_dicts: List[Dict[str, Any]] = []
        tokens_preview: List[Dict[str, Any]] = []
        att_tokens = 0
        ded_tokens = 0
        prop_tokens = 0
        for p_res, orig_res in zip(page_audit.sentence_results, admitted_sentences):
            sd = p_res.to_dict()
            if orig_res.repair_telemetry is not None:
                sd["repair_telemetry"] = orig_res.repair_telemetry.to_dict()
            sent_dicts.append(sd)
            att_tokens += p_res.attested_count
            ded_tokens += p_res.deduced_count
            prop_tokens += p_res.proper_count
            for tok in p_res.tokens:
                if len(tokens_preview) < 48:
                    tokens_preview.append(
                        {
                            "surface": tok.surface,
                            "classification": tok.classification,
                            "deduction_rule": tok.deduction_rule,
                        }
                    )

        page_record: Dict[str, Any] = {
            "lang": lang,
            "chapter": ch_spec.chapter_num,
            "page_num": page_num,
            "domain_id": ch_spec.domain_id,
            "text": page_audit.text,
            "word_count": page_audit.word_count,
            "sentence_count": len(sent_dicts),
            "attested_tokens": att_tokens,
            "deduced_tokens": ded_tokens,
            "proper_tokens": prop_tokens,
            "attested_ratio": page_audit.attested_ratio,
            "deduced_ratio": page_audit.deduced_ratio,
            "proper_ratio": page_audit.proper_ratio,
            "first_pass_sentences": first_pass_count,
            "repairs_count": repairs_count,
            "byte_telemetry": page_audit.byte_telemetry.to_dict(),
            "model_id": last_model_id,
            "provider": last_provider,
            "prev_hash": page_audit.prev_hash,
            "page_hash": page_audit.page_hash,
            "sealed_at": utc_now_iso(),
            "tokens_preview": tokens_preview,
            "sentences": sent_dicts,
        }
        return page_record, page_audit

    def trigger_hf_sync(
        self,
        *,
        final_seal: bool = False,
        empirical_report: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Run HF sync and record receipt into `checkpoint.json` + SSE stream."""
        ckpt = self.store.load_checkpoint()
        hf_state = ckpt.setdefault("hf_sync", self.store.default_checkpoint()["hf_sync"])
        try:
            res = self._hf_sync_fn(
                self.store,
                repo_id=ED10_HF_REPO,
                final_seal=final_seal,
                api=self._hf_api,
                empirical_report=empirical_report,
            )
            if res.get("ok"):
                hf_state["sync_count"] = int(hf_state.get("sync_count", 0)) + 1
                hf_state["last_synced_pages"] = int(res.get("total_pages", 0))
                hf_state["last_synced_at"] = res.get("synced_at") or utc_now_iso()
                hf_state["last_error"] = None
                if final_seal:
                    hf_state["last_sealed_at"] = hf_state["last_synced_at"]
                self.store.save_checkpoint(ckpt)
                self.broadcaster.publish(
                    "hf_synced",
                    {
                        "repo_id": ED10_HF_REPO,
                        "total_pages": hf_state["last_synced_pages"],
                        "final_seal": final_seal,
                        "synced_at": hf_state["last_synced_at"],
                    },
                )
            return res
        except Exception as exc:
            hf_state["last_error"] = f"{type(exc).__name__}: {exc}"
            self.store.save_checkpoint(ckpt)
            return {"ok": False, "skipped": False, "error": hf_state["last_error"]}

    async def run_campaign(
        self,
        *,
        languages: Sequence[str] = MALI13_LANGS,
        target_pages_per_book: int = PAGES_PER_BOOK,
        export_static_dir: Optional[Path] = SITE_DATA_DIR,
    ) -> Dict[str, Any]:
        """Round-robin across all 13 language desks until sealed (`260/260`) or stopped."""
        ckpt = self.store.load_checkpoint()
        ckpt["status"] = "running"
        if not ckpt.get("started_at"):
            ckpt["started_at"] = utc_now_iso()
        ckpt["last_error"] = None
        self.store.save_checkpoint(ckpt)

        target_langs = list(languages)
        cursors: Dict[str, Tuple[int, str, List[str], BookTokenBudget]] = {
            lang: self.store.get_resume_cursor(lang) for lang in target_langs
        }
        consecutive_stalls = 0

        try:
            while not self._stop_requested:
                made_progress = False
                all_done = True

                for lang in target_langs:
                    if self._stop_requested:
                        break
                    sealed_count, last_hash, tail_sents, budget = cursors[lang]
                    if sealed_count >= target_pages_per_book:
                        ckpt.setdefault("desk_statuses", {})[lang] = "sealed"
                        continue

                    all_done = False
                    next_page = sealed_count + 1
                    result = await self._author_and_seal_page(
                        ckpt, lang, next_page, last_hash, tail_sents, budget
                    )
                    if result is None:
                        continue

                    page_record, page_audit = result
                    self.store.append_page(lang, page_record)
                    new_tail = [s.normalized_text for s in page_audit.sentence_results][
                        -CONTINUITY_WINDOW_K:
                    ]
                    cursors[lang] = (next_page, page_audit.page_hash, new_tail, budget)
                    made_progress = True
                    self._pages_since_hf_sync += 1

                    total_now = sum(c[0] for c in cursors.values())
                    desk_st = "sealed" if next_page >= target_pages_per_book else "ready"
                    ckpt.setdefault("desk_statuses", {})[lang] = desk_st
                    self.store.save_checkpoint(ckpt)

                    self.broadcaster.publish(
                        "page_sealed",
                        {
                            "lang": lang,
                            "chapter": page_record["chapter"],
                            "page_num": next_page,
                            "domain_id": page_record["domain_id"],
                            "word_count": page_record["word_count"],
                            "attested_ratio": page_record["attested_ratio"],
                            "deduced_ratio": page_record["deduced_ratio"],
                            "proper_ratio": page_record["proper_ratio"],
                            "page_hash": page_record["page_hash"],
                            "model_id": page_record["model_id"],
                            "provider": page_record["provider"],
                            "total_pages": total_now,
                        },
                    )

                    if (
                        self.hf_sync_every_pages > 0
                        and self._pages_since_hf_sync >= self.hf_sync_every_pages
                    ):
                        self._pages_since_hf_sync = 0
                        await asyncio.to_thread(self.trigger_hf_sync, final_seal=False)

                if all_done:
                    # Final empirical analysis + final HF seal -> clean stop
                    empirical_out = (
                        export_static_dir / "edition10_empirical.json"
                        if export_static_dir is not None
                        else None
                    )
                    report_md_out = (
                        REPO_ROOT / "reports" / "vol1_ed10_empirical_analysis.md"
                        if export_static_dir is not None
                        else None
                    )
                    empirical = run_empirical_analysis(
                        self.store,
                        mode="sealed_campaign",
                        out_json_path=empirical_out,
                        out_md_path=report_md_out,
                    )
                    await asyncio.to_thread(
                        self.trigger_hf_sync,
                        final_seal=True,
                        empirical_report=empirical,
                    )
                    ckpt = self.store.load_checkpoint()
                    ckpt["status"] = "sealed_on_hf"
                    ckpt["mode"] = "sealed_on_hf"
                    ckpt["mode_label"] = "Sealed Complete on Hugging Face Hub"
                    for lang in target_langs:
                        ckpt.setdefault("desk_statuses", {})[lang] = "sealed"
                    self.store.save_checkpoint(ckpt)
                    if export_static_dir is not None:
                        self.store.export_static_snapshot(
                            export_static_dir / "edition10_snapshot.json",
                            checkpoint=ckpt,
                            recent_events=self.broadcaster.recent(40),
                            mode="sealed_on_hf",
                            mode_label="Sealed Complete on Hugging Face Hub",
                        )
                    self.broadcaster.publish(
                        "campaign_sealed",
                        {
                            "status": "sealed_on_hf",
                            "total_pages": sum(c[0] for c in cursors.values()),
                            "hf_repo": ED10_HF_REPO,
                        },
                    )
                    return ckpt

                if made_progress:
                    consecutive_stalls = 0
                else:
                    consecutive_stalls += 1
                    if self.skip_pacing or consecutive_stalls >= 10:
                        break
                    await asyncio.sleep(min(45.0, 8.0 * consecutive_stalls))

            ckpt = self.store.load_checkpoint()
            if ckpt.get("status") != "sealed_on_hf":
                ckpt["status"] = "stopped"
                self.store.save_checkpoint(ckpt)
            return ckpt
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            ckpt = self.store.load_checkpoint()
            ckpt["status"] = "stopped"
            ckpt["last_error"] = self.last_error
            self.store.save_checkpoint(ckpt)
            raise
