"""Pure-Python translation & orthography evaluation metrics for Vol. I · Edition No. 6.

Implements zero-dependency:
- Corpus sacreBLEU-style BLEU-1, BLEU-2, BLEU-3, BLEU-4 (0..100)
- Chen-Cherry Method 2 smoothed sentence BLEU-4 (add-1 for n >= 2, 0..100)
- chrF (char 1..6, beta=2, 0..100) and chrF++ (char 1..6 + word 1..2, beta=2, 0..100)
- TER (Snover et al. word edit + greedy block-shift rate, 0..100, lower is better)
- Length ratio (`|hyp| / |ref|`)
- Diacritic F1 (NFC/NFD-invariant F1 over combining marks and African Latin special letters, 0..100)
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from typing import Dict, Iterable, List, Sequence, Tuple, Union

ReferenceItem = Union[str, Sequence[str]]

_SPECIAL_ORTHO_CHARS = frozenset("ɛɔɲŋɓɗƴăəɣḍḥṭẓṣʼƐƆƝŊƁƊƳĂƏƔḌḤṬẒṢⁿꜜ")
_WS_RE = re.compile(r"\s+")


def tokenize(text: str) -> List[str]:
    """Unicode-aware sacreBLEU-13a-style word & punctuation tokenizer.

    NFC-normalizes text and separates Unicode punctuation/symbol characters while
    preserving modifier apostrophes (e.g. `ʼ` U+02BC) and combining marks inside words.
    """
    nfc = unicodedata.normalize("NFC", str(text or "")).strip()
    if not nfc:
        return []

    out_chars: List[str] = []
    for ch in nfc:
        cat = unicodedata.category(ch)
        if ch != "\u02bc" and (cat.startswith("P") or cat.startswith("S")):
            out_chars.append(" ")
            out_chars.append(ch)
            out_chars.append(" ")
        else:
            out_chars.append(ch)
    collapsed = _WS_RE.sub(" ", "".join(out_chars)).strip()
    return collapsed.split(" ") if collapsed else []


def _coerce_corpus(
    hypotheses: Union[str, Sequence[str]],
    references: Union[str, Sequence[ReferenceItem]],
) -> Tuple[List[str], List[List[str]]]:
    if isinstance(hypotheses, str):
        hyps = [hypotheses]
        if isinstance(references, str):
            refs = [[references]]
        else:
            refs = [[str(r) for r in references]]
    else:
        hyps = [str(h) for h in hypotheses]
        if isinstance(references, str):
            raise ValueError("references must be a sequence matching hypotheses length")
        refs = []
        for r in references:
            if isinstance(r, str):
                refs.append([r])
            else:
                refs.append([str(x) for x in r])
    if len(hyps) != len(refs):
        raise ValueError(f"hypotheses length ({len(hyps)}) != references length ({len(refs)})")
    for idx, ref_list in enumerate(refs):
        if not ref_list:
            raise ValueError(f"Empty reference list at index {idx}")
    return hyps, refs


def _extract_ngrams(tokens: Sequence[str], n: int) -> Counter[Tuple[str, ...]]:
    if n <= 0 or len(tokens) < n:
        return Counter()
    return Counter(tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1))


def _extract_char_ngrams(text: str, n: int) -> Counter[str]:
    compact = _WS_RE.sub("", unicodedata.normalize("NFC", str(text or "")))
    if n <= 0 or len(compact) < n:
        return Counter()
    return Counter(compact[i : i + n] for i in range(len(compact) - n + 1))


def _brevity_penalty(hyp_len: int, ref_len: int) -> float:
    if hyp_len == 0:
        return 1.0 if ref_len == 0 else 0.0
    if hyp_len > ref_len:
        return 1.0
    if ref_len == 0:
        return 1.0
    return math.exp(1.0 - (ref_len / hyp_len))


def _closest_ref_len(hyp_len: int, ref_lens: Sequence[int]) -> int:
    return min((abs(rl - hyp_len), rl) for rl in ref_lens)[1]


def _corpus_ngram_stats(
    hyps: Sequence[str],
    refs_list: Sequence[Sequence[str]],
    max_n: int = 4,
) -> Tuple[List[int], List[int], int, int]:
    clipped = [0] * (max_n + 1)
    totals = [0] * (max_n + 1)
    hyp_len = 0
    ref_len = 0

    for hyp, refs in zip(hyps, refs_list):
        h_toks = tokenize(hyp)
        r_tok_lists = [tokenize(r) for r in refs]
        hyp_len += len(h_toks)
        ref_len += _closest_ref_len(len(h_toks), [len(rt) for rt in r_tok_lists])

        for n in range(1, max_n + 1):
            h_ng = _extract_ngrams(h_toks, n)
            if not h_ng:
                continue
            max_ref: Counter[Tuple[str, ...]] = Counter()
            for rt in r_tok_lists:
                r_ng = _extract_ngrams(rt, n)
                for ng, cnt in r_ng.items():
                    if cnt > max_ref[ng]:
                        max_ref[ng] = cnt
            for ng, cnt in h_ng.items():
                totals[n] += cnt
                clipped[n] += min(cnt, max_ref.get(ng, 0))

    return clipped, totals, hyp_len, ref_len


def corpus_bleu(
    hypotheses: Sequence[str],
    references: Sequence[ReferenceItem],
    *,
    max_n: int = 4,
) -> Dict[str, float]:
    """Compute sacreBLEU-style corpus BLEU-1..BLEU-4 (0..100), brevity penalty, and length ratio."""
    if max_n < 1:
        raise ValueError("max_n must be >= 1")
    hyps, refs_list = _coerce_corpus(hypotheses, references)
    clipped, totals, hyp_len, ref_len = _corpus_ngram_stats(hyps, refs_list, max_n=max_n)

    bp = _brevity_penalty(hyp_len, ref_len)
    if ref_len == 0:
        length_ratio = 1.0 if hyp_len == 0 else float(hyp_len)
    else:
        length_ratio = hyp_len / ref_len

    result: Dict[str, float] = {
        "brevity_penalty": round(bp, 6),
        "length_ratio": round(length_ratio, 6),
        "hyp_len": float(hyp_len),
        "ref_len": float(ref_len),
    }

    for k in range(1, max_n + 1):
        if not hyps or hyp_len == 0 or ref_len == 0:
            score = 0.0
        else:
            log_sum = 0.0
            valid = True
            for n in range(1, k + 1):
                if totals[n] == 0 or clipped[n] == 0:
                    valid = False
                    break
                log_sum += math.log(clipped[n] / totals[n])
            score = (100.0 * bp * math.exp(log_sum / k)) if valid else 0.0
        result[f"bleu_{k}"] = round(score, 4)

    return result


def sentence_bleu_4(hypothesis: str, reference: ReferenceItem) -> float:
    """Compute Chen-Cherry Method 2 smoothed sentence BLEU-4 (add-1 for n >= 2, 0..100 scale)."""
    refs = [reference] if isinstance(reference, str) else [str(r) for r in reference]
    if not refs:
        raise ValueError("reference must be non-empty")

    h_toks = tokenize(hypothesis)
    r_tok_lists = [tokenize(r) for r in refs]
    hyp_len = len(h_toks)
    ref_len = _closest_ref_len(hyp_len, [len(rt) for rt in r_tok_lists])

    if hyp_len == 0 or ref_len == 0:
        return 0.0

    clipped, totals, _, _ = _corpus_ngram_stats([hypothesis], [refs], max_n=4)
    if totals[1] == 0 or clipped[1] == 0:
        return 0.0

    bp = _brevity_penalty(hyp_len, ref_len)
    log_sum = math.log(clipped[1] / totals[1])
    for n in range(2, 5):
        p_n = (clipped[n] + 1.0) / (totals[n] + 1.0)
        log_sum += math.log(p_n)

    return round(100.0 * bp * math.exp(log_sum / 4.0), 4)


def _sentence_chrf_counts(
    hyp: str,
    ref: str,
    char_order: int,
    word_order: int,
) -> Tuple[List[int], List[int], List[int]]:
    h_toks = tokenize(hyp)
    r_toks = tokenize(ref)
    total_orders = char_order + word_order
    matches = [0] * total_orders
    hyp_cnts = [0] * total_orders
    ref_cnts = [0] * total_orders

    for idx in range(char_order):
        n = idx + 1
        h_ng = _extract_char_ngrams(hyp, n)
        r_ng = _extract_char_ngrams(ref, n)
        hyp_cnts[idx] = sum(h_ng.values())
        ref_cnts[idx] = sum(r_ng.values())
        matches[idx] = sum(min(c, r_ng.get(g, 0)) for g, c in h_ng.items())

    for w_idx in range(word_order):
        n = w_idx + 1
        slot = char_order + w_idx
        h_ng = _extract_ngrams(h_toks, n)
        r_ng = _extract_ngrams(r_toks, n)
        hyp_cnts[slot] = sum(h_ng.values())
        ref_cnts[slot] = sum(r_ng.values())
        matches[slot] = sum(min(c, r_ng.get(g, 0)) for g, c in h_ng.items())

    return matches, hyp_cnts, ref_cnts


def _f_beta_from_counts(
    matches: Sequence[int],
    hyp_cnts: Sequence[int],
    ref_cnts: Sequence[int],
    beta: float,
) -> float:
    precs: List[float] = []
    recs: List[float] = []
    for m, hc, rc in zip(matches, hyp_cnts, ref_cnts):
        if hc == 0 and rc == 0:
            continue
        precs.append(m / hc if hc > 0 else 0.0)
        recs.append(m / rc if rc > 0 else 0.0)

    if not precs:
        return 0.0
    avg_p = sum(precs) / len(precs)
    avg_r = sum(recs) / len(recs)
    if avg_p == 0.0 and avg_r == 0.0:
        return 0.0
    beta2 = beta * beta
    return 100.0 * (1.0 + beta2) * avg_p * avg_r / (beta2 * avg_p + avg_r)


def chrf_score(
    hypotheses: Union[str, Sequence[str]],
    references: Union[str, Sequence[ReferenceItem]],
    *,
    char_order: int = 6,
    word_order: int = 0,
    beta: float = 2.0,
) -> float:
    """Compute sacreBLEU-style corpus/sentence chrF (or chrF++ when `word_order=2`), 0..100."""
    hyps, refs_list = _coerce_corpus(hypotheses, references)
    total_orders = char_order + word_order
    agg_match = [0] * total_orders
    agg_hyp = [0] * total_orders
    agg_ref = [0] * total_orders

    for hyp, refs in zip(hyps, refs_list):
        best_tuple: Tuple[float, List[int], List[int], List[int]] | None = None
        for ref in refs:
            m, hc, rc = _sentence_chrf_counts(hyp, ref, char_order, word_order)
            score = _f_beta_from_counts(m, hc, rc, beta)
            if best_tuple is None or score > best_tuple[0]:
                best_tuple = (score, m, hc, rc)
        assert best_tuple is not None
        _, bm, bhc, brc = best_tuple
        for i in range(total_orders):
            agg_match[i] += bm[i]
            agg_hyp[i] += bhc[i]
            agg_ref[i] += brc[i]

    return round(_f_beta_from_counts(agg_match, agg_hyp, agg_ref, beta), 4)


def chrf_pp_score(
    hypotheses: Union[str, Sequence[str]],
    references: Union[str, Sequence[ReferenceItem]],
    *,
    char_order: int = 6,
    word_order: int = 2,
    beta: float = 2.0,
) -> float:
    """Compute chrF++ (character 1..6 + word 1..2, beta=2.0), 0..100 scale."""
    return chrf_score(
        hypotheses,
        references,
        char_order=char_order,
        word_order=word_order,
        beta=beta,
    )


def _word_levenshtein(a: Sequence[str], b: Sequence[str]) -> int:
    m, n = len(a), len(b)
    if m == 0:
        return n
    if n == 0:
        return m
    prev = list(range(n + 1))
    for i in range(1, m + 1):
        curr = [i] + [0] * n
        ai = a[i - 1]
        for j in range(1, n + 1):
            cost = 0 if ai == b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[n]


def _ter_edits_pair(
    hyp_tokens: Sequence[str],
    ref_tokens: Sequence[str],
    *,
    max_shifts: int = 20,
    max_shift_len: int = 8,
) -> int:
    """Compute Snover-style TER edits = greedy_shifts + Levenshtein(shifted_hyp, ref)."""
    cur = list(hyp_tokens)
    ref = list(ref_tokens)
    shifts = 0

    for _ in range(max_shifts):
        cur_dist = _word_levenshtein(cur, ref)
        if cur_dist == 0 or not cur or not ref:
            break

        # Index reference phrase positions for O(1) lookup
        ref_positions: Dict[Tuple[str, ...], List[int]] = {}
        max_len = min(max_shift_len, len(cur), len(ref))
        for plen in range(1, max_len + 1):
            for k in range(len(ref) - plen + 1):
                key = tuple(ref[k : k + plen])
                ref_positions.setdefault(key, []).append(k)

        best_gain = 0
        best_shifted: List[str] | None = None

        for i in range(len(cur)):
            for plen in range(1, min(max_len, len(cur) - i) + 1):
                phrase = tuple(cur[i : i + plen])
                r_locs = ref_positions.get(phrase)
                if not r_locs:
                    continue
                rem = cur[:i] + cur[i + plen :]
                tried_ins = set()
                for k in r_locs:
                    if k == i and i + plen <= len(ref) and tuple(ref[i : i + plen]) == phrase:
                        continue
                    for ins in (min(k, len(rem)), min(max(0, k - plen), len(rem))):
                        if ins in tried_ins or ins == i:
                            continue
                        tried_ins.add(ins)
                        cand = rem[:ins] + list(phrase) + rem[ins:]
                        cand_dist = _word_levenshtein(cand, ref)
                        gain = cur_dist - cand_dist
                        # Require >= 2 distance reduction so paying 1 edit for the shift strictly improves total edits
                        if gain >= 2 and gain > best_gain:
                            best_gain = gain
                            best_shifted = cand

        if best_shifted is None:
            break
        cur = best_shifted
        shifts += 1

    return shifts + _word_levenshtein(cur, ref)


def ter_score(
    hypotheses: Union[str, Sequence[str]],
    references: Union[str, Sequence[ReferenceItem]],
) -> float:
    """Compute Translation Edit Rate (TER: word edits + greedy shifts / ref words * 100, lower is better)."""
    hyps, refs_list = _coerce_corpus(hypotheses, references)
    total_edits = 0
    total_ref_len = 0

    for hyp, refs in zip(hyps, refs_list):
        h_toks = tokenize(hyp)
        best_edits: int | None = None
        best_ref_len = 0
        for ref in refs:
            r_toks = tokenize(ref)
            edits = _ter_edits_pair(h_toks, r_toks)
            if best_edits is None or edits < best_edits:
                best_edits = edits
                best_ref_len = len(r_toks)
        assert best_edits is not None
        total_edits += best_edits
        total_ref_len += best_ref_len

    if total_ref_len == 0:
        return 0.0 if total_edits == 0 else 100.0
    return round(100.0 * total_edits / total_ref_len, 4)


def _extract_diacritic_multiset(text: str) -> Counter[str]:
    """Extract NFD combining marks and non-ASCII / special African Latin characters."""
    nfd = unicodedata.normalize("NFD", str(text or ""))
    counts: Counter[str] = Counter()
    for ch in nfd:
        if ch.isspace():
            continue
        cat = unicodedata.category(ch)
        if cat.startswith("M") or ch in _SPECIAL_ORTHO_CHARS or (ord(ch) > 127 and cat.startswith("L")):
            counts[ch] += 1
    return counts


def diacritic_f1(
    hypotheses: Union[str, Sequence[str]],
    references: Union[str, Sequence[str]],
) -> Dict[str, float]:
    """Compute NFC/NFD-invariant Diacritic & Special-Orthography F1 (0..100 scale)."""
    if isinstance(hypotheses, str):
        hyps = [hypotheses]
        refs = [str(references)] if isinstance(references, str) else [str(references[0])]
    else:
        hyps = [str(h) for h in hypotheses]
        refs = [str(r[0] if not isinstance(r, str) else r) for r in references]

    if len(hyps) != len(refs):
        raise ValueError(f"hypotheses length ({len(hyps)}) != references length ({len(refs)})")

    matched = 0
    hyp_total = 0
    ref_total = 0
    for hyp, ref in zip(hyps, refs):
        hc = _extract_diacritic_multiset(hyp)
        rc = _extract_diacritic_multiset(ref)
        hyp_total += sum(hc.values())
        ref_total += sum(rc.values())
        matched += sum(min(cnt, rc.get(ch, 0)) for ch, cnt in hc.items())

    if hyp_total == 0 and ref_total == 0:
        return {
            "diacritic_precision": 100.0,
            "diacritic_recall": 100.0,
            "diacritic_f1": 100.0,
            "hyp_diacritics": 0.0,
            "ref_diacritics": 0.0,
            "matched_diacritics": 0.0,
        }

    prec = (100.0 * matched / hyp_total) if hyp_total > 0 else 0.0
    rec = (100.0 * matched / ref_total) if ref_total > 0 else 0.0
    f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

    return {
        "diacritic_precision": round(prec, 4),
        "diacritic_recall": round(rec, 4),
        "diacritic_f1": round(f1, 4),
        "hyp_diacritics": float(hyp_total),
        "ref_diacritics": float(ref_total),
        "matched_diacritics": float(matched),
    }


def evaluate_translations(
    hypotheses: Sequence[str],
    references: Sequence[ReferenceItem],
) -> Dict[str, float]:
    """Compute the full Edition No. 6 corpus evaluation scorecard."""
    hyps, refs_list = _coerce_corpus(hypotheses, references)
    bleu = corpus_bleu(hyps, refs_list, max_n=4)
    if hyps:
        smoothed_scores = [sentence_bleu_4(h, rs) for h, rs in zip(hyps, refs_list)]
        smoothed_bleu_4 = round(sum(smoothed_scores) / len(smoothed_scores), 4)
    else:
        smoothed_bleu_4 = 0.0

    chrf = chrf_score(hyps, refs_list)
    chrf_pp = chrf_pp_score(hyps, refs_list)
    ter = ter_score(hyps, refs_list)
    first_refs = [rs[0] for rs in refs_list]
    diac = diacritic_f1(hyps, first_refs)

    return {
        "bleu_1": bleu["bleu_1"],
        "bleu_2": bleu["bleu_2"],
        "bleu_3": bleu["bleu_3"],
        "bleu_4": bleu["bleu_4"],
        "smoothed_bleu_4": smoothed_bleu_4,
        "chrf": chrf,
        "chrf_pp": chrf_pp,
        "ter": ter,
        "length_ratio": bleu["length_ratio"],
        "diacritic_f1": diac["diacritic_f1"],
        "diacritic_precision": diac["diacritic_precision"],
        "diacritic_recall": diac["diacritic_recall"],
    }


def evaluate_sentence(hypothesis: str, reference: str) -> Dict[str, float]:
    """Compute all Edition No. 6 metrics for a single hypothesis-reference sentence pair."""
    return evaluate_translations([hypothesis], [reference])
