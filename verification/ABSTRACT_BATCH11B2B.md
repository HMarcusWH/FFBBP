# Batch 11B.2b — legacy count-channel normalized correspondence candidates

Baseline: accepted and replayed 11B.2a, main b2422239f397b6f9604fe909445ed9d29a988ab8. Scope: abstract finite rational probability on natural labels and small toy examples. This is a source candidate submission, not acceptance. [B12 plan](BATCH11B2B_PLAN.md).

## Representation choices

The indexed atom list retains zero-weight rows and uses consecutive natural labels starting at an arbitrary index. Both pair projections use the same positions, never matching by weight. Indexed lookup returns zero outside the represented interval. The paired normalized law requires actual equal positive mass M on each side; half-L1 normalization is derived via common-count scaling and the accepted TV support and rational-equality interfaces.

The legacy kernel is constructed by recursive indexed row-weight lookup. Its total-function default outside the represented rows is a positive point row of mass d, and a separate occurrence theorem proves that every represented input label selects an actual row. The same row kernel is used for both laws. A constructive column maximum, with its least-upper-bound characterization, is used to prove the exact ragged output length. The arbitrary-event identity handles right padding explicitly. Output masses M*d are derived before forming normalized output laws; actual legacy outputs agree with the accepted common-mass and canonical channel constructors. The final candidate directly invokes the original m14_finiteTVContraction count inequality and transfers it through proved normalized half-L1 identities, rather than relying solely on the generic channel contraction.

## Obligation map

| Obligation | Candidate endpoints | Boundary |
| --- | --- | --- |
| C01 | IndexedCountLaws.indexedAtomsMass, indexKeysLength, indexKeysLower, indexKeysUpper, indexKeysContains, indexKeysDistinct, indexedAtomsOccurs, indexedAtomsCover, indexedOutsideZero, indexedAtomCount, indexedAtomHead, indexedAtomTail, pairWeightsLength, pairAtomsMass, pairAtomsCover | Actual indexed rows, complete distinct support and exact indexed counts. |
| C02 | CountChannelBridge.inputPairsLength, inputPairL1, rowLawMass, rowAtExists, rowWeightsAtMass, rowWeightsAtOccurrence, indexedKernelMass, indexedKernelOccurrence, indexedInputRowExists | Actual equal-positive-mass input construction and represented row correspondence. |
| C03 | IndexedCountLaws.indexedWeightedShift; CountChannelBridge.pairWeightAdd, pairWeightMul, selectedPlus, scaleRowAtoms, scaleRowEvent, addRowsEvent, channelOutputWeightedEvent, channelOutputEvent, channelOutputAtomCount | Arbitrary event identities for both projections, actual recursive mixture and ragged right-padding. |
| C04 | CountChannelBridge.columnMaxLeft, columnMaxRight, columnMaxLeast, scaleRowLength, addRowsLength, maxRowLengthBound, maxRowLengthLeast, channelOutputLength, channelOutputCover, channelOutputMass, legacyOutputMass, legacyOutputAgreement, legacyCanonicalAgreement | Exact maximum column length, complete indexed cover, positive output normalization and actual law agreement. |
| C05 | IndexedCountLaws.indexedPairL1, pairLawMass, commonCountIndexedScale, indexedPairVariation; CountChannelBridge.legacyInputVariation, legacyOutputVariation | Exact equal-total normalized half-L1 for actual input and output paired laws. |
| C06 | CountChannelBridge.legacyCountContraction, legacyCanonicalContraction | Direct transfer of old count inequality to the actual normalized laws. |
| C07 | Six new exact Fraction regression methods | Numerical witnesses only; include invalid input/row totals and a separate optional cross-scale numerical fixture. |

The equal-total assumption is explicit and is not inferred from row normalization. The optional unequal-input-denominator generalization is not asserted as a Lean theorem in this PR. No general real-valued or measure-theoretic result, operational implementation, or scientific qualification is claimed.

## Exact named audit inventory

- FFBBP.IndexedCountLaws.indexedAtomsMass
- FFBBP.IndexedCountLaws.indexKeysLength
- FFBBP.IndexedCountLaws.indexKeysLower
- FFBBP.IndexedCountLaws.indexKeysUpper
- FFBBP.IndexedCountLaws.indexKeysContains
- FFBBP.IndexedCountLaws.indexKeysDistinct
- FFBBP.IndexedCountLaws.indexedAtomsOccurs
- FFBBP.IndexedCountLaws.indexedAtomsCover
- FFBBP.IndexedCountLaws.indexedOutsideZero
- FFBBP.IndexedCountLaws.indexedAtomCount
- FFBBP.IndexedCountLaws.indexedAtomHead
- FFBBP.IndexedCountLaws.indexedAtomTail
- FFBBP.IndexedCountLaws.indexedWeightedShift
- FFBBP.IndexedCountLaws.pairWeightsLength
- FFBBP.IndexedCountLaws.pairAtomsMass
- FFBBP.IndexedCountLaws.pairAtomsCover
- FFBBP.IndexedCountLaws.indexedPairL1
- FFBBP.IndexedCountLaws.pairLawMass
- FFBBP.IndexedCountLaws.commonCountIndexedScale
- FFBBP.IndexedCountLaws.indexedPairVariation
- FFBBP.CountChannelBridge.inputPairsLength
- FFBBP.CountChannelBridge.inputPairL1
- FFBBP.CountChannelBridge.rowLawMass
- FFBBP.CountChannelBridge.rowAtExists
- FFBBP.CountChannelBridge.rowWeightsAtMass
- FFBBP.CountChannelBridge.rowWeightsAtOccurrence
- FFBBP.CountChannelBridge.indexedKernelMass
- FFBBP.CountChannelBridge.indexedKernelOccurrence
- FFBBP.CountChannelBridge.indexedInputRowExists
- FFBBP.CountChannelBridge.pairWeightAdd
- FFBBP.CountChannelBridge.pairWeightMul
- FFBBP.CountChannelBridge.selectedPlus
- FFBBP.CountChannelBridge.scaleRowAtoms
- FFBBP.CountChannelBridge.scaleRowEvent
- FFBBP.CountChannelBridge.addRowsEvent
- FFBBP.CountChannelBridge.columnMaxLeft
- FFBBP.CountChannelBridge.columnMaxRight
- FFBBP.CountChannelBridge.columnMaxLeast
- FFBBP.CountChannelBridge.scaleRowLength
- FFBBP.CountChannelBridge.addRowsLength
- FFBBP.CountChannelBridge.maxRowLengthBound
- FFBBP.CountChannelBridge.maxRowLengthLeast
- FFBBP.CountChannelBridge.channelOutputLength
- FFBBP.CountChannelBridge.channelOutputCover
- FFBBP.CountChannelBridge.channelOutputWeightedEvent
- FFBBP.CountChannelBridge.channelOutputEvent
- FFBBP.CountChannelBridge.channelOutputAtomCount
- FFBBP.CountChannelBridge.channelOutputMass
- FFBBP.CountChannelBridge.legacyOutputMass
- FFBBP.CountChannelBridge.legacyOutputAgreement
- FFBBP.CountChannelBridge.legacyCanonicalAgreement
- FFBBP.CountChannelBridge.legacyInputVariation
- FFBBP.CountChannelBridge.legacyOutputVariation
- FFBBP.CountChannelBridge.legacyCountContraction
- FFBBP.CountChannelBridge.legacyCanonicalContraction

## Disposition

SUBMITTED — 55 new named candidate declarations (20 indexed representation, 35 legacy bridge), 521 required exact empty-axiom reports, 77 Python regression methods. All 466 prior audit entries and 71 methods are preserved, accepted foundation modules, lockfile, toolchain and frozen RC1 unchanged. Require successful native build, all exact named empty-axiom reports, regression, archive SHA-256 and CRC, exact report and manifest identity, tested tree versus merge equality, retained failed evidence, main replay and scope reconciliation before B12 and the planned Batch 11B finite bridge are accepted. Independent mathematical review, 11C–D, Batch 12 and analytical extensions remain separate.

## R1 repair, observed acceptance and merge

Initial head 0f81c40d6d234fe24f0394e24e6b1453aeae27fe, [run 46534173867](https://github.com/HMarcusWH/FFBBP/actions/runs/46534173867): 77 Python methods passed; IndexedCountLaws compiled; CountChannelBridge.columnMaxLeast at lines 211–212 produced a type-mismatch diagnostic and a following unexpected-token diagnostic. Native compilation failed before the strict audit. R1 commit 5929e33565585f495afaa5b109a0de951294c252 changes only the proof layout in the successor branch of columnMaxLeast, naming the induction-hypothesis proof before applying Nat.succ_le_succ. No mathematical statement, hypothesis, accepted module, dependency or audit policy changes.

**ACCEPTED AND MERGED — C01–C07 within the stated equal-positive-input-total finite rational scope.** [R1 run 46535402096](https://github.com/HMarcusWH/FFBBP/actions/runs/46535402096), Lean job 142259886466 and Python job 142259886866: all 185 native build jobs succeeded, all 521 distinct exact named reports are axiom-free, all 77 Python methods passed, including all six new methods. All 466 earlier ordered reports match the previously accepted 11B.2a main replay exactly. Root audit order and workflow names match the successful report. No new axiom allowance.

Three archives downloaded and checked directly with Python hashlib and zipfile in the working container. All SHA-256 digests match provider digests, all ZIP CRC checks pass, and the manifest bytes match in all three archives.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [Initial 15432954333](https://github.com/HMarcusWH/FFBBP/actions/runs/46534173867/artifacts/15432954333) | 2612 | 5d3f0915d2d548de9f41d1bf1b58b711b7473df2a7b2fe3faf43497321b6cd88 |
| [R1 15432868807](https://github.com/HMarcusWH/FFBBP/actions/runs/46535402096/artifacts/15432868807) | 12035 | d01718075a101da4f4e98dd4db6b9241c74114b5a767580c46c0dc6eb1bfc5d2 |
| [11B.2a main 15429449524](https://github.com/HMarcusWH/FFBBP/actions/runs/46528531610/artifacts/15429449524) | 11028 | 370f3589fe0a9fc63ba774d348edbd0b317dc2733768e5cd3a99b54d9398324a |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| Initial lean-build.log | 14373 | 527aa98f64d9cae1a5574c1748c760c5b6b5366db23b86b7f4a48327ae199c53 | f8ce9f08c0e8e8a42b3851a138b2ca5d267d6f3b |
| R1 lean-smoke.log | 38053 | a2b2b721d00b406450dd004f51027f8b9de11724c68325cfac53f87e48fbb784 | 9a3bfbd30de49ffde463abcddb9301b189e0d5bf |
| R1 lean-build.log | 63379 | 3832d8dcf1b4d8c132dc44199ea48be8ca4701bfd127ef54386a662649c41179 | 47fa1e8d6dda9f3e53a0a9b317b059d782b2071a |

The initial ZIP has only manifest and build log because the audit was skipped; the successful and prior-main archives have the three expected members. Permanent [initial failed compiler log](evidence/BATCH11B2B_INITIAL_BUILD_LOG.txt) and [521-line successful report](evidence/BATCH11B2B_R1_AXIOM_REPORT.txt) were reconstructed from hosted logs and matched by Git blob to the locally downloaded member bytes. The earlier 466-line report blob f809dc7ee74cab52a4b5c3fb7dca4fc4dd0da877 matches the successful prefix exactly.

Tested PR checkout 7f7cc3dee764a4d6fbbcac1c2ad6a009f9c06cdb, repaired candidate head and [PR #14](https://github.com/HMarcusWH/FFBBP/pull/14) merge 917398af63b04fa386b8eaf89f3895c4fe0147d1 share tree f5fa1b913cbce2b825e9a83616a703d75c870f77. Source blobs: IndexedCountLaws 8d31f0dc0ce64a2099b7df35f700574ca476c0f2, CountChannelBridge 9ad7fefda6557e370794aa7d2519be7be871480a, root 487f50e282ba78a2ad94b94a0d59da299a244233, workflow 0ec1f0945cb4db2ba28e694c2d22659b67d5fd71, Python examples b7203ce5e447e5df1c95d0c48985c8abaa45695e. Previously accepted foundation modules, manifest, toolchain and RC1 unchanged.

B12 exact legacy indexed and padded correspondence is verified under its explicit equal positive input mass M and positive common row total d. The generic unequal-row-denominator theorem in 11B.2a remains distinct. The optional unequal-input-denominator legacy bridge is not a Lean theorem in this batch; the cross-scaling test is a numerical witness only. The original forty-group denominator is unchanged (480 extension declarations + 40 original scoped declarations + 1 smoke theorem). Main replay [46537209125](https://github.com/HMarcusWH/FFBBP/actions/runs/46537209125) passed and is reconciled. Four new nonblocking if_pos/if_neg deprecations in IndexedCountLaws remain maintenance work. No independent peer review, general analytical limit, real-valued law or operational qualification is established. Next [11C plan](BATCH11C_PLAN.md) after replay.

## Post-merge native replay — 2026-11-30 UTC

[Run 46537209125](https://github.com/HMarcusWH/FFBBP/actions/runs/46537209125) on merge 917398af63b04fa386b8eaf89f3895c4fe0147d1 passed 185 Lean build jobs, all 521 named empty-axiom reports, and 77/77 Python methods (jobs 142266212023 and 142266211523). The [main artifact 15434303748](https://github.com/HMarcusWH/FFBBP/actions/runs/46537209125/artifacts/15434303748) and R1 PR artifact 15432868807 were downloaded and directly checked using Python hashlib and zipfile. Both ZIP CRC checks passed with the three expected members. Replay ZIP: 12014 bytes, SHA-256 7512534a08e913568da2cbf218174185270077e2fafab6e14e2e4aa28d84e9f6; PR ZIP: 12035 bytes, SHA-256 d01718075a101da4f4e98dd4db6b9241c74114b5a767580c46c0dc6eb1bfc5d2. Both match provider digests. Both exact report members are byte-identical (38053 bytes, SHA-256 a2b2b721d00b406450dd004f51027f8b9de11724c68325cfac53f87e48fbb784, Git blob 9a3bfbd30de49ffde463abcddb9301b189e0d5bf, 521 lines). Both manifest members are byte-identical (3123 bytes, SHA-256 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a, Git blob d0d5afd6f802f8159255011089485e0806a64fc1). Replay build log 63370 bytes, SHA-256 9a64790de272cf782749ac1cbeae00c8f82cc4db0f7c92b81fa82ff359a4c2cc, Git blob 9bc48fb9e5d59792f859c74d1b99656dbc30b5dd. Planned B01–B12 finite rational scope closed; optional legacy unequal-input-denominator bridge remains open. Next 11C.1. Repeat hosted verification is not independent third-party checking.
