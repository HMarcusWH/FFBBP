import FFBBP.Foundations.FiniteMoments

namespace FFBBP.SharedAbsoluteDistance

open FiniteLaw
open FiniteLaw.Arithmetic

universe u

/-- Symmetry of the existing natural-coordinate absolute difference. -/
theorem gapSymmetry (a b : Nat) :
    FiniteProbability.gap a b = FiniteProbability.gap b a :=
  Nat.add_comm (a-b) (b-a)

theorem gapOfOrdered {a b : Nat} (h : a ≤ b) :
    FiniteProbability.gap a b = b-a :=
  (congrArg (fun z : Nat => z + (b-a)) (repairSubZeroOfLe h)).trans
    (Nat.zero_add (b-a))

theorem gapLeftBound (a b : Nat) : a ≤ b + FiniteProbability.gap a b := by
  cases Nat.le_total a b with
  | inl hab => exact Nat.le_trans hab (Nat.le_add_right b _)
  | inr hba =>
    have hg : FiniteProbability.gap a b = a-b :=
      (gapSymmetry a b).trans (gapOfOrdered hba)
    exact Nat.le_of_eq ((repairAddSubOfLe hba).symm.trans
      (congrArg (fun z : Nat => b+z) hg.symm))

theorem cancelAddRight (a b c : Nat) : b+a ≤ c+a → b ≤ c := by
  induction a with
  | zero => intro h; exact h
  | succ a ih =>
    intro h
    exact ih (Nat.le_of_succ_le_succ h)

theorem subBoundFromAdd {a b k : Nat} (h : a ≤ b+k) : a-b ≤ k := by
  cases Nat.le_total a b with
  | inl hab =>
    rw [repairSubZeroOfLe hab]
    exact Nat.zero_le k
  | inr hba =>
    have hs : b+(a-b) = a := repairAddSubOfLe hba
    have hh : b+(a-b) ≤ b+k :=
      Eq.mp (congrArg (fun z : Nat => z ≤ b+k) hs.symm) h
    rw [Nat.add_comm b (a-b), Nat.add_comm b k] at hh
    exact cancelAddRight b (a-b) k hh

theorem gapFromTwoBounds {a b k : Nat}
    (hab : a ≤ b+k) (hba : b ≤ a+k) : FiniteProbability.gap a b ≤ k := by
  cases Nat.le_total a b with
  | inl h =>
    rw [gapOfOrdered h]
    exact subBoundFromAdd hba
  | inr h =>
    rw [gapSymmetry a b, gapOfOrdered h]
    exact subBoundFromAdd hab

theorem gapPathBound (a x b : Nat) :
    a ≤ b + (FiniteProbability.gap a x + FiniteProbability.gap x b) := by
  calc
    a ≤ x + FiniteProbability.gap a x := gapLeftBound a x
    _ ≤ (b + FiniteProbability.gap x b) + FiniteProbability.gap a x :=
      Nat.add_le_add_right (gapLeftBound x b) _
    _ = b + (FiniteProbability.gap x b + FiniteProbability.gap a x) :=
      Nat.add_assoc _ _ _
    _ = b + (FiniteProbability.gap a x + FiniteProbability.gap x b) :=
      congrArg (fun z : Nat => b+z) (Nat.add_comm _ _)

/-- Triangle inequality for three abstract natural coordinates. -/
theorem absoluteTriangle (a x b : Nat) :
    FiniteProbability.gap a b ≤
      FiniteProbability.gap x a + FiniteProbability.gap x b := by
  apply gapFromTwoBounds
  · have h := gapPathBound a x b
    rw [gapSymmetry a x] at h
    exact h
  · have h := gapPathBound b x a
    rw [gapSymmetry b x, Nat.add_comm (FiniteProbability.gap x b)
      (FiniteProbability.gap x a)] at h
    exact h

theorem weightedSumMonotone {X : Type u} (rs : List (X × Nat))
    (f g : X → Nat) (h : ∀ x, f x ≤ g x) :
    weightedSum rs f ≤ weightedSum rs g := by
  induction rs with
  | nil => exact Nat.le_refl 0
  | cons r rs ih =>
    exact Nat.add_le_add (repairMulLeLeft (h r.1) r.2) ih

/-- The triangle inequality summed under one finite list of weights. -/
theorem weightedAbsoluteSumBound {X : Type u} (rs : List (X × Nat))
    (f : X → Nat) (a b : Nat) :
    totalMass rs * FiniteProbability.gap a b ≤
      weightedSum rs (fun x => FiniteProbability.gap (f x) a) +
      weightedSum rs (fun x => FiniteProbability.gap (f x) b) := by
  calc
    _ = weightedSum rs (fun _ => FiniteProbability.gap a b) :=
      (weightedSumConst rs _).symm
    _ ≤ weightedSum rs (fun x =>
          FiniteProbability.gap (f x) a + FiniteProbability.gap (f x) b) :=
      weightedSumMonotone rs _ _ (fun x => absoluteTriangle a (f x) b)
    _ = _ := weightedSumAdd rs _ _

theorem halfBoundFromSum (r s c : Nat) (h : c ≤ r+s) :
    c ≤ r*2 ∨ c ≤ s*2 := by
  cases Nat.le_total r s with
  | inl hrs =>
    apply Or.inr
    rw [Nat.mul_comm s 2, Nat.two_mul]
    exact Nat.le_trans h (Nat.add_le_add_right hrs s)
  | inr hsr =>
    apply Or.inl
    rw [Nat.mul_comm r 2, Nat.two_mul]
    exact Nat.le_trans h (Nat.add_le_add_left hsr r)

/-- G68, finite natural-coordinate form: for a single positive finite
    law and an abstract scalar function, one expected absolute distance
    is at least half the endpoint distance. No inference construction
    or real-valued expectation is introduced. -/
theorem sharedAbsoluteDistanceLowerBound {X : Type u} (L : Law X)
    (f : X → Nat) (a b : Nat) :
    RatioLE ⟨FiniteProbability.gap a b,2,Nat.zero_lt_succ 1⟩
      (expectation L (fun x => FiniteProbability.gap (f x) a)) ∨
    RatioLE ⟨FiniteProbability.gap a b,2,Nat.zero_lt_succ 1⟩
      (expectation L (fun x => FiniteProbability.gap (f x) b)) := by
  have h := weightedAbsoluteSumBound L.atoms f a b
  rw [Nat.mul_comm (totalMass L.atoms) (FiniteProbability.gap a b)] at h
  exact halfBoundFromSum _ _ _ h

end FFBBP.SharedAbsoluteDistance
