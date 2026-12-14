"""Calibrated Synthetic Malian Zero-Credit-History Cohort & +5,000 Held-Out Benchmark Generator.

Produces reproducible, zero-bureau-history applicant dossiers across 6 Malian demographic
archetypes grounded in World Bank Global Findex 2025, BCEAO, INSTAT, and Vol. II No. 3
dual-labor baselines.
"""

from __future__ import annotations

from typing import Dict, List, Mapping, Sequence, Tuple
import numpy as np

from credit_lab.domain.catalog import (
    FEATURE_NAMES,
    MALIAN_ARCHETYPES,
    WAEMU_BASELINES,
)


def _clip(val: float, lo: float, hi: float) -> float:
    return float(max(lo, min(hi, val)))


def _sigmoid(x: float) -> float:
    x_clamped = max(-30.0, min(30.0, x))
    return float(1.0 / (1.0 + np.exp(-x_clamped)))


def _sample_single_dossier(
    rng: np.random.Generator,
    dossier_id: str,
    archetype_id: str,
) -> Dict[str, object]:
    """Generate one calibrated Malian thin-file applicant record with latent 12m default outcome."""
    arch = next(a for a in MALIAN_ARCHETYPES if a.archetype_id == archetype_id)
    region = str(arch.primary_regions[int(rng.integers(0, len(arch.primary_regions)))])
    urban_rural = "urban" if float(rng.random()) < arch.urban_prob else "rural"
    channel = "smartphone" if float(rng.random()) < arch.smartphone_prob else "ussd_feature_phone"
    wallet_provider = str(
        rng.choice(
            ["orange_money", "moov_money", "wave", "sama_money"],
            p=[0.64, 0.19, 0.10, 0.07],
        )
    )

    # Archetype-specific alternative-data distributions (90-day windows, XOF)
    if archetype_id == "bamako_salaried_formal":
        inflow_90d = _clip(float(rng.lognormal(np.log(920_000), 0.30)), 360_000, 3_600_000)
        cv = _clip(float(rng.normal(0.11, 0.05)), 0.03, 0.35)
        cico = _clip(float(rng.beta(5.0, 9.0)), 0.10, 0.72)
        zero_days = int(_clip(float(rng.poisson(1.4)), 0, 20))
        airtime_cadence = _clip(float(rng.normal(3.5, 1.4)), 1.0, 14.0)
        utility_ontime = _clip(float(rng.beta(14.0, 1.5)), 0.45, 1.0)
        qr_repeat = _clip(float(rng.beta(3.0, 6.0)), 0.05, 0.80)
        tontine_pledge = float(round(_clip(float(rng.normal(20_000, 18_000)), 0.0, 120_000), -3))
        tenure_days = int(_clip(float(rng.normal(860, 260)), 150, 2100))
        sim_swap_days = int(_clip(float(rng.normal(520, 210)), 25, 1500))
        shared_devices = 1 if float(rng.random()) < 0.96 else 2
        kyc_ok = bool(float(rng.random()) < 0.99)
        bic_consent = bool(float(rng.random()) < 0.98)
        existing_debt = _clip(float(rng.normal(0.12, 0.07)), 0.0, 0.42) * (inflow_90d / 3.0)
        macro_stress = _clip(float(rng.normal(0.18, 0.06)), 0.05, 0.45)
        requested_limit = float(round(_clip(inflow_90d / 3.0 * 0.65, 50_000, 450_000), -3))
        requested_tier = "tier2_bank"
    elif archetype_id == "urban_micro_merchant":
        inflow_90d = _clip(float(rng.lognormal(np.log(1_320_000), 0.42)), 300_000, 5_500_000)
        cv = _clip(float(rng.normal(0.28, 0.10)), 0.08, 0.72)
        cico = _clip(float(rng.beta(4.0, 10.5)), 0.06, 0.65)
        zero_days = int(_clip(float(rng.poisson(4.2)), 0, 35))
        airtime_cadence = _clip(float(rng.normal(3.0, 1.5)), 1.0, 15.0)
        utility_ontime = _clip(float(rng.beta(8.5, 2.2)), 0.25, 1.0)
        qr_repeat = _clip(float(rng.beta(8.0, 4.5)), 0.15, 0.95)
        tontine_pledge = float(round(_clip(float(rng.normal(30_000, 25_000)), 0.0, 150_000), -3))
        tenure_days = int(_clip(float(rng.normal(640, 240)), 110, 1900))
        sim_swap_days = int(_clip(float(rng.normal(380, 190)), 18, 1200))
        shared_devices = 1 if float(rng.random()) < 0.92 else 2
        kyc_ok = bool(float(rng.random()) < 0.97)
        bic_consent = bool(float(rng.random()) < 0.96)
        existing_debt = _clip(float(rng.normal(0.10, 0.07)), 0.0, 0.38) * (inflow_90d / 3.0)
        macro_stress = _clip(float(rng.normal(0.24, 0.08)), 0.08, 0.55)
        requested_limit = float(round(_clip(inflow_90d / 3.0 * 0.24, 25_000, 200_000), -3))
        requested_tier = "tier1_sfd"
    elif archetype_id == "informal_tontine_trader":
        inflow_90d = _clip(float(rng.lognormal(np.log(460_000), 0.38)), 140_000, 1_800_000)
        cv = _clip(float(rng.normal(0.35, 0.11)), 0.12, 0.78)
        cico = _clip(float(rng.beta(4.5, 10.0)), 0.08, 0.65)
        zero_days = int(_clip(float(rng.poisson(6.5)), 0, 42))
        airtime_cadence = _clip(float(rng.normal(4.5, 2.0)), 1.0, 18.0)
        utility_ontime = _clip(float(rng.beta(6.5, 2.5)), 0.15, 1.0)
        qr_repeat = _clip(float(rng.beta(4.5, 6.0)), 0.05, 0.85)
        tontine_pledge = float(round(_clip(float(rng.normal(38_000, 18_000)), 10_000, 110_000), -3))
        tenure_days = int(_clip(float(rng.normal(540, 210)), 100, 1700))
        sim_swap_days = int(_clip(float(rng.normal(410, 180)), 20, 1200))
        shared_devices = 1 if float(rng.random()) < 0.93 else 2
        kyc_ok = bool(float(rng.random()) < 0.96)
        bic_consent = bool(float(rng.random()) < 0.96)
        existing_debt = _clip(float(rng.normal(0.08, 0.06)), 0.0, 0.35) * (inflow_90d / 3.0)
        macro_stress = _clip(float(rng.normal(0.28, 0.09)), 0.10, 0.62)
        requested_limit = float(round(_clip(tontine_pledge * 1.65, 20_000, 150_000), -3))
        requested_tier = "tier1_sfd"
    elif archetype_id == "rural_agri_seasonal":
        inflow_90d = _clip(float(rng.lognormal(np.log(510_000), 0.48)), 120_000, 2_200_000)
        cv = _clip(float(rng.normal(0.60, 0.14)), 0.25, 0.95)
        cico = _clip(float(rng.beta(3.0, 11.0)), 0.05, 0.55)
        zero_days = int(_clip(float(rng.poisson(15.5)), 0, 58))
        airtime_cadence = _clip(float(rng.normal(6.2, 2.8)), 1.5, 24.0)
        utility_ontime = _clip(float(rng.beta(4.0, 4.0)), 0.05, 0.95)
        qr_repeat = _clip(float(rng.beta(2.2, 7.5)), 0.02, 0.65)
        tontine_pledge = float(round(_clip(float(rng.normal(18_000, 14_000)), 0.0, 75_000), -3))
        tenure_days = int(_clip(float(rng.normal(420, 200)), 95, 1500))
        sim_swap_days = int(_clip(float(rng.normal(310, 170)), 16, 1100))
        shared_devices = 1 if float(rng.random()) < 0.90 else 2
        kyc_ok = bool(float(rng.random()) < 0.94)
        bic_consent = bool(float(rng.random()) < 0.95)
        existing_debt = _clip(float(rng.normal(0.11, 0.08)), 0.0, 0.42) * (inflow_90d / 3.0)
        macro_stress = _clip(float(rng.normal(0.54, 0.14)), 0.22, 0.90)
        requested_limit = float(round(_clip(inflow_90d / 3.0 * 0.26, 15_000, 110_000), -3))
        requested_tier = "tier1_sfd"
    elif archetype_id == "youth_mobile_gig":
        inflow_90d = _clip(float(rng.lognormal(np.log(285_000), 0.40)), 90_000, 1_100_000)
        cv = _clip(float(rng.normal(0.42, 0.12)), 0.15, 0.82)
        cico = _clip(float(rng.beta(2.8, 12.0)), 0.04, 0.50)
        zero_days = int(_clip(float(rng.poisson(11.0)), 0, 50))
        airtime_cadence = _clip(float(rng.normal(2.9, 1.4)), 1.0, 12.0)
        utility_ontime = _clip(float(rng.beta(3.0, 5.5)), 0.0, 0.90)
        qr_repeat = _clip(float(rng.beta(3.5, 6.5)), 0.05, 0.80)
        tontine_pledge = float(round(_clip(float(rng.normal(6_000, 8_000)), 0.0, 40_000), -3))
        tenure_days = int(_clip(float(rng.normal(195, 95)), 65, 650))
        sim_swap_days = int(_clip(float(rng.normal(180, 110)), 12, 700))
        shared_devices = 1 if float(rng.random()) < 0.91 else 2
        kyc_ok = bool(float(rng.random()) < 0.95)
        bic_consent = bool(float(rng.random()) < 0.97)
        existing_debt = _clip(float(rng.normal(0.05, 0.05)), 0.0, 0.30) * (inflow_90d / 3.0)
        macro_stress = _clip(float(rng.normal(0.28, 0.09)), 0.10, 0.60)
        requested_limit = float(round(_clip(inflow_90d / 3.0 * 0.25, 10_000, 50_000), -3))
        requested_tier = "tier1_sfd"
    else:  # adversarial_fraud_ring
        # Artificially pumped apparent cashflows designed to fool naive cashflow-only models
        inflow_90d = _clip(float(rng.lognormal(np.log(1_650_000), 0.35)), 500_000, 4_800_000)
        cv = _clip(float(rng.normal(0.16, 0.08)), 0.04, 0.45)
        cico = _clip(float(rng.beta(1.5, 14.0)), 0.01, 0.28)  # rapid cash-out
        zero_days = int(_clip(float(rng.poisson(18.0)), 0, 60))
        airtime_cadence = _clip(float(rng.normal(9.5, 4.0)), 2.0, 28.0)
        utility_ontime = _clip(float(rng.beta(1.5, 6.0)), 0.0, 0.65)
        qr_repeat = _clip(float(rng.beta(1.5, 8.0)), 0.0, 0.55)
        tontine_pledge = 0.0
        tenure_days = int(_clip(float(rng.normal(42, 26)), 5, 115))
        sim_swap_days = int(_clip(float(rng.normal(6, 5)), 1, 22))
        shared_devices = int(rng.choice([3, 4, 5, 6], p=[0.40, 0.30, 0.20, 0.10]))
        kyc_ok = bool(float(rng.random()) < 0.45)
        bic_consent = bool(float(rng.random()) < 0.80)
        existing_debt = _clip(float(rng.normal(0.06, 0.05)), 0.0, 0.25) * (inflow_90d / 3.0)
        macro_stress = _clip(float(rng.normal(0.25, 0.08)), 0.10, 0.55)
        requested_limit = float(round(_clip(inflow_90d / 3.0 * 0.45, 75_000, 350_000), -3))
        requested_tier = "tier1_sfd"

    monthly_inflow = max(1.0, inflow_90d / 3.0)
    existing_dsti_ratio = _clip(existing_debt / monthly_inflow, 0.0, 0.85)
    tontine_pledge_ratio = _clip(tontine_pledge / max(1.0, requested_limit), 0.0, 1.0)

    # Structural latent log-odds of 12-month default (monotone in economic risk factors;
    # deliberately independent of urban/rural & USSD/smartphone channel to test proxy bias)
    log_inflow_z = (np.log(inflow_90d) - np.log(650_000.0)) / 0.70
    logit_pd = (
        -2.75
        - 0.55 * log_inflow_z
        + 2.35 * (cv - 0.32)
        - 2.10 * (cico - 0.22)
        + 0.048 * (zero_days - 7.0)
        + 0.075 * (airtime_cadence - 4.0)
        - 1.35 * (utility_ontime - 0.65)
        - 0.95 * (qr_repeat - 0.35)
        - 1.60 * tontine_pledge_ratio
        - 0.0014 * (tenure_days - 420.0)
        + 3.10 * (existing_dsti_ratio - 0.10)
        + 1.30 * (macro_stress - 0.30)
        + float(rng.normal(0.0, 0.22))
    )

    is_fraud_ring = archetype_id == "adversarial_fraud_ring"
    if is_fraud_ring:
        # First-payment default probability for organized mule/SIM-swap rings is ~88%
        true_pd = _clip(_sigmoid(logit_pd + 3.6), 0.72, 0.97)
    else:
        true_pd = _clip(_sigmoid(logit_pd), 0.006, 0.65)

    default_12m = int(float(rng.random()) < true_pd)

    signals = {
        "mm_net_inflow_90d_xof": round(inflow_90d, 2),
        "inflow_volatility_cv": round(cv, 4),
        "cico_retention_ratio": round(cico, 4),
        "zero_balance_days_90d": int(zero_days),
        "airtime_topup_cadence_days": round(airtime_cadence, 2),
        "utility_bill_ontime_ratio": round(utility_ontime, 4),
        "merchant_qr_repeat_ratio": round(qr_repeat, 4),
        "tontine_pledge_xof": round(tontine_pledge, 2),
        "tontine_pledge_ratio": round(tontine_pledge_ratio, 4),
        "wallet_tenure_days": int(tenure_days),
        "sim_swap_days_ago": int(sim_swap_days),
        "shared_device_degree": int(shared_devices),
        "existing_monthly_debt_xof": round(existing_debt, 2),
        "existing_dsti_ratio": round(existing_dsti_ratio, 4),
        "cercle_macro_stress_idx": round(macro_stress, 4),
    }

    return {
        "dossier_id": dossier_id,
        "archetype": archetype_id,
        "region_cercle": region,
        "urban_rural": urban_rural,
        "channel": channel,
        "wallet_provider": wallet_provider,
        "requested_tier": requested_tier,
        "requested_limit_xof": round(requested_limit, 2),
        "kyc_nina_aes_verified": kyc_ok,
        "bic_uemoa_consent": bic_consent,
        "bic_uemoa_file": "NONE",
        "signals": signals,
        "true_pd_latent": round(true_pd, 6),
        "default_12m": default_12m,
        "is_fraud_ring": is_fraud_ring,
    }


def generate_synthetic_cohort(
    n: int,
    *,
    seed: int,
    prefix: str = "MLI-TRN",
) -> List[Dict[str, object]]:
    """Generate a reproducible stratified synthetic Malian zero-credit-history cohort."""
    rng = np.random.default_rng(seed)
    arch_ids = [a.archetype_id for a in MALIAN_ARCHETYPES]
    shares = [a.cohort_share for a in MALIAN_ARCHETYPES]

    counts = [int(round(n * s)) for s in shares]
    # Exact count reconciliation on largest archetype
    diff = n - sum(counts)
    counts[2] += diff

    sampled_archetypes: List[str] = []
    for aid, cnt in zip(arch_ids, counts):
        sampled_archetypes.extend([aid] * cnt)
    rng.shuffle(sampled_archetypes)

    records: List[Dict[str, object]] = []
    for idx, aid in enumerate(sampled_archetypes, start=1):
        records.append(_sample_single_dossier(rng, f"{prefix}-{idx:05d}", aid))
    return records


def extract_feature_matrix(records: Sequence[Mapping[str, object]]) -> Tuple[np.ndarray, np.ndarray]:
    """Convert dossier records into aligned (X, y) NumPy arrays over FEATURE_NAMES."""
    n = len(records)
    x_mat = np.zeros((n, len(FEATURE_NAMES)), dtype=np.float64)
    y_vec = np.zeros(n, dtype=np.int32)
    for i, rec in enumerate(records):
        sig = rec["signals"]  # type: ignore[index]
        for j, fname in enumerate(FEATURE_NAMES):
            x_mat[i, j] = float(sig[fname])  # type: ignore[index]
        y_vec[i] = int(rec["default_12m"])
    return x_mat, y_vec


def select_stratified_live_slice(
    benchmark_records: Sequence[Mapping[str, object]],
    *,
    n_total: int = 120,
    grey_zone_scores: Sequence[float] | None = None,
) -> List[Dict[str, object]]:
    """Select a balanced stratified slice (equal per archetype, prioritizing borderline cases)."""
    by_arch: Dict[str, List[Tuple[float, Dict[str, object]]]] = {
        a.archetype_id: [] for a in MALIAN_ARCHETYPES
    }
    for idx, rec in enumerate(benchmark_records):
        aid = str(rec["archetype"])
        if grey_zone_scores is not None:
            # Smaller distance to 0.085 borderline PD => higher priority
            priority = abs(float(grey_zone_scores[idx]) - 0.085)
        else:
            priority = abs(float(rec["true_pd_latent"]) - 0.085)
        by_arch[aid].append((priority, dict(rec)))

    per_arch = max(1, n_total // len(MALIAN_ARCHETYPES))
    selected: List[Dict[str, object]] = []
    for a in MALIAN_ARCHETYPES:
        bucket = sorted(by_arch[a.archetype_id], key=lambda pair: pair[0])
        # Mix 60% grey-zone borderline + 40% evenly spaced across the archetype spectrum
        n_grey = max(1, int(round(per_arch * 0.60)))
        n_spread = per_arch - n_grey
        chosen = [item[1] for item in bucket[:n_grey]]
        remaining = bucket[n_grey:]
        if n_spread > 0 and remaining:
            step = max(1, len(remaining) // n_spread)
            for k in range(n_spread):
                pos = min(len(remaining) - 1, k * step)
                chosen.append(remaining[pos][1])
        selected.extend(chosen[:per_arch])

    return selected[:n_total]


def summarize_cohort_archetypes(records: Sequence[Mapping[str, object]]) -> List[Dict[str, object]]:
    """Compute per-archetype descriptive telemetry for reporting and QA."""
    rows: List[Dict[str, object]] = []
    for a in MALIAN_ARCHETYPES:
        sub = [r for r in records if r["archetype"] == a.archetype_id]
        if not sub:
            continue
        inflows = [float(r["signals"]["mm_net_inflow_90d_xof"]) for r in sub]  # type: ignore[index]
        cvs = [float(r["signals"]["inflow_volatility_cv"]) for r in sub]  # type: ignore[index]
        defaults = [int(r["default_12m"]) for r in sub]
        ussd_share = sum(1 for r in sub if r["channel"] == "ussd_feature_phone") / len(sub)
        rural_share = sum(1 for r in sub if r["urban_rural"] == "rural") / len(sub)
        rows.append({
            "archetype_id": a.archetype_id,
            "label": a.label,
            "count": len(sub),
            "share_pct": round(100.0 * len(sub) / len(records), 2),
            "median_inflow_90d_xof": round(float(np.median(inflows)), 0),
            "mean_inflow_cv": round(float(np.mean(cvs)), 3),
            "ussd_share_pct": round(100.0 * ussd_share, 1),
            "rural_share_pct": round(100.0 * rural_share, 1),
            "empirical_default_rate_pct": round(100.0 * float(np.mean(defaults)), 2),
            "default_tier": a.default_tier,
        })
    return rows


def get_regulatory_baselines() -> Dict[str, object]:
    """Return a defensive copy of verified WAEMU/Mali baselines."""
    return dict(WAEMU_BASELINES)
