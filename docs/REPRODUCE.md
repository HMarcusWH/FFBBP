# Reproduce an FFBBP result

For the **revised article**, use the [six calculations and four plots](../paper/current/README.md). After installation run `python -I -B paper/current/reproduce.py` from the repository root. The numbered exhibits below belong to the original 47-page preprint.

Choose the result you want to check. Each route below answers a different question. Start in the repository root and keep generated files in a new directory outside the checkout.

| My goal | Start here | Evidence to compare |
|---|---|---|
| Run the software | [Install](INSTALL.md), [run the demo](QUICKSTART.md) and [vary a report](OWN_DATA.md) | The four run files, the conditioning event and the numerical status |
| Check an original table or plot | [Reconstruct the paper exhibits](#reconstruct-the-paper-exhibits) | Underlying numbers, units, edition and display rounding |
| Check a result from the installed API | [Reference environment](#reference-environment) and [installed behavior](#installed-behavior) | Exact test selections and numerical tolerances |
| Investigate a scientific claim | [Claims](../verification/dev62/CLAIMS.md), [recorded evidence](#review-evidence-and-limits) and [mathematical checks](#review-mathematical-evidence) | Assumptions, code, tests, proof statements and remaining limits |
| Run a fresh benchmark | [Measurement protocol](../verification/dev60/performance/README.md) | Workload, hardware, raw outputs, timeouts and scored pairs |

## Reconstruct the paper exhibits

Find the identifier in the [paper companion](../paper/README.md), then use the [exhibit guide](../paper/exhibits/README.md) to locate its inputs. These commands use the Python standard library. The first checks the recorded results. The second writes the reconstructed display data into a new directory.

```bash
python -I -B paper/exhibits/reproduce.py --check
saved=$(mktemp -d)
python -I -B paper/exhibits/reproduce.py --out "$saved/exhibits"
printf 'Display data in %s\n' "$saved/exhibits"
```

This procedure reuses the recorded observations. A new measurement needs its own run identifier and host description. See the [results index](../verification/dev62/results/README.md) for the repeated comparisons and their limitations.

## Reference environment

Activate the [root installation](INSTALL.md). Use a full Git checkout for historical review. Keep the same Bash session for the remaining commands. The following settings reproduce the [DEV61 numerical profile](../.github/workflows/dev61.yml) on Linux x86-64 with CPython 3.12.16 and a Haswell-compatible CPU. Record differing hardware and library settings as a separate profile.

```bash
set -euo pipefail
umask 022
export OPENBLAS_CORETYPE=Haswell OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
export NPY_DISABLE_CPU_FEATURES=AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX512_SPR
out=$(mktemp -d)
git rev-parse HEAD > "$out/revision.txt"
git status --porcelain > "$out/working-tree.txt"
python -m pip freeze --all > "$out/packages.txt"
ffbbp doctor > "$out/doctor.json"
python -I -B verification/maintenance/ffbbp_maintenance.py --check | tee "$out/source.json"
```

Record any local edits before relying on the commit identifier. The [source manifest](../verification/maintenance/source.json) binds the 1,699 staged source files. Read the corrected source digest from its `source_sha256` field. The [original paper baseline](../verification/dev61/source.json) has digest `09a66bb40e3a20af664df2dba83f8af742554df2b7585a0153879539804a78c8`. A package build under a different mask can preserve member contents while changing archive metadata and permission-sensitive fixtures.

## Installed behavior

Keep `FFBBP_DEV61_SOURCE` unset for the first two runtime test modules. The bounds runner requires an explicit path, so select the active installation for that command only.

```bash
unset FFBBP_DEV61_SOURCE
python -I -B docs/examples/verify.py -v
python -I -B docs/examples/check_inputs.py -v
python -I -B verification/dev61/tests/test_tails.py -v
python -I -B verification/dev61/tests/test_posterior.py -v
site=$(python -I -B -c "import sysconfig; print(sysconfig.get_path('purelib'))")
FFBBP_DEV61_SOURCE="$site" python -I -B verification/dev61/tests/test_bounds.py -v
```

The first two commands run six installed examples and four input exercises. The three runtime suites run 12 count checks, eight posterior checks and eight bounds checks. The [CLI example](QUICKSTART.md) requires exact file agreement within a run environment. For different numerical profiles compare the same states, origin labels, support, claims and status first. Record the numeric tolerances and their justification before comparing probabilities. Keep both records when their digests differ.

## Offline end-to-end verification

Use a clean checkout, the reference machine profile above and an active environment containing the three pinned requirements sets. Keep the output directories outside the checkout. The driver installs the rebuilt wheel in a new environment each time. It uses no package index or hosted runner. Allow a temporary loopback HTTP listener for the service exercise.

```bash
runs=$(mktemp -d)
suite=verification/dev62/end_to_end
python -I -B "$suite/run.py" --out "$runs/first"
python -I -B "$suite/run.py" --out "$runs/second"
python -I -B "$suite/compare.py" "$runs/first" "$runs/second" --check
```

`--check` verifies the [recorded inputs and results](../verification/dev62/end_to_end/README.md#verification-receipts). It requires the Git history containing the measured revision. For new input revisions, use `--out "$runs/receipts"` in place of `--check` and review the differences. The [suite guide](../verification/dev62/end_to_end/README.md) explains exactly which outputs are compared and how to diagnose failures.

## Verify the published commands

With an active installation, `python -I -B verification/dev62/tools/reader.py --installed` runs the README experiment, quickstart, manual and API blocks offline. To test cloning and package installation as well, run the following command on a trusted checkout. This exercise needs Git, Bash, package index access and space for a temporary clone and wheels.

```bash
python -I -B verification/dev62/tools/reader.py
```

The [runner](../verification/dev62/tools/reader.py) executes the command blocks in the README, installation, quickstart and API guides. The clone command resolves locally to the revision under test. Fresh environments exercise installation from the checkout and from the local wheel bundle. A successful run prints the Git revision. A separate public download check is needed to verify external access.

## Review evidence and limits

The checks below select recorded examples, validate the historical comparisons and rebuild the public summary. Follow the [requirements register](../verification/dev62/REQUIREMENTS.md) to see which independent decisions remain open.

```bash
python -I -B verification/dev62/register.py --check
python -I -B verification/dev62/replay.py
python -I -B verification/dev61/archives/replay.py
python -I -B verification/diagnostics/dev59_benchmark.py --check verification/evidence/DEV59_BENCHMARK.json
python -I -B verification/dev60/performance/campaign.py --check
python -I -B verification/dev60/performance/campaign.py --check \
  --receipt verification/dev62/results/DEV62_REPETITION.json
python -I -B verification/dev62/tools/results.py --check
```

The [replay](../verification/dev62/README.md) selects 109 test functions on a temporary build. Two functions use multiple parameter sets, giving 113 cases. The [archive checker](../verification/dev61/archives/README.md) compares recorded historical identities without the private archives. A link to a separate procedure does not count as a run.

### Seven arithmetic certificates

Use the [certificate profile](../verification/dev61/certificates/README.md), including glibc 2.41 and MPFR 4.2.2. This replay runs independent arithmetic checks and 175 historical test identities, including 52 checks for the specific reason a request is refused.

```bash
cert=$(mktemp -d)
runner=verification/dev61/certificates
python -I -B "$runner/test_replay.py" -v
python -I -B "$runner/replay.py" --edition --out "$cert/observations"
python -I -B "$runner/replay.py" --edition --check "$cert/observations"
```

### Historical population of 8,028

The [aggregate data](../verification/dev62/results/DEV61_CENSUS.json) record two classifications of the same population. Recompute the marginals directly from the published groups.

```bash
python -I -B - <<'PY'
from collections import Counter
import json
from pathlib import Path
groups = json.loads(Path("verification/dev62/results/DEV61_CENSUS.json").read_bytes())["groups"]
for field in ("raw", "evidence"):
    counts = Counter()
    for row in groups:
        counts[row[field]] += row["count"]
    if counts.total() != 8028:
        raise ValueError(f"{field} population changed")
    print(field, dict(sorted(counts.items())))
PY
```

| View | Disposition |
|---|---|
| Local DEV61 source sweep | 7,357 passes, 230 failures, 220 errors, 22 skips, 50 unobserved, 149 requiring separate inputs. This includes 82 passes recovered by serial retries. |
| Reviewed evidence by identity | 7,807 direct or restored results on DEV61, 217 separate DEV61 verifications, four historical-source-only comparisons. |

Each row covers the same identities. Adding the rows would double-count them. In particular, the four comparisons check the precise bytes of prior sources. No single run passed all 8,028 cases. The [engineering procedure](../verification/DEV61_ENGINEERING.md) explains how to execute and join separate sweeps. A public checkout reproduces the aggregate arithmetic and public checks. Recreating the complete ledger requires the original restricted inputs and environments. A missing input, timeout, collection error or skip must stay visible.

## Review mathematical evidence

Use a full clone for both histories. For a shallow clone, run `git fetch --unshallow origin` first. The pinned analytical commit must be available locally. Run the two Python checks before installing Lean.

```bash
git fetch origin main review/analytical-evidence
git cat-file -e '266e63fba4c32ea33d66b65f38299153a802cd54^{commit}'
python -I -B verification/diagnostics/check_batch12_47.py --python
python -I -B verification/diagnostics/test_batch12_47.py
```

For compilation use the [pinned Lean toolchain](../lean-toolchain), [Lake manifest](../lake-manifest.json) and the [mathematics workflow](../.github/workflows/mathematics.yml). The following subset checks the installed compiler and dependencies, builds the main library and elaborates the analytical sources separately. It requires the Elan tools and access to the matching Mathlib dependencies and caches.

```bash
lake exe cache get Mathlib.Data.Nat.Basic
python -I -B verification/diagnostics/check_batch12_47.py --installed
lake build FFBBP
python -I -B verification/diagnostics/analytical50.py "$(mktemp -d)/analytical"
```

The [proof map](specification/proof-map.md) distinguishes theorem statements, axiom reports, review candidates and remaining implementation obligations. Fresh compilation gives a new observation. Historical build receipts keep their original identities.

## Complete verification matrix

Seven workflows run on pull requests targeting `main`. Five also run on pushes to `main`. Use the linked files for exact versions, command lines, dependencies and retained reports. Preserve failures and retries separately.

| Workflow | PR | Push to main | Checks |
|---|---|---|---|
| [DEV62 publication](../.github/workflows/publication.yml) | Yes | Yes | Paper, public inventory, links, reader commands, examples, requirements replay, exhibit data and distribution checks |
| [Mathematics](../.github/workflows/mathematics.yml) | Yes | Yes | Strict library, separate analytical material, historical evidence and mathematical extensions |
| [DEV61 engineering](../.github/workflows/dev61.yml) | Yes | Yes | Source assembly, certificates, 667 consumer cases, journals and both installation paths |
| [Engineering qualification](../.github/workflows/engineering.yml) | Yes | Yes | Finite checks, distribution, optional CPU backends and portability |
| [DEV60 integration](../.github/workflows/dev60.yml) | Yes | Yes | Previous package and cross-platform checks |
| [Research runtime](../.github/workflows/runtime.yml) | Yes | No | Historical inventory, public tests and 18 strict numerical cases across three offline environments |
| [Host observations](../.github/workflows/host.yml) | Yes | No | Dedicated Linux checks and an accounting of the complete public source sweep |

The [native campaigns](../verification/dev61/native/README.md) and private replay procedures require separately authorized originals. Preserve their receipts separately. For packaging, compare the checkout wheel to the wheel rebuilt from the source distribution and verify the [release inventory](../release/README.md). Consult [scientific validation](SCIENTIFIC_VALIDATION.md) before generalizing any result.

[Documentation index](README.md) · [Paper companion](../paper/README.md) · [Research status](../RESEARCH_STATUS.md)
