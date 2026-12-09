import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! Standalone real scalar and finite-coin mathematical limitations.
Batch 12.45C, review-only. A09 and A14 from the abstract correspondence
register. No application-specific model, runtime or accepted-root import. -/

namespace FFBBPAnalyticalResidualC

noncomputable section

/-- A09: triangle inequality for two endpoint errors of one scalar estimate. -/
theorem pointwiseAbsoluteTriangle (p q r : ℝ) :
    |p-q| ≤ |r-p| + |r-q| := by
  have hp := abs_le.mp (show |r-p| ≤ |r-p| from le_rfl)
  have hq := abs_le.mp (show |r-q| ≤ |r-q| from le_rfl)
  apply abs_le.mpr
  constructor
  · linarith only [hp.2, hq.1]
  · linarith only [hp.1, hq.2]

/-- At a specified history, whenever both scalar endpoints are defined,
at least one absolute error is half the endpoint separation or larger.
The inequality is purely pointwise and does not assume equality of
conditional-law versions at null histories. -/
theorem pointwiseAbsoluteHalfGap (p q r : ℝ) :
    |p-q| / 2 ≤ max |r-p| |r-q| := by
  have ht := pointwiseAbsoluteTriangle p q r
  have hl := le_max_left |r-p| |r-q|
  have hr := le_max_right |r-p| |r-q|
  linarith only [ht, hl, hr]

/-- Sharpness of the scalar inequality for unrestricted real estimates. -/
theorem midpointAbsoluteAttains (p q : ℝ) :
    |(p+q)/2-p| = |p-q|/2 ∧ |(p+q)/2-q| = |p-q|/2 := by
  have hl : (p+q)/2-p = -(p-q)/2 := by ring
  have hr : (p+q)/2-q = (p-q)/2 := by ring
  constructor
  · rw [hl, abs_div, abs_neg, abs_of_nonneg (by norm_num : (0 : ℝ) ≤ 2)]
  · rw [hr, abs_div, abs_of_nonneg (by norm_num : (0 : ℝ) ≤ 2)]

/-- A14: ordinary finite KL from the fair coin to a strictly interior
Bernoulli law, with natural logarithms. We use this real formula only
at the two specific parameters 3/5 and 4/5. It is not the definition of
extended-real relative entropy on all probability measures. -/
def fairCoinKL (q : ℝ) : ℝ :=
  (1/2 : ℝ) * Real.log ((1/2) / q) +
    (1/2 : ℝ) * Real.log ((1/2) / (1-q))

/-- Expected one-draw log likelihood ratio of the first candidate to
the second under the stipulated fair coin. -/
def fairCoinExpectedLogRatio (a b : ℝ) : ℝ :=
  (1/2 : ℝ) * Real.log (a/b) +
    (1/2 : ℝ) * Real.log ((1-a)/(1-b))

theorem fairKLThreeFifths :
    fairCoinKL (3/5) = (1/2 : ℝ) * Real.log (25/24) := by
  have h₁ : ((1/2 : ℝ) / (3/5)) = 5/6 := by norm_num
  have h₂ : ((1/2 : ℝ) / (1-3/5)) = 5/4 := by norm_num
  have hlog : Real.log (5/6 : ℝ) + Real.log (5/4) = Real.log (25/24) := by
    rw [← Real.log_mul (by norm_num) (by norm_num)]
    norm_num
  unfold fairCoinKL
  rw [h₁, h₂, ← hlog]
  ring

theorem fairKLFourFifths :
    fairCoinKL (4/5) = (1/2 : ℝ) * Real.log (25/16) := by
  have h₁ : ((1/2 : ℝ) / (4/5)) = 5/8 := by norm_num
  have h₂ : ((1/2 : ℝ) / (1-4/5)) = 5/2 := by norm_num
  have hlog : Real.log (5/8 : ℝ) + Real.log (5/2) = Real.log (25/16) := by
    rw [← Real.log_mul (by norm_num) (by norm_num)]
    norm_num
  unfold fairCoinKL
  rw [h₁, h₂, ← hlog]
  ring

theorem fairExpectedLogRatioExact :
    fairCoinExpectedLogRatio (3/5) (4/5) =
      (1/2 : ℝ) * Real.log (3/2) := by
  have h₁ : ((3/5 : ℝ) / (4/5)) = 3/4 := by norm_num
  have h₂ : ((1-3/5 : ℝ) / (1-4/5)) = 2 := by norm_num
  have hlog : Real.log (3/4 : ℝ) + Real.log 2 = Real.log (3/2) := by
    rw [← Real.log_mul (by norm_num) (by norm_num)]
    norm_num
  unfold fairCoinExpectedLogRatio
  rw [h₁, h₂, ← hlog]
  ring

/-- The expected relative log preference equals the difference of the
two absolute finite KL divergences in the stipulated example. -/
theorem fairKLPreferenceIdentity :
    fairCoinKL (4/5) - fairCoinKL (3/5) =
      fairCoinExpectedLogRatio (3/5) (4/5) := by
  have hlog : Real.log (25/16 : ℝ) - Real.log (25/24) = Real.log (3/2) := by
    rw [← Real.log_div (by norm_num) (by norm_num)]
    norm_num
  rw [fairKLThreeFifths, fairKLFourFifths, fairExpectedLogRatioExact, ← hlog]
  ring

theorem fairKLBothPositive :
    0 < fairCoinKL (3/5) ∧ 0 < fairCoinKL (4/5) := by
  rw [fairKLThreeFifths, fairKLFourFifths]
  exact ⟨mul_pos (by norm_num) (Real.log_pos (by norm_num)),
    mul_pos (by norm_num) (Real.log_pos (by norm_num))⟩

theorem fairKLStrictPreference :
    fairCoinKL (3/5) < fairCoinKL (4/5) := by
  have h := fairKLPreferenceIdentity
  have hp : (0 : ℝ) < (1/2) * Real.log (3/2) :=
    mul_pos (by norm_num) (Real.log_pos (by norm_num))
  rw [fairExpectedLogRatioExact] at h
  linarith only [h, hp]

/-- Both candidate population probabilities differ from the stipulated
fair truth; the first is relatively preferred but is not the truth. -/
theorem fairCandidateDiscrepancies :
    |(3/5 : ℝ) - 1/2| = 1/10 ∧ |(4/5 : ℝ) - 1/2| = 3/10 := by
  constructor
  · norm_num
  · norm_num

end
end FFBBPAnalyticalResidualC

#print axioms FFBBPAnalyticalResidualC.pointwiseAbsoluteTriangle
#print axioms FFBBPAnalyticalResidualC.pointwiseAbsoluteHalfGap
#print axioms FFBBPAnalyticalResidualC.midpointAbsoluteAttains
#print axioms FFBBPAnalyticalResidualC.fairKLThreeFifths
#print axioms FFBBPAnalyticalResidualC.fairKLFourFifths
#print axioms FFBBPAnalyticalResidualC.fairExpectedLogRatioExact
#print axioms FFBBPAnalyticalResidualC.fairKLPreferenceIdentity
#print axioms FFBBPAnalyticalResidualC.fairKLBothPositive
#print axioms FFBBPAnalyticalResidualC.fairKLStrictPreference
#print axioms FFBBPAnalyticalResidualC.fairCandidateDiscrepancies
