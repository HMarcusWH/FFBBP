# Batch 11C.2b1 — historical finite score-count correspondence candidates

Baseline: accepted and replayed 11C.2a, main 9da365516ed4c5c00ae0ccf58c41a6e405a9d297. Scope: abstract finite rational probability and textbook mathematical limitations only. This is a source candidate submission, not acceptance. [11C.2b plan](BATCH11C2B_PLAN.md).

## Representation choices and theorem boundary

One positive product denominator is formed from the actual reference law mass, the positive masses of the represented alternative laws and the radius denominator. The factor identities explicitly reuse the accepted constructive finite product pattern (channelScale and rowCoeff), without division. Counts are scaled by the proved factors, and all exact rational relations use RatioEq/RatioLE. The positional numerical pair list retains repeated values and is linked existentially to its represented labels, not inverted as a unique map.

ScoreTable contains actual positive finite laws and complete label covers. The reference score sum follows from the accepted actual-law count normalization, which also underlies ruleLabelCountNormalization. The alternative count unit bound comes from actual event mass. The perturbation premise is transferred from the accepted probability inequality; tableFromRule constructs actual finite output laws and tableFromRulePerturbation discharges that premise using the accepted finite event inequality and explicit finite TV radius. The historical arbitrary-k theorem is invoked on the nonempty constructed row list, its witness transported back through the positional correspondence, and its count error inequality converted to the finite rational additive error inequality using exact complement scaling. The original binary and three-label count theorems are also invoked with actual derived premises, with the original positive center/separation and grid restriction retained for the latter. No historical theorem body changed.

D08 remains separate; no rational-grid example endpoints or analytical limiting result is claimed. This work proves mathematical limitations, not an applied inference method, optimization procedure, operational decision system or deployment.

## Obligation map

| Obligation | Candidate endpoints | Boundary |
| --- | --- | --- |
| E01 | ScoreCountArithmetic.commonDenominatorPositive, referenceFactorPositive, familyFactorPositive, radiusFactorPositive, referenceFactorIdentity, familyFactorIdentity, radiusFactorIdentity; ScoreCountCorrespondence.tableDenPositive | Positive denominator and explicit factors for represented indices. |
| E02 | ScoreCountArithmetic.commonDenominatorRatio, sameDenominatorLE, sameDenominatorAddLE; ScoreCountCorrespondence.referenceCountRatio, alternativeCountRatio, radiusCountRatio, referenceCountSum, alternativeCountBound, referenceCountBound, perturbationCount, tableRowsNormalization, tableRowsPremises, tableFromRulePerturbation | Exact actual-law normalization and count perturbation premises. |
| E03 | ScoreCountArithmetic.scoreRowsLength, scoreRowsSum, scoreRowsOccurrence; ScoreCountCorrespondence.tableRowsLength | Positional list, no deduplication of equal numerical pairs, occurrence in both directions. |
| E04 | ScoreCountArithmetic.scaledComplement, historicalErrorBoundRatio; ScoreCountCorrespondence.historicalRowsBound, tableHistoricalWitness, tableErrorAgreement, tableErrorTransport, tableHistoricalErrorBound, tableErrorAtLength, ruleHistoricalErrorBound | Invoke historical arbitrary-k theorem and transport the represented-label witness to the actual finite error bound. |
| E05 | ScoreCountCorrespondence.binaryReferenceSum, threeReferenceSum, binaryHistoricalCountBound, threeHistoricalCountBound, binaryHistoricalErrorBound, threeHistoricalErrorBound | Direct original count-theorem invocations, exact premises and probability-form transport. |
| E06–E09 | Deferred to required 11C.2b2 | Textbook finite rational-grid example endpoints remain open. |

## Exact named audit inventory

- FFBBP.ScoreCountArithmetic.commonDenominatorPositive
- FFBBP.ScoreCountArithmetic.referenceFactorPositive
- FFBBP.ScoreCountArithmetic.familyFactorPositive
- FFBBP.ScoreCountArithmetic.radiusFactorPositive
- FFBBP.ScoreCountArithmetic.referenceFactorIdentity
- FFBBP.ScoreCountArithmetic.familyFactorIdentity
- FFBBP.ScoreCountArithmetic.radiusFactorIdentity
- FFBBP.ScoreCountArithmetic.commonDenominatorRatio
- FFBBP.ScoreCountArithmetic.sameDenominatorLE
- FFBBP.ScoreCountArithmetic.sameDenominatorAddLE
- FFBBP.ScoreCountArithmetic.scoreRowsLength
- FFBBP.ScoreCountArithmetic.scoreRowsSum
- FFBBP.ScoreCountArithmetic.scoreRowsOccurrence
- FFBBP.ScoreCountArithmetic.scaledComplement
- FFBBP.ScoreCountArithmetic.historicalErrorBoundRatio
- FFBBP.ScoreCountCorrespondence.tableDenPositive
- FFBBP.ScoreCountCorrespondence.referenceCountRatio
- FFBBP.ScoreCountCorrespondence.alternativeCountRatio
- FFBBP.ScoreCountCorrespondence.radiusCountRatio
- FFBBP.ScoreCountCorrespondence.referenceCountSum
- FFBBP.ScoreCountCorrespondence.alternativeCountBound
- FFBBP.ScoreCountCorrespondence.referenceCountBound
- FFBBP.ScoreCountCorrespondence.perturbationCount
- FFBBP.ScoreCountCorrespondence.tableRowsLength
- FFBBP.ScoreCountCorrespondence.tableRowsNormalization
- FFBBP.ScoreCountCorrespondence.tableRowsPremises
- FFBBP.ScoreCountCorrespondence.historicalRowsBound
- FFBBP.ScoreCountCorrespondence.tableHistoricalWitness
- FFBBP.ScoreCountCorrespondence.tableErrorAgreement
- FFBBP.ScoreCountCorrespondence.tableErrorTransport
- FFBBP.ScoreCountCorrespondence.tableHistoricalErrorBound
- FFBBP.ScoreCountCorrespondence.binaryReferenceSum
- FFBBP.ScoreCountCorrespondence.threeReferenceSum
- FFBBP.ScoreCountCorrespondence.binaryHistoricalCountBound
- FFBBP.ScoreCountCorrespondence.threeHistoricalCountBound
- FFBBP.ScoreCountCorrespondence.tableErrorAtLength
- FFBBP.ScoreCountCorrespondence.binaryHistoricalErrorBound
- FFBBP.ScoreCountCorrespondence.threeHistoricalErrorBound
- FFBBP.ScoreCountCorrespondence.tableFromRulePerturbation
- FFBBP.ScoreCountCorrespondence.ruleHistoricalErrorBound

## Regression contract and disposition

Six new exact Fraction methods cover positive common denominator factors, actual count normalization and complement, exact perturbation cross multiplication, positional repeated pairs, the historical count/rational inequality equivalence and finite existence witnesses for singleton, binary and three-label abstract laws. These are numerical witnesses, not universal proofs. No application data or operational evaluation.

SUBMITTED — 40 new named candidate declarations (15 arithmetic, 25 correspondence), 626 required exact empty-axiom reports, 94 Python regression methods. All 586 prior ordered audit entries and 88 methods preserved; accepted foundation modules, manifest, toolchain and frozen RC1 unchanged. Native build, strict exact named audit, regression, actual archive SHA-256 and CRC, exact report and manifest identity, tested tree versus merge equality, retained failed evidence, main replay and scope reconciliation required. D08 must pass a separate gate before planned finite 11C closure. Original forty-group baseline unchanged. Analytical limits, independent mathematical review and release authorization remain separate.
