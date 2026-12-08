import Mathlib.MeasureTheory.Integral.Lebesgue.Basic
import Mathlib.MeasureTheory.Measure.Typeclasses.Probability
import Mathlib.Topology.EMetricSpace.Diam

open MeasureTheory Set
open scoped ENNReal

namespace FFBBPAnalyticalHostedReview

/-- M15.02 under a single probability measure. Both endpoint inclusion
    events and the actual random extended diameter are measurable. The
    bounds use truncated subtraction, so the useful range is 2α < 1.
    No integrability or boundedness premise is needed. -/
theorem measurableConfidenceDiameter {Ω V : Type*}
    [MeasurableSpace Ω] [PseudoEMetricSpace V] (μ : Measure Ω) [IsProbabilityMeasure μ]
    (C : Ω → Set V) (a b : V) (α : ℝ≥0∞)
    (ha : MeasurableSet {ω | a ∈ C ω}) (hb : MeasurableSet {ω | b ∈ C ω})
    (hd : Measurable (fun ω => Metric.ediam (C ω)))
    (hca : 1 - α ≤ μ {ω | a ∈ C ω}) (hcb : 1 - α ≤ μ {ω | b ∈ C ω}) :
    1 - 2 * α ≤ μ {ω | edist a b ≤ Metric.ediam (C ω)} ∧
    (1 - 2 * α) * edist a b ≤ ∫⁻ ω, Metric.ediam (C ω) ∂μ := by
  classical
  let A := {ω | a ∈ C ω}
  let B := {ω | b ∈ C ω}
  let T := {ω | edist a b ≤ Metric.ediam (C ω)}
  have hT : MeasurableSet T := measurableSet_le measurable_const hd
  have miss {S : Set Ω} (hs : MeasurableSet S) (hc : 1 - α ≤ μ S) : μ Sᶜ ≤ α := by
    rw [prob_compl_eq_one_sub hs]
    exact tsub_le_iff_right.mpr (by simpa only [add_comm] using tsub_le_iff_right.mp hc)
  have unionBound : μ (Aᶜ ∪ Bᶜ) ≤ 2 * α := by
    calc
      μ (Aᶜ ∪ Bᶜ) ≤ μ Aᶜ + μ Bᶜ := measure_union_le _ _
      _ ≤ α + α := add_le_add (miss ha hca) (miss hb hcb)
      _ = _ := (two_mul _).symm
  have inside : (Aᶜ ∪ Bᶜ)ᶜ ⊆ T := by
    intro ω hω
    simp only [compl_union, compl_compl, mem_inter_iff] at hω
    exact Metric.edist_le_ediam_of_mem hω.1 hω.2
  have tail : 1 - 2 * α ≤ μ T := calc
    _ ≤ 1 - μ (Aᶜ ∪ Bᶜ) := tsub_le_tsub_left unionBound 1
    _ = μ (Aᶜ ∪ Bᶜ)ᶜ := (prob_compl_eq_one_sub (ha.compl.union hb.compl)).symm
    _ ≤ μ T := measure_mono inside
  refine ⟨tail, ?_⟩
  calc
    (1 - 2 * α) * edist a b ≤ μ T * edist a b := mul_le_mul_of_nonneg_right tail zero_le
    _ = edist a b * μ T := mul_comm _ _
    _ = ∫⁻ ω, T.indicator (fun _ => edist a b) ω ∂μ := (lintegral_indicator_const hT _).symm
    _ ≤ ∫⁻ ω, Metric.ediam (C ω) ∂μ := by
      apply lintegral_mono
      intro ω
      by_cases h : ω ∈ T
      · rw [indicator_of_mem h]
        exact show edist a b ≤ Metric.ediam (C ω) from h
      · simp only [indicator_of_notMem h, zero_le]

#print axioms measurableConfidenceDiameter

end FFBBPAnalyticalHostedReview
