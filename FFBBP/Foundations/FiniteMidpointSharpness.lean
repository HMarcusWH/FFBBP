import FFBBP.Foundations.FiniteMoments
import FFBBP.Foundations.FiniteProbability

namespace FFBBP.FiniteMidpointSharpness

open FiniteLaw

universe u

/-- The constant midpoint on the doubled nonnegative integer grid.
    All source weights, including zero and repeated rows, are retained. -/
def midpointLaw {X : Type u} (L : Law X) (a b : Nat) : Law Nat :=
  pushforward L (fun _ => a + b)

def doubledSquaredDistance (x t : Nat) : Nat :=
  FiniteProbability.square (FiniteProbability.gap x t)

def quarter : Ratio := ⟨1,4,Nat.zero_lt_succ 3⟩

/-- Divide the expected squared doubled-coordinate distance by four.
    This is exact rational arithmetic, not a real-valued extension. -/
def scaledSquaredExpectation (L : Law Nat) (t : Nat) : Ratio :=
  ratioMul (expectation L (fun x => doubledSquaredDistance x t)) quarter

theorem constantMidpointNumerators {X : Type u} (L : Law X) (a b : Nat) :
    RatioEq (expectation L (fun _ => doubledSquaredDistance (a+b) (2*a)))
      ⟨FiniteProbability.square (FiniteProbability.gap a b),1,Nat.zero_lt_succ 0⟩ ∧
    RatioEq (expectation L (fun _ => doubledSquaredDistance (a+b) (2*b)))
      ⟨FiniteProbability.square (FiniteProbability.gap a b),1,Nat.zero_lt_succ 0⟩ := by
  have h := FiniteProbability.m10_midpointSharpness a b
  constructor
  · exact ratioEqTrans (expectationConst L (doubledSquaredDistance (a+b) (2*a)))
      (congrArg (fun n : Nat => n * 1) h.2.2.1)
  · exact ratioEqTrans (expectationConst L (doubledSquaredDistance (a+b) (2*b)))
      (congrArg (fun n : Nat => n * 1) h.2.2.2)

/-- The actual finite pushforward law has the stated normalized
    expected doubled-coordinate squared distance to each endpoint. -/
theorem midpointExpectedNumerators {X : Type u} (L : Law X) (a b : Nat) :
    RatioEq (expectation (midpointLaw L a b)
      (fun x => doubledSquaredDistance x (2*a)))
      ⟨FiniteProbability.square (FiniteProbability.gap a b),1,Nat.zero_lt_succ 0⟩ ∧
    RatioEq (expectation (midpointLaw L a b)
      (fun x => doubledSquaredDistance x (2*b)))
      ⟨FiniteProbability.square (FiniteProbability.gap a b),1,Nat.zero_lt_succ 0⟩ :=
  ⟨ratioEqTrans (expectationPushforward L (fun _ => a+b)
      (fun x => doubledSquaredDistance x (2*a)))
      (constantMidpointNumerators L a b).1,
    ratioEqTrans (expectationPushforward L (fun _ => a+b)
      (fun x => doubledSquaredDistance x (2*b)))
      (constantMidpointNumerators L a b).2⟩

theorem quarterInteger (n : Nat) :
    RatioEq (ratioMul ⟨n,1,Nat.zero_lt_succ 0⟩ quarter)
      ⟨n,4,Nat.zero_lt_succ 3⟩ := by
  change (n * 1) * 4 = n * (1 * 4)
  exact congrArg (fun k : Nat => k * 4) (Nat.mul_one n)

/-- M10.01 normalized finite expectation correspondence: on the
    declared doubled grid the constant midpoint has squared loss
    (a-b)^2/4 at either endpoint. The arbitrary real-valued statement
    and a normalized lower-bound theorem for nonconstant laws are
    separate obligations. -/
theorem normalizedMidpointSharpness {X : Type u} (L : Law X) (a b : Nat) :
    RatioEq (scaledSquaredExpectation (midpointLaw L a b) (2*a))
      ⟨FiniteProbability.square (FiniteProbability.gap a b),4,Nat.zero_lt_succ 3⟩ ∧
    RatioEq (scaledSquaredExpectation (midpointLaw L a b) (2*b))
      ⟨FiniteProbability.square (FiniteProbability.gap a b),4,Nat.zero_lt_succ 3⟩ :=
  ⟨ratioEqTrans
      (ratioMulCongr (midpointExpectedNumerators L a b).1 (ratioEqRefl quarter))
      (quarterInteger _),
    ratioEqTrans
      (ratioMulCongr (midpointExpectedNumerators L a b).2 (ratioEqRefl quarter))
      (quarterInteger _)⟩

theorem midpointEqualSquaredExpectations {X : Type u} (L : Law X) (a b : Nat) :
    RatioEq (scaledSquaredExpectation (midpointLaw L a b) (2*a))
      (scaledSquaredExpectation (midpointLaw L a b) (2*b)) :=
  ratioEqTrans (normalizedMidpointSharpness L a b).1
    (ratioEqSymm (normalizedMidpointSharpness L a b).2)

end FFBBP.FiniteMidpointSharpness
