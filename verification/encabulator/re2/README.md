# RE2 checks on FFBBP matrices

The [previous build](before.json) produced 104 mismatches in transformed signature covariance and four in Kalman conditioning. The [corrected build](results.json) produced zero on the same inputs. Both runs generated and verified the same 1,434 RE2 receipts. Individual test cases can expose the same defect.

The [original comparison](https://github.com/HMarcusWH/FFBBP/tree/fae5a10d379276a9ff10288aedf26819485ae11d) covered 491 matrices and 1,429 receipts. Its [previous](history/fae5a10/before.json) and [corrected](history/fae5a10/results.json) records are preserved. The end-to-end suite added two rectangular numeric literals, a [replacement observation](../../dev62/end_to_end/service.py) and the [two calibration score checks](../../dev62/end_to_end/verify.py). Rerunning both editions on the expanded inventory produced identical proof files and the same mismatch counts.

## Reproduce

From the repository root, use the [maintained environment](../../maintenance/README.md). Set `RE2` to a checkout of [Riemann Encabulator 2 at d5c6fc4](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/d5c6fc410671c50657682a88e606fdebc527e5db). The adapter checks the three tool files against their SHA-256 digests.

```bash
set -eu
work=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -I -B verification/maintenance/ffbbp_maintenance.py --stage "$work/current"
python -I -B verification/encabulator/re2/check.py \
    --re2 "$RE2" --source "$work/current" \
    --out "$work/current.json" --proofs "$work/proofs.jsonl"
diff -u verification/encabulator/re2/results.json "$work/current.json"
```

The optional proofs file contains one input and receipt pair per line. To reproduce the failures, stage the maintained runtime from FFBBP commit `c36c5878ac6a324687e8a23354fea3ba6687d775` separately. Run the same adapter from the current checkout with that stage as `--source`. A mismatch writes the report and exits unsuccessfully. The inventory includes unignored Python files in the working tree, so keep generated files outside the checkout. Last-bit product rounding can depend on the linked BLAS.

## What was checked

The input scan covers repository Python files outside `verification/encabulator` plus the staged Python tree. The two inventories overlap. Identical file contents share a parse. Each nonempty rectangular list or tuple literal of finite integers and floats contributes its binary64 values. The 493 distinct matrices supply test inputs irrespective of their original purpose. This includes deliberately invalid examples. Dynamically assembled values and functions without such literals fall outside this extraction.

| FFBBP check | RE2 relation | Result |
| --- | --- | --- |
| Observation and Cox covariance admission | Inertia of every symmetric square literal after exact positive rescaling | 103 symmetric inputs. Another 125 failed the symmetry condition directly. All 228 decisions agreed, including the 224 in the Cox dimension range. |
| Signature covariance propagation | Inertia of symmetric binary64 products with identity and all-ones input noise | 910 positive semidefinite outputs and 76 correct numerical refusals |
| Finite-state quotient | Closure of block indicator rows under right multiplication by a transposed stochastic kernel | 301 preserved and 40 rejected partitions across 139 kernel inputs. Every valid reduced transition matrix also agreed. |
| Kalman filtering and smoothing | Schur complement and conditioning coefficient of the observation-state covariance | Both epochs agreed at noise variances `2^-32`, `2^-54`, `2^-60` and `2^-90`. |

For the projection tests the shorter dimension becomes the row count. Divide each nonzero row by its largest absolute value to create a bounded synthetic Jacobian. At the signature center and unit scales, this is the derivative. The test averages unequal transposed entries before RE2 decides the sign of the represented spectrum. An indefinite product must trigger a numerical refusal. The exact product in real arithmetic would be positive semidefinite.

One transformed product has unit diagonal and an off-diagonal entry near 10⁻⁹⁰. Its exact binary64 representation exceeds RE2’s 96-bit rational input limit. The adapter verifies the entire family with unit diagonal and common off-diagonal entry between −1/2 and 1/2. It checks exact membership with fractions and requires positive inertia on the open interval and both endpoints, with no exceptional points.

For the quotient tests, normalize each row of each nonnegative nonscalar square matrix with positive row sums using exact fractions. Enumerate every set partition and assign a constant observation. A basis dimension equal to the block count means each probability of reaching a block is constant within each source block. The transposed action then gives the reduced transition kernel. Observation-sensitive tests are [separate](../hmm).

For the Kalman tests the state has prior mean `2^p`, unit variance and a deterministic identity transition. Only the second epoch observes zero. Both smoothed means must be `2^p / (2^p + 1)` and both variances `1 / (2^p + 1)`. The previous implementation returned two zero means and zero first variance at `p = 60`. The repaired path recomputes a conditional mean from its binary64 inputs with exact rational arithmetic when cancellation threatens, and propagates the backward covariance in Joseph form. The tests require exact rounded means and relative variance error at most `2e-15` with zero absolute tolerance.

The receipts attest to these finite algebraic inputs. The adapter's extraction, transformations and floating-point comparisons remain ordinary Python code. The separate [geometry regressions](../../maintenance/tests/test_geometry_stability.py) check nearest-neighbor ordering and refusals when a selected squared distance cannot be represented.
