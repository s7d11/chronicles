/-
  The Sebeni Chronicle — Volume III, Edition No. 1 (The Veritas Council)
  Machine-checked formal invariants in Lean 4.36.0 (pure core Lean, zero custom axioms, zero sorry).

  Theorems:
  1. `nonrepudiation_chain_tamper_detection`:
     Under an injective digest function (modeling SHA-256 collision resistance), any modification
     to an earlier receipt payload strictly alters the final chained receipt root.
  2. `prompt_phacking_monotonic_inflation`:
     In integer basis-point arithmetic (alpha in [1, 9999] out of 10000), adding an unlogged
     prompt/rerun trial strictly decreases the residual null survival probability (10000 - alpha)^k
     and therefore strictly increases false-discovery inflation (prompt p-hacking).
  3. `precommitted_trap_non_retroactivity`:
     Under an injective commitment function, two distinct trap rule specifications cannot match
     the same pre-round commitment digest.
  4. `merit_weighted_elimination_dominance`:
     A seat whose merit score exceeds another's (and is not eliminated) strictly receives a larger
     final verdict weight than an eliminated or lower-merit counterpart under the council weight law.
  5. `tiered_commitment_dominates_opaque`:
     Any tiered cryptographic commitment protocol (F1/F2) preserving both verifiable hash-audit
     value and privacy/IP shielding strictly dominates an opaque self-attestation regime (F3)
     whenever audit gain is positive and IP/privacy preservation is non-inferior.
  6. `condorcet_verdict_stability`:
     When a winning governance framework strictly beats every rival in pairwise weighted Kemeny
     comparisons with positive margin M, any perturbation of total weight strictly below M/2
     cannot overturn the Condorcet winner.
-/

namespace VeritasProofs

/-! ### 1. K-Veritas Chained Receipt Tamper Detection -/

def chainDigest {α : Type} (H : α → α → α) (init : α) : List α → α
  | [] => init
  | x :: xs => chainDigest H (H init x) xs

theorem chainDigest_injective_init {α : Type} (H : α → α → α)
    (hL : ∀ a₁ a₂ b, H a₁ b = H a₂ b → a₁ = a₂) :
    ∀ (xs : List α) (i₁ i₂ : α), chainDigest H i₁ xs = chainDigest H i₂ xs → i₁ = i₂
  | [], _, _, h => h
  | x :: xs, i₁, i₂, h =>
    have hstep : H i₁ x = H i₂ x := chainDigest_injective_init H hL xs (H i₁ x) (H i₂ x) h
    hL i₁ i₂ x hstep

/-- Theorem 1: Modifying a payload anywhere in a K-Veritas receipt chain strictly changes the
    final chained digest whenever the compression function is collision-free (injective). -/
theorem nonrepudiation_chain_tamper_detection {α : Type} (H : α → α → α)
    (hL : ∀ a₁ a₂ b, H a₁ b = H a₂ b → a₁ = a₂)
    (hR : ∀ a b₁ b₂, H a b₁ = H a b₂ → b₁ = b₂)
    (init x₁ x₂ : α) (prefixList suffixList : List α)
    (hne : x₁ ≠ x₂) :
    chainDigest H init (prefixList ++ x₁ :: suffixList) ≠
    chainDigest H init (prefixList ++ x₂ :: suffixList) := by
  intro heq
  have hsplit : ∀ (ps : List α) (acc : α) (rest : List α),
      chainDigest H acc (ps ++ rest) = chainDigest H (chainDigest H acc ps) rest := by
    intro ps
    induction ps with
    | nil => intro acc rest; rfl
    | cons p ps ih =>
      intro acc rest
      exact ih (H acc p) rest
  rw [hsplit, hsplit] at heq
  dsimp [chainDigest] at heq
  have hmid : H (chainDigest H init prefixList) x₁ = H (chainDigest H init prefixList) x₂ :=
    chainDigest_injective_init H hL suffixList _ _ heq
  exact hne (hR _ x₁ x₂ hmid)

/-! ### 2. Prompt p-Hacking Monotonic Inflation -/

/-- Exact integer-scaled survival mass after `k` independent unlogged trials at
    per-trial false-positive rate `alpha / 10000`. -/
def nullSurvivalMass (alpha : Nat) : Nat → Nat
  | 0 => 1
  | k + 1 => (10000 - alpha) * nullSurvivalMass alpha k

theorem nullSurvivalMass_pos (alpha : Nat) (hbound : alpha < 10000) :
    ∀ k : Nat, 0 < nullSurvivalMass alpha k
  | 0 => Nat.zero_lt_one
  | k + 1 =>
    Nat.mul_pos (Nat.sub_pos_of_lt hbound) (nullSurvivalMass_pos alpha hbound k)

/-- Theorem 2: Each additional unlogged prompt/rerun trial strictly reduces the null survival
    fraction `(10000 - alpha)^k / 10000^k`, proving strict monotonic false-discovery inflation. -/
theorem prompt_phacking_monotonic_inflation (alpha k : Nat)
    (hpos : 0 < alpha) (hbound : alpha < 10000) :
    nullSurvivalMass alpha (k + 1) < 10000 * nullSurvivalMass alpha k := by
  dsimp [nullSurvivalMass]
  have hlt : 10000 - alpha < 10000 := Nat.sub_lt (by decide) hpos
  have hmpos : 0 < nullSurvivalMass alpha k := nullSurvivalMass_pos alpha hbound k
  exact Nat.mul_lt_mul_of_pos_right hlt hmpos

/-! ### 3. Pre-Committed Trap Non-Retroactivity -/

/-- Theorem 3: Under an injective commitment function `Commit`, two distinct hidden trap
    specifications can never open to the same pre-round commitment digest. -/
theorem precommitted_trap_non_retroactivity {Spec Digest : Type}
    (Commit : Spec → Digest)
    (hinj : ∀ s₁ s₂, Commit s₁ = Commit s₂ → s₁ = s₂)
    (spec_pre spec_post : Spec)
    (hdiff : spec_pre ≠ spec_post) :
    Commit spec_pre ≠ Commit spec_post := by
  intro heq
  exact hdiff (hinj spec_pre spec_post heq)

/-! ### 4. Merit-Weighted Elimination Dominance -/

/-- Unnormalized integer merit weight matching `veritas_lab/domain/council_math.py`:
    `base(100) + 25 * catches - 10 * replacements`, floored at 25 for active members,
    and strictly 0 for eliminated seats. -/
def seatMeritWeight (isActive : Bool) (catches : Nat) (replacements : Nat) : Nat :=
  if isActive then
    let raw := 100 + 25 * catches
    let pen := 10 * replacements
    if raw > pen + 25 then raw - pen else 25
  else
    0

/-- Theorem 4: Any active councilor strictly outweighs an eliminated councilor (weight > 0),
    and among active councilors with equal replacement count, strictly more trap catches
    strictly increases voting weight whenever above the floor. -/
theorem merit_weighted_elimination_dominance
    (catchesA catchesB replacements : Nat)
    (hmore : catchesB < catchesA)
    (habove : 10 * replacements + 25 < 100 + 25 * catchesB) :
    seatMeritWeight false catchesA replacements < seatMeritWeight true catchesB replacements ∧
    seatMeritWeight true catchesB replacements < seatMeritWeight true catchesA replacements := by
  constructor
  · dsimp [seatMeritWeight]
    split
    · omega
    · omega
  · dsimp [seatMeritWeight]
    split
    · split
      · omega
      · omega
    · omega

/-! ### 5. Tiered Cryptographic Commitment Dominates Opaque Self-Attestation -/

structure GovernanceProfile where
  auditIntegrity : Nat
  privacyPreservation : Nat
  verifiabilityBonus : Nat

def governanceUtility (wAudit wPriv wVerif : Nat) (p : GovernanceProfile) : Nat :=
  wAudit * p.auditIntegrity + wPriv * p.privacyPreservation + wVerif * p.verifiabilityBonus

/-- Theorem 5: A tiered K-Veritas protocol (F1/F2) that achieves strictly greater audit
    integrity and verifiability without sacrificing privacy/IP protection strictly dominates
    opaque self-attestation (F3) for every strictly positive integrity weight. -/
theorem tiered_commitment_dominates_opaque
    (wAudit wPriv wVerif : Nat) (hwA : 0 < wAudit) (hwV : 0 < wVerif)
    (tieredProfile opaqueProfile : GovernanceProfile)
    (haudit : opaqueProfile.auditIntegrity < tieredProfile.auditIntegrity)
    (hpriv : opaqueProfile.privacyPreservation ≤ tieredProfile.privacyPreservation)
    (hverif : opaqueProfile.verifiabilityBonus ≤ tieredProfile.verifiabilityBonus) :
    governanceUtility wAudit wPriv wVerif opaqueProfile <
    governanceUtility wAudit wPriv wVerif tieredProfile := by
  dsimp [governanceUtility]
  have h1 : wAudit * opaqueProfile.auditIntegrity < wAudit * tieredProfile.auditIntegrity :=
    Nat.mul_lt_mul_of_pos_left haudit hwA
  have h2 : wPriv * opaqueProfile.privacyPreservation ≤ wPriv * tieredProfile.privacyPreservation :=
    Nat.mul_le_mul_left wPriv hpriv
  have h3 : wVerif * opaqueProfile.verifiabilityBonus ≤ wVerif * tieredProfile.verifiabilityBonus :=
    Nat.mul_le_mul_left wVerif hverif
  have _ := hwV
  omega

/-! ### 6. Condorcet Verdict Stability Under Bounded Seat Perturbation -/

/-- Theorem 6: If the Condorcet winner beats a challenger by pairwise score `winScore > chalScore`
    with margin `M = winScore - chalScore`, and a perturbation shifts at most `delta` weight away
    from the winner and at most `delta` weight toward the challenger with `2 * delta < M`,
    the winner strictly retains the pairwise majority. -/
theorem condorcet_verdict_stability
    (winScore chalScore delta : Nat)
    (hmargin : chalScore + 2 * delta < winScore) :
    chalScore + delta < winScore - delta := by
  omega

end VeritasProofs
