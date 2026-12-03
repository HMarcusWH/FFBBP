# Batch 12.3 — foundational classification decision

Date: 2026-12-03. Pinned parent `5d24990ae9b783fc42fb040dff72bb4f1952c71f`. Follows the [12.1 structural audit](BATCH12_1_STRUCTURAL_AUDIT.md) and [12.2 policy comparison](BATCH12_2_FOUNDATIONAL_POLICY.md).

## Decision

The strict empty-axiom requirement remains the controlling executable acceptance policy. In response to the instruction to proceed with the recommended dual classification, recognize a separate conventional Lean foundations category for documentary assessment. This is a classification decision, not activation of an alternate CI track or authorization to implement new functionality.

| Category | Meaning | Current project status |
| --- | --- | --- |
| A — strict | Named, kernel-checked declaration with empty reported axiom dependencies, accepted only after the remaining verification gates pass. | Existing controlling policy; 794 accepted named declarations. |
| B — standard foundations | A complete Lean proof with explicitly reported dependencies confined to the standard foundational axioms propext, Quot.sound and Classical.choice. | Documentary classification only; no new declarations accepted, no alternate workflow enabled. |
| Incomplete or additional trust | sorryAx, unapproved custom axioms, unknown dependencies, or compiler-dependent native-evaluation axioms outside the stated categories. | Not accepted under A or B. |

The conventional classification uses the distinction documented in the official [Lean Axioms reference](https://lean-lang.org/doc/reference/latest/Axioms/) and [Validating a Lean Proof](https://lean-lang.org/doc/reference/latest/ValidatingProofs/), consulted 2026-12-03. These public references describe the general logical distinction; they do not constitute version-specific execution evidence. The project remains pinned to Lean 4.35.0.

## Evidence and claim boundaries

A standard-foundations classification must never be reported as strict empty-axiom evidence. Explicit theorem hypotheses are independent of axiom dependency sets: a proof can be complete and axiom-free while its conclusion remains conditional. Likewise, a successful compilation does not establish that the formal statement matches its intended mathematical interpretation. Preserve the historical failure and acceptance reports; do not retrospectively reclassify the failed 11D.5 attempt as accepted under the strict policy.

The 12.1 review's four mathematical dispositions remain unchanged. The two quotient statements retain their explicit hypotheses; the finite-prefix count statement retains its interpretation boundary; the generated-event uniqueness statement retains its event-operation and evaluation premises. The 11D.6 residual gaps and M02.03 flag remain open. No broader structural or analytical closure is established by this decision.

## Controlling baseline

The [11D.5 R1 main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46958713560) remains the native baseline: 794 named empty-axiom declarations, 111 regression methods and 196 native build jobs. This documentary check confirms the 794 unique report lines match the root audit inventory in order and that the Python source has 111 test methods.

| Input | Git blob |
| --- | --- |
| Permanent report | 3d6887d831d89dbc7aecc5d12d4e97d4e6a055cf |
| Root source | 8691c52e51cde0f72de98aeb5ca8b93e3ebec3ca |
| Regression source | e3d5d7528b51cf224d5511f4cfab49aeec50c0f8 |
| CI workflow | d8aa9ad7951d4a07d01817b4baffca885b5e73a1 |
| Lean toolchain | a6aff065db2882c535684f8c5bcd4f16e9a23915 |

No new mathematical proof, test, workflow, dependency, native replay or independent archive rehash is introduced. Preserve frozen RC1. A separate conventional proof track, if ever activated, requires its own scope review, version-specific evidence and explicit approval; this record does not enable that track.

## Disposition and next assurance gate

Batch 12.3 is complete as a documentary classification decision. No open mathematical obligation is discharged merely by choosing terminology. The remaining work is to assess the existing mathematical claims and evidence within these boundaries, distinguish unresolved assumptions from verified results, and retain independent proof review, reproduction and release qualification as separate outstanding obligations. This decision does not authorize implementation of applied inference, estimation, optimization, or deployment methods.

**Strict gate retained; conventional classification recorded; no alternate executable track activated.**

## Batch 12.4 retained-evidence assurance — 2026-12-03

[Direct archive-byte and source-identity audit](BATCH12_4_EVIDENCE_ASSURANCE.md) completed: all five downloaded ZIP archives match provider sizes and recomputed SHA-256; all CRC checks pass. The three successful reports are byte-identical, the previous 777-line report is their exact byte prefix, and the five manifests agree. Computed member Git blobs match committed evidence. Source comparison against the native replay confirms only documentation/evidence changes. A separate verified preservation bundle was prepared. This is not a new native replay or independent third-party review; Lean and Lake were unavailable in the working container. The strict 794-report, 111-method baseline and outstanding mathematical limitations remain unchanged. Next assurance gate: independent reproduction and review of the existing scoped mathematical baseline.
