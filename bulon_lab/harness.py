"""Deterministic 6-Gate Sebeni Linguistic Harness for Vol. I · Edition No. 10.

Wraps `mlsftwrs/sebeni` (`DabaX(strict_parse=True)`, `normalize_homoglyphs`,
`MorphologyScorer`) and `bench.dataset.CONFUSABLE_PEERS` at a single clean
adapter boundary. Zero LLM calls; 100% pure & deterministic.

Six Gates:
  1. DNAFLA NFC & Homoglyph Hygiene (blocks foreign/corrupted scripts).
  2. Strict `DabaX(strict_parse=True)` (>= 90% attested) + `[PROPER]` Story-Bible
     whitelist + deterministic Pattern Deduction Engine (< 10% `[DEDUCED]` cap,
     0% ungrounded hallucinations) at both sentence/page and cumulative book level.
  3. Previous-sentence continuity (k=3 window) + anti-loop repetition ceiling
     (trigram/word Jaccard <= 0.55) + `CONFUSABLE_PEERS` cross-language drift guard.
  4/5. Formal repair telemetry (`MER`/`MCS`/`UWEC` delta from draft 0 -> admitted)
     and Ed. 5 byte/diacritic efficiency (`utf8_bytes`, `nfc_nfd_penalty`,
     `bolmo_patch_ratio`).
  6. Cryptographic SHA-256 page chain (`compute_page_hash`).
"""

from __future__ import annotations

from collections import OrderedDict
import difflib
import gc
import hashlib
import os
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Set, Tuple

from beni.core.compute.metrics import MorphologyScorer
from beni.core.morphotactic.dabax import DabaX
from beni.utils.normalize import _EN_FR_STOP, normalize_homoglyphs

from bench.dataset import CONFUSABLE_PEERS, DIACRITIC_CHARS
from bulon_lab.config import (
    CONTINUITY_WINDOW_K,
    MALI13_LANGS,
    MAX_DEDUCED_RATIO,
    MAX_REPETITION_SIMILARITY,
    MIN_ATTESTED_RATIO,
    get_language_spec,
    is_whitelisted_proper_noun,
)

GENESIS_HASH: str = "0" * 64

_PUNCT_CHARS: FrozenSet[str] = frozenset(
    " \t\n\r.,;:!?\"'()[]{}«»“”‘’—–-…/%°+=*#&"
)
_DIGIT_CHARS: FrozenSet[str] = frozenset("0123456789")
_WORD_RE = re.compile(r"[^\s.,;:!?\"'()\[\]{}«»“”‘’—–…/%°+=*#&]+")
_GRAM_SUFFIX_RE = re.compile(r"\{\s*[^|}]*\|\s*([a-zA-Zɛɔɲŋɓɗƴăəɣḍḥṭẓṣš]{1,6})\s*\}")
_GRAM_PREFIX_RE = re.compile(r"\{\s*([a-zA-Zɛɔɲŋɓɗƴăəɣḍḥṭẓṣš]{1,5})\s*\|")

# Explicit foreign/hallucination stopword blocklist (never allowed as [DEDUCED] coinages)
_FOREIGN_STOPWORDS: FrozenSet[str] = frozenset(_EN_FR_STOP) | frozenset(
    {
        "hello", "world", "computer", "orbital", "system", "water", "science",
        "energy", "planet", "station", "network", "algorithm", "quantum", "solar",
        "mirror", "river", "desert", "village", "council", "medicine", "language",
        "bonjour", "merci", "soleil", "riviere", "eau", "village", "conseil",
        "medecine", "algorithme", "planete", "station", "systeme", "langue",
        "because", "between", "through", "without", "before", "after", "under",
    }
)

# Language-family productive affixes validated against DNAFLA orthographies
_FAMILY_PRODUCTIVE_SUFFIXES: Dict[str, Tuple[str, ...]] = {
    "Mande": ("w", "la", "na", "ra", "ya", "ba", "ni", "nin", "ma", "tɔ", "baga", "bali", "lan", "nan", "li", "ni", "ta", "ke"),
    "Gur": ("ba", "bi", "ni", "ra", "la", "na", "ya", "ka", "ma", "w", "n"),
    "Dogon": ("w", "m", "n", "gɔ", "ge", "ne", "le", "mo", "y"),
    "Atlantic": ("ɓe", "ɗe", "ɗi", "ngo", "ngu", "ndi", "ndu", "ngal", "ngel", "ngol", "ka", "ki", "ko", "dam", "ji", "aaji", "ooji"),
    "Senufo": ("ge", "gi", "ke", "ki", "le", "li", "re", "ri", "we", "wi", "ye", "yi", "ŋi", "na", "ni"),
    "Eastern Songhay": ("ey", "yan", "di", "ra", "ga", "koy", "ize", "taray", "kom"),
    "Semitic": ("iyya", "iin", "aat", "an", "a", "u", "i", "hum", "ha", "na"),
    "Berber": ("ăn", "ən", "in", "ăt", "ət", "t", "n", "m", "k"),
}

_FAMILY_PRODUCTIVE_PREFIXES: Dict[str, Tuple[str, ...]] = {
    "Mande": ("ka", "la", "na", "ma", "ɲɛ", "kɔ"),
    "Gur": ("ba", "ka", "ma", "na", "ti"),
    "Dogon": ("a", "i", "o", "u"),
    "Atlantic": ("nd", "mb", "ng", "nj", "mo"),
    "Senufo": ("ka", "ma", "na", "ta"),
    "Eastern Songhay": ("al", "ma", "za"),
    "Semitic": ("al", "el", "mu", "ma", "ta", "ya", "na", "is"),
    "Berber": ("ta", "ti", "tu", "tă", "tə", "a", "i", "ă", "ə", "m", "s", "n"),
}


# ---------------------------------------------------------------------------
# Public Telemetry & Audit Dataclasses
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TokenAudit:
    """Per-token deterministic audit record."""

    surface: str
    normalized: str
    classification: str  # "ATTESTED" | "DEDUCED" | "PROPER" | "PUNCT_NUM" | "REJECTED"
    stage: str
    morphemes: Tuple[str, ...]
    lemma: str
    deduction_rule: Optional[str] = None
    reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "surface": self.surface,
            "normalized": self.normalized,
            "classification": self.classification,
            "stage": self.stage,
            "morphemes": list(self.morphemes),
            "lemma": self.lemma,
            "deduction_rule": self.deduction_rule,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class FailureTrace:
    """Structured diagnostic trace emitted when any gate rejects a candidate."""

    gate: str
    token: str
    reason: str
    lexicon_hints: Tuple[str, ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gate": self.gate,
            "token": self.token,
            "reason": self.reason,
            "lexicon_hints": list(self.lexicon_hints),
        }


@dataclass(frozen=True)
class RepairDeltaTelemetry:
    """Formal MER/MCS/UWEC/Phi delta from draft 0 to admitted sentence."""

    mer: float
    mcs: float
    uwec_draft: float
    uwec_admitted: float
    uwec_delta: float
    phi_draft: float
    phi_admitted: float
    edit_distance: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mer": self.mer,
            "mcs": self.mcs,
            "uwec_draft": self.uwec_draft,
            "uwec_admitted": self.uwec_admitted,
            "uwec_delta": self.uwec_delta,
            "phi_draft": self.phi_draft,
            "phi_admitted": self.phi_admitted,
            "edit_distance": self.edit_distance,
        }


@dataclass(frozen=True)
class ByteEfficiencyTelemetry:
    """Edition No. 5 UTF-8 byte, NFC/NFD diacritic penalty, and Bolmo patch metrics."""

    utf8_bytes: int
    nfd_utf8_bytes: int
    nfc_nfd_penalty: float
    bytes_per_word: float
    diacritic_char_count: int
    diacritic_density: float
    bolmo_patch_ratio: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "utf8_bytes": self.utf8_bytes,
            "nfd_utf8_bytes": self.nfd_utf8_bytes,
            "nfc_nfd_penalty": self.nfc_nfd_penalty,
            "bytes_per_word": self.bytes_per_word,
            "diacritic_char_count": self.diacritic_char_count,
            "diacritic_density": self.diacritic_density,
            "bolmo_patch_ratio": self.bolmo_patch_ratio,
        }


@dataclass
class BookTokenBudget:
    """Cumulative book-level token ledger enforcing < 10% deduced coinage."""

    attested_count: int = 0
    deduced_count: int = 0
    proper_count: int = 0

    @property
    def total_content_tokens(self) -> int:
        return self.attested_count + self.deduced_count

    @property
    def attested_ratio(self) -> float:
        total = self.total_content_tokens
        return (self.attested_count / total) if total > 0 else 1.0

    @property
    def deduced_ratio(self) -> float:
        total = self.total_content_tokens
        return (self.deduced_count / total) if total > 0 else 0.0

    def can_admit(self, new_attested: int, new_deduced: int) -> bool:
        """Return True iff adding these tokens preserves < 10% cumulative deduced ratio."""
        total = self.attested_count + self.deduced_count + new_attested + new_deduced
        if total <= 0:
            return False
        projected_deduced = (self.deduced_count + new_deduced) / total
        projected_attested = (self.attested_count + new_attested) / total
        return projected_deduced < MAX_DEDUCED_RATIO and projected_attested >= MIN_ATTESTED_RATIO

    def record(self, new_attested: int, new_deduced: int, new_proper: int = 0) -> None:
        self.attested_count += new_attested
        self.deduced_count += new_deduced
        self.proper_count += new_proper


@dataclass(frozen=True)
class SentenceAuditResult:
    """Complete 6-gate audit verdict and telemetry for one candidate sentence."""

    lang: str
    original_text: str
    normalized_text: str
    admitted: bool
    attested_count: int
    deduced_count: int
    proper_count: int
    rejected_count: int
    content_token_count: int
    attested_ratio: float
    deduced_ratio: float
    proper_ratio: float
    morpheme_density: float
    continuity_overlap: float
    max_repetition_sim: float
    peer_drift_lang: Optional[str]
    peer_drift_margin: float
    tokens: Tuple[TokenAudit, ...]
    failures: Tuple[FailureTrace, ...]
    byte_telemetry: ByteEfficiencyTelemetry
    repair_telemetry: Optional[RepairDeltaTelemetry] = None
    lemmas: Tuple[str, ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "lang": self.lang,
            "original_text": self.original_text,
            "normalized_text": self.normalized_text,
            "admitted": self.admitted,
            "attested_count": self.attested_count,
            "deduced_count": self.deduced_count,
            "proper_count": self.proper_count,
            "rejected_count": self.rejected_count,
            "content_token_count": self.content_token_count,
            "attested_ratio": self.attested_ratio,
            "deduced_ratio": self.deduced_ratio,
            "proper_ratio": self.proper_ratio,
            "morpheme_density": self.morpheme_density,
            "continuity_overlap": self.continuity_overlap,
            "max_repetition_sim": self.max_repetition_sim,
            "peer_drift_lang": self.peer_drift_lang,
            "peer_drift_margin": self.peer_drift_margin,
            "tokens": [t.to_dict() for t in self.tokens],
            "failures": [f.to_dict() for f in self.failures],
            "byte_telemetry": self.byte_telemetry.to_dict(),
            "repair_telemetry": self.repair_telemetry.to_dict() if self.repair_telemetry else None,
            "lemmas": list(self.lemmas),
        }


@dataclass(frozen=True)
class PageAuditResult:
    """Complete page-level audit verdict including SHA-256 chain hash."""

    lang: str
    chapter: int
    page_num: int
    admitted: bool
    text: str
    prev_hash: str
    page_hash: str
    sentence_results: Tuple[SentenceAuditResult, ...]
    attested_ratio: float
    deduced_ratio: float
    proper_ratio: float
    word_count: int
    byte_telemetry: ByteEfficiencyTelemetry
    failures: Tuple[FailureTrace, ...] = field(default_factory=tuple)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "lang": self.lang,
            "chapter": self.chapter,
            "page_num": self.page_num,
            "admitted": self.admitted,
            "text": self.text,
            "prev_hash": self.prev_hash,
            "page_hash": self.page_hash,
            "attested_ratio": self.attested_ratio,
            "deduced_ratio": self.deduced_ratio,
            "proper_ratio": self.proper_ratio,
            "word_count": self.word_count,
            "byte_telemetry": self.byte_telemetry.to_dict(),
            "failures": [f.to_dict() for f in self.failures],
            "sentences": [s.to_dict() for s in self.sentence_results],
        }


# ---------------------------------------------------------------------------
# Pure Utility Functions (Byte Efficiency, Similarity, SHA-256 Chain)
# ---------------------------------------------------------------------------

def compute_page_hash(
    prev_hash: str,
    lang: str,
    chapter: int,
    page_num: int,
    text: str,
) -> str:
    """Compute Gate 6 cryptographic SHA-256 chain hash for a sealed page."""
    canonical = f"{prev_hash}|{lang}|{chapter}|{page_num}|{text}"
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def compute_byte_efficiency(text: str, word_count: Optional[int] = None) -> ByteEfficiencyTelemetry:
    """Compute Edition No. 5 UTF-8 byte, NFC/NFD diacritic penalty, and Bolmo patch ratio."""
    nfc_text = unicodedata.normalize("NFC", text or "")
    nfd_text = unicodedata.normalize("NFD", nfc_text)
    utf8_bytes = len(nfc_text.encode("utf-8"))
    nfd_bytes = len(nfd_text.encode("utf-8"))
    nfc_nfd_penalty = round((nfd_bytes - utf8_bytes) / max(1, utf8_bytes), 6)

    words = _WORD_RE.findall(nfc_text)
    n_words = word_count if word_count is not None else len(words)
    bytes_per_word = round(utf8_bytes / max(1, n_words), 4)

    char_count = max(1, len(nfc_text))
    diacritic_count = sum(1 for ch in nfc_text if ch in DIACRITIC_CHARS)
    diacritic_density = round(diacritic_count / char_count, 6)

    # Bolmo 520-ID byte-patch equivalence: ~4 bytes per average subword patch
    bolmo_patch_ratio = round(utf8_bytes / max(1.0, n_words * 4.0), 4)
    return ByteEfficiencyTelemetry(
        utf8_bytes=utf8_bytes,
        nfd_utf8_bytes=nfd_bytes,
        nfc_nfd_penalty=nfc_nfd_penalty,
        bytes_per_word=bytes_per_word,
        diacritic_char_count=diacritic_count,
        diacritic_density=diacritic_density,
        bolmo_patch_ratio=bolmo_patch_ratio,
    )


def _is_foreign_script_char(ch: str) -> bool:
    """Return True if character belongs to a non-Latin foreign script block."""
    cp = ord(ch)
    return (
        0x0370 <= cp <= 0x03FF  # Greek
        or 0x0400 <= cp <= 0x052F  # Cyrillic
        or 0x0590 <= cp <= 0x05FF  # Hebrew
        or 0x0600 <= cp <= 0x06FF  # Arabic script
        or 0x0900 <= cp <= 0x097F  # Devanagari
        or 0x3040 <= cp <= 0x30FF  # Hiragana / Katakana
        or 0x4E00 <= cp <= 0x9FFF  # CJK Unified Ideographs
        or 0xAC00 <= cp <= 0xD7AF  # Hangul
    )


def _char_trigrams(text: str) -> Set[str]:
    cleaned = " ".join(text.lower().split())
    if len(cleaned) < 3:
        return {cleaned} if cleaned else set()
    return {cleaned[i : i + 3] for i in range(len(cleaned) - 2)}


def _jaccard(a: Set[str], b: Set[str]) -> float:
    if not a and not b:
        return 0.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def _token_levenshtein(a: Sequence[str], b: Sequence[str]) -> int:
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, tok_a in enumerate(a, start=1):
        curr = [i]
        for j, tok_b in enumerate(b, start=1):
            cost = 0 if tok_a == tok_b else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _is_strict_parsed_analysis(analysis: Dict[str, Any]) -> bool:
    """Return True when an unwrapped DabaX analysis has non-empty, non-auto leaf glosses."""
    morphemes = analysis.get("morphemes") or []
    if morphemes:
        return all(_is_strict_parsed_analysis(m) for m in morphemes)
    gloss = str(analysis.get("gloss") or "").strip()
    return bool(gloss) and not gloss.startswith("auto:") and gloss.upper() != "EMPR"


def _extract_morpheme_forms(analysis: Dict[str, Any]) -> List[str]:
    morphemes = analysis.get("morphemes") or []
    if morphemes:
        out: List[str] = []
        for m in morphemes:
            out.extend(_extract_morpheme_forms(m))
        return out
    form = str(analysis.get("form") or "").strip()
    return [form] if form else []


# ---------------------------------------------------------------------------
# Wrapped Sebeni Boundary Adapter (Caches bounded to the 13 MALI13 languages)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class _LanguageLexiconIndex:
    stems: FrozenSet[str]
    sorted_stems: Tuple[str, ...]
    suffixes: Tuple[str, ...]
    prefixes: Tuple[str, ...]


class SebeniBackend:
    """Bounded adapter isolating all third-party `sebeni` / `DabaX` interactions.

    Uses a bounded LRU cache (`BULON_MAX_DABAX_CACHE`, default 1) so peak RAM
    stays safely inside Railway's 512 MB container budget across all 13 MALI13
    languages instead of holding 13 full DabaX FSTs in memory simultaneously.
    """

    def __init__(
        self,
        runtime_dir: Optional[Path] = None,
        max_dabax_cached: Optional[int] = None,
    ) -> None:
        self._runtime_dir = runtime_dir
        raw_cap = (
            max_dabax_cached
            if max_dabax_cached is not None
            else int(os.environ.get("BULON_MAX_DABAX_CACHE", "1"))
        )
        self._max_dabax_cached = max(1, int(raw_cap))
        self._dabax_cache: "OrderedDict[str, DabaX]" = OrderedDict()
        self._lexicon_cache: Dict[str, _LanguageLexiconIndex] = {}
        self._scorer = MorphologyScorer()

    def get_dabax(self, lang: str) -> DabaX:
        spec = get_language_spec(lang)
        if spec.code in self._dabax_cache:
            self._dabax_cache.move_to_end(spec.code)
            return self._dabax_cache[spec.code]

        while len(self._dabax_cache) >= self._max_dabax_cached:
            self._dabax_cache.popitem(last=False)
            gc.collect()

        dx = DabaX(
            lang=spec.code,
            gram=spec.gram_path,
            ldict=spec.dict_path,
            runtime_dir=self._runtime_dir,
            process=False,
            strict_parse=True,
            normalize_homoglyphs=True,
        )
        self._dabax_cache[spec.code] = dx
        return dx

    def get_lexicon_index(self, lang: str) -> _LanguageLexiconIndex:
        spec = get_language_spec(lang)
        if spec.code in self._lexicon_cache:
            return self._lexicon_cache[spec.code]

        stems: Set[str] = set()
        if spec.dict_path.is_file():
            for raw_line in spec.dict_path.read_text(encoding="utf-8", errors="replace").splitlines():
                if raw_line.startswith("\\lx ") or raw_line.startswith("\\va "):
                    entry = raw_line[4:].strip()
                    if not entry or entry in ("_", "n/a"):
                        continue
                    norm = unicodedata.normalize("NFC", normalize_homoglyphs(entry)).lower()
                    for part in norm.split():
                        clean = part.strip(".,;:!?()[]\"'-")
                        if len(clean) >= 2 and not any(_is_foreign_script_char(c) for c in clean):
                            stems.add(clean)

        suffixes: Set[str] = set(_FAMILY_PRODUCTIVE_SUFFIXES.get(spec.subfamily, ()))
        prefixes: Set[str] = set(_FAMILY_PRODUCTIVE_PREFIXES.get(spec.subfamily, ()))
        if spec.gram_path.is_file():
            gram_text = spec.gram_path.read_text(encoding="utf-8", errors="replace")
            for m in _GRAM_SUFFIX_RE.finditer(gram_text):
                cand = unicodedata.normalize("NFC", normalize_homoglyphs(m.group(1))).lower()
                if 1 <= len(cand) <= 5:
                    suffixes.add(cand)
            for m in _GRAM_PREFIX_RE.finditer(gram_text):
                cand = unicodedata.normalize("NFC", normalize_homoglyphs(m.group(1))).lower()
                if 1 <= len(cand) <= 4:
                    prefixes.add(cand)

        idx = _LanguageLexiconIndex(
            stems=frozenset(stems),
            sorted_stems=tuple(sorted(stems)),
            suffixes=tuple(sorted(suffixes, key=len, reverse=True)),
            prefixes=tuple(sorted(prefixes, key=len, reverse=True)),
        )
        self._lexicon_cache[spec.code] = idx
        return idx

    def extract_tokens(self, lang: str, text: str) -> List[Dict[str, Any]]:
        dx = self.get_dabax(lang)
        extracted = dx.extract_morphology(text)
        tokens: List[Dict[str, Any]] = []
        for sent_tokens in extracted.values():
            tokens.extend(sent_tokens)
        return tokens

    def load_sentences(self, lang: str, text: str) -> List[Any]:
        dx = self.get_dabax(lang)
        return list(dx.loader(text))

    @property
    def scorer(self) -> MorphologyScorer:
        return self._scorer


# ---------------------------------------------------------------------------
# 6-Gate Deterministic Sebeni Harness
# ---------------------------------------------------------------------------

class SebeniHarness:
    """Pure, deterministic 6-Gate Sebeni Linguistic Harness across MALI13."""

    def __init__(self, runtime_dir: Optional[Path] = None) -> None:
        self._backend = SebeniBackend(runtime_dir=runtime_dir)
        self._verified_stems_cache: Dict[str, Tuple[str, ...]] = {}

    def get_verified_attested_stems(self, lang: str, max_pool: int = 420) -> Tuple[str, ...]:
        """Return cached pool of standalone words guaranteed to pass strict DabaX as ATTESTED."""
        spec = get_language_spec(lang)
        if spec.code in self._verified_stems_cache:
            return self._verified_stems_cache[spec.code]

        idx = self._backend.get_lexicon_index(spec.code)
        peer_sets = [
            self._backend.get_lexicon_index(p).stems
            for p in CONFUSABLE_PEERS.get(spec.code, ())
        ]

        raw_pool = [
            s
            for s in idx.sorted_stems
            if 2 <= len(s) <= 16
            and s not in _FOREIGN_STOPWORDS
            and not is_whitelisted_proper_noun(s)
            and all(ch in spec.dnafla_chars for ch in s)
        ]
        # Prefer stems present in target lexicon and stride evenly across alphabet
        stride = max(1, len(raw_pool) // 700)
        candidates = raw_pool[::stride][:700]
        if not candidates:
            self._verified_stems_cache[spec.code] = ()
            return ()

        # Batch-verify through DabaX in chunks of 100 tokens for <20ms initialization
        verified: List[str] = []
        seen: Set[str] = set()
        for start in range(0, len(candidates), 100):
            chunk = candidates[start : start + 100]
            extracted = self._backend.extract_tokens(spec.code, " . ".join(chunk))
            for tok in extracted:
                surf = unicodedata.normalize(
                    "NFC", normalize_homoglyphs(str(tok.get("token") or "").strip())
                ).lower()
                if not surf or surf in seen or surf not in idx.stems:
                    continue
                if all(ch in _PUNCT_CHARS or ch in _DIGIT_CHARS for ch in surf):
                    continue
                stage = str(tok.get("stage", "-1"))
                analyses = tok.get("analyses") or []
                valid_an = [a for a in analyses if _is_strict_parsed_analysis(a)]
                if stage != "-1" and (stage == "tokenizer" or bool(valid_an)):
                    seen.add(surf)
                    verified.append(surf)
                    if len(verified) >= max_pool:
                        break
            if len(verified) >= max_pool:
                break

        # Place target-distinctive stems ahead of peer-shared stems while keeping deterministic order
        if peer_sets:
            distinct = [w for w in verified if not any(w in ps for ps in peer_sets)]
            shared = [w for w in verified if any(w in ps for ps in peer_sets)]
            ordered = tuple(distinct + shared)
        else:
            ordered = tuple(verified)

        self._verified_stems_cache[spec.code] = ordered
        return ordered

    def sample_chapter_lexicon_bank(
        self,
        lang: str,
        chapter_num: int = 1,
        count: int = 96,
    ) -> Dict[str, Tuple[str, ...]]:
        """Sample a chapter-rotated palette of strictly attested words & productive affixes."""
        spec = get_language_spec(lang)
        pool = self.get_verified_attested_stems(spec.code)
        idx = self._backend.get_lexicon_index(spec.code)
        if not pool:
            return {
                "function_words": (),
                "content_stems": idx.sorted_stems[:count],
                "suffixes": idx.suffixes[:8],
                "prefixes": idx.prefixes[:6],
            }

        short_words = [w for w in pool if len(w) <= 4]
        long_words = [w for w in pool if len(w) >= 5] or list(pool)

        n_short = min(len(short_words), max(12, count // 4))
        n_long = min(len(long_words), max(1, count - n_short))

        def _coprime_pick(items: Sequence[str], k: int, seed_offset: int) -> Tuple[str, ...]:
            m = len(items)
            if m == 0 or k <= 0:
                return ()
            step = 11
            while m > 1 and math.gcd(step, m) != 1:
                step += 2
            return tuple(items[(seed_offset + i * step) % m] for i in range(min(k, m)))

        import math

        picked_short = _coprime_pick(short_words, n_short, (max(1, chapter_num) - 1) * 3)
        picked_long = _coprime_pick(long_words, n_long, (max(1, chapter_num) - 1) * 17)

        return {
            "function_words": picked_short,
            "content_stems": picked_long,
            "suffixes": idx.suffixes[:8],
            "prefixes": idx.prefixes[:6],
        }

    def warmup_languages(self, langs: Sequence[str] = MALI13_LANGS) -> Dict[str, int]:
        """Load DabaX & lexicon indices for requested languages; returns stem counts."""
        counts: Dict[str, int] = {}
        for lang in langs:
            self._backend.get_dabax(lang)
            idx = self._backend.get_lexicon_index(lang)
            counts[lang] = len(idx.stems)
        return counts

    # -- Gate 1: DNAFLA NFC & Homoglyph Hygiene -----------------------------

    def check_gate1_hygiene(self, lang: str, text: str) -> Tuple[str, List[FailureTrace]]:
        """Normalize homoglyphs + NFC and reject foreign scripts or non-DNAFLA artifacts."""
        spec = get_language_spec(lang)
        raw = (text or "").strip()
        if not raw:
            return "", [FailureTrace("gate1_hygiene", "", "empty_sentence")]

        normalized = unicodedata.normalize("NFC", normalize_homoglyphs(raw))
        failures: List[FailureTrace] = []
        allowed = spec.dnafla_chars | _PUNCT_CHARS | _DIGIT_CHARS

        for ch in normalized:
            if ord(ch) < 32 and ch not in ("\n", "\t"):
                failures.append(FailureTrace("gate1_hygiene", repr(ch), "control_character"))
                break
            if _is_foreign_script_char(ch):
                failures.append(FailureTrace("gate1_hygiene", ch, "foreign_script_leakage"))
                break
            if ch not in allowed:
                failures.append(FailureTrace("gate1_hygiene", ch, "non_dnafla_character"))
                break

        return normalized, failures

    # -- Gate 2: Pattern Deduction Engine (Strict < 10% Coinage) ------------

    def deduce_token(self, lang: str, token: str) -> Optional[Tuple[str, Tuple[str, ...]]]:
        """Attempt deterministic morphological pattern deduction from attested stems & affixes.

        Returns `(deduction_rule, morphemes)` if valid under the language's immutable
        `sebeni` stems and productive `.gram` affixes, otherwise `None`.
        """
        norm = unicodedata.normalize("NFC", normalize_homoglyphs(token)).strip().lower()
        if len(norm) < 3 or norm in _FOREIGN_STOPWORDS:
            return None

        spec = get_language_spec(lang)
        if any(ch not in spec.dnafla_chars for ch in norm):
            return None

        idx = self._backend.get_lexicon_index(lang)
        stems = idx.stems

        # 1. Hyphenated compounding or reduplication
        if "-" in norm:
            parts = [p for p in norm.split("-") if p]
            if len(parts) == 2 and all(len(p) >= 2 and p in stems for p in parts):
                if parts[0] == parts[1]:
                    return f"reduplication:{parts[0]}+{parts[1]}", (parts[0], parts[1])
                return f"compound:{parts[0]}+{parts[1]}", (parts[0], parts[1])
            return None

        # 2. Full reduplication of attested stem (e.g. stem + stem)
        if len(norm) >= 4 and len(norm) % 2 == 0:
            half = len(norm) // 2
            if norm[:half] == norm[half:] and norm[:half] in stems:
                return f"reduplication:{norm[:half]}+{norm[half:]}", (norm[:half], norm[half:])

        # 3. Productive suffixation: attested stem (len >= 2) + attested .gram suffix
        for sfx in idx.suffixes:
            if len(norm) > len(sfx) + 1 and norm.endswith(sfx):
                stem = norm[: -len(sfx)]
                if len(stem) >= 2 and stem in stems:
                    return f"suffix:{stem}+{sfx}", (stem, sfx)

        # 4. Direct two-stem compounding: stem1 (len >= 2) + stem2 (len >= 2)
        if len(norm) >= 4:
            for split_at in range(2, len(norm) - 1):
                left, right = norm[:split_at], norm[split_at:]
                if left in stems and right in stems:
                    return f"compound:{left}+{right}", (left, right)

        # 5. Productive prefixation: attested .gram prefix + attested stem (len >= 2)
        for pfx in idx.prefixes:
            if len(norm) > len(pfx) + 1 and norm.startswith(pfx):
                stem = norm[len(pfx) :]
                if len(stem) >= 2 and stem in stems:
                    return f"prefix:{pfx}+{stem}", (pfx, stem)

        return None

    def _lexicon_hints(self, lang: str, token: str, limit: int = 4) -> Tuple[str, ...]:
        verified = self.get_verified_attested_stems(lang)
        idx = self._backend.get_lexicon_index(lang)
        base_pool = verified if verified else idx.sorted_stems
        if not base_pool:
            return ()

        key = unicodedata.normalize("NFC", normalize_homoglyphs(token or "")).lower().strip()
        bucket = [s for s in base_pool if s and key and s[0] == key[0]]
        search_pool = bucket if len(bucket) >= limit else list(base_pool)
        matches = list(difflib.get_close_matches(key, search_pool, n=limit, cutoff=0.48))

        if len(matches) < limit:
            # Deterministically pad with length-matched verified stems so hints are never empty
            target_len = max(3, min(10, len(key)))
            near_len = [s for s in base_pool if abs(len(s) - target_len) <= 2] or list(base_pool)
            digest = int(hashlib.sha256(f"{lang}:{key}".encode("utf-8")).hexdigest()[:8], 16)
            for step in range(len(near_len)):
                cand = near_len[(digest + step * 7) % len(near_len)]
                if cand not in matches:
                    matches.append(cand)
                if len(matches) >= limit:
                    break

        return tuple(matches[:limit])

    def apply_hint_substitution(
        self,
        lang: str,
        sentence: str,
        audit: SentenceAuditResult,
    ) -> Optional[str]:
        """Deterministically replace remaining REJECTED tokens with verified attested hints."""
        if audit.admitted or audit.rejected_count == 0 or not audit.tokens:
            return None
        used_in_sent: Set[str] = {
            t.normalized.lower()
            for t in audit.tokens
            if t.classification in ("ATTESTED", "DEDUCED", "PROPER")
        }
        rebuilt: List[str] = []
        for tok in audit.tokens:
            if tok.classification != "REJECTED":
                rebuilt.append(tok.normalized)
                continue
            hints = self._lexicon_hints(lang, tok.normalized, limit=5)
            if not hints:
                return None
            chosen = next((h for h in hints if h.lower() not in used_in_sent), hints[0])
            used_in_sent.add(chosen.lower())
            rebuilt.append(chosen)

        # Re-attach clean terminal punctuation without leading spaces before punctuation
        out_tokens: List[str] = []
        for piece in rebuilt:
            if out_tokens and all(ch in _PUNCT_CHARS for ch in piece):
                out_tokens[-1] = out_tokens[-1] + piece
            else:
                out_tokens.append(piece)
        joined = " ".join(out_tokens).strip()
        if joined and joined[-1] not in ".!?":
            joined += "."
        return joined

    # -- Gate 3: Continuity, Anti-Loop Repetition & Confusable-Peer Guard ---

    def _check_peer_drift(
        self, lang: str, content_tokens: Sequence[str]
    ) -> Tuple[Optional[str], float]:
        if len(content_tokens) < 3:
            return None, 0.0
        target_stems = self._backend.get_lexicon_index(lang).stems
        norm_tokens = [t.lower() for t in content_tokens]
        target_hits = sum(1 for t in norm_tokens if t in target_stems)
        target_rate = target_hits / len(norm_tokens)

        best_peer: Optional[str] = None
        best_margin = 0.0
        for peer in CONFUSABLE_PEERS.get(lang, ()):
            peer_stems = self._backend.get_lexicon_index(peer).stems
            peer_hits = sum(1 for t in norm_tokens if t in peer_stems)
            peer_excl = sum(1 for t in norm_tokens if t in peer_stems and t not in target_stems)
            peer_rate = peer_hits / len(norm_tokens)
            margin = peer_rate - target_rate
            if peer_excl >= 2 and margin >= 0.15 and margin > best_margin:
                best_peer = peer
                best_margin = round(margin, 4)
        return best_peer, best_margin

    # -- Gate 4/5: Formal Repair Delta Telemetry ----------------------------

    def compute_repair_delta(
        self, lang: str, draft_text: str, admitted_text: str
    ) -> RepairDeltaTelemetry:
        """Compute MER, MCS, UWEC, Phi, and token edit distance from draft 0 -> admitted."""
        draft_norm = unicodedata.normalize("NFC", normalize_homoglyphs(draft_text or "")).strip()
        admit_norm = unicodedata.normalize("NFC", normalize_homoglyphs(admitted_text or "")).strip()

        draft_sents = self._backend.load_sentences(lang, draft_norm) if draft_norm else []
        admit_sents = self._backend.load_sentences(lang, admit_norm) if admit_norm else []
        scorer = self._backend.scorer

        if draft_sents and admit_sents:
            d_sent = draft_sents[0]
            a_sent = admit_sents[0]
            mer_val = float(scorer.mer_sentence(a_sent, d_sent, agg="micro"))
            if mer_val == float("inf"):
                mer_val = 1.0
            if len(d_sent.tokens) == len(a_sent.tokens):
                mcs_val = float(scorer.mcs(d_sent, a_sent))
            elif a_sent.tokens or d_sent.tokens:
                matches = sum(
                    1
                    for pt, rt in zip(d_sent.tokens, a_sent.tokens)
                    if str(pt.stage) == str(rt.stage)
                )
                mcs_val = matches / max(len(d_sent.tokens), len(a_sent.tokens))
            else:
                mcs_val = 0.0
            phi_draft = float(scorer.phi(d_sent))
            phi_admitted = float(scorer.phi(a_sent))

            d_n = max(1, len(d_sent.tokens))
            a_n = max(1, len(a_sent.tokens))
            uwec_draft = float(
                scorer.uncertainty_weighted_cost_error_sentence(
                    d_sent, [1.0 / d_n] * len(d_sent.tokens), [1.0 / d_n] * len(d_sent.tokens)
                )
            ) if d_sent.tokens else 1.0
            uwec_admitted = float(
                scorer.uncertainty_weighted_cost_error_sentence(
                    a_sent, [1.0 / a_n] * len(a_sent.tokens), [1.0 / a_n] * len(a_sent.tokens)
                )
            ) if a_sent.tokens else 0.0
        else:
            mer_val, mcs_val = 1.0, 0.0
            phi_draft, phi_admitted = 0.0, 0.0
            uwec_draft, uwec_admitted = 1.0, 0.0

        edit_dist = _token_levenshtein(
            _WORD_RE.findall(draft_norm.lower()),
            _WORD_RE.findall(admit_norm.lower()),
        )
        return RepairDeltaTelemetry(
            mer=round(mer_val, 4),
            mcs=round(mcs_val, 4),
            uwec_draft=round(uwec_draft, 4),
            uwec_admitted=round(uwec_admitted, 4),
            uwec_delta=round(uwec_admitted - uwec_draft, 4),
            phi_draft=round(phi_draft, 4),
            phi_admitted=round(phi_admitted, 4),
            edit_distance=edit_dist,
        )

    # -- Main Sentence Verification Entry Point -----------------------------

    def verify_sentence(
        self,
        lang: str,
        sentence: str,
        *,
        prev_sentences: Sequence[str] = (),
        chapter_anchors: Sequence[str] = (),
        book_budget: Optional[BookTokenBudget] = None,
        min_continuity_overlap: float = 0.0,
        draft0_text: Optional[str] = None,
    ) -> SentenceAuditResult:
        """Run Gates 1-5 on a single candidate sentence."""
        normalized, gate1_failures = self.check_gate1_hygiene(lang, sentence)
        byte_tel = compute_byte_efficiency(normalized)
        if gate1_failures:
            return SentenceAuditResult(
                lang=lang,
                original_text=sentence,
                normalized_text=normalized,
                admitted=False,
                attested_count=0,
                deduced_count=0,
                proper_count=0,
                rejected_count=1,
                content_token_count=0,
                attested_ratio=0.0,
                deduced_ratio=0.0,
                proper_ratio=0.0,
                morpheme_density=0.0,
                continuity_overlap=0.0,
                max_repetition_sim=0.0,
                peer_drift_lang=None,
                peer_drift_margin=0.0,
                tokens=(),
                failures=tuple(gate1_failures),
                byte_telemetry=byte_tel,
            )

        raw_tokens = self._backend.extract_tokens(lang, normalized)
        audits: List[TokenAudit] = []
        failures: List[FailureTrace] = []
        attested_count = 0
        deduced_count = 0
        proper_count = 0
        rejected_count = 0
        morpheme_total = 0
        lemmas: List[str] = []
        content_surfaces: List[str] = []

        for tok in raw_tokens:
            surface = str(tok.get("token") or "").strip()
            if not surface:
                continue
            norm_tok = unicodedata.normalize("NFC", normalize_homoglyphs(surface))
            if all(ch in _DIGIT_CHARS or ch in _PUNCT_CHARS for ch in norm_tok):
                audits.append(TokenAudit(surface, norm_tok, "PUNCT_NUM", "num", (norm_tok,), norm_tok.lower()))
                continue

            # Check locked Story-Bible [PROPER] whitelist first
            if is_whitelisted_proper_noun(norm_tok):
                proper_count += 1
                lemmas.append(norm_tok.lower())
                audits.append(
                    TokenAudit(surface, norm_tok, "PROPER", "proper", (norm_tok,), norm_tok.lower())
                )
                continue

            stage = str(tok.get("stage", "-1"))
            analyses = tok.get("analyses") or []
            valid_analyses = [a for a in analyses if _is_strict_parsed_analysis(a)]
            is_strict = stage != "-1" and (stage == "tokenizer" or bool(valid_analyses))

            if is_strict:
                attested_count += 1
                best_morphs = (
                    tuple(_extract_morpheme_forms(valid_analyses[0]))
                    if valid_analyses
                    else (norm_tok,)
                )
                morpheme_total += max(1, len(best_morphs))
                lemma = best_morphs[0].lower() if best_morphs else norm_tok.lower()
                lemmas.append(lemma)
                content_surfaces.append(norm_tok)
                audits.append(
                    TokenAudit(surface, norm_tok, "ATTESTED", stage, best_morphs, lemma)
                )
                continue

            # Attempt deterministic Pattern Deduction Engine
            deduced = self.deduce_token(lang, norm_tok)
            if deduced is not None:
                rule, morphs = deduced
                deduced_count += 1
                morpheme_total += len(morphs)
                lemmas.append(morphs[0].lower())
                content_surfaces.append(norm_tok)
                audits.append(
                    TokenAudit(
                        surface=surface,
                        normalized=norm_tok,
                        classification="DEDUCED",
                        stage="deduced",
                        morphemes=morphs,
                        lemma=morphs[0].lower(),
                        deduction_rule=rule,
                    )
                )
                continue

            # Ungrounded token -> hard rejection (0% hallucinations)
            rejected_count += 1
            hints = self._lexicon_hints(lang, norm_tok)
            audits.append(
                TokenAudit(
                    surface=surface,
                    normalized=norm_tok,
                    classification="REJECTED",
                    stage="-1",
                    morphemes=(norm_tok,),
                    lemma=norm_tok.lower(),
                    reason="ungrounded_token",
                )
            )
            failures.append(
                FailureTrace(
                    gate="gate2_dabax",
                    token=surface,
                    reason="ungrounded_token",
                    lexicon_hints=hints,
                )
            )

        content_total = attested_count + deduced_count + rejected_count
        total_words = content_total + proper_count
        attested_ratio = round(attested_count / content_total, 4) if content_total > 0 else 0.0
        deduced_ratio = round(deduced_count / content_total, 4) if content_total > 0 else 0.0
        proper_ratio = round(proper_count / total_words, 4) if total_words > 0 else 0.0
        morpheme_density = round(morpheme_total / max(1, attested_count + deduced_count), 4)

        if content_total == 0:
            failures.append(FailureTrace("gate2_dabax", normalized[:40], "no_content_tokens"))
        elif rejected_count == 0:
            if deduced_ratio >= MAX_DEDUCED_RATIO or attested_ratio < MIN_ATTESTED_RATIO:
                failures.append(
                    FailureTrace(
                        gate="gate2_deduced_cap",
                        token=",".join(t.surface for t in audits if t.classification == "DEDUCED"),
                        reason=(
                            f"sentence_deduced_ratio={deduced_ratio:.4f} exceeds "
                            f"strict ceiling <{MAX_DEDUCED_RATIO:.2f}"
                        ),
                    )
                )
            elif book_budget is not None and not book_budget.can_admit(attested_count, deduced_count):
                failures.append(
                    FailureTrace(
                        gate="gate2_deduced_cap",
                        token=",".join(t.surface for t in audits if t.classification == "DEDUCED"),
                        reason=(
                            f"cumulative_book_deduced_ratio exceeds strict ceiling <{MAX_DEDUCED_RATIO:.2f}"
                        ),
                    )
                )

        # Gate 3: Anti-loop repetition ceiling (k=3 window), continuity, and confusable-peer drift
        window = list(prev_sentences[-CONTINUITY_WINDOW_K:])
        cand_trigrams = _char_trigrams(normalized)
        cand_words = set(_WORD_RE.findall(normalized.lower()))
        max_rep_sim = 0.0
        for prev in window:
            prev_norm = unicodedata.normalize("NFC", normalize_homoglyphs(prev or ""))
            sim = max(
                _jaccard(cand_trigrams, _char_trigrams(prev_norm)),
                _jaccard(cand_words, set(_WORD_RE.findall(prev_norm.lower()))),
            )
            if sim > max_rep_sim:
                max_rep_sim = sim
        max_rep_sim = round(max_rep_sim, 4)
        if window and max_rep_sim > MAX_REPETITION_SIMILARITY:
            failures.append(
                FailureTrace(
                    gate="gate3_repetition",
                    token=normalized[:48],
                    reason=f"repetition_similarity={max_rep_sim:.4f} > {MAX_REPETITION_SIMILARITY:.2f}",
                )
            )

        context_lemmas: Set[str] = set()
        for prev in window:
            context_lemmas.update(_WORD_RE.findall(normalize_homoglyphs(prev or "").lower()))
        for anchor in chapter_anchors:
            context_lemmas.update(_WORD_RE.findall(normalize_homoglyphs(anchor or "").lower()))
        cand_lemma_set = set(lemmas) | cand_words
        continuity_overlap = (
            round(len(cand_lemma_set & context_lemmas) / max(1, len(cand_lemma_set)), 4)
            if context_lemmas
            else 0.0
        )
        if window and min_continuity_overlap > 0.0 and continuity_overlap < min_continuity_overlap:
            failures.append(
                FailureTrace(
                    gate="gate3_continuity",
                    token=normalized[:48],
                    reason=(
                        f"continuity_overlap={continuity_overlap:.4f} < {min_continuity_overlap:.2f}"
                    ),
                )
            )

        peer_lang, peer_margin = self._check_peer_drift(lang, content_surfaces)
        if peer_lang is not None:
            failures.append(
                FailureTrace(
                    gate="gate3_peer_drift",
                    token=peer_lang,
                    reason=f"confusable_peer_drift:{lang}->{peer_lang} (margin=+{peer_margin:.3f})",
                )
            )

        repair_tel = (
            self.compute_repair_delta(lang, draft0_text, normalized)
            if draft0_text is not None
            else None
        )

        return SentenceAuditResult(
            lang=lang,
            original_text=sentence,
            normalized_text=normalized,
            admitted=len(failures) == 0,
            attested_count=attested_count,
            deduced_count=deduced_count,
            proper_count=proper_count,
            rejected_count=rejected_count,
            content_token_count=content_total,
            attested_ratio=attested_ratio,
            deduced_ratio=deduced_ratio,
            proper_ratio=proper_ratio,
            morpheme_density=morpheme_density,
            continuity_overlap=continuity_overlap,
            max_repetition_sim=max_rep_sim,
            peer_drift_lang=peer_lang,
            peer_drift_margin=peer_margin,
            tokens=tuple(audits),
            failures=tuple(failures),
            byte_telemetry=compute_byte_efficiency(normalized, word_count=max(1, total_words)),
            repair_telemetry=repair_tel,
            lemmas=tuple(dict.fromkeys(lemmas)),
        )

    # -- Page Verification & Gate 6 SHA-256 Chain ---------------------------

    def verify_page(
        self,
        lang: str,
        chapter: int,
        page_num: int,
        sentences: Sequence[str],
        *,
        prev_hash: str = GENESIS_HASH,
        prior_page_tail: Sequence[str] = (),
        chapter_anchors: Sequence[str] = (),
        book_budget: Optional[BookTokenBudget] = None,
        min_continuity_overlap: float = 0.0,
    ) -> PageAuditResult:
        """Verify all sentences of a page and compute Gate 6 SHA-256 page hash."""
        history: List[str] = list(prior_page_tail[-CONTINUITY_WINDOW_K:])
        results: List[SentenceAuditResult] = []
        page_failures: List[FailureTrace] = []

        total_attested = 0
        total_deduced = 0
        total_proper = 0
        total_rejected = 0

        for sent in sentences:
            res = self.verify_sentence(
                lang,
                sent,
                prev_sentences=history,
                chapter_anchors=chapter_anchors,
                min_continuity_overlap=min_continuity_overlap,
            )
            results.append(res)
            total_attested += res.attested_count
            total_deduced += res.deduced_count
            total_proper += res.proper_count
            total_rejected += res.rejected_count
            if res.admitted:
                history.append(res.normalized_text)
            else:
                page_failures.extend(res.failures)

        content_total = total_attested + total_deduced + total_rejected
        word_count = content_total + total_proper
        attested_ratio = round(total_attested / content_total, 4) if content_total > 0 else 0.0
        deduced_ratio = round(total_deduced / content_total, 4) if content_total > 0 else 0.0
        proper_ratio = round(total_proper / word_count, 4) if word_count > 0 else 0.0

        if content_total == 0:
            page_failures.append(FailureTrace("gate2_dabax", "", "empty_page"))
        elif total_rejected == 0:
            if deduced_ratio >= MAX_DEDUCED_RATIO or attested_ratio < MIN_ATTESTED_RATIO:
                page_failures.append(
                    FailureTrace(
                        gate="gate2_deduced_cap",
                        token=f"page_{page_num}",
                        reason=f"page_deduced_ratio={deduced_ratio:.4f} >= {MAX_DEDUCED_RATIO:.2f}",
                    )
                )
            elif book_budget is not None and not book_budget.can_admit(total_attested, total_deduced):
                page_failures.append(
                    FailureTrace(
                        gate="gate2_deduced_cap",
                        token=f"page_{page_num}",
                        reason="cumulative_book_deduced_ratio >= 0.10",
                    )
                )

        page_text = " ".join(r.normalized_text for r in results if r.normalized_text)
        page_hash = compute_page_hash(prev_hash, lang, chapter, page_num, page_text)
        admitted = len(page_failures) == 0 and all(r.admitted for r in results)

        if admitted and book_budget is not None:
            book_budget.record(total_attested, total_deduced, total_proper)

        return PageAuditResult(
            lang=lang,
            chapter=chapter,
            page_num=page_num,
            admitted=admitted,
            text=page_text,
            prev_hash=prev_hash,
            page_hash=page_hash,
            sentence_results=tuple(results),
            attested_ratio=attested_ratio,
            deduced_ratio=deduced_ratio,
            proper_ratio=proper_ratio,
            word_count=word_count,
            byte_telemetry=compute_byte_efficiency(page_text, word_count=max(1, word_count)),
            failures=tuple(page_failures),
        )
