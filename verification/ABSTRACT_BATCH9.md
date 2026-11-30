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

## R1 elaboration repair — 2026-11-30

[Initial combined CI run 46332428994](https://github.com/HMarcusWH/FFBBP/actions/runs/46332428994): Python job 141565065451 passed all 29 methods. Lean job 141565065221 failed to synthesize the implicit cancellation factor k and exponent n at StatisticalLimits.lean:199; the corresponding unsolved goal was reported at line 181. The 41-name audit was skipped. No additional compiler failure was reported.

The failed-build [artifact 15338308490](https://github.com/HMarcusWH/FFBBP/actions/runs/46332428994/artifacts/15338308490) was downloaded and locally rehashed: 1843 bytes, SHA-256 `c63c52dd1d444fd8a636da3e51b4fc5ba5924dbdc38eaf6f28905294520fe27b`, matching provider. ZIP CRCs passed; the two members are lake-manifest.json and lean-build.log (no compiler report because the audit was skipped). Manifest Git blob matches d0d5afd6f802f8159255011089485e0806a64fc1 (nine packages). Build log: 3440 bytes, SHA-256 `e995683f01f04870c78ca42710c0ed4238f269d78c789220f956c9202ccb11ac`, preserving the diagnostics.

R1 supplies the typed intermediate proof `have hpos : 0 < (4 : Nat) ^ u := Nat.pow_pos (by decide)` and passes hpos to cancelMulRight. Reversing this exact proof-body substitution recovers the original StatisticalLimits.lean blob ca81df77d36bf744901874fd51f19d4c6568e662. All five public propositions and every other proof body, the 29 Python methods, dependency pins and 41-name strict audit are unchanged.

Batch 8 has now been accepted and merged, with the 36-name main replay independently rehashed and reconciled at 0c7cb61904905f5de0e7a79454738c5261daf8c9. This R1 branch integrates that accepted main tree and preserves all its inventory and evidence records. Only the Batch 9 executable changes and its scoped submission status/register are overlaid; the current accepted inventory is 35/40 (25 L+T, 10 L-only, 5 P). Fresh native verification, all 41 exact axiom-free reports, all 29 tests and evidence reconciliation are still required before merging PR #5. No theorem weakening, policy exception or release authorization.

## Observed R1 acceptance and merge — 2026-11-30

**ACCEPTED — exact scoped propositions, strict zero-axiom gate passed.** [Run 46336521352](https://github.com/HMarcusWH/FFBBP/actions/runs/46336521352) on R1 head a3068adee328a99d84cc216598d368d68697dd26 passed both jobs. Lean job 141578009955: Lean 4.35.0, 164 successful build jobs, all 41 named axiom-free reports; no nonempty axiom report. Python job 141578009683: 29/29 under Python 3.14.4. No statement change or policy relaxation.

| Tested input | Git blob SHA |
| --- | --- |
| FFBBP.lean | 7e55026712e16735336bc1b79d362e65369be3f5 |
| FFBBP/Foundations/Structural.lean | eea2612c1545242c695249d6da2b517e42672f99 |
| FFBBP/Foundations/FiniteProbability.lean | 64abcc74f2d279b0d0017595b8042046a0a22cf9 |
| FFBBP/Foundations/PrefixLaws.lean | eec550472181163872079f442816c8eb00048ebf |
| FFBBP/Foundations/StatisticalLimits.lean | 359838c41381028b0b5b3d38333c09a94d30e901 |
| .github/workflows/mathematics.yml | 52081e8e5e639076c6a8cba50c19d25293096557 |
| examples/abstract_counterexamples.py | 57645848bfc3c6c72afe0e52ce8f2a2d52cd2cef |
| lake-manifest.json | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-toolchain | a6aff065db2882c535684f8c5bcd4f16e9a23915 |
| lakefile.toml | 327357be180e0cfa63b36fe6e78ad8b1f45f7eb5 |

[Artifact 15340369288](https://github.com/HMarcusWH/FFBBP/actions/runs/46336521352/artifacts/15340369288) downloaded and independently rehashed in the local container: 2741 bytes, SHA-256 `a99560f79f58c157db7106131f52bd1e513295e3670687731d0978031e729676`, matching provider. ZIP CRCs passed, exactly three members present. Manifest contains nine package revisions, Git blob matches pinned lockfile. The compiler report is exactly the 41 expected lines.

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-smoke.log | 3219 | 8a756ff8c04a46f14b3ca6f7ee9a6e20f189e2333b4171ab0dcf1ad807d2afb3 |
| lean-build.log | 4904 | 0a0128b92810dcaef140fd069dcb76ec18cc7a741b2ca6302e931999fb99371f |

Exact report preserved at [BATCH9_R1_AXIOM_REPORT.txt](evidence/BATCH9_R1_AXIOM_REPORT.txt), Git blob `7e6ac451e89f7e426bb7bf932182d29dfc3a3527`, matched to the independently computed archive member Git blob. Tested checkout e8909b453017d1abce9ad26e1281f3447667270d, repaired head a3068adee328a99d84cc216598d368d68697dd26, and [main merge 364578697f0bc22913c422611890046405103f50](https://github.com/HMarcusWH/FFBBP/commit/364578697f0bc22913c422611890046405103f50) share tree `30cff5a4d1cb9a589eaf1364685313d6334d3fb8`. [PR #5](https://github.com/HMarcusWH/FFBBP/pull/5) merged. Main replay is a subsequent check.

Inventory: 40/40 scoped statement groups (30 L+T, 10 L-only, 0 P); sixteen sections with Lean evidence, fifteen with Python evidence; M17 synthesis. This closes the original group-coverage campaign only, not all analytical proof obligations. See [remaining build roadmap](REMAINING_BUILD.md). Frozen RC1 unchanged. No independent third-party reproduction, library-wide audit, license or operational release is granted.

## Post-merge native replay — 2026-11-30

[Main push run 46341210110](https://github.com/HMarcusWH/FFBBP/actions/runs/46341210110) on merge commit 364578697f0bc22913c422611890046405103f50 passed both jobs. Lean job 141593080925: Lean 4.35.0, 164 successful build jobs, all 41 distinct named axiom-free reports, no nonempty axiom report. Python job 141593081216: 29/29 methods passed under Python 3.14.4. The named report lines in the hosted logs matched the committed report exactly.

[Evidence artifact 15342412327](https://github.com/HMarcusWH/FFBBP/actions/runs/46341210110/artifacts/15342412327) was downloaded and locally opened and rehashed: 2747 bytes, SHA-256 `8295a546423f086432a2f0cab499f7c22dbbc57bc783aa2b88f4276ecc01017a`, matching provider. ZIP CRC verification passed, with exactly the three expected members. Member hashes computed locally:

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-smoke.log | 3219 | 8a756ff8c04a46f14b3ca6f7ee9a6e20f189e2333b4171ab0dcf1ad807d2afb3 |
| lean-build.log | 4908 | be1ed9be033df223276734d10dc73522c3d9de61a7bf3140507b82eefcf96720 |

The manifest has nine pinned packages and locally computed Git blob d0d5afd6f802f8159255011089485e0806a64fc1. The compiler report contains exactly 41 unique axiom-free lines and its locally computed Git blob is 7e6ac451e89f7e426bb7bf932182d29dfc3a3527, matching the permanent report. Both member hashes match the PR archive receipt. The build log is not byte-identical to the PR log. The executable source and frozen RC1 edition are unchanged by this documentation receipt. The module-system and Node runtime migration warnings remain nonblocking. Repeat hosted execution is not independent third-party reproduction.

Batch 9 main replay is closed. The next construction campaign is specified in [Batch 10 plan](BATCH10_PLAN.md); it extends exact finite probability while keeping every existing accepted declaration and the strict named gate intact.
