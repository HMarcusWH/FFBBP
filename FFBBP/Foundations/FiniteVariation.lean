import FFBBP.Foundations.FiniteSupport

namespace FFBBP.FiniteVariation

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open ConditionalMoments (ratioByComponents)
open ConditionalHistory (ratioAddZeroRight ratioAddZeroLeft)

universe u v

/-- Two-sided natural difference accounting; no signed subtraction. -/
theorem pointBalance (p q : Nat) : p + (q - p) = q + (p - q) := by
  cases Nat.le_total p q with
  | inl h =>
    exact (repairAddSubOfLe h).trans
      ((congrArg (fun z : Nat => q + z) (repairSubZeroOfLe h)).trans
        (Nat.add_zero q)).symm
  | inr h =>
    exact ((congrArg (fun z : Nat => p + z) (repairSubZeroOfLe h)).trans
      (Nat.add_zero p)).trans (repairAddSubOfLe h).symm

theorem pointUpper (p q : Nat) : p ≤ q + (p - q) := by
  cases Nat.le_total p q with
  | inl h => exact Nat.le_trans h (Nat.le_add_right q (p - q))
  | inr h => exact Nat.le_of_eq (repairAddSubOfLe h).symm

def excess {X : Type u} (ks : List X) (p q : X → Nat) : Nat :=
  sumOn ks (fun x => p x - q x)

def l1Count {X : Type u} (ks : List X) (p q : X → Nat) : Nat :=
  sumOn ks (fun x => FiniteProbability.gap (p x) (q x))

theorem excessBalance {X : Type u} (ks : List X) (p q : X → Nat)
    (h : sumOn ks p = sumOn ks q) :
    excess ks p q = excess ks q p := by
  have he : sumOn ks p + excess ks q p = sumOn ks q + excess ks p q := by
    calc
      _ = sumOn ks (fun x => p x + (q x - p x)) := (sumOnAdd ks _ _).symm
      _ = sumOn ks (fun x => q x + (p x - q x)) :=
        sumOnCongr ks _ _ (fun x _ => pointBalance (p x) (q x))
      _ = _ := sumOnAdd ks _ _
  have he' : sumOn ks q + excess ks q p = sumOn ks q + excess ks p q :=
    (congrArg (fun n : Nat => n + excess ks q p) h).symm.trans he
  have hleft : (sumOn ks q + excess ks q p) - sumOn ks q =
      excess ks q p :=
    SamplingArithmetic.exactDifference _ _ _ rfl
  have hright : (sumOn ks q + excess ks q p) - sumOn ks q =
      excess ks p q :=
    SamplingArithmetic.exactDifference _ _ _ he'
  exact hright.symm.trans hleft

theorem excessBound {X : Type u} (ks : List X) (p q : X → Nat) :
    excess ks p q ≤ sumOn ks p :=
  sumOnLe ks _ _ (fun x _ => Nat.sub_le (p x) (q x))

theorem l1Excess {X : Type u} (ks : List X) (p q : X → Nat) :
    l1Count ks p q = excess ks p q + excess ks q p :=
  sumOnAdd ks _ _

theorem l1Balanced {X : Type u} (ks : List X) (p q : X → Nat)
    (h : sumOn ks p = sumOn ks q) :
    l1Count ks p q = excess ks p q + excess ks p q :=
  (l1Excess ks p q).trans
    (congrArg (fun n : Nat => excess ks p q + n) (excessBalance ks p q h).symm)

theorem weightedExcessBound {X : Type u} (ks : List X) (p q f : X → Nat)
    (c : Nat) (hf : ∀ x, occurs x ks → f x ≤ c) :
    sumOn ks (fun x => p x * f x) ≤
      sumOn ks (fun x => q x * f x) + excess ks p q * c := by
  calc
    _ ≤ sumOn ks (fun x => (q x + (p x - q x)) * f x) :=
      sumOnLe ks _ _ (fun x _ => repairMulLeRight (pointUpper (p x) (q x)) (f x))
    _ = sumOn ks (fun x => q x * f x + (p x - q x) * f x) :=
      sumOnCongr ks _ _ (fun x _ => addMul _ _ _)
    _ = sumOn ks (fun x => q x * f x) + sumOn ks (fun x => (p x - q x) * f x) :=
      sumOnAdd ks _ _
    _ ≤ sumOn ks (fun x => q x * f x) + sumOn ks (fun x => (p x - q x) * c) :=
      Nat.add_le_add_left (sumOnLe ks _ _ (fun x hx =>
        repairMulLeLeft (hf x hx) (p x - q x))) _
    _ = _ := congrArg (fun n : Nat => sumOn ks (fun x => q x * f x) + n)
      (sumOnMulRight ks (fun x => p x - q x) c)

def totalVariationOn {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X) : Ratio :=
  ⟨excess ks (commonCount L K) (commonCount K L), commonDen L K, commonDenPositive L K⟩

def totalVariation {X : Type u} [DecidableEq X] (L K : Law X) : Ratio :=
  totalVariationOn L K (commonSupport L K)

theorem commonCountsBalanced {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (hd : distinct ks) (hl : covers ks L.atoms) (hk : covers ks K.atoms) :
    sumOn ks (commonCount L K) = sumOn ks (commonCount K L) :=
  (commonCountMass L K ks hd hl).trans
    ((commonCountMass K L ks hd hk).trans (Nat.mul_comm _ _)).symm

theorem variationOnHalfL1 {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (hd : distinct ks) (hl : covers ks L.atoms) (hk : covers ks K.atoms) :
    RatioEq (totalVariationOn L K ks)
      ⟨l1Count ks (commonCount L K) (commonCount K L), 2 * commonDen L K,
        Nat.mul_pos (Nat.zero_lt_succ 1) (commonDenPositive L K)⟩ := by
  let a := excess ks (commonCount L K) (commonCount K L)
  let d := commonDen L K
  change a * (2 * d) = l1Count ks (commonCount L K) (commonCount K L) * d
  calc
    _ = (a * 2) * d := (repairMulAssoc a 2 d).symm
    _ = (a + a) * d := congrArg (fun z : Nat => z * d)
      ((Nat.mul_succ a 1).trans (congrArg (fun z : Nat => z + a) (Nat.mul_one a)))
    _ = _ := congrArg (fun z : Nat => z * d)
      (l1Balanced ks (commonCount L K) (commonCount K L) (commonCountsBalanced L K ks hd hl hk)).symm

theorem variationHalfL1 {X : Type u} [DecidableEq X] (L K : Law X) :
    RatioEq (totalVariation L K)
      ⟨l1Count (commonSupport L K) (commonCount L K) (commonCount K L),
        2 * commonDen L K, Nat.mul_pos (Nat.zero_lt_succ 1) (commonDenPositive L K)⟩ :=
  variationOnHalfL1 L K _ (commonSupportDistinct L K)
    (commonSupportCoversLeft L K) (commonSupportCoversRight L K)

theorem variationOnNonnegative {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X) :
    RatioLE zeroRatio (totalVariationOn L K ks) := by
  change 0 * commonDen L K ≤ (totalVariationOn L K ks).num * 1
  rw [Nat.zero_mul]
  exact Nat.zero_le _

theorem variationOnUnitBound {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (hd : distinct ks) (hl : covers ks L.atoms) :
    RatioLE (totalVariationOn L K ks) oneRatio := by
  change excess ks (commonCount L K) (commonCount K L) * 1 ≤ 1 * commonDen L K
  rw [Nat.mul_one, Nat.one_mul]
  exact Nat.le_trans (excessBound ks _ _) (Nat.le_of_eq (commonCountMass L K ks hd hl))

theorem variationOnSymmetry {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (hd : distinct ks) (hl : covers ks L.atoms) (hk : covers ks K.atoms) :
    RatioEq (totalVariationOn L K ks) (totalVariationOn K L ks) :=
  ratioByComponents _ _
    (excessBalance ks _ _ (commonCountsBalanced L K ks hd hl hk))
    (Nat.mul_comm _ _)

/-- Finite normalized bounded score, at the common positive coordinate scale c. -/
def scaledExpectation {X : Type u} (L : Law X) (f : X → Nat)
    (c : Nat) (hc : 0 < c) : Ratio :=
  ⟨weightedSum L.atoms f, totalMass L.atoms * c, Nat.mul_pos L.positive hc⟩

def scoreOn {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (f : X → Nat) (c : Nat) (hc : 0 < c) : Ratio :=
  ⟨sumOn ks (fun x => commonCount L K x * f x), commonDen L K * c,
    Nat.mul_pos (commonDenPositive L K) hc⟩

theorem scoreOnAgreement {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (f : X → Nat) (c : Nat) (hc : 0 < c) (hd : distinct ks) (hl : covers ks L.atoms) :
    RatioEq (scaledExpectation L f c hc) (scoreOn L K ks f c hc) := by
  let r := scaledExpectation L f c hc
  have h : RatioEq (scaleRatio r (totalMass K.atoms) K.positive) (scoreOn L K ks f c hc) := by
    apply ratioByComponents
    · exact (commonCountWeighted L K ks f hd hl).symm
    · exact mulRightSwap (totalMass L.atoms) c (totalMass K.atoms)
  exact ratioEqTrans (ratioEqSymm (ratioScaleEq r (totalMass K.atoms) K.positive)) h

/-- A06: one-sided normalized bounded-expectation inequality.
    Applying it in the reverse order gives the other direction. -/
theorem boundedExpectationOn {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (f : X → Nat) (c : Nat) (hc : 0 < c) (hd : distinct ks)
    (hl : covers ks L.atoms) (hk : covers ks K.atoms)
    (hf : ∀ x, occurs x ks → f x ≤ c) :
    RatioLE (scaledExpectation L f c hc)
      (ratioAdd (scaledExpectation K f c hc) (totalVariationOn L K ks)) := by
  let d := commonDen L K
  let a := excess ks (commonCount L K) (commonCount K L)
  let P := sumOn ks (fun x => commonCount L K x * f x)
  let Q := sumOn ks (fun x => commonCount K L x * f x)
  let hp := Nat.mul_pos (commonDenPositive L K) hc
  let rP : Ratio := ⟨P, d * c, hp⟩
  let rQ : Ratio := ⟨Q, d * c, hp⟩
  let rT : Ratio := ⟨a * c, d * c, hp⟩
  let rU : Ratio := ⟨Q + a * c, d * c, hp⟩
  have eP : RatioEq (scaledExpectation L f c hc) rP := scoreOnAgreement L K ks f c hc hd hl
  have eQ : RatioEq (scaledExpectation K f c hc) rQ :=
    ratioEqTrans (scoreOnAgreement K L ks f c hc hd hk)
      (ratioByComponents _ _ rfl (congrArg (fun z : Nat => z * c) (Nat.mul_comm _ _)))
  have eT : RatioEq (totalVariationOn L K ks) rT :=
    ratioEqSymm (ratioScaleEq (totalVariationOn L K ks) c hc)
  have eU : RatioEq (ratioAdd (scaledExpectation K f c hc) (totalVariationOn L K ks)) rU :=
    ratioEqTrans (ratioAddCongr eQ eT) (ratioAddCommon Q (a * c) (d * c) hp)
  have h : RatioLE rP rU := repairMulLeRight
    (weightedExcessBound ks (commonCount L K) (commonCount K L) f c hf) (d * c)
  exact (ratioLeCongr eP eU).mpr h

theorem boundedExpectation {X : Type u} [DecidableEq X] (L K : Law X)
    (f : X → Nat) (c : Nat) (hc : 0 < c) (hf : ∀ x, f x ≤ c) :
    RatioLE (scaledExpectation L f c hc)
      (ratioAdd (scaledExpectation K f c hc) (totalVariation L K)) :=
  boundedExpectationOn L K (commonSupport L K) f c hc (commonSupportDistinct L K)
    (commonSupportCoversLeft L K) (commonSupportCoversRight L K) (fun x _ => hf x)

theorem eventScoreAgreement {X : Type u} (L : Law X) (E : X → Bool) :
    RatioEq (scaledExpectation L (fun x => selected (E x) 1) 1 (Nat.zero_lt_succ 0))
      (probability L E) :=
  ratioByComponents _ _ (weightedSumIndicator L.atoms E) (Nat.mul_one _)

theorem eventUpperOn {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (E : X → Bool) (hd : distinct ks) (hl : covers ks L.atoms) (hk : covers ks K.atoms) :
    RatioLE (probability L E) (ratioAdd (probability K E) (totalVariationOn L K ks)) := by
  have h := boundedExpectationOn L K ks (fun x => selected (E x) 1) 1
    (Nat.zero_lt_succ 0) hd hl hk (fun x _ => by
      cases E x with
      | false => exact Nat.zero_le 1
      | true => exact Nat.le_refl 1)
  exact (ratioLeCongr (eventScoreAgreement L E)
    (ratioAddCongr (eventScoreAgreement K E) (ratioEqRefl (totalVariationOn L K ks)))).mp h

theorem eventUpper {X : Type u} [DecidableEq X] (L K : Law X) (E : X → Bool) :
    RatioLE (probability L E) (ratioAdd (probability K E) (totalVariation L K)) :=
  eventUpperOn L K _ E (commonSupportDistinct L K)
    (commonSupportCoversLeft L K) (commonSupportCoversRight L K)

/-- Attaining event is on labels, not positions in the support list. -/
def positiveEvent {X : Type u} [DecidableEq X] (L K : Law X) : X → Bool :=
  fun x => decide (commonCount K L x ≤ commonCount L K x)

theorem positiveEventPoint (p q : Nat) :
    selected (decide (q ≤ p)) p = selected (decide (q ≤ p)) q + (p - q) := by
  cases (inferInstance : Decidable (q ≤ p)) with
  | isTrue h =>
    have he := decide_eq_true h
    rw [he]
    exact (repairAddSubOfLe h).symm
  | isFalse h =>
    have he := decide_eq_false h
    have hl : p ≤ q := by
      cases Nat.le_total p q with
      | inl hp => exact hp
      | inr hp => exact False.elim (h hp)
    rw [he]
    exact (congrArg (fun n : Nat => 0 + n) (repairSubZeroOfLe hl)).symm

theorem positiveEventCounts {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (hd : distinct ks) (hl : covers ks L.atoms) (hk : covers ks K.atoms) :
    eventCount L.atoms (positiveEvent L K) * totalMass K.atoms =
      eventCount K.atoms (positiveEvent L K) * totalMass L.atoms +
        excess ks (commonCount L K) (commonCount K L) := by
  calc
    _ = sumOn ks (fun x => selected (positiveEvent L K x) (commonCount L K x)) :=
      (commonCountEvent L K ks (positiveEvent L K) hd hl).symm
    _ = sumOn ks (fun x => selected (positiveEvent L K x) (commonCount K L x) +
        (commonCount L K x - commonCount K L x)) :=
      sumOnCongr ks _ _ (fun x _ => positiveEventPoint (commonCount L K x) (commonCount K L x))
    _ = sumOn ks (fun x => selected (positiveEvent L K x) (commonCount K L x)) +
        excess ks (commonCount L K) (commonCount K L) := sumOnAdd ks _ _
    _ = _ := congrArg (fun n : Nat => n + excess ks (commonCount L K) (commonCount K L))
      (commonCountEvent K L ks (positiveEvent L K) hd hk)

theorem eventAttainmentOn {X : Type u} [DecidableEq X] (L K : Law X) (ks : List X)
    (hd : distinct ks) (hl : covers ks L.atoms) (hk : covers ks K.atoms) :
    RatioEq (probability L (positiveEvent L K))
      (ratioAdd (probability K (positiveEvent L K)) (totalVariationOn L K ks)) := by
  let E := positiveEvent L K
  let d := commonDen L K
  let h := commonDenPositive L K
  let p := eventCount L.atoms E * totalMass K.atoms
  let q := eventCount K.atoms E * totalMass L.atoms
  let a := excess ks (commonCount L K) (commonCount K L)
  have ep : RatioEq (probability L E) (⟨p, d, h⟩ : Ratio) :=
    ratioEqSymm (ratioScaleEq (probability L E) (totalMass K.atoms) K.positive)
  have eq : RatioEq (probability K E) (⟨q, d, h⟩ : Ratio) :=
    ratioEqTrans (ratioEqSymm (ratioScaleEq (probability K E) (totalMass L.atoms) L.positive))
      (ratioByComponents _ _ rfl (Nat.mul_comm _ _))
  have ee : RatioEq (⟨p, d, h⟩ : Ratio) ⟨q + a, d, h⟩ :=
    ratioByComponents _ _ (positiveEventCounts L K ks hd hl hk) rfl
  have er : RatioEq (ratioAdd (probability K E) (totalVariationOn L K ks))
      ⟨q + a, d, h⟩ :=
    ratioEqTrans (ratioAddCongr eq (ratioEqRefl (totalVariationOn L K ks)))
      (ratioAddCommon q a d h)
  exact ratioEqTrans ep (ratioEqTrans ee (ratioEqSymm er))

theorem eventAttainment {X : Type u} [DecidableEq X] (L K : Law X) :
    RatioEq (probability L (positiveEvent L K))
      (ratioAdd (probability K (positiveEvent L K)) (totalVariation L K)) :=
  eventAttainmentOn L K _ (commonSupportDistinct L K)
    (commonSupportCoversLeft L K) (commonSupportCoversRight L K)

end FFBBP.FiniteVariation
