# Batch 11D.1 — normalized fixed probability examples

Baseline: accepted and replayed 11C, main 5d4cbcc2df1141de12528290b0d7c2a7a7dbdde8. Scope: elementary fixed mathematical examples only, not an applied inference method. [First statement audit](BATCH11D_FIXED_EXAMPLE_AUDIT.md). Source candidates, not accepted proofs.

## Statement and representation contract

M05.01: preserve the historical mass vectors [0,2,0] and [1,0,1] on [0,1,2] as actual Law Nat values, including zero-weight rows and positive mass. Verify both masses, the point-law agreement for the first law, the two normalized expectations equal to one, their equality, exact total variation one, and nonagreement of the actual laws.

M08.01: preserve the exact six die faces and events A={2,4,6}, B={4,5,6}, with unit weights. Verify normalized marginal, intersection, union and uncovered probabilities (1/2,1/2,1/3,2/3,1/3), marginal sum one, and positive intersection and uncovered event counts. The example is not a general statement about all event families.

The two new root correspondence theorems identify the original AbstractExamples count vectors and face/event lists with the concrete law rows and Boolean event definitions. Original declarations remain unchanged. Closed exact arithmetic proofs and the accepted finite-law interface are used; no signed covariance, real convergence, general risk or coverage theorem is added.

## Candidate inventory

- FFBBP.FixedProbabilityExamples.meanLawMasses
- FFBBP.FixedProbabilityExamples.meanPointAgreement
- FFBBP.FixedProbabilityExamples.meanPExpectation
- FFBBP.FixedProbabilityExamples.meanQExpectation
- FFBBP.FixedProbabilityExamples.equalMeanValues
- FFBBP.FixedProbabilityExamples.equalMeanTVOne
- FFBBP.FixedProbabilityExamples.equalMeanLawsDistinct
- FFBBP.FixedProbabilityExamples.dieMass
- FFBBP.FixedProbabilityExamples.dieAProbability
- FFBBP.FixedProbabilityExamples.dieBProbability
- FFBBP.FixedProbabilityExamples.dieIntersectionProbability
- FFBBP.FixedProbabilityExamples.dieUnionProbability
- FFBBP.FixedProbabilityExamples.dieUncoveredProbability
- FFBBP.FixedProbabilityExamples.dieMarginalSum
- FFBBP.FixedProbabilityExamples.dieOverlapPositive
- FFBBP.FixedProbabilityExamples.dieUncoveredPositive
- FFBBP.FixedProbabilityExamples.meanHistoricalCounts
- FFBBP.FixedProbabilityExamples.dieHistoricalFacesAndEvents

Sixteen module theorems and two representation-correspondence theorems. Two new exact Fraction methods independently check the actual fixed weighted rows, event probabilities, point agreement, means and total variation. Numerical tests are finite witnesses rather than proofs.

Require native compilation, 685 distinct exact named empty-axiom reports, 102 Python regression methods, exact preservation of the 667 prior report prefix, unchanged manifest/toolchain and accepted theorem statements, actual artifact hashes and CRC, tested/merged tree equality, retained failed evidence, main replay and scope reconciliation. No acceptance or claim-boundary changes yet. Remaining fixed examples, signed covariance, other statement reviews, structural and analytical work and independent review remain separate. Frozen RC1 unchanged.
