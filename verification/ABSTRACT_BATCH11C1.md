# Batch 11C.1 — actual finite label laws and binary error limitation candidates

Baseline: accepted and replayed 11B.2b R1, main f1bf801f8619f69a7967badebadbb12d011a426d. Scope: abstract finite rational probability and textbook counterexamples only. This is a source candidate submission, not acceptance. [11C staged plan](BATCH11C_PLAN.md).

## Representation and theorem boundary

A label space has a nonempty distinct list of labels. A finite rule is a family of actual positive finite row laws over those labels, with coverage of every raw occurrence (including zero weights) for every row. The output law is exactly the existing canonical finite composition; no separate operational inference algorithm or assumed normalized vector of scores is introduced. Coverage is proved on raw scaled atoms and the actual recursive concatenation. Probability normalization is derived from the accepted complete-support count aggregation, and a finite recursive sum of the actual label probabilities is linked to the normalized count sum by RatioEq.

Success is the atom probability of an abstract label, and error its complementary event. The complement count, both unit bounds, singleton and absent-label boundaries, and rejection of empty covers or all-zero laws are explicit. The common abstract row family inherits the existing finite channel contraction, yielding two-sided output-event perturbation inequalities and the deterministic point-row equivalence. The binary error lower bound first establishes complete two-label count normalization and complement identities, then derives the additive finite inequality via the existing TV event upper bound. The final result is oneRatio <= error(P,a)+error(Q,b)+TV(P,Q), stated via RatioLE and its exact cross-multiplied form. No infinite-family minimax or real analytical limit is claimed.

## Obligation map

| Obligation | Candidate endpoints | Boundary |
| --- | --- | --- |
| D01 | FiniteDecisionLaws.scaledAtomsOccurrence, scaledAtomsCover, channelAtomsLabelCover, ruleOutputCover, ruleOutputMass, ruleOutputEventScore | Actual normalized output construction and complete raw label cover. |
| D02 | FiniteDecisionLaws.labelSuccessCount, labelSuccessErrorCounts, labelErrorCount, labelSuccessError, labelSuccessBounds, labelErrorBounds, labelProbabilitySumCount, labelMassUnit, labelCountNormalization, labelProbabilityNormalization, ruleLabelCountNormalization, ruleLabelProbabilityNormalization, labelZeroSuccess, ruleOutsideLabelZero, noEmptyLabelCover, noZeroWeightLaw, singletonCount, singletonSuccess, singletonError | Derived exact count and probability normalization, complement, unit bounds and boundary cases. |
| D03 | FiniteDecisionLaws.ruleSuccessScore, ruleEventPerturbation, ruleSuccessPerturbation, ruleErrorPerturbation, deterministicRuleAgreement | Actual finite probability and score interpretation, two-sided TV perturbation and point-row law agreement. |
| D04 | BinaryDecisionBounds.binaryKeysDistinct, binaryCountNormalization, binarySuccessNormalization, binaryErrorIdentities, binaryLawErrorBound, binaryRuleNormalization, binaryRuleErrorBound, binaryRuleErrorCrossBound | Complete two-label normalization, errors on their own labels and finite error lower bound. |

The full historical score-count correspondence, finite common-reference k-label bound, uniform-law equality witness and finite rational-grid illustrations remain D05–D08 in 11C.2. Analytical convergence and infinite-family minimax results remain Batch 15. No application-specific inference, operational decision procedure, real-data evaluation or deployment is included.

## Exact named audit inventory

- FFBBP.FiniteDecisionLaws.scaledAtomsOccurrence
- FFBBP.FiniteDecisionLaws.scaledAtomsCover
- FFBBP.FiniteDecisionLaws.channelAtomsLabelCover
- FFBBP.FiniteDecisionLaws.ruleOutputCover
- FFBBP.FiniteDecisionLaws.ruleOutputMass
- FFBBP.FiniteDecisionLaws.ruleOutputEventScore
- FFBBP.FiniteDecisionLaws.labelSuccessCount
- FFBBP.FiniteDecisionLaws.labelSuccessErrorCounts
- FFBBP.FiniteDecisionLaws.labelErrorCount
- FFBBP.FiniteDecisionLaws.labelSuccessError
- FFBBP.FiniteDecisionLaws.labelSuccessBounds
- FFBBP.FiniteDecisionLaws.labelErrorBounds
- FFBBP.FiniteDecisionLaws.labelProbabilitySumCount
- FFBBP.FiniteDecisionLaws.labelMassUnit
- FFBBP.FiniteDecisionLaws.labelCountNormalization
- FFBBP.FiniteDecisionLaws.labelProbabilityNormalization
- FFBBP.FiniteDecisionLaws.ruleLabelCountNormalization
- FFBBP.FiniteDecisionLaws.ruleLabelProbabilityNormalization
- FFBBP.FiniteDecisionLaws.labelZeroSuccess
- FFBBP.FiniteDecisionLaws.ruleOutsideLabelZero
- FFBBP.FiniteDecisionLaws.noEmptyLabelCover
- FFBBP.FiniteDecisionLaws.noZeroWeightLaw
- FFBBP.FiniteDecisionLaws.singletonCount
- FFBBP.FiniteDecisionLaws.singletonSuccess
- FFBBP.FiniteDecisionLaws.singletonError
- FFBBP.FiniteDecisionLaws.ruleSuccessScore
- FFBBP.FiniteDecisionLaws.ruleEventPerturbation
- FFBBP.FiniteDecisionLaws.ruleSuccessPerturbation
- FFBBP.FiniteDecisionLaws.ruleErrorPerturbation
- FFBBP.FiniteDecisionLaws.deterministicRuleAgreement
- FFBBP.BinaryDecisionBounds.binaryKeysDistinct
- FFBBP.BinaryDecisionBounds.binaryCountNormalization
- FFBBP.BinaryDecisionBounds.binarySuccessNormalization
- FFBBP.BinaryDecisionBounds.binaryErrorIdentities
- FFBBP.BinaryDecisionBounds.binaryLawErrorBound
- FFBBP.BinaryDecisionBounds.binaryRuleNormalization
- FFBBP.BinaryDecisionBounds.binaryRuleErrorBound
- FFBBP.BinaryDecisionBounds.binaryRuleErrorCrossBound

## Regression contract and disposition

Six new exact Fraction methods cover label-contract rejection and raw occurrence closure, normalized label probabilities and complements including singleton/zero weights, independent rational mixture score identity, two-sided event perturbation, deterministic point-row agreement, and the finite binary error lower bound on small abstract laws. These are numerical witnesses, not universal proofs. The original 40-group historical denominator is unchanged.

SUBMITTED — 38 new named candidate declarations (30 finite law and 8 binary bound), 559 required exact empty-axiom reports, 83 Python regression methods. All 521 prior audit entries and 77 methods preserved; existing foundation modules, lockfile, toolchain and frozen RC1 unchanged. Require successful native build, all exact named empty-axiom reports, all regression methods, actual downloaded archive SHA-256 and CRC, exact report and manifest identity, tested tree versus merge equality, retained failed evidence, main replay and scope reconciliation before D01–D04 acceptance. No new axioms or relaxed policy.

## R1 repair, observed acceptance and merge — 2026-12-01

Initial head 287b1b5acac323eb88e3b5db04538bdd7205a590, [run 46539623167](https://github.com/HMarcusWH/FFBBP/actions/runs/46539623167): all 83 Python methods passed; four elaboration diagnostics at two sites in FiniteDecisionLaws (labelProbabilityNormalization and singletonSuccess); native compilation failed before the strict audit. R1 commit 7905a28fc3372814f1832bdf1688669286a0685f replaces the inferred arguments of ratioByComponents with explicit ratios at those two sites and at the analogous, preventively repaired binarySuccessNormalization site. Only the two new modules changed (20 insertions, three deletions); reversing the three exact substitutions recovered the original source contents. No public theorem statement, hypothesis, previously accepted foundation module, dependency or audit policy changed.

**ACCEPTED AND MERGED — D01–D04 in abstract finite rational probability scope.** [R1 run 46542439343](https://github.com/HMarcusWH/FFBBP/actions/runs/46542439343), Lean job 142284345278 and Python job 142284344714: 187 successful native build jobs, 559 distinct exact named empty-axiom reports, zero nonempty reports, 83/83 Python methods. All 521 prior ordered report lines exactly match the previously accepted 11B.2b main replay. Root-source audit order, hosted report and workflow names agree. No warnings in the two new modules; existing repository-wide maintenance warnings remain separate.

Three archives downloaded and verified directly using Python hashlib and zipfile in the working container. All SHA-256 digests match provider digests, all CRC checks pass, and all manifest members are byte-identical.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [Initial 15435673076](https://github.com/HMarcusWH/FFBBP/actions/runs/46539623167/artifacts/15435673076) | 2838 | ae279602a6213ba4d9013c2fec1453a4c31474a051165b1d79dd29daf97ed6d1 |
| [R1 15437595816](https://github.com/HMarcusWH/FFBBP/actions/runs/46542439343/artifacts/15437595816) | 12712 | 7ddf75fb3d00b8b258d028a0ff268c11ac2c837c280ad6492a5e71c20d305298 |
| [11B.2b main 15434303748](https://github.com/HMarcusWH/FFBBP/actions/runs/46537209125/artifacts/15434303748) | 12014 | 7512534a08e913568da2cbf218174185270077e2fafab6e14e2e4aa28d84e9f6 |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| Initial lean-build.log | 16636 | d43c7c9b19362c8576d0eb9838d6f8166d582598670b7f2e9f50c22c369e90f7 | c9dd82c166444580faf3bdea9931bc391f05b468 |
| R1 lean-smoke.log | 41031 | 0f26b67c3520262f9f5bc9ba4e58e769fadb53fb9783a16c0621eb34a080103d | 664c1d9c6ed15e15a3f0dffcc0df70453308ed35 |
| R1 lean-build.log | 67431 | c9a716accf235a91028dc81c032e77d873ca67681f41743d43cd233d8f58a325 | 256dbc7c20cc894291a4bd14bd9fdc71ff720c3d |

The initial ZIP has only manifest and build log; the R1 and prior-main archives contain all three expected members. Permanent [initial failed log](evidence/BATCH11C1_INITIAL_BUILD_LOG.txt) and [559-line R1 report](evidence/BATCH11C1_R1_AXIOM_REPORT.txt) were reconstructed from hosted logs and matched by Git blob to the downloaded member bytes. The earlier 521-line report is 9a3bfbd30de49ffde463abcddb9301b189e0d5bf; the successful prefix matches exactly.

Tested PR checkout 77ed73df1f8ae6dc40d70461ed41358f741e3d20, repaired candidate head and [PR #15](https://github.com/HMarcusWH/FFBBP/pull/15) merge 747a753022b354ee43db85fb27c002d1e26b54d3 share tree afebf1ba3388049a6b52c1537756505fd20db56d. Source blobs: FiniteDecisionLaws 87991a080852d08789bb40f717e5381b8a19394b, BinaryDecisionBounds 8425c52b35f41cacf8cd423d69f1a69dbedfee9d, root d147e56ce99cd6fcf3467bff1a9914d4f6112814, workflow a35d450e901dc181022d1a91528768e7008e9c6f, Python examples 5948a7c63819781faab44cd0a008af9097051cc1. Previously accepted modules, toolchain, manifest and frozen RC1 unchanged.

D01–D04 verified: complete raw label cover, actual output law, derived normalization and complement, bounded probabilities, finite two-sided perturbation and binary sum-of-errors inequality under its stated complete distinct two-label premises. This is a finite mathematical limitation, not a classifier or an infinite-family minimax result. The forty-group historical denominator is unchanged (518 extension declarations + 40 original scoped declarations + 1 smoke theorem). Main replay [46543910529](https://github.com/HMarcusWH/FFBBP/actions/runs/46543910529) passed and is reconciled. D05–D08 remain open, as do analytical limits, independent mathematical review and release decisions. Next [11C.2 plan](BATCH11C2_PLAN.md) after replay.

## Post-merge native replay — 2026-12-01 UTC

[Run 46543910529](https://github.com/HMarcusWH/FFBBP/actions/runs/46543910529) on merge 747a753022b354ee43db85fb27c002d1e26b54d3 passed 187 Lean build jobs, all 559 exact named empty-axiom reports, and 83/83 Python methods (jobs 142289464712 and 142289465176). [Main artifact 15437373916](https://github.com/HMarcusWH/FFBBP/actions/runs/46543910529/artifacts/15437373916) and R1 PR artifact 15437595816 were downloaded and checked directly with Python hashlib and zipfile. Both ZIP CRC checks passed with the three expected members. Replay archive 12711 bytes, SHA-256 664a73bd11268cdbbeaab594bce4c966e20841c62bcb5d90d9b979b40459fd12; PR archive 12712 bytes, SHA-256 7ddf75fb3d00b8b258d028a0ff268c11ac2c837c280ad6492a5e71c20d305298. Both match provider digests. Both exact report members are byte-identical (41031 bytes, SHA-256 0f26b67c3520262f9f5bc9ba4e58e769fadb53fb9783a16c0621eb34a080103d, Git blob 664c1d9c6ed15e15a3f0dffcc0df70453308ed35, 559 lines); both manifest members are byte-identical (3123 bytes, SHA-256 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a, Git blob d0d5afd6f802f8159255011089485e0806a64fc1). Replay build log 67433 bytes, SHA-256 f6faba607ff3909ac75db09e87a935c06f44999a1a7c0dbc8cb9219ec08a43f3, Git blob 4e02edfbcef8c33c33bc402f5f9ab494039801cd. The exact ordered hosted report matches the permanent report. D01–D04 closed in finite rational scope. Next 11C.2. Repeat hosted verification is not independent third-party checking.
