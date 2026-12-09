# Batches 12.45A–C — merged evidence reconciliation

Date: 2026-12-09. Finite merge `fe4a5acfa0e3ee914499cf028563ac6837c7900f`; analytical merge `3d9a9d3f0d7b6ace13efd7c1194a3ff2300c9c19`.

[PR #45](https://github.com/HMarcusWH/FFBBP/pull/45) passed its original native and Python gates; all 15 standalone reports match the empty-axiom expectation. The pre-existing 1,087 strict reports and 2,407 native constant records in 51 modules also passed. [PR #46](https://github.com/HMarcusWH/FFBBP/pull/46) passed the repaired 20-report run, and [PR #47](https://github.com/HMarcusWH/FFBBP/pull/47) passed all 10 reports. Both merged into the separate analytical branch. All 30 new analytical reports use exactly propext, Classical.choice and Quot.sound; none is promoted. The first failed #46 run remains negative evidence. Combined analytical tree comparison confirms ten disjoint additive files and unchanged original analytical sources. The finite merge matches the tested candidate tree.

[Machine-readable observed report receipt](evidence/BATCH12_45ABC_MERGED_REPORTS.json) contains the actual ordered declarations and axiom lists parsed from the successful hosted job logs, pinned sources, run/merge identities and correspondence overlay. It is not a newly downloaded or rehashed archive receipt. Post-merge runs were queued at the time of this record; do not infer their outcomes.

## Inventory and integration boundary

- Accepted strict root at the merged baseline: 1,087 named reports.
- Verified standalone finite extension: 15 named reports, not yet root-admitted.
- Proposed strict root after integration: 1,102 named reports, 25 additional explicit source declarations.
- Analytical review-only: 126 named candidate reports (96 original + 30 new), plus 11 upstream checks. 121 all three conventional axioms, three empty, one Quot.sound only, one Classical.choice + Quot.sound. All remain review-only.

The integration proposal appends the exact verified declaration block and print statements to the end of FFBBP.lean, avoiding an import cycle with the historical three-state example. The historical candidate is retained unchanged as source evidence and is no longer compiled separately in the proposed integration workflow (it would redeclare existing names). The original root byte prefix, all old ordered reports, every field of the 2,407 old native records, unchanged module set and actual source-to-kernel declaration reconciliation are required. The initial integrated replay must record every new native constant and reject additions outside the 25 declared names and their generated descendants, unsafe additions or any nonempty axiom dependency. The generated delta must then be frozen and replayed exactly before the draft integration PR can merge. No prior gate is waived and no unobserved constant count is asserted.

## Residual work

A11, A13 and A16 have verified finite-scoped evidence; their strict root admission remains pending. M02.01, M09.02, M11.01's within-sign bridge, A18, A09 and A14 have new checked analytical correspondence but no strict promotion. Five primary residual IDs remain: M01.02 and A12 (12.45D), M15.01, A17 and A19 (12.45E). The finite rational versus unrestricted real boundary, scope-specific randomization and domination assumptions, and historical source limitations remain visible. Neither the original private requirements nor RC1 nor release policy is changed. Independent verification and rights review remain open.

## Native capture reconciliation and freeze

The initial integrated PR #48 replay [48304458168](https://github.com/HMarcusWH/FFBBP/actions/runs/48304458168) passed both jobs at `66e916d069a433721187a0f03bf6be6f1f4390aa`. Downloaded artifact 16291264953 (53,353 bytes) passed ZIP CRC; archive SHA-256 `3ccce87b144477223d27b00ef7624e5522420995bd016cae4eb78c729ff10f40`. The actual capture contains 1,102 strict named reports and 2,435 native constants in 51 modules, with all 2,407 historical records unchanged. All 28 additions (10 definitions and 18 theorem constants, including 3 generated proof constants) have empty dependencies and no unsafe flag; all 1,678 explicit source declarations matched. The capture's 28 rows were cross-checked against the full native audit and frozen in [BATCH12_45A_FROZEN_NATIVE_DELTA.json](evidence/BATCH12_45A_FROZEN_NATIVE_DELTA.json). The exact replay now requires equality of every field and the canonical digest of the frozen rows. Admission remains conditional on this new replay and merge. All three combined analytical post-merge workflows and the finite main post-merge workflow passed. No promotion of analytical proofs or change to the original release policy.
