import FFBBP.Foundations.ConditionalGroups

namespace FFBBP.ConditionalScales

open FiniteLaw
open FiniteLaw.Arithmetic
open ConditionalGroups

universe u

def mass {G : Type u} (a : Group G) : Nat := totalMass a.rows
def first {G : Type u} (a : Group G) : Nat := firstMoment a.rows
def second {G : Type u} (a : Group G) : Nat := secondMoment a.rows
def varNum {G : Type u} (a : Group G) : Nat := varianceNumerator a.rows

/-- A null group contributes a factor one, never a zero denominator. -/
def factor {G : Type u} (a : Group G) : Nat :=
  if 0 < mass a then mass a else 1

theorem factorPositiveCase {G : Type u} (a : Group G) (h : 0 < mass a) :
    factor a = mass a := ite_eq_left h

theorem factorZeroCase {G : Type u} (a : Group G) (h : mass a = 0) :
    factor a = 1 :=
  ite_eq_right (fun hp => Nat.not_lt_zero 0
    (Eq.mp (congrArg (fun n : Nat => 0 < n) h) hp))

theorem factorPositive {G : Type u} (a : Group G) : 0 < factor a := by
  cases (inferInstance : Decidable (0 < mass a)) with
  | isTrue h =>
    exact Eq.mp (congrArg (fun n : Nat => 0 < n) (factorPositiveCase a h).symm) h
  | isFalse h =>
    exact Eq.mp (congrArg (fun n : Nat => 0 < n)
      (show factor a = 1 from ite_eq_right h).symm) (Nat.zero_lt_succ 0)

def commonScale {G : Type u} : List (Group G) → Nat
  | [] => 1
  | a :: as => factor a * commonScale as

theorem commonScalePositive {G : Type u} (gs : List (Group G)) :
    0 < commonScale gs := by
  induction gs with
  | nil => exact Nat.zero_lt_succ 0
  | cons a as ih => exact Nat.mul_pos (factorPositive a) ih

structure ScaledGroup (G : Type u) where
  group : Group G
  coeff : Nat

def multiplyCoeffs {G : Type u} (k : Nat) :
    List (ScaledGroup G) → List (ScaledGroup G)
  | [] => []
  | a :: as => ⟨a.group, k * a.coeff⟩ :: multiplyCoeffs k as

def scaledGroups {G : Type u} : List (Group G) → List (ScaledGroup G)
  | [] => []
  | a :: as =>
    ⟨a, commonScale as⟩ :: multiplyCoeffs (factor a) (scaledGroups as)

def eraseGroups {G : Type u} : List (ScaledGroup G) → List (Group G)
  | [] => []
  | a :: as => a.group :: eraseGroups as

def coeffInvariant {G : Type u} (D : Nat) : List (ScaledGroup G) → Prop
  | [] => True
  | a :: as => 0 < a.coeff ∧ a.coeff * factor a.group = D ∧ coeffInvariant D as

def scaledOccurs {G : Type u} (a : ScaledGroup G) : List (ScaledGroup G) → Prop
  | [] => False
  | b :: bs => a = b ∨ scaledOccurs a bs

theorem eraseMultiplyCoeffs {G : Type u} (k : Nat) (xs : List (ScaledGroup G)) :
    eraseGroups (multiplyCoeffs k xs) = eraseGroups xs := by
  induction xs with
  | nil => rfl
  | cons a as ih =>
    exact congrArg (fun gs : List (Group G) => a.group :: gs) ih

theorem eraseScaledGroups {G : Type u} (gs : List (Group G)) :
    eraseGroups (scaledGroups gs) = gs := by
  induction gs with
  | nil => rfl
  | cons a as ih =>
    exact congrArg (fun tail : List (Group G) => a :: tail)
      ((eraseMultiplyCoeffs (factor a) (scaledGroups as)).trans ih)

theorem multiplyCoeffsInvariant {G : Type u} (k D : Nat) (hk : 0 < k)
    (xs : List (ScaledGroup G)) (h : coeffInvariant D xs) :
    coeffInvariant (k * D) (multiplyCoeffs k xs) := by
  induction xs with
  | nil => exact True.intro
  | cons a as ih =>
    exact ⟨Nat.mul_pos hk h.1,
      (repairMulAssoc k a.coeff (factor a.group)).trans
        (congrArg (fun n : Nat => k * n) h.2.1),
      ih h.2.2⟩

/-- D05: each actual row has a positive product-of-other-factors witness. -/
theorem scaledGroupsInvariant {G : Type u} (gs : List (Group G)) :
    coeffInvariant (commonScale gs) (scaledGroups gs) := by
  induction gs with
  | nil => exact True.intro
  | cons a as ih =>
    exact ⟨commonScalePositive as, Nat.mul_comm (commonScale as) (factor a),
      multiplyCoeffsInvariant (factor a) (commonScale as) (factorPositive a)
        (scaledGroups as) ih⟩

theorem occurrenceInvariant {G : Type u} (D : Nat) (a : ScaledGroup G)
    (xs : List (ScaledGroup G)) (h : coeffInvariant D xs) (ha : scaledOccurs a xs) :
    0 < a.coeff ∧ a.coeff * factor a.group = D := by
  induction xs with
  | nil => exact False.elim ha
  | cons b bs ih =>
    cases ha with
    | inl he =>
      subst a
      exact ⟨h.1, h.2.1⟩
    | inr ht => exact ih h.2.2 ht

theorem eraseOccurrence {G : Type u} (a : ScaledGroup G)
    (xs : List (ScaledGroup G)) (ha : scaledOccurs a xs) :
    occurs a.group (eraseGroups xs) := by
  induction xs with
  | nil => exact False.elim ha
  | cons b bs ih =>
    cases ha with
    | inl he => exact Or.inl (congrArg (fun q : ScaledGroup G => q.group) he)
    | inr ht => exact Or.inr (ih ht)

theorem positiveCoeffMass {G : Type u} (a : ScaledGroup G) (D : Nat)
    (h : a.coeff * factor a.group = D) (hm : 0 < mass a.group) :
    a.coeff * mass a.group = D :=
  (congrArg (fun n : Nat => a.coeff * n) (factorPositiveCase a.group hm).symm).trans h

def meanCoordinate {G : Type u} (a : ScaledGroup G) : Nat :=
  a.coeff * first a.group

def meanAtoms {G : Type u} : List (ScaledGroup G) → List (Nat × Nat)
  | [] => []
  | a :: as => (meanCoordinate a, mass a.group) :: meanAtoms as

theorem nullMeanCoordinate {G : Type u} (a : ScaledGroup G)
    (h : mass a.group = 0) : meanCoordinate a = 0 :=
  (congrArg (fun n : Nat => a.coeff * n) (zeroMassMoments a.group.rows h).1).trans
    (Nat.mul_zero a.coeff)

theorem meanAtomsMass {G : Type u} (xs : List (ScaledGroup G)) :
    totalMass (meanAtoms xs) = groupMass (eraseGroups xs) := by
  induction xs with
  | nil => rfl
  | cons a as ih => exact repairAddCongr rfl ih

/-- Reusable cross multiplication for a positive common coordinate scale. -/
theorem scaledMeanCross (s d m c : Nat) :
    (d * s) * (m * c) = s * (m * (d * c)) := by
  calc
    _ = d * (s * (m * c)) := repairMulAssoc _ _ _
    _ = s * (d * (m * c)) := mulSwap _ _ _
    _ = s * (m * (d * c)) :=
      congrArg (fun n : Nat => s * n) (mulSwap d m c)

theorem rowMeanRatio {G : Type u} (a : ScaledGroup G) (D c : Nat)
    (hD : 0 < D) (hc : 0 < c) (hm : 0 < mass a.group)
    (h : a.coeff * factor a.group = D) :
    RatioEq (⟨meanCoordinate a, D * c, Nat.mul_pos hD hc⟩ : Ratio)
      (coordinateMean ⟨a.group.rows, hm⟩ c hc) := by
  change (a.coeff * first a.group) * (mass a.group * c) =
    first a.group * (D * c)
  calc
    _ = ((a.coeff * first a.group) * mass a.group) * c :=
      (repairMulAssoc _ _ _).symm
    _ = ((a.coeff * mass a.group) * first a.group) * c :=
      congrArg (fun n : Nat => n * c) (mulRightSwap _ _ _)
    _ = (D * first a.group) * c :=
      congrArg (fun n : Nat => (n * first a.group) * c) (positiveCoeffMass a D h hm)
    _ = (first a.group * D) * c :=
      congrArg (fun n : Nat => n * c) (Nat.mul_comm _ _)
    _ = _ := repairMulAssoc _ _ _

theorem rowMeanWeighted {G : Type u} (a : ScaledGroup G) (D : Nat)
    (h : a.coeff * factor a.group = D) :
    mass a.group * meanCoordinate a = D * first a.group := by
  cases Nat.eq_zero_or_pos (mass a.group) with
  | inl hm =>
    have hs : first a.group = 0 := (zeroMassMoments a.group.rows hm).1
    calc
      _ = 0 * meanCoordinate a := congrArg (fun n : Nat => n * meanCoordinate a) hm
      _ = 0 := Nat.zero_mul _
      _ = D * 0 := (Nat.mul_zero D).symm
      _ = _ := congrArg (fun n : Nat => D * n) hs.symm
  | inr hm =>
    change mass a.group * (a.coeff * first a.group) = D * first a.group
    calc
      _ = a.coeff * (mass a.group * first a.group) := mulSwap _ _ _
      _ = (a.coeff * mass a.group) * first a.group := (repairMulAssoc _ _ _).symm
      _ = _ := congrArg (fun n : Nat => n * first a.group) (positiveCoeffMass a D h hm)

theorem meanAtomsFirst {G : Type u} (D : Nat) (xs : List (ScaledGroup G))
    (h : coeffInvariant D xs) :
    firstMoment (meanAtoms xs) = D * groupFirst (eraseGroups xs) := by
  induction xs with
  | nil => rfl
  | cons a as ih =>
    change mass a.group * meanCoordinate a + firstMoment (meanAtoms as) =
      D * (first a.group + groupFirst (eraseGroups as))
    exact (repairAddCongr (rowMeanWeighted a D h.2.1) (ih h.2.2)).trans
      (repairMulAdd D (first a.group) (groupFirst (eraseGroups as))).symm

def jointGroups {G : Type u} [DecidableEq G] (L : Law (G × Nat)) : List (Group G) :=
  groupRows L.atoms

def jointScale {G : Type u} [DecidableEq G] (L : Law (G × Nat)) : Nat :=
  commonScale (jointGroups L)

def jointScaled {G : Type u} [DecidableEq G] (L : Law (G × Nat)) : List (ScaledGroup G) :=
  scaledGroups (jointGroups L)

def outcomeLaw {G : Type u} (L : Law (G × Nat)) : Law Nat :=
  pushforward L (fun z => z.2)

theorem outcomeMass {G : Type u} (L : Law (G × Nat)) :
    totalMass (outcomeLaw L).atoms = totalMass L.atoms :=
  mapMass (fun z : G × Nat => z.2) L.atoms

theorem jointMeanMass {G : Type u} [DecidableEq G] (L : Law (G × Nat)) :
    totalMass (meanAtoms (jointScaled L)) = totalMass L.atoms :=
  (meanAtomsMass (jointScaled L)).trans
    ((congrArg groupMass (eraseScaledGroups (jointGroups L))).trans
      (groupMassAccounting L.atoms))

def meanLaw {G : Type u} [DecidableEq G] (L : Law (G × Nat)) : Law Nat :=
  ⟨meanAtoms (jointScaled L),
    Eq.mp (congrArg (fun n : Nat => 0 < n) (jointMeanMass L).symm) L.positive⟩

theorem jointMeanFirst {G : Type u} [DecidableEq G] (L : Law (G × Nat)) :
    firstMoment (meanLaw L).atoms = jointScale L * firstMoment (outcomeLaw L).atoms :=
  (meanAtomsFirst (jointScale L) (jointScaled L) (scaledGroupsInvariant (jointGroups L))).trans
    (congrArg (fun n : Nat => jointScale L * n)
      ((congrArg groupFirst (eraseScaledGroups (jointGroups L))).trans
        (groupFirstAccounting L.atoms)))

/-- D07: the actual mean-coordinate law satisfies the finite tower identity. -/
theorem meanTower {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateMean (meanLaw L) (jointScale L * c)
      (Nat.mul_pos (commonScalePositive (jointGroups L)) hc))
      (coordinateMean (outcomeLaw L) c hc) := by
  let s := firstMoment (outcomeLaw L).atoms
  let M := totalMass L.atoms
  let D := jointScale L
  change firstMoment (meanLaw L).atoms * (totalMass (outcomeLaw L).atoms * c) =
    s * (totalMass (meanLaw L).atoms * (D * c))
  calc
    _ = (D * s) * (M * c) :=
      mulCongr (jointMeanFirst L) (congrArg (fun n : Nat => n * c) (outcomeMass L))
    _ = s * (M * (D * c)) := scaledMeanCross s D M c
    _ = _ := congrArg (fun n : Nat => s * (n * (D * c))) (jointMeanMass L).symm

/-- Exact per-occurrence raw weighted-integral bridge to the accepted
    label conditioning constructor. -/
theorem occurrenceConditionalWeighted {G : Type u} [DecidableEq G]
    (L : Law (G × Nat)) (a : Group G) (ha : occurs a (jointGroups L))
    (hp : 0 < eventCount L.atoms (keyEvent a.key)) (f : Nat → Nat) :
    weightedSum a.rows f = weightedSum (labelConditionalLaw L a.key hp).atoms f := by
  have he : lookupRows a.key (jointGroups L) = a.rows :=
    lookupOccurrence a (jointGroups L) (groupedUnique L.atoms) ha
  exact (congrArg (fun rows : List (Nat × Nat) => weightedSum rows f) he.symm).trans
    ((lookupWeightedRestriction a.key L.atoms f).trans
      (weightedSumMap (restrictAtoms (keyEvent a.key) L.atoms) (fun z : G × Nat => z.2) f).symm)

theorem occurrenceConditionalMass {G : Type u} [DecidableEq G]
    (L : Law (G × Nat)) (a : Group G) (ha : occurs a (jointGroups L))
    (hp : 0 < eventCount L.atoms (keyEvent a.key)) :
    mass a = totalMass (labelConditionalLaw L a.key hp).atoms :=
  ((congrArg totalMass (lookupOccurrence a (jointGroups L) (groupedUnique L.atoms) ha)).symm).trans
    (groupConditionalMass L a.key hp).symm

theorem occurrenceLabelProbability {G : Type u} [DecidableEq G]
    (L : Law (G × Nat)) (a : Group G) (ha : occurs a (jointGroups L)) :
    RatioEq (⟨mass a, totalMass L.atoms, L.positive⟩ : Ratio) (probability L (keyEvent a.key)) := by
  change mass a * totalMass L.atoms = eventCount L.atoms (keyEvent a.key) * totalMass L.atoms
  exact congrArg (fun n : Nat => n * totalMass L.atoms)
    ((congrArg totalMass (lookupOccurrence a (jointGroups L) (groupedUnique L.atoms) ha)).symm.trans
      (lookupMass a.key L.atoms))

theorem occurrenceMeanCoordinate {G : Type u} [DecidableEq G]
    (L : Law (G × Nat)) (a : ScaledGroup G) (ha : scaledOccurs a (jointScaled L))
    (hm : 0 < mass a.group) (hp : 0 < eventCount L.atoms (keyEvent a.group.key))
    (c : Nat) (hc : 0 < c) :
    RatioEq (⟨meanCoordinate a, jointScale L * c,
      Nat.mul_pos (commonScalePositive (jointGroups L)) hc⟩ : Ratio)
      (coordinateMean (labelConditionalLaw L a.group.key hp) c hc) := by
  have inv := occurrenceInvariant (jointScale L) a (jointScaled L)
    (scaledGroupsInvariant (jointGroups L)) ha
  have hg : occurs a.group (jointGroups L) :=
    Eq.mp (congrArg (fun gs : List (Group G) => occurs a.group gs)
      (eraseScaledGroups (jointGroups L))) (eraseOccurrence a (jointScaled L) ha)
  have he : RatioEq (coordinateMean ⟨a.group.rows, hm⟩ c hc)
      (coordinateMean (labelConditionalLaw L a.group.key hp) c hc) := by
    change first a.group * (totalMass (labelConditionalLaw L a.group.key hp).atoms * c) =
      firstMoment (labelConditionalLaw L a.group.key hp).atoms * (mass a.group * c)
    exact mulCongr (occurrenceConditionalWeighted L a.group hg hp (fun x : Nat => x))
      (congrArg (fun n : Nat => n * c) (occurrenceConditionalMass L a.group hg hp).symm)
  exact ratioEqTrans
    (rowMeanRatio a (jointScale L) c (commonScalePositive (jointGroups L)) hc hm inv.2) he

/-- Independent semantic fold: probability times the actual normalized
    conditional mean. No ratio is constructed for a null group. -/
def meanTerm {G : Type u} (M : Nat) (hM : 0 < M) (c : Nat) (hc : 0 < c)
    (a : Group G) : Ratio :=
  if h : 0 < mass a then
    ratioMul ⟨mass a, M, hM⟩ (coordinateMean ⟨a.rows, h⟩ c hc)
  else zeroRatio

def meanFold {G : Type u} (M : Nat) (hM : 0 < M) (c : Nat) (hc : 0 < c) :
    List (Group G) → Ratio
  | [] => zeroRatio
  | a :: as => ratioAdd (meanTerm M hM c hc a) (meanFold M hM c hc as)

theorem meanTermCommon {G : Type u} (M : Nat) (hM : 0 < M)
    (c : Nat) (hc : 0 < c) (a : Group G) :
    RatioEq (meanTerm M hM c hc a) ⟨first a, M * c, Nat.mul_pos hM hc⟩ := by
  cases Nat.eq_zero_or_pos (mass a) with
  | inl hm =>
    have hn : ¬ 0 < mass a := fun hp => Nat.not_lt_zero 0
      (Eq.mp (congrArg (fun n : Nat => 0 < n) hm) hp)
    rw [meanTerm, dite_eq_right hn]
    change 0 * (M * c) = first a * 1
    exact (Nat.zero_mul _).trans
      ((congrArg (fun n : Nat => n * 1) (zeroMassMoments a.rows hm).1).trans
        (Nat.zero_mul 1)).symm
  | inr hm =>
    rw [meanTerm, dite_eq_left hm]
    change (mass a * first a) * (M * c) = first a * (M * (mass a * c))
    exact scaledMeanCross (first a) (mass a) M c

theorem meanFoldCommon {G : Type u} (M : Nat) (hM : 0 < M)
    (c : Nat) (hc : 0 < c) (gs : List (Group G)) :
    RatioEq (meanFold M hM c hc gs) ⟨groupFirst gs, M * c, Nat.mul_pos hM hc⟩ := by
  induction gs with
  | nil =>
    change 0 * (M * c) = 0 * 1
    exact (Nat.zero_mul _).trans (Nat.zero_mul 1).symm
  | cons a as ih =>
    exact ratioEqTrans (ratioAddCongr (meanTermCommon M hM c hc a) ih)
      (ratioAddCommon (first a) (groupFirst as) (M * c) (Nat.mul_pos hM hc))

theorem semanticTower {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) :
    RatioEq (meanFold (totalMass L.atoms) L.positive c hc (jointGroups L))
      (coordinateMean (outcomeLaw L) c hc) := by
  have h : RatioEq
      (⟨groupFirst (jointGroups L), totalMass L.atoms * c, Nat.mul_pos L.positive hc⟩ : Ratio)
      (coordinateMean (outcomeLaw L) c hc) := by
    change groupFirst (jointGroups L) * (totalMass (outcomeLaw L).atoms * c) =
      firstMoment (outcomeLaw L).atoms * (totalMass L.atoms * c)
    exact mulCongr (groupFirstAccounting L.atoms)
      (congrArg (fun n : Nat => n * c) (outcomeMass L))
  exact ratioEqTrans (meanFoldCommon (totalMass L.atoms) L.positive c hc (jointGroups L)) h

theorem meanLawSemanticTower {G : Type u} [DecidableEq G] (L : Law (G × Nat))
    (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateMean (meanLaw L) (jointScale L * c)
      (Nat.mul_pos (commonScalePositive (jointGroups L)) hc))
      (meanFold (totalMass L.atoms) L.positive c hc (jointGroups L)) :=
  ratioEqTrans (meanTower L c hc) (ratioEqSymm (semanticTower L c hc))

end FFBBP.ConditionalScales
