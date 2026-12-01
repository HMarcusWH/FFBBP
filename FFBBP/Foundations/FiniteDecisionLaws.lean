import FFBBP.Foundations.ChannelVariation

namespace FFBBP.FiniteDecisionLaws

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open FiniteChannels
open ChannelVariation
open ConditionalMoments (ratioByComponents)

universe u v

/-- A nonempty, distinct list of abstract labels. The raw atom lists
    may repeat labels or give them zero weight. -/
structure LabelSpace (Y : Type v) where
  keys : List Y
  positiveLength : 0 < keys.length
  keysDistinct : distinct keys

/-- A family of actual positive finite row laws over the chosen labels.
    Each row is covered, including its zero-weight raw occurrences. -/
structure FiniteRule (X : Type u) (Y : Type v) (S : LabelSpace Y) where
  row : X → Law Y
  rowCovers : ∀ x, covers S.keys (row x).atoms

theorem scaledAtomsOccurrence {Y : Type v} (k : Nat)
    (rs : List (Y × Nat)) (y : Y) :
    inputOccurs y (scaleAtoms k rs) ↔ inputOccurs y rs := by
  induction rs with
  | nil => exact ⟨fun h => h, fun h => h⟩
  | cons r rs ih =>
    constructor
    · intro h
      cases h with
      | inl he => exact Or.inl he
      | inr ht => exact Or.inr (ih.mp ht)
    · intro h
      cases h with
      | inl he => exact Or.inl he
      | inr ht => exact Or.inr (ih.mpr ht)

theorem scaledAtomsCover {Y : Type v} (ks : List Y) (k : Nat)
    (rs : List (Y × Nat)) (h : covers ks rs) :
    covers ks (scaleAtoms k rs) :=
  fun y hy => h y ((scaledAtomsOccurrence k rs y).mp hy)

theorem channelAtomsLabelCover {X : Type u} {Y : Type v}
    (ks : List Y) (K : X → Law Y) (xs : List (X × Nat))
    (h : ∀ x, covers ks (K x).atoms) :
    covers ks (channelAtoms K xs) := by
  induction xs with
  | nil => exact fun _ hy => False.elim hy
  | cons r rs ih =>
    intro y hy
    change inputOccurs y (scaleAtoms r.2 (K r.1).atoms ++ channelAtoms K rs) at hy
    cases (inputAppend y (scaleAtoms r.2 (K r.1).atoms) (channelAtoms K rs)).mp hy with
    | inl hh => exact scaledAtomsCover ks r.2 (K r.1).atoms (h r.1) y hh
    | inr ht => exact ih y ht

/-- The output is the accepted actual normalized finite composition. -/
def ruleOutput {X : Type u} {Y : Type v} [DecidableEq X]
    {S : LabelSpace Y} (L : Law X) (R : FiniteRule X Y S) : Law Y :=
  channelLaw L R.row

theorem ruleOutputCover {X : Type u} {Y : Type v} [DecidableEq X]
    {S : LabelSpace Y} (L : Law X) (R : FiniteRule X Y S) :
    covers S.keys (ruleOutput L R).atoms := by
  change covers S.keys (channelAtoms (scaledRow R.row (support L.atoms)) L.atoms)
  exact channelAtomsLabelCover S.keys _ L.atoms
    (fun x => scaledAtomsCover S.keys (rowCoeff R.row x (support L.atoms))
      (R.row x).atoms (R.rowCovers x))

theorem ruleOutputMass {X : Type u} {Y : Type v} [DecidableEq X]
    {S : LabelSpace Y} (L : Law X) (R : FiniteRule X Y S) :
    totalMass (ruleOutput L R).atoms =
      totalMass L.atoms * channelScale R.row (support L.atoms) :=
  channelOnMass L R.row (support L.atoms) (ownSupportCovers L)

theorem ruleOutputEventScore {X : Type u} {Y : Type v} [DecidableEq X]
    {S : LabelSpace Y} (L : Law X) (R : FiniteRule X Y S) (E : Y → Bool) :
    RatioEq (probability (ruleOutput L R) E)
      (scaledExpectation L
        (fun x => eventCount (scaledRow R.row (support L.atoms) x).atoms E)
        (channelScale R.row (support L.atoms))
        (channelScalePositive R.row (support L.atoms))) :=
  channelOnEvent L R.row (support L.atoms) (ownSupportCovers L) E

def labelSuccess {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y) : Ratio :=
  atomProbability L y

def labelError {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y) : Ratio :=
  probability L (fun z => !(decide (z = y)))

theorem labelSuccessCount {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y) :
    RatioEq (labelSuccess L y) ⟨atomCount L.atoms y, totalMass L.atoms, L.positive⟩ :=
  atomProbabilityCount L y

theorem labelSuccessErrorCounts {Y : Type v} [DecidableEq Y]
    (L : Law Y) (y : Y) :
    (labelSuccess L y).num + (labelError L y).num = totalMass L.atoms :=
  eventCountComplement L.atoms (fun z => decide (z = y))

theorem labelErrorCount {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y) :
    (labelError L y).num = totalMass L.atoms - atomCount L.atoms y := by
  let a := atomCount L.atoms y
  let b := (labelError L y).num
  have h : b + a = totalMass L.atoms :=
    (Nat.add_comm b a).trans (labelSuccessErrorCounts L y)
  exact (repairSubCancel b a).symm.trans (congrArg (fun z : Nat => z-a) h)

theorem labelSuccessError {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y) :
    RatioEq (ratioAdd (labelSuccess L y) (labelError L y)) oneRatio :=
  probabilityComplement L (fun z => decide (z = y))

theorem labelSuccessBounds {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y) :
    RatioLE zeroRatio (labelSuccess L y) ∧ RatioLE (labelSuccess L y) oneRatio :=
  (probabilityNormalization L).2.2 (fun z => decide (z = y))

theorem labelErrorBounds {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y) :
    RatioLE zeroRatio (labelError L y) ∧ RatioLE (labelError L y) oneRatio :=
  (probabilityNormalization L).2.2 (fun z => !(decide (z = y)))

/-- The actual normalized label probabilities are summed, not an
    independently supplied vector of scores. -/
def labelProbabilitySum {Y : Type v} [DecidableEq Y] (L : Law Y) :
    List Y → Ratio
  | [] => zeroRatio
  | y :: ys => ratioAdd (labelSuccess L y) (labelProbabilitySum L ys)

theorem labelProbabilitySumCount {Y : Type v} [DecidableEq Y]
    (L : Law Y) (ks : List Y) :
    RatioEq (labelProbabilitySum L ks)
      ⟨sumOn ks (atomCount L.atoms), totalMass L.atoms, L.positive⟩ := by
  induction ks with
  | nil =>
    change 0 * totalMass L.atoms = 0 * 1
    exact (Nat.zero_mul _).trans (Nat.zero_mul _).symm
  | cons y ys ih =>
    exact ratioEqTrans
      (ratioAddCongr (labelSuccessCount L y) ih)
      (ratioAddCommon (atomCount L.atoms y) (sumOn ys (atomCount L.atoms))
        (totalMass L.atoms) L.positive)

theorem labelMassUnit {m : Nat} (hm : 0 < m) :
    RatioEq ⟨m, m, hm⟩ oneRatio := by
  change m * 1 = 1 * m
  exact (Nat.mul_one _).trans (Nat.one_mul _).symm

theorem labelCountNormalization {Y : Type v} [DecidableEq Y] (L : Law Y)
    (ks : List Y) (hd : distinct ks) (hc : covers ks L.atoms) :
    sumOn ks (atomCount L.atoms) = totalMass L.atoms :=
  aggregateMass L.atoms ks hd hc

theorem labelProbabilityNormalization {Y : Type v} [DecidableEq Y] (L : Law Y)
    (ks : List Y) (hd : distinct ks) (hc : covers ks L.atoms) :
    RatioEq (labelProbabilitySum L ks) oneRatio :=
  ratioEqTrans (labelProbabilitySumCount L ks)
    (ratioEqTrans
      (ratioByComponents
        ⟨sumOn ks (atomCount L.atoms),
          totalMass L.atoms, L.positive⟩
        ⟨totalMass L.atoms,
          totalMass L.atoms, L.positive⟩
        (labelCountNormalization L ks hd hc) rfl)
      (labelMassUnit L.positive))

theorem ruleLabelCountNormalization {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (L : Law X) (R : FiniteRule X Y S) :
    sumOn S.keys (atomCount (ruleOutput L R).atoms) =
      totalMass (ruleOutput L R).atoms :=
  labelCountNormalization (ruleOutput L R) S.keys S.keysDistinct (ruleOutputCover L R)

theorem ruleLabelProbabilityNormalization {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (L : Law X) (R : FiniteRule X Y S) :
    RatioEq (labelProbabilitySum (ruleOutput L R) S.keys) oneRatio :=
  labelProbabilityNormalization (ruleOutput L R) S.keys S.keysDistinct (ruleOutputCover L R)

theorem labelZeroSuccess {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y)
    (h : atomCount L.atoms y = 0) : RatioEq (labelSuccess L y) zeroRatio := by
  change atomCount L.atoms y * 1 = 0 * totalMass L.atoms
  exact (Nat.mul_one _).trans (h.trans (Nat.zero_mul _).symm)

theorem ruleOutsideLabelZero {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (L : Law X) (R : FiniteRule X Y S) (y : Y)
    (hy : ¬ occurs y S.keys) : RatioEq (labelSuccess (ruleOutput L R) y) zeroRatio :=
  labelZeroSuccess (ruleOutput L R) y
    (absentAtomCount y _ (fun h => hy (ruleOutputCover L R y h)))

theorem noEmptyLabelCover {Y : Type v} (L : Law Y) :
    ¬ covers [] L.atoms :=
  channelCoverNonempty L

theorem noZeroWeightLaw {Y : Type v} (rs : List (Y × Nat)) (h : allZero rs) :
    ¬ ∃ L : Law Y, L.atoms = rs :=
  noZeroLaw rs h

theorem singletonCount {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y)
    (hc : covers [y] L.atoms) : atomCount L.atoms y = totalMass L.atoms :=
  (Nat.add_zero _).symm.trans
    (labelCountNormalization L [y] ⟨fun h => h, True.intro⟩ hc)

theorem singletonSuccess {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y)
    (hc : covers [y] L.atoms) : RatioEq (labelSuccess L y) oneRatio :=
  ratioEqTrans (labelSuccessCount L y)
    (ratioEqTrans
      (ratioByComponents
        ⟨atomCount L.atoms y,
          totalMass L.atoms, L.positive⟩
        ⟨totalMass L.atoms,
          totalMass L.atoms, L.positive⟩
        (singletonCount L y hc) rfl)
      (labelMassUnit L.positive))

theorem singletonError {Y : Type v} [DecidableEq Y] (L : Law Y) (y : Y)
    (hc : covers [y] L.atoms) : RatioEq (labelError L y) zeroRatio := by
  have he : (labelError L y).num = 0 :=
    (labelErrorCount L y).trans
      ((congrArg (fun a : Nat => totalMass L.atoms-a) (singletonCount L y hc)).trans
        (repairSubZeroOfLe (Nat.le_refl _)))
  change (labelError L y).num * 1 = 0 * (labelError L y).den
  exact (Nat.mul_one _).trans (he.trans (Nat.zero_mul _).symm)

theorem ruleSuccessScore {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (L : Law X) (R : FiniteRule X Y S) (y : Y) :
    RatioEq (labelSuccess (ruleOutput L R) y)
      (scaledExpectation L
        (fun x => atomCount (scaledRow R.row (support L.atoms) x).atoms y)
        (channelScale R.row (support L.atoms))
        (channelScalePositive R.row (support L.atoms))) :=
  ruleOutputEventScore L R (fun z => decide (z = y))

/-- The common row family cannot increase any finite output-event
    discrepancy beyond the input total variation. -/
theorem ruleEventPerturbation {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (L Q : Law X) (R : FiniteRule X Y S) (E : Y → Bool) :
    RatioLE (probability (ruleOutput L R) E)
      (ratioAdd (probability (ruleOutput Q R) E) (totalVariation L Q)) ∧
    RatioLE (probability (ruleOutput Q R) E)
      (ratioAdd (probability (ruleOutput L R) E) (totalVariation L Q)) := by
  have h := eventTwoSided (ruleOutput L R) (ruleOutput Q R) E
  have hv := channelVariationBound L Q R.row
  exact ⟨ratioLeTrans h.1 (ratioAddLE (ratioLeRefl _) hv),
    ratioLeTrans h.2 (ratioAddLE (ratioLeRefl _) hv)⟩

theorem ruleSuccessPerturbation {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (L Q : Law X) (R : FiniteRule X Y S) (y : Y) :
    RatioLE (labelSuccess (ruleOutput L R) y)
      (ratioAdd (labelSuccess (ruleOutput Q R) y) (totalVariation L Q)) ∧
    RatioLE (labelSuccess (ruleOutput Q R) y)
      (ratioAdd (labelSuccess (ruleOutput L R) y) (totalVariation L Q)) :=
  ruleEventPerturbation L Q R (fun z => decide (z = y))

theorem ruleErrorPerturbation {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (L Q : Law X) (R : FiniteRule X Y S) (y : Y) :
    RatioLE (labelError (ruleOutput L R) y)
      (ratioAdd (labelError (ruleOutput Q R) y) (totalVariation L Q)) ∧
    RatioLE (labelError (ruleOutput Q R) y)
      (ratioAdd (labelError (ruleOutput L R) y) (totalVariation L Q)) :=
  ruleEventPerturbation L Q R (fun z => !(decide (z = y)))

/-- An abstract deterministic function is a family of point rows. -/
def deterministicRule {X : Type u} {Y : Type v} (S : LabelSpace Y)
    (f : X → Y) (hf : ∀ x, occurs (f x) S.keys) : FiniteRule X Y S where
  row := deterministicRow f
  rowCovers := by
    intro x y hy
    change y = f x ∨ False at hy
    cases hy with
    | inl he =>
      subst y
      exact hf x
    | inr h => exact False.elim h

theorem deterministicRuleAgreement {X : Type u} {Y : Type v} [DecidableEq X]
    (S : LabelSpace Y) (L : Law X) (f : X → Y)
    (hf : ∀ x, occurs (f x) S.keys) :
    LawAgree (ruleOutput L (deterministicRule S f hf)) (pushforward L f) :=
  deterministicChannelAgreement L f

end FFBBP.FiniteDecisionLaws
