import FFBBP.Foundations.VariationProperties

namespace FFBBP.ProductVariation

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteVariation
open VariationProperties
open ConditionalMoments (ratioByComponents)
open ConditionalHistory (ratioAddZeroRight)

universe u v

private theorem selectMul (b : Bool) (w n : Nat) :
    selected b (w * n) = w * selected b n := by
  cases b <;> rfl

private theorem selectIndicator (b : Bool) (w : Nat) :
    selected b w = w * selected b 1 := by
  cases b with
  | false => rfl
  | true => exact (Nat.mul_one w).symm

/-- B01: arbitrary Boolean event sections, including nonrectangular events. -/
theorem rowEventSection {X : Type u} {Y : Type v} (x : X) (w : Nat)
    (ys : List (Y × Nat)) (E : X × Y → Bool) :
    eventCount (rowAtoms x w ys) E =
      w * eventCount ys (fun y => E (x, y)) := by
  induction ys with
  | nil => rfl
  | cons r rs ih =>
    change selected (E (x, r.1)) (w * r.2) +
      eventCount (rowAtoms x w rs) E =
      w * (selected (E (x, r.1)) r.2 + eventCount rs (fun y => E (x, y)))
    exact (repairAddCongr (selectMul _ _ _) ih).trans (repairMulAdd _ _ _).symm

theorem productEventLeft {X : Type u} {Y : Type v}
    (xs : List (X × Nat)) (ys : List (Y × Nat)) (E : X × Y → Bool) :
    eventCount (productAtoms xs ys) E =
      weightedSum xs (fun x => eventCount ys (fun y => E (x, y))) := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    exact (eventCountAppend (rowAtoms r.1 r.2 ys) (productAtoms rs ys) E).trans
      (repairAddCongr (rowEventSection r.1 r.2 ys E) ih)

/-- Interchange finite sums by explicit recursion, not a permutation
    axiom or extensional equality of functions. -/
theorem sectionSumSwap {X : Type u} {Y : Type v}
    (xs : List (X × Nat)) (ys : List (Y × Nat)) (E : X × Y → Bool) :
    weightedSum xs (fun x => eventCount ys (fun y => E (x, y))) =
      weightedSum ys (fun y => eventCount xs (fun x => E (x, y))) := by
  induction xs with
  | nil =>
    exact ((weightedSumConst ys 0).trans (Nat.mul_zero _)).symm
  | cons r rs ih =>
    have hrow : weightedSum ys (fun y => selected (E (r.1, y)) r.2) =
        r.2 * eventCount ys (fun y => E (r.1, y)) := by
      calc
        _ = weightedSum ys (fun y => r.2 * selected (E (r.1, y)) 1) :=
          weightedSumCongr ys _ _ (fun y => selectIndicator (E (r.1, y)) r.2)
        _ = r.2 * weightedSum ys (fun y => selected (E (r.1, y)) 1) :=
          weightedSumMulLeft ys _ r.2
        _ = _ := congrArg (fun z : Nat => r.2 * z)
          (weightedSumIndicator ys (fun y => E (r.1, y)))
    change r.2 * eventCount ys (fun y => E (r.1, y)) +
      weightedSum rs (fun x => eventCount ys (fun y => E (x, y))) =
      weightedSum ys (fun y => selected (E (r.1, y)) r.2 +
        eventCount rs (fun x => E (x, y)))
    exact (repairAddCongr hrow.symm ih).trans
      (weightedSumAdd ys (fun y => selected (E (r.1, y)) r.2)
        (fun y => eventCount rs (fun x => E (x, y)))).symm

theorem productEventRight {X : Type u} {Y : Type v}
    (xs : List (X × Nat)) (ys : List (Y × Nat)) (E : X × Y → Bool) :
    eventCount (productAtoms xs ys) E =
      weightedSum ys (fun y => eventCount xs (fun x => E (x, y))) :=
  (productEventLeft xs ys E).trans (sectionSumSwap xs ys E)

theorem productSectionLeft {X : Type u} {Y : Type v}
    (L : Law X) (R : Law Y) (E : X × Y → Bool) :
    RatioEq (probability (product L R) E)
      (scaledExpectation L (fun x => eventCount R.atoms (fun y => E (x,y)))
        (totalMass R.atoms) R.positive) :=
  ratioByComponents _ _ (productEventLeft L.atoms R.atoms E)
    (productMass L.atoms R.atoms)

theorem productSectionRight {X : Type u} {Y : Type v}
    (L : Law X) (R : Law Y) (E : X × Y → Bool) :
    RatioEq (probability (product L R) E)
      (scaledExpectation R (fun y => eventCount L.atoms (fun x => E (x,y)))
        (totalMass L.atoms) L.positive) :=
  ratioByComponents _ _ (productEventRight L.atoms R.atoms E)
    ((productMass L.atoms R.atoms).trans (Nat.mul_comm _ _))

/-- B02: same independent right factor, first the upper bound. -/
theorem productCommonRightUpper {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L K : Law X) (R : Law Y) :
    RatioLE (totalVariation (product L R) (product K R)) (totalVariation L K) := by
  apply variationLeast
  intro E
  let f := fun x : X => eventCount R.atoms (fun y => E (x,y))
  have h := boundedExpectation L K f (totalMass R.atoms) R.positive
    (fun x => eventCountBounds R.atoms (fun y => E (x,y)))
  exact (ratioLeCongr (productSectionLeft L R E)
    (ratioAddCongr (productSectionLeft K R E) (ratioEqRefl (totalVariation L K)))).mpr h

theorem productCommonRight {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L K : Law X) (R : Law Y) :
    RatioEq (totalVariation (product L R) (product K R)) (totalVariation L K) := by
  apply ratioLeAntisymm (productCommonRightUpper L K R)
  have he := variationCongr
    (pushforward (product L R) Prod.fst) (pushforward (product K R) Prod.fst)
    L K (productMarginalLeft L R) (productMarginalLeft K R)
  exact (ratioLeCongr he (ratioEqRefl _)).mp
    (variationPushforward (product L R) (product K R) Prod.fst)

/-- B03: same independent left factor. -/
theorem productCommonLeftUpper {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L : Law X) (R S : Law Y) :
    RatioLE (totalVariation (product L R) (product L S)) (totalVariation R S) := by
  apply variationLeast
  intro E
  let f := fun y : Y => eventCount L.atoms (fun x => E (x,y))
  have h := boundedExpectation R S f (totalMass L.atoms) L.positive
    (fun y => eventCountBounds L.atoms (fun x => E (x,y)))
  exact (ratioLeCongr (productSectionRight L R E)
    (ratioAddCongr (productSectionRight L S E) (ratioEqRefl (totalVariation R S)))).mpr h

theorem productCommonLeft {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L : Law X) (R S : Law Y) :
    RatioEq (totalVariation (product L R) (product L S)) (totalVariation R S) := by
  apply ratioLeAntisymm (productCommonLeftUpper L R S)
  have he := variationCongr
    (pushforward (product L R) Prod.snd) (pushforward (product L S) Prod.snd)
    R S (productMarginalRight L R) (productMarginalRight L S)
  exact (ratioLeCongr he (ratioEqRefl _)).mp
    (variationPushforward (product L R) (product L S) Prod.snd)

/-- B04: independent two-factor sum bound, derived using the
    actual intermediate product law. -/
theorem productVariationBound {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L K : Law X) (R S : Law Y) :
    RatioLE (totalVariation (product L R) (product K S))
      (ratioAdd (totalVariation L K) (totalVariation R S)) :=
  (ratioLeCongr (ratioEqRefl _)
    (ratioAddCongr (productCommonRight L K R) (productCommonLeft K R S))).mp
      (variationTriangle (product L R) (product K R) (product K S))

theorem productVariationUnit {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L K : Law X) (R S : Law Y) :
    RatioLE (totalVariation (product L R) (product K S)) oneRatio :=
  variationUnitBound _ _

theorem productAgreement {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L K : Law X) (R S : Law Y)
    (hl : LawAgree L K) (hr : LawAgree R S) :
    LawAgree (product L R) (product K S) := by
  have he : RatioEq (ratioAdd (totalVariation L K) (totalVariation R S)) zeroRatio :=
    ratioEqTrans
      (ratioAddCongr (variationZeroOfAgreement L K hl) (variationZeroOfAgreement R S hr))
      (ratioAddZeroRight zeroRatio)
  apply agreementOfVariationZero
  exact ratioLeAntisymm
    ((ratioLeCongr (ratioEqRefl _) he).mp (productVariationBound L K R S))
    (variationNonnegative _ _)

end FFBBP.ProductVariation
