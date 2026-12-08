module

public import Mathlib.Data.Nat.Basic

@[expose] public section

namespace FFBBP.FiniteLaw

universe u v w

/- Constructive natural arithmetic support. The earlier checked helper
   bodies are retained privately; accepted modules are not refactored
   in this batch. All material helper dependencies are covered by
   the named public theorem axiom reports. -/

private theorem repairAddCongr {a b c d : Nat} (h : a = b) (g : c = d) :
    a + c = b + d :=
  (congrArg (fun x : Nat => x + c) h).trans (congrArg (fun x : Nat => b + x) g)

private theorem repairMulLeRight {a b : Nat} (h : a ≤ b) (k : Nat) :
    a * k ≤ b * k := by
  induction k with
  | zero => exact Nat.le_refl 0
  | succ k ih => exact Nat.add_le_add ih h

private theorem repairMulLeLeft {a b : Nat} (h : a ≤ b) (k : Nat) :
    k * a ≤ k * b := by
  rw [Nat.mul_comm k a, Nat.mul_comm k b]
  exact repairMulLeRight h k

private theorem repairMulAdd (a b c : Nat) : a * (b + c) = a * b + a * c := by
  induction c with
  | zero => rfl
  | succ c ih =>
    change a * (b + c) + a = a * b + (a * c + a)
    exact (congrArg (fun x : Nat => x + a) ih).trans
      (Nat.add_assoc (a * b) (a * c) a)

private theorem repairMulAssoc (a b c : Nat) : (a * b) * c = a * (b * c) := by
  induction c with
  | zero => rfl
  | succ c ih =>
    change (a * b) * c + a * b = a * (b * c + b)
    exact (congrArg (fun x : Nat => x + a * b) ih).trans
      (repairMulAdd a (b * c) b).symm

private theorem addFour (a b c d : Nat) :
    (a + b) + (c + d) = (a + c) + (b + d) := by
  calc
    _ = a + (b + (c + d)) := Nat.add_assoc a b (c + d)
    _ = a + ((b + c) + d) :=
      congrArg (fun x : Nat => a + x) (Nat.add_assoc b c d).symm
    _ = a + ((c + b) + d) :=
      congrArg (fun x : Nat => a + (x + d)) (Nat.add_comm b c)
    _ = a + (c + (b + d)) :=
      congrArg (fun x : Nat => a + x) (Nat.add_assoc c b d)
    _ = (a + c) + (b + d) := (Nat.add_assoc a c (b + d)).symm

private theorem addMul (a b c : Nat) : (a + b) * c = a * c + b * c := by
  calc
    _ = c * (a + b) := Nat.mul_comm (a + b) c
    _ = c * a + c * b := repairMulAdd c a b
    _ = a * c + b * c := repairAddCongr (Nat.mul_comm c a) (Nat.mul_comm c b)

private theorem mulSwap (a b c : Nat) : a * (b * c) = b * (a * c) := by
  calc
    _ = (a * b) * c := (repairMulAssoc a b c).symm
    _ = (b * a) * c := congrArg (fun x : Nat => x * c) (Nat.mul_comm a b)
    _ = b * (a * c) := repairMulAssoc b a c

private theorem mulLtRight {a b k : Nat} (h : a < b) (hk : 0 < k) :
    a * k < b * k := by
  cases k with
  | zero => exact False.elim (Nat.not_lt_zero 0 hk)
  | succ k =>
    change a * k + a < b * k + b
    exact Nat.lt_of_le_of_lt
      (Nat.add_le_add_right (repairMulLeRight (Nat.le_of_lt h) k) a)
      (Nat.add_lt_add_left h (b * k))

private theorem cancelMulRight {a b k : Nat} (hk : 0 < k) (h : a * k ≤ b * k) :
    a ≤ b := by
  cases Nat.lt_or_ge b a with
  | inl hlt => exact False.elim ((Nat.not_le_of_lt (mulLtRight hlt hk)) h)
  | inr hle => exact hle

private theorem mulCongr {a b c d : Nat} (h : a = b) (g : c = d) :
    a * c = b * d :=
  (congrArg (fun z : Nat => z * c) h).trans
    (congrArg (fun z : Nat => b * z) g)

private theorem mulRightSwap (a b c : Nat) : (a * b) * c = (a * c) * b := by
  calc
    _ = a * (b * c) := repairMulAssoc _ _ _
    _ = a * (c * b) := congrArg (fun z : Nat => a * z) (Nat.mul_comm b c)
    _ = _ := (repairMulAssoc _ _ _).symm

private theorem mulFour (a b c d : Nat) :
    (a * b) * (c * d) = (a * c) * (b * d) := by
  calc
    _ = a * (b * (c * d)) := repairMulAssoc _ _ _
    _ = a * (c * (b * d)) := congrArg (fun z : Nat => a * z) (mulSwap b c d)
    _ = _ := (repairMulAssoc _ _ _).symm

private theorem crossLeTrans (a b c d e f : Nat) (hd : 0 < d)
    (h1 : a * d ≤ c * b) (h2 : c * f ≤ e * d) :
    a * f ≤ e * b := by
  apply cancelMulRight (k := d) hd
  calc
    (a * f) * d = (a * d) * f := mulRightSwap _ _ _
    _ ≤ (c * b) * f := repairMulLeRight h1 f
    _ = (c * f) * b := mulRightSwap _ _ _
    _ ≤ (e * d) * b := repairMulLeRight h2 b
    _ = (e * b) * d := mulRightSwap _ _ _

/-- A nonnegative rational representative with an intrinsically
    positive denominator. No reduced fraction or quotient equality
    is required. Mathematical equality is RatioEq, not record equality. -/
structure Ratio where
  num : Nat
  den : Nat
  positive : 0 < den

def RatioEq (a b : Ratio) : Prop := a.num * b.den = b.num * a.den

def RatioLE (a b : Ratio) : Prop := a.num * b.den ≤ b.num * a.den

def zeroRatio : Ratio := ⟨0, 1, Nat.zero_lt_succ 0⟩

def oneRatio : Ratio := ⟨1, 1, Nat.zero_lt_succ 0⟩

def ratioMul (a b : Ratio) : Ratio :=
  ⟨a.num * b.num, a.den * b.den, Nat.mul_pos a.positive b.positive⟩

def ratioAdd (a b : Ratio) : Ratio :=
  ⟨a.num * b.den + a.den * b.num, a.den * b.den,
    Nat.mul_pos a.positive b.positive⟩

def scaleRatio (a : Ratio) (k : Nat) (hk : 0 < k) : Ratio :=
  ⟨a.num * k, a.den * k, Nat.mul_pos a.positive hk⟩

/-- B10A.03: the cross-multiplied relation is reflexive. -/
theorem ratioEqRefl (a : Ratio) : RatioEq a a := rfl

theorem ratioEqSymm {a b : Ratio} (h : RatioEq a b) : RatioEq b a :=
  Eq.symm h

theorem ratioLeRefl (a : Ratio) : RatioLE a a :=
  Nat.le_refl _

theorem ratioLeTrans {a b c : Ratio} (hab : RatioLE a b) (hbc : RatioLE b c) :
    RatioLE a c :=
  crossLeTrans a.num a.den b.num b.den c.num c.den b.positive hab hbc

theorem ratioLeTotal (a b : Ratio) : RatioLE a b ∨ RatioLE b a :=
  Nat.le_total _ _

theorem ratioEqTrans {a b c : Ratio} (hab : RatioEq a b) (hbc : RatioEq b c) :
    RatioEq a c := by
  have h1 : RatioLE a b := Nat.le_of_eq hab
  have h2 : RatioLE b c := Nat.le_of_eq hbc
  have h3 : RatioLE c b := Nat.le_of_eq (ratioEqSymm hbc)
  have h4 : RatioLE b a := Nat.le_of_eq (ratioEqSymm hab)
  exact Nat.le_antisymm (ratioLeTrans h1 h2) (ratioLeTrans h3 h4)

/-- The order is antisymmetric up to rational equivalence. -/
theorem ratioLeAntisymm {a b : Ratio} (hab : RatioLE a b) (hba : RatioLE b a) :
    RatioEq a b :=
  Nat.le_antisymm hab hba

/-- Order is well-defined on the explicit rational equivalence relation. -/
theorem ratioLeCongr {a b c d : Ratio} (hac : RatioEq a c) (hbd : RatioEq b d) :
    RatioLE a b ↔ RatioLE c d := by
  have hca : RatioLE c a := Nat.le_of_eq (ratioEqSymm hac)
  have hab' : RatioLE a c := Nat.le_of_eq hac
  have hbd' : RatioLE b d := Nat.le_of_eq hbd
  have hdb : RatioLE d b := Nat.le_of_eq (ratioEqSymm hbd)
  constructor
  · intro h
    exact ratioLeTrans hca (ratioLeTrans h hbd')
  · intro h
    exact ratioLeTrans hab' (ratioLeTrans h hdb)

/-- Multiplication is compatible with rational equivalence. -/
theorem ratioMulCongr {a b c d : Ratio} (hac : RatioEq a c) (hbd : RatioEq b d) :
    RatioEq (ratioMul a b) (ratioMul c d) := by
  change (a.num * b.num) * (c.den * d.den) =
    (c.num * d.num) * (a.den * b.den)
  calc
    _ = (a.num * c.den) * (b.num * d.den) := mulFour _ _ _ _
    _ = (c.num * a.den) * (d.num * b.den) := mulCongr hac hbd
    _ = _ := (mulFour _ _ _ _).symm

/-- Addition is compatible with rational equivalence. -/
theorem ratioAddCongr {a b c d : Ratio} (hac : RatioEq a c) (hbd : RatioEq b d) :
    RatioEq (ratioAdd a b) (ratioAdd c d) := by
  change (a.num * b.den + a.den * b.num) * (c.den * d.den) =
    (c.num * d.den + c.den * d.num) * (a.den * b.den)
  calc
    _ = (a.num * b.den) * (c.den * d.den) +
        (a.den * b.num) * (c.den * d.den) := addMul _ _ _
    _ = (a.num * c.den) * (b.den * d.den) +
        (a.den * c.den) * (b.num * d.den) :=
      repairAddCongr (mulFour _ _ _ _) (mulFour _ _ _ _)
    _ = (c.num * a.den) * (d.den * b.den) +
        (c.den * a.den) * (d.num * b.den) :=
      repairAddCongr (mulCongr hac (Nat.mul_comm b.den d.den))
        (mulCongr (Nat.mul_comm a.den c.den) hbd)
    _ = (c.num * d.den) * (a.den * b.den) +
        (c.den * d.num) * (a.den * b.den) :=
      repairAddCongr (mulFour _ _ _ _) (mulFour _ _ _ _)
    _ = _ := (addMul _ _ _).symm

theorem ratioScaleEq (a : Ratio) (k : Nat) (hk : 0 < k) :
    RatioEq (scaleRatio a k hk) a := by
  change (a.num * k) * a.den = a.num * (a.den * k)
  exact (mulRightSwap _ _ _).trans (repairMulAssoc _ _ _)

/-- A common denominator can be retained when adding fractions. -/
theorem ratioAddCommon (a b d : Nat) (hd : 0 < d) :
    RatioEq (ratioAdd ⟨a, d, hd⟩ ⟨b, d, hd⟩) ⟨a + b, d, hd⟩ := by
  change (a * d + d * b) * d = (a + b) * (d * d)
  calc
    _ = (a * d + b * d) * d :=
      congrArg (fun z : Nat => (a * d + z) * d) (Nat.mul_comm d b)
    _ = ((a + b) * d) * d :=
      congrArg (fun z : Nat => z * d) (addMul a b d).symm
    _ = _ := repairMulAssoc _ _ _

/-- Raw weighted atoms may be empty, have zero weights, or repeat labels.
    Total mass is derived from the list. -/
def totalMass {X : Type u} : List (X × Nat) → Nat
  | [] => 0
  | r :: rs => r.2 + totalMass rs

def allZero {X : Type u} : List (X × Nat) → Prop
  | [] => True
  | r :: rs => r.2 = 0 ∧ allZero rs

/-- A finite law is a raw weighted atom list with positive total mass. -/
structure Law (X : Type u) where
  atoms : List (X × Nat)
  positive : 0 < totalMass atoms

/-- B10A.01: exact admissibility of normalization. -/
theorem normalizationExists {X : Type u} (rows : List (X × Nat)) :
    (∃ L : Law X, L.atoms = rows) ↔ 0 < totalMass rows := by
  constructor
  · intro h
    obtain ⟨L, hL⟩ := h
    exact Eq.mp (congrArg (fun xs : List (X × Nat) => 0 < totalMass xs) hL) L.positive
  · intro h
    exact ⟨⟨rows, h⟩, rfl⟩

/-- Zero total mass is equivalent to every weight being zero. -/
theorem massZeroIff {X : Type u} (rows : List (X × Nat)) :
    totalMass rows = 0 ↔ allZero rows := by
  induction rows with
  | nil => exact ⟨fun _ => True.intro, fun _ => rfl⟩
  | cons r rs ih =>
    change (r.2 + totalMass rs = 0) ↔ (r.2 = 0 ∧ allZero rs)
    constructor
    · intro h
      have ha : r.2 ≤ 0 := Nat.le_trans (Nat.le_add_right _ _) (Nat.le_of_eq h)
      have hb : totalMass rs ≤ 0 :=
        Nat.le_trans (Nat.le_add_left _ _) (Nat.le_of_eq h)
      exact ⟨Nat.le_antisymm ha (Nat.zero_le _),
        ih.mp (Nat.le_antisymm hb (Nat.zero_le _))⟩
    · intro h
      exact repairAddCongr h.1 (ih.mpr h.2)

/-- No law can be normalized from an all-zero list (including empty). -/
theorem noZeroLaw {X : Type u} (rows : List (X × Nat)) (h : allZero rows) :
    ¬ ∃ L : Law X, L.atoms = rows := by
  intro he
  have hp := (normalizationExists rows).mp he
  have hz := (massZeroIff rows).mpr h
  exact Nat.not_lt_zero 0 (Eq.mp (congrArg (fun n : Nat => 0 < n) hz) hp)

def selected (b : Bool) (w : Nat) : Nat :=
  match b with
  | false => 0
  | true => w

def eventCount {X : Type u} (rows : List (X × Nat)) (E : X → Bool) : Nat :=
  match rows with
  | [] => 0
  | r :: rs => selected (E r.1) r.2 + eventCount rs E

/-- Actual normalized event probability. Repeated labels contribute
    all of their weights; event selection is by label, not list index. -/
def probability {X : Type u} (L : Law X) (E : X → Bool) : Ratio :=
  ⟨eventCount L.atoms E, totalMass L.atoms, L.positive⟩

def atomProbability {X : Type u} [DecidableEq X] (L : Law X) (x : X) : Ratio :=
  probability L (fun y => decide (y = x))

private theorem selectedLe (b : Bool) (w : Nat) : selected b w ≤ w := by
  cases b with
  | false => exact Nat.zero_le w
  | true => exact Nat.le_refl w

theorem eventCountBounds {X : Type u} (rows : List (X × Nat)) (E : X → Bool) :
    eventCount rows E ≤ totalMass rows := by
  induction rows with
  | nil => exact Nat.le_refl 0
  | cons r rs ih =>
    exact Nat.add_le_add (selectedLe (E r.1) r.2) ih

theorem eventCountWhole {X : Type u} (rows : List (X × Nat)) :
    eventCount rows (fun _ => true) = totalMass rows := by
  induction rows with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun n : Nat => r.2 + n) ih

theorem eventCountEmpty {X : Type u} (rows : List (X × Nat)) :
    eventCount rows (fun _ => false) = 0 := by
  induction rows with
  | nil => rfl
  | cons r rs ih =>
    exact (Nat.zero_add (eventCount rs (fun _ => false))).trans ih

/-- The whole and empty event probabilities are one and zero; every
    event probability lies in the rational interval [0,1]. -/
theorem probabilityNormalization {X : Type u} (L : Law X) :
    RatioEq (probability L (fun _ => true)) oneRatio ∧
    RatioEq (probability L (fun _ => false)) zeroRatio ∧
    (∀ E : X → Bool, RatioLE zeroRatio (probability L E) ∧
      RatioLE (probability L E) oneRatio) := by
  constructor
  · change eventCount L.atoms (fun _ => true) * 1 = 1 * totalMass L.atoms
    calc
      _ = eventCount L.atoms (fun _ => true) := Nat.mul_one _
      _ = totalMass L.atoms := eventCountWhole _
      _ = _ := (Nat.one_mul _).symm
  · constructor
    · change eventCount L.atoms (fun _ => false) * 1 = 0 * totalMass L.atoms
      calc
        _ = eventCount L.atoms (fun _ => false) := Nat.mul_one _
        _ = 0 := eventCountEmpty _
        _ = _ := (Nat.zero_mul _).symm
    · intro E
      constructor
      · change 0 * totalMass L.atoms ≤ eventCount L.atoms E * 1
        exact Eq.mp (congrArg (fun n : Nat => n ≤ eventCount L.atoms E * 1)
          (Nat.zero_mul _).symm) (Nat.zero_le _)
      · change eventCount L.atoms E * 1 ≤ 1 * totalMass L.atoms
        calc
          _ = eventCount L.atoms E := Nat.mul_one _
          _ ≤ totalMass L.atoms := eventCountBounds _ _
          _ = _ := (Nat.one_mul _).symm

private theorem selectedComplement (b : Bool) (w : Nat) :
    selected b w + selected (!b) w = w := by
  cases b with
  | false => exact Nat.zero_add w
  | true => rfl

/-- B10A.02: exact complement partition of mass. -/
theorem eventCountComplement {X : Type u} (rows : List (X × Nat)) (E : X → Bool) :
    eventCount rows E + eventCount rows (fun x => !(E x)) = totalMass rows := by
  induction rows with
  | nil => rfl
  | cons r rs ih =>
    change (selected (E r.1) r.2 + eventCount rs E) +
      (selected (!(E r.1)) r.2 + eventCount rs (fun x => !(E x))) =
      r.2 + totalMass rs
    calc
      _ = (selected (E r.1) r.2 + selected (!(E r.1)) r.2) +
          (eventCount rs E + eventCount rs (fun x => !(E x))) :=
        addFour _ _ _ _
      _ = _ := repairAddCongr (selectedComplement _ _) ih

private theorem selectedDisjointUnion (a b : Bool) (w : Nat)
    (h : a = true → b = true → False) :
    selected (a || b) w = selected a w + selected b w := by
  cases a with
  | false =>
    cases b with
    | false => rfl
    | true => exact (Nat.zero_add w).symm
  | true =>
    cases b with
    | false => rfl
    | true => exact False.elim (h rfl rfl)

/-- Finite additivity for disjoint Boolean events. -/
theorem eventCountDisjointUnion {X : Type u} (rows : List (X × Nat))
    (A B : X → Bool) (h : ∀ x, A x = true → B x = true → False) :
    eventCount rows (fun x => A x || B x) =
      eventCount rows A + eventCount rows B := by
  induction rows with
  | nil => rfl
  | cons r rs ih =>
    change selected (A r.1 || B r.1) r.2 + eventCount rs (fun x => A x || B x) =
      (selected (A r.1) r.2 + eventCount rs A) +
        (selected (B r.1) r.2 + eventCount rs B)
    calc
      _ = (selected (A r.1) r.2 + selected (B r.1) r.2) +
          (eventCount rs A + eventCount rs B) :=
        repairAddCongr (selectedDisjointUnion _ _ _ (h r.1)) ih
      _ = _ := addFour _ _ _ _

/-- Complement probabilities add to one under rational equivalence. -/
theorem probabilityComplement {X : Type u} (L : Law X) (E : X → Bool) :
    RatioEq (ratioAdd (probability L E) (probability L (fun x => !(E x)))) oneRatio := by
  let sumRatio : Ratio :=
    ⟨eventCount L.atoms E + eventCount L.atoms (fun x => !(E x)),
      totalMass L.atoms, L.positive⟩
  have h1 : RatioEq (ratioAdd (probability L E) (probability L (fun x => !(E x))))
      sumRatio := ratioAddCommon _ _ _ L.positive
  have h2 : RatioEq sumRatio oneRatio := by
    change (eventCount L.atoms E + eventCount L.atoms (fun x => !(E x))) * 1 =
      1 * totalMass L.atoms
    calc
      _ = eventCount L.atoms E + eventCount L.atoms (fun x => !(E x)) := Nat.mul_one _
      _ = totalMass L.atoms := eventCountComplement _ _
      _ = _ := (Nat.one_mul _).symm
  exact ratioEqTrans h1 h2

/-- Disjoint-event additivity of normalized probabilities. -/
theorem probabilityDisjointUnion {X : Type u} (L : Law X) (A B : X → Bool)
    (h : ∀ x, A x = true → B x = true → False) :
    RatioEq (ratioAdd (probability L A) (probability L B))
      (probability L (fun x => A x || B x)) := by
  let sumRatio : Ratio :=
    ⟨eventCount L.atoms A + eventCount L.atoms B, totalMass L.atoms, L.positive⟩
  have h1 : RatioEq (ratioAdd (probability L A) (probability L B)) sumRatio :=
    ratioAddCommon _ _ _ L.positive
  have h2 : RatioEq sumRatio (probability L (fun x => A x || B x)) := by
    change (eventCount L.atoms A + eventCount L.atoms B) * totalMass L.atoms =
      eventCount L.atoms (fun x => A x || B x) * totalMass L.atoms
    exact congrArg (fun n : Nat => n * totalMass L.atoms)
      (eventCountDisjointUnion _ _ _ h).symm
  exact ratioEqTrans h1 h2

/-- Law agreement is observational equivalence of all Boolean events,
    not equality of the weighted-list representation. -/
def LawAgree {X : Type u} (L K : Law X) : Prop :=
  ∀ E : X → Bool, RatioEq (probability L E) (probability K E)

theorem lawAgreeRefl {X : Type u} (L : Law X) : LawAgree L L :=
  fun E => ratioEqRefl (probability L E)

theorem lawAgreeSymm {X : Type u} {L K : Law X} (h : LawAgree L K) :
    LawAgree K L := fun E => ratioEqSymm (h E)

theorem lawAgreeTrans {X : Type u} {L K J : Law X}
    (h : LawAgree L K) (g : LawAgree K J) : LawAgree L J :=
  fun E => ratioEqTrans (h E) (g E)

/-- B10A.03: multiply all weights by a common factor. -/
def scaleAtoms {X : Type u} (k : Nat) : List (X × Nat) → List (X × Nat)
  | [] => []
  | r :: rs => (r.1, r.2 * k) :: scaleAtoms k rs

theorem scaleMass {X : Type u} (k : Nat) (rows : List (X × Nat)) :
    totalMass (scaleAtoms k rows) = totalMass rows * k := by
  induction rows with
  | nil => exact (Nat.zero_mul k).symm
  | cons r rs ih =>
    change r.2 * k + totalMass (scaleAtoms k rs) = (r.2 + totalMass rs) * k
    exact (congrArg (fun n : Nat => r.2 * k + n) ih).trans (addMul _ _ _).symm

private theorem selectedScale (b : Bool) (w k : Nat) :
    selected b (w * k) = selected b w * k := by
  cases b with
  | false => exact (Nat.zero_mul k).symm
  | true => rfl

theorem scaleEventCount {X : Type u} (k : Nat) (rows : List (X × Nat)) (E : X → Bool) :
    eventCount (scaleAtoms k rows) E = eventCount rows E * k := by
  induction rows with
  | nil => exact (Nat.zero_mul k).symm
  | cons r rs ih =>
    change selected (E r.1) (r.2 * k) + eventCount (scaleAtoms k rs) E =
      (selected (E r.1) r.2 + eventCount rs E) * k
    exact (repairAddCongr (selectedScale _ _ _) ih).trans (addMul _ _ _).symm

def rescale {X : Type u} (L : Law X) (k : Nat) (hk : 0 < k) : Law X :=
  ⟨scaleAtoms k L.atoms,
    Eq.mp (congrArg (fun n : Nat => 0 < n) (scaleMass k L.atoms).symm)
      (Nat.mul_pos L.positive hk)⟩

theorem rescaleAgreement {X : Type u} (L : Law X) (k : Nat) (hk : 0 < k) :
    LawAgree (rescale L k hk) L := by
  intro E
  change eventCount (scaleAtoms k L.atoms) E * totalMass L.atoms =
    eventCount L.atoms E * totalMass (scaleAtoms k L.atoms)
  calc
    _ = (eventCount L.atoms E * k) * totalMass L.atoms :=
      congrArg (fun n : Nat => n * totalMass L.atoms) (scaleEventCount _ _ _)
    _ = eventCount L.atoms E * (totalMass L.atoms * k) :=
      (mulRightSwap _ _ _).trans (repairMulAssoc _ _ _)
    _ = _ := congrArg (fun n : Nat => eventCount L.atoms E * n) (scaleMass _ _).symm

private theorem selectedAdd (b : Bool) (a c : Nat) :
    selected b (a + c) = selected b a + selected b c := by
  cases b <;> rfl

/-- Splitting an atom into adjacent atoms with the same label and
    additive weights preserves both total and event masses. -/
theorem splitAtomCounts {X : Type u} (x : X) (a b : Nat) (rs : List (X × Nat)) :
    totalMass ((x, a + b) :: rs) = totalMass ((x, a) :: (x, b) :: rs) ∧
    (∀ E : X → Bool, eventCount ((x, a + b) :: rs) E =
      eventCount ((x, a) :: (x, b) :: rs) E) := by
  refine ⟨Nat.add_assoc _ _ _, ?_⟩
  intro E
  change selected (E x) (a + b) + eventCount rs E =
    selected (E x) a + (selected (E x) b + eventCount rs E)
  exact (congrArg (fun n : Nat => n + eventCount rs E) (selectedAdd _ _ _)).trans
    (Nat.add_assoc _ _ _)

/-- Splitting an atom in a positive-mass law preserves its normalized
    event semantics, including the case of a zero-weight split part. -/
theorem splitAtomAgreement {X : Type u} (x : X) (a b : Nat) (rs : List (X × Nat))
    (h : 0 < totalMass ((x, a + b) :: rs)) :
    ∃ L K : Law X, L.atoms = (x, a + b) :: rs ∧
      K.atoms = (x, a) :: (x, b) :: rs ∧ LawAgree L K := by
  have hh := splitAtomCounts x a b rs
  have hk : 0 < totalMass ((x, a) :: (x, b) :: rs) :=
    Eq.mp (congrArg (fun n : Nat => 0 < n) hh.1) h
  let L : Law X := ⟨(x, a + b) :: rs, h⟩
  let K : Law X := ⟨(x, a) :: (x, b) :: rs, hk⟩
  refine ⟨L, K, rfl, rfl, ?_⟩
  intro E
  change eventCount L.atoms E * totalMass K.atoms =
    eventCount K.atoms E * totalMass L.atoms
  exact mulCongr (hh.2 E) hh.1.symm

/-- B10A.04: deterministic pushforward preserves every atom's weight.
    Duplicate output labels are deliberately retained and aggregated
    by event evaluation. -/
def mapAtoms {X : Type u} {Y : Type v} (f : X → Y) :
    List (X × Nat) → List (Y × Nat)
  | [] => []
  | r :: rs => (f r.1, r.2) :: mapAtoms f rs

theorem mapMass {X : Type u} {Y : Type v} (f : X → Y) (rows : List (X × Nat)) :
    totalMass (mapAtoms f rows) = totalMass rows := by
  induction rows with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun n : Nat => r.2 + n) ih

theorem mapEventCount {X : Type u} {Y : Type v}
    (f : X → Y) (rows : List (X × Nat)) (E : Y → Bool) :
    eventCount (mapAtoms f rows) E = eventCount rows (fun x => E (f x)) := by
  induction rows with
  | nil => rfl
  | cons r rs ih =>
    exact congrArg (fun n : Nat => selected (E (f r.1)) r.2 + n) ih

def pushforward {X : Type u} {Y : Type v} (L : Law X) (f : X → Y) : Law Y :=
  ⟨mapAtoms f L.atoms,
    Eq.mp (congrArg (fun n : Nat => 0 < n) (mapMass f L.atoms).symm) L.positive⟩

theorem pushforwardProbability {X : Type u} {Y : Type v}
    (L : Law X) (f : X → Y) (E : Y → Bool) :
    RatioEq (probability (pushforward L f) E) (probability L (fun x => E (f x))) := by
  change eventCount (mapAtoms f L.atoms) E * totalMass L.atoms =
    eventCount L.atoms (fun x => E (f x)) * totalMass (mapAtoms f L.atoms)
  exact mulCongr (mapEventCount _ _ _) (mapMass _ _).symm

/-- Equal laws remain equal under a common deterministic transformation. -/
theorem pushforwardCongr {X : Type u} {Y : Type v}
    (L K : Law X) (f : X → Y) (h : LawAgree L K) :
    LawAgree (pushforward L f) (pushforward K f) := by
  intro E
  exact ratioEqTrans (pushforwardProbability L f E)
    (ratioEqTrans (h (fun x => E (f x))) (ratioEqSymm (pushforwardProbability K f E)))

theorem pushforwardIdentity {X : Type u} (L : Law X) :
    LawAgree (pushforward L (fun x => x)) L :=
  fun E => pushforwardProbability L (fun x => x) E

theorem pushforwardComposition {X : Type u} {Y : Type v} {Z : Type w}
    (L : Law X) (f : X → Y) (g : Y → Z) :
    LawAgree (pushforward (pushforward L f) g) (pushforward L (fun x => g (f x))) := by
  intro E
  exact ratioEqTrans (pushforwardProbability (pushforward L f) g E)
    (ratioEqTrans (pushforwardProbability L f (fun y => E (g y)))
      (ratioEqSymm (pushforwardProbability L (fun x => g (f x)) E)))

end FFBBP.FiniteLaw
