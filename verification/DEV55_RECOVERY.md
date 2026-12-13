# DEV55 — Private evidence recovery and conditional partition bounds

Baseline: merged DEV54, [010bb7e](https://github.com/HMarcusWH/FFBBP/commit/010bb7e5e43f23f637b4f5745ad1ce1e9166e1e4). This is an additive research-verification change; it changes no runtime source, historical assertions, accepted Lean declaration or release gate.

## Recovered historical inputs

The three Library copies of the private December 12 build were retrieved and all of their manifest-bound files rehashed. The original, R2 and R6 archives contain 3,048, 3,094 and 3,138 manifest members respectively, with zero missing, extra or mismatching members. The original R93 map, legacy fixture manifest and 109 identity list match their existing immutable pins. All 2,918 R93 source paths can be reconstructed: 2,902 from the R6 source and 16 from its separately preserved parent. The R6 entry-point inventory check also passed.

The read-only [recovery audit](diagnostics/dev55_recovery.py) verifies the exact R6 archive and source inventories, all original fixture pins and the normalized DEV54 missing-input plan. It reports aggregate availability, never fixture contents. The locally derived recovery plan was extracted from the original public classification; the canonical plan hash is checked against the public classification in CI. The audit identified the first prerequisites for 418 of 458 missing-input identities in R6. The remaining 40 are six ByteTrack archive cases, one original D24J prior-source case, 11 detector-input cases, 15 TrackEval archive cases and seven native-root cases. These are first-prerequisite availability counts, not assertions run or passed.

The actual DEV54 public source inventory was extracted from the preserved PR58 verification archive. Of its 1,690 files, 1,654 have exact matching R6 source bytes; 36 differ or are absent. Do not treat the R6 tree as the DEV54 candidate. No private originals, raw journals, checkpoints, data, private links or credentials are included in this PR. Keep the recovered package outside the public checkout.

### Fresh original-owner execution

The unchanged private runner was executed with its original --parent option in an isolated local directory. Its first bounded 30-second invocation timed out and is excluded. The retry completed with exit 0: all 109 original R90–R92 identities passed, zero failures, errors or skips, and all 2,918 original R93 hashes matched before and after the run. The receipt is explicitly R93_EXACT_2918, Python 3.13.5, host_qualified=false. Raw private receipt SHA-256: 4849d60ddc2f54b5c6b71f5c12a9907ca201687e282342d3327cdb7e6216c5a9. The original parent results do not replace the 109 current-source obligations. DEV54 retains 7,471 verified historical identities across complementary current-source campaigns and 557 remaining dispositions.

## New conditional mathematical result

[Partition bounds](diagnostics/dev55_partition_bounds.py) compute exact rational outer bounds for a supplied exhaustive partition of a probability space. Let the mass of each cell be between its supplied lower and upper endpoints, with the masses summing to one. For a bounded integrand, its expectation lies between the minimum linear objective with the lower cell values and the maximum with the upper values. To solve either exactly, assign all lower mass bounds first and allocate the residual mass in ascending (minimum) or descending (maximum) value order up to each upper bound. An exchange from an incorrectly ordered filled cell to a better unfilled cell cannot worsen the objective, proving optimality. This also handles signed values and nonzero lower bounds.

For a nonnegative likelihood f and bounded observable g, the same optimization supplies a common evidence lower bound. Refuse when it is not strictly positive. For any rational threshold t, use pointwise lower and upper bounds on f(g-t) in each cell. The lower coefficient is the minimum product of the likelihood endpoints and the lower observable endpoint minus t; the upper coefficient is the analogous maximum using the upper observable endpoint. The actual integral is bounded by the two normalized linear optima. A nonnegative lower optimum proves every admissible posterior expectation is at least t; a nonpositive upper optimum proves every admissible expectation is at most t. Rational bisection on the two monotone sign conditions maintains outer bounds, without treating a continuous law as atomic in total variation. All interval, normalization and likelihood premises remain explicit; the calculator cannot certify externally supplied enclosures, tails or provenance.

### Local tests

Seven new test methods passed under Python 3.13.5. The linear oracle covers 5,922 exhaustive mass-box/coefficient comparisons on a three-cell rational grid; the two-cell ratio test covers 972 exact combinations. The continuous illustrative case has a uniform prior on [0,1], likelihood 1+x and observable x, with exact posterior expectation 5/9. Refinement of valid pointwise bounds gives the following outer interval widths:

| Cells | Width |
| ---: | ---: |
| 1 | 1 |
| 4 | 0.291666666666668 |
| 16 | 0.073042199315051 |
| 64 | 0.018260873229920 |
| 256 | 0.004565327027731 |

This is a numerical verification diagnostic, not yet integrated into the runtime or admitted into Lean. No general upstream continuous certificate or scientific qualification is claimed.

## Remaining work

The 418 recovered first prerequisites need a separately staged, authorized private current-source test campaign, with exact source inventory and original assertions. The 34 owner mismatches and 65 dependency/host cases remain separate. Do not publish private originals to enable hosted tests. The broader continuous enclosures, Lean formalization, candidate theorem review, matched-resource benchmarking, final manuscript and independent qualification are not completed by this change. All 74 independent decisions remain open; release remains DENY_FULL_RELEASE.

## Reproduction

Run the public controls with Python 3.11 or later:

    python -I -B verification/diagnostics/test_dev55_closeout.py -v

For the owner-authorized private R6 ZIP, run the read-only audit from a clone using the private archive path outside the repository:

    python -I -B verification/diagnostics/dev55_recovery.py /absolute/private/R6.zip --public-manifest verification/evidence/dev54_distribution/source-files.json --classification verification/evidence/DEV54_SWEEP_CLASSIFICATION.json

The public CI exercises only the synthetic archive controls, original public classification pin and mathematical examples. It has no access to the private ZIP or the original owner replay.
