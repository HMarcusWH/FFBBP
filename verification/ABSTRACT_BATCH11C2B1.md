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

## Observed acceptance and merge — 2026-12-01 UTC

**ACCEPTED AND MERGED on the initial attempt — D07 / E01–E05, within abstract finite rational probability scope.** Candidate 60df0ceee3ac6d9f0bfadcd4b2a25465de8b565a, [CI run 46549577134](https://github.com/HMarcusWH/FFBBP/actions/runs/46549577134), Lean job 142309124251 and Python job 142309123877: 190 successful native build jobs, 626 distinct exact named axiom-free reports, zero nonempty reports, 94/94 Python methods including all six new methods. No compiler error or warning in either new module. No repair cycle required. Existing repository maintenance warnings remain separate.

Both evidence archives were downloaded and checked directly using Python hashlib and zipfile in the working container. Both ZIP CRC checks passed with the three expected members; provider digests matched, manifest bytes were identical, and the 586-line earlier ordered report was an exact byte-for-byte prefix of the 626-line new report. Root audit order and all workflow names matched hosted reports. The reconstructed permanent report matches the downloaded member by Git blob identity.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [PR 15439489325](https://github.com/HMarcusWH/FFBBP/actions/runs/46549577134/artifacts/15439489325) | 13922 | 93325ae5d88eb47c37346c22587db823b2b933f7b10ef651bd19175490649970 |
| [11C.2a main 15439379446](https://github.com/HMarcusWH/FFBBP/actions/runs/46547667554/artifacts/15439379446) | 13193 | 87040f1de4bb067cf5b4cb58b519bfdb6d6b1134333857581487dbd9012807ae |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| PR lean-smoke.log | 46526 | d071606c145aae6bc0a800e857ce06dc0fa56588ebee890ccae681a6f2c017fc | 561181112fc42ab2d0d121b249e771f47202f780 |
| PR lean-build.log | 74804 | d9d217b8b8993afd46b3960638f1cd69e3eaafac2ef241312fe588571bef6606 | 35332a171084a556262c77127508f7b7b91336f4 |
| Prior main lean-smoke.log | 43221 | a30d4c8b4fc43b3411e4246f61a00bc12c4bb7bdc1946180951da9ab3b7290f0 | e6c65475d3aa96831cc3d5ab011505561eb8bffb |

Permanent [626-line compiler report](evidence/BATCH11C2B1_AXIOM_REPORT.txt). Tested PR checkout 5313642a6edb49f9b1556252ca24f7b25a33aca8, candidate head and [PR #17](https://github.com/HMarcusWH/FFBBP/pull/17) merge b01d12bc44f48adc88255823e0a19f8e90b7b691 share tree 1355a0897cbd67c558d7bf3aa8b3b55616f6741b. Source blobs: ScoreCountArithmetic 2939d4dcd50e169bbd3470977c028da1d9c98d7e, ScoreCountCorrespondence 37c7320489ef98d7d031fd143954f1c2444d8bfa, root b81049e197bae138192649d3f40c4f95034ea41e, workflow bb5a0eb246fa8cdad5774ee5beb675962414797d, Python examples 69634e5b0d80c3202dfaa3c3b524f67d36df9472. Only two new foundation modules; previous modules, toolchain, manifest and frozen RC1 unchanged.

D07 verifies the positive common-denominator construction, count normalization, positional occurrence correspondence, and direct invocation and rational-form transport of the historical arbitrary-k, binary and three-label count theorems. Reference normalization uses labelCountNormalization, the actual-law theorem underlying ruleLabelCountNormalization, and tableFromRule supplies actual normalized output laws with coverage. Repeated numerical pairs are retained, and the witness transport is existential rather than an asserted unique inversion of a score pair. The original historical statements are unchanged. Totals: 585 extension declarations, 40 original scoped declarations, one smoke theorem, 626 reports and 94 tests. Original forty-group classification unchanged. Main replay [46587121494](https://github.com/HMarcusWH/FFBBP/actions/runs/46587121494) passed and is reconciled. D08 is still required for 11C closure: [11C.2b2 detailed plan](BATCH11C2B2_PLAN.md). No analytic limit, independent third-party checking, application-specific inference or release authorization established.

## Post-merge native replay — 2026-12-01 UTC

[Run 46587121494](https://github.com/HMarcusWH/FFBBP/actions/runs/46587121494) on merge b01d12bc44f48adc88255823e0a19f8e90b7b691 passed 190 Lean build jobs, all 626 distinct exact named empty-axiom reports, and 94/94 Python methods (jobs 142435614338 and 142435613840). [Main artifact 15458235177](https://github.com/HMarcusWH/FFBBP/actions/runs/46587121494/artifacts/15458235177) and PR artifact 15439489325 were downloaded and checked directly with Python hashlib and zipfile. Both ZIP CRC checks passed with the three expected members. Replay archive 13941 bytes, SHA-256 382d192de5a043d2ed31901f77f93287fe94b407639a66ca358ff170e5a6cb72; PR archive 13922 bytes, SHA-256 93325ae5d88eb47c37346c22587db823b2b933f7b10ef651bd19175490649970. Both match provider digests. Both exact report members are byte-identical (46526 bytes, SHA-256 d071606c145aae6bc0a800e857ce06dc0fa56588ebee890ccae681a6f2c017fc, Git blob 561181112fc42ab2d0d121b249e771f47202f780, 626 lines); both manifest members are byte-identical (3123 bytes, SHA-256 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a, Git blob d0d5afd6f802f8159255011089485e0806a64fc1). Replay build log 74812 bytes, SHA-256 0357604a69d5d92d7f390db2177d94c5831f966dfc49d18b08953925854fea97, Git blob eff62dbcd1b8a7ac695d4413764a65e1fc7afabd. The exact ordered hosted report matches the permanent report. D07 / E01–E05 closed in finite rational scope. Next 11C.2b2 / D08. Repeat hosted verification is not independent third-party checking.
