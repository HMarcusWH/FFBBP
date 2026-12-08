import FFBBP.Foundations.ConditionalHistory

namespace FFBBP.FiniteSupport

open FiniteLaw
open FiniteLaw.Arithmetic

universe u

/-- Constructive finite support, without quotient or classical sets. -/
def occurs {X : Type u} (x : X) : List X → Prop
  | [] => False
  | y :: ys => x = y ∨ occurs x ys

def distinct {X : Type u} : List X → Prop
  | [] => True
  | y :: ys => (¬ occurs y ys) ∧ distinct ys

def insertKey {X : Type u} [DecidableEq X] (x : X) : List X → List X
  | [] => [x]
  | y :: ys => if x = y then y :: ys else y :: insertKey x ys

def support {X : Type u} [DecidableEq X] : List (X × Nat) → List X
  | [] => []
  | r :: rs => insertKey r.1 (support rs)

def inputOccurs {X : Type u} (x : X) : List (X × Nat) → Prop
  | [] => False
  | r :: rs => x = r.1 ∨ inputOccurs x rs

/-- Exact membership under key insertion. -/
theorem insertOccurs {X : Type u} [DecidableEq X] (x k : X) (ks : List X) :
    occurs x (insertKey k ks) ↔ x = k ∨ occurs x ks := by
  induction ks with
  | nil =>
    constructor
    · intro h
      exact h
    · intro h
      exact h
  | cons y ys ih =>
    cases (inferInstance : Decidable (k = y)) with
    | isTrue h =>
      rw [insertKey, ite_eq_left h]
      constructor
      · intro he
        exact Or.inr he
      · intro he
        cases he with
        | inl hx => exact Or.inl (hx.trans h)
        | inr hx => exact hx
    | isFalse h =>
      rw [insertKey, ite_eq_right h]
      constructor
      · intro he
        change x = y ∨ occurs x (insertKey k ys) at he
        cases he with
        | inl hx => exact Or.inr (Or.inl hx)
        | inr ht =>
          cases ih.mp ht with
          | inl hx => exact Or.inl hx
          | inr hx => exact Or.inr (Or.inr hx)
      · intro he
        change x = y ∨ occurs x (insertKey k ys)
        cases he with
        | inl hx => exact Or.inr (ih.mpr (Or.inl hx))
        | inr ht =>
          cases ht with
          | inl hx => exact Or.inl hx
          | inr hx => exact Or.inr (ih.mpr (Or.inr hx))

theorem insertDistinct {X : Type u} [DecidableEq X] (k : X) (ks : List X)
    (h : distinct ks) : distinct (insertKey k ks) := by
  induction ks with
  | nil => exact ⟨fun hn => hn, True.intro⟩
  | cons y ys ih =>
    cases (inferInstance : Decidable (k = y)) with
    | isTrue he =>
      rw [insertKey, ite_eq_left he]
      exact h
    | isFalse he =>
      rw [insertKey, ite_eq_right he]
      refine ⟨?_, ih h.2⟩
      intro hy
      cases (insertOccurs y k ys).mp hy with
      | inl hk => exact he hk.symm
      | inr ht => exact h.1 ht

theorem supportDistinct {X : Type u} [DecidableEq X] (rs : List (X × Nat)) :
    distinct (support rs) := by
  induction rs with
  | nil => exact True.intro
  | cons r rs ih => exact insertDistinct r.1 (support rs) ih

theorem supportExact {X : Type u} [DecidableEq X] (x : X) (rs : List (X × Nat)) :
    occurs x (support rs) ↔ inputOccurs x rs := by
  induction rs with
  | nil => exact ⟨fun h => h, fun h => h⟩
  | cons r rs ih =>
    constructor
    · intro h
      cases (insertOccurs x r.1 (support rs)).mp h with
      | inl he => exact Or.inl he
      | inr ht => exact Or.inr (ih.mp ht)
    · intro h
      apply (insertOccurs x r.1 (support rs)).mpr
      cases h with
      | inl he => exact Or.inl he
      | inr ht => exact Or.inr (ih.mpr ht)

theorem inputAppend {X : Type u} (x : X) (rs ts : List (X × Nat)) :
    inputOccurs x (rs ++ ts) ↔ inputOccurs x rs ∨ inputOccurs x ts := by
  induction rs with
  | nil =>
    constructor
    · intro h
      exact Or.inr h
    · intro h
      cases h with
      | inl hf => exact False.elim hf
      | inr ht => exact ht
  | cons r rs ih =>
    constructor
    · intro h
      change x = r.1 ∨ inputOccurs x (rs ++ ts) at h
      cases h with
      | inl he => exact Or.inl (Or.inl he)
      | inr ht =>
        cases ih.mp ht with
        | inl hr => exact Or.inl (Or.inr hr)
        | inr hr => exact Or.inr hr
    · intro h
      change x = r.1 ∨ inputOccurs x (rs ++ ts)
      cases h with
      | inl hl =>
        cases hl with
        | inl he => exact Or.inl he
        | inr ht => exact Or.inr (ih.mpr (Or.inl ht))
      | inr ht => exact Or.inr (ih.mpr (Or.inr ht))

def commonSupport {X : Type u} [DecidableEq X] (L K : Law X) : List X :=
  support (L.atoms ++ K.atoms)

theorem commonSupportDistinct {X : Type u} [DecidableEq X] (L K : Law X) :
    distinct (commonSupport L K) := supportDistinct _

theorem commonSupportExact {X : Type u} [DecidableEq X] (L K : Law X) (x : X) :
    occurs x (commonSupport L K) ↔ inputOccurs x L.atoms ∨ inputOccurs x K.atoms :=
  ⟨fun h => (inputAppend x L.atoms K.atoms).mp ((supportExact x _).mp h),
   fun h => (supportExact x _).mpr ((inputAppend x L.atoms K.atoms).mpr h)⟩

def covers {X : Type u} (ks : List X) (rs : List (X × Nat)) : Prop :=
  ∀ x, inputOccurs x rs → occurs x ks

theorem commonSupportCoversLeft {X : Type u} [DecidableEq X] (L K : Law X) :
    covers (commonSupport L K) L.atoms :=
  fun x h => (commonSupportExact L K x).mpr (Or.inl h)

theorem commonSupportCoversRight {X : Type u} [DecidableEq X] (L K : Law X) :
    covers (commonSupport L K) K.atoms :=
  fun x h => (commonSupportExact L K x).mpr (Or.inr h)

def atomCount {X : Type u} [DecidableEq X] (rs : List (X × Nat)) (x : X) : Nat :=
  eventCount rs (fun y => decide (y = x))

theorem atomProbabilityCount {X : Type u} [DecidableEq X] (L : Law X) (x : X) :
    RatioEq (atomProbability L x) ⟨atomCount L.atoms x, totalMass L.atoms, L.positive⟩ :=
  rfl

private theorem selectEq {X : Type u} [DecidableEq X] (x y : X) (w : Nat) (h : x = y) :
    selected (decide (x = y)) w = w :=
  congrArg (fun b : Bool => selected b w) (decide_eq_true h)

private theorem selectNe {X : Type u} [DecidableEq X] (x y : X) (w : Nat) (h : x ≠ y) :
    selected (decide (x = y)) w = 0 :=
  congrArg (fun b : Bool => selected b w) (decide_eq_false h)

theorem absentAtomCount {X : Type u} [DecidableEq X] (x : X) (rs : List (X × Nat))
    (h : ¬ inputOccurs x rs) : atomCount rs x = 0 := by
  induction rs with
  | nil => rfl
  | cons r rs ih =>
    change selected (decide (r.1 = x)) r.2 + atomCount rs x = 0
    exact repairAddCongr
      (selectNe r.1 x r.2 (fun he => h (Or.inl he.symm)))
      (ih (fun ht => h (Or.inr ht)))

def sumOn {X : Type u} (ks : List X) (f : X → Nat) : Nat :=
  match ks with
  | [] => 0
  | k :: ts => f k + sumOn ts f

theorem sumOnCongr {X : Type u} (ks : List X) (f g : X → Nat)
    (h : ∀ x, occurs x ks → f x = g x) :
    sumOn ks f = sumOn ks g := by
  induction ks with
  | nil => rfl
  | cons k ks ih =>
    exact repairAddCongr (h k (Or.inl rfl)) (ih (fun x hx => h x (Or.inr hx)))

theorem sumOnLe {X : Type u} (ks : List X) (f g : X → Nat)
    (h : ∀ x, occurs x ks → f x ≤ g x) :
    sumOn ks f ≤ sumOn ks g := by
  induction ks with
  | nil => exact Nat.le_refl 0
  | cons k ks ih =>
    exact Nat.add_le_add (h k (Or.inl rfl)) (ih (fun x hx => h x (Or.inr hx)))

theorem sumOnAdd {X : Type u} (ks : List X) (f g : X → Nat) :
    sumOn ks (fun x => f x + g x) = sumOn ks f + sumOn ks g := by
  induction ks with
  | nil => rfl
  | cons k ks ih =>
    change (f k + g k) + sumOn ks (fun x => f x + g x) =
      (f k + sumOn ks f) + (g k + sumOn ks g)
    exact (repairAddCongr rfl ih).trans (addFour _ _ _ _)

theorem sumOnMulRight {X : Type u} (ks : List X) (f : X → Nat) (c : Nat) :
    sumOn ks (fun x => f x * c) = sumOn ks f * c := by
  induction ks with
  | nil => exact (Nat.zero_mul c).symm
  | cons k ks ih =>
    exact (repairAddCongr rfl ih).trans (addMul _ _ _).symm

theorem sumOnMulLeft {X : Type u} (ks : List X) (f : X → Nat) (c : Nat) :
    sumOn ks (fun x => c * f x) = c * sumOn ks f := by
  induction ks with
  | nil => rfl
  | cons k ks ih =>
    exact (repairAddCongr rfl ih).trans (repairMulAdd _ _ _).symm

theorem sumOnZero {X : Type u} (ks : List X) : sumOn ks (fun _ => 0) = 0 := by
  induction ks with
  | nil => rfl
  | cons k ks ih => exact repairAddCongr rfl ih

private theorem missingContribution {X : Type u} [DecidableEq X] (x : X)
    (w : Nat) (ks : List X) (f : X → Nat) (h : ¬ occurs x ks) :
    sumOn ks (fun k => selected (decide (x = k)) w * f k) = 0 := by
  induction ks with
  | nil => rfl
  | cons k ks ih =>
    exact repairAddCongr
      ((congrArg (fun n : Nat => n * f k)
        (selectNe x k w (fun he => h (Or.inl he)))).trans (Nat.zero_mul _))
      (ih (fun ht => h (Or.inr ht)))

/-- Every input occurrence is counted exactly once by its label. -/
theorem singleContribution {X : Type u} [DecidableEq X] (x : X) (w : Nat)
    (ks : List X) (f : X → Nat) (hd : distinct ks) (hx : occurs x ks) :
    sumOn ks (fun k => selected (decide (x = k)) w * f k) = w * f x := by
  induction ks with
  | nil => exact False.elim hx
  | cons k ks ih =>
    cases (inferInstance : Decidable (x = k)) with
    | isTrue he =>
      have hn : ¬ occurs x ks := fun ht =>
        hd.1 (Eq.mp (congrArg (fun y : X => occurs y ks) he) ht)
      change selected (decide (x = k)) w * f k +
        sumOn ks (fun y => selected (decide (x = y)) w * f y) = w * f x
      exact (repairAddCongr
        (mulCongr (selectEq x k w he) (congrArg f he.symm))
        (missingContribution x w ks f hn)).trans (Nat.add_zero _)
    | isFalse he =>
      have ht : occurs x ks := by
        cases hx with
        | inl h => exact False.elim (he h)
        | inr h => exact h
      change selected (decide (x = k)) w * f k +
        sumOn ks (fun y => selected (decide (x = y)) w * f y) = w * f x
      exact (repairAddCongr
        ((congrArg (fun n : Nat => n * f k) (selectNe x k w he)).trans (Nat.zero_mul _))
        (ih hd.2 ht)).trans (Nat.zero_add _)

/-- A02: exact accounting for every natural test function on an
    explicitly complete distinct support. No assumed count summary. -/
theorem aggregateWeighted {X : Type u} [DecidableEq X] (rs : List (X × Nat))
    (ks : List X) (f : X → Nat) (hd : distinct ks) (hc : covers ks rs) :
    sumOn ks (fun x => atomCount rs x * f x) = weightedSum rs f := by
  induction rs with
  | nil =>
    have he := sumOnCongr ks (fun x => atomCount ([] : List (X × Nat)) x * f x)
      (fun _ => 0) (fun x _ => Nat.zero_mul (f x))
    exact he.trans (sumOnZero ks)
  | cons r rs ih =>
    have hh : occurs r.1 ks := hc r.1 (Or.inl rfl)
    have ht : covers ks rs := fun x hx => hc x (Or.inr hx)
    calc
      _ = sumOn ks (fun x =>
          selected (decide (r.1 = x)) r.2 * f x + atomCount rs x * f x) :=
        sumOnCongr ks _ _ (fun x _ => addMul _ _ _)
      _ = sumOn ks (fun x => selected (decide (r.1 = x)) r.2 * f x) +
          sumOn ks (fun x => atomCount rs x * f x) :=
        sumOnAdd ks _ _
      _ = _ := repairAddCongr (singleContribution r.1 r.2 ks f hd hh) (ih ht)

theorem aggregateMass {X : Type u} [DecidableEq X] (rs : List (X × Nat))
    (ks : List X) (hd : distinct ks) (hc : covers ks rs) :
    sumOn ks (atomCount rs) = totalMass rs := by
  calc
    _ = sumOn ks (fun x => atomCount rs x * 1) :=
      sumOnCongr ks _ _ (fun x _ => (Nat.mul_one _).symm)
    _ = weightedSum rs (fun _ => 1) := aggregateWeighted rs ks _ hd hc
    _ = _ := (weightedSumConst rs 1).trans (Nat.mul_one _)

theorem aggregateEvent {X : Type u} [DecidableEq X] (rs : List (X × Nat))
    (ks : List X) (E : X → Bool) (hd : distinct ks) (hc : covers ks rs) :
    sumOn ks (fun x => selected (E x) (atomCount rs x)) = eventCount rs E := by
  calc
    _ = sumOn ks (fun x => atomCount rs x * selected (E x) 1) :=
      sumOnCongr ks _ _ (fun x _ => by
        cases E x with
        | false => rfl
        | true => exact (Nat.mul_one _).symm)
    _ = weightedSum rs (fun x => selected (E x) 1) :=
      aggregateWeighted rs ks _ hd hc
    _ = _ := weightedSumIndicator rs E

def commonDen {X : Type u} (L K : Law X) : Nat :=
  totalMass L.atoms * totalMass K.atoms

theorem commonDenPositive {X : Type u} (L K : Law X) : 0 < commonDen L K :=
  Nat.mul_pos L.positive K.positive

def commonCount {X : Type u} [DecidableEq X] (L K : Law X) (x : X) : Nat :=
  atomCount L.atoms x * totalMass K.atoms

theorem commonCountMass {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (hd : distinct ks) (hc : covers ks L.atoms) :
    sumOn ks (commonCount L K) = commonDen L K :=
  (sumOnMulRight ks (atomCount L.atoms) (totalMass K.atoms)).trans
    (congrArg (fun n : Nat => n * totalMass K.atoms) (aggregateMass L.atoms ks hd hc))

theorem commonCountWeighted {X : Type u} [DecidableEq X] (L K : Law X)
    (ks : List X) (f : X → Nat) (hd : distinct ks) (hc : covers ks L.atoms) :
    sumOn ks (fun x => commonCount L K x * f x) =
      weightedSum L.atoms f * totalMass K.atoms := by
  calc
    _ = sumOn ks (fun x => (atomCount L.atoms x * f x) * totalMass K.atoms) :=
      sumOnCongr ks _ _ (fun x _ => mulRightSwap _ _ _)
    _ = sumOn ks (fun x => atomCount L.atoms x * f x) * totalMass K.atoms :=
      sumOnMulRight ks _ _
    _ = _ := congrArg (fun n : Nat => n * totalMass K.atoms) (aggregateWeighted L.atoms ks f hd hc)

theorem commonCountEvent {X : Type u} [DecidableEq X] (L K : Law X)
    (ks : List X) (E : X → Bool) (hd : distinct ks) (hc : covers ks L.atoms) :
    sumOn ks (fun x => selected (E x) (commonCount L K x)) =
      eventCount L.atoms E * totalMass K.atoms := by
  calc
    _ = sumOn ks (fun x => selected (E x) (atomCount L.atoms x) * totalMass K.atoms) :=
      sumOnCongr ks _ _ (fun x _ => by
        cases E x with
        | false => exact (Nat.zero_mul _).symm
        | true => rfl)
    _ = sumOn ks (fun x => selected (E x) (atomCount L.atoms x)) * totalMass K.atoms :=
      sumOnMulRight ks _ _
    _ = _ := congrArg (fun n : Nat => n * totalMass K.atoms) (aggregateEvent L.atoms ks E hd hc)

theorem commonSupportMasses {X : Type u} [DecidableEq X] (L K : Law X) :
    sumOn (commonSupport L K) (commonCount L K) = commonDen L K ∧
    sumOn (commonSupport L K) (commonCount K L) = commonDen L K :=
  ⟨commonCountMass L K _ (commonSupportDistinct L K) (commonSupportCoversLeft L K),
    (commonCountMass K L _ (commonSupportDistinct L K) (commonSupportCoversRight L K)).trans
      (Nat.mul_comm _ _)⟩

end FFBBP.FiniteSupport
