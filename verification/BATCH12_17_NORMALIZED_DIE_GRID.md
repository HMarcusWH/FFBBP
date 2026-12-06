# Batch 12.17 — normalized six-face dice grid (M13.02)

Pinned parent: `86d73529d1ca30fbdc467276e0f46a0d1894657b`. Entry: reconciled Batch 12.16 (824 exact named empty-axiom reports, 116 tests, 198 native build jobs). This candidate bridges the existing M13.02 textbook count-grid theorem to its normalized finite rational probability representation. Historical six-face records are represented by odd-then-even weighted rows, once per face, including zero weights. For positive m and fair parity, total weight is 2m. The candidate concerns only this explicitly declared denominator-2m rational grid, not a real interval theorem, a general identified-set method, or an operational application.

## Candidate statements

- `FFBBP.NormalizedDieGridExample.gridMassAccounting`
- `FFBBP.NormalizedDieGridExample.gridEvenCount`
- `FFBBP.NormalizedDieGridExample.gridFaceTwoCount`
- `FFBBP.NormalizedDieGridExample.gridTotal`
- `FFBBP.NormalizedDieGridExample.gridParity`
- `FFBBP.NormalizedDieGridExample.gridFaceTwoRatio`
- `FFBBP.NormalizedDieGridExample.normalizedGridValues`

The first four declarations establish actual row mass, even-event count, face-two count and total mass. The fifth and sixth prove fair parity and the face-two normalized ratio. The seventh uses the previously accepted historical count-grid characterization to prove both directions of membership for a normalized value u/(2m), with equality of rational values expressed by RatioEq and the exact fixed-grid criterion u ≤ m. No probability result about unrestricted real-valued laws is asserted.

## Acceptance

- Strict native build, all 831 exact named empty-axiom reports in matching root/workflow order, all 117 Python regression methods.
- Preserve the exact prior 824-report prefix, prior source statements and proof bodies, pinned dependencies, frozen RC1, and all historical evidence.
- Verify artifact bytes, tested source identity, merge and main replay before promoting acceptance.

A fresh isolated execution of the new Python method under Python 3.13.5 passed (one method; all 4,916 odd/even composition pairs for m = 1 through 8, 80 explicit grid membership checks, exact row/normalization/parity/face-two identities and set equality). The tested method is 1,062 ASCII bytes, SHA-256 `c4cc85bb3013b7cf8ffcd02dd6e5a5cb790fb603ac908eb984b65b5c772e77a6`, FNV-1a 64-bit `6d249873183ce4cb`; the appended source matches the length and FNV checksum. This is not a full-suite or Lean execution. Static checks confirm that removing the added namespace, ordered audit commands, workflow inventory/count changes and appended method recovers the predecessor source bytes exactly.

**Initial candidate status (superseded by the final acceptance below): native verification pending.** Local Lean/Lake/Elan unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.

## Final acceptance — 2026-12-06

**Accepted, merged and main replay reconciled within the normalized six-face rational-grid scope only.** [PR #31](https://github.com/HMarcusWH/FFBBP/pull/31) passed [PR run 47567100224](https://github.com/HMarcusWH/FFBBP/actions/runs/47567100224) and merged at `c851a511c1c674d03a952bb4f9562a93435779a5`. [Main run 47580263898](https://github.com/HMarcusWH/FFBBP/actions/runs/47580263898) passed both jobs: 831 unique exact named empty-axiom reports, 117 regression methods and 198 native build jobs. Main Python job 145862866070 ran 117 tests in 0.912 s (OK), including the normalized dice-grid regression; Lean job 145862865811 completed 198 build jobs. Root and workflow ordered audit inventories agree at 831 names. Existing nonblocking compiler deprecation and linter warnings remain.

The candidate `219b59ac56ee13962ccad74dbcceb2b88107da95`, tested merge preview `4011940b5d2053ce25321ec1342ec13be10517fa`, and actual merge commit have identical tree SHA `bf026538aebb0ada42af99317f352b717175b02f`. The following three original archives were downloaded, SHA-256 rehashed, CRC checked, and compared in the working container.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.16 main 15944837861 | 17444 | 5619014b7709dda5c06f6115dd287d41c0852059787503f290fdf987fa02f327 |
| Batch 12.17 PR 15955474626 | 17581 | a9d35b9b4aeae551a430d27d8965b9bcfd03079ec103cbae96007b361c3355ed |
| Batch 12.17 main 15958556541 | 17581 | 71867b0cec4da84b1b7a60521644f1fdfb749a802539ab360ccbd2d7aa81c856 |

All manifests are byte-identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`, Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). PR and main smoke reports are identical (63,609 bytes; SHA-256 `db893c331362a08920306cea70aa35c7a68688a04011eacc01af0b22cff2a5f4`; Git blob `6f607f594f25fbbbbf1b077ad66a54e1f1ac6775`). The prior 63,059-byte, 824-line report is the exact byte prefix. The [permanent report](evidence/BATCH12_17_AXIOM_REPORT.txt) matches the archived bytes by Git blob identity. Both new build logs report successful 198-job completion.

The seven added propositions establish normalized correspondence only for the declared six-face rational grid. No general identified-set or real interval theorem is asserted. No prior proof body, dependency, foundational policy, historical review disposition, frozen RC1, licensing or release authorization is changed. Independent native reproduction, external mathematical review and broader analytical obligations remain open.
