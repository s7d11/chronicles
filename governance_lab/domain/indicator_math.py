"""Pure domain math for MSGDI-60, Live Sovereign Debt Clock, and Dual-Labor Informality Index.

Implements:
- Polarity-aligned goalpost normalization into [epsilon, 1]
- Linear vs Non-Compensatory Geometric aggregation + Cartwright-Field bottleneck gap
- Shannon Entropy objective weighting (Hwang & Yoon, 1981)
- Benefit-of-the-Doubt (BoD) / DEA endogenous LP weighting (Cherchye et al., 2007)
- Hierarchical 60-indicator -> 8-subdomain -> 4-macro-pillar aggregation + Monte Carlo bands
- Live Sovereign Debt Clock parameterization & Dual-Labor / Youth-NEET decomposition
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Mapping, Sequence, Tuple

import numpy as np
from scipy.optimize import linprog

from governance_lab.domain.catalog import (
     MACRO_PILLARS,
    MSGDI_60_CATALOG,
    IndicatorSpec,
    NumericalDomainError,
    SUBDOMAINS,
)

DEFAULT_FLOOR_EPSILON = 0.02
SECONDS_PER_JULIAN_YEAR = 31_557_600.0
FCFA_PER_EUR_FIXED_PARITY = 655.957


def normalize_goalpost(
    raw_value: float,
    spec: IndicatorSpec,
    floor_epsilon: float = DEFAULT_FLOOR_EPSILON,
) -> float:
    """Map raw indicator value into [floor_epsilon, 1.0] respecting indicator polarity."""
    span = spec.upper_goalpost - spec.lower_goalpost
    if span <= 0.0:
        raise NumericalDomainError(f"Invalid goalposts for {spec.code}: {spec.lower_goalpost} >= {spec.upper_goalpost}")
    if not (0.0 < floor_epsilon < 1.0):
        raise NumericalDomainError(f"floor_epsilon must lie in (0, 1), got {floor_epsilon}")

    clipped = min(spec.upper_goalpost, max(spec.lower_goalpost, float(raw_value)))
    if spec.polarity >= 0:
        unit = (clipped - spec.lower_goalpost) / span
    else:
        unit = (spec.upper_goalpost - clipped) / span
    return float(floor_epsilon + (1.0 - floor_epsilon) * unit)


def aggregate_linear(scores: Sequence[float], weights: Sequence[float]) -> float:
    arr_x = np.asarray(scores, dtype=np.float64)
    arr_w = _validated_simplex_weights(weights, arr_x.size)
    return float(np.dot(arr_w, arr_x))


def aggregate_geometric(scores: Sequence[float], weights: Sequence[float]) -> float:
    arr_x = np.asarray(scores, dtype=np.float64)
    if np.any(arr_x <= 0.0):
        raise NumericalDomainError("Geometric aggregation requires strictly positive normalized scores.")
    arr_w = _validated_simplex_weights(weights, arr_x.size)
    return float(np.exp(np.dot(arr_w, np.log(arr_x))))


def cartwright_field_bottleneck_bounds(
    scores: Sequence[float],
    weights: Sequence[float],
) -> Dict[str, float]:
    """Compute exact AM-GM bottleneck penalty and Cartwright-Field (1978) lower/upper bounds."""
    arr_x = np.asarray(scores, dtype=np.float64)
    arr_w = _validated_simplex_weights(weights, arr_x.size)
    if np.any(arr_x <= 0.0):
        raise NumericalDomainError("Cartwright-Field bounds require strictly positive scores.")

    lin_val = float(np.dot(arr_w, arr_x))
    geo_val = float(np.exp(np.dot(arr_w, np.log(arr_x))))
    variance_w = float(np.dot(arr_w, (arr_x - lin_val) ** 2))
    m_min = float(np.min(arr_x))
    m_max = float(np.max(arr_x))
    lower = variance_w / (2.0 * m_max)
    upper = variance_w / (2.0 * m_min)
    return {
        "linear": round(lin_val, 6),
        "geometric": round(geo_val, 6),
        "bottleneck_penalty": round(lin_val - geo_val, 6),
        "weighted_variance": round(variance_w, 6),
        "cf_lower_bound": round(lower, 6),
        "cf_upper_bound": round(upper, 6),
    }


def compute_shannon_entropy_weights(matrix: np.ndarray) -> np.ndarray:
    """Objective Shannon entropy weights across an (N_years x D_dims) positive matrix."""
    x = np.asarray(matrix, dtype=np.float64)
    if x.ndim != 2 or x.shape[0] < 2 or x.shape[1] < 1:
        raise NumericalDomainError(f"Entropy weighting requires (N>=2, D>=1) matrix, got {x.shape}")
    if np.any(x < 0.0):
        raise NumericalDomainError("Entropy weighting requires non-negative normalized scores.")

    n_rows, n_cols = x.shape
    col_sums = x.sum(axis=0, keepdims=True)
    col_sums = np.where(col_sums <= 1e-12, 1.0, col_sums)
    probs = x / col_sums
    with np.errstate(divide="ignore", invalid="ignore"):
        log_p = np.where(probs > 1e-15, np.log(probs), 0.0)
    entropies = -np.sum(probs * log_p, axis=0) / math.log(float(n_rows))
    divergences = np.maximum(0.0, 1.0 - entropies)
    div_sum = float(divergences.sum())
    if div_sum <= 1e-12:
        return np.full(n_cols, 1.0 / float(n_cols), dtype=np.float64)
    return divergences / div_sum


def solve_benefit_of_doubt_scores(
    matrix: np.ndarray,
    min_pie_share: float = 0.10,
    max_pie_share: float = 0.55,
) -> np.ndarray:
    """Solve Cherchye et al. (2007) Benefit-of-the-Doubt LP for each row t in (N x D) matrix."""
    x = np.asarray(matrix, dtype=np.float64)
    if x.ndim != 2 or np.any(x <= 0.0):
        raise NumericalDomainError("Benefit-of-the-Doubt DEA requires a 2D strictly positive matrix.")
    n_rows, n_cols = x.shape
    scores = np.zeros(n_rows, dtype=np.float64)

    for t0 in range(n_rows):
        x0 = x[t0]
        # Maximize w . x0  <=>  minimize -w . x0
        c_obj = -x0.copy()
        a_ub_list: List[np.ndarray] = [x.copy()]
        b_ub_list: List[np.ndarray] = [np.ones(n_rows, dtype=np.float64)]

        # Pie-share bounds: min_share * (w . x0) <= w_d * x0_d <= max_share * (w . x0)
        if 0.0 < min_pie_share < (1.0 / n_cols) + 1e-6 and max_pie_share > (1.0 / n_cols):
            low_rows = np.zeros((n_cols, n_cols), dtype=np.float64)
            high_rows = np.zeros((n_cols, n_cols), dtype=np.float64)
            for d in range(n_cols):
                # min_share * sum_k w_k x0_k - w_d x0_d <= 0
                low_rows[d, :] = min_pie_share * x0
                low_rows[d, d] -= x0[d]
                # w_d x0_d - max_share * sum_k w_k x0_k <= 0
                high_rows[d, :] = -max_pie_share * x0
                high_rows[d, d] += x0[d]
            a_ub_list.extend([low_rows, high_rows])
            b_ub_list.extend([np.zeros(n_cols), np.zeros(n_cols)])

        a_ub = np.vstack(a_ub_list)
        b_ub = np.concatenate(b_ub_list)
        res = linprog(c_obj, A_ub=a_ub, b_ub=b_ub, bounds=[(0.0, None)] * n_cols, method="highs")
        if res.success and res.fun is not None:
            scores[t0] = float(min(1.0, max(0.0, -res.fun)))
        else:
            scores[t0] = float(np.mean(x0) / np.max(np.mean(x, axis=1)))
    return scores


@dataclass(frozen=True)
class DebtClockParameters:
    anchor_year: int
    anchor_iso_timestamp: str
    total_debt_fcfa_bn: float
    total_debt_usd_bn: float
    external_debt_usd_bn: float
    domestic_umoa_debt_usd_bn: float
    domestic_umoa_share_pct: float
    debt_to_gdp_pct: float
    uemoa_ceiling_pct: float
    annual_borrowing_fcfa_bn: float
    accrual_fcfa_per_second: float
    accrual_usd_per_second: float
    population_anchor: int
    debt_per_citizen_fcfa: float
    debt_per_citizen_usd: float
    annual_debt_service_usd_mn: float
    bvg_recoverable_leakage_usd_mn: float


def compute_debt_clock_parameters(
    latest_raw: Mapping[str, float],
    anchor_year: int = 2025,
    anchor_iso_timestamp: str = "2026-01-01T00:00:00Z",
) -> DebtClockParameters:
    """Derive deterministic Live Sovereign Debt Clock parameters from verified fiscal series."""
    nom_gdp_usd_bn = float(latest_raw.get("NOMINAL_GDP_USD", 23.2))
    debt_gdp_pct = float(latest_raw.get("PUB_DEBT_GDP", 51.4))
    total_debt_usd_bn = nom_gdp_usd_bn * (debt_gdp_pct / 100.0)
    ext_debt_usd_bn = min(total_debt_usd_bn * 0.92, float(latest_raw.get("EXT_DEBT_USD_BN", 7.332)))
    dom_debt_usd_bn = max(0.0, total_debt_usd_bn - ext_debt_usd_bn)
    dom_share_pct = 100.0 * dom_debt_usd_bn / max(1e-6, total_debt_usd_bn)

    # Approximate USD->FCFA via ~605 FCFA/USD (consistent with 655.957 CFA/EUR)
    fcfa_per_usd = float(latest_raw.get("PUB_DEBT_FCFA_BN", 7480.0)) / max(1e-6, total_debt_usd_bn)
    if not (450.0 <= fcfa_per_usd <= 750.0):
        fcfa_per_usd = 625.0
    total_debt_fcfa_bn = total_debt_usd_bn * fcfa_per_usd

    fiscal_bal_pct = float(latest_raw.get("FISCAL_BALANCE_GDP", -3.4))
    net_deficit_pct = max(0.2, -fiscal_bal_pct)
    annual_borrowing_usd_bn = nom_gdp_usd_bn * (net_deficit_pct / 100.0)
    annual_borrowing_fcfa_bn = annual_borrowing_usd_bn * fcfa_per_usd

    accrual_fcfa_s = (annual_borrowing_fcfa_bn * 1e9) / SECONDS_PER_JULIAN_YEAR
    accrual_usd_s = (annual_borrowing_usd_bn * 1e9) / SECONDS_PER_JULIAN_YEAR

    # Project INSTAT RGPH5 2022 population (22,395,489) at ~3.0%/yr to anchor_year
    years_since_2022 = max(0, anchor_year - 2022)
    pop = int(round(22_395_489 * ((1.03) ** years_since_2022)))
    debt_pcap_fcfa = (total_debt_fcfa_bn * 1e9) / float(pop)
    debt_pcap_usd = (total_debt_usd_bn * 1e9) / float(pop)

    ext_svc_mn = float(latest_raw.get("EXT_DEBT_SERVICE_USD_M", 440.85))
    # Estimated unrecovered BVG fiscal leakage opportunity (~1.45% GDP)
    bvg_leakage_usd_mn = nom_gdp_usd_bn * 1000.0 * 0.0145

    return DebtClockParameters(
        anchor_year=anchor_year,
        anchor_iso_timestamp=anchor_iso_timestamp,
        total_debt_fcfa_bn=round(total_debt_fcfa_bn, 2),
        total_debt_usd_bn=round(total_debt_usd_bn, 3),
        external_debt_usd_bn=round(ext_debt_usd_bn, 3),
        domestic_umoa_debt_usd_bn=round(dom_debt_usd_bn, 3),
        domestic_umoa_share_pct=round(dom_share_pct, 2),
        debt_to_gdp_pct=round(debt_gdp_pct, 2),
        uemoa_ceiling_pct=70.0,
        annual_borrowing_fcfa_bn=round(annual_borrowing_fcfa_bn, 2),
        accrual_fcfa_per_second=round(accrual_fcfa_s, 2),
        accrual_usd_per_second=round(accrual_usd_s, 2),
        population_anchor=pop,
        debt_per_citizen_fcfa=round(debt_pcap_fcfa, 0),
        debt_per_citizen_usd=round(debt_pcap_usd, 2),
        annual_debt_service_usd_mn=round(ext_svc_mn, 2),
        bvg_recoverable_leakage_usd_mn=round(bvg_leakage_usd_mn, 2),
    )


def compute_dual_labor_diagnostics(
    latest_raw: Mapping[str, float],
    informal_quality_weight: float = 0.30,
) -> Dict[str, float]:
    """Compute headline vs quality-adjusted employment index exposing the Informality Illusion."""
    if not (0.0 <= informal_quality_weight < 1.0):
        raise NumericalDomainError("informal_quality_weight must lie in [0, 1).")

    uem_pct = float(latest_raw.get("UEM_ILO_TOTAL", 2.831))
    vuln_share_of_emp = float(latest_raw.get("VULNERABLE_EMPL", 75.76)) / 100.0
    youth_uem_pct = float(latest_raw.get("UEM_YOUTH_15_24", 3.877))
    youth_neet_pct = float(latest_raw.get("YOUTH_NEET_RATE", 30.122))
    lfpr_pct = float(latest_raw.get("LF_PARTICIPATION", 67.036))

    emp_share_of_lf = max(0.0, 1.0 - uem_pct / 100.0)
    formal_share_of_lf = emp_share_of_lf * (1.0 - vuln_share_of_emp)
    informal_share_of_lf = emp_share_of_lf * vuln_share_of_emp

    headline_emp_rate = emp_share_of_lf
    quality_adj_emp_rate = formal_share_of_lf + informal_quality_weight * informal_share_of_lf
    informality_illusion_gap = headline_emp_rate - quality_adj_emp_rate

    ind_pct = float(latest_raw.get("EMPL_IND_SHARE", 8.59))
    srv_pct = float(latest_raw.get("EMPL_SRV_SHARE", 28.396))
    agr_pct = max(0.0, 100.0 - ind_pct - srv_pct)

    return {
        "headline_unemployment_pct": round(uem_pct, 3),
        "youth_unemployment_pct": round(youth_uem_pct, 3),
        "youth_neet_pct": round(youth_neet_pct, 3),
        "neet_vs_youth_uem_multiplier": round(youth_neet_pct / max(0.1, youth_uem_pct), 2),
        "labor_force_participation_pct": round(lfpr_pct, 3),
        "vulnerable_informal_pct_of_employed": round(vuln_share_of_emp * 100.0, 2),
        "formal_wage_pct_of_employed": round((1.0 - vuln_share_of_emp) * 100.0, 2),
        "headline_employment_rate": round(headline_emp_rate, 5),
        "quality_adjusted_employment_index": round(quality_adj_emp_rate, 5),
        "informality_illusion_gap": round(informality_illusion_gap, 5),
        "sector_agriculture_pct": round(agr_pct, 2),
        "sector_industry_mining_pct": round(ind_pct, 2),
        "sector_services_pct": round(srv_pct, 2),
        "mining_national_workforce_pct": round(float(latest_raw.get("MINING_LOCAL_WORKFORCE", 93.4)), 2),
    }


def evaluate_msgdi_panel(
    years: Sequence[int],
    raw_by_year: Mapping[int, Mapping[str, float]],
    monte_carlo_draws: int = 1000,
    seed: int = 20261210,
) -> Dict[str, object]:
    """Compute hierarchical 60-indicator -> 8-subdomain -> 4-pillar MSGDI panel (2010-2026)."""
    ordered_years = list(years)
    n_years = len(ordered_years)
    pillar_keys = list(MACRO_PILLARS.keys())
    subdomain_keys = list(SUBDOMAINS.keys())

    specs_by_sub: Dict[str, List[IndicatorSpec]] = {sd: [] for sd in subdomain_keys}
    for sp in MSGDI_60_CATALOG:
        specs_by_sub[sp.subdomain_id].append(sp)

    subs_by_pillar: Dict[str, List[str]] = {pk: [] for pk in pillar_keys}
    for sd, (pk, _label) in SUBDOMAINS.items():
        subs_by_pillar[pk].append(sd)

    pillar_matrix = np.zeros((n_years, len(pillar_keys)), dtype=np.float64)
    subdomain_series: Dict[int, Dict[str, float]] = {}
    normalized_by_year: Dict[int, Dict[str, float]] = {}

    for t_idx, yr in enumerate(ordered_years):
        row_raw = raw_by_year[yr]
        norm_row: Dict[str, float] = {}
        sub_scores: Dict[str, float] = {}

        for sd in subdomain_keys:
            sd_specs = specs_by_sub[sd]
            vals = []
            for sp in sd_specs:
                raw_v = float(row_raw.get(sp.code, sp.baseline_2025))
                nv = normalize_goalpost(raw_v, sp)
                norm_row[sp.code] = round(nv, 5)
                vals.append(nv)
            eq_w = [1.0 / len(vals)] * len(vals)
            sub_scores[sd] = aggregate_geometric(vals, eq_w)

        subdomain_series[yr] = {k: round(v, 5) for k, v in sub_scores.items()}
        normalized_by_year[yr] = norm_row

        for p_idx, pk in enumerate(pillar_keys):
            p_subs = [sub_scores[sd] for sd in subs_by_pillar[pk]]
            eq_pw = [1.0 / len(p_subs)] * len(p_subs)
            pillar_matrix[t_idx, p_idx] = aggregate_geometric(p_subs, eq_pw)

    equal_w = np.full(len(pillar_keys), 0.25, dtype=np.float64)
    entropy_w = compute_shannon_entropy_weights(pillar_matrix)
    bod_scores = solve_benefit_of_doubt_scores(pillar_matrix)

    # Monte Carlo Dirichlet weight sensitivity bands around equal pillar weights
    rng = np.random.default_rng(seed)
    mc_weights = rng.dirichlet(np.full(len(pillar_keys), 6.0), size=max(100, monte_carlo_draws))
    log_p = np.log(pillar_matrix)
    mc_geo = np.exp(log_p @ mc_weights.T)  # (N_years x N_draws)
    ci_low = np.quantile(mc_geo, 0.05, axis=1)
    ci_high = np.quantile(mc_geo, 0.95, axis=1)

    annual_records = []
    for t_idx, yr in enumerate(ordered_years):
        p_vec = pillar_matrix[t_idx]
        cf = cartwright_field_bottleneck_bounds(p_vec, equal_w)
        geo_entropy = aggregate_geometric(p_vec, entropy_w)
        annual_records.append({
            "year": yr,
            "pillars": {pk: round(float(p_vec[i]), 5) for i, pk in enumerate(pillar_keys)},
            "subdomains": subdomain_series[yr],
            "msgdi_geometric": cf["geometric"],
            "msgdi_linear": cf["linear"],
            "msgdi_entropy_weighted": round(geo_entropy, 5),
            "msgdi_dea_bod": round(float(bod_scores[t_idx]), 5),
            "bottleneck_penalty": cf["bottleneck_penalty"],
            "cf_lower_bound": cf["cf_lower_bound"],
            "cf_upper_bound": cf["cf_upper_bound"],
            "mc_p05": round(float(ci_low[t_idx]), 5),
            "mc_p95": round(float(ci_high[t_idx]), 5),
        })

    return {
        "pillar_names": MACRO_PILLARS,
        "entropy_weights": {pk: round(float(entropy_w[i]), 5) for i, pk in enumerate(pillar_keys)},
        "equal_weights": {pk: 0.25 for pk in pillar_keys},
        "annual_series": annual_records,
        "latest_normalized_60": normalized_by_year[ordered_years[-1]],
    }


def _validated_simplex_weights(weights: Sequence[float], expected_dim: int) -> np.ndarray:
    w = np.asarray(weights, dtype=np.float64)
    if w.size != expected_dim or expected_dim == 0:
        raise NumericalDomainError(f"Weight dimension {w.size} != score dimension {expected_dim}")
    if np.any(w < 0.0):
        raise NumericalDomainError("Simplex weights must be non-negative.")
    total = float(w.sum())
    if total <= 1e-12:
        raise NumericalDomainError("Simplex weights cannot sum to zero.")
    return w / total
