import FFBBP.Foundations.FiniteMoments
import FFBBP.Foundations.FiniteProbability

namespace FFBBP.FiniteSquaredDistance

open FiniteLaw

/-- The historical mass recursion agrees with finite-law total mass. -/
theorem massCorrespondence (rows : List (Nat × Nat)) :
    FiniteProbability.estimateMass rows = totalMass rows := by
  induction rows with
  | nil => rfl
  | cons r rs ih =>
    exact congrArg (fun n : Nat => r.2 + n) ih

/-- The historical squared-distance sum agrees with finite integration. -/
theorem squaredDistanceNumeratorCorrespondence (t : Nat)
    (rows : List (Nat × Nat)) :
    FiniteProbability.riskNumerator t rows =
      weightedSum rows (fun x => FiniteProbability.square
        (FiniteProbability.gap x t)) := by
  induction rows with
  | nil => rfl
  | cons r rs ih =>
    exact congrArg (fun n : Nat =>
      r.2 * FiniteProbability.square (FiniteProbability.gap r.1 t) + n) ih

/-- Interpret the existing count inequality using positive-denominator
    rational comparison, without introducing real division. -/
theorem squaredDistanceBoundOfCounts (L : Law Nat) (a b t : Nat)
    (h : FiniteProbability.estimateMass L.atoms *
      FiniteProbability.square (FiniteProbability.gap a b) ≤
      4 * FiniteProbability.riskNumerator t L.atoms) :
    RatioLE
      ⟨FiniteProbability.square (FiniteProbability.gap a b),4,
        Nat.zero_lt_succ 3⟩
      (expectation L (fun x => FiniteProbability.square
        (FiniteProbability.gap x t))) := by
  change FiniteProbability.square (FiniteProbability.gap a b) *
    totalMass L.atoms ≤
    weightedSum L.atoms (fun x => FiniteProbability.square
      (FiniteProbability.gap x t)) * 4
  calc
    _ = totalMass L.atoms *
        FiniteProbability.square (FiniteProbability.gap a b) :=
      Nat.mul_comm _ _
    _ = FiniteProbability.estimateMass L.atoms *
        FiniteProbability.square (FiniteProbability.gap a b) :=
      congrArg (fun n : Nat =>
        n * FiniteProbability.square (FiniteProbability.gap a b))
        (massCorrespondence L.atoms).symm
    _ ≤ 4 * FiniteProbability.riskNumerator t L.atoms := h
    _ = FiniteProbability.riskNumerator t L.atoms * 4 :=
      Nat.mul_comm _ _
    _ = _ := congrArg (fun n : Nat => n * 4)
      (squaredDistanceNumeratorCorrespondence t L.atoms)

/-- M01.03 finite rational textbook correspondence, with a single
    explicitly shared positive finite law on natural coordinates.
    At least one of the two expected squared distances is at least
    one quarter of the squared endpoint gap. No observation model,
    inference construction or real-valued expectation is introduced. -/
theorem normalizedSquaredDistanceLowerBound (L : Law Nat) (a b : Nat) :
    RatioLE
      ⟨FiniteProbability.square (FiniteProbability.gap a b),4,
        Nat.zero_lt_succ 3⟩
      (expectation L (fun x => FiniteProbability.square
        (FiniteProbability.gap x a))) ∨
    RatioLE
      ⟨FiniteProbability.square (FiniteProbability.gap a b),4,
        Nat.zero_lt_succ 3⟩
      (expectation L (fun x => FiniteProbability.square
        (FiniteProbability.gap x b))) := by
  have hp : 0 < FiniteProbability.estimateMass L.atoms :=
    Eq.mp (congrArg (fun n : Nat => 0 < n)
      (massCorrespondence L.atoms).symm) L.positive
  cases (FiniteProbability.m01_squaredRiskLowerBound a b L.atoms hp).2 with
  | inl ha => exact Or.inl (squaredDistanceBoundOfCounts L a b a ha)
  | inr hb => exact Or.inr (squaredDistanceBoundOfCounts L a b b hb)

end FFBBP.FiniteSquaredDistance
