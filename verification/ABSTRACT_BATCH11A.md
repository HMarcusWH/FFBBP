# Batch 11A — constructive normalized finite variation

Date: 2026-11-30. Candidate from [accepted and replayed Batch 10 baseline](https://github.com/HMarcusWH/FFBBP/commit/f89e45908a7c3fdea1bc5fe19f8c633f7d3d4d8d), following [Batch 11 plan](BATCH11_PLAN.md). All 306 previously accepted named reports, 54 prior Python methods, existing modules, pinned toolchain/lockfile and frozen RC1 are preserved.

## Representation and scope

FiniteSupport.lean recursively inserts distinct labels from actual raw lists and proves exact occurrence, coverage and distinctness. It uses a label-indexed common support list with two derived count functions rather than a separately stored triple list: each count is the actual atom mass times the other law's positive total. The representation is tied to actual laws by the aggregateWeighted, aggregateMass and aggregateEvent theorems; repeated labels and zero-weight rows are retained and cannot introduce double-counting.

FiniteVariation.lean defines TV as the normalized sum of positive count differences. It derives balance of positive and negative differences from equal total masses and half-L1 equivalence. The event witness compares the two actual per-label counts; universal event bounds and attainment are explicit. The bounded-expectation statements use nonnegative natural test functions divided by a positive common scale c; the more general support-local version requires a bound on the actual distinct covering support.

VariationProperties.lean provides cross-multiplied rational addition/order arithmetic, derives TV symmetry, least uniform event bound, zero iff LawAgree, triangle and deterministic pushforward contraction, and bounded-expectation agreement. Representation congruence is in terms of actual event-law agreement, including explicit rescaling, adjacent head splitting, head swapping and zero-weight head padding. A full permutation relation and general unbounded expectation congruence are not separately asserted. All quantities are abstract finite mathematical laws; no real/measure-theoretic, product-distance, decision-system or operational result is asserted.

| Obligation | Candidate theorem names (namespace shown) | Scope |
| --- | --- | --- |
| A01 | FiniteSupport: insertOccurs, insertDistinct, supportDistinct, supportExact, inputAppend, commonSupportDistinct, commonSupportExact, commonSupportCoversLeft, commonSupportCoversRight, absentAtomCount | Distinct complete support from actual raw lists, including absent labels. |
| A02 | FiniteSupport: atomProbabilityCount, sumOnCongr, sumOnLe, sumOnAdd, sumOnMulRight, sumOnMulLeft, sumOnZero, singleContribution, aggregateWeighted, aggregateMass, aggregateEvent, commonDenPositive, commonCountMass, commonCountWeighted, commonCountEvent, commonSupportMasses | Exact weighted sums and common mass normalization, not assumed vectors. |
| A03 | FiniteVariation: pointBalance, pointUpper, excessBalance, excessBound, l1Excess, l1Balanced, commonCountsBalanced | Exact nonnegative difference accounting and equal positive/negative sums. |
| A04 | FiniteVariation: variationOnHalfL1, variationHalfL1, variationOnNonnegative, variationOnUnitBound, variationOnSymmetry | Actual normalized TV and half-L1 equivalence for complete distinct supports. |
| A05 | FiniteVariation: eventScoreAgreement, eventUpperOn, eventUpper, positiveEventPoint, positiveEventCounts, eventAttainmentOn, eventAttainment | Universal event bounds and comparison-event attainment. |
| A06 | FiniteVariation: weightedExcessBound, scoreOnAgreement, boundedExpectationOn, boundedExpectation | Bounded natural score normalized at c>0; proof allows support-local bound. |
| A04 | VariationProperties: variationSymmetry, variationNonnegative, variationUnitBound, variationReflexive | Normalized TV symmetry, nonnegativity, unit bound and reflexivity. |
| A05 | VariationProperties: variationOnIndependent, eventLower, eventTwoSided, variationLeast, variationCharacterization, variationZeroOfAgreement, agreementOfVariationZero, variationZeroIff | Support independence, two-sided event characterization, zero iff event-law agreement. |
| A06 | VariationProperties: boundedExpectationBoth, indicatorAttainment | Both score directions and attaining indicator. |
| A07 | VariationProperties: ratioAddLE, ratioAddComm, ratioAddAssoc, ratioAddCancelLeft, boundedExpectationAgreement, variationTriangle, variationPushforward | Audited order arithmetic, bounded expectation agreement, triangle and deterministic pushforward contraction. |
| A08 | VariationProperties: variationCongr, variationRescale, splitHeadVariation, zeroPadAgreement, zeroPadVariation, swapHeadAgreement, swapHeadVariation, toyOverlapVariation, toyDisjointVariation, toyEquivalentVariation | LawAgree congruence; explicit positive rescaling, head split, head swap, zero padding and closed examples. General raw list permutation not separately formalized. |

## Regression contract

Six new exact Fraction tests compare recursive support and count accounting against direct filtering and dictionary aggregation, both difference sums and half-L1, exhaustive small Boolean events and indicator witness, bounded score grids, triangle and common deterministic pushforward, and representation invariance with overlapping/disjoint/equivalent toy distributions. Small finite numerical witnesses do not establish the universal Lean propositions.

## Disposition

SUBMITTED — 80 new public theorem candidates (FiniteSupport: 26; FiniteVariation: 23; VariationProperties: 31), 386 total required exact zero-axiom reports, 60 Python test methods. A01–A08 have source candidates, not accepted proofs. All public theorem candidates and exposed support lemmas are explicitly listed in the strict audit. Native compilation, complete audit, regression, archive verification, tested source identity, merge and main replay are required. No local native Lean verification is claimed. Original 40-group inventory denominator unchanged. Batch 11B–D, full permutation and unbounded-expectation bridges where needed, analytical and independent review, rights and release decisions remain outstanding. No private implementation or operational changes.
