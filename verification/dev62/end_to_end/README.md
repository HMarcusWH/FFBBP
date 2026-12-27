# Offline end-to-end verification

Use the [two-run instructions](../../../docs/REPRODUCE.md#offline-end-to-end-verification) from a full, clean Git checkout. Each run builds the current research candidate, installs its wheel, and exercises synthetic workloads from outside the checkout. The [summary](receipts/summary.json) identifies the measured revision, source and distributions.

## Before running

Use Bash, Git and CPython 3.12.16 on Linux x86-64 with a Haswell-compatible CPU. The invoking Python must already have the exact distributions in [replay](../../../runtime/requirements-replay.txt), [build](../../../runtime/requirements-build.txt) and [extended](../../../runtime/requirements-extended.txt). The [installation guide](../../../docs/INSTALL.md) covers acquiring the prerequisites. No package download occurs during a run. Provide space for two fresh environments and permission to bind a temporary port on `127.0.0.1`.

[run.py](run.py) verifies local dependency files against their installed wheel records, copies the pinned packages into an empty environment and runs `pip check` before and after the install. It excludes external script launchers and bytecode. The records check local consistency. They do not authenticate the supplier. The driver sets single-threaded BLAS and records its CPU feature settings. It checks the source manifest, the source distribution rebuild, the archive checksums and all 388 installed Python files against the staged package.

Use a new output directory for each run. Each contains `logs`, `records`, the isolated environment and the data needed for diagnosis. If a stage fails, inspect the named log before starting a fresh run. The working directories include synthetic test material and databases. Keep them local. Only the files emitted by [compare.py](compare.py) belong in the public receipt directory.

## What the tests check

| Exercise | Check |
|---|---|
| [Command cases](exercise.py) and [verification](verify.py) | Every command in the manual has a successful invocation. Both short calibration fixtures also reject the out-of-range defaults with exit code 2 and no output. The [documented example](../../../docs/examples/calibration.py) must reproduce the successful reports and scores. |
| [Independent calculation](independent.py) | A 60-digit decimal forward calculation for the 26-state demo compares seven summaries with algorithms A and B. It covers the original, observed-empty, inactive and repeated-mark cases. Maximum absolute error must be below `1e-12`. |
| [Service](service.py) | Exercise the installed HTTP server with temporary keys and signed synthetic reports. Verify receipts, duplicate handling, restart, append, correction, audit, backup and recovery. Compare each phase with batch inference and the restored posterior with the corrected batch. |
| [Late corrections](recovery.py) | Compare all 142 states of a three-slot example, check lag refusal, retries and missing opportunities, and preserve existing results. |
| [Revision history](revisions.py) | Recompute all six generations from the exported history and check the targets and certificates. |
| [Installed examples](../tools/reader.py) and regression suites | Run documentation examples, maintenance and installed tests, maintained replay, specification checks, census controls and the paper calculations. Counts describe separate, overlapping checks. |

## Verification receipts

| Record | Contents |
|---|---|
| [Summary](receipts/summary.json) and [environment](receipts/environment.json) | Source and package identities, test counts, scores, numerical profile and installed versions |
| [Command results](receipts/commands.csv) | All 49 main commands and seven revision commands. Expected refusals have a separate column. |
| [Independent results](receipts/independent.json) | Decimal predictions and maximum differences for eight comparisons |
| [Service](receipts/service.json), [correction](receipts/recovery.json) and [revision export](receipts/revisions.json) | Batch comparisons, refusal and recovery checks, recomputation and its limits |
| [Output comparison](receipts/comparison.json) | Per-file SHA-256 values across 121 JSON, JSONL and checkpoint outputs |

The comparison excludes invocation logs (`result-*.json`), generated oracle inputs and database files. It compares the bytes of 117 outputs directly. For `run.json` under `adaptive`, `demo`, `demo_finite` and `gaussian` it requires a finite nonnegative `elapsed_seconds` and compares every other field after sorting JSON keys. The published hashes for these four records use that normalized JSON with two-space indentation and a final newline. Both runs must also agree on the summary, environment, commands, service, numerical and recovery records.

`--check` compares the generated receipts with the committed files. To avoid a circular dependency, the input digest covers the NUL-terminated entries of `git ls-tree -rz --full-tree` except this directory's `receipts/` subtree. A later receipt-only commit or merge may have a different commit ID. Its measured tree must still match the recorded revision. An intentional change elsewhere requires a fresh review.

These checks establish behavior on the supplied data and profile. The particle example retains a total variation distance of about 0.365321 from its finite reference. Passing the suite does not establish accuracy on new data, independent acceptance, or authority to act on a result.
