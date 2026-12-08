import Mathlib.MeasureTheory.Constructions.Projective

/-! Equality of all initial natural-number prefixes determines a finite measure
on the sequence product sigma-algebra. -/

open MeasureTheory

namespace FFBBPPrefixReview

theorem finiteMarginalsOfPrefixes {α : ℕ → Type*} [∀ i, MeasurableSpace (α i)]
    {μ ν : Measure (∀ i, α i)}
    (hp : ∀ n, μ.map (Finset.range n).restrict = ν.map (Finset.range n).restrict)
    (J : Finset ℕ) : μ.map J.restrict = ν.map J.restrict := by
  obtain ⟨n, hJn⟩ := Finset.exists_nat_subset_range J
  have h := congrArg (fun ρ : Measure (∀ j : Finset.range n, α j) ↦
    ρ.map (Finset.restrict₂ (π := α) hJn)) (hp n)
  simpa only [Measure.map_map (Finset.measurable_restrict₂ hJn)
    (Finset.measurable_restrict (Finset.range n)), Finset.restrict₂_comp_restrict] using h

theorem sequenceLawEquality {α : ℕ → Type*} [∀ i, MeasurableSpace (α i)]
    {μ ν : Measure (∀ i, α i)} [IsFiniteMeasure μ]
    (hp : ∀ n, μ.map (Finset.range n).restrict = ν.map (Finset.range n).restrict) :
    μ = ν := by
  let P : ∀ J : Finset ℕ, Measure (∀ j : J, α j) := fun J ↦ μ.map J.restrict
  have hμ : IsProjectiveLimit μ P := fun _ ↦ rfl
  have hν : IsProjectiveLimit ν P := fun J ↦ (finiteMarginalsOfPrefixes hp J).symm
  exact hμ.unique hν

#print axioms finiteMarginalsOfPrefixes
#print axioms sequenceLawEquality

end FFBBPPrefixReview
