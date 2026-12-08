import Mathlib.Probability.Kernel.Disintegration.Unique
import Mathlib.MeasureTheory.Measure.Typeclasses.Probability
import Mathlib.MeasureTheory.Measure.Dirac.Def

open MeasureTheory ProbabilityTheory Set
open scoped ENNReal MeasureTheory ProbabilityTheory

namespace FFBBPAnalyticalHostedReview

/-- M02.04. The two conditional future kernels can be arbitrary versions
    disintegrating their respective history/future laws. Equal joint laws
    imply equality of the kernels as measures for almost every history. -/
theorem commonJointConditionalKernels {H F : Type*} [MeasurableSpace H] [MeasurableSpace F]
    [StandardBorelSpace F] [Nonempty F] (ρ σ : Measure (H × F))
    [IsProbabilityMeasure ρ] [IsProbabilityMeasure σ] (joint : ρ = σ)
    (κ η : Kernel H F) [IsMarkovKernel κ] [IsMarkovKernel η]
    (hκ : ρ = ρ.fst ⊗ₘ κ) (hη : σ = σ.fst ⊗ₘ η) :
    ∀ᵐ h ∂ρ.fst, κ h = η h := by
  have shared : ρ = ρ.fst ⊗ₘ η := by simpa only [joint] using hη
  have left := eq_condKernel_of_measure_eq_compProd κ hκ
  have right := eq_condKernel_of_measure_eq_compProd η shared
  filter_upwards [left, right] with h hl hr
  exact hl.trans hr.symm

/-- M08.02. Truncated subtraction on ℝ≥0∞ expresses the nonnegative
    Fréchet lower bound for arbitrary measurable events. -/
theorem frechetEventBounds {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (A B : Set Ω)
    (hB : MeasurableSet B) :
    μ A + μ B - 1 ≤ μ (A ∩ B) ∧ μ (A ∩ B) ≤ min (μ A) (μ B) := by
  constructor
  · apply tsub_le_iff_right.mpr
    calc
      μ A + μ B = μ (A ∪ B) + μ (A ∩ B) := (measure_union_add_inter A hB).symm
      _ ≤ 1 + μ (A ∩ B) := add_le_add (show μ (A ∪ B) ≤ 1 from prob_le_one) le_rfl
      _ = _ := add_comm _ _
  · exact le_min (measure_mono inter_subset_left) (measure_mono inter_subset_right)

/-- With two half-probability events, every overlap in [0,1/2] is attained.
    The four atoms carry weights t, 1/2 − t, 1/2 − t, t. -/
theorem halfMarginalOverlapAttained (t : ℝ≥0∞) (ht : t ≤ 1 / 2) :
    ∃ (μ : Measure (Bool × Bool)) (A B : Set (Bool × Bool)),
      IsProbabilityMeasure μ ∧ MeasurableSet A ∧ MeasurableSet B ∧
      μ A = 1 / 2 ∧ μ B = 1 / 2 ∧ μ (A ∩ B) = t := by
  classical
  let A : Set (Bool × Bool) := {p | p.1 = true}
  let B : Set (Bool × Bool) := {p | p.2 = true}
  let r := 1 / 2 - t
  let μ : Measure (Bool × Bool) :=
    t • Measure.dirac (true, true) + r • Measure.dirac (true, false) +
      r • Measure.dirac (false, true) + t • Measure.dirac (false, false)
  have pair : t + r = 1 / 2 := add_tsub_cancel_of_le ht
  have total : t + r + r + t = 1 := calc
    _ = (t + r) + (t + r) := by ac_rfl
    _ = 1 := by rw [pair]; exact ENNReal.add_halves 1
  refine ⟨μ, A, B, ⟨?_⟩, ?_, ?_, ?_, ?_, ?_⟩
  · simpa [μ, Measure.add_apply, Measure.smul_apply] using total
  · exact measurable_fst (measurableSet_singleton true)
  · exact measurable_snd (measurableSet_singleton true)
  · simpa [μ, A, Measure.add_apply, Measure.smul_apply, Measure.dirac_apply, Set.indicator] using pair
  · simpa [μ, B, Measure.add_apply, Measure.smul_apply, Measure.dirac_apply, Set.indicator] using pair
  · simp [μ, A, B, Measure.add_apply, Measure.smul_apply, Measure.dirac_apply, Set.indicator]

#print axioms commonJointConditionalKernels
#print axioms frechetEventBounds
#print axioms halfMarginalOverlapAttained

end FFBBPAnalyticalHostedReview
