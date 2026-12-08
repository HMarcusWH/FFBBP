import Mathlib.Probability.CondVar
import Mathlib.MeasureTheory.Measure.LogLikelihoodRatio

open MeasureTheory ProbabilityTheory
open scoped ENNReal ProbabilityTheory

namespace FFBBPAnalyticalHostedReview

/-- Equal full observation measures give a unit Bayes factor at almost every
observation under the common law, preserving positive prior odds. -/
theorem equalMeasuresOdds {Ω : Type*} [MeasurableSpace Ω]
    (μ ν : Measure Ω) [IsProbabilityMeasure μ] (equal : μ = ν)
    (priorOdds : ℝ) (hprior : 0 < priorOdds) :
    ∀ᵐ x ∂μ, μ.rnDeriv ν x = 1 ∧ 0 < priorOdds * (μ.rnDeriv ν x).toReal ∧
      priorOdds * (μ.rnDeriv ν x).toReal = priorOdds := by
  subst ν
  filter_upwards [μ.rnDeriv_self] with x hx
  change μ.rnDeriv μ x = 1 at hx
  simp [hx, hprior]

/-- Conditional total variance for nested information and a square-integrable
real random variable on one probability space. -/
theorem nestedConditionalVariance {Ω : Type*} [ambient : MeasurableSpace Ω]
    {coarse fine : MeasurableSpace Ω} (hcf : coarse ≤ fine) (hfa : fine ≤ ambient)
    (μ : Measure[ambient] Ω) [IsProbabilityMeasure μ] (X : Ω → ℝ) (hX : MemLp X 2 μ) :
    Var[X; μ | coarse] =ᵐ[μ]
      μ[Var[X; μ | fine] | coarse] + Var[μ[X | fine]; μ | coarse] := by
  have hm : MemLp (μ[X | fine]) 2 μ := hX.condExp one_le_two
  have v := condVar_ae_eq_condExp_sq_sub_sq_condExp (m₀ := ambient) (m := coarse) (μ := μ) (X := X) (hcf.trans hfa) hX
  have inner := condExp_congr_ae (μ := μ) (m := coarse)
    (condVar_ae_eq_condExp_sq_sub_sq_condExp (m₀ := ambient) (m := fine) (μ := μ) (X := X) hfa hX)
  have spread := condVar_ae_eq_condExp_sq_sub_sq_condExp (m₀ := ambient) (m := coarse) (μ := μ) (X := μ[X | fine]) (hcf.trans hfa) hm
  have squareIntegrable : Integrable (μ[X | fine] ^ 2) μ := hm.integrable_sq
  have diff := condExp_sub (μ := μ) (f := μ[X ^ 2 | fine]) (g := μ[X | fine] ^ 2)
    integrable_condExp squareIntegrable coarse
  have t1 := condExp_condExp_of_le (μ := μ) (f := X) hcf hfa
  have t2 := condExp_condExp_of_le (μ := μ) (f := X ^ 2) hcf hfa
  filter_upwards [v, inner, spread, diff, t1, t2] with x hv hi hs hd h1 h2
  simp only [Pi.sub_apply, Pi.add_apply, Pi.pow_apply] at *
  rw [hv, hi, hd, hs, h1, h2]
  ring

#print axioms equalMeasuresOdds
#print axioms nestedConditionalVariance

end FFBBPAnalyticalHostedReview
