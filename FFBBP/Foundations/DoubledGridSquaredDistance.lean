import FFBBP.Foundations.FiniteSquaredDistance
import FFBBP.Foundations.FiniteMidpointSharpness
import FFBBP.Foundations.BernoulliVariation

namespace FFBBP.DoubledGridSquaredDistance

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteMidpointSharpness

/-- Arithmetic correspondence between the two coordinate conventions. -/
theorem doubledGapSquare (a b : Nat) :
    FiniteProbability.square (FiniteProbability.gap (2*a) (2*b)) =
      FiniteProbability.square (FiniteProbability.gap a b) * 4 := by
  have h : FiniteProbability.gap (2*a) (2*b) =
      FiniteProbability.gap a b * 2 := by
    rw [Nat.mul_comm 2 a, Nat.mul_comm 2 b]
    exact BernoulliVariation.gapScaleRight a b 2
  rw [h]
  change (FiniteProbability.gap a b * 2) *
      (FiniteProbability.gap a b * 2) =
    (FiniteProbability.gap a b * FiniteProbability.gap a b) * 4
  exact mulFour _ _ _ _

theorem doubledThreshold (a b : Nat) :
    RatioEq
      ⟨FiniteProbability.square (FiniteProbability.gap (2*a) (2*b)),4,
        Nat.zero_lt_succ 3⟩
      ⟨FiniteProbability.square (FiniteProbability.gap a b),1,
        Nat.zero_lt_succ 0⟩ := by
  change FiniteProbability.square (FiniteProbability.gap (2*a) (2*b)) * 1 =
    FiniteProbability.square (FiniteProbability.gap a b) * 4
  exact (Nat.mul_one _).trans (doubledGapSquare a b)

/-- Divide both sides of an integer-to-rational inequality by four. -/
theorem quarterLowerTransport (n : Nat) (r : Ratio)
    (h : RatioLE ⟨n,1,Nat.zero_lt_succ 0⟩ r) :
    RatioLE ⟨n,4,Nat.zero_lt_succ 3⟩ (ratioMul r quarter) := by
  change n * (r.den * 4) ≤ (r.num * 1) * 4
  change n * r.den ≤ r.num * 1 at h
  calc
    _ = (n * r.den) * 4 := (repairMulAssoc _ _ _).symm
    _ ≤ _ := repairMulLeRight h 4

/-- The existing finite squared-distance bound in the doubled-grid
    coordinate convention, with the original factor of one quarter.
    The same explicitly shared positive finite law is used throughout. -/
theorem doubledGridLowerBound (L : Law Nat) (a b : Nat) :
    RatioLE ⟨FiniteProbability.square (FiniteProbability.gap a b),4,
      Nat.zero_lt_succ 3⟩ (scaledSquaredExpectation L (2*a)) ∨
    RatioLE ⟨FiniteProbability.square (FiniteProbability.gap a b),4,
      Nat.zero_lt_succ 3⟩ (scaledSquaredExpectation L (2*b)) := by
  cases FiniteSquaredDistance.normalizedSquaredDistanceLowerBound L (2*a) (2*b) with
  | inl ha =>
    have h : RatioLE
        ⟨FiniteProbability.square (FiniteProbability.gap a b),1,
          Nat.zero_lt_succ 0⟩
        (expectation L (fun x => doubledSquaredDistance x (2*a))) :=
      (ratioLeCongr (doubledThreshold a b)
        (ratioEqRefl (expectation L (fun x => doubledSquaredDistance x (2*a))))).mp ha
    exact Or.inl (quarterLowerTransport _ _ h)
  | inr hb =>
    have h : RatioLE
        ⟨FiniteProbability.square (FiniteProbability.gap a b),1,
          Nat.zero_lt_succ 0⟩
        (expectation L (fun x => doubledSquaredDistance x (2*b))) :=
      (ratioLeCongr (doubledThreshold a b)
        (ratioEqRefl (expectation L (fun x => doubledSquaredDistance x (2*b))))).mp hb
    exact Or.inr (quarterLowerTransport _ _ h)

/-- Joint textbook statement: the lower bound for any declared finite
    law and the equality at the constant midpoint have the same scale.
    This is not a real-valued or measure-theoretic result. -/
theorem doubledGridSharpness (L : Law Nat) (a b : Nat) :
    (RatioLE ⟨FiniteProbability.square (FiniteProbability.gap a b),4,
      Nat.zero_lt_succ 3⟩ (scaledSquaredExpectation L (2*a)) ∨
     RatioLE ⟨FiniteProbability.square (FiniteProbability.gap a b),4,
      Nat.zero_lt_succ 3⟩ (scaledSquaredExpectation L (2*b))) ∧
    RatioEq (scaledSquaredExpectation (midpointLaw L a b) (2*a))
      ⟨FiniteProbability.square (FiniteProbability.gap a b),4,
        Nat.zero_lt_succ 3⟩ ∧
    RatioEq (scaledSquaredExpectation (midpointLaw L a b) (2*b))
      ⟨FiniteProbability.square (FiniteProbability.gap a b),4,
        Nat.zero_lt_succ 3⟩ :=
  ⟨doubledGridLowerBound L a b, normalizedMidpointSharpness L a b⟩

end FFBBP.DoubledGridSquaredDistance
