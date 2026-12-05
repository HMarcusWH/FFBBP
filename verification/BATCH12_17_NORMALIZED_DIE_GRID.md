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

**Status: proof candidate only; native verification pending.** Local Lean/Lake/Elan unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.
