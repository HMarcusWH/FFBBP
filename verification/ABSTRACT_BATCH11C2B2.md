# Batch 11C.2b2 — textbook finite Bernoulli mathematical limitation candidates

Baseline: accepted and replayed 11C.2b1, main 4597362ce51ffff98e5820497afd3e42e4eb1762. Scope: abstract finite rational probability and textbook coin-law impossibility results only. This is a source candidate submission, not acceptance. [11C.2b2 plan](BATCH11C2B2_PLAN.md).

## Representation choices and theorem boundary

CoinGrid explicitly preserves positive center and separation and the original quarter restriction 2*delta <= center. The bias is delta/(2*center); the upper bound and equality at the admitted grid endpoint are proved. The three actual one-draw laws are the accepted gridPlus, gridMinus and gridFair, with their exact normalized mass and one-draw TV identities. Distinctness follows from positivity of the exact one-draw distances and the accepted zero-TV agreement characterization, not an asserted identification or recovery algorithm.

The actual independent finite word laws reuse iidWordLaw at arbitrary natural length. Their mass identities and finite upper bounds use the accepted finite word theorem; no full-word/count-law identification or limiting equality is assumed. The reference radius is the finite natural multiple of the one-draw fair-reference distance, and the opposite radius is the corresponding two-law upper bound. These are upper bounds, possibly uninformative if larger than one.

The binary and three-label spaces are complete distinct finite lists. Their family functions use the accepted finite coin laws; the neutral label is the actual fair reference. The binary sum-of-errors statement invokes binaryRuleErrorBound. The two common-reference existence bounds invoke commonReferenceErrorBound. Both historical specializations use tableFromRule, tableFromRulePerturbation and the accepted original count-theorem correspondence, preserving the original positive center/separation and grid restriction in the three-label theorem. Actual empty-word agreement, zero-radius lower bounds and uniform-law equality examples are separate. No operational inference, optimization, applied decision procedure or real-data evaluation. No real convergence, pointwise consistency or infinite-family minimax result is claimed.

## Obligation map

| Obligation | Candidate endpoints | Boundary |
| --- | --- | --- |
| E06 | gridDeltaLe, gridBiasPositive, gridBiasUpper, gridBiasEndpoint, plusMass, minusMass, fairMass, plusMinusDistance, plusFairDistance, minusFairDistance, positiveRatioNotZero, nonzeroDistanceNotAgree, gridLawsDistinct | Explicit rational-grid contract, normalized actual one-draw laws, positive exact separation and admitted endpoint. |
| E07 | plusWordMass, minusWordMass, fairWordMass, plusMinusWordBound, plusFairWordBound, minusFairWordBound, ratioNonnegative, fairWordRadiusBound | Actual finite full-word law mass and finite TV upper bounds. |
| E08 | threeKeysDistinct, binaryUniformErrorValue, threeUniformErrorValue, neutralWordIdentity, binaryFamilyRadius, threeFamilyRadius, binaryErrorSumBound, binaryReferenceBound, threeReferenceBound, binaryHistoricalBound, threeHistoricalBound | Complete distinct labels, actual fair reference, mathematical lower bounds, direct historical theorem specializations. |
| E09 | zeroWordAgree, zeroWordRadius, zeroOppositeRadius, binaryZeroBound, threeZeroBound, uniformBinaryError, uniformThreeError, uniformBinaryZeroEquality, uniformThreeZeroEquality | Actual empty-word agreement, zero-radius mathematical limitation, exact uniform-law equality witnesses. Grid endpoint covered in E06. |

## Exact named audit inventory

- FFBBP.FiniteDecisionExamples.gridDeltaLe
- FFBBP.FiniteDecisionExamples.gridBiasPositive
- FFBBP.FiniteDecisionExamples.gridBiasUpper
- FFBBP.FiniteDecisionExamples.gridBiasEndpoint
- FFBBP.FiniteDecisionExamples.plusMass
- FFBBP.FiniteDecisionExamples.minusMass
- FFBBP.FiniteDecisionExamples.fairMass
- FFBBP.FiniteDecisionExamples.plusMinusDistance
- FFBBP.FiniteDecisionExamples.plusFairDistance
- FFBBP.FiniteDecisionExamples.minusFairDistance
- FFBBP.FiniteDecisionExamples.positiveRatioNotZero
- FFBBP.FiniteDecisionExamples.nonzeroDistanceNotAgree
- FFBBP.FiniteDecisionExamples.gridLawsDistinct
- FFBBP.FiniteDecisionExamples.plusWordMass
- FFBBP.FiniteDecisionExamples.minusWordMass
- FFBBP.FiniteDecisionExamples.fairWordMass
- FFBBP.FiniteDecisionExamples.plusMinusWordBound
- FFBBP.FiniteDecisionExamples.plusFairWordBound
- FFBBP.FiniteDecisionExamples.minusFairWordBound
- FFBBP.FiniteDecisionExamples.ratioNonnegative
- FFBBP.FiniteDecisionExamples.fairWordRadiusBound
- FFBBP.FiniteDecisionExamples.threeKeysDistinct
- FFBBP.FiniteDecisionExamples.binaryUniformErrorValue
- FFBBP.FiniteDecisionExamples.threeUniformErrorValue
- FFBBP.FiniteDecisionExamples.neutralWordIdentity
- FFBBP.FiniteDecisionExamples.binaryFamilyRadius
- FFBBP.FiniteDecisionExamples.threeFamilyRadius
- FFBBP.FiniteDecisionExamples.binaryErrorSumBound
- FFBBP.FiniteDecisionExamples.binaryReferenceBound
- FFBBP.FiniteDecisionExamples.threeReferenceBound
- FFBBP.FiniteDecisionExamples.binaryHistoricalBound
- FFBBP.FiniteDecisionExamples.threeHistoricalBound
- FFBBP.FiniteDecisionExamples.zeroWordAgree
- FFBBP.FiniteDecisionExamples.zeroWordRadius
- FFBBP.FiniteDecisionExamples.zeroOppositeRadius
- FFBBP.FiniteDecisionExamples.binaryZeroBound
- FFBBP.FiniteDecisionExamples.threeZeroBound
- FFBBP.FiniteDecisionExamples.uniformBinaryError
- FFBBP.FiniteDecisionExamples.uniformThreeError
- FFBBP.FiniteDecisionExamples.uniformBinaryZeroEquality
- FFBBP.FiniteDecisionExamples.uniformThreeZeroEquality

## Regression contract and disposition

Six new exact Fraction methods cover rational-grid contracts and invalid fixtures, actual finite word mass and variation, binary and three-label historical bound correspondence on fixed textbook toy rows, empty-word boundary and actual uniform-law equality. These are numerical witnesses, not universal proofs. No application data or optimization.

SUBMITTED — 41 new named candidate declarations in FiniteDecisionExamples.lean, 667 required exact empty-axiom reports, 100 Python regression methods. All 626 prior ordered audit entries and 94 methods preserved; accepted foundation modules, manifest, toolchain and frozen RC1 unchanged. Native build, strict exact named audit, regression, actual archive SHA-256 and CRC, exact report and manifest identity, tested tree versus merge equality, retained failed evidence, main replay and scope reconciliation required. D08 remains a candidate until all gates pass; only then may planned finite 11C scope close. Original forty-group baseline unchanged. Analytical limits, independent mathematical review and release authorization remain separate.
