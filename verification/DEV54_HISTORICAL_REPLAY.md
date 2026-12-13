# DEV54 · Historical numerical-owner replay

**175 original tests across seven numerical-certificate modules passed** with zero failures, errors or skips. This is a fresh replay of the original runtime at [cfbc8f1](https://github.com/HMarcusWH/FFBBP/tree/cfbc8f1d97afbcebbee5d27aaf399d2922f793f0), using its original source hashes and arithmetic environment. It is not a pass of those historical-owner assertions against the current runtime.

The broad current-source sweep correctly refused these old certificate preflights after DEV53 changed `ffbbp/common.py`. N17 also refused the public Python 3.12 environment because its frozen record requires Python 3.13.5. DEV54 preserves both refusal conditions. The [new replay tool](diagnostics/dev54_math_historical_replay.py) extracts the exact earlier Git tree into an isolated directory and runs the unchanged assertions there. It never substitutes the old file into the live checkout or updates a historical source pin.

## Verified inputs and results

| Item | Observed value |
| --- | --- |
| Source revision | `cfbc8f1d97afbcebbee5d27aaf399d2922f793f0` |
| Historical public manifest SHA-256 | `596bd7cb9868b9746829338b3581e3fb203ec56c35e8ac33b2f105df34887326` |
| Historical `common.py` SHA-256 | `743bb3c251324041042b3d057fade5d1685fd98066322a988e3b8401829fda84` |
| Python / libc / MPFR | 3.13.5 / glibc 2.41 / 4.2.2 |
| NumPy / SciPy / pytest | 2.3.5 / 1.17.0 / 9.0.2 |
| Effective NumPy SIMD | `AVX512_SKX=true` |
| NumPy and SciPy OpenBLAS cores | Both `SkylakeX` |
| Original pytest identities | 175 collected, 175 executed in the same order |
| Outcomes | 175 passed, 0 failed, 0 errors, 0 skips |
| Source after execution | Complete file digest mapping unchanged |

The selected modules are the original N15 rate-enclosure, N16 inverse-Beta, N17 log-PDF/Poisson, N18 population, N19 transition, N20 emission and N23 issued-to-ideal tests. Their original test-file hashes, complete ordered identities, full source-inventory digest and raw evidence hashes appear in the [result record](evidence/DEV54_HISTORICAL_NUMERICS.json). The [collection](evidence/dev54_historical/collection.stdout), [execution log](evidence/dev54_historical/pytest.log), [JUnit results](evidence/dev54_historical/tests.xml) and [observed arithmetic profile](evidence/dev54_historical/profile.stdout) are preserved alongside it.

This replay used a fresh virtual environment populated from the unchanged, hash-pinned [strict wheel requirements](../ci18/requirements.txt). The selected original cases test complete certificate equality, parent identities, independent numerical algorithms and their existing refusal controls. Their assertions and evidence files were not edited.

## Reproduce

Use a full clone containing the pinned source commit and a Linux x86-64 host with the required effective SIMD path. An interpreter named `python3.13` is not sufficient by itself: the tool checks the exact patch version, libc, MPFR, package versions and both OpenBLAS cores before extracting or testing the source.

```bash
python3.13 -m venv /tmp/ffbbp-historical-env
/tmp/ffbbp-historical-env/bin/python -m pip install \
  --only-binary=:all: --require-hashes -r ci18/requirements.txt
python -I -B verification/diagnostics/dev54_math_historical_replay.py \
  --python /tmp/ffbbp-historical-env/bin/python \
  --output /tmp/ffbbp-historical-replay
```

Both destinations must be unused. The tool preserves the virtual-environment interpreter path, sets the arithmetic profile only in child processes, suppresses bytecode/cache creation, checks the frozen public-manifest and owner hashes, verifies the complete collected/executed identity list, and compares all source file digests before and after the test session. Its output directory contains the isolated source and raw logs even if a check fails. No code or receipt is copied into the current runtime.

## Acceptance boundary

The report uses `PASS_HISTORICAL_OWNER_ONLY` and explicitly sets `current_runtime_verified_by_this_run=false`. These 175 identities overlap the historical R6/R8 inventory; they must not be added to that inventory as newly distinct cases or used to claim every historical test has passed on one current source revision. Current DEV54 regression coverage, the 18 strict guest receipts and mathematical native elaboration remain separately reported checks.

This host replay is also not a `ci18` guest receipt. The strict guest's boot, source-image, raw serial, identity and aggregate verification requirements remain unchanged. No general continuous-field error bound, external independent acceptance, deployment qualification or release authorization follows from this historical replay.
