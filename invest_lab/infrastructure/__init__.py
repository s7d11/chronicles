"""Infrastructure adapters for Vol. II, No. 5 (The Bamako Terminal).

Provides:
- Zero-local-disk async market & institutional scrapers (BRVM, GLEIF, OpenSanctions, Mali portals)
- Zero-Vertex / Zero-Gemini async Adaption Labs + NVIDIA Build LLM gateway
- Zero-local-disk io.BytesIO Hugging Face dataset streaming repository
"""

from __future__ import annotations

from invest_lab.infrastructure.hf_repository import (
    DEFAULT_HF_REPO_ID,
    InvestHfStreamingRepository,
    build_hf_dataset_card_markdown,
    encode_jsonl_bytes,
    flatten_record_for_hf_viewer,
    push_vol2_ed5_to_hf,
)
from invest_lab.infrastructure.llm_gateway import (
    ADAPTION_BASE_URL,
    NVIDIA_BASE_URL,
    InvestmentLlmGateway,
    assert_no_vertex_gemini,
    load_dotenv_into_env,
    parse_json_payload,
    strip_reasoning_tags,
)
from invest_lab.infrastructure.market_sources import (
    collect_all_market_sources,
    collect_all_market_sources_async,
    fetch_brvm_equities,
    fetch_brvm_mali_bonds,
    fetch_gleif_mali_entities,
    fetch_institutional_receipts,
    fetch_opensanctions_debarred,
    parse_brvm_equities_html,
    parse_brvm_mali_bonds_html,
    parse_gleif_lei_payload,
)

__all__ = [
    "ADAPTION_BASE_URL",
    "DEFAULT_HF_REPO_ID",
    "InvestHfStreamingRepository",
    "InvestmentLlmGateway",
    "NVIDIA_BASE_URL",
    "assert_no_vertex_gemini",
    "build_hf_dataset_card_markdown",
    "collect_all_market_sources",
    "collect_all_market_sources_async",
    "encode_jsonl_bytes",
    "fetch_brvm_equities",
    "fetch_brvm_mali_bonds",
    "fetch_gleif_mali_entities",
    "fetch_institutional_receipts",
    "fetch_opensanctions_debarred",
    "flatten_record_for_hf_viewer",
    "load_dotenv_into_env",
    "parse_brvm_equities_html",
    "parse_brvm_mali_bonds_html",
    "parse_gleif_lei_payload",
    "parse_json_payload",
    "push_vol2_ed5_to_hf",
    "strip_reasoning_tags",
]
