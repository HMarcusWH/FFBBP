# Abstract mathematics — ninth formalization batch

Date: 2026-11-30 (Europe/Stockholm). Stacked development work on [Batch 8 R1 repair](https://github.com/HMarcusWH/FFBBP/commit/5edbc939152d18a41a9bb1f2cf67aa7987309d63). The accepted main baseline remains Batch 7 R1 (31/40 statement groups). The Batch 8 R1 workflow 46331802736 was queued at preparation. The Batch 9 PR deliberately includes the repaired Batch 8 source until PR #4 is accepted and merged; the two acceptance decisions remain separate.

## Frozen targets

The new reusable `FFBBP/Foundations/StatisticalLimits.lean` module reuses privately copied constructive arithmetic helpers and the finite weighted-mass representation. No analytic probability law or global axioms are introduced. These are scoped partial formalizations, not complete proofs of the asymptotic results.

| Group | Candidate in FFBBP.StatisticalLimits | Exact proposition and limitation |
| --- | --- | --- |
| M07.02 | m07_misspecifiedGrowthCounts | For arbitrary natural head count h, tail count t and k with h <= 3k and t >= 2k, prove positive denominators and the cross-multiplied likelihood-ratio bound (3/4)^h * 2^t >= (27/16)^k. This is a finite sufficient count criterion for growth; the strong law, normalized log limit, analytic exponential divergence, and posterior convergence are not proved. |
| M11.02 | m11_binaryCommonLimitBound | For two common-law correct-assignment counts summing to d>0 and label-wise perturbed counts bounded above by the common counts plus eps (and by d), one error count satisfies the cross-multiplied bound error/d >= 1/2 - eps/d. Uniform-guess correct/error unit counts normalize to two. The theorem assumes score perturbation; Bernoulli product TV convergence, the TV-to-score estimate and the limiting uniform minimax theorem remain prose. |
| M12.01 | m12_commonLimitScoreBound | For any nonempty finite list of common and perturbed correct-assignment counts, common totals d>0 and the same label-wise perturbation premise, construct a label whose scaled correct count is <= d+k*eps and whose error count satisfies error/d >= 1-1/k-eps/d. Uniform-guess numerators 1 and k-1 sum to k. No analytic limit or TV-to-score theorem is asserted. |
| M12.02 | m12_threeLabelBound | Three-label specialization of the score bound, strict opposite-side separation from the neutral midpoint on the stipulated positive rational grid, and normalized uniform-guess counts 1 and 2. Actual Bernoulli-family product TV convergence, identification of the full population laws and minimax limit remain outside this finite theorem. |
| M15.02 | m15_coverageDiameterCounts | Four finite coverage cells with common positive total d and missed-inclusion bounds alpha, 2*alpha<d. The joint-inclusion cell consists of arbitrary weighted nonnegative diameter rows each at least g. Prove both-cell mass >= d-2*alpha and total diameter numerator >= (d-2*alpha)*g, allowing an additional nonnegative outside numerator. Common probability normalization and the asserted rowwise diameter bound are explicit premises; general measurable confidence sets, real/infinite diameters and probability-measure results remain prose. |

Five added Python Fraction methods independently check finite misspecified likelihood ratios, exhaustive small binary and three-label deterministic decision rules under actual rational Bernoulli product laws, finite k-label score bounds and finite coverage/diameter examples. They are bounded numerical checks, not a proof of arbitrary decision rules, convergence or continuous probability statements. All prior 24 methods are unchanged.

## Acceptance gate

SUBMITTED as stacked candidates. Require successful native compilation of the combined source, all 41 exact named axiom-free reports and all 29 Python tests; download and verify evidence and compare tested inputs. First close Batch 8 PR #4 and its independent evidence/merge gate. Then reconcile Batch 9 against accepted Batch 8 and verify the resulting merge. No acceptance-policy relaxation, new license, operational release, private source or original project-specific qualification.

If both batches pass, all 40 editorial statement groups will have corresponding scoped Lean evidence (30 L+T, 10 L-only). This will NOT mean every theorem or analytical implication in the prose has been formalized: the stated conditional premises and measure-theoretic/asymptotic gaps remain. Independent review and a library-wide audit remain open. The frozen 0.1.0-rc.1 candidate edition remains unchanged.
