import Mathlib.MeasureTheory.Measure.Decomposition.Hahn
import Mathlib.MeasureTheory.Measure.Typeclasses.Probability
import Mathlib.MeasureTheory.Integral.Bochner.Set
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity

/-! M12 on arbitrary measurable observation spaces. Total variation is the
supremum of the absolute discrepancies on measurable events, with the
probability normalization taking values from zero to one. -/

open Filter MeasureTheory
open scoped BigOperators Topology

namespace FFBBPGeneralMinimax

variable {Ω : Type*} [MeasurableSpace Ω]

noncomputable def eventVariation (μ ν : Measure Ω) : ℝ :=
  ⨆ s : {s : Set Ω // MeasurableSet s}, |μ.real s.val - ν.real s.val|

private theorem eventGapLe (μ ν : Measure Ω) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    (s : Set Ω) (hs : MeasurableSet s) : |μ.real s - ν.real s| ≤ eventVariation μ ν := by
  apply le_ciSup (f := fun t : {t : Set Ω // MeasurableSet t} ↦ |μ.real t.val - ν.real t.val|)
    (c := ⟨s, hs⟩)
  refine ⟨1, ?_⟩
  rintro _ ⟨t, rfl⟩
  have hm : μ.real t.val ≤ 1 := measureReal_le_one
  have hn : ν.real t.val ≤ 1 := measureReal_le_one
  have hm' := measureReal_nonneg (μ := μ) (s := t.val)
  have hn' := measureReal_nonneg (μ := ν) (s := t.val)
  exact abs_le.mpr ⟨by linarith, by linarith⟩

theorem eventVariationSymmetric (μ ν : Measure Ω) : eventVariation μ ν = eventVariation ν μ := by
  unfold eventVariation
  apply iSup_congr
  intro s
  exact abs_sub_comm _ _

private theorem scoreIntegrable (μ : Measure Ω) [IsProbabilityMeasure μ]
    {f : Ω → ℝ} (hf : Measurable f) (h0 : ∀ x, 0 ≤ f x) (h1 : ∀ x, f x ≤ 1) :
    Integrable f μ :=
  Integrable.of_bound hf.aestronglyMeasurable 1 <| Filter.Eventually.of_forall fun x ↦ by
    simpa only [Real.norm_eq_abs, abs_of_nonneg (h0 x)] using h1 x

/-- On one half of a Hahn decomposition compare the integrals of f. On the
other half compare the integrals of 1−f in the opposite order. -/
private theorem integralGapOneSided (μ ν : Measure Ω) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    {f : Ω → ℝ} (hf : Measurable f) (h0 : ∀ x, 0 ≤ f x) (h1 : ∀ x, f x ≤ 1) :
    (∫ x, f x ∂μ) - (∫ x, f x ∂ν) ≤ eventVariation μ ν := by
  obtain ⟨s, hs⟩ := exists_isHahnDecomposition μ ν
  have hm := scoreIntegrable μ hf h0 h1
  have hn := scoreIntegrable ν hf h0 h1
  have lower := integral_mono_measure hs.le_on (Filter.Eventually.of_forall h0) hn.integrableOn
  have upper := integral_mono_measure (f := fun x ↦ (1 : ℝ) - f x) hs.ge_on_compl
    (Filter.Eventually.of_forall fun x ↦ sub_nonneg.mpr (h1 x))
    ((integrable_const 1).sub hm.integrableOn)
  rw [integral_sub (integrable_const 1) hn.integrableOn,
      integral_sub (integrable_const 1) hm.integrableOn] at upper
  simp only [setIntegral_const, smul_eq_mul, mul_one] at upper
  have splitμ := integral_add_compl hs.measurableSet hm
  have splitν := integral_add_compl hs.measurableSet hn
  have gap := (le_abs_self (μ.real sᶜ - ν.real sᶜ)).trans
    (eventGapLe μ ν sᶜ hs.measurableSet.compl)
  linarith only [lower, upper, splitμ, splitν, gap]

theorem boundedScoreTV (μ ν : Measure Ω) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    {f : Ω → ℝ} (hf : Measurable f) (h0 : ∀ x, 0 ≤ f x) (h1 : ∀ x, f x ≤ 1) :
    |(∫ x, f x ∂μ) - (∫ x, f x ∂ν)| ≤ eventVariation μ ν := by
  have h := integralGapOneSided ν μ hf h0 h1
  rw [eventVariationSymmetric ν μ] at h
  exact abs_le.mpr ⟨by linarith, integralGapOneSided μ ν hf h0 h1⟩

theorem boundedScoreLimit (μ : ℕ → Measure Ω) [∀ n, IsProbabilityMeasure (μ n)]
    (ν : Measure Ω) [IsProbabilityMeasure ν] {f : Ω → ℝ}
    (hf : Measurable f) (h0 : ∀ x, 0 ≤ f x) (h1 : ∀ x, f x ≤ 1)
    (htv : Tendsto (fun n ↦ eventVariation (μ n) ν) atTop (𝓝 0)) :
    Tendsto (fun n ↦ ∫ x, f x ∂(μ n)) atTop (𝓝 (∫ x, f x ∂ν)) := by
  apply tendsto_iff_dist_tendsto_zero.mpr
  refine squeeze_zero (fun _ ↦ dist_nonneg) (fun n ↦ ?_) htv
  rw [Real.dist_eq]
  exact boundedScoreTV (μ n) ν hf h0 h1

structure Rule (Ω : Type*) [MeasurableSpace Ω] (k : ℕ) where
  assignment : Fin (k + 1) → Ω → ℝ
  measurable : ∀ i, Measurable (assignment i)
  nonnegative : ∀ i x, 0 ≤ assignment i x
  bounded : ∀ i x, assignment i x ≤ 1
  total : ∀ x, ∑ i, assignment i x = 1

noncomputable def correct {k : ℕ} (f : Rule Ω k) (μ : Measure Ω) (i : Fin (k + 1)) : ℝ :=
  ∫ x, f.assignment i x ∂μ

theorem correctTotal {k : ℕ} (f : Rule Ω k) (μ : Measure Ω) [IsProbabilityMeasure μ] :
    ∑ i, correct f μ i = 1 := by
  unfold correct
  rw [← integral_finsetSum Finset.univ (fun i _ ↦
    scoreIntegrable μ (f.measurable i) (f.nonnegative i) (f.bounded i))]
  simp [f.total]

private noncomputable def chance (k : ℕ) : ℝ := ((k + 1 : ℕ) : ℝ)⁻¹

private theorem chanceTotal (k : ℕ) : (∑ _i : Fin (k + 1), chance k) = 1 := by
  have hk : (((k + 1 : ℕ) : ℝ)) ≠ 0 := by positivity
  simp only [chance, Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul]
  exact mul_inv_cancel₀ hk

noncomputable def uniformRule (Ω : Type*) [MeasurableSpace Ω] (k : ℕ) : Rule Ω k where
  assignment := fun _ _ ↦ chance k
  measurable := fun _ ↦ measurable_const
  nonnegative := fun _ _ ↦ by unfold chance; positivity
  bounded := fun _ _ ↦ by
    unfold chance
    apply inv_le_one_of_one_le₀
    exact_mod_cast Nat.succ_le_succ (Nat.zero_le k)
  total := fun _ ↦ chanceTotal k

theorem uniformCorrect (k : ℕ) (μ : Measure Ω) [IsProbabilityMeasure μ] (i : Fin (k + 1)) :
    correct (uniformRule Ω k) μ i = ((k + 1 : ℕ) : ℝ)⁻¹ := by
  simp [correct, uniformRule, chance]

/-- Every label has a sequence of models converging in event total variation
to a single reference law. The least achievable uniform error bound over
the entire model family is attained by uniform random guessing. -/
theorem arbitraryObservationMinimax {Θ : Type*} (k : ℕ) (label : Θ → Fin (k + 1))
    (law : Θ → Measure Ω) [∀ θ, IsProbabilityMeasure (law θ)]
    (reference : Measure Ω) [IsProbabilityMeasure reference]
    (approx : ∀ i, ∃ seq : ℕ → Θ, (∀ n, label (seq n) = i) ∧
      Tendsto (fun n ↦ eventVariation (law (seq n)) reference) atTop (𝓝 0)) :
    IsLeast {r : ℝ | ∃ f : Rule Ω k, ∀ θ, 1 - correct f (law θ) (label θ) ≤ r}
      (1 - ((k + 1 : ℕ) : ℝ)⁻¹) := by
  constructor
  · exact ⟨uniformRule Ω k, fun θ ↦ le_of_eq (by rw [uniformCorrect])⟩
  · rintro r ⟨f, bound⟩
    have pooled : (∑ i, correct f reference i) ≤ ∑ _i : Fin (k + 1), chance k := by
      rw [correctTotal, chanceTotal]
    obtain ⟨i, _, hi⟩ := Finset.exists_le_of_sum_le Finset.univ_nonempty pooled
    obtain ⟨seq, belong, tv⟩ := approx i
    have lim := boundedScoreLimit (fun n ↦ law (seq n)) reference
      (f.measurable i) (f.nonnegative i) (f.bounded i) tv
    have lb : 1 - r ≤ correct f reference i := ge_of_tendsto' lim fun n ↦ by
      have h := bound (seq n)
      rw [belong] at h
      change 1 - r ≤ correct f (law (seq n)) i
      linarith
    change correct f reference i ≤ ((k + 1 : ℕ) : ℝ)⁻¹ at hi
    linarith only [hi, lb]

#print axioms eventVariationSymmetric
#print axioms boundedScoreTV
#print axioms boundedScoreLimit
#print axioms correctTotal
#print axioms uniformCorrect
#print axioms arbitraryObservationMinimax

end FFBBPGeneralMinimax
