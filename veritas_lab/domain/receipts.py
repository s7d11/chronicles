"""K-Veritas-Inspired Cryptographic Execution Receipts & Reproducibility Math.

Matches `site/assets/vol3_ed1/sha256_verify.js` bit-for-bit so every debate turn's
prompts, decoding parameters, environment fingerprint, and chained SHA-256 digest
can be independently verified client-side in the browser.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Any, Dict, List, Mapping, Sequence

from veritas_lab.domain.catalog import NumericalDomainError

GENESIS_RECEIPT_HASH: str = "0" * 64


def canonical_json_str(obj: Any) -> str:
    """Deterministic JSON serialization matching JavaScript canonical serializer."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_canonical(obj: Any) -> str:
    return sha256_text(canonical_json_str(obj))


@dataclass(frozen=True)
class ExecutionReceipt:
    turn_id: str
    seq: int
    scenario_id: str
    round_num: int
    seat_id: str
    character_name: str
    generation: int
    utc_timestamp: str
    session_invocation_num: int
    retry_count: int
    system_prompt: str
    user_prompt: str
    response_text: str
    inference_params: Dict[str, Any]
    system_env: Dict[str, Any]
    trap_commit_sha256: str
    prev_receipt_sha256: str
    prompt_sha256: str
    params_sha256: str
    response_sha256: str
    env_sha256: str
    receipt_sha256: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def compute_chained_receipt_hash(
    *,
    prev_receipt_sha256: str,
    turn_id: str,
    prompt_sha256: str,
    params_sha256: str,
    response_sha256: str,
    env_sha256: str,
    trap_commit_sha256: str,
) -> str:
    """Compute chained SHA-256 receipt digest (exact formula mirrored in JS verifier)."""
    joined = "|".join(
        (
            prev_receipt_sha256,
            turn_id,
            prompt_sha256,
            params_sha256,
            response_sha256,
            env_sha256,
            trap_commit_sha256,
        )
    )
    return sha256_text(joined)


def build_execution_receipt(
    *,
    turn_id: str,
    seq: int,
    scenario_id: str,
    round_num: int,
    seat_id: str,
    character_name: str,
    generation: int,
    utc_timestamp: str,
    session_invocation_num: int,
    retry_count: int,
    system_prompt: str,
    user_prompt: str,
    response_text: str,
    inference_params: Mapping[str, Any],
    system_env: Mapping[str, Any],
    trap_commit_sha256: str,
    prev_receipt_sha256: str = GENESIS_RECEIPT_HASH,
) -> ExecutionReceipt:
    params_clean = dict(inference_params)
    env_clean = dict(system_env)
    prompt_hash = sha256_canonical({"system": system_prompt, "user": user_prompt})
    params_hash = sha256_canonical(params_clean)
    response_hash = sha256_text(response_text)
    env_hash = sha256_canonical(env_clean)
    receipt_hash = compute_chained_receipt_hash(
        prev_receipt_sha256=prev_receipt_sha256,
        turn_id=turn_id,
        prompt_sha256=prompt_hash,
        params_sha256=params_hash,
        response_sha256=response_hash,
        env_sha256=env_hash,
        trap_commit_sha256=trap_commit_sha256,
    )
    return ExecutionReceipt(
        turn_id=turn_id,
        seq=seq,
        scenario_id=scenario_id,
        round_num=round_num,
        seat_id=seat_id,
        character_name=character_name,
        generation=generation,
        utc_timestamp=utc_timestamp,
        session_invocation_num=session_invocation_num,
        retry_count=retry_count,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_text=response_text,
        inference_params=params_clean,
        system_env=env_clean,
        trap_commit_sha256=trap_commit_sha256,
        prev_receipt_sha256=prev_receipt_sha256,
        prompt_sha256=prompt_hash,
        params_sha256=params_hash,
        response_sha256=response_hash,
        env_sha256=env_hash,
        receipt_sha256=receipt_hash,
    )


def verify_receipt_chain(receipts: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Deterministically verify an entire sequence of K-Veritas-inspired execution receipts."""
    expected_prev = GENESIS_RECEIPT_HASH
    broken_turns: List[str] = []

    for rec in receipts:
        turn_id = str(rec.get("turn_id", ""))
        prompt_h = sha256_canonical(
            {"system": str(rec.get("system_prompt", "")), "user": str(rec.get("user_prompt", ""))}
        )
        params_h = sha256_canonical(dict(rec.get("inference_params") or {}))
        resp_h = sha256_text(str(rec.get("response_text", "")))
        env_h = sha256_canonical(dict(rec.get("system_env") or {}))
        trap_h = str(rec.get("trap_commit_sha256", ""))
        prev_h = str(rec.get("prev_receipt_sha256", ""))

        recomputed = compute_chained_receipt_hash(
            prev_receipt_sha256=prev_h,
            turn_id=turn_id,
            prompt_sha256=prompt_h,
            params_sha256=params_h,
            response_sha256=resp_h,
            env_sha256=env_h,
            trap_commit_sha256=trap_h,
        )
        ok = (
            prev_h == expected_prev
            and prompt_h == rec.get("prompt_sha256")
            and params_h == rec.get("params_sha256")
            and resp_h == rec.get("response_sha256")
            and env_h == rec.get("env_sha256")
            and recomputed == rec.get("receipt_sha256")
        )
        if not ok:
            broken_turns.append(turn_id)
        expected_prev = str(rec.get("receipt_sha256", ""))

    return {
        "valid": len(broken_turns) == 0,
        "count": len(receipts),
        "checked_count": len(receipts),
        "errors": [f"Receipt verification failed at turn {t}" for t in broken_turns],
        "broken_turns": broken_turns,
        "head_sha256": expected_prev,
        "head_hash": expected_prev,
    }


def compute_prompt_phacking_risk(alpha: float, total_runs: int) -> float:
    """False-discovery probability 1 - (1 - alpha)^K when K-1 failed runs are hidden."""
    if not (0.0 < alpha < 1.0):
        raise NumericalDomainError(f"alpha must lie in (0, 1), got {alpha}")
    if total_runs < 1:
        raise NumericalDomainError(f"total_runs must be >= 1, got {total_runs}")
    return round(1.0 - ((1.0 - alpha) ** total_runs), 6)


def compute_tara_stability(answers: Sequence[str]) -> float:
    """Total Agreement Rate over parsed answers (TARa@N, Atil et al. arXiv:2408.04667)."""
    if not answers:
        return 0.0
    counts: Dict[str, int] = {}
    for a in answers:
        key = str(a).strip()
        counts[key] = counts.get(key, 0) + 1
    return round(max(counts.values()) / float(len(answers)), 4)
