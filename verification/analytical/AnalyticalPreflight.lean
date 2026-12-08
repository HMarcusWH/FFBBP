import Mathlib.Order.Defs.LinearOrder
import Init.Data.Rat.Lemmas
/-! Standalone mathematical preflight. These declarations use conventional Lean
foundations and are outside the project's strict accepted import root. -/

namespace FFBBPAnalyticPreflight

theorem algebraicIdentity {R : Type} [Lean.Grind.CommRing R] (a b x : R) :
    2 * ((x - a) * (x - a) + (x - b) * (x - b)) =
      (a - b) * (a - b) + (2 * x - a - b) * (2 * x - a - b) := by
  grind

theorem rationalSquareNonneg (x : Rat) : 0 ≤ x * x := by
  rcases (Rat.le_total (a := 0) (b := x)) with h | h
  · exact Rat.mul_nonneg h h
  · have hn : (0 : Rat) ≤ -x := by grind
    have hp := Rat.mul_nonneg hn hn
    grind

theorem pointwiseSquaredLoss (a b x : Rat) :
    (a - b) * (a - b) ≤ 2 * ((x - a) * (x - a) + (x - b) * (x - b)) := by
  rw [algebraicIdentity]
  have h := rationalSquareNonneg (2 * x - a - b)
  grind

theorem squaredEndpointAlternative (a b x : Rat) :
    (a - b) * (a - b) ≤ 4 * ((x - a) * (x - a)) ∨
      (a - b) * (a - b) ≤ 4 * ((x - b) * (x - b)) := by
  have h := pointwiseSquaredLoss a b x
  grind

#check le_total
#print axioms le_total
#check le_antisymm
#print axioms le_antisymm
#check algebraicIdentity
#check squaredEndpointAlternative
#print axioms algebraicIdentity
#print axioms squaredEndpointAlternative
#print axioms pointwiseSquaredLoss
#print axioms rationalSquareNonneg
end FFBBPAnalyticPreflight
