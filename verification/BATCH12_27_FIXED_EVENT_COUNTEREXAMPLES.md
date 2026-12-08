# Batch 12.27 — G98–G99 fixed finite event counterexample candidate

Pinned parent: `f6bd525dfb7c477fdbd7cd40738c2e1e48c86792`. Reconciled predecessor: 1,040 exact named empty-axiom reports, 125 regression methods and 207 native build jobs. The [statement assessment](BATCH12_27_G98_G99_STATEMENT_PLAN.md) controls this standalone elementary mathematical scope.

## Named candidate inventory

- `FFBBP.FixedEventCounterexamples.labelsDisjoint`
- `FFBBP.FixedEventCounterexamples.labelsDisjointWitness`
- `FFBBP.FixedEventCounterexamples.g98Mass`
- `FFBBP.FixedEventCounterexamples.g98MarginalFailures`
- `FFBBP.FixedEventCounterexamples.g98MarginalSuccesses`
- `FFBBP.FixedEventCounterexamples.g98Intersection`
- `FFBBP.FixedEventCounterexamples.g98UnionAdditive`
- `FFBBP.FixedEventCounterexamples.g98Union`
- `FFBBP.FixedEventCounterexamples.g98Complement`
- `FFBBP.FixedEventCounterexamples.g98JointSuccess`
- `FFBBP.FixedEventCounterexamples.g98BelowTarget`
- `FFBBP.FixedEventCounterexamples.g99Mass`
- `FFBBP.FixedEventCounterexamples.g99LevelPositive`
- `FFBBP.FixedEventCounterexamples.g99InitialLevel`
- `FFBBP.FixedEventCounterexamples.g99FrozenLevels`
- `FFBBP.FixedEventCounterexamples.g99WeightedNumerators`
- `FFBBP.FixedEventCounterexamples.g99UnitMeans`
- `FFBBP.FixedEventCounterexamples.g99InitialNoCrossing`
- `FFBBP.FixedEventCounterexamples.g99CrossingLabels`
- `FFBBP.FixedEventCounterexamples.g99EverCrossingLabel`
- `FFBBP.FixedEventCounterexamples.g99InitialCrossingProbability`
- `FFBBP.FixedEventCounterexamples.g99IndividualCrossings`
- `FFBBP.FixedEventCounterexamples.g99EverCrossingProbability`
- `FFBBP.FixedEventCounterexamples.g99IndividualBelowTarget`
- `FFBBP.FixedEventCounterexamples.g99FrozenDisjoint`
- `FFBBP.FixedEventCounterexamples.g99WinnerCases`
- `FFBBP.FixedEventCounterexamples.g99TieEqual`
- `FFBBP.FixedEventCounterexamples.g99ReportedUnion`
- `FFBBP.FixedEventCounterexamples.g99ReportedUnionAdditive`
- `FFBBP.FixedEventCounterexamples.g99ReportedProbability`
- `FFBBP.FixedEventCounterexamples.g99ReportedAboveTarget`
- `FFBBP.FixedEventCounterexamples.g99AverageUnitMean`
- `FFBBP.FixedEventCounterexamples.g99AverageBelowThreshold`
- `FFBBP.FixedEventCounterexamples.g99AverageNoCrossing`
- `FFBBP.FixedEventCounterexamples.g99AverageCrossingProbability`

The module formalizes two closed weighted-law counterexamples from the reviewed statement assessment. All actual event probabilities are cross-multiplied rational relations; the two strict comparisons are explicit numerator/denominator inequalities. G98 uses the positive three-atom law with weights 1,1,18, proves the individual 1/20 failure probabilities, the disjoint union and its complement, and the strict joint-success shortfall. Disjoint additivity and complement accounting reuse the accepted FiniteLaw lemmas. G99 uses weights 9,9,182 and the three declared snapshots of the fixed level functions on denominator 191. Positivity, unit means, freeze, individual crossing events and finite-horizon crossing probabilities are separate statements. The fixed comparison selects A on equality, which does not affect the tied reported value. The comparison's crossing predicate is checked pointwise against the union; its actual probability is 9/100, while individual finite-horizon probabilities are 9/200. The equal-average comparison is a separate finite identity with positive denominator 382, unit mean and no crossings. No general martingale, conditional expectation, predictable allocation, sequential confidence construction, empirical validation, inference system or operational claim is advanced. The original source benchmarks were not rerun.

## Regression and static checks

A fresh isolated execution of the appended Python unittest method under Python 3.13.5 completed successfully in approximately 0.0005 seconds. The method independently enumerates the two three-label weighted laws with fractions.Fraction, checks the G98 marginal and joint events, six G99 expert-snapshot cases (18 individual level values), exact expectation and freeze identities, three equal-average snapshots, and the fixed comparison's disjoint-event probability. All assertions passed. Method length 2,881 ASCII bytes; SHA-256 `2b1d4069bd7c0dc97195ffe158d7800f48b816c9803c4e1310cce9966f4f70ef`; FNV-1a 64-bit `92cacf85084a4b5f`. The submitted method matches its byte length and FNV checksum. This is a fixed fixture regression, not a universal proof or full-suite/native run.

The root/workflow named lists agree in order at 1075 names, preserving the 1,040-name prefix from the permanent predecessor report. Removal of the additions and restoration of the count label recover predecessor root, workflow and Python texts exactly. The Python inventory contains 126 methods. The inherited 68-name upstream diagnostic remains unchanged and is not part of the strict gate. No existing proof body, toolchain, dependency lock, historical evidence, publication policy or frozen RC1 was changed. No local Lean or Lake executable is available.

**Native candidate status: pending.** Hosted compilation, all 1075 exact empty-axiom reports, full-suite regression, archive verification, candidate/preview source identity, merge and main replay are required before acceptance. Preserve any failed attempts. Independent reproduction/review, release authorization and broader mathematical obligations remain separate.

## R3 native PR acceptance and merge — 2026-12-08

**Native PR verification passed; merged; main replay pending.** [PR #40](https://github.com/HMarcusWH/FFBBP/pull/40) at `1650fd35fb3564b4c3668b2efc913ca179be05d0`, tested preview `fc69dc6d03ff93785a6f2efe3ca450a3997fcf0e`, passed [run 48058935443](https://github.com/HMarcusWH/FFBBP/actions/runs/48058935443). Actual merge `47d7075eb5704debb8f5a458abae20e431763ee4`. Both candidate-to-preview and candidate-to-actual-merge comparisons are empty. The hosted Lean job 147451635043 completed 208 native build jobs and 1,075 unique exact named empty-axiom reports; the Python job 147451634601 passed all 126 methods in 2.269 seconds. The root and workflow audit lists agree exactly in order. The 1,040 accepted predecessor names and report bytes are the exact prefix. All 35 appended declarations pass; the 65 inherited lint warnings remain without additional entries.

### Repair history and diagnostic

- [Initial/R1 repair](BATCH12_27_R1_REPAIR.md): original recursion-depth failure corrected.
- [R2 repair](BATCH12_27_R2_REPAIR.md): R1 compiled but 33 of the 35 appended named reports contained propext; the two mass declarations and the entire predecessor inventory passed.
- [R3 repair](BATCH12_27_R3_REPAIR.md): R2 explicit executable recursors caused two primary code-generation errors and 15 inherited errors. Exhaustive constructor matching resolved the compilation failure and all 33 strict dependency violations.

The separate 32-entry fixed-event diagnostic now records exactly two intentionally reconstructed R1 wildcard definitions depending on propext; both repaired event definitions, the recursors, Bool.noConfusion and the other inspected definitions/lemmas report no axioms. The inherited 68-entry integer diagnostic is byte-identical to the predecessor. These diagnostic reports are not part of the 1,075-name acceptance count.

### Permanent PR evidence

Four original archives were freshly read and checked locally; their SHA-256 values match the recorded/provider digests and ZIP CRC checks pass:

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.26 main 16115559069 | 22227 | e81eb165a86b2ebd27f6a80e8526e4a921c62447f1521a0459c3c2b2b938d4aa |
| Batch 12.27 R1 failed 16127927324 | 22865 | 96ac7afbddae8f12bc255b89a8c49d11ef9cfd0fb8c4484125d30cfb7f803156 |
| Batch 12.27 R2 failed 16165928732 | 3873 | 29a2742e6355dd133f962d5e600d64a4e216ce72463a4c72c15c453ded1c2ed9 |
| Batch 12.27 R3 PR 16168130462 | 23335 | 7f81f623183f18656ed9a8cb14de6749bcd7f354da16c1f307ff78f9ef41d55a |

R3 archived member identities:

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lean-smoke.log | 81932 | 02edcef23584825184e795cdb25171ac01999415612f10bdf55d1a34885b8dc9 | 99cf16fb5421dbd67970988e8804d811b96617b4 |
| lean-build.log | 125391 | d3045743695c99123f1dd147f51032a018d235faf9a1057ad9c7b96ec87a27f1 | 7a1cbdf0d58ba5a10218a45a32a31ca6bca0080f |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| int-primitive-audit.log | 3242 | bb022bb198fffb626bb4914c0c38eed062a51e377bb1d80e3754a2266bb3d0ba | c7b23a11d46b37389d503144da50a1644d18bba3 |
| fixed-event-primitive-audit.log | 2273 | cab5f377b083c7a0daa058da60a3ee418e3e138f40bcb50d7520fb9484fc7abd | ad6b757ee2d722fc4fa9d32b996722335133a19c |

The [passing PR report](evidence/BATCH12_27_R3_AXIOM_REPORT.txt) and [fixed-event diagnostic](evidence/BATCH12_27_R3_FIXED_EVENT_DIAGNOSTIC.txt) reconstructed from hosted logs have the exact archived Git blob identities. All four manifests and inherited integer diagnostic members match byte-for-byte; the 79,034-byte accepted predecessor report is the exact prefix of the 81,932-byte R3 passing report. The initial/R1/R2 failure records remain unchanged.

### Remaining acceptance

[Main replay 48060533302](https://github.com/HMarcusWH/FFBBP/actions/runs/48060533302) was queued at the time of this record. The previous fully reconciled baseline is 1,040 reports. The merged R3 source has 1,075 passing named reports from its PR run; do not describe the main replay as passed until its own logs and archive are checked. After main verification, reconcile status and the roadmap; the next proposed work is separate standalone mathematical statement review of G70–G71, G75 and M15.02. No broader statistical-process theorem, independent third-party reproduction or review, operational capability, licensing decision or release authority is established. Frozen RC1 and the strict acceptance policy remain unchanged.

## Final main acceptance — 2026-12-08

**Accepted, merged and main replay reconciled within the two fixed finite weighted-law examples.** [Main run 48060533302](https://github.com/HMarcusWH/FFBBP/actions/runs/48060533302) on actual merge `47d7075eb5704debb8f5a458abae20e431763ee4` passed both jobs. Lean job 147457126591 completed 208 native build jobs and 1,075 unique exact named empty-axiom reports, all in root/workflow order. Python job 147457127183 passed 126 methods in 1.884 seconds. There were 65 inherited lint warning entries and no new warning entries or compilation errors.

[Main archive 16168145690](https://github.com/HMarcusWH/FFBBP/actions/runs/48060533302/artifacts/16168145690) was downloaded and locally rehashed: 23,308 bytes, SHA-256 `ad0b27e886b10b4f42683cae99617d5567cd6d8283a5c0133938f351f4d2e7ad`, matching the provider digest; ZIP CRC passed. In this reconciliation all four locally available archives listed in the PR evidence section and the new main archive (five total) were rehashed and CRC checked. The original 1,040-line, 79,034-byte report is an exact byte prefix of the 1,075-line, 81,932-byte main and PR passing reports. Main and PR smoke reports are byte-identical (SHA-256 `02edcef23584825184e795cdb25171ac01999415612f10bdf55d1a34885b8dc9`, Git blob `99cf16fb5421dbd67970988e8804d811b96617b4`). Both 32-line fixed-event diagnostics are byte-identical (2,273 bytes, SHA-256 `cab5f377b083c7a0daa058da60a3ee418e3e138f40bcb50d7520fb9484fc7abd`, Git blob `ad6b757ee2d722fc4fa9d32b996722335133a19c`). The strict gate excludes the two intentionally reproduced historical propext reports in that diagnostic; its 30 other reports are empty. All five dependency manifests and inherited 68-entry integer diagnostics match byte-for-byte.

Main lean-build.log: 125,374 bytes, SHA-256 `d9cd32dcff65db5ac561e65657c0efa68748a5b9148d77a4d6c401009c854c26`, Git blob `d8a68af94873d5f5a1e55a385874eec7f055c721`. Reconstructed main strict and fixed-event reports from actual hosted output match the archived member Git blobs exactly. Permanent passing reports already retained on main are the exact main-replay bytes. The documentary commit `5de5087c73f56ae798c5d85cc0276107adfe82db` changed only documentation and retained evidence, not any executable input.

The 35 added declarations are accepted only in the stated G98–G99 fixed finite-law scope. The original compilation failure, R1 dependency failure and R2 code-generation failure remain recorded. The accepted named inventory is now **1,075**, with 126 regression methods and 208 native build jobs. No general martingale, conditional expectation, sequential statistical guarantee, operational capability, independent third-party review or native reproduction, licensing decision or release authority follows. The strict acceptance policy, frozen RC1, dependency lock, historical M-series review sets and publication boundaries remain unchanged. Next proposed work: separate public mathematical correspondence review of G70–G71, followed by G75 and M15.02.
