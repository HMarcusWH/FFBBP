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
