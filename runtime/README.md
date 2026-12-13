# FFBBP research runtime

The quickest way to see what the solver does is to run the synthetic journal. It starts with a count and a measurement, revises each input and recomputes the posterior after each change. When the original count returns, the posterior mean returns to its initial value. The journal still records that a correction took place.

This directory contains a public research subset. The [repository root](../README.md) covers the separate Lean mathematics. The runtime has its own file inventory, tests and numerical evidence. Source publication does not certify performance on real observations or grant operational approval.

## Check the downloaded files

From the repository root, enter `runtime/` and keep that directory as the working directory for the commands below. The first two checks need only Python 3.11 or later.

```bash
cd runtime
python3 -I -B ffbbp_build.py check
python3 -I -B ffbbp_build.py status
```

[The entry point](ffbbp_build.py) checks file membership and SHA-256 digests against [the public manifest](PUBLIC_MANIFEST.json). It rejects missing, extra or changed files, links and special files. It excludes the manifest itself, Python bytecode in `__pycache__` and pytest cache files. The reported digest identifies the manifest bytes. Keep an independent copy of the expected digest or verify the source revision before relying on it. A manifest and the files supplied alongside it cannot establish authorship by themselves.

`status` reads the [recorded programme](records/programme.json). It reports open requirements and the available test selection. It runs no numerical tests. The historical policy label in these records describes the original qualification decision. It remains unchanged in this public subset.

The [R8 evidence table](evidence/r8/README.md) records 8,028 historical identities. Check its internal consistency with `python3 -I -B evidence/r8/check.py`. The two byte-identity failures on the changed candidate are preserved even though both checks passed against the historical parent.

The [PR #56 verification record](../verification/PR56_RUNTIME.md) gives results by revision and environment. Run `python3 -I -B ../verification/diagnostics/test_runtime_public.py -v` from this directory for separate checks of the manifest schema, programme dispositions, release refusal and host-specific privacy comparison. These controls are outside the 192 research tests.

### What changed for public review

The public copy removes private storage identifiers from four release records and updates the linked checksums, including the conformance record. The [precision input](docs/precision.md) retains the source text and original model fingerprints. Its compiled executable is omitted. Earlier internal status labels remain in the historical records and source contracts. Keep the public manifest separate from the original R6 and R93 identities.

The S8-E replay uses generated labels for 56 synthetic examples. These labels can be regenerated from the fixed protocol and belong only to the scoring step. This is a known-answer regression test. Restricted evaluation sets, raw journals, machine logs, private links, third-party model weights, licensed data, vendor installations and separately withheld publications are outside this checkout.

## Development build 54

The package version is `2.0.0.post2.dev54+build20261213`. The [DEV54 architecture](../docs/CURRENT_ARCHITECTURE.md) and [programme assessment](../verification/DEV54_PROGRAMME.md) describe the current changes. Exact finite bounds, native backend repairs, complete epoch publication and reproducible packages have separate verification records. The existing DEV53 synthetic models and journal owners are retained. The bounded journal uses schema V3 and the durable count/operator journal uses V2. Open an existing database with the implementation that created it. Use a separate directory for a new database. No automatic migration is supported.

The [previous journal](records/runtime_demo.json) and [previous bounds](records/bounds.json) remain unchanged. Replay those two records in an isolated directory with the pinned dev52 implementation by running `python3 -I -B ../verification/diagnostics/replay_dev52.py` in the public arithmetic environment. This command needs a Git clone containing merge `cfbc8f1`. It also tests refusal and recovery in both directions with temporary databases. The other six records are shared. The ordinary dev53 replay reports the precise record path for each stage.

For `ffbbp demo`, `ffbbp infer`, `ffbbp epoch-demo` and `ffbbp epoch-infer`, pass a missing or empty directory to `--out`. A run stages its inputs and results together before publication. A nonempty destination or a malformed model gives a structured refusal and exit 2. Choose a new path for each successful run. An existing output directory is never cleared. When the output is the current directory (for example, `--out .`), the CLI keeps that directory in place. It needs a writable parent and a filesystem that supports hard links. It links complete files individually and publishes `run.json` last. Treat a directory without that file as incomplete after an interruption. For other destinations the CLI publishes by renaming the staging directory. On Windows this requires removing an existing empty destination immediately before the rename.

The [DEV53 repair verification](../verification/DEV53_REPAIRS.md) preserves the earlier numerical cases and extended selection. New [finite-bound checks](../verification/DEV54_MATHEMATICS.md), [native backend checks](../verification/DEV54_BACKENDS.md) and [distribution/source-sweep checks](../verification/DEV54_DISTRIBUTION.md) run separately from the original 192-test public selection. Epoch `run.json` binds the model, ordered input epochs and posterior by digest.

## Run the synthetic journal

The public CI profile uses Linux x86-64, Debian trixie (glibc 2.41), CPython 3.12.16 and the [replay dependencies](requirements-replay.txt). It selects AVX2 for NumPy's binary64 exponential and logarithm functions and Haswell for both OpenBLAS libraries. Keep virtual environments, generated output and local data outside the checked tree.

```bash
work="$(mktemp -d)"
python3.12 -m venv "$work/env"
py="$work/env/bin/python"
"$py" -m pip install -r requirements-replay.txt
"$py" -m pip check
export OPENBLAS_CORETYPE=Haswell OPENBLAS_NUM_THREADS=1
export NPY_DISABLE_CPU_FEATURES=AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX512_SPR
"$py" -I -B ../verification/diagnostics/public_profile.py
"$py" -I -B ffbbp_build.py demo > "$work/demo.json"
"$py" -I -B - "$work/demo.json" <<'PY'
import json
import sys
with open(sys.argv[1]) as f:
    demo = json.load(f)["demo"]
for row in demo["journey"]:
    print(row["generation"], round(row["mean"], 8), row["change"])
print("Verified generations", demo["replay"]["verified_generations"])
PY
```

The [dev53 example](records/dev53/runtime_demo.json) has six generations, numbered 0 through 5. The initial posterior mean is about 0.26458. Raising the count to five changes it to 0.65135. Withdrawing the count gives 0.19079. Restoring it gives 0.26458 again. The last two generations correct the measurement and mark it unavailable. The demo uses a temporary database and verifies the exported history before removing it. JSON output contains numerical estimates, interval bounds and the replay result.

## Test and reproduce the public subset

Continue in the same shell with the environment above. For a short first check, select the Hermite moment tests and their record.

```bash
"$py" -I -B ffbbp_build.py test --only hermite
"$py" -I -B ffbbp_build.py replay --only hermite
"$py" -I -B ffbbp_build.py test
"$py" -I -B ffbbp_build.py replay
```

The default test selection contains **192 checks in 19 modules** from [tests](tests/). It covers numerical bounds, dynamic inference, revisions and retries, privacy examples, adapter contracts and reproducibility. A missing test, failure, error or skip prevents a pass. Use `test --help` for module names. The selection leaves out five modules associated with the sealed build and its historical records. The 35 checks in `test_programme`, `test_qualify`, `test_r3`, `test_recovery_inputs` and `test_regression` belong to the separate 227-test R6 campaign. The larger [historical source tests](source/tests/) also have their own input and environment requirements.

The replay command computes each selected record and compares canonical JSON bytes. A successful report identifies the stages it actually checked and their SHA-256 digests. The default sequence comprises eight stages.

| Stage | What the comparison covers |
| --- | --- |
| `hermite` | Exact integer moment identities for the selected quadrature orders |
| `precision` | Three-scan model inputs, fingerprints, interval checks and the saved B16 integration results |
| `runtime_demo` | [All six generations](records/dev53/runtime_demo.json) and their replay |
| `bounds` | Numerical error bounds for eleven fixed cases |
| `science_receipt` | The finite synthetic identifiability study and its recorded design |
| `dynamic` | Sequential and batch reference calculations, sampling comparisons and local package discovery |
| `privacy_audit` | The synthetic count budget, an encrypted lookup example and local preflight results |
| `conformance` | Five synthetic interface contracts with their public source digests |

A replay stops at the first discrepancy. Use `replay --only` with one or more stage names to investigate. The comparison includes environment fields. For example, installing additional numerical packages can change the dynamic record. A different cgroup mount can change the privacy record. Processor dispatch and numerical libraries can affect floating-point results even when the source files match. Keep the original records intact when reporting differences.

The [GitHub workflow](../.github/workflows/runtime.yml) compares seven records exactly. It runs `python -I -B ffbbp_build.py privacy-host` separately to report the cgroup mount visible in the job container. This command checks all other privacy fields against the recorded audit and reports `exact_privacy_replay` explicitly. The ordinary `replay` command still requires all eight records to match exactly, including the mount.

The normal precision replay audits saved endpoints. To recompute both 5,832-cell integrations from the B16 sources, use g++ with C++17 support, the MPFR shared library (`libmpfr.so.6`) and the replay environment. This separate calculation takes longer.

```bash
PYTHONPATH="$PWD/source" "$py" -B source/scripts/advance_precision.py \
    --fresh --output-dir "$work/fresh-precision"
```

## Historical comparison jobs

The [runtime workflow](../.github/workflows/runtime.yml) uses the [ci18 runner](../ci18/) for 18 historical comparisons. Each guest starts with a clean environment and its own CPython 3.13.5, AVX512_SKX and SkylakeX profile. The public replay settings above apply only to the 3.12 environment. The original assertions are stricter than the numerical portability diagnostics. Three jobs split the selection by zero-based index.

| Group | Indices | Comparisons |
| --- | --- | --- |
| `a` | 0–11 | D18 quadrature, S8E replay of seven files, eight R83 component hashes and R83 moments 0–1 |
| `b` | 12–14 | R83 moments 2–4 |
| `c` | 15–17 | R83 moments 5–7 |

Check the outcomes for all three jobs and reconciliation at the same revision. The [PR #56 verification record](../verification/PR56_RUNTIME.md) explains how to distinguish a complete receipt from an interrupted run. A compatible processor, a small numerical error or a partial run cannot establish an exact pass. The [earlier campaign](evidence/r8/README.md) recorded 63 native passes and 11 guest passes separately. Model weights, vendor installations and original external data must be obtained separately by authorized researchers.

## Qualification and historical records

```bash
"$py" -I -B ffbbp_build.py review-packet > "$work/review.json"
"$py" -I -B ffbbp_build.py require-release
```

The first command produces a blank checklist covering 74 programme requirements and four external evidence areas. The latter concern model provenance, independent custody, host qualification and prospective scientific evaluation. All dispositions remain open. The second command deliberately exits **2** with `DENY_FULL_RELEASE`. File checks, test results and a public research release cannot grant those approvals.

Use the source checkout for the full public replay. The wheel supports the synthetic journal, while the science study also reads files by their paths in the checkout.

The [historical R6 entry point](historical/R6/ffbbp_build.py) documents the original sealed package. Its `parent`, `previous` and `r2` restoration commands require the complete original materials. The historical `qualify.py` cold run expects the sealed manifest and an in-memory programme rebuild. The standalone `regression/portability.py` report needs `programme_r93.json`. Use the public `ffbbp_build.py` commands above for this distribution. Keep the original missing inputs and historical dispositions explicit when reviewing earlier results.
