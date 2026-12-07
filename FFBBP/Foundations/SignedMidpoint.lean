import FFBBP.Foundations.SignedScalarIntervals

namespace FFBBP.SignedMidpoint

open SignedScalarIntervals

/-! G76, standalone scalar mathematics on ordinary signed integers.
Targets are integer coordinates; a center m represents m/2.
The doubled loss is therefore |m-2*x|. No connectedness, probability
law or membership of the midpoint is assumed. The declared endpoints
must be attained; nonattained real infima/suprema are outside scope. -/

def loss2 (m x : Int) : Int := signedAbs (m-2*x)

def worst2 (m l u : Int) : Int := maxI (loss2 m l) (loss2 m u)

def midpoint2 (l u : Int) : Int := l+u

def width (l u : Int) : Int := u-l

theorem maxLeftBound (a b : Int) : a≤maxI a b :=
  ((maxLeIff a b (maxI a b)).mp (StrictIntArithmetic.le_refl _)).1

theorem maxRightBound (a b : Int) : b≤maxI a b :=
  ((maxLeIff a b (maxI a b)).mp (StrictIntArithmetic.le_refl _)).2

theorem maxComm (a b : Int) : maxI a b=maxI b a := by
  cases StrictIntArithmetic.le_total a b with
  | inl h => exact (maxEqRight h).trans (maxEqLeft h).symm
  | inr h => exact (maxEqLeft h).trans (maxEqRight h).symm

theorem maxAddRight (a b w : Int) : maxI (a+w) (b+w)=maxI a b+w := by
  cases StrictIntArithmetic.le_total a b with
  | inl h => rw [maxEqRight (StrictIntArithmetic.add_le_add_right h w),maxEqRight h]
  | inr h => rw [maxEqLeft (StrictIntArithmetic.add_le_add_right h w),maxEqLeft h]

theorem absOfNonnegative {x : Int} (h : 0≤x) : signedAbs x=x :=
  maxEqRight (StrictIntArithmetic.le_trans (StrictIntArithmetic.neg_le_zero_iff.mpr h) h)

theorem absOfNonpositive {x : Int} (h : x≤0) : signedAbs x= -x :=
  maxEqLeft (StrictIntArithmetic.le_trans h (StrictIntArithmetic.neg_le_neg h))

theorem absNonnegative (x : Int) : 0≤signedAbs x := by
  cases StrictIntArithmetic.le_total 0 x with
  | inl h => exact StrictIntArithmetic.le_trans h (maxRightBound (-x) x)
  | inr h =>
    exact StrictIntArithmetic.le_trans (StrictIntArithmetic.neg_le_neg h)
      (maxLeftBound (-x) x)

theorem absNeg (x : Int) : signedAbs (-x)=signedAbs x := by
  unfold signedAbs
  rw [StrictIntArithmetic.neg_neg]
  exact maxComm x (-x)

theorem absZeroIff (x : Int) : signedAbs x=0 ↔ x=0 := by
  constructor
  · intro h
    exact (zeroCapIff x).mp
      ((absCapIff 0 x).mp (StrictIntArithmetic.le_of_eq h))
  · intro h
    rw [h]
    rfl

theorem doubleLe {x y : Int} (h : x≤y) : 2*x≤2*y := by
  rw [StrictIntArithmetic.two_mul x,StrictIntArithmetic.two_mul y]
  exact StrictIntArithmetic.add_le_add h h

theorem lossInterior (m l u x : Int) (hl : l≤x) (hu : x≤u) :
    loss2 m x≤worst2 m l u := by
  let k := worst2 m l u
  have hcL : InCap k (m-2*l) :=
    (absCapIff k (m-2*l)).mp (maxLeftBound (loss2 m l) (loss2 m u))
  have hcU : InCap k (m-2*u) :=
    (absCapIff k (m-2*u)).mp (maxRightBound (loss2 m l) (loss2 m u))
  exact (absCapIff k (m-2*x)).mpr
    ⟨StrictIntArithmetic.le_trans hcU.1
        (StrictIntArithmetic.sub_le_sub_left (doubleLe hu) m),
      StrictIntArithmetic.le_trans
        (StrictIntArithmetic.sub_le_sub_left (doubleLe hl) m) hcL.2⟩

/-- An arbitrary subset with explicitly attained extrema has an attained
    maximum doubled loss, whether or not its integer coordinates have gaps. -/
theorem attainedWorst (P : Int → Prop) (l u m : Int)
    (hL : P l) (hU : P u) (hb : ∀ x, P x → InInterval l u x) :
    (∀ x, P x → loss2 m x≤worst2 m l u) ∧
      (∃ x, P x ∧ loss2 m x=worst2 m l u) := by
  refine ⟨fun x hx => lossInterior m l u x (hb x hx).1 (hb x hx).2,?_⟩
  cases StrictIntArithmetic.le_total (loss2 m l) (loss2 m u) with
  | inl h => exact ⟨u,hU,(maxEqRight h).symm⟩
  | inr h => exact ⟨l,hL,(maxEqLeft h).symm⟩

theorem midpointLeftDifference (l u : Int) : midpoint2 l u-2*l=width l u := by
  unfold midpoint2 width
  rw [StrictIntArithmetic.two_mul l]
  exact StrictIntArithmetic.add_sub_add_left l u l

theorem midpointRightDifference (l u : Int) : midpoint2 l u-2*u=l-u := by
  unfold midpoint2
  rw [StrictIntArithmetic.two_mul u,StrictIntArithmetic.add_comm l u]
  exact StrictIntArithmetic.add_sub_add_left u l u

theorem midpointEndpointLosses (l u : Int) (h : l≤u) :
    loss2 (midpoint2 l u) l=width l u ∧
      loss2 (midpoint2 l u) u=width l u := by
  have hw : 0≤width l u := StrictIntArithmetic.sub_nonneg_of_le h
  constructor
  · unfold loss2
    rw [midpointLeftDifference]
    exact absOfNonnegative hw
  · unfold loss2
    rw [midpointRightDifference,← StrictIntArithmetic.neg_sub u l,absNeg]
    exact absOfNonnegative hw

theorem subSplit (m a b : Int) : m-a=(m-b)+(b-a) := by
  calc
    _ = ((m-b)+b)-a :=
      congrArg (fun z : Int => z-a) (StrictIntArithmetic.sub_add_cancel m b).symm
    _ = _ := StrictIntArithmetic.add_sub_assoc (m-b) b a

theorem deltaLeft (m l u : Int) : m-2*l=(m-midpoint2 l u)+width l u :=
  (subSplit m (2*l) (midpoint2 l u)).trans
    (congrArg (fun z : Int => (m-midpoint2 l u)+z) (midpointLeftDifference l u))

theorem deltaRight (m l u : Int) : m-2*u=(m-midpoint2 l u)-width l u := by
  calc
    _ = (m-midpoint2 l u)+(midpoint2 l u-2*u) :=
      subSplit m (2*u) (midpoint2 l u)
    _ = (m-midpoint2 l u)+(l-u) :=
      congrArg (fun z : Int => (m-midpoint2 l u)+z) (midpointRightDifference l u)
    _ = _ := congrArg (fun z : Int => (m-midpoint2 l u)+z)
      (StrictIntArithmetic.neg_sub u l).symm

/-- Exact absolute-distance maximum for a nonnegative symmetric half-width
    w. This is a signed integer identity, not an expectation or a risk model. -/
theorem maxAbsPair (d w : Int) (hw : 0≤w) :
    maxI (signedAbs (d+w)) (signedAbs (d-w))=signedAbs d+w := by
  let k := signedAbs d
  have hn : -d≤k := maxLeftBound (-d) d
  have hp : d≤k := maxRightBound (-d) d
  have hw' : -w≤w :=
    StrictIntArithmetic.le_trans (StrictIntArithmetic.neg_le_zero_iff.mpr hw) hw
  have hnp : -(d+w)=(-d)+(-w) := StrictIntArithmetic.neg_add
  have hnm : -(d-w)=(-d)+w := by
    change -(d+(-w))=(-d)+w
    rw [StrictIntArithmetic.neg_add,StrictIntArithmetic.neg_neg]
  apply StrictIntArithmetic.le_antisymm
  · apply (maxLeIff _ _ _).mpr
    constructor
    · change maxI (-(d+w)) (d+w)≤k+w
      refine (maxLeIff _ _ _).mpr ⟨?_,StrictIntArithmetic.add_le_add_right hp w⟩
      rw [hnp]
      exact StrictIntArithmetic.add_le_add hn hw'
    · change maxI (-(d-w)) (d-w)≤k+w
      refine (maxLeIff _ _ _).mpr ⟨?_,?_⟩
      · rw [hnm]
        exact StrictIntArithmetic.add_le_add_right hn w
      · exact StrictIntArithmetic.add_le_add hp hw'
  · change maxI (-d) d+w≤maxI (signedAbs (d+w)) (signedAbs (d-w))
    rw [← maxAddRight (-d) d w]
    apply (maxLeIff _ _ _).mpr
    constructor
    · have hleft : -d+w≤signedAbs (d-w) := by
        rw [← hnm]
        exact maxLeftBound (-(d-w)) (d-w)
      exact StrictIntArithmetic.le_trans hleft
        (maxRightBound (signedAbs (d+w)) (signedAbs (d-w)))
    · exact StrictIntArithmetic.le_trans (maxRightBound (-(d+w)) (d+w))
        (maxLeftBound (signedAbs (d+w)) (signedAbs (d-w)))

theorem worstIdentity (m l u : Int) (h : l≤u) :
    worst2 m l u=width l u+signedAbs (m-midpoint2 l u) := by
  unfold worst2 loss2
  rw [deltaLeft,deltaRight]
  exact (maxAbsPair (m-midpoint2 l u) (width l u)
    (StrictIntArithmetic.sub_nonneg_of_le h)).trans
    (StrictIntArithmetic.add_comm _ _)

theorem midpointWorst (l u : Int) (h : l≤u) : worst2 (midpoint2 l u) l u=width l u := by
  calc
    _ = width l u+signedAbs (midpoint2 l u-midpoint2 l u) :=
      worstIdentity (midpoint2 l u) l u h
    _ = width l u+signedAbs 0 :=
      congrArg (fun z : Int => width l u+signedAbs z)
        (StrictIntArithmetic.sub_eq_zero_of_eq rfl)
    _ = _ := StrictIntArithmetic.add_zero (width l u)

theorem worstLower (m l u : Int) (h : l≤u) : width l u≤worst2 m l u := by
  rw [worstIdentity m l u h]
  have hh := StrictIntArithmetic.add_le_add_left
    (absNonnegative (m-midpoint2 l u)) (width l u)
  rw [StrictIntArithmetic.add_zero] at hh
  exact hh

theorem uniqueWorst (m l u : Int) (h : l≤u) :
    worst2 m l u=width l u ↔ m=midpoint2 l u := by
  constructor
  · intro he
    have hh : width l u+signedAbs (m-midpoint2 l u)=width l u+0 :=
      (worstIdentity m l u h).symm.trans
        (he.trans (StrictIntArithmetic.add_zero (width l u)).symm)
    exact StrictIntArithmetic.sub_eq_zero.mp
      ((absZeroIff _).mp (StrictIntArithmetic.add_left_cancel hh))
  · intro he
    rw [he]
    exact midpointWorst l u h

/-- The midpoint realizes the least possible doubled worst-case loss
    for every declared subset with attained extrema. The lower bound
    is witnessed by a member for every doubled integer center. -/
theorem g76Minimax (P : Int → Prop) (l u : Int)
    (hL : P l) (hU : P u) (hb : ∀ x, P x → InInterval l u x) :
    (∀ x, P x → loss2 (midpoint2 l u) x≤width l u) ∧
    (∃ x, P x ∧ loss2 (midpoint2 l u) x=width l u) ∧
    (∀ m, ∃ x, P x ∧ width l u≤loss2 m x) := by
  have h := (hb l hL).2
  have hm := midpointWorst l u h
  have ha := attainedWorst P l u (midpoint2 l u) hL hU hb
  refine ⟨?_,?_,?_⟩
  · intro x hx
    exact StrictIntArithmetic.le_trans (ha.1 x hx) (StrictIntArithmetic.le_of_eq hm)
  · obtain ⟨x,hx,he⟩ := ha.2
    exact ⟨x,hx,he.trans hm⟩
  · intro m
    obtain ⟨x,hx,he⟩ := (attainedWorst P l u m hL hU hb).2
    exact ⟨x,hx,StrictIntArithmetic.le_trans (worstLower m l u h)
      (StrictIntArithmetic.le_of_eq he.symm)⟩

theorem g76UniqueCenter (P : Int → Prop) (l u m : Int)
    (hL : P l) (hU : P u) (hb : ∀ x, P x → InInterval l u x) :
    (∀ x, P x → loss2 m x≤width l u) ↔ m=midpoint2 l u := by
  constructor
  · intro h
    have hlu := (hb l hL).2
    have hw : worst2 m l u≤width l u :=
      (maxLeIff _ _ _).mpr ⟨h l hL,h u hU⟩
    exact (uniqueWorst m l u hlu).mp
      (StrictIntArithmetic.le_antisymm hw (worstLower m l u hlu))
  · intro h
    rw [h]
    exact (g76Minimax P l u hL hU hb).1

end FFBBP.SignedMidpoint
