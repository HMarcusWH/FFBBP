import FFBBP.Foundations.FiniteEventBounds
import FFBBP.Foundations.FiniteMoments

namespace FFBBP.FiniteConfidenceDiameter

open FiniteLaw FiniteLaw.Arithmetic
universe u

/-- Boolean membership on natural coordinates used by the coverage events. -/
def includes (a : Nat) : List Nat → Bool
  | [] => false
  | b :: rest => if a = b then true else includes a rest

theorem includesIffMember (a : Nat) (values : List Nat) :
    includes a values = true ↔ a ∈ values := by
  induction values with
  | nil =>
    constructor
    · intro h; cases h
    · intro h; cases h
  | cons b rest ih =>
    change (if a = b then true else includes a rest) = true ↔ a ∈ b :: rest
    split
    next h =>
      cases h
      exact ⟨fun _ => List.Mem.head _, fun _ => rfl⟩
    next h =>
      constructor
      · exact fun yes => List.Mem.tail _ (ih.mp yes)
      · intro member
        cases member with
        | head => exact False.elim (h rfl)
        | tail _ inRest => exact ih.mpr inRest

private def maxValue (f : Nat → Nat) : List Nat → Nat
  | [] => 0
  | x :: xs => max (f x) (maxValue f xs)

private theorem maxBounds (a b : Nat) : a ≤ max a b ∧ b ≤ max a b := by
  rw [Nat.max_def]
  split
  next h => exact ⟨h, Nat.le_refl _⟩
  next h => exact ⟨Nat.le_refl _, Nat.le_of_not_le h⟩

private theorem memberLeMax (f : Nat → Nat) {values : List Nat} {x : Nat}
    (member : x ∈ values) : f x ≤ maxValue f values := by
  induction member with
  | head xs => exact (maxBounds _ _).1
  | tail y _ ih => exact Nat.le_trans ih (maxBounds _ _).2

/-- Maximum ordered-pair difference of a finite set of natural coordinates.
    Repeated entries do not change its value. The empty diameter is zero. -/
def diameter (values : List Nat) : Nat :=
  maxValue (fun b => maxValue (fun a => b - a) values) values

theorem separationLeDiameter {values : List Nat} {a b : Nat}
    (ha : a ∈ values) (hb : b ∈ values) : b - a ≤ diameter values :=
  Nat.le_trans (memberLeMax (fun n => b - n) ha)
    (memberLeMax (fun n => maxValue (fun m => n - m) values) hb)

private theorem coveringMass {X : Type u} (atoms : List (X × Nat)) (A B T : X → Bool)
    (cover : ∀ x, A x = true ∨ B x = true ∨ T x = true) :
    totalMass atoms ≤ eventCount atoms A + eventCount atoms B + eventCount atoms T := by
  induction atoms with
  | nil => exact Nat.le_refl 0
  | cons r rs ih =>
    have one : r.2 ≤ selected (A r.1) r.2 + selected (B r.1) r.2 + selected (T r.1) r.2 := by
      rcases cover r.1 with ha | hb | ht
      · rw [ha]
        exact Nat.le_trans (Nat.le_add_right _ _) (Nat.le_add_right _ _)
      · rw [hb]
        exact Nat.le_trans (Nat.le_add_left _ _) (Nat.le_add_right _ _)
      · rw [ht]
        exact Nat.le_add_left _ _
    exact Nat.le_trans (Nat.add_le_add one ih)
      (Nat.le_of_eq (FiniteEventBounds.addThreeRows _ _ _ _ _ _))

/-- The count of outcomes exceeding a threshold times that threshold
    bounds part of the full weighted sum, including zero threshold. -/
private theorem tailMoment {X : Type u} (atoms : List (X × Nat)) (f : X → Nat) (g : Nat) :
    eventCount atoms (fun x => decide (g ≤ f x)) * g ≤ weightedSum atoms f := by
  induction atoms with
  | nil => exact Nat.le_of_eq (Nat.zero_mul _)
  | cons r rs ih =>
    have one : selected (decide (g ≤ f r.1)) r.2 * g ≤ r.2 * f r.1 := by
      cases h : decide (g ≤ f r.1) with
      | false => exact Nat.le_trans (Nat.le_of_eq (Nat.zero_mul _)) (Nat.zero_le _)
      | true => exact repairMulLeLeft (of_decide_eq_true h) _
    exact Nat.le_trans (Nat.le_of_eq (addMul _ _ _)) (Nat.add_le_add one ih)

private theorem cancelRight (a b k : Nat) : a + k ≤ b + k → a ≤ b := by
  induction k with
  | zero => exact fun h => h
  | succ _ ih => exact fun h => ih (Nat.le_of_succ_le_succ h)

/-- Scaling the union bound by an arbitrary positive rational denominator. -/
private theorem remainingMass (d u v t : Nat) (alpha : Ratio)
    (small : 2 * alpha.num ≤ alpha.den) (cover : d ≤ u + v + t)
    (ha : u * alpha.den ≤ alpha.num * d) (hb : v * alpha.den ≤ alpha.num * d) :
    (alpha.den - 2 * alpha.num) * d ≤ t * alpha.den := by
  let n := alpha.den - 2 * alpha.num
  let k := alpha.num * d + alpha.num * d
  have left : n * d + k = d * alpha.den := by
    have budget : k = (2 * alpha.num) * d :=
      (addMul alpha.num alpha.num d).symm.trans
        (congrArg (fun z : Nat => z * d) (Nat.two_mul alpha.num).symm)
    calc
      _ = (n + 2 * alpha.num) * d :=
        (congrArg (fun z : Nat => n * d + z) budget).trans (addMul _ _ _).symm
      _ = alpha.den * d := congrArg (fun z : Nat => z * d)
        ((Nat.add_comm _ _).trans (repairAddSubOfLe small))
      _ = _ := Nat.mul_comm _ _
  have bounds : d * alpha.den ≤ t * alpha.den + k := calc
    _ ≤ (u + v + t) * alpha.den := repairMulLeRight cover _
    _ = (u * alpha.den + v * alpha.den) + t * alpha.den :=
      (addMul _ _ _).trans (congrArg (fun z : Nat => z + t * alpha.den) (addMul _ _ _))
    _ ≤ k + t * alpha.den := Nat.add_le_add_right (Nat.add_le_add ha hb) _
    _ = _ := Nat.add_comm _ _
  exact cancelRight _ _ k (Nat.le_trans (Nat.le_of_eq left) bounds)

/-- M15.02 on a normalized finite law. Both inclusion guarantees are
    measured under the common observation law. The confidence procedure
    returns the full finite set at each outcome. The theorem computes
    its diameter and bounds both the tail probability and its expectation.
    Alpha may have any positive denominator, independently of the law. -/
theorem coverageDiameterBounds {X : Type u} (L : Law X) (C : X → List Nat)
    (a b : Nat) (alpha : Ratio) (small : 2 * alpha.num ≤ alpha.den)
    (hA : RatioLE (probability L (fun x => !(includes a (C x)))) alpha)
    (hB : RatioLE (probability L (fun x => !(includes b (C x)))) alpha) :
    RatioLE ⟨alpha.den - 2 * alpha.num, alpha.den, alpha.positive⟩
      (probability L (fun x => decide (b - a ≤ diameter (C x)))) ∧
    RatioLE ⟨(alpha.den - 2 * alpha.num) * (b - a), alpha.den, alpha.positive⟩
      (expectation L (fun x => diameter (C x))) := by
  let missA := fun x => !(includes a (C x))
  let missB := fun x => !(includes b (C x))
  let tail := fun x => decide (b - a ≤ diameter (C x))
  have cover : ∀ x, missA x = true ∨ missB x = true ∨ tail x = true := by
    intro x
    cases ha : includes a (C x) with
    | false => exact Or.inl (congrArg Bool.not ha)
    | true =>
      cases hb : includes b (C x) with
      | false => exact Or.inr (Or.inl (congrArg Bool.not hb))
      | true => exact Or.inr (Or.inr (decide_eq_true
          (separationLeDiameter ((includesIffMember a _).mp ha) ((includesIffMember b _).mp hb))))
  have h := remainingMass _ _ _ _ alpha small (coveringMass L.atoms missA missB tail cover) hA hB
  refine ⟨h, ?_⟩
  let n := alpha.den - 2 * alpha.num
  let g := b - a
  let d := totalMass L.atoms
  change (n * g) * d ≤ weightedSum L.atoms (fun x => diameter (C x)) * alpha.den
  calc
    _ = (n * d) * g := mulRightSwap _ _ _
    _ ≤ (eventCount L.atoms tail * alpha.den) * g := repairMulLeRight h _
    _ = (eventCount L.atoms tail * g) * alpha.den := mulRightSwap _ _ _
    _ ≤ _ := repairMulLeRight (tailMoment _ _ _) _

end FFBBP.FiniteConfidenceDiameter
