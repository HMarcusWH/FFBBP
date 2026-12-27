# DEV62-rc.3 research candidate

[User manual](../../USER_MANUAL.md) · [Revised article](../../paper/current/FFBBP.pdf) · [Reproduce the figures](../../paper/current/README.md) · [Edition record](edition.json) · [Changes](../../CHANGELOG.md)

This candidate pairs the revised preprint with `ffbbp-runtime 2.0.0.post2.dev61+build20261215.2`. The [Encabulator audit](../../verification/encabulator/README.md) extends the corrections in [PR 68](https://github.com/HMarcusWH/FFBBP/pull/68). The paper’s archived census and paired studies retain their [original source](../../verification/maintenance/dev62-rc2.json) at [the preceding revision](https://github.com/HMarcusWH/FFBBP/tree/c36c5878ac6a324687e8a23354fea3ba6687d775). The manual uses the current installation. Retain the full local version suffix when recording a result. The [first candidate](../README.md#original-candidate) reproduces the earlier preprint using different package bytes.

## What changed for users

- The [manual](../../USER_MANUAL.md) starts with two cameras, revises a report, checks replay and shows how to select a model for your own data. Its command table covers all 49 installed commands.
- The [article](../../paper/current/README.md) connects identifiability to measurement design, conditioning and history selection. Six synthetic studies include both successful bounds and refusals. The clock example gives a case where increasing the retained width makes a particular estimate worse.
- When migrating older observations, preserve the original journal and replay from the original inputs into a fresh output directory and database. Read the [maintenance notes](../../verification/maintenance/README.md) before comparing old results.

## Rebuild the owner review copy

Use the [manual installation](../../USER_MANUAL.md#installation) on Linux x86-64 with CPython 3.12.16 and the pinned build environment. From a clean committed checkout run

```bash
set -eu
umask 022
python -I -B docs/manual/check_commands.py
python -I -B docs/manual/guide_walkthrough.py
python -I -B paper/current/reproduce.py
dest=$(mktemp -d)
python -I -B release/current/build.py --out "$dest"
(
  cd "$dest"
  unzip -q FFBBP_DEV62_rc3_Research_Candidate.zip
  sha256sum -c SHA256SUMS
)
```

The builder verifies the source lock, the PDF and the two distribution digests in [edition.json](edition.json). It rebuilds the wheel from the source distribution with the package index disabled and compares every byte. It then verifies every archive entry against the selected inputs. The archive identifies the exact checkout in `START_HERE.md`. Its digest changes with the Git revision.

The archive contains both Python distributions, the paper, its source, scripts, reference tables, manual, selected guides and notices. Use the complete checkout for execution and the full set of links. Dependency wheels, the historical archive and external datasets are outside this selection.

## Status and rights

The owner retains existing rights. This candidate adds no project-wide license and grants no redistribution approval. See [publication scope](../../governance/PUBLICATION_SCOPE.md) and [third-party notices](../../THIRD_PARTY_NOTICES.md). There is no public release date, operational authority or independent acceptance. The [historical test profiles](../../paper/current/README.md#what-was-checked-in-software) and [74 open qualification decisions](../../verification/dev62/REQUIREMENTS.md) remain visible. A passing build verifies the identified artifacts and exercises only.
