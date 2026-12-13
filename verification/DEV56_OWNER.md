# DEV56 · Numerical source identity and measured behavior

The seven unchanged N15–N20 and N23 test modules still require the original source. On the historical CPython 3.13.5 profile, **all 35 current refusals identify the old hash of `ffbbp/common.py`**. The N17 case previously stopped by the Python version reaches that same check. A separate comparison found matching outputs for the measured B017 numerical paths on both source trees. The comparison gives **zero additional passes** to the historical ledger.

## Original assertions

The [audit](diagnostics/dev56_owner.py) extracts the original [cfbc8f1 source](https://github.com/HMarcusWH/FFBBP/tree/cfbc8f1d97afbcebbee5d27aaf399d2922f793f0/runtime/source) from Git and copies the [DEV56 candidate](evidence/DEV56_SOURCE.json) into a separate temporary directory. It verifies both complete inventories before and after execution and checks the seven original test-file hashes. Each run starts in a new Python process. No test, certificate, source lock or imported module is replaced.

| Source | Files | Passed | Failed | Setup errors | Skipped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 1,678 | 175 | 0 | 0 | 0 |
| DEV56 | 1,690 | 140 | 8 | 27 | 0 |

The preserved [owner receipt](evidence/DEV56_OWNER.json) identifies the 35 refusals. Each run had to match the exact [175 ordered selectors](evidence/DEV54_HISTORICAL_NUMERICS.json). The SHA-256 set of actual refused pytest identities had to equal the 34 original owner slots and the one N17 ABI slot in the [sweep](evidence/DEV54_SWEEP_IDENTITIES.csv). Parameter labels in the display column can be aliases, so the audit uses the frozen identity hashes.

The [source difference](https://github.com/HMarcusWH/FFBBP/compare/cfbc8f1d97afbcebbee5d27aaf399d2922f793f0...00dd28cdaa278ef1e995b5d5fbd971af6a27081a) introduced a stricter timeout check and overflow-safe normalization. CPython function-entry monitoring on the two pytest processes observed no calls to `common.normalized`. On each tree all ten `Budget.__post_init__` calls occurred during module loading, with identical default budgets including the float timeout 120.0. The changed behaviors for extreme weights and invalid timeouts remain important elsewhere. Current owner refusals stop some historical tests early, so the call counts alone are insufficient to compare their mathematics.

### Expected-error tests that encounter the wrong precondition

Of the 140 current pytest passes, **50 raised a refusal naming the common source file during the test call**. They break down as N15 (6), N16 (14), N17 (4), N18 (9), N19 (9), N20 (2) and N23 (6). The same monitor observed zero such passes on the original tree. CPython exception monitoring joins the active call-phase selector to the successful JUnit result. The receipt preserves their exact names separately from the 35 unsuccessful outcomes.

For example, [N23's numerical bound mutation](../runtime/source/tests/test_b017_n23_issued_ideal.py) expects the reviewer to refuse the supplied document. The [reviewer](../runtime/source/tools/verify_b017_n23_independent.py) checks N16 source ownership before comparing the altered bound, so the original source lock can satisfy the expected exception. Keep the pytest pass as observed, but require fresh evidence that the intended mutation check was reached before crediting that behavior on this owner. For new owner-specific controls, check a valid positive example first and then verify each precise refusal cause.

## Paired numerical measurements

The diagnostic exercises the existing runtime functions using the original C06/C08 protocol and model checks. It hashes ordered, newline-delimited canonical JSON rows containing the input keys and numerical outputs. Binary64 scalars are recorded as hexadecimal values or round-trippable finite JSON numbers. All row counts and hashes must agree between trees within each environment, with no tolerance. The 11 transcripts total **33,333 rows per tree and environment**. Their digests also matched across these two local Python environments. Rows measure separate numerical quantities and can share inputs.

| Path | Rows in each source and environment |
| --- | ---: |
| Initial Q2 worlds and masses | 1,058 |
| N15 target rates | 320 |
| N16 and N17 quantile, shape and log density tuples | 20 |
| N17 Poisson values | 3 |
| N18 population rows | 23 |
| N19 group calls | 89 |
| N19 spatial configurations | 5,030 |
| N20 initial and two follow-up emission sets | 546 + 12,962 + 12,962 |
| N23 singleton perturbation probes | 320 |

N20 uses the original conservative support superset. For every one of its 26,470 signatures the two native likelihood routes must agree exactly and be positive. The N23 probes move the two coordinates in opposite directions within the original node radius of $10^{-14}$ and compare spatial and emission outputs. This is a finite sensitivity diagnostic. It supplies no replacement N23 transport proof, no uniform floating-point guarantee and no certificate for a new owner.

## Reproduction

In a full clone, use the Linux CPython 3.12.16 engineering environment and CPU settings in [engineering.yml](../.github/workflows/engineering.yml). Public CI reruns the numerical comparison for this environment. The [reconciler](diagnostics/dev56_reconcile.py) separately pins the entire saved receipt, checks agreement across the two profiles, and matches all 35 unsuccessful identities and 50 flagged passes to the frozen ledger. It cannot rerun the historical tests without the historical environment.

```bash
python -I -B verification/diagnostics/dev56_owner.py --check
```

For the additional two numerical transcripts, all 350 original pytest executions and the function-entry observations, also prepare the [historical environment](DEV54_HISTORICAL_REPLAY.md). This mode checks CPython 3.13.5, glibc 2.41, MPFR 4.2.2, the original package versions, AVX512_SKX and both SkylakeX OpenBLAS cores.

```bash
python -I -B verification/diagnostics/dev56_owner.py --check \
  --historical-python /tmp/ffbbp-historical-env/bin/python
```

The historical mode succeeds only when it reproduces the expected current refusals alongside the historical passes. The underlying pytest exit codes remain 1 and 0 respectively. The next qualification step is to issue a separately versioned current-source producer and independent numerical review for the affected certificate chain, preserve the earlier receipts and validate the new claims against the candidate. This diagnostic grants no scientific acceptance or release authority.
