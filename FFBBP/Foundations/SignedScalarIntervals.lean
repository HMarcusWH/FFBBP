import FFBBP.Foundations.Structural
import Init.Data.Int.Order
import FFBBP.Foundations.StrictIntArithmetic

namespace FFBBP.SignedScalarIntervals

/-- Standalone signed integer intervals. Reversed endpoints have no members. -/
def InInterval (l u t : Int) : Prop := l ≤ t ∧ t ≤ u

def InCap (B x : Int) : Prop := -B ≤ x ∧ x ≤ B

def OneCompatible (a B t : Int) : Prop :=
  ∃ b : Int, t+b=a ∧ InCap B b

def TwoCompatible (a d B C t : Int) : Prop :=
  ∃ b c : Int, t+b=a ∧ b+c=d ∧ InCap B b ∧ InCap C c

def BiasCompatible (d B C b : Int) : Prop :=
  ∃ c : Int, b+c=d ∧ InCap B b ∧ InCap C c

def Singleton (P : Int → Prop) : Prop :=
  ∃ v : Int, ∀ t : Int, P t ↔ t=v

def Ambiguous (P : Int → Prop) : Prop :=
  ∃ x y : Int, P x ∧ P y ∧ x≠y

theorem capNeg {B x : Int} (h : InCap B x) : InCap B (-x) := by
  refine ⟨StrictIntArithmetic.neg_le_neg h.2, ?_⟩
  have hh := StrictIntArithmetic.neg_le_neg h.1
  rw [StrictIntArithmetic.neg_neg] at hh
  exact hh

theorem centerSubAdd (a B : Int) : a-(a+B) = -B :=
  StrictIntArithmetic.sub_eq_iff_eq_add_rev.mpr (StrictIntArithmetic.add_neg_cancel_right a B).symm

theorem capInterval (a B t : Int) :
    InCap B (a-t) ↔ InInterval (a-B) (a+B) t := by
  constructor
  · intro h
    refine ⟨StrictIntArithmetic.sub_le_of_sub_le h.2, ?_⟩
    have hh := StrictIntArithmetic.sub_le_sub_left h.1 a
    rw [StrictIntArithmetic.sub_sub_self, StrictIntArithmetic.sub_neg] at hh
    exact hh
  · intro h
    refine ⟨?_, StrictIntArithmetic.sub_le_of_sub_le h.1⟩
    have hh := StrictIntArithmetic.sub_le_sub_left h.2 a
    rw [centerSubAdd] at hh
    exact hh

theorem sumWitness (a t : Int) : t+(a-t)=a :=
  (StrictIntArithmetic.add_comm t (a-t)).trans (StrictIntArithmetic.sub_add_cancel a t)

theorem oneCompatibleIff (a B t : Int) :
    OneCompatible a B t ↔ InInterval (a-B) (a+B) t := by
  constructor
  · intro h
    obtain ⟨b,he,hb⟩ := h
    have hs : a-t=b := StrictIntArithmetic.sub_eq_iff_eq_add_rev.mpr he.symm
    apply (capInterval a B t).mp
    rw [hs]
    exact hb
  · intro h
    exact ⟨a-t, sumWitness a t, (capInterval a B t).mpr h⟩

theorem crossOffset (a d t : Int) : d-(a-t) = -(a-d-t) := by
  calc
    _ = d + -(a-t) := rfl
    _ = d + (t-a) := congrArg (fun z : Int => d+z) (StrictIntArithmetic.neg_sub a t)
    _ = d+t-a := (StrictIntArithmetic.add_sub_assoc d t a).symm
    _ = -(a-(d+t)) := (StrictIntArithmetic.neg_sub a (d+t)).symm
    _ = _ := congrArg (fun z : Int => -z) (StrictIntArithmetic.sub_sub a d t).symm

theorem twoCompatibleIff (a d B C t : Int) :
    TwoCompatible a d B C t ↔
      InInterval (a-B) (a+B) t ∧ InInterval (a-d-C) (a-d+C) t := by
  constructor
  · intro h
    obtain ⟨b,c,h1,h2,hb,hc⟩ := h
    refine ⟨(oneCompatibleIff a B t).mp ⟨b,h1,hb⟩, ?_⟩
    have hb' : a-t=b := StrictIntArithmetic.sub_eq_iff_eq_add_rev.mpr h1.symm
    have hc' : d-b=c := StrictIntArithmetic.sub_eq_iff_eq_add_rev.mpr h2.symm
    have he : d-(a-t)=c := (congrArg (fun z : Int => d-z) hb').trans hc'
    have hh : InCap C (-(a-d-t)) := by
      rw [← crossOffset a d t, he]
      exact hc
    have hn := capNeg hh
    rw [StrictIntArithmetic.neg_neg] at hn
    exact (capInterval (a-d) C t).mp hn
  · intro h
    refine ⟨a-t,d-(a-t),sumWitness a t,sumWitness d (a-t),
      (capInterval a B t).mpr h.1, ?_⟩
    rw [crossOffset]
    exact capNeg ((capInterval (a-d) C t).mpr h.2)

theorem biasCompatibleIff (d B C b : Int) :
    BiasCompatible d B C b ↔ InInterval (-B) B b ∧ InInterval (d-C) (d+C) b := by
  constructor
  · intro h
    obtain ⟨c,he,hb,hc⟩ := h
    exact ⟨hb,(oneCompatibleIff d C b).mp ⟨c,he,hc⟩⟩
  · intro h
    obtain ⟨c,he,hc⟩ := (oneCompatibleIff d C b).mpr h.2
    exact ⟨c,he,h.1,hc⟩

/-- Explicit ordered endpoint selectors, with no truncation at zero. -/
def maxI (x y : Int) : Int := if x≤y then y else x

def minI (x y : Int) : Int := if x≤y then x else y

theorem maxEqRight {x y : Int} (h : x≤y) : maxI x y=y := ite_eq_left h

theorem maxEqLeft {x y : Int} (h : y≤x) : maxI x y=x := by
  unfold maxI
  by_cases hx : x≤y
  · exact (ite_eq_left hx).trans (StrictIntArithmetic.le_antisymm h hx)
  · exact ite_eq_right hx

theorem minEqLeft {x y : Int} (h : x≤y) : minI x y=x := ite_eq_left h

theorem minEqRight {x y : Int} (h : y≤x) : minI x y=y := by
  unfold minI
  by_cases hx : x≤y
  · exact (ite_eq_left hx).trans (StrictIntArithmetic.le_antisymm hx h)
  · exact ite_eq_right hx

theorem maxLeIff (x y z : Int) : maxI x y≤z ↔ x≤z ∧ y≤z := by
  cases StrictIntArithmetic.le_total x y with
  | inl h =>
    rw [maxEqRight h]
    exact ⟨fun hz => ⟨StrictIntArithmetic.le_trans h hz,hz⟩,fun hz => hz.2⟩
  | inr h =>
    rw [maxEqLeft h]
    exact ⟨fun hz => ⟨hz,StrictIntArithmetic.le_trans h hz⟩,fun hz => hz.1⟩

theorem leMinIff (x y z : Int) : z≤minI x y ↔ z≤x ∧ z≤y := by
  cases StrictIntArithmetic.le_total x y with
  | inl h =>
    rw [minEqLeft h]
    exact ⟨fun hz => ⟨hz,StrictIntArithmetic.le_trans hz h⟩,fun hz => hz.1⟩
  | inr h =>
    rw [minEqRight h]
    exact ⟨fun hz => ⟨StrictIntArithmetic.le_trans hz h,hz⟩,fun hz => hz.2⟩

theorem intervalIntersection (l1 u1 l2 u2 t : Int) :
    InInterval (maxI l1 l2) (minI u1 u2) t ↔
      InInterval l1 u1 t ∧ InInterval l2 u2 t := by
  constructor
  · intro h
    have hl := (maxLeIff l1 l2 t).mp h.1
    have hu := (leMinIff u1 u2 t).mp h.2
    exact ⟨⟨hl.1,hu.1⟩,⟨hl.2,hu.2⟩⟩
  · intro h
    exact ⟨(maxLeIff l1 l2 t).mpr ⟨h.1.1,h.2.1⟩,
      (leMinIff u1 u2 t).mpr ⟨h.1.2,h.2.2⟩⟩

def lowerEndpoint (a d B C : Int) : Int := maxI (a-B) (a-d-C)

def upperEndpoint (a d B C : Int) : Int := minI (a+B) (a-d+C)

theorem twoIntervalIff (a d B C t : Int) :
    TwoCompatible a d B C t ↔
      InInterval (lowerEndpoint a d B C) (upperEndpoint a d B C) t :=
  (twoCompatibleIff a d B C t).trans
    (intervalIntersection (a-B) (a+B) (a-d-C) (a-d+C) t).symm

theorem biasIntervalIff (d B C b : Int) :
    BiasCompatible d B C b ↔ InInterval (maxI (-B) (d-C)) (minI B (d+C)) b :=
  (biasCompatibleIff d B C b).trans (intervalIntersection (-B) B (d-C) (d+C) b).symm

structure OneModel (B : Int) where
  target : Int
  offset : Int
  capped : InCap B offset

structure TwoModel (B C : Int) where
  target : Int
  offset : Int
  auxiliary : Int
  capped : InCap B offset
  auxiliaryCapped : InCap C auxiliary

theorem oneModelCorrespondence (a B t : Int) :
    StructuralFoundations.IdentifiedSet
      (fun m : OneModel B => m.target+m.offset) (fun m => m.target) a t ↔
      OneCompatible a B t := by
  constructor
  · intro h
    obtain ⟨m,he,ht⟩ := h
    refine ⟨m.offset,?_,m.capped⟩
    rw [← ht]
    exact he
  · intro h
    obtain ⟨b,he,hb⟩ := h
    exact ⟨⟨t,b,hb⟩,he,rfl⟩

theorem twoModelCorrespondence (a d B C t : Int) :
    StructuralFoundations.IdentifiedSet
      (fun m : TwoModel B C => (m.target+m.offset,m.offset+m.auxiliary))
      (fun m => m.target) (a,d) t ↔ TwoCompatible a d B C t := by
  constructor
  · intro h
    obtain ⟨m,he,ht⟩ := h
    refine ⟨m.offset,m.auxiliary,?_,congrArg Prod.snd he,m.capped,m.auxiliaryCapped⟩
    rw [← ht]
    exact congrArg Prod.fst he
  · intro h
    obtain ⟨b,c,h1,h2,hb,hc⟩ := h
    exact ⟨⟨t,b,c,hb,hc⟩,
      (congrArg (fun z : Int => (z,b+c)) h1).trans
        (congrArg (fun z : Int => (a,z)) h2),rfl⟩

theorem intervalNonempty (l u : Int) : (∃ t, InInterval l u t) ↔ l≤u :=
  ⟨fun h => by obtain ⟨t,ht⟩ := h; exact StrictIntArithmetic.le_trans ht.1 ht.2,
    fun h => ⟨l,StrictIntArithmetic.le_refl l,h⟩⟩

theorem intervalSingleton (l u : Int) : Singleton (InInterval l u) ↔ l=u := by
  constructor
  · intro h
    obtain ⟨v,hv⟩ := h
    have hvv := (hv v).mpr rfl
    have hl := StrictIntArithmetic.le_trans hvv.1 hvv.2
    exact ((hv l).mp ⟨StrictIntArithmetic.le_refl l,hl⟩).trans
      ((hv u).mp ⟨hl,StrictIntArithmetic.le_refl u⟩).symm
  · intro h
    refine ⟨l,fun t => ⟨?_,?_⟩⟩
    · intro ht
      exact StrictIntArithmetic.le_antisymm (StrictIntArithmetic.le_trans ht.2 (StrictIntArithmetic.le_of_eq h.symm)) ht.1
    · intro ht
      rw [ht]
      exact ⟨StrictIntArithmetic.le_refl l,StrictIntArithmetic.le_of_eq h⟩

theorem singletonCongr (P Q : Int → Prop) (h : ∀ t,P t ↔ Q t) :
    Singleton P ↔ Singleton Q := by
  constructor
  · intro hp
    obtain ⟨v,hv⟩ := hp
    exact ⟨v,fun t => (h t).symm.trans (hv t)⟩
  · intro hq
    obtain ⟨v,hv⟩ := hq
    exact ⟨v,fun t => (h t).trans (hv t)⟩

theorem intervalAmbiguous (l u : Int) : Ambiguous (InInterval l u) ↔ l<u := by
  constructor
  · intro h
    obtain ⟨x,y,hx,hy,hne⟩ := h
    apply StrictIntArithmetic.lt_iff_le_and_ne.mpr
    refine ⟨StrictIntArithmetic.le_trans hx.1 hx.2,?_⟩
    intro he
    have hxl := StrictIntArithmetic.le_antisymm (StrictIntArithmetic.le_trans hx.2 (StrictIntArithmetic.le_of_eq he.symm)) hx.1
    have hyl := StrictIntArithmetic.le_antisymm (StrictIntArithmetic.le_trans hy.2 (StrictIntArithmetic.le_of_eq he.symm)) hy.1
    exact hne (hxl.trans hyl.symm)
  · intro h
    have hl := StrictIntArithmetic.le_of_lt h
    exact ⟨l,u,⟨StrictIntArithmetic.le_refl l,hl⟩,⟨hl,StrictIntArithmetic.le_refl u⟩,
      (StrictIntArithmetic.lt_iff_le_and_ne.mp h).2⟩

theorem intervalDifferenceBound {l u x y : Int}
    (hx : InInterval l u x) (hy : InInterval l u y) : x-y≤u-l :=
  StrictIntArithmetic.sub_le_sub hx.2 hy.1

theorem centerWidth (a B : Int) : (a+B)-(a-B)=B+B := by
  calc
    _ = B-(-B) := StrictIntArithmetic.add_sub_add_left a B (-B)
    _ = _ := StrictIntArithmetic.sub_neg B B

theorem oneEndpoints (a B : Int) (hB : 0≤B) :
    OneCompatible a B (a-B) ∧ OneCompatible a B (a+B) := by
  have h : a-B≤a+B :=
    StrictIntArithmetic.add_le_add_left (StrictIntArithmetic.le_trans (StrictIntArithmetic.neg_le_zero_iff.mpr hB) hB) a
  exact ⟨(oneCompatibleIff a B (a-B)).mpr ⟨StrictIntArithmetic.le_refl _,h⟩,
    (oneCompatibleIff a B (a+B)).mpr ⟨h,StrictIntArithmetic.le_refl _⟩⟩

theorem oneDiameter (a B : Int) (hB : 0≤B) :
    (∀ x y, OneCompatible a B x → OneCompatible a B y → x-y≤2*B) ∧
    OneCompatible a B (a+B) ∧ OneCompatible a B (a-B) ∧
      (a+B)-(a-B)=2*B := by
  have hw : (a+B)-(a-B)=2*B := (centerWidth a B).trans (StrictIntArithmetic.two_mul B).symm
  refine ⟨?_,(oneEndpoints a B hB).2,(oneEndpoints a B hB).1,hw⟩
  intro x y hx hy
  exact StrictIntArithmetic.le_trans (intervalDifferenceBound ((oneCompatibleIff a B x).mp hx)
    ((oneCompatibleIff a B y).mp hy)) (StrictIntArithmetic.le_of_eq hw)

theorem doubleZeroIff (B : Int) (hB : 0≤B) : B+B=0 ↔ B=0 := by
  constructor
  · intro h
    have hh := StrictIntArithmetic.add_le_add_right hB B
    rw [StrictIntArithmetic.zero_add,h] at hh
    exact StrictIntArithmetic.le_antisymm hh hB
  · intro h
    rw [h]
    rfl

theorem oneSingleton (a B : Int) (hB : 0≤B) :
    Singleton (OneCompatible a B) ↔ B=0 := by
  have he : Singleton (OneCompatible a B) ↔ a-B=a+B :=
    (singletonCongr _ _ (oneCompatibleIff a B)).trans (intervalSingleton (a-B) (a+B))
  constructor
  · intro h
    have hz := StrictIntArithmetic.sub_eq_zero_of_eq (he.mp h).symm
    rw [centerWidth] at hz
    exact (doubleZeroIff B hB).mp hz
  · intro h
    apply he.mpr
    have hz : (a+B)-(a-B)=0 := (centerWidth a B).trans ((doubleZeroIff B hB).mpr h)
    exact (StrictIntArithmetic.sub_eq_zero.mp hz).symm

/-- Signed absolute value represented by the maximum of opposite signs. -/
def signedAbs (d : Int) : Int := maxI (-d) d

theorem absCapIff (K d : Int) : signedAbs d≤K ↔ InCap K d := by
  constructor
  · intro h
    have hh := (maxLeIff (-d) d K).mp h
    exact ⟨StrictIntArithmetic.neg_le_of_neg_le hh.1,hh.2⟩
  · intro h
    exact (maxLeIff (-d) d K).mpr ⟨StrictIntArithmetic.neg_le_of_neg_le h.1,h.2⟩

theorem minSubtract (x y z : Int) : minI x y-z=minI (x-z) (y-z) := by
  cases StrictIntArithmetic.le_total x y with
  | inl h => rw [minEqLeft h,minEqLeft (StrictIntArithmetic.sub_le_sub_right h z)]
  | inr h => rw [minEqRight h,minEqRight (StrictIntArithmetic.sub_le_sub_right h z)]

theorem subMax (x y z : Int) : x-maxI y z=minI (x-y) (x-z) := by
  cases StrictIntArithmetic.le_total y z with
  | inl h => rw [maxEqRight h,minEqRight (StrictIntArithmetic.sub_le_sub_left h x)]
  | inr h => rw [maxEqLeft h,minEqLeft (StrictIntArithmetic.sub_le_sub_left h x)]

theorem minFourSwap (a b c d : Int) :
    minI (minI a b) (minI c d)=minI (minI a d) (minI b c) := by
  apply StrictIntArithmetic.le_antisymm
  · let x := minI (minI a b) (minI c d)
    have hx := (leMinIff (minI a b) (minI c d) x).mp (StrictIntArithmetic.le_refl x)
    have h1 := (leMinIff a b x).mp hx.1
    have h2 := (leMinIff c d x).mp hx.2
    exact (leMinIff (minI a d) (minI b c) x).mpr
      ⟨(leMinIff a d x).mpr ⟨h1.1,h2.2⟩,(leMinIff b c x).mpr ⟨h1.2,h2.1⟩⟩
  · let x := minI (minI a d) (minI b c)
    have hx := (leMinIff (minI a d) (minI b c) x).mp (StrictIntArithmetic.le_refl x)
    have h1 := (leMinIff a d x).mp hx.1
    have h2 := (leMinIff b c x).mp hx.2
    exact (leMinIff (minI a b) (minI c d) x).mpr
      ⟨(leMinIff a b x).mpr ⟨h1.1,h2.1⟩,(leMinIff c d x).mpr ⟨h2.2,h1.2⟩⟩

theorem crossPlus (a d B C : Int) : (a+B)-(a-d-C)=B+C+d := by
  calc
    _ = (a+B)-(a-(d+C)) := congrArg (fun z : Int => (a+B)-z) (StrictIntArithmetic.sub_sub a d C)
    _ = B-(-(d+C)) := StrictIntArithmetic.add_sub_add_left a B (-(d+C))
    _ = B+(d+C) := StrictIntArithmetic.sub_neg B (d+C)
    _ = _ := (StrictIntArithmetic.add_assoc B d C).symm.trans (StrictIntArithmetic.add_right_comm B d C)

theorem crossMinus (a d B C : Int) : (a-d+C)-(a-B)=B+C-d := by
  calc
    _ = (a+(-d+C))-(a+(-B)) :=
      congrArg (fun z : Int => z-(a+(-B))) (StrictIntArithmetic.add_assoc a (-d) C)
    _ = (-d+C)-(-B) := StrictIntArithmetic.add_sub_add_left a (-d+C) (-B)
    _ = (-d+C)+B := StrictIntArithmetic.sub_neg (-d+C) B
    _ = -d+(C+B) := StrictIntArithmetic.add_assoc (-d) C B
    _ = (C+B)+(-d) := StrictIntArithmetic.add_comm (-d) (C+B)
    _ = _ := congrArg (fun z : Int => z+(-d)) (StrictIntArithmetic.add_comm C B)

theorem crossMin (K d : Int) : minI (K+d) (K-d)=K-signedAbs d := by
  calc
    _ = minI (K-(-d)) (K-d) := congrArg (fun z : Int => minI z (K-d)) (StrictIntArithmetic.sub_neg K d).symm
    _ = _ := (subMax K (-d) d).symm

def widthExpr (d B C : Int) : Int := minI (minI (B+B) (C+C)) (B+C-signedAbs d)

/-- Endpoint difference, possibly negative for reversed endpoints. It is
    an attained diameter only under the compatibility premise below. -/
theorem twoWidthFormula (a d B C : Int) :
    upperEndpoint a d B C-lowerEndpoint a d B C=widthExpr d B C := by
  unfold upperEndpoint lowerEndpoint widthExpr
  calc
    _ = minI ((a+B)-maxI (a-B) (a-d-C)) ((a-d+C)-maxI (a-B) (a-d-C)) :=
      minSubtract _ _ _
    _ = minI (minI ((a+B)-(a-B)) ((a+B)-(a-d-C)))
          (minI ((a-d+C)-(a-B)) ((a-d+C)-(a-d-C))) := by
      rw [subMax (a+B) (a-B) (a-d-C),subMax (a-d+C) (a-B) (a-d-C)]
    _ = minI (minI (B+B) (B+C+d)) (minI (B+C-d) (C+C)) := by
      rw [centerWidth a B,crossPlus a d B C,crossMinus a d B C,centerWidth (a-d) C]
    _ = minI (minI (B+B) (C+C)) (minI (B+C+d) (B+C-d)) := minFourSwap _ _ _ _
    _ = _ := congrArg (fun z : Int => minI (minI (B+B) (C+C)) z) (crossMin (B+C) d)

theorem twoWidthDoubled (a d B C : Int) :
    upperEndpoint a d B C-lowerEndpoint a d B C =
      minI (minI (2*B) (2*C)) (B+C-signedAbs d) := by
  rw [StrictIntArithmetic.two_mul B,StrictIntArithmetic.two_mul C]
  exact twoWidthFormula a d B C

theorem widthNonnegative (d B C : Int) (hB : 0≤B) (hC : 0≤C) :
    0≤widthExpr d B C ↔ InCap (B+C) d := by
  constructor
  · intro h
    have hh := (leMinIff (minI (B+B) (C+C)) (B+C-signedAbs d) 0).mp h
    exact (absCapIff (B+C) d).mp (StrictIntArithmetic.sub_nonneg.mp hh.2)
  · intro h
    exact (leMinIff (minI (B+B) (C+C)) (B+C-signedAbs d) 0).mpr
      ⟨(leMinIff (B+B) (C+C) 0).mpr ⟨StrictIntArithmetic.add_nonneg hB hB,StrictIntArithmetic.add_nonneg hC hC⟩,
        StrictIntArithmetic.sub_nonneg_of_le ((absCapIff (B+C) d).mpr h)⟩

theorem endpointsOrdered (a d B C : Int) (hB : 0≤B) (hC : 0≤C) :
    lowerEndpoint a d B C≤upperEndpoint a d B C ↔ InCap (B+C) d := by
  constructor
  · intro h
    have hh := StrictIntArithmetic.sub_nonneg_of_le h
    rw [twoWidthFormula] at hh
    exact (widthNonnegative d B C hB hC).mp hh
  · intro h
    have hh := (widthNonnegative d B C hB hC).mpr h
    rw [← twoWidthFormula a d B C] at hh
    exact StrictIntArithmetic.sub_nonneg.mp hh

theorem twoNonempty (a d B C : Int) (hB : 0≤B) (hC : 0≤C) :
    (∃ t, TwoCompatible a d B C t) ↔ InCap (B+C) d := by
  constructor
  · intro h
    obtain ⟨t,ht⟩ := h
    have hi := (twoIntervalIff a d B C t).mp ht
    exact (endpointsOrdered a d B C hB hC).mp (StrictIntArithmetic.le_trans hi.1 hi.2)
  · intro h
    have he := (endpointsOrdered a d B C hB hC).mpr h
    exact ⟨lowerEndpoint a d B C,(twoIntervalIff a d B C _).mpr ⟨StrictIntArithmetic.le_refl _,he⟩⟩

theorem twoEmpty (a d B C : Int) (hB : 0≤B) (hC : 0≤C) :
    (∀ t, ¬ TwoCompatible a d B C t) ↔ d< -(B+C) ∨ B+C<d := by
  constructor
  · intro h
    cases (inferInstance : Decidable (-(B+C)≤d)) with
    | isFalse hn => exact Or.inl (StrictIntArithmetic.lt_of_not_ge hn)
    | isTrue hl =>
      cases (inferInstance : Decidable (d≤B+C)) with
      | isFalse hn => exact Or.inr (StrictIntArithmetic.lt_of_not_ge hn)
      | isTrue hu =>
        obtain ⟨t,ht⟩ := (twoNonempty a d B C hB hC).mpr ⟨hl,hu⟩
        exact False.elim (h t ht)
  · intro h t ht
    have hc := (twoNonempty a d B C hB hC).mp ⟨t,ht⟩
    cases h with
    | inl hl => exact StrictIntArithmetic.not_le_of_gt hl hc.1
    | inr hu => exact StrictIntArithmetic.not_le_of_gt hu hc.2

theorem twoEndpointAttainment (a d B C : Int) (hB : 0≤B) (hC : 0≤C)
    (h : InCap (B+C) d) :
    TwoCompatible a d B C (lowerEndpoint a d B C) ∧
    TwoCompatible a d B C (upperEndpoint a d B C) := by
  have he := (endpointsOrdered a d B C hB hC).mpr h
  exact ⟨(twoIntervalIff a d B C _).mpr ⟨StrictIntArithmetic.le_refl _,he⟩,
    (twoIntervalIff a d B C _).mpr ⟨he,StrictIntArithmetic.le_refl _⟩⟩

theorem twoDiameter (a d B C : Int) (hB : 0≤B) (hC : 0≤C)
    (h : InCap (B+C) d) :
    (∀ x y, TwoCompatible a d B C x → TwoCompatible a d B C y →
      x-y≤widthExpr d B C) ∧
    TwoCompatible a d B C (upperEndpoint a d B C) ∧
    TwoCompatible a d B C (lowerEndpoint a d B C) ∧
    upperEndpoint a d B C-lowerEndpoint a d B C=widthExpr d B C := by
  have he := twoEndpointAttainment a d B C hB hC h
  refine ⟨?_,he.2,he.1,twoWidthFormula a d B C⟩
  intro x y hx hy
  exact StrictIntArithmetic.le_trans (intervalDifferenceBound ((twoIntervalIff a d B C x).mp hx)
    ((twoIntervalIff a d B C y).mp hy)) (StrictIntArithmetic.le_of_eq (twoWidthFormula a d B C))

theorem minZeroIff (x y : Int) (hx : 0≤x) (hy : 0≤y) :
    minI x y=0 ↔ x=0 ∨ y=0 := by
  constructor
  · intro h
    cases StrictIntArithmetic.le_total x y with
    | inl hl => exact Or.inl ((minEqLeft hl).symm.trans h)
    | inr hr => exact Or.inr ((minEqRight hr).symm.trans h)
  · intro h
    cases h with
    | inl he =>
      rw [he]
      exact minEqLeft hy
    | inr he =>
      rw [he]
      exact minEqRight hx

theorem widthZeroIff (d B C : Int) (hB : 0≤B) (hC : 0≤C) (h : InCap (B+C) d) :
    widthExpr d B C=0 ↔ B=0 ∨ C=0 ∨ signedAbs d=B+C := by
  have hb := StrictIntArithmetic.add_nonneg hB hB
  have hc := StrictIntArithmetic.add_nonneg hC hC
  have hd := StrictIntArithmetic.sub_nonneg_of_le ((absCapIff (B+C) d).mpr h)
  have hm := (leMinIff (B+B) (C+C) 0).mpr ⟨hb,hc⟩
  constructor
  · intro hz
    cases (minZeroIff (minI (B+B) (C+C)) (B+C-signedAbs d) hm hd).mp hz with
    | inl ht =>
      cases (minZeroIff (B+B) (C+C) hb hc).mp ht with
      | inl hzero => exact Or.inl ((doubleZeroIff B hB).mp hzero)
      | inr hzero => exact Or.inr (Or.inl ((doubleZeroIff C hC).mp hzero))
    | inr ht => exact Or.inr (Or.inr (StrictIntArithmetic.sub_eq_zero.mp ht).symm)
  · intro hz
    apply (minZeroIff (minI (B+B) (C+C)) (B+C-signedAbs d) hm hd).mpr
    cases hz with
    | inl he => exact Or.inl ((minZeroIff (B+B) (C+C) hb hc).mpr
        (Or.inl ((doubleZeroIff B hB).mpr he)))
    | inr hr =>
      cases hr with
      | inl he => exact Or.inl ((minZeroIff (B+B) (C+C) hb hc).mpr
          (Or.inr ((doubleZeroIff C hC).mpr he)))
      | inr he => exact Or.inr (StrictIntArithmetic.sub_eq_zero_of_eq he.symm)

theorem twoSingleton (a d B C : Int) (hB : 0≤B) (hC : 0≤C)
    (h : InCap (B+C) d) :
    Singleton (TwoCompatible a d B C) ↔ B=0 ∨ C=0 ∨ signedAbs d=B+C := by
  have he := (singletonCongr _ _ (twoIntervalIff a d B C)).trans
    (intervalSingleton (lowerEndpoint a d B C) (upperEndpoint a d B C))
  constructor
  · intro hs
    have hz := StrictIntArithmetic.sub_eq_zero_of_eq (he.mp hs).symm
    rw [twoWidthFormula] at hz
    exact (widthZeroIff d B C hB hC h).mp hz
  · intro hs
    apply he.mpr
    have hz := (twoWidthFormula a d B C).trans ((widthZeroIff d B C hB hC h).mpr hs)
    exact (StrictIntArithmetic.sub_eq_zero.mp hz).symm

theorem twoAmbiguous (a d B C : Int) :
    Ambiguous (TwoCompatible a d B C) ↔ lowerEndpoint a d B C<upperEndpoint a d B C := by
  constructor
  · intro h
    obtain ⟨x,y,hx,hy,hne⟩ := h
    exact (intervalAmbiguous _ _).mp ⟨x,y,(twoIntervalIff a d B C x).mp hx,
      (twoIntervalIff a d B C y).mp hy,hne⟩
  · intro h
    obtain ⟨x,y,hx,hy,hne⟩ := (intervalAmbiguous _ _).mpr h
    exact ⟨x,y,(twoIntervalIff a d B C x).mpr hx,(twoIntervalIff a d B C y).mpr hy,hne⟩

theorem zeroCapIff (x : Int) : InCap 0 x ↔ x=0 := by
  constructor
  · intro h
    exact StrictIntArithmetic.le_antisymm h.2 h.1
  · intro h
    rw [h]
    exact ⟨StrictIntArithmetic.le_refl 0,StrictIntArithmetic.le_refl 0⟩

theorem twoZeroAuxiliary (a d B t : Int) :
    TwoCompatible a d B 0 t ↔ t=a-d ∧ InCap B d := by
  constructor
  · intro h
    obtain ⟨b,c,h1,h2,hb,hc⟩ := h
    have hz := (zeroCapIff c).mp hc
    rw [hz,StrictIntArithmetic.add_zero] at h2
    rw [h2] at h1 hb
    exact ⟨(StrictIntArithmetic.sub_eq_iff_eq_add.mpr h1.symm).symm,hb⟩
  · intro h
    refine ⟨d,0,?_,StrictIntArithmetic.add_zero d,h.2,(zeroCapIff 0).mpr rfl⟩
    rw [h.1]
    exact StrictIntArithmetic.sub_add_cancel a d

theorem twoZeroPrimary (a d C t : Int) :
    TwoCompatible a d 0 C t ↔ t=a ∧ InCap C d := by
  constructor
  · intro h
    obtain ⟨b,c,h1,h2,hb,hc⟩ := h
    have hz := (zeroCapIff b).mp hb
    rw [hz,StrictIntArithmetic.add_zero] at h1
    rw [hz,StrictIntArithmetic.zero_add] at h2
    rw [h2] at hc
    exact ⟨h1,hc⟩
  · intro h
    exact ⟨0,d,(StrictIntArithmetic.add_zero t).trans h.1,StrictIntArithmetic.zero_add d,(zeroCapIff 0).mpr rfl,h.2⟩

end FFBBP.SignedScalarIntervals
