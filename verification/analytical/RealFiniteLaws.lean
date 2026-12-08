import Mathlib.Algebra.BigOperators.Fin
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Fin.VecNotation
import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.FinCases
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum

/-! Review-only conventional-foundations candidates for M13 and M14. -/
open scoped BigOperators

namespace FFBBPAnalyticalReview.RealFiniteLaws

/-- An arbitrary real probability vector on a finite outcome space. -/
structure Law (Ω : Type*) [Fintype Ω] where
  mass : Ω → ℝ
  nonnegative : ∀ x, 0 ≤ mass x
  total : ∑ x, mass x = 1

/-- Index zero denotes face one; the even faces have indices 1, 3 and 5. -/
def parityProbability (p : Law (Fin 6)) : ℝ := p.mass 1 + p.mass 3 + p.mass 5

def parityIdentifiedSet (family : Set (Law (Fin 6))) : Set ℝ :=
  {u | ∃ p ∈ family, parityProbability p = 1/2 ∧ p.mass 1 = u}

private noncomputable def sixMasses (u : ℝ) : Fin 6 → ℝ :=
  ![1/2, u, 0, 1/2-u, 0, 0]

/-- A six-face law realizing any prescribed face-two probability in the interval. -/
noncomputable def intervalWitness (u : ℝ) (h : u ∈ Set.Icc (0:ℝ) (1/2)) : Law (Fin 6) where
  mass := sixMasses u
  nonnegative := by
    intro i
    fin_cases i <;> norm_num [sixMasses] <;> linarith only [h.1, h.2]
  total := by
    norm_num [sixMasses, Fin.sum_univ_succ]

theorem intervalWitnessValues (u : ℝ) (hu : u ∈ Set.Icc (0:ℝ) (1/2)) :
    parityProbability (intervalWitness u hu) = 1/2 ∧ (intervalWitness u hu).mass 1 = u := by
  constructor
  · change sixMasses u 1 + sixMasses u 3 + sixMasses u 5 = 1/2
    norm_num [sixMasses]
  · rfl

theorem sixFaceIdentifiedInterval :
    parityIdentifiedSet Set.univ = Set.Icc (0 : ℝ) (1/2) := by
  ext u
  constructor
  · rintro ⟨p, _, heven, rfl⟩
    refine ⟨p.nonnegative 1, ?_⟩
    unfold parityProbability at heven
    linarith only [heven, p.nonnegative 3, p.nonnegative 5]
  · intro hu
    exact ⟨intervalWitness u hu, Set.mem_univ _, intervalWitnessValues u hu⟩

/-- Restricting the admissible laws to the two endpoint witnesses changes the
identified set even though the imposed parity probability is the same. -/
theorem restrictedSixFaceIdentifiedEndpoints :
    parityIdentifiedSet
      {intervalWitness 0 (by constructor <;> norm_num),
       intervalWitness (1/2) (by constructor <;> norm_num)} = ({0, 1/2} : Set ℝ) := by
  ext u
  constructor
  · rintro ⟨p, hp, _, rfl⟩
    rcases Set.mem_insert_iff.mp hp with h | h
    · subst p
      exact Or.inl rfl
    · have heq := Set.mem_singleton_iff.mp h
      subst p
      exact Or.inr rfl
  · intro hu
    rcases Set.mem_insert_iff.mp hu with h | h
    · subst u
      exact ⟨_, Or.inl rfl, intervalWitnessValues 0 (by constructor <;> norm_num)⟩
    · have heq := Set.mem_singleton_iff.mp h
      subst u
      exact ⟨_, Or.inr rfl, intervalWitnessValues (1/2) (by constructor <;> norm_num)⟩

variable {Ω Υ : Type*} [Fintype Ω] [Fintype Υ]

/-- The entries may be arbitrary nonnegative reals with each row summing to one. -/
structure StochasticMatrix (Ω Υ : Type*) [Fintype Υ] where
  entry : Ω → Υ → ℝ
  nonnegative : ∀ x y, 0 ≤ entry x y
  total : ∀ x, ∑ y, entry x y = 1

def push (p : Law Ω) (K : StochasticMatrix Ω Υ) : Law Υ where
  mass := fun y ↦ ∑ x, p.mass x * K.entry x y
  nonnegative := fun y ↦ Finset.sum_nonneg fun x _ ↦ mul_nonneg (p.nonnegative x) (K.nonnegative x y)
  total := by
    rw [Finset.sum_comm]
    simpa only [← Finset.mul_sum, K.total, mul_one] using p.total

noncomputable def variation (p q : Law Ω) : ℝ := (∑ x, |p.mass x - q.mass x|) / 2

/-- Total variation contracts under a single common real stochastic matrix. -/
theorem stochasticVariationContraction (p q : Law Ω) (K : StochasticMatrix Ω Υ) :
    variation (push p K) (push q K) ≤ variation p q := by
  unfold variation
  apply div_le_div_of_nonneg_right _ (by norm_num : (0 : ℝ) ≤ 2)
  calc
    (∑ y, |(push p K).mass y - (push q K).mass y|) ≤
        ∑ y, ∑ x, |p.mass x - q.mass x| * K.entry x y := by
      refine Finset.sum_le_sum fun y _ ↦ ?_
      change |(∑ x, p.mass x * K.entry x y) - ∑ x, q.mass x * K.entry x y| ≤ _
      rw [← Finset.sum_sub_distrib]
      simp_rw [← sub_mul]
      calc
        |∑ x, (p.mass x - q.mass x) * K.entry x y| ≤
          ∑ x, |(p.mass x - q.mass x) * K.entry x y| :=
            Finset.abs_sum_le_sum_abs _ _
        _ = _ := by simp only [abs_mul, abs_of_nonneg (K.nonnegative _ _)]
    _ = ∑ x, |p.mass x - q.mass x| := by
      rw [Finset.sum_comm]
      simp only [← Finset.mul_sum, K.total, mul_one]

#print axioms intervalWitnessValues
#print axioms sixFaceIdentifiedInterval
#print axioms restrictedSixFaceIdentifiedEndpoints
#print axioms stochasticVariationContraction

end FFBBPAnalyticalReview.RealFiniteLaws
