import FFBBP.Foundations.FiniteVariation

namespace FFBBP.VariationProperties

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open ConditionalMoments (ratioByComponents)
open ConditionalHistory (ratioAddZeroRight)

universe u v

/-- Order preservation for addition of nonnegative rational representatives. -/
theorem ratioAddLE {a b c d : Ratio} (hac : RatioLE a c) (hbd : RatioLE b d) :
    RatioLE (ratioAdd a b) (ratioAdd c d) := by
  change (a.num * b.den + a.den * b.num) * (c.den * d.den) ≤
    (c.num * d.den + c.den * d.num) * (a.den * b.den)
  calc
    _ = (a.num * b.den) * (c.den * d.den) +
        (a.den * b.num) * (c.den * d.den) := addMul _ _ _
    _ = (a.num * c.den) * (b.den * d.den) +
        (a.den * c.den) * (b.num * d.den) :=
      repairAddCongr (mulFour _ _ _ _) (mulFour _ _ _ _)
    _ ≤ (c.num * a.den) * (b.den * d.den) +
        (a.den * c.den) * (d.num * b.den) :=
      Nat.add_le_add (repairMulLeRight hac _) (repairMulLeLeft hbd _)
    _ = (c.num * a.den) * (d.den * b.den) +
        (c.den * a.den) * (d.num * b.den) :=
      repairAddCongr (congrArg (fun z : Nat => (c.num * a.den) * z) (Nat.mul_comm _ _))
        (congrArg (fun z : Nat => z * (d.num * b.den)) (Nat.mul_comm _ _))
    _ = (c.num * d.den) * (a.den * b.den) +
        (c.den * d.num) * (a.den * b.den) :=
      repairAddCongr (mulFour _ _ _ _) (mulFour _ _ _ _)
    _ = _ := (addMul _ _ _).symm

theorem ratioAddComm (a b : Ratio) : RatioEq (ratioAdd a b) (ratioAdd b a) := by
  apply ratioByComponents
  · change a.num * b.den + a.den * b.num = b.num * a.den + b.den * a.num
    exact (Nat.add_comm _ _).trans
      (repairAddCongr (Nat.mul_comm _ _) (Nat.mul_comm _ _))
  · exact Nat.mul_comm _ _

theorem ratioAddAssoc (a b c : Ratio) :
    RatioEq (ratioAdd (ratioAdd a b) c) (ratioAdd a (ratioAdd b c)) := by
  apply ratioByComponents
  · change (a.num * b.den + a.den * b.num) * c.den +
      (a.den * b.den) * c.num =
      a.num * (b.den * c.den) + a.den * (b.num * c.den + b.den * c.num)
    calc
      _ = ((a.num * b.den) * c.den + (a.den * b.num) * c.den) +
          (a.den * b.den) * c.num :=
        repairAddCongr (addMul _ _ _) rfl
      _ = (a.num * (b.den * c.den) + a.den * (b.num * c.den)) +
          a.den * (b.den * c.num) :=
        repairAddCongr (repairAddCongr (repairMulAssoc _ _ _) (repairMulAssoc _ _ _))
          (repairMulAssoc _ _ _)
      _ = a.num * (b.den * c.den) +
          (a.den * (b.num * c.den) + a.den * (b.den * c.num)) := Nat.add_assoc _ _ _
      _ = _ := congrArg (fun n : Nat => a.num * (b.den * c.den) + n)
        (repairMulAdd _ _ _).symm
  · exact repairMulAssoc _ _ _

private theorem cancelAddLE (a b c : Nat) (h : a + b ≤ a + c) : b ≤ c := by
  cases Nat.lt_or_ge c b with
  | inl he => exact False.elim ((Nat.not_le_of_lt (Nat.add_lt_add_left he a)) h)
  | inr he => exact he

theorem ratioAddCancelLeft (a b c : Ratio)
    (h : RatioLE (ratioAdd a b) (ratioAdd a c)) : RatioLE b c := by
  let z := (a.num * a.den) * (b.den * c.den)
  let k := a.den * a.den
  let x := b.num * c.den
  let y := c.num * b.den
  change (a.num * b.den + a.den * b.num) * (a.den * c.den) ≤
    (a.num * c.den + a.den * c.num) * (a.den * b.den) at h
  have he : z + k * x ≤ z + k * y := by
    calc
      _ = (a.num * b.den) * (a.den * c.den) +
          (a.den * b.num) * (a.den * c.den) :=
        repairAddCongr (mulFour _ _ _ _).symm (mulFour _ _ _ _).symm
      _ = (a.num * b.den + a.den * b.num) * (a.den * c.den) :=
        (addMul _ _ _).symm
      _ ≤ (a.num * c.den + a.den * c.num) * (a.den * b.den) := h
      _ = (a.num * c.den) * (a.den * b.den) +
          (a.den * c.num) * (a.den * b.den) := addMul _ _ _
      _ = (a.num * a.den) * (c.den * b.den) + k * y :=
        repairAddCongr (mulFour _ _ _ _) (mulFour _ _ _ _)
      _ = _ := congrArg (fun n : Nat => (a.num * a.den) * n + k * y)
        (Nat.mul_comm _ _)
  have hc : k * x ≤ k * y := cancelAddLE z _ _ he
  apply cancelMulRight (k := k) (Nat.mul_pos a.positive a.positive)
  exact Eq.mp (congrArg (fun n : Nat => n ≤ y * k) (Nat.mul_comm k x))
    (Eq.mp (congrArg (fun n : Nat => k * x ≤ n) (Nat.mul_comm k y)) hc)

/-- The label comparison event gives the exact same numerator
    on every distinct support covering both input laws. -/
theorem variationOnIndependent {X : Type u} [DecidableEq X] (L K : Law X)
    (ks ts : List X) (hd : distinct ks) (hl : covers ks L.atoms) (hk : covers ks K.atoms)
    (he : distinct ts) (tl : covers ts L.atoms) (tk : covers ts K.atoms) :
    RatioEq (totalVariationOn L K ks) (totalVariationOn L K ts) := by
  let b := eventCount K.atoms (positiveEvent L K) * totalMass L.atoms
  let a := excess ks (commonCount L K) (commonCount K L)
  let c := excess ts (commonCount L K) (commonCount K L)
  have h : b + a = b + c :=
    (positiveEventCounts L K ks hd hl hk).symm.trans
      (positiveEventCounts L K ts he tl tk)
  have hleft : (b + a) - b = a :=
    SamplingArithmetic.exactDifference (b + a) b a rfl
  have hright : (b + a) - b = c :=
    SamplingArithmetic.exactDifference (b + a) b c h
  exact ratioByComponents _ _ (hleft.symm.trans hright) rfl

theorem variationSymmetry {X : Type u} [DecidableEq X] (L K : Law X) :
    RatioEq (totalVariation L K) (totalVariation K L) :=
  ratioEqTrans
    (variationOnSymmetry L K (commonSupport L K) (commonSupportDistinct L K)
      (commonSupportCoversLeft L K) (commonSupportCoversRight L K))
    (variationOnIndependent K L (commonSupport L K) (commonSupport K L)
      (commonSupportDistinct L K) (commonSupportCoversRight L K) (commonSupportCoversLeft L K)
      (commonSupportDistinct K L) (commonSupportCoversLeft K L) (commonSupportCoversRight K L))

theorem variationNonnegative {X : Type u} [DecidableEq X] (L K : Law X) :
    RatioLE zeroRatio (totalVariation L K) :=
  variationOnNonnegative L K (commonSupport L K)

theorem variationUnitBound {X : Type u} [DecidableEq X] (L K : Law X) :
    RatioLE (totalVariation L K) oneRatio :=
  variationOnUnitBound L K _ (commonSupportDistinct L K) (commonSupportCoversLeft L K)

theorem eventLower {X : Type u} [DecidableEq X] (L K : Law X) (E : X → Bool) :
    RatioLE (probability K E) (ratioAdd (probability L E) (totalVariation L K)) :=
  (ratioLeCongr (ratioEqRefl (probability K E))
    (ratioAddCongr (ratioEqRefl (probability L E)) (variationSymmetry K L))).mp
      (eventUpper K L E)

theorem eventTwoSided {X : Type u} [DecidableEq X] (L K : Law X) (E : X → Bool) :
    RatioLE (probability L E) (ratioAdd (probability K E) (totalVariation L K)) ∧
    RatioLE (probability K E) (ratioAdd (probability L E) (totalVariation L K)) :=
  ⟨eventUpper L K E, eventLower L K E⟩

/-- Least one-sided uniform event bound; with symmetry this is the
    finite total-variation event characterization. -/
theorem variationLeast {X : Type u} [DecidableEq X] (L K : Law X) (r : Ratio)
    (h : ∀ E : X → Bool, RatioLE (probability L E) (ratioAdd (probability K E) r)) :
    RatioLE (totalVariation L K) r := by
  let E := positiveEvent L K
  have he : RatioLE (ratioAdd (probability K E) (totalVariation L K))
      (ratioAdd (probability K E) r) :=
    (ratioLeCongr (eventAttainment L K) (ratioEqRefl _)).mp (h E)
  exact ratioAddCancelLeft (probability K E) (totalVariation L K) r he

theorem variationCharacterization {X : Type u} [DecidableEq X] (L K : Law X) (r : Ratio) :
    RatioLE (totalVariation L K) r ↔
      ∀ E : X → Bool, RatioLE (probability L E) (ratioAdd (probability K E) r) := by
  constructor
  · intro h E
    exact ratioLeTrans (eventUpper L K E) (ratioAddLE (ratioLeRefl _) h)
  · exact variationLeast L K r

theorem variationZeroOfAgreement {X : Type u} [DecidableEq X] (L K : Law X)
    (h : LawAgree L K) : RatioEq (totalVariation L K) zeroRatio := by
  apply ratioLeAntisymm
  · apply variationLeast L K zeroRatio
    intro E
    exact (ratioLeCongr (h E) (ratioAddZeroRight (probability K E))).mpr (ratioLeRefl _)
  · exact variationNonnegative L K

theorem agreementOfVariationZero {X : Type u} [DecidableEq X] (L K : Law X)
    (h : RatioEq (totalVariation L K) zeroRatio) : LawAgree L K := by
  intro E
  have he1 : RatioEq (ratioAdd (probability K E) (totalVariation L K)) (probability K E) :=
    ratioEqTrans (ratioAddCongr (ratioEqRefl _) h) (ratioAddZeroRight _)
  have he2 : RatioEq (ratioAdd (probability L E) (totalVariation L K)) (probability L E) :=
    ratioEqTrans (ratioAddCongr (ratioEqRefl _) h) (ratioAddZeroRight _)
  exact ratioLeAntisymm
    ((ratioLeCongr (ratioEqRefl _) he1).mp (eventUpper L K E))
    ((ratioLeCongr (ratioEqRefl _) he2).mp (eventLower L K E))

theorem variationZeroIff {X : Type u} [DecidableEq X] (L K : Law X) :
    RatioEq (totalVariation L K) zeroRatio ↔ LawAgree L K :=
  ⟨agreementOfVariationZero L K, variationZeroOfAgreement L K⟩

theorem variationReflexive {X : Type u} [DecidableEq X] (L : Law X) :
    RatioEq (totalVariation L L) zeroRatio :=
  variationZeroOfAgreement L L (lawAgreeRefl L)

theorem boundedExpectationBoth {X : Type u} [DecidableEq X] (L K : Law X)
    (f : X → Nat) (c : Nat) (hc : 0 < c) (hf : ∀ x, f x ≤ c) :
    RatioLE (scaledExpectation L f c hc)
      (ratioAdd (scaledExpectation K f c hc) (totalVariation L K)) ∧
    RatioLE (scaledExpectation K f c hc)
      (ratioAdd (scaledExpectation L f c hc) (totalVariation L K)) :=
  ⟨boundedExpectation L K f c hc hf,
    (ratioLeCongr (ratioEqRefl (scaledExpectation K f c hc))
      (ratioAddCongr (ratioEqRefl (scaledExpectation L f c hc)) (variationSymmetry K L))).mp
        (boundedExpectation K L f c hc hf)⟩

theorem indicatorAttainment {X : Type u} [DecidableEq X] (L K : Law X) :
    RatioEq (scaledExpectation L (fun x => selected (positiveEvent L K x) 1) 1 (Nat.zero_lt_succ 0))
      (ratioAdd (scaledExpectation K (fun x => selected (positiveEvent L K x) 1)
        1 (Nat.zero_lt_succ 0)) (totalVariation L K)) :=
  ratioEqTrans (eventScoreAgreement L (positiveEvent L K))
    (ratioEqTrans (eventAttainment L K)
      (ratioAddCongr (ratioEqSymm (eventScoreAgreement K (positiveEvent L K)))
        (ratioEqRefl (totalVariation L K))))

theorem boundedExpectationAgreement {X : Type u} [DecidableEq X] (L K : Law X)
    (f : X → Nat) (c : Nat) (hc : 0 < c) (hf : ∀ x, f x ≤ c) (h : LawAgree L K) :
    RatioEq (scaledExpectation L f c hc) (scaledExpectation K f c hc) := by
  have hz := variationZeroOfAgreement L K h
  have hb := boundedExpectationBoth L K f c hc hf
  have he1 : RatioEq (ratioAdd (scaledExpectation K f c hc) (totalVariation L K))
      (scaledExpectation K f c hc) :=
    ratioEqTrans (ratioAddCongr (ratioEqRefl _) hz) (ratioAddZeroRight _)
  have he2 : RatioEq (ratioAdd (scaledExpectation L f c hc) (totalVariation L K))
      (scaledExpectation L f c hc) :=
    ratioEqTrans (ratioAddCongr (ratioEqRefl _) hz) (ratioAddZeroRight _)
  exact ratioLeAntisymm ((ratioLeCongr (ratioEqRefl _) he1).mp hb.1)
    ((ratioLeCongr (ratioEqRefl _) he2).mp hb.2)

/-- A07: triangle inequality from the proved event bound, not
    an assumption about aligned count vectors. -/
theorem variationTriangle {X : Type u} [DecidableEq X] (L J K : Law X) :
    RatioLE (totalVariation L K) (ratioAdd (totalVariation L J) (totalVariation J K)) := by
  apply variationLeast L K
  intro E
  have h := ratioLeTrans (eventUpper L J E)
    (ratioAddLE (eventUpper J K E) (ratioLeRefl (totalVariation L J)))
  have he := ratioEqTrans
    (ratioAddAssoc (probability K E) (totalVariation J K) (totalVariation L J))
    (ratioAddCongr (ratioEqRefl (probability K E))
      (ratioAddComm (totalVariation J K) (totalVariation L J)))
  exact (ratioLeCongr (ratioEqRefl _) he).mp h

theorem variationPushforward {X : Type u} {Y : Type v} [DecidableEq X] [DecidableEq Y]
    (L K : Law X) (f : X → Y) :
    RatioLE (totalVariation (pushforward L f) (pushforward K f)) (totalVariation L K) := by
  apply variationLeast (pushforward L f) (pushforward K f)
  intro E
  exact (ratioLeCongr (pushforwardProbability L f E)
    (ratioAddCongr (pushforwardProbability K f E) (ratioEqRefl (totalVariation L K)))).mpr
      (eventUpper L K (fun x => E (f x)))

/-- A08: representation invariance on both observational law classes. -/
theorem variationCongr {X : Type u} [DecidableEq X] (L K J H : Law X)
    (hl : LawAgree L J) (hk : LawAgree K H) :
    RatioEq (totalVariation L K) (totalVariation J H) := by
  apply ratioLeAntisymm
  · apply variationLeast L K
    intro E
    exact (ratioLeCongr (hl E)
      (ratioAddCongr (hk E) (ratioEqRefl (totalVariation J H)))).mpr (eventUpper J H E)
  · apply variationLeast J H
    intro E
    exact (ratioLeCongr (hl E)
      (ratioAddCongr (hk E) (ratioEqRefl (totalVariation L K)))).mp (eventUpper L K E)

theorem variationRescale {X : Type u} [DecidableEq X] (L K : Law X)
    (a b : Nat) (ha : 0 < a) (hb : 0 < b) :
    RatioEq (totalVariation (rescale L a ha) (rescale K b hb)) (totalVariation L K) :=
  variationCongr _ _ _ _ (rescaleAgreement L a ha) (rescaleAgreement K b hb)

theorem splitHeadVariation {X : Type u} [DecidableEq X] (x : X) (a b : Nat)
    (rs : List (X × Nat)) (J : Law X) (h : 0 < totalMass ((x, a + b) :: rs)) :
    ∃ L K : Law X, L.atoms = (x, a + b) :: rs ∧
      K.atoms = (x, a) :: (x, b) :: rs ∧
      RatioEq (totalVariation L J) (totalVariation K J) := by
  obtain ⟨L, K, hl, hk, ha⟩ := splitAtomAgreement x a b rs h
  exact ⟨L, K, hl, hk, variationCongr L J K J ha (lawAgreeRefl J)⟩

theorem zeroPadAgreement {X : Type u} (L : Law X) (x : X) :
    ∃ K : Law X, K.atoms = (x, 0) :: L.atoms ∧ LawAgree L K := by
  let K : Law X := ⟨(x, 0) :: L.atoms,
    Eq.mp (congrArg (fun n : Nat => 0 < n) (Nat.zero_add (totalMass L.atoms)).symm) L.positive⟩
  refine ⟨K, rfl, ?_⟩
  intro E
  have he : selected (E x) 0 = 0 := by
    cases E x <;> rfl
  change eventCount L.atoms E * (0 + totalMass L.atoms) =
    (selected (E x) 0 + eventCount L.atoms E) * totalMass L.atoms
  exact mulCongr ((congrArg (fun n : Nat => n + eventCount L.atoms E) he).trans
    (Nat.zero_add _)).symm (Nat.zero_add _)

theorem zeroPadVariation {X : Type u} [DecidableEq X] (L J : Law X) (x : X) :
    ∃ K : Law X, K.atoms = (x, 0) :: L.atoms ∧
      RatioEq (totalVariation L J) (totalVariation K J) := by
  obtain ⟨K, hk, he⟩ := zeroPadAgreement L x
  exact ⟨K, hk, variationCongr L J K J he (lawAgreeRefl J)⟩

theorem swapHeadAgreement {X : Type u} (a b : X × Nat) (rs : List (X × Nat))
    (h : 0 < totalMass (a :: b :: rs)) :
    ∃ L K : Law X, L.atoms = a :: b :: rs ∧ K.atoms = b :: a :: rs ∧ LawAgree L K := by
  have hm : totalMass (a :: b :: rs) = totalMass (b :: a :: rs) := by
    change a.2 + (b.2 + totalMass rs) = b.2 + (a.2 + totalMass rs)
    exact ((Nat.add_assoc _ _ _).symm.trans
      (congrArg (fun n : Nat => n + totalMass rs) (Nat.add_comm a.2 b.2))).trans
        (Nat.add_assoc _ _ _)
  let L : Law X := ⟨a :: b :: rs, h⟩
  let K : Law X := ⟨b :: a :: rs, Eq.mp (congrArg (fun n : Nat => 0 < n) hm) h⟩
  refine ⟨L, K, rfl, rfl, ?_⟩
  intro E
  have he : eventCount L.atoms E = eventCount K.atoms E := by
    change selected (E a.1) a.2 + (selected (E b.1) b.2 + eventCount rs E) =
      selected (E b.1) b.2 + (selected (E a.1) a.2 + eventCount rs E)
    exact ((Nat.add_assoc _ _ _).symm.trans
      (congrArg (fun n : Nat => n + eventCount rs E) (Nat.add_comm _ _))).trans
        (Nat.add_assoc _ _ _)
  exact mulCongr he hm.symm

theorem swapHeadVariation {X : Type u} [DecidableEq X] (a b : X × Nat)
    (rs : List (X × Nat)) (J : Law X) (h : 0 < totalMass (a :: b :: rs)) :
    ∃ L K : Law X, L.atoms = a :: b :: rs ∧ K.atoms = b :: a :: rs ∧
      RatioEq (totalVariation L J) (totalVariation K J) := by
  obtain ⟨L, K, hl, hk, he⟩ := swapHeadAgreement a b rs h
  exact ⟨L, K, hl, hk, variationCongr L J K J he (lawAgreeRefl J)⟩

/-- Small closed examples; all normalized laws retain actual rows. -/
def toyLeft : Law Nat := ⟨[(0, 1), (0, 1), (1, 2), (3, 0)], by decide⟩
def toyRight : Law Nat := ⟨[(0, 1), (2, 2)], by decide⟩
def toyDisjoint : Law Nat := ⟨[(4, 3)], by decide⟩
def toyEquivalent : Law Nat := ⟨[(1, 6), (0, 6), (5, 0)], by decide⟩

theorem toyOverlapVariation : RatioEq (totalVariation toyLeft toyRight)
    ⟨2, 3, by decide⟩ := by
  rfl

theorem toyDisjointVariation : RatioEq (totalVariation toyLeft toyDisjoint) oneRatio := by
  rfl

theorem toyEquivalentVariation : RatioEq (totalVariation toyLeft toyEquivalent) zeroRatio := by
  rfl

end FFBBP.VariationProperties
