# DEV56 mathematical edition review

**Recommend the ten sampling proof replacements for the next reviewed edition.** Keep the current strict baseline intact. Stage the finite extension results under their stated hypotheses. Keep the general process, concentration and continuous-model claims separate.

## Sampling proof replacements

I regenerated the [12.51 candidate](BATCH12_51_OPTIMIZATION.md) and compared both versions with the [declaration scanner](diagnostics/check_review50.py). The candidate SHA-256 is `94ef703f84e9b25d8d40856c27aac7041a311d21687000521a92cd6db438816f`. All 13 public headers and the private helper match. Ten bodies change. The module shrinks from 75,895 to 7,947 bytes by reusing the existing arithmetic lemmas.

| Lean 4.35.0 job | Original median | Candidate median | Reduction |
| --- | ---: | ---: | ---: |
| [PR #59](https://github.com/HMarcusWH/FFBBP/actions/runs/49137975496/job/151156052203) | 2.700 s | 1.367 s | 49.36% |
| [Merged main](https://github.com/HMarcusWH/FFBBP/actions/runs/49140614088/job/151164426818) | 2.382 s | 1.361 s | 42.86% |

The candidate was faster in all eight alternating pairs. Every invocation emitted the same 13 empty-axiom reports. Timings include startup and imports. The [benchmark](diagnostics/optimize51.py) checks the module in isolation. `SamplingMoments` and `ConditionalMoments` import it directly, and the transitive import graph contains 28 downstream files including the root. Before changing pins, rebuild that graph against the replacement in a separate checkout and compare native types, dependencies and the complete axiom inventory. These timings establish no runtime speedup.

## Standalone extensions

Both jobs emitted the exact [20 expected theorem reports](extensions/expected.txt). I also reran all 11 [finite checks](extensions/check.py). The [source](extensions/Extensions.lean.in) has six further named definitions or abbreviations. Include those and generated constants in the next native inventory. The following recommendations preserve the [existing statement dispositions](register/BATCH12_46_STATEMENT_RECONCILIATION.json).

| Claim | Recommended scope for the next edition |
| --- | --- |
| M02.03 | Retain the four-phase rotation and prefix witnesses. The independent fair-bit process and the comparison of both stationary laws remain prose. Agreement through length two concerns contiguous windows. Positions 0 and 2 already separate the laws. |
| M05.01 | Adopt the bundled fixed-law result. It adds variances 0 and 1 to the equal means and unit total variation comparison. |
| M06.02 | Adopt positive integer rescaling and the equal-prior example. The within and between terms concern the original mixture. Arbitrary prior odds and density arguments exceed this theorem. |
| M15.01 and sample size | Adopt the finite Chebyshev and rational variance-budget implications for a supplied subevent. Keep the strong law under separate analytical review. Exponential tails and the two-point lower bound remain prose. |
| M01.01 | Adopt injectivity on attainable observations. The equivalence uses observation-valued targets. The sufficient direction permits other codomains. No measurable extension follows. |
| Approximation | Adopt exact discarded mass and scaled expectation bounds for a positive retained event on finite labels. Weight perturbation, repeated transitions and the sampling allowance require separate proofs. |

## DEV56 boundary

The [partition candidate](DEV56_LEAN.md) supplies conditional certificate implications on integer scales. Its hypotheses include local bounds on evidence and moments. For the four [B017 comparisons](DEV56_BOUNDS.md), recomputing from the [rational endpoints](evidence/DEV56_BOUNDS.json) gives a minimum Q2 shortfall of 7.5820 percentage points and a maximum half-cell error bound of 2.7618 points, rounded outwards. Retain the four conditional comparisons. Changing the registered quadrature would require evidence across the intended observables and histories.

This is an internal review. Independent [statement review and replay](BATCH12_50_REVIEW.md) remain outstanding.
