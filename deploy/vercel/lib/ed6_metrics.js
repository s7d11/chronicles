/**
 * Zero-dependency ES module evaluation metrics for The Sebeni Chronicle Vol. I · Edition No. 6.
 * Implements corpus BLEU-1..4, Chen-Cherry smoothed BLEU-4, chrF, chrF++, TER, and length ratio.
 */

const PUNCT_RE = /(?!\u02bc)([\p{P}\p{S}])/gu;

function roundMetric(val, digits = 2) {
  if (!Number.isFinite(val)) return 0;
  const factor = 10 ** digits;
  return Math.round(val * factor) / factor;
}

/**
 * Unicode-preserving word tokenizer (NFC-normalized, keeps Malian orthography diacritics & IPA letters).
 */
export function tokenizeWords(text) {
  const s = String(text || "").normalize("NFC").replace(PUNCT_RE, " $1 ");
  return s
    .trim()
    .split(/\s+/)
    .filter((tok) => tok.length > 0);
}

function extractNgrams(tokens, n) {
  const counts = new Map();
  if (tokens.length < n || n <= 0) return counts;
  for (let i = 0; i <= tokens.length - n; i++) {
    const key = tokens.slice(i, i + n).join("\u0001");
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  return counts;
}

function extractCharNgrams(text, n) {
  const compact = String(text || "").normalize("NFC").replace(/\s+/g, "");
  const chars = Array.from(compact);
  const counts = new Map();
  if (chars.length < n || n <= 0) return { counts, total: 0 };
  for (let i = 0; i <= chars.length - n; i++) {
    const key = chars.slice(i, i + n).join("");
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  return { counts, total: Math.max(0, chars.length - n + 1) };
}

function countClippedMatches(hypCounts, refCounts) {
  let clipped = 0;
  for (const [gram, hCount] of hypCounts.entries()) {
    const rCount = refCounts.get(gram) || 0;
    if (rCount > 0) {
      clipped += Math.min(hCount, rCount);
    }
  }
  return clipped;
}

/**
 * Chen-Cherry (2014) Method 2 smoothed sentence BLEU-4 (0..100).
 * Adds 1 to numerator and denominator for all n >= 2, matching grounding_lab/bleu.py.
 */
export function sentenceSmoothedBleu4(hypothesis, reference) {
  const hyp = tokenizeWords(hypothesis);
  const ref = tokenizeWords(reference);
  if (hyp.length === 0 || ref.length === 0) return 0;

  const bp = hyp.length > ref.length ? 1 : Math.exp(1 - ref.length / hyp.length);

  const hyp1 = extractNgrams(hyp, 1);
  const ref1 = extractNgrams(ref, 1);
  const total1 = hyp.length;
  const clipped1 = countClippedMatches(hyp1, ref1);
  if (clipped1 === 0 || total1 === 0) return 0;

  let logSum = Math.log(clipped1 / total1);
  for (let n = 2; n <= 4; n++) {
    const total = Math.max(0, hyp.length - n + 1);
    const clipped = total > 0 ? countClippedMatches(extractNgrams(hyp, n), extractNgrams(ref, n)) : 0;
    logSum += Math.log((clipped + 1) / (total + 1));
  }

  return roundMetric(100 * bp * Math.exp(logSum / 4), 2);
}

/**
 * Corpus-level BLEU-1..4 and Chen-Cherry smoothed BLEU-4 (0..100).
 */
export function corpusBleu(hypotheses, references) {
  const nPairs = Math.min(hypotheses.length, references.length);
  const clipped = [0, 0, 0, 0, 0];
  const totals = [0, 0, 0, 0, 0];
  let hypLen = 0;
  let refLen = 0;
  let sentSum = 0;

  for (let idx = 0; idx < nPairs; idx++) {
    const hyp = tokenizeWords(hypotheses[idx]);
    const ref = tokenizeWords(references[idx]);
    hypLen += hyp.length;
    refLen += ref.length;
    sentSum += sentenceSmoothedBleu4(hypotheses[idx], references[idx]);

    for (let n = 1; n <= 4; n++) {
      if (hyp.length >= n) {
        const hypNg = extractNgrams(hyp, n);
        const refNg = extractNgrams(ref, n);
        clipped[n] += countClippedMatches(hypNg, refNg);
        totals[n] += hyp.length - n + 1;
      }
    }
  }

  const bp = hypLen === 0 ? 0 : hypLen > refLen ? 1 : Math.exp(1 - refLen / Math.max(1, hypLen));
  const lengthRatio = refLen > 0 ? roundMetric(hypLen / refLen, 4) : 0;

  const bleuByOrder = {};
  for (let maxN = 1; maxN <= 4; maxN++) {
    let valid = hypLen > 0;
    let logSum = 0;
    for (let n = 1; n <= maxN; n++) {
      if (totals[n] === 0 || clipped[n] === 0) {
        valid = false;
        break;
      }
      logSum += Math.log(clipped[n] / totals[n]);
    }
    bleuByOrder[`bleu_${maxN}`] = valid ? roundMetric(100 * bp * Math.exp(logSum / maxN), 2) : 0;
  }

  let smoothedBleu4 = 0;
  if (hypLen > 0 && totals[1] > 0 && clipped[1] > 0) {
    let logSum = Math.log(clipped[1] / totals[1]);
    for (let n = 2; n <= 4; n++) {
      logSum += Math.log((clipped[n] + 1) / (totals[n] + 1));
    }
    smoothedBleu4 = roundMetric(100 * bp * Math.exp(logSum / 4), 2);
  }

  return {
    ...bleuByOrder,
    smoothed_bleu_4: smoothedBleu4,
    mean_sentence_smoothed_bleu_4: nPairs > 0 ? roundMetric(sentSum / nPairs, 2) : 0,
    brevity_penalty: roundMetric(bp, 4),
    length_ratio: lengthRatio,
    hyp_tokens: hypLen,
    ref_tokens: refLen,
  };
}

/**
 * Popović chrF (wordOrder=0) and chrF++ (wordOrder=2) with beta=2, scaled 0..100.
 */
export function computeChrF(hypotheses, references, { charOrder = 6, wordOrder = 0, beta = 2 } = {}) {
  const nPairs = Math.min(hypotheses.length, references.length);
  if (nPairs === 0) return 0;
  const betaSq = beta * beta;

  const scores = [];

  for (let n = 1; n <= charOrder; n++) {
    let clippedSum = 0;
    let hypSum = 0;
    let refSum = 0;
    for (let i = 0; i < nPairs; i++) {
      const h = extractCharNgrams(hypotheses[i], n);
      const r = extractCharNgrams(references[i], n);
      clippedSum += countClippedMatches(h.counts, r.counts);
      hypSum += h.total;
      refSum += r.total;
    }
    if (hypSum === 0 && refSum === 0) continue;
    const p = hypSum > 0 ? clippedSum / hypSum : 0;
    const r = refSum > 0 ? clippedSum / refSum : 0;
    const f = p + r > 0 ? ((1 + betaSq) * p * r) / (betaSq * p + r) : 0;
    scores.push(f);
  }

  for (let n = 1; n <= wordOrder; n++) {
    let clippedSum = 0;
    let hypSum = 0;
    let refSum = 0;
    for (let i = 0; i < nPairs; i++) {
      const hTok = tokenizeWords(hypotheses[i]);
      const rTok = tokenizeWords(references[i]);
      const hNg = extractNgrams(hTok, n);
      const rNg = extractNgrams(rTok, n);
      clippedSum += countClippedMatches(hNg, rNg);
      hypSum += Math.max(0, hTok.length - n + 1);
      refSum += Math.max(0, rTok.length - n + 1);
    }
    if (hypSum === 0 && refSum === 0) continue;
    const p = hypSum > 0 ? clippedSum / hypSum : 0;
    const r = refSum > 0 ? clippedSum / refSum : 0;
    const f = p + r > 0 ? ((1 + betaSq) * p * r) / (betaSq * p + r) : 0;
    scores.push(f);
  }

  if (scores.length === 0) return 0;
  const avg = scores.reduce((a, b) => a + b, 0) / scores.length;
  return roundMetric(100 * avg, 2);
}

function wordLevenshtein(a, b) {
  const m = a.length;
  const n = b.length;
  if (m === 0) return n;
  if (n === 0) return m;

  let prev = new Array(n + 1);
  let curr = new Array(n + 1);
  for (let j = 0; j <= n; j++) prev[j] = j;

  for (let i = 1; i <= m; i++) {
    curr[0] = i;
    for (let j = 1; j <= n; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      curr[j] = Math.min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost);
    }
    const tmp = prev;
    prev = curr;
    curr = tmp;
  }
  return prev[n];
}

function sentenceTerEdits(hypWords, refWords) {
  let cur = [...hypWords];
  let curDist = wordLevenshtein(cur, refWords);
  let shifts = 0;
  const maxShifts = 15;
  const maxSpan = 8;

  if (cur.length <= 80 && refWords.length <= 80) {
    while (shifts < maxShifts && curDist > 1) {
      let bestDist = curDist;
      let bestSeq = null;

      for (let i = 0; i < cur.length; i++) {
        for (let j = 0; j < refWords.length; j++) {
          if (cur[i] !== refWords[j]) continue;
          let maxL = 0;
          while (
            maxL < maxSpan &&
            i + maxL < cur.length &&
            j + maxL < refWords.length &&
            cur[i + maxL] === refWords[j + maxL]
          ) {
            maxL++;
          }
          for (let len = maxL; len >= 1; len--) {
            if (i === j) continue;
            const slice = cur.slice(i, i + len);
            const rem = [...cur.slice(0, i), ...cur.slice(i + len)];
            const insertAt = Math.max(0, Math.min(j, rem.length));
            const cand = [...rem.slice(0, insertAt), ...slice, ...rem.slice(insertAt)];
            const candDist = wordLevenshtein(cand, refWords);
            if (candDist + 1 < bestDist) {
              bestDist = candDist + 1;
              bestSeq = cand;
            }
          }
        }
      }

      if (!bestSeq) break;
      cur = bestSeq;
      curDist = bestDist - 1;
      shifts++;
    }
  }

  return shifts + curDist;
}

/**
 * Corpus Translation Edit Rate (TER, Snover et al. 2006), scaled 0..100 (lower is better).
 */
export function computeTer(hypotheses, references) {
  const nPairs = Math.min(hypotheses.length, references.length);
  if (nPairs === 0) return 0;

  let totalEdits = 0;
  let totalRefLen = 0;
  for (let i = 0; i < nPairs; i++) {
    const hyp = tokenizeWords(hypotheses[i]);
    const ref = tokenizeWords(references[i]);
    totalEdits += sentenceTerEdits(hyp, ref);
    totalRefLen += ref.length;
  }

  if (totalRefLen === 0) return totalEdits === 0 ? 0 : 100;
  return roundMetric((100 * totalEdits) / totalRefLen, 2);
}

/**
 * Full metric bundle over a set of parallel hypothesis/reference strings.
 */
export function evaluateTranslations(hypotheses, references) {
  const nPairs = Math.min(hypotheses.length, references.length);
  const bleu = corpusBleu(hypotheses, references);
  const chrf = computeChrF(hypotheses, references, { charOrder: 6, wordOrder: 0, beta: 2 });
  const chrfPp = computeChrF(hypotheses, references, { charOrder: 6, wordOrder: 2, beta: 2 });
  const ter = computeTer(hypotheses, references);

  const perVerse = [];
  for (let i = 0; i < nPairs; i++) {
    const h = [hypotheses[i]];
    const r = [references[i]];
    const hTok = tokenizeWords(hypotheses[i]);
    const rTok = tokenizeWords(references[i]);
    perVerse.push({
      verse_index: i + 1,
      smoothed_bleu_4: sentenceSmoothedBleu4(hypotheses[i], references[i]),
      chrf: computeChrF(h, r, { charOrder: 6, wordOrder: 0, beta: 2 }),
      chrf_pp: computeChrF(h, r, { charOrder: 6, wordOrder: 2, beta: 2 }),
      ter: computeTer(h, r),
      length_ratio: rTok.length > 0 ? roundMetric(hTok.length / rTok.length, 4) : 0,
    });
  }

  return {
    count: nPairs,
    ...bleu,
    chrf,
    chrf_pp: chrfPp,
    ter,
    per_verse: perVerse,
  };
}

/**
 * Compute Post-Rule minus Pre-Rule deltas (plus ter_reduction = pre.ter - post.ter).
 */
export function computeMetricDeltas(preScores, postScores) {
  if (!preScores || !postScores) return null;
  const diff = (k, digits = 2) => roundMetric((Number(postScores[k]) || 0) - (Number(preScores[k]) || 0), digits);
  return {
    bleu_1: diff("bleu_1"),
    bleu_2: diff("bleu_2"),
    bleu_3: diff("bleu_3"),
    bleu_4: diff("bleu_4"),
    smoothed_bleu_4: diff("smoothed_bleu_4"),
    mean_sentence_smoothed_bleu_4: diff("mean_sentence_smoothed_bleu_4"),
    chrf: diff("chrf"),
    chrf_pp: diff("chrf_pp"),
    ter: diff("ter"),
    ter_reduction: roundMetric((Number(preScores.ter) || 0) - (Number(postScores.ter) || 0), 2),
    length_ratio: diff("length_ratio", 4),
  };
}
