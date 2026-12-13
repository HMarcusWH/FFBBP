# DEV57 native compatibility and host prerequisites

## Separate compatibility profile

The [DEV57 reproducer](diagnostics/dev57_native.py) constructs
`FFBBP_DEV57_NATIVE_COMPAT_V1` in a new private directory. The repository's
historical vendor archives and admission locks remain unchanged. The copied
owner has two separately identified lock files and two narrowly changed vendor
source files; every other copied runtime path must retain its current hash.
The derived locks record the profile name, original lock digest and
`default_runtime_admission: false`.

| Original strict-warning obstruction | DEV57 change | Retained control |
| --- | --- | --- |
| THOP compares Torch versions with deprecated `distutils.version.LooseVersion` | The copied THOP module uses `packaging.version.Version` for the same two comparisons. Packaging remains pinned at 26.4 and Torch at 2.10.0+cpu. | Both version branches, native tracker results, independent overlap/assignment tests and complete vendor membership checks are exercised. The original lock refuses the changed THOP file. |
| RF-DETR warns at import when its optional platform extension is absent | The copied platform initializer leaves the optional dependency absent and diagnoses requests through the existing access-time failures. It does not emit that import-time warning for offline core inference. | All five unavailable platform model exports still raise the original `ImportError`, and the platform download registry stays empty. The original detector lock refuses the changed initializer. |
| The duplicate-ZIP regression aborts while deliberately creating its fixture | The current project test asserts the exact expected `UserWarning` around that one duplicate member write. | The original staging function must then reject the duplicate archive. No global warning policy or staging assertion is relaxed. |

The two vendor changes are private derived inputs, not replacements of the
frozen archives. Their exact before/after hashes and the deterministically
rebuilt tracker archive are bound by the reproducer. It refuses missing,
duplicate or altered patch inputs. The staged graph sources, compiled LAP and
overlap extensions, ByteTrack implementation, detector inference code and
trained checkpoint retain their original bytes.

## Measured results

The [public derived receipt](evidence/DEV57_NATIVE.json) records the current
source inventory, separate derived-owner inventory, exact collected identity
sets, original fixture hashes, patch lineage and private raw-artifact hashes.
Both campaigns use CPython 3.13.5 on Linux x86-64 with the same installed
distribution versions as the preserved DEV56 native campaign.

| Complete module | Original dependencies, ordinary warning policy | Derived profile, warnings as errors |
| --- | ---: | ---: |
| U08B native graph | 19 passed | 19 passed |
| U08C ByteTrack | 87 passed | 87 passed |
| R01 intake | 37 passed | 37 passed |
| R02 detector core | 61 passed | 61 passed |
| R03 scene pipeline | 68 passed | 68 passed |
| **Total** | **272 passed** | **272 passed** |

The derived profile passes the identities of all 45 DEV56 strict-warning
nonpasses. These observations belong to the derived profile. The historical
DEV56 strict campaign remains 227 passes, 36 failures and nine setup errors;
its receipt is not edited or relabelled.
Those 45 identities already had ordinary-policy passes in DEV56, so this
compatibility result does not add 45 new identities to the historical census.

A separate paired numerical probe compares nine synthetic tracker sequences
with zero, one or two tracks over one, three or five frames, including empty
frames and low-confidence detections. Complete output rows and frame traces
must have identical hashes. Four retained development images (`chelsea.png`,
`coffee.png`, `astronaut.png` and `camera.png`) are passed through the original
checkpoint in each profile. Loaded model state,
preprocessing arrays, raw logits, raw box arrays and final detection records
must all match exactly, with no numerical tolerance introduced by this probe.
The paired probes recorded 27 emitted tracker rows and six detections across
the four images (one, three, one and one in the stated image order).
The existing module assertions retain their original reference tolerances.

Three additional positive refusal controls require the historical tracker
file lock, historical tracker archive lock and historical detector file lock
to reject their corresponding derived inputs. The optional-platform checks
run without any network operation or installed platform extension.

All source and fixture inventories are checked after the campaigns. Raw logs,
vendor sources, image bytes, checkpoint weights and derived archives remain
outside Git. Public CI checks the receipt and its exact identity and scope
constraints; it does not rerun private inference merely by checking that file.

## Host obligations remain open

The same receipt lists all **11** outstanding historical host identities. A
read-only prerequisite inventory found an unprivileged process and no mounted
cgroup-v2 root at `/sys/fs/cgroup`. The ten public kernel tests require a
privileged Linux test environment, and the remaining R92 identity belongs to
the separately restored historical context. No privileged test, namespace
configuration, user change or host policy change was attempted.

This inventory contributes **zero host-test passes**. Its flags remain
`kernel_tests_executed: false` and `host_qualified: false`. A separately
delegated Linux qualification host and the required original context are
still needed to discharge those obligations. Native compatibility results do
not establish kernel isolation, independently administered custody, physical
or real-motion validation, default runtime admission or release authorization.

## Reproduction

Use the CPython 3.13.5 native environment and the same three authorized input
archives described in [DEV56 profiles](DEV56_PROFILES.md). Choose a new private
destination outside the repository. The command stages original inputs,
runs the baseline, derives the copied profile, runs its strict campaign,
compares the numerical transcripts and checks the refusal controls.

```bash
"$NATIVE_PYTHON" -I -B verification/diagnostics/dev57_native.py \
  --u08b "$GRAPH_ARCHIVE" --r01 "$INTEGRATION_ARCHIVE" \
  --r02 "$DETECTOR_ARCHIVE" --out "$PRIVATE_DEST"
```

The private destination contains the recorded current and derived source maps,
both source-bound campaign artifacts, numerical transcripts and `report.json`.
The committed public receipt contains hashes and outcomes only. Existing
historical recipes continue to use their unchanged locks.

The public evidence checks need no native dependencies or private input bytes:

```bash
python -I -B verification/diagnostics/dev57_native.py --check
python -I -B verification/diagnostics/test_dev57_native.py -v
```

This change provides a reproducible compatibility profile for review. Adoption
as a default runtime profile is separate from this scoped result. Independent
acceptance and full release authorization remain false.
