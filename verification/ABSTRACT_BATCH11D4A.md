# Batch 11D.4a — normalized fixed bivariate examples

Baseline: fc379e9ccc1d2e605135ba7249dbca3cd990ca0e, accepted 11D.3 and reconciled main replay 46699151844. Scope: [11D.4 plan](BATCH11D4_PLAN.md), B01–B06 only. These are source candidates, not accepted proofs.

## Exact scope and source correspondence

- B01–B02 / M04.02: original two binary pair lists, unit weights, positive mass, both normalized Bernoulli(1/2) marginals, equality-event probabilities one and zero, joint-law distinction. Historical row and marginal/equality-count correspondence. Signed cross-product interpretation remains outside this stage.
- B03 / M16.01: original doubled-coordinate allocation rows, including both repeated rows; actual aggregate law concentrated at label two (value one), each component mean one-half, equality probabilities one and zero, distinct joint laws.
- B04 / M16.02: the four actual coordinateVariance values using positive scale two. Historical nonnegative centered-square sums divided by eight. No signed covariance representation introduced.
- B05 / M16.03: original coordinate swap, repeated rows and reversal; each actual normalized law invariant by swap, while the two joint laws are distinct.
- B06: additive root correspondence to the historical row lists and accepted count statements. Original statements and previous audit order preserved.

## Frozen candidate inventory

- FFBBP.FixedBivariateExamples.binaryRows
- FFBBP.FixedBivariateExamples.binaryMasses
- FFBBP.FixedBivariateExamples.binaryFirstMarginals
- FFBBP.FixedBivariateExamples.binarySecondMarginals
- FFBBP.FixedBivariateExamples.binaryFirstAgreement
- FFBBP.FixedBivariateExamples.binarySecondAgreement
- FFBBP.FixedBivariateExamples.binaryEqualityProbabilities
- FFBBP.FixedBivariateExamples.binaryJointTVOne
- FFBBP.FixedBivariateExamples.binaryJointDistinct
- FFBBP.FixedBivariateExamples.allocationRows
- FFBBP.FixedBivariateExamples.allocationMasses
- FFBBP.FixedBivariateExamples.allocationAggregateRows
- FFBBP.FixedBivariateExamples.allocationAggregateAgreement
- FFBBP.FixedBivariateExamples.allocationAggregateValue
- FFBBP.FixedBivariateExamples.allocationComponentMeans
- FFBBP.FixedBivariateExamples.allocationComponentVariances
- FFBBP.FixedBivariateExamples.allocationEqualityProbabilities
- FFBBP.FixedBivariateExamples.allocationJointTVOne
- FFBBP.FixedBivariateExamples.allocationJointDistinct
- FFBBP.FixedBivariateExamples.allocationSwapRows
- FFBBP.FixedBivariateExamples.allocationSwapAgreement
- FFBBP.FixedBivariateExamples.binaryHistoricalRows
- FFBBP.FixedBivariateExamples.binaryHistoricalCounts
- FFBBP.FixedBivariateExamples.allocationHistoricalRows
- FFBBP.FixedBivariateExamples.allocationHistoricalAggregate
- FFBBP.FixedBivariateExamples.allocationHistoricalVariances
- FFBBP.FixedBivariateExamples.allocationHistoricalSwap

27 new named theorem candidates, including six root correspondence candidates, and two new exact Fraction regression methods. Required: 755 exact ordered empty-axiom reports, 108 tests, native build, retained archive SHA-256 and CRC, previous 728 report prefix and manifest equality, tested/merged tree equality, final main replay and acceptance reconciliation. No proof count is accepted before the native gate.

Only after successful verification and reconciliation may M16.01 and M16.03 be upgraded; M04.02 and M16.02 retain signed-normalization gaps. M05.03 arbitrary-parameter normalized interpretation, general analytic results, Batch 12 structural closure, independent review and release authorization remain separate. No applied inference, optimization, or deployment work.

## Initial native attempt — failure retained

Candidate `aac4d7da96f934c4d2532a03e6189e48cd916238`, [CI run 46709982350](https://github.com/HMarcusWH/FFBBP/actions/runs/46709982350), Lean job 142866476386, Python job 142866476787. The new foundation module built in 931 ms with no module warnings; root compilation emitted all 728 prior named empty-axiom reports in the original order, then failed on 27 unknown-constant errors at the appended audit commands (FFBBP.lean:1459–1485), which were placed after the closing `end FFBBP` namespace. The dedicated 755-name audit was skipped. All 108 Python methods passed in 1.449 s, including both new examples. No mathematical statement or proof-body failure was observed; the new declarations' axiom status was not established. Failure archive [15524607067](https://github.com/HMarcusWH/FFBBP/actions/runs/46709982350/artifacts/15524607067) retained by CI; provider-reported SHA-256 `02d3cab9eed70c039bb5ce529d2e0c192419cfefeac9a95884a71a90aa7465e4` (10746 bytes), not independently rehashed in this repair.

## R1 — namespace placement repair

Move only the final namespace close below the 27 appended audit commands. Preserve all theorem statements, proof bodies, test methods, workflow requirements, dependencies, and earlier reports. Static preflight confirmed 755 unique ordered audit names, exact agreement with the unchanged CI inventory, and preservation of the accepted 728-name prefix. Native acceptance remains pending: require the complete 755-report audit, 108 tests, 195 successful build jobs, archive and tree verification, merge and main replay. No acceptance or scope promotion is made by this repair.

## R1 native acceptance and post-merge reconciliation — 2026-12-02

**ACCEPTED AND MERGED; MAIN REPLAY PASSED**, within the fixed finite-law/nonnegative-moment scope only. Candidate e2b71bcc4294dc1eba22f000315369d284f60910; [R1 run 46755155820](https://github.com/HMarcusWH/FFBBP/actions/runs/46755155820), Lean job 143028578154 and Python job 143028578346: 755 exact named empty-axiom reports, 108 tests (1.646 s), 195 build jobs; new module compiled in 884 ms with no new-module warnings. [PR #22](https://github.com/HMarcusWH/FFBBP/pull/22) merged at 2291c9b6f615c6975c9f5197718a062d11f5cb54. Candidate, tested PR checkout 3bbe4893a4038e3a413d81453099f2d36a06cf96, and actual merge tree all equal 1fe17d1e2eb272a14893bd5b7d8beee014e28ced. [Main replay 46777101624](https://github.com/HMarcusWH/FFBBP/actions/runs/46777101624), Lean job 143105351077 and Python job 143105350832: 755/755, 108/108 (1.519 s), 195 jobs; module 808 ms; no nonempty reports. Both passes of each ordered compiler inventory agree with the 755-name source list.

Four downloaded ZIPs directly verified using Python hashlib and zipfile: provider SHA-256 values match, CRC checks pass, and the manifests in all four are byte-identical. The failed compilation archive contains only manifest and build log, as expected because the smoke audit was skipped; no synthetic smoke log is supplied. Successful PR and main reports are byte-identical, and the prior 728-line report is their exact byte prefix.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [Prior main 15517042807](https://github.com/HMarcusWH/FFBBP/actions/runs/46699151844/artifacts/15517042807) | 15737 | b49f932fc91f8143ca01159069841499eeeb3de9cdf770a8db21ac92d93f380c |
| [Initial failed 15524607067](https://github.com/HMarcusWH/FFBBP/actions/runs/46709982350/artifacts/15524607067) | 10746 | 02d3cab9eed70c039bb5ce529d2e0c192419cfefeac9a95884a71a90aa7465e4 |
| [R1 PR 15555216051](https://github.com/HMarcusWH/FFBBP/actions/runs/46755155820/artifacts/15555216051) | 16155 | e99dbfc743da01d74ff32d0e649c598e98d968cfb3cdd876dbd4f667dd0da1cf |
| [Main 15558743672](https://github.com/HMarcusWH/FFBBP/actions/runs/46777101624/artifacts/15558743672) | 16148 | fc762d241295dcda1bd9fe99f61ee4ad751f108a8ba4b2266374ed3d006d4b02 |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common manifest | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| Common PR/main smoke report | 57115 | d4bd9afde5a2b13b145eae1051e1723f7b04faab72cd2d4c784ce7b721efe69e | e43c3f1776aa815f7eca0e9f3c106ebcac995671 |
| Initial failed build log | 89816 | 71c6cc19067c287451d911d29ad2ad40d0f77d5c8bd1ba91f2f1ecb5ac4913d6 | 9cd6dbb224c18edbe2d64e37b554e281a54e31b7 |
| R1 build log | 89128 | d99a21bc8128c252caaf3db8202ed9d6e0bc0d2b1c4956779e8b792607da8c4a | 14ff82a875a645839a0c853a3382cbb78ed4caaa |
| Main build log | 89125 | 377c8b603fcf1ecdd28ca02b488b77a2b08bd6137be56c916c7c89e95e38568e | 414b0e4f7a8cc4c3918d7d73731df70333cf5f86 |

Permanent [755-line axiom report](evidence/BATCH11D4A_AXIOM_REPORT.txt) reconstructed from exact ordered names, with blob identity verified against the downloaded report. Failed raw build evidence is retained in the provider archive (not copied into Git in this reconciliation; provider expiry applies). The three dependency input blobs match the accepted parent. No proof-body, source, workflow or test modifications are made by this documentation/evidence commit.

Totals: forty original declarations, one smoke theorem, 714 extensions, 755 exact reports and 108 regression methods. All 27 scoped additions accepted. M16.01 and M16.03 upgraded; M04.02 and M16.02 remain partial pending signed interpretation, and M05.03 remains partial. Nine of twelve fixed-example groups accepted and replayed. Next 11D.4b as planned; no general signed arithmetic library, general covariance theorem, independent third-party review or release authority established.
