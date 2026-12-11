# Vol. I · Edition No. 10 (Closing Finale) — Empirical Linguistic Efficiency Report

> **Status:** Pre-Campaign DabaX-Verified Baseline · Live Railway-Ready  
> **Generated:** 2026-12-10T22:47:51Z  
> **Hugging Face Archive:** [s7d11/chronicles-edition10-library](https://huggingface.co/datasets/s7d11/chronicles-edition10-library)

## 1. Corpus-Wide Zero-Hallucination & Efficiency Summary

| Metric | Value | Contract |
| --- | ---: | --- |
| Verified Pages | 248 / 260 | 13 × 20-page MALI13 books (1 page/chapter) |
| Verified Words | 29,225 | Strict `DabaX(strict_parse=True)` |
| Verified Sentences | 2,816 | 6-Gate deterministic Sebeni harness |
| Mean Attested Lexicon Ratio | 100.00% | `>= 90.0%` floor |
| Mean Pattern-Deduced `[DEDUCED]` Ratio | 0.00% | `< 10.0%` strict ceiling |
| Ungrounded Hallucination Rate | 0.00% | `0.00%` hard invariant |
| First-Pass Admission Rate | 88.21% | Before targeted repair (`<=3` retries) |
| Mean Bytes / Word (UTF-8 NFC) | 7.375 | Ed. 5 byte efficiency |
| Mean NFC vs. NFD Diacritic Penalty | 3.06% | Ed. 5 orthography cost |
| Mean Bolmo Byte-Patch Ratio | 1.844 | Ed. 5 520-ID equivalence |

## 2. Per-Language 13-Book Breakdown (MALI13)

| Lang | Language | Family | Pages | Words | Attested | Deduced | MTLD | MATTR | D_JS | Bytes/Word | Peer Drift |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bam` | Bambara | Niger-Congo | 20 | 2,185 | 100.0% | 0.00% | 19.7 | 0.488 | 0.0001 | 7.69 | 0 |
| `bmq` | Bomu | Niger-Congo | 20 | 2,091 | 100.0% | 0.00% | 23.0 | 0.728 | 0.0004 | 7.99 | 0 |
| `boz` | Bozo | Niger-Congo | 20 | 2,304 | 100.0% | 0.00% | 16.8 | 0.561 | 0.0002 | 8.40 | 0 |
| `dtm` | Dogon | Niger-Congo | 20 | 2,131 | 100.0% | 0.00% | 24.2 | 0.538 | 0.0000 | 8.17 | 0 |
| `ful` | Fulfulde | Niger-Congo | 20 | 3,188 | 100.0% | 0.00% | 6.3 | 0.515 | 0.0074 | 6.50 | 0 |
| `kao` | Khassonke | Niger-Congo | 20 | 1,920 | 100.0% | 0.00% | 18.4 | 0.527 | 0.0001 | 7.38 | 0 |
| `mey` | Hassaniya Arabic | Afroasiatic | 20 | 2,066 | 100.0% | 0.00% | 32.3 | 0.656 | 0.0005 | 8.72 | 0 |
| `mku` | Maninka | Niger-Congo | 20 | 2,594 | 100.0% | 0.00% | 6.1 | 0.356 | 0.0009 | 6.05 | 0 |
| `myk` | Mamara Senufo | Niger-Congo | 20 | 2,444 | 100.0% | 0.00% | 4.7 | 0.295 | 0.0011 | 7.19 | 0 |
| `ses` | Koyraboro Senni | Songhay | 20 | 2,510 | 100.0% | 0.00% | 83.5 | 0.922 | 0.0001 | 7.48 | 0 |
| `snk` | Soninke | Niger-Congo | 20 | 2,167 | 100.0% | 0.00% | 5.0 | 0.442 | 0.0002 | 6.47 | 0 |
| `spp` | Supyire Senufo | Niger-Congo | 8 | 951 | 100.0% | 0.00% | 63.7 | 0.785 | 0.0000 | 7.94 | 0 |
| `taq` | Tamasheq | Afroasiatic | 20 | 2,674 | 100.0% | 0.00% | 11.7 | 0.463 | 0.0072 | 6.23 | 0 |

## 3. Five-Domain Multi-Genre Breakdown

| Part | Domain | Target Share | Pages | Words | Attested | Deduced | Bytes/Word |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `scifi` | 40% | 104 | 12,423 | 100.00% | 0.00% | 7.51 |
| 2 | `ecology` | 15% | 36 | 4,075 | 100.00% | 0.00% | 7.42 |
| 3 | `jurisprudence` | 15% | 36 | 4,184 | 100.00% | 0.00% | 7.54 |
| 4 | `medicine` | 15% | 36 | 4,296 | 100.00% | 0.00% | 7.17 |
| 5 | `algorithms` | 15% | 36 | 4,247 | 100.00% | 0.00% | 6.99 |

## 4. Non-Parametric Hypothesis Tests & BY-FDR

- **Kruskal-Wallis (Families × Deduced Ratio):** `H = 0.0`, `p = 1.0`, `BY-FDR p = 1.0`
- **Kruskal-Wallis (Families × Bytes/Word):** `H = 0.721`, `p = 0.697345`, `BY-FDR p = 1.0`
- **Kruskal-Wallis (Domains × Deduced Ratio):** `H = 0.0`, `p = 1.0`, `BY-FDR p = 1.0`
- **Cliff's δ (Sci-Fi vs. Non-Sci-Fi Deduced Coinage):** `δ = 0.0` (`negligible`, n=104 vs 144)

### Volume I Cross-Edition Spearman Correlations

| Vol. I Prior | Ed. 10 Metric | Spearman ρ | Raw p | BY-FDR p |
| --- | --- | ---: | ---: | ---: |
| `ed1_morph` | `ed10_attested_ratio` | 0.0000 | 1.0000 | 1.0000 |
| `ed1_morph` | `ed10_deduced_ratio` | 0.0000 | 1.0000 | 1.0000 |
| `ed5_nfc_nfd_penalty` | `ed10_bytes_per_word` | 0.3626 | 0.2233 | 1.0000 |
| `ed6_rulebook_present` | `ed10_mtld` | -0.1782 | 0.5603 | 1.0000 |

## Credits

- **Antigravity Team**, **Adaption Labs**, **NVIDIA Build**, and **`Gemini 4 Neon-High-Orchestrator`**.
