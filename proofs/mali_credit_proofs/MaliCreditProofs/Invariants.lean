/-
  The Sebeni Chronicle — Vol. II, Edition No. 4 (The Credit-Invisible Ledger)
  Machine-Checked Underwriting & WAEMU / BCEAO Regulatory Safety Invariants in Lean 4.36.0.
  Zero `sorry`, zero custom `axiom`.
-/

namespace MaliCreditProofs

/-- Policy gate: returns 0 XOF if KYC fails or any Fraud/SIM-swap/Mule flag fires. -/
def gatedLimit (kycOk : Bool) (fraudFlag : Bool) (rawLimit : Nat) : Nat :=
  if kycOk && !fraudFlag then rawLimit else 0

/-- 1. Non-Compensatory Fraud / KYC Hard-Veto:
    No arbitrarily high cashflow or raw limit can override a KYC failure or fraud flag. -/
theorem non_compensatory_kyc_fraud_veto
    (kycOk fraudFlag : Bool) (rawLimit : Nat)
    (h : kycOk = false ∨ fraudFlag = true) :
    gatedLimit kycOk fraudFlag rawLimit = 0 := by
  unfold gatedLimit
  cases h with
  | inl hkyc => simp [hkyc]
  | inr hfr => simp [hfr]

/-- Clamped all-in TEG in basis points (1400 bps = 14.0% Bank cap, 2400 bps = 24.0% SFD cap). -/
def clampedTegBps (proposedBps capBps : Nat) : Nat :=
  Nat.min proposedBps capBps

/-- 2. Hard BCEAO Usury Cap Invariant (UMOA Decision No. 19, effective June 1, 2026):
    Every approved loan's all-in TEG never exceeds its institutional statutory cap. -/
theorem bceao_usury_cap_invariant (proposedBps capBps : Nat) :
    clampedTegBps proposedBps capBps ≤ capBps := by
  unfold clampedTegBps
  exact Nat.min_le_right proposedBps capBps

/-- Maximum incremental monthly installment respecting the stressed DSTI affordability ceiling. -/
def maxAffordableInstallment (stressedCap existingDebt : Nat) : Nat :=
  stressedCap - existingDebt

/-- 3. Stressed DSTI Affordability Ceiling:
    Existing debt service plus new revolving minimum installment never exceeds the stressed ceiling. -/
theorem dsti_affordability_ceiling (stressedCap existingDebt : Nat)
    (h : existingDebt ≤ stressedCap) :
    existingDebt + maxAffordableInstallment stressedCap existingDebt ≤ stressedCap := by
  unfold maxAffordableInstallment
  omega

/-- Risk-adjusted credit limit scaled by survival probability (10000 - pdBps) / 10000. -/
def riskAdjustedLimit (baseLimit pdBps : Nat) : Nat :=
  (baseLimit * (10000 - pdBps)) / 10000

/-- 4. Monotonicity of Credit Limit with respect to Default Probability (PD):
    A lower PD (better cashflow stability) never yields a lower risk-adjusted credit limit. -/
theorem monotonic_pd_and_limit (baseLimit pd1 pd2 : Nat) (h : pd2 ≤ pd1) :
    riskAdjustedLimit baseLimit pd1 ≤ riskAdjustedLimit baseLimit pd2 := by
  unfold riskAdjustedLimit
  have hsub : 10000 - pd1 ≤ 10000 - pd2 := Nat.sub_le_sub_left h 10000
  have hmul : baseLimit * (10000 - pd1) ≤ baseLimit * (10000 - pd2) :=
    Nat.mul_le_mul_left baseLimit hsub
  exact Nat.div_le_div_right hmul

/-- 5. RAROC Solvency Floor:
    When gross revenue covers funding, OpEx, expected loss, and the economic-capital hurdle,
    net risk-adjusted margin strictly meets or exceeds the hurdle floor. -/
theorem raroc_solvency_floor (grossRev funding opex el hurdle : Nat)
    (h : funding + opex + el + hurdle ≤ grossRev) :
    hurdle ≤ grossRev - (funding + opex + el) := by
  omega

/-- 6. Bayesian Beta-Binomial Posterior Contraction under Consecutive On-Time Cycles:
    Cross-multiplied exact proof that α₀ / (α₀ + β₀ + n + 1) < α₀ / (α₀ + β₀ + n) for α₀ > 0. -/
theorem bayesian_posterior_pd_decreases (alpha0 beta0 n : Nat) (hAlpha : 0 < alpha0) :
    alpha0 * (alpha0 + beta0 + n) < alpha0 * (alpha0 + beta0 + n + 1) := by
  have hlt : alpha0 + beta0 + n < alpha0 + beta0 + n + 1 := Nat.lt_succ_self _
  exact Nat.mul_lt_mul_of_pos_left hlt hAlpha

/-- Step-up revolving credit limit capped by DSTI affordability and institutional tier limit. -/
def graduatedLimit (currentLimit stepNumerator dstiCap tierCap : Nat) : Nat :=
  Nat.min ((currentLimit * stepNumerator) / 10000) (Nat.min dstiCap tierCap)

/-- 7. Bounded Limit Graduation:
    No sequence of step-up cycles can ever breach either the DSTI ceiling or the tier cap. -/
theorem graduated_limit_bounded (currentLimit stepNumerator dstiCap tierCap : Nat) :
    graduatedLimit currentLimit stepNumerator dstiCap tierCap ≤ dstiCap ∧
    graduatedLimit currentLimit stepNumerator dstiCap tierCap ≤ tierCap := by
  unfold graduatedLimit
  constructor
  · exact Nat.le_trans (Nat.min_le_right _ _) (Nat.min_le_left _ _)
  · exact Nat.le_trans (Nat.min_le_right _ _) (Nat.min_le_right _ _)

/-- Revolving Exposure at Default: B_drawn + CCF_bps * (L - B_drawn) / 10000. -/
def revolvingEad (drawn limit ccfBps : Nat) : Nat :=
  drawn + (ccfBps * (limit - drawn)) / 10000

/-- 8. Revolving EAD Bounds (IFRS 9 / Basel):
    For 0 ≤ drawn ≤ limit and 0 ≤ CCF ≤ 100%, EAD is always bounded between drawn and limit. -/
theorem revolving_ead_within_bounds (drawn limit ccfBps : Nat)
    (hDrawn : drawn ≤ limit) (hCcf : ccfBps ≤ 10000) :
    drawn ≤ revolvingEad drawn limit ccfBps ∧
    revolvingEad drawn limit ccfBps ≤ limit := by
  unfold revolvingEad
  constructor
  · exact Nat.le_add_right drawn _
  · have hmul : ccfBps * (limit - drawn) ≤ 10000 * (limit - drawn) :=
      Nat.mul_le_mul_right (limit - drawn) hCcf
    have hdiv : (ccfBps * (limit - drawn)) / 10000 ≤ (10000 * (limit - drawn)) / 10000 :=
      Nat.div_le_div_right hmul
    have hsimp : (10000 * (limit - drawn)) / 10000 = limit - drawn := by
      rw [Nat.mul_comm]
      exact Nat.mul_div_cancel (limit - drawn) (by decide)
    rw [hsimp] at hdiv
    omega

end MaliCreditProofs
