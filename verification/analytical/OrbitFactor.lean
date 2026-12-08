import Mathlib.GroupTheory.GroupAction.Defs
import Mathlib.Order.Setoid.Basic

/-! M01 and M03 in conventional Lean foundations. The observation map can take
values in any type, including a type of probability measures. Its attained
image requires neither surjectivity onto the full observation-law type nor an
inhabitant of the target of the quantity of interest. -/

namespace FFBBPOrbitFactor

variable {Θ L V : Type*}

def Identifiable (O : Θ → L) (q : Θ → V) : Prop :=
  ∀ ⦃a b⦄, O a = O b → q a = q b

/-- Fiber constancy is exactly unique factorization through the usual quotient. -/
theorem identifiableIffQuotientFactor (O : Θ → L) (q : Θ → V) :
    Identifiable O q ↔ ∃! f : Quotient (Setoid.ker O) → V,
      q = f ∘ Quotient.mk (Setoid.ker O) := by
  constructor
  · intro h
    let f : Quotient (Setoid.ker O) → V :=
      Quotient.lift q (fun _ _ hab ↦ h hab)
    refine ⟨f, rfl, ?_⟩
    intro g hg
    funext z
    induction z using Quotient.inductionOn with
    | _ a => exact (congrFun hg a).symm
  · rintro ⟨f, hf, _⟩ a b hab
    have hc : Quotient.mk (Setoid.ker O) a = Quotient.mk (Setoid.ker O) b :=
      Quotient.sound (show (Setoid.ker O) a b from hab)
    exact (congrFun hf a).trans ((congrArg f hc).trans (congrFun hf b).symm)

/-- Only attained law values are needed for a unique factor map. -/
theorem identifiableIffAttainedFactor (O : Θ → L) (q : Θ → V) :
    Identifiable O q ↔ ∃! f : Set.range O → V,
      q = f ∘ Set.rangeFactorization O := by
  constructor
  · intro h
    let f : Set.range O → V := fun z ↦ q z.property.choose
    have hf : q = f ∘ Set.rangeFactorization O := by
      funext a
      exact (h (Set.rangeFactorization O a).property.choose_spec).symm
    refine ⟨f, hf, ?_⟩
    intro g hg
    funext z
    obtain ⟨a, rfl⟩ := Set.rangeFactorization_surjective (f := O) z
    exact (congrFun hg a).symm.trans (congrFun hf a)
  · rintro ⟨f, hf, _⟩ a b hab
    have hr : Set.rangeFactorization O a = Set.rangeFactorization O b :=
      Subtype.ext hab
    exact (congrFun hf a).trans ((congrArg f hr).trans (congrFun hf b).symm)

section Action

variable {G : Type*} [Group G] [MulAction G Θ]

theorem orbitContainedInFiber (O : Θ → L) (preserves : ∀ (g : G) a, O (g • a) = O a)
    (a : Θ) : MulAction.orbit G a ⊆ {b | O b = O a} := by
  rintro b ⟨g, rfl⟩
  exact preserves g a

theorem identifiableIsInvariant (O : Θ → L) (q : Θ → V)
    (preserves : ∀ (g : G) a, O (g • a) = O a) (hq : Identifiable O q) :
    ∀ (g : G) a, q (g • a) = q a :=
  fun g a ↦ hq (preserves g a)

/-- The map sends a genuine group orbit to the observation class of any member. -/
def orbitToObservation (O : Θ → L) (preserves : ∀ (g : G) a, O (g • a) = O a) :
    MulAction.orbitRel.Quotient G Θ → Quotient (Setoid.ker O) :=
  Quotient.lift (Quotient.mk (Setoid.ker O)) (fun _ b h ↦
    Quotient.sound <| orbitContainedInFiber O preserves b h)

theorem orbitMapOnRepresentatives (O : Θ → L) (preserves : ∀ (g : G) a, O (g • a) = O a)
    (a : Θ) : orbitToObservation O preserves (Quotient.mk (MulAction.orbitRel G Θ) a) =
      Quotient.mk (Setoid.ker O) a := rfl

theorem orbitMapSurjective (O : Θ → L) (preserves : ∀ (g : G) a, O (g • a) = O a) :
    Function.Surjective (orbitToObservation O preserves) := by
  intro z
  induction z using Quotient.inductionOn with
  | _ a => exact ⟨Quotient.mk (MulAction.orbitRel G Θ) a, rfl⟩

theorem orbitMapInjectiveIff (O : Θ → L) (preserves : ∀ (g : G) a, O (g • a) = O a) :
    Function.Injective (orbitToObservation O preserves) ↔
      ∀ a b, O a = O b → a ∈ MulAction.orbit G b := by
  constructor
  · intro inj a b hab
    have ho : Quotient.mk (Setoid.ker O) a = Quotient.mk (Setoid.ker O) b :=
      Quotient.sound (show (Setoid.ker O) a b from hab)
    have hg : Quotient.mk (MulAction.orbitRel G Θ) a = Quotient.mk (MulAction.orbitRel G Θ) b :=
      inj ho
    exact Quotient.exact hg
  · intro hf u v
    refine Quotient.inductionOn₂ u v ?_
    intro a b hab
    have ho : Quotient.mk (Setoid.ker O) a = Quotient.mk (Setoid.ker O) b := hab
    exact Quotient.sound (hf a b (Quotient.exact ho))

theorem orbitMapInjectiveIffFibersAreOrbits (O : Θ → L)
    (preserves : ∀ (g : G) a, O (g • a) = O a) :
    Function.Injective (orbitToObservation O preserves) ↔
      ∀ a, {b | O b = O a} = MulAction.orbit G a := by
  rw [orbitMapInjectiveIff]
  constructor
  · intro h a
    exact Set.Subset.antisymm (fun b hb ↦ h b a hb) (orbitContainedInFiber O preserves a)
  · intro h a b hab
    rw [← h b]
    exact hab

end Action

section Counterexample

local instance (G : Type*) [Group G] : MulAction G Bool where
  smul _ b := b
  one_smul _ := rfl
  mul_smul _ _ _ := rfl

/-- A constant observation hides the two points in the trivial action. -/
theorem constantObservationOrbitMapNotInjective (G : Type*) [Group G] :
    ¬ Function.Injective
      (orbitToObservation (G := G) (fun _ : Bool ↦ ()) (fun _ _ ↦ rfl)) := by
  intro inj
  have h := (orbitMapInjectiveIff (G := G) (fun _ : Bool ↦ ()) (fun _ _ ↦ rfl)).mp inj
  obtain ⟨g, hg⟩ := MulAction.mem_orbit_iff.mp (h true false rfl)
  exact Bool.noConfusion (show false = true from hg)

/-- The Boolean target is invariant for that action and fails identifiability. -/
theorem invariantTargetNeedNotBeIdentifiable (G : Type*) [Group G] :
    (∀ (g : G) (b : Bool), id (g • b) = id b) ∧
      ¬ Identifiable (fun _ : Bool ↦ ()) id := by
  refine ⟨fun _ _ ↦ rfl, ?_⟩
  intro h
  exact Bool.noConfusion (h (a := true) (b := false) rfl)

end Counterexample

#print axioms identifiableIffQuotientFactor
#print axioms identifiableIffAttainedFactor
#print axioms orbitContainedInFiber
#print axioms identifiableIsInvariant
#print axioms orbitMapOnRepresentatives
#print axioms orbitMapSurjective
#print axioms orbitMapInjectiveIff
#print axioms orbitMapInjectiveIffFibersAreOrbits
#print axioms constantObservationOrbitMapNotInjective
#print axioms invariantTargetNeedNotBeIdentifiable

end FFBBPOrbitFactor
