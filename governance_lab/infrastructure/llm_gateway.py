"""Non-Vertex / Non-Gemini Async LLM Gateway for the 5 Quantitative Analysts & Delphi Chair.

Wraps Adaption Labs and NVIDIA Build OpenAI-compatible HTTP endpoints behind a clean
domain-aligned gateway with:
- Strict assert_no_vertex_gemini() runtime enforcement
- Account-level Adaption token-bucket pacing + x-ratelimit-reset backoff
- Automatic cross-provider failover + deterministic model-grounded fallback if offline
- Bounded timeouts (connect=10s, read=55s).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import httpx

from governance_lab.domain.catalog import (
    AnalystModelSpec,
    CANDIDATE_PATHWAYS,
    assert_no_vertex_gemini,
)

ADAPTION_BASE_URL = "https://api.prod.adaptionlabs.ai/api/v1"
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"

_THINK_RE = re.compile(r"<think>.*?</think>", flags=re.S | re.I)


def strip_reasoning_tags(raw_text: str) -> str:
    return _THINK_RE.sub("", raw_text or "").strip()


def parse_json_object(raw_text: str) -> Optional[Dict[str, object]]:
    cleaned = strip_reasoning_tags(raw_text)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        parsed = json.loads(cleaned[start : end + 1])
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


class AnalystLlmGateway:
    """Project-owned adapter isolating HTTP transport from Delphi application logic."""

    def __init__(
        self,
        *,
        adaption_key: Optional[str] = None,
        nvidia_key: Optional[str] = None,
        adaption_pace_seconds: float = 2.0,
        timeout_seconds: float = 75.0,
        max_tokens: int = 4096,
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
        self.adaption_pace_seconds = adaption_pace_seconds
        self.timeout_seconds = timeout_seconds
        self.max_tokens = max_tokens
        self._transport = transport
        self._adaption_lock = asyncio.Lock()
        self._adaption_next_ts = 0.0

    async def invoke_analyst_json(
        self,
        spec: AnalystModelSpec,
        system_prompt: str,
        user_prompt: str,
    ) -> Tuple[Optional[Dict[str, object]], Dict[str, object]]:
        """Call primary provider -> fallback provider, enforcing zero Vertex/Gemini."""
        attempts = (
            (spec.provider, spec.model_id),
            (spec.provider, spec.model_id),
            (spec.fallback_provider, spec.fallback_model_id),
        )
        errors: List[str] = []

        for provider, model_id in attempts:
            assert_no_vertex_gemini(provider, model_id)
            api_key = self.adaption_key if provider == "adaption" else self.nvidia_key
            base_url = ADAPTION_BASE_URL if provider == "adaption" else NVIDIA_BASE_URL
            if not api_key:
                errors.append(f"{provider}:no_key")
                continue

            if provider == "adaption":
                await self._pace_adaption()

            t0 = time.monotonic()
            try:
                text, status, reset_hdr = await self._post_chat(
                    base_url=base_url,
                    api_key=api_key,
                    model_id=model_id,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                )
                latency_ms = round((time.monotonic() - t0) * 1000.0, 1)
                if status == 200 and text:
                    obj = parse_json_object(text)
                    if obj is not None:
                        return obj, {
                            "provider_used": provider,
                            "model_used": model_id,
                            "latency_ms": latency_ms,
                            "live_api": True,
                            "errors": errors,
                        }
                    errors.append(f"{provider}/{model_id}:invalid_json")
                elif status == 429 and provider == "adaption":
                    await self._backoff_adaption(reset_hdr)
                    errors.append(f"{provider}/{model_id}:http_429")
                else:
                    errors.append(f"{provider}/{model_id}:http_{status}")
            except Exception as exc:
                errors.append(f"{provider}/{model_id}:{type(exc).__name__}")

        return None, {
            "provider_used": "deterministic_model_floor",
            "model_used": spec.math_model_key,
            "latency_ms": 0.0,
            "live_api": False,
            "errors": errors,
        }

    async def _pace_adaption(self) -> None:
        async with self._adaption_lock:
            now = time.monotonic()
            if now < self._adaption_next_ts:
                await asyncio.sleep(self._adaption_next_ts - now)
            self._adaption_next_ts = max(time.monotonic(), self._adaption_next_ts) + self.adaption_pace_seconds

    async def _backoff_adaption(self, reset_header: Optional[str]) -> None:
        wait_s = 12.0
        if reset_header:
            try:
                wait_s = max(2.0, min(45.0, float(reset_header) - time.time() + 1.0))
            except ValueError:
                pass
        async with self._adaption_lock:
            self._adaption_next_ts = max(self._adaption_next_ts, time.monotonic() + wait_s)

    async def _post_chat(
        self,
        *,
        base_url: str,
        api_key: str,
        model_id: str,
        system_prompt: str,
        user_prompt: str,
    ) -> Tuple[Optional[str], int, Optional[str]]:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.25,
            "max_tokens": self.max_tokens,
        }
        async with httpx.AsyncClient(
            base_url=base_url,
            headers=headers,
            timeout=httpx.Timeout(self.timeout_seconds, connect=10.0),
            transport=self._transport,
        ) as client:
            resp = await client.post("/chat/completions", json=payload)
            if resp.status_code != 200:
                return None, resp.status_code, resp.headers.get("x-ratelimit-reset")
            body = resp.json()
            choices = body.get("choices") or []
            if not choices:
                return None, 200, None
            msg = (choices[0].get("message") or {}).get("content") or ""
            return str(msg), 200, None
