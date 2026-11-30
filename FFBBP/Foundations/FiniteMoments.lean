import FFBBP.Foundations.FiniteConditioning
import FFBBP.Foundations.FiniteProbability

namespace FFBBP.FiniteLaw

universe u v

open Arithmetic

/-- Reusable finite weighted integration on nonnegative coordinates. -/
def weightedSum {X : Type u} (xs : List (X × Nat)) (f : X → Nat) : Nat :=
  match xs with
  | [] => 0
  | r :: rs => r.2 * f r.1 + weightedSum rs f

def expectation {X : Type u} (L : Law X) (f : X → Nat) : Ratio :=
  ⟨weightedSum L.atoms f, totalMass L.atoms, L.positive⟩

theorem weightedSumCongr {X : Type u} (xs : List (X × Nat)) (f g : X → Nat)
    (h : ∀ x, f x = g x) : weightedSum xs f = weightedSum xs g := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    exact repairAddCongr (congrArg (fun z : Nat => r.2 * z) (h r.1)) ih

theorem weightedSumAppend {X : Type u} (xs ys : List (X × Nat)) (f : X → Nat) :
    weightedSum (xs ++ ys) f = weightedSum xs f + weightedSum ys f := by
  induction xs with
  | nil => exact (Nat.zero_add _).symm
  | cons r rs ih =>
    change r.2 * f r.1 + weightedSum (rs ++ ys) f =
      (r.2 * f r.1 + weightedSum rs f) + weightedSum ys f
    exact (congrArg (fun z : Nat => r.2 * f r.1 + z) ih).trans
      (Nat.add_assoc _ _ _).symm

theorem weightedSumConst {X : Type u} (xs : List (X × Nat)) (c : Nat) :
    weightedSum xs (fun _ => c) = totalMass xs * c := by
  induction xs with
  | nil => exact (Nat.zero_mul c).symm
  | cons r rs ih =>
    exact (repairAddCongr rfl ih).trans (addMul _ _ _).symm

theorem weightedSumAdd {X : Type u} (xs : List (X × Nat)) (f g : X → Nat) :
    weightedSum xs (fun x => f x + g x) = weightedSum xs f + weightedSum xs g := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    calc
      _ = (r.2 * f r.1 + r.2 * g r.1) +
        (weightedSum rs f + weightedSum rs g) :=
        repairAddCongr (repairMulAdd _ _ _) ih
      _ = _ := addFour _ _ _ _

theorem weightedSumMulLeft {X : Type u} (xs : List (X × Nat)) (f : X → Nat) (k : Nat) :
    weightedSum xs (fun x => k * f x) = k * weightedSum xs f := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    calc
      _ = k * (r.2 * f r.1) + k * weightedSum rs f :=
        repairAddCongr (mulSwap _ _ _) ih
      _ = _ := (repairMulAdd _ _ _).symm

theorem weightedSumScale {X : Type u} (xs : List (X × Nat)) (f : X → Nat) (k : Nat) :
    weightedSum (scaleAtoms k xs) f = weightedSum xs f * k := by
  induction xs with
  | nil => exact (Nat.zero_mul k).symm
  | cons r rs ih =>
    calc
      _ = (r.2 * f r.1) * k + weightedSum rs f * k :=
        repairAddCongr (mulRightSwap _ _ _) ih
      _ = _ := (addMul _ _ _).symm

theorem weightedSumMap {X : Type u} {Y : Type v} (xs : List (X × Nat))
    (f : X → Y) (g : Y → Nat) :
    weightedSum (mapAtoms f xs) g = weightedSum xs (fun x => g (f x)) := by
  induction xs with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun n : Nat => r.2 * g (f r.1) + n) ih

private theorem indicatorWeight (b : Bool) (w : Nat) :
    w * selected b 1 = selected b w := by
  cases b with
  | false => rfl
  | true => exact Nat.mul_one w

theorem weightedSumIndicator {X : Type u} (xs : List (X × Nat)) (A : X → Bool) :
    weightedSum xs (fun x => selected (A x) 1) = eventCount xs A := by
  induction xs with
  | nil => rfl
  | cons r rs ih => exact repairAddCongr (indicatorWeight _ _) ih

theorem expectationIndicator {X : Type u} (L : Law X) (A : X → Bool) :
    RatioEq (expectation L (fun x => selected (A x) 1)) (probability L A) :=
  congrArg (fun n : Nat => n * totalMass L.atoms) (weightedSumIndicator _ _)

theorem expectationConst {X : Type u} (L : Law X) (c : Nat) :
    RatioEq (expectation L (fun _ => c)) ⟨c, 1, Nat.zero_lt_succ 0⟩ := by
  change weightedSum L.atoms (fun _ => c) * 1 = c * totalMass L.atoms
  exact (Nat.mul_one _).trans ((weightedSumConst _ _).trans (Nat.mul_comm _ _))

theorem expectationAdd {X : Type u} (L : Law X) (f g : X → Nat) :
    RatioEq (expectation L (fun x => f x + g x))
      (ratioAdd (expectation L f) (expectation L g)) := by
  let R : Ratio := ⟨weightedSum L.atoms f + weightedSum L.atoms g,
    totalMass L.atoms, L.positive⟩
  have h : RatioEq (expectation L (fun x => f x + g x)) R :=
    congrArg (fun n : Nat => n * totalMass L.atoms) (weightedSumAdd _ _ _)
  exact ratioEqTrans h (ratioEqSymm (ratioAddCommon _ _ _ L.positive))

theorem expectationRescale {X : Type u} (L : Law X) (f : X → Nat)
    (k : Nat) (hk : 0 < k) :
    RatioEq (expectation (rescale L k hk) f) (expectation L f) := by
  change weightedSum (scaleAtoms k L.atoms) f * totalMass L.atoms =
    weightedSum L.atoms f * totalMass (scaleAtoms k L.atoms)
  calc
    _ = (weightedSum L.atoms f * k) * totalMass L.atoms :=
      congrArg (fun n : Nat => n * totalMass L.atoms) (weightedSumScale _ _ _)
    _ = weightedSum L.atoms f * (totalMass L.atoms * k) :=
      (mulRightSwap _ _ _).trans (repairMulAssoc _ _ _)
    _ = _ := congrArg (fun n : Nat => weightedSum L.atoms f * n) (scaleMass _ _).symm

theorem expectationPushforward {X : Type u} {Y : Type v} (L : Law X)
    (f : X → Y) (g : Y → Nat) :
    RatioEq (expectation (pushforward L f) g) (expectation L (fun x => g (f x))) := by
  change weightedSum (mapAtoms f L.atoms) g * totalMass L.atoms =
    weightedSum L.atoms (fun x => g (f x)) * totalMass (mapAtoms f L.atoms)
  exact mulCongr (weightedSumMap _ _ _) (mapMass _ _).symm

theorem rowWeightedProduct {X : Type u} {Y : Type v} (x : X) (w : Nat)
    (ys : List (Y × Nat)) (f : X → Nat) (g : Y → Nat) :
    weightedSum (rowAtoms x w ys) (fun z => f z.1 * g z.2) =
      (w * f x) * weightedSum ys g := by
  induction ys with
  | nil => rfl
  | cons r rs ih =>
    exact (repairAddCongr (mulFour _ _ _ _) ih).trans (repairMulAdd _ _ _).symm

theorem weightedSumProduct {X : Type u} {Y : Type v} (xs : List (X × Nat))
    (ys : List (Y × Nat)) (f : X → Nat) (g : Y → Nat) :
    weightedSum (productAtoms xs ys) (fun z => f z.1 * g z.2) =
      weightedSum xs f * weightedSum ys g := by
  induction xs with
  | nil => exact (Nat.zero_mul _).symm
  | cons r rs ih =>
    calc
      _ = weightedSum (rowAtoms r.1 r.2 ys) (fun z => f z.1 * g z.2) +
          weightedSum (productAtoms rs ys) (fun z => f z.1 * g z.2) :=
        weightedSumAppend _ _ _
      _ = (r.2 * f r.1) * weightedSum ys g + weightedSum rs f * weightedSum ys g :=
        repairAddCongr (rowWeightedProduct _ _ _ _ _) ih
      _ = _ := (addMul _ _ _).symm

theorem expectationProduct {X : Type u} {Y : Type v} (L : Law X) (K : Law Y)
    (f : X → Nat) (g : Y → Nat) :
    RatioEq (expectation (product L K) (fun z => f z.1 * g z.2))
      (ratioMul (expectation L f) (expectation K g)) := by
  change weightedSum (productAtoms L.atoms K.atoms) (fun z => f z.1 * g z.2) *
      (totalMass L.atoms * totalMass K.atoms) =
    (weightedSum L.atoms f * weightedSum K.atoms g) * totalMass (productAtoms L.atoms K.atoms)
  exact mulCongr (weightedSumProduct _ _ _ _) (productMass _ _).symm

def firstMoment (xs : List (Nat × Nat)) : Nat := weightedSum xs (fun x => x)

def secondMoment (xs : List (Nat × Nat)) : Nat := weightedSum xs (fun x => x * x)

theorem firstMomentScaleCoordinates (xs : List (Nat × Nat)) (k : Nat) :
    firstMoment (mapAtoms (fun x => k * x) xs) = k * firstMoment xs :=
  (weightedSumMap _ _ _).trans (weightedSumMulLeft _ _ _)

theorem secondMomentScaleCoordinates (xs : List (Nat × Nat)) (k : Nat) :
    secondMoment (mapAtoms (fun x => k * x) xs) = (k * k) * secondMoment xs := by
  calc
    _ = weightedSum xs (fun x => (k * x) * (k * x)) := weightedSumMap _ _ _
    _ = weightedSum xs (fun x => (k * k) * (x * x)) :=
      weightedSumCongr _ _ _ (fun x => mulFour _ _ _ _)
    _ = _ := weightedSumMulLeft _ _ _

/-- Weighted unordered-pair squared gaps. All coordinates and weights
    are natural numbers; gap is the existing symmetric absolute count
    difference. Every summand is nonnegative by construction. -/
def gapSquare (x y : Nat) : Nat :=
  FiniteProbability.gap x y * FiniteProbability.gap x y

def pairGapSum (x : Nat) (xs : List (Nat × Nat)) : Nat :=
  weightedSum xs (gapSquare x)

def pairwiseNumerator : List (Nat × Nat) → Nat
  | [] => 0
  | r :: rs => r.2 * pairGapSum r.1 rs + pairwiseNumerator rs

private theorem gapSymm (a b : Nat) : FiniteProbability.gap a b = FiniteProbability.gap b a :=
  Nat.add_comm (a - b) (b - a)

private theorem gapPlus (x k : Nat) : FiniteProbability.gap x (x + k) = k := by
  change (x - (x + k)) + ((x + k) - x) = k
  calc
    _ = 0 + ((k + x) - x) :=
      repairAddCongr (repairSubSelfAdd x k) (congrArg (fun z : Nat => z - x) (Nat.add_comm x k))
    _ = 0 + k := congrArg (fun z : Nat => 0 + z) (repairSubCancel k x)
    _ = k := Nat.zero_add _

private theorem squareExpansion (a b : Nat) :
    (a + b) * (a + b) = (a * a + a * b) + (a * b + b * b) := by
  calc
    _ = a * (a + b) + b * (a + b) := addMul _ _ _
    _ = (a * a + a * b) + (b * a + b * b) :=
      repairAddCongr (repairMulAdd _ _ _) (repairMulAdd _ _ _)
    _ = _ := congrArg (fun z : Nat => (a * a + a * b) + (z + b * b)) (Nat.mul_comm b a)

private theorem rearrangeGap (a b c : Nat) :
    c + ((a + b) + (a + b)) = a + ((a + b) + (b + c)) := by
  calc
    _ = c + ((a + a) + (b + b)) := congrArg (fun z : Nat => c + z) (addFour _ _ _ _)
    _ = ((a + a) + (b + b)) + c := Nat.add_comm _ _
    _ = (a + a) + ((b + b) + c) := Nat.add_assoc _ _ _
    _ = (a + a) + (b + (b + c)) := congrArg (fun z : Nat => (a + a) + z) (Nat.add_assoc _ _ _)
    _ = a + (a + (b + (b + c))) := Nat.add_assoc _ _ _
    _ = _ := congrArg (fun z : Nat => a + z) (Nat.add_assoc a b (b + c)).symm

private theorem gapSquarePlus (x k : Nat) :
    gapSquare x (x + k) + (x * (x + k) + x * (x + k)) =
      x * x + (x + k) * (x + k) := by
  have hg : gapSquare x (x + k) = k * k := congrArg (fun n : Nat => n * n) (gapPlus x k)
  calc
    _ = k * k + ((x * x + x * k) + (x * x + x * k)) :=
      repairAddCongr hg (repairAddCongr (repairMulAdd _ _ _) (repairMulAdd _ _ _))
    _ = x * x + ((x * x + x * k) + (x * k + k * k)) := rearrangeGap _ _ _
    _ = _ := congrArg (fun z : Nat => x * x + z) (squareExpansion x k).symm

/-- Exact pairwise square identity, without signed subtraction. -/
theorem gapSquareIdentity (x y : Nat) :
    gapSquare x y + (x * y + x * y) = x * x + y * y := by
  cases Nat.le_total x y with
  | inl h =>
    obtain ⟨k, hk⟩ := Nat.le.dest h
    exact Eq.mp (congrArg (fun z : Nat => gapSquare x z + (x * z + x * z) =
      x * x + z * z) hk) (gapSquarePlus x k)
  | inr h =>
    obtain ⟨k, hk⟩ := Nat.le.dest h
    have hh : gapSquare y x + (y * x + y * x) = y * y + x * x :=
      Eq.mp (congrArg (fun z : Nat => gapSquare y z + (y * z + y * z) =
        y * y + z * z) hk) (gapSquarePlus y k)
    calc
      _ = gapSquare y x + (y * x + y * x) :=
        repairAddCongr (congrArg (fun n : Nat => n * n) (gapSymm x y))
          (repairAddCongr (Nat.mul_comm _ _) (Nat.mul_comm _ _))
      _ = y * y + x * x := hh
      _ = _ := Nat.add_comm _ _

/-- Sum the pairwise square identity against every tail weight. -/
theorem pairGapMomentIdentity (x : Nat) (xs : List (Nat × Nat)) :
    pairGapSum x xs + (x * firstMoment xs + x * firstMoment xs) =
      totalMass xs * (x * x) + secondMoment xs := by
  have hm : weightedSum xs (fun y => x * y) = x * firstMoment xs :=
    weightedSumMulLeft _ _ _
  calc
    _ = weightedSum xs (gapSquare x) +
        (weightedSum xs (fun y => x * y) + weightedSum xs (fun y => x * y)) :=
      repairAddCongr rfl (repairAddCongr hm.symm hm.symm)
    _ = weightedSum xs (gapSquare x) + weightedSum xs (fun y => x * y + x * y) :=
      congrArg (fun z : Nat => weightedSum xs (gapSquare x) + z) (weightedSumAdd _ _ _).symm
    _ = weightedSum xs (fun y => gapSquare x y + (x * y + x * y)) :=
      (weightedSumAdd _ _ _).symm
    _ = weightedSum xs (fun y => x * x + y * y) :=
      weightedSumCongr _ _ _ (gapSquareIdentity x)
    _ = weightedSum xs (fun _ => x * x) + weightedSum xs (fun y => y * y) :=
      weightedSumAdd _ _ _
    _ = _ := repairAddCongr (weightedSumConst _ _) rfl

private theorem rearrangeSix (a b c d e f : Nat) :
    (a + (b + (c + d))) + (e + f) = ((a + c) + (d + e)) + (b + f) := by
  calc
    _ = ((a + b) + (c + d)) + (e + f) :=
      congrArg (fun z : Nat => z + (e + f)) (Nat.add_assoc _ _ _).symm
    _ = ((a + c) + (b + d)) + (e + f) :=
      congrArg (fun z : Nat => z + (e + f)) (addFour _ _ _ _)
    _ = (a + c) + ((b + d) + (e + f)) := Nat.add_assoc _ _ _
    _ = (a + c) + ((d + b) + (e + f)) :=
      congrArg (fun z : Nat => (a + c) + (z + (e + f))) (Nat.add_comm b d)
    _ = (a + c) + ((d + e) + (b + f)) := congrArg (fun z : Nat => (a + c) + z) (addFour _ _ _ _)
    _ = _ := (Nat.add_assoc _ _ _).symm

private theorem collectRaw (a b c d : Nat) :
    (a + b) + (c + d) = (a + (c + b)) + d := by
  calc
    _ = a + (b + (c + d)) := Nat.add_assoc _ _ _
    _ = a + ((b + c) + d) := congrArg (fun z : Nat => a + z) (Nat.add_assoc _ _ _).symm
    _ = a + ((c + b) + d) := congrArg (fun z : Nat => a + (z + d)) (Nat.add_comm b c)
    _ = _ := (Nat.add_assoc _ _ _).symm

/-- B10B.04: exact weighted pairwise-square identity. The proof
    derives the moment order rather than taking it as a premise. -/
theorem weightedMomentIdentity (xs : List (Nat × Nat)) :
    totalMass xs * secondMoment xs =
      firstMoment xs * firstMoment xs + pairwiseNumerator xs := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    let x := r.1
    let w := r.2
    let m := totalMass rs
    let s := firstMoment rs
    let t := secondMoment rs
    let g := pairGapSum x rs
    let d := pairwiseNumerator rs
    change (w + m) * (w * (x * x) + t) =
      (w * x + s) * (w * x + s) + (w * g + d)
    have hc : w * (m * (x * x) + t) = w * g + ((w * x) * s + (w * x) * s) := by
      calc
        _ = w * (g + (x * s + x * s)) :=
          congrArg (fun z : Nat => w * z) (pairGapMomentIdentity x rs).symm
        _ = w * g + w * (x * s + x * s) := repairMulAdd _ _ _
        _ = w * g + (w * (x * s) + w * (x * s)) :=
          congrArg (fun z : Nat => w * g + z) (repairMulAdd _ _ _)
        _ = _ := congrArg (fun z : Nat => w * g + z)
          (repairAddCongr (repairMulAssoc _ _ _).symm (repairMulAssoc _ _ _).symm)
    have hsq : w * (w * (x * x)) = (w * x) * (w * x) :=
      (repairMulAssoc _ _ _).symm.trans (mulFour _ _ _ _)
    calc
      _ = w * (w * (x * x) + t) + m * (w * (x * x) + t) := addMul _ _ _
      _ = (w * (w * (x * x)) + w * t) + (m * (w * (x * x)) + m * t) :=
        repairAddCongr (repairMulAdd _ _ _) (repairMulAdd _ _ _)
      _ = ((w * x) * (w * x) + w * t) + (w * (m * (x * x)) + m * t) :=
        repairAddCongr (repairAddCongr hsq rfl)
          (repairAddCongr (mulSwap _ _ _) rfl)
      _ = ((w * x) * (w * x) + (w * (m * (x * x)) + w * t)) + m * t :=
        collectRaw _ _ _ _
      _ = ((w * x) * (w * x) + w * (m * (x * x) + t)) + m * t :=
        congrArg (fun z : Nat => ((w * x) * (w * x) + z) + m * t) (repairMulAdd _ _ _).symm
      _ = ((w * x) * (w * x) + (w * g + ((w * x) * s + (w * x) * s))) + (s * s + d) :=
        repairAddCongr (congrArg (fun z : Nat => (w * x) * (w * x) + z) hc) ih
      _ = (((w * x) * (w * x) + (w * x) * s) + ((w * x) * s + s * s)) + (w * g + d) :=
        rearrangeSix _ _ _ _ _ _
      _ = _ := congrArg (fun z : Nat => z + (w * g + d)) (squareExpansion _ _).symm

theorem weightedMomentOrder (xs : List (Nat × Nat)) :
    firstMoment xs * firstMoment xs ≤ totalMass xs * secondMoment xs :=
  Nat.le_trans (Nat.le_add_right _ _) (Nat.le_of_eq (weightedMomentIdentity xs).symm)

def varianceNumerator (xs : List (Nat × Nat)) : Nat :=
  totalMass xs * secondMoment xs - firstMoment xs * firstMoment xs

/-- The subtraction is exact, with an independently derived order. -/
theorem varianceNumeratorPairwise (xs : List (Nat × Nat)) :
    varianceNumerator xs = pairwiseNumerator xs := by
  change totalMass xs * secondMoment xs - firstMoment xs * firstMoment xs = pairwiseNumerator xs
  calc
    _ = (firstMoment xs * firstMoment xs + pairwiseNumerator xs) -
      firstMoment xs * firstMoment xs :=
      congrArg (fun z : Nat => z - firstMoment xs * firstMoment xs) (weightedMomentIdentity xs)
    _ = (pairwiseNumerator xs + firstMoment xs * firstMoment xs) -
      firstMoment xs * firstMoment xs :=
      congrArg (fun z : Nat => z - firstMoment xs * firstMoment xs) (Nat.add_comm _ _)
    _ = _ := repairSubCancel _ _

def variance (L : Law Nat) : Ratio :=
  ⟨varianceNumerator L.atoms, totalMass L.atoms * totalMass L.atoms,
    Nat.mul_pos L.positive L.positive⟩

theorem variancePairwise (L : Law Nat) :
    RatioEq (variance L)
      ⟨pairwiseNumerator L.atoms, totalMass L.atoms * totalMass L.atoms,
        Nat.mul_pos L.positive L.positive⟩ :=
  congrArg (fun z : Nat => z * (totalMass L.atoms * totalMass L.atoms))
    (varianceNumeratorPairwise _)

theorem varianceNonnegative (L : Law Nat) : RatioLE zeroRatio (variance L) := by
  change 0 * (totalMass L.atoms * totalMass L.atoms) ≤ varianceNumerator L.atoms * 1
  exact Eq.mp (congrArg (fun z : Nat => z ≤ varianceNumerator L.atoms * 1) (Nat.zero_mul _).symm)
    (Nat.zero_le _)

/-- Exact common rational coordinate scale, X = coordinate / c.
    The numerator is unchanged; variance denominator scales by c^2. -/
def coordinateMean (L : Law Nat) (c : Nat) (hc : 0 < c) : Ratio :=
  ⟨firstMoment L.atoms, totalMass L.atoms * c, Nat.mul_pos L.positive hc⟩

def coordinateVariance (L : Law Nat) (c : Nat) (hc : 0 < c) : Ratio :=
  ⟨varianceNumerator L.atoms, (totalMass L.atoms * totalMass L.atoms) * (c * c),
    Nat.mul_pos (Nat.mul_pos L.positive L.positive) (Nat.mul_pos hc hc)⟩

theorem coordinateMeanScale (L : Law Nat) (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateMean L c hc)
      (ratioMul (expectation L (fun x => x)) ⟨1, c, hc⟩) := by
  change firstMoment L.atoms * (totalMass L.atoms * c) =
    (firstMoment L.atoms * 1) * (totalMass L.atoms * c)
  exact mulCongr (Nat.mul_one _).symm rfl

theorem coordinateVarianceScale (L : Law Nat) (c : Nat) (hc : 0 < c) :
    RatioEq (coordinateVariance L c hc)
      (ratioMul (variance L) ⟨1, c * c, Nat.mul_pos hc hc⟩) := by
  change varianceNumerator L.atoms * ((totalMass L.atoms * totalMass L.atoms) * (c * c)) =
    (varianceNumerator L.atoms * 1) * ((totalMass L.atoms * totalMass L.atoms) * (c * c))
  exact mulCongr (Nat.mul_one _).symm rfl

end FFBBP.FiniteLaw
