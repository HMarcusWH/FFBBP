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

## Final acceptance — 2026-12-04

[PR #26](https://github.com/HMarcusWH/FFBBP/pull/26) passed [run 47399136527](https://github.com/HMarcusWH/FFBBP/actions/runs/47399136527) and merged at `5224930840bb95d534775da2e81917c014bc4db0`. Candidate 0d1cb32d1d4a507cfba6469c594e9500e25ba638, tested PR checkout 06f767a92d9afacd2661375e4ef8f011d5d23505 and merge share tree `e4543ba583228f6f0f570fca145f965622994901`. [Main replay 47406536785](https://github.com/HMarcusWH/FFBBP/actions/runs/47406536785) passed both jobs: 799 unique named empty-axiom reports (two full ordered passes in Lean job 145298484866), 196 native build jobs, and 112 regression methods (Python job 145298485400, 1.278 s). Existing compiler warnings are retained.

All three original evidence ZIPs were read in the working container, rehashed and CRC checked. Each matched its provider byte length and digest and contained exactly three expected members.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Previous main 15647172166 | 16875 | 590a009978db2516f0c77c84e9e6db7f8853fd648537226fc803352354435a5d |
| PR26 15874374225 | 16913 | acd410a1b2f825b15699823dd4b827a4582ccecedc0bf8bbf4ba2efc3b5e24e9 |
| Main 15880836763 | 16932 | eeeddae70d00d131c86cdc32a256b91b42720d9e350dfeb68df4c47350629204 |

The three manifests are byte-identical (SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`, Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). PR and main reports are byte-identical, 61,015 bytes, SHA-256 `09f5444701d74b45349af7f6673b720a5892827a5c36fe8596aa77fa53d75334`, computed Git blob `72b25e027c895df76e5901b979fc3741e32b5aa6`. The [permanent report](evidence/BATCH12_12_AXIOM_REPORT.txt) preserves all 799 lines and the exact 794-line predecessor byte prefix. All three archived build logs contain the successful 196-job completion. Original 11D.5 report remains untouched.

**Disposition: accepted and replayed for the five exact fixed-example statements.** The finite numerical M02.03 correspondence is supported for the declared six tables and fixed outcomes. This does not establish an arbitrary sequence-law or horizon theorem. Historical twelve-group and nine-group review sets are unchanged. Independent external review and independently controlled native reproduction, library-wide assurance, structural/analytical closure and owner licensing remain outstanding. No new proof or application is added by this reconciliation.
