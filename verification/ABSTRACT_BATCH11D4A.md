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

## Initial native attempt — failure retained

Candidate `aac4d7da96f934c4d2532a03e6189e48cd916238`, [CI run 46709982350](https://github.com/HMarcusWH/FFBBP/actions/runs/46709982350), Lean job 142866476386, Python job 142866476787. The new foundation module built in 931 ms with no module warnings; root compilation emitted all 728 prior named empty-axiom reports in the original order, then failed on 27 unknown-constant errors at the appended audit commands (FFBBP.lean:1459–1485), which were placed after the closing `end FFBBP` namespace. The dedicated 755-name audit was skipped. All 108 Python methods passed in 1.449 s, including both new examples. No mathematical statement or proof-body failure was observed; the new declarations' axiom status was not established. Failure archive [15524607067](https://github.com/HMarcusWH/FFBBP/actions/runs/46709982350/artifacts/15524607067) retained by CI; provider-reported SHA-256 `02d3cab9eed70c039bb5ce529d2e0c192419cfefeac9a95884a71a90aa7465e4` (10746 bytes), not independently rehashed in this repair.

## R1 — namespace placement repair

Move only the final namespace close below the 27 appended audit commands. Preserve all theorem statements, proof bodies, test methods, workflow requirements, dependencies, and earlier reports. Static preflight confirmed 755 unique ordered audit names, exact agreement with the unchanged CI inventory, and preservation of the accepted 728-name prefix. Native acceptance remains pending: require the complete 755-report audit, 108 tests, 195 successful build jobs, archive and tree verification, merge and main replay. No acceptance or scope promotion is made by this repair.
