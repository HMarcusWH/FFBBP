import FFBBP.Foundations.FixedBivariateExamples

namespace FFBBP.FixedSignedCovarianceExamples

open FiniteLaw
open FixedBivariateExamples

/-- Only the four original, accepted textbook fixtures. This is not a
    general signed-rational or covariance API. -/
inductive Fixture where
  | equalBits
  | oppositeBits
  | allocationA
  | allocationB

def fixtureLaw : Fixture → Law (Nat × Nat)
  | .equalBits => equalLaw
  | .oppositeBits => oppositeLaw
  | .allocationA => allocationLawA
  | .allocationB => allocationLawB

/-- A natural coordinate k means k/scale in the original example. -/
def coordinateScale : Fixture → Nat
  | .equalBits => 1
  | .oppositeBits => 1
  | .allocationA => 2
  | .allocationB => 2

def doubledMultiplier : Fixture → Nat
  | .equalBits => 2
  | .oppositeBits => 2
  | .allocationA => 1
  | .allocationB => 1

theorem coordinateScalePositive (f : Fixture) : 0 < coordinateScale f := by
  cases f <;> decide

theorem doubledScaleIdentity (f : Fixture) :
    doubledMultiplier f * coordinateScale f = 2 := by
  cases f <;> rfl

theorem fixtureMass (f : Fixture) : totalMass (fixtureLaw f).atoms = 2 := by
  cases f <;> rfl

def meanX (f : Fixture) : Ratio :=
  coordinateMean (pushforward (fixtureLaw f) Prod.fst)
    (coordinateScale f) (coordinateScalePositive f)

def meanY (f : Fixture) : Ratio :=
  coordinateMean (pushforward (fixtureLaw f) Prod.snd)
    (coordinateScale f) (coordinateScalePositive f)

theorem commonMeans (f : Fixture) :
    RatioEq (meanX f) half ∧ RatioEq (meanY f) half := by
  cases f <;> exact ⟨rfl,rfl⟩

/-- E[UV] with both coordinate scales included. All raw products are
    nonnegative; only subtraction of normalized moments is signed. -/
def productMoment (f : Fixture) : Ratio :=
  ratioMul (expectation (fixtureLaw f) (fun x => x.1 * x.2))
    ⟨1, coordinateScale f * coordinateScale f,
      Nat.mul_pos (coordinateScalePositive f) (coordinateScalePositive f)⟩

def meanProduct (f : Fixture) : Ratio := ratioMul (meanX f) (meanY f)

theorem binaryProductMoments :
    RatioEq (productMoment .equalBits) half ∧
    RatioEq (productMoment .oppositeBits) zeroRatio :=
  ⟨rfl,rfl⟩

theorem allocationProductMoments :
    RatioEq (productMoment .allocationA) quarter ∧
    RatioEq (productMoment .allocationB) zeroRatio :=
  ⟨rfl,rfl⟩

theorem meanProductQuarter (f : Fixture) : RatioEq (meanProduct f) quarter := by
  cases f <;> rfl

/-- A signed numerator and positive natural denominator representing
    E[UV] - E[U]E[V] for these four fixed fixtures. No Nat subtraction. -/
def momentNumerator (f : Fixture) : Int :=
  Int.ofNat ((productMoment f).num * (meanProduct f).den) -
    Int.ofNat ((meanProduct f).num * (productMoment f).den)

def momentDenominator (f : Fixture) : Nat :=
  (productMoment f).den * (meanProduct f).den

theorem momentDenominatorPositive (f : Fixture) : 0 < momentDenominator f :=
  Nat.mul_pos (productMoment f).positive (meanProduct f).positive

/-- Since both actual means are one-half, the integer below is twice
    the deviation of the coordinate from its mean. -/
def centeredLabel (f : Fixture) (k : Nat) : Int :=
  Int.ofNat (doubledMultiplier f * k) - 1

def centeredNumerator (f : Fixture) : Int :=
  ((fixtureLaw f).atoms.map (fun r =>
    Int.ofNat r.2 * (centeredLabel f r.1.1 * centeredLabel f r.1.2))).sum

/-- Each row's product represents a centered product scaled by four.
    Divide the weighted sum by total mass and that factor of four. -/
def centeredDenominator (f : Fixture) : Nat :=
  totalMass (fixtureLaw f).atoms * (2 * 2)

theorem centeredDenominatorPositive (f : Fixture) : 0 < centeredDenominator f :=
  Nat.mul_pos (fixtureLaw f).positive (by decide)

theorem centeredDenominatorEight (f : Fixture) : centeredDenominator f = 8 := by
  cases f <;> rfl

theorem binaryCenteredNumerators :
    centeredNumerator .equalBits = 2 ∧ centeredNumerator .oppositeBits = -2 := by
  decide

theorem allocationCenteredNumerators :
    centeredNumerator .allocationA = 0 ∧ centeredNumerator .allocationB = -2 := by
  decide

/-- Exact signed cross-multiplication of the two independently defined
    finite calculations. This is a case review, not a general theorem
    over arbitrary distributions. Both denominators are positive. -/
theorem centeredMomentAgreement (f : Fixture) :
    centeredNumerator f * Int.ofNat (momentDenominator f) =
      momentNumerator f * Int.ofNat (centeredDenominator f) := by
  cases f <;> decide

/-- Normalized signed values +1/4 and -1/4. The sign is in Int. -/
theorem binaryCovarianceValues :
    centeredNumerator .equalBits * 4 = Int.ofNat (centeredDenominator .equalBits) ∧
    centeredNumerator .oppositeBits * 4 =
      -Int.ofNat (centeredDenominator .oppositeBits) := by
  decide

/-- Normalized signed values 0 and -1/4. -/
theorem allocationCovarianceValues :
    centeredNumerator .allocationA = 0 ∧
    centeredNumerator .allocationB * 4 =
      -Int.ofNat (centeredDenominator .allocationB) := by
  decide

theorem binaryMomentCovarianceValues :
    momentNumerator .equalBits * 4 = Int.ofNat (momentDenominator .equalBits) ∧
    momentNumerator .oppositeBits * 4 =
      -Int.ofNat (momentDenominator .oppositeBits) := by
  decide

theorem allocationMomentCovarianceValues :
    momentNumerator .allocationA = 0 ∧
    momentNumerator .allocationB * 4 =
      -Int.ofNat (momentDenominator .allocationB) := by
  decide

theorem covarianceSigns :
    0 < centeredNumerator .equalBits ∧ centeredNumerator .oppositeBits < 0 ∧
    centeredNumerator .allocationA = 0 ∧ centeredNumerator .allocationB < 0 := by
  decide

end FFBBP.FixedSignedCovarianceExamples
