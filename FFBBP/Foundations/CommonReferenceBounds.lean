import FFBBP.Foundations.BinaryDecisionBounds

namespace FFBBP.CommonReferenceBounds

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open FiniteChannels
open FiniteDecisionLaws
open ConditionalMoments (ratioByComponents)

universe u v

/-- D05: finite averaging uses actual counts and a represented label. -/
theorem sumOnConstant {Y : Type v} (ks : List Y) (c : Nat) :
    sumOn ks (fun _ => c) = ks.length * c := by
  induction ks with
  | nil => exact (Nat.zero_mul c).symm
  | cons y ys ih =>
    change c + sumOn ys (fun _ => c) = (ys.length+1)*c
    exact (congrArg (fun z : Nat => c+z) ih).trans
      ((Nat.add_comm c (ys.length*c)).trans (Nat.succ_mul ys.length c).symm)

theorem minimumCountOnCons {Y : Type v} (f : Y → Nat) (y : Y) (ys : List Y) :
    ∃ z, occurs z (y::ys) ∧ ∀ w, occurs w (y::ys) → f z ≤ f w := by
  induction ys generalizing y with
  | nil =>
    refine ⟨y,Or.inl rfl,?_⟩
    intro w hw
    cases hw with
    | inl he =>
      subst w
      exact Nat.le_refl _
    | inr hf => exact False.elim hf
  | cons z zs ih =>
    obtain ⟨m,hm,hmin⟩ := ih z
    cases Nat.le_total (f y) (f m) with
    | inl h =>
      refine ⟨y,Or.inl rfl,?_⟩
      intro w hw
      cases hw with
      | inl he =>
        subst w
        exact Nat.le_refl _
      | inr ht => exact Nat.le_trans h (hmin w ht)
    | inr h =>
      refine ⟨m,Or.inr hm,?_⟩
      intro w hw
      cases hw with
      | inl he =>
        subst w
        exact h
      | inr ht => exact hmin w ht

theorem finiteCountAtMostMean {Y : Type v} (ks : List Y)
    (hp : 0 < ks.length) (f : Y → Nat) :
    ∃ y, occurs y ks ∧ ks.length * f y ≤ sumOn ks f := by
  cases ks with
  | nil => exact False.elim (Nat.not_lt_zero 0 hp)
  | cons y ys =>
    obtain ⟨z,hz,hmin⟩ := minimumCountOnCons f y ys
    have h := sumOnLe (y::ys) (fun _ => f z) f hmin
    refine ⟨z,hz,?_⟩
    exact Eq.mp (congrArg (fun n : Nat => n ≤ sumOn (y::ys) f)
      (sumOnConstant (y::ys) (f z))) h

def uniformSuccess {Y : Type v} (S : LabelSpace Y) : Ratio :=
  ⟨1,S.keys.length,S.positiveLength⟩

def uniformError {Y : Type v} (S : LabelSpace Y) : Ratio :=
  ⟨S.keys.length-1,S.keys.length,S.positiveLength⟩

theorem uniformComplement {Y : Type v} (S : LabelSpace Y) :
    RatioEq (ratioAdd (uniformSuccess S) (uniformError S)) oneRatio := by
  let k := S.keys.length
  have hk : 1 + (k-1) = k := repairAddSubOfLe S.positiveLength
  have h : RatioEq (ratioAdd (uniformSuccess S) (uniformError S))
      (⟨1+(k-1),k,S.positiveLength⟩ : Ratio) :=
    ratioAddCommon 1 (k-1) k S.positiveLength
  have he : RatioEq (⟨1+(k-1),k,S.positiveLength⟩ : Ratio)
      (⟨k,k,S.positiveLength⟩ : Ratio) :=
    ratioByComponents
      ⟨1+(k-1),k,S.positiveLength⟩ ⟨k,k,S.positiveLength⟩ hk rfl
  exact ratioEqTrans h (ratioEqTrans he (labelMassUnit S.positiveLength))

theorem referenceSuccessAtMostMean {Y : Type v} [DecidableEq Y]
    (L : Law Y) (S : LabelSpace Y) (hc : covers S.keys L.atoms) :
    ∃ y, occurs y S.keys ∧ RatioLE (labelSuccess L y) (uniformSuccess S) := by
  obtain ⟨y,hy,hsmall⟩ :=
    finiteCountAtMostMean S.keys S.positiveLength (atomCount L.atoms)
  have hn := labelCountNormalization L S.keys S.keysDistinct hc
  refine ⟨y,hy,?_⟩
  change atomCount L.atoms y * S.keys.length ≤ 1 * totalMass L.atoms
  calc
    _ = S.keys.length * atomCount L.atoms y := Nat.mul_comm _ _
    _ ≤ sumOn S.keys (atomCount L.atoms) := hsmall
    _ = totalMass L.atoms := hn
    _ = _ := (Nat.one_mul _).symm

theorem ruleReferenceSuccessAtMostMean {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (L : Law X) (R : FiniteRule X Y S) :
    ∃ y, occurs y S.keys ∧
      RatioLE (labelSuccess (ruleOutput L R) y) (uniformSuccess S) :=
  referenceSuccessAtMostMean (ruleOutput L R) S (ruleOutputCover L R)

/-- An additive form of the finite common-reference limitation. The
    radius is a nonnegative rational upper bound, not a limit. -/
theorem commonReferenceAdditiveBound {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (P0 : Law X) (P : Y → Law X)
    (R : FiniteRule X Y S) (eps : Ratio)
    (hr : ∀ y, occurs y S.keys → RatioLE (totalVariation (P y) P0) eps) :
    ∃ y, occurs y S.keys ∧
      RatioLE oneRatio
        (ratioAdd (ratioAdd (labelError (ruleOutput (P y) R) y)
          (uniformSuccess S)) eps) := by
  obtain ⟨y,hy,hm⟩ := ruleReferenceSuccessAtMostMean P0 R
  let U := ruleOutput (P y) R
  let e := labelError U y
  let s := labelSuccess U y
  let a := uniformSuccess S
  have hs : RatioLE s (ratioAdd a eps) :=
    ratioLeTrans (ruleSuccessPerturbation (P y) P0 R y).1
      (ratioAddLE hm (hr y hy))
  have hsum : RatioLE (ratioAdd e s) (ratioAdd e (ratioAdd a eps)) :=
    ratioAddLE (ratioLeRefl e) hs
  have he : RatioEq (ratioAdd e s) oneRatio :=
    ratioEqTrans (ratioAddComm e s) (labelSuccessError U y)
  exact ⟨y,hy,(ratioLeCongr he (ratioEqSymm (ratioAddAssoc e a eps))).mp hsum⟩

/-- Equivalent error lower bound without signed or truncated rational
    subtraction: (k-1)/k <= error + radius. -/
theorem commonReferenceErrorBound {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (P0 : Law X) (P : Y → Law X)
    (R : FiniteRule X Y S) (eps : Ratio)
    (hr : ∀ y, occurs y S.keys → RatioLE (totalVariation (P y) P0) eps) :
    ∃ y, occurs y S.keys ∧
      RatioLE (uniformError S) (ratioAdd (labelError (ruleOutput (P y) R) y) eps) := by
  obtain ⟨y,hy,h⟩ := commonReferenceAdditiveBound P0 P R eps hr
  let e := labelError (ruleOutput (P y) R) y
  let a := uniformSuccess S
  let b := uniformError S
  have he : RatioEq (ratioAdd (ratioAdd e a) eps) (ratioAdd a (ratioAdd e eps)) :=
    ratioEqTrans (ratioAddCongr (ratioAddComm e a) (ratioEqRefl eps))
      (ratioAddAssoc a e eps)
  have h' : RatioLE (ratioAdd a b) (ratioAdd a (ratioAdd e eps)) :=
    (ratioLeCongr (uniformComplement S) (ratioEqSymm he)).mpr h
  exact ⟨y,hy,ratioAddCancelLeft a b (ratioAdd e eps) h'⟩

theorem addZeroRightEq (r : Ratio) : RatioEq (ratioAdd r zeroRatio) r :=
  ratioByComponents (ratioAdd r zeroRatio) r
    ((repairAddCongr (Nat.mul_one r.num) (Nat.mul_zero r.den)).trans
      (Nat.add_zero r.num)) (Nat.mul_one r.den)

theorem commonReferenceZeroRadius {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (P0 : Law X) (P : Y → Law X)
    (R : FiniteRule X Y S)
    (hr : ∀ y, occurs y S.keys → RatioLE (totalVariation (P y) P0) zeroRatio) :
    ∃ y, occurs y S.keys ∧
      RatioLE (uniformError S) (labelError (ruleOutput (P y) R) y) := by
  obtain ⟨y,hy,h⟩ := commonReferenceErrorBound P0 P R zeroRatio hr
  exact ⟨y,hy,(ratioLeCongr (ratioEqRefl _) (addZeroRightEq _)).mp h⟩

/-- D06: actual unit-weight finite law, not an asserted score vector. -/
def unitAtoms {Y : Type v} : List Y → List (Y × Nat)
  | [] => []
  | y :: ys => (y,1) :: unitAtoms ys

theorem unitAtomsMass {Y : Type v} (ks : List Y) :
    totalMass (unitAtoms ks) = ks.length := by
  induction ks with
  | nil => rfl
  | cons y ys ih =>
    change 1 + totalMass (unitAtoms ys) = ys.length+1
    exact (congrArg (fun z : Nat => 1+z) ih).trans (Nat.add_comm 1 ys.length)

theorem unitAtomsOccurrence {Y : Type v} (ks : List Y) (y : Y) :
    inputOccurs y (unitAtoms ks) ↔ occurs y ks := by
  induction ks with
  | nil => exact ⟨fun h => h,fun h => h⟩
  | cons z zs ih =>
    constructor
    · intro h
      cases h with
      | inl he => exact Or.inl he
      | inr ht => exact Or.inr (ih.mp ht)
    · intro h
      cases h with
      | inl he => exact Or.inl he
      | inr ht => exact Or.inr (ih.mpr ht)

theorem unitAtomsCover {Y : Type v} (ks : List Y) :
    covers ks (unitAtoms ks) :=
  fun y hy => (unitAtomsOccurrence ks y).mp hy

theorem unitAtomsOutsideZero {Y : Type v} [DecidableEq Y]
    (ks : List Y) (y : Y) (hy : ¬ occurs y ks) :
    atomCount (unitAtoms ks) y = 0 :=
  absentAtomCount y _ (fun h => hy ((unitAtomsOccurrence ks y).mp h))

theorem unitAtomsPresentCount {Y : Type v} [DecidableEq Y]
    (ks : List Y) (y : Y) (hd : distinct ks) (hy : occurs y ks) :
    atomCount (unitAtoms ks) y = 1 := by
  induction ks with
  | nil => exact False.elim hy
  | cons z zs ih =>
    cases hy with
    | inl he =>
      subst y
      have hh : selected (decide (z=z)) 1 = 1 :=
        congrArg (fun b : Bool => selected b 1) (decide_eq_true rfl)
      have ht := unitAtomsOutsideZero zs z hd.1
      change selected (decide (z=z)) 1 + atomCount (unitAtoms zs) z = 1
      exact (repairAddCongr hh ht).trans (Nat.add_zero 1)
    | inr ht =>
      have hn : z ≠ y := by
        intro he
        have hzo : occurs z zs :=
          Eq.mp (congrArg (fun w : Y => occurs w zs) he.symm) ht
        exact hd.1 hzo
      have hh : selected (decide (z=y)) 1 = 0 :=
        congrArg (fun b : Bool => selected b 1) (decide_eq_false hn)
      change selected (decide (z=y)) 1 + atomCount (unitAtoms zs) y = 1
      exact (repairAddCongr hh (ih hd.2 ht)).trans (Nat.zero_add 1)

def uniformLaw {Y : Type v} (S : LabelSpace Y) : Law Y :=
  ⟨unitAtoms S.keys,Eq.mp
    (congrArg (fun n : Nat => 0 < n) (unitAtomsMass S.keys).symm)
    S.positiveLength⟩

theorem uniformLawMass {Y : Type v} (S : LabelSpace Y) :
    totalMass (uniformLaw S).atoms = S.keys.length :=
  unitAtomsMass S.keys

theorem uniformLawCover {Y : Type v} (S : LabelSpace Y) :
    covers S.keys (uniformLaw S).atoms :=
  unitAtomsCover S.keys

theorem uniformLawSuccess {Y : Type v} [DecidableEq Y]
    (S : LabelSpace Y) (y : Y) (hy : occurs y S.keys) :
    RatioEq (labelSuccess (uniformLaw S) y) (uniformSuccess S) :=
  ratioByComponents (labelSuccess (uniformLaw S) y) (uniformSuccess S)
    (unitAtomsPresentCount S.keys y S.keysDistinct hy) (uniformLawMass S)

theorem uniformLawError {Y : Type v} [DecidableEq Y]
    (S : LabelSpace Y) (y : Y) (hy : occurs y S.keys) :
    RatioEq (labelError (uniformLaw S) y) (uniformError S) := by
  have hn : (labelError (uniformLaw S) y).num = S.keys.length-1 :=
    (labelErrorCount (uniformLaw S) y).trans
      ((congrArg (fun a : Nat => totalMass (uniformLaw S).atoms-a)
        (unitAtomsPresentCount S.keys y S.keysDistinct hy)).trans
        (congrArg (fun m : Nat => m-1) (uniformLawMass S)))
  exact ratioByComponents (labelError (uniformLaw S) y) (uniformError S)
    hn (uniformLawMass S)

theorem uniformLawNormalization {Y : Type v} [DecidableEq Y] (S : LabelSpace Y) :
    RatioEq (labelProbabilitySum (uniformLaw S) S.keys) oneRatio :=
  labelProbabilityNormalization (uniformLaw S) S.keys S.keysDistinct (uniformLawCover S)

/-- The constant finite family composes to the same law. This identity
    is proved from the actual common-mass construction. -/
theorem constantCommonMassAgreement {X : Type u} {Y : Type v}
    (L : Law X) (Q : Law Y) :
    LawAgree (commonMassLaw L (fun _ => Q) (totalMass Q.atoms) Q.positive
      (fun _ _ => rfl)) Q := by
  intro E
  let c := eventCount Q.atoms E
  let m := totalMass L.atoms
  let d := totalMass Q.atoms
  let A := scaledExpectation L (fun _ => c) d Q.positive
  let B := scaleRatio (probability Q E) m L.positive
  have he : RatioEq A B :=
    ratioByComponents A B
      ((weightedSumConst L.atoms c).trans (Nat.mul_comm m c))
      (Nat.mul_comm m d)
  have hs : RatioEq
      (probability (commonMassLaw L (fun _ => Q) d Q.positive (fun _ _ => rfl)) E) A :=
    commonMassEvent L (fun _ => Q) d Q.positive (fun _ _ => rfl) E
  exact ratioEqTrans hs (ratioEqTrans he (ratioScaleEq (probability Q E) m L.positive))

theorem constantChannelAgreement {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (Q : Law Y) :
    LawAgree (channelLaw L (fun _ => Q)) Q := by
  let K : X → Law Y := fun _ => Q
  let ks := support L.atoms
  have he : LawAgree (channelLaw L K)
      (commonMassLaw L K (totalMass Q.atoms) Q.positive (fun _ _ => rfl)) :=
    commonMassAgreement L (scaledRow K ks) K (channelScale K ks) (totalMass Q.atoms)
      (channelScalePositive K ks) Q.positive
      (coveringRowMass L K ks (ownSupportCovers L)) (fun _ _ => rfl)
      (fun x _ => scaledRowAgreement K ks x)
  exact lawAgreeTrans he (constantCommonMassAgreement L Q)

/-- A constant uniform law is a mathematical equality witness. -/
def uniformRule (X : Type u) {Y : Type v} (S : LabelSpace Y) :
    FiniteRule X Y S :=
  ⟨fun _ => uniformLaw S,fun _ => uniformLawCover S⟩

theorem uniformRuleAgreement {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (S : LabelSpace Y) :
    LawAgree (ruleOutput L (uniformRule X S)) (uniformLaw S) :=
  constantChannelAgreement L (uniformLaw S)

theorem uniformRuleSuccess {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    (L : Law X) (S : LabelSpace Y) (y : Y) (hy : occurs y S.keys) :
    RatioEq (labelSuccess (ruleOutput L (uniformRule X S)) y) (uniformSuccess S) :=
  ratioEqTrans (uniformRuleAgreement L S (fun z => decide (z=y)))
    (uniformLawSuccess S y hy)

theorem uniformRuleError {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    (L : Law X) (S : LabelSpace Y) (y : Y) (hy : occurs y S.keys) :
    RatioEq (labelError (ruleOutput L (uniformRule X S)) y) (uniformError S) :=
  ratioEqTrans (uniformRuleAgreement L S (fun z => !(decide (z=y))))
    (uniformLawError S y hy)

theorem uniformRuleZeroRadiusEquality {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    (L : Law X) (S : LabelSpace Y) (y : Y) (hy : occurs y S.keys) :
    RatioEq (ratioAdd (labelError (ruleOutput L (uniformRule X S)) y) (uniformSuccess S))
      oneRatio :=
  ratioEqTrans
    (ratioAddCongr (uniformRuleError L S y hy) (ratioEqRefl (uniformSuccess S)))
    (ratioEqTrans (ratioAddComm (uniformError S) (uniformSuccess S)) (uniformComplement S))

theorem singletonUniformError {Y : Type v} (S : LabelSpace Y)
    (h : S.keys.length = 1) : RatioEq (uniformError S) zeroRatio := by
  change (S.keys.length-1)*1 = 0*S.keys.length
  exact (Nat.mul_one _).trans
    ((congrArg (fun n : Nat => n-1) h).trans (Nat.zero_mul _).symm)

end FFBBP.CommonReferenceBounds
