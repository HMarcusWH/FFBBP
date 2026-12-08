import Mathlib.Probability.StrongLaw
import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-! The observed symbols are Boolean. Per-head and per-tail odds multipliers
compare Bernoulli(3/5) to Bernoulli(4/5). Equal positive prior weights give
initial odds one. The law of the observed symbols has head probability 1/2,
expressed as the mean of its first zero-one indicator. -/

open Filter MeasureTheory ProbabilityTheory
open scoped BigOperators Topology

namespace FFBBPMisspecifiedLimit

def hit {Ω : Type*} (X : ℕ → Ω → Bool) (i : ℕ) (ω : Ω) : ℕ :=
  if X i ω then 1 else 0

def heads {Ω : Type*} (X : ℕ → Ω → Bool) (n : ℕ) (ω : Ω) : ℕ :=
  ∑ i ∈ Finset.range n, hit X i ω

theorem heads_le {Ω : Type*} (X : ℕ → Ω → Bool) (n : ℕ) (ω : Ω) :
    heads X n ω ≤ n := by
  calc
    heads X n ω ≤ ∑ _i ∈ Finset.range n, (1 : ℕ) := by
      apply Finset.sum_le_sum
      intro i hi
      cases h : X i ω <;> simp [hit, h]
    _ = n := by simp

theorem countLogOdds (k n : ℕ) (hk : k ≤ n) (hn : n ≠ 0) :
    Real.log (((3 : ℝ) / 4) ^ k * (2 : ℝ) ^ (n - k)) / n =
      ((k : ℝ) / n) * Real.log (3 / 4) + (1 - (k : ℝ) / n) * Real.log 2 := by
  have hn' : (n : ℝ) ≠ 0 := by exact_mod_cast hn
  rw [Real.log_mul (by positivity) (by positivity), Real.log_pow, Real.log_pow, Nat.cast_sub hk]
  field_simp
  <;> ring

theorem logOddsTransfer {u : ℕ → ℝ} (hu : Tendsto u atTop (𝓝 (1 / 2 : ℝ))) :
    Tendsto (fun n ↦ u n * Real.log (3 / 4) + (1 - u n) * Real.log 2)
      atTop (𝓝 (1 / 2 * Real.log (3 / 2))) := by
  have one : Tendsto (fun _ : ℕ ↦ (1 : ℝ)) atTop (𝓝 1) := tendsto_const_nhds
  have h := (hu.mul_const (Real.log (3 / 4))).add ((one.sub hu).mul_const (Real.log 2))
  have hlog : Real.log ((3 : ℝ) / 4) + Real.log 2 = Real.log (3 / 2) := by
    rw [← Real.log_mul (by norm_num) (by norm_num)]
    norm_num
  have c : (1 / 2 : ℝ) * Real.log (3 / 4) + (1 - 1 / 2) * Real.log 2 =
      (1 / 2) * Real.log (3 / 2) := by
    rw [← hlog]
    ring
  rw [← c]
  exact h

theorem logOddsLimitPositive : (0 : ℝ) < (1 / 2) * Real.log (3 / 2) :=
  mul_pos (by norm_num) (Real.log_pos (by norm_num))

theorem fairHeadFrequency {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (X : ℕ → Ω → Bool)
    (hint : Integrable (fun ω ↦ (hit X 0 ω : ℝ)) μ)
    (hind : Pairwise fun i j ↦ IndepFun (fun ω ↦ (hit X i ω : ℝ)) (fun ω ↦ (hit X j ω : ℝ)) μ)
    (hsame : ∀ i, IdentDistrib (fun ω ↦ (hit X i ω : ℝ)) (fun ω ↦ (hit X 0 ω : ℝ)) μ μ)
    (hfair : (∫ ω, (hit X 0 ω : ℝ) ∂μ) = 1 / 2) :
    ∀ᵐ ω ∂μ, Tendsto (fun n ↦ (heads X n ω : ℝ) / n) atTop (𝓝 (1 / 2)) := by
  have h := strong_law_ae_real (fun i ω ↦ (hit X i ω : ℝ)) hint hind hsame
  simpa only [heads, Nat.cast_sum, hfair] using h

theorem normalizedLogOddsLimit {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (X : ℕ → Ω → Bool)
    (hint : Integrable (fun ω ↦ (hit X 0 ω : ℝ)) μ)
    (hind : Pairwise fun i j ↦ IndepFun (fun ω ↦ (hit X i ω : ℝ)) (fun ω ↦ (hit X j ω : ℝ)) μ)
    (hsame : ∀ i, IdentDistrib (fun ω ↦ (hit X i ω : ℝ)) (fun ω ↦ (hit X 0 ω : ℝ)) μ μ)
    (hfair : (∫ ω, (hit X 0 ω : ℝ) ∂μ) = 1 / 2) :
    ∀ᵐ ω ∂μ, Tendsto (fun n ↦ Real.log (((3 : ℝ) / 4) ^ (heads X n ω) *
      (2 : ℝ) ^ (n - heads X n ω)) / n) atTop (𝓝 (1 / 2 * Real.log (3 / 2))) := by
  filter_upwards [fairHeadFrequency μ X hint hind hsame hfair] with ω hω
  apply (logOddsTransfer hω).congr'
  filter_upwards [eventually_ge_atTop (1 : ℕ)] with n hn
  exact (countLogOdds (heads X n ω) n (heads_le X n ω) (by omega)).symm

#print axioms heads_le
#print axioms countLogOdds
#print axioms logOddsTransfer
#print axioms logOddsLimitPositive
#print axioms fairHeadFrequency
#print axioms normalizedLogOddsLimit

end FFBBPMisspecifiedLimit
