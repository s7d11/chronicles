"""Fast in-memory reversed UTF-8 byte trie for Bolmo suffix embedding utilization."""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

_BYTE_HEX_RE = re.compile(r"^<0x([0-9A-Fa-f]{2})>$")
_SENTENCEPIECE_SPACE = "\u2581"


def _build_gpt2_unicode_to_byte() -> Dict[str, int]:
    """Invert OpenAI/HuggingFace ByteLevel bytes_to_unicode() bijection."""
    bs = (
        list(range(ord("!"), ord("~") + 1))
        + list(range(ord("¡"), ord("¬") + 1))
        + list(range(ord("®"), ord("ÿ") + 1))
    )
    cs = list(bs)
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {chr(c): b for b, c in zip(bs, cs)}


UNICODE_TO_BYTE: Dict[str, int] = _build_gpt2_unicode_to_byte()
BYTE_TO_UNICODE: Dict[int, str] = {b: c for c, b in UNICODE_TO_BYTE.items()}


def discover_cached_tokenizer_json(
    repo_id: str,
    *,
    hub_dir: Optional[Path] = None,
) -> Optional[Path]:
    """Locate cached HuggingFace tokenizer.json for repo_id under ~/.cache/huggingface/hub/."""
    base = hub_dir or (Path.home() / ".cache" / "huggingface" / "hub")
    model_dir = base / f"models--{repo_id.replace('/', '--')}"
    snaps_dir = model_dir / "snapshots"
    if not snaps_dir.is_dir():
        return None

    ref_main = model_dir / "refs" / "main"
    if ref_main.is_file():
        rev = ref_main.read_text(encoding="utf-8", errors="ignore").strip()
        cand = snaps_dir / rev / "tokenizer.json"
        if cand.is_file():
            return cand

    candidates = sorted(
        snaps_dir.glob("*/tokenizer.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


def discover_locked_tokenizers(
    *,
    hub_dir: Optional[Path] = None,
) -> Dict[str, Path]:
    """Discover cached tokenizer.json paths for the 5 locked Edition 5 models."""
    repo_candidates: Dict[str, Tuple[str, ...]] = {
        "dolma2": ("allenai/dolma2-tokenizer",),
        "gemma_4": ("google/gemma-4-31b-it", "mlsftwrs/sebeni-gemma-4-e2b-grpo-50"),
        "glm_5_3_flash": ("zai-org/GLM-5.3-Flash",),
        "qwen3_8_27b": ("Qwen/Qwen3.8-27B",),
        "nemotron_3_ultra": ("nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16",),
    }
    found: Dict[str, Path] = {}
    for key, repos in repo_candidates.items():
        for repo_id in repos:
            p = discover_cached_tokenizer_json(repo_id, hub_dir=hub_dir)
            if p is not None:
                found[key] = p
                break
    return found


def _has_bytelevel_stage(cfg: Dict[str, Any]) -> bool:
    """Detect whether tokenizer.json uses GPT-2 ByteLevel encoding."""
    for section in (cfg.get("decoder"), cfg.get("pre_tokenizer")):
        if not isinstance(section, dict):
            continue
        if section.get("type") == "ByteLevel":
            return True
        for key in ("decoders", "pretokenizers"):
            sub = section.get(key)
            if isinstance(sub, list):
                for item in sub:
                    if isinstance(item, dict) and item.get("type") == "ByteLevel":
                        return True
    return False


def token_str_to_utf8_bytes(
    token_str: str,
    *,
    is_byte_level: bool,
) -> Optional[bytes]:
    """Decode a tokenizer vocabulary entry string into its raw UTF-8 byte sequence."""
    if not token_str:
        return None
    if is_byte_level:
        if all(ch in UNICODE_TO_BYTE for ch in token_str):
            return bytes(UNICODE_TO_BYTE[ch] for ch in token_str)
        return token_str.encode("utf-8")

    m = _BYTE_HEX_RE.match(token_str)
    if m:
        return bytes([int(m.group(1), 16)])

    if token_str in {"<unk>", "<s>", "</s>", "<pad>", "<bos>", "<eos>"}:
        return None
    if token_str.startswith("<unused") and token_str.endswith(">"):
        return None
    if token_str.startswith("[multimodal") and token_str.endswith("]"):
        return None

    return token_str.replace(_SENTENCEPIECE_SPACE, " ").encode("utf-8")


def extract_vocab_byte_entries(
    tokenizer_json_path: Path,
) -> Tuple[int, bool, List[Tuple[bytes, int]]]:
    """Parse tokenizer.json into (total_vocab_size, is_byte_level, [(raw_bytes, token_id)])."""
    cfg = json.loads(tokenizer_json_path.read_text(encoding="utf-8"))
    is_byte_level = _has_bytelevel_stage(cfg)

    special_ids: Set[int] = set()
    added_non_special: List[Tuple[str, int]] = []
    for entry in cfg.get("added_tokens") or []:
        if not isinstance(entry, dict):
            continue
        tid = entry.get("id")
        content = entry.get("content")
        if not isinstance(tid, int) or not isinstance(content, str):
            continue
        if entry.get("special", False):
            special_ids.add(tid)
        else:
            added_non_special.append((content, tid))

    model_vocab: Dict[str, int] = (cfg.get("model") or {}).get("vocab") or {}
    all_ids: Set[int] = set(model_vocab.values()) | special_ids | {tid for _, tid in added_non_special}
    vocab_size = max(len(all_ids), (max(all_ids) + 1) if all_ids else 0)

    entries: List[Tuple[bytes, int]] = []
    seen_ids: Set[int] = set()
    for tok_str, tid in model_vocab.items():
        if tid in special_ids or tid in seen_ids:
            continue
        raw = token_str_to_utf8_bytes(tok_str, is_byte_level=is_byte_level)
        if raw:
            entries.append((raw, tid))
            seen_ids.add(tid)

    for tok_str, tid in added_non_special:
        if tid in special_ids or tid in seen_ids:
            continue
        raw = token_str_to_utf8_bytes(tok_str, is_byte_level=is_byte_level)
        if raw:
            entries.append((raw, tid))
            seen_ids.add(tid)

    return vocab_size, is_byte_level, entries


@dataclass
class TrieEvalResult:
    """Summary statistics from walking a ReversedByteTrie over UTF-8 byte streams."""

    total_bytes: int
    vocab_size: int
    usable_byte_entries: int
    matched_unique_ids: int
    active_vocab_utilization_pct: float
    dead_weight_pct: float
    mean_longest_match_bytes: float
    one_byte_fallback_count: int
    one_byte_fallback_rate: float
    multi_byte_match_rate: float
    match_length_hist: Dict[str, int]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ReversedByteTrie:
    """In-memory reversed UTF-8 byte trie for Bolmo longest-suffix vocab lookup."""

    def __init__(
        self,
        vocab_size: int,
        entries: Iterable[Tuple[bytes, int]],
        *,
        is_byte_level: bool = True,
    ) -> None:
        self.vocab_size = int(vocab_size)
        self.is_byte_level = is_byte_level
        self.root: Dict[int, Any] = {}
        self.usable_byte_entries = 0

        for raw, tid in entries:
            if not raw:
                continue
            node = self.root
            for b in reversed(raw):
                nxt = node.get(b)
                if nxt is None:
                    nxt = {}
                    node[b] = nxt
                node = nxt
            if -1 not in node:
                node[-1] = tid
                self.usable_byte_entries += 1

    @classmethod
    def from_tokenizer_json(cls, path: Path) -> "ReversedByteTrie":
        vocab_size, is_byte_level, entries = extract_vocab_byte_entries(path)
        return cls(vocab_size=vocab_size, entries=entries, is_byte_level=is_byte_level)

    def match_at(self, data: bytes, pos: int) -> Tuple[int, Optional[int]]:
        """Walk backwards from byte index pos; return (match_len_bytes, matched_token_id_or_None)."""
        node = self.root
        best_len = 0
        best_id: Optional[int] = None
        j = pos
        while j >= 0:
            nxt = node.get(data[j])
            if nxt is None:
                break
            node = nxt
            tid = node.get(-1)
            if tid is not None:
                best_len = pos - j + 1
                best_id = tid
            j -= 1
        if best_len == 0:
            return 1, None
        return best_len, best_id

    def match_lengths_for_bytes(self, data: bytes) -> Tuple[List[int], Set[int]]:
        """Return per-byte longest-suffix match length and the set of matched token IDs."""
        lengths: List[int] = []
        matched: Set[int] = set()
        root = self.root
        n = len(data)
        for pos in range(n):
            node = root
            best_len = 0
            best_id: Optional[int] = None
            j = pos
            while j >= 0:
                nxt = node.get(data[j])
                if nxt is None:
                    break
                node = nxt
                tid = node.get(-1)
                if tid is not None:
                    best_len = pos - j + 1
                    best_id = tid
                j -= 1
            if best_len == 0:
                lengths.append(1)
            else:
                lengths.append(best_len)
                if best_id is not None:
                    matched.add(best_id)
        return lengths, matched

    def analyze_texts(
        self,
        texts: Sequence[str],
    ) -> Tuple[TrieEvalResult, Set[int]]:
        """Run backward suffix walk over UTF-8 encoded texts; return (metrics, matched_id_set)."""
        total_bytes = 0
        total_len_sum = 0
        one_byte_count = 0
        len_hist: Counter[str] = Counter()
        matched_ids: Set[int] = set()

        for txt in texts:
            data = txt.encode("utf-8")
            total_bytes += len(data)
            lengths, ids = self.match_lengths_for_bytes(data)
            matched_ids.update(ids)
            for l in lengths:
                total_len_sum += l
                if l <= 1:
                    one_byte_count += 1
                    len_hist["1"] += 1
                elif l >= 6:
                    len_hist["6+"] += 1
                else:
                    len_hist[str(l)] += 1

        denom = max(1, total_bytes)
        v_denom = max(1, self.vocab_size)
        n_matched = len(matched_ids)
        active_pct = round(100.0 * n_matched / v_denom, 4)
        dead_pct = round(100.0 - active_pct, 4)
        fallback_rate = round(one_byte_count / denom, 6)
        hist_ordered = {k: int(len_hist.get(k, 0)) for k in ("1", "2", "3", "4", "5", "6+")}

        return (
            TrieEvalResult(
                total_bytes=total_bytes,
                vocab_size=self.vocab_size,
                usable_byte_entries=self.usable_byte_entries,
                matched_unique_ids=n_matched,
                active_vocab_utilization_pct=active_pct,
                dead_weight_pct=dead_pct,
                mean_longest_match_bytes=round(total_len_sum / denom, 4),
                one_byte_fallback_count=one_byte_count,
                one_byte_fallback_rate=fallback_rate,
                multi_byte_match_rate=round(1.0 - fallback_rate, 6),
                match_length_hist=hist_ordered,
            ),
            matched_ids,
        )
