import FFBBP.Foundations.FiniteLaw
import FFBBP.Foundations.FiniteProbability

namespace FFBBP.FiniteTwoWeightNormalization

open FiniteLaw

/-- Two positive textbook weights on a Boolean sample space. -/
def twoWeightLaw (p q : Nat) (hp : 0 < p) : Law Bool :=
  ⟨[(true,p),(false,q)], by
    change 0 < p + q
    exact Nat.lt_of_lt_of_le hp (Nat.le_add_right p q)⟩

theorem twoWeightEventCounts (p q : Nat) (hp : 0 < p) :
    (probability (twoWeightLaw p q hp) (fun b => b)).num = p ∧
    (probability (twoWeightLaw p q hp) (fun b => !b)).num = q :=
  ⟨rfl, Nat.zero_add q⟩

theorem commonWeightRows (p q k : Nat) (hp : 0 < p) (hk : 0 < k) :
    (rescale (twoWeightLaw p q hp) k hk).atoms =
      [(true,p*k),(false,q*k)] :=
  rfl

theorem commonWeightMass (p q k : Nat) (hp : 0 < p) (hk : 0 < k) :
    totalMass (rescale (twoWeightLaw p q hp) k hk).atoms = (p+q)*k := by
  change totalMass (scaleAtoms k (twoWeightLaw p q hp).atoms) = (p+q)*k
  exact scaleMass k (twoWeightLaw p q hp).atoms

/-- This is the existing common positive scaling identity, instantiated
    on the declared elementary two-weight law. -/
theorem commonWeightAgreement (p q k : Nat) (hp : 0 < p) (hk : 0 < k) :
    LawAgree (rescale (twoWeightLaw p q hp) k hk) (twoWeightLaw p q hp) :=
  rescaleAgreement (twoWeightLaw p q hp) k hk

/-- Direct correspondence with the historical M01.02 count equality. -/
theorem commonWeightOddsCounts (p q k : Nat)
    (hp : 0 < p) (hq : 0 < q) (hk : 0 < k) :
    (probability (rescale (twoWeightLaw p q hp) k hk) (fun b => b)).num *
      (probability (twoWeightLaw p q hp) (fun b => !b)).num =
    (probability (twoWeightLaw p q hp) (fun b => b)).num *
      (probability (rescale (twoWeightLaw p q hp) k hk) (fun b => !b)).num := by
  change (p*k) * (0+q) = p * (0+q*k)
  calc
    _ = (p*k)*q := congrArg (fun n : Nat => (p*k)*n) (Nat.zero_add q)
    _ = (q*k)*p := (FiniteProbability.m01_priorOddsCounts p q k hp hq hk).2.2.2.2
    _ = p*(q*k) := Nat.mul_comm _ _
    _ = _ := congrArg (fun n : Nat => p*n) (Nat.zero_add (q*k)).symm

/-- The actual normalized Boolean probabilities satisfy the odds
    cross-product identity with positive denominator-event counts.
    This is only an elementary common-factor correspondence, not a
    general likelihood or conditional-probability theorem. -/
theorem normalizedOddsEquality (p q k : Nat)
    (hp : 0 < p) (hq : 0 < q) (hk : 0 < k) :
    0 < (probability (twoWeightLaw p q hp) (fun b => !b)).num ∧
    0 < (probability (rescale (twoWeightLaw p q hp) k hk) (fun b => !b)).num ∧
    RatioEq
      (ratioMul (probability (rescale (twoWeightLaw p q hp) k hk) (fun b => b))
        (probability (twoWeightLaw p q hp) (fun b => !b)))
      (ratioMul (probability (twoWeightLaw p q hp) (fun b => b))
        (probability (rescale (twoWeightLaw p q hp) k hk) (fun b => !b))) := by
  refine ⟨?_, ?_, ?_⟩
  · change 0 < 0+q
    exact Eq.mp (congrArg (fun n : Nat => 0 < n) (Nat.zero_add q).symm) hq
  · change 0 < 0+q*k
    exact Eq.mp (congrArg (fun n : Nat => 0 < n) (Nat.zero_add (q*k)).symm)
      (Nat.mul_pos hq hk)
  · have h := commonWeightAgreement p q k hp hk
    exact ratioMulCongr (h (fun b => b)) (ratioEqSymm (h (fun b => !b)))

end FFBBP.FiniteTwoWeightNormalization
