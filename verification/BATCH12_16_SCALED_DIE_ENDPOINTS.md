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

**Status: proof candidate only; native verification pending.** Local Lean/Lake/Elan unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.
