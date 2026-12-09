import FFBBP

/- Standalone abstract finite-law correspondence candidate.
   Not imported by the accepted mathematical root. -/
namespace FFBBP.ResidualFiniteReview

open FiniteLaw
open AbstractExamples

/-- A11: the two weights represent the initial mixture of A and B in
    the existing three-state example. Zero component weights are legal,
    but a zero total is not. -/
def hiddenMix (a b : Nat) (h : 0 < a + b) : Law ToyState :=
  ⟨[(ToyState.a, a), (ToyState.b, b)], h⟩

def reducedInitial (a b : Nat) (h : 0 < a + b) : Law Nat :=
  pushforward (hiddenMix a b h) reduceToy

def reducedNext (a b : Nat) (h : 0 < a + b) : Law Nat :=
  pushforward (hiddenMix a b h) (fun x => reduceToy (stepToy x))

/-- The initial reduced laws agree on every Boolean event, not just
    on a statistic, even for differently normalized initial mixtures. -/
theorem hiddenInitialAgreement (a b c d : Nat)
    (hab : 0 < a + b) (hcd : 0 < c + d) :
    LawAgree (reducedInitial a b hab) (reducedInitial c d hcd) := by
  intro E
  change (selected (E 0) a + selected (E 0) b) * (c + d) =
    (selected (E 0) c + selected (E 0) d) * (a + b)
  have byFlag (flag : Bool) :
      (selected flag a + selected flag b) * (c + d) =
        (selected flag c + selected flag d) * (a + b) := by
    cases flag with
    | false =>
      change 0 * (c + d) = 0 * (a + b)
      exact (Nat.zero_mul _).trans (Nat.zero_mul _).symm
    | true => exact Nat.mul_comm _ _
  exact byFlag (E 0)

theorem hiddenNextZero (a b : Nat) (h : 0 < a + b) :
    RatioEq (probability (reducedNext a b h) (fun x => decide (x = 0)))
      ⟨a, a + b, h⟩ :=
  rfl

theorem hiddenNextOne (a b : Nat) (h : 0 < a + b) :
    RatioEq (probability (reducedNext a b h) (fun x => decide (x = 1)))
      ⟨b, a + b, h⟩ := by
  change (0 + b) * (a + b) = b * (a + b)
  exact congrArg (fun z : Nat => z * (a + b)) (Nat.zero_add b)

/-- Distinct normalized initial mixture proportions force different
    next reduced laws. No equality of list representations is assumed. -/
theorem hiddenNextDistinguishable (a b c d : Nat)
    (hab : 0 < a + b) (hcd : 0 < c + d)
    (different : ¬ RatioEq (⟨a, a + b, hab⟩ : Ratio) ⟨c, c + d, hcd⟩) :
    ¬ LawAgree (reducedNext a b hab) (reducedNext c d hcd) := by
  intro agree
  exact different (ratioEqTrans (ratioEqSymm (hiddenNextZero a b hab))
    (ratioEqTrans (agree (fun x => decide (x = 0))) (hiddenNextZero c d hcd)))

theorem hiddenFixedWitness :
    LawAgree (reducedInitial 1 3 (by decide)) (reducedInitial 3 1 (by decide)) ∧
    ¬ LawAgree (reducedNext 1 3 (by decide)) (reducedNext 3 1 (by decide)) := by
  have different : ¬ RatioEq (⟨1, 4, by decide⟩ : Ratio) ⟨3, 4, by decide⟩ := by
    intro h
    change (4 : Nat) = 12 at h
    exact (by decide : (4 : Nat) ≠ 12) h
  exact ⟨hiddenInitialAgreement 1 3 3 1 (by decide) (by decide),
    hiddenNextDistinguishable 1 3 3 1 (by decide) (by decide) different⟩

/-- A13: the parameter law is a point mass at coordinate 9 on a
    scale of 10. The observation laws are distinct abstract coins.
    Parameter variance is not Bernoulli observation variance. -/
def parameterPoint : Law Nat := ⟨[(9, 1)], by decide⟩
def assumedCoin : Law Bool := ⟨[(false, 1), (true, 9)], by decide⟩
def hypotheticalCoin : Law Bool := ⟨[(false, 5), (true, 5)], by decide⟩

theorem pointMean :
    RatioEq (coordinateMean parameterPoint 10 (by decide)) ⟨9, 10, by decide⟩ :=
  rfl

theorem pointVariance :
    RatioEq (coordinateVariance parameterPoint 10 (by decide)) zeroRatio :=
  rfl

theorem assumedEventMatchesMean :
    RatioEq (probability assumedCoin id) (coordinateMean parameterPoint 10 (by decide)) :=
  rfl

theorem hypotheticalEventProbability :
    RatioEq (probability hypotheticalCoin id) ⟨1, 2, by decide⟩ :=
  rfl

/-- Exact error relative to the stipulated hypothetical true probability.
    Common denominators are checked rather than silently assumed. -/
theorem pointParameterError :
    let m := coordinateMean parameterPoint 10 (by decide)
    let p := probability hypotheticalCoin id
    m.den = p.den ∧
      RatioEq ⟨FiniteProbability.gap m.num p.num, m.den, m.positive⟩
        ⟨2, 5, by decide⟩ :=
  ⟨rfl, rfl⟩

/-- A16: condition the already existing fair-die law on the actual
    complement of face one, retaining the positive-mass requirement. -/
def keepFace (x : Nat) : Bool := !(decide (x = 1))
def faceTwo (x : Nat) : Bool := decide (x = 2)
def otherKeptFaces (x : Nat) : Bool := ([3,4,5,6] : List Nat).contains x

theorem dieKeptPositive :
    0 < eventCount FixedProbabilityExamples.dieLaw.atoms keepFace :=
  by decide

def conditionedDie : Law Nat :=
  condition FixedProbabilityExamples.dieLaw keepFace dieKeptPositive

theorem dieKeptProbability :
    RatioEq (probability FixedProbabilityExamples.dieLaw keepFace) ⟨5, 6, by decide⟩ :=
  rfl

theorem dieAlternatives :
    RatioEq (probability conditionedDie faceTwo) ⟨1, 5, by decide⟩ ∧
    RatioEq (probability conditionedDie otherKeptFaces) ⟨4, 5, by decide⟩ :=
  ⟨rfl, rfl⟩

theorem dieExcludedAndExhaustive :
    RatioEq (probability conditionedDie (fun x => decide (x = 1))) zeroRatio ∧
    RatioEq (probability conditionedDie (fun x => faceTwo x || otherKeptFaces x)) oneRatio ∧
    RatioEq (probability conditionedDie (fun x => faceTwo x && otherKeptFaces x)) zeroRatio :=
  ⟨rfl, rfl, rfl⟩

theorem dieFaceTwoNotCertain :
    ¬ RatioEq (probability conditionedDie faceTwo) oneRatio := by
  intro h
  change (1 : Nat) = 5 at h
  exact (by decide : (1 : Nat) ≠ 5) h

end FFBBP.ResidualFiniteReview

#print axioms FFBBP.ResidualFiniteReview.hiddenInitialAgreement
#print axioms FFBBP.ResidualFiniteReview.hiddenNextZero
#print axioms FFBBP.ResidualFiniteReview.hiddenNextOne
#print axioms FFBBP.ResidualFiniteReview.hiddenNextDistinguishable
#print axioms FFBBP.ResidualFiniteReview.hiddenFixedWitness
#print axioms FFBBP.ResidualFiniteReview.pointMean
#print axioms FFBBP.ResidualFiniteReview.pointVariance
#print axioms FFBBP.ResidualFiniteReview.assumedEventMatchesMean
#print axioms FFBBP.ResidualFiniteReview.hypotheticalEventProbability
#print axioms FFBBP.ResidualFiniteReview.pointParameterError
#print axioms FFBBP.ResidualFiniteReview.dieKeptPositive
#print axioms FFBBP.ResidualFiniteReview.dieKeptProbability
#print axioms FFBBP.ResidualFiniteReview.dieAlternatives
#print axioms FFBBP.ResidualFiniteReview.dieExcludedAndExhaustive
#print axioms FFBBP.ResidualFiniteReview.dieFaceTwoNotCertain
