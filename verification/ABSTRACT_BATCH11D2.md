# Batch 11D.2 — normalized fixed parity examples

Baseline: accepted and replayed 11D.1, main 9954e9b27666d6945fdb67e3a5e8a80b67ffda8c. Scope: elementary fixed mathematical examples only, not an applied inference method. [Detailed plan](BATCH11D2_PLAN.md). Source candidates, not accepted proofs.

## Statement and representation contract

M03.02: use exactly the two historical independent coin pairs on the denominator-24 grid, with success counts (6,6) and (3,8). Construct actual positive finite coin laws and their independent products. Verify the fixed marginal probabilities, joint mass, parity probability 3/8 for each, parity-law agreement, distinct joint probabilities 1/16 versus 1/24, and joint-law nonagreement. Retain the already accepted historical non-swap evidence; no general real-parameter parity formula or operational inference result is asserted.

M14.02: preserve the two fixed face lists [1,2] and [3,4], with unit weights and the historical parity map. Verify masses, actual TV one before the map, nonagreement before the map, both mapped probabilities 1/2, actual TV zero afterward, and agreement of the two mapped laws. No stronger claim about other transformations is inferred.

The three root correspondence theorems identify actual coin weights, historical parity and product numerators, and original face rows/map. All original declarations remain unchanged. Closed exact arithmetic proofs and the accepted finite-law interface are used. No signed covariance, real convergence, general risk or coverage theorem is added.

## Exact named audit inventory

- FFBBP.FixedParityExamples.coinMasses
- FFBBP.FixedParityExamples.quarterCoinProbability
- FFBBP.FixedParityExamples.eighthCoinProbability
- FFBBP.FixedParityExamples.thirdCoinProbability
- FFBBP.FixedParityExamples.coinJointMasses
- FFBBP.FixedParityExamples.coinParityPProbability
- FFBBP.FixedParityExamples.coinParityQProbability
- FFBBP.FixedParityExamples.coinParityTVZero
- FFBBP.FixedParityExamples.coinParityAgreement
- FFBBP.FixedParityExamples.coinJointPProbability
- FFBBP.FixedParityExamples.coinJointQProbability
- FFBBP.FixedParityExamples.coinJointProductDifference
- FFBBP.FixedParityExamples.coinJointNonagreement
- FFBBP.FixedParityExamples.faceMasses
- FFBBP.FixedParityExamples.faceBeforeTVOne
- FFBBP.FixedParityExamples.faceBeforeNonagreement
- FFBBP.FixedParityExamples.faceParityProbabilities
- FFBBP.FixedParityExamples.faceAfterTVZero
- FFBBP.FixedParityExamples.faceParityAgreement
- FFBBP.FixedParityExamples.coinHistoricalWeights
- FFBBP.FixedParityExamples.coinHistoricalNumerators
- FFBBP.FixedParityExamples.faceHistoricalRows

Nineteen module theorem candidates and three representation-correspondence theorem candidates. The Lean module and correspondence fragment were previously prepared in the local candidate package; its two exact Fraction fixtures passed locally. The two fixture methods are integrated into the existing regression class with private helpers. Numerical tests are finite witnesses rather than proofs.

Require native compilation, 707 distinct exact named empty-axiom reports, 104 Python regression methods, exact preservation of the 685 prior report prefix, unchanged manifest/toolchain and accepted theorem statements, actual artifact hashes and CRC, tested/merged tree equality, retained failed evidence, main replay and scope reconciliation. No acceptance or claim-boundary changes yet. Other fixed examples, signed covariance, other statement reviews, structural and analytical work and independent review remain separate. Frozen RC1 unchanged.
