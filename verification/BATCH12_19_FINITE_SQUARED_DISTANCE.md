# Batch 12.19 — finite normalized squared-distance inequality (M01.03)

Pinned parent: `0918ded5e4c188df16a9b0909410d881d13d480f`. Entry: reconciled Batch 12.18 (836 named exact empty-axiom reports, 118 regression methods, 199 native build jobs). This standalone textbook candidate transports the historical count inequality into the existing normalized finite rational expectation representation. The same positive-mass law is explicitly shared; coordinates are natural numbers. The proof does not derive shared-law equality from observation assumptions, introduce an inference procedure, or establish a real-valued or measure-theoretic result.

## Candidate statements

- `FFBBP.FiniteSquaredDistance.massCorrespondence`
- `FFBBP.FiniteSquaredDistance.squaredDistanceNumeratorCorrespondence`
- `FFBBP.FiniteSquaredDistance.squaredDistanceBoundOfCounts`
- `FFBBP.FiniteSquaredDistance.normalizedSquaredDistanceLowerBound`

The first two declarations relate the existing list recursions for mass and weighted squared distance to finite-law mass and weighted integration. The third transports the count inequality through exact cross multiplication with the positive denominators. The fourth applies the existing M01.03 count theorem to a single finite law and establishes that at least one of the two normalized squared distances is at least the squared endpoint gap divided by four. The historical M10.01 midpoint identity is unchanged. No common doubled-grid sharpness theorem combining the two results, real-valued estimator theorem, or observation-law construction is claimed in this batch.

## Acceptance

- Strict native build, all 840 exact named empty-axiom reports in matching root/workflow order, all 119 Python regression methods.
- Preserve the exact prior 836-report prefix, prior source statements and proof bodies, pinned dependencies, frozen RC1, and all historical evidence.
- Verify artifact bytes, tested source identity, merge and main replay before promoting acceptance.

A fresh isolated execution of the new Python method under Python 3.13.5 passed (one method; 49 ordered endpoint pairs times 63 positive-mass three-weight configurations, 3,087 inequality cases, plus 25 integer midpoint pairs). The tested method is 1,157 ASCII bytes, SHA-256 `b683a0db58a4442001c314f4f61f5d853c37325faed3448a6610d990b1540e9e`, FNV-1a 64-bit `923168a1de2454ce`; the appended source matches the length and FNV checksum. This is not a full-suite or Lean execution. Static checks confirm that removing the added module import, ordered audit commands, workflow inventory/count changes and appended method recovers the predecessor source bytes exactly.

**Initial candidate status (superseded by the final acceptance below): native verification pending.** Local Lean/Lake unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.

## Final acceptance — 2026-12-06

**Accepted, merged and main replay reconciled within the finite natural-coordinate shared-law scope only.** [PR #33](https://github.com/HMarcusWH/FFBBP/pull/33) passed [PR run 47657389305](https://github.com/HMarcusWH/FFBBP/actions/runs/47657389305) and merged at `65f2abda689cf015df33383528ddd15e4f2dff58`. [Main run 47666762984](https://github.com/HMarcusWH/FFBBP/actions/runs/47666762984) passed both jobs: 840 unique exact named empty-axiom reports, 119 regression methods and 200 native build jobs. Main Python job 146136400810 ran 119 tests in 1.226 s (OK), including the new method; Lean job 146136400982 completed 200 build jobs. Ordered root/workflow audit inventories agree at 840 names. Existing nonblocking compiler warnings remain (54 warning entries in the main Lean log).

Candidate `9806b236c920e8dbe70190235e57157bea9fc6f5` and tested PR merge preview `5cba11cbdc52cee6cdf05da3e6aac134725d5c7a` have tree `a06df83888f7229a32666676f030adfc98389d07`. The actual merge has tree `ebb3aa20ef4cbdb116d57f6e80af4af85d0d0d4a`. Direct comparison of candidate and merge identifies only README.md, archive-index/G63_G149_CROSSWALK.csv, verification/G63_G149_BUILD_PLAN.md and verification/REMAINING_BUILD.md, inherited from intervening documentation commit `6026b4923aa5a1557dae258d1967a7b7bb52b53a`. All executable source and dependency files match the tested candidate; the separate native main replay validates the actual merged source.

The following three original archives were locally rehashed, CRC checked and compared.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.18 main 15990826610 | 17739 | 60d1e91aa54076a2a6f952e14315de7657a56876d0cf6b89fc4e5daad9c09668 |
| Batch 12.19 PR 15994410967 | 17834 | e9957bf9a61001ca1042d7b1f0e40d5e6e59c0b9ac0991ac7a6fa92f6ba3cca5 |
| Batch 12.19 main 15996632755 | 17864 | df2489157473cf8323b40ea8ace3df79466616bb77d313475e2d8e8a94dfad89 |

All manifests are identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`; Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). PR and main reports are identical (64,412 bytes; SHA-256 `bba2092c53926e9260e6280f6d806281fa54b3d86f42c6a6b747a68c5cda5321`; Git blob `3da37f64b9b61b9f8d559dd423766f79f1623436`). The previous 64,049-byte, 836-line report is the exact byte prefix. The [permanent report](evidence/BATCH12_19_AXIOM_REPORT.txt) matches the archived bytes by Git blob identity. Both new build logs report successful 200-job completion.

This establishes the four stated finite rational propositions, not the general real-valued inequality, derivation of the shared-law premise, or the common doubled-coordinate sharpness theorem. No prior proof body, dependency, foundational policy, historical review disposition, frozen RC1, licensing or release authorization is changed. Independent native reproduction, external mathematical review and broader analytical obligations remain open.
