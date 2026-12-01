import FFBBP.Foundations.FixedProbabilityExamples

namespace FFBBP.FixedParityExamples

open FiniteLaw
open FiniteVariation
open VariationProperties
open SamplingMoments

/-- The two original fixed Bernoulli pairs, on the denominator-24 grid. -/
def quarterCoin : Law Nat := bernoulliLaw 6 18 (by decide)
def eighthCoin : Law Nat := bernoulliLaw 3 21 (by decide)
def thirdCoin : Law Nat := bernoulliLaw 8 16 (by decide)

def coinJointP : Law (Nat × Nat) := product quarterCoin quarterCoin
def coinJointQ : Law (Nat × Nat) := product eighthCoin thirdCoin

def coinParity (z : Nat × Nat) : Nat := (z.1 + z.2) % 2

def coinParityP : Law Nat := pushforward coinJointP coinParity
def coinParityQ : Law Nat := pushforward coinJointQ coinParity

theorem coinMasses :
    totalMass quarterCoin.atoms = 24 ∧
    totalMass eighthCoin.atoms = 24 ∧
    totalMass thirdCoin.atoms = 24 :=
  ⟨rfl,rfl,rfl⟩

theorem quarterCoinProbability :
    RatioEq (atomProbability quarterCoin 1) ⟨1,4,Nat.zero_lt_succ 3⟩ :=
  rfl

theorem eighthCoinProbability :
    RatioEq (atomProbability eighthCoin 1) ⟨1,8,Nat.zero_lt_succ 7⟩ :=
  rfl

theorem thirdCoinProbability :
    RatioEq (atomProbability thirdCoin 1) ⟨1,3,Nat.zero_lt_succ 2⟩ :=
  rfl

theorem coinJointMasses :
    totalMass coinJointP.atoms = 576 ∧ totalMass coinJointQ.atoms = 576 :=
  ⟨rfl,rfl⟩

theorem coinParityPProbability :
    RatioEq (atomProbability coinParityP 1) ⟨3,8,Nat.zero_lt_succ 7⟩ :=
  rfl

theorem coinParityQProbability :
    RatioEq (atomProbability coinParityQ 1) ⟨3,8,Nat.zero_lt_succ 7⟩ :=
  rfl

theorem coinParityTVZero :
    RatioEq (totalVariation coinParityP coinParityQ) zeroRatio :=
  rfl

theorem coinParityAgreement : LawAgree coinParityP coinParityQ :=
  agreementOfVariationZero coinParityP coinParityQ coinParityTVZero

theorem coinJointPProbability :
    RatioEq (atomProbability coinJointP (1,1)) ⟨1,16,Nat.zero_lt_succ 15⟩ :=
  rfl

theorem coinJointQProbability :
    RatioEq (atomProbability coinJointQ (1,1)) ⟨1,24,Nat.zero_lt_succ 23⟩ :=
  rfl

theorem coinJointProductDifference :
    ¬ RatioEq (atomProbability coinJointP (1,1))
      (atomProbability coinJointQ (1,1)) := by
  change ¬ ((36 : Nat)*576 = 24*576)
  decide

theorem coinJointNonagreement : ¬ LawAgree coinJointP coinJointQ := by
  intro h
  exact coinJointProductDifference (h (fun z => decide (z = (1,1))))

/-- The original equally weighted face lists. -/
def faceLawP : Law Nat := ⟨[(1,1),(2,1)], by decide⟩
def faceLawQ : Law Nat := ⟨[(3,1),(4,1)], by decide⟩
def faceParity (x : Nat) : Nat := x % 2

def faceParityP : Law Nat := pushforward faceLawP faceParity
def faceParityQ : Law Nat := pushforward faceLawQ faceParity

theorem faceMasses :
    totalMass faceLawP.atoms = 2 ∧ totalMass faceLawQ.atoms = 2 :=
  ⟨rfl,rfl⟩

theorem faceBeforeTVOne :
    RatioEq (totalVariation faceLawP faceLawQ) oneRatio :=
  rfl

theorem faceBeforeNonagreement : ¬ LawAgree faceLawP faceLawQ := by
  intro h
  have he : RatioEq oneRatio zeroRatio :=
    ratioEqTrans (ratioEqSymm faceBeforeTVOne)
      (variationZeroOfAgreement faceLawP faceLawQ h)
  change (1 : Nat) = 0 at he
  exact Nat.noConfusion he

theorem faceParityProbabilities :
    RatioEq (atomProbability faceParityP 0) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability faceParityP 1) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability faceParityQ 0) ⟨1,2,Nat.zero_lt_succ 1⟩ ∧
    RatioEq (atomProbability faceParityQ 1) ⟨1,2,Nat.zero_lt_succ 1⟩ :=
  ⟨rfl,rfl,rfl,rfl⟩

theorem faceAfterTVZero :
    RatioEq (totalVariation faceParityP faceParityQ) zeroRatio :=
  rfl

theorem faceParityAgreement : LawAgree faceParityP faceParityQ :=
  agreementOfVariationZero faceParityP faceParityQ faceAfterTVZero

end FFBBP.FixedParityExamples
