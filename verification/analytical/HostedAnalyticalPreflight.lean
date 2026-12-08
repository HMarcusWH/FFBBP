import Mathlib.Analysis.SpecificLimits.Basic
import Mathlib.MeasureTheory.Constructions.Projective
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Standalone review of Batches 13–15 in conventional Lean foundations.
The project root and strict acceptance inventory do not import this file. -/

open Filter MeasureTheory
open scoped BigOperators Topology

namespace FFBBPAnalyticalHostedReview

theorem realPairLowerBound (a b x : ℝ) :
    (a - b) ^ 2 ≤ 2 * ((x - a) ^ 2 + (x - b) ^ 2) := by
  nlinarith only [sq_nonneg (2 * x - a - b)]

theorem realMidpointLosses (a b : ℝ) :
    ((a + b) / 2 - a) ^ 2 = (a - b) ^ 2 / 4 ∧
    ((a + b) / 2 - b) ^ 2 = (a - b) ^ 2 / 4 := by
  constructor <;> ring

theorem finiteRealRiskLowerBound {ι : Type*} (s : Finset ι)
    (p estimate : ι → ℝ) (hp : ∀ i ∈ s, 0 ≤ p i)
    (htotal : ∑ i ∈ s, p i = 1) (a b : ℝ) :
    (a - b) ^ 2 / 4 ≤ max (∑ i ∈ s, p i * (estimate i - a) ^ 2)
      (∑ i ∈ s, p i * (estimate i - b) ^ 2) := by
  have combined : (a - b) ^ 2 ≤ 2 *
      ((∑ i ∈ s, p i * (estimate i - a) ^ 2) + (∑ i ∈ s, p i * (estimate i - b) ^ 2)) := by
    calc
      (a - b) ^ 2 = ∑ i ∈ s, p i * (a - b) ^ 2 := by
        rw [← Finset.sum_mul, htotal, one_mul]
      _ ≤ ∑ i ∈ s, p i * (2 * ((estimate i - a) ^ 2 + (estimate i - b) ^ 2)) :=
        Finset.sum_le_sum fun i hi ↦ mul_le_mul_of_nonneg_left (realPairLowerBound a b (estimate i)) (hp i hi)
      _ = 2 * ((∑ i ∈ s, p i * (estimate i - a) ^ 2) +
              (∑ i ∈ s, p i * (estimate i - b) ^ 2)) := by
        rw [mul_add (2 : ℝ) (∑ i ∈ s, p i * (estimate i - a) ^ 2)
          (∑ i ∈ s, p i * (estimate i - b) ^ 2),
          Finset.mul_sum, Finset.mul_sum, ← Finset.sum_add_distrib]
        apply Finset.sum_congr rfl
        intro i hi
        ring
  have left := le_max_left (∑ i ∈ s, p i * (estimate i - a) ^ 2)
    (∑ i ∈ s, p i * (estimate i - b) ^ 2)
  have right := le_max_right (∑ i ∈ s, p i * (estimate i - a) ^ 2)
    (∑ i ∈ s, p i * (estimate i - b) ^ 2)
  linarith only [combined, left, right]

theorem finiteRealMidpointSharpness {ι : Type*} (s : Finset ι) (p : ι → ℝ)
    (htotal : ∑ i ∈ s, p i = 1) (a b : ℝ) :
    (∑ i ∈ s, p i * ((a + b) / 2 - a) ^ 2) = (a - b) ^ 2 / 4 ∧
    (∑ i ∈ s, p i * ((a + b) / 2 - b) ^ 2) = (a - b) ^ 2 / 4 := by
  obtain ⟨ha, hb⟩ := realMidpointLosses a b
  constructor
  · rw [ha, ← Finset.sum_mul, htotal, one_mul]
  · rw [hb, ← Finset.sum_mul, htotal, one_mul]

theorem commonFiniteMarginals {ι : Type*} {α : ι → Type*} [∀ i, MeasurableSpace (α i)]
    {P : ∀ J : Finset ι, Measure (∀ j : J, α j)} [∀ J, IsFiniteMeasure (P J)]
    {μ ν : Measure (∀ i, α i)} (hμ : IsProjectiveLimit μ P) (hν : IsProjectiveLimit ν P) :
    μ = ν :=
  hμ.unique hν

theorem bernoulliGrowingHorizon (ε : ℝ) (hpos : 0 < ε) (hbound : ε ≤ 1) :
    Tendsto (fun n : ℕ ↦ 1 - (1 - ε) ^ n) atTop (𝓝 1) := by
  have decay : Tendsto (fun n : ℕ ↦ (1 - ε) ^ n) atTop (𝓝 0) :=
    tendsto_pow_atTop_nhds_zero_of_lt_one (by linarith) (by linarith)
  have one : Tendsto (fun _ : ℕ ↦ (1 : ℝ)) atTop (𝓝 1) := tendsto_const_nhds
  simpa using one.sub decay

theorem bernoulliFixedHorizon (n : ℕ) :
    Tendsto (fun ε : ℝ ↦ 1 - (1 - ε) ^ n) (𝓝 0) (𝓝 0) := by
  have cont : Continuous (fun ε : ℝ ↦ 1 - (1 - ε) ^ n) :=
    continuous_const.sub ((continuous_const.sub continuous_id).pow n)
  simpa using cont.tendsto (0 : ℝ)

#print axioms realPairLowerBound
#print axioms realMidpointLosses
#print axioms finiteRealRiskLowerBound
#print axioms finiteRealMidpointSharpness
#print axioms commonFiniteMarginals
#print axioms bernoulliGrowingHorizon
#print axioms bernoulliFixedHorizon

end FFBBPAnalyticalHostedReview
