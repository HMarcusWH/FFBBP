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

/-- Normalizing the two unnormalized weights `r` and `1`. -/
noncomputable def posteriorFromOdds (r : ℝ) : ℝ := r / (r + 1)

theorem posteriorFromDivergingOdds {r : ℕ → ℝ} (h : Tendsto r atTop atTop) :
    Tendsto (fun n ↦ posteriorFromOdds (r n)) atTop (𝓝 1) := by
  have invlim := tendsto_inv_atTop_zero.comp h
  have denlim : Tendsto (fun n ↦ 1 + (r n)⁻¹) atTop (𝓝 (1 + (0 : ℝ))) :=
    tendsto_const_nhds.add invlim
  have result := denlim.inv₀ (by norm_num)
  apply (show Tendsto (fun n ↦ (1 + (r n)⁻¹)⁻¹) atTop (𝓝 1) from by simpa using result).congr'
  filter_upwards [h.eventually_gt_atTop 0] with n hn
  unfold posteriorFromOdds
  field_simp

theorem balancedOdds (m : ℕ) :
    ((3 : ℝ) / 4) ^ m * 2 ^ m = ((3 : ℝ) / 2) ^ m := by
  rw [← mul_pow]
  norm_num

theorem balancedPosteriorLimit :
    Tendsto (fun m : ℕ ↦ posteriorFromOdds (((3 : ℝ) / 4) ^ m * 2 ^ m)) atTop (𝓝 1) := by
  simp only [balancedOdds]
  exact posteriorFromDivergingOdds (tendsto_pow_atTop_atTop_of_one_lt (by norm_num))

theorem misspecifiedParameterError : |(3 : ℝ) / 5 - 1 / 2| = 1 / 10 := by norm_num

/-- Only the eventual positive growth of the normalized log odds is needed. -/
theorem posteriorFromPositiveRate {r : ℕ → ℝ} (hr : ∀ n, 0 < r n) {c : ℝ} (hc : 0 < c)
    (hl : Tendsto (fun n : ℕ ↦ Real.log (r n) / n) atTop (𝓝 c)) :
    Tendsto (fun n ↦ posteriorFromOdds (r n)) atTop (𝓝 1) := by
  have logs : Tendsto (fun n ↦ Real.log (r n)) atTop atTop := by
    apply (hl.pos_mul_atTop hc (tendsto_natCast_atTop_atTop (R := ℝ))).congr'
    filter_upwards [eventually_ge_atTop (1 : ℕ)] with n hn
    have hn' : (n : ℝ) ≠ 0 := by exact_mod_cast (show n ≠ 0 by omega)
    exact div_mul_cancel₀ _ hn'
  apply posteriorFromDivergingOdds
  simpa only [Function.comp_def, Real.exp_log (hr _)] using Real.tendsto_exp_atTop.comp logs

theorem almostSurePosteriorConcentration {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (X : ℕ → Ω → Bool)
    (hint : Integrable (fun ω ↦ (hit X 0 ω : ℝ)) μ)
    (hind : Pairwise fun i j ↦ IndepFun (fun ω ↦ (hit X i ω : ℝ)) (fun ω ↦ (hit X j ω : ℝ)) μ)
    (hsame : ∀ i, IdentDistrib (fun ω ↦ (hit X i ω : ℝ)) (fun ω ↦ (hit X 0 ω : ℝ)) μ μ)
    (hfair : (∫ ω, (hit X 0 ω : ℝ) ∂μ) = 1 / 2) :
    ∀ᵐ ω ∂μ, Tendsto (fun n ↦ posteriorFromOdds (((3 : ℝ) / 4) ^ (heads X n ω) *
      (2 : ℝ) ^ (n - heads X n ω))) atTop (𝓝 1) := by
  filter_upwards [normalizedLogOddsLimit μ X hint hind hsame hfair] with ω hω
  exact posteriorFromPositiveRate (fun n ↦ by positivity) logOddsLimitPositive hω

#print axioms posteriorFromDivergingOdds
#print axioms balancedOdds
#print axioms balancedPosteriorLimit
#print axioms misspecifiedParameterError
#print axioms posteriorFromPositiveRate
#print axioms almostSurePosteriorConcentration

/-- Probability of the particular observed word with the given symbol counts. -/
noncomputable def wordLikelihood (p : ℝ) (heads tails : ℕ) : ℝ :=
  p ^ heads * (1 - p) ^ tails

theorem candidateLikelihoodRatio (k t : ℕ) :
    wordLikelihood (3 / 5) k t / wordLikelihood (4 / 5) k t =
      ((3 : ℝ) / 4) ^ k * 2 ^ t := by
  unfold wordLikelihood
  rw [mul_div_mul_comm, ← div_pow, ← div_pow]
  norm_num

/-- Two equal positive prior weights cancel from this two-candidate posterior. -/
theorem normalizedCandidateLikelihood (k t : ℕ) :
    wordLikelihood (3 / 5) k t / (wordLikelihood (3 / 5) k t + wordLikelihood (4 / 5) k t) =
      posteriorFromOdds (((3 : ℝ) / 4) ^ k * 2 ^ t) := by
  rw [← candidateLikelihoodRatio]
  have pos : 0 < wordLikelihood (4 / 5) k t := by
    unfold wordLikelihood
    positivity
  unfold posteriorFromOdds
  field_simp

theorem almostSureNormalizedCandidatePosterior {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (X : ℕ → Ω → Bool)
    (hint : Integrable (fun ω ↦ (hit X 0 ω : ℝ)) μ)
    (hind : Pairwise fun i j ↦ IndepFun (fun ω ↦ (hit X i ω : ℝ)) (fun ω ↦ (hit X j ω : ℝ)) μ)
    (hsame : ∀ i, IdentDistrib (fun ω ↦ (hit X i ω : ℝ)) (fun ω ↦ (hit X 0 ω : ℝ)) μ μ)
    (hfair : (∫ ω, (hit X 0 ω : ℝ) ∂μ) = 1 / 2) :
    ∀ᵐ ω ∂μ, Tendsto (fun n ↦
      let k := heads X n ω
      let t := n - k
      wordLikelihood (3 / 5) k t / (wordLikelihood (3 / 5) k t + wordLikelihood (4 / 5) k t))
        atTop (𝓝 1) := by
  simpa only [normalizedCandidateLikelihood] using almostSurePosteriorConcentration μ X hint hind hsame hfair

#print axioms candidateLikelihoodRatio
#print axioms normalizedCandidateLikelihood
#print axioms almostSureNormalizedCandidatePosterior

end FFBBPMisspecifiedLimit
