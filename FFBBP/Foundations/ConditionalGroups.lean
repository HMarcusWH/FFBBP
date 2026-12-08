import FFBBP.Foundations.FiniteMoments

namespace FFBBP.ConditionalGroups

open FiniteLaw
open FiniteLaw.Arithmetic

universe u

/-- A key and its actual weighted outcome rows, not moment summaries. -/
structure Group (G : Type u) where
  key : G
  rows : List (Nat × Nat)

def keyEvent {G : Type u} [DecidableEq G] (k : G) : G × Nat → Bool :=
  fun z => decide (k = z.1)

/-- Insert a weighted outcome at the first matching key; otherwise
    introduce a new group. Processing the input from the right
    preserves the original row order within each key. -/
def insertGroup {G : Type u} [DecidableEq G] (k : G) (r : Nat × Nat) :
    List (Group G) → List (Group G)
  | [] => [⟨k, [r]⟩]
  | a :: as =>
    if k = a.key then ⟨a.key, r :: a.rows⟩ :: as
    else a :: insertGroup k r as

def groupRows {G : Type u} [DecidableEq G] :
    List ((G × Nat) × Nat) → List (Group G)
  | [] => []
  | r :: rs => insertGroup r.1.1 (r.1.2, r.2) (groupRows rs)

def absentKey {G : Type u} (k : G) : List (Group G) → Prop
  | [] => True
  | a :: as => k ≠ a.key ∧ absentKey k as

def uniqueKeys {G : Type u} : List (Group G) → Prop
  | [] => True
  | a :: as => absentKey a.key as ∧ uniqueKeys as

def nonemptyGroups {G : Type u} : List (Group G) → Prop
  | [] => True
  | a :: as => (∃ r rs, a.rows = r :: rs) ∧ nonemptyGroups as

def occurs {G : Type u} (a : Group G) : List (Group G) → Prop
  | [] => False
  | b :: bs => a = b ∨ occurs a bs

def lookupRows {G : Type u} [DecidableEq G] (k : G) :
    List (Group G) → List (Nat × Nat)
  | [] => []
  | a :: as => if k = a.key then a.rows else lookupRows k as

/-- Independent specification: keep exactly the joint rows with key k. -/
def selectRows {G : Type u} [DecidableEq G] (k : G) :
    List ((G × Nat) × Nat) → List (Nat × Nat)
  | [] => []
  | r :: rs =>
    if k = r.1.1 then (r.1.2, r.2) :: selectRows k rs
    else selectRows k rs

/-- D01: inserting a different key preserves absence. -/
theorem insertAbsent {G : Type u} [DecidableEq G] (k g : G)
    (r : Nat × Nat) (gs : List (Group G)) (hkg : k ≠ g)
    (ha : absentKey k gs) : absentKey k (insertGroup g r gs) := by
  induction gs with
  | nil => exact ⟨hkg, True.intro⟩
  | cons a as ih =>
    cases (inferInstance : Decidable (g = a.key)) with
    | isTrue h =>
      rw [insertGroup, ite_eq_left h]
      exact ha
    | isFalse h =>
      rw [insertGroup, ite_eq_right h]
      exact ⟨ha.1, ih ha.2⟩

theorem insertUnique {G : Type u} [DecidableEq G] (k : G)
    (r : Nat × Nat) (gs : List (Group G)) (hu : uniqueKeys gs) :
    uniqueKeys (insertGroup k r gs) := by
  induction gs with
  | nil => exact ⟨True.intro, True.intro⟩
  | cons a as ih =>
    cases (inferInstance : Decidable (k = a.key)) with
    | isTrue h =>
      rw [insertGroup, ite_eq_left h]
      exact hu
    | isFalse h =>
      rw [insertGroup, ite_eq_right h]
      exact ⟨insertAbsent a.key k r as (fun he => h he.symm) hu.1, ih hu.2⟩

theorem groupedUnique {G : Type u} [DecidableEq G]
    (xs : List ((G × Nat) × Nat)) : uniqueKeys (groupRows xs) := by
  induction xs with
  | nil => exact True.intro
  | cons r rs ih => exact insertUnique r.1.1 (r.1.2, r.2) (groupRows rs) ih

theorem insertNonempty {G : Type u} [DecidableEq G] (k : G)
    (r : Nat × Nat) (gs : List (Group G)) (h : nonemptyGroups gs) :
    nonemptyGroups (insertGroup k r gs) := by
  induction gs with
  | nil => exact ⟨⟨r, [], rfl⟩, True.intro⟩
  | cons a as ih =>
    cases (inferInstance : Decidable (k = a.key)) with
    | isTrue he =>
      rw [insertGroup, ite_eq_left he]
      exact ⟨⟨r, a.rows, rfl⟩, h.2⟩
    | isFalse he =>
      rw [insertGroup, ite_eq_right he]
      exact ⟨h.1, ih h.2⟩

theorem groupedNonempty {G : Type u} [DecidableEq G]
    (xs : List ((G × Nat) × Nat)) : nonemptyGroups (groupRows xs) := by
  induction xs with
  | nil => exact True.intro
  | cons r rs ih => exact insertNonempty r.1.1 (r.1.2, r.2) (groupRows rs) ih

/-- D01: exact per-key row accounting under insertion. -/
theorem lookupInsert {G : Type u} [DecidableEq G] (k g : G)
    (r : Nat × Nat) (gs : List (Group G)) :
    lookupRows k (insertGroup g r gs) =
      if k = g then r :: lookupRows k gs else lookupRows k gs := by
  induction gs with
  | nil => rfl
  | cons a as ih =>
    cases (inferInstance : Decidable (g = a.key)) with
    | isTrue h =>
      cases (inferInstance : Decidable (k = g)) with
      | isTrue hk =>
        have hka : k = a.key := hk.trans h
        have hi : insertGroup g r (a :: as) =
            (⟨a.key, r :: a.rows⟩ : Group G) :: as :=
          ite_eq_left h
        have hl : lookupRows k ((⟨a.key, r :: a.rows⟩ : Group G) :: as) =
            r :: a.rows :=
          ite_eq_left hka
        have ho : lookupRows k (a :: as) = a.rows := ite_eq_left hka
        calc
          _ = lookupRows k ((⟨a.key, r :: a.rows⟩ : Group G) :: as) :=
            congrArg (lookupRows k) hi
          _ = r :: a.rows := hl
          _ = r :: lookupRows k (a :: as) :=
            congrArg (fun rs : List (Nat × Nat) => r :: rs) ho.symm
          _ = _ := (ite_eq_left hk).symm
      | isFalse hk =>
        have hka : k ≠ a.key := fun he => hk (he.trans h.symm)
        have hi : insertGroup g r (a :: as) =
            (⟨a.key, r :: a.rows⟩ : Group G) :: as :=
          ite_eq_left h
        have hl : lookupRows k ((⟨a.key, r :: a.rows⟩ : Group G) :: as) =
            lookupRows k as :=
          ite_eq_right hka
        have ho : lookupRows k (a :: as) = lookupRows k as := ite_eq_right hka
        calc
          _ = lookupRows k ((⟨a.key, r :: a.rows⟩ : Group G) :: as) :=
            congrArg (lookupRows k) hi
          _ = lookupRows k as := hl
          _ = lookupRows k (a :: as) := ho.symm
          _ = _ := (ite_eq_right hk).symm
    | isFalse h =>
      cases (inferInstance : Decidable (k = a.key)) with
      | isTrue hka =>
        have hk : k ≠ g := fun he => h (he.symm.trans hka)
        have hi : insertGroup g r (a :: as) = a :: insertGroup g r as :=
          ite_eq_right h
        have hl : lookupRows k (a :: insertGroup g r as) = a.rows :=
          ite_eq_left hka
        have ho : lookupRows k (a :: as) = a.rows := ite_eq_left hka
        calc
          _ = lookupRows k (a :: insertGroup g r as) :=
            congrArg (lookupRows k) hi
          _ = a.rows := hl
          _ = lookupRows k (a :: as) := ho.symm
          _ = _ := (ite_eq_right hk).symm
      | isFalse hka =>
        have hi : insertGroup g r (a :: as) = a :: insertGroup g r as :=
          ite_eq_right h
        have hl : lookupRows k (a :: insertGroup g r as) =
            lookupRows k (insertGroup g r as) :=
          ite_eq_right hka
        have ho : lookupRows k (a :: as) = lookupRows k as := ite_eq_right hka
        calc
          _ = lookupRows k (a :: insertGroup g r as) :=
            congrArg (lookupRows k) hi
          _ = lookupRows k (insertGroup g r as) := hl
          _ = (if k = g then r :: lookupRows k as else lookupRows k as) := ih
          _ = _ := congrArg (fun rs : List (Nat × Nat) =>
            if k = g then r :: rs else rs) ho.symm

theorem lookupGrouped {G : Type u} [DecidableEq G] (k : G)
    (xs : List ((G × Nat) × Nat)) :
    lookupRows k (groupRows xs) = selectRows k xs := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    change lookupRows k (insertGroup r.1.1 (r.1.2, r.2) (groupRows rs)) =
      (if k = r.1.1 then (r.1.2, r.2) :: selectRows k rs else selectRows k rs)
    exact (lookupInsert k r.1.1 (r.1.2, r.2) (groupRows rs)).trans
      (congrArg (fun zs : List (Nat × Nat) =>
        if k = r.1.1 then (r.1.2, r.2) :: zs else zs) ih)

theorem lookupAbsent {G : Type u} [DecidableEq G] (k : G)
    (gs : List (Group G)) (h : absentKey k gs) :
    lookupRows k gs = [] := by
  induction gs with
  | nil => rfl
  | cons a as ih =>
    rw [lookupRows, ite_eq_right h.1]
    exact ih h.2

private theorem absentOccurrence {G : Type u} (k : G) (a : Group G)
    (gs : List (Group G)) (h : absentKey k gs) (hm : occurs a gs) :
    k ≠ a.key := by
  induction gs with
  | nil => exact False.elim hm
  | cons b bs ih =>
    cases hm with
    | inl he =>
      intro heq
      exact h.1 (heq.trans (congrArg (fun z : Group G => z.key) he))
    | inr ht => exact ih h.2 ht

/-- Every actual group in a unique-key list is recovered by its key. -/
theorem lookupOccurrence {G : Type u} [DecidableEq G] (a : Group G)
    (gs : List (Group G)) (hu : uniqueKeys gs) (hm : occurs a gs) :
    lookupRows a.key gs = a.rows := by
  induction gs with
  | nil => exact False.elim hm
  | cons b bs ih =>
    cases hm with
    | inl he =>
      subst a
      exact ite_eq_left rfl
    | inr ht =>
      have hn : a.key ≠ b.key := fun he =>
        (absentOccurrence b.key a bs hu.1 ht) he.symm
      rw [lookupRows, ite_eq_right hn]
      exact ih hu.2 ht

theorem groupedOccurrenceRows {G : Type u} [DecidableEq G]
    (a : Group G) (xs : List ((G × Nat) × Nat))
    (hm : occurs a (groupRows xs)) :
    a.rows = selectRows a.key xs :=
  (lookupOccurrence a (groupRows xs) (groupedUnique xs) hm).symm.trans
    (lookupGrouped a.key xs)

/-- D02: arbitrary nonnegative natural test functions are accounted
    for directly, not inferred from observational law equivalence. -/
def groupWeightedSum {G : Type u} : List (Group G) → (Nat → Nat) → Nat
  | [], _ => 0
  | a :: as, f => weightedSum a.rows f + groupWeightedSum as f

private theorem addSwap (a b c : Nat) : a + (b + c) = b + (a + c) :=
  ((Nat.add_assoc a b c).symm.trans
    (congrArg (fun z : Nat => z + c) (Nat.add_comm a b))).trans
      (Nat.add_assoc b a c)

theorem groupWeightedInsert {G : Type u} [DecidableEq G] (k : G)
    (r : Nat × Nat) (gs : List (Group G)) (f : Nat → Nat) :
    groupWeightedSum (insertGroup k r gs) f =
      r.2 * f r.1 + groupWeightedSum gs f := by
  induction gs with
  | nil => rfl
  | cons a as ih =>
    cases (inferInstance : Decidable (k = a.key)) with
    | isTrue h =>
      rw [insertGroup, ite_eq_left h]
      exact Nat.add_assoc (r.2 * f r.1) (weightedSum a.rows f) (groupWeightedSum as f)
    | isFalse h =>
      rw [insertGroup, ite_eq_right h]
      change weightedSum a.rows f + groupWeightedSum (insertGroup k r as) f =
        r.2 * f r.1 + (weightedSum a.rows f + groupWeightedSum as f)
      exact (congrArg (fun n : Nat => weightedSum a.rows f + n) ih).trans
        (addSwap (weightedSum a.rows f) (r.2 * f r.1) (groupWeightedSum as f))

theorem groupWeightedAccounting {G : Type u} [DecidableEq G]
    (xs : List ((G × Nat) × Nat)) (f : Nat → Nat) :
    groupWeightedSum (groupRows xs) f = weightedSum xs (fun z => f z.2) := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    exact (groupWeightedInsert r.1.1 (r.1.2, r.2) (groupRows rs) f).trans
      (congrArg (fun n : Nat => r.2 * f r.1.2 + n) ih)

private theorem selectedTrue (P : Prop) [Decidable P] (h : P) (w : Nat) :
    selected (decide P) w = w :=
  congrArg (fun b : Bool => selected b w) (decide_eq_true h)

private theorem selectedFalse (P : Prop) [Decidable P] (h : ¬ P) (w : Nat) :
    selected (decide P) w = 0 :=
  congrArg (fun b : Bool => selected b w) (decide_eq_false h)

/-- The filtered rows have the same weighted integrals as the
    accepted zero-padded restriction of the original joint law. -/
theorem selectedRowsWeighted {G : Type u} [DecidableEq G] (k : G)
    (xs : List ((G × Nat) × Nat)) (f : Nat → Nat) :
    weightedSum (selectRows k xs) f =
      weightedSum (restrictAtoms (keyEvent k) xs) (fun z => f z.2) := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    cases (inferInstance : Decidable (k = r.1.1)) with
    | isTrue h =>
      rw [selectRows, ite_eq_left h]
      change r.2 * f r.1.2 + weightedSum (selectRows k rs) f =
        selected (decide (k = r.1.1)) r.2 * f r.1.2 +
          weightedSum (restrictAtoms (keyEvent k) rs) (fun z => f z.2)
      exact repairAddCongr
        (congrArg (fun n : Nat => n * f r.1.2) (selectedTrue (k = r.1.1) h r.2).symm) ih
    | isFalse h =>
      rw [selectRows, ite_eq_right h]
      let tail := weightedSum (restrictAtoms (keyEvent k) rs) (fun z => f z.2)
      change weightedSum (selectRows k rs) f =
        selected (decide (k = r.1.1)) r.2 * f r.1.2 + tail
      have hz : selected (decide (k = r.1.1)) r.2 * f r.1.2 = 0 :=
        (congrArg (fun n : Nat => n * f r.1.2) (selectedFalse (k = r.1.1) h r.2)).trans
          (Nat.zero_mul (f r.1.2))
      exact ih.trans ((Nat.zero_add tail).symm.trans
        (congrArg (fun n : Nat => n + tail) hz.symm))

theorem lookupWeightedRestriction {G : Type u} [DecidableEq G] (k : G)
    (xs : List ((G × Nat) × Nat)) (f : Nat → Nat) :
    weightedSum (lookupRows k (groupRows xs)) f =
      weightedSum (restrictAtoms (keyEvent k) xs) (fun z => f z.2) :=
  (congrArg (fun rows : List (Nat × Nat) => weightedSum rows f) (lookupGrouped k xs)).trans
    (selectedRowsWeighted k xs f)

private theorem sumOne {X : Type u} (xs : List (X × Nat)) :
    weightedSum xs (fun _ => 1) = totalMass xs :=
  (weightedSumConst xs 1).trans (Nat.mul_one (totalMass xs))

theorem lookupEventCount {G : Type u} [DecidableEq G] (k : G)
    (xs : List ((G × Nat) × Nat)) (E : Nat → Bool) :
    eventCount (lookupRows k (groupRows xs)) E =
      eventCount xs (fun z => keyEvent k z && E z.2) := by
  calc
    _ = weightedSum (lookupRows k (groupRows xs)) (fun x => selected (E x) 1) :=
      (weightedSumIndicator _ E).symm
    _ = weightedSum (restrictAtoms (keyEvent k) xs) (fun z => selected (E z.2) 1) :=
      lookupWeightedRestriction k xs (fun x : Nat => selected (E x) 1)
    _ = eventCount (restrictAtoms (keyEvent k) xs) (fun z => E z.2) :=
      weightedSumIndicator _ (fun z : G × Nat => E z.2)
    _ = _ := restrictEventCount xs (fun z : G × Nat => E z.2) (keyEvent k)

/-- D03: all aggregate masses and moments are taken from the rows. -/
def groupMass {G : Type u} : List (Group G) → Nat
  | [] => 0
  | a :: as => totalMass a.rows + groupMass as

def groupFirst {G : Type u} (gs : List (Group G)) : Nat :=
  groupWeightedSum gs (fun x => x)

def groupSecond {G : Type u} (gs : List (Group G)) : Nat :=
  groupWeightedSum gs (fun x => x * x)

theorem groupMassWeightedOne {G : Type u} (gs : List (Group G)) :
    groupWeightedSum gs (fun _ => 1) = groupMass gs := by
  induction gs with
  | nil => rfl
  | cons a as ih => exact repairAddCongr (sumOne a.rows) ih

theorem groupMassAccounting {G : Type u} [DecidableEq G]
    (xs : List ((G × Nat) × Nat)) : groupMass (groupRows xs) = totalMass xs :=
  (groupMassWeightedOne (groupRows xs)).symm.trans
    ((groupWeightedAccounting xs (fun _ => 1)).trans (sumOne xs))

theorem groupFirstAccounting {G : Type u} [DecidableEq G]
    (xs : List ((G × Nat) × Nat)) :
    groupFirst (groupRows xs) = firstMoment (mapAtoms (fun z : G × Nat => z.2) xs) :=
  (groupWeightedAccounting xs (fun x => x)).trans
    (weightedSumMap xs (fun z : G × Nat => z.2) (fun x : Nat => x)).symm

theorem groupSecondAccounting {G : Type u} [DecidableEq G]
    (xs : List ((G × Nat) × Nat)) :
    groupSecond (groupRows xs) = secondMoment (mapAtoms (fun z : G × Nat => z.2) xs) :=
  (groupWeightedAccounting xs (fun x => x * x)).trans
    (weightedSumMap xs (fun z : G × Nat => z.2) (fun x : Nat => x * x)).symm

theorem lookupMass {G : Type u} [DecidableEq G] (k : G)
    (xs : List ((G × Nat) × Nat)) :
    totalMass (lookupRows k (groupRows xs)) = eventCount xs (keyEvent k) :=
  (sumOne (lookupRows k (groupRows xs))).symm.trans
    ((lookupWeightedRestriction k xs (fun _ => 1)).trans
      ((sumOne (restrictAtoms (keyEvent k) xs)).trans (restrictMass xs (keyEvent k))))

/-- A zero-mass raw list has no nonzero weighted integral. -/
theorem weightedAllZero {X : Type u} (xs : List (X × Nat)) (f : X → Nat)
    (h : allZero xs) : weightedSum xs f = 0 := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    change r.2 * f r.1 + weightedSum rs f = 0
    exact repairAddCongr
      ((congrArg (fun n : Nat => n * f r.1) h.1).trans (Nat.zero_mul (f r.1)))
      (ih h.2)

theorem zeroMassMoments (xs : List (Nat × Nat)) (h : totalMass xs = 0) :
    firstMoment xs = 0 ∧ secondMoment xs = 0 ∧ varianceNumerator xs = 0 := by
  have hz : allZero xs := (massZeroIff xs).mp h
  have hs : firstMoment xs = 0 := weightedAllZero xs (fun x => x) hz
  have ht : secondMoment xs = 0 := weightedAllZero xs (fun x => x * x) hz
  refine ⟨hs, ht, ?_⟩
  change totalMass xs * secondMoment xs - firstMoment xs * firstMoment xs = 0
  calc
    _ = (0 * 0) - (0 * 0) :=
      (congrArg (fun n : Nat => n - firstMoment xs * firstMoment xs) (mulCongr h ht)).trans
        (congrArg (fun n : Nat => (0 * 0) - n) (mulCongr hs hs))
    _ = 0 := rfl

/-- D04: positive groups normalize; null groups do not. -/
def groupLaw {G : Type u} [DecidableEq G] (L : Law (G × Nat)) (k : G)
    (h : 0 < totalMass (lookupRows k (groupRows L.atoms))) : Law Nat :=
  ⟨lookupRows k (groupRows L.atoms), h⟩

theorem groupPositiveIff {G : Type u} [DecidableEq G] (L : Law (G × Nat)) (k : G) :
    0 < totalMass (lookupRows k (groupRows L.atoms)) ↔
      0 < eventCount L.atoms (keyEvent k) := by
  constructor
  · intro h
    exact Eq.mp (congrArg (fun n : Nat => 0 < n) (lookupMass k L.atoms)) h
  · intro h
    exact Eq.mp (congrArg (fun n : Nat => 0 < n) (lookupMass k L.atoms).symm) h

theorem groupNullRejected {G : Type u} [DecidableEq G] (L : Law (G × Nat)) (k : G)
    (h : eventCount L.atoms (keyEvent k) = 0) :
    ¬ ∃ K : Law Nat, K.atoms = lookupRows k (groupRows L.atoms) := by
  intro he
  have hp := (groupPositiveIff L k).mp ((normalizationExists _).mp he)
  exact Nat.not_lt_zero 0 (Eq.mp (congrArg (fun n : Nat => 0 < n) h) hp)

def labelConditionalLaw {G : Type u} [DecidableEq G] (L : Law (G × Nat)) (k : G)
    (h : 0 < eventCount L.atoms (keyEvent k)) : Law Nat :=
  pushforward (condition L (keyEvent k) h) (fun z => z.2)

theorem groupConditionalMass {G : Type u} [DecidableEq G] (L : Law (G × Nat)) (k : G)
    (h : 0 < eventCount L.atoms (keyEvent k)) :
    totalMass (labelConditionalLaw L k h).atoms =
      totalMass (lookupRows k (groupRows L.atoms)) :=
  (mapMass (fun z : G × Nat => z.2) (restrictAtoms (keyEvent k) L.atoms)).trans
    ((restrictMass L.atoms (keyEvent k)).trans (lookupMass k L.atoms).symm)

theorem groupConditionalAgreement {G : Type u} [DecidableEq G]
    (L : Law (G × Nat)) (k : G)
    (hp : 0 < totalMass (lookupRows k (groupRows L.atoms)))
    (hq : 0 < eventCount L.atoms (keyEvent k)) :
    LawAgree (groupLaw L k hp) (labelConditionalLaw L k hq) := by
  intro E
  let xs := lookupRows k (groupRows L.atoms)
  let ys := (labelConditionalLaw L k hq).atoms
  have he : eventCount xs E = eventCount ys E :=
    (lookupEventCount k L.atoms E).trans
      (((mapEventCount (fun z : G × Nat => z.2) (restrictAtoms (keyEvent k) L.atoms) E).trans
        (restrictEventCount L.atoms (fun z : G × Nat => E z.2) (keyEvent k))).symm)
  change eventCount xs E * totalMass ys = eventCount ys E * totalMass xs
  exact mulCongr he (groupConditionalMass L k hq)

theorem groupConditionalExpectation {G : Type u} [DecidableEq G]
    (L : Law (G × Nat)) (k : G)
    (hp : 0 < totalMass (lookupRows k (groupRows L.atoms)))
    (hq : 0 < eventCount L.atoms (keyEvent k)) (f : Nat → Nat) :
    RatioEq (expectation (groupLaw L k hp) f) (expectation (labelConditionalLaw L k hq) f) := by
  let xs := lookupRows k (groupRows L.atoms)
  let ys := (labelConditionalLaw L k hq).atoms
  have he : weightedSum xs f = weightedSum ys f :=
    (lookupWeightedRestriction k L.atoms f).trans
      (weightedSumMap (restrictAtoms (keyEvent k) L.atoms) (fun z : G × Nat => z.2) f).symm
  change weightedSum xs f * totalMass ys = weightedSum ys f * totalMass xs
  exact mulCongr he (groupConditionalMass L k hq)

/-- The per-key group weight is the probability of the label event. -/
theorem groupLabelProbability {G : Type u} [DecidableEq G] (L : Law (G × Nat)) (k : G) :
    RatioEq (⟨totalMass (lookupRows k (groupRows L.atoms)),
      totalMass L.atoms, L.positive⟩ : Ratio) (probability L (keyEvent k)) :=
  congrArg (fun n : Nat => n * totalMass L.atoms) (lookupMass k L.atoms)

def groupWeightSum {G : Type u} (d : Nat) (hd : 0 < d) :
    List (Group G) → Ratio
  | [] => zeroRatio
  | a :: as => ratioAdd ⟨totalMass a.rows, d, hd⟩ (groupWeightSum d hd as)

theorem groupWeightSumCommon {G : Type u} (d : Nat) (hd : 0 < d)
    (gs : List (Group G)) :
    RatioEq (groupWeightSum d hd gs) ⟨groupMass gs, d, hd⟩ := by
  induction gs with
  | nil =>
    change 0 * d = 0 * 1
    exact (Nat.zero_mul d).trans (Nat.zero_mul 1).symm
  | cons a as ih =>
    exact ratioEqTrans
      (ratioAddCongr (ratioEqRefl (⟨totalMass a.rows, d, hd⟩ : Ratio)) ih)
      (ratioAddCommon (totalMass a.rows) (groupMass as) d hd)

/-- The constructed partition carries probability one. -/
theorem groupWeightsNormalize {G : Type u} [DecidableEq G] (L : Law (G × Nat)) :
    RatioEq (groupWeightSum (totalMass L.atoms) L.positive (groupRows L.atoms)) oneRatio := by
  have h1 := groupWeightSumCommon (totalMass L.atoms) L.positive (groupRows L.atoms)
  have h2 : RatioEq (⟨groupMass (groupRows L.atoms), totalMass L.atoms, L.positive⟩ : Ratio)
      oneRatio := by
    change groupMass (groupRows L.atoms) * 1 = 1 * totalMass L.atoms
    exact (Nat.mul_one _).trans ((groupMassAccounting L.atoms).trans (Nat.one_mul _).symm)
  exact ratioEqTrans h1 h2

end FFBBP.ConditionalGroups
