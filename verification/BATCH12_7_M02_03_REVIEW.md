# Batch 12.7 — M02.03 fixed periodic-word correspondence review

Date: 2026-12-03. Pinned source commit `e490707918fdd82a6c955cf071adee6c876fa443`. This is a separate documentary and exact-arithmetic review of the elementary textbook example flagged in [11D residual gaps](BATCH11D_RESIDUAL_GAPS.md). No new executable mathematics is added.

## Evidence

- [Public exposition, M02](https://github.com/HMarcusWH/FFBBP/blob/e490707918fdd82a6c955cf071adee6c876fa443/mathematics/FOUNDATIONS.md#L23-L29), blob e2926f1542b8809c64b177bd590aed36a5e2f9d5.
- [Original finite enumeration and theorem](https://github.com/HMarcusWH/FFBBP/blob/e490707918fdd82a6c955cf071adee6c876fa443/FFBBP.lean#L94-L119), blob 8691c52e51cde0f72de98aeb5ca8b93e3ebec3ca.
- [Original regression](https://github.com/HMarcusWH/FFBBP/blob/e490707918fdd82a6c955cf071adee6c876fa443/examples/abstract_counterexamples.py#L14-L24), blob e3d5d7528b51cf224d5511f4cfab49aeec50c0f8.
- [Batch 2 acceptance](ABSTRACT_BATCH2.md); [permanent report line 6](https://github.com/HMarcusWH/FFBBP/blob/e490707918fdd82a6c955cf071adee6c876fa443/verification/evidence/BATCH11D5_AXIOM_REPORT.txt#L6) confirms the exact existing endpoint FFBBP.AbstractExamples.m02_prefixCounts has no reported axiom dependencies.

The accepted Lean statement fixes the phase singles and pairs, establishes the length of the phase and fair triple enumerations, and compares the occurrences of 000. The surrounding normalized probability interpretation assumes uniformly selected phase and independent fair bits, respectively. The original theorem does not itself quantify over normalized Law objects.

## Exact textbook calculation

For the uniformly chosen phase of the repeating word 0011, the four one-symbol outcomes are 0, 0, 1, 1; the adjacent pairs are 00, 01, 11, 10. Consequently each one-symbol probability is 1/2 and each two-symbol probability is 1/4. The independent fair-bit experiment has these same probabilities. At length three, the periodic experiment never produces 000, whereas the independent fair-bit experiment assigns it probability 1/8.

A fresh local Python calculation was executed using only the standard-library Counter, product and Fraction, enumerating the four cyclic phases and the independent binary words at lengths one, two and three. The run asserted normalized totals at each length, equality of all one- and two-symbol probabilities and the stated 000 difference. It exited successfully. This was an independent arithmetic recalculation of the fixed example, not execution of the full existing regression source or a Lean compilation.

| Horizon | Result |
| --- | --- |
| 1 | Each outcome has probability 1/2 in both experiments. |
| 2 | Each outcome has probability 1/4 in both experiments. |
| 3 | P(000)=0 for the periodic phase experiment; Q(000)=1/8 for independent fair bits. |

## Disposition

The separately flagged M02.03 **documentary arithmetic correspondence review is complete**. The elementary prose interpretation agrees with the existing count theorem and the fresh exact calculation under its declared weighting assumptions. The named Lean endpoint remains accepted exactly as before. No new normalized Law-level declaration has been established by this review. A formal correspondence beyond the original count statement remains unverified; this is not a new structural theorem, an independent third-party mathematical review, or evidence of any application.

Do not retroactively enlarge the previous twelve-group closure to thirteen, alter the nine-group 11D.6 classifications, or claim the remaining structural/analytical obligations have been discharged. The 794-report strict baseline, 111 historical regression methods, pinned dependencies, frozen RC1 and blocked independent Lean reproduction remain unchanged.

**Disposition: separate fixed-example documentary review PASS; original kernel-checked count scope retained.**
