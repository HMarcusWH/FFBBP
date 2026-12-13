# DEV56 integrated regression and mathematics

**7,960 of 8,028 distinct historical test identities passed in at least one local DEV56 profile.** This is a union across environments and warning policies. The full public sweep and the current-source legacy suite both returned failure. The [local ledger](evidence/DEV56_COVERAGE.json) leaves 18 guest tests pending until GitHub validates their raw records on this revision. It also lists 39 historical source comparisons and 11 Linux environment checks without current passes.

DEV56 builds on [PR #59](https://github.com/HMarcusWH/FFBBP/pull/59), whose merged [engineering](https://github.com/HMarcusWH/FFBBP/actions/runs/49140614022) and [mathematics](https://github.com/HMarcusWH/FFBBP/actions/runs/49140614088) checks passed. The [previous numerical run](https://github.com/HMarcusWH/FFBBP/actions/runs/49137975463) gets no credit here.

## Candidate and counting rule

The [source inventory](evidence/DEV56_SOURCE.json) binds 1,690 files. The only change under `runtime/source` from DEV55 is the [N31 process test](../runtime/source/tests/test_n31_governed_worker.py). Restoring its input exposed two unclosed pipes after killing a journal writer. The test now waits for the child and closes both pipes even on a failed handshake. Its original journal assertions remain intact. The restored module passed all 35 tests with warnings as errors. The runtime package inventory covers 1,802 files. The focused 192 tests, seven record replays and privacy replay succeeded locally. The release guard returned exit 2 and denied release.

The [first hosted public replay](https://github.com/HMarcusWH/FFBBP/actions/runs/49160397348/job/151227684644) at [b48bc26](https://github.com/HMarcusWH/FFBBP/commit/b48bc26c4aedf900ca31547a5a2a0b6e2477aa74) passed 192 focused, 28 repair, 695 expanded and 140 integration tests. Its privacy audit matched every field except the host mount. The hosted job reported `READ_ONLY` and the original and local runs reported `NO_VERIFIED_CGROUP2_MOUNT`. Only the local privacy replay was byte-exact. Neither result qualifies a deployment host.

The [reconciler](diagnostics/dev56_reconcile.py) uses the frozen identity hashes and rejects missing, extra and overlapping assignments. Local public checks verify the derived private receipts. Repeating the underlying private runs requires authorized original inputs.

| Evidence | Observed result | Distinct passes added |
| --- | --- | ---: |
| [Public sweep](evidence/DEV56_SWEEP.zip) | 244 modules attempted, 199 successful, 45 unsuccessful | 7,413 |
| [Custody](evidence/dev56_custody/report.json) | 40 of 40 passed | 40 |
| [Restored modules](evidence/DEV56_REPLAY.json) | 957 passed, three failed, ten skipped. 628 passes overlap the public sweep | 329 |
| Current-source legacy replay | **FAIL** with 107 passed, one failed and one skipped | 107 |
| [U06](DEV56_PROFILES.md) | 23 of 23 passed in the locked GP environment | 2 |
| [Native modules](DEV56_PROFILES.md) | 272 of 272 passed with ordinary warnings. With warnings as errors, 227 passed, 36 failed and nine errored | 24 under both policies and 45 under ordinary warnings only |
| Local union | 68 pending | **7,960** |

The public sweep alone reproduced 7,413 passes, 227 failures, 191 errors, 22 skips, 26 unobserved U01 cases and 149 overlay obligations. The [export verifier](diagnostics/dev56_sweep.py) checks the normalized archive against the original inventory, module outputs and identity ledger. Its raw report SHA-256 is `a6c034c276161d06f62aaaf4517ba4aa57db41a3068d01fb4b94cc2146f10b59`.

The [runtime workflow](../.github/workflows/runtime.yml) runs the [18 strict cases](../ci18/README.md) on three numerical guests. Only after the original verifier succeeds can the reconciler add those exact identities and upload `dev56-reconciled`. A successful join would give **7,978 of 8,028** with **50 outstanding**. Excluding the 45 native ordinary-warning-only results would leave 7,933. Use the artifact for the revision under review.

**A pass does not always show that the intended behavior was reached.** The [owner audit](DEV56_OWNER.md) observed 50 passing expected-error tests encountering a source refusal during the test call. These are a separate subset of the recorded passes. They require positive controls and specific rejection reasons before claiming coverage of the intended mutations. They are distinct from the unresolved identities above.

## What recovery established

[DEV55](DEV55_RECOVERY.md) located first prerequisites for 418 of 458 cases. DEV56 exercised all 458. Of those, 453 passed individually, four failed historical comparisons and one skipped for lack of a verified cgroup2 mount. The [private runner](diagnostics/dev56_replay.py) rechecks the 3,138-entry R6 manifest, stages 1,264 absent data files and checks the resulting 2,960-file source inventory. It keeps public code in place. The recovered D24J and inherited D15 inputs enabled all 39 D24K tests to pass. The U08 inputs and [separately verified native environment](DEV56_PROFILES.md) cover the remaining dependency obligations. Raw journals, archives, models and third-party data stay private.

| Unresolved group | Evidence and next step |
| --- | --- |
| 35 common-source checks | Original tree 175/175. Current tree 140 passes, eight failures and 27 errors. All 35 identify the old hash of `ffbbp/common.py`. Eleven numerical transcripts covering 33,333 rows per tree matched on both Python profiles. Preserve the original certificates and issue independently reviewed certificates for the new source. |
| Four other source checks | U01 collected all 26 cases and passed 23. Three compare original branches and the acceptance register. R92 still requires the immutable 2,911-file parent. Preserve both comparisons and review the current deltas separately. |
| 11 Linux checks | Ten worker and namespace checks and one legacy cgroup2 check need a suitable Linux host and evidence of the actual kernel behavior. |
| 45 additional strict-warning outcomes | See the [dependency analysis](DEV56_PROFILES.md). Retain both campaigns. Requalify dependencies under a new lock and make the intentional duplicate-entry warning explicit before claiming a strict pass. |

## Reproduction

From a full Git clone run the public evidence checks. The [engineering workflow](../.github/workflows/engineering.yml) gives the pinned environment for the fresh numerical comparison and profile tests.

```bash
python3 -I -B runtime/ffbbp_build.py check
python3 -I -B verification/diagnostics/dev56_sweep.py --check
python3 -I -B verification/diagnostics/dev56_profiles.py --check
python3 -I -B verification/diagnostics/dev56_reconcile.py --check
python3 -I -B verification/diagnostics/test_dev56_reconcile.py -v
python3 -I -B verification/diagnostics/check_dev56_partition.py
python3 -I -B verification/diagnostics/dev54_programme.py
```

Use new output directories outside the checkout. Run the following commands independently. The full sweep returned 2 and the restored replay returned 1 because they retain the incomplete outcomes. Only use the last command with the authorized inputs on a disposable host. The D24K comparison requires a temporary original path at `/mnt/data/D24J_work/research_runtime`. The runner refuses an existing destination.

```bash
python -I -B verification/diagnostics/dev54_regression.py --run --out "$SWEEP" --jobs 4 --timeout 1200
python -I -B verification/diagnostics/dev54_custody.py --out "$CUSTODY"
python -I -B verification/diagnostics/dev56_replay.py "$R6" --native "$U08_INPUT_DIRECTORY" --stage-prior --out "$PRIVATE_OUTPUT"
```

## Mathematics and decision

For [four conditional synthetic events](DEV56_BOUNDS.md), equal-weight Q2 understated the event probability by more than 7.5 percentage points. Using the same likelihood evaluations with half-cell prior masses bounded the absolute error below 2.8 points, conditional on the source enclosures. This diagnostic leaves registered quadrature unchanged. The [Lean candidate](DEV56_LEAN.md) proves 14 conditional results with ten definitions. A [separate NumPy calculation](diagnostics/dev56_quadrature.py) checked all four cases at three integration orders. The [edition review](DEV56_EDITION_REVIEW.md) includes a full downstream rebuild check and keeps all candidate proofs outside the accepted inventory.

The [current map](register/PROGRAMME_PUBLIC_PATHS_DEV56.csv) records 202 matches, 23 variants and 33 absent paths among 258 references. The [DEV54 assessment](DEV54_PROGRAMME.md) remains historical. All 74 requirements still await independent acceptance. The 51 statement comparisons, analytical review, manuscript, rights clearance and host qualification remain open. Consider an engineering merge after the candidate workflows and review succeed. **Hold the release.**
