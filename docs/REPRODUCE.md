# Reproduce an FFBBP result

Choose the comparison before running it. Installing a wheel tests delivery. Reconstructing a finite posterior checks an algorithm on a specified law. Recomputing a benchmark table checks the reduction of recorded results. A fresh timing run is another experiment.

## Reference environment

Use the [root installation](INSTALL.md) and a full Git checkout for historical review. Start each command block at the repository root. Keep output directories outside Git and use fresh destinations. The following settings reproduce the [DEV61 numerical profile](../.github/workflows/dev61.yml) on Linux x86-64 with CPython 3.12.16 and a Haswell-compatible CPU. Record differing hardware and library settings as a separate profile.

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
python -I -B verification/dev61/edition.py --check | tee "$out/source.json"
```

Record any local edits before relying on the commit identifier. The [source manifest](../verification/dev61/source.json) binds the 1,699 staged source files. The reviewed source digest is `09a66bb40e3a20af664df2dba83f8af742554df2b7585a0153879539804a78c8`. A package build under a different mask can preserve member contents while changing archive metadata and permission-sensitive fixtures.

## Installed behavior

Keep `FFBBP_DEV61_SOURCE` unset for the first two runtime test modules. The bounds runner requires an explicit path, so select the active installation for that command only.

```bash
unset FFBBP_DEV61_SOURCE
python -I -B docs/examples/verify.py -v
python -I -B verification/dev61/tests/test_tails.py -v
python -I -B verification/dev61/tests/test_posterior.py -v
site=$(python -I -B -c "import sysconfig; print(sysconfig.get_path('purelib'))")
FFBBP_DEV61_SOURCE="$site" python -I -B verification/dev61/tests/test_bounds.py -v
```

Expect six documentation exercises and separately 12 count checks, eight posterior checks and eight bounds checks. The [CLI example](QUICKSTART.md) requires exact file agreement within a run environment. For different numerical profiles compare the same states, origin labels, support, claims and status first. Record the numeric tolerances and their justification before comparing probabilities. Keep both records when their digests differ.

## Review evidence and limits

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

The [register](../verification/dev62/README.md) binds the 74 decisions and their examples. The replay selects 109 test functions on a temporary stage, including two parameterized functions, for a total of 113 cases. A reference to a separate procedure earns no execution credit. The [archive checker](../verification/dev61/archives/README.md) compares recorded historical identities without the private archives. The benchmark checks reconstruct recorded quantities. Follow the [DEV60 measurement instructions](../verification/dev60/performance/README.md) for a new paired run with its own raw outputs, hardware description and pilot. The [results index](../verification/dev62/results/README.md) links the publication numbers to their sources.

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

The two rows cannot be added. In particular, the four comparisons check the precise bytes of prior sources. A single run with 8,028 passing cases would misrepresent this evidence. The [engineering procedure](../verification/DEV61_ENGINEERING.md) explains how to execute and join separate sweeps. A public checkout reproduces the aggregate arithmetic and public checks. Recreating the complete ledger requires the original restricted inputs and environments. A missing input, timeout, collection error or skip must stay visible.

## Review mathematical evidence

Use a full clone for both histories. If your clone is shallow, unshallow it first. The pinned analytical commit must be available locally. Run the two Python checks before installing Lean.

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

Use the workflow files for software versions, exact commands, job dependencies and retained reports. Preserve failed attempts separately from retries.

| Workflow | Scope |
|---|---|
| [Research runtime](../.github/workflows/runtime.yml) | Historical inventory, public tests and 18 strict numerical identities split across three offline guest groups |
| [Host observations](../.github/workflows/host.yml) | Dedicated Linux checks and full public source sweep on pull requests |
| [Engineering qualification](../.github/workflows/engineering.yml) | Finite checks, distribution, optional CPU backends and portability |
| [DEV60 integration](../.github/workflows/dev60.yml) | Previous package and cross-platform checks |
| [DEV61 engineering](../.github/workflows/dev61.yml) | Current source assembly, certificates, 667 consumer cases, journals, installed and cold checks |
| [Mathematics](../.github/workflows/mathematics.yml) | Strict library, separate analytical material, historical evidence and mathematical extensions |

The [native campaigns](../verification/dev61/native/README.md) and private replay procedures require separately authorized originals. Preserve their receipts separately. For packaging, compare the checkout wheel to the wheel rebuilt from the source distribution and verify the [release inventory](../release/README.md). Consult [scientific validation](SCIENTIFIC_VALIDATION.md) before generalizing any result.
