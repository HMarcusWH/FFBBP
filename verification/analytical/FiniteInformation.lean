import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Algebra.BigOperators.Field
import Mathlib.Data.Fintype.BigOperators
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Finite Shannon information in nats. A zero joint atom contributes zero
through its multiplicative weight. A zero-probability conditioning column
has the zero vector as a placeholder and contributes zero to every average.
Every logarithm manipulation below checks support before using a log law. -/
open scoped BigOperators
noncomputable section

namespace FFBBPAnalyticalReview.FiniteInformation

variable {H Y Z : Type*} [Fintype H] [Fintype Y]

structure JointLaw (H Y : Type*) [Fintype H] [Fintype Y] where
  atom : H → Y → ℝ
  nonnegative : ∀ h y, 0 ≤ atom h y
  total : ∑ h, ∑ y, atom h y = 1

def prior (p : H → Y → ℝ) (h : H) := ∑ y, p h y
def evidence (p : H → Y → ℝ) (y : Y) := ∑ h, p h y
def posterior (p : H → Y → ℝ) (y : Y) (h : H) := p h y / evidence p y
def entropy {A : Type*} [Fintype A] (p : A → ℝ) := -∑ a, p a * Real.log (p a)
/-- Real-valued KL sum on a support-dominated pair. The posterior/prior pair
used in this module satisfies this support condition at every column. -/
def KL {A : Type*} [Fintype A] (p q : A → ℝ) := ∑ a, p a * Real.log (p a / q a)
def conditionalEntropy (p : H → Y → ℝ) :=
  ∑ y, evidence p y * entropy (posterior p y)
def mutualInformation (p : H → Y → ℝ) :=
  ∑ h, ∑ y, p h y * Real.log (p h y / (prior p h * evidence p y))

omit [Fintype H] in
private theorem atom_le_row (p : H → Y → ℝ) (nn : ∀ h y, 0 ≤ p h y) (h : H) (y : Y) :
    p h y ≤ prior p h :=
  Finset.single_le_sum (fun j _ ↦ nn h j) (Finset.mem_univ y)

omit [Fintype Y] in
private theorem atom_le_col (p : H → Y → ℝ) (nn : ∀ h y, 0 ≤ p h y) (h : H) (y : Y) :
    p h y ≤ evidence p y :=
  Finset.single_le_sum (fun i _ ↦ nn i y) (Finset.mem_univ h)

omit [Fintype Y] in
private theorem weightedPosterior (p : H → Y → ℝ) (nn : ∀ h y, 0 ≤ p h y) (h : H) (y : Y) :
    evidence p y * posterior p y h = p h y := by
  by_cases zero : evidence p y = 0
  · have a : p h y = 0 := le_antisymm ((atom_le_col p nn h y).trans_eq zero) (nn h y)
    simp [zero, a]
  · unfold posterior
    exact mul_div_cancel₀ _ zero

theorem posteriorNormalizes (p : JointLaw H Y) (y : Y) (hy : 0 < evidence p.atom y) :
    ∑ h, posterior p.atom y h = 1 := by
  simp only [posterior, ← Finset.sum_div]
  exact div_self hy.ne'

theorem posteriorSupportedByPrior (p : JointLaw H Y) (y : Y) (h : H)
    (hz : prior p.atom h = 0) : posterior p.atom y h = 0 := by
  have ha := le_antisymm ((atom_le_row p.atom p.nonnegative h y).trans_eq hz) (p.nonnegative h y)
  simp [posterior, ha]

private theorem informationTerm (p : H → Y → ℝ) (nn : ∀ h y, 0 ≤ p h y) (h : H) (y : Y) :
    p h y * Real.log (p h y / (prior p h * evidence p y)) =
    p h y * Real.log (posterior p y h) - p h y * Real.log (prior p h) := by
  by_cases a : p h y = 0
  · simp [a]
  · have ha : 0 < p h y := lt_of_le_of_ne (nn h y) (Ne.symm a)
    have hr := (ha.trans_le (atom_le_row p nn h y)).ne'
    have hc := (ha.trans_le (atom_le_col p nn h y)).ne'
    rw [posterior, Real.log_div a (mul_ne_zero hr hc), Real.log_mul hr hc, Real.log_div a hc]
    ring

private theorem conditionalEntropyExpanded (p : H → Y → ℝ) (nn : ∀ h y, 0 ≤ p h y) :
    conditionalEntropy p = -(∑ h, ∑ y, p h y * Real.log (posterior p y h)) := by
  unfold conditionalEntropy entropy
  rw [Finset.sum_comm (f := fun h y ↦ p h y * Real.log (posterior p y h)), ← Finset.sum_neg_distrib]
  apply Finset.sum_congr rfl
  intro y _
  rw [mul_neg, Finset.mul_sum]
  apply congrArg Neg.neg
  apply Finset.sum_congr rfl
  intro h _
  rw [← mul_assoc, weightedPosterior p nn]

private theorem informationEntropy (p : H → Y → ℝ) (nn : ∀ h y, 0 ≤ p h y) :
    mutualInformation p = entropy (prior p) - conditionalEntropy p := by
  unfold mutualInformation
  simp_rw [informationTerm p nn, Finset.sum_sub_distrib]
  rw [conditionalEntropyExpanded p nn]
  unfold entropy
  have grouped : (∑ h, ∑ y, p h y * Real.log (prior p h)) =
      ∑ h, prior p h * Real.log (prior p h) := by
    apply Finset.sum_congr rfl
    intro h _
    rw [← Finset.sum_mul, prior]
  rw [grouped]
  ring

theorem mutualEqualsEntropyReduction (p : JointLaw H Y) :
    mutualInformation p.atom = entropy (prior p.atom) - conditionalEntropy p.atom :=
  informationEntropy p.atom p.nonnegative

theorem mutualEqualsExpectedPosteriorKL (p : JointLaw H Y) :
    mutualInformation p.atom =
      ∑ y, evidence p.atom y * KL (posterior p.atom y) (prior p.atom) := by
  unfold mutualInformation KL
  rw [Finset.sum_comm]
  apply Finset.sum_congr rfl
  intro y _
  rw [Finset.mul_sum]
  apply Finset.sum_congr rfl
  intro h _
  rw [← mul_assoc, weightedPosterior p.atom p.nonnegative, posterior, div_div, mul_comm (evidence p.atom y)]

/-- Independently sampled hypothesis and observation have zero information.
This applies when every hypothesis induces the same conditional observation law. -/
theorem independentInformationZero (u : H → ℝ) (v : Y → ℝ)
    (hu : ∑ h, u h = 1) (hv : ∑ y, v y = 1) :
    mutualInformation (fun h y ↦ u h * v y) = 0 := by
  have r (h : H) : prior (fun h y ↦ u h * v y) h = u h := by
    simp only [prior, ← Finset.mul_sum, hv, mul_one]
  have c (y : Y) : evidence (fun h y ↦ u h * v y) y = v y := by
    simp only [evidence, ← Finset.sum_mul, hu, one_mul]
  unfold mutualInformation
  apply Finset.sum_eq_zero
  intro h _
  apply Finset.sum_eq_zero
  intro y _
  rw [r, c]
  by_cases zero : u h * v y = 0
  · simp [zero]
  · simp [zero]

/-- Starting with the conditional observation laws of an actual joint law,
derive product factorization, even if some hypotheses have zero prior mass. -/
theorem equalObservationLawsZeroInformation (p : JointLaw H Y) (v : Y → ℝ)
    (hv : ∑ y, v y = 1)
    (common : ∀ h, 0 < prior p.atom h → ∀ y, p.atom h y / prior p.atom h = v y) :
    mutualInformation p.atom = 0 := by
  have productForm : p.atom = (fun h y ↦ prior p.atom h * v y) := by
    funext h y
    by_cases hz : prior p.atom h = 0
    · have ha := le_antisymm ((atom_le_row p.atom p.nonnegative h y).trans_eq hz) (p.nonnegative h y)
      simp [hz, ha]
    · have hr : 0 < prior p.atom h := lt_of_le_of_ne
        (Finset.sum_nonneg fun j _ ↦ p.nonnegative h j) (Ne.symm hz)
      rw [← common h hr y, mul_div_cancel₀ _ hz]
  calc
    mutualInformation p.atom = mutualInformation (fun h y ↦ prior p.atom h * v y) :=
      congrArg mutualInformation productForm
    _ = 0 := independentInformationZero _ _ p.total hv

/-- The gap above the tangent bound used in the finite Gibbs inequality. -/
private def logGap (a b : ℝ) := a * Real.log (a/b) - a + b

private theorem closeGap {a b : ℝ} (ha : 0 ≤ a) (hb : 0 ≤ b) (support : 0 < a → 0 < b)
    (different : a ≠ b) : 0 < logGap a b := by
  by_cases zero : a = 0
  · subst a
    simpa [logGap] using lt_of_le_of_ne hb different
  · have ap := lt_of_le_of_ne ha (Ne.symm zero)
    have bp := support ap
    have nonunit : b/a ≠ 1 := by
      intro one
      exact different (by simpa using ((div_eq_iff zero).mp one).symm)
    have tangent := mul_lt_mul_of_pos_left
      (Real.log_lt_sub_one_of_pos (div_pos bp ap) nonunit) ap
    rw [mul_sub, mul_div_cancel₀ _ zero, mul_one, Real.log_div bp.ne' zero] at tangent
    unfold logGap
    rw [Real.log_div zero bp.ne']
    linarith only [tangent]

private theorem gapNonnegative {a b : ℝ} (ha : 0 ≤ a) (hb : 0 ≤ b)
    (support : 0 < a → 0 < b) : 0 ≤ logGap a b := by
  by_cases eq : a = b
  · simp [eq, logGap]
  · exact (closeGap ha hb support eq).le

private theorem evidenceTotal (p : JointLaw H Y) : ∑ y, evidence p.atom y = 1 := by
  unfold evidence
  rw [Finset.sum_comm]
  exact p.total

private theorem gapSum (p : JointLaw H Y) :
    (∑ h, ∑ y, logGap (p.atom h y) (prior p.atom h * evidence p.atom y)) =
      mutualInformation p.atom := by
  have productTotal : (∑ h, ∑ y, prior p.atom h * evidence p.atom y) = 1 := by
    simp only [← Finset.mul_sum, evidenceTotal, mul_one]
    exact p.total
  unfold logGap mutualInformation
  simp_rw [Finset.sum_add_distrib, Finset.sum_sub_distrib]
  rw [productTotal, p.total]
  ring

private theorem atomGapNonnegative (p : JointLaw H Y) (h : H) (y : Y) :
    0 ≤ logGap (p.atom h y) (prior p.atom h * evidence p.atom y) := by
  have row := atom_le_row p.atom p.nonnegative h y
  have col := atom_le_col p.atom p.nonnegative h y
  have nn := p.nonnegative h y
  exact gapNonnegative nn (mul_nonneg (nn.trans row) (nn.trans col))
    (fun pos ↦ mul_pos (pos.trans_le row) (pos.trans_le col))

theorem mutualInformationNonnegative (p : JointLaw H Y) : 0 ≤ mutualInformation p.atom := by
  rw [← gapSum]
  exact Finset.sum_nonneg fun h _ ↦ Finset.sum_nonneg fun y _ ↦ atomGapNonnegative p h y

theorem zeroMutualInformationIffIndependent (p : JointLaw H Y) :
    mutualInformation p.atom = 0 ↔
      ∀ h y, p.atom h y = prior p.atom h * evidence p.atom y := by
  constructor
  · intro zero h y
    by_contra different
    have row := atom_le_row p.atom p.nonnegative h y
    have col := atom_le_col p.atom p.nonnegative h y
    have nn := p.nonnegative h y
    have pos := closeGap nn (mul_nonneg (nn.trans row) (nn.trans col))
      (fun a ↦ mul_pos (a.trans_le row) (a.trans_le col)) different
    have bound : logGap (p.atom h y) (prior p.atom h * evidence p.atom y) ≤ mutualInformation p.atom := by
      rw [← gapSum]
      exact (Finset.single_le_sum (fun j _ ↦ atomGapNonnegative p h j) (Finset.mem_univ y)).trans
        (Finset.single_le_sum (fun i _ ↦ Finset.sum_nonneg fun j _ ↦ atomGapNonnegative p i j) (Finset.mem_univ h))
    exact (not_lt_of_ge (bound.trans_eq zero)) pos
  · intro factor
    calc
      mutualInformation p.atom = mutualInformation (fun h y ↦ prior p.atom h * evidence p.atom y) :=
        congrArg mutualInformation (funext fun h ↦ funext (factor h))
      _ = 0 := independentInformationZero _ _ p.total (evidenceTotal p)

variable [Fintype Z]

/-- Joint marginal on (H,Y), obtained by summing the third coordinate. -/
def forgetLast (p : H → Y × Z → ℝ) (h : H) (y : Y) := ∑ z, p h (y,z)

/-- Conditional mutual information as the expected conditional log likelihood
ratio of the two posteriors, given (Y,Z) and given Y alone. -/
def conditionalInformation (p : H → Y × Z → ℝ) :=
  ∑ h, ∑ yz, p h yz * Real.log
    (posterior p yz h / posterior (forgetLast p) yz.1 h)

omit [Fintype H] [Fintype Y] in
private theorem marginalNonnegative (p : H → Y × Z → ℝ) (nn : ∀ h yz, 0 ≤ p h yz) :
    ∀ h y, 0 ≤ forgetLast p h y :=
  fun h y ↦ Finset.sum_nonneg fun z _ ↦ nn h (y,z)

omit [Fintype H] in
private theorem priorMarginal (p : H → Y × Z → ℝ) (h : H) : prior (forgetLast p) h = prior p h := by
  simp only [prior, forgetLast, Fintype.sum_prod_type]

private theorem conditionalEntropyDifference (p : H → Y × Z → ℝ) (nn : ∀ h yz, 0 ≤ p h yz) :
    conditionalInformation p = conditionalEntropy (forgetLast p) - conditionalEntropy p := by
  have term (h : H) (yz : Y × Z) :
      p h yz * Real.log (posterior p yz h / posterior (forgetLast p) yz.1 h) =
      p h yz * Real.log (posterior p yz h) - p h yz * Real.log (posterior (forgetLast p) yz.1 h) := by
    by_cases zero : p h yz = 0
    · simp [zero]
    · have ha : 0 < p h yz := lt_of_le_of_ne (nn h yz) (Ne.symm zero)
      have hyz := ha.trans_le (atom_le_col p nn h yz)
      have marginal : 0 < forgetLast p h yz.1 := ha.trans_le
        (Finset.single_le_sum (fun z _ ↦ nn h (yz.1,z)) (Finset.mem_univ yz.2))
      have hy := marginal.trans_le (atom_le_col _ (marginalNonnegative p nn) h yz.1)
      unfold posterior
      rw [Real.log_div (div_ne_zero zero hyz.ne') (div_ne_zero marginal.ne' hy.ne')]
      ring
  have group (h : H) :
      (∑ yz, p h yz * Real.log (posterior (forgetLast p) yz.1 h)) =
      ∑ y, forgetLast p h y * Real.log (posterior (forgetLast p) y h) := by
    simp only [Fintype.sum_prod_type, forgetLast, Finset.sum_mul]
  unfold conditionalInformation
  simp_rw [term, Finset.sum_sub_distrib, group]
  rw [conditionalEntropyExpanded p nn, conditionalEntropyExpanded _ (marginalNonnegative p nn)]
  ring

theorem informationChainRule (p : JointLaw H (Y × Z)) :
    mutualInformation p.atom = mutualInformation (forgetLast p.atom) + conditionalInformation p.atom := by
  rw [informationEntropy _ p.nonnegative, informationEntropy _ (marginalNonnegative _ p.nonnegative),
    conditionalEntropyDifference _ p.nonnegative]
  rw [show prior (forgetLast p.atom) = prior p.atom from funext (priorMarginal p.atom)]
  ring

/-- Adjoin a deterministic function of the observed symbol as a second observation. -/
def duplicate (d : Y → Z) (p : H → Y → ℝ) (h : H) (yz : Y × Z) : ℝ := by
  classical
  exact if yz.2 = d yz.1 then p h yz.1 else 0

omit [Fintype H] [Fintype Y] in
private theorem duplicateMarginal (d : Y → Z) (p : H → Y → ℝ) : forgetLast (duplicate d p) = p := by
  classical
  funext h y
  simp [forgetLast, duplicate]

theorem deterministicCopyConditionalInformationZero (p : JointLaw H Y) (d : Y → Z) :
    conditionalInformation (duplicate d p.atom) = 0 := by
  classical
  unfold conditionalInformation
  rw [duplicateMarginal]
  apply Finset.sum_eq_zero
  intro h _
  apply Finset.sum_eq_zero
  rintro ⟨y,z⟩ _
  by_cases matchCopy : z = d y
  · have same : posterior (duplicate d p.atom) (y,z) h = posterior p.atom y h := by
      simp only [posterior, evidence, duplicate, matchCopy, ite_eq_left]
    rw [same]
    by_cases zero : p.atom h y = 0
    · simp [duplicate, matchCopy, zero]
    · have pos : 0 < p.atom h y := lt_of_le_of_ne (p.nonnegative h y) (Ne.symm zero)
      have hn : posterior p.atom y h ≠ 0 :=
        div_ne_zero zero (pos.trans_le (atom_le_col _ p.nonnegative h y)).ne'
      simp [hn]
  · simp [duplicate, matchCopy]

theorem deterministicCopyPreservesInformation (p : JointLaw H Y) (d : Y → Z) :
    mutualInformation (duplicate d p.atom) = mutualInformation p.atom := by
  classical
  let copied : JointLaw H (Y × Z) := {
    atom := duplicate d p.atom
    nonnegative := fun h yz ↦ by
      unfold duplicate
      split
      · exact p.nonnegative _ _
      · exact le_rfl
    total := by
      change ∑ h, prior (duplicate d p.atom) h = 1
      simp_rw [← priorMarginal, duplicateMarginal]
      exact p.total }
  have chain := informationChainRule copied
  change mutualInformation (duplicate d p.atom) = mutualInformation (forgetLast (duplicate d p.atom)) +
    conditionalInformation (duplicate d p.atom) at chain
  simpa only [duplicateMarginal, deterministicCopyConditionalInformationZero, add_zero] using chain

#print axioms posteriorNormalizes
#print axioms posteriorSupportedByPrior
#print axioms mutualEqualsEntropyReduction
#print axioms mutualEqualsExpectedPosteriorKL
#print axioms independentInformationZero
#print axioms equalObservationLawsZeroInformation
#print axioms mutualInformationNonnegative
#print axioms zeroMutualInformationIffIndependent
#print axioms informationChainRule
#print axioms deterministicCopyConditionalInformationZero
#print axioms deterministicCopyPreservesInformation

end FFBBPAnalyticalReview.FiniteInformation
