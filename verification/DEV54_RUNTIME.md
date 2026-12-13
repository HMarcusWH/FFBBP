# Development build 54 · Runtime integration repairs

## Complete epoch output publication

`epoch-demo` and `epoch-infer` previously wrote `model.json` and `epochs.json` before the solver finished. They could also replace files in an existing output directory. A failed calculation could therefore leave incomplete inputs or a mixture of runs.

The [CLI](../runtime/source/ffbbp/cli.py) now checks the output directory before input access or computation, completes inference, stages all output files and publishes the completed directory. For `--out .`, it preserves the current directory and publishes `run.json` last using exclusive hard links. The new epoch record binds the model, ordered input epochs and posterior by digest. It does not change the posterior or add a new observation.

Six [new controls](diagnostics/test_dev54_epoch_outputs.py) pass: round-trip result and input agreement, existing-run refusal before input access, inference failure, interrupted metadata publication, current-directory identity and concurrent output creation. All twelve [prior CLI controls](diagnostics/test_cli_outputs.py) also pass. The original epoch inference comparison remains in the source sweep.

## Coordinator and worker arithmetic agreement

The broad source sweep exposed 23 failures in the current service and three in its profile broker. The worker's deliberately restricted environment dropped `OPENBLAS_CORETYPE` and `NPY_DISABLE_CPU_FEATURES`. Its coordinator used the public Haswell/AVX2 arithmetic profile, while the worker selected different available instructions. The R81 owner's exact prepared-result check correctly refused the mismatched result.

The [worker environment](../runtime/source/ffbbp/u04_service.py) now preserves only the explicit numerical-selection variables `OPENBLAS_CORETYPE`, `NPY_DISABLE_CPU_FEATURES` and `MKL_CBWR`, while retaining the existing isolated import path and one-thread limits. It does not forward arbitrary environment variables. The posterior comparison, owner checks and numerical assertions are unchanged.

All 78 original tests in `test_u04_current_service.py` and `test_u08b_profile_broker.py` pass under the public profile. Two [new controls](diagnostics/test_dev54_worker_profile.py) check the allowlist and fixed worker settings. This verifies arithmetic consistency on that profile; it does not qualify every BLAS implementation or hardware target.

## Worker launcher and cleanup

The public source lacked the shell entry file used by the C4B supervisor. The [entry file](../runtime/source/scripts/p1_c4b_cgroup_entry.sh) is now included in the source and wheel payload. It writes its process identity into the caller's admitted cgroup before executing the fixed worker. Missing paths or a failed join stop execution. The existing real-host admission checks remain in force.

The [supervisor](../runtime/source/ffbbp/p1_c4b_supervisor.py) also closes the grant-input pipe when refusing a worker before grant delivery. This prevents a leaked descriptor and gives a waiting worker EOF. The malformed-hint test now waits for its grant before emitting the deliberately invalid hint, so it consistently reaches the assertion's intended stage instead of racing an earlier worker-exit refusal.

All 29 existing C4B contract and simulated supervisor cases pass with warnings treated as errors. These use regular files and controlled local subprocesses to check protocol order and refusal. They are **not kernel-enforcement, independently delegated host or adversarial confinement qualification**.

## Image fixture compatibility

Pillow 13 refuses to save mode `I` directly as PNG. One detector test therefore stopped while constructing its input, before reaching the detector's unsupported-mode assertion. The [fixture](../runtime/source/tests/test_r02_detector_core.py) now explicitly encodes that integer image as a 16-bit PNG. The original test identity and `IMAGE_MODE_NOT_ADMITTED` refusal assertion are retained. All three unsupported-image-mode cases pass with warnings treated as errors. This is a fixture repair; it grants no native detector or checkpoint qualification.

## Replay

Install the public and extended test environments as described in the [runtime guide](../runtime/README.md). From the repository root:

```bash
python -I -B verification/diagnostics/test_dev54_epoch_outputs.py -v
python -I -B verification/diagnostics/test_cli_outputs.py -v
python -I -B verification/diagnostics/test_dev54_worker_profile.py -v
cd runtime/source
PYTHONPATH="$PWD" PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1 \
  python -B -m pytest -p no:cacheprovider -W error -q \
  tests/test_u04_current_service.py tests/test_u08b_profile_broker.py \
  tests/test_p1_c4b_cgroup_contract.py tests/test_p1_c4b_supervisor_simulated.py \
  'tests/test_r02_detector_core.py::test_unsupported_image_mode'
```

Retain the public arithmetic environment when executing the worker tests. Tests in different selections can overlap; these counts do not add new identities to the historical 8,028-case total. The [regression sweep](diagnostics/dev54_regression.py) records source and identity bindings for a complete selection.
