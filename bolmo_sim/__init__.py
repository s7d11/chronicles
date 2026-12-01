"""Zero-inference Bolmo byte-level tokenization, reversed-trie, and patching simulator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from proof_lab import DATASET_LANGS, LANG_SPECS


@dataclass(frozen=True)
class LockedModelSpec:
    """Locked 5-model comparative roster for Vol. I · Edition No. 5."""

    key: str
    display_name: str
    hf_repo_id: str
    family: str
    tokenizer_type: str
    vocab_size: int
    d_model: int
    max_ctx: int
    tied_embeddings: bool
    cpu_ple_mb: float = 0.0
    parent_hf_repo_id: str | None = None
    notes: str = ""


LOCKED_MODELS: Tuple[LockedModelSpec, ...] = (
    LockedModelSpec(
        key="bolmo_1b",
        display_name="Bolmo-1B (Dolma2 parent)",
        hf_repo_id="allenai/Bolmo-1B",
        parent_hf_repo_id="allenai/dolma2-tokenizer",
        family="Bolmo Byte-Level",
        tokenizer_type="byte_520+dolma2_trie",
        vocab_size=520,
        d_model=2048,
        max_ctx=4096,
        tied_embeddings=False,
        notes="520-ID byte+boundary codec; parent Dolma2 V_sub=100,278 for Stage-1/trie.",
    ),
    LockedModelSpec(
        key="gemma_4",
        display_name="Gemma-4 (31B / Sebeni-E2B)",
        hf_repo_id="google/gemma-4-31b-it",
        family="Google SentencePiece",
        tokenizer_type="sentencepiece_bytefallback",
        vocab_size=262144,
        d_model=5376,
        max_ctx=262144,
        tied_embeddings=True,
        cpu_ple_mb=4700.0,
        notes="262,144 SentencePiece BPE shared with Sebeni-Gemma-4-E2B-GRPO-50 (+4.7 GB CPU PLE on E2B).",
    ),
    LockedModelSpec(
        key="glm_5_3_flash",
        display_name="GLM-5.3-Flash",
        hf_repo_id="zai-org/GLM-5.3-Flash",
        family="GLM-5 ByteLevel BPE",
        tokenizer_type="bytelevel_bpe",
        vocab_size=154856,
        d_model=4096,
        max_ctx=1048576,
        tied_embeddings=False,
        notes="Top Open Frontier MALI13 model (Q=64.48); config padded vocab 154,880, tokenizer 154,856.",
    ),
    LockedModelSpec(
        key="qwen3_8_27b",
        display_name="Qwen3.8-27B",
        hf_repo_id="Qwen/Qwen3.8-27B",
        family="Qwen3 ByteLevel BPE",
        tokenizer_type="bytelevel_bpe",
        vocab_size=248077,
        d_model=5120,
        max_ctx=262144,
        tied_embeddings=False,
        notes="Cached Qwen3.8-27B tokenizer (248,077 tokens; config padded 248,320; standard Qwen3=151,936).",
    ),
    LockedModelSpec(
        key="nemotron_3_ultra",
        display_name="NVIDIA-Nemotron-3-Ultra-550B",
        hf_repo_id="nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16",
        family="NVIDIA ByteLevel BPE",
        tokenizer_type="bytelevel_bpe",
        vocab_size=131072,
        d_model=8192,
        max_ctx=262144,
        tied_embeddings=False,
        notes="Chronicle coordinator BPE baseline (131,072 vocab, 55B active / 550B total).",
    ),
)

LOCKED_MODEL_BY_KEY: Dict[str, LockedModelSpec] = {m.key: m for m in LOCKED_MODELS}

__all__ = [
    "DATASET_LANGS",
    "LANG_SPECS",
    "LOCKED_MODELS",
    "LOCKED_MODEL_BY_KEY",
    "LockedModelSpec",
]
