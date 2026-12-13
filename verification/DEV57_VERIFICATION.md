# DEV57 — current-source witnesses and regression integrity

DEV57 renews seven finite numerical witness chains, verifies the intended
rejection reasons of 50 controls, qualifies a separate native compatibility
profile, and repeats the current-source regression campaigns. Two test changes
bound a process handshake and assert a deliberate duplicate-archive warning.
The production solver and historical certificates retain their existing bytes.

The current 1,690-file source inventory has SHA-256
`8eaf93484a791bf4f91ee2bf7c092dc1376213797fc98c97a24afa42ac828be0`.
The [source checker](diagnostics/dev57_source.py) requires exactly the two
declared test-file differences from merged DEV56
[`db2f226`](https://github.com/HMarcusWH/FFBBP/commit/db2f226f3ec370471cd95ed390130ebc03ac07d0).
It refuses extra paths, missing paths, linked inputs, changes to production code
and a rewritten current inventory that attempts to conceal another difference.

## Numerical witnesses and rejection controls

The [renewal campaign](DEV57_CERTIFICATES.md) ran all seven producers and seven
separate arithmetic recomputations. All **175 unchanged test bodies passed**
with warnings treated as errors in the separately identified derived witness
tree. These include passing counterparts for all **35** original owner refusals.
For all **50** previously intercepted expected-error tests, a valid certificate
passed first and the mutated input reached its predeclared intended rejection
reason. An earlier source-identity error cannot satisfy this new check.

Only measured predecessor SHA-256 literals change in the copied producer and
checker programs. Their other syntax trees, formulas, assertions and numerical
thresholds are identical. Each certificate is generated again before the next
stage consumes its new identity. The [versioned public bundle](evidence/DEV57_CERTIFICATES.zip)
contains the derived project-owned programs, certificates, checker results and
normalized observations.

These are renewed counterparts, with **zero additional historical-ledger pass
credit**. N23 retains its historical N21/N22 premises; those predecessors were
not renewed here. Finite numerical recomputation is not an independent external
scientific acceptance or a general continuous-law error result.

## Native compatibility

The [native campaign](DEV57_NATIVE.md) repeats **272 tests** with the original
dependencies and ordinary warning policy, then **272 tests with warnings as
errors** in an explicitly derived compatibility profile. The latter covers all
45 DEV56 warning-policy nonpasses. Those identities already had ordinary-policy
passes, so they add no unique identities to the original census.

The copied THOP dependency uses the pinned packaging version comparator.
The copied RF-DETR initializer removes its import-time optional-extension
warning while retaining all five access-time failures for unavailable platform
APIs. The original source and archive admission locks still reject these changed
bytes. The compatibility locks are separately identified and do not become the
default runtime admission profile.

Paired output hashes agree for **nine synthetic tracker sequences and four
retained detector images**, including tracker traces and detector model state,
preprocessing, logits, boxes and detections. This comparison supports those
measured inputs. It does not establish equivalence for every possible input.
Restricted vendor files, images and weights remain outside the repository.

## Fresh regression accounting

The [machine-readable export](evidence/DEV57_REGRESSION.json), its
[process-record archive](evidence/DEV57_REGRESSION.zip), and the
[reconciler](diagnostics/dev57_reconcile.py) retain real observed return codes,
source inventory observations and exact identities. The public check verifies
the exported evidence; it does not pretend to execute private campaigns.

The local campaign covers all 244 public source modules, the 31 restored-input
modules, the separate 40-case custody context, the 109-case legacy context,
U06's 23 cases and the five native modules. Their overlapping passes are joined
by frozen identity, never added as independent totals.

| Disjoint local contribution | Original identities with a pass |
| --- | ---: |
| Public source sweep | 7,413 |
| Restored original inputs, beyond public sweep passes | 329 |
| Separate R93 custody context | 40 |
| Individual legacy-context passes | 107 |
| U06 profile, beyond existing passes | 2 |
| Native original-dependency profile, beyond existing passes | 69 |
| **Distinct local total** | **7,960 / 8,028** |

The export also retains 35 newer tests outside that historical ledger: 13
passed and 22 skipped in the public sweep's dependency profile. One U01
collection-error observation is separately unqualified. None of these 36
observations changes the denominator or disappears from the saved accounting.

The 18 strict numerical identities require the hosted guest receipts from this
candidate. The runtime workflow adds those results only after verifying all
three guest records against the actual checkout. DEV56's 7,978 hosted passes
remain evidence for DEV56; that earlier total is not imported as a DEV57 pass.

| Local identities without an original-campaign pass | Count | Disposition |
| --- | ---: | --- |
| Common-source certificate ownership | 35 | Original assertions remain unchanged; all 35 renewed counterparts passed separately. |
| Other immutable-source comparisons | 4 | Exact source differences recorded; no pass assigned. |
| Linux host obligations | 11 | Suitable privileged host prerequisites unavailable; no host qualification claimed. |
| Strict numerical guests | 18 | Require this candidate's hosted receipts. |

The bare public sweep and the current-source legacy suite still report failure.
The restored 31-module campaign records **957 passes, three failures and ten
skips**. The legacy campaign records **107 passes, one failure and one skip**.
N31's restored module passes **all 35 tests**, including the bounded child
handshake. The 50 original expected-error passes remain qualified as observed;
their intended behavior is established by the separately renewed campaign.

## Review fixes and ownership differences

The [review record](DEV57_REVIEW.md) documents four follow-ups:

1. DEV57 subprocess boundaries use a minimal environment allowlist. Archived
   DEV56 ownership probes run inside that boundary without changing the saved
   historical producer or receipt.
2. N31's readiness handshake has one 10-second deadline and a 64-byte cap,
   including partial lines and early process exit. Cleanup and journal
   consistency assertions are retained.
3. Three new JUnit display exports normalize hostnames while retaining all 87
   identities and outcomes, including five errors. Their original reports and
   hashes remain unchanged; this is not an erasure of already published history.
4. Fresh process and before/after source observations are distinguished from
   the checks that validate saved evidence. Reconciliation grants no new
   independent attestation.

The four remaining immutable-source tests require their original owners. The
R92 assertion checks 2,911 paths and finds 37 differences; the full legacy R93
map checks 2,918 paths and finds 38. The additional difference is
`ffbbp/r92_synthetic_service_v1.py`. Each original assertion remains a failure
on the changed source. A documented difference is not a repaired invariance
assertion.

## Reproduction and CI

The [engineering workflow](../.github/workflows/engineering.yml) checks the
new source guards, renewed witness derivations, native profile receipt,
review exports and regression reconciliation. It runs the original DEV56
receipt checks in a fresh detached checkout of their exact commit, explicitly
labelled as historical validation. Current U06, custody, distribution and
publication checks continue to run on DEV57.

From a full clone, the public integrity commands need standard-library Python:

```bash
python -I -B verification/diagnostics/dev57_source.py --check
python -I -B verification/diagnostics/dev57_certificates.py --check
python -I -B verification/diagnostics/dev57_native.py --check
python -I -B verification/diagnostics/dev57_review.py \
  --check-exports verification/evidence/dev57_public_junit \
  --check-owners verification/evidence/DEV57_OTHER_OWNERS.json
python -I -B verification/diagnostics/dev57_reconcile.py --check
python -I -B verification/diagnostics/dev57_source.py --historical-controls
```

Fresh public sweeping uses the pinned Linux CPython 3.12.16 engineering
environment and CPU settings in the workflow. Choose a new external output
directory; the command preserves nonpasses and exits unsuccessfully when the
complete sweep is not a pass:

```bash
python -I -B verification/diagnostics/dev54_regression.py \
  --run --jobs 2 --timeout 1200 --out /external/new-dev57-public-sweep
python -I -B verification/diagnostics/dev57_replay.py \
  --r6 /authorized/FFBBP-Private-Build-R6-2026-12-12.zip \
  --native /authorized/original-native-archives \
  --out /external/new-dev57-restored
```

The second command verifies original archive hashes and uses current public
source plus the authorized missing fixtures. It preserves raw logs outside Git.
See the witness, native and review documents for their distinct numerical
profiles, input requirements and full replay commands. A saved receipt checker
never substitutes for obtaining those inputs and repeating the campaign.

## Programme and remaining work

The [new current reference table](register/PROGRAMME_PUBLIC_PATHS_DEV57.csv)
binds changed current paths while preserving the DEV53, DEV54 and DEV56 tables.
All **74 independent qualification requirements remain open**, with zero
independent acceptances. The finite mathematical library and frozen edition
are unchanged by this work.

Next work requires a suitable host for the 11 Linux obligations, review of
whether to adopt the renewed certificate and compatibility profiles as new
runtime defaults, and renewal/integration of the remaining conditional
predecessors. Broader numerical enclosure, mathematical edition, scientific,
performance and publication requirements retain their separate criteria.
Full release remains `DENY_FULL_RELEASE`.
