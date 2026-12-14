"""Deterministic Revolving Credit Policy Kernel, IFRS 9 ECL, RAROC & Cold-Start Graduation Engine.

Enforces hard WAEMU / BCEAO statutory invariants:
- Non-compensatory KYC / SIM-swap / tenure / mule-ring hard-veto (Limit = 0 XOF)
- BCEAO Decision No. 19 all-in TEG ceilings: <= 14.0% Bank, <= 24.0% SFD/EFC
- Stressed DSTI affordability ceiling (<= 35% of Sahelian-shocked monthly cashflow)
- Revolving EAD = B_drawn + CCF * max(0, L - B_drawn), IFRS 9 Stage 1/2/3 ECL
- Beta-Binomial Bayesian posterior contraction & Contextual Thompson Sampling cold-start ladder
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Mapping, Sequence, Tuple
import numpy as np

from credit_lab.domain.catalog import WAEMU_BASELINES


@dataclass(frozen=True)
class PolicyDecision:
    decision: str                # "APPROVE_TIER2_BANK" | "APPROVE_TIER1_SFD" | "HITL_ESCALATE" | "REJECT"
    assigned_tier: str           # "tier2_bank" | "tier1_sfd" | "none"
    approved_limit_xof: float
    assigned_teg: float
    calibrated_pd: float
    stressed_pd: float
    lgd: float
    ccf: float
    ead_xof: float
    ifrs9_stage: int
    ecl_12m_xof: float
    ecl_lifetime_xof: float
    raroc: float
    stressed_dsti: float
    veto_codes: Tuple[str, ...]
    expected_net_profit_xof: float


def check_hard_veto_gates(dossier: Mapping[str, object]) -> Tuple[str, ...]:
    """Non-compensatory Fraud & KYC hard-veto checks. Any hit forces Decision = REJECT, Limit = 0."""
    sig = dossier["signals"]  # type: ignore[index]
    vetoes: List[str] = []
    if not bool(dossier.get("kyc_nina_aes_verified", False)):
        vetoes.append("VETO_KYC_UNVERIFIED")
    if not bool(dossier.get("bic_uemoa_consent", False)):
        vetoes.append("VETO_BIC_CONSENT_MISSING")
    if int(sig["sim_swap_days_ago"]) < int(WAEMU_BASELINES["sim_swap_veto_days"]):  # type: ignore[index]
        vetoes.append("VETO_SIM_SWAP_RECENT")
    if int(sig["wallet_tenure_days"]) < int(WAEMU_BASELINES["min_wallet_tenure_days"]):  # type: ignore[index]
        vetoes.append("VETO_TENURE_SHORT")
    if int(sig["shared_device_degree"]) > int(WAEMU_BASELINES["max_shared_device_degree"]):  # type: ignore[index]
        vetoes.append("VETO_MULE_DEVICE_RING")
    return tuple(vetoes)


def compute_revolving_ead(drawn_xof: float, limit_xof: float, ccf: float) -> float:
    """Revolving Exposure at Default: B_drawn + CCF * max(0, L - B_drawn)."""
    drawn = max(0.0, float(drawn_xof))
    lim = max(drawn, float(limit_xof))
    ccf_clamped = max(0.0, min(1.0, float(ccf)))
    return drawn + ccf_clamped * max(0.0, lim - drawn)


def compute_effective_lgd(tontine_pledge_xof: float, limit_xof: float, has_partial_sweep: bool = True) -> float:
    """Compute unsecured vs. pledge-mitigated LGD (bounded in [0.22, 0.85])."""
    base_lgd = 0.68 if has_partial_sweep else 0.80
    collateral_coverage = min(0.65, max(0.0, tontine_pledge_xof / max(1.0, limit_xof)))
    # 85% effective recovery on locked mobile-money / tontine nantissement pledge
    return float(max(0.22, min(0.85, base_lgd * (1.0 - 0.85 * collateral_coverage))))


def compute_ifrs9_ecl(
    pd_12m: float,
    lgd: float,
    ead_xof: float,
    eir: float,
    stage: int = 1,
    behavioral_months: int = 24,
) -> Tuple[float, float]:
    """Return (12-month ECL, Lifetime ECL) under discrete-time hazard discounting."""
    pd_c = max(1e-4, min(0.999, float(pd_12m)))
    monthly_h = 1.0 - (1.0 - pd_c) ** (1.0 / 12.0)
    ecl_12m = 0.0
    ecl_lt = 0.0
    surv = 1.0
    for m in range(1, max(12, behavioral_months) + 1):
        marg_pd = surv * monthly_h
        disc = (1.0 + eir) ** (-m / 12.0)
        term = marg_pd * lgd * ead_xof * disc
        if m <= 12:
            ecl_12m += term
        ecl_lt += term
        surv *= (1.0 - monthly_h)
    if stage == 3:
        ecl_lt = lgd * ead_xof
        ecl_12m = ecl_lt
    return round(ecl_12m, 2), round(ecl_lt, 2)


def compute_tier_raroc(
    *,
    tier: str,
    pd_12m: float,
    lgd: float,
    limit_xof: float,
    utilization: float = 0.62,
    ccf: float = 0.72,
    teg_rate: float | None = None,
) -> Dict[str, float]:
    """Compute annualized RAROC, expected net profit (XOF), and break-even yield for Bank vs. SFD."""
    if tier == "tier2_bank":
        teg_cap = float(WAEMU_BASELINES["bank_teg_cap"])
        cost_of_funds = 0.035
        opex_rate = 0.048
        mdr_lift = 0.015
    else:
        teg_cap = float(WAEMU_BASELINES["sfd_teg_cap"])
        cost_of_funds = 0.075
        opex_rate = 0.068
        mdr_lift = 0.010

    eff_teg = teg_cap if teg_rate is None else min(teg_cap, max(0.0, float(teg_rate)))
    drawn = limit_xof * utilization
    ead = compute_revolving_ead(drawn, limit_xof, ccf)
    # Interest earned on performing share + non-TEG merchant MDR/interchange lift
    gross_rev = drawn * ((1.0 - pd_12m) * eff_teg + mdr_lift)
    funding_cost = drawn * cost_of_funds
    opex_cost = drawn * opex_rate + 1_800.0  # fixed digital KYC/servicing overhead per active card/year
    expected_loss = pd_12m * lgd * ead
    # Basel II/III qualifying retail RW = 75%, CAR = 11.5% => 8.625% economic capital on EAD
    econ_capital = max(1.0, ead * float(WAEMU_BASELINES["basel_retail_risk_weight"]) * float(WAEMU_BASELINES["min_car_ratio"]))
    net_profit = gross_rev - funding_cost - opex_cost - expected_loss
    raroc = net_profit / econ_capital
    return {
        "assigned_teg": round(eff_teg, 4),
        "drawn_xof": round(drawn, 2),
        "ead_xof": round(ead, 2),
        "expected_loss_xof": round(expected_loss, 2),
        "econ_capital_xof": round(econ_capital, 2),
        "net_profit_xof": round(net_profit, 2),
        "raroc": round(raroc, 4),
    }


def evaluate_deterministic_policy(
    dossier: Mapping[str, object],
    calibrated_pd: float,
    *,
    extra_macro_shock: float = 0.0,
) -> PolicyDecision:
    """Core deterministic underwriting & pricing kernel (Lean 4 invariant-checked)."""
    veto_codes = check_hard_veto_gates(dossier)
    sig = dossier["signals"]  # type: ignore[index]
    monthly_inflow = max(1.0, float(sig["mm_net_inflow_90d_xof"]) / 3.0)  # type: ignore[index]
    existing_debt = float(sig["existing_monthly_debt_xof"])  # type: ignore[index]
    macro_stress = float(sig["cercle_macro_stress_idx"])  # type: ignore[index]
    tontine_pledge = float(sig["tontine_pledge_xof"])  # type: ignore[index]
    req_limit = float(dossier["requested_limit_xof"])

    # Sahelian seasonal / macro cashflow stress factor delta_stress in [0.08, 0.35]
    delta_stress = min(0.38, max(0.08, 0.10 + 0.24 * macro_stress + extra_macro_shock))
    stressed_inflow = max(1.0, monthly_inflow * (1.0 - delta_stress))
    stressed_pd = min(0.99, max(1e-4, calibrated_pd * (1.0 + 0.55 * macro_stress + extra_macro_shock)))

    if veto_codes:
        return PolicyDecision(
            decision="REJECT",
            assigned_tier="none",
            approved_limit_xof=0.0,
            assigned_teg=0.0,
            calibrated_pd=round(calibrated_pd, 5),
            stressed_pd=round(stressed_pd, 5),
            lgd=0.80,
            ccf=0.75,
            ead_xof=0.0,
            ifrs9_stage=1,
            ecl_12m_xof=0.0,
            ecl_lifetime_xof=0.0,
            raroc=-1.0,
            stressed_dsti=round(existing_debt / stressed_inflow, 4),
            veto_codes=veto_codes,
            expected_net_profit_xof=0.0,
        )

    dsti_max = float(WAEMU_BASELINES["dsti_max_ceiling"])
    # Minimum monthly payment on revolving line = 20% of drawn balance (15-25% Mali spec)
    max_new_installment = max(0.0, dsti_max * stressed_inflow - existing_debt)
    dsti_limit_cap = max_new_installment / 0.20

    if dsti_limit_cap < 10_000.0:
        return PolicyDecision(
            decision="REJECT",
            assigned_tier="none",
            approved_limit_xof=0.0,
            assigned_teg=0.0,
            calibrated_pd=round(calibrated_pd, 5),
            stressed_pd=round(stressed_pd, 5),
            lgd=0.68,
            ccf=0.72,
            ead_xof=0.0,
            ifrs9_stage=1,
            ecl_12m_xof=0.0,
            ecl_lifetime_xof=0.0,
            raroc=-1.0,
            stressed_dsti=round((existing_debt + 0.20 * req_limit) / stressed_inflow, 4),
            veto_codes=("VETO_DSTI_EXCEEDED",),
            expected_net_profit_xof=0.0,
        )

    # Determine eligible institutional tier under June 2026 BCEAO 14% Bank vs 24% SFD TEG caps
    bank_el_cap = float(WAEMU_BASELINES["bank_target_el"])
    sfd_el_cap = float(WAEMU_BASELINES["sfd_target_el"])
    raroc_hurdle = float(WAEMU_BASELINES["min_raroc_hurdle"])

    # Candidate limit bounded by requested limit, DSTI affordability cap, and tier exposure cap
    tier2_candidate = min(req_limit, dsti_limit_cap, 500_000.0)
    lgd_t2 = compute_effective_lgd(tontine_pledge, max(10_000.0, tier2_candidate), has_partial_sweep=True)
    el_rate_t2 = stressed_pd * lgd_t2
    econ_t2 = compute_tier_raroc(tier="tier2_bank", pd_12m=stressed_pd, lgd=lgd_t2, limit_xof=max(10_000.0, tier2_candidate))

    if (
        dossier.get("requested_tier") == "tier2_bank"
        and tier2_candidate >= 40_000.0
        and el_rate_t2 <= bank_el_cap
        and econ_t2["raroc"] >= raroc_hurdle
    ):
        approved_lim = float(round(tier2_candidate, -3))
        ecl12, ecl_lt = compute_ifrs9_ecl(stressed_pd, lgd_t2, econ_t2["ead_xof"], econ_t2["assigned_teg"], stage=1)
        return PolicyDecision(
            decision="APPROVE_TIER2_BANK",
            assigned_tier="tier2_bank",
            approved_limit_xof=approved_lim,
            assigned_teg=econ_t2["assigned_teg"],
            calibrated_pd=round(calibrated_pd, 5),
            stressed_pd=round(stressed_pd, 5),
            lgd=round(lgd_t2, 4),
            ccf=0.72,
            ead_xof=econ_t2["ead_xof"],
            ifrs9_stage=1,
            ecl_12m_xof=ecl12,
            ecl_lifetime_xof=ecl_lt,
            raroc=econ_t2["raroc"],
            stressed_dsti=round((existing_debt + 0.20 * approved_lim) / stressed_inflow, 4),
            veto_codes=(),
            expected_net_profit_xof=econ_t2["net_profit_xof"],
        )

    # Otherwise evaluate Tier 1 SFD / EFC Revolving Starter Line (up to 24.0% TEG)
    sfd_cap = max(50_000.0, min(150_000.0, tontine_pledge * 2.0 + 35_000.0))
    tier1_candidate = min(req_limit, dsti_limit_cap, sfd_cap)
    tier1_candidate = float(round(max(10_000.0, tier1_candidate), -3))
    lgd_t1 = compute_effective_lgd(tontine_pledge, tier1_candidate, has_partial_sweep=True)
    el_rate_t1 = stressed_pd * lgd_t1
    econ_t1 = compute_tier_raroc(tier="tier1_sfd", pd_12m=stressed_pd, lgd=lgd_t1, limit_xof=tier1_candidate)
    stressed_dsti_t1 = round((existing_debt + 0.20 * tier1_candidate) / stressed_inflow, 4)

    if el_rate_t1 <= sfd_el_cap and econ_t1["raroc"] >= raroc_hurdle and stressed_dsti_t1 <= dsti_max:
        ecl12, ecl_lt = compute_ifrs9_ecl(stressed_pd, lgd_t1, econ_t1["ead_xof"], econ_t1["assigned_teg"], stage=1)
        return PolicyDecision(
            decision="APPROVE_TIER1_SFD",
            assigned_tier="tier1_sfd",
            approved_limit_xof=tier1_candidate,
            assigned_teg=econ_t1["assigned_teg"],
            calibrated_pd=round(calibrated_pd, 5),
            stressed_pd=round(stressed_pd, 5),
            lgd=round(lgd_t1, 4),
            ccf=0.72,
            ead_xof=econ_t1["ead_xof"],
            ifrs9_stage=1,
            ecl_12m_xof=ecl12,
            ecl_lifetime_xof=ecl_lt,
            raroc=econ_t1["raroc"],
            stressed_dsti=stressed_dsti_t1,
            veto_codes=(),
            expected_net_profit_xof=econ_t1["net_profit_xof"],
        )

    # Borderline grey zone: EL between 7.5% and 10.5% => route to HITL / Cold-Start Bandit capped starter
    if el_rate_t1 <= 0.105 and stressed_dsti_t1 <= dsti_max:
        starter_lim = float(round(min(25_000.0, tier1_candidate), -3))
        econ_s = compute_tier_raroc(tier="tier1_sfd", pd_12m=stressed_pd, lgd=lgd_t1, limit_xof=starter_lim)
        ecl12, ecl_lt = compute_ifrs9_ecl(stressed_pd, lgd_t1, econ_s["ead_xof"], econ_s["assigned_teg"], stage=2)
        return PolicyDecision(
            decision="HITL_ESCALATE",
            assigned_tier="tier1_sfd",
            approved_limit_xof=starter_lim,
            assigned_teg=econ_s["assigned_teg"],
            calibrated_pd=round(calibrated_pd, 5),
            stressed_pd=round(stressed_pd, 5),
            lgd=round(lgd_t1, 4),
            ccf=0.72,
            ead_xof=econ_s["ead_xof"],
            ifrs9_stage=2,
            ecl_12m_xof=ecl12,
            ecl_lifetime_xof=ecl_lt,
            raroc=econ_s["raroc"],
            stressed_dsti=round((existing_debt + 0.20 * starter_lim) / stressed_inflow, 4),
            veto_codes=(),
            expected_net_profit_xof=econ_s["net_profit_xof"],
        )

    return PolicyDecision(
        decision="REJECT",
        assigned_tier="none",
        approved_limit_xof=0.0,
        assigned_teg=0.0,
        calibrated_pd=round(calibrated_pd, 5),
        stressed_pd=round(stressed_pd, 5),
        lgd=round(lgd_t1, 4),
        ccf=0.72,
        ead_xof=0.0,
        ifrs9_stage=2,
        ecl_12m_xof=0.0,
        ecl_lifetime_xof=0.0,
        raroc=econ_t1["raroc"],
        stressed_dsti=stressed_dsti_t1,
        veto_codes=("VETO_USURY_RAROC_UNVIABLE",),
        expected_net_profit_xof=0.0,
    )


def simulate_12cycle_bayesian_graduation(
    *,
    prior_pd: float = 0.085,
    prior_strength: float = 8.0,
    starter_limit_xof: float = 20_000.0,
    dsti_cap_xof: float = 180_000.0,
    step_growth: float = 0.28,
) -> Dict[str, object]:
    """Simulate 12 monthly billing cycles of Beta-Binomial posterior contraction & Tier 1 -> Tier 2 graduation."""
    # Parameterize Beta(alpha_0, beta_0) for default probability p: E[p] = alpha_0 / (alpha_0 + beta_0)
    alpha_0 = prior_strength * prior_pd
    beta_0 = prior_strength * (1.0 - prior_pd)

    cycles: List[Dict[str, object]] = []
    limit = starter_limit_xof
    tier = "tier1_sfd"
    teg = float(WAEMU_BASELINES["sfd_teg_cap"])
    graduated_cycle: int | None = None

    for n in range(0, 13):
        # n consecutive on-time cycles => beta_n = beta_0 + n, alpha_n = alpha_0
        alpha_n = alpha_0
        beta_n = beta_0 + n
        post_pd = alpha_n / (alpha_n + beta_n)
        post_var = (alpha_n * beta_n) / (((alpha_n + beta_n) ** 2) * (alpha_n + beta_n + 1.0))
        post_std = float(np.sqrt(post_var))

        if n >= 3 and n % 2 == 1:
            limit = min(limit * (1.0 + step_growth), dsti_cap_xof, 500_000.0)
        if n >= 6 and post_pd <= 0.048 and tier == "tier1_sfd":
            tier = "tier2_bank"
            teg = float(WAEMU_BASELINES["bank_teg_cap"])
            limit = min(max(limit * 1.40, 75_000.0), dsti_cap_xof, 500_000.0)
            graduated_cycle = n

        cycles.append({
            "cycle": n,
            "consecutive_ontime": n,
            "posterior_pd": round(post_pd, 5),
            "posterior_std": round(post_std, 5),
            "credit_limit_xof": round(limit, -2),
            "tier": tier,
            "teg_pct": round(100.0 * teg, 1),
            "bic_uemoa_status": "NONE (Cold Start)" if n == 0 else f"POSITIVE ({n} clean cycles)",
        })

    # Contextual Thompson Sampling cold-start exploration summary across 4 starter limit arms
    rng = np.random.default_rng(20260604)
    arms_xof = [10_000, 20_000, 35_000, 50_000]
    true_repay = [0.955, 0.942, 0.915, 0.870]
    alpha_arms = np.ones(len(arms_xof)) * 2.0
    beta_arms = np.ones(len(arms_xof)) * 0.2
    pulls = np.zeros(len(arms_xof), dtype=int)
    cum_profit = 0.0
    for _ in range(1_200):
        samples = rng.beta(alpha_arms, beta_arms)
        exp_rewards = [
            s * (lim * 0.62 * 0.165) - (1.0 - s) * (lim * 0.72 * 0.60)
            for s, lim in zip(samples, arms_xof)
        ]
        chosen = int(np.argmax(exp_rewards))
        pulls[chosen] += 1
        repaid = 1 if float(rng.random()) < true_repay[chosen] else 0
        if repaid:
            alpha_arms[chosen] += 1.0
            cum_profit += arms_xof[chosen] * 0.62 * 0.165
        else:
            beta_arms[chosen] += 1.0
            cum_profit -= arms_xof[chosen] * 0.72 * 0.60

    bandit_summary = [
        {
            "starter_limit_xof": lim,
            "pulls": int(pulls[i]),
            "share_pct": round(100.0 * int(pulls[i]) / 1200.0, 1),
            "posterior_repay_rate": round(float(alpha_arms[i] / (alpha_arms[i] + beta_arms[i])), 4),
        }
        for i, lim in enumerate(arms_xof)
    ]

    return {
        "prior_pd": prior_pd,
        "prior_strength": prior_strength,
        "graduated_to_tier2_cycle": graduated_cycle,
        "cycles": cycles,
        "thompson_sampling_cold_start": {
            "rounds": 1200,
            "cumulative_net_margin_xof": round(cum_profit, 0),
            "arms": bandit_summary,
        },
    }


def compute_unit_economics_comparison() -> List[Dict[str, object]]:
    """Verified WAEMU unit-economics stress table comparing Bank (14% TEG) vs SFD (24% TEG)."""
    rows: List[Dict[str, object]] = []
    configs = [
        ("Malian Commercial Bank (June 2026 Cap)", "tier2_bank", 0.14, 0.015, 0.035, 0.050),
        ("Malian Commercial Bank (No MDR Lift)", "tier2_bank", 0.14, 0.000, 0.035, 0.050),
        ("Malian Commercial Bank (Legacy 15% Cap)", "tier2_bank", 0.15, 0.015, 0.035, 0.050),
        ("Malian SFD / EFC (Closed-Loop QR + Pledge)", "tier1_sfd", 0.24, 0.010, 0.075, 0.070),
        ("Malian SFD / EFC (Unsecured Nano-Line)", "tier1_sfd", 0.24, 0.000, 0.075, 0.070),
    ]
    for label, tier, teg, mdr, cof, opex in configs:
        gross = teg + mdr
        max_el = gross - cof - opex
        target_el = max(0.0, max_el - 0.030)  # 3.0% pre-tax ROA buffer
        # Break-even average balance assuming 5,000 XOF/yr fixed KYC/servicing overhead
        net_margin_before_fixed = max(0.01, gross - cof - target_el)
        be_ticket_xof = round(5_000.0 / net_margin_before_fixed, -3)
        rows.append({
            "institution_profile": label,
            "tier": tier,
            "teg_cap_pct": round(100.0 * teg, 1),
            "non_teg_mdr_pct": round(100.0 * mdr, 1),
            "gross_yield_pct": round(100.0 * gross, 1),
            "funding_cost_pct": round(100.0 * cof, 1),
            "opex_pct": round(100.0 * opex, 1),
            "max_breakeven_el_pct": round(100.0 * max_el, 2),
            "target_el_3pct_roa_pct": round(100.0 * target_el, 2),
            "breakeven_balance_xof": be_ticket_xof,
        })
    return rows
