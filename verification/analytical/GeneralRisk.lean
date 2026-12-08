import Mathlib.MeasureTheory.Integral.Lebesgue.Add
import Mathlib.MeasureTheory.Integral.Lebesgue.Map
import Mathlib.MeasureTheory.Measure.Typeclasses.Probability
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

open MeasureTheory Set
open scoped ENNReal

namespace FFBBPAnalyticalHostedReview.GeneralRisk

/-- Squared-error risk as a nonnegative extended integral.
    Finite second moments of the estimator are unnecessary. -/
noncomputable def squaredRisk {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) (X : Ω → ℝ) (a : ℝ) : ℝ≥0∞ :=
  ∫⁻ ω, ENNReal.ofReal ((X ω - a) ^ 2) ∂μ

private theorem measurableLoss {Ω : Type*} [MeasurableSpace Ω]
    {X : Ω → ℝ} (hX : Measurable X) (a : ℝ) :
    Measurable fun ω => ENNReal.ofReal ((X ω - a) ^ 2) :=
  ENNReal.measurable_ofReal.comp ((hX.sub measurable_const).pow_const 2)

/-- M01.03 for unrestricted measurable real estimators and common
    observation measure. Infinite risk at either endpoint is allowed. -/
theorem commonLawSquaredRisk {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (X : Ω → ℝ) (hX : Measurable X) (a b : ℝ) :
    ENNReal.ofReal ((a - b) ^ 2 / 4) ≤ max (squaredRisk μ X a) (squaredRisk μ X b) := by
  let c := ENNReal.ofReal ((a - b) ^ 2 / 4)
  have hc : 0 ≤ (a - b) ^ 2 / 4 := by positivity
  have point (x : ℝ) :
      c + c ≤ ENNReal.ofReal ((x - a) ^ 2) + ENNReal.ofReal ((x - b) ^ 2) := by
    change ENNReal.ofReal ((a - b) ^ 2 / 4) + _ ≤ _
    rw [← ENNReal.ofReal_add hc hc, ← ENNReal.ofReal_add (sq_nonneg _) (sq_nonneg _)]
    exact ENNReal.ofReal_le_ofReal (by nlinarith only [sq_nonneg (2 * x - a - b)])
  have lower : c + c ≤ squaredRisk μ X a + squaredRisk μ X b := calc
    c + c = ∫⁻ (_ : Ω), c + c ∂μ := by simp
    _ ≤ ∫⁻ ω, ENNReal.ofReal ((X ω - a) ^ 2) + ENNReal.ofReal ((X ω - b) ^ 2) ∂μ :=
      lintegral_mono fun ω => point (X ω)
    _ = _ := lintegral_add_left (measurableLoss hX a) _
  by_contra! h
  have both := max_lt_iff.mp h
  exact (not_lt_of_ge lower) (ENNReal.add_lt_add both.1 both.2)

/-- Transport the result from equal full observation laws on two
    possibly different model spaces to the risks of the same estimator. -/
theorem equalObservationLawsSquaredRisk {Ω₁ Ω₂ Y : Type*}
    [MeasurableSpace Ω₁] [MeasurableSpace Ω₂] [MeasurableSpace Y]
    (μ : Measure Ω₁) (ν : Measure Ω₂) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    (O₁ : Ω₁ → Y) (O₂ : Ω₂ → Y) (h₁ : Measurable O₁) (h₂ : Measurable O₂)
    (same : μ.map O₁ = ν.map O₂) (X : Y → ℝ) (hX : Measurable X) (a b : ℝ) :
    ENNReal.ofReal ((a - b) ^ 2 / 4) ≤
      max (squaredRisk μ (X ∘ O₁) a) (squaredRisk ν (X ∘ O₂) b) := by
  have left : squaredRisk (μ.map O₁) X a = squaredRisk μ (X ∘ O₁) a :=
    lintegral_map (measurableLoss hX a) h₁
  have right : squaredRisk (ν.map O₂) X b = squaredRisk ν (X ∘ O₂) b :=
    lintegral_map (measurableLoss hX b) h₂
  rw [← left, ← right, ← same]
  exact commonLawSquaredRisk (μ.map O₁) X hX a b

/-- M10.01. The constant midpoint has equal risk at both endpoints. -/
theorem midpointAttainsBoth {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (a b : ℝ) :
    squaredRisk μ (fun _ => (a + b) / 2) a = ENNReal.ofReal ((a - b) ^ 2 / 4) ∧
    squaredRisk μ (fun _ => (a + b) / 2) b = ENNReal.ofReal ((a - b) ^ 2 / 4) := by
  have ha : ((a + b) / 2 - a) ^ 2 = (a - b) ^ 2 / 4 := by ring
  have hb : ((a + b) / 2 - b) ^ 2 = (a - b) ^ 2 / 4 := by ring
  simp [squaredRisk, ha, hb]

/-- The two-model minimax value is the infimum over all measurable
    real-valued estimators of the maximum of the two actual risks. -/
theorem minimaxSquaredRisk {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (a b : ℝ) :
    (⨅ X : {X : Ω → ℝ // Measurable X}, max (squaredRisk μ X.val a) (squaredRisk μ X.val b))
      = ENNReal.ofReal ((a - b) ^ 2 / 4) := by
  apply le_antisymm
  · have ⟨ha, hb⟩ := midpointAttainsBoth μ a b
    apply iInf_le_of_le ⟨fun _ => (a + b) / 2, measurable_const⟩
    exact max_le ha.le hb.le
  · exact le_iInf fun X => commonLawSquaredRisk μ X.val X.property a b

#print axioms commonLawSquaredRisk
#print axioms equalObservationLawsSquaredRisk
#print axioms midpointAttainsBoth
#print axioms minimaxSquaredRisk

end FFBBPAnalyticalHostedReview.GeneralRisk
