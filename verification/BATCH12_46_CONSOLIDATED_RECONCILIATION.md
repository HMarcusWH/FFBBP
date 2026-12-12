# Batch 12.46 — consolidated statement and evidence reconciliation

Updated 12 December 2026. **All 51 scoped correspondence rows reconciled through 12.45E. Final analytical replays passed.** This document is a current-baseline overlay on retained historical research records, not a new native proof run, independent review, or release.

## Verified baseline

- Strict mathematical merge: `3b52923af4164030ba4257a07b8255183ef4a452` ([PR #48](https://github.com/HMarcusWH/FFBBP/pull/48)). The tested PR head was `e829b6477cfb1c56479a20be0e3a3e2c1a2606eb`; the merged tree matches it. [Final integrated run 48328400979](https://github.com/HMarcusWH/FFBBP/actions/runs/48328400979) passed. The entire ordered sequence of 1,102 strict empty-axiom reports was matched to the actual native job log in the preceding reconciliation. The 28-record frozen delta and all 2,407 historical native records passed exact comparison. There are 2,435 native constants in 51 modules (2,420 empty-dependency, 15 conventional-foundation-only), 1,678 matched explicit source declarations, 210 build jobs, and 134 passing Python regression methods.
- Prior documentary baseline: `8db762cd3ba080c186ae05504e139579bc325be5` ([PR #51](https://github.com/HMarcusWH/FFBBP/pull/51)). The documentation-only merge matches the tested `6864a554df7eec0254a09a38d9f46e1c5c29276f` tree exactly. [Run 48386341661](https://github.com/HMarcusWH/FFBBP/actions/runs/48386341661) confirmed the same complete strict report sequence, frozen native inventory and 134 Python methods. The earlier strict main post-merge replay [48352075332](https://github.com/HMarcusWH/FFBBP/actions/runs/48352075332) also passed. There is no separate push replay for the documentation-only merge in the captured state; the path-filtered workflow and tested mathematical inputs are unchanged.
- Analytical review: `266e63fba4c32ea33d66b65f38299153a802cd54` ([PR #50](https://github.com/HMarcusWH/FFBBP/pull/50)). The 96 original project reports are retained and joined to the original analytical manifest. Batches B, C, D and E add 20, 10, 6 and 12 reports. The earlier [original manifest replay](https://github.com/HMarcusWH/FFBBP/actions/runs/48352097301), [B replay](https://github.com/HMarcusWH/FFBBP/actions/runs/48352097324), and [D replay](https://github.com/HMarcusWH/FFBBP/actions/runs/48352097314) passed; C's successful replay [48303592451](https://github.com/HMarcusWH/FFBBP/actions/runs/48303592451) applies to unchanged source. The 11 upstream dependency checks remain excluded from the project count.
- E's initial [run 48357163832](https://github.com/HMarcusWH/FFBBP/actions/runs/48357163832) failed because of a natural-to-real coercion in one proof body and an unused simplification argument in another. The repair changed neither theorem statements nor dependency policy. [Repaired run 48386074772](https://github.com/HMarcusWH/FFBBP/actions/runs/48386074772) passed all 12 ordered named reports and three arithmetic fixtures; [B regression 48386074757](https://github.com/HMarcusWH/FFBBP/actions/runs/48386074757) passed all 20 reports. The verified source head was `0dee4f5c5bbbf5514d6d3d0876a951eb53848c28`; the merged tree exactly matches. All 12 actual E dependency reports were read from the successful job log and matched to the merged declarations and source-line anchors. The failed run is retained as negative evidence.
- [PR #52](https://github.com/HMarcusWH/FFBBP/pull/52) merged on 10 December at `5bc31d47b95be6350804ead655ca6bb9ccb3dc5f`. [Run 48409212708](https://github.com/HMarcusWH/FFBBP/actions/runs/48409212708) passed the strict and Python jobs on PR head `ef53f028307ee4c2b44ef9fe34e154de182d386d`. The two trees equal `43ff5b145c367bf1daee31d22916c0d23fc905a2`. All eight changes were documentation or register updates. The path filter excluded a new main push run for these changes.
- The E [post-merge replay 48408543760](https://github.com/HMarcusWH/FFBBP/actions/runs/48408543760) and [B regression 48408543870](https://github.com/HMarcusWH/FFBBP/actions/runs/48408543870) both passed on the analytical merge, along with the [original analytical inventory](https://github.com/HMarcusWH/FFBBP/actions/runs/48408543848). The six ZIPs for strict, original and B–E were checked against provider digests and their compiler records reconciled.

| Mathematical inventory | Verified | Pending declarations |
| --- | ---: | ---: |
| Accepted strict root | 1,102 | 0 |
| Analytical review-only | 144 | 0 |
| Combined named project reports | 1,246 | 0 |

All 144 analytical declarations remain review-only: 139 depend on Classical.choice, Quot.sound and propext, three have empty dependency sets, one depends on Quot.sound alone and one on Classical.choice and Quot.sound. These are counts of named declarations, including support lemmas, not independent discoveries. Native constants are a distinct inventory.

## Statement-level reconciliation

| Register | Strict-scoped | Analytical match | Partial | Total |
| --- | ---: | ---: | ---: | ---: |
| Historical statement groups | 15 | 25 | 0 | 40 |
| Additional source components | 3 | 8 | 0 | 11 |
| Combined | 18 | 33 | 0 | 51 |

All original 40 strict endpoint names remain present, and the historical strict scopes and earlier analytical report joins remain inspectable. An analytical match does not promote a theorem into the strict root. Several rows have supporting evidence in both inventories.

New strict matches: A11, A13 and A16. New or strengthened analytical matches: M01.02, M02.01, M09.02, M11.01, A09, A12, A14, A18, M15.01, A17 and A19.

The three final partial rows were re-reviewed against the historical M11 and M15 statements and actual verified E source. M15.01 has the exact empirical mean for positive sample size and the almost-sure limit on one repeated sequence under the stated assumptions. A17 has the two fixed-coin eventual inequalities, retaining the separate finite-horizon uniform impossibility result. A19 has expectation and almost-sure convergence of the observable parity proportion in the six-face example; the full die law remains a separate identification question. Measurability, equal marginal means, independence and identical distributions appear in the appropriate hypotheses. No stronger uniform convergence or general identification claim follows.

## Retained boundaries and next work

The historical finite word-table example is not a separately formalized full stationary-process construction (M02.03). The equal-mean example (M05.01) and fixed mixture example (M06.02) retain scoped results; separate variance or odds statements are not silently bundled. New measure-theory claims use the actual measurable density, reference-law and absolute-continuity premises. Real-valued pointwise inequalities and finite examples preserve their distinct assumptions. Review-only statements, conventional axioms and negative evidence are explicitly retained.

The primary supplementary correspondence campaign has zero remaining partial rows at this verified scope. This is not a claim that every broader mathematical assertion, original architecture obligation or research round is discharged.

[Batch 12.47](BATCH12_47_REPRODUCTION.md) provides the updated source, archive and dependency checks and separates distribution decisions from replay. The 87-round supplementary research inventory requires separate statement-level assessment; it is not a count of unresolved proof tasks. No project-wide license grant or independent reviewer attestation has been established. The frozen RC1 edition and original programme acceptance boundary remain unchanged.

## Inspectable records

- [Current statement crosswalk](register/BATCH12_46_STATEMENT_RECONCILIATION.json): all 51 rows, original and current dispositions, exact added declaration references and retained boundaries.
- [Declaration extension](register/BATCH12_46_DECLARATION_EXTENSION.json): 15 newly integrated strict endpoints and 48 newly verified analytical declarations, source-line anchors and blob identities.
- [Evidence ledger](evidence/BATCH12_46_EVIDENCE_LEDGER.json): pinned baseline revisions, actual report sources and counts, CI and merge identifiers, axiom distributions, negative evidence and final replay outcomes.
- [Original correspondence register](register/BATCH12_43_44_CORRESPONDENCE.json): original 96 analytical declaration records and all historical statements, retained as the historical source of record.
- [Original 12.45A–C merge receipt](evidence/BATCH12_45ABC_MERGED_REPORTS.json), [frozen native delta](evidence/BATCH12_45A_FROZEN_NATIVE_DELTA.json) and [12.42 baseline](BATCH12_42_INTEGRATED_CLOSEOUT.md).
- [Provisional 12.46 snapshot](https://github.com/HMarcusWH/FFBBP/blob/8db762cd3ba080c186ae05504e139579bc325be5/verification/BATCH12_46_CONSOLIDATED_RECONCILIATION.md): preserved at the verified PR #51 merge.

This reconciliation checks report identities, source statement correspondence and bounded scope. It does not rerun Lean locally, audit every proof body afresh, rehash every historical archive or establish independent scientific qualification. No new release or analytical promotion is authorized.
