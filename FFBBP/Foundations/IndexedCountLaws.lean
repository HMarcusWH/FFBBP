import FFBBP.Foundations.ChannelVariation

namespace FFBBP.IndexedCountLaws

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open FiniteProbability (countSum pairRowL1)
open BernoulliVariation (gapScaleRight)
open ConditionalMoments (ratioByComponents)

/-- Actual consecutive indexed weights, retaining zero-weight rows. -/
def indexedAtoms (i : Nat) : List Nat → List (Nat × Nat)
  | [] => []
  | w :: ws => (i,w) :: indexedAtoms (i+1) ws

def indexKeys (i : Nat) : Nat → List Nat
  | 0 => []
  | n+1 => i :: indexKeys (i+1) n

def indexedValue (i : Nat) (x : Nat) : List Nat → Nat
  | [] => 0
  | w :: ws => if i=x then w else indexedValue (i+1) x ws

theorem indexedAtomsMass (i : Nat) (ws : List Nat) :
    totalMass (indexedAtoms i ws) = countSum ws := by
  induction ws generalizing i with
  | nil => rfl
  | cons w ws ih =>
    exact congrArg (fun z : Nat => w+z) (ih (i+1))

theorem indexKeysLength (i n : Nat) : (indexKeys i n).length = n := by
  induction n generalizing i with
  | zero => rfl
  | succ n ih => exact congrArg Nat.succ (ih (i+1))

theorem indexKeysLower (i n x : Nat) (hx : occurs x (indexKeys i n)) :
    i ≤ x := by
  induction n generalizing i with
  | zero => exact False.elim hx
  | succ n ih =>
    cases hx with
    | inl he => exact Nat.le_of_eq he.symm
    | inr ht => exact Nat.le_trans (Nat.le_succ i) (ih (i+1) ht)

theorem indexKeysUpper (i n x : Nat) (hx : occurs x (indexKeys i n)) :
    x < i+n := by
  induction n generalizing i with
  | zero => exact False.elim hx
  | succ n ih =>
    cases hx with
    | inl he =>
      subst x
      exact Nat.lt_succ_of_le (Nat.le_add_right i n)
    | inr ht =>
      exact Eq.mp (congrArg (fun z : Nat => x < z) (Nat.succ_add i n))
        (ih (i+1) ht)

theorem indexKeysContains (i n x : Nat) (hl : i ≤ x) (hu : x < i+n) :
    occurs x (indexKeys i n) := by
  induction n generalizing i with
  | zero => exact False.elim ((Nat.not_le_of_lt hu) hl)
  | succ n ih =>
    cases Nat.lt_or_ge i x with
    | inl h =>
      have ht : x < (i+1)+n :=
        Eq.mp (congrArg (fun z : Nat => x < z) (Nat.succ_add i n).symm) hu
      exact Or.inr (ih (i+1) h ht)
    | inr h => exact Or.inl (Nat.le_antisymm h hl)

theorem indexKeysDistinct (i n : Nat) : distinct (indexKeys i n) := by
  induction n generalizing i with
  | zero => exact True.intro
  | succ n ih =>
    exact ⟨fun h => (Nat.not_le_of_lt (Nat.lt_succ_self i))
      (indexKeysLower (i+1) n i h), ih (i+1)⟩

theorem indexedAtomsOccurs (i x : Nat) (ws : List Nat) :
    inputOccurs x (indexedAtoms i ws) ↔ occurs x (indexKeys i ws.length) := by
  induction ws generalizing i with
  | nil => exact ⟨fun h => h, fun h => h⟩
  | cons w ws ih =>
    constructor
    · intro h
      cases h with
      | inl he => exact Or.inl he
      | inr ht => exact Or.inr ((ih (i+1)).mp ht)
    · intro h
      cases h with
      | inl he => exact Or.inl he
      | inr ht => exact Or.inr ((ih (i+1)).mpr ht)

theorem indexedAtomsCover (i : Nat) (ws : List Nat) :
    covers (indexKeys i ws.length) (indexedAtoms i ws) :=
  fun x hx => (indexedAtomsOccurs i x ws).mp hx

theorem indexedOutsideZero (i x : Nat) (ws : List Nat)
    (h : x < i ∨ i+ws.length ≤ x) :
    atomCount (indexedAtoms i ws) x = 0 := by
  apply absentAtomCount
  intro hx
  have hk := (indexedAtomsOccurs i x ws).mp hx
  cases h with
  | inl hl => exact (Nat.not_le_of_lt hl) (indexKeysLower i ws.length x hk)
  | inr hu => exact (Nat.not_le_of_lt (indexKeysUpper i ws.length x hk)) hu

theorem indexedAtomCount (i x : Nat) (ws : List Nat) :
    atomCount (indexedAtoms i ws) x = indexedValue i x ws := by
  induction ws generalizing i with
  | nil => rfl
  | cons w ws ih =>
    cases (inferInstance : Decidable (i=x)) with
    | isTrue h =>
      subst x
      have ht := indexedOutsideZero (i+1) i ws (Or.inl (Nat.lt_succ_self i))
      have hh : selected (decide (i=i)) w = w :=
        congrArg (fun b : Bool => selected b w) (decide_eq_true rfl)
      change selected (decide (i=i)) w + atomCount (indexedAtoms (i+1) ws) i =
        if i=i then w else indexedValue (i+1) i ws
      exact (repairAddCongr hh ht).trans ((Nat.add_zero w).trans (ite_eq_left rfl).symm)
    | isFalse h =>
      have hh : selected (decide (i=x)) w = 0 :=
        congrArg (fun b : Bool => selected b w) (decide_eq_false h)
      change selected (decide (i=x)) w + atomCount (indexedAtoms (i+1) ws) x =
        if i=x then w else indexedValue (i+1) x ws
      exact (repairAddCongr hh (ih (i+1))).trans
        ((Nat.zero_add _).trans (ite_eq_right h).symm)

theorem indexedAtomHead (i w : Nat) (ws : List Nat) :
    atomCount (indexedAtoms i (w::ws)) i = w :=
  (indexedAtomCount i i (w::ws)).trans (ite_eq_left rfl)

theorem indexedAtomTail (i x w : Nat) (ws : List Nat) (h : i ≠ x) :
    atomCount (indexedAtoms i (w::ws)) x =
      atomCount (indexedAtoms (i+1) ws) x :=
  (indexedAtomCount i x (w::ws)).trans
    ((ite_eq_right h).trans (indexedAtomCount (i+1) x ws).symm)

/-- Incrementing the first input label shifts the score argument.
    This is used by the recursive legacy row-index kernel. -/
theorem indexedWeightedShift (i : Nat) (ws : List Nat) (f : Nat → Nat) :
    weightedSum (indexedAtoms (i+1) ws) f =
      weightedSum (indexedAtoms i ws) (fun x => f (x+1)) := by
  induction ws generalizing i with
  | nil => rfl
  | cons w ws ih =>
    exact congrArg (fun z : Nat => w*f (i+1)+z) (ih (i+1))

def pairWeight (left : Bool) (z : Nat × Nat) : Nat :=
  match left with
  | true => z.1
  | false => z.2

def pairWeights (left : Bool) : List (Nat × Nat) → List Nat
  | [] => []
  | z :: zs => pairWeight left z :: pairWeights left zs

def pairAtoms (i : Nat) (left : Bool) (zs : List (Nat × Nat)) : List (Nat × Nat) :=
  indexedAtoms i (pairWeights left zs)

theorem pairWeightsLength (left : Bool) (zs : List (Nat × Nat)) :
    (pairWeights left zs).length = zs.length := by
  induction zs with
  | nil => rfl
  | cons z zs ih => exact congrArg Nat.succ ih

theorem pairAtomsMass (i : Nat) (left : Bool) (zs : List (Nat × Nat)) :
    totalMass (pairAtoms i left zs) = countSum (pairWeights left zs) :=
  indexedAtomsMass i (pairWeights left zs)

theorem pairAtomsCover (i : Nat) (left : Bool) (zs : List (Nat × Nat)) :
    covers (indexKeys i zs.length) (pairAtoms i left zs) :=
  Eq.mp (congrArg (fun n : Nat => covers (indexKeys i n) (pairAtoms i left zs))
    (pairWeightsLength left zs)) (indexedAtomsCover i (pairWeights left zs))

/-- Both sides use one actual indexed support, not matched by weight. -/
theorem indexedPairL1 (i : Nat) (zs : List (Nat × Nat)) :
    l1Count (indexKeys i zs.length) (atomCount (pairAtoms i true zs))
      (atomCount (pairAtoms i false zs)) = pairRowL1 zs := by
  induction zs generalizing i with
  | nil => rfl
  | cons z zs ih =>
    let ks := indexKeys (i+1) zs.length
    let P := atomCount (pairAtoms i true (z::zs))
    let Q := atomCount (pairAtoms i false (z::zs))
    let p := atomCount (pairAtoms (i+1) true zs)
    let q := atomCount (pairAtoms (i+1) false zs)
    have hp : P i = z.1 := indexedAtomHead i z.1 (pairWeights true zs)
    have hq : Q i = z.2 := indexedAtomHead i z.2 (pairWeights false zs)
    have ht : l1Count ks P Q = l1Count ks p q := by
      apply sumOnCongr
      intro x hx
      have hn : i ≠ x := by
        intro he
        subst x
        exact (Nat.not_le_of_lt (Nat.lt_succ_self i))
          (indexKeysLower (i+1) zs.length i hx)
      have hpx : P x = p x := indexedAtomTail i x z.1 (pairWeights true zs) hn
      have hqx : Q x = q x := indexedAtomTail i x z.2 (pairWeights false zs) hn
      exact (congrArg (fun a : Nat => FiniteProbability.gap a (Q x)) hpx).trans
        (congrArg (fun b : Nat => FiniteProbability.gap (p x) b) hqx)
    change FiniteProbability.gap (P i) (Q i) + l1Count ks P Q =
      FiniteProbability.gap z.1 z.2 + pairRowL1 zs
    exact repairAddCongr
      ((congrArg (fun a : Nat => FiniteProbability.gap a (Q i)) hp).trans
        (congrArg (fun b : Nat => FiniteProbability.gap z.1 b) hq))
      (ht.trans (ih (i+1)))

/-- A positive, equal-total paired count law. No implicit renormalization. -/
def pairLaw (i : Nat) (left : Bool) (zs : List (Nat × Nat))
    (M : Nat) (hM : 0 < M) (h : totalMass (pairAtoms i left zs) = M) : Law Nat :=
  ⟨pairAtoms i left zs,
    Eq.mp (congrArg (fun z : Nat => 0 < z) h.symm) hM⟩

theorem pairLawMass (i : Nat) (left : Bool) (zs : List (Nat × Nat))
    (M : Nat) (hM : 0 < M) (h : totalMass (pairAtoms i left zs) = M) :
    totalMass (pairLaw i left zs M hM h).atoms = M := h

theorem commonCountIndexedScale (L Q : Law Nat) (M x : Nat)
    (h : totalMass Q.atoms = M) :
    commonCount L Q x = atomCount L.atoms x * M :=
  congrArg (fun z : Nat => atomCount L.atoms x * z) h

/-- C05: exact half-L1 interpretation on the same indexed paired rows.
    The second factor M in the common denominator is canceled by
    the derived common-count numerator scale, not by assumption. -/
theorem indexedPairVariation (i : Nat) (zs : List (Nat × Nat))
    (M : Nat) (hM : 0 < M)
    (hl : totalMass (pairAtoms i true zs) = M)
    (hq : totalMass (pairAtoms i false zs) = M) :
    RatioEq (totalVariation (pairLaw i true zs M hM hl)
      (pairLaw i false zs M hM hq))
      ⟨pairRowL1 zs,2*M,Nat.mul_pos (Nat.zero_lt_succ 1) hM⟩ := by
  let L := pairLaw i true zs M hM hl
  let Q := pairLaw i false zs M hM hq
  let ks := indexKeys i zs.length
  have hd : distinct ks := indexKeysDistinct i zs.length
  have hcl : covers ks L.atoms := pairAtomsCover i true zs
  have hcq : covers ks Q.atoms := pairAtomsCover i false zs
  have he : RatioEq (totalVariation L Q) (totalVariationOn L Q ks) :=
    variationOnIndependent L Q (commonSupport L Q) ks
      (commonSupportDistinct L Q) (commonSupportCoversLeft L Q)
      (commonSupportCoversRight L Q) hd hcl hcq
  have hnum : l1Count ks (commonCount L Q) (commonCount Q L) = pairRowL1 zs*M := by
    calc
      _ = sumOn ks (fun x => FiniteProbability.gap (atomCount L.atoms x)
          (atomCount Q.atoms x)*M) := by
        apply sumOnCongr
        intro x _
        have ha := commonCountIndexedScale L Q M x hq
        have hb := commonCountIndexedScale Q L M x hl
        exact ((congrArg (fun a : Nat => FiniteProbability.gap a (commonCount Q L x)) ha).trans
          (congrArg (fun b : Nat => FiniteProbability.gap (atomCount L.atoms x*M) b) hb)).trans
          (gapScaleRight (atomCount L.atoms x) (atomCount Q.atoms x) M)
      _ = l1Count ks (atomCount L.atoms) (atomCount Q.atoms)*M :=
        sumOnMulRight ks _ M
      _ = _ := congrArg (fun z : Nat => z*M) (indexedPairL1 i zs)
  have hden : 2*commonDen L Q = (2*M)*M :=
    (congrArg (fun z : Nat => 2*z) (mulCongr hl hq)).trans
      (repairMulAssoc 2 M M).symm
  let R : Ratio := ⟨pairRowL1 zs,2*M,Nat.mul_pos (Nat.zero_lt_succ 1) hM⟩
  have hs : RatioEq
      (⟨l1Count ks (commonCount L Q) (commonCount Q L),2*commonDen L Q,
        Nat.mul_pos (Nat.zero_lt_succ 1) (commonDenPositive L Q)⟩ : Ratio)
      (scaleRatio R M hM) :=
    ratioByComponents _ _ hnum hden
  exact ratioEqTrans he (ratioEqTrans (variationOnHalfL1 L Q ks hd hcl hcq)
    (ratioEqTrans hs (ratioScaleEq R M hM)))

end FFBBP.IndexedCountLaws
