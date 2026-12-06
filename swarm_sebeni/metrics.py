"""Vectorized information-theoretic estimators and MARL statistical tests.

Implements all pre-registered metrics and primary-source statistical safeguards:
- Miller-Madow bias-corrected MI I_MM(M; R) (Miller 1955)
- Paninski sample-to-bin ratio gamma_t = N / (|M+| * |R+|) with undersampling flag < 5 (Paninski 2003)
- Mantel topographic similarity rho_top (Mantel 1967; Brighton & Kirby 2006)
  paired with quadrant-block permutation controls (Guillot & Rousset 2013; Legendre et al. 2015)
- Inter-quadrant Jensen-Shannon divergence D_JS in bits (Lin 1991)
- Plot/Wealth Gini, Tier occupancy, Contract Fulfillment Rate (CFR)
- Mann-Whitney U (1947), Cliff's delta (1993), BH-FDR (1995), BY-FDR (2001)
- rliable Interquartile Mean (IQM) + stratified bootstrap 95% CIs (Agarwal et al. 2021; Gorsane et al. 2022)
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from scipy import stats


def utterance_entropy(utterances: Sequence[Tuple[int, ...]]) -> Tuple[float, float]:
    """Return (Shannon entropy H(M) in bits, effective vocabulary |V_eff| = 2^H)."""
    n = len(utterances)
    if n == 0:
        return 0.0, 0.0
    counts = np.fromiter(Counter(utterances).values(), dtype=np.float64)
    probs = counts / float(n)
    h = float(-np.sum(probs * np.log2(probs)))
    return round(h, 5), round(float(2.0 ** h), 4)


def miller_madow_mi(
    messages: Sequence[int],
    referents: Sequence[int],
    n_perms: int = 1000,
    seed: int = 0,
) -> Dict[str, Any]:
    """Compute Miller-Madow bias-corrected MI I_MM(M; R) with Paninski gamma_t and permutation p-value."""
    n = min(len(messages), len(referents))
    if n < 4:
        return {
            "i_mm": 0.0,
            "i_plugin": 0.0,
            "gamma_t": 0.0,
            "undersampled": True,
            "null_ci99": 0.0,
            "p_value": 1.0,
            "n_samples": n,
        }

    m_arr = np.asarray(messages[:n], dtype=np.int64)
    r_arr = np.asarray(referents[:n], dtype=np.int64)

    _, m_inv = np.unique(m_arr, return_inverse=True)
    _, r_inv = np.unique(r_arr, return_inverse=True)
    n_m = int(m_inv.max()) + 1
    n_r = int(r_inv.max()) + 1
    gamma_t = float(n) / float(max(1, n_m * n_r))

    def _compute_mi(mi: np.ndarray, ri: np.ndarray) -> Tuple[float, float]:
        joint = np.zeros((n_m, n_r), dtype=np.float64)
        np.add.at(joint, (mi, ri), 1.0)
        p_xy = joint / float(n)
        p_x = p_xy.sum(axis=1, keepdims=True)
        p_y = p_xy.sum(axis=0, keepdims=True)
        nz = p_xy > 0
        denom = (p_x @ p_y)[nz]
        i_plug = float(np.sum(p_xy[nz] * np.log2(p_xy[nz] / denom)))
        bias = float((n_m - 1) * (n_r - 1)) / (2.0 * float(n) * math.log(2.0))
        return i_plug, max(0.0, i_plug - bias)

    i_plug, i_mm = _compute_mi(m_inv, r_inv)

    # Vectorized permutation null distribution
    rng = np.random.default_rng(seed)
    null_vals = np.empty(n_perms, dtype=np.float64)
    for b in range(n_perms):
        r_perm = rng.permutation(r_inv)
        _, null_vals[b] = _compute_mi(m_inv, r_perm)

    null_ci99 = float(np.quantile(null_vals, 0.99)) if n_perms > 0 else 0.0
    p_val = float((np.sum(null_vals >= i_mm) + 1) / (n_perms + 1)) if n_perms > 0 else 1.0

    return {
        "i_mm": round(i_mm, 5),
        "i_plugin": round(i_plug, 5),
        "gamma_t": round(gamma_t, 4),
        "undersampled": bool(gamma_t < 5.0),
        "null_ci99": round(null_ci99, 5),
        "p_value": round(p_val, 5),
        "n_samples": n,
        "m_bins": n_m,
        "r_bins": n_r,
    }


def _norm_levenshtein(a: Sequence[int], b: Sequence[int]) -> float:
    la, lb = len(a), len(b)
    if la == 0 and lb == 0:
        return 0.0
    prev = list(range(lb + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * lb
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return float(prev[lb]) / float(max(la, lb))


def mantel_topographic_similarity(
    utterances: Sequence[Tuple[int, ...]],
    env_features: Sequence[Sequence[float]],
    quadrants: Sequence[int],
    min_freq: int = 3,
    n_perms: int = 1000,
    seed: int = 0,
) -> Dict[str, Any]:
    """Compute Mantel Spearman rho_top with both unrestricted and quadrant-block permutation p-values."""
    counts = Counter(utterances)
    # Aggregate mean environmental feature vector and modal quadrant per frequent utterance
    feat_buckets: Dict[Tuple[int, ...], List[np.ndarray]] = defaultdict(list)
    quad_buckets: Dict[Tuple[int, ...], List[int]] = defaultdict(list)
    for u, f, q in zip(utterances, env_features, quadrants):
        if counts[u] >= min_freq:
            feat_buckets[u].append(np.asarray(f, dtype=np.float64))
            quad_buckets[u].append(int(q))

    unique_u = sorted(feat_buckets.keys())
    k = len(unique_u)
    if k < 4:
        return {
            "rho_top": 0.0,
            "p_unrestricted": 1.0,
            "p_quadrant_block": 1.0,
            "n_types": k,
        }

    # Cap at 60 most frequent types for fast O(k^2) matrix permutations
    if k > 60:
        unique_u = sorted(unique_u, key=lambda u: counts[u], reverse=True)[:60]
        k = len(unique_u)

    mean_feats = np.vstack([np.mean(feat_buckets[u], axis=0) for u in unique_u])
    modal_quads = np.asarray([Counter(quad_buckets[u]).most_common(1)[0][0] for u in unique_u], dtype=np.int64)

    # Precompute pairwise morpheme edit distance and environmental Euclidean distance matrices
    d_morph = np.zeros((k, k), dtype=np.float64)
    for i in range(k):
        for j in range(i + 1, k):
            d = _norm_levenshtein(unique_u[i], unique_u[j])
            d_morph[i, j] = d_morph[j, i] = d

    diff = mean_feats[:, None, :] - mean_feats[None, :, :]
    d_env = np.linalg.norm(diff, axis=-1)

    iu = np.triu_indices(k, k=1)
    v_morph = d_morph[iu]
    v_env = d_env[iu]

    if np.std(v_morph) < 1e-12 or np.std(v_env) < 1e-12:
        return {
            "rho_top": 0.0,
            "p_unrestricted": 1.0,
            "p_quadrant_block": 1.0,
            "n_types": k,
        }

    # Rank-transform once for fast Pearson-on-ranks (= Spearman) across permutations
    r_morph = stats.rankdata(v_morph)
    r_morph_c = r_morph - r_morph.mean()
    r_morph_norm = float(np.linalg.norm(r_morph_c))

    def _spearman_from_mat(mat: np.ndarray) -> float:
        r_e = stats.rankdata(mat[iu])
        r_ec = r_e - r_e.mean()
        denom = r_morph_norm * float(np.linalg.norm(r_ec))
        return float(np.dot(r_morph_c, r_ec) / denom) if denom > 1e-12 else 0.0

    obs_rho = _spearman_from_mat(d_env)

    rng = np.random.default_rng(seed)
    ge_unres = 0
    ge_block = 0

    # Precompute index groups per quadrant for quadrant-block permutations
    quad_groups = [np.where(modal_quads == q)[0] for q in np.unique(modal_quads)]

    for _ in range(n_perms):
        p = rng.permutation(k)
        if _spearman_from_mat(d_env[np.ix_(p, p)]) >= obs_rho:
            ge_unres += 1

        pb = np.arange(k)
        for grp in quad_groups:
            if len(grp) > 1:
                pb[grp] = rng.permutation(grp)
        if _spearman_from_mat(d_env[np.ix_(pb, pb)]) >= obs_rho:
            ge_block += 1

    return {
        "rho_top": round(obs_rho, 5),
        "p_unrestricted": round((ge_unres + 1) / (n_perms + 1), 5),
        "p_quadrant_block": round((ge_block + 1) / (n_perms + 1), 5),
        "n_types": k,
    }


def gini_coefficient(values: Sequence[float]) -> float:
    arr = np.asarray(values, dtype=np.float64)
    if arr.size == 0:
        return 0.0
    arr = np.maximum(0.0, arr)
    total = float(arr.sum())
    if total <= 1e-12:
        return 0.0
    arr_sorted = np.sort(arr)
    n = arr_sorted.size
    idx = np.arange(1, n + 1, dtype=np.float64)
    return round(float((2.0 * np.sum(idx * arr_sorted)) / (n * total) - (n + 1.0) / n), 5)


def inter_quadrant_jsd(quadrant_utterances: Dict[int, Sequence[Tuple[int, ...]]]) -> Dict[str, Any]:
    """Mean pairwise Jensen-Shannon divergence (bits, in [0, 1]) across the 4 quadrants."""
    active_qs = [q for q, utts in sorted(quadrant_utterances.items()) if utts]
    if len(active_qs) < 2:
        return {"mean_d_js": 0.0, "pairs": {}}

    vocab = sorted({u for q in active_qs for u in quadrant_utterances[q]})
    v_idx = {u: i for i, u in enumerate(vocab)}
    dists: Dict[int, np.ndarray] = {}
    for q in active_qs:
        vec = np.zeros(len(vocab), dtype=np.float64)
        for u in quadrant_utterances[q]:
            vec[v_idx[u]] += 1.0
        dists[q] = vec / vec.sum()

    pair_scores: Dict[str, float] = {}
    for i in range(len(active_qs)):
        for j in range(i + 1, len(active_qs)):
            qa, qb = active_qs[i], active_qs[j]
            pa, pb = dists[qa], dists[qb]
            m = 0.5 * (pa + pb)
            nz_a = pa > 0
            nz_b = pb > 0
            kl_a = float(np.sum(pa[nz_a] * np.log2(pa[nz_a] / m[nz_a])))
            kl_b = float(np.sum(pb[nz_b] * np.log2(pb[nz_b] / m[nz_b])))
            js = max(0.0, min(1.0, 0.5 * (kl_a + kl_b)))
            pair_scores[f"q{qa}_q{qb}"] = round(js, 5)

    mean_js = float(np.mean(list(pair_scores.values()))) if pair_scores else 0.0
    return {"mean_d_js": round(mean_js, 5), "pairs": pair_scores}


def cliffs_delta(x: Sequence[float], y: Sequence[float]) -> float:
    """Non-parametric Cliff's delta effect size in [-1, 1] (Cliff 1993)."""
    ax = np.asarray(x, dtype=np.float64)
    ay = np.asarray(y, dtype=np.float64)
    if ax.size == 0 or ay.size == 0:
        return 0.0
    diff = ax[:, None] - ay[None, :]
    gt = np.sum(diff > 0)
    lt = np.sum(diff < 0)
    return round(float((gt - lt) / (ax.size * ay.size)), 5)


def rliable_iqm_ci(
    values: Sequence[float],
    n_bootstrap: int = 2000,
    seed: int = 0,
) -> Dict[str, float]:
    """Interquartile Mean (IQM) and stratified bootstrap 95% CI (Agarwal et al. 2021)."""
    arr = np.asarray(values, dtype=np.float64)
    if arr.size == 0:
        return {"iqm": 0.0, "ci_low": 0.0, "ci_high": 0.0, "median": 0.0}

    def _iqm(v: np.ndarray) -> float:
        s = np.sort(v)
        n = s.size
        lo = int(math.floor(0.25 * n))
        hi = max(lo + 1, int(math.ceil(0.75 * n)))
        return float(np.mean(s[lo:hi]))

    obs = _iqm(arr)
    rng = np.random.default_rng(seed)
    boots = np.empty(n_bootstrap, dtype=np.float64)
    for b in range(n_bootstrap):
        sample = rng.choice(arr, size=arr.size, replace=True)
        boots[b] = _iqm(sample)

    return {
        "iqm": round(obs, 5),
        "ci_low": round(float(np.quantile(boots, 0.025)), 5),
        "ci_high": round(float(np.quantile(boots, 0.975)), 5),
        "median": round(float(np.median(arr)), 5),
    }


def fdr_adjust(p_values: Sequence[float], method: str = "bh") -> List[float]:
    """Benjamini-Hochberg (bh, 1995) or Benjamini-Yekutieli (by, 2001) FDR q-values."""
    m = len(p_values)
    if m == 0:
        return []
    p = np.asarray(p_values, dtype=np.float64)
    order = np.argsort(p)
    ranks = np.arange(1, m + 1, dtype=np.float64)
    c_m = 1.0 if method == "bh" else float(np.sum(1.0 / ranks))
    q_sorted = p[order] * (m * c_m / ranks)
    # Enforce monotonicity from right to left
    q_sorted = np.minimum.accumulate(q_sorted[::-1])[::-1]
    q_sorted = np.clip(q_sorted, 0.0, 1.0)
    q = np.empty(m, dtype=np.float64)
    q[order] = q_sorted
    return [round(float(val), 6) for val in q]


def compare_two_arms(
    arm_a_vals: Sequence[float],
    arm_b_vals: Sequence[float],
    seed: int = 0,
) -> Dict[str, Any]:
    """Standardized MARL two-arm comparison: Mann-Whitney U, Cliff's delta, rliable IQM + 95% CI."""
    if len(arm_a_vals) < 2 or len(arm_b_vals) < 2:
        return {
            "u_stat": 0.0,
            "p_value": 1.0,
            "cliffs_delta": 0.0,
            "arm_a": rliable_iqm_ci(arm_a_vals, n_bootstrap=200, seed=seed),
            "arm_b": rliable_iqm_ci(arm_b_vals, n_bootstrap=200, seed=seed + 1),
        }
    res = stats.mannwhitneyu(arm_a_vals, arm_b_vals, alternative="two-sided")
    return {
        "u_stat": round(float(res.statistic), 4),
        "p_value": round(float(res.pvalue), 6),
        "cliffs_delta": cliffs_delta(arm_a_vals, arm_b_vals),
        "arm_a": rliable_iqm_ci(arm_a_vals, seed=seed),
        "arm_b": rliable_iqm_ci(arm_b_vals, seed=seed + 1),
    }


def evaluate_campaign_verdict(episode_summaries: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute automated H1-H7 Go/No-Go scorecard with BH-FDR & BY-FDR adjustments."""
    l1 = [e for e in episode_summaries if e.get("stage") in ("stage1a", "layer1")]
    spatial = [e for e in episode_summaries if e.get("stage") in ("stage1b", "spatial")]
    l2 = [e for e in episode_summaries if e.get("stage") in ("stage2", "layer2")]

    def _vals(rows: Sequence[Dict[str, Any]], arm: str, key: str) -> List[float]:
        return [float(r["final_metrics"].get(key, 0.0)) for r in rows if r.get("arm") == arm]

    h1_cmp = compare_two_arms(_vals(l1, "arm_a", "mvr"), _vals(l1, "arm_b", "mvr"), seed=11)
    h2_cmp = compare_two_arms(_vals(l1, "arm_a", "i_mm"), _vals(l1, "arm_b", "i_mm"), seed=12)
    h3_cmp = compare_two_arms(_vals(l1, "arm_a", "cfr"), _vals(l1, "arm_c", "cfr"), seed=13)

    # H4: Spatial dialect divergence vs finite vs infinite radius
    h4_finite = [float(r["final_metrics"].get("mean_d_js", 0.0)) for r in (l1 + spatial) if r.get("arm") == "arm_a" and float(r.get("r_comm", 3.5)) < 10.0]
    h4_inf = [float(r["final_metrics"].get("mean_d_js", 0.0)) for r in spatial if float(r.get("r_comm", 3.5)) >= 50.0]
    h4_cmp = compare_two_arms(h4_finite, h4_inf, seed=14)

    # H5: Kruskal-Wallis across the 5 languages on Arm A rho_top
    by_lang: Dict[str, List[float]] = defaultdict(list)
    for r in l1:
        if r.get("arm") == "arm_a":
            by_lang[r["lang"]].append(float(r["final_metrics"].get("rho_top", 0.0)))
    groups = [v for v in by_lang.values() if len(v) >= 2]
    if len(groups) >= 2:
        try:
            kw_stat, kw_p = stats.kruskal(*groups)
        except ValueError:
            kw_stat, kw_p = 0.0, 1.0
    else:
        kw_stat, kw_p = 0.0, 1.0

    # H6: Cultural transmission & shock recovery (Arm A vs Arm B post-turnover/shock recovery)
    h6_cmp = compare_two_arms(
        _vals(l1, "arm_a", "shock_recovery_score"),
        _vals(l1, "arm_b", "shock_recovery_score"),
        seed=16,
    )

    # H7: Layer 2 LLM Sovereign lift vs Layer 1 on Arm A CFR
    l1_a_cfr = _vals(l1, "arm_a", "cfr")
    l2_a_cfr = _vals(l2, "arm_a", "cfr")
    h7_cmp = compare_two_arms(l2_a_cfr, l1_a_cfr, seed=17)

    raw_ps = [
        h1_cmp["p_value"],
        h2_cmp["p_value"],
        h3_cmp["p_value"],
        h4_cmp["p_value"],
        round(float(kw_p), 6),
        h6_cmp["p_value"],
        h7_cmp["p_value"],
    ]
    q_bh = fdr_adjust(raw_ps, method="bh")
    q_by = fdr_adjust(raw_ps, method="by")

    def _status(p_by: float, delta: float, min_delta: float, has_data: bool = True) -> str:
        if not has_data:
            return "UNDERPOWERED"
        if p_by < 0.05 and delta >= min_delta:
            return "CONFIRMED"
        return "FALSIFIED"

    verdicts = {
        "H1": {
            "name": "Anti-Drift Structural Stability",
            "verdict": _status(q_by[0], h1_cmp["cliffs_delta"], 0.5, len(l1) >= 4),
            "p_raw": raw_ps[0],
            "q_bh": q_bh[0],
            "q_by": q_by[0],
            "detail": h1_cmp,
        },
        "H2": {
            "name": "Emergent Semantic Grounding",
            "verdict": _status(q_by[1], h2_cmp["cliffs_delta"], 0.3, len(l1) >= 4),
            "p_raw": raw_ps[1],
            "q_bh": q_bh[1],
            "q_by": q_by[1],
            "detail": h2_cmp,
        },
        "H3": {
            "name": "Capability-Gated Social Hierarchy",
            "verdict": _status(q_by[2], h3_cmp["cliffs_delta"], 0.2, len(l1) >= 4),
            "p_raw": raw_ps[2],
            "q_bh": q_bh[2],
            "q_by": q_by[2],
            "detail": h3_cmp,
        },
        "H4": {
            "name": "Spatial Attenuation & Geographic Dialects",
            "verdict": _status(q_by[3], h4_cmp["cliffs_delta"], 0.2, len(h4_inf) >= 2),
            "p_raw": raw_ps[3],
            "q_bh": q_bh[3],
            "q_by": q_by[3],
            "detail": h4_cmp,
        },
        "H5": {
            "name": "Five-Language Typological Sensitivity",
            "verdict": "UNDERPOWERED" if len(groups) < 2 else ("CONFIRMED" if q_by[4] < 0.05 else "FALSIFIED"),
            "p_raw": raw_ps[4],
            "q_bh": q_bh[4],
            "q_by": q_by[4],
            "kruskal_stat": round(float(kw_stat), 4),
            "per_language_iqm": {lang: rliable_iqm_ci(vals, n_bootstrap=500) for lang, vals in by_lang.items()},
        },
        "H6": {
            "name": "Cultural Transmission & Shock Resilience",
            "verdict": _status(q_by[5], h6_cmp["cliffs_delta"], 0.3, len(l1) >= 4),
            "p_raw": raw_ps[5],
            "q_bh": q_bh[5],
            "q_by": q_by[5],
            "detail": h6_cmp,
        },
        "H7": {
            "name": "Layer 2 LLM Sovereign Lift vs Prior Contamination",
            "verdict": _status(q_by[6], h7_cmp["cliffs_delta"], 0.2, len(l2_a_cfr) >= 2),
            "p_raw": raw_ps[6],
            "q_bh": q_bh[6],
            "q_by": q_by[6],
            "detail": h7_cmp,
        },
    }
    return {
        "n_episodes_total": len(episode_summaries),
        "n_layer1": len(l1),
        "n_spatial": len(spatial),
        "n_layer2": len(l2),
        "hypotheses": verdicts,
    }
