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

## R1 constructive cancellation repair — 2026-11-30

[Initial run 46456267602](https://github.com/HMarcusWH/FFBBP/actions/runs/46456267602) on head 24ac4a1ecc64e458faeaa05c001d0264f80701f0 completed 178 Lean build jobs. Python job 141979999947 passed all 60 methods under Python 3.14.4. Lean job 141979999207 emitted all 386 named reports: 373 empty-axiom and 13 nonempty, each exactly [propext]. All earlier 306 reports matched their accepted baseline. All three new modules compiled; the strict audit, not compilation or Python regression, failed.

[Failed audit artifact 15395413768](https://github.com/HMarcusWH/FFBBP/actions/runs/46456267602/artifacts/15395413768) was inspected in the local working container using hashlib and zipfile: 9465 bytes, SHA-256 `4ce6a6ac993034476ed1a1738eec19dd16c72be12896eb9d19ba1df52e849ec3`, matching the provider digest; ZIP CRC passed, three expected members.

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-smoke.log | 28093 | ee4ee3b4824fce3ab41fa07da1269d1b629c8e40569792d71950029b38f376bc | f2415a60c02274360f6aede0d073cb0d84143ba4 |
| lean-build.log | 47608 | 06297e4b467381d2c1842c2a29190a4017a89adc4382a229d6c7bcf0649c6cf2 | 0993491c677a79de03ca2c293aab75e670f70e93 |

The first 306 report lines have locally computed Git blob 45078da80e26ef38f2e9f22b226e78dcb86b3212, matching the permanent Batch 10D.2 report. The full report reconstructed from the hosted log in root audit order has the exact same Git blob as the downloaded lean-smoke.log. Retained permanently at [BATCH11A_INITIAL_AXIOM_REPORT.txt](evidence/BATCH11A_INITIAL_AXIOM_REPORT.txt), including all thirteen nonempty reports:

- FFBBP.FiniteVariation.excessBalance
- FFBBP.FiniteVariation.l1Balanced
- FFBBP.FiniteVariation.variationOnHalfL1
- FFBBP.FiniteVariation.variationHalfL1
- FFBBP.FiniteVariation.variationOnSymmetry
- FFBBP.VariationProperties.variationOnIndependent
- FFBBP.VariationProperties.variationSymmetry
- FFBBP.VariationProperties.eventLower
- FFBBP.VariationProperties.eventTwoSided
- FFBBP.VariationProperties.agreementOfVariationZero
- FFBBP.VariationProperties.variationZeroIff
- FFBBP.VariationProperties.boundedExpectationBoth
- FFBBP.VariationProperties.boundedExpectationAgreement

The earliest affected roots are FiniteVariation.excessBalance and VariationProperties.variationOnIndependent. Both use Nat.add_left_cancel directly; their other named dependencies are axiom-free. The remaining affected declarations follow their transitive dependency chains. This pattern implicates the cancellation lemma; the repaired native audit is required to confirm elimination.

R1.01 replaces only the terminal cancellation proof in excessBalance with two explicit equalities derived using the already accepted SamplingArithmetic.exactDifference theorem: from b+x=b+y, derive (b+x)-b=x by reflexivity and (b+x)-b=y by the equality, then compose in the required direction.

R1.02 replaces only the concluding body of variationOnIndependent with explicit common event count b, excess numerators a,c, the equality b+a=b+c and the same two exactDifference applications; ratioByComponents uses the resulting equality a=c and the unchanged common denominator. No new public theorem, axiom, definition, hypothesis, or import. The existing SamplingArithmetic module is reached by the current dependency chain.

Reversing the two exact substitutions recovers the original FiniteVariation.lean blob 14234499f3a984cfcdda70119183232b0f569794 and VariationProperties.lean blob 5f69690ab37c25e028e9630a27283aba5b68c2f2. All 80 new theorem statements, earlier 306 declarations, FiniteSupport, all other accepted modules, root audit list, workflow, Python methods, toolchain, lockfile and frozen RC1 are unchanged.

**R1 SUBMITTED — require fresh native compilation, all 386 exact named empty-axiom reports, and 60 regression methods.** No new mathematical acceptance or policy exception. PR #11 remains draft pending verification.
