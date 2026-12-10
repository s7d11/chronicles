import MaliGovProofs.Basic

/-!
# Theorems 2 & 3: Leakage-Adjusted Hartwick-Solow Deterrence & BVG Observability Paradox
-/

namespace MaliGovProofs

/-- Equilibrium unrecovered fiscal leakage numerator `(scale - lambda * p)` clipped at `0`. -/
def leakageNumer (scale lam p : Int) : Int :=
  if scale - lam * p > 0 then scale - lam * p else 0

/-- Theorem 2: Under positive mineral rent depletion `rent > 0` and unrecovered fraction
    `unrec > 0` (`rho * p < scale`), zero-non-resource-savings Hartwick reinvestment preserves
    comprehensive national wealth (`netLoss = 0`) if and only if BVG audit detection crosses
    the Becker-Olken deterrence threshold `scale ≤ lam * p`. -/
theorem hartwick_leakage_deterrence_iff
    (scale lam p rent unrec : Int)
    (hrent : 0 < rent) (hunrec : 0 < unrec) :
    unrec * leakageNumer scale lam p * rent = 0 ↔ scale ≤ lam * p := by
  unfold leakageNumer
  split
  · next hpos =>
    constructor
    · intro hzero
      have h1 : 0 < unrec * (scale - lam * p) := Int.mul_pos hunrec hpos
      have h2 : 0 < unrec * (scale - lam * p) * rent := Int.mul_pos h1 hrent
      omega
    · intro hle
      omega
  · next hnot =>
    constructor
    · intro _
      omega
    · intro _
      simp

/-- Theorem 3 (The BVG Observability Paradox): On the low-to-moderate audit capacity region
    `0 ≤ p1 < p2` with `lam * (p1 + p2) < scale`, strengthening BVG audit probability from
    `p1` to `p2` strictly REDUCES true fiscal leakage (`scale - lam * p2 < scale - lam * p1`)
    while strictly INCREASING observed BVG detected irregularities
    (`p1 * (scale - lam * p1) < p2 * (scale - lam * p2)`). -/
theorem bvg_observability_paradox
    (scale lam p1 p2 : Int)
    (hlam : 0 < lam)
    (hp : p1 < p2)
    (hzone : lam * (p1 + p2) < scale) :
    scale - lam * p2 < scale - lam * p1 ∧
    p1 * (scale - lam * p1) < p2 * (scale - lam * p2) := by
  have pdiff : 0 < p2 - p1 := by omega
  have hleak_drop : scale - lam * p2 < scale - lam * p1 := by
    have hmul : 0 < lam * (p2 - p1) := Int.mul_pos hlam pdiff
    have hexp : lam * (p2 - p1) = lam * p2 - lam * p1 := Int.mul_sub lam p2 p1
    omega
  have hzone_pos : 0 < scale - lam * (p1 + p2) := by omega
  have hprod_pos : 0 < (p2 - p1) * (scale - lam * (p1 + p2)) := Int.mul_pos pdiff hzone_pos
  have halg :
      p2 * (scale - lam * p2) - p1 * (scale - lam * p1) =
      (p2 - p1) * (scale - lam * (p1 + p2)) := by
    have e1 : p2 * (scale - lam * p2) = p2 * scale - p2 * (lam * p2) := Int.mul_sub p2 scale (lam * p2)
    have e2 : p1 * (scale - lam * p1) = p1 * scale - p1 * (lam * p1) := Int.mul_sub p1 scale (lam * p1)
    have e3 : (p2 - p1) * (scale - lam * (p1 + p2)) =
        (p2 - p1) * scale - (p2 - p1) * (lam * (p1 + p2)) :=
      Int.mul_sub (p2 - p1) scale (lam * (p1 + p2))
    have e4 : (p2 - p1) * scale = p2 * scale - p1 * scale := Int.sub_mul p2 p1 scale
    have e5 : (p2 - p1) * (lam * (p1 + p2)) = p2 * (lam * p2) - p1 * (lam * p1) := by
      rw [Int.mul_add lam p1 p2]
      have s2 : (p2 - p1) * (lam * p1 + lam * p2) =
          p2 * (lam * p1 + lam * p2) - p1 * (lam * p1 + lam * p2) :=
        Int.sub_mul p2 p1 (lam * p1 + lam * p2)
      have s3 : p2 * (lam * p1 + lam * p2) = p2 * (lam * p1) + p2 * (lam * p2) :=
        Int.mul_add p2 (lam * p1) (lam * p2)
      have s4 : p1 * (lam * p1 + lam * p2) = p1 * (lam * p1) + p1 * (lam * p2) :=
        Int.mul_add p1 (lam * p1) (lam * p2)
      have scross : p2 * (lam * p1) = p1 * (lam * p2) := by ac_rfl
      omega
    omega
  have hobs_rise : p1 * (scale - lam * p1) < p2 * (scale - lam * p2) := by
    omega
  exact ⟨hleak_drop, hobs_rise⟩

end MaliGovProofs
