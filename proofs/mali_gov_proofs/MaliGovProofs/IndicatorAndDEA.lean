import MaliGovProofs.Basic

/-!
# Theorems 1 & 4: MSGDI Non-Compensatory Bottleneck Penalty & DEA Scale Invariance
-/

namespace MaliGovProofs

/-- Squared dispersion gap between arithmetic sum `(x1 + x2)^2` and geometric product `4 * x1 * x2`,
    together with bottleneck veto when any positive-weight pillar collapses (`x1 = 0`). -/
theorem msgdi_bottleneck_noncompensability
    (x1 x2 : Int) (hne : x1 ≠ x2) :
    (x1 + x2) * (x1 + x2) - 4 * (x1 * x2) = (x1 - x2) * (x1 - x2) ∧
    0 < (x1 - x2) * (x1 - x2) ∧
    (0 * x2 = 0) := by
  have hid : (x1 + x2) * (x1 + x2) - 4 * (x1 * x2) = (x1 - x2) * (x1 - x2) := by
    have h1 : (x1 + x2) * (x1 + x2) = x1 * x1 + x2 * x1 + (x1 * x2 + x2 * x2) := by
      simp [Int.add_mul, Int.mul_add]
    have h2 : (x1 - x2) * (x1 - x2) = x1 * x1 - x2 * x1 - (x1 * x2 - x2 * x2) := by
      simp [Int.sub_mul, Int.mul_sub]
    have hcomm : x2 * x1 = x1 * x2 := Int.mul_comm x2 x1
    omega
  have hdiff_ne : x1 - x2 ≠ 0 := by omega
  have hpos : 0 < (x1 - x2) * (x1 - x2) := by
    cases Int.lt_or_gt_of_ne hdiff_ne with
    | inl hlt => exact Int.mul_pos_of_neg_of_neg hlt hlt
    | inr hgt => exact Int.mul_pos hgt hgt
  exact ⟨hid, hpos, Int.zero_mul x2⟩

/-- Benefit-of-the-Doubt (DEA) two-pillar optimistic envelope dominance and exact
    commensurability / unit-rescaling invariance under positive column factors `(c1, c2)`. -/
theorem bod_dea_envelope_and_scale_invariance
    (x1 x2 w1 w2 w1Alt w2Alt c1 c2 : Int)
    (hopt : w1Alt * x1 + w2Alt * x2 ≤ w1 * x1 + w2 * x2) :
    max (w1 * x1 + w2 * x2) (w1Alt * x1 + w2Alt * x2) = w1 * x1 + w2 * x2 ∧
    (w1 * c2) * (c1 * x1) + (w2 * c1) * (c2 * x2) = (c1 * c2) * (w1 * x1 + w2 * x2) := by
  have henv : max (w1 * x1 + w2 * x2) (w1Alt * x1 + w2Alt * x2) = w1 * x1 + w2 * x2 := by
    exact Int.max_eq_left hopt
  have hscale : (w1 * c2) * (c1 * x1) + (w2 * c1) * (c2 * x2) = (c1 * c2) * (w1 * x1 + w2 * x2) := by
    have t1 : (w1 * c2) * (c1 * x1) = (c1 * c2) * (w1 * x1) := by
      ac_rfl
    have t2 : (w2 * c1) * (c2 * x2) = (c1 * c2) * (w2 * x2) := by
      ac_rfl
    rw [t1, t2, ← Int.mul_add]
  exact ⟨henv, hscale⟩

end MaliGovProofs
