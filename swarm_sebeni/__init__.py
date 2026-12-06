"""Swarm-Sebeni: Morphotactically-constrained multi-agent simulation package.

Grounded read-only in mlsftwrs/sebeni (https://github.com/mlsftwrs/sebeni).
Backend host: Railway (FastAPI + WebSocket/SSE).
LLM Providers: Adaption Labs (primary) -> NVIDIA Build NIM (fallback) -> Layer 1 tabular floor.
Strictly zero Vercel, zero Cloud Run, zero Vertex/Gemini.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SEBENI_ROOT_DEFAULT = Path("/home/seb/sebenx/sebeni")
SITE_DATA_DIR = REPO_ROOT / "site" / "data"

# Five-language Malian typological quintet (verified in mlsftwrs/sebeni/beni/data/baselines/)
LANGUAGES: Tuple[str, ...] = ("bam", "ful", "mey", "bmq", "ses")
SIZE_CONTROLLED_QUARTET: Tuple[str, ...] = ("ful", "mey", "bmq", "ses")

LANGUAGE_META: Dict[str, Dict[str, str]] = {
    "bam": {
        "name": "Bambara",
        "family": "Manding / Niger-Congo",
        "typology": "Isolating / analytic TAM particles; high-density Manding anchor",
    },
    "ful": {
        "name": "Maasina Fulfulde",
        "family": "Atlantic / Niger-Congo",
        "typology": "Rich suffixal noun-class agreement (~20+ classes) & consonant mutation",
    },
    "mey": {
        "name": "Hassaniya Arabic",
        "family": "Semitic / Afroasiatic",
        "typology": "Non-concatenative root-and-pattern templates & al- proclitic assimilation",
    },
    "bmq": {
        "name": "Bomu",
        "family": "Gur / Niger-Congo",
        "typology": "Gur noun-class suffixing; separates genetic family from typology",
    },
    "ses": {
        "name": "Koyraboro Senni",
        "family": "Songhay",
        "typology": "Agglutinative postpositional/suffixal; independent macro-phylum",
    },
}


class AblationArm(str, Enum):
    ARM_A = "arm_a"  # Full Swarm-Sebeni: FST enabled, ungrounded, tiered T0->T3
    ARM_B = "arm_b"  # Unconstrained control: FST disabled, ungrounded, tiered T0->T3
    ARM_C = "arm_c"  # Flat-agency control: FST enabled, ungrounded, all tiers unlocked
    ARM_D = "arm_d"  # Oracle-grounded bound: FST enabled, pre-assigned dictionary, tiered T0->T3


ALL_ARMS: Tuple[AblationArm, ...] = (
    AblationArm.ARM_A,
    AblationArm.ARM_B,
    AblationArm.ARM_C,
    AblationArm.ARM_D,
)


@dataclass(frozen=True)
class CampaignProfile:
    run_id: str
    title: str
    description: str
    layer1_arms: Tuple[AblationArm, ...]
    layer1_seeds: int
    layer1_ticks: int
    spatial_radii: Tuple[float, ...]
    spatial_seeds: int
    layer2_arms: Tuple[AblationArm, ...]
    layer2_seeds: int
    layer2_ticks: int
    turnover_tick: int  # 0 disables mid-run 25% novice turnover
    shock_tick: int     # 0 disables mid-run resource relocation shock
    epoch_interval: int = 25
    hf_upload_every: int = 10


CAMPAIGN_PROFILES: Dict[str, CampaignProfile] = {
    "run1_validation": CampaignProfile(
        run_id="run1_validation",
        title="Run 1: Validation Campaign (105 Episodes)",
        description=(
            "End-to-end validation across all 5 Malian languages (bam, ful, mey, bmq, ses): "
            "4 arms x 5 langs x 5 seeds Layer 1 (2,000 ticks) + 1 arm (A) x 5 langs x 1 seed "
            "Layer 2 LLM Sovereigns (2,500 ticks)."
        ),
        layer1_arms=ALL_ARMS,
        layer1_seeds=5,
        layer1_ticks=2000,
        spatial_radii=(),
        spatial_seeds=0,
        layer2_arms=(AblationArm.ARM_A,),
        layer2_seeds=1,
        layer2_ticks=2500,
        turnover_tick=1000,
        shock_tick=1500,
        epoch_interval=50,
        hf_upload_every=10,
    ),
    "run2_extended": CampaignProfile(
        run_id="run2_extended",
        title="Run 2: Extended Conclusive Campaign (765 Episodes)",
        description=(
            "High-power conclusive campaign across all 5 Malian languages: "
            "Stage 1A (4 arms x 5 langs x 30 seeds = 600 eps at 10,000 ticks with Tick 5,000 "
            "25% novice turnover & Tick 7,500 resource shock) + Stage 1B (75 net-new spatial "
            "dialect eps) + Stage 2 (3 arms x 5 langs x 6 seeds = 90 paced Layer 2 LLM Sovereign eps)."
        ),
        layer1_arms=ALL_ARMS,
        layer1_seeds=30,
        layer1_ticks=10000,
        spatial_radii=(2.0, 6.0, 999.0),  # 3.5 already covered by Arm A in Stage 1A
        spatial_seeds=5,
        layer2_arms=(AblationArm.ARM_A, AblationArm.ARM_B, AblationArm.ARM_C),
        layer2_seeds=6,
        layer2_ticks=2500,
        turnover_tick=5000,
        shock_tick=7500,
        epoch_interval=50,
        hf_upload_every=10,
    ),
}

# Provider constants (Adaption Labs primary -> NVIDIA Build fallback; zero Vertex/Gemini)
ADAPTION_BASE_URL = "https://api.prod.adaptionlabs.ai/api/v1"
ADAPTION_MODELS: Tuple[str, ...] = (
    "gemma-4-26b-a4b-it",
    "gemma-4-31b-it",
    "glm-5.3-flash",
    "deepseek-v4-flash",
    "qwen3.8-27b",
)
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_MODELS: Tuple[str, ...] = (
    "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
)

HF_DATASET_REPO = "s7d11/chronicles-vol1-ed7-swarm-sebeni"
