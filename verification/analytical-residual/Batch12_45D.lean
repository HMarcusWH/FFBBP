import Mathlib.InformationTheory.KullbackLeibler.Basic
import Mathlib.MeasureTheory.Measure.Decomposition.RadonNikodym

/-! Abstract measure-theoretic correspondence only. No operational
model, inference routine, or import into the accepted strict root. -/

open MeasureTheory InformationTheory
open scoped ENNReal

namespace FFBBPAnalyticalResidualD

/-- Two measurable density versions representing equal measures relative
to the same sigma-finite reference agree reference-almost everywhere. -/
theorem equalDensityVersions {Ω : Type*} [MeasurableSpace Ω]
    (ξ : Measure Ω) [SigmaFinite ξ] (f g : Ω → ℝ≥0∞)
    (hf : Measurable f) (hg : Measurable g)
    (equal : ξ.withDensity f = ξ.withDensity g) :
    f =ᵐ[ξ] g := by
  have h₁ := Measure.rnDeriv_withDensity ξ hf
  have h₂ := Measure.rnDeriv_withDensity ξ hg
  rw [equal] at h₁
  exact h₁.symm.trans h₂

/-- The density of a finite probability measure is strictly positive
and finite almost everywhere under that probability measure itself.
The reference law need not be a probability measure. -/
theorem commonDensityPositiveFinite {Ω : Type*} [MeasurableSpace Ω]
    (μ ξ : Measure Ω) [IsProbabilityMeasure μ] [SigmaFinite ξ]
    (f : Ω → ℝ≥0∞) (hf : Measurable f)
    (represented : ξ.withDensity f = μ) :
    ∀ᵐ x ∂μ, 0 < f x ∧ f x < ∞ := by
  have ac : μ ≪ ξ := by
    rw [← represented]
    exact withDensity_absolutelyContinuous _ _
  have hv := Measure.rnDeriv_withDensity ξ hf
  rw [represented] at hv
  filter_upwards [ac hv, Measure.rnDeriv_pos ac,
    ac (Measure.rnDeriv_lt_top μ ξ)] with x he hp ht
  exact ⟨he ▸ hp, he ▸ ht⟩

/-- M01.02: arbitrary measurable common-reference versions give
identical positive finite densities under the common observation law.
Their real likelihood ratio is one and positive prior odds are unchanged.
Zero-density reference histories are not assigned a ratio. -/
theorem equalDensityVersionsPreserveOdds {Ω : Type*} [MeasurableSpace Ω]
    (μ ν ξ : Measure Ω) [IsProbabilityMeasure μ] [SigmaFinite ξ]
    (equal : μ = ν) (f g : Ω → ℝ≥0∞)
    (hf : Measurable f) (hg : Measurable g)
    (repF : ξ.withDensity f = μ) (repG : ξ.withDensity g = ν)
    (odds : ℝ) (hOdds : 0 < odds) :
    ∀ᵐ x ∂μ, f x = g x ∧ 0 < f x ∧ f x < ∞ ∧
      (f x).toReal / (g x).toReal = 1 ∧
      odds * ((f x).toReal / (g x).toReal) = odds ∧
      0 < odds * ((f x).toReal / (g x).toReal) := by
  have ac : μ ≪ ξ := by
    rw [← repF]
    exact withDensity_absolutelyContinuous _ _
  have eqD := equalDensityVersions ξ f g hf hg
    (repF.trans (equal.trans repG.symm))
  filter_upwards [ac eqD, commonDensityPositiveFinite μ ξ f hf repF]
    with x he hp
  have hpos : 0 < (f x).toReal :=
    ENNReal.toReal_pos (ne_of_gt hp.1) (ne_of_lt hp.2)
  have ratio : (f x).toReal / (g x).toReal = 1 := by
    rw [← he]
    exact div_self (ne_of_gt hpos)
  refine ⟨he, hp.1, hp.2, ratio, ?_, ?_⟩
  · rw [ratio, mul_one]
  · rwa [ratio, mul_one]

/-- Distinct real Dirac measures fail absolute continuity in the
specified direction: the singleton carrying the first law has zero
mass under the second. -/
theorem distinctDiracNotAC {x y : ℝ} (hne : x ≠ y) :
    ¬ Measure.dirac x ≪ Measure.dirac y := by
  intro ac
  have null : Measure.dirac y ({x} : Set ℝ) = 0 := by
    simp [Set.indicator, hne.symm]
  have impossible := ac null
  simp at impossible

/-- A12: this uses Mathlib's actual extended-real KL divergence,
not the finite interior Bernoulli formula or ENNReal.toReal. -/
theorem distinctDiracKLTop {x y : ℝ} (hne : x ≠ y) :
    klDiv (Measure.dirac x) (Measure.dirac y) = ∞ :=
  klDiv_of_not_ac (distinctDiracNotAC hne)

theorem distinctDiracKLBothDirections {x y : ℝ} (hne : x ≠ y) :
    klDiv (Measure.dirac x) (Measure.dirac y) = ∞ ∧
    klDiv (Measure.dirac y) (Measure.dirac x) = ∞ :=
  ⟨distinctDiracKLTop hne, distinctDiracKLTop hne.symm⟩

end FFBBPAnalyticalResidualD

#print axioms FFBBPAnalyticalResidualD.equalDensityVersions
#print axioms FFBBPAnalyticalResidualD.commonDensityPositiveFinite
#print axioms FFBBPAnalyticalResidualD.equalDensityVersionsPreserveOdds
#print axioms FFBBPAnalyticalResidualD.distinctDiracNotAC
#print axioms FFBBPAnalyticalResidualD.distinctDiracKLTop
#print axioms FFBBPAnalyticalResidualD.distinctDiracKLBothDirections
