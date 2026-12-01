# Batch 11D.3 — finite metric and conditioning counterexample assurance

Baseline: accepted and replayed 11D.2, main 27578c13a4901606824e6eb5401a3a3a9dc879ac. Scope: elementary textbook mathematical limitations only; no applied inference or estimation. [Detailed plan](BATCH11D3_PLAN.md). Source candidates, not accepted proofs.

## Exact review and scope

F01–F02 / M05.02: MetricExamples.m05_diracMetricSeparation gives two fixed distinct unit-count sites, the unique four-entry unit-count coupling under explicit row/column margins, and rational threshold evidence. The new source constructs those actual point laws, verifies TV one and opposite zero/unit-probability events, and makes the positive coordinate denominator n explicit in the rational cost. The historical coupling theorem is invoked rather than replaced. A finite rational threshold witness is not a real weak-convergence or Wasserstein theorem.

F03–F05 / M05.03: AbstractExamples.m05_conditioningAmplification d e he hed gives the general finite count identities under 0<e<d. This narrow stage adds only the concrete d=4, e=1 textbook witness using the existing positive-event finite-law definitions. Both original law masses are four, the event masses one, the normalized event probabilities 1/4, the pre-restriction TV 1/4, and the two restricted laws agree with distinct unit point laws. The null event is explicitly excluded by an accepted theorem. The general parameterized normalized-law correspondence is not established by this witness and remains open. No new conditioning algorithm or optimization.

F06: exact historical site-count correspondence and explicit invocation of the original conditioning count theorem at the fixed admissible witness. No original statement is modified.

## Frozen candidate inventory

- FFBBP.FixedMetricConditioningExamples.metricPointRows
- FFBBP.FixedMetricConditioningExamples.metricPointMasses
- FFBBP.FixedMetricConditioningExamples.metricPointTV
- FFBBP.FixedMetricConditioningExamples.metricOppositeEvents
- FFBBP.FixedMetricConditioningExamples.metricPointNonagreement
- FFBBP.FixedMetricConditioningExamples.metricGroundCostValue
- FFBBP.FixedMetricConditioningExamples.metricForcedCouplingCost
- FFBBP.FixedMetricConditioningExamples.metricCostThreshold
- FFBBP.FixedMetricConditioningExamples.exampleMasses
- FFBBP.FixedMetricConditioningExamples.exampleEventCounts
- FFBBP.FixedMetricConditioningExamples.exampleEventPositiveP
- FFBBP.FixedMetricConditioningExamples.exampleEventPositiveQ
- FFBBP.FixedMetricConditioningExamples.exampleEventProbabilities
- FFBBP.FixedMetricConditioningExamples.exampleBeforeTV
- FFBBP.FixedMetricConditioningExamples.exampleRestrictedRows
- FFBBP.FixedMetricConditioningExamples.exampleRestrictedMasses
- FFBBP.FixedMetricConditioningExamples.exampleRestrictedPointAgreement
- FFBBP.FixedMetricConditioningExamples.exampleAfterTV
- FFBBP.FixedMetricConditioningExamples.exampleNullBoundary
- FFBBP.FixedMetricConditioningExamples.metricHistoricalCounts
- FFBBP.FixedMetricConditioningExamples.exampleHistoricalCounts

Nineteen module theorem candidates and two additive root correspondence theorem candidates; two exact numerical regression witnesses. Preserve all 707 prior ordered names, 104 previous methods, accepted source declarations, manifest, Lean/Mathlib toolchain, and frozen RC1. Required: 728 exact empty-axiom reports, 106 methods, native compilation, downloaded archive hash and CRC, exact manifest and prior report prefix, tested/merged tree identity, main replay and accurate scope reconciliation. Retain all failed evidence. No general signed, real, measure-theoretic or analytical result, operational capability, or independent review is established.

## Observed acceptance and merge — 2026-12-01 UTC

**ACCEPTED AND MERGED on the initial native compilation attempt — the finite M05.02 interpretation and the single fixed M05.03 witness only.** Candidate 80d03e53c80d6b104dbf47f14aa9a8ba1b82bcab, [CI run 46693523474](https://github.com/HMarcusWH/FFBBP/actions/runs/46693523474), Lean job 142807114482 and Python job 142807115061: 194 successful native build jobs, 728 distinct exact named axiom-free reports, zero nonempty reports, 106/106 Python methods (1.512 seconds). All 21 new declarations passed. No warning in FixedMetricConditioningExamples.lean. Existing module-system and deprecation warnings remain separate maintenance work.

Both evidence archives were downloaded and inspected directly using Python hashlib and zipfile in the working container. Both ZIP CRC checks passed with the three expected members; provider digests matched, manifest bytes were identical, and the 707-line earlier report was an exact byte-for-byte prefix of the 728-line new report. Root audit order and all workflow names matched hosted reports. The reconstructed permanent report matches the downloaded member by Git blob identity.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [PR 15512343507](https://github.com/HMarcusWH/FFBBP/actions/runs/46693523474/artifacts/15512343507) | 15740 | 5e07afbb0f46b9fdfe3836418813078aacc54fa7f3cf72434d88b826e226d4b6 |
| [11D.2 main 15512366397](https://github.com/HMarcusWH/FFBBP/actions/runs/46691637603/artifacts/15512366397) | 15324 | 37ec7cf2af6afb0cd50f5f3981b6b0c60c0d464260ecc8762f68d1617d187f96 |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| PR lean-smoke.log | 54855 | b36dc3861e2a7c3f98e12a3848235ed0e1a4c4047986dfac27e1df03b538be3e | dcaf10e3c00e5427813a218f44e6870d2ce25b7c |
| PR lean-build.log | 86062 | fc3bd60d94b00a05ba1fcb0c851190ba667865a02cf265d71ad2c253a1933952 | 27a62d6c3b5ea14a763791d3acbef2fadb2edc50 |
| Prior main lean-smoke.log | 52946 | 2f74c072f398288c4deac73750fd051dbe6841f5055ed566da1c5ce7d66b0d35 | da70c720fd20de49bb2c98f0954b510057bb7348 |

Permanent [728-line compiler report](evidence/BATCH11D3_AXIOM_REPORT.txt). Tested PR checkout c2adc0b7f81719258919d540fa5203e5a69a9d7b, candidate head and [PR #21](https://github.com/HMarcusWH/FFBBP/pull/21) merge e8d79163375f9685907c2e046473fe7ea9c90489 share tree b97fdb27abaa4e7426dbae1405e50ee8b48b202e. Source blobs: FixedMetricConditioningExamples 1ff7bc6acb0ade17332d7b376081de99acef3548, root d136ab190e564649c3ba04490c52236a64ef766f, workflow 9a3c52b6f4d7f0c1a3021e1a73843a0acac99dbf, Python examples 69f48459d0841d95583baf48d55fdd089a0ecc41. One new foundation module, additive root imports/representation correspondence/audit entries, two new regression methods. All previously accepted declarations, pinned manifest and toolchain, and frozen RC1 unchanged.

Totals: 687 extension declarations, forty original scoped declarations, one smoke theorem, 728 reports and 106 tests. The finite rational point-law and stipulated two-site cost interpretation of M05.02 passes; the general real Wasserstein and weak-convergence statements remain open. M05.03 gains only the fixed denominator-four witness; the arbitrary-parameter normalized-law interpretation remains open. Seven of twelve reviewed groups now have accepted normalized cores or interpretations within the finite audit scope (all seven replayed); one further group has partial normalized witness evidence, four retain their direct interpretation gaps. [Main replay 46699151844](https://github.com/HMarcusWH/FFBBP/actions/runs/46699151844) was queued at initial post-merge check. Do not equate example assurance with completion of the parameterized group or general analytic claims. Independent review and release authorization remain separate.

## Post-merge native replay — 2026-12-01 UTC

[Run 46699151844](https://github.com/HMarcusWH/FFBBP/actions/runs/46699151844) on merge e8d79163375f9685907c2e046473fe7ea9c90489 passed 194 native build jobs, all 728 exact ordered named empty-axiom reports, and 106/106 Python regression methods (1.145 seconds). Lean job 142827451895; Python job 142827451116. Both archives were downloaded and inspected in this review using Python hashlib and zipfile: provider SHA-256 digests matched, each ZIP passed CRC checks, and each contains exactly the three expected members. [Main artifact 15517042807](https://github.com/HMarcusWH/FFBBP/actions/runs/46699151844/artifacts/15517042807): 15737 bytes, SHA-256 b49f932fc91f8143ca01159069841499eeeb3de9cdf770a8db21ac92d93f380c. [PR artifact 15512343507](https://github.com/HMarcusWH/FFBBP/actions/runs/46693523474/artifacts/15512343507): 15740 bytes, SHA-256 5e07afbb0f46b9fdfe3836418813078aacc54fa7f3cf72434d88b826e226d4b6. The smoke report members are byte-identical (54855 bytes, 728 lines, SHA-256 b36dc3861e2a7c3f98e12a3848235ed0e1a4c4047986dfac27e1df03b538be3e, Git blob dcaf10e3c00e5427813a218f44e6870d2ce25b7c), matching the permanent report. The manifest members are byte-identical (3123 bytes, SHA-256 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a, Git blob d0d5afd6f802f8159255011089485e0806a64fc1). Main build log: 86056 bytes, SHA-256 b86c8611ba5f6c4ac56d79865af3a6175dfabe16df4ecc28f1e83d25506fd914, Git blob d210856f166234994a88894516e1af6e90aa8fb7. The finite rational M05.02 scope and the single fixed M05.03 witness are accepted and replayed; M05.03 remains partial at the group level. Seven of twelve reviewed groups have normalized finite cores or interpretations, one has partial witness evidence, four have remaining direct interpretation gaps. Repeat hosted verification is not independent third-party checking. Next [11D.4 fixed bivariate examples plan](BATCH11D4_PLAN.md).
