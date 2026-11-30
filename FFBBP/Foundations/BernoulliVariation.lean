import FFBBP.Foundations.WordVariation

namespace FFBBP.BernoulliVariation

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open ProductVariation
open WordVariation
open ConditionalMoments (ratioByComponents)
open SamplingMoments
open SamplingArithmetic (exactDifference)

universe u

private theorem oppositeOrder (a b c d : Nat)
    (h : a+b = c+d) (hb : d ≤ b) : a ≤ c := by
  cases Nat.lt_or_ge c a with
  | inl hl =>
    have ht : c+d < a+b :=
      Nat.lt_of_lt_of_le (Nat.add_lt_add_right hl d) (Nat.add_le_add_left hb a)
    exact False.elim ((Nat.not_le_of_lt ht) (Nat.le_of_eq h))
  | inr hl => exact hl

/-- B07: positive excess on two normalized coordinates is exactly
    the gap at the second coordinate. -/
theorem twoPointExcess (a b c d : Nat) (h : a+b = c+d) :
    (a-c)+(b-d) = FiniteProbability.gap b d := by
  cases Nat.le_total d b with
  | inl hb =>
    have ha := oppositeOrder a b c d h hb
    change (a-c)+(b-d) = (b-d)+(d-b)
    calc
      _ = 0+(b-d) := congrArg (fun z : Nat => z+(b-d)) (repairSubZeroOfLe ha)
      _ = b-d := Nat.zero_add _
      _ = (b-d)+0 := (Nat.add_zero _).symm
      _ = _ := congrArg (fun z : Nat => (b-d)+z) (repairSubZeroOfLe hb).symm
  | inr hb =>
    have ha := oppositeOrder c d a b h.symm hb
    have h1 : a+b = (c+b)+(a-c) := by
      calc
        _ = (c+(a-c))+b := congrArg (fun z : Nat => z+b) (repairAddSubOfLe ha).symm
        _ = c+((a-c)+b) := Nat.add_assoc _ _ _
        _ = c+(b+(a-c)) := congrArg (fun z : Nat => c+z) (Nat.add_comm _ _)
        _ = _ := (Nat.add_assoc _ _ _).symm
    have h2 : a+b = (c+b)+(d-b) := by
      calc
        _ = c+d := h
        _ = c+(b+(d-b)) := congrArg (fun z : Nat => c+z) (repairAddSubOfLe hb).symm
        _ = _ := (Nat.add_assoc _ _ _).symm
    have hx : a-c = d-b :=
      (exactDifference (a+b) (c+b) (a-c) h1).symm.trans
        (exactDifference (a+b) (c+b) (d-b) h2)
    change (a-c)+(b-d) = (b-d)+(d-b)
    calc
      _ = (d-b)+(b-d) := congrArg (fun z : Nat => z+(b-d)) hx
      _ = _ := Nat.add_comm _ _

theorem binarySupportDistinct : distinct ([0,1] : List Nat) := by
  refine ⟨?_, ⟨fun h => h, True.intro⟩⟩
  intro h
  cases h with
  | inl he => exact (show (0:Nat) ≠ 1 from by decide) he
  | inr hf => exact hf

theorem bernoulliSupportCovers (p q : Nat) (h : 0 < p+q) :
    covers [0,1] (bernoulliLaw p q h).atoms :=
  fun _ hx => hx

theorem bernoulliCommonSuccess (p q r s : Nat)
    (hp : 0 < p+q) (hr : 0 < r+s) :
    commonCount (bernoulliLaw p q hp) (bernoulliLaw r s hr) 1 = p*(r+s) := by
  change (0+p)*totalMass (bernoulliLaw r s hr).atoms = p*(r+s)
  exact mulCongr (Nat.zero_add p) (bernoulliMass r s hr)

/-- Exact one-draw distance, including unequal positive denominators
    and both boundary probabilities. -/
theorem bernoulliDistance (p q r s : Nat)
    (hp : 0 < p+q) (hr : 0 < r+s) :
    RatioEq (totalVariation (bernoulliLaw p q hp) (bernoulliLaw r s hr))
      ⟨FiniteProbability.gap (p*(r+s)) (r*(p+q)), (p+q)*(r+s), Nat.mul_pos hp hr⟩ := by
  let L := bernoulliLaw p q hp
  let K := bernoulliLaw r s hr
  let a := commonCount L K 0
  let b := commonCount L K 1
  let c := commonCount K L 0
  let d := commonCount K L 1
  have hb : a+b = c+d :=
    commonCountsBalanced L K [0,1] binarySupportDistinct
      (bernoulliSupportCovers p q hp) (bernoulliSupportCovers r s hr)
  have he : RatioEq (totalVariationOn L K [0,1])
      ⟨FiniteProbability.gap (p*(r+s)) (r*(p+q)), (p+q)*(r+s), Nat.mul_pos hp hr⟩ := by
    apply ratioByComponents
    · change (a-c)+(b-d) = FiniteProbability.gap (p*(r+s)) (r*(p+q))
      exact (twoPointExcess a b c d hb).trans
        ((congrArg (fun z : Nat => FiniteProbability.gap z d)
          (bernoulliCommonSuccess p q r s hp hr)).trans
            (congrArg (fun z : Nat => FiniteProbability.gap (p*(r+s)) z)
              (bernoulliCommonSuccess r s p q hr hp)))
    · exact mulCongr (bernoulliMass p q hp) (bernoulliMass r s hr)
  exact ratioEqTrans
    (variationOnIndependent L K (commonSupport L K) [0,1]
      (commonSupportDistinct L K) (commonSupportCoversLeft L K)
      (commonSupportCoversRight L K) binarySupportDistinct
      (bernoulliSupportCovers p q hp) (bernoulliSupportCovers r s hr)) he

theorem subScaleRight (x y k : Nat) : x*k-y*k = (x-y)*k := by
  cases Nat.le_total y x with
  | inl h =>
    apply exactDifference
    exact (congrArg (fun z : Nat => z*k) (repairAddSubOfLe h).symm).trans
      (addMul _ _ _)
  | inr h =>
    exact (repairSubZeroOfLe (repairMulLeRight h k)).trans
      (((congrArg (fun z : Nat => z*k) (repairSubZeroOfLe h)).trans
        (Nat.zero_mul k)).symm)

theorem gapScaleRight (x y k : Nat) :
    FiniteProbability.gap (x*k) (y*k) = FiniteProbability.gap x y*k := by
  change (x*k-y*k)+(y*k-x*k) = ((x-y)+(y-x))*k
  exact (repairAddCongr (subScaleRight x y k) (subScaleRight y x k)).trans
    (addMul _ _ _).symm

theorem bernoulliEqualMassDistance (p q r s d : Nat)
    (hp : 0 < p+q) (hr : 0 < r+s) (hd : 0 < d)
    (h1 : p+q=d) (h2 : r+s=d) :
    RatioEq (totalVariation (bernoulliLaw p q hp) (bernoulliLaw r s hr))
      ⟨FiniteProbability.gap p r,d,hd⟩ := by
  let R : Ratio := ⟨FiniteProbability.gap p r,d,hd⟩
  have he : RatioEq
      (⟨FiniteProbability.gap (p*(r+s)) (r*(p+q)), (p+q)*(r+s),
        Nat.mul_pos hp hr⟩ : Ratio) (scaleRatio R d hd) := by
    apply ratioByComponents
    · change FiniteProbability.gap (p*(r+s)) (r*(p+q)) = FiniteProbability.gap p r*d
      calc
        _ = FiniteProbability.gap (p*d) (r*(p+q)) :=
          congrArg (fun z : Nat => FiniteProbability.gap (p*z) (r*(p+q))) h2
        _ = FiniteProbability.gap (p*d) (r*d) :=
          congrArg (fun z : Nat => FiniteProbability.gap (p*d) (r*z)) h1
        _ = _ := gapScaleRight p r d
    · exact mulCongr h1 h2
  exact ratioEqTrans (bernoulliDistance p q r s hp hr)
    (ratioEqTrans he (ratioScaleEq R d hd))

theorem gridMassPlus (c a : Nat) (ha : a ≤ c) :
    (c+a)+(c-a)=c+c :=
  (Nat.add_assoc _ _ _).trans
    (congrArg (fun z : Nat => c+z) (repairAddSubOfLe ha))

theorem gridMassMinus (c a : Nat) (ha : a ≤ c) :
    (c-a)+(c+a)=c+c :=
  (Nat.add_comm _ _).trans (gridMassPlus c a ha)

theorem gridDenPositive (c : Nat) (hc : 0 < c) : 0 < c+c :=
  Nat.lt_of_lt_of_le hc (Nat.le_add_right c c)

def gridPlus (c a : Nat) (hc : 0 < c) (ha : a ≤ c) : Law Nat :=
  bernoulliLaw (c+a) (c-a)
    (Eq.mp (congrArg (fun z : Nat => 0 < z) (gridMassPlus c a ha).symm) (gridDenPositive c hc))

def gridMinus (c a : Nat) (hc : 0 < c) (ha : a ≤ c) : Law Nat :=
  bernoulliLaw (c-a) (c+a)
    (Eq.mp (congrArg (fun z : Nat => 0 < z) (gridMassMinus c a ha).symm) (gridDenPositive c hc))

def gridFair (c : Nat) (hc : 0 < c) : Law Nat :=
  bernoulliLaw c c (gridDenPositive c hc)

private theorem gridGapOpposite (c a : Nat) (ha : a ≤ c) :
    FiniteProbability.gap (c+a) (c-a)=a+a := by
  have h : c+a=(c-a)+(a+a) :=
    ((congrArg (fun z : Nat => z+a)
      ((Nat.add_comm (c-a) a).trans (repairAddSubOfLe ha))).symm).trans
        (Nat.add_assoc _ _ _)
  have hz : c-a ≤ c+a := Nat.le_trans (Nat.sub_le c a) (Nat.le_add_right c a)
  change ((c+a)-(c-a))+((c-a)-(c+a))=a+a
  exact (repairAddCongr (exactDifference (c+a) (c-a) (a+a) h)
    (repairSubZeroOfLe hz)).trans (Nat.add_zero _)

private theorem gridGapPlus (c a : Nat) : FiniteProbability.gap (c+a) c=a := by
  change ((c+a)-c)+(c-(c+a))=a
  exact (repairAddCongr (exactDifference (c+a) c a rfl)
    (repairSubZeroOfLe (Nat.le_add_right c a))).trans (Nat.add_zero _)

private theorem gridGapMinus (c a : Nat) (ha : a ≤ c) :
    FiniteProbability.gap (c-a) c=a := by
  have h : c=(c-a)+a :=
    ((Nat.add_comm (c-a) a).trans (repairAddSubOfLe ha)).symm
  change ((c-a)-c)+(c-(c-a))=a
  exact (repairAddCongr (repairSubZeroOfLe (Nat.sub_le c a))
    (exactDifference c (c-a) a h)).trans (Nat.zero_add _)

/-- The identities also hold on the larger grid a<=c. The original
    M11 range is obtained by additionally requiring a>0, 2*a<=c. -/
theorem gridOppositeDistance (c a : Nat) (hc : 0 < c) (ha : a ≤ c) :
    RatioEq (totalVariation (gridPlus c a hc ha) (gridMinus c a hc ha))
      ⟨a+a,c+c,gridDenPositive c hc⟩ := by
  have he := bernoulliEqualMassDistance (c+a) (c-a) (c-a) (c+a) (c+c)
    (Eq.mp (congrArg (fun z : Nat => 0 < z) (gridMassPlus c a ha).symm) (gridDenPositive c hc))
    (Eq.mp (congrArg (fun z : Nat => 0 < z) (gridMassMinus c a ha).symm) (gridDenPositive c hc))
    (gridDenPositive c hc) (gridMassPlus c a ha) (gridMassMinus c a ha)
  exact ratioEqTrans he (ratioByComponents _ _ (gridGapOpposite c a ha) rfl)

theorem gridPlusFairDistance (c a : Nat) (hc : 0 < c) (ha : a ≤ c) :
    RatioEq (totalVariation (gridPlus c a hc ha) (gridFair c hc))
      ⟨a,c+c,gridDenPositive c hc⟩ := by
  have he := bernoulliEqualMassDistance (c+a) (c-a) c c (c+c)
    (Eq.mp (congrArg (fun z : Nat => 0 < z) (gridMassPlus c a ha).symm) (gridDenPositive c hc))
    (gridDenPositive c hc) (gridDenPositive c hc) (gridMassPlus c a ha) rfl
  exact ratioEqTrans he (ratioByComponents _ _ (gridGapPlus c a) rfl)

theorem gridMinusFairDistance (c a : Nat) (hc : 0 < c) (ha : a ≤ c) :
    RatioEq (totalVariation (gridMinus c a hc ha) (gridFair c hc))
      ⟨a,c+c,gridDenPositive c hc⟩ := by
  have he := bernoulliEqualMassDistance (c-a) (c+a) c c (c+c)
    (Eq.mp (congrArg (fun z : Nat => 0 < z) (gridMassMinus c a ha).symm) (gridDenPositive c hc))
    (gridDenPositive c hc) (gridDenPositive c hc) (gridMassMinus c a ha) rfl
  exact ratioEqTrans he (ratioByComponents _ _ (gridGapMinus c a ha) rfl)

/-- B08: actual point-mass law and its finite TV identity. -/
def pointLaw {X : Type u} (x : X) : Law X :=
  ⟨[(x,1)],Nat.zero_lt_succ 0⟩

private theorem pointExcessAt {X : Type u} [DecidableEq X] (x y : X) (L : Law X) :
    commonCount (pointLaw x) L y - commonCount L (pointLaw x) y =
      selected (decide (x=y)) (totalMass L.atoms - atomCount L.atoms x) := by
  change selected (decide (x=y)) 1 * totalMass L.atoms - atomCount L.atoms y * 1 =
    selected (decide (x=y)) (totalMass L.atoms - atomCount L.atoms x)
  cases (inferInstance : Decidable (x=y)) with
  | isTrue he =>
    subst y
    rw [show decide (x=x) = true from decide_eq_true rfl]
    change 1*totalMass L.atoms - atomCount L.atoms x*1 =
      totalMass L.atoms - atomCount L.atoms x
    exact (congrArg (fun z : Nat => z-atomCount L.atoms x*1) (Nat.one_mul _)).trans
      (congrArg (fun z : Nat => totalMass L.atoms-z) (Nat.mul_one _))
  | isFalse he =>
    rw [show decide (x=y) = false from decide_eq_false he]
    change 0*totalMass L.atoms - atomCount L.atoms y*1 = 0
    exact (congrArg (fun z : Nat => z-atomCount L.atoms y*1) (Nat.zero_mul _)).trans
      (repairSubZeroOfLe (Nat.zero_le _))

theorem pointVariation (X : Type u) [DecidableEq X] (x : X) (L : Law X) :
    RatioEq (totalVariation (pointLaw x) L)
      ⟨totalMass L.atoms-atomCount L.atoms x,totalMass L.atoms,L.positive⟩ := by
  let ks := commonSupport (pointLaw x) L
  let w := totalMass L.atoms-atomCount L.atoms x
  have hx : occurs x ks := commonSupportCoversLeft (pointLaw x) L x (Or.inl rfl)
  have hnum : excess ks (commonCount (pointLaw x) L) (commonCount L (pointLaw x)) = w := by
    calc
      _ = sumOn ks (fun y => selected (decide (x=y)) w) :=
        sumOnCongr ks _ _ (fun y _ => pointExcessAt x y L)
      _ = sumOn ks (fun y => selected (decide (x=y)) w * 1) :=
        sumOnCongr ks _ _ (fun y _ => (Nat.mul_one _).symm)
      _ = w*1 := singleContribution x w ks (fun _ => 1) (commonSupportDistinct (pointLaw x) L) hx
      _ = _ := Nat.mul_one w
  exact ratioByComponents _ _ hnum (Nat.one_mul (totalMass L.atoms))

theorem pointAgreementOfFullMass {X : Type u} [DecidableEq X] (x : X) (L : Law X)
    (h : atomCount L.atoms x=totalMass L.atoms) : LawAgree (pointLaw x) L := by
  have he : RatioEq
      (⟨totalMass L.atoms-atomCount L.atoms x,totalMass L.atoms,L.positive⟩ : Ratio)
      zeroRatio := by
    change (totalMass L.atoms-atomCount L.atoms x)*1=0*totalMass L.atoms
    exact ((congrArg (fun z : Nat => z*1)
      ((congrArg (fun z : Nat => totalMass L.atoms-z) h).trans (Nat.sub_self _))).trans
        (Nat.zero_mul 1)).trans (Nat.zero_mul _).symm
  exact agreementOfVariationZero _ _ (ratioEqTrans (pointVariation X x L) he)

def zeroWord : Nat → List Nat
  | 0 => []
  | n+1 => 0 :: zeroWord n

private theorem consEvent (b : Nat) (bs zs : List Nat) :
    decide (b::bs=0::zs) = (decide (bs=zs) && decide (b=0)) := by
  cases (inferInstance : Decidable (bs=zs)) with
  | isTrue ht =>
    cases (inferInstance : Decidable (b=0)) with
    | isTrue hh =>
      have he : b::bs=0::zs :=
        (congrArg (fun w : List Nat => b::w) ht).trans (congrArg (fun x : Nat => x::zs) hh)
      have hab : (decide (bs=zs) && decide (b=0)) = true :=
        (congrArg (fun z : Bool => z && decide (b=0)) (decide_eq_true ht)).trans
          (congrArg (fun z : Bool => true && z) (decide_eq_true hh))
      exact (decide_eq_true he).trans hab.symm
    | isFalse hh =>
      have hn : b::bs≠0::zs := fun he => hh (List.cons.inj he).1
      rw [decide_eq_false hn, decide_eq_true ht, decide_eq_false hh] <;> rfl
  | isFalse ht =>
    have hn : b::bs≠0::zs := fun he => ht (List.cons.inj he).2
    exact (decide_eq_false hn).trans
      (congrArg (fun z : Bool => z && decide (b=0)) (decide_eq_false ht)).symm

theorem sampleWordMassPower (p q : Nat) (hp : 0 < p+q) (n : Nat) :
    totalMass (sampleWordLaw p q hp n).atoms = (p+q)^n :=
  (congrArg totalMass (iidBernoulliAtoms p q hp n).symm).trans
    ((iidWordMassPower (bernoulliLaw p q hp) n).trans
      (congrArg (fun z : Nat => z^n) (bernoulliMass p q hp)))

theorem zeroWordCountSucc (p q : Nat) (hp : 0 < p+q) (n : Nat) :
    atomCount (sampleWordLaw p q hp (n+1)).atoms (zeroWord (n+1)) =
      atomCount (sampleWordLaw p q hp n).atoms (zeroWord n)*q := by
  let xs := (sampleWordLaw p q hp n).atoms
  let ys := (bernoulliLaw p q hp).atoms
  let f := fun z : List Nat × Nat => z.2::z.1
  let A := fun bs : List Nat => decide (bs=zeroWord n)
  let B := fun b : Nat => decide (b=0)
  calc
    _ = eventCount (productAtoms xs ys) (fun z => decide (f z=zeroWord (n+1))) :=
      mapEventCount f (productAtoms xs ys) (fun bs => decide (bs=zeroWord (n+1)))
    _ = eventCount (productAtoms xs ys) (fun z => A z.1 && B z.2) :=
      eventCountCongr _ _ _ (fun z => consEvent z.2 z.1 (zeroWord n))
    _ = eventCount xs A * eventCount ys B := productRectCount xs ys A B
    _ = _ := rfl

theorem zeroWordCountPower (p q : Nat) (hp : 0 < p+q) (n : Nat) :
    atomCount (sampleWordLaw p q hp n).atoms (zeroWord n)=q^n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    exact (zeroWordCountSucc p q hp n).trans (congrArg (fun z : Nat => z*q) ih)

theorem wordDenPositive (p q : Nat) (hp : 0 < p+q) (n : Nat) :
    0 < (p+q)^n :=
  Eq.mp (congrArg (fun z : Nat => 0 < z) (sampleWordMassPower p q hp n))
    (sampleWordLaw p q hp n).positive

theorem zeroWordPowerBound (p q : Nat) (hp : 0 < p+q) (n : Nat) : q^n ≤ (p+q)^n :=
  Nat.le_trans (Nat.le_of_eq (zeroWordCountPower p q hp n).symm)
    (Nat.le_trans (eventCountBounds (sampleWordLaw p q hp n).atoms (fun bs => decide (bs=zeroWord n)))
      (Nat.le_of_eq (sampleWordMassPower p q hp n)))

theorem zeroBernoulliPointAgreement (q : Nat) (hq : 0 < 0+q) (n : Nat) :
    LawAgree (pointLaw (zeroWord n)) (sampleWordLaw 0 q hq n) := by
  apply pointAgreementOfFullMass
  exact (zeroWordCountPower 0 q hq n).trans
    ((congrArg (fun z : Nat => z^n) (Nat.zero_add q)).symm.trans
      (sampleWordMassPower 0 q hq n).symm)

theorem pointWordHorizon (p q : Nat) (hp : 0 < p+q) (n : Nat) :
    RatioEq (totalVariation (pointLaw (zeroWord n)) (sampleWordLaw p q hp n))
      ⟨(p+q)^n-q^n,(p+q)^n,wordDenPositive p q hp n⟩ := by
  apply ratioEqTrans (pointVariation (List Nat) (zeroWord n) (sampleWordLaw p q hp n))
  apply ratioByComponents
  · change totalMass (sampleWordLaw p q hp n).atoms -
      atomCount (sampleWordLaw p q hp n).atoms (zeroWord n) = (p+q)^n-q^n
    exact (congrArg (fun z : Nat => z-atomCount (sampleWordLaw p q hp n).atoms (zeroWord n))
      (sampleWordMassPower p q hp n)).trans
        (congrArg (fun z : Nat => (p+q)^n-z) (zeroWordCountPower p q hp n))
  · exact sampleWordMassPower p q hp n

/-- Finite full-word horizon identity, no analytical limit claim. -/
theorem bernoulliHorizon (p q r : Nat) (hp : 0 < p+q) (hr : 0 < 0+r) (n : Nat) :
    RatioEq (totalVariation (sampleWordLaw 0 r hr n) (sampleWordLaw p q hp n))
      ⟨(p+q)^n-q^n,(p+q)^n,wordDenPositive p q hp n⟩ :=
  ratioEqTrans (variationCongr _ _ _ _
    (lawAgreeSymm (zeroBernoulliPointAgreement r hr n)) (lawAgreeRefl _))
    (pointWordHorizon p q hp n)

end FFBBP.BernoulliVariation
