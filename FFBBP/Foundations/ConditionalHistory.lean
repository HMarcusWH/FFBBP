import FFBBP.Foundations.ConditionalMoments

namespace FFBBP.ConditionalHistory

open FiniteLaw
open FiniteLaw.Arithmetic
open ConditionalGroups
open ConditionalScales
open ConditionalMoments

universe u v w

def historyJoint {X : Type u} {G : Type v} (L : Law X)
    (g : X → G) (z : X → Nat) (H : X → Bool) (hH : 0 < eventCount L.atoms H) :
    Law (G × Nat) :=
  pushforward (condition L H hH) (fun x => (g x, z x))

def historyOutcome {X : Type u} (L : Law X) (z : X → Nat)
    (H : X → Bool) (hH : 0 < eventCount L.atoms H) : Law Nat :=
  pushforward (condition L H hH) z

def intersectionEvent {X : Type u} {G : Type v} [DecidableEq G]
    (g : X → G) (H : X → Bool) (k : G) : X → Bool :=
  fun x => H x && decide (k = g x)

theorem historyJointMass {X : Type u} {G : Type v} (L : Law X)
    (g : X → G) (z : X → Nat) (H : X → Bool) (hH : 0 < eventCount L.atoms H) :
    totalMass (historyJoint L g z H hH).atoms = eventCount L.atoms H :=
  (mapMass (fun x => (g x, z x)) (restrictAtoms H L.atoms)).trans
    (restrictMass L.atoms H)

private theorem mapCompose {X : Type u} {Y : Type v} {Z : Type w}
    (f : X → Y) (g : Y → Z) (xs : List (X × Nat)) :
    mapAtoms g (mapAtoms f xs) = mapAtoms (fun x => g (f x)) xs := by
  induction xs with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun zs => (g (f r.1), r.2) :: zs) ih

theorem historyProjectedAtoms {X : Type u} {G : Type v} (L : Law X)
    (g : X → G) (z : X → Nat) (H : X → Bool) (hH : 0 < eventCount L.atoms H) :
    (outcomeLaw (historyJoint L g z H hH)).atoms = (historyOutcome L z H hH).atoms :=
  mapCompose (fun x => (g x, z x)) (fun p : G × Nat => p.2) (restrictAtoms H L.atoms)

private theorem selectTwice (a b : Bool) (n : Nat) :
    selected b (selected a n) = selected (a && b) n := by
  cases a <;> cases b <;> rfl

/-- D11: restriction after projection agrees with joint intersection
    for arbitrary nonnegative natural test functions. -/
theorem historyRestrictionWeighted {X : Type u} {G : Type v} [DecidableEq G]
    (xs : List (X × Nat)) (g : X → G) (z : X → Nat) (H : X → Bool)
    (k : G) (f : Nat → Nat) :
    weightedSum (restrictAtoms (keyEvent k)
      (mapAtoms (fun x => (g x, z x)) (restrictAtoms H xs))) (fun p => f p.2) =
    weightedSum (restrictAtoms (intersectionEvent g H k) xs) (fun x => f (z x)) := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    change selected (decide (k = g r.1)) (selected (H r.1) r.2) * f (z r.1) +
        weightedSum (restrictAtoms (keyEvent k)
          (mapAtoms (fun x => (g x, z x)) (restrictAtoms H rs))) (fun p => f p.2) =
      selected (H r.1 && decide (k = g r.1)) r.2 * f (z r.1) +
        weightedSum (restrictAtoms (intersectionEvent g H k) rs) (fun x => f (z x))
    exact repairAddCongr
      (congrArg (fun n : Nat => n * f (z r.1))
        (selectTwice (H r.1) (decide (k = g r.1)) r.2)) ih

theorem historyGroupWeighted {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G) (f : Nat → Nat) :
    weightedSum (lookupRows k (jointGroups (historyJoint L g z H hH))) f =
      weightedSum (restrictAtoms (intersectionEvent g H k) L.atoms) (fun x => f (z x)) :=
  (lookupWeightedRestriction k (historyJoint L g z H hH).atoms f).trans
    (historyRestrictionWeighted L.atoms g z H k f)

private theorem sumOne {X : Type u} (xs : List (X × Nat)) :
    weightedSum xs (fun _ => 1) = totalMass xs :=
  (weightedSumConst xs 1).trans (Nat.mul_one _)

theorem historyGroupMass {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G) :
    totalMass (lookupRows k (jointGroups (historyJoint L g z H hH))) =
      eventCount L.atoms (intersectionEvent g H k) :=
  (sumOne (lookupRows k (jointGroups (historyJoint L g z H hH)))).symm.trans
    ((historyGroupWeighted L g z H hH k (fun _ => 1)).trans
      ((sumOne (restrictAtoms (intersectionEvent g H k) L.atoms)).trans
        (restrictMass L.atoms (intersectionEvent g H k))))

theorem historyGroupPositiveIff {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G) :
    0 < totalMass (lookupRows k (jointGroups (historyJoint L g z H hH))) ↔
      0 < eventCount L.atoms (intersectionEvent g H k) := by
  constructor
  · intro h
    exact Eq.mp (congrArg (fun n : Nat => 0 < n) (historyGroupMass L g z H hH k)) h
  · intro h
    exact Eq.mp (congrArg (fun n : Nat => 0 < n) (historyGroupMass L g z H hH k).symm) h

theorem historyNullIntersectionRejected {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G)
    (hz : eventCount L.atoms (intersectionEvent g H k) = 0) :
    ¬ ∃ K : Law Nat, K.atoms = lookupRows k (jointGroups (historyJoint L g z H hH)) := by
  intro he
  have hp := (historyGroupPositiveIff L g z H hH k).mp ((normalizationExists _).mp he)
  exact Nat.not_lt_zero 0 (Eq.mp (congrArg (fun n : Nat => 0 < n) hz) hp)

def intersectionOutcome {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool) (k : G)
    (hp : 0 < eventCount L.atoms (intersectionEvent g H k)) : Law Nat :=
  pushforward (condition L (intersectionEvent g H k) hp) z

theorem intersectionWeighted {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G)
    (hp : 0 < eventCount L.atoms (intersectionEvent g H k)) (f : Nat → Nat) :
    weightedSum (lookupRows k (jointGroups (historyJoint L g z H hH))) f =
      weightedSum (intersectionOutcome L g z H k hp).atoms f :=
  (historyGroupWeighted L g z H hH k f).trans
    (weightedSumMap (restrictAtoms (intersectionEvent g H k) L.atoms) z f).symm

theorem intersectionMass {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G)
    (hp : 0 < eventCount L.atoms (intersectionEvent g H k)) :
    totalMass (lookupRows k (jointGroups (historyJoint L g z H hH))) =
      totalMass (intersectionOutcome L g z H k hp).atoms :=
  (historyGroupMass L g z H hH k).trans
    (((mapMass z (restrictAtoms (intersectionEvent g H k) L.atoms)).trans
      (restrictMass L.atoms (intersectionEvent g H k))).symm)

theorem historyIntersectionAgreement {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G)
    (hm : 0 < totalMass (lookupRows k (jointGroups (historyJoint L g z H hH))))
    (hp : 0 < eventCount L.atoms (intersectionEvent g H k)) :
    LawAgree (groupLaw (historyJoint L g z H hH) k hm)
      (intersectionOutcome L g z H k hp) := by
  intro E
  let xs := lookupRows k (jointGroups (historyJoint L g z H hH))
  let ys := (intersectionOutcome L g z H k hp).atoms
  have he : eventCount xs E = eventCount ys E :=
    (weightedSumIndicator xs E).symm.trans
      ((intersectionWeighted L g z H hH k hp (fun x : Nat => selected (E x) 1)).trans
        (weightedSumIndicator ys E))
  change eventCount xs E * totalMass ys = eventCount ys E * totalMass xs
  exact mulCongr he (intersectionMass L g z H hH k hp).symm

theorem historyIntersectionExpectation {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G)
    (hm : 0 < totalMass (lookupRows k (jointGroups (historyJoint L g z H hH))))
    (hp : 0 < eventCount L.atoms (intersectionEvent g H k)) (f : Nat → Nat) :
    RatioEq (expectation (groupLaw (historyJoint L g z H hH) k hm) f)
      (expectation (intersectionOutcome L g z H k hp) f) :=
  mulCongr (intersectionWeighted L g z H hH k hp f)
    (intersectionMass L g z H hH k hp).symm

theorem historyIntersectionVariance {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G)
    (hm : 0 < totalMass (lookupRows k (jointGroups (historyJoint L g z H hH))))
    (hp : 0 < eventCount L.atoms (intersectionEvent g H k)) (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateVariance (groupLaw (historyJoint L g z H hH) k hm) c hc)
      (coordinateVariance (intersectionOutcome L g z H k hp) c hc) := by
  let xs := lookupRows k (jointGroups (historyJoint L g z H hH))
  let ys := (intersectionOutcome L g z H k hp).atoms
  have hM : totalMass xs = totalMass ys := intersectionMass L g z H hH k hp
  have hS : firstMoment xs = firstMoment ys :=
    intersectionWeighted L g z H hH k hp (fun x : Nat => x)
  have hT : secondMoment xs = secondMoment ys :=
    intersectionWeighted L g z H hH k hp (fun x : Nat => x * x)
  apply ratioByComponents
  · change totalMass xs * secondMoment xs - firstMoment xs * firstMoment xs =
      totalMass ys * secondMoment ys - firstMoment ys * firstMoment ys
    rw [hM, hS, hT]
  · exact congrArg (fun n : Nat => n * (c * c)) (mulCongr hM hM)

theorem historyGroupProbability {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (k : G) :
    RatioEq
      (⟨totalMass (lookupRows k (jointGroups (historyJoint L g z H hH))),
        totalMass (historyJoint L g z H hH).atoms,
        (historyJoint L g z H hH).positive⟩ : Ratio)
      (probability (condition L H hH) (fun x => decide (k = g x))) :=
  ratioEqTrans (groupLabelProbability (historyJoint L g z H hH) k)
    (pushforwardProbability (condition L H hH) (fun x => (g x, z x)) (keyEvent k))

/-- The normalized within/between theorem for an actual positive
    outer conditioning event. No independence of labels is assumed. -/
theorem historyTotalVariance {X : Type u} {G : Type v} [DecidableEq G]
    (L : Law X) (g : X → G) (z : X → Nat) (H : X → Bool)
    (hH : 0 < eventCount L.atoms H) (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateVariance (historyOutcome L z H hH) c hc)
      (ratioAdd (withinScale (historyJoint L g z H hH) c hc)
        (betweenScale (historyJoint L g z H hH) c hc)) := by
  have he := (historyProjectedAtoms L g z H hH).symm
  have hv : RatioEq (coordinateVariance (historyOutcome L z H hH) c hc)
      (coordinateVariance (outcomeLaw (historyJoint L g z H hH)) c hc) := by
    apply ratioByComponents
    · exact congrArg varianceNumerator he
    · exact congrArg (fun rows : List (Nat × Nat) =>
        (totalMass rows * totalMass rows) * (c * c)) he
  exact ratioEqTrans hv (conditionalTotalVariance (historyJoint L g z H hH) c hc)

theorem nullHistoryRejected {X : Type u} (L : Law X) (H : X → Bool)
    (hz : eventCount L.atoms H = 0) :
    ¬ ∃ K : Law X, K.atoms = restrictAtoms H L.atoms :=
  nullConditionRejected L H hz

theorem historyValueTotalVariance {X : Type u} {G : Type v} {Y : Type w}
    [DecidableEq G] [DecidableEq Y] (L : Law X) (g : X → G) (z : X → Nat)
    (y : X → Y) (a : Y) (h : 0 < eventCount L.atoms (fun x => decide (a = y x)))
    (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateVariance (historyOutcome L z (fun x => decide (a = y x)) h) c hc)
      (ratioAdd (withinScale (historyJoint L g z (fun x => decide (a = y x)) h) c hc)
        (betweenScale (historyJoint L g z (fun x => decide (a = y x)) h) c hc)) :=
  historyTotalVariance L g z (fun x => decide (a = y x)) h c hc

/- D12: exact edge cases over actual weighted rows. -/
def zeroGroups {G : Type u} : List (Group G) → Prop
  | [] => True
  | a :: as => mass a = 0 ∧ zeroGroups as

def atMostOneGroup {G : Type u} : List (Group G) → Prop
  | [] => True
  | a :: as => (mass a = 0 ∧ atMostOneGroup as) ∨ zeroGroups as

def atMostOneAtom : List (Nat × Nat) → Prop
  | [] => True
  | a :: as => (a.2 = 0 ∧ atMostOneAtom as) ∨ allZero as

theorem zeroGroupMeanAtoms {G : Type u} (xs : List (ScaledGroup G))
    (h : zeroGroups (eraseGroups xs)) : allZero (meanAtoms xs) := by
  induction xs with
  | nil => exact True.intro
  | cons a as ih => exact ⟨h.1, ih h.2⟩

theorem oneGroupMeanAtoms {G : Type u} (xs : List (ScaledGroup G))
    (h : atMostOneGroup (eraseGroups xs)) : atMostOneAtom (meanAtoms xs) := by
  induction xs with
  | nil => exact True.intro
  | cons a as ih =>
    cases h with
    | inl he => exact Or.inl ⟨he.1, ih he.2⟩
    | inr hz => exact Or.inr (zeroGroupMeanAtoms as hz)

private theorem allZeroPairwise (xs : List (Nat × Nat)) (h : allZero xs) :
    pairwiseNumerator xs = 0 :=
  (varianceNumeratorPairwise xs).symm.trans
    (zeroMassMoments xs ((massZeroIff xs).mpr h)).2.2

theorem oneAtomVarianceZero (xs : List (Nat × Nat)) (h : atMostOneAtom xs) :
    varianceNumerator xs = 0 := by
  have hp : pairwiseNumerator xs = 0 := by
    induction xs with
    | nil => rfl
    | cons a as ih =>
      change a.2 * pairGapSum a.1 as + pairwiseNumerator as = 0
      cases h with
      | inl he =>
        exact repairAddCongr
          ((congrArg (fun n : Nat => n * pairGapSum a.1 as) he.1).trans
            (Nat.zero_mul _)) (ih he.2)
      | inr hz =>
        have hs : pairGapSum a.1 as = 0 :=
          weightedAllZero as (gapSquare a.1) hz
        exact repairAddCongr
          ((congrArg (fun n : Nat => a.2 * n) hs).trans (Nat.mul_zero _))
          (allZeroPairwise as hz)
  exact (varianceNumeratorPairwise xs).trans hp

theorem varianceZeroRatio (L : Law Nat) (c : Nat) (hc : 0 < c)
    (h : varianceNumerator L.atoms = 0) :
    RatioEq (coordinateVariance L c hc) zeroRatio := by
  change varianceNumerator L.atoms * 1 =
    0 * ((totalMass L.atoms * totalMass L.atoms) * (c * c))
  exact (congrArg (fun n : Nat => n * 1) h).trans (Nat.zero_mul _).symm

theorem ratioAddZeroRight (a : Ratio) : RatioEq (ratioAdd a zeroRatio) a := by
  apply ratioByComponents
  · change a.num * 1 + a.den * 0 = a.num
    exact (repairAddCongr (Nat.mul_one _) (Nat.mul_zero _)).trans (Nat.add_zero _)
  · exact Nat.mul_one _

theorem ratioAddZeroLeft (a : Ratio) : RatioEq (ratioAdd zeroRatio a) a := by
  apply ratioByComponents
  · change 0 * a.den + 1 * a.num = a.num
    exact (repairAddCongr (Nat.zero_mul _) (Nat.one_mul _)).trans (Nat.zero_add _)
  · exact Nat.one_mul _

theorem singlePositiveBetweenZero {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (h : atMostOneGroup (jointGroups L)) (c : Nat) (hc : 0 < c) :
    RatioEq (betweenScale L c hc) zeroRatio := by
  have he : atMostOneGroup (eraseGroups (jointScaled L)) :=
    Eq.mp (congrArg atMostOneGroup (eraseScaledGroups (jointGroups L)).symm) h
  exact varianceZeroRatio (meanLaw L) (jointScale L * c)
    (Nat.mul_pos (commonScalePositive (jointGroups L)) hc)
    (oneAtomVarianceZero (meanAtoms (jointScaled L)) (oneGroupMeanAtoms (jointScaled L) he))

theorem singlePositiveTotalWithin {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (h : atMostOneGroup (jointGroups L)) (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateVariance (outcomeLaw L) c hc) (withinScale L c hc) :=
  ratioEqTrans (conditionalTotalVariance L c hc)
    (ratioEqTrans (ratioAddCongr (ratioEqRefl _) (singlePositiveBetweenZero L h c hc))
      (ratioAddZeroRight (withinScale L c hc)))

/-- Zero-weight rows do not constrain the value of a deterministic group. -/
def concentratedAt (x : Nat) : List (Nat × Nat) → Prop
  | [] => True
  | r :: rs => (r.2 = 0 ∨ r.1 = x) ∧ concentratedAt x rs

theorem concentratedWeighted (x : Nat) (xs : List (Nat × Nat)) (f : Nat → Nat)
    (h : concentratedAt x xs) : weightedSum xs f = totalMass xs * f x := by
  induction xs with
  | nil => exact (Nat.zero_mul (f x)).symm
  | cons r rs ih =>
    have hh : r.2 * f r.1 = r.2 * f x := by
      cases h.1 with
      | inl hz =>
        exact ((congrArg (fun n : Nat => n * f r.1) hz).trans (Nat.zero_mul _)).trans
          (((congrArg (fun n : Nat => n * f x) hz).trans (Nat.zero_mul _)).symm)
      | inr he => exact congrArg (fun n : Nat => r.2 * f n) he
    change r.2 * f r.1 + weightedSum rs f = (r.2 + totalMass rs) * f x
    exact (repairAddCongr hh (ih h.2)).trans (addMul _ _ _).symm

theorem concentratedVarianceZero (x : Nat) (xs : List (Nat × Nat))
    (h : concentratedAt x xs) : varianceNumerator xs = 0 := by
  let m := totalMass xs
  have hs : firstMoment xs = m * x := concentratedWeighted x xs (fun y : Nat => y) h
  have ht : secondMoment xs = m * (x * x) :=
    concentratedWeighted x xs (fun y : Nat => y * y) h
  change m * secondMoment xs - firstMoment xs * firstMoment xs = 0
  rw [hs, ht]
  have he : m * (m * (x * x)) = (m * x) * (m * x) :=
    (repairMulAssoc m m (x * x)).symm.trans (mulFour m m x x)
  exact (congrArg (fun n : Nat => n - (m * x) * (m * x)) he).trans (Nat.sub_self _)

def deterministicGroups {G : Type u} : List (Group G) → Prop
  | [] => True
  | a :: as => (∃ x : Nat, concentratedAt x a.rows) ∧ deterministicGroups as

theorem withinTermZero {G : Type u} (M : Nat) (hM : 0 < M) (c : Nat) (hc : 0 < c)
    (a : Group G) (hv : varNum a = 0) :
    RatioEq (withinTerm M hM c hc a) zeroRatio := by
  cases (inferInstance : Decidable (0 < mass a)) with
  | isTrue hm =>
    rw [withinTerm, dite_eq_left hm]
    change (mass a * varNum a) * 1 = 0 * (M * ((mass a * mass a) * (c * c)))
    calc
      _ = (mass a * 0) * 1 := congrArg (fun n : Nat => (mass a * n) * 1) hv
      _ = 0 := (congrArg (fun n : Nat => n * 1) (Nat.mul_zero _)).trans (Nat.zero_mul 1)
      _ = _ := (Nat.zero_mul _).symm
  | isFalse hm =>
    rw [withinTerm, dite_eq_right hm]
    exact ratioEqRefl zeroRatio

theorem deterministicWithinFoldZero {G : Type u} (M : Nat) (hM : 0 < M)
    (c : Nat) (hc : 0 < c) (gs : List (Group G)) (h : deterministicGroups gs) :
    RatioEq (withinFold M hM c hc gs) zeroRatio := by
  induction gs with
  | nil => exact ratioEqRefl zeroRatio
  | cons a as ih =>
    obtain ⟨x, hx⟩ := h.1
    exact ratioEqTrans (ratioAddCongr
      (withinTermZero M hM c hc a (concentratedVarianceZero x a.rows hx)) (ih h.2))
      (ratioAddZeroRight zeroRatio)

theorem deterministicWithinZero {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (h : deterministicGroups (jointGroups L)) (c : Nat) (hc : 0 < c) :
    RatioEq (withinScale L c hc) zeroRatio :=
  deterministicWithinFoldZero (totalMass L.atoms) L.positive c hc (jointGroups L) h

theorem deterministicTotalBetween {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (h : deterministicGroups (jointGroups L)) (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateVariance (outcomeLaw L) c hc) (betweenScale L c hc) :=
  ratioEqTrans (conditionalTotalVariance L c hc)
    (ratioEqTrans (ratioAddCongr (deterministicWithinZero L h c hc) (ratioEqRefl _))
      (ratioAddZeroLeft (betweenScale L c hc)))

/-- The original two-label equal-weight finite mixture. -/
def mixtureLaw : Law (Nat × Nat) :=
  ⟨[((0, 0), 1), ((1, 10), 1)], by decide⟩

theorem mixtureWithin : RatioEq (withinScale mixtureLaw 1 (Nat.zero_lt_succ 0)) zeroRatio := by
  rfl

theorem mixtureBetween : RatioEq (betweenScale mixtureLaw 1 (Nat.zero_lt_succ 0))
    ⟨25, 1, Nat.zero_lt_succ 0⟩ := by
  rfl

theorem mixtureTotal : RatioEq (variance (outcomeLaw mixtureLaw))
    ⟨25, 1, Nat.zero_lt_succ 0⟩ := by
  rfl

end FFBBP.ConditionalHistory
