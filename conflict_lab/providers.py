"""Isolated LLM providers for Volume II: NVIDIA Build (incl. 120B Critic) and OpenRouter (:free ONLY)."""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from conflict_lab import ALLOWED_OPENROUTER_FREE_MODELS

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def strip_thinking(raw_text: str) -> str:
    txt = _THINK_RE.sub("", raw_text or "")
    if "<think>" in txt.lower():
        idx = txt.lower().find("<think>")
        txt = txt[:idx]
    return txt.strip()

NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    text = strip_thinking(raw_text).strip()
    if not text:
        return None
    if text.startswith("```"):
        lines = [ln for ln in text.splitlines() if not ln.strip().startswith("```")]
        text = "\n".join(lines).strip()
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        pass
    first = text.find("{")
    last = text.rfind("}")
    if first != -1 and last > first:
        try:
            obj = json.loads(text[first : last + 1])
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            pass
    return None


def assert_openrouter_free_model(model_id: str) -> str:
    """Enforce strictly $0 OpenRouter free-tier usage; reject paid models."""
    clean = (model_id or "").strip()
    if clean not in ALLOWED_OPENROUTER_FREE_MODELS and not clean.endswith(":free"):
        raise ValueError(
            f"Refusing non-free OpenRouter model '{clean}'; only ALLOWED_OPENROUTER_FREE_MODELS / *:free allowed."
        )
    return clean


async def call_nvidia_model(
    client: httpx.AsyncClient,
    model_id: str,
    messages: List[Dict[str, str]],
    *,
    max_tokens: int = 2048,
    temperature: float = 0.15,
) -> Tuple[str, float, Optional[str]]:
    """Call an NVIDIA Build NIM endpoint (`NVIDIA_KEY`), preserving zero Edition 4 overlap."""
    api_key = os.environ.get("NVIDIA_KEY") or ""
    if not api_key:
        return "", 0.0, "NVIDIA_KEY missing"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_id,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    timeout = httpx.Timeout(connect=20.0, read=60.0, write=30.0, pool=20.0)
    last_err: Optional[str] = None
    for attempt in range(3):
        t0 = time.perf_counter()
        try:
            resp = await client.post(
                f"{NVIDIA_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            elapsed = time.perf_counter() - t0
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices") or []
                content = ""
                if choices:
                    msg = choices[0].get("message") or {}
                    content = str(msg.get("content") or "")
                    if not content.strip() and msg.get("reasoning_content"):
                        rc = str(msg.get("reasoning_content") or "")
                        if "{" in rc:
                            content = rc
                return strip_thinking(content), elapsed, None
            if resp.status_code in {429, 500, 502, 503, 504}:
                last_err = f"NVIDIA HTTP {resp.status_code}: {resp.text[:160]}"
                await asyncio.sleep(min(8.0, 1.7 ** attempt + 0.4))
                continue
            return "", elapsed, f"NVIDIA HTTP {resp.status_code}: {resp.text[:180]}"
        except Exception as exc:
            last_err = f"NVIDIA {type(exc).__name__}: {str(exc)[:140]}"
            await asyncio.sleep(min(8.0, 1.7 ** attempt + 0.4))
    return "", 0.0, last_err or "NVIDIA unknown failure"


async def call_openrouter_free(
    client: httpx.AsyncClient,
    model_id: str,
    messages: List[Dict[str, str]],
    *,
    max_tokens: int = 2048,
    temperature: float = 0.15,
) -> Tuple[str, float, Optional[str]]:
    """Call an OpenRouter `:free` model strictly enforced by `assert_openrouter_free_model`."""
    safe_model = assert_openrouter_free_model(model_id)
    api_key = os.environ.get("OPENROUTER") or os.environ.get("OPENROUTER_API_KEY") or ""
    if not api_key:
        return "", 0.0, "OPENROUTER missing"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "HTTP-Referer": "https://s7d11.github.io/chronicles/",
        "X-Title": "The Sebeni Chronicle Vol. 2",
        "Content-Type": "application/json",
    }
    payload = {
        "model": safe_model,
        "messages": messages,
        "max_tokens": max(1024, int(max_tokens)),
        "temperature": temperature,
    }
    timeout = httpx.Timeout(connect=20.0, read=60.0, write=30.0, pool=20.0)
    last_err: Optional[str] = None
    for attempt in range(3):
        t0 = time.perf_counter()
        try:
            resp = await client.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            elapsed = time.perf_counter() - t0
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices") or []
                content = ""
                if choices:
                    msg = choices[0].get("message") or {}
                    content = str(msg.get("content") or "")
                    if not content.strip() and msg.get("reasoning_content"):
                        rc = str(msg.get("reasoning_content") or "")
                        if "{" in rc:
                            content = rc
                return strip_thinking(content), elapsed, None
            if resp.status_code in {429, 500, 502, 503, 504}:
                last_err = f"OpenRouter HTTP {resp.status_code}: {resp.text[:160]}"
                await asyncio.sleep(min(8.0, 2.0 ** attempt))
                continue
            return "", elapsed, f"OpenRouter HTTP {resp.status_code}: {resp.text[:180]}"
        except Exception as exc:
            last_err = f"OpenRouter {type(exc).__name__}: {str(exc)[:140]}"
            await asyncio.sleep(min(8.0, 2.0 ** attempt))
    return "", 0.0, last_err or "OpenRouter unknown failure"


async def invoke_vol2_agent(
    client: httpx.AsyncClient,
    spec: Any,
    messages: List[Dict[str, str]],
    *,
    max_tokens: int = 2048,
    temperature: float = 0.15,
) -> Tuple[str, float, Optional[str]]:
    """Dispatch to NVIDIA Build or OpenRouter :free with automatic fallback."""
    async def _call(prov: str, mid: str) -> Tuple[str, float, Optional[str]]:
        if prov == "openrouter_free":
            return await call_openrouter_free(client, mid, messages, max_tokens=max_tokens, temperature=temperature)
        return await call_nvidia_model(client, mid, messages, max_tokens=max_tokens, temperature=temperature)

    raw, lat, err = await _call(spec.provider, spec.model_id)
    if (err or not raw.strip()) and getattr(spec, "fallback_model_id", "") and getattr(spec, "fallback_provider", ""):
        fb_raw, fb_lat, fb_err = await _call(spec.fallback_provider, spec.fallback_model_id)
        if not fb_err and fb_raw.strip():
            return fb_raw, fb_lat, None
    return raw, lat, err
