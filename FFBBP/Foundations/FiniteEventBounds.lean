import FFBBP.Foundations.FiniteArithmetic
import FFBBP.Foundations.FiniteProbability

namespace FFBBP.FiniteEventBounds

open FiniteLaw

universe u

/-- Elementary four-cell accounting for two Boolean events. -/
theorem selectedCellAccounting (a b : Bool) (w : Nat) :
    selected a w = selected (a && b) w + selected (a && !b) w ∧
    selected b w = selected (a && b) w + selected (!a && b) w ∧
    selected (a || b) w =
      selected (a && b) w + selected (a && !b) w + selected (!a && b) w := by
  cases a <;> cases b
  · exact ⟨rfl, rfl, rfl⟩
  · exact ⟨rfl, (Nat.zero_add w).symm, (Nat.zero_add w).symm⟩
  · exact ⟨(Nat.zero_add w).symm, rfl, (Nat.zero_add w).symm⟩
  · exact ⟨rfl, rfl, rfl⟩

theorem addThreeRows (a b c d e f : Nat) :
    (a + b + c) + (d + e + f) = (a + d) + (b + e) + (c + f) :=
  (Arithmetic.addFour (a + b) c (d + e) f).trans
    (congrArg (fun z : Nat => z + (c + f)) (Arithmetic.addFour a b d e))

/-- The event and union masses really are the corresponding cell sums,
    for arbitrary weighted lists, including repeated labels and zero rows. -/
theorem eventCellAccounting {X : Type u} (rows : List (X × Nat)) (A B : X → Bool) :
    eventCount rows A = eventCount rows (fun x => A x && B x) +
      eventCount rows (fun x => A x && !(B x)) ∧
    eventCount rows B = eventCount rows (fun x => A x && B x) +
      eventCount rows (fun x => !(A x) && B x) ∧
    eventCount rows (fun x => A x || B x) =
      eventCount rows (fun x => A x && B x) +
      eventCount rows (fun x => A x && !(B x)) +
      eventCount rows (fun x => !(A x) && B x) := by
  induction rows with
  | nil => exact ⟨rfl, rfl, rfl⟩
  | cons r rs ih =>
    have h := selectedCellAccounting (A r.1) (B r.1) r.2
    refine ⟨?_, ?_, ?_⟩
    · exact (Arithmetic.repairAddCongr h.1 ih.1).trans
        (Arithmetic.addFour _ _ _ _)
    · exact (Arithmetic.repairAddCongr h.2.1 ih.2.1).trans
        (Arithmetic.addFour _ _ _ _)
    · exact (Arithmetic.repairAddCongr h.2.2 ih.2.2).trans
        (addThreeRows _ _ _ _ _ _)

theorem eventCellTotal {X : Type u} (rows : List (X × Nat)) (A B : X → Bool) :
    eventCount rows (fun x => A x && B x) +
      eventCount rows (fun x => A x && !(B x)) +
      eventCount rows (fun x => !(A x) && B x) +
      eventCount rows (fun x => !(A x || B x)) = totalMass rows :=
  (congrArg (fun n : Nat => n + eventCount rows (fun x => !(A x || B x)))
    (eventCellAccounting rows A B).2.2.symm).trans
    (eventCountComplement rows (fun x => A x || B x))

/-- Transport the accepted historical M08.02 count theorem to actual
    event counts. Its positive-total hypothesis comes from the Law. -/
theorem eventIntersectionCountBounds {X : Type u} (L : Law X) (A B : X → Bool) :
    eventCount L.atoms A + eventCount L.atoms B - totalMass L.atoms ≤
      eventCount L.atoms (fun x => A x && B x) ∧
    eventCount L.atoms (fun x => A x && B x) ≤ eventCount L.atoms A ∧
    eventCount L.atoms (fun x => A x && B x) ≤ eventCount L.atoms B := by
  let i := eventCount L.atoms (fun x => A x && B x)
  let a := eventCount L.atoms (fun x => A x && !(B x))
  let b := eventCount L.atoms (fun x => !(A x) && B x)
  let n := eventCount L.atoms (fun x => !(A x || B x))
  have ha : eventCount L.atoms A = i + a := (eventCellAccounting L.atoms A B).1
  have hb : eventCount L.atoms B = i + b := (eventCellAccounting L.atoms A B).2.1
  have ht : i + a + b + n = totalMass L.atoms := eventCellTotal L.atoms A B
  have hp : 0 < i + a + b + n :=
    Eq.mp (congrArg (fun d : Nat => 0 < d) ht.symm) L.positive
  have h := FiniteProbability.m08_intersectionBounds i a b n hp
  change 0 < i + a + b + n ∧
    (i + a) + (i + b) - (i + a + b + n) ≤ i ∧
    i ≤ i + a ∧ i ≤ i + b at h
  rw [ht, ← ha, ← hb] at h
  exact h.2

/-- M08.02 for the existing normalized finite rational law. The lower
    ratio is max(0, P(A)+P(B)-1) on the law's common denominator.
    Both upper bounds are asserted directly in RatioLE. No real-measure
    generalization, application, or additional probability premise. -/
theorem probabilityIntersectionBounds {X : Type u} (L : Law X) (A B : X → Bool) :
    RatioLE
      ⟨eventCount L.atoms A + eventCount L.atoms B - totalMass L.atoms,
        totalMass L.atoms, L.positive⟩
      (probability L (fun x => A x && B x)) ∧
    RatioLE (probability L (fun x => A x && B x)) (probability L A) ∧
    RatioLE (probability L (fun x => A x && B x)) (probability L B) := by
  have h := eventIntersectionCountBounds L A B
  exact ⟨Arithmetic.repairMulLeRight h.1 _,
    Arithmetic.repairMulLeRight h.2.1 _, Arithmetic.repairMulLeRight h.2.2 _⟩

end FFBBP.FiniteEventBounds
