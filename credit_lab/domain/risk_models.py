"""Deterministic Quantitative Credit Risk Scorecards, Calibration, Drift & Fairness Audit.

Implements:
1. Weight-of-Evidence (WoE) / Information Value (IV) Logistic Scorecard (interpretable baseline).
2. Monotonic-Constrained Gradient Boosted Scorecard (HistGradientBoostingClassifier + Platt calibration).
3. Discrimination (ROC-AUC, Gini, KS), calibration (Brier), drift (PSI), exact additive feature
   attributions for top-4 adverse-action reason codes, and structural-proxy Fairness (AIR & Equalized Odds).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Mapping, Sequence, Tuple
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score

from credit_lab.domain.catalog import (
    ADVERSE_ACTION_CODES,
    FEATURE_NAMES,
    MONOTONIC_CONSTRAINTS,
)


def compute_ks_statistic(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Kolmogorov-Smirnov separation max|F_bad(s) - F_good(s)|."""
    order = np.argsort(y_prob)
    y_sorted = y_true[order]
    n_bad = max(1, int(np.sum(y_sorted == 1)))
    n_good = max(1, int(np.sum(y_sorted == 0)))
    cdf_bad = np.cumsum(y_sorted == 1) / n_bad
    cdf_good = np.cumsum(y_sorted == 0) / n_good
    return float(np.max(np.abs(cdf_bad - cdf_good)))


def compute_psi(expected: np.ndarray, actual: np.ndarray, n_bins: int = 10) -> float:
    """Population Stability Index across quantile bins of expected score distribution."""
    edges = np.quantile(expected, np.linspace(0.0, 1.0, n_bins + 1))
    edges[0] = -np.inf
    edges[-1] = np.inf
    # Deduplicate bin edges cleanly
    edges = np.unique(edges)
    if len(edges) < 3:
        return 0.0
    exp_counts, _ = np.histogram(expected, bins=edges)
    act_counts, _ = np.histogram(actual, bins=edges)
    exp_pct = np.clip(exp_counts / max(1, len(expected)), 1e-6, 1.0)
    act_pct = np.clip(act_counts / max(1, len(actual)), 1e-6, 1.0)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


@dataclass
class WoELogisticScorecard:
    """Interpretable WoE/IV binned Logistic Regression scorecard with PDO scaling."""

    bin_edges: List[np.ndarray]
    woe_tables: List[np.ndarray]
    iv_by_feature: Dict[str, float]
    model: LogisticRegression
    pdo: float = 40.0
    base_score: float = 600.0
    base_odds: float = 19.0  # 5% default odds (19 good : 1 bad)

    def transform_woe(self, x_mat: np.ndarray) -> np.ndarray:
        out = np.zeros_like(x_mat, dtype=np.float64)
        for j in range(x_mat.shape[1]):
            idx = np.clip(
                np.searchsorted(self.bin_edges[j], x_mat[:, j], side="right") - 1,
                0,
                len(self.woe_tables[j]) - 1,
            )
            out[:, j] = self.woe_tables[j][idx]
        return out

    def predict_pd(self, x_mat: np.ndarray) -> np.ndarray:
        x_woe = self.transform_woe(x_mat)
        probs = self.model.predict_proba(x_woe)[:, 1]
        return np.clip(probs, 1e-4, 0.999)

    def predict_score_points(self, pd_vec: np.ndarray) -> np.ndarray:
        p = np.clip(pd_vec, 1e-4, 0.999)
        odds = (1.0 - p) / p
        factor = self.pdo / np.log(2.0)
        offset = self.base_score - factor * np.log(self.base_odds)
        return np.round(offset + factor * np.log(odds), 1)

    def feature_logodds_contributions(self, x_row: np.ndarray) -> Dict[str, float]:
        """Exact additive log-odds contribution per feature (positive => increases default risk)."""
        x_woe = self.transform_woe(x_row.reshape(1, -1))[0]
        coefs = self.model.coef_[0]
        return {
            fname: round(float(coefs[j] * x_woe[j]), 5)
            for j, fname in enumerate(FEATURE_NAMES)
        }


def fit_woe_logistic_scorecard(
    x_train: np.ndarray,
    y_train: np.ndarray,
    n_bins: int = 6,
) -> WoELogisticScorecard:
    """Fit WoE/IV tables and L2-regularized Logistic Regression on non-fraud training cohort."""
    bin_edges: List[np.ndarray] = []
    woe_tables: List[np.ndarray] = []
    iv_by_feature: Dict[str, float] = {}

    total_bad = max(1.0, float(np.sum(y_train == 1)))
    total_good = max(1.0, float(np.sum(y_train == 0)))

    for j, fname in enumerate(FEATURE_NAMES):
        col = x_train[:, j]
        qs = np.quantile(col, np.linspace(0.0, 1.0, n_bins + 1))
        edges = np.unique(qs)
        if len(edges) < 3:
            edges = np.array([-np.inf, float(np.median(col)), np.inf], dtype=np.float64)
        else:
            edges[0] = -np.inf
            edges[-1] = np.inf

        bin_idx = np.clip(np.searchsorted(edges, col, side="right") - 1, 0, len(edges) - 2)
        n_actual_bins = len(edges) - 1
        woes = np.zeros(n_actual_bins, dtype=np.float64)
        iv = 0.0
        for b in range(n_actual_bins):
            mask = bin_idx == b
            b_bad = float(np.sum(y_train[mask] == 1)) + 0.5
            b_good = float(np.sum(y_train[mask] == 0)) + 0.5
            p_bad = b_bad / (total_bad + 0.5 * n_actual_bins)
            p_good = b_good / (total_good + 0.5 * n_actual_bins)
            # Positive WoE => higher bad share relative to good share (aligned with default log-odds)
            woe = float(np.log(p_bad / p_good))
            woes[b] = woe
            iv += (p_bad - p_good) * woe

        bin_edges.append(edges)
        woe_tables.append(woes)
        iv_by_feature[fname] = round(float(iv), 4)

    temp = WoELogisticScorecard(
        bin_edges=bin_edges,
        woe_tables=woe_tables,
        iv_by_feature=iv_by_feature,
        model=LogisticRegression(C=0.6, max_iter=500),
    )
    x_woe = temp.transform_woe(x_train)
    temp.model.fit(x_woe, y_train)
    return temp


@dataclass
class MonotonicGbdtScorecard:
    """Monotonic-Constrained HistGradientBoostingClassifier with Platt sigmoid calibration."""

    gbdt: HistGradientBoostingClassifier
    platt_calibrator: LogisticRegression
    feature_medians: np.ndarray

    def predict_pd(self, x_mat: np.ndarray) -> np.ndarray:
        raw_p = np.clip(self.gbdt.predict_proba(x_mat)[:, 1], 1e-5, 1.0 - 1e-5)
        raw_logit = np.log(raw_p / (1.0 - raw_p)).reshape(-1, 1)
        cal_p = self.platt_calibrator.predict_proba(raw_logit)[:, 1]
        return np.clip(cal_p, 1e-4, 0.999)

    def single_row_attributions(self, x_row: np.ndarray) -> Dict[str, float]:
        """Reference-baseline marginal log-odds attribution per feature (monotone-consistent)."""
        base_p = float(self.predict_pd(x_row.reshape(1, -1))[0])
        base_logit = float(np.log(base_p / (1.0 - base_p)))
        contribs: Dict[str, float] = {}
        for j, fname in enumerate(FEATURE_NAMES):
            cf = x_row.copy()
            cf[j] = self.feature_medians[j]
            cf_p = float(self.predict_pd(cf.reshape(1, -1))[0])
            cf_logit = float(np.log(cf_p / (1.0 - cf_p)))
            # Positive value => this feature increases default risk relative to cohort median
            contribs[fname] = round(base_logit - cf_logit, 5)
        return contribs


def fit_monotonic_gbdt_scorecard(
    x_train: np.ndarray,
    y_train: np.ndarray,
    seed: int = 20260601,
) -> MonotonicGbdtScorecard:
    """Fit monotonic-constrained GBDT on 80% of training data and Platt-calibrate on 20%."""
    n = len(y_train)
    split = int(round(n * 0.80))
    x_fit, y_fit = x_train[:split], y_train[:split]
    x_cal, y_cal = x_train[split:], y_train[split:]

    gbdt = HistGradientBoostingClassifier(
        max_iter=160,
        max_depth=4,
        learning_rate=0.055,
        min_samples_leaf=45,
        l2_regularization=2.5,
        monotonic_cst=list(MONOTONIC_CONSTRAINTS),
        random_state=seed,
    )
    gbdt.fit(x_fit, y_fit)

    cal_raw_p = np.clip(gbdt.predict_proba(x_cal)[:, 1], 1e-5, 1.0 - 1e-5)
    cal_logit = np.log(cal_raw_p / (1.0 - cal_raw_p)).reshape(-1, 1)
    platt = LogisticRegression(C=10.0, max_iter=300)
    platt.fit(cal_logit, y_cal)

    return MonotonicGbdtScorecard(
        gbdt=gbdt,
        platt_calibrator=platt,
        feature_medians=np.median(x_train, axis=0),
    )


def top_adverse_action_reasons(
    attributions: Mapping[str, float],
    veto_codes: Sequence[str] = (),
    top_k: int = 4,
) -> List[Dict[str, str]]:
    """Return top-k deterministic French + English adverse-action reason codes."""
    reasons: List[Dict[str, str]] = []
    for vcode in veto_codes:
        entry = ADVERSE_ACTION_CODES.get(vcode)
        if entry:
            reasons.append({"code": vcode, "en": entry["en"], "fr": entry["fr"], "impact": "HARD_VETO"})

    ranked = sorted(
        ((fname, float(val)) for fname, val in attributions.items() if float(val) > 0.0),
        key=lambda item: item[1],
        reverse=True,
    )
    for fname, val in ranked:
        if len(reasons) >= top_k:
            break
        entry = ADVERSE_ACTION_CODES.get(fname)
        if entry:
            reasons.append({
                "code": fname.upper(),
                "en": entry["en"],
                "fr": entry["fr"],
                "impact": f"+{val:.3f} log-odds",
            })
    return reasons[:top_k]


def evaluate_scorecard_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    train_prob: np.ndarray,
) -> Dict[str, float]:
    """Compute AUC, Gini, KS, Brier score, PSI drift, and mean predicted vs. actual default rate."""
    auc = float(roc_auc_score(y_true, y_prob))
    gini = 2.0 * auc - 1.0
    ks = compute_ks_statistic(y_true, y_prob)
    brier = float(brier_score_loss(y_true, y_prob))
    psi = compute_psi(train_prob, y_prob)
    return {
        "roc_auc": round(auc, 4),
        "gini": round(gini, 4),
        "ks_stat": round(ks, 4),
        "brier_score": round(brier, 5),
        "psi_drift": round(psi, 5),
        "mean_predicted_pd_pct": round(100.0 * float(np.mean(y_prob)), 2),
        "observed_default_rate_pct": round(100.0 * float(np.mean(y_true)), 2),
    }


def evaluate_fairness_audit(
    records: Sequence[Mapping[str, object]],
    approved_flags: np.ndarray,
    y_true: np.ndarray,
) -> Dict[str, Dict[str, float]]:
    """Audit Adverse Impact Ratio (AIR) and Equalized Odds across structural proxies (Rural/USSD)."""
    def _group_audit(mask_unpriv: np.ndarray, mask_priv: np.ndarray) -> Dict[str, float]:
        rate_u = float(np.mean(approved_flags[mask_unpriv])) if np.any(mask_unpriv) else 0.0
        rate_p = float(np.mean(approved_flags[mask_priv])) if np.any(mask_priv) else 1e-6
        air = rate_u / max(1e-6, rate_p)
        # Equalized odds: approval rate among true non-defaulters (y=0) and true defaulters (y=1)
        u_good = mask_unpriv & (y_true == 0)
        p_good = mask_priv & (y_true == 0)
        u_bad = mask_unpriv & (y_true == 1)
        p_bad = mask_priv & (y_true == 1)
        tpr_u = float(np.mean(approved_flags[u_good])) if np.any(u_good) else 0.0
        tpr_p = float(np.mean(approved_flags[p_good])) if np.any(p_good) else 0.0
        fpr_u = float(np.mean(approved_flags[u_bad])) if np.any(u_bad) else 0.0
        fpr_p = float(np.mean(approved_flags[p_bad])) if np.any(p_bad) else 0.0
        return {
            "unprivileged_approval_pct": round(100.0 * rate_u, 2),
            "privileged_approval_pct": round(100.0 * rate_p, 2),
            "adverse_impact_ratio": round(air, 4),
            "eo_tpr_gap_pct": round(100.0 * abs(tpr_u - tpr_p), 2),
            "eo_fpr_gap_pct": round(100.0 * abs(fpr_u - fpr_p), 2),
        }

    is_rural = np.array([r["urban_rural"] == "rural" for r in records], dtype=bool)
    is_ussd = np.array([r["channel"] == "ussd_feature_phone" for r in records], dtype=bool)
    non_fraud = np.array([not bool(r["is_fraud_ring"]) for r in records], dtype=bool)

    return {
        "rural_vs_urban": _group_audit(is_rural & non_fraud, (~is_rural) & non_fraud),
        "ussd_vs_smartphone": _group_audit(is_ussd & non_fraud, (~is_ussd) & non_fraud),
    }


def verify_monotonicity_empirically(
    gbdt_card: MonotonicGbdtScorecard,
    x_sample: np.ndarray,
) -> Dict[str, object]:
    """Perturb each feature upward across a sample and confirm zero monotonicity violations."""
    violations = 0
    checks = 0
    for j, direction in enumerate(MONOTONIC_CONSTRAINTS):
        step = max(1e-3, float(np.std(x_sample[:, j])) * 0.5)
        x_up = x_sample.copy()
        x_up[:, j] = x_up[:, j] + step
        p_base = gbdt_card.predict_pd(x_sample)
        p_up = gbdt_card.predict_pd(x_up)
        checks += len(p_base)
        if direction == +1:
            violations += int(np.sum(p_up < p_base - 1e-9))
        elif direction == -1:
            violations += int(np.sum(p_up > p_base + 1e-9))
    return {
        "perturbation_checks": checks,
        "monotonicity_violations": violations,
        "strictly_monotone": violations == 0,
    }
