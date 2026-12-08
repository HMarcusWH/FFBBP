import FFBBP.Foundations.ObservationEvidence
import FFBBP.Foundations.FiniteConfidenceDiameter

namespace FFBBP.FiniteEvidenceExamples

open FiniteLaw ObservationEvidence FiniteConfidenceDiameter
open FiniteTwoWeightNormalization

-- Equivalent likelihoods 1/4 and 2/8 give posterior masses 3/4 and 1/4.
private def posterior : Law Bool :=
  binaryPosterior 3 1 (by decide) ⟨1,4,by decide⟩ ⟨2,8,by decide⟩ (by decide)

example : RatioEq (probability posterior id) ⟨3,4,by decide⟩ := rfl
example : RatioEq (probability posterior Bool.not) ⟨1,4,by decide⟩ := rfl

-- Distinct likelihoods change the same prior; this detects unconditional cancellation.
example : RatioEq (probability (binaryPosterior 3 1 (by decide)
    ⟨1,4,by decide⟩ ⟨3,4,by decide⟩ (by decide)) id) ⟨1,2,by decide⟩ := rfl

-- For these hypotheses the first occurrence has likelihood ratio 3.
-- Conditional on that occurrence, its exact repetition has likelihood ratio 1.
private def l : Law Bool := twoWeightLaw 3 1 (by decide)
private def k : Law Bool := twoWeightLaw 1 3 (by decide)
example : RatioEq (likelihoodRatio (probability l id) (probability k id) (by decide))
    ⟨3,1,by decide⟩ := rfl
example : RatioEq (likelihoodRatio (probability (condition l id (by decide)) id)
    (probability (condition k id (by decide)) id) (by decide)) oneRatio := rfl

-- No factor exists for a nonconstant target observed only through a constant map.
example : ¬ StructuralFoundations.Identifiable (fun _ : Bool => ()) id := by
  intro h
  exact Bool.noConfusion (h false true rfl)

-- Inclusion in a confidence procedure can vary by outcome. The empty set,
-- a singleton, repeated values, and a null-mass row all have direct coverage.
private def sharpLaw : Law (List Nat) :=
  ⟨[([0,3],2), ([0],1), ([3],1), ([0,99],0)], by decide⟩

example : diameter [] = 0 := rfl
example : diameter [4] = 0 := rfl
example : diameter [8,4,8,5,4] = 4 := rfl
example : RatioEq (probability sharpLaw (fun C => !(includes 0 C))) ⟨1,4,by decide⟩ := rfl
example : RatioEq (probability sharpLaw (fun C => !(includes 3 C))) ⟨1,4,by decide⟩ := rfl
example : RatioEq (probability sharpLaw (fun C => decide (3 ≤ diameter C))) ⟨1,2,by decide⟩ :=
  rfl
example : RatioEq (expectation sharpLaw diameter) ⟨3,2,by decide⟩ := rfl

-- The confidence-error fraction and finite-law total may have different denominators.
example :
    RatioLE ⟨6 - 2 * 2, 6, by decide⟩
      (probability sharpLaw (fun C => decide (3 ≤ diameter C))) ∧
    RatioLE ⟨(6 - 2 * 2) * 3, 6, by decide⟩ (expectation sharpLaw diameter) := by
  apply coverageDiameterBounds sharpLaw id 0 3 ⟨2,6,by decide⟩ (by decide)
  · show 1 * 6 ≤ 2 * 4; decide
  · show 1 * 6 ≤ 2 * 4; decide

end FFBBP.FiniteEvidenceExamples
