# DEV59 performance, allocation and resource comparisons

## Status and evidence

W08–W10 are implemented as explicit research interfaces and an executed synthetic comparison campaign. The current default solver route and immutable historical source bodies remain unchanged. The new implementation is `runtime/source/ffbbp/dev59_budget.py`; adaptive polynomial refinement is described in [DEV59_NUMERICAL.md](DEV59_NUMERICAL.md).

The full, checked receipt is [DEV59_BENCHMARK.json](evidence/DEV59_BENCHMARK.json), SHA256 `dae76dcf03991e51b24346176f05c77e58a9b51bf9daec38f58dfc74b84eb1df`. Its four sections contain three cache workloads, 48 finite-portfolio runs, 24 polynomial certificates with six timing repetitions each, and 180 dynamic solver trials. All planned sections executed. Every trial, including two wall-deadline failures, remains in the denominator.

The protocol [dev59_benchmark_protocol.json](diagnostics/dev59_benchmark_protocol.json) was frozen before measurement at SHA256 `8505d3b43c38b12b6e4894fd00bf4e957a9e09fd1d650009acf2a2665049c580`. Pilot seeds `910001–910003` are disjoint from evaluation seeds `920001–920006`. The protocol, actual entrypoint sources, exact inputs, targets, certificate values and descriptive reductions are bound in the receipt. The complete runtime inventory is separately guarded by [DEV59_SOURCE.json](evidence/DEV59_SOURCE.json).

These are observations from a shared, loaded Linux x86_64 host running CPython 3.12.16. Other build and regression work ran concurrently. The final campaign took 331.70 seconds; the reported one-minute host load was 9.14 at entry and 8.40 at exit, with 9 visible logical CPUs. There was no dedicated idle host or resource reservation. Latencies and speed ratios describe this execution; they are not deployment guarantees or population estimates.

## W08 — Profiling and exact reuse

`PartitionBoundsCache` is an instance-local LRU around the existing DEV58 conditional partition solver. Its key contains every exact mass interval, likelihood interval, observable interval and bisection setting, in canonical rational form. Inputs are validated even on hits. Successful misses run the existing independent pivot checker before insertion; refused calculations are not inserted. Stored tuples are immutable and each return container is fresh, so editing a returned dictionary cannot alter a later certificate.

Entry count and serialized-byte ceilings bound retained cache data. The serialized-byte counter measures encoded keys and result pairs; it does not purport to measure Python object overhead or process RSS. A disabled or full cache changes reuse cost, while preserving the exact returned intervals. Cache statistics distinguish logical requests, physical solver calls, hits and evictions. The runtime module remains opt-in and does not change the default quadrature order, historical solver implementation or assurance level.

Separate `cProfile` calls showed the cost concentrated in `partition_bounds`, repeated residual allocation (`_extreme`) and checked `Fraction` arithmetic. Those instrumented calls are outside the latency samples. The implemented optimization reuses already checked pure calculations for an identical input; it makes no distinct-input speedup claim.

Each workload used eight identical logical requests, alternated direct/cached timing order, and retained the initial cache miss in the complete-batch ratio. Every returned evidence and posterior interval was exactly identical to the direct solver.

| Cells | Direct physical calls | Cached physical calls | Direct median, ms | Warm hit median, ms | Complete 8-call batch ratio |
|---|---:|---:|---:|---:|---:|
| 4 | 8 | 1 | 9.634 | 0.096 | 6.21× |
| 16 | 8 | 1 | 37.351 | 0.168 | 11.26× |
| 64 | 8 | 1 | 160.158 | 0.982 | 5.95× |

The warm-hit medians concern seven hits after one verified miss. The batch ratios include that miss. Ratios may be noisy under concurrent load; in particular, the ratio above eight for one workload reflects measured scheduling/timing variation, not a claim that one miss removed more than seven of the eight computations. The exact work reduction—eight solver calls to one—is deterministic and checked.

## W09 — Resource comparisons with the existing dynamic solvers

The new runner reuses the established `advance_dynamic_benchmark` fixtures and `advance_dynamic` engines. It compares `TEMPORAL_GRAPH` with three candidates and a move against the `UNIFORM` bootstrap with one candidate and no move. Both evaluate the same bounded two-epoch target. The oracle shares the transition enumeration but independently evaluates origin assignments and a batch Gaussian calculation. Errors are maximum absolute discrepancies over reported marginal coordinates, GP means/covariances and log evidence; they do not represent full trajectory total variation.

Three resource axes are kept separate:

| Axis | Common declared ceiling | Recorded outcomes |
|---|---|---:|
| Logical target evaluations | 256, 512 and 1,024; exactly matched within each pair | 108 completed / 108 |
| Solver wall time | 1.0 second after explicit worker ready/go | 34 completed, 2 timed out / 36 |
| Whole-worker resident memory | 128 MiB monitored RSS; common 4,096-evaluation ceiling | 36 completed / 36 |

Each case/budget/algorithm has all six evaluation seeds. Algorithm order rotates. Logical target evaluations, physical target calculations and cache hits are reported independently and satisfy `logical = physical + hits`. Equal logical work is not described as equal wall time or equal physical work.

A separate pilot on the original ordinary synthetic case selected 1,449 graph particles and 2,561 bootstrap particles for the wall-deadline trials. This is a fixed pre-evaluation calibration step, not a guarantee of equal consumed time. Both methods then face the same one-second supervisor deadline on the evaluation fixtures. The two retained timeouts are graph trials on `intermittent`, seeds `920004` and `920005`; neither yielded a scored posterior. No replacement seeds were substituted.

Each trial starts a fresh process. Import/model setup and a fixed-seed warmup are recorded separately, including warmup cost. The timed solver call therefore uses the explicitly warmed geometry cache in that fresh worker. Independent oracle scoring is timed separately. The memory monitor samples the whole worker RSS, including resident native allocations and the interpreter, rather than relying on Python `tracemalloc`. A worker is terminated on an observed excess. Sampling can miss transient peaks and is not an OS hard-memory reservation; the receipt states that limitation.

The following 1,024-evaluation slice makes the tradeoff visible. Every row completed all six seeds. The full receipt also retains the 256/512 scale curves, per-seed physical calls, all errors and all resource outcomes.

| Fixture | Solver | Median solve, ms | p95/max solve, ms | Maximum observed RSS, MiB | Median cardinality error | Median GP mean error |
|---|---|---:|---:|---:|---:|---:|
| intermittent | graph | 78.73 | 112.37 | 54.57 | 0.061669 | 0.020366 |
| intermittent | bootstrap | 160.90 | 236.55 | 55.15 | 0.021946 | 0.026255 |
| concentrated | graph | 96.75 | 156.83 | 55.22 | 0.000554 | 0.027455 |
| concentrated | bootstrap | 103.84 | 109.74 | 55.66 | 0.000423 | 0.021965 |
| mixed | graph | 49.31 | 56.69 | 55.39 | 0.105705 | 0.029512 |
| mixed | bootstrap | 65.53 | 93.24 | 54.77 | 0.047221 | 0.015481 |

With six samples, nearest-rank p95 is the observed maximum; it is not an estimated deployment-tail guarantee. Successful-call latency/error summaries are explicitly conditional on completion, while failure counts use every planned trial. The graph route is faster in the displayed medians, but its cardinality error is higher in all three displayed fixtures and several other quality coordinates trade off. This campaign supplies no basis to promote it unconditionally over bootstrap or change the default route.

## W10 — Allocation from certified uncertainty

`FiniteQuery` fixes normalized exact cell masses, likelihood/observable envelopes, target identity, positive integer evaluation costs and an objective weight. `allocate` reveals a cell only after selection through a typed `CellObservation`. Both the query binding and target binding must match; values must lie inside the original envelopes. A callback failure spends its declared cost, returns `REFUSED`, and retains prior valid intervals. Unsupported query families, invalid costs, lost evidence floors and malformed values are refused.

Both policies use the same pre-evaluation cell-uncertainty priority. `round_robin` allocates across queries in fixed order; `width_per_cost` selects the largest weighted certified interval width per next declared evaluation cost. This is a documented heuristic. It is not a proof of optimal value of computation and does not inspect unrevealed ground truth. Every successful update is intersected with the previous certified interval, checked with the independent pivot witness, and recorded. Once all cells are evaluated, the exact finite rational posterior replaces the residual enclosure.

`verify_allocation` separately reconstructs the transcript, selected-policy sequence, successful and refused selections, identity bindings, each budget debit, nested intervals, final exact sums and scope flags. Canonical integer/fraction notation is required before certificate rationals are parsed. The original targets are never silently changed by routing, caching or refusal.

The frozen portfolio contains four 16-cell queries per seed, with differing envelope widths. It uses six evaluation seeds and common budgets of 8/16/32/64 callback units for both policies. All 48 returned interval sets contain the independently computed complete finite posterior. Across 24 paired comparisons, adaptive allocation produces 18 narrower weighted interval sums and six equal results; the equal results occur when the entire finite portfolio has been evaluated. These observations concern the declared synthetic portfolio, without an independently administered study or an OOD-generalization claim.

| Common callback budget | Fixed median weighted width | Adaptive median weighted width | Narrower pairs / 6 | Equal pairs / 6 |
|---|---:|---:|---:|---:|
| 8 | 2.176485 | 1.435192 | 6 | 0 |
| 16 | 1.741060 | 0.732780 | 6 | 0 |
| 32 | 0.985083 | 0.174212 | 6 | 0 |
| 64 | 0.000000 | 0.000000 | 0 | 6 |

## Adaptive polynomial comparison

The same frozen protocol compares uniform and uncertainty-driven cell refinement for four exact-rational polynomial models. Budgets are 7, 15 and 31 complete cell-enclosure evaluations; each cell computation includes the density, likelihood and declared observable. The separate direct coefficient-integral oracle does not guide refinement. All 24 certificates pass the independent adaptive checker and contain that oracle. Each deterministic certificate was reproduced six times for timing.

| Model | Common cell-evaluation ceiling | Uniform width | Adaptive width | Observation |
|---|---:|---:|---:|---|
| linear | 7 | 0.325507 | 0.325507 | equal |
| linear | 15 | 0.163861 | 0.163861 | equal |
| linear | 31 | 0.081965 | 0.081965 | equal |
| quadratic | 7 | 0.536083 | 0.469466 | narrower |
| quadratic | 15 | 0.273784 | 0.236137 | narrower |
| quadratic | 31 | 0.137632 | 0.119475 | narrower |
| signed | 7 | 0.653061 | 0.653061 | equal |
| signed | 15 | 0.331606 | 0.331606 | equal |
| signed | 31 | 0.166450 | 0.166450 | equal |
| low_evidence | 7 | 0.291192 | 0.291192 | equal |
| low_evidence | 15 | 0.145647 | 0.145647 | equal |
| low_evidence | 31 | 0.072949 | 0.072949 | equal |

There are three narrower and nine equal paired widths. The improvement is confined to the quadratic model in this protocol; the other cases provide explicit no-improvement observations. Width tolerances and evidence/rounding refusals retain their exact runtime meanings; a valid budget-exhausted enclosure is not represented as a met tolerance.

## Validation and reproduction

Fourteen budget tests cover target/cost/policy mutation, successful and refused selection integrity, cache identity/eviction/aliasing, forbidden input types, canonical rational parsing, exact completion, 40 unequal-budget cases and 48 random finite-truth containment cases. Seven benchmark controls cover protocol freezing, exact oracle fixtures, real tiny wall/RSS refusal executions, completion identities, source binding and scope promotion. Seven portability controls are described in [DEV59_PORTABILITY.md](DEV59_PORTABILITY.md).

```bash
python -I -B runtime/tests/test_dev59_budget.py -v
python -I -B verification/diagnostics/test_dev59_performance.py -v
python -I -B verification/diagnostics/dev59_benchmark.py --output /new/path/dev59-benchmark.json
python -I -B verification/diagnostics/dev59_benchmark.py --check verification/evidence/DEV59_BENCHMARK.json
```

A new measurement output path is required. The full runner checks the frozen protocol before execution and rechecks every bound entrypoint source after execution. The stored-evidence checker recomputes exact arithmetic, identities, counts and descriptive reductions; it does not claim to rerun the recorded latency experiment. Independent acceptance, general performance qualification and release authorization remain false.
