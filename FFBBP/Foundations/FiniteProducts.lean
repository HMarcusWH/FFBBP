import FFBBP.Foundations.FiniteArithmetic

namespace FFBBP.FiniteLaw

universe u v

open Arithmetic

/-- Exact mass and event sums on concatenated weighted lists. -/
theorem totalMassAppend {X : Type u} (xs ys : List (X × Nat)) :
    totalMass (xs ++ ys) = totalMass xs + totalMass ys := by
  induction xs with
  | nil => exact (Nat.zero_add (totalMass ys)).symm
  | cons r rs ih =>
    change r.2 + totalMass (rs ++ ys) = (r.2 + totalMass rs) + totalMass ys
    exact (congrArg (fun n : Nat => r.2 + n) ih).trans
      (Nat.add_assoc _ _ _).symm

theorem eventCountAppend {X : Type u} (xs ys : List (X × Nat)) (E : X → Bool) :
    eventCount (xs ++ ys) E = eventCount xs E + eventCount ys E := by
  induction xs with
  | nil => exact (Nat.zero_add (eventCount ys E)).symm
  | cons r rs ih =>
    change selected (E r.1) r.2 + eventCount (rs ++ ys) E =
      (selected (E r.1) r.2 + eventCount rs E) + eventCount ys E
    exact (congrArg (fun n : Nat => selected (E r.1) r.2 + n) ih).trans
      (Nat.add_assoc _ _ _).symm

/-- Event evaluation respects pointwise equality, without funext. -/
theorem eventCountCongr {X : Type u} (xs : List (X × Nat)) (A B : X → Bool)
    (h : ∀ x, A x = B x) : eventCount xs A = eventCount xs B := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    change selected (A r.1) r.2 + eventCount rs A =
      selected (B r.1) r.2 + eventCount rs B
    exact repairAddCongr (congrArg (fun b : Bool => selected b r.2) (h r.1)) ih

theorem probabilityCongr {X : Type u} (L : Law X) (A B : X → Bool)
    (h : ∀ x, A x = B x) : RatioEq (probability L A) (probability L B) :=
  congrArg (fun n : Nat => n * totalMass L.atoms) (eventCountCongr _ _ _ h)

theorem ratioMulOneRight (a : Ratio) : RatioEq (ratioMul a oneRatio) a := by
  change (a.num * 1) * a.den = a.num * (a.den * 1)
  exact mulCongr (Nat.mul_one _) (Nat.mul_one _).symm

theorem ratioMulOneLeft (a : Ratio) : RatioEq (ratioMul oneRatio a) a := by
  change (1 * a.num) * a.den = a.num * (1 * a.den)
  exact mulCongr (Nat.one_mul _) (Nat.one_mul _).symm

/-- Independent product construction: every ordered atom pair has
    the product of the input weights, with multiplicities preserved. -/
def rowAtoms {X : Type u} {Y : Type v} (x : X) (w : Nat) :
    List (Y × Nat) → List ((X × Y) × Nat)
  | [] => []
  | r :: rs => ((x, r.1), w * r.2) :: rowAtoms x w rs

def productAtoms {X : Type u} {Y : Type v} :
    List (X × Nat) → List (Y × Nat) → List ((X × Y) × Nat)
  | [], _ => []
  | r :: rs, ys => rowAtoms r.1 r.2 ys ++ productAtoms rs ys

theorem rowMass {X : Type u} {Y : Type v} (x : X) (w : Nat) (ys : List (Y × Nat)) :
    totalMass (rowAtoms x w ys) = w * totalMass ys := by
  induction ys with
  | nil => rfl
  | cons r rs ih =>
    change w * r.2 + totalMass (rowAtoms x w rs) = w * (r.2 + totalMass rs)
    exact (repairAddCongr rfl ih).trans (repairMulAdd _ _ _).symm

theorem productMass {X : Type u} {Y : Type v} (xs : List (X × Nat)) (ys : List (Y × Nat)) :
    totalMass (productAtoms xs ys) = totalMass xs * totalMass ys := by
  induction xs with
  | nil => exact (Nat.zero_mul (totalMass ys)).symm
  | cons r rs ih =>
    change totalMass (rowAtoms r.1 r.2 ys ++ productAtoms rs ys) =
      (r.2 + totalMass rs) * totalMass ys
    calc
      _ = totalMass (rowAtoms r.1 r.2 ys) + totalMass (productAtoms rs ys) :=
        totalMassAppend _ _
      _ = r.2 * totalMass ys + totalMass rs * totalMass ys :=
        repairAddCongr (rowMass _ _ _) ih
      _ = _ := (addMul _ _ _).symm

def product {X : Type u} {Y : Type v} (L : Law X) (K : Law Y) : Law (X × Y) :=
  ⟨productAtoms L.atoms K.atoms,
    Eq.mp (congrArg (fun n : Nat => 0 < n) (productMass L.atoms K.atoms).symm)
      (Nat.mul_pos L.positive K.positive)⟩

private theorem selectedProduct (a b : Bool) (w v : Nat) :
    selected (a && b) (w * v) = selected a w * selected b v := by
  cases a with
  | false =>
    cases b with
    | false => rfl
    | true => exact (Nat.zero_mul v).symm
  | true =>
    cases b <;> rfl

theorem rowRectCount {X : Type u} {Y : Type v} (x : X) (w : Nat)
    (ys : List (Y × Nat)) (A : X → Bool) (B : Y → Bool) :
    eventCount (rowAtoms x w ys) (fun z => A z.1 && B z.2) =
      selected (A x) w * eventCount ys B := by
  induction ys with
  | nil => rfl
  | cons r rs ih =>
    change selected (A x && B r.1) (w * r.2) +
      eventCount (rowAtoms x w rs) (fun z => A z.1 && B z.2) =
      selected (A x) w * (selected (B r.1) r.2 + eventCount rs B)
    exact (repairAddCongr (selectedProduct _ _ _ _) ih).trans (repairMulAdd _ _ _).symm

theorem productRectCount {X : Type u} {Y : Type v} (xs : List (X × Nat))
    (ys : List (Y × Nat)) (A : X → Bool) (B : Y → Bool) :
    eventCount (productAtoms xs ys) (fun z => A z.1 && B z.2) =
      eventCount xs A * eventCount ys B := by
  induction xs with
  | nil => exact (Nat.zero_mul (eventCount ys B)).symm
  | cons r rs ih =>
    calc
      _ = eventCount (rowAtoms r.1 r.2 ys) (fun z => A z.1 && B z.2) +
          eventCount (productAtoms rs ys) (fun z => A z.1 && B z.2) :=
        eventCountAppend _ _ _
      _ = selected (A r.1) r.2 * eventCount ys B + eventCount rs A * eventCount ys B :=
        repairAddCongr (rowRectCount _ _ _ _ _) ih
      _ = _ := (addMul _ _ _).symm

/-- B10B.01: independence on every Boolean rectangular event. -/
theorem productRectProbability {X : Type u} {Y : Type v} (L : Law X) (K : Law Y)
    (A : X → Bool) (B : Y → Bool) :
    RatioEq (probability (product L K) (fun z => A z.1 && B z.2))
      (ratioMul (probability L A) (probability K B)) := by
  change eventCount (productAtoms L.atoms K.atoms) (fun z => A z.1 && B z.2) *
      (totalMass L.atoms * totalMass K.atoms) =
    (eventCount L.atoms A * eventCount K.atoms B) *
      totalMass (productAtoms L.atoms K.atoms)
  exact mulCongr (productRectCount _ _ _ _) (productMass _ _).symm

theorem productMarginalLeft {X : Type u} {Y : Type v} (L : Law X) (K : Law Y) :
    LawAgree (pushforward (product L K) Prod.fst) L := by
  intro A
  have h := probabilityCongr (product L K) (fun z => A z.1)
    (fun z => A z.1 && true) (fun z => by cases A z.1 <;> rfl)
  have hrect := productRectProbability L K A (fun _ => true)
  have hone := ratioMulCongr (ratioEqRefl (probability L A))
    (probabilityNormalization K).1
  exact ratioEqTrans (pushforwardProbability (product L K) Prod.fst A)
    (ratioEqTrans h (ratioEqTrans hrect (ratioEqTrans hone (ratioMulOneRight _))))

theorem productMarginalRight {X : Type u} {Y : Type v} (L : Law X) (K : Law Y) :
    LawAgree (pushforward (product L K) Prod.snd) K := by
  intro B
  have h := probabilityCongr (product L K) (fun z => B z.2)
    (fun z => true && B z.2) (fun z => by cases B z.2 <;> rfl)
  have hrect := productRectProbability L K (fun _ => true) B
  have hone := ratioMulCongr (probabilityNormalization L).1
    (ratioEqRefl (probability K B))
  exact ratioEqTrans (pushforwardProbability (product L K) Prod.snd B)
    (ratioEqTrans h (ratioEqTrans hrect (ratioEqTrans hone (ratioMulOneLeft _))))

end FFBBP.FiniteLaw
