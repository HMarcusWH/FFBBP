# DEV57 review follow-up

This update implements the scoped engineering follow-ups from the DEV56 review.
It preserves the original test assertions, historical certificates and receipts.
The [new review controls](diagnostics/test_dev57_review.py) exercise the repaired
handshake, credential-free environment construction and evidence-export checks.
They do not grant independent scientific acceptance or release authority.

## Subprocess environment

The [DEV57 execution helper](diagnostics/dev57_source.py) constructs a subprocess
environment from an explicit list of operating-system paths, locale and numerical
profile settings. It omits inherited authentication variables, SSH-agent access,
Git configuration, Python import overrides and fixture locations, and fixes the
thread and pytest-plugin settings. The historical numerical comparison runs
through that helper in its original, independently reconstructed Git checkout.
The original `dev56_owner.py` remains byte-identical to its recorded audit pin.

A diagnostic launches an actual child with synthetic credential, loader and
fixture variables supplied to the environment constructor, and verifies that
none reaches the child. This is a test of environment construction, not a
sandbox against filesystem access by arbitrary programs.

## N31 handshake deadline

The WAL writer test previously blocked on `readline()` if the child never
completed its marker. It now reads at most 64 bytes through a selector with one
10-second deadline. Silence and a partial line time out; an early exit, excess
bytes or an unexpected marker fails the test. The existing unconditional kill,
10-second reap and subsequent journal-head assertions remain in place.

Five focused controls exercise the complete marker, silence, a partial marker,
early exit/wrong marker, and the size limit. Full source replay needs the original
N29 observation fixture. A bare-source attempt correctly reports that missing
fixture; it is not evidence that the journal test passed. The restored-fixture
DEV57 campaign subsequently passed all 35 N31 tests with process exit 0 and an
unchanged staged source inventory. The integrated receipt binds that result.

## Public JUnit exports

The [derived export receipt](evidence/dev57_public_junit/receipt.json) binds three
normalized reports to the SHA-256 of each original report. Only `testsuite`
hostname attributes become `research-host`. The verifier checks the complete
XML semantics and every identity/outcome, and checks that all other bytes are
unchanged.

| Original campaign | Identities | Preserved outcomes |
| --- | ---: | --- |
| DEV56 custody | 40 | 40 passed |
| DEV56 historical N17 profile | 24 | 19 passed, 5 errors |
| DEV56 U06 profile | 23 | 23 passed |

The original committed reports and their hash-bound references are deliberately
retained as historical evidence. The new exports are the recommended copies for
further distribution; this change does not erase the old hostname from Git
history or change historical outcomes. The hostname is not represented as a
credential or a security certification.

The derived receipt records `new_test_executions: 0`,
`process_exit_codes_independently_observed: false` and
`source_state_independently_observed: false`. Reconciliation of recorded XML does
not independently observe an earlier process exit or earlier source state.
Fresh DEV57 runners distinguish their own observed source and process checks.

## Four remaining immutable-owner assertions

The [new owner comparison](evidence/DEV57_OTHER_OWNERS.json) verifies the complete
R6 archive and original maps, then compares them with the current public files
plus the original supplemental data. It does not update a source map or rerun a
historical test. Each original test still has a recorded failure and receives
zero additional passes.

| Original assertion | Files compared | Different or missing | Interpretation |
| --- | ---: | ---: | --- |
| U01 mathematical source preservation | 2,724 | 15, including 1 absent archive | The current owner has later source, packaging and acceptance changes. |
| U01 product addition/conflict preservation | 63, comprising 62 additions and the original conflict winner | 3 | The supervisor, its entry script and its simulated test changed after adoption. |
| U01 backlog, acceptance and release-guard byte preservation | 3 | 3 | These are later programme records; their earlier bytes remain pinned in the original map. |
| R92 parent source preservation | 2,911 | 37, including 1 absent archive | The current owner differs from the original R91 parent. |

The full legacy runner separately compares the 2,918-file R93 map and observes
38 differences. Its seven additional paths include one further changed file,
`ffbbp/r92_synthetic_service_v1.py`; the other 37 differences exactly match the
R91 assertion above. These are two different map censuses, not inconsistent
counts.

The absent archive is the historical B16 frozen package. It is not replaced with
another file or counted as a pass. The product test's original import adaptation
and conflict-winner rule are applied exactly in the comparison. The report lists
every differing path with expected and current hashes, and binds the current
source inventory and the original DEV56 execution receipt.

This resolves the identity and cause accounting for these four cases. Their
historical invariance assertions remain unsatisfied on the changed owner. The
current implementation is evaluated by the new regression runs; those runs
cannot retroactively make the original byte-preservation assertions true.

## Reproduction

Public controls require the engineering Python dependencies and no private data:

```bash
python -I -B verification/diagnostics/test_dev57_review.py -v
python -I -B verification/diagnostics/dev57_review.py \
  --check-exports verification/evidence/dev57_public_junit \
  --check-owners verification/evidence/DEV57_OTHER_OWNERS.json
```

The second command verifies the saved owner receipt's public bindings. It
explicitly reports that the private map comparison and historical tests were
not repeated. To repeat the complete map comparison with the original authorized
R6 archive and write a new output file:

```bash
python -I -B verification/diagnostics/dev57_review.py \
  --r6 "$R6_ARCHIVE" --owners "$NEW_OWNER_RECEIPT"
```

The original archive remains outside Git. Source files are rehashed before and
after the comparison. No source receipt, failed test, independent-acceptance
field or release gate is promoted by this audit.
