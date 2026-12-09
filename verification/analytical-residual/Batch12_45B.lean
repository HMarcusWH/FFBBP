import Mathlib.MeasureTheory.Constructions.Projective
import Mathlib.MeasureTheory.Measure.Typeclasses.Probability
import Mathlib.MeasureTheory.Integral.Bochner.Set
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! Standalone abstract mathematical review. No accepted-root import or
promotion. M02.01, M09.02, and the M12 boundary extensions are distinct
statements. M11.01 parameter injectivity is included as a related bridge. -/

open MeasureTheory
open scoped BigOperators

namespace FFBBPAnalyticalResidualB

noncomputable section

/-- One larger marginal, not equality of all prefixes, is sufficient
for equality after restriction to a subset of its coordinates. -/
theorem projectionFromLarger {α : ℕ → Type*} [∀ i, MeasurableSpace (α i)]
    {μ ν : Measure (∀ i, α i)} (J K : Finset ℕ) (hJK : J ⊆ K)
    (agree : μ.map K.restrict = ν.map K.restrict) :
    μ.map J.restrict = ν.map J.restrict := by
  have h := congrArg (fun ρ : Measure (∀ j : K, α j) ↦
    ρ.map (Finset.restrict₂ (π := α) hJK)) agree
  simpa only [Measure.map_map (Finset.measurable_restrict₂ hJK)
    (Finset.measurable_restrict K), Finset.restrict₂_comp_restrict] using h

theorem shorterPrefixMarginal {α : ℕ → Type*} [∀ i, MeasurableSpace (α i)]
    {μ ν : Measure (∀ i, α i)} (m n : ℕ) (hmn : m ≤ n)
    (agree : μ.map (Finset.range n).restrict = ν.map (Finset.range n).restrict) :
    μ.map (Finset.range m).restrict = ν.map (Finset.range m).restrict := by
  have h : Finset.range m ⊆ Finset.range n := by
    intro i hi
    exact Finset.mem_range.mpr (lt_of_lt_of_le (Finset.mem_range.mp hi) hmn)
  exact projectionFromLarger (Finset.range m) (Finset.range n) h agree

/-- Explicit nesting of observation-law fibers. No measure existence or
universal identification result is asserted. -/
theorem prefixFiberRefinement {Θ : Type*} {α : ℕ → Type*}
    [∀ i, MeasurableSpace (α i)] (law : Θ → Measure (∀ i, α i))
    (m n : ℕ) (hmn : m ≤ n) (a b : Θ)
    (agree : (law a).map (Finset.range n).restrict =
      (law b).map (Finset.range n).restrict) :
    (law a).map (Finset.range m).restrict =
      (law b).map (Finset.range m).restrict :=
  shorterPrefixMarginal m n hmn agree

section RandomizedRule

variable {Ω : Type*} [MeasurableSpace Ω]

/-- A common binary randomized rule is represented by its measurable
conditional probability f of predicting one. The observed data law is
the measure on Ω, including any common auxiliary input if desired. -/
def predictionOne (μ : Measure Ω) (f : Ω → ℝ) : ℝ :=
  ∫ x, f x ∂μ

def predictionZero (μ : Measure Ω) (f : Ω → ℝ) : ℝ :=
  ∫ x, (1 : ℝ) - f x ∂μ

/-- M09.02: integrate the actual common rule under the two observable
probability laws. For opposite true labels the errors sum to one. -/
theorem commonRandomizedRisk (μ ν : Measure Ω)
    [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    (equal : μ = ν) (f : Ω → ℝ) (hf : Measurable f)
    (h0 : ∀ x, 0 ≤ f x) (h1 : ∀ x, f x ≤ 1) :
    predictionOne μ f = predictionOne ν f ∧
    predictionOne μ f ∈ Set.Icc (0 : ℝ) 1 ∧
    predictionZero ν f = 1 - predictionOne μ f ∧
    predictionOne μ f + predictionZero ν f = 1 ∧
    1/2 ≤ max (predictionOne μ f) (predictionZero ν f) := by
  have hm : Integrable f μ :=
    Integrable.of_bound hf.aestronglyMeasurable 1 <|
      Filter.Eventually.of_forall fun x ↦ by
        simpa only [Real.norm_eq_abs, abs_of_nonneg (h0 x)] using h1 x
  have hn : Integrable f ν :=
    Integrable.of_bound hf.aestronglyMeasurable 1 <|
      Filter.Eventually.of_forall fun x ↦ by
        simpa only [Real.norm_eq_abs, abs_of_nonneg (h0 x)] using h1 x
  have low : 0 ≤ predictionOne μ f := integral_nonneg h0
  have high : predictionOne μ f ≤ 1 := by
    calc
      predictionOne μ f ≤ ∫ _ : Ω, (1 : ℝ) ∂μ :=
        integral_mono hm (integrable_const 1) h1
      _ = 1 := by simp
  have other : predictionZero ν f = 1 - predictionOne μ f := by
    unfold predictionZero predictionOne
    rw [integral_sub (integrable_const 1) hn, ← equal]
    simp
  refine ⟨congrArg (fun m => predictionOne m f) equal, ⟨low, high⟩,
    other, by linarith only [other], ?_⟩
  have hl := le_max_left (predictionOne μ f) (predictionZero ν f)
  have hr := le_max_right (predictionOne μ f) (predictionZero ν f)
  linarith only [other, hl, hr]

/-- The fair constant randomized rule is an attaining witness. -/
theorem fairGuessAttains (μ ν : Measure Ω)
    [IsProbabilityMeasure μ] [IsProbabilityMeasure ν] :
    predictionOne μ (fun _ => (1/2 : ℝ)) = 1/2 ∧
    predictionZero ν (fun _ => (1/2 : ℝ)) = 1/2 := by
  constructor
  · simp [predictionOne]
  · have h : (1 : ℝ) - 1/2 = 1/2 := by norm_num
    simp [predictionZero, h]

/-- For the degenerate-data constant deterministic rule in M09,
one of the two opposite-label errors is one. Not a claim about a
deterministic rule on arbitrary nondegenerate data. -/
theorem constantBinaryGuessWorst (μ ν : Measure Ω)
    [IsProbabilityMeasure μ] [IsProbabilityMeasure ν] (b : Bool) :
    max (predictionOne μ (fun _ => if b then 1 else 0))
        (predictionZero ν (fun _ => if b then 1 else 0)) = 1 := by
  cases b <;> simp [predictionOne, predictionZero]

end RandomizedRule

section Boundary

/-- The actual two-cell probability mass function of a coin. -/
def coinMass (p : ℝ) (b : Bool) : ℝ := if b then p else 1 - p

theorem coinNormalization (p : ℝ) (hp : p ∈ Set.Icc (0 : ℝ) 1) :
    (∀ b : Bool, 0 ≤ coinMass p b) ∧ (∑ b : Bool, coinMass p b) = 1 := by
  refine ⟨?_, ?_⟩
  · intro b
    cases b
    · exact sub_nonneg.mpr hp.2
    · exact hp.1
  · simp [coinMass] <;> ring

/-- Equality of every atom probability determines the coin parameter,
not merely its label. -/
theorem coinMassEqualityIff (p q : ℝ) :
    (∀ b : Bool, coinMass p b = coinMass q b) ↔ p = q := by
  constructor
  · intro h
    exact h true
  · rintro rfl
    exact fun _ => rfl

/-- Half the L1 discrepancy of the two actual atom masses. For valid
coin parameters this is precisely finite-law total variation. -/
def coinTV (p q : ℝ) : ℝ :=
  (|coinMass p false - coinMass q false| +
   |coinMass p true - coinMass q true|) / 2

theorem coinTVExact (p q : ℝ) : coinTV p q = |p - q| := by
  change (|((1 : ℝ) - p) - (1 - q)| + |p - q|) / 2 = |p - q|
  have h : ((1 : ℝ) - p) - (1 - q) = -(p - q) := by ring
  rw [h, abs_neg] <;> ring

/-- False denotes the negative sign; true the positive sign. -/
def signedProbability (s : Bool) (t : ℝ) : ℝ :=
  match s with
  | false => 1/2 - t
  | true => 1/2 + t

theorem signedProbabilityValid (s : Bool) (t : ℝ)
    (ht : t ∈ Set.Icc (0 : ℝ) (1/4)) :
    signedProbability s t ∈ Set.Icc (0 : ℝ) 1 := by
  cases s <;> constructor <;> dsimp only [signedProbability] <;>
    linarith only [ht.1, ht.2]

/-- M11.01: at positive bias, the entire sign/bias pair is determined by
the full one-observation law, including within-sign injectivity. -/
theorem signedInteriorIdentifiable (s u : Bool) (t v : ℝ)
    (ht : t ∈ Set.Ioc (0 : ℝ) (1/4)) (hv : v ∈ Set.Ioc (0 : ℝ) (1/4))
    (agree : ∀ b : Bool,
      coinMass (signedProbability s t) b = coinMass (signedProbability u v) b) :
    s = u ∧ t = v := by
  have he := (coinMassEqualityIff _ _).mp agree
  cases s <;> cases u <;> dsimp only [signedProbability] at he
  · exact ⟨rfl, by linarith only [he]⟩
  · exact False.elim (by linarith only [he, ht.1, hv.1])
  · exact False.elim (by linarith only [he, ht.1, hv.1])
  · exact ⟨rfl, by linarith only [he]⟩

/-- M12 extension A: two distinct labels at zero bias give exactly
the same entire one-draw law. -/
theorem duplicatedBoundaryCollision :
    (∀ b : Bool,
      coinMass (signedProbability false 0) b =
      coinMass (signedProbability true 0) b) ∧ (false : Bool) ≠ true := by
  refine ⟨?_, by decide⟩
  intro b
  simp [signedProbability]

theorem duplicatedBoundaryNotIdentifiable :
    ¬ (∀ (s u : Bool) (t v : ℝ),
      t ∈ Set.Icc (0 : ℝ) (1/4) → v ∈ Set.Icc (0 : ℝ) (1/4) →
      (∀ b : Bool,
        coinMass (signedProbability s t) b =
        coinMass (signedProbability u v) b) → s = u) := by
  intro h
  have h0 : (0 : ℝ) ∈ Set.Icc (0 : ℝ) (1/4) := by
    constructor <;> norm_num
  exact duplicatedBoundaryCollision.2
    (h false true 0 0 h0 h0 duplicatedBoundaryCollision.1)

/-- M12 extension B: the fair law has one neutral label. -/
def neutralLabel (p : ℝ) : Int :=
  if p < 1/2 then -1 else if p = 1/2 then 0 else 1

theorem neutralLabelIdentifiable (p q : ℝ)
    (agree : ∀ b : Bool, coinMass p b = coinMass q b) :
    neutralLabel p = neutralLabel q :=
  congrArg neutralLabel ((coinMassEqualityIff _ _).mp agree)

theorem neutralLabelAtHalf : neutralLabel (1/2) = 0 := by
  norm_num [neutralLabel]

theorem neutralLabelAbove (t : ℝ) (ht : 0 < t) :
    neutralLabel (1/2 + t) = 1 := by
  unfold neutralLabel
  rw [if_neg (by linarith only [ht]), if_neg (by linarith only [ht])]

theorem neutralLabelBelow (t : ℝ) (ht : 0 < t) :
    neutralLabel (1/2 - t) = -1 := by
  unfold neutralLabel
  rw [if_pos (by linarith only [ht])]

theorem arbitrarilySmallBias (ε : ℝ) (hε : 0 < ε) :
    ∃ t : ℝ, 0 < t ∧ t ≤ 1/4 ∧ t < ε := by
  rcases le_total (ε/2) (1/4) with h | h
  · exact ⟨ε/2, by linarith only [hε], h, by linarith only [hε]⟩
  · exact ⟨1/4, by norm_num, le_rfl, by linarith only [h]⟩

/-- Precise epsilon-neighborhood failure of label stability, restricted to
the declared parameter interval. The label is still identifiable. -/
theorem neutralBoundaryUnstableAbove (ε : ℝ) (hε : 0 < ε) :
    ∃ p : ℝ, p ∈ Set.Icc (1/4 : ℝ) (3/4) ∧
      1/2 < p ∧ coinTV p (1/2) < ε ∧ neutralLabel p ≠ neutralLabel (1/2) := by
  obtain ⟨t, ht, hcap, hs⟩ := arbitrarilySmallBias ε hε
  refine ⟨1/2 + t, ⟨by linarith only [ht], by linarith only [hcap]⟩,
    by linarith only [ht], ?_, ?_⟩
  · rw [coinTVExact]
    have he : (1/2 + t : ℝ) - 1/2 = t := by ring
    rw [he, abs_of_pos ht]
    exact hs
  · rw [neutralLabelAbove t ht, neutralLabelAtHalf] <;> decide

theorem neutralBoundaryUnstableBelow (ε : ℝ) (hε : 0 < ε) :
    ∃ p : ℝ, p ∈ Set.Icc (1/4 : ℝ) (3/4) ∧
      p < 1/2 ∧ coinTV p (1/2) < ε ∧ neutralLabel p ≠ neutralLabel (1/2) := by
  obtain ⟨t, ht, hcap, hs⟩ := arbitrarilySmallBias ε hε
  refine ⟨1/2 - t, ⟨by linarith only [hcap], by linarith only [ht]⟩,
    by linarith only [ht], ?_, ?_⟩
  · rw [coinTVExact]
    have he : (1/2 - t : ℝ) - 1/2 = -t := by ring
    rw [he, abs_neg, abs_of_pos ht]
    exact hs
  · rw [neutralLabelBelow t ht, neutralLabelAtHalf] <;> decide

end Boundary
end
end FFBBPAnalyticalResidualB

#print axioms FFBBPAnalyticalResidualB.projectionFromLarger
#print axioms FFBBPAnalyticalResidualB.shorterPrefixMarginal
#print axioms FFBBPAnalyticalResidualB.prefixFiberRefinement
#print axioms FFBBPAnalyticalResidualB.commonRandomizedRisk
#print axioms FFBBPAnalyticalResidualB.fairGuessAttains
#print axioms FFBBPAnalyticalResidualB.constantBinaryGuessWorst
#print axioms FFBBPAnalyticalResidualB.coinNormalization
#print axioms FFBBPAnalyticalResidualB.coinMassEqualityIff
#print axioms FFBBPAnalyticalResidualB.coinTVExact
#print axioms FFBBPAnalyticalResidualB.signedProbabilityValid
#print axioms FFBBPAnalyticalResidualB.signedInteriorIdentifiable
#print axioms FFBBPAnalyticalResidualB.duplicatedBoundaryCollision
#print axioms FFBBPAnalyticalResidualB.duplicatedBoundaryNotIdentifiable
#print axioms FFBBPAnalyticalResidualB.neutralLabelIdentifiable
#print axioms FFBBPAnalyticalResidualB.neutralLabelAtHalf
#print axioms FFBBPAnalyticalResidualB.neutralLabelAbove
#print axioms FFBBPAnalyticalResidualB.neutralLabelBelow
#print axioms FFBBPAnalyticalResidualB.arbitrarilySmallBias
#print axioms FFBBPAnalyticalResidualB.neutralBoundaryUnstableAbove
#print axioms FFBBPAnalyticalResidualB.neutralBoundaryUnstableBelow
