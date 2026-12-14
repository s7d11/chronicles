"""Immutable WAEMU/Mali regulatory constants, 6 Malian archetypes, 6-agent roster, and reason codes.

Zero external HTTP, SDK, or filesystem dependencies (strict inward dependency rule).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


class CreditDomainError(Exception):
    """Base typed domain error for Volume II, Edition No. 4."""


class VertexGeminiPolicyError(CreditDomainError):
    """Raised if any Vertex AI, Gemini model, or unpinned auto-router is requested."""


class RegulatoryInvariantError(CreditDomainError):
    """Raised if a statutory BCEAO or prudential precondition is violated."""


def assert_no_vertex_gemini(provider: str, model_id: str) -> None:
    """Enforce Chronicle Vol. II zero-Vertex / zero-Gemini invariant (open-weight Gemma 4 allowed)."""
    prov = (provider or "").strip().lower()
    mid = (model_id or "").strip().lower()
    if "vertex" in prov or "vertex" in mid or "gemini" in prov or "gemini" in mid:
        raise VertexGeminiPolicyError(
            f"Forbidden provider/model ({provider!r}, {model_id!r}): Vertex AI and Gemini APIs are excluded."
        )
    if mid == "openrouter/free":
        raise VertexGeminiPolicyError(
            "Unpinned 'openrouter/free' auto-router is forbidden because it can route to Gemini."
        )


# ---------------------------------------------------------------------------
# Verified WAEMU / BCEAO & Mali Financial Inclusion Baselines (2025-2026)
# ---------------------------------------------------------------------------
WAEMU_BASELINES: Dict[str, object] = {
    "bank_teg_cap": 0.14,              # UMOA Decision No. 19 (Dec 29, 2025), effective June 1, 2026
    "bank_teg_cap_legacy": 0.15,       # Prior 2013/2014 framework
    "sfd_teg_cap": 0.24,               # SFDs & EFCs statutory TEG ceiling
    "bceao_refi_rate": 0.0325,         # BCEAO main refinancing rate (cut June 16, 2025; held 2026)
    "bceao_marginal_rate": 0.0525,     # BCEAO marginal lending facility
    "findex_2025_account_pct": 54.8,   # World Bank Global Findex 2025 (2024 data, adults 15+)
    "findex_2021_account_pct": 43.5,   # World Bank Global Findex 2021
    "bceao_tgusf_mali_pct": 61.9,      # BCEAO Annual Financial Inclusion Report (Mali utilization)
    "strict_bank_penetration_pct": 16.5,
    "broad_formal_bank_sfd_pct": 30.5,
    "bic_uemoa_coverage_pct": 4.5,     # <5% adult coverage in WAEMU outside CI
    "uemoa_bank_npl_pct": 8.8,         # Regional gross NPL average (8.5% - 9.1%)
    "basel_retail_risk_weight": 0.75,  # BCEAO Basel II/III qualifying retail RW
    "min_car_ratio": 0.115,            # WAEMU minimum capital adequacy ratio
    "npl_provision_90dpd": 0.20,       # BCEAO Instruction n°026-11-2016
    "npl_provision_180dpd": 0.50,
    "npl_provision_360dpd": 1.00,
    "pi_spi_launch_date": "2025-09-30",
    "apdp_privacy_law": "Loi n°2013-015 du 21 mai 2013 (Art. 11)",
    "usury_decision_ref": "UMOA Décision n°19 du 29 décembre 2025 / BCEAO Avis n°007-12-2025",
    "dsti_max_ceiling": 0.35,          # Conservative retail affordability ceiling (35% stressed net cashflow)
    "sim_swap_veto_days": 14,          # Hard-veto window after SIM-swap / IMEI change
    "min_wallet_tenure_days": 90,      # Minimum active mobile-money history before unsecured draw
    "max_shared_device_degree": 2,     # >=3 shared devices triggers mule-ring hard-veto
    "min_raroc_hurdle": 0.12,          # 12% minimum Risk-Adjusted Return on Economic Capital
    "bank_target_el": 0.04,            # <= 4.0% Expected Loss target for ~3% ROA at 14% TEG
    "sfd_target_el": 0.075,            # <= 7.5% Expected Loss target for ~3% ROA at 24% TEG
    "air_fairness_floor": 0.80,        # Adverse Impact Ratio >= 0.80 across rural/USSD proxies
}


@dataclass(frozen=True)
class ArchetypeSpec:
    archetype_id: str
    label: str
    cohort_share: float
    primary_regions: Tuple[str, ...]
    urban_prob: float
    smartphone_prob: float
    default_tier: str  # "tier1_sfd" | "tier2_bank"
    description: str


MALIAN_ARCHETYPES: Tuple[ArchetypeSpec, ...] = (
    ArchetypeSpec(
        "bamako_salaried_formal",
        "Bamako Salaried Formal",
        0.14,
        ("Bamako", "Kati"),
        urban_prob=0.95,
        smartphone_prob=0.92,
        default_tier="tier2_bank",
        description="Civil servants and formal private-sector employees with steady monthly inflows and EDM-SA/SOMAGEP bills.",
    ),
    ArchetypeSpec(
        "urban_micro_merchant",
        "Urban Micro-Merchant",
        0.22,
        ("Bamako", "Sikasso", "Ségou", "Kayes"),
        urban_prob=0.88,
        smartphone_prob=0.78,
        default_tier="tier1_sfd",
        description="Boutique, grain, and hardware vendors with high-velocity PI-SPI / merchant QR inflows and zero formal bureau file.",
    ),
    ArchetypeSpec(
        "informal_tontine_trader",
        "Informal Market Trader & Tontine Member",
        0.24,
        ("Ségou", "Bamako", "Kayes", "Sikasso"),
        urban_prob=0.62,
        smartphone_prob=0.35,
        default_tier="tier1_sfd",
        description="Produce and textile traders (predominantly women on USSD/feature phones) anchored by digitized tontine/VSLA savings pledges.",
    ),
    ArchetypeSpec(
        "rural_agri_seasonal",
        "Peri-Urban / Rural Agri-Seasonal Producer",
        0.18,
        ("Koutiala", "Mopti", "Koulikoro", "Sikasso"),
        urban_prob=0.20,
        smartphone_prob=0.38,
        default_tier="tier1_sfd",
        description="Cotton, cereal, and livestock producers with pronounced seasonal inflow volatility and Harmattan/lean-season shock exposure.",
    ),
    ArchetypeSpec(
        "youth_mobile_gig",
        "Youth Mobile-Money Gig Worker (18–29)",
        0.15,
        ("Bamako", "Sikasso", "Ségou", "Kati"),
        urban_prob=0.82,
        smartphone_prob=0.85,
        default_tier="tier1_sfd",
        description="Moto-taxi, delivery, and airtime resellers with thin balances, frequent small top-ups, and short wallet tenure.",
    ),
    ArchetypeSpec(
        "adversarial_fraud_ring",
        "Adversarial Fraud / SIM-Swap / Mule Ring",
        0.07,
        ("Bamako", "Kayes", "Sikasso"),
        urban_prob=0.85,
        smartphone_prob=0.95,
        default_tier="tier1_sfd",
        description="Synthetic or hijacked MSISDNs exhibiting recent SIM swaps (<14d), short wallet tenure (<90d), shared mule devices, or circular P2P pumping.",
    ),
)

assert abs(sum(a.cohort_share for a in MALIAN_ARCHETYPES) - 1.0) < 1e-9

ARCHETYPE_BY_ID: Dict[str, ArchetypeSpec] = {a.archetype_id: a for a in MALIAN_ARCHETYPES}


# ---------------------------------------------------------------------------
# Feature Specification & Economic Monotonicity Constraints (+1 = higher risk, -1 = lower risk)
# ---------------------------------------------------------------------------
FEATURE_NAMES: Tuple[str, ...] = (
    "mm_net_inflow_90d_xof",      # -1: higher verified inflow lowers PD
    "inflow_volatility_cv",       # +1: higher volatility raises PD
    "cico_retention_ratio",       # -1: higher wallet balance retention lowers PD
    "zero_balance_days_90d",      # +1: more liquidity-dry days raises PD
    "airtime_topup_cadence_days", # +1: erratic/long gaps raise PD
    "utility_bill_ontime_ratio",  # -1: regular EDM-SA/SOMAGEP payments lower PD
    "merchant_qr_repeat_ratio",   # -1: repeat merchant/QR customers lower PD
    "tontine_pledge_ratio",       # -1: pledged savings / requested limit lowers PD/LGD
    "wallet_tenure_days",         # -1: longer active wallet tenure lowers PD
    "existing_dsti_ratio",        # +1: higher existing debt service raises PD
    "cercle_macro_stress_idx",    # +1: higher regional macro/conflict stress raises PD
)

# Economic monotonicity constraint for HistGradientBoostingClassifier (+1 risk-increasing, -1 risk-decreasing)
MONOTONIC_CONSTRAINTS: Tuple[int, ...] = (
    -1,  # mm_net_inflow_90d_xof
    +1,  # inflow_volatility_cv
    -1,  # cico_retention_ratio
    +1,  # zero_balance_days_90d
    +1,  # airtime_topup_cadence_days
    -1,  # utility_bill_ontime_ratio
    -1,  # merchant_qr_repeat_ratio
    -1,  # tontine_pledge_ratio
    -1,  # wallet_tenure_days
    +1,  # existing_dsti_ratio
    +1,  # cercle_macro_stress_idx
)

assert len(FEATURE_NAMES) == len(MONOTONIC_CONSTRAINTS)


# ---------------------------------------------------------------------------
# 6-Agent Neuro-Symbolic Credit Committee Roster (Zero Vertex / Zero Gemini)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class CommitteeAgentSpec:
    agent_id: str
    role_title: str
    provider: str       # "adaption" | "nvidia"
    model_id: str
    fallback_provider: str
    fallback_model_id: str
    mandate: str
    can_hard_veto: bool = False


CREDIT_COMMITTEE_ROSTER: Tuple[CommitteeAgentSpec, ...] = (
    CommitteeAgentSpec(
        "agent_1_cashflow_normalizer",
        "Alternative-Data Cashflow & Signal Normalizer",
        provider="adaption",
        model_id="gemma-4-31b-it",
        fallback_provider="nvidia",
        fallback_model_id="nvidia/nemotron-3.5-lightning-30b-a3b",
        mandate="Audit 90-day mobile money inflows, CICO retention, airtime cadence, utility regularity, and tontine pledge consistency.",
    ),
    CommitteeAgentSpec(
        "agent_2_fraud_kyc_veto",
        "Fraud, SIM-Swap & NINA/AES KYC Hard-Veto Officer",
        provider="nvidia",
        model_id="mistralai/mistral-large-4-1t-a52b",
        fallback_provider="adaption",
        fallback_model_id="deepseek-v4-flash",
        mandate="Enforce non-compensatory KYC/NINA verification, SIM-swap >=14d age, wallet tenure >=90d, and mule-ring device graph rules.",
        can_hard_veto=True,
    ),
    CommitteeAgentSpec(
        "agent_3_quant_pd_scorer",
        "Quantitative PD / LGD / EAD & IFRS 9 Risk Analyst",
        provider="adaption",
        model_id="qwen3.8-27b",
        fallback_provider="nvidia",
        fallback_model_id="nvidia/nemotron-3.5-lightning-30b-a3b",
        mandate="Interpret calibrated WoE-Logistic & Monotonic-GBDT PD, revolving CCF/EAD, IFRS 9 Stage 1/2 ECL, and cold-start Bayesian prior.",
    ),
    CommitteeAgentSpec(
        "agent_4_sahel_macro_stress",
        "Sahelian Macro & Seasonal Stress-Test Analyst",
        provider="nvidia",
        model_id="nvidia/nemotron-3-ultra-550b-a55b",
        fallback_provider="adaption",
        fallback_model_id="gemma-4-31b-it",
        mandate="Apply regional cercle stress, agricultural lean-season cashflow shocks, and stressed DSTI affordability ceilings.",
    ),
    CommitteeAgentSpec(
        "agent_5_bceao_compliance",
        "BCEAO Usury (14%/24% TEG), Fairness & APDP Auditor",
        provider="adaption",
        model_id="glm-5.3-flash",
        fallback_provider="nvidia",
        fallback_model_id="stepfun-ai/step-5-preview",
        mandate="Verify strict BCEAO Decision No. 19 TEG cap (14% Bank / 24% SFD), RAROC solvency floor, AIR >=0.80 fairness, and APDP Law 2013-015 residency.",
        can_hard_veto=True,
    ),
    CommitteeAgentSpec(
        "agent_6_committee_chair",
        "Credit Committee Chair & Multilingual Adverse-Action Scribe",
        provider="nvidia",
        model_id="nvidia/nemotron-3.5-super-vl-120b-a12b",
        fallback_provider="nvidia",
        fallback_model_id="mistralai/mistral-large-4-1t-a52b",
        mandate="Synthesize deterministic kernel outputs and specialist votes into an immutable credit memo, HITL escalation flag, and grounded French/English adverse-action notice.",
    ),
)

for _ag in CREDIT_COMMITTEE_ROSTER:
    assert_no_vertex_gemini(_ag.provider, _ag.model_id)
    assert_no_vertex_gemini(_ag.fallback_provider, _ag.fallback_model_id)


# ---------------------------------------------------------------------------
# Deterministic Adverse-Action Reason Codes (French + English)
# ---------------------------------------------------------------------------
ADVERSE_ACTION_CODES: Dict[str, Dict[str, str]] = {
    "VETO_KYC_UNVERIFIED": {
        "en": "National biometric identity (NINA / AES ID) could not be verified.",
        "fr": "Identité biométrique nationale (NINA / Carte AES) non vérifiée.",
    },
    "VETO_BIC_CONSENT_MISSING": {
        "en": "Prior express written consent for BIC-UEMOA credit bureau reporting is required.",
        "fr": "Consentement préalable exprès et écrit requis pour la consultation/déclaration BIC-UEMOA.",
    },
    "VETO_SIM_SWAP_RECENT": {
        "en": "Credit activation is paused for 14 days following a recent SIM-swap or device change.",
        "fr": "Activation du crédit suspendue pendant 14 jours après un changement récent de carte SIM.",
    },
    "VETO_TENURE_SHORT": {
        "en": "Active mobile-money account tenure is below the 90-day minimum history threshold.",
        "fr": "Ancienneté du compte mobile money inférieure au seuil minimum de 90 jours.",
    },
    "VETO_MULE_DEVICE_RING": {
        "en": "Shared-device anomaly detected across multiple accounts (anti-fraud hold).",
        "fr": "Anomalie d'appareil partagé entre plusieurs comptes détectée (blocage anti-fraude).",
    },
    "VETO_USURY_RAROC_UNVIABLE": {
        "en": "Risk-adjusted pricing cannot satisfy BCEAO statutory TEG cap and solvency floor.",
        "fr": "Tarification ajustée au risque incompatible avec le plafond légal du TEG BCEAO et le seuil de solvabilité.",
    },
    "VETO_DSTI_EXCEEDED": {
        "en": "Stressed debt-service-to-income ratio exceeds the 35% affordability ceiling.",
        "fr": "Taux d'endettement sous stress supérieur au plafond de solvabilité de 35 %.",
    },
    "mm_net_inflow_90d_xof": {
        "en": "Verified 90-day mobile-money net inflows are below the requested limit tier.",
        "fr": "Flux nets vérifiés sur 90 jours (mobile money) insuffisants pour le plafond demandé.",
    },
    "inflow_volatility_cv": {
        "en": "High month-to-month cashflow volatility increases seasonal repayment risk.",
        "fr": "Forte volatilité des encaissements augmentant le risque saisonnier de remboursement.",
    },
    "cico_retention_ratio": {
        "en": "Low wallet balance retention after cash-in reduces liquidity buffer.",
        "fr": "Faible conservation de solde après dépôt réduisant la marge de liquidité.",
    },
    "zero_balance_days_90d": {
        "en": "Frequent zero-balance days over the past 90 days indicate tight liquidity.",
        "fr": "Nombre élevé de jours à solde nul sur les 90 derniers jours.",
    },
    "airtime_topup_cadence_days": {
        "en": "Irregular mobile airtime top-up cadence signals unstable activity.",
        "fr": "Fréquence irrégulière de recharge téléphonique.",
    },
    "utility_bill_ontime_ratio": {
        "en": "Limited on-time utility bill payment history (EDM-SA / SOMAGEP).",
        "fr": "Historique limité de paiements ponctuels de factures (EDM-SA / SOMAGEP).",
    },
    "merchant_qr_repeat_ratio": {
        "en": "Low repeat merchant QR / PI-SPI transaction consistency.",
        "fr": "Faible récurrence des encaissements marchands QR / PI-SPI.",
    },
    "tontine_pledge_ratio": {
        "en": "Insufficient savings or tontine pledge (nantissement) for starter-tier coverage.",
        "fr": "Épargne bloquée ou nantissement de tontine insuffisant pour le palier initial.",
    },
    "wallet_tenure_days": {
        "en": "Short observed mobile-money behavioral history.",
        "fr": "Historique comportemental mobile money encore court.",
    },
    "existing_dsti_ratio": {
        "en": "Existing monthly debt obligations constrain incremental revolving capacity.",
        "fr": "Charges mensuelles de dettes existantes limitant la capacité d'endettement.",
    },
    "cercle_macro_stress_idx": {
        "en": "Elevated regional seasonal or macroeconomic stress factor applied.",
        "fr": "Facteur de stress macroéconomique ou saisonnier régional élevé.",
    },
}
