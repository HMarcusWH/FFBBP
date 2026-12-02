# Batch 11D.5 — original three-element rational textbook example

Baseline: 6aa8c8b0f57648e1b571d1f0077cdb7c5f38a159; [11D.4b](ABSTRACT_BATCH11D4B.md) accepted and replayed, 777 reports, 110 tests, 196 build jobs. Eleven of twelve reviewed groups accepted. This register freezes a candidate, not an acceptance. The intended claim is only the original M05.03 three-outcome example for natural d,e with 0<e<d, i.e. rational epsilon=e/d. Source: [FOUNDATIONS](../mathematics/FOUNDATIONS.md), unchanged AbstractExamples.m05_conditioningAmplification, accepted fixed witness and existing indexed finite-law and half-L1 statements.

## Statement-level review

| ID | Candidate obligation |
| --- | --- |
| T01 | Actual three fixed labeled rows as functions of d,e, including zeros; total mass d on each side, derived from the historical mass identity. |
| T02 | Original L1 count 2e, invoking the original historical statement; normalized TV exactly e/d through the already accepted indexed-pair theorem. |
| T03 | Actual event {1,2}, mass e on each side, positive conditioning premises, normalized event probability e/d. |
| T04 | Use the existing condition definition; actual restricted rows with mass e; connect to the historical restricted L1 count and show TV one. |
| T05 | Restricted laws agree with distinct unit point laws and assign probability one to the event; original d=4,e=1 witness preserved by direct normalized-law agreement. The e=0 restricted rows cannot constitute a law. |
| T06 | One exact Fraction regression method, eight finite illustrative parameter choices including the previous witness, near-endpoint and non-reduced rational cases. These checks are not a proof over all parameters. |

The full historical theorem already proves the integer count identities. This candidate supplies their narrow normalized finite-rational interpretation through existing definitions, not a new inference algorithm. The source addition is root-level to invoke the original historical statements without circular module imports. No new standalone module or dependency. Nothing outside these two three-row laws and their specified event is added. Real epsilon, general conditional measures, conditioning stability, and all other analytical or applied claims remain outside the scope.

## Frozen candidate inventory

- FFBBP.ThreeElementConditioningExample.originalMasses
- FFBBP.ThreeElementConditioningExample.originalRows
- FFBBP.ThreeElementConditioningExample.beforeL1
- FFBBP.ThreeElementConditioningExample.beforeTV
- FFBBP.ThreeElementConditioningExample.eventCounts
- FFBBP.ThreeElementConditioningExample.eventPositiveP
- FFBBP.ThreeElementConditioningExample.eventPositiveQ
- FFBBP.ThreeElementConditioningExample.eventProbabilities
- FFBBP.ThreeElementConditioningExample.restrictedRows
- FFBBP.ThreeElementConditioningExample.restrictedMasses
- FFBBP.ThreeElementConditioningExample.restrictedPairMasses
- FFBBP.ThreeElementConditioningExample.restrictedL1
- FFBBP.ThreeElementConditioningExample.conditionedPointAgreement
- FFBBP.ThreeElementConditioningExample.afterTV
- FFBBP.ThreeElementConditioningExample.conditionedEventProbabilities
- FFBBP.ThreeElementConditioningExample.fixedWitnessAgreement
- FFBBP.ThreeElementConditioningExample.nullBoundary

17 new named theorem candidates, one regression method, 794 required ordered exact empty-axiom reports, 111 tests. Require native compilation, pinned manifest/toolchain, retained SHA-256/CRC, exact 777-report prefix, tested/merged tree equality, final main replay and acceptance reconciliation. Prior proof statements and tests preserved byte-for-byte; namespace boundary checked. Retain all failed evidence. No claim is accepted until verified and reconciled. If all obligations pass, twelve of twelve groups have an accepted finite rational core or interpretation; this does not establish all real-valued claims, complete M01–M17, Batch 12 structural closure, independent review or release authorization.

## Initial native attempt — strict axiom failure retained

Candidate `9517ee6ca0a385482639efcf73d1de46788d7e5f`, [run 46914959047](https://github.com/HMarcusWH/FFBBP/actions/runs/46914959047), Lean job 143580293516 and Python job 143580294137. All 196 native build jobs and 111 regression methods passed (1.165 s), but the exact axiom gate rejected one declaration: `FFBBP.ThreeElementConditioningExample.beforeTV` depends on `[propext]`. The other 793 named reports, including all 777 previously accepted reports, are exact empty-axiom reports. The tested checkout be7e2094ff938859a0552d300c6a03f6f80c96ef and candidate share tree 1e734f5ebeccb2d05e48b8a623d37d144b8521fa. No theorem is promoted by the failed run.

[Initial artifact 15623514127](https://github.com/HMarcusWH/FFBBP/actions/runs/46914959047/artifacts/15623514127) was downloaded and independently verified using SHA-256 and ZIP CRC: 16888 bytes, SHA-256 `36d02f8441e00c78181f088fb96c7d40c37cca927b0fcb5dd9ac16fbaa067b30`, all three expected members intact. Manifest: 3123 bytes, SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`, Git blob d0d5afd6f802f8159255011089485e0806a64fc1. Initial smoke report: 60609 bytes, 794 lines, SHA-256 `c644a8404223bab2a7fcdbb387a4d60517af11a3c65196711474f2de6a635fe9`, Git blob 9ac6b9438afeca383ce27f9d315b0a158fcb728f. [Permanent initial failed report](evidence/BATCH11D5_INITIAL_AXIOM_REPORT.txt) reconstructed from exact hosted output and matched to the downloaded member by Git blob identity. Build log: 93861 bytes, SHA-256 `72b3ad5032759823bde6c83628bbc74b9911c3194fb93322e6d1b30584faf98e`, Git blob 6cdc94a886bd989cca62129cb0a82ddab601ae0c; retained in provider archive, subject to retention.

## R1 — proof-only constructive arithmetic substitution

The failing declaration's dependencies include the already accepted indexed-pair theorem, the accepted ratio transitivity lemma, the new axiom-free historical L1 correspondence, multiplication commutativity and a direct use of `Nat.mul_assoc`. The latter is the suspected source of the nonempty axiom report. Replace that final associativity step only with `FiniteLaw.Arithmetic.repairMulAssoc e 2 d`, whose exact empty-axiom report is present in the accepted baseline; the accepted `mulRightSwap` proof also establishes that the commutativity path can be used constructively. No new arithmetic lemma, changed statement, theorem inventory, fixture, test, dependency or relaxed gate. The precise dependency diagnosis is provisional until the new native report is obtained. Static preflight confirmed the source differs at exactly that proof expression and that all 794 ordered names and all 111 regression methods remain unchanged. Require full rerun, archive and tree verification, merge and main replay before acceptance. The 777-report and eleven-of-twelve accepted baseline remains controlling.
