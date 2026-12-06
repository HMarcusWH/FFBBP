# Batch 12.18 — normalized midpoint sharpness (M10.01)

Pinned parent: `9ba758f5e9ba75984053a552db8deee13258fc85`. Entry: reconciled Batch 12.17 (831 named exact empty-axiom reports, 117 regression methods, 198 native build jobs). This candidate establishes the normalized finite rational expectation correspondence for the historical M10.01 constant midpoint on the doubled nonnegative integer grid. The midpoint is represented by the actual constant pushforward of a positive finite law, with original weights retained. The candidate uses the existing historical squared-distance identities and the accepted constant-expectation and pushforward-expectation theorems. No estimator, decision algorithm, or operational application is introduced.

## Candidate statements

- `FFBBP.FiniteMidpointSharpness.constantMidpointNumerators`
- `FFBBP.FiniteMidpointSharpness.midpointExpectedNumerators`
- `FFBBP.FiniteMidpointSharpness.quarterInteger`
- `FFBBP.FiniteMidpointSharpness.normalizedMidpointSharpness`
- `FFBBP.FiniteMidpointSharpness.midpointEqualSquaredExpectations`

The first two declarations transport the historical squared-distance equalities to constant expectations and to the actual midpoint pushforward law. The third checks exact multiplication by one quarter. The fourth proves that the expected squared distances in original coordinate units are both equal to the squared endpoint gap divided by four, and the fifth states their equality directly. Rational equivalence is RatioEq, not record equality. The arbitrary real-valued midpoint theorem and the separate normalized M01.03 lower bound for nonconstant finite laws remain open; the latter is needed to combine this equality with the lower bound within the normalized representation.

## Acceptance

- Strict native build, all 836 exact named empty-axiom reports in matching root/workflow order, all 118 Python regression methods.
- Preserve the exact prior 831-report prefix, prior source statements and proof bodies, pinned dependencies, frozen RC1, and all historical evidence.
- Verify artifact bytes, tested source identity, merge and main replay before promoting acceptance.

A fresh isolated execution of the new Python method under Python 3.13.5 passed (one method, 289 ordered endpoint pairs times three positive-weight source lists, 867 subcases, including equal endpoints, reversed endpoints, zero weights, repeated labels and half-integer midpoints). The tested method is 1,078 ASCII bytes, SHA-256 `37eef38454a0849207c7568a9a76436c3c56d58fd7f499c10ba5a0ce4b13952a`, FNV-1a 64-bit `bff1e628bdaa3b80`; the appended source matches the length and FNV checksum. This is not a full-suite or Lean execution. Static checks confirm that removing the added module import, ordered audit commands, workflow inventory/count changes and appended method recovers the predecessor source bytes exactly.

**Initial candidate status (superseded by the final acceptance below): native verification pending.** Local Lean/Lake/Elan unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.

## Final acceptance — 2026-12-06

**Accepted, merged and main replay reconciled within the normalized constant midpoint scope only.** [PR #32](https://github.com/HMarcusWH/FFBBP/pull/32) passed [PR run 47588853878](https://github.com/HMarcusWH/FFBBP/actions/runs/47588853878) and merged at `fe63cdf3e25834da9f01a1a16f5eacd4dc384acb`. [Main run 47653258861](https://github.com/HMarcusWH/FFBBP/actions/runs/47653258861) passed both jobs: 836 unique exact named empty-axiom reports, 118 regression methods and 199 native build jobs. Main Python job 146093839793 ran 118 tests in 1.716 s (OK), including the normalized midpoint regression; Lean job 146093840065 completed 199 build jobs. Root and workflow ordered audit inventories agree at 836 names. Existing nonblocking compiler warnings remain (54 warning entries in the main Lean log).

The candidate `21b8c2662b438237fab202e5a724cd048b8da838`, tested merge preview `d6047a993d833e162aa57d5311a6c3bdc42f942a`, and actual merge commit have identical tree SHA `f7b51fc875d7333e25700fcb6aa52e64a6fcfcae`. The following three original archives were downloaded, SHA-256 rehashed, CRC checked, and compared in the working container.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.17 main 15958556541 | 17581 | 71867b0cec4da84b1b7a60521644f1fdfb749a802539ab360ccbd2d7aa81c856 |
| Batch 12.18 PR 15962188826 | 17736 | 9039b3c7c8cd42b003aadc8b869fb380f3fdcfee11bfd03eccd0da511816cc07 |
| Batch 12.18 main 15990826610 | 17739 | 60d1e91aa54076a2a6f952e14315de7657a56876d0cf6b89fc4e5daad9c09668 |

All manifests are byte-identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`; Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). PR and main smoke reports are identical (64,049 bytes; SHA-256 `6ffbffed2dea42a3debd9a03e0ab27e9f181ee526826361e6d84bab8af291c99`; Git blob `3479e0a8069790674a97e25a4de1e080df7b3dc7`). The prior 63,609-byte, 831-line report is the exact byte prefix. The [permanent report](evidence/BATCH12_18_AXIOM_REPORT.txt) matches the archived bytes by Git blob identity. Both new build logs report successful 199-job completion.

The five new propositions establish normalized finite rational constant midpoint expectation equality, not the general real midpoint result or a lower-bound theorem for arbitrary laws. No prior proof body, dependency, foundational policy, historical review disposition, frozen RC1, licensing or release authorization is changed. Independent native reproduction, external mathematical review and broader analytical obligations remain open.
