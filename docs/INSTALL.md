# Install FFBBP and run the first example

**Start here for the two-sensor experiment.** You need Linux x86-64, a CPU, Git, Bash, CPython 3.12.16 with `venv` and access to a package index. The inputs are synthetic. You can run the demo without an external dataset, model weights, a camera or a Lean installation.

The **DEV62 research edition** uses **`ffbbp-runtime 2.0.0.post2.dev61+build20261215.1`**. That is the expected installed version. The paper and guides use DEV62 to identify the research edition. All commands below use a corrected build of the DEV61 runtime. For the original paper baseline, follow the [maintenance guide](../verification/maintenance/README.md).

Already installed? [Check the active environment](#check-the-active-environment) or go to the [quickstart](QUICKSTART.md). For a machine without a package index, [prepare a local bundle](#repeat-with-the-package-index-disabled) on a matching system first.

## Build from the repository root

**1. Get the code.** In a new Bash session, choose a directory where you want the checkout. Skip the clone if you already have the intended revision. Record the printed Git hash with your results.

```bash
git clone https://github.com/HMarcusWH/FFBBP.git
cd FFBBP
git rev-parse HEAD
```

**2. Install and test.** Check that `python --version` prints `Python 3.12.16`. Start in the directory containing the root `pyproject.toml`. Keep this session open for the next steps.

```bash
set -euo pipefail
umask 022
work=$(mktemp -d)
python -m venv "$work/env"
source "$work/env/bin/activate"
python -m pip install --only-binary=:all: -r runtime/requirements-replay.txt \
  -r runtime/requirements-build.txt -r runtime/requirements-extended.txt
python -I -B verification/maintenance/ffbbp_maintenance.py --check
python -m pip install --no-build-isolation --no-deps .
python -m pip check
python -I -B docs/examples/verify.py -v
```

Expect `No broken requirements found.` and **six tests ending in `OK`**. The [examples](examples/verify.py) run the CLI outside the checkout and check that Python loaded the installed files listed in the wheel’s installation record. The example runs use separate temporary directories.

The [build backend](../verification/maintenance/ffbbp_maintenance.py) checks the [source manifest](../verification/maintenance/source.json) and assembles the selected edition. Installing directly from `runtime/source/` selects an earlier version. The three requirements files pin the replay environment, the build tools and the extra client used in the local service exercise. The `umask` matches the archive metadata used for comparison.

## Check the active environment

**3. Verify the executable and package.**

```bash
command -v ffbbp
python -I -B -c "import ffbbp; print(ffbbp.__version__, ffbbp.__file__)"
ffbbp doctor
```

Both paths should be inside `$work/env`. Look for the version above and `LOCAL_RESEARCH` in the diagnostic output. The CLI help still contains the historical phrase “private integrated research runtime”.

**4. Run the [two-sensor example](QUICKSTART.md).** Then [change one report](OWN_DATA.md) and compare the probabilities. To return to this installation later, save the path printed by `echo "$work/env"`. In a new Bash session, activate that directory’s `bin/activate` script with `source`. A temporary directory can disappear after a restart. Choose a persistent private directory for `work` if you intend to keep the environment.

## Repeat with the package index disabled

**On the connected machine**, use the same OS, CPU architecture and interpreter as the destination. Return to the checkout root with the installed environment active. This step downloads the wheels for all 42 pinned dependencies and tools, builds the FFBBP wheel, copies the tests and prints the bundle location.

```bash
pack=$(mktemp -d)
mkdir "$pack/wheels"
python -m pip download --only-binary=:all: --dest "$pack/wheels" \
  -r runtime/requirements-replay.txt -r runtime/requirements-build.txt \
  -r runtime/requirements-extended.txt
python -m pip wheel --no-build-isolation --no-deps --wheel-dir "$pack/wheels" .
cp runtime/requirements-{replay,build,extended}.txt docs/examples/verify.py "$pack"
(cd "$pack" && sha256sum requirements-*.txt verify.py wheels/*.whl > SHA256SUMS)
printf 'Local bundle at %s\n' "$pack"
```

Save a trusted copy of `SHA256SUMS` separately. Transfer the bundle, including the `wheels` directory, and check the manifest against that copy. The hashes detect changes to the files after collection. Authenticating the original publishers requires separate evidence. Keep these third-party wheels local to the review. The [distribution audit](../verification/dev61/distribution.py) uses a smaller set for its runtime-only checks.

**On the destination machine**, open a fresh Bash session in the bundle directory. The following installation uses only local wheels.

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
cold=$(mktemp -d)
python -m venv "$cold/env"
source "$cold/env/bin/activate"
python -m pip install --no-compile --no-index --find-links wheels --only-binary=:all: \
  -r requirements-replay.txt -r requirements-build.txt -r requirements-extended.txt \
  ffbbp-runtime==2.0.0.post2.dev61+build20261215.1
python -m pip check
python -I -B verify.py -v
```

Expect an `OK` next to each file, followed by a successful dependency check and the same six tests. The isolated package index test does not by itself establish network isolation.

## Resolve common setup problems

| Symptom | Check first |
|---|---|
| No compatible wheel | Check `python --version` and `uname -m`. The reference Python image is `python:3.12.16-trixie` on Linux x86-64. The FFBBP wheel is pure Python, but NumPy and SciPy require platform builds. Record any other profile separately. |
| Source verification fails | Confirm the revision with `git rev-parse HEAD`. Check for modified build inputs with `git status --short`. Start from clean inputs before comparing results. |
| CLI missing or package loaded from another location | Activate the fresh environment, remove manual Python search paths and repeat the [path checks](#check-the-active-environment). Editable installations can mix editions. |
| Output directory already contains a run | Keep that result and start a new [example](QUICKSTART.md) in a fresh directory. |
| Missing historical source, optional worker or proof tool | Follow the [reproduction guide](REPRODUCE.md) for additional prerequisites. Keep [optional workers](../verification/dev61/native/README.md) in their own environments. |
