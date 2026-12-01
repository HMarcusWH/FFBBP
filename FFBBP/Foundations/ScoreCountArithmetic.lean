import FFBBP.Foundations.CommonReferenceBounds
import FFBBP.Foundations.StatisticalLimits

namespace FFBBP.ScoreCountArithmetic

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteChannels
open ConditionalMoments (ratioByComponents)

universe u v

/-- A common denominator for one reference law, a finite family of
    positive laws, and one nonnegative rational number. -/
def commonDenominator {X : Type u} {Y : Type v}
    (Q : Law Y) (F : X → Law Y) (ks : List X) (r : Ratio) : Nat :=
  totalMass Q.atoms * (channelScale F ks * r.den)

def referenceFactor {X : Type u} {Y : Type v}
    (F : X → Law Y) (ks : List X) (r : Ratio) : Nat :=
  channelScale F ks * r.den

def familyFactor {X : Type u} {Y : Type v} [DecidableEq X]
    (Q : Law Y) (F : X → Law Y) (ks : List X) (r : Ratio) (x : X) : Nat :=
  totalMass Q.atoms * (rowCoeff F x ks * r.den)

def radiusFactor {X : Type u} {Y : Type v}
    (Q : Law Y) (F : X → Law Y) (ks : List X) : Nat :=
  totalMass Q.atoms * channelScale F ks

theorem commonDenominatorPositive {X : Type u} {Y : Type v}
    (Q : Law Y) (F : X → Law Y) (ks : List X) (r : Ratio) :
    0 < commonDenominator Q F ks r :=
  Nat.mul_pos Q.positive (Nat.mul_pos (channelScalePositive F ks) r.positive)

theorem referenceFactorPositive {X : Type u} {Y : Type v}
    (F : X → Law Y) (ks : List X) (r : Ratio) :
    0 < referenceFactor F ks r :=
  Nat.mul_pos (channelScalePositive F ks) r.positive

theorem familyFactorPositive {X : Type u} {Y : Type v} [DecidableEq X]
    (Q : Law Y) (F : X → Law Y) (ks : List X) (r : Ratio) (x : X) :
    0 < familyFactor Q F ks r x :=
  Nat.mul_pos Q.positive (Nat.mul_pos (rowCoeffPositive F x ks) r.positive)

theorem radiusFactorPositive {X : Type u} {Y : Type v}
    (Q : Law Y) (F : X → Law Y) (ks : List X) :
    0 < radiusFactor Q F ks :=
  Nat.mul_pos Q.positive (channelScalePositive F ks)

theorem referenceFactorIdentity {X : Type u} {Y : Type v}
    (Q : Law Y) (F : X → Law Y) (ks : List X) (r : Ratio) :
    totalMass Q.atoms * referenceFactor F ks r = commonDenominator Q F ks r :=
  rfl

/-- The factor identity holds on represented family indices. -/
theorem familyFactorIdentity {X : Type u} {Y : Type v} [DecidableEq X]
    (Q : Law Y) (F : X → Law Y) (ks : List X) (r : Ratio) (x : X)
    (hx : occurs x ks) :
    totalMass (F x).atoms * familyFactor Q F ks r x = commonDenominator Q F ks r := by
  let m := totalMass Q.atoms
  let d := totalMass (F x).atoms
  let k := rowCoeff F x ks
  change d * (m * (k * r.den)) = m * (channelScale F ks * r.den)
  calc
    _ = m * (d * (k * r.den)) := mulSwap d m (k * r.den)
    _ = m * ((d*k) * r.den) :=
      congrArg (fun z : Nat => m*z) (repairMulAssoc d k r.den).symm
    _ = _ := congrArg (fun z : Nat => m * (z*r.den)) (rowCoeffMass F x ks hx)

theorem radiusFactorIdentity {X : Type u} {Y : Type v}
    (Q : Law Y) (F : X → Law Y) (ks : List X) (r : Ratio) :
    r.den * radiusFactor Q F ks = commonDenominator Q F ks r := by
  let m := totalMass Q.atoms
  let c := channelScale F ks
  change r.den * (m*c) = m * (c*r.den)
  exact (mulSwap r.den m c).trans (congrArg (fun z : Nat => m*z) (Nat.mul_comm r.den c))

/-- Exact change of denominator: no division or inferred divisibility. -/
theorem commonDenominatorRatio (r : Ratio) (k D : Nat) (hk : 0 < k)
    (hD : 0 < D) (he : r.den*k = D) :
    RatioEq (⟨r.num*k,D,hD⟩ : Ratio) r := by
  have hs : RatioEq (⟨r.num*k,D,hD⟩ : Ratio) (scaleRatio r k hk) :=
    ratioByComponents ⟨r.num*k,D,hD⟩ (scaleRatio r k hk) rfl he.symm
  exact ratioEqTrans hs (ratioScaleEq r k hk)

theorem sameDenominatorLE (a b D : Nat) (hD : 0 < D) :
    RatioLE ⟨a,D,hD⟩ ⟨b,D,hD⟩ ↔ a ≤ b := by
  constructor
  · intro h
    exact cancelMulRight hD h
  · intro h
    exact repairMulLeRight h D

theorem sameDenominatorAddLE (a b e D : Nat) (hD : 0 < D) :
    RatioLE ⟨b,D,hD⟩ (ratioAdd ⟨a,D,hD⟩ ⟨e,D,hD⟩) ↔ b ≤ a+e := by
  have h : RatioEq (ratioAdd ⟨a,D,hD⟩ ⟨e,D,hD⟩) ⟨a+e,D,hD⟩ :=
    ratioAddCommon a e D hD
  exact (ratioLeCongr (ratioEqRefl (⟨b,D,hD⟩ : Ratio)) h).trans
    (sameDenominatorLE b (a+e) D hD)

/-- A positional image of the index list; repeated numerical pairs
    are intentionally retained. -/
def scoreRows {X : Type u} (a b : X → Nat) : List X → List StatisticalLimits.ScoreRow
  | [] => []
  | x :: xs => (a x,b x) :: scoreRows a b xs

theorem scoreRowsLength {X : Type u} (a b : X → Nat) (ks : List X) :
    (scoreRows a b ks).length = ks.length := by
  induction ks with
  | nil => rfl
  | cons x xs ih => exact congrArg Nat.succ ih

theorem scoreRowsSum {X : Type u} (a b : X → Nat) (ks : List X) :
    StatisticalLimits.commonScoreSum (scoreRows a b ks) = sumOn ks a := by
  induction ks with
  | nil => rfl
  | cons x xs ih => exact congrArg (fun z : Nat => a x+z) ih

theorem scoreRowsOccurrence {X : Type u} (a b : X → Nat) (ks : List X)
    (p : StatisticalLimits.ScoreRow) :
    StatisticalLimits.occurs p (scoreRows a b ks) ↔
      ∃ x, occurs x ks ∧ p = (a x,b x) := by
  induction ks with
  | nil =>
    constructor
    · intro h
      exact False.elim h
    · intro h
      obtain ⟨x,hx,_⟩ := h
      exact hx
  | cons x xs ih =>
    constructor
    · intro h
      cases h with
      | inl he => exact ⟨x,Or.inl rfl,he⟩
      | inr ht =>
        obtain ⟨y,hy,he⟩ := ih.mp ht
        exact ⟨y,Or.inr hy,he⟩
    · intro h
      obtain ⟨y,hy,he⟩ := h
      cases hy with
      | inl hyx =>
        exact Or.inl (he.trans (congrArg (fun z => (a z,b z)) hyx))
      | inr hyt => exact Or.inr (ih.mpr ⟨y,hyt,he⟩)

theorem scaledComplement (a m k : Nat) (ha : a ≤ m) :
    (m-a)*k = m*k-a*k := by
  have he : a*k+(m-a)*k = m*k :=
    (addMul a (m-a) k).symm.trans
      (congrArg (fun z : Nat => z*k) (repairAddSubOfLe ha))
  calc
    _ = ((m-a)*k+a*k)-a*k := (repairSubCancel _ _).symm
    _ = m*k-a*k := congrArg (fun z : Nat => z-a*k)
      ((Nat.add_comm ((m-a)*k) (a*k)).trans he)

private theorem cancelAddLeft (a b c : Nat) (h : a+b ≤ a+c) : b ≤ c := by
  cases Nat.lt_or_ge c b with
  | inl he => exact False.elim ((Nat.not_le_of_lt (Nat.add_lt_add_left he a)) h)
  | inr he => exact he

/-- The historical additive count inequality and the corresponding
    nonnegative rational inequality are equivalent. -/
theorem historicalErrorBoundRatio (k D e s : Nat) (hk : 0 < k) (hD : 0 < D) :
    StatisticalLimits.errorBound k D e s ↔
      RatioLE ⟨k-1,k,hk⟩ (ratioAdd ⟨D-s,D,hD⟩ ⟨e,D,hD⟩) := by
  have hl : k*D = D+(k-1)*D := by
    calc
      _ = (1+(k-1))*D := congrArg (fun z : Nat => z*D)
        (repairAddSubOfLe hk).symm
      _ = 1*D+(k-1)*D := addMul _ _ _
      _ = _ := congrArg (fun z : Nat => z+(k-1)*D) (Nat.one_mul D)
  have hr : D+k*e+k*(D-s) = D+((D-s)+e)*k := by
    calc
      _ = D+(k*e+k*(D-s)) := Nat.add_assoc _ _ _
      _ = D+(k*(D-s)+k*e) :=
        congrArg (fun z : Nat => D+z) (Nat.add_comm _ _)
      _ = D+((D-s)*k+e*k) :=
        congrArg (fun z : Nat => D+z)
          (repairAddCongr (Nat.mul_comm k (D-s)) (Nat.mul_comm k e))
      _ = _ := congrArg (fun z : Nat => D+z) (addMul (D-s) e k).symm
  have he : RatioEq (ratioAdd ⟨D-s,D,hD⟩ ⟨e,D,hD⟩)
      ⟨(D-s)+e,D,hD⟩ := ratioAddCommon (D-s) e D hD
  constructor
  · intro h
    change k*D ≤ D+k*e+k*(D-s) at h
    have hc : D+(k-1)*D ≤ D+((D-s)+e)*k := by
      rw [← hl, ← hr]
      exact h
    exact (ratioLeCongr (ratioEqRefl (⟨k-1,k,hk⟩ : Ratio)) he).mpr
      (cancelAddLeft D _ _ hc)
  · intro h
    have hc : (k-1)*D ≤ ((D-s)+e)*k :=
      (ratioLeCongr (ratioEqRefl (⟨k-1,k,hk⟩ : Ratio)) he).mp h
    change k*D ≤ D+k*e+k*(D-s)
    rw [hl,hr]
    exact Nat.add_le_add_left hc D

end FFBBP.ScoreCountArithmetic
