"""CPU-only 4-regime tokenization, patching, DabaX morpheme alignment, and verdict engine."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from beni.core.compute.metrics import MorphologyScorer
from beni.core.morphotactic.dabax import DabaX
from beni.utils.normalize import normalize_homoglyphs
from tokenizers import Tokenizer

from bench.dataset import _batch_dabax_parse, _has_diacritic
from bolmo_sim import DATASET_LANGS, LANG_SPECS, LOCKED_MODEL_BY_KEY
from bolmo_sim.trie import (
    ReversedByteTrie,
    _has_bytelevel_stage,
    discover_locked_tokenizers,
    token_str_to_utf8_bytes,
)
from bolmo_sim.vocab import encode_bytes

_WORD_RE = re.compile(r"[^\s.,;:!?\"'()\[\]{}<>]+")


@dataclass
class LoadedTokenizer:
    """Loaded Rust fast tokenizer paired with its byte-decoding mode and optional trie."""

    key: str
    path: Path
    tokenizer: Tokenizer
    is_byte_level: bool
    vocab_size: int
    trie: Optional[ReversedByteTrie] = None
    _tid_meta: Dict[int, Tuple[str, int, bool]] = field(default_factory=dict, repr=False)

    def token_meta(self, tid: int) -> Tuple[str, int, bool]:
        """Cached (token_str, utf8_byte_len, shattered_utf8) for token ID."""
        cached = self._tid_meta.get(tid)
        if cached is not None:
            return cached
        t_str = self.tokenizer.id_to_token(tid) or ""
        raw = token_str_to_utf8_bytes(t_str, is_byte_level=self.is_byte_level) or b""
        blen = len(raw)
        shattered = False
        if raw:
            try:
                raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError:
                shattered = True
        meta = (t_str, blen, shattered)
        self._tid_meta[tid] = meta
        return meta


def load_locked_tokenizers(
    *,
    hub_dir: Optional[Path] = None,
    build_tries: bool = True,
    trie_keys: Optional[Set[str]] = None,
) -> Dict[str, LoadedTokenizer]:
    """Load cached HF tokenizer.json files for the 5 locked models (zero model weights)."""
    paths = discover_locked_tokenizers(hub_dir=hub_dir)
    loaded: Dict[str, LoadedTokenizer] = {}
    for key, path in paths.items():
        cfg = json.loads(path.read_text(encoding="utf-8"))
        is_bl = _has_bytelevel_stage(cfg)
        tok = Tokenizer.from_file(str(path))
        want_trie = build_tries and (trie_keys is None or key in trie_keys)
        trie = ReversedByteTrie.from_tokenizer_json(path) if want_trie else None
        v_size = trie.vocab_size if trie is not None else tok.get_vocab_size(with_added_tokens=True)
        loaded[key] = LoadedTokenizer(
            key=key,
            path=path,
            tokenizer=tok,
            is_byte_level=is_bl,
            vocab_size=v_size,
            trie=trie,
        )
    return loaded


def _spans_from_encoding(ltok: LoadedTokenizer, enc: Any) -> Tuple[List[Dict[str, Any]], int, int]:
    spans: List[Dict[str, Any]] = []
    cursor = 0
    shatter_count = 0
    for tid in enc.ids:
        t_str, blen, shattered = ltok.token_meta(int(tid))
        if shattered:
            shatter_count += 1
        end = cursor + blen
        spans.append(
            {
                "id": int(tid),
                "token": t_str,
                "byte_start": cursor,
                "byte_end": end,
                "byte_len": blen,
                "shattered": shattered,
            }
        )
        cursor = end
    return spans, cursor, shatter_count


def encode_with_byte_spans(
    ltok: LoadedTokenizer,
    text: str,
) -> Tuple[List[Dict[str, Any]], int, int]:
    """Encode text via Rust Tokenizer and recover per-token UTF-8 byte spans & shatter flags."""
    enc = ltok.tokenizer.encode(text, add_special_tokens=False)
    return _spans_from_encoding(ltok, enc)


def _utf8_valid_end_positions(data: bytes) -> Set[int]:
    """Return inclusive byte end indices of complete UTF-8 codepoints in data."""
    ends: Set[int] = set()
    i = 0
    n = len(data)
    while i < n:
        b = data[i]
        if b < 0x80:
            step = 1
        elif (b & 0xE0) == 0xC0:
            step = 2
        elif (b & 0xF0) == 0xE0:
            step = 3
        elif (b & 0xF8) == 0xF0:
            step = 4
        else:
            step = 1
        end = min(n - 1, i + step - 1)
        ends.add(end)
        i = end + 1
    return ends


def coarsen_patches(
    raw_bytes: bytes,
    stage1_end_offsets: Sequence[int],
    target_compression: float,
) -> List[Tuple[int, int]]:
    """Deterministically merge adjacent Stage-1 patches to hit target_compression (bytes/patch).

    Priority order:
      1. Heal mid-UTF-8-codepoint splits so every patch is valid UTF-8.
      2. Merge smallest adjacent intra-word pairs (no whitespace boundary inside).
      3. Merge smallest adjacent cross-word pairs (SuperBPE-style superwords) if needed.
    Returns list of [byte_start, byte_end_exclusive) tuples.
    """
    n = len(raw_bytes)
    if n == 0:
        return []

    ends = sorted({e for e in stage1_end_offsets if 0 <= e < n})
    if not ends or ends[-1] != n - 1:
        ends.append(n - 1)

    patches: List[Tuple[int, int]] = []
    start = 0
    for e in ends:
        end_excl = e + 1
        if end_excl > start:
            patches.append((start, end_excl))
            start = end_excl

    if len(patches) <= 1:
        return patches

    # Step 1: heal any mid-codepoint cuts so patches align with UTF-8 character boundaries
    valid_ends = _utf8_valid_end_positions(raw_bytes)
    healed: List[Tuple[int, int]] = []
    cur_start = patches[0][0]
    for s, e_excl in patches:
        if (e_excl - 1) in valid_ends or e_excl == n:
            healed.append((cur_start, e_excl))
            cur_start = e_excl
    if cur_start < n:
        if healed:
            healed[-1] = (healed[-1][0], n)
        else:
            healed.append((0, n))
    patches = healed

    target_p = max(1, int(round(n / max(1.0, target_compression))))
    ws_bytes = {ord(" "), ord("\t"), ord("\n"), ord("\r")}

    while len(patches) > target_p and len(patches) > 1:
        best_idx = -1
        best_score: Tuple[int, int, int] = (999, 10**9, 10**9)
        for j in range(len(patches) - 1):
            s0, e0 = patches[j]
            s1, e1 = patches[j + 1]
            # Prefer intra-word merges (boundary does not cross whitespace)
            boundary_is_ws = (raw_bytes[e0 - 1] in ws_bytes) or (raw_bytes[s1] in ws_bytes)
            cross_tier = 1 if boundary_is_ws else 0
            merged_len = e1 - s0
            score = (cross_tier, merged_len, j)
            if score < best_score:
                best_score = score
                best_idx = j
        if best_idx < 0:
            break
        s0, _ = patches[best_idx]
        _, e1 = patches[best_idx + 1]
        patches[best_idx : best_idx + 2] = [(s0, e1)]

    return patches


def _char_to_byte_offsets(text: str) -> List[int]:
    """Return byte offset array of length len(text)+1 where arr[i] is byte index of text[i]."""
    arr = [0]
    acc = 0
    for ch in text:
        acc += len(ch.encode("utf-8"))
        arr.append(acc)
    return arr


def dabax_morpheme_spans(text: str, sent: Any) -> Tuple[List[Dict[str, Any]], List[int]]:
    """Align DabaX sentence tokens & morphemes to exact UTF-8 byte spans and end offsets."""
    if not text:
        return [], []

    c2b = _char_to_byte_offsets(text)
    tokens = getattr(sent, "tokens", None) or []
    spans: List[Dict[str, Any]] = []
    morph_ends: List[int] = []

    char_cur = 0
    n_chars = len(text)
    norm_text = normalize_homoglyphs(text)

    for tok in tokens:
        surf = str(getattr(tok, "surface", "") or "")
        stage = str(getattr(tok, "stage", "-1"))
        try:
            morphs = [str(m) for m in tok.best_morphemes() if str(m).strip()]
        except Exception:
            morphs = []
        if not morphs and surf:
            morphs = [surf]

        if not surf:
            continue

        pos = text.find(surf, char_cur)
        if pos == -1:
            nsurf = normalize_homoglyphs(surf)
            pos = norm_text.find(nsurf, char_cur)
        if pos == -1:
            while char_cur < n_chars and text[char_cur].isspace():
                char_cur += 1
            pos = char_cur
            end_char = min(n_chars, pos + len(surf))
        else:
            end_char = pos + len(surf)

        b_start = c2b[pos]
        b_end = c2b[end_char]
        char_cur = end_char
        tok_bytes_len = max(0, b_end - b_start)

        if tok_bytes_len > 0:
            if len(morphs) <= 1:
                morph_ends.append(b_end - 1)
            else:
                m_lens = [max(1, len(m.encode("utf-8"))) for m in morphs]
                if sum(m_lens) == tok_bytes_len:
                    cur_b = b_start
                    for ml in m_lens:
                        cur_b += ml
                        morph_ends.append(cur_b - 1)
                else:
                    # Snap proportional splits to UTF-8 codepoint boundaries inside [b_start, b_end)
                    tok_raw = text[pos:end_char].encode("utf-8")
                    valid_rel = sorted(_utf8_valid_end_positions(tok_raw))
                    total_ml = max(1, sum(m_lens))
                    acc_ml = 0
                    prev_rel = -1
                    for idx, ml in enumerate(m_lens):
                        acc_ml += ml
                        if idx == len(m_lens) - 1:
                            rel_end = tok_bytes_len - 1
                        else:
                            target_rel = int(round(tok_bytes_len * (acc_ml / total_ml))) - 1
                            cands = [r for r in valid_rel if r > prev_rel and r < tok_bytes_len - 1]
                            rel_end = min(cands, key=lambda r: abs(r - target_rel)) if cands else prev_rel + 1
                            rel_end = min(rel_end, tok_bytes_len - 1)
                        if rel_end > prev_rel:
                            morph_ends.append(b_start + rel_end)
                            prev_rel = rel_end

        spans.append(
            {
                "surface": surf,
                "stage": stage,
                "morphemes": morphs,
                "byte_start": b_start,
                "byte_end": b_end,
            }
        )

    return spans, sorted(set(morph_ends))


def _dedup_weighted(words: Sequence[str], max_unique: int = 800) -> Tuple[List[str], Dict[str, int]]:
    freq: Dict[str, int] = {}
    order: List[str] = []
    for w in words:
        if w not in freq:
            if len(order) >= max_unique:
                continue
            order.append(w)
            freq[w] = 1
        else:
            freq[w] += 1
    return order, freq


def _compute_diacritic_penalty_subword(
    ltok: LoadedTokenizer,
    ascii_words: Sequence[str],
    diac_words: Sequence[str],
    *,
    max_unique: int = 800,
) -> Tuple[float, float, float]:
    u_a, f_a = _dedup_weighted(ascii_words, max_unique=max_unique)
    u_d, f_d = _dedup_weighted(diac_words, max_unique=max_unique)

    def _fert(words: Sequence[str], freq: Dict[str, int]) -> float:
        if not words:
            return 1.0
        encs = ltok.tokenizer.encode_batch(list(words), add_special_tokens=False)
        tot = sum(len(e.ids) * freq[w] for w, e in zip(words, encs))
        den = sum(freq[w] for w in words)
        return tot / max(1, den)

    af = _fert(u_a, f_a)
    df = _fert(u_d, f_d) if u_d else af
    pen = df / max(0.1, af)
    return round(af, 3), round(df, 3), round(pen, 3)


def _compute_diacritic_penalty_coarsened(
    dolma2_tok: LoadedTokenizer,
    ascii_words: Sequence[str],
    diac_words: Sequence[str],
    target_compression: float,
    *,
    max_unique: int = 800,
) -> Tuple[float, float, float]:
    u_a, f_a = _dedup_weighted(ascii_words, max_unique=max_unique)
    u_d, f_d = _dedup_weighted(diac_words, max_unique=max_unique)

    def _fert(words: Sequence[str], freq: Dict[str, int]) -> float:
        if not words:
            return 1.0
        encs = dolma2_tok.tokenizer.encode_batch(list(words), add_special_tokens=False)
        tot = 0
        den = 0
        for w, enc in zip(words, encs):
            cursor = 0
            ends: List[int] = []
            for tid in enc.ids:
                _, blen, _ = dolma2_tok.token_meta(int(tid))
                if blen > 0:
                    cursor += blen
                    ends.append(cursor - 1)
            patches = coarsen_patches(w.encode("utf-8"), ends, target_compression)
            tot += len(patches) * freq[w]
            den += freq[w]
        return tot / max(1, den)

    af = _fert(u_a, f_a)
    df = _fert(u_d, f_d) if u_d else af
    pen = df / max(0.1, af)
    return round(af, 3), round(df, 3), round(pen, 3)


def _boundary_prf(tp: int, fp: int, fn: int) -> Tuple[float, float, float]:
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    return round(prec, 4), round(rec, 4), round(f1, 4)


def evaluate_verdict(
    *,
    lang_code: str,
    is_ood: bool,
    strict_parse_pct: float,
    gemma4_subwords_per_word: float,
    gemma4_diac_penalty: float,
    max_peer_shatter_pct: float,
    stage2_c44_b_per_patch: float,
    stage2_c66_b_per_patch: float,
    stage2_c44_f1: float,
    stage2_c66_f1: float,
    stage2_c66_patches_per_morph: float,
    stage2_c66_o_p2_ratio: float,
) -> Dict[str, Any]:
    """Deterministic empirical Go / Conditional / No-Go verdict for Bolmo byteification."""
    drivers: List[str] = []
    if gemma4_subwords_per_word >= 2.2:
        drivers.append(f"Gemma-4 over-fragments ({gemma4_subwords_per_word:.2f} tok/w)")
    if max_peer_shatter_pct >= 1.0:
        drivers.append(f"Peer BPE UTF-8 shatter ({max_peer_shatter_pct:.2f}% \\ufffd)")
    if gemma4_diac_penalty >= 2.2:
        drivers.append(f"High subword diacritic tax ({gemma4_diac_penalty:.2f}x)")
    if stage2_c66_o_p2_ratio <= 0.35:
        drivers.append(f"Stage-2 C=6.6 cuts O(P^2) attention to {stage2_c66_o_p2_ratio:.2f}x")

    # No-Go: uncompelling compression gain and zero subword pain, or extreme low DabaX coverage with no fragmentation
    if (
        gemma4_subwords_per_word < 1.5
        and max_peer_shatter_pct < 0.2
        and gemma4_diac_penalty < 1.4
        and stage2_c44_b_per_patch < 3.0
    ):
        return {
            "status": "No-Go",
            "recommended_regime": "Subword Baseline",
            "rationale": "Low subword fragmentation and minimal diacritic tax make Stage-1/2 byteification redundant.",
            "score_drivers": drivers or ["Subword fertility already efficient"],
        }

    # Go: clear subword pain (fragmentation, shatter, or diacritic tax) AND strong Stage-2 compression
    # without severe cross-word morphological collapse or OOD unparsed fallback
    if (
        not is_ood
        and strict_parse_pct >= 35.0
        and (gemma4_subwords_per_word >= 2.0 or max_peer_shatter_pct >= 2.0 or gemma4_diac_penalty >= 2.1)
        and stage2_c66_o_p2_ratio <= 0.40
        and stage2_c66_patches_per_morph >= 0.70
    ):
        return {
            "status": "Go",
            "recommended_regime": "Bolmo Stage-2 (C=6.6 B/patch)",
            "rationale": (
                f"Subword inefficiency ({gemma4_subwords_per_word:.2f} tok/w, {max_peer_shatter_pct:.1f}% peer shatter) "
                f"is resolved with 0% shatter and {stage2_c66_o_p2_ratio:.2f}x O(P^2) cost at C=6.6 B/patch."
            ),
            "score_drivers": drivers,
        }

    # Conditional: either OOD / low strict parse, or Stage-2 C=6.6 over-merges short words (<0.70 patch/morph)
    # so C=4.4 morpheme-bounded patching is required
    cond_reasons: List[str] = []
    if is_ood or strict_parse_pct < 35.0:
        cond_reasons.append(
            f"OOD/low strict DabaX coverage ({strict_parse_pct:.1f}%) requires target-lexicon Stage-2 boundary supervision"
        )
    if stage2_c66_patches_per_morph < 0.70:
        cond_reasons.append(
            f"C=6.6 over-merges short words ({stage2_c66_patches_per_morph:.2f} patch/morph); cap at C=4.4 ({stage2_c44_f1:.3f} F1)"
        )
    if not cond_reasons:
        cond_reasons.append(
            f"Moderate subword fertility ({gemma4_subwords_per_word:.2f} tok/w); adopt Stage-2 C=4.4..6.6 with Pure-Byte head"
        )

    return {
        "status": "Conditional",
        "recommended_regime": "Bolmo Stage-2 (C=4.4 morpheme-capped)",
        "rationale": "; ".join(cond_reasons) + ".",
        "score_drivers": drivers + cond_reasons,
    }


def simulate_language(
    lang_code: str,
    texts: Sequence[str],
    tokenizers_map: Dict[str, LoadedTokenizer],
    *,
    runtime_dir: Optional[Path] = None,
    raw_corpus_stats: Optional[Dict[str, Any]] = None,
    n_nfc_nfd_sample: int = 100,
) -> Tuple[Dict[str, Any], Dict[str, Set[int]]]:
    """Run full 4-regime + reversed-trie simulation on one language's sentences."""
    if lang_code not in LANG_SPECS:
        raise KeyError(f"Unknown language code '{lang_code}'")
    spec = LANG_SPECS[lang_code]
    rt_dir = runtime_dir or Path("/tmp/chronicles_dabax_runtime")
    rt_dir.mkdir(parents=True, exist_ok=True)

    dx = DabaX(spec.dabax_baseline, runtime_dir=rt_dir, strict_parse=True, normalize_homoglyphs=True)
    scorer = MorphologyScorer()
    parsed_sents = _batch_dabax_parse(dx, texts, chunk_size=40)

    total_bytes = 0
    total_chars = 0
    total_words = 0
    total_morphemes = 0
    diac_words_cnt = 0
    strict_sum = 0.0
    ascii_words: List[str] = []
    diac_words: List[str] = []

    gold_ends_per_sent: List[Set[int]] = []
    sent_raw_bytes: List[bytes] = []

    for txt, sent in zip(texts, parsed_sents):
        rb = txt.encode("utf-8")
        sent_raw_bytes.append(rb)
        total_bytes += len(rb)
        total_chars += len(txt)
        words = _WORD_RE.findall(txt)
        total_words += len(words)
        for w in words:
            if _has_diacritic(w):
                diac_words_cnt += 1
                diac_words.append(w)
            else:
                ascii_words.append(w)

        if sent is not None and getattr(sent, "tokens", None):
            strict_sum += float(scorer.strict_parsed_rate(sent))
            _, m_ends = dabax_morpheme_spans(txt, sent)
            n_m = sum(max(1, len(tok.best_morphemes())) for tok in sent.tokens)
            total_morphemes += n_m
            gold_ends_per_sent.append(set(m_ends))
        else:
            gold_ends_per_sent.append(set())

    n_sents = max(1, len(texts))
    strict_parse_pct = round(100.0 * strict_sum / n_sents, 2)
    diac_word_pct = round(100.0 * diac_words_cnt / max(1, total_words), 2)

    # Reversed-trie analysis per tokenizer
    trie_per_lang: Dict[str, Any] = {}
    matched_ids_by_tok: Dict[str, Set[int]] = {}
    for tkey, ltok in tokenizers_map.items():
        if ltok.trie is not None:
            tres, mids = ltok.trie.analyze_texts(texts)
            trie_per_lang[tkey] = tres.to_dict()
            matched_ids_by_tok[tkey] = mids

    # 4-regime evaluation
    subword_keys = ("gemma_4", "glm_5_3_flash", "qwen3_8_27b", "nemotron_3_ultra", "dolma2")
    regime_stats: Dict[str, Dict[str, Any]] = {}

    # Accumulators for Stage-1 (dolma2 byte offsets) & Stage-2
    dolma2_ends_per_sent: List[List[int]] = []

    gemma4_toks_total = 1

    # First pass: subword tokenizers (plus dolma2 for Stage-1)
    text_list = list(texts)
    for tkey in subword_keys:
        if tkey not in tokenizers_map:
            continue
        ltok = tokenizers_map[tkey]
        tok_count = 0
        shatter_count = 0
        tp = fp = fn = 0
        per_sent_ends: List[List[int]] = []

        encs = ltok.tokenizer.encode_batch(text_list, add_special_tokens=False)
        for enc, gold_ends, rb in zip(encs, gold_ends_per_sent, sent_raw_bytes):
            n_rb = len(rb)
            cursor = 0
            ends_list: List[int] = []
            for tid in enc.ids:
                _, blen, shattered = ltok.token_meta(int(tid))
                if shattered:
                    shatter_count += 1
                cursor += blen
                if 0 < cursor <= n_rb:
                    ends_list.append(cursor - 1)
            tok_count += len(enc.ids)
            per_sent_ends.append(ends_list)
            pred_set = set(ends_list)
            tp += len(pred_set & gold_ends)
            fp += len(pred_set - gold_ends)
            fn += len(gold_ends - pred_set)

        if tkey == "dolma2":
            dolma2_ends_per_sent = per_sent_ends
        if tkey == "gemma_4":
            gemma4_toks_total = max(1, tok_count)

        prec, rec, f1 = _boundary_prf(tp, fp, fn)
        af, df, dpen = _compute_diacritic_penalty_subword(ltok, ascii_words, diac_words, max_unique=800)
        bpp = round(total_bytes / max(1, tok_count), 3)

        out_key = "bolmo_stage1" if tkey == "dolma2" else tkey
        label = (
            "Bolmo Stage-1 B_subword (Dolma2 offsets, 0% byte-head shatter)"
            if tkey == "dolma2"
            else LOCKED_MODEL_BY_KEY[tkey].display_name
        )
        # Note: Bolmo Stage-1 uses 520-ID byte stream (0% output shatter) even if parent subword cuts mid-UTF8;
        # record parent_subword_shatter_pct separately for transparency.
        eff_shatter = 0 if tkey == "dolma2" else shatter_count
        regime_stats[out_key] = {
            "label": label,
            "tokens": tok_count,
            "tokens_per_word": round(tok_count / max(1, total_words), 3),
            "tokens_per_morpheme": round(tok_count / max(1, total_morphemes), 3),
            "bytes_per_patch": bpp,
            "shatter_count": eff_shatter,
            "shatter_pct": round(100.0 * eff_shatter / max(1, tok_count), 3),
            "parent_subword_shatter_pct": round(100.0 * shatter_count / max(1, tok_count), 3),
            "ascii_fert": af,
            "diac_fert": df,
            "diacritic_penalty": dpen,
            "boundary_precision": prec,
            "boundary_recall": rec,
            "boundary_f1": f1,
            "effective_ctx_4096": int(round(4096 * bpp)),
            "effective_ctx_65536": int(round(65536 * bpp)),
            "o_p2_ratio_vs_gemma4": 1.0,  # filled after loop
        }

    # Update O(P^2) ratios once gemma4_toks_total is known
    for out_key, st in regime_stats.items():
        st["o_p2_ratio_vs_gemma4"] = round((st["tokens"] / gemma4_toks_total) ** 2, 4)

    # Bolmo Stage-2 coarsened (C=4.4 and C=6.6 bytes/patch)
    if "dolma2" in tokenizers_map:
        dolma2_tok = tokenizers_map["dolma2"]
        for c_target, rkey, rlabel in (
            (4.4, "bolmo_stage2_c44", "Bolmo Stage-2 Coarsened (C=4.4 B/patch)"),
            (6.6, "bolmo_stage2_c66", "Bolmo Stage-2 Coarsened (C=6.6 B/patch)"),
        ):
            patch_count = 0
            tp = fp = fn = 0
            for rb, s1_ends, gold_ends in zip(sent_raw_bytes, dolma2_ends_per_sent, gold_ends_per_sent):
                patches = coarsen_patches(rb, s1_ends, c_target)
                patch_count += len(patches)
                pred_set = {e - 1 for _, e in patches if e > 0}
                tp += len(pred_set & gold_ends)
                fp += len(pred_set - gold_ends)
                fn += len(gold_ends - pred_set)

            prec, rec, f1 = _boundary_prf(tp, fp, fn)
            af, df, dpen = _compute_diacritic_penalty_coarsened(
                dolma2_tok, ascii_words, diac_words, c_target, max_unique=800
            )
            bpp = round(total_bytes / max(1, patch_count), 3)
            regime_stats[rkey] = {
                "label": rlabel,
                "tokens": patch_count,
                "tokens_per_word": round(patch_count / max(1, total_words), 3),
                "tokens_per_morpheme": round(patch_count / max(1, total_morphemes), 3),
                "bytes_per_patch": bpp,
                "shatter_count": 0,
                "shatter_pct": 0.0,
                "ascii_fert": af,
                "diac_fert": df,
                "diacritic_penalty": dpen,
                "boundary_precision": prec,
                "boundary_recall": rec,
                "boundary_f1": f1,
                "effective_ctx_4096": int(round(4096 * bpp)),
                "effective_ctx_65536": int(round(65536 * bpp)),
                "o_p2_ratio_vs_gemma4": round((patch_count / gemma4_toks_total) ** 2, 4),
            }

    # DabaX morpheme oracle B_morph
    oracle_count = sum(len(g) for g in gold_ends_per_sent)
    oracle_bpp = round(total_bytes / max(1, oracle_count), 3)
    regime_stats["dabax_oracle"] = {
        "label": "DabaX(strict_parse=True) Morpheme Oracle B_morph",
        "tokens": oracle_count,
        "tokens_per_word": round(oracle_count / max(1, total_words), 3),
        "tokens_per_morpheme": round(oracle_count / max(1, total_morphemes), 3),
        "bytes_per_patch": oracle_bpp,
        "shatter_count": 0,
        "shatter_pct": 0.0,
        "ascii_fert": 1.0,
        "diac_fert": 1.0,
        "diacritic_penalty": 1.0,
        "boundary_precision": 1.0,
        "boundary_recall": 1.0,
        "boundary_f1": 1.0,
        "effective_ctx_4096": int(round(4096 * oracle_bpp)),
        "effective_ctx_65536": int(round(65536 * oracle_bpp)),
        "o_p2_ratio_vs_gemma4": round((oracle_count / gemma4_toks_total) ** 2, 4),
    }

    # NFC vs NFD stability test
    sample_texts = list(texts[:n_nfc_nfd_sample])
    nfc_texts = [unicodedata.normalize("NFC", t) for t in sample_texts]
    nfd_texts = [unicodedata.normalize("NFD", t) for t in sample_texts]
    nfc_bytes = sum(len(t.encode("utf-8")) for t in nfc_texts)
    nfd_bytes = sum(len(t.encode("utf-8")) for t in nfd_texts)

    nfc_nfd: Dict[str, Any] = {
        "sample_sentences": len(sample_texts),
        "nfc_bytes": nfc_bytes,
        "nfd_bytes": nfd_bytes,
        "byte_delta_pct": round(100.0 * (nfd_bytes - nfc_bytes) / max(1, nfc_bytes), 2),
        "bolmo_byte_delta_pct": round(100.0 * (nfd_bytes - nfc_bytes) / max(1, nfc_bytes), 2),
    }
    for tkey, prefix in (("gemma_4", "gemma4"), ("qwen3_8_27b", "qwen"), ("glm_5_3_flash", "glm"), ("nemotron_3_ultra", "nemotron")):
        if tkey in tokenizers_map:
            lt = tokenizers_map[tkey]
            enc_nfc = lt.tokenizer.encode_batch(nfc_texts, add_special_tokens=False)
            enc_nfd = lt.tokenizer.encode_batch(nfd_texts, add_special_tokens=False)
            c_nfc = sum(len(e.ids) for e in enc_nfc)
            c_nfd = sum(len(e.ids) for e in enc_nfd)
            shat_nfd = 0
            for enc in enc_nfd:
                for tid in enc.ids:
                    if lt.token_meta(int(tid))[2]:
                        shat_nfd += 1
            nfc_nfd[f"{prefix}_tok_nfc"] = c_nfc
            nfc_nfd[f"{prefix}_tok_nfd"] = c_nfd
            nfc_nfd[f"{prefix}_tok_delta_pct"] = round(100.0 * (c_nfd - c_nfc) / max(1, c_nfc), 2)
            nfc_nfd[f"{prefix}_shatter_nfd_pct"] = round(100.0 * shat_nfd / max(1, c_nfd), 2)

    g4 = regime_stats.get("gemma_4", {})
    s2_44 = regime_stats.get("bolmo_stage2_c44", {})
    s2_66 = regime_stats.get("bolmo_stage2_c66", {})
    max_peer_shatter = max(
        regime_stats.get(k, {}).get("shatter_pct", 0.0)
        for k in ("gemma_4", "glm_5_3_flash", "qwen3_8_27b", "nemotron_3_ultra")
    )

    verdict = evaluate_verdict(
        lang_code=lang_code,
        is_ood=spec.is_ood,
        strict_parse_pct=strict_parse_pct,
        gemma4_subwords_per_word=g4.get("tokens_per_word", 2.0),
        gemma4_diac_penalty=g4.get("diacritic_penalty", 1.5),
        max_peer_shatter_pct=max_peer_shatter,
        stage2_c44_b_per_patch=s2_44.get("bytes_per_patch", 4.4),
        stage2_c66_b_per_patch=s2_66.get("bytes_per_patch", 6.6),
        stage2_c44_f1=s2_44.get("boundary_f1", 0.0),
        stage2_c66_f1=s2_66.get("boundary_f1", 0.0),
        stage2_c66_patches_per_morph=s2_66.get("tokens_per_morpheme", 1.0),
        stage2_c66_o_p2_ratio=s2_66.get("o_p2_ratio_vs_gemma4", 1.0),
    )

    lang_payload: Dict[str, Any] = {
        "code": lang_code,
        "name": spec.name,
        "family": spec.family,
        "is_ood": spec.is_ood,
        "dabax_baseline": spec.dabax_baseline,
        "n_sentences": len(texts),
        "utf8_bytes": total_bytes,
        "chars": total_chars,
        "words": total_words,
        "morphemes": total_morphemes,
        "strict_parse_pct": strict_parse_pct,
        "diacritic_word_pct": diac_word_pct,
        "bytes_per_char": round(total_bytes / max(1, total_chars), 4),
        "bytes_per_word": round(total_bytes / max(1, total_words), 4),
        "raw_corpus": raw_corpus_stats or {},
        "trie_utilization": trie_per_lang,
        "regimes": regime_stats,
        "nfc_vs_nfd": nfc_nfd,
        "verdict": verdict,
    }
    return lang_payload, matched_ids_by_tok


def build_alignment_example(
    *,
    sample_id: str,
    lang_code: str,
    source: str,
    text: str,
    tokenizers_map: Dict[str, LoadedTokenizer],
    runtime_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Produce full byte-by-byte, subword, Stage-1/2 patch, and DabaX morpheme alignment."""
    spec = LANG_SPECS[lang_code]
    rt_dir = runtime_dir or Path("/tmp/chronicles_dabax_runtime")
    rt_dir.mkdir(parents=True, exist_ok=True)
    dx = DabaX(spec.dabax_baseline, runtime_dir=rt_dir, strict_parse=True, normalize_homoglyphs=True)
    sents = _batch_dabax_parse(dx, [text], chunk_size=1)
    sent = sents[0] if sents else None
    morph_spans, _ = dabax_morpheme_spans(text, sent) if sent is not None else ([], [])

    raw = text.encode("utf-8")
    subword_cuts: Dict[str, List[Dict[str, Any]]] = {}
    s1_ends: List[int] = []

    for tkey, ltok in tokenizers_map.items():
        spans, _, _ = encode_with_byte_spans(ltok, text)
        subword_cuts[tkey] = spans
        if tkey == "dolma2":
            s1_ends = [s["byte_end"] - 1 for s in spans if s["byte_end"] > 0]

    s1_end_set = set(s1_ends)
    c44_patches = coarsen_patches(raw, s1_ends, 4.4)
    c66_patches = coarsen_patches(raw, s1_ends, 6.6)
    c44_end_set = {e - 1 for _, e in c44_patches if e > 0}
    c66_end_set = {e - 1 for _, e in c66_patches if e > 0}

    bolmo_s1_ids = encode_bytes(raw, end_offsets=s1_end_set)
    dolma2_trie = tokenizers_map["dolma2"].trie if "dolma2" in tokenizers_map else None
    match_lens, _ = dolma2_trie.match_lengths_for_bytes(raw) if dolma2_trie is not None else ([1] * len(raw), set())

    # Map each byte index to its UTF-8 char representation
    byte_to_char: List[str] = [""] * len(raw)
    bpos = 0
    for ch in text:
        clen = len(ch.encode("utf-8"))
        for k in range(clen):
            if bpos + k < len(raw):
                byte_to_char[bpos + k] = ch if k == 0 else "·"
        bpos += clen

    byte_rows = [
        {
            "byte_idx": idx,
            "byte_hex": f"{b:02x}",
            "char": byte_to_char[idx],
            "stage1_id": bolmo_s1_ids[idx],
            "stage1_is_end": idx in s1_end_set,
            "stage2_c44_is_end": idx in c44_end_set,
            "stage2_c66_is_end": idx in c66_end_set,
            "trie_match_len": match_lens[idx],
        }
        for idx, b in enumerate(raw)
    ]

    def _fmt_patches(patches: Sequence[Tuple[int, int]]) -> List[Dict[str, Any]]:
        return [
            {
                "text": raw[s:e].decode("utf-8", errors="replace"),
                "byte_start": s,
                "byte_end": e,
                "byte_len": e - s,
            }
            for s, e in patches
        ]

    s1_patches = []
    cur = 0
    for e in sorted(s1_end_set):
        if e + 1 > cur:
            s1_patches.append((cur, e + 1))
            cur = e + 1
    if cur < len(raw):
        s1_patches.append((cur, len(raw)))

    return {
        "id": sample_id,
        "lang": lang_code,
        "lang_name": spec.name,
        "source": source,
        "text": text,
        "text_nfd": unicodedata.normalize("NFD", text),
        "utf8_bytes": len(raw),
        "n_chars": len(text),
        "n_words": len(_WORD_RE.findall(text)),
        "bolmo_byte_ids": byte_rows,
        "subword_cuts": subword_cuts,
        "bolmo_stage1_patches": _fmt_patches(s1_patches),
        "bolmo_stage2_c44_patches": _fmt_patches(c44_patches),
        "bolmo_stage2_c66_patches": _fmt_patches(c66_patches),
        "dabax_morphemes": morph_spans,
    }
