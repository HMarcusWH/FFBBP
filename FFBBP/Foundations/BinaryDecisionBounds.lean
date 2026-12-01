import FFBBP.Foundations.FiniteDecisionLaws

namespace FFBBP.BinaryDecisionBounds

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open ChannelVariation
open ConditionalMoments (ratioByComponents)
open FiniteDecisionLaws

universe u v

theorem binaryKeysDistinct {Y : Type v} (a b : Y) (hab : a ≠ b) :
    distinct [a,b] := by
  constructor
  · intro h
    cases h with
    | inl he => exact hab he
    | inr hf => exact hf
  · exact ⟨fun h => h, True.intro⟩

def binaryLabels {Y : Type v} (a b : Y) (hab : a ≠ b) : LabelSpace Y :=
  ⟨[a,b], Nat.zero_lt_succ 1, binaryKeysDistinct a b hab⟩

/-- Both counts are derived from the actual complete distinct support. -/
theorem binaryCountNormalization {Y : Type v} [DecidableEq Y]
    (L : Law Y) (a b : Y) (hab : a ≠ b) (hc : covers [a,b] L.atoms) :
    atomCount L.atoms a + atomCount L.atoms b = totalMass L.atoms := by
  have h := labelCountNormalization L [a,b] (binaryKeysDistinct a b hab) hc
  change atomCount L.atoms a + (atomCount L.atoms b + 0) = totalMass L.atoms at h
  exact (congrArg (fun z : Nat => atomCount L.atoms a + z)
    (Nat.add_zero _).symm).trans h

theorem binarySuccessNormalization {Y : Type v} [DecidableEq Y]
    (L : Law Y) (a b : Y) (hab : a ≠ b) (hc : covers [a,b] L.atoms) :
    RatioEq (ratioAdd (labelSuccess L a) (labelSuccess L b)) oneRatio := by
  let m := totalMass L.atoms
  have he : RatioEq (ratioAdd (labelSuccess L a) (labelSuccess L b))
      ⟨atomCount L.atoms a + atomCount L.atoms b,m,L.positive⟩ :=
    ratioEqTrans (ratioAddCongr (labelSuccessCount L a) (labelSuccessCount L b))
      (ratioAddCommon _ _ _ L.positive)
  exact ratioEqTrans he
    (ratioEqTrans
      (ratioByComponents
        ⟨atomCount L.atoms a +
          atomCount L.atoms b,m,L.positive⟩
        ⟨m,m,L.positive⟩
        (binaryCountNormalization L a b hab hc)
        rfl)
      (labelMassUnit L.positive))

/-- The error for one label is precisely the success for the other.
    This follows from proved count normalization and complement counts,
    not an assumed binary score relation. -/
theorem binaryErrorIdentities {Y : Type v} [DecidableEq Y]
    (L : Law Y) (a b : Y) (hab : a ≠ b) (hc : covers [a,b] L.atoms) :
    RatioEq (labelError L a) (labelSuccess L b) ∧
    RatioEq (labelError L b) (labelSuccess L a) := by
  let p := atomCount L.atoms a
  let q := atomCount L.atoms b
  let m := totalMass L.atoms
  have h : p+q=m := binaryCountNormalization L a b hab hc
  have ha : m-p=q :=
    (congrArg (fun z : Nat => z-p) h.symm).trans
      ((congrArg (fun z : Nat => z-p) (Nat.add_comm p q)).trans
        (repairSubCancel q p))
  have hb : m-q=p :=
    (congrArg (fun z : Nat => z-q) h.symm).trans (repairSubCancel p q)
  exact ⟨ratioByComponents _ _ ((labelErrorCount L a).trans ha) rfl,
    ratioByComponents _ _ ((labelErrorCount L b).trans hb) rfl⟩

/-- Finite binary error limitation for actual two-label laws. The
    errors refer to different true labels, and no signed rational
    subtraction or limiting assertion is used. -/
theorem binaryLawErrorBound {Y : Type v} [DecidableEq Y]
    (L Q : Law Y) (a b : Y) (hab : a ≠ b)
    (hl : covers [a,b] L.atoms) (hq : covers [a,b] Q.atoms) :
    RatioLE oneRatio
      (ratioAdd (ratioAdd (labelError L a) (labelError Q b))
        (totalVariation L Q)) := by
  let p := labelSuccess L a
  let q := labelSuccess L b
  let r := labelSuccess Q a
  let t := totalVariation L Q
  have hp : RatioLE p (ratioAdd r t) :=
    eventUpper L Q (fun z => decide (z = a))
  have h : RatioLE (ratioAdd q p) (ratioAdd q (ratioAdd r t)) :=
    ratioAddLE (ratioLeRefl q) hp
  have he : RatioEq (ratioAdd q p) oneRatio :=
    ratioEqTrans (ratioAddComm q p) (binarySuccessNormalization L a b hab hl)
  have heL := (binaryErrorIdentities L a b hab hl).1
  have heQ := (binaryErrorIdentities Q a b hab hq).2
  have hf : RatioEq (ratioAdd q (ratioAdd r t))
      (ratioAdd (ratioAdd (labelError L a) (labelError Q b)) t) :=
    ratioEqTrans (ratioEqSymm (ratioAddAssoc q r t))
      (ratioAddCongr (ratioAddCongr (ratioEqSymm heL) (ratioEqSymm heQ))
        (ratioEqRefl t))
  exact (ratioLeCongr he hf).mp h

theorem binaryRuleNormalization {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    (L : Law X) (a b : Y) (hab : a ≠ b)
    (R : FiniteRule X Y (binaryLabels a b hab)) :
    RatioEq (ratioAdd (labelSuccess (ruleOutput L R) a)
      (labelSuccess (ruleOutput L R) b)) oneRatio :=
  binarySuccessNormalization (ruleOutput L R) a b hab (ruleOutputCover L R)

/-- An impossibility inequality for a shared abstract finite row family.
    The input-law variation bounds the output-law variation. -/
theorem binaryRuleErrorBound {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    (L Q : Law X) (a b : Y) (hab : a ≠ b)
    (R : FiniteRule X Y (binaryLabels a b hab)) :
    RatioLE oneRatio
      (ratioAdd (ratioAdd (labelError (ruleOutput L R) a)
        (labelError (ruleOutput Q R) b)) (totalVariation L Q)) := by
  have h := binaryLawErrorBound (ruleOutput L R) (ruleOutput Q R) a b hab
    (ruleOutputCover L R) (ruleOutputCover Q R)
  exact ratioLeTrans h (ratioAddLE (ratioLeRefl _) (channelVariationBound L Q R.row))

theorem binaryRuleErrorCrossBound {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    (L Q : Law X) (a b : Y) (hab : a ≠ b)
    (R : FiniteRule X Y (binaryLabels a b hab)) :
    let t := ratioAdd (ratioAdd (labelError (ruleOutput L R) a)
      (labelError (ruleOutput Q R) b)) (totalVariation L Q)
    t.den ≤ t.num := by
  let t := ratioAdd (ratioAdd (labelError (ruleOutput L R) a)
    (labelError (ruleOutput Q R) b)) (totalVariation L Q)
  change t.den ≤ t.num
  calc
    _ = 1*t.den := (Nat.one_mul _).symm
    _ ≤ t.num*1 := binaryRuleErrorBound L Q a b hab R
    _ = _ := Nat.mul_one _

end FFBBP.BinaryDecisionBounds
