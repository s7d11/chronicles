# Vol. I · Edition No. 10 (Closing Finale) — Empirical Linguistic Efficiency Report

> **Status:** Pre-Campaign DabaX-Verified Baseline · Live Railway-Ready  
> **Generated:** 2026-12-10T17:23:58Z  
> **Hugging Face Archive:** [s7d11/chronicles-edition10-library](https://huggingface.co/datasets/s7d11/chronicles-edition10-library)

## 1. Corpus-Wide Zero-Hallucination & Efficiency Summary

| Metric | Value | Contract |
| --- | ---: | --- |
| Verified Pages | 39 / 260 | 13 × 20-page MALI13 books (1 page/chapter) |
| Verified Words | 1,092 | Strict `DabaX(strict_parse=True)` |
| Verified Sentences | 156 | 6-Gate deterministic Sebeni harness |
| Mean Attested Lexicon Ratio | 100.00% | `>= 90.0%` floor |
| Mean Pattern-Deduced `[DEDUCED]` Ratio | 0.00% | `< 10.0%` strict ceiling |
| Ungrounded Hallucination Rate | 0.00% | `0.00%` hard invariant |
| First-Pass Admission Rate | 100.00% | Before targeted repair (`<=3` retries) |
| Mean Bytes / Word (UTF-8 NFC) | 7.334 | Ed. 5 byte efficiency |
| Mean NFC vs. NFD Diacritic Penalty | 1.43% | Ed. 5 orthography cost |
| Mean Bolmo Byte-Patch Ratio | 1.834 | Ed. 5 520-ID equivalence |

## 2. Per-Language 13-Book Breakdown (MALI13)

| Lang | Language | Family | Pages | Words | Attested | Deduced | MTLD | MATTR | D_JS | Bytes/Word | Peer Drift |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bam` | Bambara | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 8.38 | 0 |
| `bmq` | Bomu | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 6.71 | 0 |
| `boz` | Bozo | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 8.45 | 0 |
| `dtm` | Dogon | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 6.36 | 0 |
| `ful` | Fulfulde | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 6.80 | 0 |
| `kao` | Khassonke | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 8.33 | 0 |
| `mey` | Hassaniya Arabic | Afroasiatic | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 6.61 | 0 |
| `mku` | Maninka | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 7.56 | 0 |
| `myk` | Mamara Senufo | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 6.93 | 0 |
| `ses` | Koyraboro Senni | Songhay | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 6.07 | 0 |
| `snk` | Soninke | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 7.82 | 0 |
| `spp` | Supyire Senufo | Niger-Congo | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 7.58 | 0 |
| `taq` | Tamasheq | Afroasiatic | 3 | 84 | 100.0% | 0.00% | 13.0 | 0.670 | 0.0000 | 7.74 | 0 |

## 3. Five-Domain Multi-Genre Breakdown

| Part | Domain | Target Share | Pages | Words | Attested | Deduced | Bytes/Word |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `scifi` | 40% | 13 | 364 | 100.00% | 0.00% | 7.27 |
| 2 | `ecology` | 15% | 0 | 0 | 100.00% | 0.00% | 0.00 |
| 3 | `jurisprudence` | 15% | 13 | 364 | 100.00% | 0.00% | 7.46 |
| 4 | `medicine` | 15% | 0 | 0 | 100.00% | 0.00% | 0.00 |
| 5 | `algorithms` | 15% | 13 | 364 | 100.00% | 0.00% | 7.27 |

## 4. Non-Parametric Hypothesis Tests & BY-FDR

- **Kruskal-Wallis (Families × Deduced Ratio):** `H = 0.0`, `p = 1.0`, `BY-FDR p = 1.0`
- **Kruskal-Wallis (Families × Bytes/Word):** `H = 6.6851`, `p = 0.035346`, `BY-FDR p = 0.64153`
- **Kruskal-Wallis (Domains × Deduced Ratio):** `H = 0.0`, `p = 1.0`, `BY-FDR p = 1.0`
- **Cliff's δ (Sci-Fi vs. Non-Sci-Fi Deduced Coinage):** `δ = 0.0` (`negligible`, n=13 vs 26)

### Volume I Cross-Edition Spearman Correlations

| Vol. I Prior | Ed. 10 Metric | Spearman ρ | Raw p | BY-FDR p |
| --- | --- | ---: | ---: | ---: |
| `ed1_morph` | `ed10_attested_ratio` | 0.0000 | 1.0000 | 1.0000 |
| `ed1_morph` | `ed10_deduced_ratio` | 0.0000 | 1.0000 | 1.0000 |
| `ed5_nfc_nfd_penalty` | `ed10_bytes_per_word` | 0.3287 | 0.2728 | 1.0000 |
| `ed6_rulebook_present` | `ed10_mtld` | 0.0000 | 1.0000 | 1.0000 |

## Credits

- **Antigravity Team**, **Adaption Labs**, **NVIDIA Build**, and **`Gemini 4 Neon-High-Orchestrator`**.
