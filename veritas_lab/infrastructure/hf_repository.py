"""Zero-Local-Disk Hugging Face Hub Repository Sync & MIT Avatar Mirror for Vol. III Edition No. 1.

Streams all JSONL ledgers, bilingual reports, and MIT rigged 3D `.glb` avatars directly
via in-memory `io.BytesIO` `CommitOperationAdd` payloads to `s7d11/chronicles-vol3-ed1-veritas`.
"""

from __future__ import annotations

import io
import json
import os
from typing import Any, Dict, List, Mapping, Optional, Sequence

import httpx
from huggingface_hub import CommitOperationAdd, HfApi

from veritas_lab.infrastructure.store import CouncilStore, utc_now_iso

DEFAULT_HF_REPO_ID = "s7d11/chronicles-vol3-ed1-veritas"

MIT_AVATAR_SOURCES: Dict[str, str] = {
    "michelle.glb": "https://huggingface.co/three-ws/avatars/resolve/main/michelle.glb",
    "boss-vernington.glb": "https://huggingface.co/three-ws/avatars/resolve/main/boss-vernington.glb",
    "cz.glb": "https://huggingface.co/three-ws/avatars/resolve/main/cz.glb",
}


def _jsonl_bytes(rows: Sequence[Mapping[str, Any]]) -> bytes:
    buf = io.StringIO()
    for row in rows:
        buf.write(json.dumps(dict(row), ensure_ascii=False, separators=(",", ":")) + "\n")
    return buf.getvalue().encode("utf-8")


def _dataset_card_markdown(repo_id: str, snapshot: Mapping[str, Any]) -> str:
    session = snapshot.get("session") or {}
    summary = snapshot.get("summary") or {}
    chain = snapshot.get("receipt_chain") or {}
    verdict = (summary.get("kemeny_young_verdict") or {}).get("selected_winner", "F2_KVERITAS_TIERED")
    return f"""---
license: cc-by-4.0
pretty_name: "The Sebeni Chronicle — Vol. III Edition No. 1: The Veritas Council"
language:
- en
- fr
tags:
- scientific-integrity
- reproducibility
- kveritas
- llm-council
- nonrepudiation
- lean4
configs:
- config_name: debate_turns
  data_files:
  - split: train
    path: data/debate_turns.jsonl
- config_name: execution_receipts
  data_files:
  - split: train
    path: data/execution_receipts.jsonl
- config_name: eliminations
  data_files:
  - split: train
    path: data/eliminations.jsonl
- config_name: scenario_votes
  data_files:
  - split: train
    path: data/scenario_votes.jsonl
- config_name: trap_commitments
  data_files:
  - split: train
    path: data/trap_commitments.jsonl
---

# The Sebeni Chronicle — Volume III, Edition No. 1: The Veritas Council

**Scientific Merit, Integrity & Experiment Nonrepudiation in the Age of LLMs and Autonomous Agents**

- **Repository**: `{repo_id}`
- **Session Status**: `{session.get("status", "unknown")}` (Run `{session.get("run_id", "n/a")}`)
- **Updated UTC**: `{utc_now_iso()}`
- **Total Turns Logged**: `{summary.get("total_turns", 0)}`
- **Hidden Integrity Traps Caught / Eliminations**: `{summary.get("total_traps_caught", 0)}` caught / `{summary.get("total_eliminations", 0)}` eliminated
- **SHA-256 Receipt Chain Valid**: `{chain.get("valid", True)}` (`{chain.get("count", 0)}` receipts)
- **Current / Final Kemeny-Young Verdict**: `{verdict}` (Kendall's W = `{summary.get("kendalls_w", 0.0)}`)

## Contents

- `data/debate_turns.jsonl`: Every spoken council intervention across the 5 founding chairs and unlimited directed successor generations.
- `data/execution_receipts.jsonl`: K-Veritas-inspired chained SHA-256 execution receipts capturing full prompts, decoding parameters, runtime environment metadata, and trap pre-commitments.
- `data/eliminations.jsonl`: Complete elimination & directed replacement ledger whenever a debating model falls for an out-of-reach hidden integrity puzzle.
- `data/scenario_votes.jsonl`: Structured per-scenario framework scores across F1, F2, F3, and F4.
- `data/trap_commitments.jsonl`: Pre-round SHA-256 trap commitments proving non-retroactivity.
- `STUDY_REPORT_EN.md` & `STUDY_REPORT_FR.md`: Bilingual English and French final verdict reports.
- `models/`: MIT-licensed rigged 3D humanoid `.glb` avatars mirrored from `three-ws/avatars` (see `models/ATTRIBUTIONS.md`).

## Attribution

Published by **The Sebeni Chronicle** (`s7d11`). Built with open-weight inference via **Adaption Labs** and **NVIDIA Build**, orchestrated with **Antigravity Team** and **`Gemini 4 Neon-High-Orchestrator`**, grounded in **K-Veritas** (`kveritas.org`, Keita & Homan, `arXiv:2605.08586`).
"""


def _avatar_attributions_md() -> str:
    return """# 3D Human Avatar Attributions (MIT License)

The rigged 3D human `.glb` assets in this directory (`michelle.glb`, `boss-vernington.glb`, `cz.glb`)
are mirrored directly in memory from the MIT-licensed Hugging Face model repository
[`three-ws/avatars`](https://huggingface.co/three-ws/avatars) for use in The Sebeni Chronicle
Volume III, Edition No. 1 interactive 3D Veritas Council Chamber.

- Upstream License: **MIT**
- Upstream URL: `https://huggingface.co/three-ws/avatars`
- Runtime Usage: Loaded directly via Three.js `GLTFLoader` + `SkeletonUtils.clone` with procedural
  seated council poses, per-chair attire materials, and generational badges.
"""


class VeritasHFRepository:
    """Zero-local-disk Hugging Face Hub publisher."""

    def __init__(self, repo_id: str = DEFAULT_HF_REPO_ID, token: Optional[str] = None) -> None:
        self.repo_id = repo_id
        self._token = (token if token is not None else os.environ.get("HF_KEY", "")).strip()

    def _api(self) -> HfApi:
        if not self._token:
            raise RuntimeError("HF_KEY is missing; cannot push to Hugging Face Hub.")
        return HfApi(token=self._token)

    def ensure_repo(self) -> None:
        api = self._api()
        api.create_repo(repo_id=self.repo_id, repo_type="dataset", exist_ok=True, private=False)

    def mirror_mit_avatars(self) -> Dict[str, Any]:
        """Stream MIT rigged `.glb` avatars directly in memory from `three-ws/avatars` to our HF dataset."""
        self.ensure_repo()
        api = self._api()
        existing = set(api.list_repo_files(repo_id=self.repo_id, repo_type="dataset"))
        ops: List[CommitOperationAdd] = []
        mirrored: Dict[str, int] = {}

        with httpx.Client(timeout=httpx.Timeout(60.0, connect=20.0), follow_redirects=True) as client:
            for filename, src_url in MIT_AVATAR_SOURCES.items():
                dest = f"models/{filename}"
                if dest in existing:
                    mirrored[filename] = -1  # already present
                    continue
                resp = client.get(src_url)
                resp.raise_for_status()
                blob = resp.content
                if len(blob) < 10_000 or blob[:4] != b"glTF":
                    raise RuntimeError(f"Invalid GLB binary fetched from {src_url} ({len(blob)} bytes)")
                ops.append(CommitOperationAdd(path_in_repo=dest, path_or_fileobj=io.BytesIO(blob)))
                mirrored[filename] = len(blob)

        if "models/ATTRIBUTIONS.md" not in existing:
            ops.append(
                CommitOperationAdd(
                    path_in_repo="models/ATTRIBUTIONS.md",
                    path_or_fileobj=io.BytesIO(_avatar_attributions_md().encode("utf-8")),
                )
            )

        if ops:
            api.create_commit(
                repo_id=self.repo_id,
                repo_type="dataset",
                operations=ops,
                commit_message="Mirror MIT-licensed rigged 3D human avatars from three-ws/avatars",
            )
        return {"repo_id": self.repo_id, "mirrored": mirrored, "uploaded_files": len(ops)}

    def sync_store(self, store: CouncilStore, commit_message: str = "Sync Veritas Council ledger") -> Dict[str, Any]:
        """Push all JSONL tables, state snapshot, Lean proofs, and EN/FR reports via BytesIO."""
        self.ensure_repo()
        api = self._api()
        snapshot = store.build_public_snapshot(hf_repo_id=self.repo_id)

        ops: List[CommitOperationAdd] = [
            CommitOperationAdd(
                path_in_repo="README.md",
                path_or_fileobj=io.BytesIO(_dataset_card_markdown(self.repo_id, snapshot).encode("utf-8")),
            ),
            CommitOperationAdd(
                path_in_repo="data/debate_turns.jsonl",
                path_or_fileobj=io.BytesIO(_jsonl_bytes(store.read_turns())),
            ),
            CommitOperationAdd(
                path_in_repo="data/execution_receipts.jsonl",
                path_or_fileobj=io.BytesIO(_jsonl_bytes(store.read_receipts())),
            ),
            CommitOperationAdd(
                path_in_repo="data/eliminations.jsonl",
                path_or_fileobj=io.BytesIO(_jsonl_bytes(store.read_eliminations())),
            ),
            CommitOperationAdd(
                path_in_repo="data/scenario_votes.jsonl",
                path_or_fileobj=io.BytesIO(_jsonl_bytes(store.read_votes())),
            ),
            CommitOperationAdd(
                path_in_repo="data/trap_commitments.jsonl",
                path_or_fileobj=io.BytesIO(_jsonl_bytes(store.read_trap_commitments())),
            ),
            CommitOperationAdd(
                path_in_repo="state_snapshot.json",
                path_or_fileobj=io.BytesIO(
                    json.dumps(snapshot, indent=2, ensure_ascii=False).encode("utf-8")
                ),
            ),
        ]

        lean_manifest = store.load_lean_manifest()
        if lean_manifest:
            ops.append(
                CommitOperationAdd(
                    path_in_repo="lean_proofs.json",
                    path_or_fileobj=io.BytesIO(
                        json.dumps(lean_manifest, indent=2, ensure_ascii=False).encode("utf-8")
                    ),
                )
            )

        en_rep = store.read_report("en")
        if en_rep:
            ops.append(
                CommitOperationAdd(
                    path_in_repo="STUDY_REPORT_EN.md",
                    path_or_fileobj=io.BytesIO(en_rep.encode("utf-8")),
                )
            )
        fr_rep = store.read_report("fr")
        if fr_rep:
            ops.append(
                CommitOperationAdd(
                    path_in_repo="STUDY_REPORT_FR.md",
                    path_or_fileobj=io.BytesIO(fr_rep.encode("utf-8")),
                )
            )

        info = api.create_commit(
            repo_id=self.repo_id,
            repo_type="dataset",
            operations=ops,
            commit_message=commit_message,
        )
        return {
            "repo_id": self.repo_id,
            "synced_utc": utc_now_iso(),
            "commit_url": str(getattr(info, "commit_url", "")),
            "files_pushed": len(ops),
        }

    def push_compiled_reports(
        self,
        *,
        en_md: str,
        fr_md: str,
        snapshot: Mapping[str, Any],
        commit_message: str = "Update compiled post-run Veritas Council reports",
    ) -> Dict[str, Any]:
        """Push compiled EN/FR Markdown reports and enriched state_snapshot.json via BytesIO."""
        self.ensure_repo()
        api = self._api()
        ops: List[CommitOperationAdd] = [
            CommitOperationAdd(
                path_in_repo="STUDY_REPORT_EN.md",
                path_or_fileobj=io.BytesIO(en_md.encode("utf-8")),
            ),
            CommitOperationAdd(
                path_in_repo="STUDY_REPORT_FR.md",
                path_or_fileobj=io.BytesIO(fr_md.encode("utf-8")),
            ),
            CommitOperationAdd(
                path_in_repo="state_snapshot.json",
                path_or_fileobj=io.BytesIO(
                    json.dumps(dict(snapshot), indent=2, ensure_ascii=False).encode("utf-8")
                ),
            ),
            CommitOperationAdd(
                path_in_repo="README.md",
                path_or_fileobj=io.BytesIO(_dataset_card_markdown(self.repo_id, snapshot).encode("utf-8")),
            ),
        ]
        info = api.create_commit(
            repo_id=self.repo_id,
            repo_type="dataset",
            operations=ops,
            commit_message=commit_message,
        )
        return {
            "repo_id": self.repo_id,
            "synced_utc": utc_now_iso(),
            "commit_url": str(getattr(info, "commit_url", "")),
            "files_pushed": len(ops),
        }
