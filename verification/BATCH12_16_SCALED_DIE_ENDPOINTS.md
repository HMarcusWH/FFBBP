# Batch 12.16 — normalized scaled dice endpoints (M13.03)

Pinned parent: `a27bd494d8e0f558c7400a1bb938c9cf9137ee3b`. Entry: reconciled Batch 12.15 (817 exact named empty-axiom reports, 115 tests, 198 native build jobs). This candidate bridges the existing M13.03 count-grid theorem and the accepted m = 1 normalized textbook examples to their arbitrary positive integer rescalings. It concerns only the declared two six-face endpoint probability laws. The unrestricted family and real interval theorem of M13.02, general identified-set theory, and applied inference are not established by these statements.

## Candidate statements

- `FFBBP.ScaledDieEndpointExample.scaledHistoricalRows`
- `FFBBP.ScaledDieEndpointExample.scaledMasses`
- `FFBBP.ScaledDieEndpointExample.scaledLawAgreement`
- `FFBBP.ScaledDieEndpointExample.scaledFaceTwo`
- `FFBBP.ScaledDieEndpointExample.scaledEvenProbabilities`
- `FFBBP.ScaledDieEndpointExample.normalizedEndpointValues`
- `FFBBP.ScaledDieEndpointExample.scaledQuarterExcluded`

The first two declarations check the exact historical rows and common total mass 2m. The third reuses the already accepted constructive rescaleAgreement theorem to preserve every Boolean-event probability (including every individual face probability). The next two establish face-two probabilities zero and one half, and fair parity. The sixth characterizes the two normalized probability values in both directions for every positive integer m, with equality of rational values expressed by RatioEq. The seventh excludes the interior value one quarter. The two-law restriction is explicit, rather than a claim about arbitrary six-face laws.

## Acceptance

- Strict native build, all 824 exact named empty-axiom reports in matching root/workflow order, all 116 Python regression methods.
- Preserve the exact prior 817-report prefix, prior source statements and proof bodies, pinned dependencies, frozen RC1, and all historical evidence.
- Verify artifact bytes, tested source identity, merge and main replay before promoting acceptance.

A fresh isolated execution of the new Python method under Python 3.13.5 passed (one method; 64 positive scales, 4,224 rational-grid membership checks, exact row/normalization/parity/endpoint identities). The tested method is 1,022 ASCII bytes, SHA-256 `4d0b608d66df01f95eda411f2845b00630089c8c9af58328499fac9e9333c73b`, FNV-1a 64-bit `d6b41ce353ebe9d2`; the appended source matches the length and FNV checksum. This is not a full-suite or Lean execution. Static checks confirm that removing the added namespace, ordered audit commands, workflow inventory/count changes and appended method recovers the predecessor source bytes exactly.

**Initial candidate status (superseded by the final acceptance below): native verification pending.** Local Lean/Lake/Elan unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.

## Final acceptance — 2026-12-05

**Accepted, merged and main replay reconciled within the normalized two-endpoint textbook scope only.** [PR #30](https://github.com/HMarcusWH/FFBBP/pull/30) passed [PR run 47523857696](https://github.com/HMarcusWH/FFBBP/actions/runs/47523857696) and merged at `f01ddf775af831209dde0560c70e10fa2b6b3101`. [Main run 47548307698](https://github.com/HMarcusWH/FFBBP/actions/runs/47548307698) passed both jobs: 824 unique exact named empty-axiom reports, 116 regression methods and 198 native build jobs. Main Python job 145761910032 ran 116 tests in 1.210 s (OK), including the scaled-die endpoint method; Lean job 145761909780 completed 198 build jobs. Root and workflow ordered audit inventories agree at 824 names. Existing nonblocking compiler deprecation and linter warnings remain.

The candidate `de94ecd5ca8cbafce0d6f81f90c2cc2dc99f1573`, tested merge preview `7d8ad948e1ed06f803cb53c3d4105257a7177267`, and actual merge commit have identical tree SHA `aa6b52bbff489a0ea233eec2e4e34888747ea09b`. The following three original archives were downloaded, SHA-256 rehashed, CRC checked, and compared in the working container.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.15 main 15934115476 | 17326 | d7d7760090201799ddd9346fa585c3825b2ba2920bb7cc6ff09b259c15f5f594 |
| Batch 12.16 PR 15934606167 | 17451 | 5d0fd696bd69f990d79f8a01de49202a4498983c1131b02cf01742319e3f750f |
| Batch 12.16 main 15944837861 | 17444 | 5619014b7709dda5c06f6115dd287d41c0852059787503f290fdf987fa02f327 |

All manifests are byte-identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`, Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). PR and main smoke reports are identical (63,059 bytes; SHA-256 `0c7f9417303f13f4da176486dc9c87a8a31d5ec185a1229c851c0fe906a2a60a`; Git blob `9394858239ca5d9312f34a33ece53fe836edc0cd`). The prior 62,480-byte, 817-line report is the exact byte prefix. The [permanent report](evidence/BATCH12_16_AXIOM_REPORT.txt) matches the archived bytes by Git blob identity. Both new build logs report successful 198-job completion.

The seven added propositions establish the normalized correspondence for the declared two six-face endpoint distributions at every positive integer scale, not a general identified-set theorem. No prior proof body, dependency, foundational policy, historical review disposition, frozen RC1, licensing or release authorization is changed. Independent native reproduction, external mathematical review and broader analytical obligations remain open.
