# DEV54 optional backend repairs and synthetic CPU verification

This work repairs the public GP and graph adapters and exercises their actual
optional libraries in a separately installed CPU environment. It does not
replace the historical U08B lock, admit a trained model, or grant an independent
host or scientific acceptance. Original historical records and assertions are
preserved.

## Implemented repairs

| Finding | Implemented behavior | Check |
| --- | --- | --- |
| GP hyperparameters passed through the default tensor dtype | Initialize the prior mean and kernel variance with explicit binary64 tensors. This avoids an intermediate float32 rounding step in GPyTorch setters. | Native means and covariances against both the existing Torch reference and separate NumPy matrix solves |
| Small fixed measurement noise changed by library defaults | Disable GPyTorch's fixed-noise floor for already validated positive measurement variances. Conditioning still refuses unresolved calculations. | Native regression with variances down to `1e-10`; original parity threshold remains `1e-7` |
| Native output checks could accept NaNs or mismatched lengths | Require the complete expected vector and square matrix, finite means and covariance, symmetry, and a finite covariance spectrum. Compare every coordinate to the reference. | Eight injected malformed outputs, plus reference mean/spectrum/overflow controls |
| Valid extreme coordinates/scales corrupted by intermediate arithmetic | Divide by represented positive scales directly. For overflow in coordinate subtraction, scale each coordinate before subtracting. Refuse values that cannot be represented as finite binary64 inputs. | Closed-form subnormal-length-scale and large-coordinate covariance cases; oversized integers return structured refusals |
| Optional binary-load failures escaped the adapter contract | Convert missing shared-library failures into the existing structured environment refusal. | A controlled native import failure |
| Graph proposals changed the caller's random stream | Restore the CPU RNG on successful and failed evaluations and seed only the CPU generator. Build inputs and layers on the CPU. | Exact RNG-state comparison, deterministic replay, unchanged inputs, and execution-failure rollback |
| Truthy values could enable untrained graph execution | Require `allow_untrained_research is True`. | Strings, integers and other non-boolean values refuse before optional imports |
| Repeated proposal summation made normalization quadratic | Compute the final sum once. Existing arithmetic and returned values are preserved. | Exact output equality and two reductions for 1, 10 and 2,000 candidates |

The changes are in
[`u06_exact_gp_contract.py`](../runtime/source/ffbbp/u06_exact_gp_contract.py),
[`u06b_native_adapters.py`](../runtime/source/ffbbp/u06b_native_adapters.py), and
[`u06b_u05_bridge.py`](../runtime/source/ffbbp/u06b_u05_bridge.py).
The [new regressions](../runtime/source/tests/test_dev54_native_backends.py) keep
their checks separate from the older missing-dependency and source-lock tests.

## Recorded verification

The [reproducer](diagnostics/dev54_backends.py) checks the selected environment
and emits the [source-bound receipt](evidence/DEV54_BACKENDS.json). The measured
profile is CPython 3.12.16 on Linux x86_64, Torch 2.15.0+cpu, GPyTorch 1.15.2,
`linear_operator` 0.6.1 and PyG 2.8.1. Forty distributions are locked by version
and wheel SHA-256 in the
[installation requirements](../runtime/requirements-native-dev54.txt) and
[wheel inventory](evidence/DEV54_NATIVE_WHEELS.json). A new environment without
system site packages installed these requirements with `--require-hashes`;
`pip check` reported no broken requirements. This was a fresh local installation
under the same administrator, not an independent attestation.

| Selection | Measured result |
| --- | --- |
| New backend regressions | 35 passed, zero skips |
| Three existing U06 suites in the native environment | 101 passed; two existing dependency-absence tests skipped because their dependencies are present |
| Combined four-module run | 136 passed, two skips, two expected training/query-identity warnings |
| Independent GP comparison | 25 cases, including 24 training and 24 query points in the largest case; maximum mean error `2.3314683517128287e-15` and covariance error `1.9845236565174673e-15` against separate NumPy solves |
| Native GCN comparison | 74 finite population worlds for each of seeds 0, 17 and 99; largest logit error `1.4874792031438488e-7` against independent dense graph arithmetic, below the unchanged `2e-6` tolerance |
| Native graph invariants | Positive proposal support, normalized mass, batch permutation, singleton consistency, unchanged caller RNG and exact repeated-call outputs |
| Integrated synthetic native filter | Both discrete and continuous population fixtures completed two epochs. Each used 48 logical target evaluations and 32 graph evaluations, matching the reference's logical work. Log evidence agreed exactly; GP mean/covariance differences were at most `5.56e-17` and `2.78e-17`. Each corrected native run reproduced the posterior digest from a fresh run on the revised observations. |

GPyTorch warns when prediction inputs equal training inputs. That equality is
intentional when the synthetic smoother requests moments at its retained
locations. The receipt also records an upstream `torch.jit.script` deprecation
warning. These warnings were retained. No numerical assertion or historical
absence test was weakened to obtain the counts above.

The 2,000-candidate normalization experiment reduced `math.fsum` calls from
2,001 to two and returned exactly identical floats. Seven repeated timings in
the saved receipt gave medians of 34.60 ms before and 0.762 ms after, a measured
45.42-fold ratio for this isolated operation. Timing is observational and is not
a system-wide throughput claim. The deterministic improvement is the change
from quadratic to linear normalization work.

## Reproduce from the repository root

Use a separate CPython 3.12 environment on Linux x86_64. The direct Torch wheel
in the lock is CPU-only and specific to this platform. Do not install this
profile into the frozen public replay environment or the historical U08B worker.

```bash
python3.12 -m venv /tmp/ffbbp-dev54-native
/tmp/ffbbp-dev54-native/bin/python -m pip install \
  --only-binary=:all: --require-hashes -r runtime/requirements-native-dev54.txt
/tmp/ffbbp-dev54-native/bin/python -m pip check
PYTHONPATH=runtime/source PYTHONDONTWRITEBYTECODE=1 \
  PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  /tmp/ffbbp-dev54-native/bin/python -m pytest -q \
  runtime/source/tests/test_dev54_native_backends.py \
  runtime/source/tests/test_u06_gp_graph_contract.py \
  runtime/source/tests/test_u06b_u05_native_bridge.py \
  runtime/source/tests/test_u06c_multiepoch_proposals.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  /tmp/ffbbp-dev54-native/bin/python -I -B \
  verification/diagnostics/dev54_backends.py --out /tmp/ffbbp-dev54-native-replay.json
```

The receipt writer refuses an existing output path. Its environment check
verifies installed versions and agreement between the requirement hashes and
wheel inventory; wheel bytes are checked by the hash-enforced installation.
It does not independently reauthenticate an already modified installed package.

## Qualification that remains open

The exercised GP model has fixed hyperparameters and synthetic training values.
The graph network is explicitly untrained and contributes proposal scores only.
Native and reference agreement on these finite examples does not prove a global
numerical enclosure, general SMC error guarantee, physical calibration, correct
training-data lineage, or production performance. GPU execution, accelerator
parity, independently controlled host reproduction, licensed native portfolio
assets, prospective domain studies and complete model qualification remain
separate obligations. `native_qualified`, `physical_validation`, trained-model
admission and certified total error remain false in the relevant receipts.

The original U08B profile still requires its own Python 3.13, Torch 2.10.0+cpu
and source-pinned PyG CI build. The new PyPI PyG 2.8.1 measurements do not count
as a replay or acceptance of that historical environment.

## Prepare-worker arithmetic handoff

The expanded public source sweep exposed 23 failures in the original U04
service tests and three in its profile broker. The service deliberately gives
its prepare-only subprocess a minimal environment, but that environment also
dropped `OPENBLAS_CORETYPE` and `NPY_DISABLE_CPU_FEATURES`. The coordinator used
the pinned Haswell/AVX2 arithmetic profile while the child selected different
kernels. Their posterior bytes differed and the R81 owner correctly refused
the prepared result.

[`u04_service.py`](../runtime/source/ffbbp/u04_service.py) now carries the
coordinator's explicit numerical selectors through a narrow allowlist:
`OPENBLAS_CORETYPE`, `NPY_DISABLE_CPU_FEATURES`, and `MKL_CBWR` when present.
It retains the minimal environment and fixed one-thread limits. It does not
inherit unrelated process configuration. The complete prepared-posterior byte
comparison, original test assertions and frozen R81 mathematical owner are
unchanged.

All **78 original service and broker cases passed** under the public
Haswell/AVX2 profile after this repair. Two new
[environment controls](diagnostics/test_dev54_worker_profile.py) also passed.
The [verification record](evidence/DEV54_WORKER_PROFILE.json) identifies every
original case, source hashes and raw evidence hashes. These are existing
regression identities, not 78 additional independent scientific results.

```bash
OPENBLAS_CORETYPE=Haswell OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  MKL_NUM_THREADS=1 \
  NPY_DISABLE_CPU_FEATURES=AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX512_SPR \
  python -I -B verification/diagnostics/test_dev54_worker_profile.py -v
PYTHONPATH=runtime/source PYTHONDONTWRITEBYTECODE=1 \
  PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 OPENBLAS_CORETYPE=Haswell \
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  NPY_DISABLE_CPU_FEATURES=AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX512_SPR \
  python -m pytest -p no:cacheprovider -q \
  runtime/source/tests/test_u04_current_service.py \
  runtime/source/tests/test_u08b_profile_broker.py
```
