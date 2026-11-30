# Batch 10B — independent products, conditioning and finite moments

Date: 2026-11-30. Draft from [accepted Batch 10A reconciliation](https://github.com/HMarcusWH/FFBBP/commit/2ec49161678553c82b7140caf2ce7217b80b2d07). Follows [Batch 10 plan](BATCH10_PLAN.md). All 78 accepted names, 34 earlier tests, four prior foundations modules, accepted FiniteLaw module, toolchain and lockfile are preserved.

## Candidate scope

| Proof family | Implementation and precise scope |
| --- | --- |
| B10B.01 | FiniteProducts.lean: arbitrary weighted atom products, total mass factorization, rectangular independence and both normalized pushforward marginals. Supports duplicates and zero weights. Event congruence uses pointwise Boolean equality, not function extensionality. |
| B10B.02 | FiniteConditioning.lean: event restriction keeps zero-weight rows, normalized constructor iff event mass is positive, null-event rejection, conditional probability and multiplication rule, conditioning event certainty, and congruence under observationally equivalent positive-event laws. No regular conditional measures or values at null events. |
| B10B.03 | FiniteMoments.lean: exact weighted sums, constants, linearity, weight rescaling, pushforward change of variables, indicator bridge, product expectation factorization, first/second coordinate moment scaling, and common rational coordinate mean/variance scaling. Nonnegative integer coordinates; general signed coordinates, full equivalence of arbitrary weighted expectation under LawAgree, and real/analytic extensions remain outside this submission. |
| B10B.04 | FiniteMoments.lean: exact pairwise-square identity for arbitrary natural coordinates, weighted pairwise gap identity MS2 = S1^2 + sum over unordered weighted pairs of squared gaps; derived MS2 >= S1^2, exact variance numerator and normalized nonnegative variance. No assumed Jensen or Cauchy-Schwarz inequality. |
| Shared support | FiniteArithmetic.lean exposes constructive proof bodies from previously checked modules as reusable, explicitly audited arithmetic lemmas, plus positive-factor cancellation. No accepted private helper or previous statement is refactored. |

All 68 new named theorem candidates are explicitly audited, including arithmetic support:

### FFBBP/Foundations/FiniteArithmetic.lean

- FFBBP.FiniteLaw.Arithmetic.repairAddCongr
- FFBBP.FiniteLaw.Arithmetic.repairSubCancel
- FFBBP.FiniteLaw.Arithmetic.repairSubSelfAdd
- FFBBP.FiniteLaw.Arithmetic.repairSubZeroOfLe
- FFBBP.FiniteLaw.Arithmetic.repairAddSubOfLe
- FFBBP.FiniteLaw.Arithmetic.repairMulLeRight
- FFBBP.FiniteLaw.Arithmetic.repairMulLeLeft
- FFBBP.FiniteLaw.Arithmetic.repairMulAdd
- FFBBP.FiniteLaw.Arithmetic.repairMulAssoc
- FFBBP.FiniteLaw.Arithmetic.addFour
- FFBBP.FiniteLaw.Arithmetic.addMul
- FFBBP.FiniteLaw.Arithmetic.mulSwap
- FFBBP.FiniteLaw.Arithmetic.mulLtRight
- FFBBP.FiniteLaw.Arithmetic.cancelMulRight
- FFBBP.FiniteLaw.Arithmetic.mulCongr
- FFBBP.FiniteLaw.Arithmetic.mulRightSwap
- FFBBP.FiniteLaw.Arithmetic.mulFour
- FFBBP.FiniteLaw.Arithmetic.cancelMulEqRight
- FFBBP.FiniteLaw.Arithmetic.positiveMulLeft

### FFBBP/Foundations/FiniteProducts.lean

- FFBBP.FiniteLaw.totalMassAppend
- FFBBP.FiniteLaw.eventCountAppend
- FFBBP.FiniteLaw.eventCountCongr
- FFBBP.FiniteLaw.probabilityCongr
- FFBBP.FiniteLaw.ratioMulOneRight
- FFBBP.FiniteLaw.ratioMulOneLeft
- FFBBP.FiniteLaw.rowMass
- FFBBP.FiniteLaw.productMass
- FFBBP.FiniteLaw.rowRectCount
- FFBBP.FiniteLaw.productRectCount
- FFBBP.FiniteLaw.productRectProbability
- FFBBP.FiniteLaw.productMarginalLeft
- FFBBP.FiniteLaw.productMarginalRight

### FFBBP/Foundations/FiniteConditioning.lean

- FFBBP.FiniteLaw.restrictMass
- FFBBP.FiniteLaw.restrictEventCount
- FFBBP.FiniteLaw.conditionExists
- FFBBP.FiniteLaw.nullConditionRejected
- FFBBP.FiniteLaw.conditionProbability
- FFBBP.FiniteLaw.conditionMultiplication
- FFBBP.FiniteLaw.conditionCertain
- FFBBP.FiniteLaw.conditioningPositiveCongr
- FFBBP.FiniteLaw.conditionCongr

### FFBBP/Foundations/FiniteMoments.lean

- FFBBP.FiniteLaw.weightedSumCongr
- FFBBP.FiniteLaw.weightedSumAppend
- FFBBP.FiniteLaw.weightedSumConst
- FFBBP.FiniteLaw.weightedSumAdd
- FFBBP.FiniteLaw.weightedSumMulLeft
- FFBBP.FiniteLaw.weightedSumScale
- FFBBP.FiniteLaw.weightedSumMap
- FFBBP.FiniteLaw.weightedSumIndicator
- FFBBP.FiniteLaw.expectationIndicator
- FFBBP.FiniteLaw.expectationConst
- FFBBP.FiniteLaw.expectationAdd
- FFBBP.FiniteLaw.expectationRescale
- FFBBP.FiniteLaw.expectationPushforward
- FFBBP.FiniteLaw.rowWeightedProduct
- FFBBP.FiniteLaw.weightedSumProduct
- FFBBP.FiniteLaw.expectationProduct
- FFBBP.FiniteLaw.firstMomentScaleCoordinates
- FFBBP.FiniteLaw.secondMomentScaleCoordinates
- FFBBP.FiniteLaw.gapSquareIdentity
- FFBBP.FiniteLaw.pairGapMomentIdentity
- FFBBP.FiniteLaw.weightedMomentIdentity
- FFBBP.FiniteLaw.weightedMomentOrder
- FFBBP.FiniteLaw.varianceNumeratorPairwise
- FFBBP.FiniteLaw.variancePairwise
- FFBBP.FiniteLaw.varianceNonnegative
- FFBBP.FiniteLaw.coordinateMeanScale
- FFBBP.FiniteLaw.coordinateVarianceScale

## Verification

Five new exact Fraction methods exercise product normalization/marginals/rectangular independence, positive and null conditioning, expectation operations, pairwise variance identity and rational coordinate scaling. They are bounded numerical witnesses rather than general proofs. All 34 prior tests retained. Native gate requires 146 exact axiom-free reports and 39 Python methods. The new source is pending native compilation, named audit, evidence review and merge. No count of accepted original statement groups changes from 40/40. The proposed four families are candidates, not accepted; 10C and 10D remain separate. Batch 10A main replay must be checked before accepting 10B. No policy exception or release authorization.
