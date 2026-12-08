# Batch 12.34 — independent native replay preparation and checker validation

Date: 2026-12-08. Pinned documentary parent `5ee71534af11966ce62ea2e931ea7f02735b435e`. Scope: independent-review preparation and retained-evidence checks for the existing public standalone abstract mathematics only. No new mathematical declaration, inference functionality, native build input, external reviewer appointment, or release approval.

## 1. Pinned reference

Accepted PR #40 merge: [47d7075eb5704debb8f5a458abae20e431763ee4](https://github.com/HMarcusWH/FFBBP/commit/47d7075eb5704debb8f5a458abae20e431763ee4), exact tree `5c0028f97585351d8604110c0b97fda9c2197f6d`. [Main run 48060533302](https://github.com/HMarcusWH/FFBBP/actions/runs/48060533302) remains the accepted native replay, with 1,075 unique exact named empty-axiom reports, 126 regression methods and 208 historical build jobs. Current source and workflow audit lists were rechecked at the pinned revision and agree in order. Lean 4.35.0 and nine pinned Lake dependencies remain controlling. All changes since the accepted merge are documentation or retained evidence. The full local Python run in [12.33](BATCH12_33_FULL_LOCAL_REGRESSION_REPRODUCTION.md) is already complete and is not rerun or counted again here.

Fresh local inspection of the original main archive and successful R3 PR archive establishes exact historical member identity for the strict smoke report, dependency manifest and both diagnostic reports. The separately delivered 12.33 ZIP supplies the verified original Python file and actual execution log; its source Git blob is cff729d4d47d0546638c2c2a3391788f5a18e655. The extracted 126-name Python inventory is unique.

## 2. Separately delivered replay kit

The local delivery ZIP FFBBP_Batch12_34_Independent_Native_Replay_Kit.zip contains 14 members, 25,771 bytes, SHA-256 `7ce92b00c0da0ae9c5a76505a026ec8368d4aa2e43b6ded10c88555e1ec63e94`. ZIP CRC and byte-by-byte member checks passed. It includes a review-only Python replay driver, checker self-test, pinned reference reports, complete local Python method inventory, usage instructions, pending external sign-off form, blocked-run receipt, local preflight and package member hash inventory. The kit is a separately delivered local attachment, not a repository release or a new executable input in the accepted CI. The permanent record below does not depend on continued attachment availability.

| Kit member | Bytes | SHA-256 |
| --- | ---: | --- |
| replay.py | 11760 | b8ebc3e1a5c20fd27bb6f2c92141cc19a2e0e306dc7482fa4310f2204a3f81c0 |
| selftest.py | 3624 | 2f138702315f3e18310237da573936a430b572691b011fdd9396e557288b82e6 |
| checker-selftest.json | 4602 | c87d120ab46d5d3c8a7c22b023da76daae34359dd4b3abdd97bba221bb665ce8 |
| blocked-run-receipt.json | 648 | 234af476dccb83d5b5e1566fa9980c4527e5274a4348d95350bbd9ce7ed2e38c |
| local-preflight.json | 290 | 2c42456d7aaf3535aa564e58ada00fad9e4765db916aa26cd076a943a389b54d |
| PACKAGE_SHA256.json | 1770 | 4f0a1e26159eeb56e8d37db776ad85819bff8ea4cb4277622bea1ce53f129c36 |

The driver requires a fresh clean checkout of the exact accepted commit/tree, hashes tracked file bytes and checks the pinned manifest, checks the Lean version, runs the existing library build, compares actual dependency checkout revisions against all nine pins, runs both diagnostics and the strict named audit, then executes the existing Python regression source. It records actual stage exit codes, logs, sizes and hashes, and rechecks the source/dependency state at completion. Exact comparison is required for the strict report, both diagnostics and manifest, with the historical build job count recorded as a reference rather than a fixed environment-independent requirement. Default invocation does not request the Mathlib precompiled cache; the explicit cache option matches the historical CI usage and is not a fully cold dependency build. The driver neither provisions a host nor installs software.

## 3. Observed checker validation and blocked attempt

The checker was actually executed in this local environment against the five retained historical native archives and deliberately altered in-memory evidence fixtures, plus the 12.33 full local Python reference log. All 18 cases matched the expected disposition (3 accepts and 15 rejects). The two successful R3 native archives and the complete Python reference log passed content comparison. R1/R2 and the older Batch 12.26 archive were rejected as incomplete for the current gate. The altered fixtures included missing, duplicate and reordered named reports, an introduced propext dependency, missing diagnostic, changed manifest, compiler error despite a successful summary, missing build summary, missing/duplicate/failed Python test and missing Python success summary. No genuine archive was modified.

Permanent [checker result](evidence/BATCH12_34_CHECKER_SELFTEST.json), Git blob `f3ccf193f1d433659bb247d294adba4a29246ff3`, and [blocked-run receipt](evidence/BATCH12_34_BLOCKED_RUN_RECEIPT.json), Git blob `13e9ce18f8c95db1b45082947dfc4acd4ce3f2c4`, match the locally computed Git identities. The latter is a preflight-only attempted invocation, not a completed source checkout or native build. It returned nonzero with status NOT_ACCEPTED, zero execution stages and a missing-command failure. Python 3.13.5 and git are available; Lean, Lake and Elan are absent and GitHub hostname lookup fails. The actual native execution path has not been successfully exercised here.

These are checks of the review tooling and evidence content, not eighteen added mathematical regression methods. Historical archive content verification cannot establish fresh execution, unknown archive source identity, or reviewer independence.

## 4. Reviewer-controlled next action

Arrange an independently controlled environment, with a reviewer who can verify the toolchain and source custody. Provision Git, Python and Lean 4.35.0/Lake separately. Obtain the public mathematical source at the exact pinned merge commit, with a fresh checkout and output directory outside the source tree. From the extracted kit, invoke python3 replay.py preflight, then python3 replay.py run with the checkout and new evidence directory paths. Preserve the actual output and any failed attempts. The workflow reference remains the exact pinned .github/workflows/mathematics.yml at the accepted revision. Review the existing public mathematics against the scope in [12.31](BATCH12_31_PROVENANCE_ASSURANCE_HANDOFF.md). An independent reviewer must complete their own attestation, including actual environment, cache usage, exact source and proof scope, premises, discrepancies and observed results. A driver receipt does not substitute for external attestation or library-wide assurance.

The accepted 1,075-name, 126-method, 208-job baseline remains unchanged. No native replay, new theorem, source promotion, external sign-off, original historical source recovery, licensing decision or release authority is asserted. Preserve frozen RC1, the strict named empty-axiom gate, all prior accepted and failed evidence and publication boundaries.

**Disposition: native-replay kit prepared and evidence checker validated (18/18); native reproduction blocked at local preflight; external environment and reviewer required.**
