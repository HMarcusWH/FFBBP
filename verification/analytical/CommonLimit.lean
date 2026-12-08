import Mathlib.Analysis.SpecificLimits.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Positivity

/-! Review-only formalization of the M12 common-limit minimax bound. The
generic inequality takes convergence of the correct-assignment probabilities
as a premise. For finite observation spaces, the final theorem derives that
convergence directly from total variation convergence of the probability
vectors and proves exact minimax sharpness over all randomized rules. -/

open Filter
open scoped BigOperators Topology

namespace FFBBPAnalyticalReview.CommonLimit

/-- The finite label set has positive cardinality, including the one-label case. -/
noncomputable def chance (k : ℕ) : ℝ := ((k + 1 : ℕ) : ℝ)⁻¹

theorem uniformAssignmentTotal (k : ℕ) :
    (∑ _i : Fin (k + 1), chance k) = 1 := by
  have hk : (((k + 1 : ℕ) : ℝ)) ≠ 0 := by positivity
  simp only [chance, Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul]
  exact mul_inv_cancel₀ hk

/-- Every upper bound for the errors along the label-specific sequences is at
least the uniform-guess error. This formulation allows the supremum to be
unattained by every individual model and sample size. -/
theorem commonLimitErrorLowerBound (k : ℕ)
    (correct : Fin (k + 1) → ℕ → ℝ) (reference : Fin (k + 1) → ℝ)
    (htotal : ∑ i, reference i = 1)
    (hlimit : ∀ i, Tendsto (correct i) atTop (𝓝 (reference i)))
    (r : ℝ) (herror : ∀ i n, 1 - correct i n ≤ r) :
    1 - chance k ≤ r := by
  have averages : (∑ i, reference i) ≤ ∑ _i : Fin (k + 1), chance k := by
    rw [htotal, uniformAssignmentTotal]
  obtain ⟨i, _, hi⟩ := Finset.exists_le_of_sum_le Finset.univ_nonempty averages
  have lower : 1 - r ≤ reference i := ge_of_tendsto' (hlimit i)
    (fun n ↦ by linarith only [herror i n])
  linarith only [lower, hi]

variable {Ω : Type*} [Fintype Ω]

/-- Real probability masses on the declared finite observation space. -/
structure ProbabilityVector (Ω : Type*) [Fintype Ω] where
  mass : Ω → ℝ
  nonnegative : ∀ x, 0 ≤ mass x
  total : ∑ x, mass x = 1

/-- At each observation the rule draws a label with the specified probabilities. -/
structure Rule (Ω : Type*) (k : ℕ) where
  assignment : Ω → Fin (k + 1) → ℝ
  nonnegative : ∀ x i, 0 ≤ assignment x i
  total : ∀ x, ∑ i, assignment x i = 1

def score {k : ℕ} (p : ProbabilityVector Ω) (f : Rule Ω k) (i : Fin (k + 1)) : ℝ :=
  ∑ x, p.mass x * f.assignment x i

noncomputable def totalVariation (p q : ProbabilityVector Ω) : ℝ :=
  (∑ x, |p.mass x - q.mass x|) / 2

theorem scoreTotal {k : ℕ} (p : ProbabilityVector Ω) (f : Rule Ω k) :
    ∑ i, score p f i = 1 := by
  classical
  unfold score
  rw [Finset.sum_comm]
  simpa only [← Finset.mul_sum, f.total, mul_one] using p.total

/-- Finite total variation controls each coordinate, hence expectations of
all finite scores converge. No score-convergence hypothesis enters here. -/
theorem scoreLimitOfTV {k : ℕ} (p : ℕ → ProbabilityVector Ω)
    (q : ProbabilityVector Ω) (f : Rule Ω k) (i : Fin (k + 1))
    (h : Tendsto (fun n ↦ totalVariation (p n) q) atTop (𝓝 0)) :
    Tendsto (fun n ↦ score (p n) f i) atTop (𝓝 (score q f i)) := by
  classical
  have doubled : Tendsto (fun n ↦ 2 * totalVariation (p n) q) atTop (𝓝 0) := by
    simpa using ((tendsto_const_nhds : Tendsto (fun _ : ℕ ↦ (2 : ℝ)) atTop (𝓝 2)).mul h)
  have coordinate (x : Ω) : Tendsto (fun n ↦ (p n).mass x) atTop (𝓝 (q.mass x)) := by
    apply tendsto_iff_dist_tendsto_zero.mpr
    refine squeeze_zero (fun _ ↦ dist_nonneg) ?_ doubled
    intro n
    rw [Real.dist_eq]
    calc
      |(p n).mass x - q.mass x| ≤ ∑ y, |(p n).mass y - q.mass y| :=
        Finset.single_le_sum (fun y _ ↦ abs_nonneg ((p n).mass y - q.mass y)) (Finset.mem_univ x)
      _ = 2 * totalVariation (p n) q := by unfold totalVariation; ring
  unfold score
  exact tendsto_finsetSum Finset.univ fun x _ ↦ (coordinate x).mul tendsto_const_nhds

noncomputable def uniformRule (Ω : Type*) (k : ℕ) : Rule Ω k where
  assignment := fun _ _ ↦ chance k
  nonnegative := fun _ _ ↦ by unfold chance; positivity
  total := fun _ ↦ uniformAssignmentTotal k

theorem uniformScore (k : ℕ) (p : ProbabilityVector Ω) (i : Fin (k + 1)) :
    score p (uniformRule Ω k) i = chance k := by
  change (∑ x, p.mass x * chance k) = chance k
  rw [← Finset.sum_mul, p.total, one_mul]

/-- With a finite observation space and at least one label, the least uniform
risk bound achievable over the displayed family is 1 − 1/(k+1). Each label
has a sequence tending in finite total variation to the same probability
vector. The constant randomized rule is an actual attaining witness. -/
theorem finiteTVMinimax (k : ℕ) (p : Fin (k + 1) → ℕ → ProbabilityVector Ω)
    (q : ProbabilityVector Ω)
    (htv : ∀ i, Tendsto (fun n ↦ totalVariation (p i n) q) atTop (𝓝 0)) :
    IsLeast {r : ℝ | ∃ f : Rule Ω k, ∀ i n, 1 - score (p i n) f i ≤ r}
      (1 - chance k) := by
  constructor
  · refine ⟨uniformRule Ω k, ?_⟩
    intro i n
    rw [uniformScore]
  · rintro r ⟨f, hr⟩
    exact commonLimitErrorLowerBound k (fun i n ↦ score (p i n) f i)
      (score q f) (scoreTotal q f) (fun i ↦ scoreLimitOfTV (p i) q f i (htv i)) r hr

#print axioms uniformAssignmentTotal
#print axioms commonLimitErrorLowerBound
#print axioms scoreTotal
#print axioms scoreLimitOfTV
#print axioms uniformScore
#print axioms finiteTVMinimax

end FFBBPAnalyticalReview.CommonLimit
