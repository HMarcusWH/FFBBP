# PR #56 verification record

The [local evidence](evidence/PR56_LOCAL.json) identifies the checkout, source trees, original test files, record digests and counts. The [PR description](https://github.com/HMarcusWH/FFBBP/pull/56) records hosted results by revision. Compare its commit with the [current checks](https://github.com/HMarcusWH/FFBBP/pull/56/checks) before recommending a merge.

## Public checkout

The original [d68ef7e](https://github.com/HMarcusWH/FFBBP/commit/d68ef7ed24f83a82d873644db40a7c7e0bd82f24) and a clean checkout of the tree in [c9b76d5](https://github.com/HMarcusWH/FFBBP/commit/c9b76d51655e989bd71d663bcbd87acdb669708c) gave the same results on Linux x86-64 with CPython 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. The local interpreter supplied the test dependencies directly. The hosted workflow installs a separate environment.

| Check | Observed locally |
| --- | --- |
| Public manifest | 1,785 files verified on both revisions. Only the guide and entry point changed within the inventory. |
| Selected tests | 192 passes across 19 modules, zero failures, errors or skips |
| Exact replay | All eight canonical JSON records matched, including the privacy record |
| Privacy comparison | `exact_privacy_replay=true`. Both mounts were `NO_VERIFIED_CGROUP2_MOUNT`. This does not qualify the host. |
| Journal | All six generations verified. The installed wheel also reproduced the final journal head. |
| Review packet | 74 tasks open. Four external evidence areas have 24 empty attachment slots. |
| Full release | `DENY_FULL_RELEASE` and exit 2 |

On d68ef7e the fresh [B16 check](../runtime/docs/precision.md) compiled the public C++ source with g++ 14.2 and MPFR 4.2.2. The new executable matched the archived digest. Each of the MPFR-256 and 48-digit Decimal integrations used 5,832 cells. Each reproduced its own archived numerical fields excluding elapsed time. The generated summary matched [precision_fresh.json](../runtime/records/precision_fresh.json) byte for byte. The solver, B16 source archive and records did not change in c9b76d5. B15 retains its original failure.

### Hosted public replay on d68ef7e

The [original Ubuntu job](https://github.com/HMarcusWH/FFBBP/actions/runs/49041848335/job/150849892664) reported 190 passes and two failures in 192 tests. The bounds comparison first differed in the upper error bound for the log evidence of `CENSORED_O`. The dynamic memory check found a different full-record hash. In the replay step Hermite and precision matched, then the six-generation journal differed. The remaining four stages in that step did not run. The separate privacy comparison passed with `exact_privacy_replay=false`. The observed mount was `RW_MOUNT_ONLY_UNTESTED`, while the record has `NO_VERIFIED_CGROUP2_MOUNT`.

The same source reproduced all eight records locally. The original hosted job did not record enough information to isolate a single library or instruction. The [public profile check](diagnostics/public_profile.py) now verifies CPython 3.12.16 on Debian trixie with glibc 2.41, AVX2 for NumPy's binary64 exponential and logarithm functions, and Haswell dispatch for both OpenBLAS libraries. An isolated rerun passed all 27 tests in the two affected modules. A clean checkout of the tree in [60806e2](https://github.com/HMarcusWH/FFBBP/commit/60806e20bb77e0fbed9102f7430668e8dc655b52) then passed all 192 tests with this profile and reproduced all eight records, including the privacy audit and journal. The [public guide](../runtime/README.md) gives the commands. The workflow runs the 19 modules, replay and privacy checks separately so that a failure in one leaves the other diagnostics available.

## Original numerical cases

The [strict plan](../ci18/plan.json) matches the 18 pending R8 identity digests in order. The three pinned test modules, original selectors, arithmetic checks and tolerances are unchanged. These cases require their own guest results. The public portability tests cannot replace them.

Reconstruct the receipts from one workflow run using the [runner guide](../ci18/README.md). Compare the source digest with the checkout and confirm the three group conclusions and aggregate job. Incomplete local attempts, including exit 137 and a reduced-memory boot failure, contribute zero passes.

### Receipt failure on d68ef7e

The following jobs in the [original run](https://github.com/HMarcusWH/FFBBP/actions/runs/49041848335) reported pytest status zero. The kernel power-down message interrupted the base64 XML before the final marker. Every affected receipt was rejected. The console messages alone earned zero passes.

| Group | Console passes | Artifact | Archive SHA-256 |
| --- | ---: | --- | --- |
| [A](https://github.com/HMarcusWH/FFBBP/actions/runs/49041848335/job/150849892713) | 12 | `16647627361` | `ca492e1ad78d2a1d057f4faef37cbf1cf7d1453e9e199d80cbbbe3b39b96fa0e` |
| [B](https://github.com/HMarcusWH/FFBBP/actions/runs/49041848335/job/150849892620) | 3 | `16647425917` | `0b5278305bcd33a7f670f60256da21c006d2c5fc3f18830ca9ab7ceec46637d5` |
| [C](https://github.com/HMarcusWH/FFBBP/actions/runs/49041848335/job/150849892603) | 3 | `16646478848` | `e7eedeb2723acedb3ba87b22548a799475093074e84e7982db9cf6124e2797d5` |

The guest now calls `termios.tcdrain(1)` after writing the last marker and waits one second before power-off. A separate Bochs transport experiment sent 24,576 bytes consisting of 4,096 copies of `PROBE_` through the old and revised init scripts. In a small test image the original script lost the end of the payload. The revised script delivered every byte, the end marker, `FINISHED` and a separate kernel power-down line in order. The decoded SHA-256 was `996a9463244a5d71b2a551e43c71a8c3df6a63eceb62d3c1ccc0ceaff5dc933d`. This test exercised transport only. The full numerical workflow retains its original CPU, guest memory, package pins, test identities, assertions and shutdown requirements.

The runner now has 13 offline controls. The additional regression check rejects a power-down message inside a partial XML transmission even when the recorded pytest exit is zero.

## Mathematics

Both checkouts passed the offline test with six original captures from [main run 49026457745](https://github.com/HMarcusWH/FFBBP/actions/runs/49026457745). Both proof histories were restored from a local Git bundle. The replay verified 19 frozen edition files, 51 statement rows, 145 examples and 33 verifier tests without skips. Four archive tests, ten review tests and eleven additional extension examples passed. The 134 strict examples run by the standalone example job overlap the 145.

The [strict library](BATCH12_48_LIVE_VERIFICATION.md) has 1,102 named reports with empty axiom lists. The wider 2,435-constant inventory includes 15 with conventional dependencies. The 144 analytical project reports and 11 upstream reports remain separate. Local recovery verifies retained evidence. Fresh Lean compilation is a separate hosted check.

## Build audit

* **Checkout conversion.** A checkout with `core.autocrlf=true` changed pinned mathematical bytes. The repository now requests LF for text while preserving original runtime and guest bytes. Historical Git archives explicitly disable conversion. The original reproduction failed and the revised checkout passed all 33 verifier tests.
* **Programme and release.** A CLI usage error can also return 2. CI now checks the explicit denial message. The entry point checks the manifest and programme schemas, the exact open IDs, gate and mathematics dispositions, integer counts and all 370 subtask identities. Eight separate controls include negative tests for changed privacy fields and for strict replay of a different mount.
* **Numerical runner.** The original twelve controls on c9b76d5 cover selection, package fallback and receipt handling. The package installer can retrieve the same pinned kernel from the dated Debian security archive. Verification now identifies the affected group and failed condition without echoing receipt data. The runner reports the execution phase and stops on a terminal pre-test kernel panic. The recorded panic was reproduced with reduced guest memory. The standard configuration still uses 928 MiB.
* **Source and fixtures.** All 1,145 Python files in the public runtime compiled. All 608 JSON files and eight rows in two JSONL files parsed with duplicate keys and nonfinite constants rejected. Both Q2 files matched their digests and lengths, with 1,153,156 nine-byte rows each. All 47 B16 ZIP members passed CRC and UTF-8 checks. These checks cover structure and integrity. They do not execute every historical module.
* **Remaining code work.** In the historical [common helpers](../runtime/source/ffbbp/common.py), normalizing two weights of `1e308` yielded two zeros after overflow, and the budget accepted a boolean timeout. The [journal](../runtime/source/ffbbp/u08_co_journal.py) hashes that module as part of the owner identity. A versioned repair needs its own owner and replay evidence. The existing journal remains frozen.
* **Optimization.** The terminal boot check avoids waiting for the 300-minute timeout after a definitive kernel panic. The [shorter sampling proofs](BATCH12_51_OPTIMIZATION.md) remain an experiment. The checked library still uses the original proofs.

## Scope of the decision

The [R8 table](../runtime/evidence/r8/README.md) remains the original snapshot of 8,028 identities. R6 had 8,008 passes, two source mismatches and 18 pending cases. U01 differed on 5 of 2,724 paths and R92 on 15 of 2,911. Both passed on R93 separately. The earlier 63 native and 11 guest results belong to that campaign. Do not combine different source revisions into one pass count or add the overlapping 192 public tests.

Independent acceptance remains at 0 of 74. Model provenance, independent custody, host qualification and prospective scientific evaluation remain open. A merge decision covers public research review only. A final release also requires the owner's approval and resolution of [distribution rights](../governance/PUBLICATION_SCOPE.md).
