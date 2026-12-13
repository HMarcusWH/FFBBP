# DEV56 dependency and owner replay

All runs use the [1,690-file candidate map](evidence/DEV56_SOURCE.json).
The [reproducer](diagnostics/dev56_profiles.py) checks the pinned DEV54 source
inventory and permits exactly the recorded N31 test-file difference. It then
requires the entire DEV56 inventory. Both runners use the original isolated
module helper, compare complete collection and JUnit identities, and reconcile
the actual pytest identity digests against the [DEV54 ledger](evidence/DEV54_SWEEP_IDENTITIES.csv).
A module timeout, changed source, collection error or incomplete identity set
invalidates the receipt. The original broad sweep remains unchanged.

## Public dependency profiles

The [two-module report](evidence/dev56_profiles/report.json) includes these
complete runs with warnings treated as errors.

| Module | Environment | Result | Change to outstanding identities |
| --- | --- | --- | --- |
| U06 GP contract | Locked CPython 3.12.16 CPU environment | 23 passed | Two previously blocked GP cases passed against the original NumPy and covariance checks. The other 21 already passed. |
| N17 certificate | CPython 3.13.5, glibc 2.41, MPFR 4.2.2, SkylakeX | 19 passed, 5 setup errors | The ABI preflight now succeeds. All five setup errors identify the original N16 source lock on `ffbbp/common.py`. Four already had that diagnosis. |

The former ABI case moves to the owner category, bringing that group from 34
to 35. It receives no pass. The earlier Git-tree replay remains scoped to its
historical owner. The 62 remaining profile cases in this intermediate report
are assessed separately below.

The public CPU installation correctly refuses the historical U08B campaign.
It has CPython 3.12, Torch 2.15.0+cpu and PyG 2.8.1. Comparison against the U08B
lock found 654 matching PyG files, six changed and one absent. Four xxhash
files matched, with one missing and one extra. Matching the xxhash version
string alone cannot establish the required interpreter-specific binary identity.

## Recovered native inputs

The separate [private replay runner](diagnostics/dev56_native.py) verifies the
pinned dependencies before use. It stages 661 PyG and five xxhash files from the
U08B archive. The R01 integration package supplies the required 182-file U08C
archive with SHA-256 `1e03664f19d637c9a3b08b3aa00d309b0554b6d5d5822cd16e2c82d4634f430e`.
The earlier U08C bundle had a different 22-file archive and was excluded.
The R02 package supplies the exact locked wheel, trained checkpoint and four
development images. Their image protocol is separately pinned. The runner
checks that all staged file hashes are unchanged when each campaign finishes.
Only the [derived receipt](evidence/dev56_profiles/native/report.json) is public.
Raw private logs, JUnit, archives, image data, native package files and weights
stay outside Git. Public checks validate receipt integrity and identity accounting.
Reproducing these measurements requires the original authorized inputs.

| Module | Native pytest profile | With `-W error` | Additional distinct passes in native profile |
| --- | --- | --- | ---: |
| U08B native graph | 19 passed | 19 passed | 14 |
| U08C ByteTrack | 87 passed | 54 passed, 33 failures | 41 |
| R01 intake | 37 passed | 34 passed, 3 failures | 3 |
| R02 detector | 61 passed | 54 passed, 7 setup errors | 9 |
| R03 scene pipeline | 68 passed | 66 passed, 2 setup errors | 2 |
| **Total** | **272 passed** | **227 passed, 36 failures, 9 setup errors** | **69** |

The native profile uses pytest's ordinary warning policy, as in the separate
DEV54 native job. It records 35 warnings. The second campaign applies the
public sweep's warnings-as-errors policy to the same five modules and input
bytes. The THOP dependency's use of deprecated `distutils` version comparisons
stops 35 cases. A duplicate-entry warning stops one deliberate duplicate ZIP
test. An import warning about RF-DETR's optional platform download extension
stops nine setups. The ordinary native runs also report Torch JIT deprecations.
No test body, comparison, tolerance, vendor file or admission lock was modified
to handle these warnings. The stricter campaign remains unsuccessful.

Of the 69 newly observed native passes, 24 pass under both policies. The other
45 pass only under native pytest policy. The entire 69 consists of 52 previously
profile-blocked cases and 17 previously missing-input cases. Including U06
adds two more profile passes. Of the original 65 profile obligations, 54
therefore pass across the respective profiles, one requires its historical
owner, and ten still require a qualified host. The R03 checks exercise repeated
stills. These results grant no real-motion, physical, independent, deployment or
release qualification.

## Reproduction

Run the public evidence controls from the repository root with Python 3.11 or
later. The [tests](diagnostics/test_dev56_profiles.py) include changed-result
and substituted-identity rejection.

```bash
python -I -B verification/diagnostics/dev56_profiles.py --check
python -I -B verification/diagnostics/test_dev56_profiles.py -v
```

For a fresh run use separate [DEV54 native](DEV54_BACKENDS.md) and
[historical arithmetic](DEV54_HISTORICAL_REPLAY.md) environments. Set
`NATIVE` and `HISTORICAL` to their Python executable paths and choose a new
external destination. N17 exits 1 because its five errors are real. Inspect
that exit before combining the receipts. The combination checks each error
identity and exact reason.

```bash
"$NATIVE" -I -B verification/diagnostics/dev56_profiles.py --u06 --out "$DEST/u06"
"$HISTORICAL" -I -B verification/diagnostics/dev56_profiles.py --n17 --out "$DEST/n17"
python -I -B verification/diagnostics/dev56_profiles.py --combine --out "$DEST"
python -I -B verification/diagnostics/dev56_profiles.py --check --out "$DEST"
```

For the private campaigns use a third Linux x86-64 CPython 3.13.5 environment.
The native report records installed versions. Use the CPU builds of Torch
2.10.0 and torchvision 0.25.0, the [strict numerical wheels](../ci18/requirements.txt)
and the remaining versions in the report. PyG and xxhash come from the pinned
archives. Keep all inputs and the unused destination outside the repository.
The script exits 1 when either policy has failures. The saved report includes
both policies and SHA-256 bindings to each module's private raw artifacts.

```bash
"$PRIVATE_PYTHON" -I -B verification/diagnostics/dev56_native.py \
  --u08b "$GRAPH_ARCHIVE" --r01 "$INTEGRATION_ARCHIVE" \
  --r02 "$DETECTOR_ARCHIVE" --out "$PRIVATE_DEST"
```
