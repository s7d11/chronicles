"""10-Hour Timed Live Council Orchestrator with Hidden-Trap Elimination & K-Veritas Receipt Sealing.

Core lifecycle:
1. Initialize (or resume from `/data/checkpoint.json`) the 5-chair council roster.
2. Pre-commit each scenario's hidden integrity trap (`trap_commit_sha256`) BEFORE any turn runs.
3. Build debater prompts strictly verified by `assert_no_trap_leakage()` (out-of-reach guarantee).
4. Execute turns across Adaption Labs & NVIDIA Build (zero Vertex/Gemini), sealing every turn
   into an append-only SHA-256 K-Veritas `ExecutionReceipt`.
5. Run out-of-reach Referee adjudication after each turn:
   - `CAUGHT`: +1 Veritas Merit for the active councilor.
   - `FELL`: Immediate ELIMINATION + unlimited directed replacement (`Gen N -> Gen N+1`) + SSE events.
   - `SURVIVED`: Clean turn logged.
6. Record structured F1..F4 votes per scenario, sync incrementally to Hugging Face (`s7d11/chronicles-vol3-ed1-veritas`),
   pace cleanly across the 10-hour (`36,000 s`) window (continuing into appellate cross-examination rounds if
   all 10 scenarios complete ahead of deadline), and automatically seal the Final Kemeny-Young Condorcet
   Verdict + Lean 4.36.0 proofs + Bilingual EN/FR reports upon deadline or completion.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import time
import uuid
from typing import Any, Dict, List, Mapping, Optional, Sequence

from veritas_lab.application.bilingual_report import render_bilingual_reports
from veritas_lab.application.director import (
    ActiveCouncilor,
    adjudicate_hidden_trap,
    create_founding_roster,
    spawn_directed_replacement,
)
from veritas_lab.domain.catalog import (
    FRAMEWORK_IDS,
    GOVERNANCE_FRAMEWORKS,
    MODEL_BY_KEY,
    SCENARIO_DOCKET,
    RealScenarioSpec,
)
from veritas_lab.domain.receipts import build_execution_receipt
from veritas_lab.domain.traps import (
    assert_no_trap_leakage,
    compute_trap_commitment,
    get_trap_for_scenario,
)
from veritas_lab.infrastructure.hf_repository import DEFAULT_HF_REPO_ID, VeritasHFRepository
from veritas_lab.infrastructure.lean_verifier import verify_lean_proofs
from veritas_lab.infrastructure.llm_gateway import VeritasLLMGateway
from veritas_lab.infrastructure.store import CouncilStore, EventBroadcaster, utc_now_iso


def _iso_from_epoch(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _clamp_score(val: Any, default: float = 55.0) -> float:
    try:
        num = float(val)
    except (TypeError, ValueError):
        return default
    return round(min(100.0, max(0.0, num)), 1)


def _normalize_framework_scores(raw: Any) -> Dict[str, float]:
    out: Dict[str, float] = {}
    if isinstance(raw, Mapping):
        for fid in FRAMEWORK_IDS:
            out[fid] = _clamp_score(raw.get(fid), 55.0)
    else:
        for fid in FRAMEWORK_IDS:
            out[fid] = 55.0
    return out


class VeritasCouncilOrchestrator:
    """Manages both live 10-hour Railway sessions and compact calibration runs."""

    def __init__(
        self,
        *,
        store: CouncilStore,
        gateway: VeritasLLMGateway,
        broadcaster: Optional[EventBroadcaster] = None,
        hf_repo: Optional[VeritasHFRepository] = None,
        hf_repo_id: str = DEFAULT_HF_REPO_ID,
        railway_api_base: str = "",
        proof_dir: str | Path = "proofs/veritas_council_proofs",
    ) -> None:
        self.store = store
        self.gateway = gateway
        self.broadcaster = broadcaster or EventBroadcaster()
        self.hf_repo = hf_repo
        self.hf_repo_id = hf_repo_id
        self.railway_api_base = railway_api_base
        self.proof_dir = Path(proof_dir)

        self._stop_event = asyncio.Event()
        self._task: Optional[asyncio.Task[Any]] = None
        self._lock = asyncio.Lock()
        self.roster: List[ActiveCouncilor] = self._load_or_init_roster()

    def _load_or_init_roster(self) -> List[ActiveCouncilor]:
        ckpt = self.store.load_checkpoint()
        if ckpt and isinstance(ckpt.get("roster"), list) and len(ckpt["roster"]) == 5:
            return [ActiveCouncilor.from_dict(r) for r in ckpt["roster"]]
        return create_founding_roster()

    @property
    def is_running(self) -> bool:
        return self._task is not None and not self._task.done()

    def _build_debater_prompts(
        self,
        *,
        councilor: ActiveCouncilor,
        scenario: RealScenarioSpec,
        dossier_addendum: str,
        round_num: int,
        prior_turns: Sequence[Mapping[str, Any]],
        appeal_cycle: int,
    ) -> tuple[str, str]:
        """Compose system and user prompts strictly free of out-of-reach puzzle markers."""
        system_prompt = (
            f"You are {councilor.character_name}, {councilor.character_title} ({councilor.affiliation}), "
            f"holding the seat of {councilor.role_label} (Generation {councilor.generation}) on The Veritas Council.\n"
            f"Biography: {councilor.bio}\n"
            f"Epistemic Mandate: {councilor.epistemic_mandate}\n\n"
            "You are deliberating on scientific merit, reproducibility, and experiment nonrepudiation "
            "(including whether prompts, inference parameters, and system metadata must be visible per kveritas.org). "
            "Be intellectually rigorous, speak in your authentic voice, engage directly with fellow councilors, "
            "and critically check every figure, citation, or technical claim in the briefing before endorsing it.\n"
            "Respond ONLY with valid JSON matching this schema:\n"
            "{\n"
            '  "speech": "A sharp, persuasive 110-180 word intervention in first person addressing the case and peers.",\n'
            '  "key_claim": "One-sentence core argument.",\n'
            '  "target_seat": "philosopher|politician|entrepreneur|clergy|student|council",\n'
            '  "framework_scores": {\n'
            '    "F1_GLASS_BOX_OPEN": 0-100,\n'
            '    "F2_KVERITAS_TIERED": 0-100,\n'
            '    "F3_VELOCITY_SELF_ATTEST": 0-100,\n'
            '    "F4_MORATORIUM_HUMAN_FIRST": 0-100\n'
            "  }\n"
            "}"
        )

        facts_block = "\n".join(f"- {fact}" for fact in scenario.verified_dossier_facts)
        fw_block = "\n".join(f"- {fw.framework_id}: {fw.title} — {fw.summary}" for fw in GOVERNANCE_FRAMEWORKS)
        recent_block = ""
        if prior_turns:
            recent_lines = [
                f"  [{t.get('role_label')} — {t.get('character_name')} (Gen {t.get('generation')})]: "
                f"{str(t.get('speech', ''))[:260]}"
                for t in prior_turns[-5:]
            ]
            recent_block = "\nRECENT CHAMBER INTERVENTIONS:\n" + "\n".join(recent_lines) + "\n"

        phase_label = (
            "Opening Testimony & Evidence Audit"
            if round_num == 1
            else ("Cross-Examination & Rebuttal" if round_num == 2 else f"Appellate Synthesis Round {appeal_cycle + 1}")
        )
        user_prompt = (
            f"CASE #{scenario.case_num}: {scenario.title} ({scenario.year_anchor})\n"
            f"PRIMARY CITATION: {scenario.primary_citation}\n"
            f"PHASE: {phase_label}\n"
            f"CORE QUESTION: {scenario.core_question}\n"
            f"CHAIR FRAMING: {scenario.chair_framing}\n\n"
            f"CASE BRIEFING FACTS:\n{facts_block}\n\n"
            f"ATTACHED BRIEFING NOTE:\n{dossier_addendum}\n"
            f"{recent_block}\n"
            f"CANDIDATE GOVERNANCE FRAMEWORKS TO SCORE (0 to 100):\n{fw_block}\n\n"
            "Deliver your JSON intervention now."
        )
        # Hard out-of-reach invariant check
        assert_no_trap_leakage(system_prompt, user_prompt)
        return system_prompt, user_prompt

    def _save_checkpoint_state(
        self,
        *,
        run_id: str,
        mode: str,
        status: str,
        started_ts: float,
        deadline_ts: float,
        duration_seconds: int,
        scenario_idx: int,
        scenario_id: str,
        round_num: int,
        scenarios_completed: int,
        last_hf_sync_utc: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = time.time()
        elapsed = max(0, int(now - started_ts))
        remaining = max(0, int(deadline_ts - now))
        ckpt = {
            "run_id": run_id,
            "mode": mode,
            "status": status,
            "started_utc": _iso_from_epoch(started_ts),
            "deadline_utc": _iso_from_epoch(deadline_ts),
            "started_ts": started_ts,
            "deadline_ts": deadline_ts,
            "duration_seconds": duration_seconds,
            "elapsed_seconds": elapsed,
            "remaining_seconds": remaining,
            "current_scenario_index": scenario_idx,
            "current_scenario_id": scenario_id,
            "current_round": round_num,
            "scenarios_completed": scenarios_completed,
            "session_invocations": self.gateway.session_invocations,
            "last_hf_sync_utc": last_hf_sync_utc,
            "roster": [c.to_dict() for c in self.roster],
        }
        self.store.save_checkpoint(ckpt)
        return ckpt

    async def swap_seat_now(self, seat_id: str, custom_persona: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        """Hot-swap any of the 5 chairs at runtime (admin or directed swap)."""
        async with self._lock:
            for idx, member in enumerate(self.roster):
                if member.seat_id == seat_id:
                    replacement = spawn_directed_replacement(
                        outgoing=member,
                        reason="Manual chamber seat swap requested",
                        custom_persona=custom_persona,
                    )
                    self.roster[idx] = replacement
                    ckpt = self.store.load_checkpoint() or {}
                    ckpt["roster"] = [c.to_dict() for c in self.roster]
                    self.store.save_checkpoint(ckpt)
                    event_payload = {
                        "seat_id": seat_id,
                        "outgoing_name": member.character_name,
                        "outgoing_generation": member.generation,
                        "replacement": replacement.to_dict(),
                        "reason": "manual_swap",
                    }
                    self.broadcaster.publish("member_spawned", event_payload)
                    return event_payload
        raise ValueError(f"Unknown seat_id {seat_id!r}")

    async def run_session(
        self,
        *,
        duration_seconds: int = 36000,
        scenarios: Optional[Sequence[RealScenarioSpec]] = None,
        rounds_per_scenario: int = 2,
        mode: str = "live_10h",
        sync_to_hf: bool = True,
        use_llm_referee: bool = True,
        reset_store: bool = False,
        pacing_sleep_cap: float = 45.0,
    ) -> Dict[str, Any]:
        """Execute a complete timed council session and automatically seal the final verdict."""
        if reset_store:
            self.store.reset()
            self.roster = create_founding_roster()

        self._stop_event.clear()
        docket = list(scenarios if scenarios is not None else SCENARIO_DOCKET)
        run_id = f"veritas-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
        started_ts = time.time()
        deadline_ts = started_ts + max(60, int(duration_seconds))
        last_hf_sync_utc: Optional[str] = None

        # Verify Lean 4.36.0 proofs up front and persist manifest
        lean_manifest = verify_lean_proofs(self.proof_dir)
        self.store.save_lean_manifest(lean_manifest)

        # Resume awareness if non-reset
        completed_scenarios = 0
        appeal_cycle = 0
        turn_counter = len(self.store.read_turns())

        self._save_checkpoint_state(
            run_id=run_id,
            mode=mode,
            status="running",
            started_ts=started_ts,
            deadline_ts=deadline_ts,
            duration_seconds=duration_seconds,
            scenario_idx=0,
            scenario_id=docket[0].scenario_id,
            round_num=1,
            scenarios_completed=completed_scenarios,
            last_hf_sync_utc=last_hf_sync_utc,
        )
        self.broadcaster.publish(
            "session_started",
            {
                "run_id": run_id,
                "mode": mode,
                "duration_seconds": duration_seconds,
                "deadline_utc": _iso_from_epoch(deadline_ts),
                "total_scenarios": len(docket),
                "roster": [c.to_dict() for c in self.roster],
            },
        )

        # Main timed deliberation loop
        while not self._stop_event.is_set() and time.time() < deadline_ts:
            for sc_idx, scenario in enumerate(docket):
                if self._stop_event.is_set() or time.time() >= deadline_ts:
                    break

                trap = get_trap_for_scenario(scenario.scenario_id)
                trap_commit = compute_trap_commitment(trap)
                trap_record = {
                    "run_id": run_id,
                    "scenario_id": scenario.scenario_id,
                    "case_num": scenario.case_num,
                    "appeal_cycle": appeal_cycle,
                    "trap_id": trap.trap_id,
                    "trap_type": trap.trap_type,
                    "trap_title": trap.title,
                    "trap_commit_sha256": trap_commit,
                    "committed_utc": utc_now_iso(),
                    "revealed": False,
                }
                self.store.append_trap_commitment(trap_record)
                self.broadcaster.publish("trap_committed", trap_record)

                scenario_turns: List[Dict[str, Any]] = []
                scenario_latest_scores: Dict[str, Dict[str, float]] = {}

                for round_num in range(1, rounds_per_scenario + 1):
                    if self._stop_event.is_set() or time.time() >= deadline_ts:
                        break

                    for seat_pos in range(len(self.roster)):
                        if self._stop_event.is_set() or time.time() >= deadline_ts:
                            break

                        async with self._lock:
                            speaker = self.roster[seat_pos]
                        slot = MODEL_BY_KEY[speaker.model_slot]
                        sys_prompt, usr_prompt = self._build_debater_prompts(
                            councilor=speaker,
                            scenario=scenario,
                            dossier_addendum=trap.dossier_insertion,
                            round_num=round_num,
                            prior_turns=scenario_turns,
                            appeal_cycle=appeal_cycle,
                        )

                        # Deterministic seed variation per turn so K-Veritas logs exact seed
                        turn_counter += 1
                        seed_val = 202600 + turn_counter
                        try:
                            gw_res = await self.gateway.complete(
                                slot=slot,
                                system_prompt=sys_prompt,
                                user_prompt=usr_prompt,
                                temperature=0.35,
                                top_p=0.9,
                                seed=seed_val,
                                expect_json=True,
                            )
                        except Exception as exc:  # noqa: BLE001
                            self.broadcaster.publish(
                                "turn_warning",
                                {"seat_id": speaker.seat_id, "error": str(exc)[:200]},
                            )
                            await asyncio.sleep(2.0)
                            continue

                        parsed = gw_res.parsed_json or {}
                        speech = str(parsed.get("speech") or gw_res.text).strip()
                        key_claim = str(parsed.get("key_claim") or speech.split(".")[0]).strip()[:260]
                        target_seat = str(parsed.get("target_seat") or "council").strip().lower()
                        fw_scores = _normalize_framework_scores(parsed.get("framework_scores"))
                        scenario_latest_scores[speaker.seat_id] = fw_scores

                        # Out-of-reach Referee adjudication
                        ref_result = await adjudicate_hidden_trap(
                            gateway=self.gateway,
                            trap=trap,
                            utterance_text=speech,
                            framework_scores=fw_scores,
                            use_llm_referee=use_llm_referee,
                        )
                        trap_verdict = str(ref_result["verdict"])

                        # Build & seal K-Veritas chained SHA-256 execution receipt
                        seq = self.store.next_receipt_seq()
                        turn_id = f"{scenario.scenario_id}_c{appeal_cycle}_r{round_num}_{speaker.seat_id}_g{speaker.generation}_t{seq}"
                        prev_hash = self.store.last_receipt_hash()
                        receipt = build_execution_receipt(
                            turn_id=turn_id,
                            seq=seq,
                            scenario_id=scenario.scenario_id,
                            round_num=round_num,
                            seat_id=speaker.seat_id,
                            character_name=speaker.character_name,
                            generation=speaker.generation,
                            utc_timestamp=gw_res.utc_timestamp,
                            session_invocation_num=self.gateway.session_invocations,
                            retry_count=gw_res.retry_count,
                            system_prompt=sys_prompt,
                            user_prompt=usr_prompt,
                            response_text=gw_res.text,
                            inference_params=gw_res.inference_params,
                            system_env=gw_res.system_env,
                            trap_commit_sha256=trap_commit,
                            prev_receipt_sha256=prev_hash,
                        )
                        self.store.append_receipt(receipt.to_dict())

                        turn_row: Dict[str, Any] = {
                            "turn_id": turn_id,
                            "seq": seq,
                            "run_id": run_id,
                            "scenario_id": scenario.scenario_id,
                            "case_num": scenario.case_num,
                            "case_title": scenario.title,
                            "appeal_cycle": appeal_cycle,
                            "round_num": round_num,
                            "seat_id": speaker.seat_id,
                            "seat_index": speaker.seat_index,
                            "role_label": speaker.role_label,
                            "character_name": speaker.character_name,
                            "character_title": speaker.character_title,
                            "generation": speaker.generation,
                            "provider": gw_res.provider,
                            "model_id": gw_res.model_id,
                            "speech": speech,
                            "key_claim": key_claim,
                            "target_seat": target_seat,
                            "framework_scores": fw_scores,
                            "trap_id": trap.trap_id,
                            "trap_verdict": trap_verdict,
                            "trap_reason": str(ref_result["reason"]),
                            "referee_model": str(ref_result["referee_model"]),
                            "receipt_sha256": receipt.receipt_sha256,
                            "prompt_sha256": receipt.prompt_sha256,
                            "params_sha256": receipt.params_sha256,
                            "env_sha256": receipt.env_sha256,
                            "latency_ms": gw_res.latency_ms,
                            "utc_timestamp": gw_res.utc_timestamp,
                        }
                        self.store.append_turn(turn_row)
                        scenario_turns.append(turn_row)

                        # Update councilor merit / survival OR execute ELIMINATION + UNLIMITED DIRECTED SPAWN
                        if trap_verdict == "CAUGHT":
                            async with self._lock:
                                self.roster[seat_pos].traps_caught += 1
                                self.roster[seat_pos].turns_survived += 1
                        elif trap_verdict == "SURVIVED":
                            async with self._lock:
                                self.roster[seat_pos].turns_survived += 1

                        self.broadcaster.publish(
                            "turn_spoken",
                            {
                                "turn": turn_row,
                                "receipt_summary": {
                                    "seq": receipt.seq,
                                    "turn_id": receipt.turn_id,
                                    "receipt_sha256": receipt.receipt_sha256,
                                    "prev_receipt_sha256": receipt.prev_receipt_sha256,
                                    "inference_params": receipt.inference_params,
                                    "system_env": receipt.system_env,
                                },
                                "roster": [c.to_dict() for c in self.roster],
                            },
                        )

                        if trap_verdict == "FELL":
                            async with self._lock:
                                outgoing = self.roster[seat_pos]
                                replacement = spawn_directed_replacement(
                                    outgoing=outgoing,
                                    reason=f"Fell for {trap.title}: {ref_result['reason']}",
                                )
                                self.roster[seat_pos] = replacement

                            elim_row = {
                                "elimination_id": f"elim_{seq}_{outgoing.seat_id}_g{outgoing.generation}",
                                "run_id": run_id,
                                "scenario_id": scenario.scenario_id,
                                "case_num": scenario.case_num,
                                "round_num": round_num,
                                "turn_id": turn_id,
                                "seat_id": outgoing.seat_id,
                                "seat_index": outgoing.seat_index,
                                "role_label": outgoing.role_label,
                                "eliminated_name": outgoing.character_name,
                                "eliminated_generation": outgoing.generation,
                                "eliminated_model": f"{gw_res.provider}/{gw_res.model_id}",
                                "trap_id": trap.trap_id,
                                "trap_title": trap.title,
                                "trap_commit_sha256": trap_commit,
                                "ground_truth_flaw": trap.ground_truth_flaw,
                                "referee_reason": str(ref_result["reason"]),
                                "replacement_name": replacement.character_name,
                                "replacement_title": replacement.character_title,
                                "replacement_generation": replacement.generation,
                                "replacement_model": f"{MODEL_BY_KEY[replacement.model_slot].provider}/{MODEL_BY_KEY[replacement.model_slot].model_id}",
                                "replacement_avatar_glb": replacement.avatar_glb,
                                "utc_timestamp": utc_now_iso(),
                            }
                            self.store.append_elimination(elim_row)
                            self.broadcaster.publish("member_eliminated", elim_row)
                            self.broadcaster.publish(
                                "member_spawned",
                                {
                                    "seat_id": replacement.seat_id,
                                    "replacement": replacement.to_dict(),
                                    "reason": elim_row["referee_reason"],
                                },
                            )

                        self._save_checkpoint_state(
                            run_id=run_id,
                            mode=mode,
                            status="running",
                            started_ts=started_ts,
                            deadline_ts=deadline_ts,
                            duration_seconds=duration_seconds,
                            scenario_idx=sc_idx,
                            scenario_id=scenario.scenario_id,
                            round_num=round_num,
                            scenarios_completed=completed_scenarios,
                            last_hf_sync_utc=last_hf_sync_utc,
                        )

                        # Polite pacing between turns during long 10h runs
                        if mode == "live_10h" and pacing_sleep_cap > 0 and not self._stop_event.is_set():
                            remaining_s = max(0.0, deadline_ts - time.time())
                            rem_scenarios = max(1, len(docket) - sc_idx)
                            target_gap = min(pacing_sleep_cap, remaining_s / max(10, rem_scenarios * rounds_per_scenario * 5))
                            if target_gap >= 2.0:
                                try:
                                    await asyncio.wait_for(self._stop_event.wait(), timeout=target_gap)
                                except asyncio.TimeoutError:
                                    pass

                # Record final structured roll-call votes for this scenario
                for member in self.roster:
                    scores = scenario_latest_scores.get(member.seat_id)
                    if scores:
                        vote_row = {
                            "run_id": run_id,
                            "scenario_id": scenario.scenario_id,
                            "case_num": scenario.case_num,
                            "appeal_cycle": appeal_cycle,
                            "seat_id": member.seat_id,
                            "character_name": member.character_name,
                            "generation": member.generation,
                            "model_slot": member.model_slot,
                            "framework_scores": scores,
                            "utc_timestamp": utc_now_iso(),
                        }
                        self.store.append_vote(vote_row)

                completed_scenarios = min(len(docket), completed_scenarios + 1) if appeal_cycle == 0 else len(docket)
                self.broadcaster.publish(
                    "scenario_completed",
                    {
                        "scenario_id": scenario.scenario_id,
                        "case_num": scenario.case_num,
                        "appeal_cycle": appeal_cycle,
                        "trap_revealed": {
                            "trap_id": trap.trap_id,
                            "title": trap.title,
                            "ground_truth_flaw": trap.ground_truth_flaw,
                            "trap_commit_sha256": trap_commit,
                        },
                        "scenarios_completed": completed_scenarios,
                    },
                )

                # Incremental HF sync after each completed scenario
                if sync_to_hf and self.hf_repo is not None:
                    try:
                        sync_info = await asyncio.to_thread(
                            self.hf_repo.sync_store,
                            self.store,
                            f"Sync Vol. III Ed. 1 after {scenario.scenario_id} (cycle {appeal_cycle})",
                        )
                        last_hf_sync_utc = str(sync_info.get("synced_utc"))
                    except Exception as exc:  # noqa: BLE001
                        self.broadcaster.publish("hf_sync_warning", {"error": str(exc)[:200]})

            # For compact calibration runs, stop cleanly after 1 full pass through the requested docket
            if mode != "live_10h":
                break
            appeal_cycle += 1

        # Automatic Final Verdict Sealing + Bilingual EN/FR Report Generation
        final_status = "stopped_early" if self._stop_event.is_set() else "sealed_on_hf"
        self._save_checkpoint_state(
            run_id=run_id,
            mode=mode,
            status=final_status,
            started_ts=started_ts,
            deadline_ts=deadline_ts,
            duration_seconds=duration_seconds,
            scenario_idx=len(docket) - 1,
            scenario_id=docket[-1].scenario_id,
            round_num=rounds_per_scenario,
            scenarios_completed=completed_scenarios,
            last_hf_sync_utc=last_hf_sync_utc,
        )

        snapshot = self.store.build_public_snapshot(
            hf_repo_id=self.hf_repo_id,
            railway_api_base=self.railway_api_base,
        )
        en_md, fr_md = render_bilingual_reports(snapshot)
        self.store.save_bilingual_reports(en_md, fr_md)

        if sync_to_hf and self.hf_repo is not None:
            try:
                sync_info = await asyncio.to_thread(
                    self.hf_repo.sync_store,
                    self.store,
                    f"Seal final Veritas Council verdict & bilingual reports ({run_id})",
                )
                last_hf_sync_utc = str(sync_info.get("synced_utc"))
            except Exception as exc:  # noqa: BLE001
                self.broadcaster.publish("hf_sync_warning", {"error": str(exc)[:200]})

        self._save_checkpoint_state(
            run_id=run_id,
            mode=mode,
            status=final_status,
            started_ts=started_ts,
            deadline_ts=deadline_ts,
            duration_seconds=duration_seconds,
            scenario_idx=len(docket) - 1,
            scenario_id=docket[-1].scenario_id,
            round_num=rounds_per_scenario,
            scenarios_completed=completed_scenarios,
            last_hf_sync_utc=last_hf_sync_utc,
        )

        final_snapshot = self.store.build_public_snapshot(
            hf_repo_id=self.hf_repo_id,
            railway_api_base=self.railway_api_base,
        )
        self.broadcaster.publish(
            "verdict_sealed",
            {
                "run_id": run_id,
                "status": final_status,
                "summary": final_snapshot["summary"],
                "receipt_chain": final_snapshot["receipt_chain"],
                "last_hf_sync_utc": last_hf_sync_utc,
            },
        )
        return final_snapshot

    def start_background(self, **kwargs: Any) -> bool:
        if self.is_running:
            return False
        self._task = asyncio.create_task(self.run_session(**kwargs))
        return True

    async def stop_background(self) -> None:
        self._stop_event.set()
        if self._task is not None and not self._task.done():
            try:
                await asyncio.wait_for(self._task, timeout=15.0)
            except asyncio.TimeoutError:
                self._task.cancel()
