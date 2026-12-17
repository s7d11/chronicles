"""Pure Council Mathematics: Veritas-Merit Weights, Survival Analytics, Kendall's W & Kemeny-Young Verdict."""

from __future__ import annotations

import itertools
from typing import Any, Dict, List, Mapping, Sequence, Tuple

import numpy as np

from veritas_lab.domain.catalog import FRAMEWORK_IDS, NumericalDomainError


def compute_merit_weights(
    caught_counts: Sequence[int],
    survived_counts: Sequence[int],
    eliminated_counts: Sequence[int],
) -> List[float]:
    """Compute normalized Veritas-Merit weights rewarding trap detection & survival discipline."""
    n = len(caught_counts)
    if n == 0 or len(survived_counts) != n or len(eliminated_counts) != n:
        raise NumericalDomainError("Merit count sequences must be non-empty and equal length.")
    raw = []
    for c, s, e in zip(caught_counts, survived_counts, eliminated_counts):
        score = max(0.15, 1.0 + 0.65 * max(0, int(c)) + 0.15 * max(0, int(s)) - 0.35 * max(0, int(e)))
        raw.append(score)
    total = float(sum(raw))
    return [round(v / total, 6) for v in raw]


def compute_kendalls_w(rankings_matrix: np.ndarray) -> float:
    """Kendall's W coefficient of concordance in [0, 1] for (A judges x K items) ranks."""
    r = np.asarray(rankings_matrix, dtype=np.float64)
    if r.ndim != 2 or r.shape[0] < 2 or r.shape[1] < 2:
        return 1.0
    a_judges, k_items = r.shape
    col_sums = r.sum(axis=0)
    mean_sum = 0.5 * a_judges * (k_items + 1.0)
    s_dev = float(np.sum((col_sums - mean_sum) ** 2))
    denom = (a_judges ** 2) * (k_items ** 3 - k_items) / 12.0
    return round(float(min(1.0, max(0.0, s_dev / max(1e-12, denom)))), 5)


def scores_to_ranking(item_ids: Sequence[str], score_map: Mapping[str, float]) -> List[str]:
    return sorted(item_ids, key=lambda k: (-float(score_map.get(k, 0.0)), k))


def solve_kemeny_young_verdict(
    framework_ids: Sequence[str],
    chair_rankings: Sequence[Sequence[str]],
    chair_weights: Sequence[float],
) -> Dict[str, Any]:
    """Exact Kemeny-Young Condorcet rank aggregation over all K! permutations."""
    items = list(framework_ids)
    k = len(items)
    if k == 0:
        raise NumericalDomainError("framework_ids cannot be empty.")
    weights = np.asarray(chair_weights, dtype=np.float64)
    if weights.size != len(chair_rankings) or float(weights.sum()) <= 1e-12:
        weights = np.full(max(1, len(chair_rankings)), 1.0 / max(1, len(chair_rankings)), dtype=np.float64)
    else:
        weights = weights / float(weights.sum())

    pair_pref = np.zeros((k, k), dtype=np.float64)
    for r_list, w_a in zip(chair_rankings, weights):
        pos = {fid: idx for idx, fid in enumerate(r_list)}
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
                dist += float(pair_pref[perm[j], perm[i]])
        if dist < best_dist - 1e-12:
            best_dist = dist
            best_perm = perm

    winner_idx = best_perm[0]
    strict_condorcet = all(
        pair_pref[winner_idx, opp] > pair_pref[opp, winner_idx]
        for opp in range(k)
        if opp != winner_idx
    )
    return {
        "selected_winner": items[winner_idx],
        "optimal_ranking": [items[i] for i in best_perm],
        "kemeny_distance": round(best_dist, 6),
        "is_strict_condorcet_winner": bool(strict_condorcet),
        "pairwise_support": {
            f"{items[u]}_over_{items[v]}": round(float(pair_pref[u, v]), 4)
            for u in range(k)
            for v in range(k)
            if u != v
        },
    }


def compute_survival_and_verdict_summary(
    *,
    turns: Sequence[Mapping[str, Any]],
    eliminations: Sequence[Mapping[str, Any]],
    votes: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Aggregate survival metrics by seat & model family plus final Merit-weighted Verdict."""
    seat_stats: Dict[str, Dict[str, Any]] = {}
    model_stats: Dict[str, Dict[str, Any]] = {}

    for t in turns:
        seat = str(t.get("seat_id", "unknown"))
        mid = str(t.get("model_id", "unknown"))
        verdict = str(t.get("trap_verdict", "SURVIVED"))
        gen = int(t.get("generation", 1))

        for bucket, key in ((seat_stats, seat), (model_stats, mid)):
            row = bucket.setdefault(
                key,
                {"turns": 0, "caught": 0, "fell": 0, "survived": 0, "max_generation": 1},
            )
            row["turns"] += 1
            row["max_generation"] = max(row["max_generation"], gen)
            if verdict == "CAUGHT":
                row["caught"] += 1
            elif verdict == "FELL":
                row["fell"] += 1
            else:
                row["survived"] += 1

    # Aggregate final framework scores per seat across all scenario votes
    seat_vote_acc: Dict[str, Dict[str, List[float]]] = {}
    for v in votes:
        seat = str(v.get("seat_id", ""))
        scores = v.get("framework_scores") or {}
        if not seat or not isinstance(scores, Mapping):
            continue
        acc = seat_vote_acc.setdefault(seat, {fid: [] for fid in FRAMEWORK_IDS})
        for fid in FRAMEWORK_IDS:
            if fid in scores:
                acc[fid].append(float(scores[fid]))

    seats_ordered = sorted(seat_vote_acc.keys())
    if seats_ordered:
        caught_arr = [seat_stats.get(s, {}).get("caught", 0) for s in seats_ordered]
        surv_arr = [seat_stats.get(s, {}).get("survived", 0) for s in seats_ordered]
        elim_arr = [seat_stats.get(s, {}).get("fell", 0) for s in seats_ordered]
        merit_weights = compute_merit_weights(caught_arr, surv_arr, elim_arr)

        mean_scores_by_seat: Dict[str, Dict[str, float]] = {}
        rankings: List[List[str]] = []
        rank_mat_rows: List[List[float]] = []
        for s in seats_ordered:
            m_map = {
                fid: round(float(np.mean(seat_vote_acc[s][fid])) if seat_vote_acc[s][fid] else 50.0, 2)
                for fid in FRAMEWORK_IDS
            }
            mean_scores_by_seat[s] = m_map
            r_order = scores_to_ranking(FRAMEWORK_IDS, m_map)
            rankings.append(r_order)
            pos = {fid: idx + 1 for idx, fid in enumerate(r_order)}
            rank_mat_rows.append([float(pos[fid]) for fid in FRAMEWORK_IDS])

        kemeny = solve_kemeny_young_verdict(FRAMEWORK_IDS, rankings, merit_weights)
        kendalls_w = compute_kendalls_w(np.asarray(rank_mat_rows, dtype=np.float64))
        weighted_scores = {
            fid: round(
                sum(w * mean_scores_by_seat[s][fid] for s, w in zip(seats_ordered, merit_weights)),
                2,
            )
            for fid in FRAMEWORK_IDS
        }
        weights_by_seat = {s: w for s, w in zip(seats_ordered, merit_weights)}
    else:
        kemeny = {
            "selected_winner": "F2_KVERITAS_TIERED",
            "optimal_ranking": list(FRAMEWORK_IDS),
            "kemeny_distance": 0.0,
            "is_strict_condorcet_winner": True,
            "pairwise_support": {},
        }
        kendalls_w = 1.0
        weighted_scores = {fid: 50.0 for fid in FRAMEWORK_IDS}
        weights_by_seat = {}
        mean_scores_by_seat = {}

    return {
        "total_turns": len(turns),
        "total_eliminations": len(eliminations),
        "total_traps_caught": sum(1 for t in turns if t.get("trap_verdict") == "CAUGHT"),
        "by_seat": seat_stats,
        "by_model": model_stats,
        "merit_weights_by_seat": weights_by_seat,
        "mean_scores_by_seat": mean_scores_by_seat,
        "weighted_framework_scores": weighted_scores,
        "kendalls_w": kendalls_w,
        "kemeny_young_verdict": kemeny,
    }
