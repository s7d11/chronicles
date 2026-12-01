"""Bolmo 520-ID byte+boundary codec and closed-form embedding/LM-head parameter calculators."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import AbstractSet, Any, Dict, List, Optional, Sequence, Tuple

SPECIAL_TOKENS: Tuple[str, ...] = ("<pad>", "<bos>", "<eos>", "<bpe_token_end>")
OFFSET: int = len(SPECIAL_TOKENS)  # 4
HALF: int = OFFSET + 256  # 260
VOCAB_SIZE: int = HALF * 2  # 520

BYTES_BF16: int = 2
BYTES_FP32: int = 4
BYTES_PER_MB: float = 1_000_000.0
BYTES_PER_GB: float = 1_000_000_000.0

GEMMA4_E2B_CPU_PLE_MB: float = 4700.0  # 4.7 GB embed_tokens_per_layer in bench/adapters/local_sebeni.py


@dataclass(frozen=True)
class DecodedByteToken:
    """Decoded representation of a Bolmo 520-ID token."""

    token_id: int
    is_end: bool
    local_id: int
    byte_val: Optional[int]
    special_token: Optional[str]


def encode_special(special_idx: int, *, is_end: bool = False) -> int:
    """Encode a special token index (0..3) into non-end (0..3) or boundary-end (260..263)."""
    if not 0 <= special_idx < OFFSET:
        raise ValueError(f"special_idx must be in 0..{OFFSET - 1}, got {special_idx}")
    return special_idx + (HALF if is_end else 0)


def encode_byte(byte_val: int, *, is_end: bool = False) -> int:
    """Encode a raw UTF-8 byte (0..255) into 4..259 (non-end) or 264..519 (boundary-end)."""
    if not 0 <= byte_val <= 255:
        raise ValueError(f"byte_val must be in 0..255, got {byte_val}")
    return byte_val + (OFFSET + HALF if is_end else OFFSET)


def encode_bytes(
    data: bytes,
    *,
    end_offsets: Optional[AbstractSet[int]] = None,
    end_mask: Optional[Sequence[bool]] = None,
) -> List[int]:
    """Encode raw UTF-8 bytes into Bolmo 520-ID tokens given boundary-end byte indices."""
    if end_mask is not None and len(end_mask) != len(data):
        raise ValueError(f"end_mask length {len(end_mask)} != data length {len(data)}")
    ends = end_offsets or set()
    out: List[int] = []
    for idx, b in enumerate(data):
        is_end = bool(end_mask[idx]) if end_mask is not None else (idx in ends)
        out.append(encode_byte(b, is_end=is_end))
    return out


def encode_text(
    text: str,
    *,
    end_offsets: Optional[AbstractSet[int]] = None,
    end_mask: Optional[Sequence[bool]] = None,
) -> List[int]:
    """UTF-8 encode text and map each byte to Bolmo's 520-ID byte+boundary space."""
    return encode_bytes(text.encode("utf-8"), end_offsets=end_offsets, end_mask=end_mask)


def decode_id(token_id: int) -> DecodedByteToken:
    """Decode a Bolmo 520-ID token via is_end=(id>=260), local=id%260."""
    if not 0 <= token_id < VOCAB_SIZE:
        raise ValueError(f"token_id must be in 0..{VOCAB_SIZE - 1}, got {token_id}")
    is_end = token_id >= HALF
    local = token_id % HALF
    if local < OFFSET:
        return DecodedByteToken(
            token_id=token_id,
            is_end=is_end,
            local_id=local,
            byte_val=None,
            special_token=SPECIAL_TOKENS[local],
        )
    return DecodedByteToken(
        token_id=token_id,
        is_end=is_end,
        local_id=local,
        byte_val=local - OFFSET,
        special_token=None,
    )


def decode_ids(token_ids: Sequence[int]) -> Tuple[bytes, List[int]]:
    """Decode a sequence of Bolmo token IDs into (raw_utf8_bytes, boundary_end_byte_indices)."""
    raw = bytearray()
    end_indices: List[int] = []
    for tid in token_ids:
        dec = decode_id(tid)
        if dec.byte_val is not None:
            byte_pos = len(raw)
            raw.append(dec.byte_val)
            if dec.is_end:
                end_indices.append(byte_pos)
    return bytes(raw), end_indices


def decode_text(token_ids: Sequence[int]) -> Tuple[str, List[int]]:
    """Decode Bolmo token IDs back to UTF-8 text (errors='replace') and boundary end byte offsets."""
    raw, ends = decode_ids(token_ids)
    return raw.decode("utf-8", errors="replace"), ends


@dataclass(frozen=True)
class EmbeddingBudget:
    """Closed-form parameter and memory accounting for embedding + LM-head tables."""

    id: str
    label: str
    regime: str
    model_ref: str
    vocab_size: int
    subword_vocab_size: int
    d_model: int
    d_hash: int
    b_hash: int
    tied: bool
    input_params: int
    lm_head_params: int
    total_embed_params: int
    bf16_bytes: int
    fp32_bytes: int
    bf16_mb: float
    fp32_mb: float
    cpu_ple_mb: float
    total_footprint_bf16_mb: float
    lm_head_reduction_pct_vs_dolma2: float
    lm_head_reduction_pct_vs_gemma4: float
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _make_budget(
    *,
    budget_id: str,
    label: str,
    regime: str,
    model_ref: str,
    vocab_size: int,
    subword_vocab_size: int,
    d_model: int,
    d_hash: int,
    b_hash: int,
    tied: bool,
    input_params: int,
    lm_head_params: int,
    cpu_ple_mb: float = 0.0,
    notes: str = "",
) -> EmbeddingBudget:
    total_params = input_params if tied else (input_params + lm_head_params)
    bf16_bytes = total_params * BYTES_BF16
    fp32_bytes = total_params * BYTES_FP32
    bf16_mb = round(bf16_bytes / BYTES_PER_MB, 2)
    fp32_mb = round(fp32_bytes / BYTES_PER_MB, 2)
    dolma2_head = 100_278 * d_model
    gemma4_head = 262_144 * d_model
    # Compare LM-head classes (vocab-size ratio) for scale-invariant head reduction %
    red_dolma2 = round((1.0 - (lm_head_params / max(1, dolma2_head))) * 100.0, 2)
    red_gemma4 = round((1.0 - (lm_head_params / max(1, gemma4_head))) * 100.0, 2)
    return EmbeddingBudget(
        id=budget_id,
        label=label,
        regime=regime,
        model_ref=model_ref,
        vocab_size=vocab_size,
        subword_vocab_size=subword_vocab_size,
        d_model=d_model,
        d_hash=d_hash,
        b_hash=b_hash,
        tied=tied,
        input_params=input_params,
        lm_head_params=lm_head_params,
        total_embed_params=total_params,
        bf16_bytes=bf16_bytes,
        fp32_bytes=fp32_bytes,
        bf16_mb=bf16_mb,
        fp32_mb=fp32_mb,
        cpu_ple_mb=round(cpu_ple_mb, 2),
        total_footprint_bf16_mb=round(bf16_mb + cpu_ple_mb, 2),
        lm_head_reduction_pct_vs_dolma2=red_dolma2,
        lm_head_reduction_pct_vs_gemma4=red_gemma4,
        notes=notes,
    )


def subword_embedding_budget(
    *,
    budget_id: str,
    label: str,
    model_ref: str,
    vocab_size: int,
    d_model: int,
    tied: bool = False,
    cpu_ple_mb: float = 0.0,
    notes: str = "",
) -> EmbeddingBudget:
    """Closed-form subword embedding + LM-head params: V*d (tied) or 2*V*d (untied)."""
    in_p = vocab_size * d_model
    head_p = vocab_size * d_model
    return _make_budget(
        budget_id=budget_id,
        label=label,
        regime="subword",
        model_ref=model_ref,
        vocab_size=vocab_size,
        subword_vocab_size=vocab_size,
        d_model=d_model,
        d_hash=0,
        b_hash=0,
        tied=tied,
        input_params=in_p,
        lm_head_params=head_p,
        cpu_ple_mb=cpu_ple_mb,
        notes=notes,
    )


def bolmo_pure_byte_budget(
    *,
    budget_id: str = "bolmo_1b_pure_byte",
    label: str = "Bolmo-1B Pure-Byte (520 vocab)",
    model_ref: str = "allenai/Bolmo-1B (add_expanded_embeddings=false)",
    d_model: int = 2048,
    notes: str = "",
) -> EmbeddingBudget:
    """Pure-Byte Bolmo budget: 520*d input + 520*d head = 1040*d total."""
    in_p = VOCAB_SIZE * d_model
    head_p = VOCAB_SIZE * d_model
    return _make_budget(
        budget_id=budget_id,
        label=label,
        regime="bolmo_pure_byte",
        model_ref=model_ref,
        vocab_size=VOCAB_SIZE,
        subword_vocab_size=0,
        d_model=d_model,
        d_hash=0,
        b_hash=0,
        tied=False,
        input_params=in_p,
        lm_head_params=head_p,
        notes=notes or "1040 * d closed-form budget; eliminates parent V_sub table completely.",
    )


def bolmo_expanded_budget(
    *,
    budget_id: str = "bolmo_1b_expanded",
    label: str = "Bolmo-1B Expanded (520 + Dolma2 100,278)",
    model_ref: str = "allenai/Bolmo-1B (add_expanded_embeddings=true)",
    d_model: int = 2048,
    subword_vocab_size: int = 100_278,
    notes: str = "",
) -> EmbeddingBudget:
    """Bolmo default Expanded budget: (520 + V_sub)*d input + 520*d head = (1040 + V_sub)*d."""
    in_p = (VOCAB_SIZE + subword_vocab_size) * d_model
    head_p = VOCAB_SIZE * d_model
    return _make_budget(
        budget_id=budget_id,
        label=label,
        regime="bolmo_expanded",
        model_ref=model_ref,
        vocab_size=VOCAB_SIZE,
        subword_vocab_size=subword_vocab_size,
        d_model=d_model,
        d_hash=0,
        b_hash=0,
        tied=False,
        input_params=in_p,
        lm_head_params=head_p,
        notes=notes or "(1040 + V_sub) * d closed-form budget; retains input suffix table.",
    )


def bolmo_ngram_hash_budget(
    *,
    budget_id: str = "bolmo_1b_ngram_hash",
    label: str = "Bolmo-1B N-gram Hash (6xB_hash)",
    model_ref: str = "allenai/Bolmo-1B (add_hash_embeddings=true)",
    d_model: int = 2048,
    b_hash: int = 32_768,
    d_hash: int = 512,
    k_orders: int = 6,
    notes: str = "",
) -> EmbeddingBudget:
    """Bolmo N-gram Hash budget: (520 + 6*B_hash)*d_hash input + 520*d head."""
    in_p = (VOCAB_SIZE + k_orders * b_hash) * d_hash
    head_p = VOCAB_SIZE * d_model
    return _make_budget(
        budget_id=budget_id,
        label=label,
        regime="bolmo_ngram_hash",
        model_ref=model_ref,
        vocab_size=VOCAB_SIZE,
        subword_vocab_size=0,
        d_model=d_model,
        d_hash=d_hash,
        b_hash=b_hash,
        tied=False,
        input_params=in_p,
        lm_head_params=head_p,
        notes=notes or f"(520 + {k_orders}*B_hash)*d_hash + 520*d; orders [3..8] byte n-grams.",
    )


def compute_edition5_budgets() -> List[Dict[str, Any]]:
    """Return closed-form embedding & LM-head budgets across the 5 locked models + Bolmo ablations."""
    rows = [
        bolmo_pure_byte_budget(
            d_model=2048,
            notes="1040*2048 = 2.13M params (4.26 MB bf16); >99.4% savings vs untied Dolma2 parent.",
        ),
        bolmo_expanded_budget(
            d_model=2048,
            subword_vocab_size=100_278,
            notes="(1040+100,278)*2048 = 207.50M params; saves 203.24M vs untied Dolma2 parent (410.74M).",
        ),
        bolmo_ngram_hash_budget(
            budget_id="bolmo_1b_hash_d512",
            label="Bolmo-1B N-gram Hash (B=32,768, d_hash=512)",
            d_model=2048,
            b_hash=32_768,
            d_hash=512,
            notes="Factorized hash input (520+6*32,768)*512 + 520*2048 = 102.00M params (204.0 MB bf16).",
        ),
        bolmo_ngram_hash_budget(
            budget_id="bolmo_1b_hash_d2048",
            label="Bolmo-1B N-gram Hash (B=32,768, d_hash=2048)",
            d_model=2048,
            b_hash=32_768,
            d_hash=2048,
            notes="Unfactorized hash input (520+6*32,768)*2048 + 520*2048 = 404.76M params (exceeds Dolma2 E_subword).",
        ),
        subword_embedding_budget(
            budget_id="dolma2_1b_parent",
            label="Dolma2 Parent (OLMo-1B untied baseline)",
            model_ref="allenai/dolma2-tokenizer (d=2048)",
            vocab_size=100_278,
            d_model=2048,
            tied=False,
            notes="Untied parent reference for Bolmo-1B: 2*100,278*2048 = 410.74M params.",
        ),
        subword_embedding_budget(
            budget_id="gemma_4_e2b_ple",
            label="Sebeni-Gemma-4-E2B (+4.7 GB CPU PLE)",
            model_ref="mlsftwrs/sebeni-gemma-4-e2b-grpo-50",
            vocab_size=262_144,
            d_model=1536,
            tied=True,
            cpu_ple_mb=GEMMA4_E2B_CPU_PLE_MB,
            notes="262,144 SentencePiece tied backbone + 4,700 MB CPU embed_tokens_per_layer table.",
        ),
        subword_embedding_budget(
            budget_id="gemma_4_31b",
            label="Gemma-4-31B-IT (262,144 tied)",
            model_ref="google/gemma-4-31b-it",
            vocab_size=262_144,
            d_model=5376,
            tied=True,
            notes="Tied 262,144*5376 = 1.409B params (2.82 GB bf16 / 5.64 GB fp32).",
        ),
        subword_embedding_budget(
            budget_id="glm_5_3_flash",
            label="GLM-5.3-Flash (154,880 untied)",
            model_ref="zai-org/GLM-5.3-Flash",
            vocab_size=154_880,
            d_model=4096,
            tied=False,
            notes="Untied 2*154,880*4096 = 1.269B params (2.54 GB bf16); tokenizer has 154,856 active IDs.",
        ),
        subword_embedding_budget(
            budget_id="qwen3_8_27b",
            label="Qwen3.8-27B (248,320 untied)",
            model_ref="Qwen/Qwen3.8-27B",
            vocab_size=248_320,
            d_model=5120,
            tied=False,
            notes="Untied 2*248,320*5120 = 2.543B params (5.09 GB bf16); cf. Qwen3-151,936 ref.",
        ),
        subword_embedding_budget(
            budget_id="qwen3_151k_ref",
            label="Qwen3-151,936 Ref (d=4096 untied)",
            model_ref="Qwen3-8B / 151,936 reference",
            vocab_size=151_936,
            d_model=4096,
            tied=False,
            notes="Reference Qwen3 151,936 vocab: 2*151,936*4096 = 1.245B params (2.49 GB bf16).",
        ),
        subword_embedding_budget(
            budget_id="nemotron_3_ultra",
            label="NVIDIA-Nemotron-3-Ultra-550B (131,072 untied)",
            model_ref="nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16",
            vocab_size=131_072,
            d_model=8192,
            tied=False,
            notes="Untied 2*131,072*8192 = 2.147B params (4.29 GB bf16 / 8.59 GB fp32).",
        ),
    ]
    return [r.to_dict() for r in rows]
