import Mathlib.Probability.Moments.Variance
import Mathlib.MeasureTheory.Integral.Bochner.Set
import Mathlib.Analysis.SpecificLimits.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

open MeasureTheory ProbabilityTheory Filter Set
open scoped ENNReal ProbabilityTheory Topology BigOperators

namespace FFBBPAnalyticalHostedReview.SamplingDeviation

/-- A Bernoulli trial is the real zero-one indicator of its success event. -/
noncomputable def trial {Ω : Type*} (A : Set Ω) : Ω → ℝ :=
  A.indicator (fun _ => 1)

/-- The empirical success proportion in a sample indexed by Fin n. -/
noncomputable def proportion {Ω : Type*} {n : ℕ} (A : Fin n → Set Ω) : Ω → ℝ :=
  fun ω => (n : ℝ)⁻¹ * (∑ i, trial (A i) ω)

/-- Real standard deviation is the nonnegative square root of the variance. -/
noncomputable def deviation {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    (X : Ω → ℝ) : ℝ := Real.sqrt (variance X μ)

private theorem trialMemLp {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] {A : Set Ω} (hA : MeasurableSet A) :
    MemLp (trial A) 2 μ :=
  memLp_indicator_const _ hA.nullMeasurableSet _ (Or.inr (measure_ne_top μ A))

theorem trialVariance {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] {A : Set Ω} (hA : MeasurableSet A) :
    variance (trial A) μ = μ.real A * (1 - μ.real A) := by
  classical
  have square : (trial A) ^ 2 = trial A := by
    funext ω
    by_cases h : ω ∈ A <;> simp [trial, h]
  have mean : ∫ ω, trial A ω ∂μ = μ.real A := integral_indicator_one hA
  rw [variance_eq_sub (trialMemLp μ hA), square, mean]
  ring

/-- The probability and independence assumptions refer to the observed
    zero-one trials. Their second moments follow from boundedness. -/
theorem proportionVariance {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] {n : ℕ} (hn : 0 < n) (A : Fin n → Set Ω)
    (hA : ∀ i, MeasurableSet (A i)) (ind : iIndepFun (fun i => trial (A i)) μ)
    (p : ℝ) (mass : ∀ i, μ.real (A i) = p) :
    variance (proportion A) μ = p * (1 - p) / (n : ℝ) := by
  have sumVar : variance (∑ i, trial (A i)) μ = ∑ i, variance (trial (A i)) μ :=
    IndepFun.variance_sum (fun i _ => trialMemLp μ (hA i))
      (fun _ _ _ _ hij => ind.indepFun hij)
  have each (i : Fin n) : variance (trial (A i)) μ = p * (1 - p) := by
    rw [trialVariance μ (hA i), mass i]
  have normalized : proportion A = fun ω => (n : ℝ)⁻¹ * (∑ i, trial (A i)) ω := by
    funext ω
    simp [proportion, Finset.sum_apply]
  rw [normalized, variance_const_mul, sumVar]
  simp only [each, Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul]
  have nonzero : (n : ℝ) ≠ 0 := Nat.cast_ne_zero.mpr (Nat.ne_of_gt hn)
  field_simp [nonzero]

theorem proportionDeviation {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] {n : ℕ} (hn : 0 < n) (A : Fin n → Set Ω)
    (hA : ∀ i, MeasurableSet (A i)) (ind : iIndepFun (fun i => trial (A i)) μ)
    (p : ℝ) (mass : ∀ i, μ.real (A i) = p) :
    deviation μ (proportion A) = Real.sqrt (p * (1 - p)) / Real.sqrt (n : ℝ) := by
  rw [deviation, proportionVariance μ hn A hA ind p mass,
    Real.sqrt_div' _ (Nat.cast_nonneg n)]

/-- Degenerate and fair trials specialize the same sample-law calculation. -/
theorem endpointAndFairDeviation {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] {n : ℕ} (hn : 0 < n) (A : Fin n → Set Ω)
    (hA : ∀ i, MeasurableSet (A i)) (ind : iIndepFun (fun i => trial (A i)) μ) :
    ((∀ i, μ.real (A i) = 0) → deviation μ (proportion A) = 0) ∧
    ((∀ i, μ.real (A i) = 1) → deviation μ (proportion A) = 0) ∧
    ((∀ i, μ.real (A i) = 1 / 2) →
      deviation μ (proportion A) = 1 / (2 * Real.sqrt (n : ℝ))) := by
  refine ⟨fun h => ?_, fun h => ?_, fun h => ?_⟩
  · simp [proportionDeviation μ hn A hA ind 0 h]
  · simp [proportionDeviation μ hn A hA ind 1 h]
  · rw [proportionDeviation μ hn A hA ind (1 / 2) h]
    have root : Real.sqrt ((1 / 2 : ℝ) * (1 - 1 / 2)) = 1 / 2 := by
      have square : (1 / 2 : ℝ) * (1 - 1 / 2) = (1 / 2 : ℝ) ^ 2 := by norm_num
      rw [square, Real.sqrt_sq (by norm_num : 0 ≤ (1 / 2 : ℝ))]
    rw [root, div_div]

/-- At each positive sample size take any independent Bernoulli sample
    with common success probability p. Dependence between different rows
    of this array is immaterial to convergence of their standard deviations. -/
theorem proportionDeviationTendsToZero {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (A : (n : ℕ) → Fin (n + 1) → Set Ω)
    (hA : ∀ n i, MeasurableSet (A n i)) (ind : ∀ n, iIndepFun (fun i => trial (A n i)) μ)
    (p : ℝ) (mass : ∀ n i, μ.real (A n i) = p) :
    Tendsto (fun n => deviation μ (proportion (A n))) atTop (𝓝 0) := by
  have limit : Tendsto (fun n : ℕ => p * (1 - p) * (1 / ((n : ℝ) + 1))) atTop (𝓝 0) := by
    simpa using tendsto_one_div_add_atTop_nhds_zero_nat.const_mul (p * (1 - p))
  have root := Real.continuous_sqrt.continuousAt.tendsto.comp limit
  simp only [deviation, proportionVariance μ (Nat.zero_lt_succ _) _ (hA _) (ind _) p (mass _),
    Nat.cast_succ, div_eq_mul_inv]
  simpa only [Function.comp_def, Real.sqrt_zero, one_div] using root

#print axioms trialVariance
#print axioms proportionVariance
#print axioms proportionDeviation
#print axioms endpointAndFairDeviation
#print axioms proportionDeviationTendsToZero

end FFBBPAnalyticalHostedReview.SamplingDeviation
