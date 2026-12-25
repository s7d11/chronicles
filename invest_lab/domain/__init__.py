"""Pure domain layer for Volume II, Edition No. 5 (The Bamako Terminal)."""

from __future__ import annotations

from invest_lab.domain.catalog import (
    ADVISORY_COMMITTEE,
    ADVERSARIAL_TRAPS,
    CITIZEN_PROFILES,
    CommitteeAgentSpec,
    InvestDomainError,
    MALI_CORPORATE_ANCHORS,
    MALI_MARKET_COSTS,
    OHADA_AUDIT_THRESHOLDS,
    OHADA_LEGAL_FORMS,
    OhadaComplianceError,
    OhadaLegalFormSpec,
    PROFILE_BY_ID,
    VertexGeminiPolicyError,
    assert_no_vertex_gemini,
    ohada_legal_forms_as_dicts,
)
from invest_lab.domain.ohada_kernel import (
    VALID_VERDICTS,
    compute_valuation_and_risk,
    evaluate_citizen_suitability,
    evaluate_entity_compliance,
    merge_live_market_into_entities,
)
from invest_lab.domain.rationality_benchmark import (
    build_benchmark_scenarios,
    score_regimes,
)

__all__ = [
    "ADVISORY_COMMITTEE",
    "ADVERSARIAL_TRAPS",
    "CITIZEN_PROFILES",
    "CommitteeAgentSpec",
    "InvestDomainError",
    "MALI_CORPORATE_ANCHORS",
    "MALI_MARKET_COSTS",
    "OHADA_AUDIT_THRESHOLDS",
    "OHADA_LEGAL_FORMS",
    "OhadaComplianceError",
    "OhadaLegalFormSpec",
    "PROFILE_BY_ID",
    "VALID_VERDICTS",
    "VertexGeminiPolicyError",
    "assert_no_vertex_gemini",
    "build_benchmark_scenarios",
    "compute_valuation_and_risk",
    "evaluate_citizen_suitability",
    "evaluate_entity_compliance",
    "merge_live_market_into_entities",
    "ohada_legal_forms_as_dicts",
    "score_regimes",
]
