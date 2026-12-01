import FFBBP.Foundations.ScoreCountArithmetic

namespace FFBBP.ScoreCountCorrespondence

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open FiniteDecisionLaws
open CommonReferenceBounds
open ScoreCountArithmetic
open ConditionalMoments (ratioByComponents)

universe u v

/-- Abstract finite probability data for a historical count inequality.
    Every represented law is positive and covered by the label list. -/
structure ScoreTable (Y : Type v) where
  space : LabelSpace Y
  reference : Law Y
  family : Y → Law Y
  radius : Ratio
  referenceCover : covers space.keys reference.atoms
  familyCover : ∀ y, occurs y space.keys → covers space.keys (family y).atoms

def tableDen {Y : Type v} (T : ScoreTable Y) : Nat :=
  commonDenominator T.reference T.family T.space.keys T.radius

theorem tableDenPositive {Y : Type v} (T : ScoreTable Y) : 0 < tableDen T :=
  commonDenominatorPositive T.reference T.family T.space.keys T.radius

def referenceCount {Y : Type v} [DecidableEq Y] (T : ScoreTable Y) (y : Y) : Nat :=
  atomCount T.reference.atoms y * referenceFactor T.family T.space.keys T.radius

def alternativeCount {Y : Type v} [DecidableEq Y] (T : ScoreTable Y) (y : Y) : Nat :=
  atomCount (T.family y).atoms y *
    familyFactor T.reference T.family T.space.keys T.radius y

def radiusCount {Y : Type v} (T : ScoreTable Y) : Nat :=
  T.radius.num * radiusFactor T.reference T.family T.space.keys

theorem referenceCountRatio {Y : Type v} [DecidableEq Y]
    (T : ScoreTable Y) (y : Y) :
    RatioEq ⟨referenceCount T y,tableDen T,tableDenPositive T⟩
      (labelSuccess T.reference y) :=
  commonDenominatorRatio (labelSuccess T.reference y)
    (referenceFactor T.family T.space.keys T.radius) (tableDen T)
    (referenceFactorPositive T.family T.space.keys T.radius) (tableDenPositive T)
    (referenceFactorIdentity T.reference T.family T.space.keys T.radius)

theorem alternativeCountRatio {Y : Type v} [DecidableEq Y]
    (T : ScoreTable Y) (y : Y) (hy : occurs y T.space.keys) :
    RatioEq ⟨alternativeCount T y,tableDen T,tableDenPositive T⟩
      (labelSuccess (T.family y) y) :=
  commonDenominatorRatio (labelSuccess (T.family y) y)
    (familyFactor T.reference T.family T.space.keys T.radius y) (tableDen T)
    (familyFactorPositive T.reference T.family T.space.keys T.radius y)
    (tableDenPositive T)
    (familyFactorIdentity T.reference T.family T.space.keys T.radius y hy)

theorem radiusCountRatio {Y : Type v} (T : ScoreTable Y) :
    RatioEq ⟨radiusCount T,tableDen T,tableDenPositive T⟩ T.radius :=
  commonDenominatorRatio T.radius
    (radiusFactor T.reference T.family T.space.keys) (tableDen T)
    (radiusFactorPositive T.reference T.family T.space.keys) (tableDenPositive T)
    (radiusFactorIdentity T.reference T.family T.space.keys T.radius)

theorem referenceCountSum {Y : Type v} [DecidableEq Y] (T : ScoreTable Y) :
    sumOn T.space.keys (referenceCount T) = tableDen T := by
  let k := referenceFactor T.family T.space.keys T.radius
  calc
    _ = sumOn T.space.keys (atomCount T.reference.atoms) * k :=
      sumOnMulRight T.space.keys (atomCount T.reference.atoms) k
    _ = totalMass T.reference.atoms * k :=
      congrArg (fun z : Nat => z*k)
        (labelCountNormalization T.reference T.space.keys T.space.keysDistinct
          T.referenceCover)
    _ = _ := referenceFactorIdentity T.reference T.family T.space.keys T.radius

theorem alternativeCountBound {Y : Type v} [DecidableEq Y]
    (T : ScoreTable Y) (y : Y) (hy : occurs y T.space.keys) :
    alternativeCount T y ≤ tableDen T := by
  let k := familyFactor T.reference T.family T.space.keys T.radius y
  calc
    _ ≤ totalMass (T.family y).atoms*k :=
      repairMulLeRight (eventCountBounds (T.family y).atoms
        (fun z => decide (z=y))) k
    _ = _ := familyFactorIdentity T.reference T.family T.space.keys T.radius y hy

theorem referenceCountBound {Y : Type v} [DecidableEq Y]
    (T : ScoreTable Y) (y : Y) : referenceCount T y ≤ tableDen T := by
  let k := referenceFactor T.family T.space.keys T.radius
  calc
    _ ≤ totalMass T.reference.atoms*k :=
      repairMulLeRight (eventCountBounds T.reference.atoms (fun z => decide (z=y))) k
    _ = _ := referenceFactorIdentity T.reference T.family T.space.keys T.radius

theorem perturbationCount {Y : Type v} [DecidableEq Y] (T : ScoreTable Y)
    (y : Y) (hy : occurs y T.space.keys)
    (h : RatioLE (labelSuccess (T.family y) y)
      (ratioAdd (labelSuccess T.reference y) T.radius)) :
    alternativeCount T y ≤ referenceCount T y + radiusCount T := by
  have he := ratioLeCongr (alternativeCountRatio T y hy)
    (ratioAddCongr (referenceCountRatio T y) (radiusCountRatio T))
  exact (sameDenominatorAddLE (referenceCount T y) (alternativeCount T y)
    (radiusCount T) (tableDen T) (tableDenPositive T)).mp (he.mpr h)

def tableRows {Y : Type v} [DecidableEq Y] (T : ScoreTable Y) :
    List StatisticalLimits.ScoreRow :=
  scoreRows (referenceCount T) (alternativeCount T) T.space.keys

theorem tableRowsLength {Y : Type v} [DecidableEq Y] (T : ScoreTable Y) :
    (tableRows T).length = T.space.keys.length :=
  scoreRowsLength (referenceCount T) (alternativeCount T) T.space.keys

theorem tableRowsNormalization {Y : Type v} [DecidableEq Y] (T : ScoreTable Y) :
    StatisticalLimits.commonScoreSum (tableRows T) = tableDen T :=
  (scoreRowsSum (referenceCount T) (alternativeCount T) T.space.keys).trans
    (referenceCountSum T)

theorem tableRowsPremises {Y : Type v} [DecidableEq Y] (T : ScoreTable Y)
    (h : ∀ y, occurs y T.space.keys →
      RatioLE (labelSuccess (T.family y) y)
        (ratioAdd (labelSuccess T.reference y) T.radius)) :
    ∀ p, StatisticalLimits.occurs p (tableRows T) →
      p.2 ≤ p.1 + radiusCount T ∧ p.2 ≤ tableDen T := by
  intro p hp
  obtain ⟨y,hy,he⟩ :=
    (scoreRowsOccurrence (referenceCount T) (alternativeCount T) T.space.keys p).mp hp
  rw [he]
  exact ⟨perturbationCount T y hy (h y hy),alternativeCountBound T y hy⟩

/-- This invokes the original arbitrary-k count theorem, with the
    nonempty-list case derived from the positive list length. -/
theorem historicalRowsBound (rows : List StatisticalLimits.ScoreRow)
    (D e : Nat) (hD : 0 < D) (hk : 0 < rows.length)
    (hs : StatisticalLimits.commonScoreSum rows = D)
    (hp : ∀ p, StatisticalLimits.occurs p rows → p.2 ≤ p.1+e ∧ p.2 ≤ D) :
    ∃ p, StatisticalLimits.occurs p rows ∧ rows.length*p.2 ≤ D+rows.length*e ∧
      StatisticalLimits.errorBound rows.length D e p.2 := by
  cases rows with
  | nil => exact False.elim (Nat.not_lt_zero 0 hk)
  | cons p ps =>
    exact (StatisticalLimits.m12_commonLimitScoreBound p ps D e hD hs hp).2.2.2

theorem tableHistoricalWitness {Y : Type v} [DecidableEq Y] (T : ScoreTable Y)
    (h : ∀ y, occurs y T.space.keys →
      RatioLE (labelSuccess (T.family y) y)
        (ratioAdd (labelSuccess T.reference y) T.radius)) :
    ∃ y, occurs y T.space.keys ∧
      T.space.keys.length * alternativeCount T y ≤
        tableDen T + T.space.keys.length * radiusCount T ∧
      StatisticalLimits.errorBound T.space.keys.length (tableDen T) (radiusCount T)
        (alternativeCount T y) := by
  have hk : 0 < (tableRows T).length :=
    Eq.mp (congrArg (fun z : Nat => 0 < z) (tableRowsLength T).symm)
      T.space.positiveLength
  obtain ⟨p,hp,hs,herr⟩ := historicalRowsBound (tableRows T) (tableDen T)
    (radiusCount T) (tableDenPositive T) hk (tableRowsNormalization T)
    (tableRowsPremises T h)
  obtain ⟨y,hy,he⟩ :=
    (scoreRowsOccurrence (referenceCount T) (alternativeCount T) T.space.keys p).mp hp
  rw [tableRowsLength T,he] at hs herr
  exact ⟨y,hy,hs,herr⟩

theorem tableErrorAgreement {Y : Type v} [DecidableEq Y] (T : ScoreTable Y)
    (y : Y) (hy : occurs y T.space.keys) :
    RatioEq ⟨tableDen T-alternativeCount T y,tableDen T,tableDenPositive T⟩
      (labelError (T.family y) y) := by
  let L := T.family y
  let k := familyFactor T.reference T.family T.space.keys T.radius y
  let D := tableDen T
  have hD : totalMass L.atoms*k = D :=
    familyFactorIdentity T.reference T.family T.space.keys T.radius y hy
  have hn : (labelError L y).num*k = D-alternativeCount T y := by
    calc
      _ = (totalMass L.atoms-atomCount L.atoms y)*k :=
        congrArg (fun z : Nat => z*k) (labelErrorCount L y)
      _ = totalMass L.atoms*k-atomCount L.atoms y*k :=
        scaledComplement (atomCount L.atoms y) (totalMass L.atoms) k
          (eventCountBounds L.atoms (fun z => decide (z=y)))
      _ = _ := congrArg (fun z : Nat => z-alternativeCount T y) hD
  have hs : RatioEq ⟨(labelError L y).num*k,D,tableDenPositive T⟩
      (labelError L y) :=
    commonDenominatorRatio (labelError L y) k D
      (familyFactorPositive T.reference T.family T.space.keys T.radius y)
      (tableDenPositive T) hD
  exact ratioEqTrans
    (ratioByComponents
      ⟨D-alternativeCount T y,D,tableDenPositive T⟩
      ⟨(labelError L y).num*k,D,tableDenPositive T⟩ hn.symm rfl) hs

theorem tableErrorTransport {Y : Type v} [DecidableEq Y] (T : ScoreTable Y)
    (y : Y) (hy : occurs y T.space.keys)
    (h : StatisticalLimits.errorBound T.space.keys.length (tableDen T)
      (radiusCount T) (alternativeCount T y)) :
    RatioLE (uniformError T.space)
      (ratioAdd (labelError (T.family y) y) T.radius) := by
  have hc := (historicalErrorBoundRatio T.space.keys.length (tableDen T)
    (radiusCount T) (alternativeCount T y) T.space.positiveLength
    (tableDenPositive T)).mp h
  exact (ratioLeCongr (ratioEqRefl (uniformError T.space))
    (ratioAddCongr (tableErrorAgreement T y hy) (radiusCountRatio T))).mp hc

theorem tableHistoricalErrorBound {Y : Type v} [DecidableEq Y] (T : ScoreTable Y)
    (h : ∀ y, occurs y T.space.keys →
      RatioLE (labelSuccess (T.family y) y)
        (ratioAdd (labelSuccess T.reference y) T.radius)) :
    ∃ y, occurs y T.space.keys ∧
      RatioLE (uniformError T.space)
        (ratioAdd (labelError (T.family y) y) T.radius) := by
  obtain ⟨y,hy,_,he⟩ := tableHistoricalWitness T h
  exact ⟨y,hy,tableErrorTransport T y hy he⟩

/-- Specializations retain the historical statements and derive their
    premises from the same actual probability data. -/
theorem binaryReferenceSum {Y : Type v} [DecidableEq Y] (T : ScoreTable Y)
    (a b : Y) (hk : T.space.keys = [a,b]) :
    referenceCount T a + referenceCount T b = tableDen T := by
  have h := referenceCountSum T
  rw [hk] at h
  change referenceCount T a + (referenceCount T b+0) = tableDen T at h
  exact (congrArg (fun z : Nat => referenceCount T a+z)
    (Nat.add_zero _).symm).trans h

theorem threeReferenceSum {Y : Type v} [DecidableEq Y] (T : ScoreTable Y)
    (a b c : Y) (hk : T.space.keys = [a,b,c]) :
    referenceCount T a + referenceCount T b + referenceCount T c = tableDen T := by
  have h := referenceCountSum T
  rw [hk] at h
  change referenceCount T a + (referenceCount T b+(referenceCount T c+0)) =
    tableDen T at h
  exact (Nat.add_assoc _ _ _).trans
    ((congrArg (fun z : Nat => referenceCount T a+(referenceCount T b+z))
      (Nat.add_zero _).symm).trans h)

theorem binaryHistoricalCountBound {Y : Type v} [DecidableEq Y]
    (T : ScoreTable Y) (a b : Y) (hk : T.space.keys = [a,b])
    (h : ∀ y, occurs y T.space.keys →
      RatioLE (labelSuccess (T.family y) y)
        (ratioAdd (labelSuccess T.reference y) T.radius)) :
    StatisticalLimits.errorBound 2 (tableDen T) (radiusCount T) (alternativeCount T a) ∨
    StatisticalLimits.errorBound 2 (tableDen T) (radiusCount T) (alternativeCount T b) := by
  have ha : occurs a T.space.keys := by
    rw [hk]
    exact Or.inl rfl
  have hb : occurs b T.space.keys := by
    rw [hk]
    exact Or.inr (Or.inl rfl)
  exact (StatisticalLimits.m11_binaryCommonLimitBound
    (tableDen T) (radiusCount T) (referenceCount T a) (referenceCount T b)
    (alternativeCount T a) (alternativeCount T b) (tableDenPositive T)
    (binaryReferenceSum T a b hk) (perturbationCount T a ha (h a ha))
    (perturbationCount T b hb (h b hb)) (alternativeCountBound T a ha)
    (alternativeCountBound T b hb)).2.1

theorem threeHistoricalCountBound {Y : Type v} [DecidableEq Y]
    (T : ScoreTable Y) (a b c : Y) (hk : T.space.keys = [a,b,c])
    (center delta : Nat) (hc : 0 < center) (hd : 0 < delta) (hg : 2*delta ≤ center)
    (h : ∀ y, occurs y T.space.keys →
      RatioLE (labelSuccess (T.family y) y)
        (ratioAdd (labelSuccess T.reference y) T.radius)) :
    StatisticalLimits.errorBound 3 (tableDen T) (radiusCount T) (alternativeCount T a) ∨
    StatisticalLimits.errorBound 3 (tableDen T) (radiusCount T) (alternativeCount T b) ∨
    StatisticalLimits.errorBound 3 (tableDen T) (radiusCount T) (alternativeCount T c) := by
  have ha : occurs a T.space.keys := by
    rw [hk]
    exact Or.inl rfl
  have hb : occurs b T.space.keys := by
    rw [hk]
    exact Or.inr (Or.inl rfl)
  have hc' : occurs c T.space.keys := by
    rw [hk]
    exact Or.inr (Or.inr (Or.inl rfl))
  exact (StatisticalLimits.m12_threeLabelBound center delta (tableDen T) (radiusCount T)
    (referenceCount T a) (referenceCount T b) (referenceCount T c)
    (alternativeCount T a) (alternativeCount T b) (alternativeCount T c)
    hc hd hg (tableDenPositive T) (threeReferenceSum T a b c hk)
    (perturbationCount T a ha (h a ha)) (perturbationCount T b hb (h b hb))
    (perturbationCount T c hc' (h c hc')) (alternativeCountBound T a ha)
    (alternativeCountBound T b hb) (alternativeCountBound T c hc')).2.2.2.2.1

theorem tableErrorAtLength {Y : Type v} [DecidableEq Y] (T : ScoreTable Y)
    (y : Y) (hy : occurs y T.space.keys) (k : Nat) (hk : T.space.keys.length=k)
    (h : StatisticalLimits.errorBound k (tableDen T) (radiusCount T) (alternativeCount T y)) :
    RatioLE (uniformError T.space) (ratioAdd (labelError (T.family y) y) T.radius) :=
  tableErrorTransport T y hy
    (Eq.mp (congrArg (fun n : Nat =>
      StatisticalLimits.errorBound n (tableDen T) (radiusCount T) (alternativeCount T y))
      hk.symm) h)

theorem binaryHistoricalErrorBound {Y : Type v} [DecidableEq Y]
    (T : ScoreTable Y) (a b : Y) (hk : T.space.keys = [a,b])
    (h : ∀ y, occurs y T.space.keys →
      RatioLE (labelSuccess (T.family y) y)
        (ratioAdd (labelSuccess T.reference y) T.radius)) :
    RatioLE (uniformError T.space) (ratioAdd (labelError (T.family a) a) T.radius) ∨
    RatioLE (uniformError T.space) (ratioAdd (labelError (T.family b) b) T.radius) := by
  have hl : T.space.keys.length=2 := congrArg List.length hk
  have ha : occurs a T.space.keys := by
    rw [hk]
    exact Or.inl rfl
  have hb : occurs b T.space.keys := by
    rw [hk]
    exact Or.inr (Or.inl rfl)
  cases binaryHistoricalCountBound T a b hk h with
  | inl he => exact Or.inl (tableErrorAtLength T a ha 2 hl he)
  | inr he => exact Or.inr (tableErrorAtLength T b hb 2 hl he)

theorem threeHistoricalErrorBound {Y : Type v} [DecidableEq Y]
    (T : ScoreTable Y) (a b c : Y) (hk : T.space.keys = [a,b,c])
    (center delta : Nat) (hc : 0 < center) (hd : 0 < delta) (hg : 2*delta ≤ center)
    (h : ∀ y, occurs y T.space.keys →
      RatioLE (labelSuccess (T.family y) y)
        (ratioAdd (labelSuccess T.reference y) T.radius)) :
    RatioLE (uniformError T.space) (ratioAdd (labelError (T.family a) a) T.radius) ∨
    RatioLE (uniformError T.space) (ratioAdd (labelError (T.family b) b) T.radius) ∨
    RatioLE (uniformError T.space) (ratioAdd (labelError (T.family c) c) T.radius) := by
  have hl : T.space.keys.length=3 := congrArg List.length hk
  have ha : occurs a T.space.keys := by
    rw [hk]
    exact Or.inl rfl
  have hb : occurs b T.space.keys := by
    rw [hk]
    exact Or.inr (Or.inl rfl)
  have hc' : occurs c T.space.keys := by
    rw [hk]
    exact Or.inr (Or.inr (Or.inl rfl))
  cases threeHistoricalCountBound T a b c hk center delta hc hd hg h with
  | inl he => exact Or.inl (tableErrorAtLength T a ha 3 hl he)
  | inr he =>
    cases he with
    | inl hb' => exact Or.inr (Or.inl (tableErrorAtLength T b hb 3 hl hb'))
    | inr hc'' => exact Or.inr (Or.inr (tableErrorAtLength T c hc' 3 hl hc''))

/-- The actual finite-law construction supplies the abstract table. -/
def tableFromRule {X : Type u} {Y : Type v} [DecidableEq X]
    {S : LabelSpace Y} (P0 : Law X) (P : Y → Law X)
    (R : FiniteRule X Y S) (eps : Ratio) : ScoreTable Y :=
  ⟨S,ruleOutput P0 R,fun y => ruleOutput (P y) R,eps,
    ruleOutputCover P0 R,fun y _ => ruleOutputCover (P y) R⟩

theorem tableFromRulePerturbation {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (P0 : Law X) (P : Y → Law X)
    (R : FiniteRule X Y S) (eps : Ratio)
    (hr : ∀ y, occurs y S.keys → RatioLE (totalVariation (P y) P0) eps) :
    ∀ y, occurs y S.keys →
      RatioLE (labelSuccess ((tableFromRule P0 P R eps).family y) y)
        (ratioAdd (labelSuccess (tableFromRule P0 P R eps).reference y) eps) := by
  intro y hy
  exact ratioLeTrans (ruleSuccessPerturbation (P y) P0 R y).1
    (ratioAddLE (ratioLeRefl _) (hr y hy))

/-- The historical finite count theorem now has actual finite-law
    premises, rather than a stipulated normalized score vector. -/
theorem ruleHistoricalErrorBound {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y]
    {S : LabelSpace Y} (P0 : Law X) (P : Y → Law X)
    (R : FiniteRule X Y S) (eps : Ratio)
    (hr : ∀ y, occurs y S.keys → RatioLE (totalVariation (P y) P0) eps) :
    ∃ y, occurs y S.keys ∧
      RatioLE (uniformError S) (ratioAdd (labelError (ruleOutput (P y) R) y) eps) :=
  tableHistoricalErrorBound (tableFromRule P0 P R eps)
    (tableFromRulePerturbation P0 P R eps hr)

end FFBBP.ScoreCountCorrespondence
