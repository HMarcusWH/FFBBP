# B060 and R97 | Private research controls

The only newly protected quantity is a capped count of stable, contributing entities. The code never grants permission to disclose it. The original floating Laplace routine, encrypted ranking and scientific inference have different assumptions. A demonstration of one mechanism conveys no qualification to the others.

Run from the candidate directory containing `source/`, `records/` and `tests/`.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=source python source/scripts/advance_privacy.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=source python -m unittest discover -s tests -p 'test_privacy*.py' -v
```

The audit emits JSON to standard output. It spends two test draws in an ephemeral ledger, refuses a third and never prints indicators, draws, keys or controller heads. The saved run is `records/privacy_audit.json`. All 22 tests use synthetic data.

## Exact discrete output

The curator combines repeated contributions before calling `CountLedger.draw` with a dictionary mapping each stable entity identity to one Boolean. For instance, the Boolean could indicate whether that entity supplied any qualifying observations within a fixed, public interval. The curator fixes the query, study, cap, budget, identity mapping and release schedule. A change to one entity must leave every other Boolean unchanged. A change in one observation that propagates through a fitted posterior to many individuals falls outside this model.

Let the public cap be \(M\) between 1 and 256. Set \(t=\min(M,\sum_i b_i)\). Add or remove all records of one entity. The capped count changes by at most one. For each integer output \(0\le j\le M\), the mass is

\[
P_t(j)=\frac{2^{M-|j-t|+\mathbf{1}_{j\in\{0,M\}}}}{3\cdot2^M}.
\]

The two endpoint factors of two collect the two infinite tails of the integer noise law \(P(Z=z)=2^{-|z|}/3\). This law sums to one by the geometric series. The same endpoint multiplier occurs on both sides of any likelihood ratio. The reverse triangle inequality gives \(P_t(j)\le2P_{t'}(j)\) and the reverse bound for neighbouring counts. Summing over any event proves pure \(\epsilon=\ln 2\), \(\delta=0\) for this output under the stated assumptions. The finite sampler draws one uniform ticket in \([0,3\cdot 2^M)\) using `secrets.randbelow`. Its arithmetic uses integers throughout. The proof assumes unbiased, independent draws and correct execution.

For cap 16 the checker examined all 544 directed neighbouring atom pairs and verified all 17 normalizations. The worst expected absolute error against the **capped** count is \(261120/196608=1.328125\) entities. Larger uncapped counts incur additional clipping bias. Tests separately enumerate all tickets for caps 1 through 4, including saturated inputs, and check mass identities at 256.

### Controller protocol

1. Place an empty, private directory under curator control. Provision one 32-byte random MAC key through separate key management, one immutable `CountPolicy(study, cap, releases)` and one absolute database path per population. Keep the key and independent checkpoint outside the mutable database.
2. On first enrollment, call `CountLedger(path, policy, key).initialize()` and retain the genesis head. Never initialize on restart. The controller must prevent new ledgers for overlapping populations from bypassing the budget.
3. For each scheduled output, call `draw(indicators, request=public_query_id, expected_head=latest_pin)`. Keep operation identifiers independent of private data. Persist the returned `controller_head` in the protected controller before disclosing anything. Only `value` is the proposed output. All other fields belong to the controller.
4. A retry of the latest request from its previous pin recovers a lost reply. A cached identifier always selects the original answer regardless of replacement inputs. A corrected query needs a new identifier and incurs a new charge. On uncertainty, stop and reconcile. An operator must never discard an unfavorable draw and rerun from an old backup.
5. The ledger admits at most the fixed number of fresh draws. Multiplying the conditional bounds gives an upper bound of \(k\ln 2\) after \(k\) draws. Reuse adds no independent sample. The test campaign used two charges, so its example upper bound is \(2\ln 2\).

A single SQLite immediate transaction verifies all links and commits a fresh charge with its result before returning. The MAC binds the policy, request, position, previous head and sanitized integer. The database holds public operation IDs, randomized integers and controller metadata. It has no raw individual identifiers. An independently kept latest pin is essential for whole-file rollback detection. A malicious curator, a duplicated ledger, leaked MAC key, compromised RNG, untrusted database engine, memory inspection, side channels, adaptive private scheduling, retention policy violations and unapproved downstream disclosures remain outside the guarantee. The code does not implement a distributed budget authority. Retain the protected head and charge history for the entire composition period. Close or rotate credentials only with preserved spending history, independent reconciliation and documented disposal.

## Encrypted recall and observable metadata

The inherited Paillier implementation performs signed-integer distance computation over a plaintext bank. The local check generates a fresh 2048-bit key, computes eight distances for four synthetic queries, validates all values against ordinary arithmetic and rejects all eight query or response retries. It discards the test key without exporting it. Python object disposal does not demonstrate secure erasure.

The two prototypes are \((-2,0)\) and \((2,0)\). For all four nonzero test inputs, revealing the top index revealed the sign of the first coordinate. This is a controlled example of metadata leakage. The local client can keep the index private. A later observable lookup could reveal the same information. Query timing, vector dimension, bank size, access pattern and shortlist disclosure require separate controls. Server correctness, malicious participants, threshold key custody, key rotation and independent cryptographic review remain open. CKKS has no new execution or qualification here.

## External evidence precheck

The byte-identical R97 checklist is `records/privacy_r97_requirements.json`. The precheck pins the contract and the precise checkpoint digest. `ffbbp.advance_privacy_r97.assess` is a new optional transport for redacted return documents. An independent administrator must approve any operational procedure. The transport maps the four original tracks to 24 numbered document slots and ten proposed signing roles.

| Track | Slots in checklist order | Signatures |
|---|---|---|
| publisher | publisher.01 through publisher.06 | lineage reviewer |
| custodians | custodians.01 through custodians.06 | two custodians and offsite consumer |
| host | host.01 through host.05 | host administrator and assessor |
| science | science.01 through science.07 | study owner, recording custodian, inference operator and evaluator |

The API accepts the raw checklist, strict JSON packet bytes, strict JSON trust bytes and a dictionary from slot IDs to redacted bytes. A slot is at most 4 MB. The caller separately supplies the expected trust digest, expected scope digest and trusted current time in nanoseconds. Use the existing P1 canonical JSON and SHA-256 helpers for structured pins. File hashes cover raw bytes.

- The trust record carries `schema`, `keys` mapping every role in `ROLE_MAP` to an externally enrolled Ed25519 public key in lowercase hex, `valid_from_ns`, `expires_ns` and `revoked` public keys. The external pin must reflect the current roster. The transport cannot establish the provenance or independent control of keys.
- The packet carries `scope` and `tracks`. Scope binds the schema, checklist, checkpoint, exact build, prospective population, study protocol, previous head and a unique challenge. The expected scope comes from the independent consumer. Challenge freshness and single-use registration are consumer duties.
- Each supplied track carries a decision, an attachment map of slot to raw SHA-256 and signatures covering the exact bytes returned by `signed_message` for each role. All slots are mandatory for a positive issuer statement. An explicitly signed unknown or failed statement can be retained with partial evidence. Unbound attachments, duplicate fields, stale trusts, revoked or repeated keys, cross-population substitutions and altered signatures are rejected. The synthetic shape examples in `tests/test_privacy.py` are never valid issuer evidence.
- Even a complete set of signed envelopes only advances to document review. Human reviewers must inspect the contents, independent identities, rights, source exposure and timing. The original R93 journal verifier and unchanged C4B delegated-host exercises remain separate requirements. The local preflight only reads the R93 policy and mount metadata. It cannot admit the current host.

No external appointment, signatures, protected study, host grant, CKKS qualification or authorization occurred. B060 and all four external prerequisites remain open.

## Integer range check

For dimension d, bound B and positive integer scale s, the largest encoded coordinate has magnitude q = round(Bs) using ties to even. Both endpoints apply the same quantizer. The largest possible squared distance is 4dq² in encoded units. The verifier checks the integer result against that cap before decoding it. The encoding is refused if the cap reaches the signed modulus margin. For ±0.6 in one dimension at scale 1, the valid encoded distance is 4. Finer scales retain their own quantization error. This change only addresses arithmetic correctness.
