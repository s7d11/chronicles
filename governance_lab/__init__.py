"""Volume II, Edition No. 3 — Mali Governance, Sovereign Debt, Employment, Resources & Development.

Layered Architecture (per software-craftsmanship):
- governance_lab.domain: Pure domain types, 60-indicator catalog, MSGDI-60 math,
  5 econometric/optimization models, and Cooke-DeGroot-Kemeny Delphi operators (zero I/O deps).
- governance_lab.infrastructure: Bounded-memory official crawlers, zero-disk Hugging Face
  streaming repository, non-Vertex/non-Gemini LLM gateway, and Lean 4.36.0 compiler adapter.
- governance_lab.application: Use-case orchestration with strict Command-Query Separation.
- governance_lab.cli: Delivery CLI entrypoint.
"""

from __future__ import annotations

SCHEMA_VERSION = "vol2-ed3.v1"
EDITION_ID = "vol-02-no-03"
COMPANION_ID = "vol2-ed3-observatory"
HF_REPO_ID = "s7d11/chronicles-vol2-ed3-governance"
