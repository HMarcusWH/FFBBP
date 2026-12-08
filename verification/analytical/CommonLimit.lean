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

namespace FFBBPAnalyticalReview.CommonLimit

/-- Probability of the indicated symbol of a Bernoulli(p) draw. -/
private def symbolProbability (p : ℝ) (b : Bool) : ℝ := if b then p else 1-p

/-- The joint mass is the product of the coordinate probabilities on an actual
length-n word. For n=0 the unique word has mass one. -/
def wordProbability (n : ℕ) (p : ℝ) (w : Fin n → Bool) : ℝ :=
  ∏ j, symbolProbability p (w j)

theorem wordTotal (n : ℕ) (p : ℝ) : (∑ w, wordProbability n p w) = 1 := by
  classical
  have hsum : (∑ b : Bool, symbolProbability p b) = 1 := by
    simp [symbolProbability]
  have hexpand := Finset.prod_univ_sum (ι := Fin n)
    (fun _ ↦ (Finset.univ : Finset Bool)) (fun _ b ↦ symbolProbability p b)
  simpa only [wordProbability, Fintype.piFinset_univ, hsum, Finset.prod_const_one] using hexpand.symm

def wordLaw (n : ℕ) (p : ℝ) (hp : p ∈ Set.Icc (0 : ℝ) 1) :
    ProbabilityVector (Fin n → Bool) where
  mass := wordProbability n p
  nonnegative := by
    intro w
    apply Finset.prod_nonneg
    intro j _
    cases hb : w j
    · simpa [symbolProbability, hb] using sub_nonneg.mpr hp.2
    · simpa [symbolProbability, hb] using hp.1
  total := wordTotal n p

/-- At each fixed sample size, any Bernoulli parameter limit gives convergence
of the independent joint word laws in total variation. -/
theorem wordTVTendsto {A : Type*} {l : Filter A} (n : ℕ) (p : A → ℝ) (q : ℝ)
    (hp : ∀ a, p a ∈ Set.Icc (0 : ℝ) 1) (hq : q ∈ Set.Icc (0 : ℝ) 1)
    (hlim : Tendsto p l (𝓝 q)) :
    Tendsto (fun a ↦ totalVariation (wordLaw n (p a) (hp a)) (wordLaw n q hq)) l (𝓝 0) := by
  classical
  have atom (w : Fin n → Bool) : Tendsto (fun a ↦ wordProbability n (p a) w) l
      (𝓝 (wordProbability n q w)) := by
    apply tendsto_finsetProd Finset.univ
    intro j _
    cases hb : w j
    · simpa [symbolProbability, hb] using
        ((tendsto_const_nhds : Tendsto (fun _ : A ↦ (1:ℝ)) l (𝓝 1)).sub hlim)
    · simpa [symbolProbability, hb] using hlim
  have diff (w : Fin n → Bool) : Tendsto
      (fun a ↦ |wordProbability n (p a) w - wordProbability n q w|) l (𝓝 0) := by
    simpa using ((atom w).sub (tendsto_const_nhds :
      Tendsto (fun _ : A ↦ wordProbability n q w) l (𝓝 (wordProbability n q w)))).abs
  have summed := tendsto_finsetSum Finset.univ (fun w _ ↦ diff w)
  simpa only [totalVariation, wordLaw, Finset.sum_const_zero, zero_div] using summed.div_const 2

/-- Bias magnitude ranges over the full punctured interval in the M11 example. -/
abbrev Bias := Set.Ioc (0 : ℝ) (1/4)

private noncomputable def biasPoint (m : ℕ) : Bias :=
  ⟨(1 / ((m:ℝ)+1)) / 4, by
    constructor
    · positivity
    · apply div_le_div_of_nonneg_right _ (by norm_num)
      apply (div_le_iff₀ (by positivity : (0:ℝ) < (m:ℝ)+1)).2
      simp⟩

private theorem biasPointTendsToZero :
    Tendsto (fun m ↦ (biasPoint m : ℝ)) atTop (𝓝 0) := by
  simpa only [biasPoint, zero_div] using
    (tendsto_one_div_add_atTop_nhds_zero_nat (𝕜 := ℝ)).div_const 4

private theorem validBias (s : ℝ) (hs : s ∈ Set.Icc (-1:ℝ) 1) (t : Bias) :
    1/2 + s * (t:ℝ) ∈ Set.Icc (0:ℝ) 1 := by
  have lo := mul_le_mul_of_nonneg_right hs.1 t.property.1.le
  have hi := mul_le_mul_of_nonneg_right hs.2 t.property.1.le
  constructor <;> linarith only [lo, hi, t.property.2]

/-- A single fair reference, real Bernoulli probabilities and a complete
finite sample. Signs -1, +1 give the two M11 labels. A zero direction adds
the neutral label to form the three-label example in M12. -/
noncomputable def biasedWordLaw (n : ℕ) (s : ℝ) (hs : s ∈ Set.Icc (-1 : ℝ) 1) (t : Bias) :
    ProbabilityVector (Fin n → Bool) := wordLaw n _ (validBias s hs t)

def biasRiskBounds (n k : ℕ) (s : Fin (k + 1) → ℝ)
    (hs : ∀ i, s i ∈ Set.Icc (-1 : ℝ) 1) : Set ℝ :=
  {r | ∃ f : Rule (Fin n → Bool) k, ∀ i t,
      1 - score (biasedWordLaw n (s i) (hs i) t) f i ≤ r}

theorem bernoulliFamilyMinimax (n k : ℕ) (s : Fin (k + 1) → ℝ)
    (hs : ∀ i, s i ∈ Set.Icc (-1 : ℝ) 1) :
    IsLeast (biasRiskBounds n k s hs) (1 - chance k) := by
  let q := wordLaw n (1/2) (by constructor <;> norm_num)
  have tv (i : Fin (k + 1)) :
      Tendsto (fun m ↦ totalVariation (biasedWordLaw n (s i) (hs i) (biasPoint m)) q) atTop (𝓝 0) := by
    apply wordTVTendsto
    have sc : Tendsto (fun _ : ℕ ↦ s i) atTop (𝓝 (s i)) := tendsto_const_nhds
    have hc : Tendsto (fun _ : ℕ ↦ (1/2 : ℝ)) atTop (𝓝 (1/2)) := tendsto_const_nhds
    simpa using hc.add (sc.mul biasPointTendsToZero)
  constructor
  · refine ⟨uniformRule _ k, ?_⟩
    intro i t
    rw [uniformScore]
  · rintro r ⟨f, hf⟩
    exact (finiteTVMinimax k (fun i m ↦ biasedWordLaw n (s i) (hs i) (biasPoint m)) q tv).2
      ⟨f, fun i m ↦ hf i (biasPoint m)⟩

def binaryDirection (i : Fin 2) : ℝ := if i = 0 then -1 else 1

private theorem binaryDirectionBounds (i : Fin 2) : binaryDirection i ∈ Set.Icc (-1 : ℝ) 1 := by
  unfold binaryDirection
  split <;> constructor <;> norm_num

theorem bernoulliTwoLabelMinimax (n : ℕ) :
    IsLeast (biasRiskBounds n 1 binaryDirection binaryDirectionBounds) (1/2) := by
  convert bernoulliFamilyMinimax n 1 binaryDirection binaryDirectionBounds using 1
  norm_num [chance]

def ternaryDirection (i : Fin 3) : ℝ := if i = 0 then -1 else if i = 1 then 1 else 0

private theorem ternaryDirectionBounds (i : Fin 3) : ternaryDirection i ∈ Set.Icc (-1 : ℝ) 1 := by
  unfold ternaryDirection
  split
  · constructor <;> norm_num
  · split <;> constructor <;> norm_num

theorem bernoulliThreeLabelMinimax (n : ℕ) :
    IsLeast (biasRiskBounds n 2 ternaryDirection ternaryDirectionBounds) (2/3) := by
  convert bernoulliFamilyMinimax n 2 ternaryDirection ternaryDirectionBounds using 1
  norm_num [chance]

#print axioms wordTotal
#print axioms wordTVTendsto
#print axioms bernoulliFamilyMinimax
#print axioms bernoulliTwoLabelMinimax
#print axioms bernoulliThreeLabelMinimax

end FFBBPAnalyticalReview.CommonLimit
