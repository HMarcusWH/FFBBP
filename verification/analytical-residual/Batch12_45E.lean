import Mathlib.Probability.StrongLaw
import Mathlib.MeasureTheory.Integral.Bochner.Set
import Mathlib.Tactic.Linarith

/-! Batch 12.45E: standalone abstract Bernoulli and die examples.
The preceding fair-coin theorem and finite-sample variance proofs are
retained. This file closes their missing expectation and strong-law
correspondence on one repeated sequence, subject to native review. -/

open MeasureTheory ProbabilityTheory Filter Set
open scoped ENNReal ProbabilityTheory Topology BigOperators

namespace FFBBPAnalyticalResidualE

noncomputable section

/-- The same real indicator convention as the existing SamplingDeviation
review. No new model-specific interpretation of an event is supplied. -/
def trial {Ω : Type*} (A : Set Ω) : Ω → ℝ :=
  A.indicator (fun _ => 1)

theorem trialMeasurable {Ω : Type*} [MeasurableSpace Ω]
    {A : Set Ω} (hA : MeasurableSet A) : Measurable (trial A) :=
  measurable_const.indicator hA

theorem trialIntegrable {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] {A : Set Ω}
    (hA : MeasurableSet A) : Integrable (trial A) μ := by
  refine Integrable.of_bound (trialMeasurable hA).aestronglyMeasurable 1 ?_
  exact Filter.Eventually.of_forall fun ω => by
    classical
    by_cases h : ω ∈ A <;> simp [trial, h]

theorem trialMean {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) {A : Set Ω} (hA : MeasurableSet A) :
    (∫ ω, trial A ω ∂μ) = μ.real A :=
  integral_indicator_one hA

/-- All sample sizes refer to prefixes of the same sequence of events. -/
def empiricalProportion {Ω : Type*} (A : ℕ → Set Ω) (n : ℕ) (ω : Ω) : ℝ :=
  (∑ i ∈ Finset.range n, trial (A i) ω) / (n : ℝ)

def successCount {Ω : Type*} (A : ℕ → Set Ω) (n : ℕ) (ω : Ω) : ℕ :=
  ∑ i ∈ Finset.range n, (A i).indicator (fun _ => (1 : ℕ)) ω

/-- Exact count bridge. Lean's division is total at n=0; the probability
expectation theorem below is explicitly restricted to positive n. -/
theorem empiricalProportionAsCount {Ω : Type*}
    (A : ℕ → Set Ω) (n : ℕ) (ω : Ω) :
    empiricalProportion A n ω = (successCount A n ω : ℝ) / (n : ℝ) := by
  classical
  have each (i : ℕ) :
      trial (A i) ω = ((A i).indicator (fun _ => (1 : ℕ)) ω : ℝ) := by
    by_cases h : ω ∈ A i <;> simp [trial, h]
  unfold empiricalProportion successCount
  rw [Nat.cast_sum]
  exact congrArg (fun z : ℝ => z / (n : ℝ))
    (Finset.sum_congr rfl fun i _ => each i)

/-- Identical distributions of the real indicators imply equal success
probabilities. The equality is derived, not a second independent premise. -/
theorem commonTrialMass {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) (A : ℕ → Set Ω)
    (hA : ∀ i, MeasurableSet (A i))
    (hsame : ∀ i, IdentDistrib (trial (A i)) (trial (A 0)) μ μ)
    (i : ℕ) : μ.real (A i) = μ.real (A 0) := by
  calc
    μ.real (A i) = ∫ ω, trial (A i) ω ∂μ := (trialMean μ (hA i)).symm
    _ = ∫ ω, trial (A 0) ω ∂μ := (hsame i).integral_eq
    _ = μ.real (A 0) := trialMean μ (hA 0)

/-- M15.01, finite mean component. Equal marginal probabilities suffice;
independence is not required for this expectation identity. -/
theorem empiricalProportionMean {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (A : ℕ → Set Ω)
    (hA : ∀ i, MeasurableSet (A i)) (p : ℝ)
    (mass : ∀ i, μ.real (A i) = p) (n : ℕ) (hn : 0 < n) :
    (∫ ω, empiricalProportion A n ω ∂μ) = p := by
  have each (i : ℕ) : (∫ ω, trial (A i) ω ∂μ) = p :=
    (trialMean μ (hA i)).trans (mass i)
  have hn' : (n : ℝ) ≠ 0 := Nat.cast_ne_zero.mpr (Nat.ne_of_gt hn)
  unfold empiricalProportion
  rw [integral_div, integral_finsetSum (Finset.range n)
    (fun i _ => trialIntegrable μ (hA i))]
  simp only [each, Finset.sum_const, Finset.card_range, nsmul_eq_mul]
  exact (div_eq_iff hn').2 (mul_comm _ _)

/-- General fixed-p strong law for measurable zero-one observations
on one probability space. Pairwise independence and identical
distribution are explicit; integrability follows from boundedness. -/
theorem empiricalProportionStrongLaw {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (A : ℕ → Set Ω)
    (hA : ∀ i, MeasurableSet (A i))
    (hind : Pairwise fun i j => IndepFun (trial (A i)) (trial (A j)) μ)
    (hsame : ∀ i, IdentDistrib (trial (A i)) (trial (A 0)) μ μ)
    (p : ℝ) (mass : μ.real (A 0) = p) :
    ∀ᵐ ω ∂μ, Tendsto (fun n => empiricalProportion A n ω)
      atTop (𝓝 p) := by
  have h := strong_law_ae_real (fun i => trial (A i))
    (trialIntegrable μ (hA 0)) hind hsame
  simpa only [empiricalProportion, trialMean μ (hA 0), mass] using h

/-- Combine the finite expectation and the genuine almost-sure limit
without substituting convergence of variance for the strong law.
The population probability includes both degenerate endpoints. -/
theorem bernoulliMeanAndStrongLaw {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (A : ℕ → Set Ω)
    (hA : ∀ i, MeasurableSet (A i))
    (hind : Pairwise fun i j => IndepFun (trial (A i)) (trial (A j)) μ)
    (hsame : ∀ i, IdentDistrib (trial (A i)) (trial (A 0)) μ μ)
    (p : ℝ) (mass : μ.real (A 0) = p) :
    p ∈ Set.Icc (0 : ℝ) 1 ∧
    (∀ n : ℕ, 0 < n → (∫ ω, empiricalProportion A n ω ∂μ) = p) ∧
    (∀ᵐ ω ∂μ, Tendsto (fun n => empiricalProportion A n ω) atTop (𝓝 p)) := by
  have hmass (i : ℕ) : μ.real (A i) = p :=
    (commonTrialMass μ A hA hsame i).trans mass
  have bounds : p ∈ Set.Icc (0 : ℝ) 1 := by
    rw [← mass]
    exact ⟨measureReal_nonneg, measureReal_le_one⟩
  exact ⟨bounds, fun n hn => empiricalProportionMean μ A hA p hmass n hn,
    empiricalProportionStrongLaw μ A hA hind hsame p mass⟩

/-- A17: in the fixed abstract coin example, a positive limit
lies strictly above the fair-coin value. No uniform rate or
finite-horizon guarantee is asserted. -/
theorem fixedPositiveBiasEventuallyAbove {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (A : ℕ → Set Ω)
    (hA : ∀ i, MeasurableSet (A i))
    (hind : Pairwise fun i j => IndepFun (trial (A i)) (trial (A j)) μ)
    (hsame : ∀ i, IdentDistrib (trial (A i)) (trial (A 0)) μ μ)
    (t : ℝ) (ht : t ∈ Set.Ioc (0 : ℝ) (1/4))
    (mass : μ.real (A 0) = 1/2 + t) :
    ∀ᵐ ω ∂μ, ∀ᶠ n in atTop, 1/2 < empiricalProportion A n ω := by
  filter_upwards [empiricalProportionStrongLaw μ A hA hind hsame
    (1/2 + t) mass] with ω hω
  exact (tendsto_order.1 hω).1 (1/2) (by linarith only [ht.1])

/-- The other fixed direction of the stipulated coin family.
The previous uniform impossibility result remains unchanged. -/
theorem fixedNegativeBiasEventuallyBelow {Ω : Type*} [MeasurableSpace Ω]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (A : ℕ → Set Ω)
    (hA : ∀ i, MeasurableSet (A i))
    (hind : Pairwise fun i j => IndepFun (trial (A i)) (trial (A j)) μ)
    (hsame : ∀ i, IdentDistrib (trial (A i)) (trial (A 0)) μ μ)
    (t : ℝ) (ht : t ∈ Set.Ioc (0 : ℝ) (1/4))
    (mass : μ.real (A 0) = 1/2 - t) :
    ∀ᵐ ω ∂μ, ∀ᶠ n in atTop, empiricalProportion A n ω < 1/2 := by
  filter_upwards [empiricalProportionStrongLaw μ A hA hind hsame
    (1/2 - t) mass] with ω hω
  exact (tendsto_order.1 hω).2 (1/2) (by linarith only [ht.1])

/-- An event indicator of a preimage equals composition with the
original event indicator. This transfers the hypotheses for the
historical finite die example, not a new inference procedure. -/
theorem trialPreimage {Ω Γ : Type*} (A : Set Γ) (f : Ω → Γ) :
    trial (f ⁻¹' A) = trial A ∘ f := by
  classical
  funext ω
  by_cases h : f ω ∈ A <;> simp [trial, Function.comp_def, h]

/-- Index i represents face i+1. The success event is faces 2,4,6. -/
def evenFaces : Set (Fin 6) := {i | (i.val + 1) % 2 = 0}

/-- A19: actual repeated rolls of an abstract six-sided die, observed
only through their parity indicators. Identical laws and independence
of the rolls transfer through the same measurable parity function.
This concerns the observable even-face probability, not face-two
identification or any stronger latent conclusion. -/
theorem parityMeanAndStrongLaw {Ω : Type*} [MeasurableSpace Ω]
    [MeasurableSpace (Fin 6)] [MeasurableSingletonClass (Fin 6)]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (rolls : ℕ → Ω → Fin 6)
    (hroll : ∀ i, Measurable (rolls i))
    (hind : Pairwise fun i j => IndepFun (rolls i) (rolls j) μ)
    (hsame : ∀ i, IdentDistrib (rolls i) (rolls 0) μ μ) :
    let A : ℕ → Set Ω := fun i => rolls i ⁻¹' evenFaces
    let p : ℝ := μ.real (A 0)
    p ∈ Set.Icc (0 : ℝ) 1 ∧
    (∀ n : ℕ, 0 < n → (∫ ω, empiricalProportion A n ω ∂μ) = p) ∧
    (∀ᵐ ω ∂μ, Tendsto (fun n => empiricalProportion A n ω) atTop (𝓝 p)) := by
  let A : ℕ → Set Ω := fun i => rolls i ⁻¹' evenFaces
  have heven : MeasurableSet evenFaces := (Set.toFinite evenFaces).measurableSet
  have hA (i : ℕ) : MeasurableSet (A i) := (hroll i) heven
  have hInd : Measurable (trial evenFaces) := trialMeasurable heven
  have hind' : Pairwise fun i j => IndepFun (trial (A i)) (trial (A j)) μ := by
    intro i j hij
    simpa only [A, trialPreimage] using (hind hij).comp hInd hInd
  have same' : ∀ i, IdentDistrib (trial (A i)) (trial (A 0)) μ μ := by
    intro i
    simpa only [A, trialPreimage] using (hsame i).comp hInd
  exact bernoulliMeanAndStrongLaw μ A hA hind' same' _ rfl

end
end FFBBPAnalyticalResidualE

#print axioms FFBBPAnalyticalResidualE.trialMeasurable
#print axioms FFBBPAnalyticalResidualE.trialIntegrable
#print axioms FFBBPAnalyticalResidualE.trialMean
#print axioms FFBBPAnalyticalResidualE.empiricalProportionAsCount
#print axioms FFBBPAnalyticalResidualE.commonTrialMass
#print axioms FFBBPAnalyticalResidualE.empiricalProportionMean
#print axioms FFBBPAnalyticalResidualE.empiricalProportionStrongLaw
#print axioms FFBBPAnalyticalResidualE.bernoulliMeanAndStrongLaw
#print axioms FFBBPAnalyticalResidualE.fixedPositiveBiasEventuallyAbove
#print axioms FFBBPAnalyticalResidualE.fixedNegativeBiasEventuallyBelow
#print axioms FFBBPAnalyticalResidualE.trialPreimage
#print axioms FFBBPAnalyticalResidualE.parityMeanAndStrongLaw
