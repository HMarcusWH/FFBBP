# Batch 12.47 · Reproducing the two mathematical inventories

12 December 2026

**The final 12.46 replays passed.** The next independent reviewer can now reproduce a specific pair of trees and assess each statement against the corresponding source. This batch adds a verifier, a source-build procedure and an empty review form. It changes no mathematical declaration, admission policy or release authority.

| Input | Commit | Git tree | Regular files |
| --- | --- | --- | ---: |
| [Strict mathematics and documentation](https://github.com/HMarcusWH/FFBBP/tree/5bc31d47b95be6350804ead655ca6bb9ccb3dc5f) | `5bc31d47b95be6350804ead655ca6bb9ccb3dc5f` | `43ff5b145c367bf1daee31d22916c0d23fc905a2` | 281 |
| [Analytical review](https://github.com/HMarcusWH/FFBBP/tree/266e63fba4c32ea33d66b65f38299153a802cd54) | `266e63fba4c32ea33d66b65f38299153a802cd54` | `0bbdf931e989eae8f1b33a5b6dc00a2d4cb75d48` | 275 |

The kit reads the two frozen trees from Git's object database. Its own code and the 12.46 documentary corrections postdate those trees. Record the kit revision separately with `git rev-parse HEAD`. A later branch tip does not change the pins.

## Run the repository checks

Use a full clone. Run `bash verification/diagnostics/verify_mathematics.sh` from its root. The command works offline with both pinned histories available. It checks the replay script syntax, reconstructs the strict Git ZIP, verifies all 19 original RC1 sizes and Git blob identities against the unchanged edition document, generates a review sheet in a temporary directory, runs seven suites and tests the verifier. The temporary directory is removed at exit. Use `--review-sheet` with the Python command below to keep a worksheet.

The hosted workflow retains separate checks of the current examples and Lean library. The pinned-history job uses a full checkout, including the analytical branch, and needs no expiring artifact or repository write permission. The installed-tool check compares the actual Lean and Lake versions, input files and nine dependency revisions with the frozen records. Both primitive diagnostics must match the pinned text. These checks do not promote analytical statements.

## Recheck the retained evidence

From a full clone containing the two histories and the kit, use Git and Python 3.10 or later. A shallow clone or a source download can lack the objects used to verify the PR merge. If necessary, fetch both histories with `git fetch origin main review/analytical-evidence`. Run the following in the repository root.

```bash
python3 -I -B verification/diagnostics/check_batch12_47.py --python
python3 -I -B verification/diagnostics/test_batch12_47.py
```

This checks both trees, the strict PR head and merge tree, lockfiles, action pins, workflow inputs, declaration references, 51 correspondence rows and the original source bytes. The seven arithmetic suites execute in fresh temporary directories. The strict suites have 126, five and three tests. The analytical examples have three, three, two and three. The two sets passed locally. The first command alone reads no hosted compiler output.

The [reproduction inventory](evidence/BATCH12_47_REPRODUCTION.json) gives each artifact ID, SHA-256 digest, byte count, source head, job and retention date. Preserve original ZIP bytes under the names below. Repacking changes a digest. The provider reported a 9 January 2027 expiration for the strict archive and 9 March 2027 for the others. If an original download expires, check the [retained copies](BATCH12_50_RECOVERY.md#hosted-rotation) against the original digests. Report an input as unavailable if no exact copy remains. A new compilation gives separate evidence.

| Contents | File | Result at capture |
| --- | --- | --- |
| [PR #52](https://github.com/HMarcusWH/FFBBP/actions/runs/48409212708) | `ci48409212708.zip` | 210 build jobs, 1,102 strict named reports |
| [Original analytical files](https://github.com/HMarcusWH/FFBBP/actions/runs/48408543848) | `ci48408543848.zip` | 96 project reports and 11 upstream checks |
| [B](https://github.com/HMarcusWH/FFBBP/actions/runs/48408543870) | `ci48408543870.zip` | 20 project reports |
| [C](https://github.com/HMarcusWH/FFBBP/actions/runs/48303592451) | `ci48303592451.zip` | 10 project reports from the unchanged C inputs |
| [D](https://github.com/HMarcusWH/FFBBP/actions/runs/48352097314) | `ci48352097314.zip` | Six project reports from the unchanged D inputs |
| [E](https://github.com/HMarcusWH/FFBBP/actions/runs/48408543760) | `ci48408543760.zip` | 12 project reports after the retained first failure |

For example, set `FFBBP_ARCHIVES` to a directory of original downloads, then run both commands.

```bash
export FFBBP_ARCHIVES=/path/to/downloads
python3 -I -B verification/diagnostics/check_batch12_47.py --archives "$FFBBP_ARCHIVES" --python
python3 -I -B verification/diagnostics/test_batch12_47.py -v
```

All six digests, ZIP integrity checks and lockfiles matched. The ordered strict log had SHA-256 `8fc3f7bf17722ee7963a7338e017b361a31a1f9a045bdae3890b2ad612b6e6d1`. Replaying the pinned source validators against the archived logs matched 1,678 explicit source declarations, 51 modules and 2,435 native constants, including the 28-record delta. Of the native constants, 2,420 have empty axiom lists and 15 have conventional foundations only. All 1,102 named strict reports are empty. All 144 analytical project reports remain review-only. The 11 upstream checks never enter that total.

At batch 12.47, 23 verifier tests passed with the six archives and 22 ran without them. The [current suite](BATCH12_48_LIVE_VERIFICATION.md) runs 33 with the archives and 32 without them. The archive-dependent test exercises the submitted-output parser with historical logs and simulated package answers. The script checks internal consistency against pinned observations. It cannot authenticate the original runner or certify that an outside reviewer performed a build.

## Independent replay

A reviewer controls the host, records the acquisition of the compiler and dependencies, and retains the actual output. Use a fresh Linux environment with Bash 4+, Git, Python 3.10+ and Lean 4.35.0 at commit `eb6cafb7290e8bd5f2937522d8d804f58f02bafc`. Allow access to the locked Git dependencies and sufficient storage for two separate source builds, including Mathlib. Choose a new output directory outside this clone.

```bash
set -euo pipefail
out="$(mktemp -d)"
bash verification/diagnostics/replay_batch12_47.sh "$out/build" 2>&1 | tee "$out/session.log"
python3 -I -B verification/diagnostics/check_batch12_47.py \
    --compare-native "$out/build" --review-sheet "$out/statements.json"
```

The strict replay builds the diagnostic import `Mathlib.Data.Nat.Basic` separately. It checks the signed-integer and fixed-event probes and the equality of the expected and observed extension. The comparator rejects altered sources, extra modules in the checked directories, dirty package worktrees, a mismatched Lean or Lake identity, failed build endings and unexpected analytical diagnostics. The two analytical probes that also print types are compared by their full log digests. Both copies of each package must match the lockfile. The comparison assumes trusted local Git and compiler installations.

The [build script](diagnostics/replay_batch12_47.sh) materializes both trees, requests cache-disabled Lake builds, compiles the strict root and diagnostics, and elaborates the 16 original analytical files and all four additions separately. The [verifier](diagnostics/check_batch12_47.py) compares submitted files and package revisions, reruns the original validators outside the submitted build, and reports what it observed. It does not infer a fresh compilation from logs alone. The field `fresh_native_run` therefore remains false for a comparison. The original 12.47 local run stopped before compilation because Lean and Lake were unavailable. The [12.52 hosted workflow](https://github.com/HMarcusWH/FFBBP/actions/runs/49026457745) subsequently compiled both scopes in separate jobs. A fresh Lean compilation on a reviewer-controlled host remains open.

Keep a record of machine administration, OS, compiler and Lake identities, environment flags, all package revisions, cache use, commands, exit codes, stdout, stderr and output digests. Preserve any discrepancy before rerunning. The 12.47 worksheet from `--review-sheet PATH` is for reference. For submission, use the [current review form](BATCH12_50_REVIEW.md#complete-the-51-statement-review) with the same build directory. It records the environment and binds the evidence files. For each of the 51 rows, verify hypotheses, quantifiers, conclusions and exclusions against the actual declarations. Enter an explicit disposition and rationale in the blank fields. In particular, keep the fixed finite word construction separate from a full stochastic process, and distinguish fixed-law convergence from uniform rates. Match conventional axiom use to the permitted review scope. Reviewers supply their own identities and sign-off.

## Source and distribution review

The nine Lake revisions match the [earlier observation](evidence/BATCH12_36_DEPENDENCY_REVISIONS.json). At the exact pins, all nine GitHub root LICENSE blobs matched [the earlier inventory](BATCH12_9_DEPENDENCY_LICENSE_INVENTORY.md). The root texts identify eight Apache-2.0 entries and one MIT entry. The recorded Lean and Elan installer source references have Apache-2.0 root texts. The recorded [checkout](https://github.com/actions/checkout/blob/df4cb1c069e1874edd31b4311f1884172cec0e10/LICENSE) and [upload-artifact](https://github.com/actions/upload-artifact/blob/cf430e030ddbb5b0abf93d22962f4752f3646cd9/LICENSE) pins have MIT root texts. These observations concern upstream source files at the recorded revisions. The [current workflow](../.github/workflows/mathematics.yml) also uses `actions/cache`, which falls outside the 12.47 inventory. Downloaded tools, hosted environments, generated assets and bundled dependencies require their own inventories if included. The two earlier nested tarball checks remain [separate historical observations](evidence/BATCH12_38_NESTED_PACKAGE_IDENTITIES.json).

A payload check is available for an unprefixed local Git ZIP of the pinned strict source. It rejects missing, additional, substituted and symlink file members. It reads no approval from a matching package. A local Git archive matched all 281 source payloads. The check compares file names and bytes. It does not interpret embedded notices, archive metadata, permission changes or rights.

```bash
out="$(mktemp -d)"
git -c core.autocrlf=false archive --format=zip -o "$out/strict.zip" 5bc31d47b95be6350804ead655ca6bb9ccb3dc5f
python3 -I -B verification/diagnostics/check_batch12_47.py --source-zip "$out/strict.zip"
```

| Proposed contents | Remaining decision or evidence |
| --- | --- |
| Pinned strict sources | Review the actual text and authorship. The owner selects the project license and edition. |
| Analytical sources | Seek separate statement review and an explicit scope decision before any change in status. |
| Vendored packages, tools or binaries | Inventory the exact payloads. Review carried notices, nested assets, source changes and the provenance of each tool and cache. |
| New publication | Retain the frozen RC1 identity and checks. Obtain a distinct authorization after independent replay and review. |

The historical research list contains 87 rounds. G64–G80 retain secondary source status, G81 remains a proposal and the original G82 source remains unlocated. These facts limit the statements that can be assessed. The owner has granted no new release authority through this verification record.
