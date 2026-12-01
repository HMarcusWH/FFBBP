import FFBBP.Foundations.ScoreCountCorrespondence

namespace FFBBP.FiniteDecisionExamples

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open BernoulliVariation
open WordVariation
open FiniteDecisionLaws
open BinaryDecisionBounds
open CommonReferenceBounds
open ScoreCountCorrespondence

universe u

/-- The stipulated textbook rational grid: t = delta/(2*center),
    with 0 < t <= 1/4. This is not a real-valued limit. -/
structure CoinGrid where
  center : Nat
  delta : Nat
  centerPositive : 0 < center
  deltaPositive : 0 < delta
  quarterRestriction : 2*delta ≤ center

theorem gridDeltaLe (g : CoinGrid) : g.delta ≤ g.center := by
  calc
    _ ≤ g.delta+g.delta := Nat.le_add_right _ _
    _ = 2*g.delta := (Nat.two_mul _).symm
    _ ≤ _ := g.quarterRestriction

def gridBias (g : CoinGrid) : Ratio :=
  ⟨g.delta,g.center+g.center,gridDenPositive g.center g.centerPositive⟩

def gridOppositeBias (g : CoinGrid) : Ratio :=
  ⟨g.delta+g.delta,g.center+g.center,gridDenPositive g.center g.centerPositive⟩

theorem gridBiasPositive (g : CoinGrid) : 0 < (gridBias g).num :=
  g.deltaPositive

theorem gridBiasUpper (g : CoinGrid) :
    RatioLE (gridBias g) ⟨1,4,Nat.zero_lt_succ 3⟩ := by
  change g.delta*4 ≤ 1*(g.center+g.center)
  calc
    _ = 4*g.delta := Nat.mul_comm _ _
    _ = 2*(2*g.delta) := repairMulAssoc 2 2 g.delta
    _ ≤ 2*g.center := repairMulLeLeft g.quarterRestriction 2
    _ = g.center+g.center := Nat.two_mul _
    _ = _ := (Nat.one_mul _).symm

theorem gridBiasEndpoint (g : CoinGrid) (h : 2*g.delta = g.center) :
    RatioEq (gridBias g) ⟨1,4,Nat.zero_lt_succ 3⟩ := by
  change g.delta*4 = 1*(g.center+g.center)
  calc
    _ = 4*g.delta := Nat.mul_comm _ _
    _ = 2*(2*g.delta) := repairMulAssoc 2 2 g.delta
    _ = 2*g.center := congrArg (fun z : Nat => 2*z) h
    _ = g.center+g.center := Nat.two_mul _
    _ = _ := (Nat.one_mul _).symm

/-- Use the previously accepted normalized Bernoulli laws verbatim. -/
def plusLaw (g : CoinGrid) : Law Nat :=
  gridPlus g.center g.delta g.centerPositive (gridDeltaLe g)

def minusLaw (g : CoinGrid) : Law Nat :=
  gridMinus g.center g.delta g.centerPositive (gridDeltaLe g)

def fairLaw (g : CoinGrid) : Law Nat :=
  gridFair g.center g.centerPositive

theorem plusMass (g : CoinGrid) :
    totalMass (plusLaw g).atoms = g.center+g.center := by
  change (g.center-g.delta)+(g.center+g.delta) = g.center+g.center
  exact gridMassMinus g.center g.delta (gridDeltaLe g)

theorem minusMass (g : CoinGrid) :
    totalMass (minusLaw g).atoms = g.center+g.center := by
  change (g.center+g.delta)+(g.center-g.delta) = g.center+g.center
  exact gridMassPlus g.center g.delta (gridDeltaLe g)

theorem fairMass (g : CoinGrid) :
    totalMass (fairLaw g).atoms = g.center+g.center :=
  rfl

theorem plusMinusDistance (g : CoinGrid) :
    RatioEq (totalVariation (plusLaw g) (minusLaw g)) (gridOppositeBias g) :=
  gridOppositeDistance g.center g.delta g.centerPositive (gridDeltaLe g)

theorem plusFairDistance (g : CoinGrid) :
    RatioEq (totalVariation (plusLaw g) (fairLaw g)) (gridBias g) :=
  gridPlusFairDistance g.center g.delta g.centerPositive (gridDeltaLe g)

theorem minusFairDistance (g : CoinGrid) :
    RatioEq (totalVariation (minusLaw g) (fairLaw g)) (gridBias g) :=
  gridMinusFairDistance g.center g.delta g.centerPositive (gridDeltaLe g)

theorem positiveRatioNotZero (r : Ratio) (hp : 0 < r.num) :
    ¬ RatioEq r zeroRatio := by
  intro h
  change r.num*1 = 0*r.den at h
  have hz : r.num = 0 := (Nat.mul_one _).symm.trans (h.trans (Nat.zero_mul _))
  exact Nat.not_lt_zero 0 (Eq.mp (congrArg (fun z : Nat => 0 < z) hz) hp)

theorem nonzeroDistanceNotAgree {X : Type u} [DecidableEq X]
    (L Q : Law X) (r : Ratio) (hp : 0 < r.num)
    (h : RatioEq (totalVariation L Q) r) : ¬ LawAgree L Q := by
  intro he
  exact positiveRatioNotZero r hp
    (ratioEqTrans (ratioEqSymm h) (variationZeroOfAgreement L Q he))

/-- The three one-draw probability laws are distinct on the admitted
    positive rational grid. No general population limit is asserted. -/
theorem gridLawsDistinct (g : CoinGrid) :
    (¬ LawAgree (plusLaw g) (minusLaw g)) ∧
    (¬ LawAgree (plusLaw g) (fairLaw g)) ∧
    (¬ LawAgree (minusLaw g) (fairLaw g)) := by
  have hp : 0 < (gridOppositeBias g).num :=
    Nat.lt_of_lt_of_le g.deltaPositive (Nat.le_add_right _ _)
  exact ⟨nonzeroDistanceNotAgree (plusLaw g) (minusLaw g) (gridOppositeBias g)
      hp (plusMinusDistance g),
    nonzeroDistanceNotAgree (plusLaw g) (fairLaw g) (gridBias g)
      (gridBiasPositive g) (plusFairDistance g),
    nonzeroDistanceNotAgree (minusLaw g) (fairLaw g) (gridBias g)
      (gridBiasPositive g) (minusFairDistance g)⟩

/-- E07: actual finite independent words, including length zero. -/
def plusWord (g : CoinGrid) (n : Nat) : Law (List Nat) :=
  iidWordLaw (plusLaw g) n

def minusWord (g : CoinGrid) (n : Nat) : Law (List Nat) :=
  iidWordLaw (minusLaw g) n

def fairWord (g : CoinGrid) (n : Nat) : Law (List Nat) :=
  iidWordLaw (fairLaw g) n

theorem plusWordMass (g : CoinGrid) (n : Nat) :
    totalMass (plusWord g n).atoms = (g.center+g.center)^n :=
  (iidWordMassPower (plusLaw g) n).trans
    (congrArg (fun z : Nat => z^n) (plusMass g))

theorem minusWordMass (g : CoinGrid) (n : Nat) :
    totalMass (minusWord g n).atoms = (g.center+g.center)^n :=
  (iidWordMassPower (minusLaw g) n).trans
    (congrArg (fun z : Nat => z^n) (minusMass g))

theorem fairWordMass (g : CoinGrid) (n : Nat) :
    totalMass (fairWord g n).atoms = (g.center+g.center)^n :=
  (iidWordMassPower (fairLaw g) n).trans
    (congrArg (fun z : Nat => z^n) (fairMass g))

def referenceRadius (g : CoinGrid) (n : Nat) : Ratio :=
  ratioTimes n (gridBias g)

def oppositeRadius (g : CoinGrid) (n : Nat) : Ratio :=
  ratioTimes n (gridOppositeBias g)

theorem plusMinusWordBound (g : CoinGrid) (n : Nat) :
    RatioLE (totalVariation (plusWord g n) (minusWord g n)) (oppositeRadius g n) :=
  (ratioLeCongr (ratioEqRefl (totalVariation (plusWord g n) (minusWord g n)))
    (ratioTimesCongr n (totalVariation (plusLaw g) (minusLaw g))
      (gridOppositeBias g) (plusMinusDistance g))).mp
      (iidWordVariationBound (plusLaw g) (minusLaw g) n)

theorem plusFairWordBound (g : CoinGrid) (n : Nat) :
    RatioLE (totalVariation (plusWord g n) (fairWord g n)) (referenceRadius g n) :=
  (ratioLeCongr (ratioEqRefl (totalVariation (plusWord g n) (fairWord g n)))
    (ratioTimesCongr n (totalVariation (plusLaw g) (fairLaw g))
      (gridBias g) (plusFairDistance g))).mp
      (iidWordVariationBound (plusLaw g) (fairLaw g) n)

theorem minusFairWordBound (g : CoinGrid) (n : Nat) :
    RatioLE (totalVariation (minusWord g n) (fairWord g n)) (referenceRadius g n) :=
  (ratioLeCongr (ratioEqRefl (totalVariation (minusWord g n) (fairWord g n)))
    (ratioTimesCongr n (totalVariation (minusLaw g) (fairLaw g))
      (gridBias g) (minusFairDistance g))).mp
      (iidWordVariationBound (minusLaw g) (fairLaw g) n)

theorem ratioNonnegative (r : Ratio) : RatioLE zeroRatio r := by
  change 0*r.den ≤ r.num*1
  rw [Nat.zero_mul]
  exact Nat.zero_le _

theorem fairWordRadiusBound (g : CoinGrid) (n : Nat) :
    RatioLE (totalVariation (fairWord g n) (fairWord g n)) (referenceRadius g n) :=
  (ratioLeCongr (variationReflexive (fairWord g n))
    (ratioEqRefl (referenceRadius g n))).mpr
      (ratioNonnegative (referenceRadius g n))

/-- Labels 0 and 1 stand for the two opposite textbook coin laws.
    The neutral example adds label 2, the fair law itself. -/
def binarySpace : LabelSpace Nat :=
  binaryLabels 0 1 (by decide)

theorem threeKeysDistinct : distinct ([0,1,2] : List Nat) := by
  have h01 : (0 : Nat) ≠ 1 := by decide
  have h02 : (0 : Nat) ≠ 2 := by decide
  have h12 : (1 : Nat) ≠ 2 := by decide
  refine ⟨?_,?_,(fun h => h),True.intro⟩
  · intro h
    rcases h with he | he | hf
    · exact h01 he
    · exact h02 he
    · exact hf
  · intro h
    rcases h with he | hf
    · exact h12 he
    · exact hf

def threeSpace : LabelSpace Nat :=
  ⟨[0,1,2],Nat.zero_lt_succ 2,threeKeysDistinct⟩

theorem binaryUniformErrorValue :
    RatioEq (uniformError binarySpace) ⟨1,2,Nat.zero_lt_succ 1⟩ :=
  rfl

theorem threeUniformErrorValue :
    RatioEq (uniformError threeSpace) ⟨2,3,Nat.zero_lt_succ 2⟩ :=
  rfl

def binaryFamily (g : CoinGrid) (n : Nat) : Nat → Law (List Nat)
  | 0 => plusWord g n
  | Nat.succ _ => minusWord g n

def threeFamily (g : CoinGrid) (n : Nat) : Nat → Law (List Nat)
  | 0 => plusWord g n
  | 1 => minusWord g n
  | Nat.succ (Nat.succ _) => fairWord g n

theorem neutralWordIdentity (g : CoinGrid) (n : Nat) :
    LawAgree (threeFamily g n 2) (fairWord g n) :=
  lawAgreeRefl (fairWord g n)

theorem binaryFamilyRadius (g : CoinGrid) (n : Nat) (y : Nat)
    (_hy : occurs y binarySpace.keys) :
    RatioLE (totalVariation (binaryFamily g n y) (fairWord g n))
      (referenceRadius g n) := by
  cases y with
  | zero => exact plusFairWordBound g n
  | succ y => exact minusFairWordBound g n

theorem threeFamilyRadius (g : CoinGrid) (n : Nat) (y : Nat)
    (_hy : occurs y threeSpace.keys) :
    RatioLE (totalVariation (threeFamily g n y) (fairWord g n))
      (referenceRadius g n) := by
  cases y with
  | zero => exact plusFairWordBound g n
  | succ y =>
    cases y with
    | zero => exact minusFairWordBound g n
    | succ y => exact fairWordRadiusBound g n

/-- E08: finite mathematical lower bounds, not an inference
    algorithm or an infinite-family minimax statement. -/
theorem binaryErrorSumBound (g : CoinGrid) (n : Nat)
    (R : FiniteRule (List Nat) Nat binarySpace) :
    RatioLE oneRatio
      (ratioAdd (ratioAdd (labelError (ruleOutput (plusWord g n) R) 0)
        (labelError (ruleOutput (minusWord g n) R) 1)) (oppositeRadius g n)) :=
  ratioLeTrans (binaryRuleErrorBound (plusWord g n) (minusWord g n) 0 1
    (by decide) R) (ratioAddLE (ratioLeRefl _) (plusMinusWordBound g n))

theorem binaryReferenceBound (g : CoinGrid) (n : Nat)
    (R : FiniteRule (List Nat) Nat binarySpace) :
    ∃ y, occurs y binarySpace.keys ∧ RatioLE (uniformError binarySpace)
      (ratioAdd (labelError (ruleOutput (binaryFamily g n y) R) y) (referenceRadius g n)) :=
  commonReferenceErrorBound (fairWord g n) (binaryFamily g n) R (referenceRadius g n)
    (binaryFamilyRadius g n)

theorem threeReferenceBound (g : CoinGrid) (n : Nat)
    (R : FiniteRule (List Nat) Nat threeSpace) :
    ∃ y, occurs y threeSpace.keys ∧ RatioLE (uniformError threeSpace)
      (ratioAdd (labelError (ruleOutput (threeFamily g n y) R) y) (referenceRadius g n)) :=
  commonReferenceErrorBound (fairWord g n) (threeFamily g n) R (referenceRadius g n)
    (threeFamilyRadius g n)

theorem binaryHistoricalBound (g : CoinGrid) (n : Nat)
    (R : FiniteRule (List Nat) Nat binarySpace) :
    RatioLE (uniformError binarySpace)
      (ratioAdd (labelError (ruleOutput (plusWord g n) R) 0) (referenceRadius g n)) ∨
    RatioLE (uniformError binarySpace)
      (ratioAdd (labelError (ruleOutput (minusWord g n) R) 1) (referenceRadius g n)) := by
  let T := tableFromRule (fairWord g n) (binaryFamily g n) R (referenceRadius g n)
  exact binaryHistoricalErrorBound T 0 1 rfl
    (tableFromRulePerturbation (fairWord g n) (binaryFamily g n) R (referenceRadius g n)
      (binaryFamilyRadius g n))

theorem threeHistoricalBound (g : CoinGrid) (n : Nat)
    (R : FiniteRule (List Nat) Nat threeSpace) :
    RatioLE (uniformError threeSpace)
      (ratioAdd (labelError (ruleOutput (plusWord g n) R) 0) (referenceRadius g n)) ∨
    RatioLE (uniformError threeSpace)
      (ratioAdd (labelError (ruleOutput (minusWord g n) R) 1) (referenceRadius g n)) ∨
    RatioLE (uniformError threeSpace)
      (ratioAdd (labelError (ruleOutput (fairWord g n) R) 2) (referenceRadius g n)) := by
  let T := tableFromRule (fairWord g n) (threeFamily g n) R (referenceRadius g n)
  exact threeHistoricalErrorBound T 0 1 2 rfl g.center g.delta
    g.centerPositive g.deltaPositive g.quarterRestriction
    (tableFromRulePerturbation (fairWord g n) (threeFamily g n) R (referenceRadius g n)
      (threeFamilyRadius g n))

/-- E09: the length-zero word laws actually agree. -/
theorem zeroWordAgree (g : CoinGrid) :
    LawAgree (plusWord g 0) (minusWord g 0) ∧
    LawAgree (plusWord g 0) (fairWord g 0) ∧
    LawAgree (minusWord g 0) (fairWord g 0) :=
  ⟨iidWordZeroAgreement (plusLaw g) (minusLaw g),
    iidWordZeroAgreement (plusLaw g) (fairLaw g),
    iidWordZeroAgreement (minusLaw g) (fairLaw g)⟩

theorem zeroWordRadius (g : CoinGrid) :
    RatioEq (referenceRadius g 0) zeroRatio :=
  ratioTimesZero (gridBias g)

theorem zeroOppositeRadius (g : CoinGrid) :
    RatioEq (oppositeRadius g 0) zeroRatio :=
  ratioTimesZero (gridOppositeBias g)

theorem binaryZeroBound (g : CoinGrid)
    (R : FiniteRule (List Nat) Nat binarySpace) :
    ∃ y, occurs y binarySpace.keys ∧
      RatioLE (uniformError binarySpace) (labelError (ruleOutput (binaryFamily g 0 y) R) y) := by
  apply commonReferenceZeroRadius (fairWord g 0) (binaryFamily g 0) R
  intro y hy
  exact (ratioLeCongr (ratioEqRefl _) (zeroWordRadius g)).mp
    (binaryFamilyRadius g 0 y hy)

theorem threeZeroBound (g : CoinGrid)
    (R : FiniteRule (List Nat) Nat threeSpace) :
    ∃ y, occurs y threeSpace.keys ∧
      RatioLE (uniformError threeSpace) (labelError (ruleOutput (threeFamily g 0 y) R) y) := by
  apply commonReferenceZeroRadius (fairWord g 0) (threeFamily g 0) R
  intro y hy
  exact (ratioLeCongr (ratioEqRefl _) (zeroWordRadius g)).mp
    (threeFamilyRadius g 0 y hy)

theorem uniformBinaryError (g : CoinGrid) (n y : Nat) (hy : occurs y binarySpace.keys) :
    RatioEq (labelError (ruleOutput (binaryFamily g n y)
      (uniformRule (List Nat) binarySpace)) y) ⟨1,2,Nat.zero_lt_succ 1⟩ :=
  ratioEqTrans (uniformRuleError (binaryFamily g n y) binarySpace y hy) binaryUniformErrorValue

theorem uniformThreeError (g : CoinGrid) (n y : Nat) (hy : occurs y threeSpace.keys) :
    RatioEq (labelError (ruleOutput (threeFamily g n y)
      (uniformRule (List Nat) threeSpace)) y) ⟨2,3,Nat.zero_lt_succ 2⟩ :=
  ratioEqTrans (uniformRuleError (threeFamily g n y) threeSpace y hy) threeUniformErrorValue

theorem uniformBinaryZeroEquality (g : CoinGrid) (y : Nat) (hy : occurs y binarySpace.keys) :
    RatioEq (ratioAdd (labelError (ruleOutput (binaryFamily g 0 y)
      (uniformRule (List Nat) binarySpace)) y) (uniformSuccess binarySpace)) oneRatio :=
  uniformRuleZeroRadiusEquality (binaryFamily g 0 y) binarySpace y hy

theorem uniformThreeZeroEquality (g : CoinGrid) (y : Nat) (hy : occurs y threeSpace.keys) :
    RatioEq (ratioAdd (labelError (ruleOutput (threeFamily g 0 y)
      (uniformRule (List Nat) threeSpace)) y) (uniformSuccess threeSpace)) oneRatio :=
  uniformRuleZeroRadiusEquality (threeFamily g 0 y) threeSpace y hy

end FFBBP.FiniteDecisionExamples
