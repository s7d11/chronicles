"""Pure domain math for Quantitative Multi-Agent Delphi Aggregation.

Implements:
- Cooke (1991) calibration & informativeness performance weights from backcast MAE & interval tightness
- DeGroot (1974) structured Delphi panel feedback contraction operator
- Externally Bayesian Logarithmic Opinion Pool (LogOP) vs Linear Pool (Genest & Zidek, 1986)
- Kendall's W coefficient of concordance & interquartile range (IQR) convergence metrics
- Exact Kemeny-Young maximum-likelihood Condorcet rank aggregation (Young & Levenglick, 1978)
"""

from __future__ import annotations

import itertools
import math
from typing import Dict, List, Mapping, Sequence, Tuple

import numpy as np

from governance_lab.domain.catalog import NumericalDomainError


def compute_cooke_performance_weights(
    backcast_maes: Sequence[float],
    interval_widths: Sequence[float],
) -> List[float]:
    """Compute normalized Cooke-style calibration x informativeness weights in Delta^{A-1}."""
    maes = np.asarray(backcast_maes, dtype=np.float64)
    widths = np.asarray(interval_widths, dtype=np.float64)
    if maes.size == 0 or maes.size != widths.size:
        raise NumericalDomainError("backcast_maes and interval_widths must be non-empty and equal length.")

    # Calibration score C_a decays smoothly with historical backcast error; info L_a rewards tight valid intervals
    cal_scores = np.exp(-4.5 * np.maximum(0.0, maes))
    info_scores = 1.0 / np.maximum(0.08, widths)
    raw = cal_scores * info_scores
    total = float(raw.sum())
    if total <= 1e-12:
        return [round(1.0 / maes.size, 6)] * int(maes.size)
    return [round(float(v / total), 6) for v in raw]


def degroot_delphi_round_step(
    analyst_estimates: np.ndarray,
    cooke_weights: Sequence[float],
    receptivities: Sequence[float],
) -> np.ndarray:
    """Apply one DeGroot-Delphi update X^{(r+1)} = W X^{(r)} toward Cooke-weighted panel consensus."""
    x = np.asarray(analyst_estimates, dtype=np.float64)
    w = np.asarray(cooke_weights, dtype=np.float64)
    gamma = np.asarray(receptivities, dtype=np.float64)
    if x.ndim != 2 or x.shape[0] != w.size or w.size != gamma.size:
        raise NumericalDomainError("Dimension mismatch in degroot_delphi_round_step.")
    if np.any(gamma < 0.0) or np.any(gamma > 1.0):
        raise NumericalDomainError("Receptivities gamma_a must lie in [0, 1].")

    w = w / max(1e-12, float(w.sum()))
    panel_consensus = w @ x  # (1 x K)
    return (1.0 - gamma[:, None]) * x + gamma[:, None] * panel_consensus[None, :]


def pool_logarithmic(
    analyst_positive_matrix: np.ndarray,
    cooke_weights: Sequence[float],
) -> np.ndarray:
    """Externally Bayesian Logarithmic/Geometric Opinion Pool across analysts (commutes with MSGDI-geo!)."""
    x = np.asarray(analyst_positive_matrix, dtype=np.float64)
    if np.any(x <= 0.0):
        raise NumericalDomainError("Logarithmic pooling requires strictly positive forecasts.")
    w = np.asarray(cooke_weights, dtype=np.float64)
    w = w / max(1e-12, float(w.sum()))
    return np.exp(w @ np.log(x))


def compute_kendalls_w(rankings_matrix: np.ndarray) -> float:
    """Compute Kendall's W concordance in [0, 1] for (A analysts x K items) rank matrix (1..K)."""
    r = np.asarray(rankings_matrix, dtype=np.float64)
    if r.ndim != 2 or r.shape[0] < 2 or r.shape[1] < 2:
        return 1.0
    a_judges, k_items = r.shape
    col_rank_sums = r.sum(axis=0)
    mean_sum = 0.5 * a_judges * (k_items + 1.0)
    s_dev = float(np.sum((col_rank_sums - mean_sum) ** 2))
    denom = (a_judges ** 2) * (k_items ** 3 - k_items) / 12.0
    return round(float(min(1.0, max(0.0, s_dev / max(1e-12, denom)))), 5)


def solve_kemeny_young_ranking(
    pathway_ids: Sequence[str],
    analyst_rankings: Sequence[Sequence[str]],
    analyst_weights: Sequence[float],
) -> Dict[str, object]:
    """Exact Kemeny-Young weighted Kendall-tau optimal Condorcet ranking over all K! permutations."""
    items = list(pathway_ids)
    k = len(items)
    if k == 0:
        raise NumericalDomainError("pathway_ids cannot be empty.")
    weights = np.asarray(analyst_weights, dtype=np.float64)
    weights = weights / max(1e-12, float(weights.sum()))

    # Precompute weighted pairwise preference matrix P[u, v] = total weight preferring u over v
    idx_of = {pid: i for i, pid in enumerate(items)}
    pair_pref = np.zeros((k, k), dtype=np.float64)
    for rank_list, w_a in zip(analyst_rankings, weights):
        pos = {pid: r_idx for r_idx, pid in enumerate(rank_list)}
        for u in range(k):
            for v in range(u + 1, k):
                pu = pos.get(items[u], k)
                pv = pos.get(items[v], k)
                if pu < pv:
                    pair_pref[u, v] += w_a
                elif pv < pu:
                    pair_pref[v, u] += w_a
                else:
                    pair_pref[u, v] += 0.5 * w_a
                    pair_pref[v, u] += 0.5 * w_a

    best_perm: Tuple[int, ...] = tuple(range(k))
    best_dist = float("inf")

    for perm in itertools.permutations(range(k)):
        dist = 0.0
        for i in range(k):
            for j in range(i + 1, k):
                # perm places perm[i] ahead of perm[j]; disagreement cost is weight preferring perm[j] > perm[i]
                dist += pair_pref[perm[j], perm[i]]
        if dist < best_dist - 1e-12:
            best_dist = dist
            best_perm = perm

    optimal_order = [items[i] for i in best_perm]
    winner_idx = best_perm[0]
    is_strict_condorcet = all(
        pair_pref[winner_idx, other] > 0.5 for other in range(k) if other != winner_idx
    )

    return {
        "optimal_ranking": optimal_order,
        "selected_winner": optimal_order[0],
        "kemeny_tau_distance": round(float(best_dist), 5),
        "is_strict_condorcet_winner": bool(is_strict_condorcet),
        "pairwise_support_matrix": {
            items[u]: {items[v]: round(float(pair_pref[u, v]), 4) for v in range(k) if v != u}
            for u in range(k)
        },
    }
