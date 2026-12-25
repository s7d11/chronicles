"""Zero-Vertex / Zero-Gemini Async LLM Gateway for the 6-Agent Investment Committee.

Wraps Adaption Labs and NVIDIA Build OpenAI-compatible HTTP endpoints with:
- Strict assert_no_vertex_gemini() runtime enforcement
- Account-level Adaption token-bucket pacing
- NVIDIA concurrency semaphore
- Cross-provider failover + graceful deterministic fallback when offline or rate-limited
- Bounded HTTP timeouts (connect=10s, read=timeout_seconds, write=15s, pool=15s).
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import re
import time
from typing import Dict, Mapping, Optional, Tuple

import httpx

ADAPTION_BASE_URL = "https://api.prod.adaptionlabs.ai/api/v1"
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"

_THINK_RE = re.compile(r"<think>.*?</think>", flags=re.S | re.I)
_FORBIDDEN_TOKENS = ("vertex", "gemini", "google", "palm", "bison")


def assert_no_vertex_gemini(provider: str, model_id: str) -> None:
    """Enforce the Zero-Vertex / Zero-Gemini policy guard for live benchmark agents."""
    prov = (provider or "").strip().lower()
    mid = (model_id or "").strip().lower()
    if prov not in ("adaption", "nvidia"):
        raise ValueError(
            f"Policy violation: provider {provider!r} is not allowed; only 'adaption' and 'nvidia' are permitted."
        )
    for token in _FORBIDDEN_TOKENS:
        if token in prov or token in mid:
            raise ValueError(
                f"Policy violation: Vertex/Gemini model or provider forbidden ({provider!r}, {model_id!r})."
            )


def load_dotenv_into_env(repo_root: Path) -> None:
    """Safely populate os.environ from .env without ever printing or logging secret values."""
    env_path = Path(repo_root) / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def strip_reasoning_tags(raw_text: str) -> str:
    """Remove <think>...</think> reasoning blocks from model outputs."""
    return _THINK_RE.sub("", raw_text or "").strip()


def parse_json_payload(raw_text: str) -> Optional[object]:
    """Extract the outermost JSON object or array from an LLM response."""
    cleaned = strip_reasoning_tags(raw_text)
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = cleaned.find(open_ch)
        end = cleaned.rfind(close_ch)
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                continue
    return None


def _extract_spec_fields(spec: object) -> Tuple[str, str, Optional[str], Optional[str]]:
    """Extract (provider, model_id, fallback_provider, fallback_model_id) from dataclass or mapping."""
    if isinstance(spec, Mapping):
        provider = str(spec.get("provider") or "")
        model_id = str(spec.get("model_id") or "")
        fb_prov = spec.get("fallback_provider")
        fb_mid = spec.get("fallback_model_id")
        return (
            provider,
            model_id,
            str(fb_prov) if fb_prov else None,
            str(fb_mid) if fb_mid else None,
        )
    provider = str(getattr(spec, "provider", ""))
    model_id = str(getattr(spec, "model_id", ""))
    fb_prov = getattr(spec, "fallback_provider", None)
    fb_mid = getattr(spec, "fallback_model_id", None)
    return (
        provider,
        model_id,
        str(fb_prov) if fb_prov else None,
        str(fb_mid) if fb_mid else None,
    )


class InvestmentLlmGateway:
    """Project-owned async adapter isolating Adaption Labs & NVIDIA Build HTTP transport."""

    def __init__(
        self,
        *,
        adaption_key: Optional[str] = None,
        nvidia_key: Optional[str] = None,
        adaption_pace_seconds: float = 1.5,
        nvidia_concurrency: int = 6,
        timeout_seconds: float = 25.0,
        max_tokens: int = 1600,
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
        self._nvidia_sem = asyncio.Semaphore(max(1, nvidia_concurrency))

    def _endpoint_for(self, provider: str) -> Tuple[str, str]:
        prov = provider.strip().lower()
        if prov == "adaption":
            return f"{ADAPTION_BASE_URL}/chat/completions", self.adaption_key
        if prov == "nvidia":
            return f"{NVIDIA_BASE_URL}/chat/completions", self.nvidia_key
        raise ValueError(f"Unsupported provider: {provider!r}")

    async def _invoke_once(
        self,
        provider: str,
        model_id: str,
        system_prompt: str,
        user_prompt: str,
    ) -> Tuple[Optional[str], Optional[str], float]:
        assert_no_vertex_gemini(provider, model_id)
        url, api_key = self._endpoint_for(provider)
        if not api_key and self._transport is None:
            return None, f"missing_api_key:{provider}", 0.0

        t0 = time.monotonic()
        if provider.strip().lower() == "adaption":
            async with self._adaption_lock:
                now = time.monotonic()
                if now < self._adaption_next_ts:
                    await asyncio.sleep(self._adaption_next_ts - now)
                self._adaption_next_ts = time.monotonic() + self.adaption_pace_seconds

        headers = {
            "Authorization": f"Bearer {api_key or 'test-key'}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model_id,
            "temperature": 0.15,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        timeout = httpx.Timeout(connect=10.0, read=self.timeout_seconds, write=15.0, pool=15.0)
        try:
            sem = self._nvidia_sem if provider.strip().lower() == "nvidia" else asyncio.Semaphore(1)
            async with sem:
                async with httpx.AsyncClient(timeout=timeout, transport=self._transport) as client:
                    resp = await client.post(url, headers=headers, json=payload)
            elapsed_ms = round((time.monotonic() - t0) * 1000.0, 1)
            if resp.status_code != 200:
                return None, f"http_{resp.status_code}", elapsed_ms
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                return None, "empty_choices", elapsed_ms
            content = str((choices[0].get("message") or {}).get("content") or "").strip()
            if not content:
                return None, "empty_content", elapsed_ms
            return content, None, elapsed_ms
        except Exception as exc:  # noqa: BLE001
            elapsed_ms = round((time.monotonic() - t0) * 1000.0, 1)
            return None, f"{type(exc).__name__}", elapsed_ms

    async def query_raw(
        self,
        provider: str,
        model_id: str,
        system_prompt: str,
        user_prompt: str,
        *,
        fallback_provider: Optional[str] = None,
        fallback_model_id: Optional[str] = None,
        offline: bool = False,
    ) -> Dict[str, object]:
        """Call a provider/model directly with optional cross-provider failover."""
        assert_no_vertex_gemini(provider, model_id)
        if fallback_provider and fallback_model_id:
            assert_no_vertex_gemini(fallback_provider, fallback_model_id)

        if offline:
            return {
                "live": False,
                "provider_used": "deterministic_fallback",
                "model_used": model_id,
                "parsed": None,
                "raw_text": "",
                "latency_ms": 0.0,
                "error": "offline_mode",
            }

        attempts = [(provider, model_id)]
        if fallback_provider and fallback_model_id:
            attempts.append((fallback_provider, fallback_model_id))

        last_err = ""
        for prov, mid in attempts:
            content, err, latency_ms = await self._invoke_once(prov, mid, system_prompt, user_prompt)
            if content is not None:
                parsed = parse_json_payload(content)
                if parsed is not None:
                    return {
                        "live": True,
                        "provider_used": prov,
                        "model_used": mid,
                        "parsed": parsed,
                        "raw_text": strip_reasoning_tags(content)[:1200],
                        "latency_ms": latency_ms,
                        "error": None,
                    }
                last_err = "json_parse_failed"
            else:
                last_err = str(err or "unknown_error")

        return {
            "live": False,
            "provider_used": "deterministic_fallback",
            "model_used": model_id,
            "parsed": None,
            "raw_text": "",
            "latency_ms": 0.0,
            "error": last_err,
        }

    async def query_agent(
        self,
        spec: object,
        system_prompt: str,
        user_prompt: str,
        *,
        offline: bool = False,
    ) -> Dict[str, object]:
        """Call primary provider/model from an agent spec, failing over before deterministic fallback."""
        provider, model_id, fb_prov, fb_mid = _extract_spec_fields(spec)
        return await self.query_raw(
            provider,
            model_id,
            system_prompt,
            user_prompt,
            fallback_provider=fb_prov,
            fallback_model_id=fb_mid,
            offline=offline,
        )
