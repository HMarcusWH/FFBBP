# DEV59 portability and native profile boundaries

## Executed local observations

W11 adds an explicit portable replay and installation runner, [dev59_portability.py](diagnostics/dev59_portability.py), with separate contracts for exact finite arithmetic, binary floating-point replay and optional native CPU GP/graph calls. The default accepted runtime, historical exact tests and original native dependency locks are unchanged.

The local receipts are:

| Receipt | SHA256 | Actual scope |
|---|---|---|
| [DEV59_PORTABILITY.json](evidence/DEV59_PORTABILITY.json) | `014d32772151ceab598d6be9afa27bf97c38ac2b7fc730cd889efb0559ffdcfa` | Two fresh CPython 3.12.16 processes, comparison to 3.13.5, and two probes from an offline installed wheel |
| [DEV59_PORTABILITY_PY313.json](evidence/DEV59_PORTABILITY_PY313.json) | `14b698150e3d8613b3c6daae47dc794b67b1af846b292b26231a30f808c5f390` | Two fresh CPython 3.13.5 processes in the separately preserved native dependency environment |

Both receipts pass the stored-evidence checker. The driver is bound at SHA256 `5b32b0b0f1f724806317e69e255f5a60aa6ab22687efdda21711310487682e23`. Runtime bindings include the DEV59 budget and numerical modules, their finite/partition dependencies and five native/dynamic entrypoint source files. The full runtime inventory remains independently bound by [DEV59_SOURCE.json](evidence/DEV59_SOURCE.json).

| Recorded environment | Compiler | Machine / OS | NumPy / SciPy | BLAS build | Result |
|---|---|---|---|---|---|
| CPython 3.12.16 | Clang 23.1.3 | x86_64 / Linux | 2.3.5 / 1.17.0 | OpenBLAS 0.3.30, Haswell dynamic architecture | Exact finite replay and rational-reference numerical checks pass |
| CPython 3.13.5 | GCC 14.2.0 | x86_64 / Linux | 2.3.5 / 1.17.0 | OpenBLAS 0.3.30, Haswell dynamic architecture | Exact finite replay and rational-reference numerical checks pass |
| Fresh wheel environment | CPython 3.12.16 | x86_64 / Linux | Numerical dependencies intentionally absent | Not exercised | Exact standard-library APIs pass in two fresh processes |

These are two interpreter/build profiles on the same host, not two independently administered machines. The captured numerical build metadata includes BLAS/LAPACK name, version and build configuration; loaded-library details are additionally recorded when `threadpoolctl` exists. Missing optional instrumentation is represented as unavailable. Compiler, libc, platform tag, pointer size, byte order, dependency versions, requested thread settings and SIMD metadata remain visible in the receipts.

## Exact finite replay

`FFBBP_DEV59_EXACT_FINITE_REPLAY_V1` runs four finite portfolio certificates: both routing policies at an incomplete budget and an exhaustive budget. Each result includes the immutable target/query binding, observed callback sequence, declared costs, original envelopes, checked intermediate intervals, refusal/scope rules and exact completion where all cells are known. A separately specified polynomial example checks the exact posterior `3/5` inside its adaptive certificate.

Every fresh process produced the same exact core SHA256:

`d4138a66a004fe5b434f3f500a6180720fa1f2b95bb83af0e2aa10b72029ab57`

The 3.12 and 3.13 cores also match exactly. Source hashes are kept outside the canonical mathematical output, so install paths and interpreter metadata cannot manufacture a numerical difference; source identity must still match independently before any cross-environment pair is accepted.

The `PartitionBoundsCache` result types and exact rational strings are portable across these profiles. Canonical serialization never substitutes a floating approximation for a finite certificate. Changing the source, target, recorded policy/cost sequence, exact arithmetic or scope flags causes the corresponding check to fail.

## Numerical replay is a separate contract

`FFBBP_DEV59_NUMERIC_REPLAY_V1` uses a fixed rational positive-definite six-by-six matrix. An independent Fraction Gauss–Jordan reference supplies its solution and inverse, while NumPy calls its installed linear-algebra backend. The checks use absolute thresholds of `1e-12` for the solution and `1e-11` for the inverse. The input, rational reference and binary64 outputs each have their own digest.

In the observed local pair, both same-profile and cross-interpreter binary64 output hashes were exactly equal; maximum cross-profile solution and inverse differences were zero. The versioned tolerance contract remains separate even when exact equality happens. The comparator explicitly reports `exact_hash_equal`, numerical differences and the tolerance verdict as different fields. Tests cover a small numerical difference that passes the tolerance contract while retaining `exact_hash_equal=false`, and a larger difference that fails.

No numerical closeness is applied to an old failed ownership or exact replay comparison. `historical_acceptance_changed`, `exact_acceptance_replaced_by_tolerance` and release/independent-acceptance flags remain false. This small matrix probe records backend behavior; it does not qualify every numerical workload or all library ABI combinations.

## Cold installation

The final wheel is:

`ffbbp_runtime-2.0.0.post2.dev54+build20261213-py3-none-any.whl`

SHA256: `2bb1248190d328fe44197b091f20a3eb21564fd41509af48eca84df625aff49b`.

The runner created a new virtual environment with `system_site_packages=False`, installed this local wheel with `--no-index --no-deps`, and started two isolated `-I -B` Python processes. Each runtime module had to resolve inside that environment's own prefix, and every bound runtime file had to match the measured checkout. Both installed processes reproduced the same exact core as the source runs. The complete setup/install/probe sequence took 4.64 seconds on the loaded host.

This observation qualifies installation and execution of the standard-library-only exact DEV59 interfaces. It does not claim that skipping dependencies is a complete runtime deployment. The receipt explicitly sets `dependency_complete_install_qualified=false`. Separate engineering distribution and native jobs install their declared dependency profiles and exercise the broader runtime. The inherited package version remains unchanged; source and wheel hashes identify this candidate payload.

## Optional native CPU profiles and CI

The runner can invoke the real existing `native_gpytorch_exact_regression` and `native_pyg_logits` entrypoints. When the complete optional dependency set exists, it evaluates a fixed three-training-point/two-query-point GP, compares its moments against the existing exact Torch reference, and runs an eight-world untrained graph proposal twice. Native results must preserve the caller's CPU RNG state. Device selection is explicitly CPU; an untrained proposal is not admitted as a trained or independently qualified model.

The local 3.12 environment has no Torch/GPyTorch/PyG set. The preserved 3.13 environment has Torch 2.10.0+cpu but lacks GPyTorch, `linear_operator` and PyG. Both therefore correctly report native `NOT_EXECUTED`; their cross-native comparison is `NOT_COMPARABLE`. No packages were added to the preserved historical native environment.

The engineering workflow's hash-pinned CPython 3.12.16 CPU profile is the place to run this optional GP/PyG contract with `--require-native`. Linux/Windows portability matrix jobs run their own fresh profile probes. Their candidate-specific workflow artifacts, rather than these local Linux receipts, are the evidence for those executions. Only environments actually present in a checked artifact receive observed-pass status. There is no inferred ARM, GPU, Windows, independent-host or general ABI qualification from the local results.

The full tracker/detector historical dependency campaign in [DEV59_NATIVE.json](evidence/DEV59_NATIVE.json) is a separate source-scoped observation. Its original 272 identities and explicit profile must retain their own checker, asset bindings and replay conditions. The small GP/PyG portability probes neither replace nor add pass credit to those historical identities.

## Validation and reproduction

Seven portability tests verify two fresh processes, exact rational references, cross-source refusal, unavailable optional profile accounting, the distinction between exact and numerical equivalence, mutation of receipt/scope fields, and a requested-but-unexecuted profile. A missing required NumPy/native profile is recorded and produces nonzero exit status; it cannot silently become a passing CI capability.

```bash
python -I -B verification/diagnostics/test_dev59_portability.py -v
python -I -B verification/diagnostics/dev59_portability.py \
  --output /new/path/portability.json --require-numpy \
  --wheel /path/to/ffbbp_runtime.whl
python -I -B verification/diagnostics/dev59_portability.py \
  --output /new/path/native-portability.json --require-numpy --require-native
python -I -B verification/diagnostics/dev59_portability.py \
  --output /new/path/second-profile.json --require-numpy \
  --compare verification/evidence/DEV59_PORTABILITY_PY313.json
python -I -B verification/diagnostics/dev59_portability.py \
  --check verification/evidence/DEV59_PORTABILITY.json
```

A new output path is required. `--compare` requires matching runtime source and a checked prior record. Stored checks re-evaluate the exact finite certificate arithmetic and validate source/record hashes, profile status and comparison reductions; they do not represent fresh subprocess/native execution. Independent acceptance and release authorization remain false throughout.
