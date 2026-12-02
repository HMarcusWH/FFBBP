# Batch 11D.4b — signed fixed-example covariance assurance

Baseline: 5162e6154f1cdbae7443220fb288e6be1c1ae913; [11D.4a R1](ABSTRACT_BATCH11D4A.md) accepted and replayed, 755 exact named reports, 108 tests, 195 build jobs. This register freezes a candidate, not an acceptance. Scope is limited to the four original public textbook fixtures M04.02 and M16.02 in [FOUNDATIONS](../mathematics/FOUNDATIONS.md); the prior [11D.4 plan](BATCH11D4_PLAN.md) controls.

## Representation review and obligation map

The existing FiniteLaw.Ratio is nonnegative (Nat numerator). Do not modify it or introduce an unrestricted signed-rational type. Select a four-constructor Fixture with the actual previously accepted weighted laws, coordinate scales one or two, and doubled-coordinate multipliers two or one. Define signed integer numerators and positive natural denominators only for these fixed cases. Equality of represented signed quantities uses exact Int cross-multiplication. No integer division, absolute-value replacement or Nat subtraction of the signed moment difference.

| ID | Candidate obligation |
| --- | --- |
| S01 | Reuse the four original laws, prove positive coordinate scale, doubled-scale identity and total mass two. Verify both normalized means are one-half for each fixture. |
| S02 | Compute normalized E[UV] with both scale factors and E[U]E[V] through existing nonnegative Ratio arithmetic; take the signed difference with explicit positive common denominator. |
| S03 | Independently evaluate actual weighted doubled-centered products, prove denominator positive and equal to eight, and preserve the original signed integer sums. |
| S04 | Verify exact cross-multiplication agreement of the centered and moment routes on all four fixtures; check both representations give +1/4, -1/4, 0, -1/4 and preserve signs. |
| S05 | Trace the centered sums directly to the original row lists and invoke the unchanged historical M04.02 and M16.02 count statements. |
| S06 | Two exact Fraction regression methods check the centered-product and raw-moment routes, scaling, mass, means and expected signed values. |

The binary rows are ((0,0),(1,1)) and ((0,1),(1,0)), each with unit weights and scale one. Allocation rows are ((1,1),(1,1)) and ((2,0),(0,2)), with unit weights, scale two, and duplicate rows retained. In each fixture both means are 1/2. Twice a deviation is therefore multiplier times the coordinate label minus one. The signed centered numerator sums weighted products of these integer deviations, and the denominator is actual mass times 2*2 = 8. The moment route separately uses actual weighted nonnegative expectations and positive coordinate scales before forming the signed difference. Its cross-multiplication agreement is an exhaustive four-case proof candidate, not a general covariance identity.

## Frozen candidate inventory

- FFBBP.FixedSignedCovarianceExamples.coordinateScalePositive
- FFBBP.FixedSignedCovarianceExamples.doubledScaleIdentity
- FFBBP.FixedSignedCovarianceExamples.fixtureMass
- FFBBP.FixedSignedCovarianceExamples.commonMeans
- FFBBP.FixedSignedCovarianceExamples.binaryProductMoments
- FFBBP.FixedSignedCovarianceExamples.allocationProductMoments
- FFBBP.FixedSignedCovarianceExamples.meanProductQuarter
- FFBBP.FixedSignedCovarianceExamples.momentDenominatorPositive
- FFBBP.FixedSignedCovarianceExamples.centeredDenominatorPositive
- FFBBP.FixedSignedCovarianceExamples.centeredDenominatorEight
- FFBBP.FixedSignedCovarianceExamples.binaryCenteredNumerators
- FFBBP.FixedSignedCovarianceExamples.allocationCenteredNumerators
- FFBBP.FixedSignedCovarianceExamples.centeredMomentAgreement
- FFBBP.FixedSignedCovarianceExamples.binaryCovarianceValues
- FFBBP.FixedSignedCovarianceExamples.allocationCovarianceValues
- FFBBP.FixedSignedCovarianceExamples.binaryMomentCovarianceValues
- FFBBP.FixedSignedCovarianceExamples.allocationMomentCovarianceValues
- FFBBP.FixedSignedCovarianceExamples.covarianceSigns
- FFBBP.FixedSignedCovarianceExamples.binaryHistoricalCentered
- FFBBP.FixedSignedCovarianceExamples.allocationHistoricalCentered
- FFBBP.FixedSignedCovarianceExamples.binaryHistoricalNormalization
- FFBBP.FixedSignedCovarianceExamples.allocationHistoricalNormalization

22 new named theorem candidates, including four historical correspondence candidates, and two new regression methods. Require 777 exact ordered empty-axiom reports, 110 tests, native build, archive SHA-256/CRC, exact 755-report prefix and unchanged manifest/toolchain, tested/merged tree identity, main replay and acceptance reconciliation. Retain all failed evidence. Do not append audit commands outside namespace FFBBP; static preflight must check the final namespace boundary, unique ordered inventory and preservation of old audit entries. No changes to original theorem statements or prior tests.

Only if accepted and replayed may the two partial M04.02/M16.02 groups be upgraded within the fixed-example scope, reaching 11/12. M05.03 parameterized normalization, other statement reviews, Batch 12 structural closure, analytical extensions, independent review and release authorization remain separate. No general signed library, covariance theorem, inference, optimization or deployment scope is introduced.

## Native acceptance and main replay — 2026-12-02

**ACCEPTED AND MERGED; MAIN REPLAY PASSED**, within the four original textbook covariance fixtures only. Candidate e8556c4f9910ec37e2aa4f13cca25aa2fe58625d; [PR CI 46890768482](https://github.com/HMarcusWH/FFBBP/actions/runs/46890768482), Lean job 143493933829 and Python job 143493932830: 777 exact named empty-axiom reports, 110 tests (1.165 s), 196 build jobs, new module 564 ms with no new-module warnings. [PR #23](https://github.com/HMarcusWH/FFBBP/pull/23) merged at 79ff9458f0c6cf547b19f36c9492ed6b2b437370. Candidate, tested checkout d620e82d32a872c6045c0f653047579275d520e8 and merge share tree 99e7306a0c56c6563b78a8b830ca0f6d2c3b85e5. [Main replay 46905432275](https://github.com/HMarcusWH/FFBBP/actions/runs/46905432275), Lean job 143546185682 and Python job 143546184904: 777/777, 110/110 (0.976 s), 196 jobs, new module 757 ms with no new-module warnings. Both ordered passes of the compiler report agree with the exact source inventory; no nonempty reports.

Three ZIP archives were downloaded and independently verified in this reconciliation using Python hashlib and zipfile: provider SHA-256 values match, CRC checks pass, and all contain exactly the expected three members. All manifests are byte-identical. PR and main reports are byte-identical, and the 755-line prior report is their exact byte prefix.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [Prior main 15558743672](https://github.com/HMarcusWH/FFBBP/actions/runs/46777101624/artifacts/15558743672) | 16148 | fc762d241295dcda1bd9fe99f61ee4ad751f108a8ba4b2266374ed3d006d4b02 |
| [PR 15612880081](https://github.com/HMarcusWH/FFBBP/actions/runs/46890768482/artifacts/15612880081) | 16597 | 4900d0d62eac40e64279b7458facd417f850d94be33ae48f31a7008bf1da4bdf |
| [Main 15616599309](https://github.com/HMarcusWH/FFBBP/actions/runs/46905432275/artifacts/15616599309) | 16592 | 136df09d3d8b6144e7efbf332e4acc94d444e8c94fab4daf8d46cb6db2c04f0b |

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Common manifest | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| Common PR/main smoke report | 59148 | 8ae3b437f15b2bae1518fe73ff59275fd2ac41f4df9aea46faf35ed094b59388 | 0575037790629b1889746bf136f45466dbd2885b |
| PR build log | 91830 | 9ce6a9b280de2955c42404a54102bdc8e7af4fef18e9db0d83b22a875a3010eb | 3fff311240b296cc6db13d714d10656520593910 |
| Main build log | 91826 | 3d11d0e12cc6dbd2d93acf77808d4b8456210e41035eb2c995b346755625a8d8 | fe3c736ca9706c2bd81f9e53923e5bf5d0799670 |

Permanent [777-line report](evidence/BATCH11D4B_AXIOM_REPORT.txt) has blob identity with downloaded report. Raw build logs remain in provider archives subject to retention. No source, dependency, workflow or test modification is made by this documentation/evidence commit.

Totals: forty original declarations, one smoke theorem, 736 extensions, 777 reports and 110 regression methods. All 22 additions accepted within the fixed scope. Eleven of twelve groups accepted and replayed; M05.03 remains partial. No general covariance theorem, unrestricted signed library, independent external review or release authority established.
