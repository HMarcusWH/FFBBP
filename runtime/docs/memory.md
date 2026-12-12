# Bounded dynamic inference memory

## Implementation

- The solver computes Gaussian mixture covariance in blocks of at most 64 paths. NumPy broadcasts the outer products and weights. Sequential accumulation starts each block with the preceding partial result, preserving particle order and binary64 rounding. The final outer product is subtracted once.
- The posterior SHA-256 consumes the same canonical JSON array in blocks. Only path tuples and JSON scalars enter this format. The solver avoids a second full collection of nested lists and a single large encoded buffer.
- Target cache entries expire at the end of their epoch. Each key contains an epoch index, so later requests could never use an entry from an earlier epoch. Hits, misses and spatial work still accumulate across epochs and saved prefixes. Shorter lifetimes for resampled parents, log weights and summaries reduce overlapping allocations.

## Verification

The full synthetic study reproduced the R2 record in `records/dynamic.json`. Its canonical SHA-256 was `f3fa4e89749b27825b0e5984f812d5d7dba33acd0b4232c4ab03f0c2dc491727` on this host. This includes both 6,052-path reference cases, the 60 sampler comparisons, the continuous four-epoch case, calibration and dependency discovery. The portable regression excludes only the host's discovery flags. Additional tests compare the raw binary64 bytes of scalar and vector results at block boundaries, check canonical digests and exercise prefix replay with an eight-entry cache.

## Paired observations

The comparison loaded the R2 dynamic module and the revised module into the same Python environment with shared supporting dependencies. Every returned document matched. A paired run alternates invocation order after warm-up. Elapsed and process CPU timings exclude allocation tracing. The separate traced invocation per version reports peak allocations observed by Python's `tracemalloc` during that invocation. Whole-process RSS and any untracked native allocations require separate measurements.

The finite case enumerates the ordinary two-epoch fixture. Both graph cases use four epochs, 256 particles, the temporal graph proposal with three candidates, one move and seed 911. All calls use full inference with no checkpoints. The figures in [incremental replay](incremental.md) describe the earlier checkpoint experiment before these additional changes.

| Synthetic case | Traced peak bytes, R2 → revised | Peak reduction | Median wall ms, R2 → revised | Median CPU ms, R2 → revised |
|---|---:|---:|---:|---:|
| Finite enumeration | 15,656,644 → 6,117,912 | 60.9% | 836.99 → 577.03 | 717.64 → 491.66 |
| Discrete graph | 1,864,560 → 1,196,624 | 35.8% | 366.40 → 336.96 | 364.94 → 336.90 |
| Continuous graph | 1,957,445 → 993,604 | 49.2% | 604.58 → 541.49 | 603.34 → 541.44 |

The table shows 11 paired repetitions on a shared Linux host with CPython 3.12.16 and NumPy 2.3.5. An earlier seven-pair run produced the same rounded allocation reductions and median wall times of 667.62 → 495.83 ms, 367.05 → 409.87 ms and 763.38 → 760.43 ms respectively. The discrete graph timing changed direction between runs. The memory reductions were repeatable, while the graph timings need isolated host confirmation before setting a performance budget.

## Reproduction

From the private build root, point `R2_ROOT` at a trusted, extracted R2 build. The comparison checks the original module digest before import. The unit tests require only the current build.

```sh
PYTHONPATH=source python3 -B -m unittest discover -s tests -p test_dynamic_memory.py -v
OPENBLAS_NUM_THREADS=1 PYTHONPATH=source:tests python3 -B - "$R2_ROOT/source/ffbbp/advance_dynamic.py" <<'PY'
import sys
from test_dynamic_memory import benchmark
benchmark(sys.argv[1], repeats=11)
PY
```
