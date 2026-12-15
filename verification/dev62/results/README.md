# Synthetic experiments and historical results

Which answers changed when the computation changed? Compare the same 180 requests, including the two where the historical solver hit its deadline. Each pair uses the same model, seed, particle count and resource contract. The direct and cached routes alternate execution order in blocks. Times exclude warmup and reference scoring.

## Dynamic solver

| Run | Ceiling | Pairs complete | Direct median / max (ms) | Cached median / max (ms) | Cached faster |
| --- | --- | ---: | ---: | ---: | ---: |
| DEV60 | Evaluations | 108/108 | 38.08 / 124.69 | 25.05 / 235.27 | 95/108 |
| DEV60 | One second | 36/36 | 427.86 / 798.88 | 237.57 / 420.16 | 36/36 |
| DEV60 | 128 MiB | 36/36 | 267.51 / 505.23 | 166.16 / 276.60 | 34/36 |
| DEV62 | Evaluations | 108/108 | 34.86 / 178.61 | 23.49 / 135.59 | 97/108 |
| DEV62 | One second | 36/36 | 438.33 / 792.66 | 237.62 / 399.31 | 35/36 |
| DEV62 | 128 MiB | 36/36 | 260.04 / 452.34 | 155.99 / 285.23 | 33/36 |

Times condition on successful executions of the named route. Faster counts condition on both routes completing. The [full comparison](trials.csv) includes unsuccessful requests and leaves their timings blank. No failure receives a numerical score. Every complete pair agrees on the result, posterior digest, logical work and scored errors.

The first campaign completed 178 of 180 requests. The two timeouts at zero-based indices 42 and 45 provide no historical posterior for comparison. In the DEV60 repeat, both direct requests completed. Caching cannot be credited with recovering them. The higher cached maximum under the evaluation limit also survives in the table. These shared Linux x86-64 runs give neither a universal speedup nor a latency or peak-memory guarantee.

See the [protocol](../../diagnostics/dev59_benchmark_protocol.json), [original measurements](../../evidence/DEV59_BENCHMARK.json), [DEV60 comparison](../../dev60/performance/DEV60_PERFORMANCE.json) and [DEV62 repetition](DEV62_REPETITION.json). Each comparison records versions, host load, measurement digests, pilot outcomes and the historical fixed requests. Pilot-selected particle counts can differ across hosts. The table uses fixed requests only.

## Polynomial integrals

| Study | Target width | Original met | Successor met | Product terms |
| --- | --- | ---: | ---: | ---: |
| Six models, two strategies | 1/20 | 7/12 | 12/12 | 154 |
| Four models, three ceilings, two strategies | 1/10,000 | 0/24 | 24/24 | 216 |

A valid interval may still exceed its target width. The five original numerical shortfalls remain in the archive. Exact Bernstein products preserve within-cell dependence and cost more per cell. The [independent arithmetic checker](../../dev60/performance/campaign.py) uses power-series antiderivatives. The comparison covers the stated compact polynomial family.

## Reproduce the tables

Use the [reference environment](../../../docs/INSTALL.md) at the repository root.

```bash
python -I -B verification/diagnostics/dev59_numerical.py --check
python -I -B verification/dev60/performance/campaign.py --check
python -I -B verification/dev60/performance/campaign.py --check --receipt verification/dev62/results/DEV62_REPETITION.json
python -I -B verification/dev62/tools/results.py --check
```

The first command reruns the numerical campaign. The next two replay the polynomial certificates and check recorded comparisons. The final command regenerates these tables, [metrics](metrics.json), [trial rows](trials.csv) and [research status](../../../RESEARCH_STATUS.md) in memory. Use `--write` to materialize them. To measure a fresh host, follow the [paired measurement procedure](../../dev60/performance/README.md#reproduction) in a new directory and keep every outcome. Timings are observations, not reproducibility thresholds.

## Test accounting

The [aggregate census](DEV61_CENSUS.json) contains grouped counts from the reviewed DEV61 ledger. Each row gives the selected evidence, raw outcome and overlapping subsets. The public summary is reproducible from these counts. Replaying all inputs requires additional restricted resources. The [reducer](../tools/summarize.py) accepts the reviewed ledger locally and checks all identities against the [frozen population](../../evidence/DEV54_SWEEP_IDENTITIES.csv). See the [review](../README.md) for what the evidence can support.
