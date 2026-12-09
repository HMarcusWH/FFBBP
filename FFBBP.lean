import FFBBP.Foundations.Structural
import FFBBP.Foundations.FiniteProbability
import FFBBP.Foundations.PrefixLaws
import FFBBP.Foundations.StatisticalLimits
import FFBBP.Foundations.FiniteLaw
import FFBBP.Foundations.FiniteMoments
import FFBBP.Foundations.SamplingMoments
import FFBBP.Foundations.ConditionalGroups
import FFBBP.Foundations.ConditionalHistory
import FFBBP.Foundations.VariationProperties
import FFBBP.Foundations.BernoulliVariation
import FFBBP.Foundations.ChannelVariation
import FFBBP.Foundations.CountChannelBridge
import FFBBP.Foundations.BinaryDecisionBounds
import FFBBP.Foundations.CommonReferenceBounds
import FFBBP.Foundations.ScoreCountCorrespondence
import FFBBP.Foundations.FiniteDecisionExamples
import FFBBP.Foundations.FixedProbabilityExamples
import FFBBP.Foundations.FixedParityExamples
import FFBBP.Foundations.FixedMetricConditioningExamples
import FFBBP.Foundations.FixedBivariateExamples
import FFBBP.Foundations.FixedSignedCovarianceExamples
import FFBBP.Foundations.FiniteEventBounds
import FFBBP.Foundations.FiniteTwoWeightNormalization
import FFBBP.Foundations.FiniteMidpointSharpness
import FFBBP.Foundations.FiniteSquaredDistance
import FFBBP.Foundations.DoubledGridSquaredDistance
import FFBBP.Foundations.SharedAbsoluteDistance
import FFBBP.Foundations.TwoLawAbsoluteDistance
import FFBBP.Foundations.FiniteRareOutlier
import FFBBP.Foundations.SignedScalarIntervals
import FFBBP.Foundations.SignedMidpoint
import FFBBP.Foundations.FixedEventCounterexamples
import FFBBP.Foundations.ObservationEvidence
import FFBBP.Foundations.FiniteConfidenceDiameter

namespace FFBBP

/-- Minimal arithmetic smoke test for the Lean project, not a research theorem. -/
theorem bootstrapSmoke : (2 : Nat) + 2 = 4 := rfl

namespace AbstractExamples

/-- M04: a fixed three-element example of failure of deterministic reduction. -/
inductive ToyState where
  | a | b | c

def reduceToy : ToyState → Nat
  | .a => 0
  | .b => 0
  | .c => 1

def stepToy : ToyState → ToyState
  | .a => .a
  | .b => .c
  | .c => .c

/-- No single map on reduced values reproduces both successors in this toy example. -/
theorem m04_noReducedMap :
    ¬ ∃ f : Nat → Nat, ∀ s : ToyState,
      reduceToy (stepToy s) = f (reduceToy s) := by
  intro h
  obtain ⟨f, hf⟩ := h
  have ha : 0 = f 0 := hf ToyState.a
  have hb : 1 = f 0 := hf ToyState.b
  exact Nat.noConfusion (ha.trans hb.symm)

/-- M08: counts in a fixed fair-die example; each face has equal weight. -/
def eventA : List Nat := [2, 4, 6]
def eventB : List Nat := [4, 5, 6]
def dieFaces : List Nat := [1, 2, 3, 4, 5, 6]

/-- The two events have three faces each, two shared faces and two uncovered faces. -/
theorem m08_overlapCounts :
    eventA.length = 3 ∧
    eventB.length = 3 ∧
    (eventA.filter (fun x => eventB.contains x)).length = 2 ∧
    (dieFaces.filter (fun x => !(eventA.contains x || eventB.contains x))).length = 2 := by
  decide

/-- M14: equally weighted two-face experiments, with disjoint supports. -/
def facesP : List Nat := [1, 2]
def facesQ : List Nat := [3, 4]

/-- The original supports differ and are disjoint, but their parity lists coincide. -/
theorem m14_parityLoss :
    facesP ≠ facesQ ∧
    facesP.filter (fun x => facesQ.contains x) = [] ∧
    facesP.map (fun x => x % 2) = facesQ.map (fun x => x % 2) := by
  decide

/-- M16: twice the original component values, with two equally weighted outcomes. -/
def allocationA : List (Nat × Nat) := [(1, 1), (1, 1)]
def allocationB : List (Nat × Nat) := [(2, 0), (0, 2)]

/-- Equal sums and component means in the fixed examples, but different equality counts. -/
theorem m16_aggregateAmbiguity :
    allocationA.map (fun x => x.1 + x.2) = allocationB.map (fun x => x.1 + x.2) ∧
    (allocationA.map Prod.fst).sum = (allocationB.map Prod.fst).sum ∧
    (allocationA.map Prod.snd).sum = (allocationB.map Prod.snd).sum ∧
    (allocationA.filter (fun x => x.1 == x.2)).length = 2 ∧
    (allocationB.filter (fun x => x.1 == x.2)).length = 0 := by
  decide

/-- M02: the four starting phases of the periodic word 0011. -/
def toyPhases : List Nat := [0, 1, 2, 3]

def phaseBit (i : Nat) : Nat := if i % 4 < 2 then 0 else 1

def phasePairs : List (Nat × Nat) :=
  toyPhases.map (fun i => (phaseBit i, phaseBit (i + 1)))

def phaseTriples : List (Nat × Nat × Nat) :=
  toyPhases.map (fun i => (phaseBit i, phaseBit (i + 1), phaseBit (i + 2)))

def fairBits : List Nat := [0, 1]

def fairTriples : List (Nat × Nat × Nat) :=
  fairBits.flatMap (fun x => fairBits.flatMap (fun y =>
    fairBits.map (fun z => (x, y, z))))

/-- Fixed enumeration: equal single and pair frequencies for the periodic word,
    but zero occurrences of 000 versus one among eight fair triples. -/
theorem m02_prefixCounts :
    toyPhases.map phaseBit = [0, 0, 1, 1] ∧
    phasePairs = [(0, 0), (0, 1), (1, 1), (1, 0)] ∧
    phaseTriples.length = 4 ∧
    (phaseTriples.filter (fun x => x == (0, 0, 0))).length = 0 ∧
    fairTriples.length = 8 ∧
    (fairTriples.filter (fun x => x == (0, 0, 0))).length = 1 := by
  decide

/-- M05: masses on {0,1,2} expressed as counts with denominator two. -/
def massCountsP : List Nat := [0, 2, 0]
def massCountsQ : List Nat := [1, 0, 1]

/-- Equal mass and first-moment numerators, with L1 numerator four.
    Dividing counts by two gives equal means and TV distance one. -/
theorem m05_equalMeanCounts :
    massCountsP.sum = 2 ∧
    massCountsQ.sum = 2 ∧
    (List.zipWith (fun v m => v * m) [0, 1, 2] massCountsP).sum = 2 ∧
    (List.zipWith (fun v m => v * m) [0, 1, 2] massCountsQ).sum = 2 ∧
    (List.zipWith (fun a b => (a - b) + (b - a)) massCountsP massCountsQ).sum = 4 := by
  decide

/-- M16: deviations of the doubled components from their common scaled mean. -/
def centeredX (x : Nat × Nat) : Int := Int.ofNat x.1 - 1
def centeredY (x : Nat × Nat) : Int := Int.ofNat x.2 - 1

/-- Exact centered sums for the two fixed equal-weight allocation lists.
    With two entries and components scaled by two, the normalization is eight. -/
theorem m16_centeredSums :
    allocationA.length = 2 ∧
    allocationB.length = 2 ∧
    (allocationA.map (fun x => centeredX x * centeredX x)).sum = 0 ∧
    (allocationA.map (fun x => centeredY x * centeredY x)).sum = 0 ∧
    (allocationA.map (fun x => centeredX x * centeredY x)).sum = 0 ∧
    (allocationB.map (fun x => centeredX x * centeredX x)).sum = 2 ∧
    (allocationB.map (fun x => centeredY x * centeredY x)).sum = 2 ∧
    (allocationB.map (fun x => centeredX x * centeredY x)).sum = -2 := by
  decide

/-- M03.02: integer numerators for two fixed pairs of coin probabilities,
    all expressed with denominator 24. The parity and product numerators
    have denominator 576. -/
theorem m03_coinParityCounts :
    (24 * (6 + 6) - 2 * 6 * 6 : Nat) = 216 ∧
    (24 * (3 + 8) - 2 * 3 * 8 : Nat) = 216 ∧
    (6 * 6 : Nat) = 36 ∧
    (3 * 8 : Nat) = 24 ∧
    ((6, 6) : Nat × Nat) ≠ (3, 8) ∧
    ((6, 6) : Nat × Nat) ≠ (8, 3) := by
  decide

/-- M04.02: two equally weighted lists of binary pairs. -/
def equalBits : List (Nat × Nat) := [(0, 0), (1, 1)]
def oppositeBits : List (Nat × Nat) := [(0, 1), (1, 0)]

/-- Fixed marginal counts, equality-event counts and centered product sums.
    The doubled deviations give covariance numerators with denominator eight. -/
theorem m04_binaryMarginalCounts :
    equalBits.length = 2 ∧ oppositeBits.length = 2 ∧
    equalBits.map Prod.fst = [0, 1] ∧
    oppositeBits.map Prod.fst = [0, 1] ∧
    equalBits.map Prod.snd = [0, 1] ∧
    oppositeBits.map Prod.snd = [1, 0] ∧
    (equalBits.filter (fun x => x.1 == x.2)).length = 2 ∧
    (oppositeBits.filter (fun x => x.1 == x.2)).length = 0 ∧
    (equalBits.map (fun x =>
      (2 * Int.ofNat x.1 - 1) * (2 * Int.ofNat x.2 - 1))).sum = 2 ∧
    (oppositeBits.map (fun x =>
      (2 * Int.ofNat x.1 - 1) * (2 * Int.ofNat x.2 - 1))).sum = -2 := by
  decide

/-- M06.02: deterministic values zero and ten, and their two-point mixture. -/
def mixtureLow : List Int := [0, 0]
def mixtureHigh : List Int := [10, 10]
def mixtureBoth : List Int := [0, 10]

/-- The two fixed within-list centered-square sums vanish, while the
    equal-weight mixture has mean five and centered-square sum fifty. -/
theorem m06_mixtureCounts :
    mixtureLow.length = 2 ∧ mixtureHigh.length = 2 ∧ mixtureBoth.length = 2 ∧
    mixtureLow.sum = 0 ∧ mixtureHigh.sum = 20 ∧ mixtureBoth.sum = 10 ∧
    (mixtureLow.map (fun x => x * x)).sum = 0 ∧
    (mixtureHigh.map (fun x => (x - 10) * (x - 10))).sum = 0 ∧
    (mixtureBoth.map (fun x => (x - 5) * (x - 5))).sum = 50 := by
  decide

/-- M16.03: swapping components preserves the two fixed equally weighted
    lists up to reversal, yet their equality-event counts differ. -/
theorem m16_swapCounts :
    allocationA.map (fun x => (x.2, x.1)) = allocationA ∧
    allocationB.map (fun x => (x.2, x.1)) = allocationB.reverse ∧
    (allocationA.filter (fun x => x.1 == x.2)).length = 2 ∧
    (allocationB.filter (fun x => x.1 == x.2)).length = 0 ∧
    ((allocationB.map (fun x => (x.2, x.1))).filter
      (fun x => x.1 == x.2)).length = 0 := by
  decide

/-- M09.01: two binary worlds, observed only at input false. -/
def extrapolationWorldA (_ : Bool) : Bool := false
def extrapolationWorldB (x : Bool) : Bool := x

/-- The worlds agree at the sole observed input and disagree at the other input. -/
theorem m09_observationalAgreement :
    extrapolationWorldA false = extrapolationWorldB false ∧
    extrapolationWorldA true ≠ extrapolationWorldB true := by
  decide

/-- Reuse the checked constructive arithmetic lemmas through the original private names. -/
private theorem repairAddCongr {a b c d : Nat} (h : a = b) (g : c = d) :
    a + c = b + d :=
  FiniteLaw.Arithmetic.repairAddCongr h g

private theorem repairSubCancel (a b : Nat) : (a + b) - b = a :=
  FiniteLaw.Arithmetic.repairSubCancel a b

private theorem repairSubSelfAdd (a b : Nat) : a - (a + b) = 0 :=
  FiniteLaw.Arithmetic.repairSubSelfAdd a b

private theorem repairSubZeroOfLe {a b : Nat} (h : a ≤ b) : a - b = 0 :=
  FiniteLaw.Arithmetic.repairSubZeroOfLe h

private theorem repairAddSubOfLe {a b : Nat} (h : a ≤ b) : a + (b - a) = b :=
  FiniteLaw.Arithmetic.repairAddSubOfLe h

private theorem repairFourMul (n : Nat) : 4 * n = (n + n) + (n + n) := by
  calc
    4 * n = 3 * n + n := Nat.succ_mul 3 n
    _ = (2 * n + n) + n := congrArg (fun x : Nat => x + n) (Nat.succ_mul 2 n)
    _ = ((n + n) + n) + n :=
      congrArg (fun x : Nat => (x + n) + n) (Nat.two_mul n)
    _ = (n + n) + (n + n) := Nat.add_assoc (n + n) n n

/-- M09.02: exact rational risk bound for every positive denominator d
    and prediction numerator r in [0,d]. The two risks are r/d and
    (d-r)/d; the disjunction says at least one is at least one half. -/
theorem m09_worstCaseError (d r : Nat) (hd : 0 < d) (hr : r ≤ d) :
    0 < d ∧ r + (d - r) = d ∧
    (d ≤ 2 * r ∨ d ≤ 2 * (d - r)) := by
  have hs : r + (d - r) = d := repairAddSubOfLe hr
  refine ⟨hd, hs, ?_⟩
  cases Nat.le_total r (d - r) with
  | inl h =>
    apply Or.inr
    have hh : r + (d - r) ≤ (d - r) + (d - r) :=
      Nat.add_le_add_right h (d - r)
    exact Eq.mp (congrArg (fun x : Nat => d ≤ x) (Nat.two_mul (d - r)).symm)
      (Eq.mp (congrArg (fun x : Nat => x ≤ (d - r) + (d - r)) hs) hh)
  | inr h =>
    apply Or.inl
    have hh : r + (d - r) ≤ r + r := Nat.add_le_add_left h r
    exact Eq.mp (congrArg (fun x : Nat => d ≤ x) (Nat.two_mul r).symm)
      (Eq.mp (congrArg (fun x : Nat => x ≤ r + r) hs) hh)

/-- Absolute difference of nonnegative integer counts, with no signed underflow. -/
def batch4CountDistance (a b : Nat) : Nat := (a - b) + (b - a)

/-- L1 numerator for a two-element law with a common positive denominator. -/
def batch4PairL1 (p q : Nat × Nat) : Nat :=
  batch4CountDistance p.1 q.1 + batch4CountDistance p.2 q.2

/-- L1 numerator for a three-element law with a common positive denominator. -/
def batch4TripleL1 (p q : Nat × Nat × Nat) : Nat :=
  batch4CountDistance p.1 q.1 + batch4PairL1 p.2 q.2

private theorem repairDistanceOfLe {a b : Nat} (h : a ≤ b) :
    batch4CountDistance a b = b - a :=
  (congrArg (fun x : Nat => x + (b - a)) (repairSubZeroOfLe h)).trans
    (Nat.zero_add (b - a))

private theorem repairDistanceOfGe {a b : Nat} (h : b ≤ a) :
    batch4CountDistance a b = a - b :=
  (congrArg (fun x : Nat => (a - b) + x) (repairSubZeroOfLe h)).trans
    (Nat.add_zero (a - b))

private theorem repairPairOpposite (n : Nat) :
    batch4PairL1 (n, 0) (0, n) = 2 * n := by
  change batch4CountDistance n 0 + batch4CountDistance 0 n = 2 * n
  calc
    _ = (n - 0) + (n - 0) :=
      repairAddCongr (repairDistanceOfGe (Nat.zero_le n))
        (repairDistanceOfLe (Nat.zero_le n))
    _ = n + n := rfl
    _ = 2 * n := (Nat.two_mul n).symm

/-- M05.03: all rational epsilon=e/d with 0<e<d. Both full count
    vectors normalize to d; their L1 numerator is 2e. Restriction to
    the last two outcomes has positive mass e in each world and the
    same L1 numerator. The full TV is e/d and conditional TV is e/e.
    No integer division is used to represent probability normalization. -/
theorem m05_conditioningAmplification (d e : Nat) (he : 0 < e) (hed : e < d) :
    let p : Nat × Nat × Nat := (d - e, e, 0)
    let q : Nat × Nat × Nat := (d - e, 0, e)
    0 < e ∧ e < d ∧
    p.1 + p.2.1 + p.2.2 = d ∧
    q.1 + q.2.1 + q.2.2 = d ∧
    batch4TripleL1 p q = 2 * e ∧
    p.2.1 + p.2.2 = e ∧ q.2.1 + q.2.2 = e ∧
    p.2 = (e, 0) ∧ q.2 = (0, e) ∧
    batch4PairL1 p.2 q.2 = 2 * e := by
  have hs : (d - e) + e = d :=
    (Nat.add_comm (d - e) e).trans (repairAddSubOfLe (Nat.le_of_lt hed))
  refine ⟨he, hed, hs, hs, ?_, rfl, Nat.zero_add e, rfl, rfl, repairPairOpposite e⟩
  change batch4CountDistance (d - e) (d - e) + batch4PairL1 (e, 0) (0, e) = 2 * e
  have hz : batch4CountDistance (d - e) (d - e) = 0 :=
    (repairDistanceOfLe (Nat.le_refl (d - e))).trans (Nat.sub_self (d - e))
  calc
    _ = 0 + 2 * e := repairAddCongr hz (repairPairOpposite e)
    _ = 2 * e := Nat.zero_add _

/-- M11.01: all rational separations t/(2m) in (0,1/4].
    The two binary laws have common denominator 2m. The first
    coordinate distinguishes the labels; the L1 numerator 4t gives
    TV 2*t/(2*m). The finite count representation does not assert
    the later finite-sample minimax result. -/
theorem m11_bernoulliSeparation (m t : Nat) (ht : 0 < t) (hb : 2 * t ≤ m) :
    let p : Nat × Nat := (m + t, m - t)
    let q : Nat × Nat := (m - t, m + t)
    0 < 2 * m ∧
    p.1 + p.2 = 2 * m ∧ q.1 + q.2 = 2 * m ∧
    q.1 < m ∧ m < p.1 ∧ p ≠ q ∧
    batch4PairL1 p q = 4 * t := by
  have hdouble : t + t ≤ m := Eq.mp
    (congrArg (fun x : Nat => x ≤ m) (Nat.two_mul t)) hb
  have htm : t ≤ m := Nat.le_trans (Nat.le_add_right t t) hdouble
  have hm : 0 < m := Nat.lt_of_lt_of_le ht htm
  have hs : t + (m - t) = m := repairAddSubOfLe htm
  have htotal : (m + t) + (m - t) = 2 * m := calc
    (m + t) + (m - t) = m + (t + (m - t)) := Nat.add_assoc m t (m - t)
    _ = m + m := congrArg (fun x : Nat => m + x) hs
    _ = 2 * m := (Nat.two_mul m).symm
  have hlt : m - t < m := Nat.sub_lt hm ht
  have hgt : m < m + t := Nat.lt_add_of_pos_right ht
  have hle : m - t ≤ m + t :=
    Nat.le_trans (Nat.sub_le m t) (Nat.le_add_right m t)
  have hgapAdd : (t + t) + (m - t) = m + t := calc
    (t + t) + (m - t) = t + (t + (m - t)) := Nat.add_assoc t t (m - t)
    _ = t + m := congrArg (fun x : Nat => t + x) hs
    _ = m + t := Nat.add_comm t m
  have hgap : (m + t) - (m - t) = t + t := calc
    _ = ((t + t) + (m - t)) - (m - t) :=
      congrArg (fun x : Nat => x - (m - t)) hgapAdd.symm
    _ = t + t := repairSubCancel (t + t) (m - t)
  refine ⟨Nat.mul_pos (by decide) hm, htotal,
    (Nat.add_comm (m - t) (m + t)).trans htotal, hlt, hgt, ?_, ?_⟩
  · intro h
    exact (Nat.ne_of_lt (Nat.lt_trans hlt hgt)) (congrArg Prod.fst h).symm
  · change batch4CountDistance (m + t) (m - t) +
      batch4CountDistance (m - t) (m + t) = 4 * t
    calc
      _ = ((m + t) - (m - t)) + ((m + t) - (m - t)) :=
        repairAddCongr (repairDistanceOfGe hle) (repairDistanceOfLe hle)
      _ = (t + t) + (t + t) := repairAddCongr hgap hgap
      _ = 4 * t := (repairFourMul t).symm

private theorem repairMulLeRight {a b : Nat} (h : a ≤ b) (k : Nat) :
    a * k ≤ b * k :=
  FiniteLaw.Arithmetic.repairMulLeRight h k

private theorem repairMulLeLeft {a b : Nat} (h : a ≤ b) (k : Nat) :
    k * a ≤ k * b :=
  FiniteLaw.Arithmetic.repairMulLeLeft h k

private theorem repairPowLe {a b : Nat} (h : a ≤ b) (n : Nat) :
    a ^ n ≤ b ^ n := by
  induction n with
  | zero => exact Nat.le_refl 1
  | succ n ih =>
    exact Nat.le_trans (repairMulLeRight ih a) (repairMulLeLeft h (b ^ n))

private theorem repairMulAdd (a b c : Nat) : a * (b + c) = a * b + a * c :=
  FiniteLaw.Arithmetic.repairMulAdd a b c

private theorem repairMulAssoc (a b c : Nat) : (a * b) * c = a * (b * c) :=
  FiniteLaw.Arithmetic.repairMulAssoc a b c

private theorem repairMulPow (a b k : Nat) : (a * b) ^ k = a ^ k * b ^ k := by
  induction k with
  | zero => rfl
  | succ k ih =>
    change (a * b) ^ k * (a * b) = (a ^ k * a) * (b ^ k * b)
    calc
      _ = (a ^ k * b ^ k) * (a * b) := congrArg (fun x : Nat => x * (a * b)) ih
      _ = a ^ k * (b ^ k * (a * b)) := repairMulAssoc (a ^ k) (b ^ k) (a * b)
      _ = a ^ k * ((b ^ k * a) * b) :=
        congrArg (fun x : Nat => a ^ k * x) (repairMulAssoc (b ^ k) a b).symm
      _ = a ^ k * ((a * b ^ k) * b) :=
        congrArg (fun x : Nat => a ^ k * (x * b)) (Nat.mul_comm (b ^ k) a)
      _ = a ^ k * (a * (b ^ k * b)) :=
        congrArg (fun x : Nat => a ^ k * x) (repairMulAssoc a (b ^ k) b)
      _ = (a ^ k * a) * (b ^ k * b) :=
        (repairMulAssoc (a ^ k) a (b ^ k * b)).symm

/-- M05.04: the all-zero word and its complement for a horizon h.
    With rational epsilon=e/d, the independent-word mass of the
    all-zero event is (d-e)^h/d^h. The two-event count vectors give
    the exact L1 numerator; for a point mass the complement event
    captures the full finite-law TV. The two limits remain prose. -/
theorem m05_horizonGapCounts (d e h : Nat) (he : 0 < e) (hed : e < d) :
    let total := d ^ h
    let zeroMass := (d - e) ^ h
    0 < total ∧ zeroMass ≤ total ∧
    zeroMass + (total - zeroMass) = total ∧
    batch4PairL1 (total, 0) (zeroMass, total - zeroMass) =
      2 * (total - zeroMass) := by
  have hd : 0 < d := Nat.lt_of_lt_of_le he (Nat.le_of_lt hed)
  have hle : (d - e) ^ h ≤ d ^ h :=
    repairPowLe (Nat.sub_le d e) h
  refine ⟨Nat.pow_pos hd, hle, repairAddSubOfLe hle, ?_⟩
  change batch4CountDistance (d ^ h) ((d - e) ^ h) +
    batch4CountDistance 0 (d ^ h - (d - e) ^ h) = 2 * (d ^ h - (d - e) ^ h)
  calc
    _ = (d ^ h - (d - e) ^ h) + ((d ^ h - (d - e) ^ h) - 0) :=
      repairAddCongr (repairDistanceOfGe hle) (repairDistanceOfLe (Nat.zero_le _))
    _ = (d ^ h - (d - e) ^ h) + (d ^ h - (d - e) ^ h) := rfl
    _ = 2 * (d ^ h - (d - e) ^ h) := (Nat.two_mul _).symm

/-- M07.01: balanced words have k heads and k tails, and both
    candidate likelihoods have denominator 5^(2*k). The numerator
    ratio 6^k/4^k equals 3^k/2^k by positive cross multiplication.
    At common denominator ten the true parameter differs from the
    first candidate by one unit. No convergence theorem is asserted. -/
theorem m07_balancedLikelihoodCounts (k : Nat) :
    0 < (4 : Nat) ^ k ∧ 0 < (2 : Nat) ^ k ∧
    (3 * 2 : Nat) ^ k * 2 ^ k = (4 * 1 : Nat) ^ k * 3 ^ k ∧
    (6 : Nat) - 5 = 1 ∧ (6 : Nat) ≠ 5 ∧ (8 : Nat) ≠ 5 := by
  have hl : (6 : Nat) ^ k * 2 ^ k = (12 : Nat) ^ k :=
    (repairMulPow 6 2 k).symm
  have hr : (4 : Nat) ^ k * 3 ^ k = (12 : Nat) ^ k :=
    (repairMulPow 4 3 k).symm
  exact ⟨Nat.pow_pos (by decide), Nat.pow_pos (by decide),
    hl.trans hr.symm, by decide, by decide, by decide⟩

/-- Six nonnegative integer face masses with a common denominator. -/
structure Batch5DieCounts where
  one : Nat
  two : Nat
  three : Nat
  four : Nat
  five : Nat
  six : Nat

/-- The parity law is fair under denominator 2m, with m positive. -/
def batch5FairParity (m : Nat) (p : Batch5DieCounts) : Prop :=
  0 < m ∧
  p.one + p.three + p.five = m ∧
  p.two + p.four + p.six = m

def batch5DieLow (m : Nat) : Batch5DieCounts := ⟨m, 0, 0, m, 0, 0⟩
def batch5DieHigh (m : Nat) : Batch5DieCounts := ⟨m, m, 0, 0, 0, 0⟩

/-- M13.02: exact identified interval on every rational grid with
    denominator 2m. Necessity uses the even-mass constraint;
    sufficiency constructs a compatible six-face distribution. -/
theorem m13_parityIdentifiedGrid (m u : Nat) (hm : 0 < m) :
    (∃ p : Batch5DieCounts, batch5FairParity m p ∧ p.two = u) ↔ u ≤ m := by
  constructor
  · intro h
    obtain ⟨p, hp, hu⟩ := h
    have heven : p.two + p.four + p.six = m := hp.2.2
    have hle : p.two ≤ m := Nat.le_trans (Nat.le_add_right p.two p.four)
      (Nat.le_trans (Nat.le_add_right (p.two + p.four) p.six) (Nat.le_of_eq heven))
    exact Eq.mp (congrArg (fun x : Nat => x ≤ m) hu) hle
  · intro hu
    refine ⟨⟨m, u, 0, m - u, 0, 0⟩, ?_, rfl⟩
    change 0 < m ∧ m + 0 + 0 = m ∧ u + (m - u) + 0 = m
    exact ⟨hm, rfl, repairAddSubOfLe hu⟩

/-- M13.03: after restricting the model family to the two endpoint
    distributions, the identified set contains only those endpoints. -/
theorem m13_endpointIdentifiedSet (m u : Nat) (hm : 0 < m) :
    (∃ p : Batch5DieCounts,
      (p = batch5DieLow m ∨ p = batch5DieHigh m) ∧
      batch5FairParity m p ∧ p.two = u) ↔ u = 0 ∨ u = m := by
  constructor
  · intro h
    obtain ⟨p, hp, _, hu⟩ := h
    cases hp with
    | inl h =>
      cases h
      exact Or.inl hu.symm
    | inr h =>
      cases h
      exact Or.inr hu.symm
  · intro h
    cases h with
    | inl hu =>
      refine ⟨batch5DieLow m, Or.inl rfl, ?_, hu.symm⟩
      change 0 < m ∧ m + 0 + 0 = m ∧ 0 + m + 0 = m
      exact ⟨hm, rfl, Nat.zero_add m⟩
    | inr hu =>
      refine ⟨batch5DieHigh m, Or.inr rfl, ?_, hu.symm⟩
      change 0 < m ∧ m + 0 + 0 = m ∧ m + 0 + 0 = m
      exact ⟨hm, rfl, rfl⟩

/-- All signed sums for n independent equiprobable -1/+1 increments.
    Repeated list entries retain their multiplicities. -/
def batch5FairSignSums : Nat → List Int
  | 0 => [0]
  | n + 1 => (batch5FairSignSums n).flatMap (fun s => [s - 1, s + 1])

/-- M15.01: finite exact moments of the doubled centered count for
    one, two and four fair trials. The corresponding empirical
    proportion variance is the centered-square sum divided by
    2^n * (2n)^2. The identified-grid endpoints have numerator
    separation two under denominator four. General n, nonfair p,
    and the real square-root formula remain outside this declaration. -/
theorem m15_samplingVarianceCounts :
    (batch5FairSignSums 1).length = 2 ∧
    (batch5FairSignSums 1).sum = 0 ∧
    ((batch5FairSignSums 1).map (fun x => x * x)).sum = 2 ∧
    (batch5FairSignSums 2).length = 4 ∧
    (batch5FairSignSums 2).sum = 0 ∧
    ((batch5FairSignSums 2).map (fun x => x * x)).sum = 8 ∧
    (batch5FairSignSums 4).length = 16 ∧
    (batch5FairSignSums 4).sum = 0 ∧
    ((batch5FairSignSums 4).map (fun x => x * x)).sum = 64 ∧
    (batch5DieLow 2).two = 0 ∧ (batch5DieHigh 2).two = 2 := by
  decide

end AbstractExamples

namespace FixedProbabilityExamples

/-- Exact representation correspondence to the original M05.01 data. -/
theorem meanHistoricalCounts :
    meanLawP.atoms.map Prod.fst = [0,1,2] ∧
    meanLawQ.atoms.map Prod.fst = [0,1,2] ∧
    meanLawP.atoms.map Prod.snd = AbstractExamples.massCountsP ∧
    meanLawQ.atoms.map Prod.snd = AbstractExamples.massCountsQ :=
  ⟨rfl,rfl,rfl,rfl⟩

/-- Exact representation correspondence to the original M08.01 data. -/
theorem dieHistoricalFacesAndEvents :
    dieLaw.atoms.map Prod.fst = AbstractExamples.dieFaces ∧
    dieLaw.atoms.map Prod.snd = [1,1,1,1,1,1] ∧
    (∀ x : Nat, dieEventA x = AbstractExamples.eventA.contains x) ∧
    (∀ x : Nat, dieEventB x = AbstractExamples.eventB.contains x) :=
  ⟨rfl,rfl,fun _ => rfl,fun _ => rfl⟩

end FixedProbabilityExamples

namespace FixedParityExamples

/-- The historical denominator-24 coin coordinates are the actual rows. -/
theorem coinHistoricalWeights :
    quarterCoin.atoms = [(0,18),(1,6)] ∧
    eighthCoin.atoms = [(0,21),(1,3)] ∧
    thirdCoin.atoms = [(0,16),(1,8)] :=
  ⟨rfl,rfl,rfl⟩

/-- Exact historical numerator correspondence for the two fixed products. -/
theorem coinHistoricalNumerators :
    FiniteLaw.eventCount coinParityP.atoms (fun x => decide (x=1)) =
      24*(6+6)-2*6*6 ∧
    FiniteLaw.eventCount coinParityQ.atoms (fun x => decide (x=1)) =
      24*(3+8)-2*3*8 ∧
    FiniteLaw.eventCount coinJointP.atoms (fun x => decide (x=(1,1))) = 6*6 ∧
    FiniteLaw.eventCount coinJointQ.atoms (fun x => decide (x=(1,1))) = 3*8 :=
  ⟨rfl,rfl,rfl,rfl⟩

/-- Actual unit-weight rows and the same original face lists and map. -/
theorem faceHistoricalRows :
    faceLawP.atoms.map Prod.fst = AbstractExamples.facesP ∧
    faceLawQ.atoms.map Prod.fst = AbstractExamples.facesQ ∧
    faceLawP.atoms.map Prod.snd = [1,1] ∧
    faceLawQ.atoms.map Prod.snd = [1,1] ∧
    (∀ x : Nat, faceParity x = x % 2) :=
  ⟨rfl,rfl,rfl,rfl,fun _ => rfl⟩

end FixedParityExamples

namespace FixedMetricConditioningExamples

/-- The actual two point-law counts agree with the historical site counts. -/
theorem metricHistoricalCounts :
    FiniteLaw.eventCount metricPointP.atoms (fun x => decide (x=0)) =
      MetricExamples.diracCount 1 0 ∧
    FiniteLaw.eventCount metricPointQ.atoms (fun x => decide (x=0)) =
      MetricExamples.diracCount 0 0 ∧
    FiniteLaw.eventCount metricPointP.atoms (fun x => decide (x=1)) =
      MetricExamples.diracCount 1 1 ∧
    FiniteLaw.eventCount metricPointQ.atoms (fun x => decide (x=1)) =
      MetricExamples.diracCount 0 1 :=
  ⟨rfl,rfl,rfl,rfl⟩

/-- Specialize the original count theorem to this exact fixed witness. -/
theorem exampleHistoricalCounts :
    let p : Nat × Nat × Nat :=
      (FiniteLaw.eventCount exampleP.atoms (fun x => decide (x=0)),
       FiniteLaw.eventCount exampleP.atoms (fun x => decide (x=1)),
       FiniteLaw.eventCount exampleP.atoms (fun x => decide (x=2)))
    let q : Nat × Nat × Nat :=
      (FiniteLaw.eventCount exampleQ.atoms (fun x => decide (x=0)),
       FiniteLaw.eventCount exampleQ.atoms (fun x => decide (x=1)),
       FiniteLaw.eventCount exampleQ.atoms (fun x => decide (x=2)))
    p = (4-1,1,0) ∧ q = (4-1,0,1) ∧
      AbstractExamples.batch4TripleL1 p q = 2 ∧
      AbstractExamples.batch4PairL1 p.2 q.2 = 2 := by
  obtain ⟨_,_,_,_,hfull,_,_,_,_,hrestricted⟩ :=
    AbstractExamples.m05_conditioningAmplification 4 1 (by decide) (by decide)
  exact ⟨rfl,rfl,hfull,hrestricted⟩

end FixedMetricConditioningExamples

namespace FixedBivariateExamples

open FiniteLaw

/-- The actual weighted rows preserve the historical fixtures and unit weights. -/
theorem binaryHistoricalRows :
    equalLaw.atoms = AbstractExamples.equalBits.map (fun x => (x,1)) ∧
    oppositeLaw.atoms = AbstractExamples.oppositeBits.map (fun x => (x,1)) :=
  ⟨rfl,rfl⟩

theorem binaryHistoricalCounts :
    totalMass equalLaw.atoms = 2 ∧ totalMass oppositeLaw.atoms = 2 ∧
    (pushforward equalLaw Prod.fst).atoms.map Prod.fst = [0,1] ∧
    (pushforward oppositeLaw Prod.fst).atoms.map Prod.fst = [0,1] ∧
    (pushforward equalLaw Prod.snd).atoms.map Prod.fst = [0,1] ∧
    (pushforward oppositeLaw Prod.snd).atoms.map Prod.fst = [1,0] ∧
    eventCount equalLaw.atoms equalityEvent = 2 ∧
    eventCount oppositeLaw.atoms equalityEvent = 0 := by
  obtain ⟨h0,h1,h2,h3,h4,h5,h6,h7,_,_⟩ := AbstractExamples.m04_binaryMarginalCounts
  exact ⟨h0,h1,h2,h3,h4,h5,h6,h7⟩

theorem allocationHistoricalRows :
    allocationLawA.atoms = AbstractExamples.allocationA.map (fun x => (x,1)) ∧
    allocationLawB.atoms = AbstractExamples.allocationB.map (fun x => (x,1)) :=
  ⟨rfl,rfl⟩

theorem allocationHistoricalAggregate :
    (pushforward allocationLawA aggregateLabel).atoms.map Prod.fst =
      (pushforward allocationLawB aggregateLabel).atoms.map Prod.fst ∧
    weightedSum allocationLawA.atoms Prod.fst = weightedSum allocationLawB.atoms Prod.fst ∧
    weightedSum allocationLawA.atoms Prod.snd = weightedSum allocationLawB.atoms Prod.snd ∧
    eventCount allocationLawA.atoms equalityEvent = 2 ∧
    eventCount allocationLawB.atoms equalityEvent = 0 := by
  obtain ⟨h0,h1,h2,h3,h4⟩ := AbstractExamples.m16_aggregateAmbiguity
  exact ⟨h0,h1,h2,h3,h4⟩

/-- Nonnegative centered-square sums have historical denominator 2 * 2^2.
    No signed cross-product normalization is claimed here. -/
theorem allocationHistoricalVariances :
    RatioEq (coordinateVariance (pushforward allocationLawA Prod.fst) 2 (by decide))
      ⟨Int.toNat ((AbstractExamples.allocationA.map
        (fun x => AbstractExamples.centeredX x * AbstractExamples.centeredX x)).sum),8,by decide⟩ ∧
    RatioEq (coordinateVariance (pushforward allocationLawA Prod.snd) 2 (by decide))
      ⟨Int.toNat ((AbstractExamples.allocationA.map
        (fun x => AbstractExamples.centeredY x * AbstractExamples.centeredY x)).sum),8,by decide⟩ ∧
    RatioEq (coordinateVariance (pushforward allocationLawB Prod.fst) 2 (by decide))
      ⟨Int.toNat ((AbstractExamples.allocationB.map
        (fun x => AbstractExamples.centeredX x * AbstractExamples.centeredX x)).sum),8,by decide⟩ ∧
    RatioEq (coordinateVariance (pushforward allocationLawB Prod.snd) 2 (by decide))
      ⟨Int.toNat ((AbstractExamples.allocationB.map
        (fun x => AbstractExamples.centeredY x * AbstractExamples.centeredY x)).sum),8,by decide⟩ := by
  obtain ⟨_,_,hax,hay,_,hbx,hby,_⟩ := AbstractExamples.m16_centeredSums
  rw [hax,hay,hbx,hby]
  exact ⟨rfl,rfl,rfl,rfl⟩

theorem allocationHistoricalSwap :
    (pushforward allocationLawA swapCoordinates).atoms.map Prod.fst = AbstractExamples.allocationA ∧
    (pushforward allocationLawB swapCoordinates).atoms.map Prod.fst = AbstractExamples.allocationB.reverse ∧
    eventCount allocationLawA.atoms equalityEvent = 2 ∧
    eventCount allocationLawB.atoms equalityEvent = 0 ∧
    eventCount (pushforward allocationLawB swapCoordinates).atoms equalityEvent = 0 := by
  obtain ⟨h0,h1,h2,h3,h4⟩ := AbstractExamples.m16_swapCounts
  exact ⟨h0,h1,h2,h3,h4⟩

end FixedBivariateExamples

namespace FixedSignedCovarianceExamples

/-- Signed correspondence uses the actual accepted weighted rows. -/
theorem binaryHistoricalCentered :
    centeredNumerator .equalBits = (AbstractExamples.equalBits.map (fun x =>
      (2 * Int.ofNat x.1 - 1) * (2 * Int.ofNat x.2 - 1))).sum ∧
    centeredNumerator .oppositeBits = (AbstractExamples.oppositeBits.map (fun x =>
      (2 * Int.ofNat x.1 - 1) * (2 * Int.ofNat x.2 - 1))).sum :=
  ⟨rfl,rfl⟩

theorem allocationHistoricalCentered :
    centeredNumerator .allocationA = (AbstractExamples.allocationA.map (fun x =>
      AbstractExamples.centeredX x * AbstractExamples.centeredY x)).sum ∧
    centeredNumerator .allocationB = (AbstractExamples.allocationB.map (fun x =>
      AbstractExamples.centeredX x * AbstractExamples.centeredY x)).sum :=
  ⟨rfl,rfl⟩

/-- Invoke the original signed count theorem rather than changing it. -/
theorem binaryHistoricalNormalization :
    centeredNumerator .equalBits = 2 ∧ centeredNumerator .oppositeBits = -2 ∧
    centeredDenominator .equalBits = 8 ∧ centeredDenominator .oppositeBits = 8 := by
  obtain ⟨_,_,_,_,_,_,_,_,h1,h2⟩ := AbstractExamples.m04_binaryMarginalCounts
  exact ⟨binaryHistoricalCentered.1.trans h1,binaryHistoricalCentered.2.trans h2,
    centeredDenominatorEight _,centeredDenominatorEight _⟩

theorem allocationHistoricalNormalization :
    centeredNumerator .allocationA = 0 ∧ centeredNumerator .allocationB = -2 ∧
    centeredDenominator .allocationA = 8 ∧ centeredDenominator .allocationB = 8 := by
  obtain ⟨_,_,_,_,h1,_,_,h2⟩ := AbstractExamples.m16_centeredSums
  exact ⟨allocationHistoricalCentered.1.trans h1,allocationHistoricalCentered.2.trans h2,
    centeredDenominatorEight _,centeredDenominatorEight _⟩

end FixedSignedCovarianceExamples

namespace ThreeElementConditioningExample

open FiniteLaw
open FiniteSupport
open FiniteVariation
open IndexedCountLaws
open VariationProperties

/-- Only the original three-element textbook family from M05.03,
    with rational epsilon = e/d and 0 < e < d. -/
def originalPairs (d e : Nat) : List (Nat × Nat) :=
  [(d-e,d-e),(e,0),(0,e)]

def restrictedPairs (e : Nat) : List (Nat × Nat) :=
  [(0,0),(e,0),(0,e)]

theorem originalMasses (d e : Nat) (he : 0 < e) (hed : e < d) :
    totalMass (pairAtoms 0 true (originalPairs d e)) = d ∧
    totalMass (pairAtoms 0 false (originalPairs d e)) = d := by
  obtain ⟨_,_,hp,_,_,_,_,_,_,_⟩ :=
    AbstractExamples.m05_conditioningAmplification d e he hed
  constructor
  · change (d-e)+(e+0) = d
    exact hp
  · change (d-e)+(0+(e+0)) = d
    exact (congrArg (fun n : Nat => (d-e)+n) (Nat.zero_add e)).trans hp

def beforeP (d e : Nat) (he : 0 < e) (hed : e < d) : Law Nat :=
  pairLaw 0 true (originalPairs d e) d (Nat.lt_trans he hed)
    (originalMasses d e he hed).1

def beforeQ (d e : Nat) (he : 0 < e) (hed : e < d) : Law Nat :=
  pairLaw 0 false (originalPairs d e) d (Nat.lt_trans he hed)
    (originalMasses d e he hed).2

theorem originalRows (d e : Nat) (he : 0 < e) (hed : e < d) :
    (beforeP d e he hed).atoms = [(0,d-e),(1,e),(2,0)] ∧
    (beforeQ d e he hed).atoms = [(0,d-e),(1,0),(2,e)] :=
  ⟨rfl,rfl⟩

theorem beforeL1 (d e : Nat) (he : 0 < e) (hed : e < d) :
    FiniteProbability.pairRowL1 (originalPairs d e) = 2*e := by
  obtain ⟨_,_,_,_,h,_,_,_,_,_⟩ :=
    AbstractExamples.m05_conditioningAmplification d e he hed
  exact h

theorem beforeTV (d e : Nat) (he : 0 < e) (hed : e < d) :
    RatioEq (totalVariation (beforeP d e he hed) (beforeQ d e he hed))
      ⟨e,d,Nat.lt_trans he hed⟩ := by
  refine ratioEqTrans
    (indexedPairVariation 0 (originalPairs d e) d (Nat.lt_trans he hed)
      (originalMasses d e he hed).1 (originalMasses d e he hed).2) ?_
  change FiniteProbability.pairRowL1 (originalPairs d e)*d = e*(2*d)
  exact (congrArg (fun n : Nat => n*d) (beforeL1 d e he hed)).trans
    ((congrArg (fun n : Nat => n*d) (Nat.mul_comm 2 e)).trans
      (FiniteLaw.Arithmetic.repairMulAssoc e 2 d))

theorem eventCounts (d e : Nat) (he : 0 < e) (hed : e < d) :
    eventCount (beforeP d e he hed).atoms FixedMetricConditioningExamples.exampleEvent = e ∧
    eventCount (beforeQ d e he hed).atoms FixedMetricConditioningExamples.exampleEvent = e := by
  change 0+(e+0)=e ∧ 0+(0+e)=e
  exact ⟨Nat.zero_add e,(Nat.zero_add (0+e)).trans (Nat.zero_add e)⟩

theorem eventPositiveP (d e : Nat) (he : 0 < e) (hed : e < d) :
    0 < eventCount (beforeP d e he hed).atoms FixedMetricConditioningExamples.exampleEvent :=
  Eq.mp (congrArg (fun n : Nat => 0 < n) (eventCounts d e he hed).1.symm) he

theorem eventPositiveQ (d e : Nat) (he : 0 < e) (hed : e < d) :
    0 < eventCount (beforeQ d e he hed).atoms FixedMetricConditioningExamples.exampleEvent :=
  Eq.mp (congrArg (fun n : Nat => 0 < n) (eventCounts d e he hed).2.symm) he

theorem eventProbabilities (d e : Nat) (he : 0 < e) (hed : e < d) :
    RatioEq (probability (beforeP d e he hed) FixedMetricConditioningExamples.exampleEvent)
      ⟨e,d,Nat.lt_trans he hed⟩ ∧
    RatioEq (probability (beforeQ d e he hed) FixedMetricConditioningExamples.exampleEvent)
      ⟨e,d,Nat.lt_trans he hed⟩ := by
  constructor
  · change eventCount (beforeP d e he hed).atoms FixedMetricConditioningExamples.exampleEvent*d =
      e*totalMass (beforeP d e he hed).atoms
    exact (congrArg (fun n : Nat => n*d) (eventCounts d e he hed).1).trans
      (congrArg (fun n : Nat => e*n) (originalMasses d e he hed).1.symm)
  · change eventCount (beforeQ d e he hed).atoms FixedMetricConditioningExamples.exampleEvent*d =
      e*totalMass (beforeQ d e he hed).atoms
    exact (congrArg (fun n : Nat => n*d) (eventCounts d e he hed).2).trans
      (congrArg (fun n : Nat => e*n) (originalMasses d e he hed).2.symm)

def afterP (d e : Nat) (he : 0 < e) (hed : e < d) : Law Nat :=
  condition (beforeP d e he hed) FixedMetricConditioningExamples.exampleEvent
    (eventPositiveP d e he hed)

def afterQ (d e : Nat) (he : 0 < e) (hed : e < d) : Law Nat :=
  condition (beforeQ d e he hed) FixedMetricConditioningExamples.exampleEvent
    (eventPositiveQ d e he hed)

theorem restrictedRows (d e : Nat) (he : 0 < e) (hed : e < d) :
    (afterP d e he hed).atoms = [(0,0),(1,e),(2,0)] ∧
    (afterQ d e he hed).atoms = [(0,0),(1,0),(2,e)] :=
  ⟨rfl,rfl⟩

theorem restrictedMasses (d e : Nat) (he : 0 < e) (hed : e < d) :
    totalMass (afterP d e he hed).atoms = e ∧
    totalMass (afterQ d e he hed).atoms = e :=
  ⟨(restrictMass _ _).trans (eventCounts d e he hed).1,
    (restrictMass _ _).trans (eventCounts d e he hed).2⟩

theorem restrictedPairMasses (e : Nat) :
    totalMass (pairAtoms 0 true (restrictedPairs e)) = e ∧
    totalMass (pairAtoms 0 false (restrictedPairs e)) = e := by
  change 0+(e+0)=e ∧ 0+(0+e)=e
  exact ⟨Nat.zero_add e,(Nat.zero_add (0+e)).trans (Nat.zero_add e)⟩

theorem restrictedL1 (d e : Nat) (he : 0 < e) (hed : e < d) :
    FiniteProbability.pairRowL1 (restrictedPairs e) = 2*e := by
  obtain ⟨_,_,_,_,_,_,_,_,_,h⟩ :=
    AbstractExamples.m05_conditioningAmplification d e he hed
  change 0+AbstractExamples.batch4PairL1 (e,0) (0,e) = 2*e
  exact (Nat.zero_add _).trans h

theorem conditionedPointAgreement (d e : Nat) (he : 0 < e) (hed : e < d) :
    LawAgree (afterP d e he hed) (BernoulliVariation.pointLaw 1) ∧
    LawAgree (afterQ d e he hed) (BernoulliVariation.pointLaw 2) :=
  ⟨lawAgreeSymm (BernoulliVariation.pointAgreementOfFullMass 1 (afterP d e he hed) rfl),
    lawAgreeSymm (BernoulliVariation.pointAgreementOfFullMass 2 (afterQ d e he hed) rfl)⟩

theorem afterTV (d e : Nat) (he : 0 < e) (hed : e < d) :
    RatioEq (totalVariation (afterP d e he hed) (afterQ d e he hed)) oneRatio := by
  have h : RatioEq (totalVariation (afterP d e he hed) (afterQ d e he hed))
      ⟨FiniteProbability.pairRowL1 (restrictedPairs e),2*e,
        Nat.mul_pos (Nat.zero_lt_succ 1) he⟩ :=
    indexedPairVariation 0 (restrictedPairs e) e he
      (restrictedPairMasses e).1 (restrictedPairMasses e).2
  refine ratioEqTrans h ?_
  change FiniteProbability.pairRowL1 (restrictedPairs e)*1 = 1*(2*e)
  exact (congrArg (fun n : Nat => n*1) (restrictedL1 d e he hed)).trans
    ((Nat.mul_one _).trans (Nat.one_mul _).symm)

theorem conditionedEventProbabilities (d e : Nat) (he : 0 < e) (hed : e < d) :
    RatioEq (probability (afterP d e he hed) FixedMetricConditioningExamples.exampleEvent) oneRatio ∧
    RatioEq (probability (afterQ d e he hed) FixedMetricConditioningExamples.exampleEvent) oneRatio := by
  constructor
  · change (0+(e+0))*1=1*(0+(e+0))
    exact (Nat.mul_one _).trans (Nat.one_mul _).symm
  · change (0+(0+e))*1=1*(0+(0+e))
    exact (Nat.mul_one _).trans (Nat.one_mul _).symm

/-- The prior concrete d=4, e=1 witness is the same normalized law. -/
theorem fixedWitnessAgreement :
    LawAgree (beforeP 4 1 (by decide) (by decide)) FixedMetricConditioningExamples.exampleP ∧
    LawAgree (beforeQ 4 1 (by decide) (by decide)) FixedMetricConditioningExamples.exampleQ ∧
    LawAgree (afterP 4 1 (by decide) (by decide)) FixedMetricConditioningExamples.exampleRestrictedP ∧
    LawAgree (afterQ 4 1 (by decide) (by decide)) FixedMetricConditioningExamples.exampleRestrictedQ :=
  ⟨lawAgreeRefl _,lawAgreeRefl _,lawAgreeRefl _,lawAgreeRefl _⟩

/-- If e=0, the restricted rows have zero total mass, not a law. -/
theorem nullBoundary (d : Nat) :
    ¬ ∃ K : Law Nat, K.atoms =
      restrictAtoms FixedMetricConditioningExamples.exampleEvent [(0,d),(1,0),(2,0)] := by
  intro h
  exact Nat.not_lt_zero 0 ((normalizationExists _).mp h)

end ThreeElementConditioningExample

namespace FixedPeriodicWordExample

open FiniteLaw

/-- Only the original finite textbook enumerations from M02.03.
    Each listed occurrence receives unit weight. -/
def periodicSingle : Law Nat :=
  ⟨(AbstractExamples.toyPhases.map AbstractExamples.phaseBit).map
    (fun x => (x,1)), by decide⟩

def fairSingle : Law Nat :=
  ⟨AbstractExamples.fairBits.map (fun x => (x,1)), by decide⟩

def periodicPair : Law (Nat × Nat) :=
  ⟨AbstractExamples.phasePairs.map (fun x => (x,1)), by decide⟩

def fairPair : Law (Nat × Nat) :=
  ⟨(AbstractExamples.fairBits.flatMap (fun x =>
    AbstractExamples.fairBits.map (fun y => (x,y)))).map
    (fun x => (x,1)), by decide⟩

def periodicTriple : Law (Nat × Nat × Nat) :=
  ⟨AbstractExamples.phaseTriples.map (fun x => (x,1)), by decide⟩

def fairTriple : Law (Nat × Nat × Nat) :=
  ⟨AbstractExamples.fairTriples.map (fun x => (x,1)), by decide⟩

theorem rowMasses :
    totalMass periodicSingle.atoms = 4 ∧
    totalMass fairSingle.atoms = 2 ∧
    totalMass periodicPair.atoms = 4 ∧
    totalMass fairPair.atoms = 4 ∧
    totalMass periodicTriple.atoms = 4 ∧
    totalMass fairTriple.atoms = 8 :=
  ⟨rfl,rfl,rfl,rfl,rfl,rfl⟩

theorem singleProbabilities :
    RatioEq (atomProbability periodicSingle 0) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability periodicSingle 1) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability fairSingle 0) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability fairSingle 1) ⟨1,2,Nat.zero_lt_succ 1⟩ :=
  ⟨rfl,rfl,rfl,rfl⟩

theorem pairProbabilities :
    RatioEq (atomProbability periodicPair (0,0)) ⟨1,4,Nat.zero_lt_succ 3⟩ ∧
    RatioEq (atomProbability periodicPair (0,1)) ⟨1,4,Nat.zero_lt_succ 3⟩ ∧
    RatioEq (atomProbability periodicPair (1,0)) ⟨1,4,Nat.zero_lt_succ 3⟩ ∧
    RatioEq (atomProbability periodicPair (1,1)) ⟨1,4,Nat.zero_lt_succ 3⟩ ∧
    RatioEq (atomProbability fairPair (0,0)) ⟨1,4,Nat.zero_lt_succ 3⟩ ∧
    RatioEq (atomProbability fairPair (0,1)) ⟨1,4,Nat.zero_lt_succ 3⟩ ∧
    RatioEq (atomProbability fairPair (1,0)) ⟨1,4,Nat.zero_lt_succ 3⟩ ∧
    RatioEq (atomProbability fairPair (1,1)) ⟨1,4,Nat.zero_lt_succ 3⟩ :=
  ⟨rfl,rfl,rfl,rfl,rfl,rfl,rfl,rfl⟩

theorem triple000Probabilities :
    RatioEq (atomProbability periodicTriple (0,0,0)) zeroRatio ∧
    RatioEq (atomProbability fairTriple (0,0,0)) ⟨1,8,Nat.zero_lt_succ 7⟩ :=
  ⟨rfl,rfl⟩

theorem triple000Different :
    ¬ RatioEq (atomProbability periodicTriple (0,0,0))
      (atomProbability fairTriple (0,0,0)) := by
  change ¬ ((0 : Nat) = 4)
  decide

end FixedPeriodicWordExample

namespace FixedDieEndpointExample

open FiniteLaw

/-- Only the two original six-face endpoint distributions, at m = 1. -/
def lowDie : Law Nat :=
  ⟨[(1,1),(2,0),(3,0),(4,1),(5,0),(6,0)], by decide⟩

def highDie : Law Nat :=
  ⟨[(1,1),(2,1),(3,0),(4,0),(5,0),(6,0)], by decide⟩

theorem historicalRows :
    lowDie.atoms =
      [(1,(AbstractExamples.batch5DieLow 1).one),
       (2,(AbstractExamples.batch5DieLow 1).two),
       (3,(AbstractExamples.batch5DieLow 1).three),
       (4,(AbstractExamples.batch5DieLow 1).four),
       (5,(AbstractExamples.batch5DieLow 1).five),
       (6,(AbstractExamples.batch5DieLow 1).six)] ∧
    highDie.atoms =
      [(1,(AbstractExamples.batch5DieHigh 1).one),
       (2,(AbstractExamples.batch5DieHigh 1).two),
       (3,(AbstractExamples.batch5DieHigh 1).three),
       (4,(AbstractExamples.batch5DieHigh 1).four),
       (5,(AbstractExamples.batch5DieHigh 1).five),
       (6,(AbstractExamples.batch5DieHigh 1).six)] :=
  ⟨rfl,rfl⟩

theorem rowMasses :
    totalMass lowDie.atoms = 2 ∧ totalMass highDie.atoms = 2 :=
  ⟨rfl,rfl⟩

theorem lowFaceProbabilities :
    RatioEq (atomProbability lowDie 1) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability lowDie 2) zeroRatio ∧
    RatioEq (atomProbability lowDie 3) zeroRatio ∧
    RatioEq (atomProbability lowDie 4) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability lowDie 5) zeroRatio ∧
    RatioEq (atomProbability lowDie 6) zeroRatio :=
  ⟨rfl,rfl,rfl,rfl,rfl,rfl⟩

theorem highFaceProbabilities :
    RatioEq (atomProbability highDie 1) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability highDie 2) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability highDie 3) zeroRatio ∧
    RatioEq (atomProbability highDie 4) zeroRatio ∧
    RatioEq (atomProbability highDie 5) zeroRatio ∧
    RatioEq (atomProbability highDie 6) zeroRatio :=
  ⟨rfl,rfl,rfl,rfl,rfl,rfl⟩

def evenFaces (x : Nat) : Bool := (x == 2) || (x == 4) || (x == 6)

theorem evenProbabilities :
    RatioEq (probability lowDie evenFaces) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (probability highDie evenFaces) ⟨1,2,Nat.zero_lt_succ 1⟩ :=
  ⟨rfl,rfl⟩

theorem quarterExcluded :
    (¬ RatioEq (atomProbability lowDie 2) ⟨1,4,Nat.zero_lt_succ 3⟩) ∧
    (¬ RatioEq (atomProbability highDie 2) ⟨1,4,Nat.zero_lt_succ 3⟩) := by
  change (¬ ((0 : Nat) = 2)) ∧ (¬ ((4 : Nat) = 2))
  decide

end FixedDieEndpointExample

namespace ScaledDieEndpointExample

open FiniteLaw FixedDieEndpointExample

/-- Only the historical two six-face endpoint distributions, rescaled
    by an arbitrary positive integer. No other law family is introduced. -/
def scaledLow (m : Nat) (hm : 0 < m) : Law Nat :=
  rescale lowDie m hm

def scaledHigh (m : Nat) (hm : 0 < m) : Law Nat :=
  rescale highDie m hm

theorem scaledHistoricalRows (m : Nat) (hm : 0 < m) :
    (scaledLow m hm).atoms =
      [(1,(AbstractExamples.batch5DieLow m).one),
       (2,(AbstractExamples.batch5DieLow m).two),
       (3,(AbstractExamples.batch5DieLow m).three),
       (4,(AbstractExamples.batch5DieLow m).four),
       (5,(AbstractExamples.batch5DieLow m).five),
       (6,(AbstractExamples.batch5DieLow m).six)] ∧
    (scaledHigh m hm).atoms =
      [(1,(AbstractExamples.batch5DieHigh m).one),
       (2,(AbstractExamples.batch5DieHigh m).two),
       (3,(AbstractExamples.batch5DieHigh m).three),
       (4,(AbstractExamples.batch5DieHigh m).four),
       (5,(AbstractExamples.batch5DieHigh m).five),
       (6,(AbstractExamples.batch5DieHigh m).six)] := by
  constructor
  · change [(1,1*m),(2,0*m),(3,0*m),(4,1*m),(5,0*m),(6,0*m)] =
      [(1,m),(2,0),(3,0),(4,m),(5,0),(6,0)]
    rw [Nat.one_mul, Nat.zero_mul]
  · change [(1,1*m),(2,1*m),(3,0*m),(4,0*m),(5,0*m),(6,0*m)] =
      [(1,m),(2,m),(3,0),(4,0),(5,0),(6,0)]
    rw [Nat.one_mul, Nat.zero_mul]

theorem scaledMasses (m : Nat) (hm : 0 < m) :
    totalMass (scaledLow m hm).atoms = 2*m ∧
    totalMass (scaledHigh m hm).atoms = 2*m :=
  ⟨(scaleMass m lowDie.atoms).trans
      (congrArg (fun n : Nat => n*m) rowMasses.1),
    (scaleMass m highDie.atoms).trans
      (congrArg (fun n : Nat => n*m) rowMasses.2)⟩

/-- All Boolean-event probabilities are preserved by positive scaling,
    in particular every individual face probability. -/
theorem scaledLawAgreement (m : Nat) (hm : 0 < m) :
    LawAgree (scaledLow m hm) lowDie ∧
    LawAgree (scaledHigh m hm) highDie :=
  ⟨rescaleAgreement lowDie m hm, rescaleAgreement highDie m hm⟩

theorem scaledFaceTwo (m : Nat) (hm : 0 < m) :
    RatioEq (atomProbability (scaledLow m hm) 2) zeroRatio ∧
    RatioEq (atomProbability (scaledHigh m hm) 2)
      ⟨1,2,Nat.zero_lt_succ 1⟩ :=
  ⟨ratioEqTrans ((scaledLawAgreement m hm).1 (fun y => decide (y = 2)))
      lowFaceProbabilities.2.1,
    ratioEqTrans ((scaledLawAgreement m hm).2 (fun y => decide (y = 2)))
      highFaceProbabilities.2.1⟩

theorem scaledEvenProbabilities (m : Nat) (hm : 0 < m) :
    RatioEq (probability (scaledLow m hm) evenFaces)
      ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (probability (scaledHigh m hm) evenFaces)
      ⟨1,2,Nat.zero_lt_succ 1⟩ :=
  ⟨ratioEqTrans ((scaledLawAgreement m hm).1 evenFaces) evenProbabilities.1,
    ratioEqTrans ((scaledLawAgreement m hm).2 evenFaces) evenProbabilities.2⟩

/-- The probability values for face two, in this explicitly restricted
    two-law family with fair parity, are precisely zero and one half.
    Rational equality is RatioEq, not equality of Ratio records. -/
theorem normalizedEndpointValues (m : Nat) (hm : 0 < m) (r : Ratio) :
    (∃ L : Law Nat, (L = scaledLow m hm ∨ L = scaledHigh m hm) ∧
      RatioEq (probability L evenFaces) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
      RatioEq (atomProbability L 2) r) ↔
    RatioEq r zeroRatio ∨ RatioEq r ⟨1,2,Nat.zero_lt_succ 1⟩ := by
  constructor
  · intro h
    obtain ⟨L,hL,_,hval⟩ := h
    cases hL with
    | inl h =>
      have hv : RatioEq (atomProbability (scaledLow m hm) 2) r := by
        rw [← h]
        exact hval
      exact Or.inl (ratioEqTrans (ratioEqSymm hv) (scaledFaceTwo m hm).1)
    | inr h =>
      have hv : RatioEq (atomProbability (scaledHigh m hm) 2) r := by
        rw [← h]
        exact hval
      exact Or.inr (ratioEqTrans (ratioEqSymm hv) (scaledFaceTwo m hm).2)
  · intro h
    cases h with
    | inl hr =>
      exact ⟨scaledLow m hm, Or.inl rfl, (scaledEvenProbabilities m hm).1,
        ratioEqTrans (scaledFaceTwo m hm).1 (ratioEqSymm hr)⟩
    | inr hr =>
      exact ⟨scaledHigh m hm, Or.inr rfl, (scaledEvenProbabilities m hm).2,
        ratioEqTrans (scaledFaceTwo m hm).2 (ratioEqSymm hr)⟩

theorem scaledQuarterExcluded (m : Nat) (hm : 0 < m) :
    (¬ RatioEq (atomProbability (scaledLow m hm) 2)
      ⟨1,4,Nat.zero_lt_succ 3⟩) ∧
    (¬ RatioEq (atomProbability (scaledHigh m hm) 2)
      ⟨1,4,Nat.zero_lt_succ 3⟩) := by
  constructor
  · intro h
    exact quarterExcluded.1
      (ratioEqTrans
        (ratioEqSymm ((scaledLawAgreement m hm).1 (fun y => decide (y = 2)))) h)
  · intro h
    exact quarterExcluded.2
      (ratioEqTrans
        (ratioEqSymm ((scaledLawAgreement m hm).2 (fun y => decide (y = 2)))) h)

end ScaledDieEndpointExample

namespace NormalizedDieGridExample

open FiniteLaw FixedDieEndpointExample

/-- The historical six-face count record, in odd-then-even row order.
    Every face occurs once, including faces of zero weight. -/
def gridRows (p : AbstractExamples.Batch5DieCounts) : List (Nat × Nat) :=
  [(1,p.one),(3,p.three),(5,p.five),(2,p.two),(4,p.four),(6,p.six)]

theorem gridMassAccounting (p : AbstractExamples.Batch5DieCounts) :
    totalMass (gridRows p) =
      (p.one + p.three + p.five) + (p.two + p.four + p.six) := by
  change p.one + (p.three + (p.five + (p.two + (p.four + p.six)))) =
    (p.one + p.three + p.five) + (p.two + p.four + p.six)
  symm
  rw [Nat.add_assoc p.one p.three p.five,
    Nat.add_assoc p.one (p.three + p.five) (p.two + p.four + p.six),
    Nat.add_assoc p.three p.five (p.two + p.four + p.six),
    Nat.add_assoc p.two p.four p.six]

theorem gridEvenCount (p : AbstractExamples.Batch5DieCounts) :
    eventCount (gridRows p) evenFaces = p.two + p.four + p.six := by
  change 0 + (0 + (0 + (p.two + (p.four + p.six)))) =
    p.two + p.four + p.six
  calc
    _ = 0 + (0 + (p.two + (p.four + p.six))) := Nat.zero_add _
    _ = 0 + (p.two + (p.four + p.six)) := Nat.zero_add _
    _ = p.two + (p.four + p.six) := Nat.zero_add _
    _ = _ := (Nat.add_assoc _ _ _).symm

theorem gridFaceTwoCount (p : AbstractExamples.Batch5DieCounts) :
    eventCount (gridRows p) (fun y => decide (y = 2)) = p.two := by
  change 0 + (0 + (0 + p.two)) = p.two
  calc
    _ = 0 + (0 + p.two) := Nat.zero_add _
    _ = 0 + p.two := Nat.zero_add _
    _ = _ := Nat.zero_add _

theorem gridTotal (m : Nat) (p : AbstractExamples.Batch5DieCounts)
    (h : AbstractExamples.batch5FairParity m p) :
    totalMass (gridRows p) = 2*m := by
  calc
    _ = (p.one + p.three + p.five) + (p.two + p.four + p.six) :=
      gridMassAccounting p
    _ = m + m := Arithmetic.repairAddCongr h.2.1 h.2.2
    _ = 2*m := (Nat.two_mul m).symm

/-- The existing finite Law representation of a fair-parity count record.
    No extra probability axiom or unrestricted law-family premise. -/
def gridLaw (m : Nat) (p : AbstractExamples.Batch5DieCounts)
    (h : AbstractExamples.batch5FairParity m p) : Law Nat :=
  ⟨gridRows p, Eq.mp
    (congrArg (fun n : Nat => 0 < n) (gridTotal m p h).symm)
    (Nat.mul_pos (Nat.zero_lt_succ 1) h.1)⟩

theorem gridParity (m : Nat) (p : AbstractExamples.Batch5DieCounts)
    (h : AbstractExamples.batch5FairParity m p) :
    RatioEq (probability (gridLaw m p h) evenFaces)
      ⟨1,2,Nat.zero_lt_succ 1⟩ := by
  change eventCount (gridRows p) evenFaces * 2 = 1 * totalMass (gridRows p)
  rw [gridEvenCount p, h.2.2, gridTotal m p h, Nat.one_mul, Nat.mul_comm m 2]

theorem gridFaceTwoRatio (m : Nat) (p : AbstractExamples.Batch5DieCounts)
    (h : AbstractExamples.batch5FairParity m p) :
    RatioEq (atomProbability (gridLaw m p h) 2)
      ⟨p.two,2*m,Nat.mul_pos (Nat.zero_lt_succ 1) h.1⟩ := by
  change eventCount (gridRows p) (fun y => decide (y = 2)) * (2*m) =
    p.two * totalMass (gridRows p)
  rw [gridFaceTwoCount p, gridTotal m p h]

/-- M13.02 on the declared denominator-2m rational grid: a normalized
    face-two value u/(2m) is attained by these fair-parity six-face laws
    exactly when u ≤ m. This is not a real-valued interval theorem. -/
theorem normalizedGridValues (m u : Nat) (hm : 0 < m) :
    (∃ (p : AbstractExamples.Batch5DieCounts)
      (hp : AbstractExamples.batch5FairParity m p),
      RatioEq (probability (gridLaw m p hp) evenFaces)
        ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
      RatioEq (atomProbability (gridLaw m p hp) 2)
        ⟨u,2*m,Nat.mul_pos (Nat.zero_lt_succ 1) hm⟩) ↔ u ≤ m := by
  constructor
  · intro h
    obtain ⟨p,hp,_,hv⟩ := h
    have hc : RatioEq
        ⟨p.two,2*m,Nat.mul_pos (Nat.zero_lt_succ 1) hp.1⟩
        ⟨u,2*m,Nat.mul_pos (Nat.zero_lt_succ 1) hm⟩ :=
      ratioEqTrans (ratioEqSymm (gridFaceTwoRatio m p hp)) hv
    change p.two * (2*m) = u * (2*m) at hc
    have hu : p.two = u :=
      Arithmetic.cancelMulEqRight (Nat.mul_pos (Nat.zero_lt_succ 1) hm) hc
    exact (AbstractExamples.m13_parityIdentifiedGrid m u hm).mp ⟨p,hp,hu⟩
  · intro hu
    obtain ⟨p,hp,he⟩ :=
      (AbstractExamples.m13_parityIdentifiedGrid m u hm).mpr hu
    have hc : RatioEq
        ⟨p.two,2*m,Nat.mul_pos (Nat.zero_lt_succ 1) hp.1⟩
        ⟨u,2*m,Nat.mul_pos (Nat.zero_lt_succ 1) hm⟩ := by
      change p.two * (2*m) = u * (2*m)
      exact congrArg (fun n : Nat => n * (2*m)) he
    exact ⟨p,hp,gridParity m p hp,ratioEqTrans (gridFaceTwoRatio m p hp) hc⟩

end NormalizedDieGridExample

#print axioms bootstrapSmoke
#print axioms AbstractExamples.m04_noReducedMap
#print axioms AbstractExamples.m08_overlapCounts
#print axioms AbstractExamples.m14_parityLoss
#print axioms AbstractExamples.m16_aggregateAmbiguity
#print axioms AbstractExamples.m02_prefixCounts
#print axioms AbstractExamples.m05_equalMeanCounts
#print axioms AbstractExamples.m16_centeredSums
#print axioms AbstractExamples.m03_coinParityCounts
#print axioms AbstractExamples.m04_binaryMarginalCounts
#print axioms AbstractExamples.m06_mixtureCounts
#print axioms AbstractExamples.m16_swapCounts

#print axioms AbstractExamples.m09_observationalAgreement
#print axioms AbstractExamples.m09_worstCaseError
#print axioms AbstractExamples.m05_conditioningAmplification
#print axioms AbstractExamples.m11_bernoulliSeparation

#print axioms AbstractExamples.m05_horizonGapCounts
#print axioms AbstractExamples.m07_balancedLikelihoodCounts
#print axioms AbstractExamples.m13_parityIdentifiedGrid
#print axioms AbstractExamples.m13_endpointIdentifiedSet
#print axioms AbstractExamples.m15_samplingVarianceCounts

#print axioms StructuralFoundations.m01_observationLawFactorization
#print axioms StructuralFoundations.m03_orbitQuotientMap
#print axioms StructuralFoundations.m08_logicalAlternatives
#print axioms StructuralFoundations.m13_identifiedSetCharacterization
#print axioms StructuralFoundations.m14_coarseningInclusion

#print axioms FiniteProbability.m01_priorOddsCounts
#print axioms FiniteProbability.m01_squaredRiskLowerBound
#print axioms FiniteProbability.m06_totalVarianceNumerators
#print axioms FiniteProbability.m08_intersectionBounds
#print axioms FiniteProbability.m10_midpointSharpness
#print axioms FiniteProbability.m14_finiteTVContraction

#print axioms PrefixLaws.m02_prefixMarginalization
#print axioms PrefixLaws.m02_cylinderDynkinUniqueness
#print axioms PrefixLaws.m02_conditionalLawAgreement
#print axioms MetricExamples.m05_diracMetricSeparation

#print axioms StatisticalLimits.m07_misspecifiedGrowthCounts
#print axioms StatisticalLimits.m11_binaryCommonLimitBound
#print axioms StatisticalLimits.m12_commonLimitScoreBound
#print axioms StatisticalLimits.m12_threeLabelBound
#print axioms StatisticalLimits.m15_coverageDiameterCounts

#print axioms FiniteLaw.ratioEqRefl
#print axioms FiniteLaw.ratioEqSymm
#print axioms FiniteLaw.ratioLeRefl
#print axioms FiniteLaw.ratioLeTrans
#print axioms FiniteLaw.ratioLeTotal
#print axioms FiniteLaw.ratioEqTrans
#print axioms FiniteLaw.ratioLeAntisymm
#print axioms FiniteLaw.ratioLeCongr
#print axioms FiniteLaw.ratioMulCongr
#print axioms FiniteLaw.ratioAddCongr
#print axioms FiniteLaw.ratioScaleEq
#print axioms FiniteLaw.ratioAddCommon
#print axioms FiniteLaw.normalizationExists
#print axioms FiniteLaw.massZeroIff
#print axioms FiniteLaw.noZeroLaw
#print axioms FiniteLaw.eventCountBounds
#print axioms FiniteLaw.eventCountWhole
#print axioms FiniteLaw.eventCountEmpty
#print axioms FiniteLaw.probabilityNormalization
#print axioms FiniteLaw.eventCountComplement
#print axioms FiniteLaw.eventCountDisjointUnion
#print axioms FiniteLaw.probabilityComplement
#print axioms FiniteLaw.probabilityDisjointUnion
#print axioms FiniteLaw.lawAgreeRefl
#print axioms FiniteLaw.lawAgreeSymm
#print axioms FiniteLaw.lawAgreeTrans
#print axioms FiniteLaw.scaleMass
#print axioms FiniteLaw.scaleEventCount
#print axioms FiniteLaw.rescaleAgreement
#print axioms FiniteLaw.splitAtomCounts
#print axioms FiniteLaw.splitAtomAgreement
#print axioms FiniteLaw.mapMass
#print axioms FiniteLaw.mapEventCount
#print axioms FiniteLaw.pushforwardProbability
#print axioms FiniteLaw.pushforwardCongr
#print axioms FiniteLaw.pushforwardIdentity
#print axioms FiniteLaw.pushforwardComposition

#print axioms FiniteLaw.Arithmetic.repairAddCongr
#print axioms FiniteLaw.Arithmetic.repairSubCancel
#print axioms FiniteLaw.Arithmetic.repairSubSelfAdd
#print axioms FiniteLaw.Arithmetic.repairSubZeroOfLe
#print axioms FiniteLaw.Arithmetic.repairAddSubOfLe
#print axioms FiniteLaw.Arithmetic.repairMulLeRight
#print axioms FiniteLaw.Arithmetic.repairMulLeLeft
#print axioms FiniteLaw.Arithmetic.repairMulAdd
#print axioms FiniteLaw.Arithmetic.repairMulAssoc
#print axioms FiniteLaw.Arithmetic.addFour
#print axioms FiniteLaw.Arithmetic.addMul
#print axioms FiniteLaw.Arithmetic.mulSwap
#print axioms FiniteLaw.Arithmetic.mulLtRight
#print axioms FiniteLaw.Arithmetic.cancelMulRight
#print axioms FiniteLaw.Arithmetic.mulCongr
#print axioms FiniteLaw.Arithmetic.mulRightSwap
#print axioms FiniteLaw.Arithmetic.mulFour
#print axioms FiniteLaw.Arithmetic.cancelMulEqRight
#print axioms FiniteLaw.Arithmetic.positiveMulLeft
#print axioms FiniteLaw.totalMassAppend
#print axioms FiniteLaw.eventCountAppend
#print axioms FiniteLaw.eventCountCongr
#print axioms FiniteLaw.probabilityCongr
#print axioms FiniteLaw.ratioMulOneRight
#print axioms FiniteLaw.ratioMulOneLeft
#print axioms FiniteLaw.rowMass
#print axioms FiniteLaw.productMass
#print axioms FiniteLaw.rowRectCount
#print axioms FiniteLaw.productRectCount
#print axioms FiniteLaw.productRectProbability
#print axioms FiniteLaw.productMarginalLeft
#print axioms FiniteLaw.productMarginalRight
#print axioms FiniteLaw.restrictMass
#print axioms FiniteLaw.restrictEventCount
#print axioms FiniteLaw.conditionExists
#print axioms FiniteLaw.nullConditionRejected
#print axioms FiniteLaw.conditionProbability
#print axioms FiniteLaw.conditionMultiplication
#print axioms FiniteLaw.conditionCertain
#print axioms FiniteLaw.conditioningPositiveCongr
#print axioms FiniteLaw.conditionCongr
#print axioms FiniteLaw.weightedSumCongr
#print axioms FiniteLaw.weightedSumAppend
#print axioms FiniteLaw.weightedSumConst
#print axioms FiniteLaw.weightedSumAdd
#print axioms FiniteLaw.weightedSumMulLeft
#print axioms FiniteLaw.weightedSumScale
#print axioms FiniteLaw.weightedSumMap
#print axioms FiniteLaw.weightedSumIndicator
#print axioms FiniteLaw.expectationIndicator
#print axioms FiniteLaw.expectationConst
#print axioms FiniteLaw.expectationAdd
#print axioms FiniteLaw.expectationRescale
#print axioms FiniteLaw.expectationPushforward
#print axioms FiniteLaw.rowWeightedProduct
#print axioms FiniteLaw.weightedSumProduct
#print axioms FiniteLaw.expectationProduct
#print axioms FiniteLaw.firstMomentScaleCoordinates
#print axioms FiniteLaw.secondMomentScaleCoordinates
#print axioms FiniteLaw.gapSquareIdentity
#print axioms FiniteLaw.pairGapMomentIdentity
#print axioms FiniteLaw.weightedMomentIdentity
#print axioms FiniteLaw.weightedMomentOrder
#print axioms FiniteLaw.varianceNumeratorPairwise
#print axioms FiniteLaw.variancePairwise
#print axioms FiniteLaw.varianceNonnegative
#print axioms FiniteLaw.coordinateMeanScale
#print axioms FiniteLaw.coordinateVarianceScale

#print axioms SamplingArithmetic.exactDifference
#print axioms SamplingArithmetic.squareSum
#print axioms SamplingArithmetic.rawSumExpansion
#print axioms SamplingArithmetic.varianceSumExpansion
#print axioms SamplingArithmetic.firstStepExpand
#print axioms SamplingArithmetic.firstStepCollect
#print axioms SamplingArithmetic.varianceStepExpand
#print axioms SamplingArithmetic.varianceStepCollect
#print axioms SamplingArithmetic.empiricalVarianceRegroup
#print axioms SamplingArithmetic.empiricalVarianceCollect
#print axioms SamplingArithmetic.empiricalMeanCollect
#print axioms SamplingArithmetic.fairVarianceCross
#print axioms SamplingArithmetic.fairMeanCross
#print axioms SamplingMoments.sumLawMass
#print axioms SamplingMoments.sumLawFirstMoment
#print axioms SamplingMoments.sumLawSecondMoment
#print axioms SamplingMoments.sumLawVarianceNumerator
#print axioms SamplingMoments.sumLawVariance
#print axioms SamplingMoments.bernoulliMass
#print axioms SamplingMoments.bernoulliSuccess
#print axioms SamplingMoments.bernoulliFailure
#print axioms SamplingMoments.bernoulliParameterBounds
#print axioms SamplingMoments.bernoulliFirstMoment
#print axioms SamplingMoments.bernoulliSecondMoment
#print axioms SamplingMoments.bernoulliVarianceNumerator
#print axioms SamplingMoments.bernoulliVariance
#print axioms SamplingMoments.sampleBase
#print axioms SamplingMoments.sampleMassPositive
#print axioms SamplingMoments.sampleMassSucc
#print axioms SamplingMoments.sampleMassPower
#print axioms SamplingMoments.bernoulliSupport
#print axioms SamplingMoments.sampleCountSupport
#print axioms SamplingMoments.sampleWordSupport
#print axioms SamplingMoments.sampleWordCountAtoms
#print axioms SamplingMoments.sampleWordCountAgreement
#print axioms SamplingMoments.sampleFirstSucc
#print axioms SamplingMoments.sampleSecondSucc
#print axioms SamplingMoments.sampleFirstClosed
#print axioms SamplingMoments.sampleVarianceSucc
#print axioms SamplingMoments.sampleVarianceClosed
#print axioms SamplingMoments.empiricalMeanFormula
#print axioms SamplingMoments.empiricalVarianceFormula
#print axioms SamplingMoments.fairEmpiricalMean
#print axioms SamplingMoments.fairEmpiricalVariance
#print axioms SamplingMoments.empiricalVarianceZeroSuccess
#print axioms SamplingMoments.empiricalVarianceZeroFailure
#print axioms SamplingMoments.zeroTrialsNotEmpirical

#print axioms ConditionalGroups.insertAbsent
#print axioms ConditionalGroups.insertUnique
#print axioms ConditionalGroups.groupedUnique
#print axioms ConditionalGroups.insertNonempty
#print axioms ConditionalGroups.groupedNonempty
#print axioms ConditionalGroups.lookupInsert
#print axioms ConditionalGroups.lookupGrouped
#print axioms ConditionalGroups.lookupAbsent
#print axioms ConditionalGroups.lookupOccurrence
#print axioms ConditionalGroups.groupedOccurrenceRows
#print axioms ConditionalGroups.groupWeightedInsert
#print axioms ConditionalGroups.groupWeightedAccounting
#print axioms ConditionalGroups.selectedRowsWeighted
#print axioms ConditionalGroups.lookupWeightedRestriction
#print axioms ConditionalGroups.lookupEventCount
#print axioms ConditionalGroups.groupMassWeightedOne
#print axioms ConditionalGroups.groupMassAccounting
#print axioms ConditionalGroups.groupFirstAccounting
#print axioms ConditionalGroups.groupSecondAccounting
#print axioms ConditionalGroups.lookupMass
#print axioms ConditionalGroups.weightedAllZero
#print axioms ConditionalGroups.zeroMassMoments
#print axioms ConditionalGroups.groupPositiveIff
#print axioms ConditionalGroups.groupNullRejected
#print axioms ConditionalGroups.groupConditionalMass
#print axioms ConditionalGroups.groupConditionalAgreement
#print axioms ConditionalGroups.groupConditionalExpectation
#print axioms ConditionalGroups.groupLabelProbability
#print axioms ConditionalGroups.groupWeightSumCommon
#print axioms ConditionalGroups.groupWeightsNormalize

#print axioms ConditionalScales.factorPositiveCase
#print axioms ConditionalScales.factorZeroCase
#print axioms ConditionalScales.factorPositive
#print axioms ConditionalScales.commonScalePositive
#print axioms ConditionalScales.eraseMultiplyCoeffs
#print axioms ConditionalScales.eraseScaledGroups
#print axioms ConditionalScales.multiplyCoeffsInvariant
#print axioms ConditionalScales.scaledGroupsInvariant
#print axioms ConditionalScales.occurrenceInvariant
#print axioms ConditionalScales.eraseOccurrence
#print axioms ConditionalScales.positiveCoeffMass
#print axioms ConditionalScales.nullMeanCoordinate
#print axioms ConditionalScales.meanAtomsMass
#print axioms ConditionalScales.scaledMeanCross
#print axioms ConditionalScales.rowMeanRatio
#print axioms ConditionalScales.rowMeanWeighted
#print axioms ConditionalScales.meanAtomsFirst
#print axioms ConditionalScales.outcomeMass
#print axioms ConditionalScales.jointMeanMass
#print axioms ConditionalScales.jointMeanFirst
#print axioms ConditionalScales.meanTower
#print axioms ConditionalScales.occurrenceConditionalWeighted
#print axioms ConditionalScales.occurrenceConditionalMass
#print axioms ConditionalScales.occurrenceLabelProbability
#print axioms ConditionalScales.occurrenceMeanCoordinate
#print axioms ConditionalScales.meanTermCommon
#print axioms ConditionalScales.meanFoldCommon
#print axioms ConditionalScales.semanticTower
#print axioms ConditionalScales.meanLawSemanticTower
#print axioms ConditionalMoments.nullWithinRow
#print axioms ConditionalMoments.rowSecondSplit
#print axioms ConditionalMoments.secondSplit
#print axioms ConditionalMoments.jointSecondSplit
#print axioms ConditionalMoments.withinMomentOrder
#print axioms ConditionalMoments.withinDifference
#print axioms ConditionalMoments.betweenMomentOrder
#print axioms ConditionalMoments.scaledVarianceIdentity
#print axioms ConditionalMoments.commonNumeratorDecomposition
#print axioms ConditionalMoments.ratioByComponents
#print axioms ConditionalMoments.scaledWithinDenominator
#print axioms ConditionalMoments.withinTermCommon
#print axioms ConditionalMoments.withinFoldCommon
#print axioms ConditionalMoments.commonDenominatorPositive
#print axioms ConditionalMoments.withinScaleCommon
#print axioms ConditionalMoments.betweenScaleCommon
#print axioms ConditionalMoments.totalScaleCommon
#print axioms ConditionalMoments.conditionalTotalVariance
#print axioms ConditionalMoments.varianceAtOne
#print axioms ConditionalMoments.conditionalTotalVarianceNatural
#print axioms ConditionalMoments.occurrenceConditionalVariance
#print axioms ConditionalHistory.historyJointMass
#print axioms ConditionalHistory.historyProjectedAtoms
#print axioms ConditionalHistory.historyRestrictionWeighted
#print axioms ConditionalHistory.historyGroupWeighted
#print axioms ConditionalHistory.historyGroupMass
#print axioms ConditionalHistory.historyGroupPositiveIff
#print axioms ConditionalHistory.historyNullIntersectionRejected
#print axioms ConditionalHistory.intersectionWeighted
#print axioms ConditionalHistory.intersectionMass
#print axioms ConditionalHistory.historyIntersectionAgreement
#print axioms ConditionalHistory.historyIntersectionExpectation
#print axioms ConditionalHistory.historyIntersectionVariance
#print axioms ConditionalHistory.historyGroupProbability
#print axioms ConditionalHistory.historyTotalVariance
#print axioms ConditionalHistory.nullHistoryRejected
#print axioms ConditionalHistory.historyValueTotalVariance
#print axioms ConditionalHistory.zeroGroupMeanAtoms
#print axioms ConditionalHistory.oneGroupMeanAtoms
#print axioms ConditionalHistory.oneAtomVarianceZero
#print axioms ConditionalHistory.varianceZeroRatio
#print axioms ConditionalHistory.ratioAddZeroRight
#print axioms ConditionalHistory.ratioAddZeroLeft
#print axioms ConditionalHistory.singlePositiveBetweenZero
#print axioms ConditionalHistory.singlePositiveTotalWithin
#print axioms ConditionalHistory.concentratedWeighted
#print axioms ConditionalHistory.concentratedVarianceZero
#print axioms ConditionalHistory.withinTermZero
#print axioms ConditionalHistory.deterministicWithinFoldZero
#print axioms ConditionalHistory.deterministicWithinZero
#print axioms ConditionalHistory.deterministicTotalBetween
#print axioms ConditionalHistory.mixtureWithin
#print axioms ConditionalHistory.mixtureBetween
#print axioms ConditionalHistory.mixtureTotal

#print axioms FiniteSupport.insertOccurs
#print axioms FiniteSupport.insertDistinct
#print axioms FiniteSupport.supportDistinct
#print axioms FiniteSupport.supportExact
#print axioms FiniteSupport.inputAppend
#print axioms FiniteSupport.commonSupportDistinct
#print axioms FiniteSupport.commonSupportExact
#print axioms FiniteSupport.commonSupportCoversLeft
#print axioms FiniteSupport.commonSupportCoversRight
#print axioms FiniteSupport.atomProbabilityCount
#print axioms FiniteSupport.absentAtomCount
#print axioms FiniteSupport.sumOnCongr
#print axioms FiniteSupport.sumOnLe
#print axioms FiniteSupport.sumOnAdd
#print axioms FiniteSupport.sumOnMulRight
#print axioms FiniteSupport.sumOnMulLeft
#print axioms FiniteSupport.sumOnZero
#print axioms FiniteSupport.singleContribution
#print axioms FiniteSupport.aggregateWeighted
#print axioms FiniteSupport.aggregateMass
#print axioms FiniteSupport.aggregateEvent
#print axioms FiniteSupport.commonDenPositive
#print axioms FiniteSupport.commonCountMass
#print axioms FiniteSupport.commonCountWeighted
#print axioms FiniteSupport.commonCountEvent
#print axioms FiniteSupport.commonSupportMasses
#print axioms FiniteVariation.pointBalance
#print axioms FiniteVariation.pointUpper
#print axioms FiniteVariation.excessBalance
#print axioms FiniteVariation.excessBound
#print axioms FiniteVariation.l1Excess
#print axioms FiniteVariation.l1Balanced
#print axioms FiniteVariation.weightedExcessBound
#print axioms FiniteVariation.commonCountsBalanced
#print axioms FiniteVariation.variationOnHalfL1
#print axioms FiniteVariation.variationHalfL1
#print axioms FiniteVariation.variationOnNonnegative
#print axioms FiniteVariation.variationOnUnitBound
#print axioms FiniteVariation.variationOnSymmetry
#print axioms FiniteVariation.scoreOnAgreement
#print axioms FiniteVariation.boundedExpectationOn
#print axioms FiniteVariation.boundedExpectation
#print axioms FiniteVariation.eventScoreAgreement
#print axioms FiniteVariation.eventUpperOn
#print axioms FiniteVariation.eventUpper
#print axioms FiniteVariation.positiveEventPoint
#print axioms FiniteVariation.positiveEventCounts
#print axioms FiniteVariation.eventAttainmentOn
#print axioms FiniteVariation.eventAttainment
#print axioms VariationProperties.ratioAddLE
#print axioms VariationProperties.ratioAddComm
#print axioms VariationProperties.ratioAddAssoc
#print axioms VariationProperties.ratioAddCancelLeft
#print axioms VariationProperties.variationOnIndependent
#print axioms VariationProperties.variationSymmetry
#print axioms VariationProperties.variationNonnegative
#print axioms VariationProperties.variationUnitBound
#print axioms VariationProperties.eventLower
#print axioms VariationProperties.eventTwoSided
#print axioms VariationProperties.variationLeast
#print axioms VariationProperties.variationCharacterization
#print axioms VariationProperties.variationZeroOfAgreement
#print axioms VariationProperties.agreementOfVariationZero
#print axioms VariationProperties.variationZeroIff
#print axioms VariationProperties.variationReflexive
#print axioms VariationProperties.boundedExpectationBoth
#print axioms VariationProperties.indicatorAttainment
#print axioms VariationProperties.boundedExpectationAgreement
#print axioms VariationProperties.variationTriangle
#print axioms VariationProperties.variationPushforward
#print axioms VariationProperties.variationCongr
#print axioms VariationProperties.variationRescale
#print axioms VariationProperties.splitHeadVariation
#print axioms VariationProperties.zeroPadAgreement
#print axioms VariationProperties.zeroPadVariation
#print axioms VariationProperties.swapHeadAgreement
#print axioms VariationProperties.swapHeadVariation
#print axioms VariationProperties.toyOverlapVariation
#print axioms VariationProperties.toyDisjointVariation
#print axioms VariationProperties.toyEquivalentVariation

#print axioms ProductVariation.rowEventSection
#print axioms ProductVariation.productEventLeft
#print axioms ProductVariation.sectionSumSwap
#print axioms ProductVariation.productEventRight
#print axioms ProductVariation.productSectionLeft
#print axioms ProductVariation.productSectionRight
#print axioms ProductVariation.productCommonRightUpper
#print axioms ProductVariation.productCommonRight
#print axioms ProductVariation.productCommonLeftUpper
#print axioms ProductVariation.productCommonLeft
#print axioms ProductVariation.productVariationBound
#print axioms ProductVariation.productVariationUnit
#print axioms ProductVariation.productAgreement
#print axioms WordVariation.iidWordMassSucc
#print axioms WordVariation.iidWordMassPower
#print axioms WordVariation.iidWordMassPositive
#print axioms WordVariation.wordLengthStep
#print axioms WordVariation.iidWordLength
#print axioms WordVariation.iidWordZeroAgreement
#print axioms WordVariation.ratioTimesZero
#print axioms WordVariation.ratioTimesSucc
#print axioms WordVariation.ratioTimesCongr
#print axioms WordVariation.ratioTimesLE
#print axioms WordVariation.iidWordVariationBound
#print axioms WordVariation.iidWordVariationUnit
#print axioms WordVariation.iidBernoulliAtoms
#print axioms WordVariation.iidBernoulliAgreement
#print axioms WordVariation.bernoulliWordVariationBound
#print axioms WordVariation.bernoulliCountVariationBound
#print axioms BernoulliVariation.twoPointExcess
#print axioms BernoulliVariation.binarySupportDistinct
#print axioms BernoulliVariation.bernoulliSupportCovers
#print axioms BernoulliVariation.bernoulliCommonSuccess
#print axioms BernoulliVariation.bernoulliDistance
#print axioms BernoulliVariation.subScaleRight
#print axioms BernoulliVariation.gapScaleRight
#print axioms BernoulliVariation.bernoulliEqualMassDistance
#print axioms BernoulliVariation.gridMassPlus
#print axioms BernoulliVariation.gridMassMinus
#print axioms BernoulliVariation.gridDenPositive
#print axioms BernoulliVariation.gridOppositeDistance
#print axioms BernoulliVariation.gridPlusFairDistance
#print axioms BernoulliVariation.gridMinusFairDistance
#print axioms BernoulliVariation.pointVariation
#print axioms BernoulliVariation.pointAgreementOfFullMass
#print axioms BernoulliVariation.sampleWordMassPower
#print axioms BernoulliVariation.zeroWordCountSucc
#print axioms BernoulliVariation.zeroWordCountPower
#print axioms BernoulliVariation.wordDenPositive
#print axioms BernoulliVariation.zeroWordPowerBound
#print axioms BernoulliVariation.zeroBernoulliPointAgreement
#print axioms BernoulliVariation.pointWordHorizon
#print axioms BernoulliVariation.bernoulliHorizon

#print axioms FiniteChannels.channelAtomsMass
#print axioms FiniteChannels.channelAtomsEvent
#print axioms FiniteChannels.commonMassOutputMass
#print axioms FiniteChannels.commonMassEvent
#print axioms FiniteChannels.weightedSumCross
#print axioms FiniteChannels.commonMassAgreement
#print axioms FiniteChannels.channelScalePositive
#print axioms FiniteChannels.rowCoeffPositive
#print axioms FiniteChannels.rowCoeffMass
#print axioms FiniteChannels.rowCoeffUnique
#print axioms FiniteChannels.scaledRowMass
#print axioms FiniteChannels.scaledRowAgreement
#print axioms FiniteChannels.coveringRowMass
#print axioms FiniteChannels.channelOnMass
#print axioms FiniteChannels.channelOnEvent
#print axioms FiniteChannels.channelOnAgreement
#print axioms FiniteChannels.ownSupportCovers
#print axioms FiniteChannels.channelOnCanonical
#print axioms FiniteChannels.channelCoverNonempty
#print axioms ChannelVariation.scaledRowEventBound
#print axioms ChannelVariation.channelOnVariation
#print axioms ChannelVariation.channelVariationBound
#print axioms ChannelVariation.channelInputAgreement
#print axioms ChannelVariation.deterministicRowMass
#print axioms ChannelVariation.deterministicRowEvent
#print axioms ChannelVariation.deterministicCommonMass
#print axioms ChannelVariation.deterministicChannelAgreement

#print axioms IndexedCountLaws.indexedAtomsMass
#print axioms IndexedCountLaws.indexKeysLength
#print axioms IndexedCountLaws.indexKeysLower
#print axioms IndexedCountLaws.indexKeysUpper
#print axioms IndexedCountLaws.indexKeysContains
#print axioms IndexedCountLaws.indexKeysDistinct
#print axioms IndexedCountLaws.indexedAtomsOccurs
#print axioms IndexedCountLaws.indexedAtomsCover
#print axioms IndexedCountLaws.indexedOutsideZero
#print axioms IndexedCountLaws.indexedAtomCount
#print axioms IndexedCountLaws.indexedAtomHead
#print axioms IndexedCountLaws.indexedAtomTail
#print axioms IndexedCountLaws.indexedWeightedShift
#print axioms IndexedCountLaws.pairWeightsLength
#print axioms IndexedCountLaws.pairAtomsMass
#print axioms IndexedCountLaws.pairAtomsCover
#print axioms IndexedCountLaws.indexedPairL1
#print axioms IndexedCountLaws.pairLawMass
#print axioms IndexedCountLaws.commonCountIndexedScale
#print axioms IndexedCountLaws.indexedPairVariation
#print axioms CountChannelBridge.inputPairsLength
#print axioms CountChannelBridge.inputPairL1
#print axioms CountChannelBridge.rowLawMass
#print axioms CountChannelBridge.rowAtExists
#print axioms CountChannelBridge.rowWeightsAtMass
#print axioms CountChannelBridge.rowWeightsAtOccurrence
#print axioms CountChannelBridge.indexedKernelMass
#print axioms CountChannelBridge.indexedKernelOccurrence
#print axioms CountChannelBridge.indexedInputRowExists
#print axioms CountChannelBridge.pairWeightAdd
#print axioms CountChannelBridge.pairWeightMul
#print axioms CountChannelBridge.selectedPlus
#print axioms CountChannelBridge.scaleRowAtoms
#print axioms CountChannelBridge.scaleRowEvent
#print axioms CountChannelBridge.addRowsEvent
#print axioms CountChannelBridge.columnMaxLeft
#print axioms CountChannelBridge.columnMaxRight
#print axioms CountChannelBridge.columnMaxLeast
#print axioms CountChannelBridge.scaleRowLength
#print axioms CountChannelBridge.addRowsLength
#print axioms CountChannelBridge.maxRowLengthBound
#print axioms CountChannelBridge.maxRowLengthLeast
#print axioms CountChannelBridge.channelOutputLength
#print axioms CountChannelBridge.channelOutputCover
#print axioms CountChannelBridge.channelOutputWeightedEvent
#print axioms CountChannelBridge.channelOutputEvent
#print axioms CountChannelBridge.channelOutputAtomCount
#print axioms CountChannelBridge.channelOutputMass
#print axioms CountChannelBridge.legacyOutputMass
#print axioms CountChannelBridge.legacyOutputAgreement
#print axioms CountChannelBridge.legacyCanonicalAgreement
#print axioms CountChannelBridge.legacyInputVariation
#print axioms CountChannelBridge.legacyOutputVariation
#print axioms CountChannelBridge.legacyCountContraction
#print axioms CountChannelBridge.legacyCanonicalContraction

#print axioms FiniteDecisionLaws.scaledAtomsOccurrence
#print axioms FiniteDecisionLaws.scaledAtomsCover
#print axioms FiniteDecisionLaws.channelAtomsLabelCover
#print axioms FiniteDecisionLaws.ruleOutputCover
#print axioms FiniteDecisionLaws.ruleOutputMass
#print axioms FiniteDecisionLaws.ruleOutputEventScore
#print axioms FiniteDecisionLaws.labelSuccessCount
#print axioms FiniteDecisionLaws.labelSuccessErrorCounts
#print axioms FiniteDecisionLaws.labelErrorCount
#print axioms FiniteDecisionLaws.labelSuccessError
#print axioms FiniteDecisionLaws.labelSuccessBounds
#print axioms FiniteDecisionLaws.labelErrorBounds
#print axioms FiniteDecisionLaws.labelProbabilitySumCount
#print axioms FiniteDecisionLaws.labelMassUnit
#print axioms FiniteDecisionLaws.labelCountNormalization
#print axioms FiniteDecisionLaws.labelProbabilityNormalization
#print axioms FiniteDecisionLaws.ruleLabelCountNormalization
#print axioms FiniteDecisionLaws.ruleLabelProbabilityNormalization
#print axioms FiniteDecisionLaws.labelZeroSuccess
#print axioms FiniteDecisionLaws.ruleOutsideLabelZero
#print axioms FiniteDecisionLaws.noEmptyLabelCover
#print axioms FiniteDecisionLaws.noZeroWeightLaw
#print axioms FiniteDecisionLaws.singletonCount
#print axioms FiniteDecisionLaws.singletonSuccess
#print axioms FiniteDecisionLaws.singletonError
#print axioms FiniteDecisionLaws.ruleSuccessScore
#print axioms FiniteDecisionLaws.ruleEventPerturbation
#print axioms FiniteDecisionLaws.ruleSuccessPerturbation
#print axioms FiniteDecisionLaws.ruleErrorPerturbation
#print axioms FiniteDecisionLaws.deterministicRuleAgreement
#print axioms BinaryDecisionBounds.binaryKeysDistinct
#print axioms BinaryDecisionBounds.binaryCountNormalization
#print axioms BinaryDecisionBounds.binarySuccessNormalization
#print axioms BinaryDecisionBounds.binaryErrorIdentities
#print axioms BinaryDecisionBounds.binaryLawErrorBound
#print axioms BinaryDecisionBounds.binaryRuleNormalization
#print axioms BinaryDecisionBounds.binaryRuleErrorBound
#print axioms BinaryDecisionBounds.binaryRuleErrorCrossBound

#print axioms CommonReferenceBounds.sumOnConstant
#print axioms CommonReferenceBounds.minimumCountOnCons
#print axioms CommonReferenceBounds.finiteCountAtMostMean
#print axioms CommonReferenceBounds.uniformComplement
#print axioms CommonReferenceBounds.referenceSuccessAtMostMean
#print axioms CommonReferenceBounds.ruleReferenceSuccessAtMostMean
#print axioms CommonReferenceBounds.commonReferenceAdditiveBound
#print axioms CommonReferenceBounds.commonReferenceErrorBound
#print axioms CommonReferenceBounds.addZeroRightEq
#print axioms CommonReferenceBounds.commonReferenceZeroRadius
#print axioms CommonReferenceBounds.unitAtomsMass
#print axioms CommonReferenceBounds.unitAtomsOccurrence
#print axioms CommonReferenceBounds.unitAtomsCover
#print axioms CommonReferenceBounds.unitAtomsOutsideZero
#print axioms CommonReferenceBounds.unitAtomsPresentCount
#print axioms CommonReferenceBounds.uniformLawMass
#print axioms CommonReferenceBounds.uniformLawCover
#print axioms CommonReferenceBounds.uniformLawSuccess
#print axioms CommonReferenceBounds.uniformLawError
#print axioms CommonReferenceBounds.uniformLawNormalization
#print axioms CommonReferenceBounds.constantCommonMassAgreement
#print axioms CommonReferenceBounds.constantChannelAgreement
#print axioms CommonReferenceBounds.uniformRuleAgreement
#print axioms CommonReferenceBounds.uniformRuleSuccess
#print axioms CommonReferenceBounds.uniformRuleError
#print axioms CommonReferenceBounds.uniformRuleZeroRadiusEquality
#print axioms CommonReferenceBounds.singletonUniformError

#print axioms ScoreCountArithmetic.commonDenominatorPositive
#print axioms ScoreCountArithmetic.referenceFactorPositive
#print axioms ScoreCountArithmetic.familyFactorPositive
#print axioms ScoreCountArithmetic.radiusFactorPositive
#print axioms ScoreCountArithmetic.referenceFactorIdentity
#print axioms ScoreCountArithmetic.familyFactorIdentity
#print axioms ScoreCountArithmetic.radiusFactorIdentity
#print axioms ScoreCountArithmetic.commonDenominatorRatio
#print axioms ScoreCountArithmetic.sameDenominatorLE
#print axioms ScoreCountArithmetic.sameDenominatorAddLE
#print axioms ScoreCountArithmetic.scoreRowsLength
#print axioms ScoreCountArithmetic.scoreRowsSum
#print axioms ScoreCountArithmetic.scoreRowsOccurrence
#print axioms ScoreCountArithmetic.scaledComplement
#print axioms ScoreCountArithmetic.historicalErrorBoundRatio
#print axioms ScoreCountCorrespondence.tableDenPositive
#print axioms ScoreCountCorrespondence.referenceCountRatio
#print axioms ScoreCountCorrespondence.alternativeCountRatio
#print axioms ScoreCountCorrespondence.radiusCountRatio
#print axioms ScoreCountCorrespondence.referenceCountSum
#print axioms ScoreCountCorrespondence.alternativeCountBound
#print axioms ScoreCountCorrespondence.referenceCountBound
#print axioms ScoreCountCorrespondence.perturbationCount
#print axioms ScoreCountCorrespondence.tableRowsLength
#print axioms ScoreCountCorrespondence.tableRowsNormalization
#print axioms ScoreCountCorrespondence.tableRowsPremises
#print axioms ScoreCountCorrespondence.historicalRowsBound
#print axioms ScoreCountCorrespondence.tableHistoricalWitness
#print axioms ScoreCountCorrespondence.tableErrorAgreement
#print axioms ScoreCountCorrespondence.tableErrorTransport
#print axioms ScoreCountCorrespondence.tableHistoricalErrorBound
#print axioms ScoreCountCorrespondence.binaryReferenceSum
#print axioms ScoreCountCorrespondence.threeReferenceSum
#print axioms ScoreCountCorrespondence.binaryHistoricalCountBound
#print axioms ScoreCountCorrespondence.threeHistoricalCountBound
#print axioms ScoreCountCorrespondence.tableErrorAtLength
#print axioms ScoreCountCorrespondence.binaryHistoricalErrorBound
#print axioms ScoreCountCorrespondence.threeHistoricalErrorBound
#print axioms ScoreCountCorrespondence.tableFromRulePerturbation
#print axioms ScoreCountCorrespondence.ruleHistoricalErrorBound

#print axioms FiniteDecisionExamples.gridDeltaLe
#print axioms FiniteDecisionExamples.gridBiasPositive
#print axioms FiniteDecisionExamples.gridBiasUpper
#print axioms FiniteDecisionExamples.gridBiasEndpoint
#print axioms FiniteDecisionExamples.plusMass
#print axioms FiniteDecisionExamples.minusMass
#print axioms FiniteDecisionExamples.fairMass
#print axioms FiniteDecisionExamples.plusMinusDistance
#print axioms FiniteDecisionExamples.plusFairDistance
#print axioms FiniteDecisionExamples.minusFairDistance
#print axioms FiniteDecisionExamples.positiveRatioNotZero
#print axioms FiniteDecisionExamples.nonzeroDistanceNotAgree
#print axioms FiniteDecisionExamples.gridLawsDistinct
#print axioms FiniteDecisionExamples.plusWordMass
#print axioms FiniteDecisionExamples.minusWordMass
#print axioms FiniteDecisionExamples.fairWordMass
#print axioms FiniteDecisionExamples.plusMinusWordBound
#print axioms FiniteDecisionExamples.plusFairWordBound
#print axioms FiniteDecisionExamples.minusFairWordBound
#print axioms FiniteDecisionExamples.ratioNonnegative
#print axioms FiniteDecisionExamples.fairWordRadiusBound
#print axioms FiniteDecisionExamples.threeKeysDistinct
#print axioms FiniteDecisionExamples.binaryUniformErrorValue
#print axioms FiniteDecisionExamples.threeUniformErrorValue
#print axioms FiniteDecisionExamples.neutralWordIdentity
#print axioms FiniteDecisionExamples.binaryFamilyRadius
#print axioms FiniteDecisionExamples.threeFamilyRadius
#print axioms FiniteDecisionExamples.binaryErrorSumBound
#print axioms FiniteDecisionExamples.binaryReferenceBound
#print axioms FiniteDecisionExamples.threeReferenceBound
#print axioms FiniteDecisionExamples.binaryHistoricalBound
#print axioms FiniteDecisionExamples.threeHistoricalBound
#print axioms FiniteDecisionExamples.zeroWordAgree
#print axioms FiniteDecisionExamples.zeroWordRadius
#print axioms FiniteDecisionExamples.zeroOppositeRadius
#print axioms FiniteDecisionExamples.binaryZeroBound
#print axioms FiniteDecisionExamples.threeZeroBound
#print axioms FiniteDecisionExamples.uniformBinaryError
#print axioms FiniteDecisionExamples.uniformThreeError
#print axioms FiniteDecisionExamples.uniformBinaryZeroEquality
#print axioms FiniteDecisionExamples.uniformThreeZeroEquality

#print axioms FixedProbabilityExamples.meanLawMasses
#print axioms FixedProbabilityExamples.meanPointAgreement
#print axioms FixedProbabilityExamples.meanPExpectation
#print axioms FixedProbabilityExamples.meanQExpectation
#print axioms FixedProbabilityExamples.equalMeanValues
#print axioms FixedProbabilityExamples.equalMeanTVOne
#print axioms FixedProbabilityExamples.equalMeanLawsDistinct
#print axioms FixedProbabilityExamples.dieMass
#print axioms FixedProbabilityExamples.dieAProbability
#print axioms FixedProbabilityExamples.dieBProbability
#print axioms FixedProbabilityExamples.dieIntersectionProbability
#print axioms FixedProbabilityExamples.dieUnionProbability
#print axioms FixedProbabilityExamples.dieUncoveredProbability
#print axioms FixedProbabilityExamples.dieMarginalSum
#print axioms FixedProbabilityExamples.dieOverlapPositive
#print axioms FixedProbabilityExamples.dieUncoveredPositive
#print axioms FixedProbabilityExamples.meanHistoricalCounts
#print axioms FixedProbabilityExamples.dieHistoricalFacesAndEvents

#print axioms FixedParityExamples.coinMasses
#print axioms FixedParityExamples.quarterCoinProbability
#print axioms FixedParityExamples.eighthCoinProbability
#print axioms FixedParityExamples.thirdCoinProbability
#print axioms FixedParityExamples.coinJointMasses
#print axioms FixedParityExamples.coinParityPProbability
#print axioms FixedParityExamples.coinParityQProbability
#print axioms FixedParityExamples.coinParityTVZero
#print axioms FixedParityExamples.coinParityAgreement
#print axioms FixedParityExamples.coinJointPProbability
#print axioms FixedParityExamples.coinJointQProbability
#print axioms FixedParityExamples.coinJointProductDifference
#print axioms FixedParityExamples.coinJointNonagreement
#print axioms FixedParityExamples.faceMasses
#print axioms FixedParityExamples.faceBeforeTVOne
#print axioms FixedParityExamples.faceBeforeNonagreement
#print axioms FixedParityExamples.faceParityProbabilities
#print axioms FixedParityExamples.faceAfterTVZero
#print axioms FixedParityExamples.faceParityAgreement
#print axioms FixedParityExamples.coinHistoricalWeights
#print axioms FixedParityExamples.coinHistoricalNumerators
#print axioms FixedParityExamples.faceHistoricalRows

#print axioms FixedMetricConditioningExamples.metricPointRows
#print axioms FixedMetricConditioningExamples.metricPointMasses
#print axioms FixedMetricConditioningExamples.metricPointTV
#print axioms FixedMetricConditioningExamples.metricOppositeEvents
#print axioms FixedMetricConditioningExamples.metricPointNonagreement
#print axioms FixedMetricConditioningExamples.metricGroundCostValue
#print axioms FixedMetricConditioningExamples.metricForcedCouplingCost
#print axioms FixedMetricConditioningExamples.metricCostThreshold
#print axioms FixedMetricConditioningExamples.exampleMasses
#print axioms FixedMetricConditioningExamples.exampleEventCounts
#print axioms FixedMetricConditioningExamples.exampleEventPositiveP
#print axioms FixedMetricConditioningExamples.exampleEventPositiveQ
#print axioms FixedMetricConditioningExamples.exampleEventProbabilities
#print axioms FixedMetricConditioningExamples.exampleBeforeTV
#print axioms FixedMetricConditioningExamples.exampleRestrictedRows
#print axioms FixedMetricConditioningExamples.exampleRestrictedMasses
#print axioms FixedMetricConditioningExamples.exampleRestrictedPointAgreement
#print axioms FixedMetricConditioningExamples.exampleAfterTV
#print axioms FixedMetricConditioningExamples.exampleNullBoundary
#print axioms FixedMetricConditioningExamples.metricHistoricalCounts
#print axioms FixedMetricConditioningExamples.exampleHistoricalCounts

#print axioms FixedBivariateExamples.binaryRows
#print axioms FixedBivariateExamples.binaryMasses
#print axioms FixedBivariateExamples.binaryFirstMarginals
#print axioms FixedBivariateExamples.binarySecondMarginals
#print axioms FixedBivariateExamples.binaryFirstAgreement
#print axioms FixedBivariateExamples.binarySecondAgreement
#print axioms FixedBivariateExamples.binaryEqualityProbabilities
#print axioms FixedBivariateExamples.binaryJointTVOne
#print axioms FixedBivariateExamples.binaryJointDistinct
#print axioms FixedBivariateExamples.allocationRows
#print axioms FixedBivariateExamples.allocationMasses
#print axioms FixedBivariateExamples.allocationAggregateRows
#print axioms FixedBivariateExamples.allocationAggregateAgreement
#print axioms FixedBivariateExamples.allocationAggregateValue
#print axioms FixedBivariateExamples.allocationComponentMeans
#print axioms FixedBivariateExamples.allocationComponentVariances
#print axioms FixedBivariateExamples.allocationEqualityProbabilities
#print axioms FixedBivariateExamples.allocationJointTVOne
#print axioms FixedBivariateExamples.allocationJointDistinct
#print axioms FixedBivariateExamples.allocationSwapRows
#print axioms FixedBivariateExamples.allocationSwapAgreement
#print axioms FixedBivariateExamples.binaryHistoricalRows
#print axioms FixedBivariateExamples.binaryHistoricalCounts
#print axioms FixedBivariateExamples.allocationHistoricalRows
#print axioms FixedBivariateExamples.allocationHistoricalAggregate
#print axioms FixedBivariateExamples.allocationHistoricalVariances
#print axioms FixedBivariateExamples.allocationHistoricalSwap

#print axioms FixedSignedCovarianceExamples.coordinateScalePositive
#print axioms FixedSignedCovarianceExamples.doubledScaleIdentity
#print axioms FixedSignedCovarianceExamples.fixtureMass
#print axioms FixedSignedCovarianceExamples.commonMeans
#print axioms FixedSignedCovarianceExamples.binaryProductMoments
#print axioms FixedSignedCovarianceExamples.allocationProductMoments
#print axioms FixedSignedCovarianceExamples.meanProductQuarter
#print axioms FixedSignedCovarianceExamples.momentDenominatorPositive
#print axioms FixedSignedCovarianceExamples.centeredDenominatorPositive
#print axioms FixedSignedCovarianceExamples.centeredDenominatorEight
#print axioms FixedSignedCovarianceExamples.binaryCenteredNumerators
#print axioms FixedSignedCovarianceExamples.allocationCenteredNumerators
#print axioms FixedSignedCovarianceExamples.centeredMomentAgreement
#print axioms FixedSignedCovarianceExamples.binaryCovarianceValues
#print axioms FixedSignedCovarianceExamples.allocationCovarianceValues
#print axioms FixedSignedCovarianceExamples.binaryMomentCovarianceValues
#print axioms FixedSignedCovarianceExamples.allocationMomentCovarianceValues
#print axioms FixedSignedCovarianceExamples.covarianceSigns
#print axioms FixedSignedCovarianceExamples.binaryHistoricalCentered
#print axioms FixedSignedCovarianceExamples.allocationHistoricalCentered
#print axioms FixedSignedCovarianceExamples.binaryHistoricalNormalization
#print axioms FixedSignedCovarianceExamples.allocationHistoricalNormalization

#print axioms ThreeElementConditioningExample.originalMasses
#print axioms ThreeElementConditioningExample.originalRows
#print axioms ThreeElementConditioningExample.beforeL1
#print axioms ThreeElementConditioningExample.beforeTV
#print axioms ThreeElementConditioningExample.eventCounts
#print axioms ThreeElementConditioningExample.eventPositiveP
#print axioms ThreeElementConditioningExample.eventPositiveQ
#print axioms ThreeElementConditioningExample.eventProbabilities
#print axioms ThreeElementConditioningExample.restrictedRows
#print axioms ThreeElementConditioningExample.restrictedMasses
#print axioms ThreeElementConditioningExample.restrictedPairMasses
#print axioms ThreeElementConditioningExample.restrictedL1
#print axioms ThreeElementConditioningExample.conditionedPointAgreement
#print axioms ThreeElementConditioningExample.afterTV
#print axioms ThreeElementConditioningExample.conditionedEventProbabilities
#print axioms ThreeElementConditioningExample.fixedWitnessAgreement
#print axioms ThreeElementConditioningExample.nullBoundary

#print axioms FixedPeriodicWordExample.rowMasses
#print axioms FixedPeriodicWordExample.singleProbabilities
#print axioms FixedPeriodicWordExample.pairProbabilities
#print axioms FixedPeriodicWordExample.triple000Probabilities
#print axioms FixedPeriodicWordExample.triple000Different

#print axioms FixedDieEndpointExample.historicalRows
#print axioms FixedDieEndpointExample.rowMasses
#print axioms FixedDieEndpointExample.lowFaceProbabilities
#print axioms FixedDieEndpointExample.highFaceProbabilities
#print axioms FixedDieEndpointExample.evenProbabilities
#print axioms FixedDieEndpointExample.quarterExcluded

#print axioms FiniteEventBounds.selectedCellAccounting
#print axioms FiniteEventBounds.addThreeRows
#print axioms FiniteEventBounds.eventCellAccounting
#print axioms FiniteEventBounds.eventCellTotal
#print axioms FiniteEventBounds.eventIntersectionCountBounds
#print axioms FiniteEventBounds.probabilityIntersectionBounds

#print axioms FiniteTwoWeightNormalization.twoWeightEventCounts
#print axioms FiniteTwoWeightNormalization.commonWeightRows
#print axioms FiniteTwoWeightNormalization.commonWeightMass
#print axioms FiniteTwoWeightNormalization.commonWeightAgreement
#print axioms FiniteTwoWeightNormalization.commonWeightOddsCounts
#print axioms FiniteTwoWeightNormalization.normalizedOddsEquality

#print axioms ScaledDieEndpointExample.scaledHistoricalRows
#print axioms ScaledDieEndpointExample.scaledMasses
#print axioms ScaledDieEndpointExample.scaledLawAgreement
#print axioms ScaledDieEndpointExample.scaledFaceTwo
#print axioms ScaledDieEndpointExample.scaledEvenProbabilities
#print axioms ScaledDieEndpointExample.normalizedEndpointValues
#print axioms ScaledDieEndpointExample.scaledQuarterExcluded

#print axioms NormalizedDieGridExample.gridMassAccounting
#print axioms NormalizedDieGridExample.gridEvenCount
#print axioms NormalizedDieGridExample.gridFaceTwoCount
#print axioms NormalizedDieGridExample.gridTotal
#print axioms NormalizedDieGridExample.gridParity
#print axioms NormalizedDieGridExample.gridFaceTwoRatio
#print axioms NormalizedDieGridExample.normalizedGridValues

#print axioms FiniteMidpointSharpness.constantMidpointNumerators
#print axioms FiniteMidpointSharpness.midpointExpectedNumerators
#print axioms FiniteMidpointSharpness.quarterInteger
#print axioms FiniteMidpointSharpness.normalizedMidpointSharpness
#print axioms FiniteMidpointSharpness.midpointEqualSquaredExpectations

#print axioms FiniteSquaredDistance.massCorrespondence
#print axioms FiniteSquaredDistance.squaredDistanceNumeratorCorrespondence
#print axioms FiniteSquaredDistance.squaredDistanceBoundOfCounts
#print axioms FiniteSquaredDistance.normalizedSquaredDistanceLowerBound

#print axioms DoubledGridSquaredDistance.doubledGapSquare
#print axioms DoubledGridSquaredDistance.doubledThreshold
#print axioms DoubledGridSquaredDistance.quarterLowerTransport
#print axioms DoubledGridSquaredDistance.doubledGridLowerBound
#print axioms DoubledGridSquaredDistance.doubledGridSharpness

#print axioms SharedAbsoluteDistance.gapSymmetry
#print axioms SharedAbsoluteDistance.gapOfOrdered
#print axioms SharedAbsoluteDistance.gapLeftBound
#print axioms SharedAbsoluteDistance.cancelAddRight
#print axioms SharedAbsoluteDistance.subBoundFromAdd
#print axioms SharedAbsoluteDistance.gapFromTwoBounds
#print axioms SharedAbsoluteDistance.gapPathBound
#print axioms SharedAbsoluteDistance.absoluteTriangle
#print axioms SharedAbsoluteDistance.weightedSumMonotone
#print axioms SharedAbsoluteDistance.weightedAbsoluteSumBound
#print axioms SharedAbsoluteDistance.halfBoundFromSum
#print axioms SharedAbsoluteDistance.sharedAbsoluteDistanceLowerBound

#print axioms TwoLawAbsoluteDistance.overlapPointOfLe
#print axioms TwoLawAbsoluteDistance.overlapPointOfGe
#print axioms TwoLawAbsoluteDistance.overlapPointSplit
#print axioms TwoLawAbsoluteDistance.overlapPointBounds
#print axioms TwoLawAbsoluteDistance.overlapPlusVariationCount
#print axioms TwoLawAbsoluteDistance.overlapPlusVariation
#print axioms TwoLawAbsoluteDistance.overlapWeightedTriangle
#print axioms TwoLawAbsoluteDistance.overlapSumBound
#print axioms TwoLawAbsoluteDistance.numeratorHalfTransport
#print axioms TwoLawAbsoluteDistance.twoLawAbsoluteDistanceLowerBound
#print axioms TwoLawAbsoluteDistance.expectationLawAgree
#print axioms TwoLawAbsoluteDistance.overlapRatioCongr
#print axioms TwoLawAbsoluteDistance.distanceBoundCongr
#print axioms TwoLawAbsoluteDistance.equalLawDistanceBound

#print axioms FiniteRareOutlier.rareMass
#print axioms FiniteRareOutlier.rareFirstMoment
#print axioms FiniteRareOutlier.rareSecondMoment
#print axioms FiniteRareOutlier.rareMean
#print axioms FiniteRareOutlier.rareVarianceNumerator
#print axioms FiniteRareOutlier.rareVariance
#print axioms FiniteRareOutlier.mapAtomsAppend
#print axioms FiniteRareOutlier.scaleWordRow
#print axioms FiniteRareOutlier.scaleWordProduct
#print axioms FiniteRareOutlier.rareWordAtoms
#print axioms FiniteRareOutlier.rareWordMass
#print axioms FiniteRareOutlier.scaleReflectZero
#print axioms FiniteRareOutlier.scaleZeroWord
#print axioms FiniteRareOutlier.scaleWordReflectZero
#print axioms FiniteRareOutlier.scaleWordZeroDecision
#print axioms FiniteRareOutlier.rareZeroWordCount
#print axioms FiniteRareOutlier.rareZeroWordProbability
#print axioms FiniteRareOutlier.rareWordVariation
#print axioms FiniteRareOutlier.binaryOneCountVariation
#print axioms FiniteRareOutlier.rareWordVariationBound
#print axioms FiniteRareOutlier.pointEventZero
#print axioms FiniteRareOutlier.rareExcludedEventBound
#print axioms FiniteRareOutlier.boundedZeroExclusion
#print axioms FiniteRareOutlier.rareCoverageBound
#print axioms FiniteRareOutlier.ratioStrictOfLeStrict
#print axioms FiniteRareOutlier.positiveTargetStrict
#print axioms FiniteRareOutlier.rareOutlierObstruction

#print axioms SignedScalarIntervals.capNeg
#print axioms SignedScalarIntervals.centerSubAdd
#print axioms SignedScalarIntervals.capInterval
#print axioms SignedScalarIntervals.sumWitness
#print axioms SignedScalarIntervals.oneCompatibleIff
#print axioms SignedScalarIntervals.crossOffset
#print axioms SignedScalarIntervals.twoCompatibleIff
#print axioms SignedScalarIntervals.biasCompatibleIff
#print axioms SignedScalarIntervals.maxEqRight
#print axioms SignedScalarIntervals.maxEqLeft
#print axioms SignedScalarIntervals.minEqLeft
#print axioms SignedScalarIntervals.minEqRight
#print axioms SignedScalarIntervals.maxLeIff
#print axioms SignedScalarIntervals.leMinIff
#print axioms SignedScalarIntervals.intervalIntersection
#print axioms SignedScalarIntervals.twoIntervalIff
#print axioms SignedScalarIntervals.biasIntervalIff
#print axioms SignedScalarIntervals.oneModelCorrespondence
#print axioms SignedScalarIntervals.twoModelCorrespondence
#print axioms SignedScalarIntervals.intervalNonempty
#print axioms SignedScalarIntervals.intervalSingleton
#print axioms SignedScalarIntervals.singletonCongr
#print axioms SignedScalarIntervals.intervalAmbiguous
#print axioms SignedScalarIntervals.intervalDifferenceBound
#print axioms SignedScalarIntervals.centerWidth
#print axioms SignedScalarIntervals.oneEndpoints
#print axioms SignedScalarIntervals.oneDiameter
#print axioms SignedScalarIntervals.doubleZeroIff
#print axioms SignedScalarIntervals.oneSingleton
#print axioms SignedScalarIntervals.absCapIff
#print axioms SignedScalarIntervals.minSubtract
#print axioms SignedScalarIntervals.subMax
#print axioms SignedScalarIntervals.minFourSwap
#print axioms SignedScalarIntervals.crossPlus
#print axioms SignedScalarIntervals.crossMinus
#print axioms SignedScalarIntervals.crossMin
#print axioms SignedScalarIntervals.twoWidthFormula
#print axioms SignedScalarIntervals.twoWidthDoubled
#print axioms SignedScalarIntervals.widthNonnegative
#print axioms SignedScalarIntervals.endpointsOrdered
#print axioms SignedScalarIntervals.twoNonempty
#print axioms SignedScalarIntervals.twoEmpty
#print axioms SignedScalarIntervals.twoEndpointAttainment
#print axioms SignedScalarIntervals.twoDiameter
#print axioms SignedScalarIntervals.minZeroIff
#print axioms SignedScalarIntervals.widthZeroIff
#print axioms SignedScalarIntervals.twoSingleton
#print axioms SignedScalarIntervals.twoAmbiguous
#print axioms SignedScalarIntervals.zeroCapIff
#print axioms SignedScalarIntervals.twoZeroAuxiliary
#print axioms SignedScalarIntervals.twoZeroPrimary

#print axioms StrictIntArithmetic.natRightComm
#print axioms StrictIntArithmetic.natCancelSuffix
#print axioms StrictIntArithmetic.eqOfCross
#print axioms StrictIntArithmetic.balanceSelf
#print axioms StrictIntArithmetic.balanceUnique
#print axioms StrictIntArithmetic.balanceChange
#print axioms StrictIntArithmetic.balanceSubOrdered
#print axioms StrictIntArithmetic.balanceSubNatNat
#print axioms StrictIntArithmetic.balanceAddCore
#print axioms StrictIntArithmetic.balanceAdd
#print axioms StrictIntArithmetic.posNeg
#print axioms StrictIntArithmetic.negNegPart
#print axioms StrictIntArithmetic.balanceNeg
#print axioms StrictIntArithmetic.add_comm
#print axioms StrictIntArithmetic.add_assoc
#print axioms StrictIntArithmetic.add_right_comm
#print axioms StrictIntArithmetic.add_left_comm
#print axioms StrictIntArithmetic.add_zero
#print axioms StrictIntArithmetic.zero_add
#print axioms StrictIntArithmetic.neg_neg
#print axioms StrictIntArithmetic.subNatNatSelf
#print axioms StrictIntArithmetic.add_right_neg
#print axioms StrictIntArithmetic.add_left_neg
#print axioms StrictIntArithmetic.add_neg_cancel_right
#print axioms StrictIntArithmetic.neg_add_cancel_right
#print axioms StrictIntArithmetic.neg_add_cancel_left
#print axioms StrictIntArithmetic.add_left_cancel
#print axioms StrictIntArithmetic.neg_add
#print axioms StrictIntArithmetic.sub_add_cancel
#print axioms StrictIntArithmetic.sub_zero
#print axioms StrictIntArithmetic.sub_eq_iff_eq_add
#print axioms StrictIntArithmetic.sub_eq_iff_eq_add_rev
#print axioms StrictIntArithmetic.sub_eq_zero_of_eq
#print axioms StrictIntArithmetic.sub_eq_zero
#print axioms StrictIntArithmetic.sub_sub
#print axioms StrictIntArithmetic.sub_sub_self
#print axioms StrictIntArithmetic.sub_neg
#print axioms StrictIntArithmetic.neg_sub
#print axioms StrictIntArithmetic.add_sub_assoc
#print axioms StrictIntArithmetic.add_sub_add_left
#print axioms StrictIntArithmetic.two_mul
#print axioms StrictIntArithmetic.nonnegWitness
#print axioms StrictIntArithmetic.leIntro
#print axioms StrictIntArithmetic.leDest
#print axioms StrictIntArithmetic.le_refl
#print axioms StrictIntArithmetic.le_of_eq
#print axioms StrictIntArithmetic.le_trans
#print axioms StrictIntArithmetic.le_total
#print axioms StrictIntArithmetic.le_antisymm
#print axioms StrictIntArithmetic.add_le_add_left
#print axioms StrictIntArithmetic.add_le_add_right
#print axioms StrictIntArithmetic.add_le_add
#print axioms StrictIntArithmetic.neg_le_neg
#print axioms StrictIntArithmetic.neg_le_of_neg_le
#print axioms StrictIntArithmetic.neg_le_zero_iff
#print axioms StrictIntArithmetic.sub_le_sub_left
#print axioms StrictIntArithmetic.sub_le_sub_right
#print axioms StrictIntArithmetic.sub_le_sub
#print axioms StrictIntArithmetic.sub_le_of_sub_le
#print axioms StrictIntArithmetic.add_nonneg
#print axioms StrictIntArithmetic.sub_nonneg
#print axioms StrictIntArithmetic.sub_nonneg_of_le
#print axioms StrictIntArithmetic.lt_iff_le_and_ne
#print axioms StrictIntArithmetic.le_of_lt
#print axioms StrictIntArithmetic.lt_of_not_ge
#print axioms StrictIntArithmetic.not_le_of_gt

#print axioms SignedMidpoint.maxLeftBound
#print axioms SignedMidpoint.maxRightBound
#print axioms SignedMidpoint.maxComm
#print axioms SignedMidpoint.maxAddRight
#print axioms SignedMidpoint.absOfNonnegative
#print axioms SignedMidpoint.absOfNonpositive
#print axioms SignedMidpoint.absNonnegative
#print axioms SignedMidpoint.absNeg
#print axioms SignedMidpoint.absZeroIff
#print axioms SignedMidpoint.doubleLe
#print axioms SignedMidpoint.lossInterior
#print axioms SignedMidpoint.attainedWorst
#print axioms SignedMidpoint.midpointLeftDifference
#print axioms SignedMidpoint.midpointRightDifference
#print axioms SignedMidpoint.midpointEndpointLosses
#print axioms SignedMidpoint.subSplit
#print axioms SignedMidpoint.deltaLeft
#print axioms SignedMidpoint.deltaRight
#print axioms SignedMidpoint.maxAbsPair
#print axioms SignedMidpoint.worstIdentity
#print axioms SignedMidpoint.midpointWorst
#print axioms SignedMidpoint.worstLower
#print axioms SignedMidpoint.uniqueWorst
#print axioms SignedMidpoint.g76Minimax
#print axioms SignedMidpoint.g76UniqueCenter

#print axioms FixedEventCounterexamples.labelsDisjoint
#print axioms FixedEventCounterexamples.labelsDisjointWitness
#print axioms FixedEventCounterexamples.g98Mass
#print axioms FixedEventCounterexamples.g98MarginalFailures
#print axioms FixedEventCounterexamples.g98MarginalSuccesses
#print axioms FixedEventCounterexamples.g98Intersection
#print axioms FixedEventCounterexamples.g98UnionAdditive
#print axioms FixedEventCounterexamples.g98Union
#print axioms FixedEventCounterexamples.g98Complement
#print axioms FixedEventCounterexamples.g98JointSuccess
#print axioms FixedEventCounterexamples.g98BelowTarget
#print axioms FixedEventCounterexamples.g99Mass
#print axioms FixedEventCounterexamples.g99LevelPositive
#print axioms FixedEventCounterexamples.g99InitialLevel
#print axioms FixedEventCounterexamples.g99FrozenLevels
#print axioms FixedEventCounterexamples.g99WeightedNumerators
#print axioms FixedEventCounterexamples.g99UnitMeans
#print axioms FixedEventCounterexamples.g99InitialNoCrossing
#print axioms FixedEventCounterexamples.g99CrossingLabels
#print axioms FixedEventCounterexamples.g99EverCrossingLabel
#print axioms FixedEventCounterexamples.g99InitialCrossingProbability
#print axioms FixedEventCounterexamples.g99IndividualCrossings
#print axioms FixedEventCounterexamples.g99EverCrossingProbability
#print axioms FixedEventCounterexamples.g99IndividualBelowTarget
#print axioms FixedEventCounterexamples.g99FrozenDisjoint
#print axioms FixedEventCounterexamples.g99WinnerCases
#print axioms FixedEventCounterexamples.g99TieEqual
#print axioms FixedEventCounterexamples.g99ReportedUnion
#print axioms FixedEventCounterexamples.g99ReportedUnionAdditive
#print axioms FixedEventCounterexamples.g99ReportedProbability
#print axioms FixedEventCounterexamples.g99ReportedAboveTarget
#print axioms FixedEventCounterexamples.g99AverageUnitMean
#print axioms FixedEventCounterexamples.g99AverageBelowThreshold
#print axioms FixedEventCounterexamples.g99AverageNoCrossing
#print axioms FixedEventCounterexamples.g99AverageCrossingProbability

#print axioms ObservationEvidence.likelihoodRatioOneOfEqual
#print axioms ObservationEvidence.priorOddsOfCommonLaw
#print axioms ObservationEvidence.normalizedPosteriorOfCommonLaw
#print axioms ObservationEvidence.duplicateConditionalLikelihoodRatio
#print axioms ObservationEvidence.reversibleIdentifiedSet
#print axioms ObservationEvidence.duplicateIdentifiedSet
#print axioms ObservationEvidence.identifiableIffUniqueValue
#print axioms ObservationEvidence.identifiableIffAttainedFactor
#print axioms ObservationEvidence.finiteAttainedFactor
#print axioms FiniteConfidenceDiameter.includesIffMember
#print axioms FiniteConfidenceDiameter.separationLeDiameter
#print axioms FiniteConfidenceDiameter.coverageDiameterBounds

end FFBBP

/- Batch 12.45A strict-root integration: exact historical candidate declarations follow. -/
namespace FFBBP.ResidualFiniteReview

open FiniteLaw
open AbstractExamples

/-- A11: the two weights represent the initial mixture of A and B in
    the existing three-state example. Zero component weights are legal,
    but a zero total is not. -/
def hiddenMix (a b : Nat) (h : 0 < a + b) : Law ToyState :=
  ⟨[(ToyState.a, a), (ToyState.b, b)], h⟩

def reducedInitial (a b : Nat) (h : 0 < a + b) : Law Nat :=
  pushforward (hiddenMix a b h) reduceToy

def reducedNext (a b : Nat) (h : 0 < a + b) : Law Nat :=
  pushforward (hiddenMix a b h) (fun x => reduceToy (stepToy x))

/-- The initial reduced laws agree on every Boolean event, not just
    on a statistic, even for differently normalized initial mixtures. -/
theorem hiddenInitialAgreement (a b c d : Nat)
    (hab : 0 < a + b) (hcd : 0 < c + d) :
    LawAgree (reducedInitial a b hab) (reducedInitial c d hcd) := by
  intro E
  change (selected (E 0) a + selected (E 0) b) * (c + d) =
    (selected (E 0) c + selected (E 0) d) * (a + b)
  have byFlag (flag : Bool) :
      (selected flag a + selected flag b) * (c + d) =
        (selected flag c + selected flag d) * (a + b) := by
    cases flag with
    | false =>
      change 0 * (c + d) = 0 * (a + b)
      exact (Nat.zero_mul _).trans (Nat.zero_mul _).symm
    | true => exact Nat.mul_comm _ _
  exact byFlag (E 0)

theorem hiddenNextZero (a b : Nat) (h : 0 < a + b) :
    RatioEq (probability (reducedNext a b h) (fun x => decide (x = 0)))
      ⟨a, a + b, h⟩ :=
  rfl

theorem hiddenNextOne (a b : Nat) (h : 0 < a + b) :
    RatioEq (probability (reducedNext a b h) (fun x => decide (x = 1)))
      ⟨b, a + b, h⟩ := by
  change (0 + b) * (a + b) = b * (a + b)
  exact congrArg (fun z : Nat => z * (a + b)) (Nat.zero_add b)

/-- Distinct normalized initial mixture proportions force different
    next reduced laws. No equality of list representations is assumed. -/
theorem hiddenNextDistinguishable (a b c d : Nat)
    (hab : 0 < a + b) (hcd : 0 < c + d)
    (different : ¬ RatioEq (⟨a, a + b, hab⟩ : Ratio) ⟨c, c + d, hcd⟩) :
    ¬ LawAgree (reducedNext a b hab) (reducedNext c d hcd) := by
  intro agree
  exact different (ratioEqTrans (ratioEqSymm (hiddenNextZero a b hab))
    (ratioEqTrans (agree (fun x => decide (x = 0))) (hiddenNextZero c d hcd)))

theorem hiddenFixedWitness :
    LawAgree (reducedInitial 1 3 (by decide)) (reducedInitial 3 1 (by decide)) ∧
    ¬ LawAgree (reducedNext 1 3 (by decide)) (reducedNext 3 1 (by decide)) := by
  have different : ¬ RatioEq (⟨1, 4, by decide⟩ : Ratio) ⟨3, 4, by decide⟩ := by
    intro h
    change (4 : Nat) = 12 at h
    exact (by decide : (4 : Nat) ≠ 12) h
  exact ⟨hiddenInitialAgreement 1 3 3 1 (by decide) (by decide),
    hiddenNextDistinguishable 1 3 3 1 (by decide) (by decide) different⟩

/-- A13: the parameter law is a point mass at coordinate 9 on a
    scale of 10. The observation laws are distinct abstract coins.
    Parameter variance is not Bernoulli observation variance. -/
def parameterPoint : Law Nat := ⟨[(9, 1)], by decide⟩
def assumedCoin : Law Bool := ⟨[(false, 1), (true, 9)], by decide⟩
def hypotheticalCoin : Law Bool := ⟨[(false, 5), (true, 5)], by decide⟩

theorem pointMean :
    RatioEq (coordinateMean parameterPoint 10 (by decide)) ⟨9, 10, by decide⟩ :=
  rfl

theorem pointVariance :
    RatioEq (coordinateVariance parameterPoint 10 (by decide)) zeroRatio :=
  rfl

theorem assumedEventMatchesMean :
    RatioEq (probability assumedCoin id) (coordinateMean parameterPoint 10 (by decide)) :=
  rfl

theorem hypotheticalEventProbability :
    RatioEq (probability hypotheticalCoin id) ⟨1, 2, by decide⟩ :=
  rfl

/-- Exact error relative to the stipulated hypothetical true probability.
    Common denominators are checked rather than silently assumed. -/
theorem pointParameterError :
    let m := coordinateMean parameterPoint 10 (by decide)
    let p := probability hypotheticalCoin id
    m.den = p.den ∧
      RatioEq ⟨FiniteProbability.gap m.num p.num, m.den, m.positive⟩
        ⟨2, 5, by decide⟩ :=
  ⟨rfl, rfl⟩

/-- A16: condition the already existing fair-die law on the actual
    complement of face one, retaining the positive-mass requirement. -/
def keepFace (x : Nat) : Bool := !(decide (x = 1))
def faceTwo (x : Nat) : Bool := decide (x = 2)
def otherKeptFaces (x : Nat) : Bool := ([3,4,5,6] : List Nat).contains x

theorem dieKeptPositive :
    0 < eventCount FixedProbabilityExamples.dieLaw.atoms keepFace :=
  by decide

def conditionedDie : Law Nat :=
  condition FixedProbabilityExamples.dieLaw keepFace dieKeptPositive

theorem dieKeptProbability :
    RatioEq (probability FixedProbabilityExamples.dieLaw keepFace) ⟨5, 6, by decide⟩ :=
  rfl

theorem dieAlternatives :
    RatioEq (probability conditionedDie faceTwo) ⟨1, 5, by decide⟩ ∧
    RatioEq (probability conditionedDie otherKeptFaces) ⟨4, 5, by decide⟩ :=
  ⟨rfl, rfl⟩

theorem dieExcludedAndExhaustive :
    RatioEq (probability conditionedDie (fun x => decide (x = 1))) zeroRatio ∧
    RatioEq (probability conditionedDie (fun x => faceTwo x || otherKeptFaces x)) oneRatio ∧
    RatioEq (probability conditionedDie (fun x => faceTwo x && otherKeptFaces x)) zeroRatio :=
  ⟨rfl, rfl, rfl⟩

theorem dieFaceTwoNotCertain :
    ¬ RatioEq (probability conditionedDie faceTwo) oneRatio := by
  intro h
  change (1 : Nat) = 5 at h
  exact (by decide : (1 : Nat) ≠ 5) h

end FFBBP.ResidualFiniteReview

#print axioms FFBBP.ResidualFiniteReview.hiddenInitialAgreement
#print axioms FFBBP.ResidualFiniteReview.hiddenNextZero
#print axioms FFBBP.ResidualFiniteReview.hiddenNextOne
#print axioms FFBBP.ResidualFiniteReview.hiddenNextDistinguishable
#print axioms FFBBP.ResidualFiniteReview.hiddenFixedWitness
#print axioms FFBBP.ResidualFiniteReview.pointMean
#print axioms FFBBP.ResidualFiniteReview.pointVariance
#print axioms FFBBP.ResidualFiniteReview.assumedEventMatchesMean
#print axioms FFBBP.ResidualFiniteReview.hypotheticalEventProbability
#print axioms FFBBP.ResidualFiniteReview.pointParameterError
#print axioms FFBBP.ResidualFiniteReview.dieKeptPositive
#print axioms FFBBP.ResidualFiniteReview.dieKeptProbability
#print axioms FFBBP.ResidualFiniteReview.dieAlternatives
#print axioms FFBBP.ResidualFiniteReview.dieExcludedAndExhaustive
#print axioms FFBBP.ResidualFiniteReview.dieFaceTwoNotCertain
