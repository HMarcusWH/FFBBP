import FFBBP.Foundations.ConditionalScales
import FFBBP.Foundations.SamplingArithmetic

namespace FFBBP.ConditionalMoments

open FiniteLaw
open FiniteLaw.Arithmetic
open ConditionalGroups
open ConditionalScales

universe u

/-- Independently constructed nonnegative within-group numerator. -/
def withinRow {G : Type u} (a : ScaledGroup G) : Nat :=
  (mass a.group * (a.coeff * a.coeff)) * varNum a.group

def withinNumerator {G : Type u} : List (ScaledGroup G) → Nat
  | [] => 0
  | a :: as => withinRow a + withinNumerator as

theorem nullWithinRow {G : Type u} (a : ScaledGroup G) (hm : mass a.group = 0) :
    withinRow a = 0 := by
  change (mass a.group * (a.coeff * a.coeff)) * varNum a.group = 0
  exact (congrArg (fun n : Nat => n * varNum a.group)
    ((congrArg (fun n : Nat => n * (a.coeff * a.coeff)) hm).trans
      (Nat.zero_mul _))).trans (Nat.zero_mul _)

/-- D08: the actual group moment order produces a nonnegative identity. -/
theorem rowSecondSplit {G : Type u} (a : ScaledGroup G) (D : Nat)
    (h : a.coeff * factor a.group = D) :
    (D * D) * second a.group =
      mass a.group * (meanCoordinate a * meanCoordinate a) + withinRow a := by
  let m := mass a.group
  let k := a.coeff
  let s := first a.group
  let t := second a.group
  let v := varNum a.group
  change (D * D) * t = m * ((k * s) * (k * s)) + (m * (k * k)) * v
  cases Nat.eq_zero_or_pos m with
  | inl hm =>
    have ht : t = 0 := (zeroMassMoments a.group.rows hm).2.1
    have hz : m * ((k * s) * (k * s)) = 0 :=
      (congrArg (fun n : Nat => n * ((k * s) * (k * s))) hm).trans (Nat.zero_mul _)
    have hw : (m * (k * k)) * v = 0 := nullWithinRow a hm
    exact ((congrArg (fun n : Nat => (D * D) * n) ht).trans (Nat.mul_zero _)).trans
      (repairAddCongr hz hw).symm
  | inr hm =>
    have hk : k * m = D := positiveCoeffMass a D h hm
    have hv : s * s + v = m * t :=
      repairAddSubOfLe (weightedMomentOrder a.group.rows)
    calc
      _ = ((k * m) * (k * m)) * t :=
        congrArg (fun n : Nat => n * t) (mulCongr hk.symm hk.symm)
      _ = ((k * k) * (m * m)) * t :=
        congrArg (fun n : Nat => n * t) (mulFour k m k m)
      _ = (k * k) * (m * (m * t)) :=
        (repairMulAssoc _ _ _).trans
          (congrArg (fun n : Nat => (k * k) * n) (repairMulAssoc m m t))
      _ = m * ((k * k) * (m * t)) := mulSwap _ _ _
      _ = (m * (k * k)) * (m * t) := (repairMulAssoc _ _ _).symm
      _ = (m * (k * k)) * (s * s + v) :=
        congrArg (fun n : Nat => (m * (k * k)) * n) hv.symm
      _ = (m * (k * k)) * (s * s) + (m * (k * k)) * v :=
        repairMulAdd _ _ _
      _ = _ := repairAddCongr
        ((repairMulAssoc m (k * k) (s * s)).trans
          (congrArg (fun n : Nat => m * n) (mulFour k s k s).symm)) rfl

theorem secondSplit {G : Type u} (D : Nat) (xs : List (ScaledGroup G))
    (h : coeffInvariant D xs) :
    (D * D) * groupSecond (eraseGroups xs) =
      secondMoment (meanAtoms xs) + withinNumerator xs := by
  induction xs with
  | nil => rfl
  | cons a as ih =>
    let t := second a.group
    let A := mass a.group * (meanCoordinate a * meanCoordinate a)
    let W := withinRow a
    let T := groupSecond (eraseGroups as)
    let B := secondMoment (meanAtoms as)
    let V := withinNumerator as
    change (D * D) * (t + T) = (A + B) + (W + V)
    calc
      _ = (D * D) * t + (D * D) * T := repairMulAdd _ _ _
      _ = (A + W) + (B + V) :=
        repairAddCongr (rowSecondSplit a D h.2.1) (ih h.2.2)
      _ = _ := addFour A W B V

theorem jointSecondSplit {G : Type u} [DecidableEq G] (L : Law (G × Nat)) :
    (jointScale L * jointScale L) * secondMoment (outcomeLaw L).atoms =
      secondMoment (meanLaw L).atoms + withinNumerator (jointScaled L) := by
  have he : groupSecond (eraseGroups (jointScaled L)) =
      secondMoment (outcomeLaw L).atoms :=
    (congrArg groupSecond (eraseScaledGroups (jointGroups L))).trans
      (groupSecondAccounting L.atoms)
  exact (congrArg (fun n : Nat => (jointScale L * jointScale L) * n) he.symm).trans
    (secondSplit (jointScale L) (jointScaled L) (scaledGroupsInvariant (jointGroups L)))

theorem withinMomentOrder {G : Type u} [DecidableEq G] (L : Law (G × Nat)) :
    secondMoment (meanLaw L).atoms ≤
      (jointScale L * jointScale L) * secondMoment (outcomeLaw L).atoms :=
  Nat.le_trans (Nat.le_add_right _ _) (Nat.le_of_eq (jointSecondSplit L).symm)

theorem withinDifference {G : Type u} [DecidableEq G] (L : Law (G × Nat)) :
    (jointScale L * jointScale L) * secondMoment (outcomeLaw L).atoms -
      secondMoment (meanLaw L).atoms = withinNumerator (jointScaled L) :=
  SamplingArithmetic.exactDifference _ _ _ (jointSecondSplit L)

theorem betweenMomentOrder {G : Type u} [DecidableEq G] (L : Law (G × Nat)) :
    firstMoment (meanLaw L).atoms * firstMoment (meanLaw L).atoms ≤
      totalMass L.atoms * secondMoment (meanLaw L).atoms := by
  exact Nat.le_trans (weightedMomentOrder (meanLaw L).atoms)
    (Nat.le_of_eq (congrArg (fun n : Nat => n * secondMoment (meanLaw L).atoms)
      (jointMeanMass L)))

/-- D09: both variance numerators arise from actual normalized laws. -/
theorem scaledVarianceIdentity {G : Type u} [DecidableEq G] (L : Law (G × Nat)) :
    (jointScale L * jointScale L) * varianceNumerator (outcomeLaw L).atoms =
      varianceNumerator (meanLaw L).atoms +
        totalMass L.atoms * withinNumerator (jointScaled L) := by
  let D := jointScale L
  let M := totalMass L.atoms
  let S := firstMoment (outcomeLaw L).atoms
  let T := secondMoment (outcomeLaw L).atoms
  let B := firstMoment (meanLaw L).atoms
  let A := secondMoment (meanLaw L).atoms
  let V := varianceNumerator (outcomeLaw L).atoms
  let E := varianceNumerator (meanLaw L).atoms
  let W := withinNumerator (jointScaled L)
  have ho : S * S + V = M * T :=
    (repairAddSubOfLe (weightedMomentOrder (outcomeLaw L).atoms)).trans
      (congrArg (fun n : Nat => n * T) (outcomeMass L))
  have hm : B * B + E = M * A :=
    (repairAddSubOfLe (weightedMomentOrder (meanLaw L).atoms)).trans
      (congrArg (fun n : Nat => n * A) (jointMeanMass L))
  have h1 : M * ((D * D) * T) = B * B + (D * D) * V := by
    calc
      _ = (D * D) * (M * T) := mulSwap M (D * D) T
      _ = (D * D) * (S * S + V) :=
        congrArg (fun n : Nat => (D * D) * n) ho.symm
      _ = (D * D) * (S * S) + (D * D) * V := repairMulAdd _ _ _
      _ = (D * S) * (D * S) + (D * D) * V :=
        repairAddCongr (mulFour D D S S) rfl
      _ = _ := repairAddCongr (mulCongr (jointMeanFirst L).symm (jointMeanFirst L).symm) rfl
  have h2 : M * ((D * D) * T) = B * B + (E + M * W) := by
    calc
      _ = M * (A + W) := congrArg (fun n : Nat => M * n) (jointSecondSplit L)
      _ = M * A + M * W := repairMulAdd _ _ _
      _ = (B * B + E) + M * W := repairAddCongr hm.symm rfl
      _ = _ := Nat.add_assoc _ _ _
  exact (SamplingArithmetic.exactDifference _ _ _ h1).symm.trans
    (SamplingArithmetic.exactDifference _ _ _ h2)

theorem commonNumeratorDecomposition {G : Type u} [DecidableEq G]
    (L : Law (G × Nat)) :
    totalMass L.atoms * ((jointScale L * jointScale L) * secondMoment (outcomeLaw L).atoms) -
      firstMoment (meanLaw L).atoms * firstMoment (meanLaw L).atoms =
    totalMass L.atoms * ((jointScale L * jointScale L) * secondMoment (outcomeLaw L).atoms -
      secondMoment (meanLaw L).atoms) +
      (totalMass L.atoms * secondMoment (meanLaw L).atoms -
        firstMoment (meanLaw L).atoms * firstMoment (meanLaw L).atoms) := by
  let D := jointScale L
  let M := totalMass L.atoms
  let T := secondMoment (outcomeLaw L).atoms
  let B := firstMoment (meanLaw L).atoms
  let A := secondMoment (meanLaw L).atoms
  let W := withinNumerator (jointScaled L)
  let E := varianceNumerator (meanLaw L).atoms
  have he : E = M * A - B * B :=
    congrArg (fun n : Nat => n * A - B * B) (jointMeanMass L)
  have hraw : M * ((D * D) * T) = B * B + (M * W + E) := by
    calc
      _ = M * (A + W) := congrArg (fun n : Nat => M * n) (jointSecondSplit L)
      _ = M * A + M * W := repairMulAdd _ _ _
      _ = (B * B + E) + M * W :=
        repairAddCongr ((repairAddSubOfLe (weightedMomentOrder (meanLaw L).atoms)).trans
          (congrArg (fun n : Nat => n * A) (jointMeanMass L))).symm rfl
      _ = B * B + (E + M * W) := Nat.add_assoc _ _ _
      _ = _ := congrArg (fun n : Nat => B * B + n) (Nat.add_comm _ _)
  exact (SamplingArithmetic.exactDifference _ _ _ hraw).trans
    (repairAddCongr (congrArg (fun n : Nat => M * n) (withinDifference L).symm) he)

/-- Independent definition: the actual positive conditional variance,
    weighted by its group probability. Null groups contribute zero. -/
def withinTerm {G : Type u} (M : Nat) (hM : 0 < M) (c : Nat) (hc : 0 < c)
    (a : Group G) : Ratio :=
  if h : 0 < mass a then
    ratioMul ⟨mass a, M, hM⟩ (coordinateVariance ⟨a.rows, h⟩ c hc)
  else zeroRatio

def withinFold {G : Type u} (M : Nat) (hM : 0 < M) (c : Nat) (hc : 0 < c) :
    List (Group G) → Ratio
  | [] => zeroRatio
  | a :: as => ratioAdd (withinTerm M hM c hc a) (withinFold M hM c hc as)

def withinScale {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) : Ratio :=
  withinFold (totalMass L.atoms) L.positive c hc (jointGroups L)

def betweenScale {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) : Ratio :=
  coordinateVariance (meanLaw L) (jointScale L * c)
    (Nat.mul_pos (commonScalePositive (jointGroups L)) hc)

theorem ratioByComponents (a b : Ratio) (hn : a.num = b.num) (hd : a.den = b.den) :
    RatioEq a b := mulCongr hn hd.symm

theorem scaledWithinDenominator (M m k D c : Nat) (h : k * m = D) :
    (M * ((m * m) * (c * c))) * (k * k) =
      M * ((D * D) * (c * c)) := by
  have hmk : m * k = D := (Nat.mul_comm m k).trans h
  calc
    _ = M * (((m * m) * (c * c)) * (k * k)) := repairMulAssoc _ _ _
    _ = M * (((m * m) * (k * k)) * (c * c)) :=
      congrArg (fun n : Nat => M * n) (mulRightSwap _ _ _)
    _ = M * (((m * k) * (m * k)) * (c * c)) :=
      congrArg (fun n : Nat => M * (n * (c * c))) (mulFour m m k k)
    _ = _ := congrArg (fun n : Nat => M * (n * (c * c))) (mulCongr hmk hmk)

theorem withinTermCommon {G : Type u} (M D c : Nat)
    (hM : 0 < M) (hD : 0 < D) (hc : 0 < c)
    (a : ScaledGroup G) (hk : 0 < a.coeff) (h : a.coeff * factor a.group = D) :
    RatioEq (withinTerm M hM c hc a.group)
      ⟨withinRow a, M * ((D * D) * (c * c)),
        Nat.mul_pos hM (Nat.mul_pos (Nat.mul_pos hD hD) (Nat.mul_pos hc hc))⟩ := by
  cases Nat.eq_zero_or_pos (mass a.group) with
  | inl hm =>
    have hn : ¬ 0 < mass a.group := fun hp => Nat.not_lt_zero 0
      (Eq.mp (congrArg (fun n : Nat => 0 < n) hm) hp)
    rw [withinTerm, dite_eq_right hn]
    change 0 * (M * ((D * D) * (c * c))) = withinRow a * 1
    exact (Nat.zero_mul _).trans
      ((congrArg (fun n : Nat => n * 1) (nullWithinRow a hm)).trans (Nat.zero_mul 1)).symm
  | inr hm =>
    rw [withinTerm, dite_eq_left hm]
    let r : Ratio := ratioMul ⟨mass a.group, M, hM⟩
      (coordinateVariance ⟨a.group.rows, hm⟩ c hc)
    let R : Ratio := ⟨withinRow a, M * ((D * D) * (c * c)),
      Nat.mul_pos hM (Nat.mul_pos (Nat.mul_pos hD hD) (Nat.mul_pos hc hc))⟩
    let k := a.coeff
    have he : RatioEq (scaleRatio r (k * k) (Nat.mul_pos hk hk)) R := by
      apply ratioByComponents
      · exact mulRightSwap (mass a.group) (varNum a.group) (k * k)
      · exact scaledWithinDenominator M (mass a.group) k D c
          (positiveCoeffMass a D h hm)
    exact ratioEqTrans (ratioEqSymm (ratioScaleEq r (k * k) (Nat.mul_pos hk hk))) he

theorem withinFoldCommon {G : Type u} (M D c : Nat)
    (hM : 0 < M) (hD : 0 < D) (hc : 0 < c)
    (xs : List (ScaledGroup G)) (h : coeffInvariant D xs) :
    RatioEq (withinFold M hM c hc (eraseGroups xs))
      ⟨withinNumerator xs, M * ((D * D) * (c * c)),
        Nat.mul_pos hM (Nat.mul_pos (Nat.mul_pos hD hD) (Nat.mul_pos hc hc))⟩ := by
  induction xs with
  | nil =>
    change 0 * (M * ((D * D) * (c * c))) = 0 * 1
    exact (Nat.zero_mul _).trans (Nat.zero_mul 1).symm
  | cons a as ih =>
    exact ratioEqTrans
      (ratioAddCongr (withinTermCommon M D c hM hD hc a h.1 h.2.1) (ih h.2.2))
      (ratioAddCommon (withinRow a) (withinNumerator as) (M * ((D * D) * (c * c)))
        (Nat.mul_pos hM (Nat.mul_pos (Nat.mul_pos hD hD) (Nat.mul_pos hc hc))))

def commonDenominator {G : Type u} [DecidableEq G] (L : Law (G × Nat)) (c : Nat) : Nat :=
  (totalMass L.atoms * totalMass L.atoms) *
    ((jointScale L * jointScale L) * (c * c))

theorem commonDenominatorPositive {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) : 0 < commonDenominator L c :=
  Nat.mul_pos (Nat.mul_pos L.positive L.positive)
    (Nat.mul_pos (Nat.mul_pos (commonScalePositive (jointGroups L))
      (commonScalePositive (jointGroups L))) (Nat.mul_pos hc hc))

theorem withinScaleCommon {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) :
    RatioEq (withinScale L c hc)
      ⟨totalMass L.atoms * withinNumerator (jointScaled L), commonDenominator L c,
        commonDenominatorPositive L c hc⟩ := by
  let M := totalMass L.atoms
  let D := jointScale L
  let W := withinNumerator (jointScaled L)
  let r : Ratio := ⟨W, M * ((D * D) * (c * c)),
    Nat.mul_pos L.positive (Nat.mul_pos (Nat.mul_pos (commonScalePositive (jointGroups L))
      (commonScalePositive (jointGroups L))) (Nat.mul_pos hc hc))⟩
  have he : RatioEq (withinScale L c hc) r := by
    unfold withinScale
    rw [← eraseScaledGroups (jointGroups L)]
    exact withinFoldCommon M D c L.positive (commonScalePositive (jointGroups L)) hc
      (jointScaled L) (scaledGroupsInvariant (jointGroups L))
  have hs : RatioEq (scaleRatio r M L.positive)
      ⟨M * W, commonDenominator L c, commonDenominatorPositive L c hc⟩ := by
    apply ratioByComponents
    · exact Nat.mul_comm W M
    · exact mulRightSwap M ((D * D) * (c * c)) M
  exact ratioEqTrans he (ratioEqTrans (ratioEqSymm (ratioScaleEq r M L.positive)) hs)

theorem betweenScaleCommon {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) :
    RatioEq (betweenScale L c hc)
      ⟨varianceNumerator (meanLaw L).atoms, commonDenominator L c,
        commonDenominatorPositive L c hc⟩ := by
  apply ratioByComponents
  · rfl
  · exact mulCongr (mulCongr (jointMeanMass L) (jointMeanMass L))
      (mulFour (jointScale L) c (jointScale L) c)

theorem totalScaleCommon {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateVariance (outcomeLaw L) c hc)
      ⟨totalMass L.atoms * withinNumerator (jointScaled L) +
        varianceNumerator (meanLaw L).atoms, commonDenominator L c,
        commonDenominatorPositive L c hc⟩ := by
  let M := totalMass L.atoms
  let D := jointScale L
  let V := varianceNumerator (outcomeLaw L).atoms
  let E := varianceNumerator (meanLaw L).atoms
  let W := withinNumerator (jointScaled L)
  let r := coordinateVariance (outcomeLaw L) c hc
  have hd := commonScalePositive (jointGroups L)
  have he : RatioEq (scaleRatio r (D * D) (Nat.mul_pos hd hd))
      ⟨M * W + E, commonDenominator L c, commonDenominatorPositive L c hc⟩ := by
    apply ratioByComponents
    · change V * (D * D) = M * W + E
      exact (Nat.mul_comm V (D * D)).trans
        ((scaledVarianceIdentity L).trans (Nat.add_comm E (M * W)))
    · change ((totalMass (outcomeLaw L).atoms * totalMass (outcomeLaw L).atoms) *
        (c * c)) * (D * D) = (M * M) * ((D * D) * (c * c))
      calc
        _ = ((M * M) * (c * c)) * (D * D) :=
          congrArg (fun n : Nat => (n * (c * c)) * (D * D))
            (mulCongr (outcomeMass L) (outcomeMass L))
        _ = ((M * M) * (D * D)) * (c * c) := mulRightSwap _ _ _
        _ = _ := repairMulAssoc _ _ _
  exact ratioEqTrans (ratioEqSymm (ratioScaleEq r (D * D) (Nat.mul_pos hd hd))) he

/-- D10: normalized total variance, including common rational scale c. -/
theorem conditionalTotalVariance {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateVariance (outcomeLaw L) c hc)
      (ratioAdd (withinScale L c hc) (betweenScale L c hc)) := by
  have h := ratioEqTrans
    (ratioAddCongr (withinScaleCommon L c hc) (betweenScaleCommon L c hc))
    (ratioAddCommon (totalMass L.atoms * withinNumerator (jointScaled L))
      (varianceNumerator (meanLaw L).atoms) (commonDenominator L c)
      (commonDenominatorPositive L c hc))
  exact ratioEqTrans (totalScaleCommon L c hc) (ratioEqSymm h)

theorem varianceAtOne (L : Law Nat) :
    RatioEq (coordinateVariance L 1 (Nat.zero_lt_succ 0)) (variance L) := by
  apply ratioByComponents
  · rfl
  · exact Nat.mul_one _

theorem conditionalTotalVarianceNatural {G : Type u} [DecidableEq G] (L : Law (G × Nat)) :
    RatioEq (variance (outcomeLaw L))
      (ratioAdd (withinScale L 1 (Nat.zero_lt_succ 0)) (betweenScale L 1 (Nat.zero_lt_succ 0))) :=
  ratioEqTrans (ratioEqSymm (varianceAtOne (outcomeLaw L)))
    (conditionalTotalVariance L 1 (Nat.zero_lt_succ 0))

/-- Per-occurrence variance is that of the actual conditioned outcome
    law; no moment agreement is assumed from event agreement alone. -/
theorem occurrenceConditionalVariance {G : Type u} [DecidableEq G]
    (L : Law (G × Nat)) (a : Group G) (ha : occurs a (jointGroups L))
    (hm : 0 < mass a) (hp : 0 < eventCount L.atoms (keyEvent a.key))
    (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateVariance ⟨a.rows, hm⟩ c hc)
      (coordinateVariance (labelConditionalLaw L a.key hp) c hc) := by
  have hM := occurrenceConditionalMass L a ha hp
  have hS := occurrenceConditionalWeighted L a ha hp (fun x : Nat => x)
  have hT := occurrenceConditionalWeighted L a ha hp (fun x : Nat => x * x)
  apply ratioByComponents
  · change mass a * second a - first a * first a =
      totalMass (labelConditionalLaw L a.key hp).atoms *
        secondMoment (labelConditionalLaw L a.key hp).atoms -
      firstMoment (labelConditionalLaw L a.key hp).atoms *
        firstMoment (labelConditionalLaw L a.key hp).atoms
    rw [show second a = secondMoment (labelConditionalLaw L a.key hp).atoms from hT,
      show first a = firstMoment (labelConditionalLaw L a.key hp).atoms from hS, hM]
  · exact congrArg (fun n : Nat => n * (c * c)) (mulCongr hM hM)

end FFBBP.ConditionalMoments
