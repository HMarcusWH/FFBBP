# Install the FFBBP research runtime

The DEV62 research edition uses the verified `ffbbp-runtime` distribution **2.0.0.post2.dev61+build20261215**. The first example needs a CPU and generated inputs. It uses no camera, dataset, native tracker, network service or Lean installation.

## Choose a profile

| Goal | Environment |
|---|---|
| Run every example in this guide | Linux x86-64, CPython 3.12.16 with `venv`, Bash and the three pinned requirements files below. The reference CI image is `python:3.12.16-trixie`. |
| Review historical results and proofs | A full Git clone including side branches, MPFR 6 ABI (`libmpfr.so.6`), and the [additional tools per workflow](REPRODUCE.md). |
| Reproduce optional CPU backends or private workers | Separate environments and [explicit provenance checks](../verification/dev61/native/README.md). Never install the Python 3.13 worker into the Python 3.12 replay environment. |

A wheel tagged `py3-none-any` describes the FFBBP archive. NumPy, SciPy and other dependencies still need platform-specific binaries. Other hosts require their own checks. Keep generated files outside the checkout in a directory you control.

## Build from the repository root

Use a fresh checkout. For a particular review, check out the requested revision first and retain the output of `git rev-parse HEAD`. A full clone allows later comparisons to archived Git objects.

```bash
git clone https://github.com/HMarcusWH/FFBBP.git
cd FFBBP
git rev-parse HEAD
```

With CPython 3.12.16 selected as `python`, start a Bash session at this root. These commands create a private working directory and activate the environment. The process mask reproduces the reference archive metadata inside that directory.

```bash
set -euo pipefail
umask 022
work=$(mktemp -d)
python -m venv "$work/env"
source "$work/env/bin/activate"
python -m pip install --only-binary=:all: -r runtime/requirements-replay.txt \
  -r runtime/requirements-build.txt -r runtime/requirements-extended.txt
python -I -B verification/dev61/edition.py --check
python -m pip install --no-build-isolation --no-deps .
python -m pip check
python -I -B docs/examples/verify.py -v
```

The [root backend](../verification/dev61/ffbbp_backend.py) assembles the checked source in temporary storage. The replay file pins the base environment, the build file pins the tools and the extended file adds the client for the local service exercise. The [source lock](../verification/dev61/source.json) binds the build inputs. Building directly from `runtime/source/` selects an older edition. Editable installations and manual additions to the Python search path can mix editions.

Expect **six examples** to pass. The [example code](examples/verify.py) checks loaded package files against their installed `RECORD`, rejects a different release and runs the CLI in a fresh directory. This check compares local bytes to their installation record. Independent authentication of acquired wheels is a separate release decision.

## Check the active environment

```bash
command -v ffbbp
python -I -B -c "import ffbbp; print(ffbbp.__version__, ffbbp.__file__)"
ffbbp doctor
```

The command and import paths should be inside the same environment. `doctor` reports interpreter and package versions. The inherited “FFBBP 2.0 private integrated research runtime” help banner describes the research scope. Use distribution metadata and the source manifest for version identity. Continue to the [two-epoch example](QUICKSTART.md).

## Repeat with the package index disabled

First prepare a **local** verification bundle using the activated build environment on a machine matching the intended CPU and interpreter. Run from the repository root. This step accesses the configured package index. The three requirement files together pin 42 distinct dependency and tool versions for this exercise. The smaller runtime closure in the [distribution audit](../verification/dev61/distribution.py) serves a different purpose.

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

Retain the manifest separately under trusted custody. Match the bytes to the reviewed inputs before installation. This local bundle includes third-party wheels and has no general redistribution clearance.

Open a fresh shell with CPython 3.12.16 in that bundle directory. The following commands need no package index. A disconnected machine also tests the absence of hidden network dependencies.

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
cold=$(mktemp -d)
python -m venv "$cold/env"
source "$cold/env/bin/activate"
python -m pip install --no-compile --no-index --find-links wheels --only-binary=:all: \
  -r requirements-replay.txt -r requirements-build.txt -r requirements-extended.txt \
  ffbbp-runtime==2.0.0.post2.dev61+build20261215
python -m pip check
python -I -B verify.py -v
```

## Resolve common setup problems

- **No compatible wheel.** Compare interpreter, operating system and architecture with the chosen profile. Retain the failed package name and version. Substituting a local build changes the provenance.
- **Source verification fails.** Check the revision and start from clean tracked inputs. Rewriting the manifest destroys the comparison.
- **An unexpected package path appears.** Open a fresh shell and activate only the new environment. Use the isolated `-I` examples to diagnose imports.
- **A historical object or private input is missing.** Follow the [reproduction guide](REPRODUCE.md) and report the missing prerequisite. The synthetic first run stays available.
