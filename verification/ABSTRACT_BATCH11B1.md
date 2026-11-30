# Batch 11B.1 — independent-product and finite-word variation

Date: 2026-11-30. Candidate from [accepted and replayed Batch 11A baseline](https://github.com/HMarcusWH/FFBBP/commit/0ad157103c890eeba83efbc00f7d575a37fbf179), following [Batch 11B plan](BATCH11B_PLAN.md). All 386 prior named reports, 60 prior test methods, existing modules, pinned toolchain/lockfile and frozen RC1 are preserved.

## Representation and scope

ProductVariation.lean derives arbitrary Boolean event sections from actual productAtoms, first by row recursion and then by a constructive interchange of the two finite sums. The bounded scores are actual section counts; their positive denominators and bounds follow from the independent product construction and eventCountBounds. The common-factor equality uses the normalized event characterization for the upper bound and the accepted product marginal for the reverse. The general two-factor additive bound uses the actual intermediate product.

WordVariation.lean constructs generic finite iidWordLaw by prepending the new independent symbol through the accepted product/pushforward operators. It derives mass and word-length accounting and the natural-multiple TV bound by induction from the general two-factor inequality. It proves raw atom agreement with sampleWordLaw and the count coarsening bound through the accepted sampleWordCountAgreement. The upper bound n*TV may exceed one; the unit bound is separate.

BernoulliVariation.lean separates the exact two-point and all-zero-word specialization from the generic proof layer. It derives normalized one-draw TV from actual [0,1] support and cross-scaled counts, constructs the equal-total midpoint grid with derived positivity and proves both sign-to-fair and opposite-sign distances on the larger grid a<=c (thus the M11 range 0<a and 2*a<=c is included). The finite horizon result uses an actual point law, all-zero-word atom-count power, positive actual word mass and zero-endpoint agreement. No asymptotic or analytical limit is claimed.

| Obligation | Candidate theorem names (namespace shown) | Scope |
| --- | --- | --- |
| B01 | ProductVariation: rowEventSection, productEventLeft, sectionSumSwap, productEventRight, productSectionLeft, productSectionRight | Exact arbitrary Boolean event-section counts and normalized bounded scores; both orders. |
| B02 | ProductVariation: productCommonRightUpper, productCommonRight | Common right factor upper bound and equality from actual marginal. |
| B03 | ProductVariation: productCommonLeftUpper, productCommonLeft | Common left factor upper bound and equality from reversed sections and marginal. |
| B04 | ProductVariation: productVariationBound, productVariationUnit, productAgreement | General independent two-factor sum bound, unit bound, product law agreement. |
| B05 | WordVariation: iidWordMassSucc, iidWordMassPower, iidWordMassPositive, wordLengthStep, iidWordLength, iidWordZeroAgreement | Actual recursive generic word laws, normalized mass and all-row length, zero case. |
| B06 | WordVariation: ratioTimesZero, ratioTimesSucc, ratioTimesCongr, ratioTimesLE, iidWordVariationBound, iidWordVariationUnit | Exact rational natural multiples and finite arbitrary-n bound. |
| B07 | WordVariation: iidBernoulliAtoms, iidBernoulliAgreement, bernoulliWordVariationBound, bernoulliCountVariationBound | Existing Bernoulli word/count constructors and pushforward semantics. |
| B07 | BernoulliVariation: twoPointExcess, binarySupportDistinct, bernoulliSupportCovers, bernoulliCommonSuccess, bernoulliDistance, subScaleRight, gapScaleRight, bernoulliEqualMassDistance, gridMassPlus, gridMassMinus, gridDenPositive, gridOppositeDistance, gridPlusFairDistance, gridMinusFairDistance | Actual one-draw distance with arbitrary positive totals and endpoint weights; rational midpoint grid including the original M11 range. |
| B08 | BernoulliVariation: pointVariation, pointAgreementOfFullMass, sampleWordMassPower, zeroWordCountSucc, zeroWordCountPower, wordDenPositive, zeroWordPowerBound, zeroBernoulliPointAgreement, pointWordHorizon, bernoulliHorizon | Actual point law and zero-word atom counts, mass powers and finite full-word horizon; null weight endpoints and n=0 covered. |

## Regression contract

Six new exact Fraction test methods compare arbitrary product event sections against direct Cartesian enumeration, common factors and the general bound against independent dictionary aggregation, generic finite word masses/lengths against independent enumeration, finite word and count coarsening bounds, Bernoulli cross-multiplication/midpoint identities and the exact zero-word horizon on small toy laws including endpoint weights and n=0. Numerical tests are witnesses rather than proofs.

## Disposition

SUBMITTED — 53 new named theorem candidates (ProductVariation: 13; WordVariation: 16; BernoulliVariation: 24), 439 total required exact zero-axiom reports, 66 Python test methods. B01–B08 have source candidates, not accepted proofs. Every new public theorem and exposed material support endpoint is included in the exact audit. A third specialization module separates the Bernoulli/horizon arithmetic from the generic product and word proofs. No local native verification claimed. Native compilation, complete audit, regression, archive verification, tested source identity, merge and main replay are required. The original 40-group historical denominator is unchanged. The stronger overlap/coupling inequality is not claimed. Common stochastic rows B09–B12, decision/risk/coverage interpretations, general analytical limits, independent review, rights and release decisions remain separate. No operational or private implementation changes.
