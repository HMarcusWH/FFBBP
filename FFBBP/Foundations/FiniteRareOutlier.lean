import FFBBP.Foundations.BernoulliVariation

namespace FFBBP.FiniteRareOutlier

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open WordVariation
open SamplingMoments
open BernoulliVariation
open ConditionalMoments (ratioByComponents)
open ConditionalHistory (ratioAddZeroLeft)

universe u v

def rareDenPositive (q : Nat) : 0 < 1+q :=
  Nat.lt_of_lt_of_le (Nat.zero_lt_succ 0) (Nat.le_add_right 1 q)

def outlierCoordinate (q mu : Nat) : Nat := mu*(1+q)

/-- Positive finite weighted law: the two coordinates are 0 and mu*(1+q).
    The strict nonzero-coordinate hypothesis is used in the word results. -/
def rareLaw (q mu : Nat) : Law Nat :=
  pushforward (bernoulliLaw 1 q (rareDenPositive q))
    (fun x => outlierCoordinate q mu * x)

theorem rareMass (q mu : Nat) :
    totalMass (rareLaw q mu).atoms = 1+q :=
  (mapMass _ _).trans (bernoulliMass 1 q (rareDenPositive q))

theorem rareFirstMoment (q mu : Nat) :
    firstMoment (rareLaw q mu).atoms = outlierCoordinate q mu :=
  (firstMomentScaleCoordinates _ _).trans
    ((congrArg (fun z : Nat => outlierCoordinate q mu * z)
      (bernoulliFirstMoment 1 q (rareDenPositive q))).trans (Nat.mul_one _))

theorem rareSecondMoment (q mu : Nat) :
    secondMoment (rareLaw q mu).atoms =
      outlierCoordinate q mu * outlierCoordinate q mu :=
  (secondMomentScaleCoordinates _ _).trans
    ((congrArg (fun z : Nat => (outlierCoordinate q mu * outlierCoordinate q mu) * z)
      (bernoulliSecondMoment 1 q (rareDenPositive q))).trans (Nat.mul_one _))

theorem rareMean (q mu : Nat) :
    RatioEq (expectation (rareLaw q mu) (fun x => x))
      ⟨mu,1,Nat.zero_lt_succ 0⟩ := by
  change firstMoment (rareLaw q mu).atoms * 1 = mu * totalMass (rareLaw q mu).atoms
  calc
    _ = firstMoment (rareLaw q mu).atoms := Nat.mul_one _
    _ = outlierCoordinate q mu := rareFirstMoment q mu
    _ = _ := congrArg (fun z : Nat => mu*z) (rareMass q mu).symm

theorem rareVarianceNumerator (q mu : Nat) :
    varianceNumerator (rareLaw q mu).atoms =
      q * (outlierCoordinate q mu * outlierCoordinate q mu) := by
  change totalMass (rareLaw q mu).atoms * secondMoment (rareLaw q mu).atoms -
    firstMoment (rareLaw q mu).atoms * firstMoment (rareLaw q mu).atoms = _
  rw [rareMass, rareSecondMoment, rareFirstMoment]
  apply SamplingArithmetic.exactDifference
  exact (addMul 1 q _).trans (repairAddCongr (Nat.one_mul _) rfl)

theorem rareVariance (q mu : Nat) :
    RatioEq (variance (rareLaw q mu)) ⟨mu*mu*q,1,Nat.zero_lt_succ 0⟩ := by
  change varianceNumerator (rareLaw q mu).atoms * 1 =
    (mu*mu*q) * (totalMass (rareLaw q mu).atoms * totalMass (rareLaw q mu).atoms)
  calc
    _ = varianceNumerator (rareLaw q mu).atoms := Nat.mul_one _
    _ = q * (outlierCoordinate q mu * outlierCoordinate q mu) := rareVarianceNumerator q mu
    _ = q * ((mu*mu)*((1+q)*(1+q))) :=
      congrArg (fun z : Nat => q*z) (mulFour mu (1+q) mu (1+q))
    _ = (q*(mu*mu))*((1+q)*(1+q)) := (repairMulAssoc _ _ _).symm
    _ = (mu*mu*q)*((1+q)*(1+q)) :=
      congrArg (fun z : Nat => z*((1+q)*(1+q))) (Nat.mul_comm q (mu*mu))
    _ = _ := congrArg (fun z : Nat => (mu*mu*q)*z)
      (mulCongr (rareMass q mu).symm (rareMass q mu).symm)

def scaleWord (k : Nat) (xs : List Nat) : List Nat :=
  xs.map (fun x => k*x)

def consWord (z : List Nat × Nat) : List Nat := z.2 :: z.1

theorem mapAtomsAppend {X : Type u} {Y : Type v} (f : X → Y)
    (xs ys : List (X × Nat)) :
    mapAtoms f (xs ++ ys) = mapAtoms f xs ++ mapAtoms f ys := by
  induction xs with
  | nil => rfl
  | cons r rs ih => exact congrArg (fun zs : List (Y × Nat) => (f r.1,r.2)::zs) ih

theorem scaleWordRow (k : Nat) (bs : List Nat) (w : Nat) (ys : List (Nat × Nat)) :
    mapAtoms (scaleWord k) (mapAtoms consWord (rowAtoms bs w ys)) =
      mapAtoms consWord (rowAtoms (scaleWord k bs) w (mapAtoms (fun x => k*x) ys)) := by
  induction ys with
  | nil => rfl
  | cons r rs ih =>
    exact congrArg (fun zs : List (List Nat × Nat) =>
      ((k*r.1 :: scaleWord k bs),w*r.2)::zs) ih

theorem scaleWordProduct (k : Nat) (xs : List (List Nat × Nat)) (ys : List (Nat × Nat)) :
    mapAtoms (scaleWord k) (mapAtoms consWord (productAtoms xs ys)) =
      mapAtoms consWord (productAtoms (mapAtoms (scaleWord k) xs)
        (mapAtoms (fun x => k*x) ys)) := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    let A := rowAtoms r.1 r.2 ys
    let B := productAtoms rs ys
    let C := rowAtoms (scaleWord k r.1) r.2 (mapAtoms (fun x => k*x) ys)
    let D := productAtoms (mapAtoms (scaleWord k) rs) (mapAtoms (fun x => k*x) ys)
    change mapAtoms (scaleWord k) (mapAtoms consWord (A ++ B)) =
      mapAtoms consWord (C ++ D)
    calc
      _ = mapAtoms (scaleWord k) (mapAtoms consWord A ++ mapAtoms consWord B) :=
        congrArg (mapAtoms (scaleWord k)) (mapAtomsAppend consWord A B)
      _ = mapAtoms (scaleWord k) (mapAtoms consWord A) ++
          mapAtoms (scaleWord k) (mapAtoms consWord B) := mapAtomsAppend _ _ _
      _ = mapAtoms consWord C ++ mapAtoms (scaleWord k) (mapAtoms consWord B) :=
        congrArg (fun zs => zs ++ mapAtoms (scaleWord k) (mapAtoms consWord B))
          (scaleWordRow k r.1 r.2 ys)
      _ = mapAtoms consWord C ++ mapAtoms consWord D :=
        congrArg (fun zs => mapAtoms consWord C ++ zs) ih
      _ = _ := (mapAtomsAppend consWord C D).symm

/-- This correspondence is on the actual independent word-law atoms,
    not merely a comparison of the two total masses. -/
theorem rareWordAtoms (q mu n : Nat) :
    (iidWordLaw (rareLaw q mu) n).atoms =
      mapAtoms (scaleWord (outlierCoordinate q mu))
        (sampleWordLaw 1 q (rareDenPositive q) n).atoms := by
  induction n with
  | zero => rfl
  | succ n ih =>
    change mapAtoms consWord (productAtoms (iidWordLaw (rareLaw q mu) n).atoms
      (mapAtoms (fun x => outlierCoordinate q mu*x)
        (bernoulliLaw 1 q (rareDenPositive q)).atoms)) =
      mapAtoms (scaleWord (outlierCoordinate q mu)) (mapAtoms consWord
        (productAtoms (sampleWordLaw 1 q (rareDenPositive q) n).atoms
          (bernoulliLaw 1 q (rareDenPositive q)).atoms))
    rw [ih]
    exact (scaleWordProduct _ _ _).symm

theorem rareWordMass (q mu n : Nat) :
    totalMass (iidWordLaw (rareLaw q mu) n).atoms = (1+q)^n :=
  (iidWordMassPower (rareLaw q mu) n).trans
    (congrArg (fun d : Nat => d^n) (rareMass q mu))

theorem scaleReflectZero (k x : Nat) (hk : 0 < k) (h : k*x = 0) : x = 0 := by
  cases x with
  | zero => rfl
  | succ x => exact False.elim (Nat.not_lt_zero 0
      (Eq.mp (congrArg (fun z : Nat => 0 < z) h) (Nat.mul_pos hk (Nat.zero_lt_succ x))))

theorem scaleZeroWord (k n : Nat) : scaleWord k (zeroWord n) = zeroWord n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    change k*0 :: scaleWord k (zeroWord n) = 0 :: zeroWord n
    exact (congrArg (fun z : Nat => z :: scaleWord k (zeroWord n)) (Nat.mul_zero k)).trans
      (congrArg (fun zs : List Nat => 0::zs) ih)

theorem scaleWordReflectZero (k : Nat) (hk : 0 < k) (n : Nat) (xs : List Nat)
    (h : scaleWord k xs = zeroWord n) : xs = zeroWord n := by
  induction n generalizing xs with
  | zero =>
    cases xs with
    | nil => rfl
    | cons x xs =>
      change k*x :: scaleWord k xs = [] at h
      nomatch h
  | succ n ih =>
    cases xs with
    | nil =>
      change [] = 0 :: zeroWord n at h
      nomatch h
    | cons x xs =>
      change k*x :: scaleWord k xs = 0 :: zeroWord n at h
      have hh := List.cons.inj h
      change x::xs = 0::zeroWord n
      exact (congrArg (fun z : Nat => z::xs) (scaleReflectZero k x hk hh.1)).trans
        (congrArg (fun zs : List Nat => 0::zs) (ih xs hh.2))

theorem scaleWordZeroDecision (k : Nat) (hk : 0 < k) (n : Nat) (xs : List Nat) :
    decide (scaleWord k xs = zeroWord n) = decide (xs = zeroWord n) := by
  cases (inferInstance : Decidable (xs = zeroWord n)) with
  | isTrue h =>
    have he := (congrArg (scaleWord k) h).trans (scaleZeroWord k n)
    exact (decide_eq_true he).trans (decide_eq_true h).symm
  | isFalse h =>
    have hn : scaleWord k xs ≠ zeroWord n := fun he => h (scaleWordReflectZero k hk n xs he)
    exact (decide_eq_false hn).trans (decide_eq_false h).symm

theorem rareZeroWordCount (q mu n : Nat) (hm : 0 < mu) :
    atomCount (iidWordLaw (rareLaw q mu) n).atoms (zeroWord n) = q^n := by
  have hk : 0 < outlierCoordinate q mu := Nat.mul_pos hm (rareDenPositive q)
  calc
    _ = atomCount (mapAtoms (scaleWord (outlierCoordinate q mu))
        (sampleWordLaw 1 q (rareDenPositive q) n).atoms) (zeroWord n) :=
      congrArg (fun rows => atomCount rows (zeroWord n)) (rareWordAtoms q mu n)
    _ = eventCount (sampleWordLaw 1 q (rareDenPositive q) n).atoms
        (fun xs => decide (scaleWord (outlierCoordinate q mu) xs = zeroWord n)) :=
      mapEventCount _ _ _
    _ = atomCount (sampleWordLaw 1 q (rareDenPositive q) n).atoms (zeroWord n) :=
      eventCountCongr _ _ _ (scaleWordZeroDecision _ hk n)
    _ = _ := zeroWordCountPower 1 q (rareDenPositive q) n

theorem rareZeroWordProbability (q mu n : Nat) (hm : 0 < mu) :
    RatioEq (atomProbability (iidWordLaw (rareLaw q mu) n) (zeroWord n))
      ⟨q^n,(1+q)^n,wordDenPositive 1 q (rareDenPositive q) n⟩ :=
  ratioByComponents _ _ (rareZeroWordCount q mu n hm) (rareWordMass q mu n)

theorem rareWordVariation (q mu n : Nat) (hm : 0 < mu) :
    RatioEq (totalVariation (pointLaw (zeroWord n)) (iidWordLaw (rareLaw q mu) n))
      ⟨(1+q)^n-q^n,(1+q)^n,wordDenPositive 1 q (rareDenPositive q) n⟩ := by
  apply ratioEqTrans (pointVariation (List Nat) (zeroWord n) (iidWordLaw (rareLaw q mu) n))
  apply ratioByComponents
  · exact (congrArg (fun z : Nat => z-atomCount (iidWordLaw (rareLaw q mu) n).atoms
        (zeroWord n)) (rareWordMass q mu n)).trans
      (congrArg (fun z : Nat => (1+q)^n-z) (rareZeroWordCount q mu n hm))
  · exact rareWordMass q mu n

theorem binaryOneCountVariation (q : Nat) :
    RatioEq (totalVariation (bernoulliLaw 0 1 (Nat.zero_lt_succ 0))
      (bernoulliLaw 1 q (rareDenPositive q))) ⟨1,1+q,rareDenPositive q⟩ := by
  apply ratioEqTrans (bernoulliDistance 0 1 1 q (Nat.zero_lt_succ 0) (rareDenPositive q))
  apply ratioByComponents
  · change FiniteProbability.gap (0*(1+q)) (1*(0+1)) = 1
    rw [Nat.zero_mul] <;> rfl
  · exact Nat.one_mul _

theorem rareWordVariationBound (q mu n : Nat) (hm : 0 < mu) :
    RatioLE (totalVariation (pointLaw (zeroWord n)) (iidWordLaw (rareLaw q mu) n))
      ⟨n,1+q,rareDenPositive q⟩ := by
  have hv := ratioEqTrans (rareWordVariation q mu n hm)
    (ratioEqSymm (bernoulliHorizon 1 q 1 (rareDenPositive q) (Nat.zero_lt_succ 0) n))
  have hb := bernoulliWordVariationBound 0 1 1 q (Nat.zero_lt_succ 0) (rareDenPositive q) n
  have hc := ratioTimesCongr n _ _ (binaryOneCountVariation q)
  have ht : RatioEq (ratioTimes n ⟨1,1+q,rareDenPositive q⟩)
      ⟨n,1+q,rareDenPositive q⟩ :=
    ratioByComponents _ _ (Nat.mul_one n) rfl
  exact ratioLeTrans (Nat.le_of_eq hv) (ratioLeTrans hb
    (Nat.le_of_eq (ratioEqTrans hc ht)))

theorem pointEventZero {X : Type u} (x : X) (E : X → Bool) (h : E x = false) :
    RatioEq (probability (pointLaw x) E) zeroRatio := by
  change (selected (E x) 1 + 0)*1 = 0*(1+0)
  rw [h] <;> rfl

theorem rareExcludedEventBound (q mu n : Nat) (hm : 0 < mu)
    (E : List Nat → Bool) (h : E (zeroWord n) = false) :
    RatioLE (probability (iidWordLaw (rareLaw q mu) n) E)
      ⟨(1+q)^n-q^n,(1+q)^n,wordDenPositive 1 q (rareDenPositive q) n⟩ := by
  let V := totalVariation (pointLaw (zeroWord n)) (iidWordLaw (rareLaw q mu) n)
  have he : RatioEq (ratioAdd (probability (pointLaw (zeroWord n)) E) V) V :=
    ratioEqTrans (ratioAddCongr (pointEventZero (zeroWord n) E h) (ratioEqRefl V))
      (ratioAddZeroLeft V)
  have hb := eventLower (pointLaw (zeroWord n)) (iidWordLaw (rareLaw q mu) n) E
  exact ratioLeTrans hb (Nat.le_of_eq (ratioEqTrans he (rareWordVariation q mu n hm)))

theorem boundedZeroExclusion (n B : Nat) (C : List Nat → Nat → Bool)
    (h : ∀ m, C (zeroWord n) m = true → m ≤ B) :
    C (zeroWord n) (B+1) = false := by
  cases he : C (zeroWord n) (B+1) with
  | false => rfl
  | true => exact False.elim ((Nat.not_le_of_lt (Nat.lt_succ_self B)) (h _ he))

theorem rareCoverageBound (q n B : Nat) (C : List Nat → Nat → Bool)
    (h : ∀ m, C (zeroWord n) m = true → m ≤ B) :
    RatioLE (probability (iidWordLaw (rareLaw q (B+1)) n) (fun xs => C xs (B+1)))
      ⟨n,1+q,rareDenPositive q⟩ := by
  have he := rareExcludedEventBound q (B+1) n (Nat.zero_lt_succ B)
    (fun xs => C xs (B+1)) (boundedZeroExclusion n B C h)
  exact ratioLeTrans he (ratioLeTrans
    (Nat.le_of_eq (ratioEqSymm (rareWordVariation q (B+1) n (Nat.zero_lt_succ B))))
    (rareWordVariationBound q (B+1) n (Nat.zero_lt_succ B)))

theorem ratioStrictOfLeStrict (r s t : Ratio) (h : RatioLE r s)
    (hs : s.num*t.den < t.num*s.den) : r.num*t.den < t.num*r.den := by
  cases Nat.lt_or_ge (r.num*t.den) (t.num*r.den) with
  | inl hlt => exact hlt
  | inr hge => exact False.elim ((Nat.not_le_of_lt hs)
      (ratioLeTrans (show RatioLE t r from hge) h))

theorem positiveTargetStrict (n : Nat) (c : Ratio) (hc : 0 < c.num) :
    n*c.den < c.num*(1+(n*c.den+1)) := by
  let q := n*c.den+1
  have hq : n*c.den < q := Nat.lt_succ_self _
  have hd : q ≤ 1+q := Nat.le_add_left q 1
  have hmul : 1+q ≤ c.num*(1+q) :=
    Nat.le_trans (Nat.le_of_eq (Nat.one_mul (1+q)).symm)
      (repairMulLeRight (Nat.succ_le_of_lt hc) (1+q))
  exact Nat.lt_of_lt_of_le hq (Nat.le_trans hd hmul)

/-- Finite natural-coordinate obstruction. For a rule whose zero-word
    accepted coordinates are bounded above, some actual positive finite
    law has integer mean B+1, integer finite variance and acceptance
    probability strictly below any given positive rational target.
    No unrestricted real-valued, sequential or randomized claim. -/
theorem rareOutlierObstruction (n B : Nat) (C : List Nat → Nat → Bool)
    (h : ∀ m, C (zeroWord n) m = true → m ≤ B) (c : Ratio) (hc : 0 < c.num) :
    ∃ L : Law Nat,
      RatioEq (expectation L (fun x => x)) ⟨B+1,1,Nat.zero_lt_succ 0⟩ ∧
      (∃ v : Nat, RatioEq (variance L) ⟨v,1,Nat.zero_lt_succ 0⟩) ∧
      (probability (iidWordLaw L n) (fun xs => C xs (B+1))).num*c.den <
        c.num*(probability (iidWordLaw L n) (fun xs => C xs (B+1))).den := by
  let q := n*c.den+1
  refine ⟨rareLaw q (B+1), rareMean q (B+1),
    ⟨(B+1)*(B+1)*q, rareVariance q (B+1)⟩, ?_⟩
  exact ratioStrictOfLeStrict _ ⟨n,1+q,rareDenPositive q⟩ c
    (rareCoverageBound q n B C h) (positiveTargetStrict n c hc)

end FFBBP.FiniteRareOutlier
