# Batch 12.45E — empirical means and strong-law correspondence

Date: 2026-12-09. Analytical parent `bed878b3a7a464251409cf3ffb847e0ca66316a0`; strict main reference `3b52923af4164030ba4257a07b8255183ef4a452`. This is a standalone abstract mathematical review candidate, not an implementation or qualification of the original architecture.

## Scope and dependencies

The exact M11 section 4 and M15 section 2 statements were reread against the existing `MisspecifiedLimit.lean` and `SamplingDeviation.lean` proofs. The earlier fair-coin strong law and arbitrary-p finite variance/standard-deviation proofs are retained byte-for-byte. The new file uses the same real indicator convention and the pinned Mathlib `strong_law_ae_real` theorem. It does not reprove the strong law. All sample sizes in the new limit statement are prefixes of one sequence on one probability space, unlike the triangular-array deviation result.

| Historical residual | Proposed exact correspondence | Boundary |
| --- | --- | --- |
| M15.01 | Measurability and integrability of the indicator, exact expectation, count-to-real bridge, common marginal probability from identical distribution, positive-n empirical expectation, and arbitrary fixed-p almost-sure limit. | Finite expectation only requires equal marginal means. Almost-sure convergence uses pairwise independence and identical distribution of the measurable indicators. The population probability may be 0 or 1. No expectation claim at sample size zero. |
| A17 (M11 section 4) | Both directions of the historical fixed nonzero-bias coin example satisfy the corresponding eventual strict inequality, almost surely, by the general strong law. | The stipulated bias is fixed, in (0,1/4]. No uniform finite-sample guarantee or rate; the already-verified finite-horizon minimax impossibility is unchanged. |
| A19 (M15 section 2) | Actual measurable Fin 6 rolls, index i representing face i+1, and parity event {2,4,6}. Transfer independence and identical distribution through one common measurable indicator; instantiate exact expectation and the almost-sure limit for the even proportion. | A known mathematical parity map on the six faces. The probability of face two is a separate identified-set question, with prior evidence retained. No full hidden-law recovery or claim about other models. |

The measure and singleton measurability assumptions for Fin 6 are explicit. The new probability statements use the actual event probabilities under the probability measure. The finite mean identity and almost-sure limit are distinct statements.

## Evidence contract

- Candidate: [Batch12_45E.lean](Batch12_45E.lean), 12 named theorem declarations.
- Locally executed exact-rational fixture: three methods passed. 42 finite coin/sample-size combinations (including p=0,1), 128 fixed-limit neighborhood direction cases, 126 normalized six-face weight laws. These are arithmetic checks, not a proof or simulation of an almost-sure limit.
- Fixture SHA-256 `e08495bd9b863a6b22161030da95a538dc62ffc67597566c52caa97282f5b5ca`; Git blob `006131135225d95a45f94df98b11e18207a98d0d`.
- Hosted Lean replay must check the pinned compiler and dependency manifest, warning-as-error compilation, exact ordered named reports, and only the permitted conventional analytical dependencies. All new declarations are review-only. No observed native reports are asserted yet.
- Existing verified inventory: 1,102 strict root reports and 132 analytical project reports; 12 additional analytical candidates, not counted as verified before native replay and reconciliation.

After native verification, the three residual correspondence IDs require statement-level reconciliation in 12.46, not a blanket claim that all mathematics or original FFBBP obligations are complete. No private source text or locator, release authorization, strict promotion, independent attestation, or change to the original programme is included.

## First native replay and repair

The first hosted E replay, run 48357163832 at `8739b8507c6ba4efc2b9dc2f28e5bff5f3e3b547`, failed its native gate after the exact-rational fixture passed. The count-bridge proof elaborated a coercion inside the indicator rather than on its natural-number value. The preimage proof had an unused simplification argument under warning-as-error. The repair explicitly casts the natural-valued indicator result with `Nat.cast` and removes the unused argument. All twelve theorem statements, hypotheses, fixture bytes and dependency policy are unchanged. The original failed run is retained as negative evidence; the repaired revision requires a successful native replay before admission.
