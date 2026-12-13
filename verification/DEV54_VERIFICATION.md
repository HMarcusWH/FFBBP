# Development build 54 · Candidate verification

Date: 13 December 2026. Baseline: merged PR #57 at
[`00dd28cdaa278ef1e995b5d5fbd971af6a27081a`](https://github.com/HMarcusWH/FFBBP/commit/00dd28cdaa278ef1e995b5d5fbd971af6a27081a).

DEV54 implements the [integrated engineering plan](DEV54_PLAN.md). It repairs
observed runtime and native-backend defects, restores original synthetic inputs,
adds exact finite error calculations, and makes the research distribution and
regression census reproducible. **The complete historical regression population
has not been requalified.** The current-source sweep preserves failures and
missing inputs; historical-owner and native-profile results remain separate.

## Candidate identities

| Identity | Value |
| --- | --- |
| Runtime version | `2.0.0.post2.dev54+build20261213` |
| Public runtime manifest | 1,802 files; `9f10e766dc2d072565305217d5c1eff401d2e93c462e77791f3407f3f2d0bdf9` |
| Source inventory used by the final build and sweep | 1,690 files; `f5588a1f23e77f02dc4f63edf3e12bae2b250401db161346d5f316e755595c0c` |
| Reproducible wheel | 410 members; `9ce5f4e796cd7235d9c0d1333be07922e975311d5d18ffab7a7a56167e4c157c` |
| Reproducible source archive | `f8e6b1209c1ccf13e8bc47d338ecc39be72fcf0a78308a61c6898644ac098a11` |
| Complete source-sweep archive | `0b7e3c59ae109d76d0e72beb33b6f4bf8321794939dcdd3afdfec1ec273ea4e5` |

The public runtime manifest and source inventory have different scopes and
canonical encodings. Their digests are not interchangeable. The
[build record](evidence/dev54_distribution/build-check.json),
[source inventory](evidence/dev54_distribution/source-files.json) and
[installed-wheel record](evidence/dev54_distribution/wheel-smoke.json) identify
the exact candidate payload.

## Implemented repairs

| Area | Result and supporting record |
| --- | --- |
| Epoch CLI outputs | Complete staged publication, refusal before reading inputs when the destination is already occupied, and a digest-bound run record. Six new and twelve existing controls pass. [Runtime repairs](DEV54_RUNTIME.md). |
| Coordinator/worker arithmetic | The U04 subprocess retains the three explicitly selected arithmetic settings. All 78 unchanged service/broker cases pass; exact posterior comparison remains enforced. [Worker record](evidence/DEV54_WORKER_PROFILE.json). |
| Worker launch and cleanup | Restored the missing cgroup-ordering helper, included it in the wheel, and closed the pre-grant input pipe on refusal. All 29 existing contract/simulation tests pass with warnings treated as errors. This does not qualify a real delegated host. |
| Image fixture | The unsupported integer-image case is explicitly encoded as 16-bit PNG for Pillow 13. All three original mode-refusal cases pass with the original assertion. |
| Exact GP and native GP | Stable extreme-scale handling, finite and shape checks, binary64 hyperparameters, exact supplied noise, and structured dependency-load refusals. [Native backend evidence](DEV54_BACKENDS.md). |
| Native graph | Caller CPU random state is preserved on success and failure; native output shape and finiteness are checked. Synthetic parity is measured against a separate dense implementation. |
| Proposal normalization | Redundant sums are removed: 2,001 calls become two for the 2,000-candidate example, with identical returned values. The recorded approximately 45.4-fold improvement is a component microbenchmark, not an end-to-end speed claim. |
| Finite error transport | Exact rational normalization, variation, stochastic-kernel, likelihood and pruning calculations with explicit premises and result-size refusals. The receipt checker distinguishes JSON booleans, integers and floats. [Derivations and tests](DEV54_MATHEMATICS.md). |
| Missing Build3G3 inputs | All eight reconstructed shards match their original archived hashes; the original aggregate and 30 unchanged tests pass. [Recovery record](evidence/DEV54_SHARD_RECOVERY.json). |
| Packaging | Wheel and sdist metadata are normalized; rebuilding either format from the sdist reproduces identical bytes. Payload, dependency metadata and wheel RECORD are checked. [Distribution verification](DEV54_DISTRIBUTION.md). |
| Evidence and programme | Every historical identity remains visible, and every programme requirement has an explicit current disposition. Old failures, owners, assertions and release restrictions are preserved. [Programme assessment](DEV54_PROGRAMME.md). |

## Complete current-source sweep

All 244 present source-test modules were attempted on one frozen source snapshot.
Each received an isolated copy. The clean worker environment, collection records,
JUnit, logs, source manifests and full report are retained in
[DEV54_SOURCE_SWEEP.zip](evidence/DEV54_SOURCE_SWEEP.zip).

| Historical identity outcome on this sweep | Count |
| --- | ---: |
| Passed | 7,413 |
| Failed | 227 |
| Error | 191 |
| Skipped | 22 |
| Unobserved because collection was blocked | 26 |
| Original historical overlay inputs required | 149 |
| **Total historical identities accounted for** | **8,028** |

The runner returned exit status **2**, retained `complete_selected_collection=false`
and `full_8028_requalification=false`, and did not convert incomplete execution
into a pass. New tests are reported separately and cannot replace an original
identity. The [classification](DEV54_SWEEP.md) explains the remaining outcomes
by identity and module. In particular, a current-source failure of an original
owner lock is not repaired by substituting a new manifest for that original owner.

The arithmetic profile was CPython 3.12.16, Linux x86_64/glibc 2.41, Haswell
OpenBLAS and AVX2 exponential/logarithm dispatch. Invocation used `--run --jobs 3
--timeout 1200` and the default warnings-as-errors policy. The 18 strict cases
require their separate pinned SkylakeX guest receipts on the candidate. A result
from this Haswell sweep does not stand in for that gate.

The 192-test public selection and the 695-identity expanded selection overlap
with this population. Their passing runs, seven frozen replay comparisons,
privacy result and DEV52 owner-compatibility results are retained under
[integration evidence](evidence/dev54_integration/). These counts must not be
added together to claim additional independent tests. The local privacy result
is `NO_VERIFIED_CGROUP2_MOUNT`, exactly matching the local baseline; it is not
kernel-enforcement qualification.

A separate clean [40-case custody run](evidence/dev54_custody40/report.json)
passed every original identity against the same current source and the two
original public fixtures. The source-sweep ledger still retains its 149 overlay
dispositions; it is not rewritten using a later run. The separate receipt closes
that 40-case execution gap, while the other 109 overlay cases still require
their original runner inputs. Temporary custody journals and signing keys are
excluded from the published evidence.

The [local verification index](evidence/DEV54_LOCAL.json) binds the final public
and expanded runs, all replay digests and 65 focused DEV54 controls to their
actual logs. Their counts remain scoped and nonadditive.

## Separately verified numerical and mathematical scopes

| Verification | Observed result and limit |
| --- | --- |
| New finite error calculator | 26 tests pass; 945 rectangle/reference combinations, 6,400 two-state kernel combinations and more than 3,000 likelihood comparisons. Six strict receipt controls also pass. These are finite statements conditional on supplied inputs. |
| Fresh B16 integration | Both original 5,832-cell integrations pass. Freshly compiled MPFR-256 and directed Decimal-48 reproduce their respective frozen numerical fields. Exact endpoint checks and all eight seeded runtime-path comparisons pass. [Full precision record](evidence/DEV54_PRECISION.json). B15 remains `NO_GO_NOT_MET`. |
| Optional CPU GP/graph profile | 35 new and 101 existing tests pass; two dependency-absence tests skip because dependencies are installed. Two expected training/query warnings remain visible. Twenty-five GP cases and 74 distinct graph worlds at three seeds (222 evaluations) are independently compared. [Native profile](evidence/DEV54_BACKENDS.json). |
| Original N15–N20/N23 source owner | 175 unchanged tests pass on the isolated `cfbc8f1` owner and its recorded Python 3.13.5/SkylakeX profile. [Historical replay](DEV54_HISTORICAL_REPLAY.md). These are not added to current-source coverage. |
| Offline mathematics | 145 example checks; 32 verifier tests pass and one explicitly skips for unavailable original archive captures. Both pinned histories, 51 correspondence rows and the 19-file frozen edition match. No new native Lean execution is claimed by this local check. |
| Additional mathematical tooling | Five archive/recovery controls, thirteen statement-review controls and eleven exact extension examples pass. Static sampling comparison preserves thirteen public statements; the ten alternative proof bodies remain unadmitted. [Recheck record](evidence/DEV54_MATH_RECHECK.json). |

## Distribution and installed execution

Two independently staged builds, with altered source timestamps and permissions,
produce identical wheel and source-archive bytes. Both formats also reproduce
identically when built from the source archive. The exact wheel identified above
was installed offline in a fresh environment with an empty working directory and
no editable source checkout on its import path. Its command entry points,
finite/continuous/epoch inference, six-state journal, checkpoint parity, policy
records and lazy imports passed the installed probe.

The [CycloneDX 1.5 SBOM](evidence/dev54_distribution/sbom.cdx.json) covers the
observed replay, expanded-test and build profile: **42 dependency components and
61 edges**. It binds the actual installed dependency files and source/wheel
contents, and passes the pinned official schemas with zero errors. The
[schema receipt](evidence/dev54_distribution/schema-validation.json) records the
original schema hashes. Project licensing remains `NOASSERTION`; dependency
metadata is a declaration, not a rights clearance or upstream binary attestation.
The optional native lock and [download inventory](evidence/DEV54_NATIVE_WHEELS.json)
describe a separate 40-distribution CPU environment.

## Hosted checks and review recommendation

The candidate PR's check suite is the live record for its actual head revision.
The [runtime workflow](../.github/workflows/runtime.yml) replays the public
records, original owners, expanded tests, 140 original repaired-integration
cases, all three strict numerical groups and their 18-identity reconciliation.
The [engineering workflow](../.github/workflows/engineering.yml) adds finite and
evidence controls, native CPU checks, reproducible distribution/SBOM checks and
Linux/Windows CLI verification. Its optional full sweep deliberately retains
incomplete outcomes. The [mathematics workflow](../.github/workflows/mathematics.yml)
retains the accepted and analytical verification categories.

Downloading the first hosted engineering artifacts revealed an evidence-delivery
defect despite successful computations: container path translation retained only
the first item in each multiline upload input. The original artifact hashes,
members and omissions are preserved in the
[initial delivery record](evidence/DEV54_INITIAL_ARTIFACT_DELIVERY.json).
Each repaired job now stages its outputs under one directory, requires all
completed receipts to exist, and uploads that single directory. Missing evidence
is an error. Verify the corrected archives after the new run; a green job alone
does not establish that every intended receipt was delivered. This repair changes
no runtime source, numerical assertion or historical result.

**Engineering merge recommendation:** review this as one research-runtime and
verification PR after every required candidate-head check succeeds and review
findings are resolved. A green selected check suite does not erase the incomplete
full-source ledger. Final hosted results belong in the PR check suite and its
review summary, without manufacturing a self-referential commit identifier in
this evidence file.

**Final release recommendation: hold.** All 74 programme requirements retain
their open qualification status, with zero independent acceptances. Original
sealed inputs and source maps, licensed optional portfolios, independent host and
scientific evaluation, general continuous certification, the complete final
manuscript, and rights decisions remain as specified in the
[programme assessment](DEV54_PROGRAMME.md). No merge, tag, deployment or release
is performed by these verification commands.
