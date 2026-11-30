import FFBBP.Foundations.ProductVariation
import FFBBP.Foundations.SamplingMoments

namespace FFBBP.WordVariation

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteVariation
open VariationProperties
open ProductVariation
open ConditionalMoments (ratioByComponents)
open ConditionalHistory (ratioAddZeroRight ratioAddZeroLeft)

universe u v

/-- B05: recursive independent word law on an arbitrary finite weighted
    alphabet. The new independent symbol is prepended to the word. -/
def iidWordLaw {X : Type u} (L : Law X) : Nat → Law (List X)
  | 0 => ⟨[([], 1)], Nat.zero_lt_succ 0⟩
  | n+1 => pushforward (product (iidWordLaw L n) L) (fun z => z.2 :: z.1)

theorem iidWordMassSucc {X : Type u} (L : Law X) (n : Nat) :
    totalMass (iidWordLaw L (n+1)).atoms =
      totalMass (iidWordLaw L n).atoms * totalMass L.atoms :=
  (mapMass (fun z : List X × X => z.2 :: z.1)
    (productAtoms (iidWordLaw L n).atoms L.atoms)).trans
    (productMass (iidWordLaw L n).atoms L.atoms)

theorem iidWordMassPower {X : Type u} (L : Law X) (n : Nat) :
    totalMass (iidWordLaw L n).atoms = (totalMass L.atoms)^n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    exact (iidWordMassSucc L n).trans
      (congrArg (fun z : Nat => z * totalMass L.atoms) ih)

theorem iidWordMassPositive {X : Type u} (L : Law X) (n : Nat) :
    0 < (totalMass L.atoms)^n :=
  Eq.mp (congrArg (fun z : Nat => 0 < z) (iidWordMassPower L n)) (iidWordLaw L n).positive

private theorem allAppend {X : Type u} (P : X → Prop) (xs ys : List (X × Nat))
    (hx : SamplingMoments.allAtoms P xs) (hy : SamplingMoments.allAtoms P ys) :
    SamplingMoments.allAtoms P (xs ++ ys) := by
  induction xs with
  | nil => exact hy
  | cons r rs ih => exact ⟨hx.1, ih hx.2⟩

private theorem mapAppend {X : Type u} {Y : Type v} (f : X → Y)
    (xs ys : List (X × Nat)) :
    mapAtoms f (xs ++ ys) = mapAtoms f xs ++ mapAtoms f ys := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    exact congrArg (fun zs : List (Y × Nat) => (f r.1,r.2) :: zs) ih

private theorem rowLength {X : Type u} (n : Nat) (bs : List X) (w : Nat)
    (ys : List (X × Nat)) (hb : bs.length = n) :
    SamplingMoments.allAtoms (fun zs : List X => zs.length = n+1)
      (mapAtoms (fun z : List X × X => z.2 :: z.1) (rowAtoms bs w ys)) := by
  induction ys with
  | nil => exact True.intro
  | cons r rs ih =>
    exact ⟨congrArg Nat.succ hb, ih⟩

theorem wordLengthStep {X : Type u} (n : Nat)
    (xs : List (List X × Nat)) (ys : List (X × Nat))
    (h : SamplingMoments.allAtoms (fun bs : List X => bs.length = n) xs) :
    SamplingMoments.allAtoms (fun bs : List X => bs.length = n+1)
      (mapAtoms (fun z : List X × X => z.2 :: z.1) (productAtoms xs ys)) := by
  induction xs with
  | nil => exact True.intro
  | cons r rs ih =>
    let f := fun z : List X × X => z.2 :: z.1
    let P := fun bs : List X => bs.length = n+1
    have he := mapAppend f (rowAtoms r.1 r.2 ys) (productAtoms rs ys)
    exact Eq.mp (congrArg (SamplingMoments.allAtoms P) he.symm)
      (allAppend P _ _ (rowLength n r.1 r.2 ys h.1) (ih h.2))

theorem iidWordLength {X : Type u} (L : Law X) (n : Nat) :
    SamplingMoments.allAtoms (fun bs : List X => bs.length = n)
      (iidWordLaw L n).atoms := by
  induction n with
  | zero => exact ⟨rfl, True.intro⟩
  | succ n ih => exact wordLengthStep n (iidWordLaw L n).atoms L.atoms ih

theorem iidWordZeroAgreement {X : Type u} (L K : Law X) :
    LawAgree (iidWordLaw L 0) (iidWordLaw K 0) := by
  intro E
  rfl

/-- Exact natural multiple, retaining the positive denominator. -/
def ratioTimes (n : Nat) (r : Ratio) : Ratio :=
  ⟨n*r.num, r.den, r.positive⟩

theorem ratioTimesZero (r : Ratio) : RatioEq (ratioTimes 0 r) zeroRatio := by
  change (0*r.num)*1 = 0*r.den
  exact ((congrArg (fun z : Nat => z*1) (Nat.zero_mul r.num)).trans
    (Nat.zero_mul 1)).trans (Nat.zero_mul r.den).symm

theorem ratioTimesSucc (n : Nat) (r : Ratio) :
    RatioEq (ratioTimes (n+1) r) (ratioAdd (ratioTimes n r) r) := by
  have he : RatioEq (ratioTimes (n+1) r)
      ⟨n*r.num+r.num,r.den,r.positive⟩ :=
    ratioByComponents _ _ (Nat.succ_mul n r.num) rfl
  exact ratioEqTrans he (ratioEqSymm (ratioAddCommon (n*r.num) r.num r.den r.positive))

theorem ratioTimesCongr (n : Nat) (a b : Ratio) (h : RatioEq a b) :
    RatioEq (ratioTimes n a) (ratioTimes n b) := by
  change (n*a.num)*b.den = (n*b.num)*a.den
  exact (repairMulAssoc _ _ _).trans
    ((congrArg (fun z : Nat => n*z) h).trans (repairMulAssoc _ _ _).symm)

theorem ratioTimesLE (n : Nat) (a b : Ratio) (h : RatioLE a b) :
    RatioLE (ratioTimes n a) (ratioTimes n b) := by
  change (n*a.num)*b.den ≤ (n*b.num)*a.den
  exact Nat.le_trans (Nat.le_of_eq (repairMulAssoc _ _ _))
    (Nat.le_trans (repairMulLeLeft h n) (Nat.le_of_eq (repairMulAssoc _ _ _).symm))

/-- B06: arbitrary finite length. This is a finite bound, not a
    limiting or asymptotic statement. -/
theorem iidWordVariationBound {X : Type u} [DecidableEq X] (L K : Law X) (n : Nat) :
    RatioLE (totalVariation (iidWordLaw L n) (iidWordLaw K n))
      (ratioTimes n (totalVariation L K)) := by
  induction n with
  | zero =>
    exact Nat.le_of_eq (ratioEqTrans
      (variationZeroOfAgreement _ _ (iidWordZeroAgreement L K))
      (ratioEqSymm (ratioTimesZero (totalVariation L K))))
  | succ n ih =>
    let f := fun z : List X × X => z.2 :: z.1
    have h1 := variationPushforward (product (iidWordLaw L n) L)
      (product (iidWordLaw K n) K) f
    have h2 := productVariationBound (iidWordLaw L n) (iidWordLaw K n) L K
    have h3 := ratioAddLE ih (ratioLeRefl (totalVariation L K))
    exact ratioLeTrans h1 (ratioLeTrans h2 (ratioLeTrans h3
      (Nat.le_of_eq (ratioEqSymm (ratioTimesSucc n (totalVariation L K))))))

theorem iidWordVariationUnit {X : Type u} [DecidableEq X] (L K : Law X) (n : Nat) :
    RatioLE (totalVariation (iidWordLaw L n) (iidWordLaw K n)) oneRatio :=
  variationUnitBound _ _

/-- B07: exact relation to the already accepted Bernoulli word law. -/
theorem iidBernoulliAtoms (p q : Nat) (h : 0 < p+q) (n : Nat) :
    (iidWordLaw (SamplingMoments.bernoulliLaw p q h) n).atoms =
      (SamplingMoments.sampleWordLaw p q h n).atoms := by
  induction n with
  | zero => rfl
  | succ n ih =>
    exact congrArg (fun xs : List (List Nat × Nat) =>
      mapAtoms (fun z : List Nat × Nat => z.2 :: z.1)
        (productAtoms xs (SamplingMoments.bernoulliLaw p q h).atoms)) ih

theorem iidBernoulliAgreement (p q : Nat) (h : 0 < p+q) (n : Nat) :
    LawAgree (iidWordLaw (SamplingMoments.bernoulliLaw p q h) n)
      (SamplingMoments.sampleWordLaw p q h n) := by
  intro E
  have he := iidBernoulliAtoms p q h n
  exact mulCongr (congrArg (fun xs : List (List Nat × Nat) => eventCount xs E) he)
    (congrArg totalMass he.symm)

theorem bernoulliWordVariationBound (p q r s : Nat)
    (hp : 0 < p+q) (hr : 0 < r+s) (n : Nat) :
    RatioLE (totalVariation (SamplingMoments.sampleWordLaw p q hp n)
      (SamplingMoments.sampleWordLaw r s hr n))
      (ratioTimes n (totalVariation (SamplingMoments.bernoulliLaw p q hp)
        (SamplingMoments.bernoulliLaw r s hr))) :=
  (ratioLeCongr
    (variationCongr _ _ _ _ (iidBernoulliAgreement p q hp n)
      (iidBernoulliAgreement r s hr n)) (ratioEqRefl _)).mp
    (iidWordVariationBound (SamplingMoments.bernoulliLaw p q hp)
      (SamplingMoments.bernoulliLaw r s hr) n)

theorem bernoulliCountVariationBound (p q r s : Nat)
    (hp : 0 < p+q) (hr : 0 < r+s) (n : Nat) :
    RatioLE (totalVariation (SamplingMoments.sampleCountLaw p q hp n)
      (SamplingMoments.sampleCountLaw r s hr n))
      (ratioTimes n (totalVariation (SamplingMoments.bernoulliLaw p q hp)
        (SamplingMoments.bernoulliLaw r s hr))) := by
  let L := SamplingMoments.sampleWordLaw p q hp n
  let K := SamplingMoments.sampleWordLaw r s hr n
  have he := variationCongr (pushforward L SamplingMoments.wordCount)
    (pushforward K SamplingMoments.wordCount) _ _
    (SamplingMoments.sampleWordCountAgreement p q hp n)
    (SamplingMoments.sampleWordCountAgreement r s hr n)
  exact (ratioLeCongr he (ratioEqRefl _)).mp
    (ratioLeTrans (variationPushforward L K SamplingMoments.wordCount)
      (bernoulliWordVariationBound p q r s hp hr n))

end FFBBP.WordVariation
