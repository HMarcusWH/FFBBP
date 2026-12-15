# DEV60 research distribution

The wheel is an opt-in research build of `ffbbp-runtime` version
`2.0.0.post2.dev60+build20261215.2`. Existing imports and command entry points
remain available. The [source lock](source.json) binds the 1,693-file DEV59
inventory, three additions and four dependency locks. Staging changes only
the version strings in `pyproject.toml` and `ffbbp/__init__.py` in the
temporary copy. The old runtime directory remains the source of the historical
regression and qualification receipts. Its ordinary packaging command still
builds the prior version.

The [original DEV60 receipts](history/4aa055c/evidence/candidate.json) and
[original lock](history/4aa055c/source.json) apply to commit `4aa055c` only.
Build `.2` adds [numerical refusal checks](../../DEV60_INTEGRATION.md#checkpoint-accuracy)
for censored counts and joint underflow. Use its own wheel and receipts together.

## Reproduced on Linux x86-64

The [local receipt](evidence/candidate.json) records the following results on
CPython 3.12.16 with the pinned setuptools, packaging, pip and wheel versions.

| Output | Size by membership | SHA-256 |
| --- | ---: | --- |
| Staged source map | 1,696 files | `c98507bd055b846709aca68373a81d8bd6e9790e52b8b71062fc72bc79774963` |
| Wheel | 416 members | `7f6e53043b0dcdaa9174928a7baf652a8d8f01381dd57b836f2d1e10ad51e7e2` |
| Source distribution | 422 files | `65206399a6d9ff6e0d70db9d706df00eebacc1d73132a94ee45b8c2d9400e79e` |

Two builds varied source modes and timestamps. Both archives reproduced
byte for byte. Extracting the source distribution and rebuilding both archives
also gave identical bytes. The [archive review](evidence/archive-review.json)
accounts for 411 declared payload files, five wheel metadata files, generated
source metadata and 47 members inside the inherited B16 fixture archive.
It checks the exact backend rewrite of `setup.cfg` and each source payload
against the staged tree.

The [installed probe](evidence/installed.json) used a fresh virtual environment
with all 28 active runtime dependencies staged from the host's pinned distribution
records. It installed the exact wheel offline with pip, ran `pip check`, exercised
both console commands, three demo families, six journal states, five adapter
contracts and revision replay. The [installed witnesses](evidence/installed-witnesses.json)
include the N29/N30 synthetic HGCO checkpoint round trip, a two-state example
with omitted mass and joint TV equal to 1/3, and the affine polynomial moment
7/12. Each new imported module was identified inside the installed environment
by its path and SHA-256.

## Reproduction procedure

Use a fresh checkout, Linux x86-64 and CPython 3.12.16. Pick a new external
output directory. Obtain the three files named in the
[schema receipt](evidence/schema-validation.json) from the
[pinned CycloneDX schema directory](https://github.com/CycloneDX/specification/tree/c320fc0f0b46873864927d9d5684eea7ba439728/schema).
The checker verifies their hashes before local reference resolution.

```bash
set -eu
work=$(mktemp -d)
python -m venv "$work/builder"
python="$work/builder/bin/python"
"$python" -m pip install --only-binary=:all: -r runtime/requirements-replay.txt \
  -r runtime/requirements-build.txt -r runtime/requirements-extended.txt
"$python" -m pip check
export OPENBLAS_CORETYPE=Haswell
export NPY_DISABLE_CPU_FEATURES=AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX512_SPR
v=verification/dev60/distribution
"$python" -I -B "$v/test_candidate.py" -v
"$python" -I -B "$v/candidate.py" --out "$work/result" \
  --schema-dir "${SCHEMA_DIR:?set SCHEMA_DIR to the local schema directory}" \
  --verify-extra --fetch-wheels
sha256sum "$work"/result/0/*
cmp "$v/evidence/archive-review.json" "$work/result/archive-review.json"
```

With `--fetch-wheels`, pip first obtains only binary wheels for the resolved
runtime closure. The checker records filenames and digests, rejects missing,
duplicate and extraneous package identities, then installs with
`--no-index --require-hashes` in a second fresh virtual environment.
The first acquisition establishes local hashes. An independent reviewer should
authenticate the artifacts separately and compare the resulting
`runtime-only-hashed.txt` before using that file to repeat an offline install.
The temporary dependency wheels are discarded. The local receipt above covers
the staged dependency route only. Require a separate `cold.json` and matching
installed witnesses to credit the downloaded-wheel route.

To reproduce the smaller local profile, omit both switches. With dependencies
and schemas already present this mode needs no package acquisition. The
`--print-source` option prints a proposed lock for a future review. Evaluation
uses the checked-in lock and refuses source drift. The binary packages, complete
source map, dependency file list and build logs accompany the external evidence
bundle. The public receipt lists the digests of these external records.

## Dependency and rights review

| Profile | Scope and evidence |
| --- | --- |
| Runtime and build | 28 active runtime distributions plus four build tools. The [CycloneDX 1.5 SBOM](evidence/sbom.cdx.json) passed validation and has 32 dependency components and 41 edges. |
| Replay, build and optional `verify` | 42 pinned distributions when selected with `--verify-extra`. This requires the extended test clients. Each run produces a separate SBOM for its selected installation. |
| Native CPU GP and graph | 40 hash-pinned entries including a Linux x86-64 CPython 3.12 Torch wheel. The `iniconfig` and `pluggy` pins differ from the replay pins. Use a separate environment. |
| Other optional workers | Camera, tracking, evaluation and model adapters require their own source, binary and data-role receipts. GPU, remote and privacy workers are outside these package results. |

The [profile inventory](evidence/profiles.json) lists all 20 third-party
top-level import names observed by static analysis, including conditional
branches. Dynamically loaded providers require separate review. The
[notice inventory](evidence/notices.json) hashes 102 candidate license and
notice files across the selected 32 distributions and preserves declared
metadata. An installed file inventory cannot authenticate download origin.
No project-wide license decision, vendor authorization, security review,
independent installation or scientific acceptance follows from this report.
B001, B003, B061, B067 and F003 retain their original exit conditions.
