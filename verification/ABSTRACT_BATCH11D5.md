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

## Native acceptance, duplicate CI recovery, and final main reconciliation — 2026-12-03

**ACCEPTED AND MERGED; MAIN REPLAY PASSED; EVIDENCE RECONCILED**, solely for the original M05.03 three-element rational textbook family. Repaired candidate `637fcc8f1109a25af5b513ea1d884d8cad4d197d`. The one-expression substitution of the previously audited constructive associativity lemma removed the only nonempty axiom report; no theorem statement, regression, dependency or audit threshold was modified by R1.

CI registration was initially delayed. PR #24 was closed and reopened, and a fresh verification branch and [PR #25](https://github.com/HMarcusWH/FFBBP/pull/25) were created at exactly the same repaired commit, without code changes. The underlying trigger delay was not established. Both workflows subsequently completed:

| Run | Lean job | Python job | Exact empty-axiom reports | Tests | Build jobs | Python time |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| [PR #24: 46938789508](https://github.com/HMarcusWH/FFBBP/actions/runs/46938789508) | 143667381245 | 143667381937 | 794 | 111 | 196 | 1.699 s |
| [PR #25: 46939140498](https://github.com/HMarcusWH/FFBBP/actions/runs/46939140498) | 143668637463 | 143668637969 | 794 | 111 | 196 | 1.157 s |
| [Main: 46958713560](https://github.com/HMarcusWH/FFBBP/actions/runs/46958713560) | 143740280273 | 143740281585 | 794 | 111 | 196 | 0.918 s |

[PR #24](https://github.com/HMarcusWH/FFBBP/pull/24) was merged at `516dfb9ae5270684b1932dccde3be46e3bf849bf`. GitHub automatically closed and marked PR #25 merged because the commits were identical; there was no separate second merge. Candidate, tested PR #24 checkout `57ef937ae9a0d9c31fce9dbc7a21d9d83f7d9edc`, tested PR #25 checkout `3e425af525e484abd637d3e0f6f02c3dac4ba9aa`, and actual merge all have tree `cd4d1ec013fcb5a7dfe5373c2977790888fd1c21`. Both ordered report passes in each successful run match the 794-name source and workflow inventory. There are zero nonempty reports. The pre-existing module-system warning remains separate maintenance work.

Five downloaded archives were directly checked using Python hashlib and zipfile: each byte size and SHA-256 matches provider metadata, each CRC check passes, and each contains exactly lake-manifest.json, lean-smoke.log and lean-build.log. All five manifest members are byte-identical. The three successful smoke reports are byte-identical, with the previous 777-line report as their exact byte prefix. Comparing the complete initial failed report to the successful report yields precisely one changed line (781), from the `beforeTV` nonempty [propext] report to its empty-axiom report.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| [Prior main 15616599309](https://github.com/HMarcusWH/FFBBP/actions/runs/46905432275/artifacts/15616599309) | 16592 | 136df09d3d8b6144e7efbf332e4acc94d444e8c94fab4daf8d46cb6db2c04f0b |
| [Initial failed 15623514127](https://github.com/HMarcusWH/FFBBP/actions/runs/46914959047/artifacts/15623514127) | 16888 | 36d02f8441e00c78181f088fb96c7d40c37cca927b0fcb5dd9ac16fbaa067b30 |
| [PR #24 R1 15638072535](https://github.com/HMarcusWH/FFBBP/actions/runs/46938789508/artifacts/15638072535) | 16869 | 062a858d04400918bdaa72007cb28a96c6024c387d7ce9593e3803a9ea0ae173 |
| [PR #25 R1 15639919424](https://github.com/HMarcusWH/FFBBP/actions/runs/46939140498/artifacts/15639919424) | 16857 | 03b9e7b26a6711d3f6153fef01db131444bfbf00c8706bc3d111f55caa43481b |
| [Main 15647172166](https://github.com/HMarcusWH/FFBBP/actions/runs/46958713560/artifacts/15647172166) | 16875 | 590a009978db2516f0c77c84e9e6db7f8853fd648537226fc803352354435a5d |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common manifest | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| Prior smoke report | 59148 | 8ae3b437f15b2bae1518fe73ff59275fd2ac41f4df9aea46faf35ed094b59388 | 0575037790629b1889746bf136f45466dbd2885b |
| Initial failed smoke report | 60609 | c644a8404223bab2a7fcdbb387a4d60517af11a3c65196711474f2de6a635fe9 | 9ac6b9438afeca383ce27f9d315b0a158fcb728f |
| Common successful smoke report | 60610 | 7883cf42abb0ca531473a9b47103c4ada0e36189ddea3492f1bd5176efdd5c18 | 3d6887d831d89dbc7aecc5d12d4e97d4e6a055cf |
| Prior main build log | 91826 | 3d11d0e12cc6dbd2d93acf77808d4b8456210e41035eb2c995b346755625a8d8 | fe3c736ca9706c2bd81f9e53923e5bf5d0799670 |
| Initial failed build log | 93861 | 72b3ad5032759823bde6c83628bbc74b9911c3194fb93322e6d1b30584faf98e | 6cdc94a886bd989cca62129cb0a82ddab601ae0c |
| PR #24 R1 build log | 93875 | 8728969f74698c63de33c468a42b4f69123027ad2ca98c1c75f7d71e681aa11b | defdc2ac51d2008a0288bbb3c20d698334ad3907 |
| PR #25 R1 build log | 93861 | 99467cbd9479dccf4a927cc47955f1d71b48c1f4248d58a05029fb476b304863 | 77d473751b688d7ab49847839e5264c36226e6bb |
| Main build log | 93875 | 7cc4cc9c95407b8a39192398940eb0b7aaec07d93aed1b740a922de3b2e75419 | 1e4cc6370ea9bb25b7f70dcc41a8bd73be040a40 |

The permanent [794-line successful report](evidence/BATCH11D5_AXIOM_REPORT.txt) has verified Git blob identity with the downloaded successful archive member. The [initial failed report](evidence/BATCH11D5_INITIAL_AXIOM_REPORT.txt) retains its original verified blob. Raw build logs remain in the provider archives, subject to their retention periods. Tested root blob 8691c52e51cde0f72de98aeb5ca8b93e3ebec3ca; tested Python blob e3d5d7528b51cf224d5511f4cfab49aeec50c0f8. Manifest, Lean toolchain and Lake project inputs retain blobs d0d5afd6f802f8159255011089485e0806a64fc1, a6aff065db2882c535684f8c5bcd4f16e9a23915 and 327357be180e0cfa63b36fe6e78ad8b1f45f7eb5. No mathematical source, workflow, dependency or regression change is made by this final documentation/evidence commit.

Totals: forty original scoped declarations, one smoke theorem, 753 extension declarations, 794 exact named empty-axiom reports and 111 regression methods. All 17 new declarations accepted within the specified rational textbook example. The existing twelve-group fixed-example register has 12/12 accepted finite-rational cores or interpretations; no claim of completion of all forty full statements or the complete FFBBP project. No independent third-party mathematical review, general analytical extension, release approval or operational validation follows from these repeat hosted checks.
