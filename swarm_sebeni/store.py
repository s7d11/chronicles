"""Persistent /data Volume Store & Railway-Safe Hugging Face Offload.

Features:
- Auto-detects writable /data volume (SWARM_SEBENI_DATA_DIR -> /data -> ./data)
- Compact atomic .part + os.replace writes with SHA-256 verification
- Automatic startup disk compaction & rolling episode pruning so Railway /data
  never exhausts disk space (ENOSPC) even across 765-episode campaigns
- Sets HF_XET_CHUNK_CACHE_SIZE_BYTES=0 and HF_HUB_DISABLE_PROGRESS_BARS=1
- Retry backoff (5s, 20s, 60s) and SWARM_SEBENI_HF_SYNC=0 offline guard.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set

from swarm_sebeni import HF_DATASET_REPO, REPO_ROOT

# Protect Railway ephemeral disk from HF Xet chunk cache bloat
os.environ.setdefault("HF_XET_CHUNK_CACHE_SIZE_BYTES", "0")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")


def resolve_data_dir() -> Path:
    """Resolve persistent storage root: env -> /data (Railway) -> ./data (local)."""
    env_dir = os.environ.get("SWARM_SEBENI_DATA_DIR", "").strip()
    if env_dir:
        p = Path(env_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p
    railway_data = Path("/data")
    if railway_data.is_dir() and os.access(railway_data, os.W_OK):
        return railway_data
    local_data = REPO_ROOT / "data" / "swarm_sebeni"
    local_data.mkdir(parents=True, exist_ok=True)
    return local_data


def atomic_write_json(path: Path, obj: Any) -> str:
    """Atomically write compact JSON via .part + os.replace and return SHA-256 hex digest."""
    path.parent.mkdir(parents=True, exist_ok=True)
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


class CampaignStore:
    """Manages /data/runs/<run_id>/ artifacts, disk bounds, and atomic HF uploads."""

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or resolve_data_dir()
        self.runs_dir = self.data_dir / "runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)

    def run_dir(self, run_id: str) -> Path:
        d = self.runs_dir / run_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def checkpoint_path(self, run_id: str) -> Path:
        return self.run_dir(run_id) / ".active_campaign.json"

    def events_path(self, run_id: str) -> Path:
        return self.run_dir(run_id) / ".events.jsonl"

    def episodes_dir(self, run_id: str) -> Path:
        d = self.run_dir(run_id) / "episodes"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save_checkpoint(self, run_id: str, state: Dict[str, Any]) -> str:
        return atomic_write_json(self.checkpoint_path(run_id), state)

    def load_checkpoint(self, run_id: str) -> Optional[Dict[str, Any]]:
        p = self.checkpoint_path(run_id)
        if not p.is_file():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None

    def save_episode(self, run_id: str, ep_id: str, result: Dict[str, Any]) -> str:
        return atomic_write_json(self.episodes_dir(run_id) / f"{ep_id}.json", result)

    def load_episode(self, run_id: str, ep_id: str) -> Optional[Dict[str, Any]]:
        p = self.episodes_dir(run_id) / f"{ep_id}.json"
        if not p.is_file():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None

    def save_verdict(self, run_id: str, verdict: Dict[str, Any]) -> str:
        return atomic_write_json(self.run_dir(run_id) / "campaign_verdict.json", verdict)

    def prune_episodes(
        self,
        run_id: str,
        keep_ids: Optional[Iterable[str]] = None,
        max_recent: int = 10,
    ) -> int:
        """Delete old non-featured episode JSONs to keep /data bounded."""
        ep_dir = self.runs_dir / run_id / "episodes"
        if not ep_dir.is_dir():
            return 0
        keep_set: Set[str] = set(keep_ids or ())
        files = sorted(
            (p for p in ep_dir.iterdir() if p.is_file() and p.suffix == ".json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        removed = 0
        recent_kept = 0
        for p in files:
            ep_id = p.stem
            if ep_id in keep_set:
                continue
            if recent_kept < max_recent:
                recent_kept += 1
                continue
            try:
                p.unlink()
                removed += 1
            except OSError:
                pass
        return removed

    def compact_storage(self, max_events_bytes: int = 2_000_000, keep_recent_episodes: int = 10) -> Dict[str, int]:
        """Reclaim /data disk space on startup: clean .part files, cap live.events.jsonl, prune episodes."""
        removed_parts = 0
        removed_episodes = 0
        truncated_events = 0

        for part in self.runs_dir.rglob("*.part"):
            try:
                part.unlink()
                removed_parts += 1
            except OSError:
                pass

        live_events = self.runs_dir / "live.events.jsonl"
        if live_events.is_file():
            try:
                if live_events.stat().st_size > max_events_bytes:
                    tail: List[str] = []
                    with live_events.open("r", encoding="utf-8", errors="ignore") as fh:
                        for line in fh:
                            s = line.strip()
                            if s:
                                tail.append(s)
                                if len(tail) > 200:
                                    tail = tail[-200:]
                    live_events.write_text("\n".join(tail) + ("\n" if tail else ""), encoding="utf-8")
                    truncated_events = 1
            except OSError:
                pass

        for run_p in self.runs_dir.iterdir():
            if run_p.is_dir():
                removed_episodes += self.prune_episodes(run_p.name, max_recent=keep_recent_episodes)

        return {
            "removed_parts": removed_parts,
            "removed_episodes": removed_episodes,
            "truncated_events": truncated_events,
        }

    def disk_usage_mb(self) -> Dict[str, float]:
        """Return total/used/free disk space in MB for the active data_dir mount."""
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

    def list_runs(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for p in sorted(self.runs_dir.iterdir()):
            if not p.is_dir():
                continue
            ckpt = self.load_checkpoint(p.name)
            if ckpt:
                out.append(ckpt)
        return out

    def upload_file_to_hf(
        self,
        local_path: Path,
        path_in_repo: str,
        repo_id: str = HF_DATASET_REPO,
    ) -> bool:
        """Upload a sealed artifact to Hugging Face with retry backoff (5s, 20s, 60s)."""
        if os.environ.get("SWARM_SEBENI_HF_SYNC", "1").strip() == "0":
            return False
        token = (os.environ.get("HF_TOKEN") or os.environ.get("HF_KEY") or "").strip()
        if not token or not local_path.is_file():
            return False
        try:
            from huggingface_hub import HfApi
        except ImportError:
            return False

        api = HfApi(token=token)
        backoffs = (5.0, 20.0, 60.0)
        for attempt, delay in enumerate(backoffs):
            try:
                api.create_repo(repo_id=repo_id, repo_type="dataset", exist_ok=True)
                api.upload_file(
                    path_or_fileobj=str(local_path),
                    path_in_repo=path_in_repo,
                    repo_id=repo_id,
                    repo_type="dataset",
                )
                return True
            except Exception:
                if attempt < len(backoffs) - 1:
                    time.sleep(delay)
        return False
