import FFBBP.Foundations.FiniteChannels
import FFBBP.Foundations.BernoulliVariation

namespace FFBBP.ChannelVariation

open FiniteLaw
open FiniteLaw.Arithmetic
open FiniteSupport
open FiniteVariation
open VariationProperties
open FiniteChannels
open BernoulliVariation (pointLaw)
open ConditionalMoments (ratioByComponents)

universe u v

theorem scaledRowEventBound {X : Type u} {Y : Type v} [DecidableEq X]
    (K : X → Law Y) (ks : List X) (x : X) (hx : occurs x ks)
    (E : Y → Bool) :
    eventCount (scaledRow K ks x).atoms E ≤ channelScale K ks :=
  Nat.le_trans (eventCountBounds _ E) (Nat.le_of_eq (scaledRowMass K ks x hx))

/-- B11: contraction on one distinct covering support, using actual
    normalized rows and the accepted bounded-score inequality. -/
theorem channelOnVariation {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L Q : Law X) (K : X → Law Y)
    (ks : List X) (hs : distinct ks) (hl : covers ks L.atoms)
    (hq : covers ks Q.atoms) :
    RatioLE (totalVariation (channelOn L K ks hl) (channelOn Q K ks hq))
      (totalVariation L Q) := by
  apply variationLeast
  intro E
  let f := fun x => eventCount (scaledRow K ks x).atoms E
  let c := channelScale K ks
  have h := boundedExpectationOn L Q ks f c (channelScalePositive K ks)
    hs hl hq (fun x hx => scaledRowEventBound K ks x hx E)
  have he : RatioEq (totalVariation L Q) (totalVariationOn L Q ks) :=
    variationOnIndependent L Q (commonSupport L Q) ks
      (commonSupportDistinct L Q) (commonSupportCoversLeft L Q)
      (commonSupportCoversRight L Q) hs hl hq
  exact (ratioLeCongr (channelOnEvent L K ks hl E)
    (ratioAddCongr (channelOnEvent Q K ks hq E) he)).mpr h

/-- B11: TV(PK,QK) <= TV(P,Q) for the actual canonical finite
    rational channel composition, including unequal row totals. -/
theorem channelVariationBound {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L Q : Law X) (K : X → Law Y) :
    RatioLE (totalVariation (channelLaw L K) (channelLaw Q K))
      (totalVariation L Q) := by
  let ks := commonSupport L Q
  let hl := commonSupportCoversLeft L Q
  let hq := commonSupportCoversRight L Q
  have he := variationCongr (channelLaw L K) (channelLaw Q K)
    (channelOn L K ks hl) (channelOn Q K ks hq)
    (lawAgreeSymm (channelOnCanonical L K ks hl))
    (lawAgreeSymm (channelOnCanonical Q K ks hq))
  exact (ratioLeCongr he (ratioEqRefl _)).mpr
    (channelOnVariation L Q K ks (commonSupportDistinct L Q) hl hq)

theorem channelInputAgreement {X : Type u} {Y : Type v}
    [DecidableEq X] [DecidableEq Y] (L Q : Law X) (K : X → Law Y)
    (h : LawAgree L Q) : LawAgree (channelLaw L K) (channelLaw Q K) := by
  apply agreementOfVariationZero
  exact ratioLeAntisymm
    ((ratioLeCongr (ratioEqRefl _) (variationZeroOfAgreement L Q h)).mp
      (channelVariationBound L Q K))
    (variationNonnegative _ _)

def deterministicRow {X : Type u} {Y : Type v} (f : X → Y) : X → Law Y :=
  fun x => pointLaw (f x)

theorem deterministicRowMass {X : Type u} {Y : Type v} (f : X → Y) (x : X) :
    kernelMass (deterministicRow f) x = 1 := rfl

theorem deterministicRowEvent {X : Type u} {Y : Type v}
    (f : X → Y) (x : X) (E : Y → Bool) :
    eventCount (deterministicRow f x).atoms E = selected (E (f x)) 1 :=
  Nat.add_zero _

theorem deterministicCommonMass {X : Type u} {Y : Type v}
    (L : Law X) (f : X → Y) :
    LawAgree (commonMassLaw L (deterministicRow f) 1 (Nat.zero_lt_succ 0)
      (fun x _ => deterministicRowMass f x)) (pushforward L f) := by
  intro E
  have hs : weightedSum L.atoms (fun x => eventCount (deterministicRow f x).atoms E) =
      eventCount L.atoms (fun x => E (f x)) :=
    (weightedSumCongr L.atoms _ _ (fun x => deterministicRowEvent f x E)).trans
      (weightedSumIndicator L.atoms (fun x => E (f x)))
  have he : RatioEq
      (scaledExpectation L (fun x => eventCount (deterministicRow f x).atoms E)
        1 (Nat.zero_lt_succ 0)) (probability L (fun x => E (f x))) :=
    ratioByComponents _ _ hs (Nat.mul_one _)
  exact ratioEqTrans
    (commonMassEvent L (deterministicRow f) 1 (Nat.zero_lt_succ 0)
      (fun x _ => deterministicRowMass f x) E)
    (ratioEqTrans he (ratioEqSymm (pushforwardProbability L f E)))

/-- The canonical channel with deterministic point rows agrees with
    deterministic pushforward as a law, not merely a TV bound. -/
theorem deterministicChannelAgreement {X : Type u} {Y : Type v} [DecidableEq X]
    (L : Law X) (f : X → Y) :
    LawAgree (channelLaw L (deterministicRow f)) (pushforward L f) := by
  let K := deterministicRow f
  let ks := support L.atoms
  have he : LawAgree (channelLaw L K)
      (commonMassLaw L K 1 (Nat.zero_lt_succ 0)
        (fun x _ => deterministicRowMass f x)) :=
    commonMassAgreement L (scaledRow K ks) K (channelScale K ks) 1
      (channelScalePositive K ks) (Nat.zero_lt_succ 0)
      (coveringRowMass L K ks (ownSupportCovers L))
      (fun x _ => deterministicRowMass f x)
      (fun x _ => scaledRowAgreement K ks x)
  exact lawAgreeTrans he (deterministicCommonMass L f)

end FFBBP.ChannelVariation
