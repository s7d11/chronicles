"""Resumable Two-Run Campaign Orchestrator (Run 1: Validation -> Run 2: Extended Conclusive).

Manages:
- run1_validation (105 episodes: 100 Layer 1 + 5 Layer 2)
- run2_extended (765 episodes: 600 Stage 1A + 75 Stage 1B spatial + 90 Stage 2 Layer 2)
- Per-episode checkpointing to /data/runs/<run_id>/.active_campaign.json
- Live frame streaming to EventBroadcaster (read-only WebSocket/SSE viewers)
- Rolling atomic Hugging Face archival every N episodes
- Post-run sealed static snapshot export (site/data/ed7_<run_id>.json) for permanent UI replay
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from swarm_sebeni import (
    AblationArm,
    CAMPAIGN_PROFILES,
    CampaignProfile,
    LANGUAGES,
    SITE_DATA_DIR,
)
from swarm_sebeni.grammar_compiler import SebeniFST
from swarm_sebeni.metrics import evaluate_campaign_verdict
from swarm_sebeni.providers import ProviderRouter
from swarm_sebeni.simulator import SwarmSebeniSimulator
from swarm_sebeni.store import CampaignStore, atomic_write_json
from swarm_sebeni.telemetry import EventBroadcaster


@dataclass
class EpisodeSpec:
    ep_id: str
    stage: str  # "stage1a" | "stage1b" | "stage2"
    lang: str
    arm: str
    seed: int
    r_comm: float
    total_ticks: int
    enable_layer2: bool
    turnover_tick: int
    shock_tick: int


def build_campaign_queue(profile: CampaignProfile) -> List[EpisodeSpec]:
    """Deterministically enumerate every episode in a campaign profile."""
    queue: List[EpisodeSpec] = []

    # Stage 1A: Layer 1 factorial (arms x 5 languages x seeds)
    for seed in range(profile.layer1_seeds):
        for lang in LANGUAGES:
            for arm in profile.layer1_arms:
                ep_id = f"s1a_{lang}_{arm.value}_seed{seed:02d}"
                queue.append(
                    EpisodeSpec(
                        ep_id=ep_id,
                        stage="stage1a",
                        lang=lang,
                        arm=arm.value,
                        seed=seed,
                        r_comm=3.5,
                        total_ticks=profile.layer1_ticks,
                        enable_layer2=False,
                        turnover_tick=profile.turnover_tick,
                        shock_tick=profile.shock_tick,
                    )
                )

    # Stage 1B: Spatial radius sensitivity sweep (Arm A across all 5 languages)
    for r_comm in profile.spatial_radii:
        r_tag = "inf" if r_comm >= 50.0 else str(r_comm).replace(".", "p")
        for seed in range(profile.spatial_seeds):
            for lang in LANGUAGES:
                ep_id = f"s1b_{lang}_r{r_tag}_seed{seed:02d}"
                queue.append(
                    EpisodeSpec(
                        ep_id=ep_id,
                        stage="stage1b",
                        lang=lang,
                        arm=AblationArm.ARM_A.value,
                        seed=100 + seed,
                        r_comm=r_comm,
                        total_ticks=profile.layer1_ticks,
                        enable_layer2=False,
                        turnover_tick=0,
                        shock_tick=0,
                    )
                )

    # Stage 2: Paced Layer 2 LLM Sovereign stratum
    for seed in range(profile.layer2_seeds):
        for lang in LANGUAGES:
            for arm in profile.layer2_arms:
                ep_id = f"s2_{lang}_{arm.value}_seed{seed:02d}"
                queue.append(
                    EpisodeSpec(
                        ep_id=ep_id,
                        stage="stage2",
                        lang=lang,
                        arm=arm.value,
                        seed=200 + seed,
                        r_comm=3.5,
                        total_ticks=profile.layer2_ticks,
                        enable_layer2=True,
                        turnover_tick=0,
                        shock_tick=0,
                    )
                )

    return queue


class CampaignOrchestrator:
    """Runs and resumes Swarm-Sebeni campaigns with live streaming & post-run replay."""

    def __init__(
        self,
        *,
        store: Optional[CampaignStore] = None,
        broadcaster: Optional[EventBroadcaster] = None,
        provider_router: Optional[ProviderRouter] = None,
        fst_dir: Path = SITE_DATA_DIR,
    ):
        self.store = store or CampaignStore()
        self.broadcaster = broadcaster or EventBroadcaster()
        self.provider_router = provider_router or ProviderRouter()
        self.fst_dir = fst_dir
        self._fst_cache: Dict[str, SebeniFST] = {}
        self._stop_requested: bool = False
        self._active_task: Optional[asyncio.Task] = None
        self.active_run_id: Optional[str] = None

    def _get_fst(self, lang: str) -> SebeniFST:
        if lang not in self._fst_cache:
            self._fst_cache[lang] = SebeniFST.from_json(self.fst_dir / f"sebeni_grammar_{lang}.json")
        return self._fst_cache[lang]

    def request_stop(self) -> None:
        self._stop_requested = True

    @property
    def is_running(self) -> bool:
        return self._active_task is not None and not self._active_task.done()

    async def run_campaign(
        self,
        run_id: str,
        *,
        resume: bool = True,
        max_episodes: Optional[int] = None,
        ticks_override: Optional[int] = None,
        export_static_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Execute (or resume) a campaign run_id and emit sealed verdict + replay bundle."""
        if run_id not in CAMPAIGN_PROFILES:
            raise ValueError(f"Unknown campaign run_id {run_id!r}; expected {list(CAMPAIGN_PROFILES)}")

        profile = CAMPAIGN_PROFILES[run_id]
        queue = build_campaign_queue(profile)
        if max_episodes is not None:
            queue = queue[:max_episodes]

        self._stop_requested = False
        self.active_run_id = run_id

        ckpt = self.store.load_checkpoint(run_id) if resume else None
        completed_ids: List[str] = list(ckpt.get("completed_episode_ids", [])) if ckpt else []
        completed_set = set(completed_ids)
        summaries: List[Dict[str, Any]] = list(ckpt.get("episode_summaries", [])) if ckpt else []
        featured_replays: Dict[str, List[Dict[str, Any]]] = dict(ckpt.get("featured_replays", {})) if ckpt else {}

        started_at = ckpt.get("started_at", time.time()) if ckpt else time.time()

        def _checkpoint(status: str, current_ep: Optional[str] = None, verdict: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
            state = {
                "run_id": run_id,
                "title": profile.title,
                "description": profile.description,
                "status": status,
                "started_at": started_at,
                "updated_at": round(time.time(), 3),
                "total_episodes": len(queue),
                "completed_episodes": len(completed_ids),
                "current_episode": current_ep,
                "completed_episode_ids": completed_ids,
                "episode_summaries": summaries,
                "featured_replays": featured_replays,
                "verdict": verdict,
                "provider_stats": dict(self.provider_router.stats),
            }
            self.store.save_checkpoint(run_id, state)
            return state

        _checkpoint("running")
        self.broadcaster.publish(
            "campaign_started",
            {
                "run_id": run_id,
                "title": profile.title,
                "total_episodes": len(queue),
                "completed_episodes": len(completed_ids),
            },
        )

        for idx, spec in enumerate(queue):
            if self._stop_requested:
                state = _checkpoint("paused", current_ep=spec.ep_id)
                self.broadcaster.publish("campaign_paused", {"run_id": run_id, "completed": len(completed_ids)})
                return state

            if spec.ep_id in completed_set:
                continue

            _checkpoint("running", current_ep=spec.ep_id)
            self.broadcaster.publish(
                "episode_started",
                {
                    "run_id": run_id,
                    "ep_id": spec.ep_id,
                    "index": idx + 1,
                    "total": len(queue),
                    "stage": spec.stage,
                    "lang": spec.lang,
                    "arm": spec.arm,
                    "seed": spec.seed,
                    "r_comm": spec.r_comm,
                    "enable_layer2": spec.enable_layer2,
                },
            )

            total_ticks = ticks_override if ticks_override is not None else spec.total_ticks
            sim = SwarmSebeniSimulator(
                lang=spec.lang,
                arm=AblationArm(spec.arm),
                seed=spec.seed,
                fst=self._get_fst(spec.lang),
                r_comm=spec.r_comm,
                turnover_tick=spec.turnover_tick if total_ticks >= spec.turnover_tick > 0 else 0,
                shock_tick=spec.shock_tick if total_ticks >= spec.shock_tick > 0 else 0,
                enable_layer2=spec.enable_layer2,
                provider_router=self.provider_router if spec.enable_layer2 else None,
            )

            def _on_frame(frame: Dict[str, Any]) -> None:
                self.broadcaster.publish(
                    "sim_frame",
                    {
                        "run_id": run_id,
                        "ep_id": spec.ep_id,
                        "stage": spec.stage,
                        **frame,
                    },
                )

            frame_iv = max(25, total_ticks // 20)
            ep_result = await sim.run_episode_async(
                total_ticks=total_ticks,
                epoch_interval=min(profile.epoch_interval, max(10, total_ticks // 10)),
                frame_interval=frame_iv,
                n_perms_final=200 if ticks_override else 1000,
                n_perms_epoch=50,
                on_frame=_on_frame,
            )
            ep_result["ep_id"] = spec.ep_id
            ep_result["stage"] = spec.stage
            ep_result["run_id"] = run_id

            # Persist full episode replay to /data
            self.store.save_episode(run_id, spec.ep_id, ep_result)

            # Keep compact summary in campaign manifest
            summary_row = {
                "ep_id": spec.ep_id,
                "stage": spec.stage,
                "lang": spec.lang,
                "arm": spec.arm,
                "seed": spec.seed,
                "r_comm": spec.r_comm,
                "total_ticks": total_ticks,
                "fst_checksum": ep_result["fst_checksum"],
                "branching_factor": ep_result["branching_factor"],
                "compute_modes": ep_result["compute_modes"],
                "final_metrics": ep_result["final_metrics"],
                "top_lexicon": ep_result["top_lexicon"][:6],
            }
            summaries.append(summary_row)
            completed_ids.append(spec.ep_id)
            completed_set.add(spec.ep_id)

            # Retain compact featured replays (5 languages Arm A + bam Arm B) for fast browser playback
            feat_key = f"{spec.lang}_{spec.arm}"
            featured_allow = {"bam_arm_a", "bam_arm_b", "ful_arm_a", "mey_arm_a", "bmq_arm_a", "ses_arm_a"}
            if feat_key in featured_allow and feat_key not in featured_replays:
                featured_replays[feat_key] = ep_result["replay_frames"]

            verdict_partial = evaluate_campaign_verdict(summaries)
            _checkpoint("running", current_ep=spec.ep_id, verdict=verdict_partial)
            self.broadcaster.publish(
                "episode_completed",
                {
                    "run_id": run_id,
                    "ep_id": spec.ep_id,
                    "completed": len(completed_ids),
                    "total": len(queue),
                    "final_metrics": ep_result["final_metrics"],
                },
            )

            # Rolling atomic HF archival every N episodes
            if len(completed_ids) % profile.hf_upload_every == 0:
                self.store.upload_file_to_hf(
                    self.store.checkpoint_path(run_id),
                    f"runs/{run_id}/campaign_checkpoint.json",
                )

            # Yield to event loop so WebSocket/SSE heartbeats stay responsive
            await asyncio.sleep(0)

        verdict = evaluate_campaign_verdict(summaries)
        self.store.save_verdict(run_id, verdict)
        final_state = _checkpoint("completed", current_ep=None, verdict=verdict)

        # Upload sealed verdict + checkpoint to HF
        self.store.upload_file_to_hf(
            self.store.run_dir(run_id) / "campaign_verdict.json",
            f"runs/{run_id}/campaign_verdict.json",
        )
        self.store.upload_file_to_hf(
            self.store.checkpoint_path(run_id),
            f"runs/{run_id}/campaign_checkpoint.json",
        )

        # Export sealed static-first replay snapshot for GitHub Pages Web UI
        if export_static_dir is not None:
            static_path = export_static_dir / f"ed7_{run_id}.json"
            atomic_write_json(static_path, final_state)

        self.broadcaster.publish(
            "campaign_completed",
            {
                "run_id": run_id,
                "completed_episodes": len(completed_ids),
                "verdict": verdict,
            },
        )
        self.active_run_id = None
        return final_state

    def start_background(self, run_id: str, **kwargs: Any) -> asyncio.Task:
        if self.is_running:
            raise RuntimeError(f"Campaign {self.active_run_id} is already running")
        self._active_task = asyncio.create_task(self.run_campaign(run_id, **kwargs))
        return self._active_task
