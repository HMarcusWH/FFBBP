import FFBBP.Foundations.FixedMetricConditioningExamples
import FFBBP.Foundations.FiniteMoments

namespace FFBBP.FixedBivariateExamples

open FiniteLaw
open FiniteVariation
open VariationProperties

/-- Original two-row binary examples, each row with unit weight. -/
def equalLaw : Law (Nat × Nat) := ⟨[((0,0),1),((1,1),1)], by decide⟩
def oppositeLaw : Law (Nat × Nat) := ⟨[((0,1),1),((1,0),1)], by decide⟩

def equalityEvent (x : Nat × Nat) : Bool := x.1 == x.2

def half : Ratio := ⟨1,2,Nat.zero_lt_succ 1⟩
def quarter : Ratio := ⟨1,4,Nat.zero_lt_succ 3⟩

theorem binaryRows :
    equalLaw.atoms = [((0,0),1),((1,1),1)] ∧
    oppositeLaw.atoms = [((0,1),1),((1,0),1)] :=
  ⟨rfl,rfl⟩

theorem binaryMasses :
    totalMass equalLaw.atoms = 2 ∧ totalMass oppositeLaw.atoms = 2 :=
  ⟨rfl,rfl⟩

theorem binaryFirstMarginals :
    RatioEq (atomProbability (pushforward equalLaw Prod.fst) 0) half ∧
    RatioEq (atomProbability (pushforward equalLaw Prod.fst) 1) half ∧
    RatioEq (atomProbability (pushforward oppositeLaw Prod.fst) 0) half ∧
    RatioEq (atomProbability (pushforward oppositeLaw Prod.fst) 1) half :=
  ⟨rfl,rfl,rfl,rfl⟩

theorem binarySecondMarginals :
    RatioEq (atomProbability (pushforward equalLaw Prod.snd) 0) half ∧
    RatioEq (atomProbability (pushforward equalLaw Prod.snd) 1) half ∧
    RatioEq (atomProbability (pushforward oppositeLaw Prod.snd) 0) half ∧
    RatioEq (atomProbability (pushforward oppositeLaw Prod.snd) 1) half :=
  ⟨rfl,rfl,rfl,rfl⟩

theorem binaryFirstAgreement :
    LawAgree (pushforward equalLaw Prod.fst) (pushforward oppositeLaw Prod.fst) :=
  agreementOfVariationZero _ _ (by rfl)

theorem binarySecondAgreement :
    LawAgree (pushforward equalLaw Prod.snd) (pushforward oppositeLaw Prod.snd) :=
  agreementOfVariationZero _ _ (by rfl)

theorem binaryEqualityProbabilities :
    RatioEq (probability equalLaw equalityEvent) oneRatio ∧
    RatioEq (probability oppositeLaw equalityEvent) zeroRatio :=
  ⟨rfl,rfl⟩

theorem binaryJointTVOne :
    RatioEq (totalVariation equalLaw oppositeLaw) oneRatio :=
  rfl

theorem binaryJointDistinct : ¬ LawAgree equalLaw oppositeLaw := by
  intro h
  have he : RatioEq oneRatio zeroRatio :=
    ratioEqTrans (ratioEqSymm binaryJointTVOne)
      (variationZeroOfAgreement equalLaw oppositeLaw h)
  change (1 : Nat) = 0 at he
  exact Nat.noConfusion he

/-- Original scaled allocation labels, including both repeated rows.
    A label k represents k/2, not k. Signed covariance is deferred. -/
def allocationLawA : Law (Nat × Nat) := ⟨[((1,1),1),((1,1),1)], by decide⟩
def allocationLawB : Law (Nat × Nat) := ⟨[((2,0),1),((0,2),1)], by decide⟩

def aggregateLabel (x : Nat × Nat) : Nat := x.1 + x.2
def swapCoordinates (x : Nat × Nat) : Nat × Nat := (x.2,x.1)

theorem allocationRows :
    allocationLawA.atoms = [((1,1),1),((1,1),1)] ∧
    allocationLawB.atoms = [((2,0),1),((0,2),1)] :=
  ⟨rfl,rfl⟩

theorem allocationMasses :
    totalMass allocationLawA.atoms = 2 ∧ totalMass allocationLawB.atoms = 2 :=
  ⟨rfl,rfl⟩

theorem allocationAggregateRows :
    (pushforward allocationLawA aggregateLabel).atoms = [(2,1),(2,1)] ∧
    (pushforward allocationLawB aggregateLabel).atoms = [(2,1),(2,1)] :=
  ⟨rfl,rfl⟩

theorem allocationAggregateAgreement :
    LawAgree (pushforward allocationLawA aggregateLabel) (BernoulliVariation.pointLaw 2) ∧
    LawAgree (pushforward allocationLawB aggregateLabel) (BernoulliVariation.pointLaw 2) ∧
    LawAgree (pushforward allocationLawA aggregateLabel) (pushforward allocationLawB aggregateLabel) :=
  ⟨agreementOfVariationZero _ _ (by rfl),
    agreementOfVariationZero _ _ (by rfl),
    agreementOfVariationZero _ _ (by rfl)⟩

theorem allocationAggregateValue :
    RatioEq (coordinateMean (pushforward allocationLawA aggregateLabel) 2 (by decide)) oneRatio ∧
    RatioEq (coordinateMean (pushforward allocationLawB aggregateLabel) 2 (by decide)) oneRatio :=
  ⟨rfl,rfl⟩

theorem allocationComponentMeans :
    RatioEq (coordinateMean (pushforward allocationLawA Prod.fst) 2 (by decide)) half ∧
    RatioEq (coordinateMean (pushforward allocationLawA Prod.snd) 2 (by decide)) half ∧
    RatioEq (coordinateMean (pushforward allocationLawB Prod.fst) 2 (by decide)) half ∧
    RatioEq (coordinateMean (pushforward allocationLawB Prod.snd) 2 (by decide)) half :=
  ⟨rfl,rfl,rfl,rfl⟩

theorem allocationComponentVariances :
    RatioEq (coordinateVariance (pushforward allocationLawA Prod.fst) 2 (by decide)) zeroRatio ∧
    RatioEq (coordinateVariance (pushforward allocationLawA Prod.snd) 2 (by decide)) zeroRatio ∧
    RatioEq (coordinateVariance (pushforward allocationLawB Prod.fst) 2 (by decide)) quarter ∧
    RatioEq (coordinateVariance (pushforward allocationLawB Prod.snd) 2 (by decide)) quarter :=
  ⟨rfl,rfl,rfl,rfl⟩

theorem allocationEqualityProbabilities :
    RatioEq (probability allocationLawA equalityEvent) oneRatio ∧
    RatioEq (probability allocationLawB equalityEvent) zeroRatio :=
  ⟨rfl,rfl⟩

theorem allocationJointTVOne :
    RatioEq (totalVariation allocationLawA allocationLawB) oneRatio :=
  rfl

theorem allocationJointDistinct : ¬ LawAgree allocationLawA allocationLawB := by
  intro h
  have he : RatioEq oneRatio zeroRatio :=
    ratioEqTrans (ratioEqSymm allocationJointTVOne)
      (variationZeroOfAgreement allocationLawA allocationLawB h)
  change (1 : Nat) = 0 at he
  exact Nat.noConfusion he

theorem allocationSwapRows :
    (pushforward allocationLawA swapCoordinates).atoms = allocationLawA.atoms ∧
    (pushforward allocationLawB swapCoordinates).atoms = allocationLawB.atoms.reverse :=
  ⟨rfl,rfl⟩

/-- Each fixed law is invariant under exchange; they are not equivalent to each other. -/
theorem allocationSwapAgreement :
    LawAgree (pushforward allocationLawA swapCoordinates) allocationLawA ∧
    LawAgree (pushforward allocationLawB swapCoordinates) allocationLawB :=
  ⟨agreementOfVariationZero _ _ (by rfl),
    agreementOfVariationZero _ _ (by rfl)⟩

end FFBBP.FixedBivariateExamples
