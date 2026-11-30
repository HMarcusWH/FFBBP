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

## Observed acceptance and merge — 2026-11-30

**ACCEPTED — all 68 new named declarations, including 19 shared arithmetic support declarations.** [Run 46408114108](https://github.com/HMarcusWH/FFBBP/actions/runs/46408114108) passed both jobs on candidate head c69f513342335e64458da61efc4b0378de177850. Lean job 141811632313: Lean 4.35.0, 169 successful build jobs, 146 distinct expected named axiom-free reports. Python job 141811632738: 39/39 methods under Python 3.14.4. No compiler repair or policy exception was required. Earlier 78 named reports and 34 tests are preserved.

[Artifact 15373611898](https://github.com/HMarcusWH/FFBBP/actions/runs/46408114108/artifacts/15373611898) downloaded and verified in the local container: 4580 bytes, SHA-256 `d8de19103dbbbcdca62eceb008fcebace2346b234b9d15e66ff2df5dcac4f5b8` matches provider. ZIP CRC check passed; exactly three expected members.

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-smoke.log | 10239 | 7643571b174a1c4e1439e222b80ca79e69cd0797c9a89c7c1c21192fc485485b |
| lean-build.log | 14949 | 16400ab3582c04658a2aa00e8ad3b0fffaa42a0463c2b0b5f87b5e141a4451ce |

The manifest contains nine packages and its locally computed Git blob is d0d5afd6f802f8159255011089485e0806a64fc1. The exact 146-line report has locally computed Git blob `ad866ea04b3856ee077f2cbb6b563a2a988fbfb5`; it matches the generated list from the named audit and is retained at [BATCH10B_AXIOM_REPORT.txt](evidence/BATCH10B_AXIOM_REPORT.txt). Its first 78 lines have Git blob 802d4d1a48356e75d511ca1404c69bb18d91eb49, matching the permanent Batch 10A report. The build log records 169 successful jobs.

Tested PR checkout 8b86973cc4a2ce30969b4b47a154aff49d1b6e9f and candidate head c69f513342335e64458da61efc4b0378de177850 have tree `d1d2bf7bb904632d45ec3a3b17fc76b94e9e456c`. [PR #7](https://github.com/HMarcusWH/FFBBP/pull/7) merged at [8d40266e4c78ed947d58d4454cd7dc6967e26725](https://github.com/HMarcusWH/FFBBP/commit/8d40266e4c78ed947d58d4454cd7dc6967e26725), tree `a1a49517daeb4d5c55389962f17bd7c7579349ac`. Comparison to the actual tested checkout shows exactly two intervening documentation differences: verification/ABSTRACT_BATCH10A.md and verification/BATCH10_PLAN.md. Both preserved the successful 10A replay; no verified executable input differs. The merged input identities are:

| Path | Git blob |
| --- | --- |
| FFBBP.lean | 0e475a356c63709f94f688e8da96b296c8fe1004 |
| FFBBP/Foundations/FiniteLaw.lean | 9f4f50d48362d373117a52d0f0904508e28a9995 |
| FFBBP/Foundations/FiniteArithmetic.lean | 444644b2847d304bbafbd24e2ab0ebf74f617232 |
| FFBBP/Foundations/FiniteProducts.lean | 41a6dbf9d827d4af10739c6ce525c633fa880ba2 |
| FFBBP/Foundations/FiniteConditioning.lean | 04f0e260791015b43cb9aa1bdb2ab11a361c0843 |
| FFBBP/Foundations/FiniteMoments.lean | b32fcd6d3275885222e3a6a265cbe149378f482f |
| FFBBP/Foundations/Structural.lean | eea2612c1545242c695249d6da2b517e42672f99 |
| FFBBP/Foundations/FiniteProbability.lean | 64abcc74f2d279b0d0017595b8042046a0a22cf9 |
| FFBBP/Foundations/PrefixLaws.lean | eec550472181163872079f442816c8eb00048ebf |
| FFBBP/Foundations/StatisticalLimits.lean | 359838c41381028b0b5b3d38333c09a94d30e901 |
| .github/workflows/mathematics.yml | b9b8ccd7073df514c99ac131c98a54e308d56199 |
| examples/abstract_counterexamples.py | c6bc6cf7e9889ab05611425e307d9ea703eb9cd0 |
| lake-manifest.json | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-toolchain | a6aff065db2882c535684f8c5bcd4f16e9a23915 |
| lakefile.toml | 327357be180e0cfa63b36fe6e78ad8b1f45f7eb5 |
| editions/ABSTRACT_MATH_0.1.0_RC1.md | 89375638560b1caa4ad1345d567fcc38a8202d36 |

B10B.01–04 have verified scoped evidence. In particular the weighted pairwise-square identity derives the moment inequality and makes variance subtraction exact for all weighted natural-coordinate lists. General Bernoulli sampling moments and the derivation of conditional total variance from actual joint weights remain 10C and 10D obligations. The original 40-group denominator remains unchanged, and the 105 extension declarations in 10A–B are counted separately, including helpers. Post-merge replay is a separate gate. Independent review, general real/measure-theoretic results, maintenance, licensing and release authorization remain outstanding.

## Post-merge native replay — 2026-11-30

[Main push run 46421032681](https://github.com/HMarcusWH/FFBBP/actions/runs/46421032681) checked out merge commit 8d40266e4c78ed947d58d4454cd7dc6967e26725 and passed both jobs. Lean job 141855940640: 169 successful build jobs, all 146 exact named axiom-free reports, no nonempty axiom reports. Python job 141855941092: 39/39 methods under Python 3.14.4. Hosted report lines exactly match the permanent compiler report.

[Artifact 15380030299](https://github.com/HMarcusWH/FFBBP/actions/runs/46421032681/artifacts/15380030299) was downloaded and locally verified: 4581 bytes, SHA-256 `3a2fee7e4c936a30a982209007410fd004f2a11ffcdf357cdd0335b9b416820f`, matching provider. ZIP CRC check passed and exactly three expected members were present. Independently computed member hashes:

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-smoke.log | 10239 | 7643571b174a1c4e1439e222b80ca79e69cd0797c9a89c7c1c21192fc485485b |
| lean-build.log | 14954 | 6946a0f7720572dbbf7fb6b577a70917bd5ebb00cb3ad31ec2c64ad7d50306dd |

The manifest and compiler-report member bytes were compared directly against downloaded PR artifact 15373611898 and were identical. Their Git blobs match the pinned manifest d0d5afd6f802f8159255011089485e0806a64fc1 and permanent report ad866ea04b3856ee077f2cbb6b563a2a988fbfb5. All nine dependency revisions remain unchanged. The build log differs in bytes and records 169 successful jobs. No executable inputs or frozen RC1 edition changed during reconciliation.

Batch 10B is closed at its scoped mathematical acceptance level. Repeat hosted execution is not independent third-party reproduction. [Batch 10C plan](BATCH10C_PLAN.md) remains proposed work, not implemented or accepted.
