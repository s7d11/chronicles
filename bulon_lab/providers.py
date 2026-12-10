"""Rate-limit-aware async LLM router for Vol. I · Edition No. 10 (Great Bùlon Scriptorium).

Modeled on `swarm_sebeni/providers.py` using the locked Volume I top-performer roster:
  - Primary (Adaption Labs, `ADAPTION_API_KEY` / `ADOPTION_KEY`, global token bucket
    + `x-ratelimit-reset` backoff):
      * Domain Scribe:  `glm-5.3-flash`, `gemma-4-31b-it`
      * Repair Scribe:  `glm-5.3-flash`, `qwen3.8-27b`
      * Master Griot:   `nemotron-SEA-LION-v4.8-120b-a12b`, `glm-5.2`
  - Fallback (NVIDIA Build NIM, `NVIDIA_KEY` / `NVIDIA_API_KEY`, bounded cooldown):
      * `nvidia/nemotron-3-ultra-550b-a55b`
      * `nvidia/nemotron-3.5-super-vl-120b-a12b`
      * `nvidia/nemotron-3.5-lightning-30b-a3b`

Strictly zero Vertex/Gemini calls; zero secrets logged; strict `httpx.Timeout`.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
import weakref
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

import httpx

from bulon_lab.config import ChapterSpec, get_language_spec

ADAPTION_BASE_URL: str = "https://api.prod.adaptionlabs.ai/api/v1"
NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"

_THINK_TAG_RE = re.compile(r"<think>.*?</think>", flags=re.S | re.I)


def _clean_model_text(raw: str) -> str:
    return _THINK_TAG_RE.sub("", raw or "").strip()


class SwarmRole(str, Enum):
    """Writing-swarm roles routed to Vol. I evidence-selected models."""

    DOMAIN_SCRIBE = "domain_scribe"
    REPAIR_SCRIBE = "repair_scribe"
    MASTER_GRIOT = "master_griot"


ADAPTION_ROLE_MODELS: Dict[SwarmRole, Tuple[str, ...]] = {
    SwarmRole.DOMAIN_SCRIBE: (
        "gemma-4-31b-it",
        "nemotron-SEA-LION-v4.8-120b-a12b",
        "gemma-4-26b-a4b-it",
    ),
    SwarmRole.REPAIR_SCRIBE: ("gemma-4-26b-a4b-it", "gemma-4-31b-it"),
    SwarmRole.MASTER_GRIOT: ("nemotron-SEA-LION-v4.8-120b-a12b", "gemma-4-31b-it"),
}

NVIDIA_ROLE_MODELS: Dict[SwarmRole, Tuple[str, ...]] = {
    SwarmRole.DOMAIN_SCRIBE: (
        "nvidia/nemotron-3.5-super-vl-120b-a12b",
        "nvidia/nemotron-3-ultra-550b-a55b",
    ),
    SwarmRole.REPAIR_SCRIBE: (
        "nvidia/nemotron-3.5-super-vl-120b-a12b",
        "nvidia/nemotron-3.5-lightning-30b-a3b",
    ),
    SwarmRole.MASTER_GRIOT: (
        "nvidia/nemotron-3.5-super-vl-120b-a12b",
        "nvidia/nemotron-3-ultra-550b-a55b",
    ),
}

# Loop-safe global token-bucket pacing state (kept separate from HTTP 429 cooldowns!)
_ADAPTION_LOCKS: "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock]" = (
    weakref.WeakKeyDictionary()
)
_NVIDIA_LOCKS: "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock]" = (
    weakref.WeakKeyDictionary()
)
_ADAPTION_PACE_TS: float = 0.0
_ADAPTION_429_UNTIL_TS: float = 0.0
_NVIDIA_NEXT_TS: float = 0.0


def _get_loop_lock(
    registry: "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock]",
) -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    lock = registry.get(loop)
    if lock is None:
        lock = asyncio.Lock()
        registry[loop] = lock
    return lock


async def pace_adaption_request(min_interval_s: float = 2.2) -> None:
    """Global token-bucket pacing for Adaption Labs."""
    global _ADAPTION_PACE_TS
    async with _get_loop_lock(_ADAPTION_LOCKS):
        now = time.monotonic()
        target = max(_ADAPTION_PACE_TS, _ADAPTION_429_UNTIL_TS)
        if now < target:
            await asyncio.sleep(target - now)
        _ADAPTION_PACE_TS = max(time.monotonic(), target) + max(0.0, min_interval_s)


async def push_back_adaption_reset(reset_epoch: Optional[str]) -> float:
    """Back off Adaption Labs global gate on HTTP 429 using `x-ratelimit-reset`."""
    global _ADAPTION_429_UNTIL_TS
    sleep_s = 12.0
    if reset_epoch:
        try:
            delta = float(reset_epoch) - time.time() + 1.0
            sleep_s = max(2.0, min(60.0, delta))
        except ValueError:
            pass
    async with _get_loop_lock(_ADAPTION_LOCKS):
        _ADAPTION_429_UNTIL_TS = max(_ADAPTION_429_UNTIL_TS, time.monotonic() + sleep_s)
    return sleep_s


async def push_back_nvidia_reset(cooldown_s: float = 12.0) -> float:
    """Apply bounded cooldown to NVIDIA Build NIM gate on HTTP 429/5xx."""
    global _NVIDIA_NEXT_TS
    bounded = max(2.0, min(60.0, float(cooldown_s)))
    async with _get_loop_lock(_NVIDIA_LOCKS):
        _NVIDIA_NEXT_TS = max(_NVIDIA_NEXT_TS, time.monotonic() + bounded)
    return bounded


def reset_provider_cooldowns() -> None:
    """Reset global pacing timestamps (intended for isolated unit tests)."""
    global _ADAPTION_PACE_TS, _ADAPTION_429_UNTIL_TS, _NVIDIA_NEXT_TS
    _ADAPTION_PACE_TS = 0.0
    _ADAPTION_429_UNTIL_TS = 0.0
    _NVIDIA_NEXT_TS = 0.0


@dataclass(frozen=True)
class GenerationResponse:
    """Auditable LLM response recording exact `model_id` and `provider`."""

    text: str
    provider: str  # "adaption" | "nvidia" | "unavailable"
    model_id: str
    role: str
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    fallback_reason: Optional[str] = None
    ok: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "provider": self.provider,
            "model_id": self.model_id,
            "role": self.role,
            "latency_ms": self.latency_ms,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "fallback_reason": self.fallback_reason,
            "ok": self.ok,
        }


class BulonProviderRouter:
    """Async role-based router: Adaption Labs (primary) -> NVIDIA Build NIM (fallback)."""

    def __init__(
        self,
        *,
        adaption_key: Optional[str] = None,
        nvidia_key: Optional[str] = None,
        min_interval_s: Optional[float] = None,
        timeout_s: float = 65.0,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self._adaption_key = (
            adaption_key
            if adaption_key is not None
            else (os.environ.get("ADAPTION_API_KEY") or os.environ.get("ADOPTION_KEY") or "")
        ).strip()
        self._nvidia_key = (
            nvidia_key
            if nvidia_key is not None
            else (os.environ.get("NVIDIA_KEY") or os.environ.get("NVIDIA_API_KEY") or "")
        ).strip()
        self.min_interval_s = (
            float(min_interval_s)
            if min_interval_s is not None
            else float(os.environ.get("BULON_LLM_MIN_INTERVAL_SEC", "2.2"))
        )
        self.timeout_s = max(5.0, float(timeout_s))
        self._transport = transport
        self._adaption_cursor: Dict[SwarmRole, int] = {r: 0 for r in SwarmRole}
        self._nvidia_cursor: Dict[SwarmRole, int] = {r: 0 for r in SwarmRole}
        self.stats: Dict[str, int] = {
            "adaption_ok": 0,
            "adaption_429": 0,
            "adaption_err": 0,
            "nvidia_ok": 0,
            "nvidia_429": 0,
            "nvidia_err": 0,
            "unavailable": 0,
        }

    @property
    def has_adaption_key(self) -> bool:
        return bool(self._adaption_key)

    @property
    def has_nvidia_key(self) -> bool:
        return bool(self._nvidia_key)

    def _next_model(self, role: SwarmRole, provider: str) -> str:
        if provider == "adaption":
            pool = ADAPTION_ROLE_MODELS[role]
            idx = self._adaption_cursor[role]
            self._adaption_cursor[role] = (idx + 1) % len(pool)
            return pool[idx]
        pool = NVIDIA_ROLE_MODELS[role]
        idx = self._nvidia_cursor[role]
        self._nvidia_cursor[role] = (idx + 1) % len(pool)
        return pool[idx]

    async def _call_chat_completion(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> Tuple[Optional[str], Optional[int], Optional[str], int, int]:
        """Execute one OpenAI-compatible chat completion with strict timeout."""
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        timeout = httpx.Timeout(self.timeout_s, connect=10.0)
        async with httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers=headers,
            timeout=timeout,
            transport=self._transport,
        ) as client:
            resp = await client.post("/chat/completions", json=payload)
            if resp.status_code != 200:
                return None, resp.status_code, resp.headers.get("x-ratelimit-reset"), 0, 0
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                return None, 200, None, 0, 0
            content = _clean_model_text(str((choices[0].get("message") or {}).get("content") or ""))
            usage = data.get("usage") or {}
            p_tok = int(usage.get("prompt_tokens") or 0)
            c_tok = int(usage.get("completion_tokens") or 0)
            return content, 200, None, p_tok, c_tok

    async def generate(
        self,
        role: SwarmRole,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.4,
        max_tokens: int = 2400,
        skip_pacing: bool = False,
    ) -> GenerationResponse:
        """Route one generation request: Adaption Labs -> NVIDIA Build NIM (awaiting transient cooldowns)."""
        t0 = time.monotonic()
        fallback_reason: Optional[str] = None

        # If both configured providers are simultaneously in 429 cooldown, await earliest ready window
        now = time.monotonic()
        adaption_blocked = (not self._adaption_key) or (now < _ADAPTION_429_UNTIL_TS)
        nvidia_blocked = (not self._nvidia_key) or (now < _NVIDIA_NEXT_TS)
        if adaption_blocked and nvidia_blocked and (self._adaption_key or self._nvidia_key) and not skip_pacing:
            candidates_ts = []
            if self._adaption_key:
                candidates_ts.append(_ADAPTION_429_UNTIL_TS)
            if self._nvidia_key:
                candidates_ts.append(_NVIDIA_NEXT_TS)
            wait_s = max(0.0, min(18.0, min(candidates_ts) - now))
            if wait_s > 0.0:
                await asyncio.sleep(wait_s)

        # 1. Primary: Adaption Labs (normal pacing is awaited, not skipped!)
        if self._adaption_key and time.monotonic() >= _ADAPTION_429_UNTIL_TS:
            model = self._next_model(role, "adaption")
            try:
                if not skip_pacing:
                    await pace_adaption_request(self.min_interval_s)
                text, status, reset_hdr, p_tok, c_tok = await self._call_chat_completion(
                    base_url=ADAPTION_BASE_URL,
                    api_key=self._adaption_key,
                    model=model,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                if text:
                    self.stats["adaption_ok"] += 1
                    return GenerationResponse(
                        text=text,
                        provider="adaption",
                        model_id=model,
                        role=role.value,
                        latency_ms=round((time.monotonic() - t0) * 1000.0, 2),
                        prompt_tokens=p_tok,
                        completion_tokens=c_tok,
                        ok=True,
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
        elif not self._adaption_key:
            fallback_reason = "no_adaption_key"
        else:
            fallback_reason = "adaption_429_cooldown"

        # 2. Fallback: NVIDIA Build NIM
        if self._nvidia_key and time.monotonic() >= _NVIDIA_NEXT_TS:
            model = self._next_model(role, "nvidia")
            try:
                text, status, _, p_tok, c_tok = await self._call_chat_completion(
                    base_url=NVIDIA_BASE_URL,
                    api_key=self._nvidia_key,
                    model=model,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                if text:
                    self.stats["nvidia_ok"] += 1
                    return GenerationResponse(
                        text=text,
                        provider="nvidia",
                        model_id=model,
                        role=role.value,
                        latency_ms=round((time.monotonic() - t0) * 1000.0, 2),
                        prompt_tokens=p_tok,
                        completion_tokens=c_tok,
                        fallback_reason=fallback_reason,
                        ok=True,
                    )
                if status == 429 or (status is not None and status >= 500):
                    self.stats["nvidia_429" if status == 429 else "nvidia_err"] += 1
                    await push_back_nvidia_reset(15.0)
                    fallback_reason = f"{fallback_reason}->nvidia_http_{status}"
                else:
                    self.stats["nvidia_err"] += 1
                    fallback_reason = f"{fallback_reason}->nvidia_http_{status}"
            except Exception as exc:
                self.stats["nvidia_err"] += 1
                fallback_reason = f"{fallback_reason}->nvidia_exc:{type(exc).__name__}"
        elif not self._nvidia_key:
            fallback_reason = f"{fallback_reason}->no_nvidia_key"
        else:
            fallback_reason = f"{fallback_reason}->nvidia_cooling_down"

        self.stats["unavailable"] += 1
        return GenerationResponse(
            text="",
            provider="unavailable",
            model_id="none",
            role=role.value,
            latency_ms=round((time.monotonic() - t0) * 1000.0, 2),
            fallback_reason=fallback_reason,
            ok=False,
        )

    # -- Role-Specific High-Level Prompt Builders ---------------------------

    async def outline_chapter(
        self,
        lang: str,
        chapter_spec: ChapterSpec,
        *,
        prev_chapter_summary: str = "",
        rulebook_text: str = "",
        skip_pacing: bool = False,
    ) -> GenerationResponse:
        """Use Master Griot role to generate concise narrative beats for a chapter."""
        spec = get_language_spec(lang)
        system_prompt = (
            f"You are the Master Griot and Continuity Chronicler for {spec.name} ({spec.code}). "
            "Produce a concise 4-beat chapter plan grounded in Sahelian culture, "
            "DNAFLA NFC orthography, and strict narrative continuity. Keep internal reasoning brief."
        )
        user_prompt = (
            f"Language: {spec.name} ({spec.code})\n"
            f"Chapter {chapter_spec.chapter_num}: {chapter_spec.title} "
            f"(Page {chapter_spec.start_page}/20, domain={chapter_spec.domain_id})\n"
            f"Core beat: {chapter_spec.summary_beat}\n"
            f"Previous chapter summary: {prev_chapter_summary or 'Opening chapter.'}\n"
            f"Grounding notes: {rulebook_text or spec.typology}\n"
            "Return 4 concise numbered narrative beats (1 per line)."
        )
        return await self.generate(
            SwarmRole.MASTER_GRIOT,
            system_prompt,
            user_prompt,
            temperature=0.35,
            max_tokens=2000,
            skip_pacing=skip_pacing,
        )

    async def draft_page(
        self,
        lang: str,
        chapter_spec: ChapterSpec,
        page_num: int,
        prev_sentences: Sequence[str],
        *,
        outline_beat: str = "",
        rulebook_text: str = "",
        proper_nouns: Sequence[str] = (),
        lexicon_bank: Optional[Mapping[str, Sequence[str]]] = None,
        skip_pacing: bool = False,
    ) -> GenerationResponse:
        """Use Domain Scribe role to draft ~12-14 attested sentences (~180 words) for one page."""
        spec = get_language_spec(lang)
        system_prompt = (
            f"You are a Domain Scribe writing strictly in {spec.name} ({spec.code}) "
            "using canonical DNAFLA NFC orthography. Every sentence is audited by a "
            "deterministic DabaX FST: >=90% of words MUST come from attested vocabulary, "
            "<10% may be valid hyphenated two-stem compounds or productive affixations, and 0% may be "
            "English, French, or ungrounded words. Keep internal reasoning brief (<100 words) and "
            "output ONLY 14 distinct sentences (8 to 14 words each), one sentence per line, "
            "with varied sentence openings and zero repeated lines."
        )
        prev_block = "\n".join(prev_sentences[-3:]) if prev_sentences else "(opening page)"
        proper_block = ", ".join(proper_nouns[:24]) if proper_nouns else "Bamako, Mopti, Joliba, Bulon"
        lex_lines = ""
        if lexicon_bank:
            fn_w = ", ".join(list(lexicon_bank.get("function_words") or ())[:28])
            ct_w = ", ".join(list(lexicon_bank.get("content_stems") or ())[:72])
            sfx_w = ", ".join(list(lexicon_bank.get("suffixes") or ())[:8])
            lex_lines = (
                f"Verified {spec.name} function/core words (strictly attested in DabaX): {fn_w}\n"
                f"Verified {spec.name} chapter content stems (strictly attested in DabaX — build your sentences primarily from these + Story-Bible names!): {ct_w}\n"
                f"Productive affixes (optional, strictly <10% of words): {sfx_w}\n"
            )
        user_prompt = (
            f"Language: {spec.name} ({spec.code}) | Chapter {chapter_spec.chapter_num}/20: {chapter_spec.title} | Page {page_num}/20\n"
            f"Domain: {chapter_spec.domain_id} | Beat: {outline_beat or chapter_spec.summary_beat}\n"
            f"Grounding rules: {rulebook_text or spec.typology}\n"
            f"Allowed Story-Bible proper nouns: {proper_block}\n"
            f"{lex_lines}"
            f"Previous 3 admitted sentences (maintain continuity, NEVER repeat wording):\n{prev_block}\n"
            f"Write 15 distinct, grammatically natural {spec.name} sentences (8 to 13 words per sentence, drawing DIFFERENT stems from across the entire verified lexicon bank on each line so no two sentences share >2 words), one sentence per line:"
        )
        return await self.generate(
            SwarmRole.DOMAIN_SCRIBE,
            system_prompt,
            user_prompt,
            temperature=0.45,
            max_tokens=3200,
            skip_pacing=skip_pacing,
        )

    async def repair_sentence(
        self,
        lang: str,
        failing_sentence: str,
        failure_traces: Sequence[Dict[str, Any]],
        prev_sentences: Sequence[str],
        *,
        rulebook_text: str = "",
        lexicon_bank: Optional[Mapping[str, Sequence[str]]] = None,
        skip_pacing: bool = False,
    ) -> GenerationResponse:
        """Use Repair Scribe role to fix a single sentence given deterministic DabaX traces."""
        spec = get_language_spec(lang)
        system_prompt = (
            f"You are a Repair Scribe for {spec.name} ({spec.code}). "
            "Rewrite ONLY the single failing sentence so 100% of words pass strict DabaX "
            "morphology and DNAFLA NFC orthography. Replace every rejected token with one of "
            "the provided `lexicon_hints` or verified lexicon bank words. Keep internal reasoning "
            "brief (<80 words) and return ONLY the single repaired sentence, nothing else."
        )
        trace_json = json.dumps(list(failure_traces), ensure_ascii=False)
        prev_block = "\n".join(prev_sentences[-3:]) if prev_sentences else "(none)"
        bank_hint = ""
        if lexicon_bank:
            sample_w = ", ".join(
                (list(lexicon_bank.get("function_words") or ())[:12])
                + (list(lexicon_bank.get("content_stems") or ())[:28])
            )
            bank_hint = f"Additional verified {spec.name} words: {sample_w}\n"
        user_prompt = (
            f"Language: {spec.name} ({spec.code})\n"
            f"Grounding rules: {rulebook_text or spec.typology}\n"
            f"{bank_hint}"
            f"Previous sentences (avoid >55% overlap):\n{prev_block}\n"
            f"Failing sentence: {failing_sentence}\n"
            f"Deterministic Sebeni failure traces: {trace_json}\n"
            "Repaired single sentence:"
        )
        return await self.generate(
            SwarmRole.REPAIR_SCRIBE,
            system_prompt,
            user_prompt,
            temperature=0.2,
            max_tokens=1600,
            skip_pacing=skip_pacing,
        )
