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

## Observed acceptance and merge — 2026-12-01 UTC

**ACCEPTED AND MERGED on the initial native compilation attempt — M05.01 and M08.01 only, within the stipulated fixed finite probability examples.** Candidate a261b4dcc7eab1ac33f108c76898a91662f2018e, [CI run 46652442395](https://github.com/HMarcusWH/FFBBP/actions/runs/46652442395), Lean job 142659912613 and Python job 142659912066: 192 successful native build jobs, 685 distinct exact named axiom-free reports, zero nonempty reports, 102/102 Python methods (1.158 seconds). All 18 new named declarations passed. No warning in FixedProbabilityExamples.lean. The pre-existing root Mathlib module-system warning remains; no maintenance repair was attempted.

Both evidence archives were downloaded and inspected directly using Python hashlib and zipfile in the working container. Both ZIP CRC checks passed with the three expected members; provider digests matched, manifest bytes were identical, and the 667-line earlier report was an exact byte-for-byte prefix of the 685-line new report. Root audit order and all workflow names matched hosted reports. The reconstructed permanent report matches the downloaded member by Git blob identity.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [PR 15490868895](https://github.com/HMarcusWH/FFBBP/actions/runs/46652442395/artifacts/15490868895) | 14925 | d5df848fb7b01b4cfd3fac84cad7b8164bfcad8677ca2b3acacf736b7925e7be |
| [11C.2b2 main 15460546352](https://github.com/HMarcusWH/FFBBP/actions/runs/46592230622/artifacts/15460546352) | 14624 | fe01b9e7fa35563066c60c81ffa7ed0fc5673e9656df173a7c4f756000cdcbdb |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| PR lean-smoke.log | 51225 | 489f08e866cb3c12800f0444d145e4b33836d63aa136acf6518e5a3176a2c321 | 7e2f9193d12c2cdead315603f83c70c720090ec6 |
| PR lean-build.log | 81147 | a639884044fbf0ed16f2a2150154e4b03d09a56f8570a2ace021ea4a3057bd21 | 5ec2cdae239baf53b85c881a885c18d49c51319c |
| Prior main lean-smoke.log | 49756 | bd77ec4c6829fa84f99796850c4589a705bd3db09ebc19f6c7435b7024c6fda8 | 1099e5fd8b97477317af8d31e7a5678de5ee3a35 |

Permanent [685-line compiler report](evidence/BATCH11D1_AXIOM_REPORT.txt). Tested PR checkout 987a1a6eb8a4f0f542b123eddcb0143faecdf6fc, candidate head and [PR #19](https://github.com/HMarcusWH/FFBBP/pull/19) merge 913bf04271f2bfcfc2cba934bf6fc52ba83ee2fd share tree 67a567a096f3a25ffa65971c6ffd0ef613ae68a6. Source blobs: FixedProbabilityExamples 1c9d317fb3b49da8f8726c9bdadc77ea43eb526b, root 31a73f8c02cef0573e21bcf4a86d8e4394d0ebb8, workflow 8ac92728fa950bbb4100f8560c45cf83b0e503b8, Python examples ae010b1f56b2b06dfef3b2586d4444e74664a2c6. One new foundation module, additive root imports/representation correspondence/audit entries, two new regression methods. All previously accepted declarations, pinned manifest and toolchain, and frozen RC1 unchanged. The initial merge API request was rejected for an argument-name mismatch; the corrected guarded merge succeeded without a source change.

M05.01 establishes the two actual fixed finite laws, their equal means, first-law point agreement, TV one and nonagreement. M08.01 establishes the stipulated fair-die marginal, intersection, union, uncovered and marginal-sum values, with positive overlap and uncovered counts. The two root correspondence endpoints tie these exact rows and event predicates to the original historical example data. Totals: 644 extension declarations, forty original scoped declarations, one smoke theorem, 685 reports and 102 tests. The two normalized example gaps pass the native proof gate; [Main replay 46658207464](https://github.com/HMarcusWH/FFBBP/actions/runs/46658207464) passed and is reconciled. The earlier twelve-group audit has two previously accepted numerical cores, two new accepted and replayed examples, and eight remaining direct interpretation gaps. General mathematical results and independent review remain separate. Next [11D.2 fixed parity examples plan](BATCH11D2_PLAN.md).

## Post-merge native replay — 2026-12-01 UTC

[Run 46658207464](https://github.com/HMarcusWH/FFBBP/actions/runs/46658207464) on merge 913bf04271f2bfcfc2cba934bf6fc52ba83ee2fd passed 192 native build jobs, all 685 distinct exact named empty-axiom reports in root order, and 102/102 Python methods (1.619 seconds). Jobs 142680311132 and 142680310667. [Main artifact 15498000790](https://github.com/HMarcusWH/FFBBP/actions/runs/46658207464/artifacts/15498000790) and [PR artifact 15490868895](https://github.com/HMarcusWH/FFBBP/actions/runs/46652442395/artifacts/15490868895) downloaded in this review and inspected directly using Python hashlib and zipfile. Both ZIP CRC checks passed with the three expected members; provider digests matched. Main archive 14925 bytes, SHA-256 5592de3746f518dbc851bff2bf7606e6e4c02cbb7d2d05fadae9dc73745153e1; PR archive 14925 bytes, SHA-256 d5df848fb7b01b4cfd3fac84cad7b8164bfcad8677ca2b3acacf736b7925e7be. Exact report members are byte-identical (51225 bytes, 685 lines, SHA-256 489f08e866cb3c12800f0444d145e4b33836d63aa136acf6518e5a3176a2c321, Git blob 7e2f9193d12c2cdead315603f83c70c720090ec6) and the manifest members are byte-identical (3123 bytes, SHA-256 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a, Git blob d0d5afd6f802f8159255011089485e0806a64fc1). Main build log 81148 bytes, SHA-256 c1cc61a75542bb78c06f060c6ffe4cb03644513f9d0266fc0dc4b4406acfa61f, Git blob 8d60b1af3faf7c46f48457f78b4ba5c77363f051. Hosted ordered report exactly matches the permanent report. M05.01 and M08.01 closed within the audited fixed normalized mathematical scope. Four of twelve reviewed groups now have accepted normalized cores or example interpretations. Repeat hosted verification is not independent third-party checking. Next [11D.2 plan](BATCH11D2_PLAN.md).
