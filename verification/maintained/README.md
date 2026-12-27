# Maintained historical checks

The [workflow](../../.github/workflows/maintained.yml) answers [issue 70](https://github.com/HMarcusWH/FFBBP/issues/70) for the [locked corrected edition](../maintenance/source.json). Each of the 8,028 historical identities has one disposition. The expected number of passing tests is 8,022 when the additional controls are included.

| Environment | Historical checks required to pass | Additional checks required to pass |
| --- | ---: | ---: |
| Public CPython 3.12.16 on Debian trixie, eight shards | 7,813 | 38 direct likelihood tests |
| CPU Torch with the hashed DEV54 wheels | 23 | 35 backend tests |
| Dedicated Linux worker host | 113 | 0 |
| **Total required** | **7,949** | **73** |

The other **79** historical identities require [external assets or environments](native.md). Every one must still collect in its assigned module. The runner deselects only the [pinned fingerprints](external.json) before execution. An unavailable dependency anywhere else fails the job. A successful run grants no credit for the 79 and makes no release or independent scientific acceptance decision.

## Inspect one case

Use a fresh virtual environment with the public replay and extended dependencies installed. The following command generates the entire plan without running a test.

```bash
work=$(mktemp -d)
python -I -B verification/maintained/plan.py --out "$work/plan"
```

* `map.csv` joins every frozen digest to its public display label, historical R8 selection result, unadapted corrected outcome, profile, test module and maintained outcome. Before a run the outcome is unverified.
* `external.csv` lists each outstanding check with its prerequisite. The remaining asset groups are enumerated in [native.md](native.md).
* `additional.csv` records the [73 new or post-R8 cases](extra.json) separately.

The public ledger abbreviates parameter values. Search by the SHA-256 of the full JUnit identity, including parameters. The runner checks both the [R8 snapshot](../../runtime/evidence/r8) and the [DEV54 identity ledger](../evidence/DEV54_SWEEP_IDENTITIES.csv). Original tests and verdicts stay in place. The [corrected-build census](../../paper/current/census.json) and its overlapping restored-input run remain separate observations. The latter contributed no transferred passes. The extra U01 collection error in the original sweep was a module failure. All 26 real U01 tests must execute here.

### Corrected baseline

The [archived source manifest](../maintenance/dev62-rc2.json) identifies the edition used for the published census. The [current source](../maintenance/source.json) has a separate digest. The runner checks both identities and requires new executions for the current source. For S7-D, stricter checks on epochs and masks change the seed of the protocol generator. The runner checks the new observations against a separate digest and scores the original observations with their original truth labels.

The [primary outcome ranges](baseline.json) come from a fresh unadapted sweep before fixture repairs. They use inclusive zero-based row numbers in the pinned DEV54 ledger, excluding the header. All unlisted rows passed. The runner checks the source, historical ledger and disposition totals against the published census. The unobserved group consists of the 26 U01 cases blocked by collection. The 109 inherited observations used the original R6 fixtures with the corrected source. The 40 custody cases used the unmodified public overlay.

| Unadapted primary outcome | Historical count | Required in CI | External |
| --- | ---: | ---: | ---: |
| Passed | 7,128 | 7,128 | 0 |
| Failed | 523 | 478 | 45 |
| Error | 328 | 294 | 34 |
| Skipped | 23 | 23 | 0 |
| Unobserved | 26 | 26 | 0 |

This accounts for 821 of the 900 primary non-passes in the required suite. The 294 errors in that column count required counterparts for errors. The 294 recoveries in the overlapping restored-input run were counted independently.

## What changed for the 432 losses

| Area | Earlier passes lost | Maintained check |
| --- | ---: | --- |
| [History](history.md) | 394 | Reissue the source graph and dependent certificates. Require independent arithmetic and specific mutation refusals. Exercise the changed likelihoods directly. |
| [Reporting and validation](certificates.md) | 33 | Derive the new model identities. Check normalization first and use mass-preserving mutations to reach the support and discrepancy checks. |
| [Legacy policy](owners.py) | 4 | Derive the independent reader policy from the original by changing only the matrix digest. Require the exact committed-head and model-fixture refusals. |
| [Synthetic study](studies/README.md) | 1 | Compare protocols, observations and scoring truth before accepting a new freeze. Retain the original outcomes, including abstentions. |

Additional repairs cover missing witnesses, archived inputs, owner maps, journal fixtures, the public custody overlay and execution profiles. See [the numerical checks](certificates.md) for the B017 independent reviews and the D18 and R83 binary64 comparisons. No numerical implementation in the wheel changed in this work.

## Parent ownership across editions

The literal assertions that every byte in a private predecessor survives unchanged are inapplicable to a corrected public edition. The maintained U01 and R92 checks keep their original names for identity matching. They check all public members belonging to each parent, using [committed projections](owners.json). They do not claim access to omitted members.

| Parent | Original paths | Paths present and checked in the corrected edition |
| --- | ---: | ---: |
| R84 mathematical source | 2,724 | 1,494 |
| C4B product additions | 62 | 54 |
| R91 service parent | 2,911 | 1,646 |

Each range is inclusive and zero-based in the sorted 1,699-file source inventory. The digest covers both paths and their content hashes. The runner verifies a pristine stage before preparing test fixtures. U01 also checks the contested verifier, the original trace import after reversing the allowed port, the separate issued-context adapter, the live release guard, and the actual R84 conditional bounds. R92 retains the full parent count and the [independently recorded parent digest](../dev60/baseline/owner-maps.json) in the policy. To verify the projection from the original R6 ZIP privately, run `python -I -B verification/maintained/owners.py "$R6_ZIP"`. No archive upload or extraction is needed.

## Run and reconcile

Use the [workflow](../../.github/workflows/maintained.yml) for the exact installations and host requirements. Each module runs in a new interpreter and a disposable copy. The package source must remain byte-identical except for the audited digest-only substitutions in the listed D24 and B017 programs. The test process must leave the prepared source inventory unchanged.

```bash
set -eu
work=$(mktemp -d)
mkdir "$work/arithmetic"
runner=verification/maintained
export OPENBLAS_CORETYPE=Haswell OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export NPY_DISABLE_CPU_FEATURES=AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX512_SPR
python -I -B "$runner/test_gate.py" -v
python -I -B "$runner/history.py" --verify > "$work/arithmetic/history.json"
python -I -B "$runner/cert.py" --verify > "$work/arithmetic/cert.json"
for n in 0 1 2 3 4 5 6 7; do
  python -I -B "$runner/run.py" --profile "public-$n" --out "$work/reports"
done
```

Public shard 0 requires a real non-delegated cgroup v2 mount. Run the native and host profiles in their respective isolated environments. Each uses the same runner with `--profile native` or `--profile host`. Collect the ten JSON receipts in one reports directory. Use one identical `--commit` value on all commands when combining CI results.

```bash
python -I -B verification/maintained/publish.py --reports "$work/reports" \
  --arithmetic "$work/arithmetic" --out "$work/census"
```

The [pytest plugin](probe.py) checks complete collection and observes setup, call and teardown. The [runner](run.py) reconciles these with JUnit and the process return code. Missing, duplicate, unexpected, skipped, failed or errored cases fail the run, including expected failures and unexpected passes. The [publisher](publish.py) requires a disjoint, complete union, valid arithmetic receipts, matching source and commit, and one report per environment. CI publishes the maps and environment summaries in the **maintained-census** artifact, with per-module observations in each profile artifact.
