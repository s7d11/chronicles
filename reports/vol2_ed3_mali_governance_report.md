# Sovereign Ledger: Proper Governance, Live Public Debt, Employment, Extractive Resources & Development in Mali

- **Hugging Face Dataset**: `https://huggingface.co/datasets/s7d11/chronicles-vol2-ed3-governance` (commit `3bb53ac132ec72bbbf3ac298b1e0d39a4e67dd7b`)
- **Zero-Local-Disk Crawl**: `14` live sources (`HTTP 200`), `0 bytes` raw local cache
- **Sovereign Debt Baseline (2025)**: `7624.86 bn FCFA` (`$12.006B`, `51.73%` GDP; `38.93%` regional UEMOA debt; `+14605.11 FCFA/s`)
- **Labor & Youth-NEET Paradox**: `2.831%` strict ILO unemployment vs. `30.122%` Youth NEET and `75.76%` vulnerable/informal employment
- **Delphi Condorcet Winner**: `P1_AUDIT_FIRST_SOVEREIGN_FUND` (`nvidia/nemotron-3.5-super-vl-120b-a12b` on `nvidia`, `live_api=True`)
- **Lean 4.36.0 Verification**: `compiled=True`, `8` machine-checked theorems (`zero_sorry=True`, `zero_custom_axioms=True`)

## 1. Five-Model Analyst Panel & Cooke Weights

| Slot | LLM (`Provider`) | Live API | Cooke Weight | Top Pathway |
| :--- | :--- | :---: | :---: | :--- |
| `analyst_1_kalman` | `gemma-4-31b-it` (`adaption`) | `True` | `0.2413` | `P1_AUDIT_FIRST_SOVEREIGN_FUND` |
| `analyst_2_hartwick` | `deepseek-v4-flash` (`adaption`) | `True` | `0.1447` | `P1_AUDIT_FIRST_SOVEREIGN_FUND` |
| `analyst_3_bvg_audit` | `qwen3.8-27b` (`adaption`) | `True` | `0.2329` | `P1_AUDIT_FIRST_SOVEREIGN_FUND` |
| `analyst_4_dea_labor` | `nvidia/nemotron-3-ultra-550b-a55b` (`nvidia`) | `True` | `0.1997` | `P1_AUDIT_FIRST_SOVEREIGN_FUND` |
| `analyst_5_debt_sovereignty` | `glm-5.3-flash` (`adaption`) | `True` | `0.1814` | `P1_AUDIT_FIRST_SOVEREIGN_FUND` |

## 2. Three-Round DeGroot–LogOP Delphi Convergence

| Round | Kendall's W | Mean IQR | Max Spread |
| :--- | :---: | :---: | :---: |
| Round 1 | `0.9040` | `0.1867` | `0.5920` |
| Round 2 | `0.9040` | `0.1218` | `0.4202` |
| Round 3 | `0.9040` | `0.0721` | `0.2730` |

## 3. Delphi Chair Synthesis & Implementation Sequence

The panel converges on P1_AUDIT_FIRST_SOVEREIGN_FUND as the Condorcet winner, with all five models ranking it first and Kendall's W stabilizing at 0.904. Audit-led revenue recovery and ring-fencing of the 35% mining code capture precede debt stabilization and extractive fiscal expansion, while concessional aid reliance (P3) is rejected due to crowd-out risks.

- Deploy BVG pre-disbursement audits at Becker-Olken deterrence thresholds and legally ring-fence Loi 2023-040 mining revenues into a sovereign capital and youth vocational fund.
- Use recovered leakage and audit-backed tax lifts to lengthen UEMOA rollovers, retire short-term BAT bills, and bring debt below 45% by 2030.
- Scale formal youth/NEET absorption via ONEF/ANPE apprenticeships funded by the sovereign fund, then sequence the extractive fiscal push only after audit and debt anchors are established.

**Binding Constraints**: BVG audit coverage must reach deterrence thresholds before revenue ring-fencing to prevent fiscal leakage from undermining the sovereign fund. UEMOA short-term bond rollover exposure and concessional aid crowd-out (η=1.18) cap fiscal space until debt is stabilized below the 62.33% stationary point.
