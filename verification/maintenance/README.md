# Build and verify the corrected runtime

The repository root installs `ffbbp-runtime 2.0.0.post2.dev61+build20261215.2`. Its local version suffix identifies the corrections in the [mathematical audit](../../docs/audit/README.md) and [Encabulator replay](../encabulator/README.md). The [preprint](../../paper/README.md) and [candidate manifest](../../release/RELEASE_ID.json) describe the earlier build. Both remain reproducible. This change creates no tag or release.

## Use the corrections

Start with the dependencies and environment in the [installation guide](../../docs/INSTALL.md). Run from the repository root with Git available and CPython 3.12.16. Use a fresh environment when switching builds.

```bash
set -eu
umask 022
python -I -B verification/maintenance/ffbbp_maintenance.py --check
python -m pip install --no-build-isolation --no-deps .
python -m pip check
python -I -B -m pytest -p no:cacheprovider -q verification/maintenance/tests
python -I -B verification/maintenance/check_existing.py
python -I -B verification/dev62/replay.py --maintenance
```

The [new controls](tests) exercise individual numerical and report failures. The [existing suite](check_existing.py) checks 555 cases against an installed package. The last command checks a different set of 109 named functions, expanded to 113 cases in a fresh source stage. These selections can overlap. They do not measure total code coverage.

For the complete 8,028-identity mapping, environment requirements and external prerequisites, see the [maintained historical checks](../maintained/README.md).

## Inspect exactly what runs

```bash
work=$(mktemp -d)
python -I -B verification/dev61/edition.py --stage "$work/base"
python -I -B verification/maintenance/ffbbp_maintenance.py --stage "$work/current"
diff -ru "$work/base" "$work/current" > "$work/changes.diff" || test "$?" -eq 1
```

The [builder](ffbbp_maintenance.py) verifies the DEV61 stage, applies the [patches](patches) in filename order with Git, first in the parent directory and then in its [encabulator subdirectory](patches/encabulator), updates the local version, then checks the exact file set and digests against [source.json](source.json). The first argument to each patch is a staged path. Earlier transformations have already run when these patches apply. The manifest records the original and corrected hashes for every changed member, including version stamps and dependent model identifiers. The source count remains 1,699.

Use `--print-lock` only when maintaining the source manifest. Compare the proposed lock with the previous one and inspect every affected model identity before accepting new bytes.

## Reproduce the previous corrected package

For the revised article’s stored census and paired studies, use [the previous checkout](https://github.com/HMarcusWH/FFBBP/tree/c36c5878ac6a324687e8a23354fea3ba6687d775) with its own root build. Compare its source manifest with [dev62-rc2.json](dev62-rc2.json). A new installation requires a fresh replay.

## Reproduce the original paper baseline

With the same dependencies in a second clean environment, run the following commands at the repository root.

```bash
python -I -B verification/dev61/edition.py --check
python -m pip install --no-build-isolation --no-deps ./verification/dev61
python -I -B verification/dev62/replay.py
```

This reproduces `2.0.0.post2.dev61+build20261215`. Its source digest begins `09a66bb4`. Its wheel and source archive hashes are recorded in the [candidate manifest](../../release/RELEASE_ID.json). The [dedicated historical build entry](../dev61/pyproject.toml) replaces the old root entry in the preparation record. To check a receipt that includes the old preparation record itself, use [the original checkout](https://github.com/HMarcusWH/FFBBP/tree/e76c58ffe27062f5a0804659936bbda11c21c043). For a new local candidate, regenerate the distribution receipt with the current wrapper.

## Moving experiments between builds

- Replay the original observations from the start in a new output directory. In particular, a legacy point-target checkpoint can have lost the small complement of an existence probability. No conversion recovers information already rounded away.
- Keep generated data with the generator version and case digest. A seed alone no longer identifies the same Gaussian draw. Compare solvers on identical saved cases. Regenerate a matched-model calibration cohort with the corrected generator.
- Keep journals, reference hashes, policy files and certificates from each build together. The clock, reporting and calibration routes bind the reviewed source. An old identifier can legitimately fail a check on the new implementation.
- Record refusals separately from zero evidence, empty active observations, and unavailable sensors. A numerical refusal means this implementation could not resolve the requested quantity in its admitted range.
