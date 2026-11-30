# Batch 10D.2 — constructive finite conditional moments and total variance

Date: 2026-11-30. Candidate from [accepted and replayed 10D.1 baseline](https://github.com/HMarcusWH/FFBBP/commit/cfa5431fcea02bc791ce1e29ce7226aee816af9c), following [the detailed plan](BATCH10D2_PLAN.md). All 223 previously accepted named reports, 48 prior Python methods, existing modules, pinned toolchain/lockfile and frozen RC1 are preserved.

## Representation and scope

ConditionalScales.lean takes actual Group rows from the accepted recursive grouping constructor, replaces zero-mass factors by one and constructs coefficients by products of the other factors (no natural-number division). The conditional-mean law is formed by the actual pairs (K*s,m). Mean terms are independently computed as probability times normalized positive-group conditional mean, or zero for a null group.

ConditionalMoments.lean independently constructs withinRow=(m*K*K)*v and sums it over the paired groups. It uses the accepted weightedMomentOrder and exact subtraction for every actual row and derives both aggregate moment-order premises. The proposed normalized theorem compares the outcome coordinate variance to a fold of actual positive-group conditional variances and the coordinate variance of the actual mean law. All coordinates are nonnegative naturals divided by a common positive natural scale c. Neither variance contribution is defined as a residual.

ConditionalHistory.lean composes actual positive outer conditioning with the group and outcome projection, proves weighted-integral and event agreement with the joint intersection restriction and connects the normalized terms to the positive history law. Null intersections and histories are not normalized. Boundary candidates concern at most one positive group (all other weights zero), deterministic groups ignoring zero-weight rows, and the original equal-weight two-label mixture.

| Obligation | Candidate theorem names (namespace shown) | Scope |
| --- | --- | --- |
| D05 | ConditionalScales: factorPositiveCase, factorZeroCase, factorPositive, commonScalePositive, eraseMultiplyCoeffs, eraseScaledGroups, multiplyCoeffsInvariant, scaledGroupsInvariant, occurrenceInvariant, eraseOccurrence, positiveCoeffMass | Construct positive product-of-other-factor coefficients, erasure and per-occurrence invariant. |
| D06 | ConditionalScales: nullMeanCoordinate, meanAtomsMass, scaledMeanCross, rowMeanRatio, outcomeMass, jointMeanMass, occurrenceConditionalWeighted, occurrenceConditionalMass, occurrenceLabelProbability, occurrenceMeanCoordinate | Construct positive mean-coordinate law and exact conditional weighted-integral/coordinate semantics; zero-mass coordinates are dummies. |
| D07 | ConditionalScales: rowMeanWeighted, meanAtomsFirst, jointMeanFirst, meanTower, meanTermCommon, meanFoldCommon, semanticTower, meanLawSemanticTower | Derive raw tower and normalized tower using independent semantic mean fold. |
| D08 | ConditionalMoments: nullWithinRow, rowSecondSplit, secondSplit, jointSecondSplit, withinMomentOrder, withinDifference | Construct within numerator and derive nonnegative per-row and total second-moment split. |
| D09 | ConditionalMoments: betweenMomentOrder, scaledVarianceIdentity, commonNumeratorDecomposition | Derive both moment-order premises and exact scaled variance numerator decomposition. |
| D10 | ConditionalMoments: ratioByComponents, scaledWithinDenominator, withinTermCommon, withinFoldCommon, commonDenominatorPositive, withinScaleCommon, betweenScaleCommon, totalScaleCommon, conditionalTotalVariance, varianceAtOne, conditionalTotalVarianceNatural, occurrenceConditionalVariance | Independent semantic within fold and actual between law; normalized scaled and unscaled total variance and per-occurrence variance agreement. |
| D11 | ConditionalHistory: historyJointMass, historyProjectedAtoms, historyRestrictionWeighted, historyGroupWeighted, historyGroupMass, historyGroupPositiveIff, historyNullIntersectionRejected, intersectionWeighted, intersectionMass, historyIntersectionAgreement, historyIntersectionExpectation, historyIntersectionVariance, historyGroupProbability, historyTotalVariance, nullHistoryRejected, historyValueTotalVariance | Actual positive outer history and intersection law/weighted moments, conditional group weights and history-value theorem; nulls rejected. |
| D12 | ConditionalHistory: zeroGroupMeanAtoms, oneGroupMeanAtoms, oneAtomVarianceZero, varianceZeroRatio, ratioAddZeroRight, ratioAddZeroLeft, singlePositiveBetweenZero, singlePositiveTotalWithin, concentratedWeighted, concentratedVarianceZero, withinTermZero, deterministicWithinFoldZero, deterministicWithinZero, deterministicTotalBetween, mixtureWithin, mixtureBetween, mixtureTotal | Single-positive-group and deterministic-group boundary theorems, zero-mass cases, original concrete 0/10 mixture. |

## Regression contract

Six new methods use exact Fraction arithmetic, recursive coefficient construction compared with independent products, direct joint-row filters, arbitrary positive common coordinate scales and positive uniform weight scaling, independent centered-square variance oracles, outer history and null intersection fixtures, single positive and deterministic cases, and the original mixture. The general theorems are not inferred from test enumeration.

## Disposition

SUBMITTED — 83 new public theorem candidates (ConditionalScales: 29; ConditionalMoments: 21; ConditionalHistory: 33), 306 total required exact zero-axiom reports, 54 Python test methods. D05–D12 have source candidates, not accepted proofs. All public theorem candidates and exposed support lemmas are explicitly listed in the strict audit. Native compilation, full named audit, regression tests, local artifact verification, tested source identity, merge and main replay are required. No Lean installation is available in the local container, so native elaboration has not been independently checked there. General signed and real coordinates, measure-theoretic conditional expectation, regular conditional distributions and independent third-party review remain outside this submission. M06.01–02 and Batch 10 closure remain conditional on full verification; original 40-group inventory denominator unchanged. No operational, licensing or release change.

## Observed acceptance and merge — 2026-11-30

**ACCEPTED — all 83 new named declarations, D05–D12.** [Run 46449137518](https://github.com/HMarcusWH/FFBBP/actions/runs/46449137518) passed both jobs on candidate head 952fc646471f5cbf0336133e7dbafb15ec5ce1a5. Lean job 141954536362: Lean 4.35.0, 175 successful build jobs, 306 distinct expected axiom-free reports and no nonempty report. Python job 141954535631: 54/54 methods under Python 3.14.4. No compiler or axiom-dependency repair required. The first 223 report lines match the permanent Batch 10D.1 R1 compiler report exactly.

[Artifact 15392599127](https://github.com/HMarcusWH/FFBBP/actions/runs/46449137518/artifacts/15392599127) downloaded and verified using Python hashlib and zipfile in the working container: 7931 bytes, SHA-256 `ff18878f726baa2c3f1964bab622f71d4c133bfba96160bb8338a2d9ff088c62` matches provider; ZIP CRC passed, three expected members. Directly computed identities:

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-smoke.log | 22328 | cc43596b29a5bbc4ee05e04962b93770252e278f1987b0ffb02b741999b94549 | 45078da80e26ef38f2e9f22b226e78dcb86b3212 |
| lean-build.log | 38932 | 9e62ca80a8ff43eb6787c9e4817b3d60357909ef9237d975682e3e7085c42961 | 224cfa680071acd463cc803b636694055fcbba68 |

The manifest contains the nine pinned dependency packages; the complete report contains 306 distinct exact empty-axiom lines. Its first 223 lines have Git blob 63d7f3a29f2fbb42eed364afa94dd120cdfb3b8e, matching the prior accepted report. The generated list from the root source has exactly the same Git blob as the downloaded report. The exact report is retained at [BATCH10D2_AXIOM_REPORT.txt](evidence/BATCH10D2_AXIOM_REPORT.txt). Build log terminates with 175 successful jobs.

Tested checkout ffcd5289162869d7df78507e8be27a7b9ae139c9, candidate head 952fc646471f5cbf0336133e7dbafb15ec5ce1a5, and [PR #10](https://github.com/HMarcusWH/FFBBP/pull/10) merge [b5c1d33cdd8ee18bc81cf6a4e5b08111682a77b4](https://github.com/HMarcusWH/FFBBP/commit/b5c1d33cdd8ee18bc81cf6a4e5b08111682a77b4) share tree `e90b309a8a7b21ad087a65cba47ef8d0d4850883`. Actual tested checkout and merge have no file differences. Input identities:

| Path | Git blob |
| --- | --- |
| .github/workflows/mathematics.yml | e6b522096dfb513b2c74721d60f536f9f2b35ed5 |
| FFBBP.lean | 0631fb2299a4fa32fb334d3cf62e676bb76c62a8 |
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
| FFBBP/Foundations/PrefixLaws.lean | eec550472181163872079f442816c8eb00048ebf |
| FFBBP/Foundations/SamplingArithmetic.lean | 3eb3e44b49f56dd176059f13939b45af0ce27eed |
| FFBBP/Foundations/SamplingMoments.lean | 1398d97a6bf16f24813e91e9faea3ee40e77e918 |
| FFBBP/Foundations/StatisticalLimits.lean | 359838c41381028b0b5b3d38333c09a94d30e901 |
| FFBBP/Foundations/Structural.lean | eea2612c1545242c695249d6da2b517e42672f99 |
| editions/ABSTRACT_MATH_0.1.0_RC1.md | 89375638560b1caa4ad1345d567fcc38a8202d36 |
| examples/abstract_counterexamples.py | 33dda1daadabeeb0ea28a08c5df1c7d0215f2560 |
| lake-manifest.json | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lakefile.toml | 327357be180e0cfa63b36fe6e78ad8b1f45f7eb5 |
| lean-toolchain | a6aff065db2882c535684f8c5bcd4f16e9a23915 |

D05–D12 have verified scoped evidence. M06.01 gains the finite rational tower and conditional-total-variance identity with actual positive-history and intersection-law semantics, and M06.02 gains the actual normalized 0/10 mixture within=0, between=25 and total=25. Both variance terms are independently defined. The 40-group original denominator is unchanged; 265 extension declarations plus forty original mathematical declarations and one smoke theorem make 306 named reports. Batch 10's planned finite bridge is implemented, verified and merged within this scope; its final main replay remains pending. General signed and real coordinates, measure-theoretic conditional expectation, regular conditional distributions, real/analytic limits and independent review remain outside acceptance. No private operational build, licensing or release authorized. Nonblocking module-system, Node.js and if_pos/if_neg/dif_pos/dif_neg deprecations are separate maintenance work.

## Post-merge native replay — 2026-11-30

[Main push run 46451137144](https://github.com/HMarcusWH/FFBBP/actions/runs/46451137144) on merge b5c1d33cdd8ee18bc81cf6a4e5b08111682a77b4 passed both jobs. Lean job 141961686261: 175 successful build jobs, 306 exact named axiom-free reports matching the permanent report. Python job 141961685240: 54/54 methods under Python 3.14.4.

[Artifact 15393793817](https://github.com/HMarcusWH/FFBBP/actions/runs/46451137144/artifacts/15393793817) was downloaded and locally rehashed using hashlib and zipfile: 7932 bytes, SHA-256 `4b7cda340e10bdb6630a3cce9203035d6307347f13127f3e7bf14677c50fe90d`, matching provider; ZIP CRC passed. PR artifact 15392599127 was downloaded again and rehashed in the same execution (7931 bytes, SHA-256 ff18878f726baa2c3f1964bab622f71d4c133bfba96160bb8338a2d9ff088c62). Both have three expected members; direct byte comparison confirms identical manifest and compiler report.

| Replay member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-smoke.log | 22328 | cc43596b29a5bbc4ee05e04962b93770252e278f1987b0ffb02b741999b94549 | 45078da80e26ef38f2e9f22b226e78dcb86b3212 |
| lean-build.log | 38933 | d683d051dcdbe0a13c1faffd947a693644602345f052fd1c49e5f48b10b8fcad | 610b569aeb69552842ab24af085beb82df922b7f |

Batch 10's planned finite bridge is closed within its scoped mathematical acceptance. No executable input or frozen RC1 changed in reconciliation. Repeated hosted execution is not independent third-party reproduction. Batch 11 remains proposed; no analytical closure or release authorization implied.
