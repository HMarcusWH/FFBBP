# Batch 11C.2a — finite common-reference mathematical limitations and uniform-law witness

Baseline: accepted and replayed 11C.1 R1, main 64fd25e29827cebe56fe46d800a91489411aee6a. Scope: abstract finite rational probability and textbook counterexamples only. This is a source candidate submission, not acceptance. [11C.2 plan](BATCH11C2_PLAN.md).

## Representation and theorem boundary

D05 uses the accepted actual finite label laws with nonempty distinct support. A recursive finite averaging lemma constructs a represented label whose count is at most the actual mean; the normalized reference count sum is derived using the accepted complete-support theorem. The bound is expressed both as one <= error + 1/k + radius and as (k-1)/k <= error + radius, with the finite rational radius an explicit premise. The zero-radius specialization follows by exact ratio equality, not a limit. No analytical or infinite-family minimax claim is made.

D06 constructs the actual unit-weight finite law, derives its mass and complete occurrence coverage, per-label count one, outside count zero, and actual success/error probabilities. A constant-family composition identity follows from the accepted common-mass construction, and the uniform equality witness is obtained by law agreement. The singleton and zero-radius boundaries are explicit. This is a mathematical equality witness, not an applied inference or operational decision procedure.

## Obligation map

| Obligation | Candidate endpoints | Boundary |
| --- | --- | --- |
| D05 | sumOnConstant, minimumCountOnCons, finiteCountAtMostMean, uniformComplement, referenceSuccessAtMostMean, ruleReferenceSuccessAtMostMean, commonReferenceAdditiveBound, commonReferenceErrorBound, addZeroRightEq, commonReferenceZeroRadius | Actual normalized finite count averaging; witness tied to represented label; explicit nonnegative rational radius and zero-radius specialization. |
| D06 | unitAtomsMass, unitAtomsOccurrence, unitAtomsCover, unitAtomsOutsideZero, unitAtomsPresentCount, uniformLawMass, uniformLawCover, uniformLawSuccess, uniformLawError, uniformLawNormalization, constantCommonMassAgreement, constantChannelAgreement, uniformRuleAgreement, uniformRuleSuccess, uniformRuleError, uniformRuleZeroRadiusEquality, singletonUniformError | Actual normalized unit-weight law and exact equality example, including positive support, singleton, outside labels and arbitrary finite input laws. |
| D07 | Deferred to 11C.2b | Exact historical score-count common-denominator correspondence remains required. |
| D08 | Deferred to 11C.2b | Finite rational-grid illustrations remain required; no finite-to-analytical passage. |

## Exact named audit inventory

- FFBBP.CommonReferenceBounds.sumOnConstant
- FFBBP.CommonReferenceBounds.minimumCountOnCons
- FFBBP.CommonReferenceBounds.finiteCountAtMostMean
- FFBBP.CommonReferenceBounds.uniformComplement
- FFBBP.CommonReferenceBounds.referenceSuccessAtMostMean
- FFBBP.CommonReferenceBounds.ruleReferenceSuccessAtMostMean
- FFBBP.CommonReferenceBounds.commonReferenceAdditiveBound
- FFBBP.CommonReferenceBounds.commonReferenceErrorBound
- FFBBP.CommonReferenceBounds.addZeroRightEq
- FFBBP.CommonReferenceBounds.commonReferenceZeroRadius
- FFBBP.CommonReferenceBounds.unitAtomsMass
- FFBBP.CommonReferenceBounds.unitAtomsOccurrence
- FFBBP.CommonReferenceBounds.unitAtomsCover
- FFBBP.CommonReferenceBounds.unitAtomsOutsideZero
- FFBBP.CommonReferenceBounds.unitAtomsPresentCount
- FFBBP.CommonReferenceBounds.uniformLawMass
- FFBBP.CommonReferenceBounds.uniformLawCover
- FFBBP.CommonReferenceBounds.uniformLawSuccess
- FFBBP.CommonReferenceBounds.uniformLawError
- FFBBP.CommonReferenceBounds.uniformLawNormalization
- FFBBP.CommonReferenceBounds.constantCommonMassAgreement
- FFBBP.CommonReferenceBounds.constantChannelAgreement
- FFBBP.CommonReferenceBounds.uniformRuleAgreement
- FFBBP.CommonReferenceBounds.uniformRuleSuccess
- FFBBP.CommonReferenceBounds.uniformRuleError
- FFBBP.CommonReferenceBounds.uniformRuleZeroRadiusEquality
- FFBBP.CommonReferenceBounds.singletonUniformError

## Regression contract and disposition

Five additional exact Fraction methods cover actual reference count averaging, finite common-reference inequality on small abstract output-law families, unit-weight law normalization and complement, constant-law composition, invalid and singleton boundaries. These are finite numerical witnesses, not universal proofs. No application data or operational evaluation.

SUBMITTED — 27 new named candidate declarations in CommonReferenceBounds.lean, 586 required exact empty-axiom reports, 88 Python regression methods. All 559 prior audit entries and 83 prior methods preserved; accepted modules, toolchain, pinned manifest and frozen RC1 unchanged. Native build, all exact named empty-axiom reports, regression, actual archive SHA-256 and CRC, exact report and manifest identity, tested tree versus merge equality, retained failed evidence, main replay and scope reconciliation required. D07–D08 must pass a separate gate before planned 11C closure. Original forty-group historical denominator unchanged. Independent mathematical review, analytical extensions and release decisions remain separate.

## Observed acceptance and merge — 2026-12-01 UTC

**ACCEPTED AND MERGED on the initial attempt — D05–D06 within finite rational mathematical scope.** Candidate ca87c42ef6205fbc2b71ff68baa0d65776c32103, [CI run 46546225945](https://github.com/HMarcusWH/FFBBP/actions/runs/46546225945), Lean job 142297553649 and Python job 142297553228: 188 successful native build jobs, 586 distinct exact named axiom-free reports, zero nonempty reports, 88/88 Python methods including all five new tests. No compiler error or warning in the new module. Existing repository maintenance warnings remain separate. No repair cycle was required.

Both archives were downloaded and checked directly using Python hashlib and zipfile in the working container. Both ZIP CRC checks passed with the three expected members; provider digests matched, manifest bytes were identical, and the 559-line earlier ordered report was an exact byte-for-byte prefix of the 586-line new report. Root audit order and all workflow names matched hosted reports. The reconstructed permanent report matches the downloaded member by Git blob identity.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [PR 15437924416](https://github.com/HMarcusWH/FFBBP/actions/runs/46546225945/artifacts/15437924416) | 13192 | 49ed7697776f260d12a6f9f579d6fa1abddab3005f3596cb54f7e20fabae3993 |
| [11C.1 main 15437373916](https://github.com/HMarcusWH/FFBBP/actions/runs/46543910529/artifacts/15437373916) | 12711 | 664a73bd11268cdbbeaab594bce4c966e20841c62bcb5d90d9b979b40459fd12 |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| PR lean-smoke.log | 43221 | a30d4c8b4fc43b3411e4246f61a00bc12c4bb7bdc1946180951da9ab3b7290f0 | e6c65475d3aa96831cc3d5ab011505561eb8bffb |
| PR lean-build.log | 70360 | f49d82b6c0cf25a391d7039aa5439eba5f1a3dbbbce2afbf019e00fd5f70e130 | 6fa357b16f1138160a71a21da99b941caadb9f36 |
| Prior main lean-smoke.log | 41031 | 0f26b67c3520262f9f5bc9ba4e58e769fadb53fb9783a16c0621eb34a080103d | 664c1d9c6ed15e15a3f0dffcc0df70453308ed35 |

Permanent [586-line compiler report](evidence/BATCH11C2A_AXIOM_REPORT.txt). Tested PR checkout f0467b848257c083e10ca4d1aa01836b9da02d3d, candidate head and [PR #16](https://github.com/HMarcusWH/FFBBP/pull/16) merge 1fa4bed20d38fc929a05199297f9343ffc0c2b0e share tree a1ed3f9742911685a789253471a6279bad82a867. Source blobs: CommonReferenceBounds e0b24b3b08f0e63d146a5666f2a6e6df6aaf85b5, root e59e858bd10f4bef43719a2db12fec05818cdf95, workflow cf3d6b48f32b8e0dcbd9ec1bed5603a914ca7f9a, Python examples f306900b6da524b1aee233aa375564aecb114598. Only one new foundation module; previous modules, toolchain, manifest and frozen RC1 unchanged.

D05 establishes a represented-label finite averaging witness and actual-law common-reference lower bounds, including the zero-radius case; D06 establishes actual unit-weight finite law normalization, constant-law agreement and the mathematical equality witness, including singleton and outside-label boundaries. Totals: 545 extension declarations, 40 original scoped declarations, one smoke theorem, 586 reports and 88 tests. Original forty-group classification unchanged. Main replay [46547667554](https://github.com/HMarcusWH/FFBBP/actions/runs/46547667554) passed and is reconciled. D07–D08 are still required for 11C closure: [11C.2b detailed plan](BATCH11C2B_PLAN.md). No analytical limit, independent third-party checking, application-specific inference or release authorization established.

## Post-merge native replay — 2026-12-01 UTC

[Run 46547667554](https://github.com/HMarcusWH/FFBBP/actions/runs/46547667554) on merge 1fa4bed20d38fc929a05199297f9343ffc0c2b0e passed 188 Lean build jobs, all 586 distinct exact named empty-axiom reports, and 88/88 Python methods (jobs 142302586371 and 142302585975). [Main artifact 15439379446](https://github.com/HMarcusWH/FFBBP/actions/runs/46547667554/artifacts/15439379446) and PR artifact 15437924416 were downloaded and checked directly with Python hashlib and zipfile. Both ZIP CRC checks passed with the three expected members. Replay archive 13193 bytes, SHA-256 87040f1de4bb067cf5b4cb58b519bfdb6d6b1134333857581487dbd9012807ae; PR archive 13192 bytes, SHA-256 49ed7697776f260d12a6f9f579d6fa1abddab3005f3596cb54f7e20fabae3993. Both match provider digests. Both exact report members are byte-identical (43221 bytes, SHA-256 a30d4c8b4fc43b3411e4246f61a00bc12c4bb7bdc1946180951da9ab3b7290f0, Git blob e6c65475d3aa96831cc3d5ab011505561eb8bffb, 586 lines); both manifest members are byte-identical (3123 bytes, SHA-256 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a, Git blob d0d5afd6f802f8159255011089485e0806a64fc1). Replay build log 70361 bytes, SHA-256 d6c47b8afeccb4a0cea42a9f722c29600de4dcdc3dc82fd737a5ab0d10027f20, Git blob adfa346422412b273e1f02e56ed8260a1bf6c686. The exact ordered hosted report matches the permanent report. D05–D06 closed in finite rational scope. Next 11C.2b. Repeat hosted verification is not independent third-party checking.
