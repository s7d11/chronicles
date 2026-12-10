import MaliGovProofs.Basic

/-!
# Theorems 5, 6 & 7: Delphi Contraction/Commutativity, Sovereign Debt Crowd-Out, and Dual-Labor Informality Illusion
-/

namespace MaliGovProofs

/-- DeGroot-Delphi single-round scaled update: `(scale - gamma) * x + gamma * consensus`. -/
def degrootStepScaled (scale gamma x consensus : Int) : Int :=
  (scale - gamma) * x + gamma * consensus

/-- Theorem 5: Uniform DeGroot-Delphi receptivity `0 < gamma ≤ scale` strictly contracts
    positive panel disagreement `xMin < xMax`, and log-domain Delphi pooling commutes
    identically with weighted composite aggregation across analysts and pillars. -/
theorem delphi_degroot_contraction_and_logop_commutativity
    (scale gamma xMax xMin consensus om1 om2 w1 w2 L11 L12 L21 L22 : Int)
    (hgamma_pos : 0 < gamma) (hgamma_le : gamma ≤ scale)
    (hspread : xMin < xMax) :
    degrootStepScaled scale gamma xMax consensus - degrootStepScaled scale gamma xMin consensus =
      (scale - gamma) * (xMax - xMin) ∧
    0 ≤ degrootStepScaled scale gamma xMax consensus - degrootStepScaled scale gamma xMin consensus ∧
    degrootStepScaled scale gamma xMax consensus - degrootStepScaled scale gamma xMin consensus <
      scale * (xMax - xMin) ∧
    w1 * (om1 * L11 + om2 * L21) + w2 * (om1 * L12 + om2 * L22) =
      om1 * (w1 * L11 + w2 * L12) + om2 * (w1 * L21 + w2 * L22) := by
  unfold degrootStepScaled
  have hdiff_id :
      ((scale - gamma) * xMax + gamma * consensus) - ((scale - gamma) * xMin + gamma * consensus) =
      (scale - gamma) * (xMax - xMin) := by
    have m1 : (scale - gamma) * (xMax - xMin) = (scale - gamma) * xMax - (scale - gamma) * xMin :=
      Int.mul_sub (scale - gamma) xMax xMin
    omega
  have hnonneg : 0 ≤ (scale - gamma) * (xMax - xMin) := by
    have hs : 0 ≤ scale - gamma := by omega
    have hd : 0 ≤ xMax - xMin := by omega
    exact Int.mul_nonneg hs hd
  have hstrict : (scale - gamma) * (xMax - xMin) < scale * (xMax - xMin) := by
    have hd : 0 < xMax - xMin := by omega
    have hg : 0 < gamma * (xMax - xMin) := Int.mul_pos hgamma_pos hd
    have m2 : (scale - gamma) * (xMax - xMin) = scale * (xMax - xMin) - gamma * (xMax - xMin) :=
      Int.sub_mul scale gamma (xMax - xMin)
    omega
  have hcomm :
      w1 * (om1 * L11 + om2 * L21) + w2 * (om1 * L12 + om2 * L22) =
      om1 * (w1 * L11 + w2 * L12) + om2 * (w1 * L21 + w2 * L22) := by
    have a1 : w1 * (om1 * L11 + om2 * L21) = w1 * (om1 * L11) + w1 * (om2 * L21) :=
      Int.mul_add w1 (om1 * L11) (om2 * L21)
    have a2 : w2 * (om1 * L12 + om2 * L22) = w2 * (om1 * L12) + w2 * (om2 * L22) :=
      Int.mul_add w2 (om1 * L12) (om2 * L22)
    have b1 : om1 * (w1 * L11 + w2 * L12) = om1 * (w1 * L11) + om1 * (w2 * L12) :=
      Int.mul_add om1 (w1 * L11) (w2 * L12)
    have b2 : om2 * (w1 * L21 + w2 * L22) = om2 * (w1 * L21) + om2 * (w2 * L22) :=
      Int.mul_add om2 (w1 * L21) (w2 * L22)
    have c11 : w1 * (om1 * L11) = om1 * (w1 * L11) := by ac_rfl
    have c21 : w1 * (om2 * L21) = om2 * (w1 * L21) := by ac_rfl
    have c12 : w2 * (om1 * L12) = om1 * (w2 * L12) := by ac_rfl
    have c22 : w2 * (om2 * L22) = om2 * (w2 * L22) := by ac_rfl
    omega
  exact ⟨hdiff_id, by omega, by omega, hcomm⟩

/-- Stationary Bohn-Brautigam sovereign debt numerator `(eta - scale) * oda - scale * alpha`
    (under stabilized denominator `beta - r_tilde > 0`). -/
def stationaryDebtNumer (scale eta oda alpha : Int) : Int :=
  (eta - scale) * oda - scale * alpha

/-- Theorem 6: Whenever external aid tax-effort crowd-out exceeds unity (`scale < eta`),
    higher ODA inflows (`oda1 < oda2`) strictly INCREASE stationary sovereign debt,
    whereas mobilizing domestic autonomous revenue (`alpha1 < alpha2`) strictly REDUCES it. -/
theorem bohn_sovereign_debt_and_aid_crowdout
    (scale eta oda1 oda2 alpha1 alpha2 : Int)
    (hscale : 0 < scale)
    (hcrowd : scale < eta)
    (hoda : oda1 < oda2)
    (halpha : alpha1 < alpha2) :
    stationaryDebtNumer scale eta oda1 alpha1 < stationaryDebtNumer scale eta oda2 alpha1 ∧
    stationaryDebtNumer scale eta oda1 alpha2 < stationaryDebtNumer scale eta oda1 alpha1 := by
  unfold stationaryDebtNumer
  have heta_pos : 0 < eta - scale := by omega
  have hoda_pos : 0 < oda2 - oda1 := by omega
  have hmul_oda : 0 < (eta - scale) * (oda2 - oda1) := Int.mul_pos heta_pos hoda_pos
  have hexp_oda : (eta - scale) * (oda2 - oda1) = (eta - scale) * oda2 - (eta - scale) * oda1 :=
    Int.mul_sub (eta - scale) oda2 oda1
  have halpha_pos : 0 < alpha2 - alpha1 := by omega
  have hmul_alpha : 0 < scale * (alpha2 - alpha1) := Int.mul_pos hscale halpha_pos
  have hexp_alpha : scale * (alpha2 - alpha1) = scale * alpha2 - scale * alpha1 :=
    Int.mul_sub scale alpha2 alpha1
  constructor <;> omega

/-- Quality-adjusted formal+informal employment numerator `scale * eFormal + alpha * eVuln`. -/
def qualityEmploymentNumer (scale alpha eFormal eVuln : Int) : Int :=
  scale * eFormal + alpha * eVuln

/-- Theorem 7 (Dual-Labor Informality Illusion & Rank-Reversal):
    1. Whenever vulnerable/informal employment is positive (`0 < eVuln`) and has lower protection/productivity
       weight than formal wage jobs (`alpha < scale`), headline employment strictly overstates
       quality-adjusted employment by exact gap `(scale - alpha) * eVuln > 0`.
    2. An informalization shock `(eFormal, eVuln, u) -> (eFormal', eVuln', u')` on fixed labor force
       `eFormal + eVuln + u = eFormal' + eVuln' + u'` can simultaneously REDUCE headline unemployment
       (`u' < u`) while STRICTLY WORSENING quality-adjusted employment welfare
       (`qualityEmploymentNumer' < qualityEmploymentNumer`) whenever formal job losses exceed
       alpha-weighted informal absorption (`alpha * (eVuln' - eVuln) < scale * (eFormal - eFormal')`). -/
theorem dual_labor_informality_illusion
    (scale alpha eFormal eVuln eFormal' eVuln' u u' : Int)
    (halpha : alpha < scale)
    (hvuln : 0 < eVuln)
    (hlf : eFormal + eVuln + u = eFormal' + eVuln' + u')
    (hu_drop : u' < u)
    (hcollapse : alpha * (eVuln' - eVuln) < scale * (eFormal - eFormal')) :
    scale * (eFormal + eVuln) - qualityEmploymentNumer scale alpha eFormal eVuln =
      (scale - alpha) * eVuln ∧
    0 < (scale - alpha) * eVuln ∧
    (eFormal + eVuln < eFormal' + eVuln') ∧
    qualityEmploymentNumer scale alpha eFormal' eVuln' <
      qualityEmploymentNumer scale alpha eFormal eVuln := by
  unfold qualityEmploymentNumer
  have hgap :
      scale * (eFormal + eVuln) - (scale * eFormal + alpha * eVuln) = (scale - alpha) * eVuln := by
    have m1 : scale * (eFormal + eVuln) = scale * eFormal + scale * eVuln :=
      Int.mul_add scale eFormal eVuln
    have m2 : (scale - alpha) * eVuln = scale * eVuln - alpha * eVuln :=
      Int.sub_mul scale alpha eVuln
    omega
  have hgap_pos : 0 < (scale - alpha) * eVuln := by
    have hsa : 0 < scale - alpha := by omega
    exact Int.mul_pos hsa hvuln
  have hhead_up : eFormal + eVuln < eFormal' + eVuln' := by omega
  have hqual_down :
      scale * eFormal' + alpha * eVuln' < scale * eFormal + alpha * eVuln := by
    have d1 : scale * (eFormal - eFormal') = scale * eFormal - scale * eFormal' :=
      Int.mul_sub scale eFormal eFormal'
    have d2 : alpha * (eVuln' - eVuln) = alpha * eVuln' - alpha * eVuln :=
      Int.mul_sub alpha eVuln' eVuln
    omega
  exact ⟨hgap, hgap_pos, hhead_up, hqual_down⟩

/-- Concrete Empirical Witness Verification on Mali's verified 2025 baseline (`mali2025`):
    - Youth NEET (30.12%) exceeds 10x strict headline unemployment (2.83%)
    - Vulnerable employment (75.76%) exceeds 3x formal wage share (24.24%)
    - Loi 2023-040 statutory sovereign mining stake (35%) exceeds 2019 Code (20%) by +1,500 bps
    - Public debt (51.40%) retains +1,860 bps headroom below the 70.00% UEMOA ceiling. -/
theorem mali_2025_empirical_witness_verified :
    10 * mali2025.headlineUnempBp < mali2025.youthNeetBp ∧
    3 * (bpScale - mali2025.vulnerableEmpBp) < mali2025.vulnerableEmpBp ∧
    mali2025.miningCapture2023 - mali2025.miningCapture2019 = 1500 ∧
    mali2025.uemoaDebtCapBp - mali2025.publicDebtGdpBp = 1860 := by
  decide

end MaliGovProofs
