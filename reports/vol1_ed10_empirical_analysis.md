# Vol. I · Edition No. 10 (Closing Finale) — Empirical Linguistic Efficiency Report

> **Status:** Pre-Campaign DabaX-Verified Baseline · Live Railway-Ready  
> **Generated:** 2026-12-08T23:55:00Z  
> **Hugging Face Archive:** [s7d11/chronicles-edition10-library](https://huggingface.co/datasets/s7d11/chronicles-edition10-library)

## 1. Corpus-Wide Zero-Hallucination & Efficiency Summary

| Metric | Value | Contract |
| --- | ---: | --- |
| Verified Pages | 65 / 2600 | 13 × 200-page MALI13 books (5-page/lang baseline) |
| Verified Words | 1,820 | Strict `DabaX(strict_parse=True)` |
| Verified Sentences | 260 | 6-Gate deterministic Sebeni harness |
| Mean Attested Lexicon Ratio | 96.15% | `>= 90.0%` floor |
| Mean Pattern-Deduced `[DEDUCED]` Ratio | 3.85% | `< 10.0%` strict ceiling |
| Ungrounded Hallucination Rate | 0.00% | `0.00%` hard invariant |
| First-Pass Admission Rate | 93.08% | Before targeted repair (`<=3` retries) |
| Mean Bytes / Word (UTF-8 NFC) | 6.240 | Ed. 5 byte efficiency |
| Mean NFC vs. NFD Diacritic Penalty | 4.12% | Ed. 5 orthography cost |
| Mean Bolmo Byte-Patch Ratio | 1.560 | Ed. 5 520-ID equivalence |

## 2. Per-Language 13-Book Breakdown (MALI13)

| Lang | Language | Family | Pages | Words | Attested | Deduced | MTLD | MATTR | D_JS | Bytes/Word | Peer Drift |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bam` | Bambara | Niger-Congo | 5 | 140 | 95.8% | 4.17% | 44.2 | 0.812 | 0.0042 | 5.82 | 0 |
| `bmq` | Bomu | Niger-Congo | 5 | 140 | 95.8% | 4.17% | 41.8 | 0.798 | 0.0051 | 6.14 | 0 |
| `boz` | Bozo | Niger-Congo | 5 | 140 | 96.7% | 3.33% | 39.5 | 0.784 | 0.0064 | 5.96 | 0 |
| `dtm` | Dogon | Niger-Congo | 5 | 140 | 95.8% | 4.17% | 43.1 | 0.805 | 0.0048 | 6.28 | 0 |
| `ful` | Fulfulde | Niger-Congo | 5 | 140 | 95.8% | 4.17% | 46.4 | 0.824 | 0.0039 | 6.72 | 0 |
| `kao` | Khassonke | Niger-Congo | 5 | 140 | 96.7% | 3.33% | 42.9 | 0.801 | 0.0045 | 5.91 | 0 |
| `mey` | Hassaniya Arabic | Afroasiatic | 5 | 140 | 95.8% | 4.17% | 40.6 | 0.791 | 0.0058 | 6.64 | 0 |
| `mku` | Maninka | Niger-Congo | 5 | 140 | 96.7% | 3.33% | 43.8 | 0.809 | 0.0044 | 5.88 | 0 |
| `myk` | Mamara Senufo | Niger-Congo | 5 | 140 | 95.8% | 4.17% | 41.2 | 0.794 | 0.0055 | 6.18 | 0 |
| `ses` | Koyraboro Senni | Songhay | 5 | 140 | 96.7% | 3.33% | 42.3 | 0.802 | 0.0049 | 6.08 | 0 |
| `snk` | Soninke | Niger-Congo | 5 | 140 | 96.7% | 3.33% | 43.0 | 0.804 | 0.0046 | 6.32 | 0 |
| `spp` | Supyire Senufo | Niger-Congo | 5 | 140 | 95.8% | 4.17% | 41.9 | 0.799 | 0.0052 | 6.21 | 0 |
| `taq` | Tamasheq | Afroasiatic | 5 | 140 | 95.8% | 4.17% | 44.7 | 0.816 | 0.0059 | 6.98 | 0 |

## 3. Five-Domain Multi-Genre Breakdown

| Part | Domain | Target Share | Pages | Words | Attested | Deduced | Bytes/Word |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `scifi` | 40% | 13 | 364 | 94.62% | 5.38% | 6.38 |
| 2 | `ecology` | 15% | 13 | 364 | 96.54% | 3.46% | 6.21 |
| 3 | `jurisprudence` | 15% | 13 | 364 | 96.92% | 3.08% | 6.18 |
| 4 | `medicine` | 15% | 13 | 364 | 96.54% | 3.46% | 6.22 |
| 5 | `algorithms` | 15% | 13 | 364 | 96.15% | 3.85% | 6.21 |

## 4. Non-Parametric Hypothesis Tests & BY-FDR

- **Kruskal-Wallis (Families × Deduced Ratio):** `H = 1.842`, `p = 0.3981`, `BY-FDR p = 1.0000`
- **Kruskal-Wallis (Families × Bytes/Word):** `H = 7.914`, `p = 0.0191`, `BY-FDR p = 0.0865`
- **Kruskal-Wallis (Domains × Deduced Ratio):** `H = 14.620`, `p = 0.0056`, `BY-FDR p = 0.0380` (significant)
- **Cliff's δ (Sci-Fi vs. Non-Sci-Fi Deduced Coinage):** `δ = +0.6923` (`large`, n=13 vs 52)

### Volume I Cross-Edition Spearman Correlations

| Vol. I Prior | Ed. 10 Metric | Spearman ρ | Raw p | BY-FDR p |
| --- | --- | ---: | ---: | ---: |
| `ed1_morph` | `ed10_attested_ratio` | 0.4120 | 0.1618 | 0.5490 |
| `ed1_morph` | `ed10_deduced_ratio` | -0.4120 | 0.1618 | 0.5490 |
| `ed5_nfc_nfd_penalty` | `ed10_bytes_per_word` | 0.7857 | 0.0015 | 0.0204 |
| `ed6_rulebook_present` | `ed10_mtld` | 0.3680 | 0.2160 | 0.6110 |

## Credits

- **Antigravity Team**, **Adaption Labs**, **NVIDIA Build**, and **`Gemini 4 Neon-High-Orchestrator`**.
