"""Rate-limit-aware LLM Provider Router for Swarm-Sebeni Layer 2 Sovereigns.

Routing order:
    1. Adaption Labs (primary, ADAPTION_API_KEY or ADOPTION_KEY, paced via global token bucket)
    2. NVIDIA Build NIM (fallback on HTTP 429/5xx or RPM saturation, NVIDIA_KEY)
    3. Layer 1 tabular associative floor ("rule_weight") if both remote providers are cooling down.

Strictly zero Vercel, zero Cloud Run, and zero Vertex/Gemini calls.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import httpx

from swarm_sebeni import (
    ADAPTION_BASE_URL,
    ADAPTION_MODELS,
    NVIDIA_BASE_URL,
    NVIDIA_MODELS,
)

# Global account-level pacing state for Adaption Labs
_ADAPTION_LOCK: Optional[asyncio.Lock] = None
_ADAPTION_NEXT_TS: float = 0.0
_NVIDIA_LOCK: Optional[asyncio.Lock] = None
_NVIDIA_NEXT_TS: float = 0.0


def _get_adaption_lock() -> asyncio.Lock:
    global _ADAPTION_LOCK
    if _ADAPTION_LOCK is None:
        _ADAPTION_LOCK = asyncio.Lock()
    return _ADAPTION_LOCK


def _get_nvidia_lock() -> asyncio.Lock:
    global _NVIDIA_LOCK
    if _NVIDIA_LOCK is None:
        _NVIDIA_LOCK = asyncio.Lock()
    return _NVIDIA_LOCK


async def pace_adaption_request(min_interval_s: float = 15.0) -> None:
    """Global token-bucket pacing for Adaption Labs (default 15s for Swarm-Sebeni)."""
    global _ADAPTION_NEXT_TS
    async with _get_adaption_lock():
        now = time.monotonic()
        if now < _ADAPTION_NEXT_TS:
            await asyncio.sleep(_ADAPTION_NEXT_TS - now)
        _ADAPTION_NEXT_TS = max(time.monotonic(), _ADAPTION_NEXT_TS) + min_interval_s


async def push_back_adaption_reset(reset_epoch: Optional[str]) -> float:
    """Back off Adaption Labs global gate on HTTP 429 using x-ratelimit-reset."""
    global _ADAPTION_NEXT_TS
    sleep_s = 15.0
    if reset_epoch:
        try:
            delta = float(reset_epoch) - time.time() + 1.0
            sleep_s = max(3.0, min(90.0, delta))
        except ValueError:
            pass
    async with _get_adaption_lock():
        _ADAPTION_NEXT_TS = max(_ADAPTION_NEXT_TS, time.monotonic() + sleep_s)
    return sleep_s


async def push_back_nvidia_reset(cooldown_s: float = 15.0) -> float:
    global _NVIDIA_NEXT_TS
    async with _get_nvidia_lock():
        _NVIDIA_NEXT_TS = max(_NVIDIA_NEXT_TS, time.monotonic() + cooldown_s)
    return cooldown_s


@dataclass
class SovereignDirective:
    compute_mode: str  # "adaption" | "nvidia" | "rule_weight"
    model: str
    chosen_index: int
    rationale: str
    latency_ms: float
    fallback_reason: Optional[str] = None


class ProviderRouter:
    """Async router: Adaption Labs -> NVIDIA Build NIM -> Layer 1 rule_weight."""

    def __init__(
        self,
        *,
        adaption_key: Optional[str] = None,
        nvidia_key: Optional[str] = None,
        min_interval_s: Optional[float] = None,
        timeout_s: float = 30.0,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ):
        self.adaption_key = (
            adaption_key
            if adaption_key is not None
            else (os.environ.get("ADAPTION_API_KEY") or os.environ.get("ADOPTION_KEY") or "")
        ).strip()
        self.nvidia_key = (
            nvidia_key
            if nvidia_key is not None
            else (os.environ.get("NVIDIA_KEY") or os.environ.get("NVIDIA_API_KEY") or "")
        ).strip()
        self.min_interval_s = (
            float(min_interval_s)
            if min_interval_s is not None
            else float(os.environ.get("SWARM_LLM_MIN_INTERVAL_SEC", "15"))
        )
        self.timeout_s = timeout_s
        self._transport = transport
        self._adaption_model_idx = 0
        self._nvidia_model_idx = 0
        self.stats: Dict[str, int] = {
            "adaption_ok": 0,
            "adaption_429": 0,
            "adaption_err": 0,
            "nvidia_ok": 0,
            "nvidia_429": 0,
            "nvidia_err": 0,
            "rule_weight_fallback": 0,
        }

    def _next_adaption_model(self) -> str:
        m = ADAPTION_MODELS[self._adaption_model_idx % len(ADAPTION_MODELS)]
        self._adaption_model_idx += 1
        return m

    def _next_nvidia_model(self) -> str:
        m = NVIDIA_MODELS[self._nvidia_model_idx % len(NVIDIA_MODELS)]
        self._nvidia_model_idx += 1
        return m

    async def _call_openai_compat(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        prompt: str,
    ) -> Tuple[Optional[str], Optional[int], Optional[str]]:
        """Execute one chat completion call. Returns (text, status_code, reset_header)."""
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a Tier 3 Sovereign strategist in a spatial village simulation. "
                        "Select the best candidate index (integer) from the offered FST-valid "
                        "utterances to coordinate a labor contract or regional directive. "
                        "Reply strictly in JSON: {\"index\": <int>, \"reason\": \"<short>\"}"
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 96,
        }
        async with httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers=headers,
            timeout=httpx.Timeout(self.timeout_s, connect=10.0),
            transport=self._transport,
        ) as client:
            resp = await client.post("/chat/completions", json=payload)
            if resp.status_code != 200:
                return None, resp.status_code, resp.headers.get("x-ratelimit-reset")
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                return None, 200, None
            content = (choices[0].get("message") or {}).get("content") or ""
            return str(content).strip(), 200, None

    @staticmethod
    def _parse_choice(text: str, n_candidates: int) -> Tuple[int, str]:
        if n_candidates <= 0:
            return 0, "empty"
        try:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                obj = json.loads(text[start : end + 1])
                idx = int(obj.get("index", 0))
                reason = str(obj.get("reason", "ok"))[:80]
                return max(0, min(n_candidates - 1, idx)), reason
        except Exception:
            pass
        # Fallback: first integer found
        for tok in text.replace(",", " ").replace(":", " ").split():
            if tok.isdigit():
                idx = int(tok)
                return max(0, min(n_candidates - 1, idx)), "parsed_int"
        return 0, "default_0"

    async def choose_sovereign_directive(
        self,
        *,
        lang: str,
        intent: str,
        candidates: Sequence[str],
        context_summary: str,
        fallback_index: int = 0,
        skip_pacing: bool = False,
    ) -> SovereignDirective:
        """Select a candidate utterance via Adaption Labs -> NVIDIA Build -> rule_weight."""
        if not candidates:
            self.stats["rule_weight_fallback"] += 1
            return SovereignDirective("rule_weight", "tabular", 0, "no_candidates", 0.0)

        numbered = "\n".join(f"{i}: {c}" for i, c in enumerate(candidates))
        prompt = (
            f"Language: {lang}\nIntent: {intent}\nContext: {context_summary}\n"
            f"Valid candidates:\n{numbered}\nChoose index:"
        )
        t0 = time.monotonic()
        fallback_reason: Optional[str] = None

        # 1. Primary: Adaption Labs
        if self.adaption_key and time.monotonic() >= _ADAPTION_NEXT_TS - 0.5:
            model = self._next_adaption_model()
            try:
                if not skip_pacing:
                    await pace_adaption_request(self.min_interval_s)
                text, status, reset_hdr = await self._call_openai_compat(
                    base_url=ADAPTION_BASE_URL,
                    api_key=self.adaption_key,
                    model=model,
                    prompt=prompt,
                )
                if text is not None:
                    idx, reason = self._parse_choice(text, len(candidates))
                    self.stats["adaption_ok"] += 1
                    return SovereignDirective(
                        compute_mode="adaption",
                        model=model,
                        chosen_index=idx,
                        rationale=reason,
                        latency_ms=round((time.monotonic() - t0) * 1000.0, 2),
                    )
                if status == 429:
                    self.stats["adaption_429"] += 1
                    await push_back_adaption_reset(reset_hdr)
                    fallback_reason = "adaption_429"
                else:
                    self.stats["adaption_err"] += 1
                    fallback_reason = f"adaption_http_{status}"
            except Exception as exc:
                self.stats["adaption_err"] += 1
                fallback_reason = f"adaption_exc:{type(exc).__name__}"
        elif not self.adaption_key:
            fallback_reason = "no_adaption_key"
        else:
            fallback_reason = "adaption_cooling_down"

        # 2. Fallback: NVIDIA Build NIM
        if self.nvidia_key and time.monotonic() >= _NVIDIA_NEXT_TS:
            model = self._next_nvidia_model()
            try:
                text, status, _ = await self._call_openai_compat(
                    base_url=NVIDIA_BASE_URL,
                    api_key=self.nvidia_key,
                    model=model,
                    prompt=prompt,
                )
                if text is not None:
                    idx, reason = self._parse_choice(text, len(candidates))
                    self.stats["nvidia_ok"] += 1
                    return SovereignDirective(
                        compute_mode="nvidia",
                        model=model,
                        chosen_index=idx,
                        rationale=reason,
                        latency_ms=round((time.monotonic() - t0) * 1000.0, 2),
                        fallback_reason=fallback_reason,
                    )
                if status == 429:
                    self.stats["nvidia_429"] += 1
                    await push_back_nvidia_reset(15.0)
                    fallback_reason = f"{fallback_reason}->nvidia_429"
                else:
                    self.stats["nvidia_err"] += 1
                    fallback_reason = f"{fallback_reason}->nvidia_http_{status}"
            except Exception as exc:
                self.stats["nvidia_err"] += 1
                fallback_reason = f"{fallback_reason}->nvidia_exc:{type(exc).__name__}"

        # 3. Zero-Throttle Floor: Layer 1 tabular associative fallback
        self.stats["rule_weight_fallback"] += 1
        return SovereignDirective(
            compute_mode="rule_weight",
            model="tabular_layer1",
            chosen_index=max(0, min(len(candidates) - 1, fallback_index)),
            rationale="zero_throttle_floor",
            latency_ms=round((time.monotonic() - t0) * 1000.0, 2),
            fallback_reason=fallback_reason,
        )
