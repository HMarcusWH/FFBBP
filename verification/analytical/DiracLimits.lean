import Mathlib.MeasureTheory.Measure.DiracProba
import Mathlib.MeasureTheory.Integral.Lebesgue.Countable
import Mathlib.Analysis.SpecificLimits.Basic

open MeasureTheory Set Filter
open scoped ENNReal Topology

namespace FFBBPAnalyticalHostedReview.DiracLimits

/-- The probability convention for total variation, the supremum of
    the absolute probability gap over measurable events. On ℝ≥0∞ the
    maximum of the two truncated differences is the absolute gap. -/
noncomputable def eventTV (μ ν : Measure ℝ) : ℝ≥0∞ :=
  ⨆ (s : Set ℝ) (_ : MeasurableSet s), max (μ s - ν s) (ν s - μ s)

theorem diracEventTV {x y : ℝ} (hne : x ≠ y) :
    eventTV (Measure.dirac x) (Measure.dirac y) = 1 := by
  apply le_antisymm
  · exact iSup₂_le fun s _ => max_le
      ((tsub_le_self.trans (prob_le_one (μ := Measure.dirac x) (s := s))))
      ((tsub_le_self.trans (prob_le_one (μ := Measure.dirac y) (s := s))))
  · unfold eventTV
    apply le_iSup₂_of_le ({x} : Set ℝ) (measurableSet_singleton x)
    simp [Set.indicator, hne.symm]

theorem diracNotAbsolutelyContinuous {x y : ℝ} (hne : x ≠ y) :
    ¬ Measure.dirac x ≪ Measure.dirac y := by
  intro ac
  have null : Measure.dirac y ({x} : Set ℝ) = 0 := by
    simp [Set.indicator, hne.symm]
  have impossible := ac null
  simp at impossible

/-- The defining primal Wasserstein-1 infimum over every Borel coupling
    with the stipulated two pushforward marginals. The cost is the
    extended distance integral, which on the real line is |x − y|. -/
noncomputable def wassersteinOne (μ ν : Measure ℝ) : ℝ≥0∞ :=
  ⨅ γ : {γ : Measure (ℝ × ℝ) // γ.map Prod.fst = μ ∧ γ.map Prod.snd = ν},
    ∫⁻ z, edist z.1 z.2 ∂γ.val

/-- Both marginals being point masses forces every admissible coupling
    to be concentrated at their ordered pair. Its transport cost and
    hence the infimum equal the distance between the two points. -/
theorem diracWassersteinOne (x y : ℝ) :
    wassersteinOne (Measure.dirac x) (Measure.dirac y) = edist x y := by
  let coupling := {γ : Measure (ℝ × ℝ) //
    γ.map Prod.fst = Measure.dirac x ∧ γ.map Prod.snd = Measure.dirac y}
  let point : coupling := ⟨Measure.dirac (x,y),
    Measure.map_dirac' measurable_fst _, Measure.map_dirac' measurable_snd _⟩
  apply le_antisymm
  · exact (iInf_le (fun γ : coupling => ∫⁻ z, edist z.1 z.2 ∂γ.val) point).trans
      (lintegral_dirac (x,y) (fun z => edist z.1 z.2)).le
  · apply le_iInf
    intro γ
    have fstAE : ∀ᵐ z ∂γ.val, z.1 = x := by
      apply ae_of_ae_map measurable_fst.aemeasurable (p := fun t => t = x)
      rw [γ.property.1]
      exact (ae_dirac_iff (measurableSet_singleton x)).mpr rfl
    have sndAE : ∀ᵐ z ∂γ.val, z.2 = y := by
      apply ae_of_ae_map measurable_snd.aemeasurable (p := fun t => t = y)
      rw [γ.property.2]
      exact (ae_dirac_iff (measurableSet_singleton y)).mpr rfl
    have mass : γ.val univ = 1 := by
      have h := congrArg (fun m : Measure ℝ => m univ) γ.property.1
      simpa only [Measure.map_apply measurable_fst MeasurableSet.univ, preimage_univ,
        measure_univ] using h
    calc
      edist x y = ∫⁻ (_ : ℝ × ℝ), edist x y ∂γ.val := by rw [lintegral_const, mass, mul_one]
      _ ≤ ∫⁻ z, edist z.1 z.2 ∂γ.val := by
        apply lintegral_mono_ae
        filter_upwards [fstAE, sndAE] with z hx hy
        rw [hx, hy]

noncomputable def pointAt (n : ℕ) : ℝ := 1 / ((n : ℝ) + 1)

/-- M05.02. The sequence converges weakly in the topology of probability
    measures and in Wasserstein-1. Every term stays one unit away in
    event-total-variation distance and fails domination in both directions. -/
theorem sequenceLimits :
    Tendsto (fun n => diracProba (pointAt n)) atTop (𝓝 (diracProba (0 : ℝ))) ∧
    (∀ n, eventTV (Measure.dirac (pointAt n)) (Measure.dirac 0) = 1 ∧
      ¬ (Measure.dirac (pointAt n) ≪ Measure.dirac 0) ∧
      ¬ (Measure.dirac (0 : ℝ) ≪ Measure.dirac (pointAt n))) ∧
    Tendsto (fun n => wassersteinOne (Measure.dirac (pointAt n)) (Measure.dirac 0))
      atTop (𝓝 0) := by
  have tend : Tendsto pointAt atTop (𝓝 (0 : ℝ)) := tendsto_one_div_add_atTop_nhds_zero_nat
  refine ⟨continuous_diracProba.continuousAt.tendsto.comp tend, ?_, ?_⟩
  · intro n
    have h : pointAt n ≠ 0 := by unfold pointAt; positivity
    exact ⟨diracEventTV h, diracNotAbsolutelyContinuous h, diracNotAbsolutelyContinuous h.symm⟩
  · simp only [diracWassersteinOne]
    have constZero : Tendsto (fun _ : ℕ => (0 : ℝ)) atTop (𝓝 0) := tendsto_const_nhds
    simpa only [edist_self] using tend.edist constZero

#print axioms diracEventTV
#print axioms diracNotAbsolutelyContinuous
#print axioms diracWassersteinOne
#print axioms sequenceLimits

end FFBBPAnalyticalHostedReview.DiracLimits
