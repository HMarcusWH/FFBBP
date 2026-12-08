# Batch 12.36 — native environment inventory candidate

Review-only branch, based on the reconciled Batch 12.35 source. Do not merge this workflow into main as a replacement for the existing gate.

The accepted mathematical source is pinned to 47d7075eb5704debb8f5a458abae20e431763ee4, tree 5c0028f97585351d8604110c0b97fda9c2197f6d. The separate hosted job verifies unchanged executable mathematical inputs and dependency revisions, replays the existing 1,075-name strict audit, then inventories visible imported project-owned kernel constants through the pinned Lean collector. The Python reconciler compares module ownership, explicit source names (including private-name mappings), and the previous 1,075/151/401 source-level counts. It reports empty, conventional-only and additional dependency classes separately. Nonempty dependencies outside the strict named gate are findings, not new accepted proofs. Missing or ambiguous explicit names are retained as a failed reconciliation; they must not be silently treated as axiom-free.

The diagnostic only sees the imported environment available to it; absence of a private/generated declaration must not be inferred to establish its absence from every compiled module. The existing named gate is controlling. This branch is not a new proof batch, independent third-party reproduction, or release approval.

The Lean API was inspected at v4.35.0. The Python file was syntax-checked locally; seven synthetic checks passed, covering nested comments and source parsing, a valid native-row fixture, four malformed report cases and dependency classification. These do not constitute a native execution of the diagnostic. The local toolchain and network preflight remain blocked.

**Status: candidate submitted for hosted diagnostic execution; no new native findings yet.**
