"""Crash-safe JSONL/Checkpoint storage and bounded async SSE broadcaster for The Veritas Council."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set

from veritas_lab.domain.catalog import (
    FOUNDING_CHAIRS,
    GOVERNANCE_FRAMEWORKS,
    SCENARIO_DOCKET,
)
from veritas_lab.domain.council_math import compute_survival_and_verdict_summary
from veritas_lab.domain.receipts import (
    GENESIS_RECEIPT_HASH,
    compute_prompt_phacking_risk,
    verify_receipt_chain,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class EventBroadcaster:
    """Bounded async pub/sub hub for Server-Sent Events (flat RAM under slow clients)."""

    def __init__(self, max_queue_size: int = 128) -> None:
        self._max_queue_size = max_queue_size
        self._subscribers: Set[asyncio.Queue[Dict[str, Any]]] = set()

    def subscribe(self) -> asyncio.Queue[Dict[str, Any]]:
        q: asyncio.Queue[Dict[str, Any]] = asyncio.Queue(maxsize=self._max_queue_size)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[Dict[str, Any]]) -> None:
        self._subscribers.discard(q)

    def publish(self, event_type: str, payload: Mapping[str, Any]) -> None:
        envelope = {
            "event": event_type,
            "utc_timestamp": utc_now_iso(),
            "data": dict(payload),
        }
        for q in list(self._subscribers):
            if q.full():
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                q.put_nowait(envelope)
            except asyncio.QueueFull:
                pass

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)


class CouncilStore:
    """Append-only JSONL ledger + atomic checkpoint persistence for 10-hour live runs."""

    def __init__(self, data_dir: str | Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.turns_path = self.data_dir / "debate_turns.jsonl"
        self.receipts_path = self.data_dir / "execution_receipts.jsonl"
        self.eliminations_path = self.data_dir / "eliminations.jsonl"
        self.votes_path = self.data_dir / "scenario_votes.jsonl"
        self.traps_path = self.data_dir / "trap_commitments.jsonl"
        self.checkpoint_path = self.data_dir / "checkpoint.json"
        self.lean_path = self.data_dir / "lean_proofs.json"
        self.report_en_path = self.data_dir / "STUDY_REPORT_EN.md"
        self.report_fr_path = self.data_dir / "STUDY_REPORT_FR.md"

    def reset(self) -> None:
        for p in (
            self.turns_path,
            self.receipts_path,
            self.eliminations_path,
            self.votes_path,
            self.traps_path,
            self.checkpoint_path,
        ):
            if p.exists():
                p.unlink()

    def _append_jsonl(self, path: Path, row: Mapping[str, Any]) -> None:
        line = json.dumps(dict(row), ensure_ascii=False, separators=(",", ":"))
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()

    def _read_jsonl(self, path: Path) -> List[Dict[str, Any]]:
        if not path.exists():
            return []
        rows: List[Dict[str, Any]] = []
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        rows.append(obj)
                except json.JSONDecodeError:
                    continue
        return rows

    def append_turn(self, row: Mapping[str, Any]) -> None:
        self._append_jsonl(self.turns_path, row)

    def append_receipt(self, row: Mapping[str, Any]) -> None:
        self._append_jsonl(self.receipts_path, row)

    def append_elimination(self, row: Mapping[str, Any]) -> None:
        self._append_jsonl(self.eliminations_path, row)

    def append_vote(self, row: Mapping[str, Any]) -> None:
        self._append_jsonl(self.votes_path, row)

    def append_trap_commitment(self, row: Mapping[str, Any]) -> None:
        self._append_jsonl(self.traps_path, row)

    def read_turns(self) -> List[Dict[str, Any]]:
        return self._read_jsonl(self.turns_path)

    def read_receipts(self) -> List[Dict[str, Any]]:
        return self._read_jsonl(self.receipts_path)

    def read_eliminations(self) -> List[Dict[str, Any]]:
        return self._read_jsonl(self.eliminations_path)

    def read_votes(self) -> List[Dict[str, Any]]:
        return self._read_jsonl(self.votes_path)

    def read_trap_commitments(self) -> List[Dict[str, Any]]:
        return self._read_jsonl(self.traps_path)

    def last_receipt_hash(self) -> str:
        receipts = self.read_receipts()
        if not receipts:
            return GENESIS_RECEIPT_HASH
        return str(receipts[-1].get("receipt_sha256") or GENESIS_RECEIPT_HASH)

    def next_receipt_seq(self) -> int:
        return len(self.read_receipts()) + 1

    def save_checkpoint(self, state: Mapping[str, Any]) -> None:
        tmp = self.checkpoint_path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(dict(state), fh, indent=2, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.checkpoint_path)

    def load_checkpoint(self) -> Optional[Dict[str, Any]]:
        if not self.checkpoint_path.exists():
            return None
        try:
            with open(self.checkpoint_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else None
        except (OSError, json.JSONDecodeError):
            return None

    def save_lean_manifest(self, manifest: Mapping[str, Any]) -> None:
        tmp = self.lean_path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(dict(manifest), fh, indent=2, ensure_ascii=False)
        os.replace(tmp, self.lean_path)

    def load_lean_manifest(self) -> Optional[Dict[str, Any]]:
        if not self.lean_path.exists():
            return None
        try:
            with open(self.lean_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else None
        except (OSError, json.JSONDecodeError):
            return None

    def save_bilingual_reports(self, en_markdown: str, fr_markdown: str) -> None:
        self.report_en_path.write_text(en_markdown, encoding="utf-8")
        self.report_fr_path.write_text(fr_markdown, encoding="utf-8")

    def read_report(self, lang: str) -> Optional[str]:
        path = self.report_fr_path if lang.lower().startswith("fr") else self.report_en_path
        if not path.exists():
            return None
        return path.read_text(encoding="utf-8")

    def build_public_snapshot(
        self,
        *,
        hf_repo_id: str = "s7d11/chronicles-vol3-ed1-veritas",
        railway_api_base: str = "",
        max_replay_turns: int = 80,
        max_replay_receipts: int = 40,
    ) -> Dict[str, Any]:
        """Build the compact public snapshot for `site/data/vol3_ed1.json` and `GET /api/vol3/state`."""
        ckpt = self.load_checkpoint() or {}
        turns = self.read_turns()
        receipts = self.read_receipts()
        eliminations = self.read_eliminations()
        votes = self.read_votes()
        trap_commits = self.read_trap_commitments()
        lean_manifest = self.load_lean_manifest() or {}

        chain_check = verify_receipt_chain(receipts)
        summary = compute_survival_and_verdict_summary(
            turns=turns, eliminations=eliminations, votes=votes
        )

        # Prompt p-hacking demonstration curve (k = 1, 2, 5, 10, 20, 50 unlogged trials at alpha=0.05)
        phacking_curve = [
            {
                "k_trials": k,
                "alpha": 0.05,
                "false_discovery_probability": round(compute_prompt_phacking_risk(0.05, k), 4),
            }
            for k in (1, 2, 5, 10, 20, 50)
        ]

        # Ensure founding chairs are always present even before any run starts
        roster = ckpt.get("roster")
        if not roster:
            roster = [
                {
                    "seat_id": ch.seat_id,
                    "seat_index": ch.seat_index,
                    "role_label": ch.role_label,
                    "character_name": ch.founding_name,
                    "character_title": ch.founding_title,
                    "affiliation": ch.founding_affiliation,
                    "bio": ch.founding_bio,
                    "epistemic_mandate": ch.epistemic_mandate,
                    "generation": 1,
                    "status": "active",
                    "model_slot": ch.initial_model_slot,
                    "avatar_glb": ch.avatar_glb,
                    "primary_color": ch.primary_color,
                    "accent_color": ch.accent_color,
                    "prop_type": ch.prop_type,
                    "traps_caught": 0,
                    "turns_survived": 0,
                }
                for ch in FOUNDING_CHAIRS
            ]

        return {
            "schema_version": "vol3_ed1_v1",
            "edition_id": "vol-03-no-01",
            "title": "The Veritas Council: Scientific Merit, Integrity & Nonrepudiation in the Age of LLMs",
            "generated_utc": utc_now_iso(),
            "hf_repo_id": hf_repo_id,
            "hf_avatar_base_url": f"https://huggingface.co/datasets/{hf_repo_id}/resolve/main/models/",
            "railway_api_base": railway_api_base,
            "session": {
                "run_id": ckpt.get("run_id", "unstarted"),
                "mode": ckpt.get("mode", "calibration_snapshot"),
                "status": ckpt.get("status", "idle"),
                "started_utc": ckpt.get("started_utc"),
                "deadline_utc": ckpt.get("deadline_utc"),
                "duration_seconds": int(ckpt.get("duration_seconds", 36000)),
                "elapsed_seconds": int(ckpt.get("elapsed_seconds", 0)),
                "remaining_seconds": int(ckpt.get("remaining_seconds", 0)),
                "current_scenario_index": int(ckpt.get("current_scenario_index", 0)),
                "current_scenario_id": ckpt.get("current_scenario_id", SCENARIO_DOCKET[0].scenario_id),
                "current_round": int(ckpt.get("current_round", 0)),
                "scenarios_completed": int(ckpt.get("scenarios_completed", 0)),
                "total_scenarios": len(SCENARIO_DOCKET),
                "session_invocations": int(ckpt.get("session_invocations", len(receipts))),
                "last_hf_sync_utc": ckpt.get("last_hf_sync_utc"),
            },
            "frameworks": [
                {
                    "framework_id": fw.framework_id,
                    "short_label": fw.short_label,
                    "title": fw.title,
                    "summary": fw.summary,
                }
                for fw in GOVERNANCE_FRAMEWORKS
            ],
            "scenarios": [
                {
                    "scenario_id": sc.scenario_id,
                    "case_num": sc.case_num,
                    "title": sc.title,
                    "year_anchor": sc.year_anchor,
                    "primary_citation": sc.primary_citation,
                    "core_question": sc.core_question,
                    "chair_framing": sc.chair_framing,
                }
                for sc in SCENARIO_DOCKET
            ],
            "roster": roster,
            "summary": summary,
            "receipt_chain": {
                "valid": chain_check["valid"],
                "count": chain_check["count"],
                "head_sha256": chain_check["head_sha256"],
                "errors": chain_check["errors"],
            },
            "phacking_curve": phacking_curve,
            "trap_commitments": trap_commits,
            "eliminations": eliminations,
            "votes": votes,
            "turns": turns[-max_replay_turns:],
            "receipts": receipts[-max_replay_receipts:],
            "lean_proofs": lean_manifest,
            "reports": {
                "en_path": "reports/vol3_ed1_veritas_council_en.md",
                "fr_path": "reports/vol3_ed1_veritas_council_fr.md",
                "en_available": self.report_en_path.exists(),
                "fr_available": self.report_fr_path.exists(),
            },
        }
