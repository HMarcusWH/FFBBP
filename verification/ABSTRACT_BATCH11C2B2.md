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

## Observed acceptance and merge — 2026-12-01 UTC

**ACCEPTED AND MERGED on the initial attempt — D08 / E06–E09 within abstract finite rational probability scope.** Candidate 25f52806a7e04b50b49acff9ab1cbaf22d0b4b04, [CI run 46590394663](https://github.com/HMarcusWH/FFBBP/actions/runs/46590394663), Lean job 142446531967 and Python job 142446532271: 191 successful native build jobs, 667 distinct exact named axiom-free reports, zero nonempty reports, 100/100 Python methods (1.633 seconds). No compiler error or warning in the new module. No repair cycle required. Existing repository maintenance warnings remain separate.

Both evidence archives were downloaded and inspected directly using Python hashlib and zipfile in the working container. Both ZIP CRC checks passed with the three expected members; provider digests matched, manifest bytes were identical, and the 626-line earlier report was an exact byte-for-byte prefix of the 667-line new report. Root audit order and all workflow names matched hosted reports. The reconstructed permanent report matches the downloaded member by Git blob identity.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [PR 15458474253](https://github.com/HMarcusWH/FFBBP/actions/runs/46590394663/artifacts/15458474253) | 14615 | 5c894080014726b69cdf6f9aa01a8653ce3ec34a4528638941055d83fce76643 |
| [11C.2b1 main 15458235177](https://github.com/HMarcusWH/FFBBP/actions/runs/46587121494/artifacts/15458235177) | 13941 | 382d192de5a043d2ed31901f77f93287fe94b407639a66ca358ff170e5a6cb72 |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| PR lean-smoke.log | 49756 | bd77ec4c6829fa84f99796850c4589a705bd3db09ebc19f6c7435b7024c6fda8 | 1099e5fd8b97477317af8d31e7a5678de5ee3a35 |
| PR lean-build.log | 79143 | 7bb76bfa7acce378c0242020051e02ae040c017feba2e9d34736c238f49d8682 | 5f47a5ae131d530655761c8bcf548fcece582d1d |
| Prior main lean-smoke.log | 46526 | d071606c145aae6bc0a800e857ce06dc0fa56588ebee890ccae681a6f2c017fc | 561181112fc42ab2d0d121b249e771f47202f780 |

Permanent [667-line compiler report](evidence/BATCH11C2B2_AXIOM_REPORT.txt). Tested PR checkout 035f99b0dd596d224d3a7698386d78e6e65d7c2b, candidate head and [PR #18](https://github.com/HMarcusWH/FFBBP/pull/18) merge de96220c8ed5ff88e42d5de9c321011fdb9c6728 share tree d356d0d7a8988627f76909aeebeecabf1efdad73. Source blobs: FiniteDecisionExamples 6f053ad933384f10ba8cf554ef59421cb2242790, root 697408b90d49367e166d0d3b78938d32e8215c68, workflow 14393661b65ceda92f9d145d57a326f8cfdc77b3, Python examples 9cdec20da7d30b73e7913d1a4dec8d49d518a260. Only one new foundation module; previous modules, toolchain, manifest and frozen RC1 unchanged.

D08 verifies the original positive rational-grid contract, exact one-draw masses/distances and distinctness, actual independent finite word-law masses and finite TV upper bounds, textbook binary and three-label lower-bound instances with historical count-theorem correspondence, and empty-word and uniform-law equality boundaries. All eight D01–D08 and all E01–E09 obligation groups passed their native proof gates. Totals: 626 extension declarations, 40 original scoped declarations, one smoke theorem, 667 reports and 100 tests. Original forty-group classification unchanged. Main replay [46592230622](https://github.com/HMarcusWH/FFBBP/actions/runs/46592230622) passed and is reconciled. The planned finite Batch 11C scope is closed. No real convergence, infinite-family minimax result, independent third-party checking, application-specific inference or release authorization established. Next [11D statement audit](BATCH11D_PLAN.md).

## Post-merge native replay — 2026-12-01 UTC

[Run 46592230622](https://github.com/HMarcusWH/FFBBP/actions/runs/46592230622) on merge de96220c8ed5ff88e42d5de9c321011fdb9c6728 passed 191 native build jobs, all 667 distinct exact named empty-axiom reports in root order, and 100/100 Python methods (0.871 seconds). Jobs 142452630771 and 142452630455. [Main artifact 15460546352](https://github.com/HMarcusWH/FFBBP/actions/runs/46592230622/artifacts/15460546352) and [PR artifact 15458474253](https://github.com/HMarcusWH/FFBBP/actions/runs/46590394663/artifacts/15458474253) downloaded in this review and inspected directly using Python hashlib and zipfile. Both ZIP CRC checks passed with the three expected members; provider digests matched. Main archive 14624 bytes, SHA-256 fe01b9e7fa35563066c60c81ffa7ed0fc5673e9656df173a7c4f756000cdcbdb; PR archive 14615 bytes, SHA-256 5c894080014726b69cdf6f9aa01a8653ce3ec34a4528638941055d83fce76643. The exact report members are byte-identical (49756 bytes, 667 lines, SHA-256 bd77ec4c6829fa84f99796850c4589a705bd3db09ebc19f6c7435b7024c6fda8, Git blob 1099e5fd8b97477317af8d31e7a5678de5ee3a35) and the manifest members are byte-identical (3123 bytes, SHA-256 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a, Git blob d0d5afd6f802f8159255011089485e0806a64fc1). Main build log 79143 bytes, SHA-256 9522801eb7530016cbb52ce255d4e4e29e1b66212372a04f8766ad7a9f6c604a, Git blob 941cbe41553871e038384c99967e65d56ee8b888. Hosted ordered report exactly matches the permanent report. D08 and the planned finite rational Batch 11C scope are closed. Repeat hosted compilation is not an independent third-party mathematical review. Next [11D.1 fixed-example audit](BATCH11D_FIXED_EXAMPLE_AUDIT.md).
