import FFBBP.Foundations.FixedParityExamples
import FFBBP.Foundations.PrefixLaws

namespace FFBBP.FixedMetricConditioningExamples

open FiniteLaw
open FiniteVariation
open VariationProperties

/-- Two original Dirac sites, interpreted on a positive rational coordinate
    grid. The coordinate denominator changes the ground cost, not the law. -/
def metricPointP : Law Nat := BernoulliVariation.pointLaw 1
def metricPointQ : Law Nat := BernoulliVariation.pointLaw 0

def metricGroundCost (n : Nat) (hn : 0 < n) : Ratio :=
  ⟨FiniteProbability.gap 1 0,n,hn⟩

theorem metricPointRows :
    metricPointP.atoms = [(1,1)] ∧ metricPointQ.atoms = [(0,1)] :=
  ⟨rfl,rfl⟩

theorem metricPointMasses :
    totalMass metricPointP.atoms = 1 ∧ totalMass metricPointQ.atoms = 1 :=
  ⟨rfl,rfl⟩

theorem metricPointTV :
    RatioEq (totalVariation metricPointP metricPointQ) oneRatio :=
  rfl

theorem metricOppositeEvents :
    RatioEq (atomProbability metricPointP 0) zeroRatio ∧
    RatioEq (atomProbability metricPointQ 0) oneRatio ∧
    RatioEq (atomProbability metricPointP 1) oneRatio ∧
    RatioEq (atomProbability metricPointQ 1) zeroRatio :=
  ⟨rfl,rfl,rfl,rfl⟩

theorem metricPointNonagreement : ¬ LawAgree metricPointP metricPointQ := by
  intro h
  have he : RatioEq oneRatio zeroRatio :=
    ratioEqTrans (ratioEqSymm metricPointTV)
      (variationZeroOfAgreement metricPointP metricPointQ h)
  change (1 : Nat) = 0 at he
  exact Nat.noConfusion he

theorem metricGroundCostValue (n : Nat) (hn : 0 < n) :
    RatioEq (metricGroundCost n hn) ⟨1,n,hn⟩ :=
  rfl

/-- Only the historical two-site unit-count coupling, with its exact
    stipulated row and column margins. No general transport solver. -/
theorem metricForcedCouplingCost (n a b c d : Nat) (hn : 0 < n)
    (hab : a+b=0) (hcd : c+d=1) (hac : a+c=1) (hbd : b+d=0) :
    a=0 ∧ b=0 ∧ c=1 ∧ d=0 ∧
      RatioEq ⟨b+c,n,hn⟩ (metricGroundCost n hn) := by
  obtain ⟨_,_,_,_,_,_,_,hf,_⟩ := MetricExamples.m05_diracMetricSeparation n hn
  obtain ⟨ha,hb,hc,hd,hcost⟩ := hf a b c d hab hcd hac hbd
  refine ⟨ha,hb,hc,hd,?_⟩
  change (b+c)*n = 1*n
  exact congrArg (fun z : Nat => z*n) hcost

/-- Exact rational threshold witness; not a real-valued limit theorem. -/
theorem metricCostThreshold (k : Nat) (_hk : 0 < k) :
    ∃ n : Nat, ∃ hn : 0 < n,
      k*(metricGroundCost n hn).num < (metricGroundCost n hn).den ∧
      RatioEq (totalVariation metricPointP metricPointQ) oneRatio := by
  refine ⟨k+1,Nat.zero_lt_succ k,?_,metricPointTV⟩
  change k*1 < k+1
  rw [Nat.mul_one]
  exact Nat.lt_succ_self k

/-- One fixed rational witness of the original textbook conditioning
    counterexample, denominator four and event count one. The historical
    arbitrary-count statement is preserved, not generalized here. -/
def exampleP : Law Nat := ⟨[(0,3),(1,1),(2,0)], by decide⟩
def exampleQ : Law Nat := ⟨[(0,3),(1,0),(2,1)], by decide⟩
def exampleEvent (x : Nat) : Bool := ([1,2] : List Nat).contains x

theorem exampleMasses :
    totalMass exampleP.atoms = 4 ∧ totalMass exampleQ.atoms = 4 :=
  ⟨rfl,rfl⟩

theorem exampleEventCounts :
    eventCount exampleP.atoms exampleEvent = 1 ∧
    eventCount exampleQ.atoms exampleEvent = 1 :=
  ⟨rfl,rfl⟩

theorem exampleEventPositiveP :
    0 < eventCount exampleP.atoms exampleEvent :=
  by decide

theorem exampleEventPositiveQ :
    0 < eventCount exampleQ.atoms exampleEvent :=
  by decide

theorem exampleEventProbabilities :
    RatioEq (probability exampleP exampleEvent) ⟨1,4,Nat.zero_lt_succ 3⟩ ∧
    RatioEq (probability exampleQ exampleEvent) ⟨1,4,Nat.zero_lt_succ 3⟩ :=
  ⟨rfl,rfl⟩

theorem exampleBeforeTV :
    RatioEq (totalVariation exampleP exampleQ) ⟨1,4,Nat.zero_lt_succ 3⟩ :=
  rfl

def exampleRestrictedP : Law Nat :=
  condition exampleP exampleEvent exampleEventPositiveP

def exampleRestrictedQ : Law Nat :=
  condition exampleQ exampleEvent exampleEventPositiveQ

theorem exampleRestrictedRows :
    exampleRestrictedP.atoms = [(0,0),(1,1),(2,0)] ∧
    exampleRestrictedQ.atoms = [(0,0),(1,0),(2,1)] :=
  ⟨rfl,rfl⟩

theorem exampleRestrictedMasses :
    totalMass exampleRestrictedP.atoms = 1 ∧
    totalMass exampleRestrictedQ.atoms = 1 :=
  ⟨rfl,rfl⟩

theorem exampleRestrictedPointAgreement :
    LawAgree exampleRestrictedP (BernoulliVariation.pointLaw 1) ∧
    LawAgree exampleRestrictedQ (BernoulliVariation.pointLaw 2) :=
  ⟨agreementOfVariationZero _ _ (by rfl),
    agreementOfVariationZero _ _ (by rfl)⟩

theorem exampleAfterTV :
    RatioEq (totalVariation exampleRestrictedP exampleRestrictedQ) oneRatio :=
  rfl

theorem exampleNullBoundary :
    ¬ ∃ K : Law Nat, K.atoms = restrictAtoms (fun _ => false) exampleP.atoms :=
  nullConditionRejected exampleP (fun _ => false) rfl

end FFBBP.FixedMetricConditioningExamples
