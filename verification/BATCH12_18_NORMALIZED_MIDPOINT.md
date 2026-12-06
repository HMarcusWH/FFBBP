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

**Status: proof candidate only; native verification pending.** Local Lean/Lake/Elan unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.
