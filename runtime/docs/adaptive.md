# Adaptive integration of the three-scan example

The optional [adaptive study](../source/ffbbp/advance_adaptive.py) uses the frozen B16 model, observations and Gaussian prior from the [fixed-grid precision check](precision.md). Its [separate receipt](../records/adaptive.json) preserves the original and refined enclosures. The original Decimal and MPFR results and their acceptance records remain unchanged.

## Measurements

| Quantity | Starting width | Refined width | Reduction |
|---|---:|---:|---:|
| Evidence | 0.000695396 | 0.000316741 | 54.45% |
| Mean at scan 1 | 0.376888 | 0.169298 | 55.08% |
| Mean at scan 2 | 0.403286 | 0.187541 | 53.50% |
| Mean at scan 3 | 0.366923 | 0.176703 | 51.84% |

Only the second posterior mean excludes zero. Its interval is approximately [0.13030, 0.31784]. The first and third intervals still contain both signs. The table rounds the widths for display. The receipt contains outward-rounded endpoints, ordered as evidence followed by scans 1 through 3.

The original 18 × 18 × 18 grid uses 5,832 evaluations. The study charged both new children of each subdivision and retained the charge for every superseded parent. It therefore spent 12,000 evaluations on 3,084 splits, leaving 8,916 active boxes. The split counts by innovation axis were 1,305, 1,224 and 555. The narrower intervals required additional work. This comparison does not establish a speedup or a gain over another partition at matched cost.

## Calculation

1. Verify the archive, contract and all 65 frozen parameter and edge values. Compile a fresh C++17 entry point against the archived MPFR 4.2.2 source. The archived binary is never executed.
2. Enclose each initial cell's evidence and three unnormalized moments with the original 256-bit MPFR kernel. Recompute the Gaussian tail controls separately with the verified 48-digit directed Decimal helpers. Require agreement with both fixed-grid records. The initial MPFR endpoint discrepancy must be below 10⁻³⁹. The cross-backend discrepancy limits remain 10⁻¹⁷ for evidence and 10⁻¹⁵ for means.
3. Rank each box by the sum of its evidence and three signed-moment interval widths. Give double weight to the first-moment integral for scan 2 because its baseline mean interval was widest. Resolve ties by the ordered box edges. Recompute the ranking after each batch of at most 256 subdivisions.
4. Choose the axis with greatest conditional innovation variance weighted by the approximate accumulated squared AR(1) loadings 0.91, 0.79 and 0.70. Split at its proposed conditional mean, rounded to binary64. Require a strictly interior cut. The children share that exact cut, preserve the other coordinates and replace their parent. These ranking and cutting heuristics affect the choice of cells only.
5. Sum the outward cell endpoints as exact rationals. Bound the evidence tail by the Gaussian union probability times the global likelihood bound. Bound each signed-moment tail in both directions by Cauchy–Schwarz. Require a positive evidence lower bound before dividing, consider all four endpoint ratios, then round the final endpoints outwards to 60 significant digits. Record the digest of the sorted final binary64 geometry.

The calculation depends on the B16 source-law correspondence, derivative and tail arguments, software arithmetic and toolchain. These results concern one synthetic example. Independent review, a mechanized implementation proof, identification of a physical mechanism and operational validation remain open. The release guard remains `DENY_FULL_RELEASE`.

## Reproduction

From the full private source bundle, use Python, NumPy, SciPy, g++ with C++17 and libmpfr.so.6 version 4.2.2. The unit tests check budget arithmetic, partition geometry, ratio rounding, archived inputs, tail bounds and inconsistencies in the receipt. The second command recompiles the kernel and compares every freshly generated receipt field with the saved record.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD/source"
python3 -B tests/test_adaptive.py -v
python3 -B -m ffbbp.advance_adaptive --workers 2 --verify records/adaptive.json
```

For a separate experiment, supply `--write PATH` with an unused path and `--limit N` between 5,832 and 12,000. An odd remaining evaluation is left unused because each subdivision requires two child evaluations. The worker count can range from one to four. A separate experimental receipt cannot change the frozen historical decisions.
