# Batch 12.12 — fixed periodic-word probability example candidate

Date: 2026-12-04. Pinned parent `accedbdbf5888e05bcd24036de15b524bdeeb8c8`. This is a draft elementary textbook example only, following the [M02.03 arithmetic correspondence review](BATCH12_7_M02_03_REVIEW.md). The earlier [reviewer handoff](BATCH12_11_REVIEWER_HANDOFF.md) remains pending external sign-off.

The six fixed normalized finite tables use the original historical phase and fair-symbol lists, assigning unit weight to each occurrence. The five new named candidate propositions record positive-law total weights, the four single-symbol probabilities, the eight two-symbol probabilities, the two probabilities of the single fixed word 000, and their inequality. No general sequence-law theorem, prediction method, inference implementation, arbitrary horizon or application-specific result is introduced. The existing original count theorem remains unchanged.

## Candidate inventory

- `FFBBP.FixedPeriodicWordExample.rowMasses`
- `FFBBP.FixedPeriodicWordExample.singleProbabilities`
- `FFBBP.FixedPeriodicWordExample.pairProbabilities`
- `FFBBP.FixedPeriodicWordExample.triple000Probabilities`
- `FFBBP.FixedPeriodicWordExample.triple000Different`

Six fixed law definitions and five named theorem candidates are appended in the root source. One new standalone textbook arithmetic regression method is appended to the existing test class. The exact new method was run in isolation under Python 3.13.5: one test passed with no errors or failures. The 1196-byte local method SHA-256 is `21d26c79f8370bfe865c92b6260c1527e85ff4b45acf68a695af82a2c2ab68f1`; its FNV-1a 64-bit checksum `555cc790eef14da4` and length match the appended source text. This is a local check of the new method, not a local execution of the full suite.

Static source comparison confirms that removing the appended source and audit entries recovers the original root, workflow and Python test source byte-for-byte. The root and workflow inventories agree in order, and all 794 prior named reports and 111 prior methods remain listed. No change to theorem statements, dependencies, frozen RC1, historical evidence or acceptance policy.

## Acceptance

Required: native compilation, 799 exact ordered empty-axiom reports, all 112 regression methods, preservation of the 794-report prefix, matching dependency pins and tested tree, evidence archive verification and final main replay/reconciliation. Local Lean/Lake/Elan are unavailable; GitHub DNS resolution also fails locally. No new Lean declaration is accepted until CI passes. The previously accepted baseline remains 794 reports, 111 methods and 196 native build jobs. This separate candidate does not enlarge the historical twelve-group closure and does not discharge independent review or structural/analytical obligations.

**Status: candidate submitted; native verification pending.**
