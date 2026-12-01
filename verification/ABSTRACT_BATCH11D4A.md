# Batch 11D.4a — normalized fixed bivariate examples

Baseline: fc379e9ccc1d2e605135ba7249dbca3cd990ca0e, accepted 11D.3 and reconciled main replay 46699151844. Scope: [11D.4 plan](BATCH11D4_PLAN.md), B01–B06 only. These are source candidates, not accepted proofs.

## Exact scope and source correspondence

- B01–B02 / M04.02: original two binary pair lists, unit weights, positive mass, both normalized Bernoulli(1/2) marginals, equality-event probabilities one and zero, joint-law distinction. Historical row and marginal/equality-count correspondence. Signed cross-product interpretation remains outside this stage.
- B03 / M16.01: original doubled-coordinate allocation rows, including both repeated rows; actual aggregate law concentrated at label two (value one), each component mean one-half, equality probabilities one and zero, distinct joint laws.
- B04 / M16.02: the four actual coordinateVariance values using positive scale two. Historical nonnegative centered-square sums divided by eight. No signed covariance representation introduced.
- B05 / M16.03: original coordinate swap, repeated rows and reversal; each actual normalized law invariant by swap, while the two joint laws are distinct.
- B06: additive root correspondence to the historical row lists and accepted count statements. Original statements and previous audit order preserved.

## Frozen candidate inventory

- FFBBP.FixedBivariateExamples.binaryRows
- FFBBP.FixedBivariateExamples.binaryMasses
- FFBBP.FixedBivariateExamples.binaryFirstMarginals
- FFBBP.FixedBivariateExamples.binarySecondMarginals
- FFBBP.FixedBivariateExamples.binaryFirstAgreement
- FFBBP.FixedBivariateExamples.binarySecondAgreement
- FFBBP.FixedBivariateExamples.binaryEqualityProbabilities
- FFBBP.FixedBivariateExamples.binaryJointTVOne
- FFBBP.FixedBivariateExamples.binaryJointDistinct
- FFBBP.FixedBivariateExamples.allocationRows
- FFBBP.FixedBivariateExamples.allocationMasses
- FFBBP.FixedBivariateExamples.allocationAggregateRows
- FFBBP.FixedBivariateExamples.allocationAggregateAgreement
- FFBBP.FixedBivariateExamples.allocationAggregateValue
- FFBBP.FixedBivariateExamples.allocationComponentMeans
- FFBBP.FixedBivariateExamples.allocationComponentVariances
- FFBBP.FixedBivariateExamples.allocationEqualityProbabilities
- FFBBP.FixedBivariateExamples.allocationJointTVOne
- FFBBP.FixedBivariateExamples.allocationJointDistinct
- FFBBP.FixedBivariateExamples.allocationSwapRows
- FFBBP.FixedBivariateExamples.allocationSwapAgreement
- FFBBP.FixedBivariateExamples.binaryHistoricalRows
- FFBBP.FixedBivariateExamples.binaryHistoricalCounts
- FFBBP.FixedBivariateExamples.allocationHistoricalRows
- FFBBP.FixedBivariateExamples.allocationHistoricalAggregate
- FFBBP.FixedBivariateExamples.allocationHistoricalVariances
- FFBBP.FixedBivariateExamples.allocationHistoricalSwap

27 new named theorem candidates, including six root correspondence candidates, and two new exact Fraction regression methods. Required: 755 exact ordered empty-axiom reports, 108 tests, native build, retained archive SHA-256 and CRC, previous 728 report prefix and manifest equality, tested/merged tree equality, final main replay and acceptance reconciliation. No proof count is accepted before the native gate.

Only after successful verification and reconciliation may M16.01 and M16.03 be upgraded; M04.02 and M16.02 retain signed-normalization gaps. M05.03 arbitrary-parameter normalized interpretation, general analytic results, Batch 12 structural closure, independent review and release authorization remain separate. No applied inference, optimization, or deployment work.
