# FFBBP numerical audit with Encabulator 2 and 3

Use these checks to reproduce the failures on the [preceding edition](https://github.com/HMarcusWH/FFBBP/tree/c36c5878ac6a324687e8a23354fea3ba6687d775) and verify the corrections in [the root build](../maintenance/README.md). Historical source, protocols and paper results keep their original bytes. Apply the corrections by installing the root package. Replay original observations into a fresh output directory.

## Results on the corrected edition

| Question | Comparison | Evidence |
| --- | --- | --- |
| Can a finite HMM lose a distinguishing event? | The old checker missed a probability difference of `2^-60`. All 19 decisions now agree with independent RE2 quotient certificates. | [Derivation, witnesses and masks](hmm/README.md) |
| Can the order of the observations be discarded? | RE3 checked 4,368 schedules through three epochs. Permuting epochs can change total variation even with the same sensor and probe pairs. | [Exact enumeration](hmm/expected.json) |
| Does the checker find the shortest witness? | Complete histories check 666 pairs on a 36-law grid. Two extra examples attain the dimension bound, including a pulse visible only at step 12. | [Trace controls](hmm/trace-coverage.json) |
| Do covariance, conditioning and quotient decisions agree with the exact tests? | The same 1,429 RE2 receipts expose 104 transformed covariance mismatches and four conditioning mismatches before correction. All agree after correction. | [Inputs and interpretation](re2/README.md) |
| Can a summary hide discarded mass? | Ten pairs of controls gave indistinguishable loss reports before correction. All ten pairs are distinct after correction. | [Tracking and count laws](truncation/README.md) |

These are finite comparisons. Several inputs can expose the same programming error. RE2 takes mathematical problems. The adapter examines every Python file outside the audit harness and every staged Python file for eligible numeric literals, then constructs the matrix questions. The HMM checker separately builds exact operators from FFBBP models. Neither procedure proves arbitrary Python code.

The [maintenance tests](../maintenance/tests) also cover singular observations, unstable distance and covariance calculations, cache-key aliases, exact interval division, and the loss of a cluster with a posterior probability near 0.84 due to an intermediate product rounding to zero. Numerically unresolved conditioning or an unrepresentable positive mass can now raise `NumericInconclusive`. A dense count prefix larger than the configured reference limit raises `BudgetExceeded`.

## Following up on the structural scan

RE3 flagged repeated summation in `certificates.posterior_box`. With fixed weights 1 and 2, the earlier upper endpoint for the first probability rounded below 1/3. The [corner tests](../maintenance/tests/test_posterior_box.py) compare exact fractions, down to the adjacent representable float. The corrected calculation sums each side once and rounds the endpoints outward. Gaussian quadrature likewise computes its [normalizer once](../maintenance/tests/test_group_quadrature.py).

The [group tests](../maintenance/tests/test_group_outcomes.py) exercise a zero mark in a strong field. Computing its probability by subtracting an almost certain one from unity changed the posterior from about 0.594 to 0.5. Both mark probabilities are now evaluated directly. Additional checks cover [zero-weight paths and omitted smoothing mass](../maintenance/tests/test_group_smoothing.py), [finite-extent origins](../maintenance/tests/test_extent_origins.py) and [checkpoint isolation](../maintenance/tests/test_point_snapshot.py).

## Run the checks

Use the [maintenance environment](../maintenance/README.md) and separate authorized checkouts of [RE2 at d5c6fc4](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/d5c6fc410671c50657682a88e606fdebc527e5db) and [RE3 at aeeec0f](https://github.com/HMarcusWH/Riemann-Encabulator-3/tree/aeeec0fb397c9024d988d3e2b786302a06c00d27). Set `RE2` and `RE3` to their absolute paths. The tools are optional for users of the package. Run these commands from a clean FFBBP checkout.

```bash
set -eu
work=$(mktemp -d)
audit=verification/encabulator
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_CORETYPE=Haswell
python -I -B verification/maintenance/ffbbp_maintenance.py --stage "$work/source"
python -I -B "$audit/re2/check.py" --re2 "$RE2" --source "$work/source" \
  --out "$work/matrices.json" --proofs "$work/proofs.jsonl"
cmp "$work/matrices.json" "$audit/re2/results.json"
python -I -B "$audit/hmm/check.py" --re2 "$RE2" --re3 "$RE3" \
  --source "$work/source" --out "$work/hmm"
python -I -B "$audit/hmm/trace_controls.py" --source "$work/source"
python -I -B "$audit/truncation/check.py" --re3 "$RE3" \
  --source "$work/source" --out "$work/truncation"
```

To compare editions, materialize the earlier source with its own builder in a separate checkout. Use that directory as `--source` with these same adapters. Use new output paths and add `--expect original` to the HMM and truncation checks. The matrix runner should report 108 mismatches, exit with status 1 and produce [the earlier report](re2/before.json). Confirm that the two proof files match byte for byte.

## Run the repository and package scans

[The RE3 runner](twin.py) requests every detected Python function, including functions outside runtime paths. The repository view covers tracked Python, including older source and tests. The overlay view substitutes the verified 1,699-file stage for the archived runtime tree. The package view roots the two Python packages at their import names, so RE3 can resolve absolute package imports in context. The three views overlap. Do not sum their counts.

```bash
for view in repository overlay package; do
  cache="$work/repository-cache"
  if test "$view" = package; then cache="$work/package-cache"; fi
  python -I -B "$audit/twin.py" --re3 "$RE3" --checkout "$PWD" --view "$view" \
    --source "$work/source" --cache "$cache" --out "$work/$view" --jobs 2
done
```

Each output folder includes `functions.csv` with function names, locations and marks, `summary.json` with counts and timings, `duplicates.json` and `suggestions.json`. Keep the local database private. To resume an interrupted run, reuse its cache with a new output directory. Incremental timings include only work performed in that invocation. A nonzero waiting or unparsed count fails the run.

A calculated or defined formula describes RE3’s interpretation. An assumption, timeout, reader error or missing formula leaves a review question. A repeated formula may be an intentional independent reference or historical snapshot. Validate any candidate against the actual installed package before changing it. The scan does not check Lean proofs, archival ZIP contents, external vendor data or publication rights. See the [maintained test inventory](../maintained/README.md) for the separate historical gate and the 79 cases that require external inputs.
