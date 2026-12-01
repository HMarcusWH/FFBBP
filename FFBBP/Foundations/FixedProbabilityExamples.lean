import FFBBP.Foundations.BernoulliVariation

namespace FFBBP.FixedProbabilityExamples

open FiniteLaw
open FiniteVariation
open VariationProperties

/-- M05.01: the original mass vectors on [0,1,2], with their
    zero-weight rows retained and actual positive total mass. -/
def meanLawP : Law Nat :=
  ⟨[(0,0),(1,2),(2,0)], by decide⟩

def meanLawQ : Law Nat :=
  ⟨[(0,1),(1,0),(2,1)], by decide⟩

theorem meanLawMasses :
    totalMass meanLawP.atoms = 2 ∧ totalMass meanLawQ.atoms = 2 :=
  ⟨rfl,rfl⟩

theorem meanPointAgreement :
    LawAgree meanLawP (BernoulliVariation.pointLaw 1) :=
  agreementOfVariationZero meanLawP (BernoulliVariation.pointLaw 1) (by rfl)

theorem meanPExpectation :
    RatioEq (expectation meanLawP (fun x => x)) oneRatio :=
  rfl

theorem meanQExpectation :
    RatioEq (expectation meanLawQ (fun x => x)) oneRatio :=
  rfl

theorem equalMeanValues :
    RatioEq (expectation meanLawP (fun x => x))
      (expectation meanLawQ (fun x => x)) :=
  ratioEqTrans meanPExpectation (ratioEqSymm meanQExpectation)

/-- Exact TV for these two actual finite laws, not merely a count
    numerator or an assertion about arbitrary moments. -/
theorem equalMeanTVOne :
    RatioEq (totalVariation meanLawP meanLawQ) oneRatio :=
  rfl

theorem equalMeanLawsDistinct : ¬ LawAgree meanLawP meanLawQ := by
  intro h
  have he : RatioEq oneRatio zeroRatio :=
    ratioEqTrans (ratioEqSymm equalMeanTVOne)
      (variationZeroOfAgreement meanLawP meanLawQ h)
  change (1 : Nat) = 0 at he
  exact Nat.noConfusion he

/-- M08.01: the stipulated fair six-sided die and the two
    original overlapping Boolean events. -/
def dieLaw : Law Nat :=
  ⟨[(1,1),(2,1),(3,1),(4,1),(5,1),(6,1)], by decide⟩

def dieEventA (x : Nat) : Bool := ([2,4,6] : List Nat).contains x

def dieEventB (x : Nat) : Bool := ([4,5,6] : List Nat).contains x

theorem dieMass : totalMass dieLaw.atoms = 6 :=
  rfl

theorem dieAProbability :
    RatioEq (probability dieLaw dieEventA) ⟨1,2,Nat.zero_lt_succ 1⟩ :=
  rfl

theorem dieBProbability :
    RatioEq (probability dieLaw dieEventB) ⟨1,2,Nat.zero_lt_succ 1⟩ :=
  rfl

theorem dieIntersectionProbability :
    RatioEq (probability dieLaw (fun x => dieEventA x && dieEventB x))
      ⟨1,3,Nat.zero_lt_succ 2⟩ :=
  rfl

theorem dieUnionProbability :
    RatioEq (probability dieLaw (fun x => dieEventA x || dieEventB x))
      ⟨2,3,Nat.zero_lt_succ 2⟩ :=
  rfl

theorem dieUncoveredProbability :
    RatioEq (probability dieLaw (fun x => !(dieEventA x || dieEventB x)))
      ⟨1,3,Nat.zero_lt_succ 2⟩ :=
  rfl

theorem dieMarginalSum :
    RatioEq (ratioAdd (probability dieLaw dieEventA)
      (probability dieLaw dieEventB)) oneRatio :=
  rfl

theorem dieOverlapPositive :
    0 < eventCount dieLaw.atoms (fun x => dieEventA x && dieEventB x) :=
  by decide

theorem dieUncoveredPositive :
    0 < eventCount dieLaw.atoms (fun x => !(dieEventA x || dieEventB x)) :=
  by decide

end FFBBP.FixedProbabilityExamples
