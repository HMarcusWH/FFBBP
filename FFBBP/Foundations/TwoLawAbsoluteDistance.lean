import FFBBP.Foundations.SharedAbsoluteDistance
import FFBBP.Foundations.VariationProperties

namespace FFBBP.TwoLawAbsoluteDistance

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open SharedAbsoluteDistance
open ConditionalHistory (ratioAddZeroRight)

universe u

/-- Common mass, represented by natural subtraction. The ordered
    identities below characterize it as the minimum of the two counts. -/
def overlapPoint (p q : Nat) : Nat := p - (p - q)

theorem overlapPointOfLe {p q : Nat} (h : p ≤ q) :
    overlapPoint p q = p :=
  (congrArg (fun n : Nat => p - n) (repairSubZeroOfLe h)).trans
    (Nat.sub_zero p)

theorem overlapPointOfGe {p q : Nat} (h : q ≤ p) :
    overlapPoint p q = q :=
  SamplingArithmetic.exactDifference p (p-q) q
    ((repairAddSubOfLe h).symm.trans (Nat.add_comm q (p-q)))

theorem overlapPointSplit (p q : Nat) :
    overlapPoint p q + (p-q) = p := by
  cases Nat.le_total p q with
  | inl h =>
    exact (repairAddCongr (overlapPointOfLe h) (repairSubZeroOfLe h)).trans
      (Nat.add_zero p)
  | inr h =>
    exact (congrArg (fun n : Nat => n + (p-q)) (overlapPointOfGe h)).trans
      (repairAddSubOfLe h)

theorem overlapPointBounds (p q : Nat) :
    overlapPoint p q ≤ p ∧ overlapPoint p q ≤ q := by
  cases Nat.le_total p q with
  | inl h =>
    rw [overlapPointOfLe h]
    exact ⟨Nat.le_refl p, h⟩
  | inr h =>
    rw [overlapPointOfGe h]
    exact ⟨h, Nat.le_refl q⟩

/-- Zero overlap is allowed; the denominator is the product of the
    two positive law masses, not the overlap count. -/
def overlapCount {X : Type u} [DecidableEq X] (L K : Law X) : Nat :=
  sumOn (commonSupport L K) (fun x =>
    overlapPoint (commonCount L K x) (commonCount K L x))

def overlapRatio {X : Type u} [DecidableEq X] (L K : Law X) : Ratio :=
  ⟨overlapCount L K, commonDen L K, commonDenPositive L K⟩

theorem overlapPlusVariationCount {X : Type u} [DecidableEq X] (L K : Law X) :
    overlapCount L K + (totalVariation L K).num = commonDen L K := by
  change sumOn (commonSupport L K) (fun x =>
      overlapPoint (commonCount L K x) (commonCount K L x)) +
    sumOn (commonSupport L K) (fun x => commonCount L K x - commonCount K L x) =
    commonDen L K
  calc
    _ = sumOn (commonSupport L K) (fun x =>
        overlapPoint (commonCount L K x) (commonCount K L x) +
        (commonCount L K x - commonCount K L x)) :=
      (sumOnAdd (commonSupport L K) _ _).symm
    _ = sumOn (commonSupport L K) (commonCount L K) :=
      sumOnCongr (commonSupport L K) _ _ (fun x _ => overlapPointSplit _ _)
    _ = _ := (commonSupportMasses L K).1

/-- Actual normalized overlap is the complement of actual total variation. -/
theorem overlapPlusVariation {X : Type u} [DecidableEq X] (L K : Law X) :
    RatioEq (ratioAdd (overlapRatio L K) (totalVariation L K)) oneRatio := by
  have he : RatioEq
      ⟨overlapCount L K + (totalVariation L K).num, commonDen L K,
        commonDenPositive L K⟩ oneRatio := by
    change (overlapCount L K + (totalVariation L K).num) * 1 =
      1 * commonDen L K
    exact (Nat.mul_one _).trans
      ((overlapPlusVariationCount L K).trans (Nat.one_mul _).symm)
  exact ratioEqTrans (ratioAddCommon _ _ _ (commonDenPositive L K)) he

theorem overlapWeightedTriangle (p q a x b : Nat) :
    overlapPoint p q * FiniteProbability.gap a b ≤
      p * FiniteProbability.gap x a + q * FiniteProbability.gap x b := by
  calc
    _ ≤ overlapPoint p q *
        (FiniteProbability.gap x a + FiniteProbability.gap x b) :=
      repairMulLeLeft (absoluteTriangle a x b) _
    _ = overlapPoint p q * FiniteProbability.gap x a +
        overlapPoint p q * FiniteProbability.gap x b :=
      repairMulAdd _ _ _
    _ ≤ _ := Nat.add_le_add
      (repairMulLeRight (overlapPointBounds p q).1 _)
      (repairMulLeRight (overlapPointBounds p q).2 _)

theorem overlapSumBound {X : Type u} [DecidableEq X] (L K : Law X)
    (f : X → Nat) (a b : Nat) :
    FiniteProbability.gap a b * overlapCount L K ≤
      weightedSum L.atoms (fun x => FiniteProbability.gap (f x) a) * totalMass K.atoms +
      weightedSum K.atoms (fun x => FiniteProbability.gap (f x) b) * totalMass L.atoms := by
  calc
    _ = sumOn (commonSupport L K) (fun x =>
        overlapPoint (commonCount L K x) (commonCount K L x) * FiniteProbability.gap a b) :=
      (Nat.mul_comm _ _).trans (sumOnMulRight (commonSupport L K) _ _).symm
    _ ≤ sumOn (commonSupport L K) (fun x =>
        commonCount L K x * FiniteProbability.gap (f x) a +
        commonCount K L x * FiniteProbability.gap (f x) b) :=
      sumOnLe (commonSupport L K) _ _
        (fun x _ => overlapWeightedTriangle (commonCount L K x) (commonCount K L x) a (f x) b)
    _ = sumOn (commonSupport L K) (fun x =>
        commonCount L K x * FiniteProbability.gap (f x) a) +
        sumOn (commonSupport L K) (fun x =>
        commonCount K L x * FiniteProbability.gap (f x) b) :=
      sumOnAdd (commonSupport L K) _ _
    _ = _ := repairAddCongr
      (commonCountWeighted L K (commonSupport L K) _
        (commonSupportDistinct L K) (commonSupportCoversLeft L K))
      (commonCountWeighted K L (commonSupport L K) _
        (commonSupportDistinct L K) (commonSupportCoversRight L K))

theorem numeratorHalfTransport (R : Ratio) (d k c : Nat) (hd : 0 < d)
    (hden : R.den * k = d) (h : c ≤ (R.num*k)*2) :
    RatioLE ⟨c, 2*d, Nat.mul_pos (Nat.zero_lt_succ 1) hd⟩ R := by
  change c * R.den ≤ R.num * (2*d)
  calc
    _ ≤ ((R.num*k)*2)*R.den := repairMulLeRight h _
    _ = (R.num*k)*(2*R.den) := repairMulAssoc _ _ _
    _ = (R.num*2)*(k*R.den) := mulFour _ _ _ _
    _ = R.num*(2*(k*R.den)) := repairMulAssoc _ _ _
    _ = _ := congrArg (fun n : Nat => R.num*(2*n))
      ((Nat.mul_comm k R.den).trans hden)

def overlapDistanceBound {X : Type u} [DecidableEq X] (L K : Law X)
    (a b : Nat) : Ratio :=
  ratioMul ⟨FiniteProbability.gap a b, 2, Nat.zero_lt_succ 1⟩ (overlapRatio L K)

/-- G69 finite natural-coordinate form. One common scalar function,
    two positive finite laws; the threshold uses their normalized overlap. -/
theorem twoLawAbsoluteDistanceLowerBound {X : Type u} [DecidableEq X] (L K : Law X)
    (f : X → Nat) (a b : Nat) :
    RatioLE (overlapDistanceBound L K a b)
      (expectation L (fun x => FiniteProbability.gap (f x) a)) ∨
    RatioLE (overlapDistanceBound L K a b)
      (expectation K (fun x => FiniteProbability.gap (f x) b)) := by
  cases halfBoundFromSum _ _ _ (overlapSumBound L K f a b) with
  | inl hl =>
    exact Or.inl (numeratorHalfTransport
      (expectation L (fun x => FiniteProbability.gap (f x) a))
      (commonDen L K) (totalMass K.atoms) _ (commonDenPositive L K) rfl hl)
  | inr hk =>
    exact Or.inr (numeratorHalfTransport
      (expectation K (fun x => FiniteProbability.gap (f x) b))
      (commonDen L K) (totalMass L.atoms) _ (commonDenPositive L K)
      (Nat.mul_comm (totalMass K.atoms) (totalMass L.atoms)) hk)

/-- Unscaled expectations are invariant under equality of finite laws.
    No global bound on the scalar function is assumed. -/
theorem expectationLawAgree {X : Type u} [DecidableEq X] (L K : Law X)
    (f : X → Nat) (h : LawAgree L K) :
    RatioEq (expectation L f) (expectation K f) := by
  change weightedSum L.atoms f * totalMass K.atoms =
    weightedSum K.atoms f * totalMass L.atoms
  calc
    _ = sumOn (commonSupport L K) (fun x => commonCount L K x * f x) :=
      (commonCountWeighted L K (commonSupport L K) f
        (commonSupportDistinct L K) (commonSupportCoversLeft L K)).symm
    _ = sumOn (commonSupport L K) (fun x => commonCount K L x * f x) :=
      sumOnCongr (commonSupport L K) _ _ (fun x _ =>
        congrArg (fun n : Nat => n * f x) (h (fun y => decide (y = x))))
    _ = _ := commonCountWeighted K L (commonSupport L K) f
      (commonSupportDistinct L K) (commonSupportCoversRight L K)

theorem overlapRatioCongr {X : Type u} [DecidableEq X] (L K J H : Law X)
    (hl : LawAgree L J) (hk : LawAgree K H) :
    RatioEq (overlapRatio L K) (overlapRatio J H) := by
  let v := totalVariation L K
  let w := totalVariation J H
  let o := overlapRatio L K
  let z := overlapRatio J H
  have hv : RatioEq v w := variationCongr L K J H hl hk
  have ha : RatioEq (ratioAdd v o) oneRatio :=
    ratioEqTrans (ratioAddComm v o) (overlapPlusVariation L K)
  have hb : RatioEq (ratioAdd v z) oneRatio :=
    ratioEqTrans (ratioAddCongr hv (ratioEqRefl z))
      (ratioEqTrans (ratioAddComm w z) (overlapPlusVariation J H))
  have he : RatioEq (ratioAdd v o) (ratioAdd v z) :=
    ratioEqTrans ha (ratioEqSymm hb)
  exact ratioLeAntisymm
    (ratioAddCancelLeft v o z (Nat.le_of_eq he))
    (ratioAddCancelLeft v z o (Nat.le_of_eq (ratioEqSymm he)))

theorem distanceBoundCongr {X : Type u} [DecidableEq X] (L K J H : Law X)
    (hl : LawAgree L J) (hk : LawAgree K H) (a b : Nat) :
    RatioEq (overlapDistanceBound L K a b) (overlapDistanceBound J H a b) :=
  ratioMulCongr (ratioEqRefl _) (overlapRatioCongr L K J H hl hk)

/-- At equality of full finite laws, the threshold reduces to G68. -/
theorem equalLawDistanceBound {X : Type u} [DecidableEq X] (L K : Law X)
    (h : LawAgree L K) (a b : Nat) :
    RatioEq (overlapDistanceBound L K a b)
      ⟨FiniteProbability.gap a b, 2, Nat.zero_lt_succ 1⟩ := by
  have ho : RatioEq (overlapRatio L K) oneRatio :=
    ratioEqTrans (ratioEqSymm (ratioEqTrans
      (ratioAddCongr (ratioEqRefl (overlapRatio L K)) (variationZeroOfAgreement L K h))
      (ratioAddZeroRight (overlapRatio L K)))) (overlapPlusVariation L K)
  exact ratioEqTrans (ratioMulCongr (ratioEqRefl _) ho) (ratioMulOneRight _)

end FFBBP.TwoLawAbsoluteDistance
