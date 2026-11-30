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

## Observed R1 acceptance and merge — 2026-11-30

**ACCEPTED — all 80 new named declarations, A01–A08 within the recorded scope.** [Run 46460959023](https://github.com/HMarcusWH/FFBBP/actions/runs/46460959023) passed both jobs on candidate head 73b102906cfd640e79d4d997ec3554dce24e4c0c. Lean job 141996718054: Lean 4.35.0, 178 successful build jobs, 386 distinct exact empty-axiom reports, zero nonempty or missing reports. Python job 141996718490: 60/60 methods under Python 3.14.4. The first 306 report lines match Batch 10D.2 exactly. Both repaired cancellation sites and all eleven affected downstream declarations are axiom-free after R1; all original theorem statements and prior accepted modules preserved.

Initial artifact 15395413768 and R1 [artifact 15398821453](https://github.com/HMarcusWH/FFBBP/actions/runs/46460959023/artifacts/15398821453) were downloaded again and rehashed directly using hashlib and zipfile in the working container during acceptance. Initial archive: 9465 bytes, SHA-256 `4ce6a6ac993034476ed1a1738eec19dd16c72be12896eb9d19ba1df52e849ec3`. R1 archive: 9407 bytes, SHA-256 `c204b4d479bd57b9db9bd3bfef1d5275c92ebcec062af60d92e09455fe92984a`. Both match provider digests and pass ZIP CRC checks; each contains exactly three expected members. Directly computed identities:

| Archive | Member | Bytes | SHA-256 | Git blob |
| --- | --- | ---: | --- | --- |
| Both | lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| Initial | lean-smoke.log | 28093 | ee4ee3b4824fce3ab41fa07da1269d1b629c8e40569792d71950029b38f376bc | f2415a60c02274360f6aede0d073cb0d84143ba4 |
| Initial | lean-build.log | 47608 | 06297e4b467381d2c1842c2a29190a4017a89adc4382a229d6c7bcf0649c6cf2 | 0993491c677a79de03ca2c293aab75e670f70e93 |
| R1 | lean-smoke.log | 28106 | 7690361b4e14ff2a39b8c9f18c0f057d429b9c07df1911996bca3a5814bb78fc | 265a66893a1ced8f5bf96f390ee26158ff6cc0c4 |
| R1 | lean-build.log | 47618 | 63dedb3be51e4781531834e83267baf7d109979a0599c723ea3b659ec245c547 | 322902337436156cce41d2ae21afb7e114d8a09f |

Both archives have 386 distinct report lines; the first 306 lines have Git blob 45078da80e26ef38f2e9f22b226e78dcb86b3212. The pinned manifest contains nine packages. The initial compiler log matches [the permanent failed report](evidence/BATCH11A_INITIAL_AXIOM_REPORT.txt) and contains exactly thirteen nonempty propext reports. The successful compiler report matches the expected list generated from the root source exactly and is permanently retained at [BATCH11A_R1_AXIOM_REPORT.txt](evidence/BATCH11A_R1_AXIOM_REPORT.txt).

Tested checkout 615d6fece75e3b5a3b9d26fcbd001ee706124001, repaired head 73b102906cfd640e79d4d997ec3554dce24e4c0c and [PR #11](https://github.com/HMarcusWH/FFBBP/pull/11) merge [728ab3b15ec3957383b085d9f7c1e711c5506d2f](https://github.com/HMarcusWH/FFBBP/commit/728ab3b15ec3957383b085d9f7c1e711c5506d2f) share tree `ab6f464431e0061fff09cf629511df49e04aa354`. Actual tested checkout and merge have no file differences. Input identities:

| Path | Git blob |
| --- | --- |
| .github/workflows/mathematics.yml | f4ec7663f89f875300a4ef022960faf1d835fa65 |
| FFBBP.lean | 5b9777dad0750d1908323f94ccacbeb3a2a12ade |
| FFBBP/Foundations/ConditionalGroups.lean | 61bcb54362236d0e1e4b41870266ae555b1ea165 |
| FFBBP/Foundations/ConditionalHistory.lean | 778ca9eca570d20d2395c17b4222d22f92919e1d |
| FFBBP/Foundations/ConditionalMoments.lean | 953458e2b5af32c387f2c8d0a35888a16d24e87b |
| FFBBP/Foundations/ConditionalScales.lean | f416248c6e8e7a8ae43882adc6f8d0a312fb3274 |
| FFBBP/Foundations/FiniteArithmetic.lean | 444644b2847d304bbafbd24e2ab0ebf74f617232 |
| FFBBP/Foundations/FiniteConditioning.lean | 04f0e260791015b43cb9aa1bdb2ab11a361c0843 |
| FFBBP/Foundations/FiniteLaw.lean | 9f4f50d48362d373117a52d0f0904508e28a9995 |
| FFBBP/Foundations/FiniteMoments.lean | b32fcd6d3275885222e3a6a265cbe149378f482f |
| FFBBP/Foundations/FiniteProbability.lean | 64abcc74f2d279b0d0017595b8042046a0a22cf9 |
| FFBBP/Foundations/FiniteProducts.lean | 41a6dbf9d827d4af10739c6ce525c633fa880ba2 |
| FFBBP/Foundations/FiniteSupport.lean | eecaf651c790d8998ca7e4fa39e1349fc60870e4 |
| FFBBP/Foundations/FiniteVariation.lean | 0e2ff25dafffde2106610a840d70583eef3a6d3b |
| FFBBP/Foundations/PrefixLaws.lean | eec550472181163872079f442816c8eb00048ebf |
| FFBBP/Foundations/SamplingArithmetic.lean | 3eb3e44b49f56dd176059f13939b45af0ce27eed |
| FFBBP/Foundations/SamplingMoments.lean | 1398d97a6bf16f24813e91e9faea3ee40e77e918 |
| FFBBP/Foundations/StatisticalLimits.lean | 359838c41381028b0b5b3d38333c09a94d30e901 |
| FFBBP/Foundations/Structural.lean | eea2612c1545242c695249d6da2b517e42672f99 |
| FFBBP/Foundations/VariationProperties.lean | 552ee1d1b495431bf798aeab9c4dbd380ca0f615 |
| editions/ABSTRACT_MATH_0.1.0_RC1.md | 89375638560b1caa4ad1345d567fcc38a8202d36 |
| examples/abstract_counterexamples.py | 29fa9ffe5909bbe71b61b282c2768db9cf2e6f3a |
| lake-manifest.json | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lakefile.toml | 327357be180e0cfa63b36fe6e78ad8b1f45f7eb5 |
| lean-toolchain | a6aff065db2882c535684f8c5bcd4f16e9a23915 |

The 80 new declarations establish distinct complete finite support, raw and common-scale mass/weighted-integral accounting, normalized TV and half-L1 identity, event characterization and attaining event, bounded natural-coordinate expectation inequalities, symmetry and triangle, deterministic pushforward contraction, and representation congruence through LawAgree. Explicit raw representation operations cover positive rescaling, head splitting, head swapping and zero-weight padding. Full arbitrary-list permutation and unbounded-expectation congruence are not separately asserted. This discharges the finite bounded-score perturbation inequality needed by M11–M12, and establishes the finite deterministic-map part of M14.01, not the complete decision, stochastic-channel or analytic claims. The original 40-group historical denominator is unchanged; 345 extension declarations plus forty original mathematical declarations and one smoke theorem make 386 named reports. Main replay is pending at acceptance. Nonblocking module-system, Node.js and conditional-expression deprecations remain separate maintenance; no independent third-party checking, real/measure-theoretic extension, private operational work, licensing or release authorization established. See [11B plan](BATCH11B_PLAN.md).

## Post-merge native replay — 2026-11-30

[Main push run 46464478952](https://github.com/HMarcusWH/FFBBP/actions/runs/46464478952) on merge 728ab3b15ec3957383b085d9f7c1e711c5506d2f passed both jobs: 178 Lean build jobs, 386 distinct exact empty-axiom reports, and 60/60 Python 3.14.4 methods. Lean job 142009292119, Python job 142009291480. The exact ordered hosted reports match the permanent report.

[Replay artifact 15400957140](https://github.com/HMarcusWH/FFBBP/actions/runs/46464478952/artifacts/15400957140) downloaded and directly checked using Python hashlib and zipfile: 9406 bytes, SHA-256 a2f4fed66f0332561578a353353967aab849c27fe1b01540708ced51ba3af3e8 matches provider. PR artifact 15398821453 was also downloaded and checked in the same execution: 9407 bytes, SHA-256 c204b4d479bd57b9db9bd3bfef1d5275c92ebcec062af60d92e09455fe92984a. Both ZIP CRC checks passed with the three expected members; the manifest and compiler report are byte-identical across archives.

| Replay member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-smoke.log | 28106 | 7690361b4e14ff2a39b8c9f18c0f057d429b9c07df1911996bca3a5814bb78fc | 265a66893a1ced8f5bf96f390ee26158ff6cc0c4 |
| lean-build.log | 47617 | 52db636b162247eae00fe08db5af1288a2fd0b5979d15215a415533d2dc0d7d6 | fea2aa4abbd09f1fe6fbd8ffe2005b8f73ac5994 |

11A closed within finite rational scope. No executable input or frozen RC1 changed in this reconciliation; repeat hosted verification is not independent third-party checking. Next [11B](BATCH11B_PLAN.md).
