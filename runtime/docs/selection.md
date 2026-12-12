# Synthetic sampler selection

`ffbbp.advance_selection` adds an opt-in admission policy. Existing calls to `advance_dynamic.infer` still use 256 temporal-graph particles, three proposals and a move. The policy compares that default with 512 and 1,024 plain bootstrap particles. These configurations consume 4,096, 2,048 and 4,096 logical target evaluations respectively over four epochs.

## Reproduce the study

From the private build root, run the following in a fresh process. The study writes a new report outside the source tree. Its timings will vary.

```sh
out="$(mktemp -d)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=source
python3 -B -m unittest discover -s tests -p test_selection.py -v
python3 -B source/scripts/advance_selection_study.py --seeds 8 --output "$out/selection.json"
```

The [recorded study](../records/selection.json) includes raw trials and profile estimates. Review a new local calibration and retain its canonical profile SHA-256 separately before use. The digest binds the profile to the trusted copy. It cannot authenticate an untrusted author. Recalibrate on hardware or software changes. The environment check covers Python, NumPy, OS family, architecture and three thread settings. It cannot establish CPU model, host load, allocator behavior, system libraries or exact source identity.

## How admission works

- Two calibration cases use paired seeds 8101–8108. The policy chooses for both held-out cases before evaluating them with seeds 9101–9108. All four histories are synthetic development fixtures. Each configuration warms once before rotated timing trials. The default configuration is checked against an unconfigured call with the same seed.
- For each metric, the error is the largest absolute discrepancy over its reported coordinates and epochs. The profile uses the larger of the two per-case 95th percentiles. With eight seeds the nearest-rank 95th percentile is the sample maximum. Timing uses the same rule. Allocation peaks come from separate digest-checked repeats of each case's first and final seeds. They measure peak traced allocations, excluding some native memory and persistent warm caches.
- Candidates must meet all seven empirical error ceilings, the empirical latency and traced memory ceilings and the hard logical evaluation cap. The policy minimizes the worst ratio of an estimated error to its corresponding ceiling. Ties prefer lower latency, lower memory, then lexical design order. Failure to admit any design raises `BudgetExceeded`. An admitted run gets one attempt and retains the ordinary inference snapshot.
- No time, memory or accuracy guarantee is implied. Hard runtime and memory limits require independent host enforcement. The example thresholds in `budgets()` scale the comparison and carry no application approval. The report retains observed held-out overruns.
- The synthetic scope is the finite two-ordinal demo, default GP, epochs 0–3 one second apart and two active O readings. Active counts use exposure 0.7 and counts 0–5. H has at most three marks. O readings range from −0.8 to 1.6 with variance 0.1–0.5. The selector rejects exact calibration-history digests. A different digest alone cannot demonstrate independent data collection.

## Finite comparison

For each centroid sequence, the GP covariance is fixed. Conditional on the discrete state at the first active reading, the joint bivariate reading density depends only on the state at the second reading. The reference attaches this entire density once at the second reading. One row of the forward and backward matrices corresponds to each possible first-reading state. Site constraints and a single state constraint partition the histories, so summing the rows and all 81 centroid sequences recovers the finite model. Tagged transitions recover split and merge probabilities. Mixing the conditional GP first and second moments gives the reported GP covariance.

The reference sums all 26,229,264 positive state histories for each fixture in binary64, sharing the B016 transition law with the sampler. It reports cardinality, field, group events, co-membership, GP mean, GP covariance and log evidence. It does not report every particle output or certify rounding error. Tests compare against the original two-epoch 6,052-path batch calculation and verify that appending two completely unobserved epochs preserves earlier marginals and GP moments. No continuous-model, independent, protected-data or deployment conclusion follows.

## Held-out results

The recorded run used 96 timed sampler trials, 24 separate allocation repeats and two held-out histories. The table gives wall time in milliseconds and the larger of the two measured warm allocation peaks per design. The mean log-evidence column averages absolute error across eight seeds.

| History | Design | Median ms | p95 ms | Peak MiB | Mean log-evidence error |
|---|---|---:|---:|---:|---:|
| Reversal | Default graph | 336 | 482 | 0.38 | 0.2359 |
| Reversal | Bootstrap 512 | 228 | 274 | 0.56 | 0.1809 |
| Reversal | Bootstrap 1,024 | 361 | 425 | 1.39 | 0.1164 |
| Gap | Default graph | 394 | 494 | 0.58 | 0.0546 |
| Gap | Bootstrap 512 | 207 | 296 | 1.17 | 0.1199 |
| Gap | Bootstrap 1,024 | 493 | 623 | 1.88 | 0.1018 |

Bootstrap 1,024 reduced the mean error in 13 of 14 case-metric comparisons against the graph default at equal logical work. Bootstrap 512 led in 11 of 14 with half the logical work. The graph used less traced memory and had lower mean absolute log-evidence error on the gap case. The metrics are correlated and the sample is small. The restricted finite comparison took median times of 262 ms and 245 ms over three repeats per case.

With 4,096 calls, both the 8 MiB and 2 MiB profiles selected bootstrap 1,024. With 2,048 calls the policy selected bootstrap 512. The tested ceilings held for these two histories. Estimates may still understate observed usage. For example, the calibration peak for bootstrap 512 was below 0.70 MiB and the gap case reached 1.17 MiB.

## Run one selected configuration

For this recorded study use the environment above and the profile anchor from the verified build. The example uses the gap fixture and the limited-work policy. For a fresh study supply its own reviewed anchor. The study script and fixtures live in the source build. The sampler policy and execution API also ship inside the private wheel.

```python
import json
from pathlib import Path
from ffbbp.advance_dynamic import demo_model
from ffbbp.advance_selection import infer_selected
from scripts.advance_selection_study import fixtures

record = json.loads(Path("records/selection.json").read_text())
result = infer_selected(
    demo_model(continuous=False), fixtures()["held_out"]["gap"], seed=9101,
    profile=record["profile"],
    expected_digest="561d3a0bece86b77bf99f25bb62214233f7b62a497d8cadccb3279801c5783c0",
    max_evaluations=2048, max_peak_bytes=8 << 20, max_p95_seconds=2.,
    max_errors=dict(cardinality=.4, field=.4, group_events=.4, co_group=.4,
                    gp_mean=.4, gp_covariance=.2, log_evidence=1.5),
)
assert result["decision"]["design"] == "bootstrap_512"
assert result["result"]["work"]["target_evaluations"] == 2048
```
