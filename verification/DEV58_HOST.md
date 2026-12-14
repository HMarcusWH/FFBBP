# DEV58 selected host observations

DEV58 provides a current-source runner for the **11 outstanding historical
host identities**. The test bodies and their assertions are unchanged. The
new runner records their exact collection identities, JUnit outcomes, real
process return codes, source hashes and host prerequisites. It does not
reinterpret a skip, namespace refusal or test failure as a pass.

The [host workflow](../.github/workflows/host.yml) has two separate execution
environments and a final all-passed gate. These are engineering observations
on disposable CI hosts, not independently administered scientific or security
acceptance.

## The selected obligations

| Group | Original identities | What a passing observation establishes |
| --- | ---: | --- |
| N32 | 6 | UID/GID 65534, no-new-privileges, denial of access to synthetic root-owned secrets/journal, wall deadline, address-space limit, CPU limit, and file-size limit, as asserted by the six original tests. |
| N33 unavailable launcher | 1 | The broker propagates the **mocked** launcher failure. This does not measure a real namespace permission denial. |
| N33/N34/P1 integration | 3 | The actual worker enters distinct user/network namespaces, applies its existing seccomp policy and checks its synthetic posterior/commit contracts. The original host refusal remains a failure of these positive tests. |
| R92 cgroup admission | 1 | The unchanged test observes one of its original accepted refusal reasons at `/sys/fs/cgroup`. This is a **negative admission** result, not positive cgroup enforcement. |

All 11 names are enumerated in [dev58_host.py](diagnostics/dev58_host.py). Their
SHA-256 identities must agree with the frozen 8,028-case ledger. The four public
test modules and two original legacy test files have fixed byte hashes, as do
the two already-public R83/R88 fixtures used by the legacy test's `setUp`.

The six N32 cases are `test_real_unprivileged_uid_and_no_new_privileges`,
`test_kernel_rejects_access_to_root_secret_and_journal`,
`test_killed_worker_wall_budget`, `test_kernel_address_space_enforcement`,
`test_kernel_cpu_limit_enforcement` and `test_kernel_fsize_limit_enforcement`.
The three real namespace cases are
`test_actual_network_namespace_seccomp_and_protected_key`,
`test_actual_n33_namespaced_worker_to_n34_atomic_commit` and
`test_real_N33_worker_to_N34_commit_under_P1_contract`.

## Current-source binding and synthetic inputs

The runner copies the entire current public runtime to a temporary source tree,
records its complete SHA-256 manifest and checks it after execution. It records
the runner's own hash and separately checks the original test and fixture
pins. Imported `ffbbp` and `ffbbp_research_reference` modules must resolve into
that staged source tree. No historical owner receipt is rewritten, and the
historical R3/R92 complete-suite wrappers are not repinned or bypassed. This is
an explicitly selected current-source campaign with its own receipt schema.

The missing N29 observations are reproduced from the project-owned frozen
[N29 protocol](fixtures/dev58/N29_PROTOCOL_FROZEN_BEFORE_CHALLENGE.json), whose
SHA-256 is
`2aeec600d7cb2cb24b3814644391874c2357e196532f1582573617f56f7aee1e`.
The protocol retains its original source pins. The existing public
`generate(index, seed)` function and original `jd` encoder produce **18 cases,
29,174 bytes**, with the original observations digest
`35cf3fe2f10bdfccae9629a7d38439377fafc35302cde65e782adfa29237533d`.
This is the same byte identity reproduced during DEV57.

The generator's evaluator-truth return value is discarded in memory after each
case. Its CLI `main` is never called. No truth file is read, written or exported.
Only the observation document is added to the temporary runtime. Public code
and public observations are traversable by UID65534; test-created keys, private
journals and pytest temporary state remain separately private and are removed
with the temporary test tree.

Every case runs serially in its own subprocess with a 240-second outer limit
and its unchanged inner resource/deadline limits. The runner tracks only that
subprocess's descendants with their process birth times. A timeout, lingering
descendant, incomplete cleanup, collection error or missing raw report makes
the observation ledger incomplete. Child environments contain an explicit
allowlist; runner credentials, authentication variables and unrelated fixtures
are not inherited.

## Hosted execution

The ten public cases use an explicit **`ubuntu-22.04` standard VM** and a root
test coordinator launched with the runner's ordinary passwordless `sudo`.
The existing worker itself drops to UID/GID 65534. Python 3.12.16 and the existing
`runtime/requirements-replay.txt` dependency versions are installed in a new
environment. The coordinator uses a dedicated root-owned public dependency environment under
`/opt/ffbbp-dev58-host-env`, rather than the runner's private temporary
directory. Its pinned interpreter and libraries are installed before testing,
then the environment is made non-writable by the worker. A clean-environment
preflight runs as UID/GID 65534, imports the required libraries and checks that
the interpreter is not writable by that identity. Failure stops qualification;
it is not a host-test pass. The original host tests and isolation policy are
unchanged. No permission is granted on the runner home, test secrets, journals
or private fixtures.

The host's image version, kernel, effective UID/GID, capability
mask, no-new-privileges/seccomp state, namespace policy values, cgroup mounts
and required package versions are recorded.

The explicit positive-test profile was selected while `ubuntu-22.04` is still
listed in GitHub's official [available runner images](https://github.com/actions/runner-images/blob/main/README.md#available-images)
and [standard public-runner table](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#standard-github-hosted-runners-for-public-repositories)
(checked 2026-12-14). It gives the actual namespace tests a supported dedicated
environment without editing a newer image's protection policy. This is a
versioned compatibility profile, not a claim that the tests run on every Ubuntu
image.

No step disables AppArmor, changes sysctls, alters cgroup delegation, grants
additional capabilities or edits namespace policy. If this image's actual
policy denies the three namespace launches, the original tests fail and their
exact errors are retained. GitHub's [hosted runner
reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
describes standard hosted VMs and their privileges; [Ubuntu's 24.04 release
notes](https://github.com/ubuntu/ubuntu-release-notes/blob/main/docs/24.04/index.md#unprivileged-user-namespace-restrictions)
describe the unprivileged-user-namespace restrictions relevant to this profile.
The actual recorded image and observed outcomes govern this campaign.

The one legacy cgroup case runs separately in an ordinary
`python:3.12.16-trixie` job container on `ubuntu-24.04`, without privileged
options, added capabilities or cgroup remounts. The case expects a refusal on
the real host mount. If the container has no cgroup mount, its original skip
remains a skip. If the current adapter returns a refusal string outside the
historical assertion's accepted list, the assertion remains a failure. The
accepted list is not expanded to obtain a pass.

The two measurement jobs succeed only when their evidence is complete. Their
success does **not** mean all cases passed. A final job independently rereads
the raw collection/JUnit/import records and requires the complete, disjoint
set of all 11 identities at the same source hash. Its final
`--require-all-passed` command exits **1** for any failure or skip. There is no
`continue-on-error` on that qualification gate.

Only public observations, hashes, host metadata and selected-test logs are
uploaded. Temporary signing keys, databases and complete staged source trees
are excluded by construction. The workflow retains raw artifacts for 30 days.

## Local preflight and meaning of results

The actual local preflight collected all 11 selected identities, reproduced
the N29 observations byte for byte, and recorded **11 skips**. The local process
had UID 1000, no effective capabilities, no passwordless `sudo`, and no mounted
cgroup-v2 root. It did not perform the privileged kernel tests. The evidence
checker accepted the complete skip ledger and the all-passed gate rejected it.
This adds **zero host-test passes** to the historical census.

Hosted results belong to their exact workflow run and commit. A saved report
cannot be checked against a different current runtime: the full source manifest
must match. Checking a report rereads the existing raw evidence; it does not
rerun the host tests.

Even if all 11 cases pass, these observations do not establish positive cgroup
enforcement, arbitrary-host isolation, external source custody, independent
host administration, scientific acceptance or release authorization. The
corresponding claim flags remain false. A passed negative cgroup test is never
added to a positive cgroup-enforcement count.

## Reproduction

Run the public group only on a disposable Linux host with the intended root
coordinator. The output must be a new directory outside the checkout:

```bash
python -I -B verification/diagnostics/dev58_host.py \
  --measure public --out "$HOST_PUBLIC_OUT"
```

Run `--measure legacy` in the separately chosen ordinary restricted container.
For an unprivileged preflight, `--measure all` preserves all original skips.
Use `--qualify public`, `--qualify legacy` or `--qualify all` to run and also
require that selected group's cases pass.

Reconstruct and then enforce the full selected result from the two raw reports:

```bash
python -I -B verification/diagnostics/dev58_host.py --check-reports \
  "$HOST_PUBLIC_OUT/report.json" "$HOST_LEGACY_OUT/report.json"
python -I -B verification/diagnostics/dev58_host.py --require-all-passed \
  --check-reports "$HOST_PUBLIC_OUT/report.json" "$HOST_LEGACY_OUT/report.json"
python -I -B verification/diagnostics/test_dev58_host.py -v
```

The 16 checker tests cover exact historical identity selection and immutable
test bodies, pass/fail/error/skip separation, raw-evidence corruption, missing
or substituted collection entries, import provenance, source-version mismatch,
timeouts/cleanup, duplicate or incomplete aggregation and unsupported claim
promotion. Their synthetic parser fixtures are not host observations.
