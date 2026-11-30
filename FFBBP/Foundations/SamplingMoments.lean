import FFBBP.Foundations.FiniteMoments
import FFBBP.Foundations.SamplingArithmetic

namespace FFBBP.SamplingMoments

open FiniteLaw
open FiniteLaw.Arithmetic
open SamplingArithmetic

universe u v w

/-- Sum of independent finite natural-coordinate variables. -/
def sumLaw (L K : Law Nat) : Law Nat :=
  pushforward (product L K) (fun z => z.1 + z.2)

theorem sumLawMass (L K : Law Nat) :
    totalMass (sumLaw L K).atoms = totalMass L.atoms * totalMass K.atoms :=
  (mapMass _ _).trans (productMass _ _)

private theorem weightedLeft {X : Type u} {Y : Type v}
    (xs : List (X × Nat)) (ys : List (Y × Nat)) (f : X → Nat) :
    weightedSum (productAtoms xs ys) (fun z => f z.1) =
      weightedSum xs f * totalMass ys := by
  calc
    _ = weightedSum (productAtoms xs ys) (fun z => f z.1 * (1 : Nat)) :=
      weightedSumCongr _ _ _ (fun z => (Nat.mul_one (f z.1)).symm)
    _ = weightedSum xs f * weightedSum ys (fun _ => 1) :=
      weightedSumProduct xs ys f (fun _ => 1)
    _ = _ := congrArg (fun n : Nat => weightedSum xs f * n)
      ((weightedSumConst ys 1).trans (Nat.mul_one _))

private theorem weightedRight {X : Type u} {Y : Type v}
    (xs : List (X × Nat)) (ys : List (Y × Nat)) (g : Y → Nat) :
    weightedSum (productAtoms xs ys) (fun z => g z.2) =
      totalMass xs * weightedSum ys g := by
  calc
    _ = weightedSum (productAtoms xs ys) (fun z => (1 : Nat) * g z.2) :=
      weightedSumCongr _ _ _ (fun z => (Nat.one_mul (g z.2)).symm)
    _ = weightedSum xs (fun _ => 1) * weightedSum ys g :=
      weightedSumProduct xs ys (fun _ => 1) g
    _ = _ := congrArg (fun n : Nat => n * weightedSum ys g)
      ((weightedSumConst xs 1).trans (Nat.mul_one _))

/-- C04: first moment of the actual independent-sum construction. -/
theorem sumLawFirstMoment (L K : Law Nat) :
    firstMoment (sumLaw L K).atoms =
      firstMoment L.atoms * totalMass K.atoms +
      totalMass L.atoms * firstMoment K.atoms := by
  calc
    _ = weightedSum (productAtoms L.atoms K.atoms) (fun z => z.1 + z.2) :=
      weightedSumMap _ _ _
    _ = weightedSum (productAtoms L.atoms K.atoms) (fun z => z.1) +
        weightedSum (productAtoms L.atoms K.atoms) (fun z => z.2) :=
      weightedSumAdd _ _ _
    _ = _ := repairAddCongr
      (weightedLeft L.atoms K.atoms (fun x : Nat => x))
      (weightedRight L.atoms K.atoms (fun x : Nat => x))

theorem sumLawSecondMoment (L K : Law Nat) :
    secondMoment (sumLaw L K).atoms =
      (secondMoment L.atoms * totalMass K.atoms +
        (firstMoment L.atoms * firstMoment K.atoms +
         firstMoment L.atoms * firstMoment K.atoms)) +
        totalMass L.atoms * secondMoment K.atoms := by
  let rows := productAtoms L.atoms K.atoms
  let f : Nat × Nat → Nat := fun z => z.1 * z.1
  let g : Nat × Nat → Nat := fun z => z.1 * z.2
  let h : Nat × Nat → Nat := fun z => z.2 * z.2
  have hc : weightedSum rows g = firstMoment L.atoms * firstMoment K.atoms :=
    weightedSumProduct _ _ (fun x => x) (fun x => x)
  calc
    _ = weightedSum rows (fun z => (z.1 + z.2) * (z.1 + z.2)) :=
      weightedSumMap _ _ _
    _ = weightedSum rows (fun z => (f z + (g z + g z)) + h z) :=
      weightedSumCongr _ _ _ (fun z => squareSum z.1 z.2)
    _ = weightedSum rows (fun z => f z + (g z + g z)) + weightedSum rows h :=
      weightedSumAdd _ _ _
    _ = (weightedSum rows f + weightedSum rows (fun z => g z + g z)) +
        weightedSum rows h :=
      repairAddCongr (weightedSumAdd _ _ _) rfl
    _ = (weightedSum rows f + (weightedSum rows g + weightedSum rows g)) +
        weightedSum rows h :=
      repairAddCongr (repairAddCongr rfl (weightedSumAdd _ _ _)) rfl
    _ = _ := repairAddCongr
      (repairAddCongr
        (weightedLeft L.atoms K.atoms (fun x : Nat => x * x))
        (repairAddCongr hc hc))
      (weightedRight L.atoms K.atoms (fun x : Nat => x * x))

/-- C06: exact raw variance addition for the independent sum.
    The input variance order is a theorem for every weighted list. -/
theorem sumLawVarianceNumerator (L K : Law Nat) :
    varianceNumerator (sumLaw L K).atoms =
      (totalMass K.atoms * totalMass K.atoms) * varianceNumerator L.atoms +
      (totalMass L.atoms * totalMass L.atoms) * varianceNumerator K.atoms := by
  let a := totalMass L.atoms
  let b := totalMass K.atoms
  let s := firstMoment L.atoms
  let u := firstMoment K.atoms
  let t := secondMoment L.atoms
  let v := secondMoment K.atoms
  let vl := varianceNumerator L.atoms
  let vk := varianceNumerator K.atoms
  have hl : s * s + vl = a * t := repairAddSubOfLe (weightedMomentOrder L.atoms)
  have hk : u * u + vk = b * v := repairAddSubOfLe (weightedMomentOrder K.atoms)
  have raw : totalMass (sumLaw L K).atoms * secondMoment (sumLaw L K).atoms =
      firstMoment (sumLaw L K).atoms * firstMoment (sumLaw L K).atoms +
        ((b * b) * vl + (a * a) * vk) := by
    calc
      _ = (a * b) * ((t * b + (s * u + s * u)) + a * v) :=
        mulCongr (sumLawMass L K) (sumLawSecondMoment L K)
      _ = ((a * t) * (b * b) + ((s * b) * (a * u) + (s * b) * (a * u))) +
          (a * a) * (b * v) := rawSumExpansion a b s u t v
      _ = ((s * s + vl) * (b * b) + ((s * b) * (a * u) + (s * b) * (a * u))) +
          (a * a) * (u * u + vk) :=
        repairAddCongr (repairAddCongr (congrArg (fun z : Nat => z * (b * b)) hl.symm) rfl)
          (congrArg (fun z : Nat => (a * a) * z) hk.symm)
      _ = (s * b + a * u) * (s * b + a * u) + ((b * b) * vl + (a * a) * vk) :=
        varianceSumExpansion a b s u vl vk
      _ = _ := repairAddCongr
        (mulCongr (sumLawFirstMoment L K).symm (sumLawFirstMoment L K).symm) rfl
  exact exactDifference _ _ _ raw

/-- C07: normalized variance addition for independent finite laws. -/
theorem sumLawVariance (L K : Law Nat) :
    RatioEq (variance (sumLaw L K)) (ratioAdd (variance L) (variance K)) := by
  let a := totalMass L.atoms
  let b := totalMass K.atoms
  let vl := varianceNumerator L.atoms
  let vk := varianceNumerator K.atoms
  let m := totalMass (sumLaw L K).atoms
  change varianceNumerator (sumLaw L K).atoms * ((a * a) * (b * b)) =
    (vl * (b * b) + (a * a) * vk) * (m * m)
  have hv : varianceNumerator (sumLaw L K).atoms = vl * (b * b) + (a * a) * vk :=
    (sumLawVarianceNumerator L K).trans (repairAddCongr (Nat.mul_comm _ _) rfl)
  have hm : m * m = (a * a) * (b * b) :=
    (mulCongr (sumLawMass L K) (sumLawMass L K)).trans (mulFour a b a b)
  exact mulCongr hv hm.symm

/-- C01: Bernoulli success/failure weights, with positive total. -/
def bernoulliLaw (p q : Nat) (hd : 0 < p + q) : Law Nat :=
  ⟨[(0, q), (1, p)], Eq.mp (congrArg (fun n : Nat => 0 < n)
    (Nat.add_comm p q)) hd⟩

def bernoulliParameter (p q : Nat) (hd : 0 < p + q) : Ratio :=
  ⟨p, p + q, hd⟩

theorem bernoulliMass (p q : Nat) (hd : 0 < p + q) :
    totalMass (bernoulliLaw p q hd).atoms = p + q :=
  Nat.add_comm q p

theorem bernoulliSuccess (p q : Nat) (hd : 0 < p + q) :
    RatioEq (atomProbability (bernoulliLaw p q hd) 1) (bernoulliParameter p q hd) := by
  change (0 + p) * (p + q) = p * (q + p)
  exact mulCongr (Nat.zero_add p) (Nat.add_comm p q)

theorem bernoulliFailure (p q : Nat) (hd : 0 < p + q) :
    RatioEq (atomProbability (bernoulliLaw p q hd) 0) ⟨q, p + q, hd⟩ := by
  change q * (p + q) = q * (q + p)
  exact mulCongr rfl (Nat.add_comm p q)

theorem bernoulliParameterBounds (p q : Nat) (hd : 0 < p + q) :
    RatioLE zeroRatio (bernoulliParameter p q hd) ∧
      RatioLE (bernoulliParameter p q hd) oneRatio := by
  have h := (probabilityNormalization (bernoulliLaw p q hd)).2.2
    (fun x => decide (x = 1))
  have he := bernoulliSuccess p q hd
  exact ⟨(ratioLeCongr (ratioEqRefl zeroRatio) he).mp h.1,
    (ratioLeCongr he (ratioEqRefl oneRatio)).mp h.2⟩

theorem bernoulliFirstMoment (p q : Nat) (hd : 0 < p + q) :
    firstMoment (bernoulliLaw p q hd).atoms = p := by
  change q * 0 + p * 1 = p
  exact (repairAddCongr (Nat.mul_zero q) (Nat.mul_one p)).trans (Nat.zero_add p)

theorem bernoulliSecondMoment (p q : Nat) (hd : 0 < p + q) :
    secondMoment (bernoulliLaw p q hd).atoms = p := by
  change q * 0 + p * 1 = p
  exact (repairAddCongr (Nat.mul_zero q) (Nat.mul_one p)).trans (Nat.zero_add p)

/-- C08: actual raw increment variance, including endpoints. -/
theorem bernoulliVarianceNumerator (p q : Nat) (hd : 0 < p + q) :
    varianceNumerator (bernoulliLaw p q hd).atoms = p * q := by
  change totalMass (bernoulliLaw p q hd).atoms * secondMoment (bernoulliLaw p q hd).atoms -
    firstMoment (bernoulliLaw p q hd).atoms * firstMoment (bernoulliLaw p q hd).atoms = p * q
  rw [bernoulliMass, bernoulliSecondMoment, bernoulliFirstMoment]
  apply exactDifference
  exact (addMul p q p).trans (repairAddCongr rfl (Nat.mul_comm q p))

theorem bernoulliVariance (p q : Nat) (hd : 0 < p + q) :
    RatioEq (variance (bernoulliLaw p q hd))
      ⟨p * q, (p + q) * (p + q), Nat.mul_pos hd hd⟩ := by
  change varianceNumerator (bernoulliLaw p q hd).atoms * ((p + q) * (p + q)) =
    (p * q) * (totalMass (bernoulliLaw p q hd).atoms * totalMass (bernoulliLaw p q hd).atoms)
  exact mulCongr (bernoulliVarianceNumerator p q hd)
    (mulCongr (bernoulliMass p q hd).symm (bernoulliMass p q hd).symm)

/-- C02: the n-count law is formed by independent increments. -/
def sampleCountLaw (p q : Nat) (hd : 0 < p + q) : Nat → Law Nat
  | 0 => ⟨[(0, 1)], by decide⟩
  | n + 1 => sumLaw (sampleCountLaw p q hd n) (bernoulliLaw p q hd)

def sampleMass (p q : Nat) (hd : 0 < p + q) (n : Nat) : Nat :=
  totalMass (sampleCountLaw p q hd n).atoms

def sampleFirst (p q : Nat) (hd : 0 < p + q) (n : Nat) : Nat :=
  firstMoment (sampleCountLaw p q hd n).atoms

def sampleSecond (p q : Nat) (hd : 0 < p + q) (n : Nat) : Nat :=
  secondMoment (sampleCountLaw p q hd n).atoms

def sampleVarianceNum (p q : Nat) (hd : 0 < p + q) (n : Nat) : Nat :=
  varianceNumerator (sampleCountLaw p q hd n).atoms

theorem sampleBase (p q : Nat) (hd : 0 < p + q) :
    sampleMass p q hd 0 = 1 ∧ sampleFirst p q hd 0 = 0 ∧
    sampleSecond p q hd 0 = 0 ∧ sampleVarianceNum p q hd 0 = 0 :=
  ⟨rfl, rfl, rfl, rfl⟩

theorem sampleMassPositive (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    0 < sampleMass p q hd n :=
  (sampleCountLaw p q hd n).positive

theorem sampleMassSucc (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    sampleMass p q hd (n + 1) = sampleMass p q hd n * (p + q) :=
  (sumLawMass (sampleCountLaw p q hd n) (bernoulliLaw p q hd)).trans
    (congrArg (fun z : Nat => sampleMass p q hd n * z) (bernoulliMass p q hd))

theorem sampleMassPower (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    sampleMass p q hd n = (p + q) ^ n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    exact (sampleMassSucc p q hd n).trans (congrArg (fun z : Nat => z * (p + q)) ih)

/-- All listed labels, including zero-weight ones, satisfy P. -/
def allAtoms {X : Type u} (P : X → Prop) : List (X × Nat) → Prop
  | [] => True
  | r :: rs => P r.1 ∧ allAtoms P rs

private theorem allAppend {X : Type u} (P : X → Prop) (xs ys : List (X × Nat))
    (hx : allAtoms P xs) (hy : allAtoms P ys) : allAtoms P (xs ++ ys) := by
  induction xs with
  | nil => exact hy
  | cons r rs ih => exact ⟨hx.1, ih hx.2⟩

private theorem allMap {X : Type u} {Y : Type v} (P : X → Prop) (Q : Y → Prop)
    (f : X → Y) (xs : List (X × Nat)) (h : allAtoms P xs)
    (hf : ∀ x, P x → Q (f x)) : allAtoms Q (mapAtoms f xs) := by
  induction xs with
  | nil => exact True.intro
  | cons r rs ih => exact ⟨hf r.1 h.1, ih h.2⟩

private theorem allRow {X : Type u} {Y : Type v} (Q : Y → Prop)
    (R : X × Y → Prop) (x : X) (wgt : Nat) (ys : List (Y × Nat))
    (hy : allAtoms Q ys) (hr : ∀ y, Q y → R (x, y)) :
    allAtoms R (rowAtoms x wgt ys) := by
  induction ys with
  | nil => exact True.intro
  | cons r rs ih => exact ⟨hr r.1 hy.1, ih hy.2⟩

private theorem allProduct {X : Type u} {Y : Type v}
    (P : X → Prop) (Q : Y → Prop) (R : X × Y → Prop)
    (xs : List (X × Nat)) (ys : List (Y × Nat))
    (hx : allAtoms P xs) (hy : allAtoms Q ys)
    (hr : ∀ x y, P x → Q y → R (x, y)) :
    allAtoms R (productAtoms xs ys) := by
  induction xs with
  | nil => exact True.intro
  | cons r rs ih =>
    exact allAppend R _ _ (allRow Q R r.1 r.2 ys hy (fun y h => hr r.1 y hx.1 h))
      (ih hx.2)

theorem bernoulliSupport (p q : Nat) (hd : 0 < p + q) :
    allAtoms (fun x => x ≤ 1) (bernoulliLaw p q hd).atoms :=
  ⟨Nat.zero_le 1, Nat.le_refl 1, True.intro⟩

theorem sampleCountSupport (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    allAtoms (fun x => x ≤ n) (sampleCountLaw p q hd n).atoms := by
  induction n with
  | zero => exact ⟨Nat.le_refl 0, True.intro⟩
  | succ n ih =>
    have h := allProduct (fun x : Nat => x ≤ n) (fun x : Nat => x ≤ 1)
      (fun z => z.1 + z.2 ≤ n + 1) (sampleCountLaw p q hd n).atoms
      (bernoulliLaw p q hd).atoms ih (bernoulliSupport p q hd)
      (fun _ _ h1 h2 => Nat.add_le_add h1 h2)
    exact allMap (fun z : Nat × Nat => z.1 + z.2 ≤ n + 1) (fun x => x ≤ n + 1)
      (fun z => z.1 + z.2) _ h (fun _ hz => hz)

/-- C03: full independent binary words, newest symbol first. -/
def sampleWordLaw (p q : Nat) (hd : 0 < p + q) : Nat → Law (List Nat)
  | 0 => ⟨[([], 1)], by decide⟩
  | n + 1 => pushforward (product (sampleWordLaw p q hd n) (bernoulliLaw p q hd))
      (fun z => z.2 :: z.1)

def wordCount : List Nat → Nat
  | [] => 0
  | b :: bs => wordCount bs + b

def binaryWord : List Nat → Prop
  | [] => True
  | b :: bs => b ≤ 1 ∧ binaryWord bs

theorem sampleWordSupport (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    allAtoms (fun bs => bs.length = n ∧ binaryWord bs) (sampleWordLaw p q hd n).atoms := by
  induction n with
  | zero => exact ⟨⟨rfl, True.intro⟩, True.intro⟩
  | succ n ih =>
    have h := allProduct (fun bs : List Nat => bs.length = n ∧ binaryWord bs)
      (fun b : Nat => b ≤ 1)
      (fun z => (z.2 :: z.1).length = n + 1 ∧ binaryWord (z.2 :: z.1))
      (sampleWordLaw p q hd n).atoms (bernoulliLaw p q hd).atoms ih
      (bernoulliSupport p q hd)
      (fun _ _ h1 h2 => ⟨congrArg Nat.succ h1.1, h2, h1.2⟩)
    exact allMap (fun z : List Nat × Nat =>
        (z.2 :: z.1).length = n + 1 ∧ binaryWord (z.2 :: z.1))
      (fun bs => bs.length = n + 1 ∧ binaryWord bs) (fun z => z.2 :: z.1)
      _ h (fun _ hz => hz)

private theorem mapAppend {X : Type u} {Y : Type v} (f : X → Y)
    (xs ys : List (X × Nat)) :
    mapAtoms f (xs ++ ys) = mapAtoms f xs ++ mapAtoms f ys := by
  induction xs with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun zs => (f r.1, r.2) :: zs) ih

private theorem mapCompose {X : Type u} {Y : Type v} {Z : Type w}
    (f : X → Y) (g : Y → Z) (xs : List (X × Nat)) :
    mapAtoms g (mapAtoms f xs) = mapAtoms (fun x => g (f x)) xs := by
  induction xs with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun zs => (g (f r.1), r.2) :: zs) ih

private theorem mapRowLeft {X : Type u} {Y : Type v} {Z : Type w}
    (f : X → Y) (x : X) (wgt : Nat) (ys : List (Z × Nat)) :
    mapAtoms (fun z => (f z.1, z.2)) (rowAtoms x wgt ys) =
      rowAtoms (f x) wgt ys := by
  induction ys with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun zs => ((f x, r.1), wgt * r.2) :: zs) ih

private theorem mapProductLeft {X : Type u} {Y : Type v} {Z : Type w}
    (f : X → Y) (xs : List (X × Nat)) (ys : List (Z × Nat)) :
    mapAtoms (fun z => (f z.1, z.2)) (productAtoms xs ys) =
      productAtoms (mapAtoms f xs) ys := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    exact (mapAppend _ _ _).trans
      ((congrArg (fun zs => zs ++ mapAtoms (fun z => (f z.1, z.2)) (productAtoms rs ys))
        (mapRowLeft f r.1 r.2 ys)).trans
          (congrArg (fun zs => rowAtoms (f r.1) r.2 ys ++ zs) ih))

/-- Exact raw list identity: the count pushforward of the independent
    word experiment is the recursively constructed count law. -/
theorem sampleWordCountAtoms (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    mapAtoms wordCount (sampleWordLaw p q hd n).atoms = (sampleCountLaw p q hd n).atoms := by
  induction n with
  | zero => rfl
  | succ n ih =>
    let xs := (sampleWordLaw p q hd n).atoms
    let ys := (bernoulliLaw p q hd).atoms
    change mapAtoms wordCount (mapAtoms (fun z : List Nat × Nat => z.2 :: z.1)
      (productAtoms xs ys)) =
      mapAtoms (fun z : Nat × Nat => z.1 + z.2)
        (productAtoms (sampleCountLaw p q hd n).atoms ys)
    calc
      _ = mapAtoms (fun z : List Nat × Nat => wordCount z.1 + z.2)
          (productAtoms xs ys) := mapCompose _ _ _
      _ = mapAtoms (fun z : Nat × Nat => z.1 + z.2)
          (mapAtoms (fun z : List Nat × Nat => (wordCount z.1, z.2)) (productAtoms xs ys)) :=
        (mapCompose
          (fun z : List Nat × Nat => (wordCount z.1, z.2))
          (fun z : Nat × Nat => z.1 + z.2) (productAtoms xs ys)).symm
      _ = mapAtoms (fun z : Nat × Nat => z.1 + z.2)
          (productAtoms (mapAtoms wordCount xs) ys) :=
        congrArg (mapAtoms (fun z : Nat × Nat => z.1 + z.2)) (mapProductLeft wordCount xs ys)
      _ = _ := congrArg (fun zs => mapAtoms (fun z : Nat × Nat => z.1 + z.2)
        (productAtoms zs ys)) ih

theorem sampleWordCountAgreement (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    LawAgree (pushforward (sampleWordLaw p q hd n) wordCount) (sampleCountLaw p q hd n) := by
  intro E
  let xs := mapAtoms wordCount (sampleWordLaw p q hd n).atoms
  let ys := (sampleCountLaw p q hd n).atoms
  have h : xs = ys := sampleWordCountAtoms p q hd n
  change eventCount xs E * totalMass ys = eventCount ys E * totalMass xs
  exact mulCongr (congrArg (fun zs => eventCount zs E) h) (congrArg totalMass h.symm)

/-- C05: raw moments of the independent Bernoulli count experiment. -/
theorem sampleFirstSucc (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    sampleFirst p q hd (n + 1) =
      sampleFirst p q hd n * (p + q) + sampleMass p q hd n * p :=
  (sumLawFirstMoment _ _).trans (repairAddCongr
    (congrArg (fun z : Nat => sampleFirst p q hd n * z) (bernoulliMass p q hd))
    (congrArg (fun z : Nat => sampleMass p q hd n * z) (bernoulliFirstMoment p q hd)))

theorem sampleSecondSucc (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    sampleSecond p q hd (n + 1) =
      (sampleSecond p q hd n * (p + q) +
        (sampleFirst p q hd n * p + sampleFirst p q hd n * p)) +
      sampleMass p q hd n * p :=
  (sumLawSecondMoment _ _).trans (repairAddCongr
    (repairAddCongr
      (congrArg (fun z : Nat => sampleSecond p q hd n * z) (bernoulliMass p q hd))
      (repairAddCongr
        (congrArg (fun z : Nat => sampleFirst p q hd n * z) (bernoulliFirstMoment p q hd))
        (congrArg (fun z : Nat => sampleFirst p q hd n * z) (bernoulliFirstMoment p q hd))))
    (congrArg (fun z : Nat => sampleMass p q hd n * z) (bernoulliSecondMoment p q hd)))

theorem sampleFirstClosed (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    (p + q) * sampleFirst p q hd n = n * p * sampleMass p q hd n := by
  induction n with
  | zero =>
    change (p + q) * 0 = (0 * p) * 1
    calc
      (p + q) * 0 = 0 := Nat.mul_zero (p + q)
      _ = (0 * p) * 1 :=
        ((congrArg (fun z : Nat => z * 1) (Nat.zero_mul p)).trans
          (Nat.zero_mul 1)).symm
  | succ n ih =>
    let d := p + q
    let m := sampleMass p q hd n
    let s := sampleFirst p q hd n
    calc
      _ = d * (s * d + m * p) := congrArg (fun z : Nat => d * z) (sampleFirstSucc p q hd n)
      _ = (d * s) * d + (m * d) * p := firstStepExpand d s m p
      _ = ((n * p) * m) * d + (m * d) * p :=
        congrArg (fun z : Nat => z * d + (m * d) * p) ih
      _ = (n + 1) * p * (m * d) := firstStepCollect n p m d
      _ = _ := congrArg (fun z : Nat => (n + 1) * p * z) (sampleMassSucc p q hd n).symm

/-- C09: raw variance recurrence from the general sum theorem. -/
theorem sampleVarianceSucc (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    sampleVarianceNum p q hd (n + 1) =
      ((p + q) * (p + q)) * sampleVarianceNum p q hd n +
      (sampleMass p q hd n * sampleMass p q hd n) * (p * q) := by
  exact (sumLawVarianceNumerator _ _).trans (repairAddCongr
    (congrArg (fun z : Nat => z * sampleVarianceNum p q hd n)
      (mulCongr (bernoulliMass p q hd) (bernoulliMass p q hd)))
    (congrArg (fun z : Nat => (sampleMass p q hd n * sampleMass p q hd n) * z)
      (bernoulliVarianceNumerator p q hd)))

theorem sampleVarianceClosed (p q : Nat) (hd : 0 < p + q) (n : Nat) :
    ((p + q) * (p + q)) * sampleVarianceNum p q hd n =
      (n * (p * q)) * (sampleMass p q hd n * sampleMass p q hd n) := by
  induction n with
  | zero =>
    change ((p + q) * (p + q)) * 0 = (0 * (p * q)) * (1 * 1)
    exact (Nat.mul_zero _).trans
      ((congrArg (fun z : Nat => z * (1 * 1)) (Nat.zero_mul (p * q))).trans
        (Nat.zero_mul (1 * 1))).symm
  | succ n ih =>
    let d := p + q
    let m := sampleMass p q hd n
    let v := sampleVarianceNum p q hd n
    calc
      _ = (d * d) * ((d * d) * v + (m * m) * (p * q)) :=
        congrArg (fun z : Nat => (d * d) * z) (sampleVarianceSucc p q hd n)
      _ = ((d * d) * v) * (d * d) + (p * q) * ((m * d) * (m * d)) :=
        varianceStepExpand d m v p q
      _ = ((n * (p * q)) * (m * m)) * (d * d) + (p * q) * ((m * d) * (m * d)) :=
        congrArg (fun z : Nat => z * (d * d) + (p * q) * ((m * d) * (m * d))) ih
      _ = ((n + 1) * (p * q)) * ((m * d) * (m * d)) := varianceStepCollect n p q m d
      _ = _ := congrArg (fun z : Nat => ((n + 1) * (p * q)) * z)
        (mulCongr (sampleMassSucc p q hd n).symm (sampleMassSucc p q hd n).symm)

/-- C10: n>0 is required for a normalized empirical proportion.
    The zero-trial count law is valid, but is not an empirical mean. -/
def empiricalMean (p q : Nat) (hd : 0 < p + q) (n : Nat) (hn : 0 < n) : Ratio :=
  coordinateMean (sampleCountLaw p q hd n) n hn

def empiricalVariance (p q : Nat) (hd : 0 < p + q) (n : Nat) (hn : 0 < n) : Ratio :=
  coordinateVariance (sampleCountLaw p q hd n) n hn

theorem empiricalMeanFormula (p q : Nat) (hd : 0 < p + q) (n : Nat) (hn : 0 < n) :
    RatioEq (empiricalMean p q hd n hn) (bernoulliParameter p q hd) := by
  change sampleFirst p q hd n * (p + q) = p * (sampleMass p q hd n * n)
  exact ((Nat.mul_comm _ _).trans (sampleFirstClosed p q hd n)).trans
    (empiricalMeanCollect n p (sampleMass p q hd n))

def empiricalVarianceTarget (p q : Nat) (hd : 0 < p + q) (n : Nat) (hn : 0 < n) : Ratio :=
  ⟨p * q, n * ((p + q) * (p + q)), Nat.mul_pos hn (Nat.mul_pos hd hd)⟩

theorem empiricalVarianceFormula (p q : Nat) (hd : 0 < p + q) (n : Nat) (hn : 0 < n) :
    RatioEq (empiricalVariance p q hd n hn) (empiricalVarianceTarget p q hd n hn) := by
  let d := p + q
  let m := sampleMass p q hd n
  let v := sampleVarianceNum p q hd n
  change v * (n * (d * d)) = (p * q) * ((m * m) * (n * n))
  calc
    _ = ((d * d) * v) * n := empiricalVarianceRegroup v d n
    _ = ((n * (p * q)) * (m * m)) * n :=
      congrArg (fun z : Nat => z * n) (sampleVarianceClosed p q hd n)
    _ = _ := empiricalVarianceCollect n p q m

private theorem fairMassPositive (r : Nat) (hr : 0 < r) : 0 < r + r :=
  Nat.lt_of_lt_of_le hr (Nat.le_add_right r r)

/-- C11: fair and deterministic endpoint specializations. -/
theorem fairEmpiricalMean (r : Nat) (hr : 0 < r) (n : Nat) (hn : 0 < n) :
    RatioEq (empiricalMean r r (fairMassPositive r hr) n hn)
      ⟨1, 2, by decide⟩ :=
  ratioEqTrans (empiricalMeanFormula r r (fairMassPositive r hr) n hn) (fairMeanCross r)

theorem fairEmpiricalVariance (r : Nat) (hr : 0 < r) (n : Nat) (hn : 0 < n) :
    RatioEq (empiricalVariance r r (fairMassPositive r hr) n hn)
      ⟨1, 4 * n, Nat.mul_pos (by decide) hn⟩ :=
  ratioEqTrans (empiricalVarianceFormula r r (fairMassPositive r hr) n hn)
    (fairVarianceCross r n)

theorem empiricalVarianceZeroSuccess (q : Nat) (hd : 0 < 0 + q) (n : Nat) (hn : 0 < n) :
    RatioEq (empiricalVariance 0 q hd n hn) zeroRatio := by
  apply ratioEqTrans (empiricalVarianceFormula 0 q hd n hn)
  change (0 * q) * 1 = 0 * (n * ((0 + q) * (0 + q)))
  exact (congrArg (fun z : Nat => z * 1) (Nat.zero_mul q)).trans
    ((Nat.zero_mul 1).trans (Nat.zero_mul _).symm)

theorem empiricalVarianceZeroFailure (p : Nat) (hd : 0 < p + 0) (n : Nat) (hn : 0 < n) :
    RatioEq (empiricalVariance p 0 hd n hn) zeroRatio := by
  apply ratioEqTrans (empiricalVarianceFormula p 0 hd n hn)
  change (p * 0) * 1 = 0 * (n * ((p + 0) * (p + 0)))
  exact (congrArg (fun z : Nat => z * 1) (Nat.mul_zero p)).trans
    ((Nat.zero_mul 1).trans (Nat.zero_mul _).symm)

theorem zeroTrialsNotEmpirical : ¬ (0 < (0 : Nat)) :=
  Nat.not_lt_zero 0

end FFBBP.SamplingMoments
