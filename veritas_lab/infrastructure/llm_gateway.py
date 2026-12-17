"""Non-Vertex / Non-Gemini Async LLM Gateway (Adaption Labs + NVIDIA Build) with K-Veritas telemetry.

Design invariants:
1. Enforces `assert_no_vertex_gemini()` before every network call.
2. Separates polite Adaption pacing (`_adaption_pace_until`) from HTTP 429 cooldown
   (`_adaption_429_until`) so sequential turns never falsely skip Adaption.
3. Allocates generous `max_tokens` (3600) for thinking models and strips `<think>...</think>`
   reasoning blocks cleanly without truncating final answers.
4. Captures full execution metadata (`inference_params`, `system_env`, `system_fingerprint`,
   `retry_count`, `utc_timestamp`) for every SHA-256 K-Veritas execution receipt.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
import platform
import re
import socket
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from veritas_lab.domain.catalog import ModelSlotSpec, assert_no_vertex_gemini

ADAPTION_BASE_URL = "https://api.prod.adaptionlabs.ai/api/v1/chat/completions"
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1/chat/completions"

_THINK_RE = re.compile(r"<think>.*?</think>", flags=re.DOTALL | re.IGNORECASE)
_FENCE_JSON_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", flags=re.DOTALL | re.IGNORECASE)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_dotenv_if_present(dotenv_path: str = ".env") -> None:
    """Populate missing env vars from local .env without printing or overriding set vars."""
    if not os.path.isfile(dotenv_path):
        return
    try:
        with open(dotenv_path, "r", encoding="utf-8") as fh:
            for raw_line in fh:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except OSError:
        return


def strip_reasoning_tags(text: str) -> str:
    """Strip `<think>...</think>` reasoning preambles cleanly."""
    cleaned = _THINK_RE.sub("", text or "").strip()
    if "</think>" in cleaned:
        cleaned = cleaned.split("</think>", 1)[-1].strip()
    return cleaned


def extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    """Extract the first valid JSON object from an LLM response (tolerant of fences/prose)."""
    cleaned = strip_reasoning_tags(text)
    if not cleaned:
        return None
    # 1. Direct parse
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    # 2. Fenced block
    match = _FENCE_JSON_RE.search(cleaned)
    if match:
        try:
            parsed = json.loads(match.group(1))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
    # 3. Balanced brace scan
    start = cleaned.find("{")
    while start != -1:
        depth = 0
        in_str = False
        esc = False
        for i in range(start, len(cleaned)):
            ch = cleaned[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        candidate = cleaned[start : i + 1]
                        try:
                            parsed = json.loads(candidate)
                            if isinstance(parsed, dict):
                                return parsed
                        except json.JSONDecodeError:
                            break
        start = cleaned.find("{", start + 1)
    return None


def _is_thinking_model(model_id: str) -> bool:
    low = model_id.lower()
    return any(tok in low for tok in ("qwen", "glm", "deepseek", "nemotron-3"))


def build_runtime_system_env() -> Dict[str, Any]:
    """Build deterministic runtime environment metadata for K-Veritas execution receipts."""
    host_hash = hashlib.sha256(socket.gethostname().encode("utf-8")).hexdigest()[:12]
    return {
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "platform": platform.platform(terse=True),
        "machine": platform.machine(),
        "host_fingerprint": host_hash,
        "httpx_version": getattr(httpx, "__version__", "unknown"),
        "veritas_lab_version": "3.1.0",
        "deployment_env": "railway" if os.environ.get("RAILWAY_ENVIRONMENT") else "local",
    }


@dataclass(frozen=True)
class GatewayCallResult:
    text: str
    parsed_json: Optional[Dict[str, Any]]
    provider: str
    model_id: str
    inference_params: Dict[str, Any]
    system_env: Dict[str, Any]
    retry_count: int
    latency_ms: int
    utc_timestamp: str
    usage: Dict[str, Any]
    system_fingerprint: str


class VeritasLLMGateway:
    """Async OpenAI-compatible HTTP client wrapping Adaption Labs and NVIDIA Build."""

    def __init__(
        self,
        *,
        adaption_key: Optional[str] = None,
        nvidia_key: Optional[str] = None,
        adaption_pace_seconds: float = 1.6,
        timeout_seconds: float = 90.0,
    ) -> None:
        _load_dotenv_if_present()
        self._adaption_key = (adaption_key if adaption_key is not None else os.environ.get("ADOPTION_KEY", "")).strip()
        self._nvidia_key = (nvidia_key if nvidia_key is not None else os.environ.get("NVIDIA_KEY", "")).strip()
        self._adaption_pace_seconds = max(0.0, float(adaption_pace_seconds))
        self._timeout = httpx.Timeout(timeout_seconds, connect=20.0)
        self._adaption_pace_until = 0.0
        self._adaption_429_until = 0.0
        self._nvidia_429_until = 0.0
        self._pace_lock = asyncio.Lock()
        self._system_env = build_runtime_system_env()
        self._session_invocations = 0

    @property
    def session_invocations(self) -> int:
        return self._session_invocations

    @property
    def system_env(self) -> Dict[str, Any]:
        return dict(self._system_env)

    def _endpoint_and_key(self, provider: str) -> Tuple[str, str]:
        prov = provider.strip().lower()
        if prov == "adaption":
            return ADAPTION_BASE_URL, self._adaption_key
        if prov == "nvidia":
            return NVIDIA_BASE_URL, self._nvidia_key
        raise ValueError(f"Unsupported provider {provider!r}; only 'adaption' and 'nvidia' are permitted.")

    async def _await_pacing(self, provider: str) -> None:
        if provider != "adaption" or self._adaption_pace_seconds <= 0:
            return
        async with self._pace_lock:
            now = time.monotonic()
            if self._adaption_pace_until > now:
                await asyncio.sleep(self._adaption_pace_until - now)
            self._adaption_pace_until = time.monotonic() + self._adaption_pace_seconds

    def _is_on_429_cooldown(self, provider: str) -> bool:
        now = time.monotonic()
        if provider == "adaption":
            return now < self._adaption_429_until
        if provider == "nvidia":
            return now < self._nvidia_429_until
        return False

    def _mark_429(self, provider: str, seconds: float = 35.0) -> None:
        until = time.monotonic() + seconds
        if provider == "adaption":
            self._adaption_429_until = max(self._adaption_429_until, until)
        elif provider == "nvidia":
            self._nvidia_429_until = max(self._nvidia_429_until, until)

    async def _post_once(
        self,
        *,
        provider: str,
        model_id: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        top_p: float,
        max_tokens: int,
        seed: Optional[int],
    ) -> Tuple[str, Dict[str, Any], str]:
        assert_no_vertex_gemini(provider, model_id)
        url, api_key = self._endpoint_and_key(provider)
        if not api_key:
            raise RuntimeError(f"Missing API key for provider={provider!r}")

        await self._await_pacing(provider)
        payload: Dict[str, Any] = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
        }
        if seed is not None:
            payload["seed"] = int(seed)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)

        if resp.status_code == 429:
            self._mark_429(provider, 35.0)
            raise RuntimeError(f"HTTP 429 rate-limited on {provider}/{model_id}")
        if resp.status_code >= 400:
            raise RuntimeError(f"HTTP {resp.status_code} on {provider}/{model_id}: {resp.text[:220]}")

        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError(f"Empty choices returned by {provider}/{model_id}")
        msg = choices[0].get("message") or {}
        raw_content = str(msg.get("content") or "")
        cleaned = strip_reasoning_tags(raw_content)
        if not cleaned:
            # Fallback if a thinking model only populated reasoning_content
            reasoning = str(msg.get("reasoning_content") or "").strip()
            cleaned = strip_reasoning_tags(reasoning)
        if not cleaned:
            raise RuntimeError(f"Blank assistant content returned by {provider}/{model_id}")

        usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        fingerprint = str(data.get("system_fingerprint") or f"{provider}:{model_id}")
        return cleaned, usage, fingerprint

    async def complete(
        self,
        *,
        slot: ModelSlotSpec,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.35,
        top_p: float = 0.9,
        seed: Optional[int] = None,
        expect_json: bool = True,
    ) -> GatewayCallResult:
        """Execute an LLM completion with automatic primary -> fallback resilience."""
        assert_no_vertex_gemini(slot.provider, slot.model_id)
        assert_no_vertex_gemini(slot.fallback_provider, slot.fallback_model_id)

        candidates: List[Tuple[str, str]] = [
            (slot.provider, slot.model_id),
            (slot.fallback_provider, slot.fallback_model_id),
            ("adaption", "gemma-4-26b-a4b-it"),
            ("adaption", "gemma-4-31b-it"),
        ]
        # Deduplicate while preserving order
        seen = set()
        unique_candidates: List[Tuple[str, str]] = []
        for pair in candidates:
            if pair not in seen:
                seen.add(pair)
                unique_candidates.append(pair)

        # Put non-cooldown candidates first
        ordered = [c for c in unique_candidates if not self._is_on_429_cooldown(c[0])] + [
            c for c in unique_candidates if self._is_on_429_cooldown(c[0])
        ]

        last_err: Optional[Exception] = None
        retry_count = 0
        t0 = time.monotonic()

        for prov, mid in ordered:
            max_toks = 3600 if _is_thinking_model(mid) else 1800
            try:
                self._session_invocations += 1
                text, usage, fingerprint = await self._post_once(
                    provider=prov,
                    model_id=mid,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    top_p=top_p,
                    max_tokens=max_toks,
                    seed=seed,
                )
                parsed = extract_json_object(text) if expect_json else None
                latency_ms = int((time.monotonic() - t0) * 1000)
                inf_params: Dict[str, Any] = {
                    "provider": prov,
                    "model_id": mid,
                    "temperature": round(float(temperature), 4),
                    "top_p": round(float(top_p), 4),
                    "max_tokens": max_toks,
                    "seed": int(seed) if seed is not None else None,
                    "system_fingerprint": fingerprint,
                }
                return GatewayCallResult(
                    text=text,
                    parsed_json=parsed,
                    provider=prov,
                    model_id=mid,
                    inference_params=inf_params,
                    system_env=dict(self._system_env),
                    retry_count=retry_count,
                    latency_ms=latency_ms,
                    utc_timestamp=_utc_now_iso(),
                    usage=usage,
                    system_fingerprint=fingerprint,
                )
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                retry_count += 1
                await asyncio.sleep(0.6)

        raise RuntimeError(f"All non-Vertex LLM candidates failed for {slot.slot_key}: {last_err}")
