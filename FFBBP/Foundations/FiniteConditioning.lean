import FFBBP.Foundations.FiniteProducts

namespace FFBBP.FiniteLaw

universe u

open Arithmetic

/-- Restrict to a Boolean event by assigning zero weight outside it.
    Keeping zero-weight rows avoids any uniqueness assumption on labels. -/
def restrictAtoms {X : Type u} (B : X → Bool) : List (X × Nat) → List (X × Nat)
  | [] => []
  | r :: rs => (r.1, selected (B r.1) r.2) :: restrictAtoms B rs

theorem restrictMass {X : Type u} (xs : List (X × Nat)) (B : X → Bool) :
    totalMass (restrictAtoms B xs) = eventCount xs B := by
  induction xs with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun n : Nat => selected (B r.1) r.2 + n) ih

private theorem selectTwice (a b : Bool) (w : Nat) :
    selected a (selected b w) = selected (b && a) w := by
  cases a <;> cases b <;> rfl

theorem restrictEventCount {X : Type u} (xs : List (X × Nat)) (A B : X → Bool) :
    eventCount (restrictAtoms B xs) A = eventCount xs (fun x => B x && A x) := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    exact repairAddCongr (selectTwice (A r.1) (B r.1) r.2) ih

/-- B10B.02: a conditional law is constructible only for positive
    conditioning-event mass. No null-history conditional is assigned. -/
def condition {X : Type u} (L : Law X) (B : X → Bool)
    (h : 0 < eventCount L.atoms B) : Law X :=
  ⟨restrictAtoms B L.atoms,
    Eq.mp (congrArg (fun n : Nat => 0 < n) (restrictMass L.atoms B).symm) h⟩

theorem conditionExists {X : Type u} (L : Law X) (B : X → Bool) :
    (∃ K : Law X, K.atoms = restrictAtoms B L.atoms) ↔
      0 < eventCount L.atoms B := by
  constructor
  · intro h
    exact Eq.mp (congrArg (fun n : Nat => 0 < n) (restrictMass L.atoms B))
      ((normalizationExists _).mp h)
  · intro h
    exact ⟨condition L B h, rfl⟩

theorem nullConditionRejected {X : Type u} (L : Law X) (B : X → Bool)
    (h : eventCount L.atoms B = 0) :
    ¬ ∃ K : Law X, K.atoms = restrictAtoms B L.atoms := by
  intro he
  exact Nat.not_lt_zero 0
    (Eq.mp (congrArg (fun n : Nat => 0 < n) h) ((conditionExists L B).mp he))

/-- Conditional probability equals intersection count over positive
    conditioning count, as a positive-denominator rational. -/
theorem conditionProbability {X : Type u} (L : Law X) (A B : X → Bool)
    (h : 0 < eventCount L.atoms B) :
    RatioEq (probability (condition L B h) A)
      ⟨eventCount L.atoms (fun x => B x && A x), eventCount L.atoms B, h⟩ := by
  change eventCount (restrictAtoms B L.atoms) A * eventCount L.atoms B =
    eventCount L.atoms (fun x => B x && A x) * totalMass (restrictAtoms B L.atoms)
  exact mulCongr (restrictEventCount _ _ _) (restrictMass _ _).symm

/-- The conditional multiplication rule, without division or a null case. -/
theorem conditionMultiplication {X : Type u} (L : Law X) (A B : X → Bool)
    (h : 0 < eventCount L.atoms B) :
    RatioEq (ratioMul (probability L B) (probability (condition L B h) A))
      (probability L (fun x => B x && A x)) := by
  let R : Ratio :=
    ⟨eventCount L.atoms (fun x => B x && A x), eventCount L.atoms B, h⟩
  have h1 : RatioEq (ratioMul (probability L B) (probability (condition L B h) A))
      (ratioMul (probability L B) R) :=
    ratioMulCongr (ratioEqRefl _) (conditionProbability L A B h)
  have h2 : RatioEq (ratioMul (probability L B) R)
      (probability L (fun x => B x && A x)) := by
    change (eventCount L.atoms B * eventCount L.atoms (fun x => B x && A x)) *
        totalMass L.atoms =
      eventCount L.atoms (fun x => B x && A x) *
        (totalMass L.atoms * eventCount L.atoms B)
    calc
      _ = (eventCount L.atoms (fun x => B x && A x) * eventCount L.atoms B) *
          totalMass L.atoms := congrArg (fun n : Nat => n * totalMass L.atoms) (Nat.mul_comm _ _)
      _ = _ := (mulRightSwap _ _ _).trans (repairMulAssoc _ _ _)
  exact ratioEqTrans h1 h2

theorem conditionCertain {X : Type u} (L : Law X) (B : X → Bool)
    (h : 0 < eventCount L.atoms B) :
    RatioEq (probability (condition L B h) B) oneRatio := by
  have hb : eventCount L.atoms (fun x => B x && B x) = eventCount L.atoms B :=
    eventCountCongr _ _ _ (fun x => by cases B x <;> rfl)
  have he : RatioEq (⟨eventCount L.atoms (fun x => B x && B x),
      eventCount L.atoms B, h⟩ : Ratio) oneRatio := by
    change eventCount L.atoms (fun x => B x && B x) * 1 = 1 * eventCount L.atoms B
    exact (Nat.mul_one _).trans (hb.trans (Nat.one_mul _).symm)
  exact ratioEqTrans (conditionProbability L B B h) he

/-- Equivalent laws have the same positive conditioning events. -/
theorem conditioningPositiveCongr {X : Type u} (L K : Law X) (B : X → Bool)
    (h : LawAgree L K) (hp : 0 < eventCount L.atoms B) :
    0 < eventCount K.atoms B := by
  have he := h B
  change eventCount L.atoms B * totalMass K.atoms =
    eventCount K.atoms B * totalMass L.atoms at he
  exact positiveMulLeft
    (Eq.mp (congrArg (fun n : Nat => 0 < n) he) (Nat.mul_pos hp K.positive))

/-- The conditional constructor is well-defined on observationally
    equivalent input laws at their common positive conditioning event. -/
theorem conditionCongr {X : Type u} (L K : Law X) (B : X → Bool)
    (h : LawAgree L K) (hp : 0 < eventCount L.atoms B)
    (hq : 0 < eventCount K.atoms B) :
    LawAgree (condition L B hp) (condition K B hq) := by
  intro A
  let I : X → Bool := fun x => B x && A x
  let a := eventCount L.atoms I
  let b := eventCount L.atoms B
  let c := eventCount K.atoms I
  let d := eventCount K.atoms B
  let m := totalMass L.atoms
  let n := totalMass K.atoms
  have hi : a * n = c * m := h I
  have hb : b * n = d * m := h B
  have he : a * d = c * b := by
    apply cancelMulEqRight (k := m) L.positive
    calc
      (a * d) * m = a * (d * m) := repairMulAssoc _ _ _
      _ = a * (b * n) := congrArg (fun z : Nat => a * z) hb.symm
      _ = (a * b) * n := (repairMulAssoc _ _ _).symm
      _ = (a * n) * b := mulRightSwap _ _ _
      _ = (c * m) * b := congrArg (fun z : Nat => z * b) hi
      _ = (c * b) * m := mulRightSwap _ _ _
  have hr : RatioEq (⟨a, b, hp⟩ : Ratio) ⟨c, d, hq⟩ := he
  exact ratioEqTrans (conditionProbability L A B hp)
    (ratioEqTrans hr (ratioEqSymm (conditionProbability K A B hq)))

end FFBBP.FiniteLaw
