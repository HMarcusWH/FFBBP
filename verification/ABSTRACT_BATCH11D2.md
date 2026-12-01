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

## Observed acceptance and merge — 2026-12-01 UTC

**ACCEPTED AND MERGED on the initial native compilation attempt — M03.02 and M14.02 only, within the stipulated fixed finite probability examples.** Candidate b569fb4c783aeb83b4ac74d7f765d6a9807c94ea, [CI run 46669175080](https://github.com/HMarcusWH/FFBBP/actions/runs/46669175080), Lean job 142719352387 and Python job 142719351720: 193 successful native build jobs, 707 distinct exact named axiom-free reports, zero nonempty reports, 104/104 Python methods (1.679 seconds). All 22 new named declarations passed. No warning in FixedParityExamples.lean. Existing module-system and deprecation warnings remain separate maintenance work.

Both evidence archives were downloaded and inspected directly using Python hashlib and zipfile in the working container. Both ZIP CRC checks passed with the three expected members; provider digests matched, manifest bytes were identical, and the 685-line earlier report was an exact byte-for-byte prefix of the 707-line new report. Root audit order and all workflow names matched hosted reports. The reconstructed permanent report matches the downloaded member by Git blob identity.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [PR 15505341747](https://github.com/HMarcusWH/FFBBP/actions/runs/46669175080/artifacts/15505341747) | 15328 | dd60c6ba407a16faf567d717c12b47073b848c16ab3427fb9a0e8e474c6357ea |
| [11D.1 main 15498000790](https://github.com/HMarcusWH/FFBBP/actions/runs/46658207464/artifacts/15498000790) | 14925 | 5592de3746f518dbc851bff2bf7606e6e4c02cbb7d2d05fadae9dc73745153e1 |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| PR lean-smoke.log | 52946 | 2f74c072f398288c4deac73750fd051dbe6841f5055ed566da1c5ce7d66b0d35 | da70c720fd20de49bb2c98f0954b510057bb7348 |
| PR lean-build.log | 83517 | 909fdec378e6cbb6ec900ed5f9d7928ef589f61f669eaa21f9f0c19fcc72c161 | c2466acd25cdcac2329c138865bf7fa367144ea5 |
| Prior main lean-smoke.log | 51225 | 489f08e866cb3c12800f0444d145e4b33836d63aa136acf6518e5a3176a2c321 | 7e2f9193d12c2cdead315603f83c70c720090ec6 |

Permanent [707-line compiler report](evidence/BATCH11D2_AXIOM_REPORT.txt). Tested PR checkout 9192f1e51eaf5a8b49de94e324c347fb0513e7d8, candidate head and [PR #20](https://github.com/HMarcusWH/FFBBP/pull/20) merge 50d3d720cadb493ca53f2ee8d7769f7a326eaea9 share tree c1790370a3d7496cd436ca3b8d77246cc354f9b0. Source blobs: FixedParityExamples db4499676246ae3aa2a64783867609f378457231, root d385c6661656f1f33f348c1b4a5f72d58c804ef6, workflow 29f44b43f007accedea1ae39c8caa78eb39dc722, Python examples 75511fa7378a816f0da5044e76c1b011ed27911a. One new foundation module, additive root imports/representation correspondence/audit entries, two new regression methods. All previously accepted declarations, pinned manifest and toolchain, and frozen RC1 unchanged.

M03.02 verifies the stipulated two fixed independent coin pairs, their equal parity probabilities and mapped-law agreement, differing joint probabilities and joint-law nonagreement. M14.02 verifies the original face-law masses, pre-map TV one, post-map TV zero, and actual mapped-law agreement. The three historical correspondence endpoints link the original coin weights, numerator expressions and face rows to the actual law objects. Totals: 666 extension declarations, forty original scoped declarations, one smoke theorem, 707 reports and 104 tests. Six of twelve reviewed groups now have accepted normalized cores or interpretations, all six accepted and replayed. Six direct fixed-example gaps remain. [Main replay 46691637603](https://github.com/HMarcusWH/FFBBP/actions/runs/46691637603) was in progress at the initial post-merge check. Next [11D.3 finite mathematical review](BATCH11D3_PLAN.md). No general inference, real convergence, independent mathematical review or release authorization established.

## Post-merge native replay — 2026-12-01 UTC

[Run 46691637603](https://github.com/HMarcusWH/FFBBP/actions/runs/46691637603) on merge 50d3d720cadb493ca53f2ee8d7769f7a326eaea9 passed 193 native build jobs, all 707 distinct exact named empty-axiom reports in root order, and 104/104 Python methods (1.143 seconds). Jobs 142800359719 and 142800359069. [Main artifact 15512366397](https://github.com/HMarcusWH/FFBBP/actions/runs/46691637603/artifacts/15512366397) and [PR artifact 15505341747](https://github.com/HMarcusWH/FFBBP/actions/runs/46669175080/artifacts/15505341747) were directly inspected using Python hashlib and zipfile. Both ZIP CRC checks passed with the three expected members; provider digests matched. Main archive 15324 bytes, SHA-256 37ec7cf2af6afb0cd50f5f3981b6b0c60c0d464260ecc8762f68d1617d187f96; PR archive 15328 bytes, SHA-256 dd60c6ba407a16faf567d717c12b47073b848c16ab3427fb9a0e8e474c6357ea. Exact report members are byte-identical (52946 bytes, 707 lines, SHA-256 2f74c072f398288c4deac73750fd051dbe6841f5055ed566da1c5ce7d66b0d35, Git blob da70c720fd20de49bb2c98f0954b510057bb7348) and the manifest members are byte-identical (3123 bytes, SHA-256 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a, Git blob d0d5afd6f802f8159255011089485e0806a64fc1). Main build log 83509 bytes, SHA-256 8f2522398ffb748708e490b4fe2daa3eafff3c7aac3d044f0f0c89d88c5ef317, Git blob ef4d170ada9e333013b1c9010b557801169a67ee. Hosted ordered report exactly matches the permanent report. M03.02 and M14.02 closed within the audited fixed normalized mathematical scope. Six of twelve reviewed groups now have accepted normalized cores or interpretations. Repeat hosted verification is not independent third-party checking. Next [11D.3 finite mathematical review](BATCH11D3_PLAN.md).
