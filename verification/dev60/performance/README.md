# DEV60 • Synthetic solver performance and polynomial certificates

The [successor receipt](DEV60_PERFORMANCE.json) records 180 paired dynamic requests and two separate polynomial studies. The [opt-in module](../runtime/ffbbp/dev60_performance.py) leaves the default solver and its original measurements intact. All results are internal development evidence.

## What reproduced

The archived [DEV59 benchmark](../../evidence/DEV59_BENCHMARK.json), [numerical campaign](../../evidence/DEV59_NUMERICAL.json) and [protocol](../../diagnostics/dev59_benchmark_protocol.json) matched the corresponding recovered review-package members byte for byte. The U05 joint model and sampler matched their historical source bodies. A fresh numerical execution reproduced the complete DEV59 receipt byte for byte, including all five exhausted certificates. A separate replay of the 24 polynomial benchmark cases reproduced every certificate hash.

The original dynamic measurement retains **178 successes and two timeouts**. A fresh run of the same frozen procedure completed all 180 trials. Its pilot chose 1,992 graph and 4,096 bootstrap particles. These counts depend on measured pilot times. To isolate changes in execution cost, the paired experiment used the exact historical requests, including the original wall-axis counts of 1,449 and 2,561 particles.

## Paired dynamic experiment

Profiling the two originally timed-out graph requests identified repeated computations in the discrete transition sampler. The successor memoizes six deterministic methods on a private copy of the canonical discrete demo model. Each method retains up to 2,048 entries for one solver call. The original sampler continues to draw all random choices, enforce rejection limits, apply proposal corrections and charge target evaluations. No transition cache survives into the scored call from warmup.

The inherited work ledger counts logical spatial score requests. Across the 180 cached runs, the 737,297 requests for a spatial score produced 625,827 cache hits and 111,470 actual evaluations. These counts are separate from physical posterior target evaluations. The wrapper records each method’s hits and misses alongside the unmodified solver output.

[The driver](measure.py) alternates which route runs first, keeps each seed and starts a fresh worker for every route. Both use the same DEV59 supervisor, warmup seed 900001, ready/go handshake and one-second wall deadline where applicable. Independent batch scoring is outside the solver timer. The reference shares the transition law and separately computes Gaussian and origin terms. Its coordinate errors do not bound full-history total variation.

Each route completed **180/180** requests. Within each pair, the complete canonical solver result, posterior digest, original work counts and errors agreed. For the 178 historical successes, the old posterior digests and work counts also matched. No original posterior was available for either timeout.

| Resource axis | Pairs | Direct median | Cached median | Direct maximum | Cached maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| 256, 512 or 1,024 logical evaluations | 108 | 38.08 ms | 25.05 ms | 124.69 ms | 235.27 ms |
| One-second solver deadline | 36 | 427.86 ms | 237.57 ms | 798.88 ms | 420.16 ms |
| 128 MiB monitored RSS | 36 | 267.51 ms | 166.16 ms | 505.23 ms | 276.60 ms |

The cached implementation was faster in 165 pairs. The remaining 15 and the higher maximum under the logical evaluation ceiling are retained. The highest sampled RSS in memory trials was 49.81 MiB direct and 50.07 MiB cached. Polling can miss transient peaks.

| Intermittent graph seed | Historical | Fresh direct | Fresh cached |
| --- | --- | ---: | ---: |
| 920004 | TIME_LIMIT | 640.33 ms | 302.56 ms |
| 920005 | TIME_LIMIT | 628.18 ms | 417.89 ms |

Both direct requests also passed before optimization. The historical timeouts did not recur here. A timing cause cannot be assigned from these data. The paired run took 291.69 seconds on shared Linux x86_64 with CPython 3.12.16, NumPy 2.3.5 and psutil 7.2.2. One-minute host load rose from 6.00 to 7.86. These observations establish no deployment latency guarantee.

## Exact polynomial cell moments

DEV59 enclosed each likelihood and observable separately. The successor retains the polynomial dependence inside each cell. For the Bernstein basis on the unit interval,

\[
 B_i^m(t) B_j^n(t)
 = \frac{\binom{m}{i}\binom{n}{j}}{\binom{m+n}{i+j}} B_{i+j}^{m+n}(t),
 \qquad \int_0^1 B_k^d(t)\,dt=\frac{1}{d+1}.
\]

After mapping each cell to the unit interval, the producer multiplies control coefficients to obtain the exact prior, joint and signed observable integrals. Multiplying the mean control coefficient by the cell width gives each integral. The global ratio uses sums of unnormalized joint moments. A cell with negative prior or likelihood control coefficients requires subdivision or explicit refusal. A zero joint integral cannot produce a posterior. The report retains exact rational values and directed dyadic output bounds, including any unresolved width at the maximum bit budget. No bisection is needed.

[The checker](campaign.py) reconstructs the subdivision decisions and signs using independent triangular basis conversion. It uses power-series convolution and antiderivatives to recompute every cell and global integral. No oracle value enters refinement or production. The same compact univariate polynomial and rational limits as DEV59 apply. General non-polynomial uncertainty and arbitrary tail mass remain outside this result.

| Study | Requested width | DEV59 widths met | DEV60 widths met | DEV60 cell evaluations per request |
| --- | ---: | ---: | ---: | ---: |
| Numerical, six models × two strategies | 1/20 | 7/12 | 12/12 | 1 or 3 |
| Matched budgets, four models × three ceilings × two strategies | 1/10,000 | 0/24 | 24/24 | 1 |

The original five exhausted numerical enclosures are the signed and interior-zero cases with both strategies, and concentrated with uniform splitting. All remain valid. The successor accepts the exact same inputs, including tolerances and ceilings. One new cell evaluation includes extra coefficient products. The receipt counts 154 product terms across the numerical cases and 216 across the separate matched-budget cases. Counts of cells alone do not measure equal arithmetic work.

## Reproduction

Run from the repository root in the pinned research environment. The quick checks reconstruct the polynomial certificates, validate the dynamic receipt and run small fresh solver parity and refusal tests.

```bash
python -I -B verification/dev60/performance/test_performance.py -v
python -I -B verification/dev60/performance/campaign.py --check
```

For new measurements choose an unused directory outside the checkout. Use the same host for scoring and raw verification. Measured values will vary. Keep every failure.

```bash
out="$(mktemp -d)"
python -I -B verification/diagnostics/dev59_numerical.py --check
python -I -B verification/diagnostics/dev59_benchmark.py --sections polynomial --output "$out/polynomials.json"
python -I -B verification/diagnostics/dev59_benchmark.py --sections dynamic --output "$out/pilot.json"
python -I -B verification/dev60/performance/measure.py --out "$out/paired.jsonl"
python -I -B verification/dev60/performance/campaign.py --paired "$out/paired.jsonl" --pilot "$out/pilot.json" --receipt "$out/receipt.json"
python -I -B verification/dev60/performance/campaign.py --check --paired "$out/paired.jsonl" --pilot "$out/pilot.json" --receipt "$out/receipt.json"
```

The public receipt contains source digests, raw-file digests, per-trial timings, work, errors, cache counters, result digests and the full polynomial certificates. The private evidence includes the complete raw solver responses and fresh pilot receipt. The quick checker verifies consistency and source bindings. Supplying the raw files also reconstructs scores and hashes from those responses. Neither mode certifies that a host was isolated or grants independent acceptance.
