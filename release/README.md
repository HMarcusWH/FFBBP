# Research distributions

Use the [corrected candidate and build instructions](current/README.md) for the revised article and user manual. The procedure below is retained for the original preprint.

## Original candidate

**DEV62-rc.1** names the review bundle. Its runtime is the unchanged `ffbbp-runtime 2.0.0.post2.dev61+build20261215` from [the DEV61 merge](https://github.com/HMarcusWH/FFBBP/commit/b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433). The [draft notes](RELEASE_NOTES.md) explain the intended use. The [scope matrix](CAPABILITY_MATRIX.json) lists exclusions. All independent decisions remain open.

## Check the records offline

Use CPython 3.12 from the repository root. The release checker uses only the standard library. The first check verifies the public registers, benchmark tables and dependency evidence.

```bash
python -I -B release/verify_release.py --check
python -I -B release/test_release.py -v
```

This checks the selected metadata and validates the package, notice and worker inventories. A successful metadata check alone cannot establish that a specific wheel or archive reproduces.

The root installation includes [post-paper corrections](../verification/maintenance/README.md). The candidate procedure below builds the earlier edition. Its recorded distribution hashes apply only to that edition.

## Build the local candidate

Start from a full, clean Git checkout on Linux x86-64 with CPython 3.12.16 and the MPFR 6 shared library. Keep the work and output directories outside the checkout. The acquisition steps below require network access. The DEV61 builder installs the resulting runtime closure offline in a second environment and records the result.

```bash
set -eu
umask 022
work=$(mktemp -d)
python -m venv "$work/builder"
source "$work/builder/bin/activate"
python -m pip install --only-binary=:all: -r runtime/requirements-replay.txt \
  -r runtime/requirements-build.txt -r runtime/requirements-extended.txt
python -m pip check
export OPENBLAS_CORETYPE=Haswell OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export NPY_DISABLE_CPU_FEATURES=AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX512_SPR
export PYTHONDONTWRITEBYTECODE=1
python -I -B - "$work/schemas" <<'PY'
from hashlib import sha256
from pathlib import Path
import json
import sys
from urllib.request import urlopen
target = Path(sys.argv[1])
target.mkdir()
record = json.loads(Path("release/evidence/schema-validation.json").read_bytes())
base = "https://raw.githubusercontent.com/CycloneDX/specification/" + record["schema_commit"] + "/schema/"
for name, expected in record["schema_sha256"].items():
    with urlopen(base + name, timeout=30) as response:
        data = response.read()
    if sha256(data).hexdigest() != expected:
        raise ValueError(name)
    (target / name).write_bytes(data)
PY
python -I -B verification/dev61/edition.py --check
python -I -B verification/dev61/distribution.py --schema-dir "$work/schemas" \
  --out "$work/dist" --verify-extra --cold
```

Alternatively use the complete `distribution/` directory from the matching [DEV61 engineering workflow](../.github/workflows/dev61.yml) as `$work/dist`. The original [reference job](https://github.com/HMarcusWH/FFBBP/actions/runs/49468561512/job/152282923354) generated the baseline evidence. GitHub artifacts can expire.

```bash
python -I -B release/build_release.py --distribution "$work/dist" --out "$work/candidate"
bundle="$work/candidate/FFBBP_DEV62_RESEARCH_CANDIDATE.zip"
(cd "$work/candidate" && sha256sum -c SHA256SUMS)
python -I -B release/verify_release.py --distribution "$work/dist" --bundle "$bundle"
python -m zipfile -e "$bundle" "$work/review"
python -I -B release/verify_release.py --distribution "$work/dist" --extracted "$work/review"
```

Run the verifier from a trusted checkout at the same revision using the original distribution evidence. The checker reconstructs the complete expected file selection, checks every outer ZIP byte and compares extracted files with the checkout and build records. A locally edited manifest cannot authorize its own changes. Preserve the same checkout state during these steps. The scope record distinguishes clean commits from local snapshots. A dirty snapshot is suitable for development checks only.

Packaging uses sorted members, fixed timestamps, stored bytes and private file modes. Repeating assembly against the **same records and checkout** must reproduce the ZIP. A fresh test execution produces new timing and receipt hashes, even when the runtime binaries reproduce exactly. Keep the original build directory for verification. The companion checksum covers the entire ZIP. Inside, `RELEASE_MANIFEST_SHA256.json` covers every other member.

## Review evidence and limits

| Record | What it establishes |
|---|---|
| [Identity](RELEASE_ID.json) | Reviewed and merged revisions, pinned runtime artifacts and original evidence digests |
| [CycloneDX 1.5 SBOM](RELEASE_SBOM.json) | 42 components in the baseline verification environment. The [schema receipt](evidence/schema-validation.json) binds the original validator inputs. |
| [Runtime wheel lock](evidence/runtime-only-hashed.txt) | The exact 28-package Linux runtime closure, separate from verification and optional worker dependencies |
| [Registry comparison](evidence/upstream.json) | Comparison of downloaded wheels against PyPI metadata and installed-file hashes. It supplies no independent attestation of publisher identity. |
| [Binary inventory](evidence/BINARY_DEPENDENCY_SCAN_RECEIPTS/installed-files.json) | 184 installed files selected by filename suffix in 11 packages, compared with upstream wheel members. Security review remains open. |
| [Notice inventory](evidence/notices.json) and [review](../THIRD_PARTY_NOTICES.md) | 114 notice candidate digests and recorded expressions. Rights and attribution review remains open. |
| [Rights matrix](LICENSE_AND_REDISTRIBUTION_MATRIX.json) | Separate decisions for code, mathematics, paper, inputs, workers and third-party material |

To repeat the registry comparison, download the selected public wheels in memory without installing them. A missing, changed or yanked file requires review.

```bash
python -I -B release/check_upstream.py > "$work/upstream.json"
cmp release/evidence/upstream.json "$work/upstream.json"
```

The generated `RUNTIME_WHEEL_AND_WORKER_MANIFEST.json` distinguishes the runtime, build and verification sets from the 40-package optional CPU and 43-package native research environments. The `ARCHIVE_CONTENTS_COMPLIANCE_RECEIPT.json` records the 419 wheel members, 425 source files and 47 embedded B16 members checked. The claim and scope records identify the exact public registers and preserve the 74 open decisions. The archive includes the census, both paired trial series, the DEV62 repetition and the summary metrics. Resolve links in the copied records from the original checkout.

## Publication boundary

The tools create local review files only. A successful run leaves `release_authorized`, `redistribution_approved` and `independent_acceptance` false. The author still needs to choose project licensing terms. B061 and B067 require rights, binary, installation and documentation review. B068 and F001–F006 require the corresponding independent closure evidence. The paper, private evidence, external data, third-party wheels and model weights stay separate. No full-release kit or automatic upload is produced.
