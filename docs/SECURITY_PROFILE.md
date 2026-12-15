# Local research operations

The documented setup is a **single-user synthetic exercise**. Run it in an isolated environment with a private working directory. It needs no production accounts, real observation streams, remote workers or public port. The [publication policy](../governance/PUBLICATION_SCOPE.md) controls what may leave that environment.

## Rehearse the procedures

With the [verification dependencies installed](INSTALL.md), run these from the repository root. Each command operates on new temporary state.

```bash
set -eu
ffbbp doctor
python -I -B docs/examples/verify.py Examples.test_local_operations -v
python -I -B docs/examples/verify.py Examples.test_grant Examples.test_smoothing -v
python -I -B docs/examples/verify.py Examples.test_revision -v
```

[The executable runbook](examples/verify.py) uses a generated source key, a fresh local store and an in-process test client. All keys and records disappear when the exercise ends. It never binds a network listener. A passing test exercises the specific calls below. Independent service, host and key-management qualification remain open.

## Identify the store before handling data

| Component | Stored information | What to keep separately |
|---|---|---|
| CLI experiment | Plain JSON model, observations, posterior and digest record | Source revision and trusted copy of the experiment manifest |
| N30 `RevisionJournal` | Synthetic SQLite baseline, source changes and verified receipts. Assume plaintext. | Full current token and any earlier committed tokens required for replay |
| Local `EventStore` | Encrypted scan bodies and checkpoints, signed event chain and visible metadata | Custody key material under controlled access, trusted public keys, expected chain head and versioned model |

These are separate formats. N30 full-posterior replay uses its own journal. The [local HTTP interface](../runtime/source/ffbbp/api.py) wraps [LocalRuntime](../runtime/source/ffbbp/runtime.py) and [EventStore](../runtime/source/ffbbp/store.py). The HTTP aggregate receipt cannot replace an N30 posterior.

## Start, check and stop

1. **Start.** In `test_local_operations`, create a fresh `EventStore` and `LocalRuntime`. Supply a generated role configuration and a source public key to `create_app`. Enter the `TestClient` context. This demonstrates application startup without a deployed server.
2. **Health.** Expect `GET /v1/health` to return `UP` and `PRIVATE_RESEARCH_SOFT_ONLY`. This checks liveness. For a functional check, ingest the signed generated scan through Python, replay and verify the receipt against the pinned public key. Require the `SOFT_ONLY` decision.
3. **Stop.** End the client context, finish outstanding calls, record the store head and check replay availability. Take the snapshot described below if retention is required. Close the store. A journal transaction should finish or roll back before shutdown.

The service uses a separate configuration for ingestion, analysis, audit and retention roles. `/v1/result` reads the last receipt. The inherited API metadata version identifies that service interface. Check the installed distribution version separately. The research profile assumes local custody and controlled users. It has no reviewed multi-tenant, remote or high-availability deployment procedure.

## Back up and restore

Pause writers and retain an independently stored head. With the verified source store open, call `store.db.backup(copy)` on a newly opened SQLite destination. Close both handles. This takes a database snapshot, including committed data that may still be in the write-ahead log. A copy of the primary file alone can be incomplete.

Reopen a separate restored snapshot with its original keys. Call `restored.verify(pin)`, require `status == "PASS"` and check `replay_available`. Compare the recovered scan sequence with the authorized source and verify the saved receipt against the trusted public key. The runbook covers one synthetic event. If records have been purged, a valid chain can coexist with unavailable replay.

For N30 use the same SQLite snapshot procedure under exclusive local control. On reopening, call `verify_external_anchor(current)`, reconstruct with `replay_posterior` and perform the [full posterior comparison](API.md#revision-replay). The runnable revision example tests reopening and replay. It does not certify external backup systems.

## Change keys without losing old evidence

The supported exercise is a change of **store and key together**. Stop the old instance, record its final head, finish a verified backup and retain its original keys under the applicable retention rules. Generate a fresh `CustodyKeys` instance and create a new empty store. Pin the new public key separately. Verify that the new key refuses the old receipt. Future records belong to the new chain.

The [key implementation](../runtime/source/ffbbp/security.py) saves raw key material in a file with restrictive permissions. Protect stored keys independently of the data. The example uses only in-memory keys. It exercises no in-place re-encryption, production key escrow, remote revocation or cross-store migration.

## Capacity, containment and degraded operation

| Trigger | Immediate response | Condition for resuming |
|---|---|---|
| Grant envelope exhausted or measured overrun | Decline new work or discard the overrun output. Retain the settlement record. | Review available resources and request a new grant for the current generation. |
| Smoother exceeds its work limit | Return the refusal. A narrower beam can alter the answer and the reported error. | Label any changed budget as a new calculation and inspect lost mass. |
| External head mismatch, receipt disagreement or changed posterior | Stop writes and downstream use. Isolate the affected copy and preserve the failure record privately. | Restore a separately pinned snapshot, verify the chain and repeat the complete comparison. Escalate unresolved discrepancies to the custodian. |
| New source generation or missing input | Stop publication of the stale result. Preserve the prior receipt in its original context. | Resolve the source change and replay under a current token. Without authority or complete inputs, use synthetic examples only. |

The tests exercise a refused extra reservation, a one-unit work budget, an old key, an unrelated head, a stale generation and a modified posterior. They establish local refusal behavior. They offer no independent data-custody, differential-privacy, distributed-scheduling or operational guarantees.
