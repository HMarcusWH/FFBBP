import FFBBP.Foundations.VariationProperties

namespace FFBBP.FiniteChannels

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open ConditionalMoments (ratioByComponents)

universe u v

/-- Raw finite mixture of actual row laws. A raw input row with zero
    weight contributes only zero weights; duplicate labels are legal. -/
def channelAtoms {X : Type u} {Y : Type v} (K : X → Law Y) :
    List (X × Nat) → List (Y × Nat)
  | [] => []
  | r :: rs => scaleAtoms r.2 (K r.1).atoms ++ channelAtoms K rs

def kernelMass {X : Type u} {Y : Type v} (K : X → Law Y) (x : X) : Nat :=
  totalMass (K x).atoms

/-- B09: derive mass from the actual concatenated rows. -/
theorem channelAtomsMass {X : Type u} {Y : Type v} (K : X → Law Y)
    (xs : List (X × Nat)) (c : Nat)
    (h : ∀ x, inputOccurs x xs → kernelMass K x = c) :
    totalMass (channelAtoms K xs) = totalMass xs * c := by
  induction xs with
  | nil => exact (Nat.zero_mul c).symm
  | cons r rs ih =>
    have hr : kernelMass K r.1 = c := h r.1 (Or.inl rfl)
    have ht : ∀ x, inputOccurs x rs → kernelMass K x = c :=
      fun x hx => h x (Or.inr hx)
    calc
      _ = totalMass (scaleAtoms r.2 (K r.1).atoms) +
          totalMass (channelAtoms K rs) := totalMassAppend _ _
      _ = c * r.2 + totalMass rs * c :=
        repairAddCongr
          ((scaleMass r.2 (K r.1).atoms).trans
            (congrArg (fun z : Nat => z * r.2) hr)) (ih ht)
      _ = r.2 * c + totalMass rs * c :=
        repairAddCongr (Nat.mul_comm c r.2) rfl
      _ = _ := (addMul r.2 (totalMass rs) c).symm

/-- Arbitrary output events, not just individual output coordinates. -/
theorem channelAtomsEvent {X : Type u} {Y : Type v} (K : X → Law Y)
    (xs : List (X × Nat)) (E : Y → Bool) :
    eventCount (channelAtoms K xs) E =
      weightedSum xs (fun x => eventCount (K x).atoms E) := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    calc
      _ = eventCount (scaleAtoms r.2 (K r.1).atoms) E +
          eventCount (channelAtoms K rs) E := eventCountAppend _ _ E
      _ = eventCount (K r.1).atoms E * r.2 +
          weightedSum rs (fun x => eventCount (K x).atoms E) :=
        repairAddCongr (scaleEventCount _ _ E) ih
      _ = _ := repairAddCongr (Nat.mul_comm _ _) rfl

/-- Common-mass composition. Normalization is derived from the input
    law and the row mass identity on actual input occurrences. -/
def commonMassLaw {X : Type u} {Y : Type v} (L : Law X) (K : X → Law Y)
    (c : Nat) (hc : 0 < c)
    (h : ∀ x, inputOccurs x L.atoms → kernelMass K x = c) : Law Y :=
  ⟨channelAtoms K L.atoms,
    Eq.mp (congrArg (fun z : Nat => 0 < z) (channelAtomsMass K L.atoms c h).symm)
      (Nat.mul_pos L.positive hc)⟩

theorem commonMassOutputMass {X : Type u} {Y : Type v} (L : Law X)
    (K : X → Law Y) (c : Nat) (hc : 0 < c)
    (h : ∀ x, inputOccurs x L.atoms → kernelMass K x = c) :
    totalMass (commonMassLaw L K c hc h).atoms = totalMass L.atoms * c :=
  channelAtomsMass K L.atoms c h

theorem commonMassEvent {X : Type u} {Y : Type v} (L : Law X)
    (K : X → Law Y) (c : Nat) (hc : 0 < c)
    (h : ∀ x, inputOccurs x L.atoms → kernelMass K x = c) (E : Y → Bool) :
    RatioEq (probability (commonMassLaw L K c hc h) E)
      (scaledExpectation L (fun x => eventCount (K x).atoms E) c hc) :=
  ratioByComponents _ _ (channelAtomsEvent K L.atoms E)
    (commonMassOutputMass L K c hc h)

/-- Cross-scaled weighted sums preserve an equality known only at
    actual input labels, without any function extensionality. -/
theorem weightedSumCross {X : Type u} (xs : List (X × Nat))
    (f g : X → Nat) (c d : Nat)
    (h : ∀ x, inputOccurs x xs → f x * d = g x * c) :
    weightedSum xs f * d = weightedSum xs g * c := by
  induction xs with
  | nil => exact (Nat.zero_mul d).trans (Nat.zero_mul c).symm
  | cons r rs ih =>
    have hr : f r.1 * d = g r.1 * c := h r.1 (Or.inl rfl)
    have ht : ∀ x, inputOccurs x rs → f x * d = g x * c :=
      fun x hx => h x (Or.inr hx)
    calc
      _ = (r.2 * f r.1) * d + weightedSum rs f * d := addMul _ _ _
      _ = r.2 * (f r.1 * d) + weightedSum rs f * d :=
        repairAddCongr (repairMulAssoc _ _ _) rfl
      _ = r.2 * (g r.1 * c) + weightedSum rs g * c :=
        repairAddCongr (congrArg (fun z : Nat => r.2 * z) hr) (ih ht)
      _ = (r.2 * g r.1) * c + weightedSum rs g * c :=
        repairAddCongr (repairMulAssoc _ _ _).symm rfl
      _ = _ := (addMul _ _ _).symm

/-- Two common-mass representations of the same normalized row laws
    have the same normalized output. The positive scales may differ. -/
theorem commonMassAgreement {X : Type u} {Y : Type v} (L : Law X)
    (K R : X → Law Y) (c d : Nat) (hc : 0 < c) (hd : 0 < d)
    (hk : ∀ x, inputOccurs x L.atoms → kernelMass K x = c)
    (hr : ∀ x, inputOccurs x L.atoms → kernelMass R x = d)
    (ha : ∀ x, inputOccurs x L.atoms → LawAgree (K x) (R x)) :
    LawAgree (commonMassLaw L K c hc hk) (commonMassLaw L R d hd hr) := by
  intro E
  let f := fun x => eventCount (K x).atoms E
  let g := fun x => eventCount (R x).atoms E
  have hpoint : ∀ x, inputOccurs x L.atoms → f x * d = g x * c := by
    intro x hx
    have he : f x * kernelMass R x = g x * kernelMass K x := ha x hx E
    exact (congrArg (fun z : Nat => f x * z) (hr x hx).symm).trans
      (he.trans (congrArg (fun z : Nat => g x * z) (hk x hx)))
  have hsum := weightedSumCross L.atoms f g c d hpoint
  have he : RatioEq (scaledExpectation L f c hc) (scaledExpectation L g d hd) := by
    change weightedSum L.atoms f * (totalMass L.atoms * d) =
      weightedSum L.atoms g * (totalMass L.atoms * c)
    calc
      _ = (weightedSum L.atoms f * d) * totalMass L.atoms :=
        (repairMulAssoc _ _ _).symm.trans (mulRightSwap _ _ _)
      _ = (weightedSum L.atoms g * c) * totalMass L.atoms :=
        congrArg (fun z : Nat => z * totalMass L.atoms) hsum
      _ = _ := (mulRightSwap _ _ _).trans (repairMulAssoc _ _ _)
  exact ratioEqTrans (commonMassEvent L K c hc hk E)
    (ratioEqTrans he (ratioEqSymm (commonMassEvent L R d hd hr E)))

/-- B10: common denominator obtained by multiplication of the actual
    positive row masses over the supplied finite key list. -/
def channelScale {X : Type u} {Y : Type v} (K : X → Law Y) : List X → Nat
  | [] => 1
  | x :: xs => kernelMass K x * channelScale K xs

theorem channelScalePositive {X : Type u} {Y : Type v} (K : X → Law Y)
    (ks : List X) : 0 < channelScale K ks := by
  induction ks with
  | nil => exact Nat.zero_lt_succ 0
  | cons k ks ih => exact Nat.mul_pos (K k).positive ih

/-- Product of factors except the first occurrence of x. The total
    function on missing keys is not used as a normalized row witness;
    rowCoeffMass explicitly requires actual occurrence. No division. -/
def rowCoeff {X : Type u} {Y : Type v} [DecidableEq X]
    (K : X → Law Y) (x : X) : List X → Nat
  | [] => 1
  | k :: ks => if x = k then channelScale K ks
               else kernelMass K k * rowCoeff K x ks

theorem rowCoeffPositive {X : Type u} {Y : Type v} [DecidableEq X]
    (K : X → Law Y) (x : X) (ks : List X) : 0 < rowCoeff K x ks := by
  induction ks with
  | nil => exact Nat.zero_lt_succ 0
  | cons k ks ih =>
    cases (inferInstance : Decidable (x = k)) with
    | isTrue h =>
      have he : rowCoeff K x (k :: ks) = channelScale K ks := ite_eq_left h
      exact Eq.mp (congrArg (fun z : Nat => 0 < z) he.symm)
        (channelScalePositive K ks)
    | isFalse h =>
      have he : rowCoeff K x (k :: ks) = kernelMass K k * rowCoeff K x ks :=
        ite_eq_right h
      exact Eq.mp (congrArg (fun z : Nat => 0 < z) he.symm)
        (Nat.mul_pos (K k).positive ih)

/-- Actual per-key factor witness. The normalization identity holds
    whenever the key occurs, including if the support is redundant. -/
theorem rowCoeffMass {X : Type u} {Y : Type v} [DecidableEq X]
    (K : X → Law Y) (x : X) (ks : List X) (hx : occurs x ks) :
    kernelMass K x * rowCoeff K x ks = channelScale K ks := by
  induction ks with
  | nil => exact False.elim hx
  | cons k ks ih =>
    cases (inferInstance : Decidable (x = k)) with
    | isTrue h =>
      have he : rowCoeff K x (k :: ks) = channelScale K ks := ite_eq_left h
      exact mulCongr (congrArg (kernelMass K) h) he
    | isFalse h =>
      have ht : occurs x ks := by
        cases hx with
        | inl he => exact False.elim (h he)
        | inr ht => exact ht
      have he : rowCoeff K x (k :: ks) = kernelMass K k * rowCoeff K x ks :=
        ite_eq_right h
      calc
        _ = kernelMass K x * (kernelMass K k * rowCoeff K x ks) :=
          congrArg (fun z : Nat => kernelMass K x * z) he
        _ = kernelMass K k * (kernelMass K x * rowCoeff K x ks) :=
          mulSwap _ _ _
        _ = _ := congrArg (fun z : Nat => kernelMass K k * z) (ih ht)

theorem rowCoeffUnique {X : Type u} {Y : Type v} [DecidableEq X]
    (K : X → Law Y) (x : X) (ks : List X) (hx : occurs x ks)
    (a : Nat) (ha : a * kernelMass K x = channelScale K ks) :
    a = rowCoeff K x ks :=
  cancelMulEqRight (K x).positive
    (ha.trans ((Nat.mul_comm _ _).trans (rowCoeffMass K x ks hx)).symm)

/-- Rescale the actual row, not a separately asserted probability vector. -/
def scaledRow {X : Type u} {Y : Type v} [DecidableEq X]
    (K : X → Law Y) (ks : List X) (x : X) : Law Y :=
  rescale (K x) (rowCoeff K x ks) (rowCoeffPositive K x ks)

theorem scaledRowMass {X : Type u} {Y : Type v} [DecidableEq X]
    (K : X → Law Y) (ks : List X) (x : X) (hx : occurs x ks) :
    kernelMass (scaledRow K ks) x = channelScale K ks :=
  (scaleMass (rowCoeff K x ks) (K x).atoms).trans (rowCoeffMass K x ks hx)

theorem scaledRowAgreement {X : Type u} {Y : Type v} [DecidableEq X]
    (K : X → Law Y) (ks : List X) (x : X) :
    LawAgree (scaledRow K ks x) (K x) :=
  rescaleAgreement (K x) (rowCoeff K x ks) (rowCoeffPositive K x ks)

theorem coveringRowMass {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (K : X → Law Y) (ks : List X) (h : covers ks L.atoms) :
    ∀ x, inputOccurs x L.atoms →
      kernelMass (scaledRow K ks) x = channelScale K ks :=
  fun x hx => scaledRowMass K ks x (h x hx)

/-- Actual normalized finite stochastic-row composition on a covering
    key list. A positive input law excludes a vacuous empty cover. -/
def channelOn {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (K : X → Law Y) (ks : List X) (h : covers ks L.atoms) : Law Y :=
  commonMassLaw L (scaledRow K ks) (channelScale K ks)
    (channelScalePositive K ks) (coveringRowMass L K ks h)

theorem channelOnMass {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (K : X → Law Y) (ks : List X) (h : covers ks L.atoms) :
    totalMass (channelOn L K ks h).atoms = totalMass L.atoms * channelScale K ks :=
  commonMassOutputMass L (scaledRow K ks) (channelScale K ks)
    (channelScalePositive K ks) (coveringRowMass L K ks h)

theorem channelOnEvent {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (K : X → Law Y) (ks : List X) (h : covers ks L.atoms)
    (E : Y → Bool) :
    RatioEq (probability (channelOn L K ks h) E)
      (scaledExpectation L (fun x => eventCount (scaledRow K ks x).atoms E)
        (channelScale K ks) (channelScalePositive K ks)) :=
  commonMassEvent L (scaledRow K ks) (channelScale K ks)
    (channelScalePositive K ks) (coveringRowMass L K ks h) E

/-- B10: support independence, including added absent keys, reorderings
    and different common denominators. Only event-law agreement is
    claimed, not equality of the raw output atom lists. -/
theorem channelOnAgreement {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (K : X → Law Y) (ks ts : List X)
    (hk : covers ks L.atoms) (ht : covers ts L.atoms) :
    LawAgree (channelOn L K ks hk) (channelOn L K ts ht) :=
  commonMassAgreement L (scaledRow K ks) (scaledRow K ts)
    (channelScale K ks) (channelScale K ts)
    (channelScalePositive K ks) (channelScalePositive K ts)
    (coveringRowMass L K ks hk) (coveringRowMass L K ts ht)
    (fun x _ => lawAgreeTrans (scaledRowAgreement K ks x)
      (lawAgreeSymm (scaledRowAgreement K ts x)))

theorem ownSupportCovers {X : Type u} [DecidableEq X] (L : Law X) :
    covers (support L.atoms) L.atoms :=
  fun x hx => (supportExact x L.atoms).mpr hx

def channelLaw {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (K : X → Law Y) : Law Y :=
  channelOn L K (support L.atoms) (ownSupportCovers L)

theorem channelOnCanonical {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (K : X → Law Y) (ks : List X) (hk : covers ks L.atoms) :
    LawAgree (channelOn L K ks hk) (channelLaw L K) :=
  channelOnAgreement L K ks (support L.atoms) hk (ownSupportCovers L)

theorem channelCoverNonempty {X : Type u} (L : Law X) (h : covers [] L.atoms) :
    False := by
  cases he : L.atoms with
  | nil =>
    have hp : 0 < totalMass ([] : List (X × Nat)) :=
      Eq.mp (congrArg (fun rs : List (X × Nat) => 0 < totalMass rs) he) L.positive
    exact Nat.not_lt_zero 0 hp
  | cons r rs =>
    have hx : inputOccurs r.1 L.atoms :=
      Eq.mp (congrArg (fun xs : List (X × Nat) => inputOccurs r.1 xs) he.symm)
        (Or.inl rfl)
    exact h r.1 hx

end FFBBP.FiniteChannels
