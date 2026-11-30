# Batch 10C — arbitrary-sample Bernoulli moments and empirical variance

Date: 2026-11-30. Candidate from [accepted and replayed Batch 10B baseline](https://github.com/HMarcusWH/FFBBP/commit/553de923f26c87958bfa7a08f8d0244b9b6a402d), following [10C plan](BATCH10C_PLAN.md). All 146 previous audit names, 39 test methods, accepted modules, lockfile, toolchain and frozen RC1 are preserved.

## Implementation and candidate proof map

FFBBP/Foundations/SamplingMoments.lean imports FiniteMoments.lean and SamplingArithmetic.lean. It constructs independent sums by the actual accepted product and pushforward definitions. Bernoulli weights p,q are natural numbers with p+q>0. Recursive word and count laws preserve every weighted atom occurrence; the word experiment stores the newest symbol first. The proof targets apply to arbitrary finite natural-coordinate laws and arbitrary n, not just fixed examples.

| Obligation | Candidate names in FFBBP.SamplingMoments | Scope |
| --- | --- | --- |
| C01 | bernoulliMass, bernoulliSuccess, bernoulliFailure, bernoulliParameterBounds, bernoulliSupport | Positive normalized Bernoulli law, exact probabilities and support. |
| C02 | sampleBase, sampleMassPositive, sampleMassSucc, sampleMassPower, sampleCountSupport | Recursive independent count law, valid zero-trial atom, positivity, mass power and bounded coordinates. |
| C03 | sampleWordSupport, sampleWordCountAtoms, sampleWordCountAgreement | Full binary word law, length and binary label support; raw count-pushforward equality and all-event agreement. |
| C04 | sumLawMass, sumLawFirstMoment, sumLawSecondMoment | Mass and both moments of the constructed independent sum. |
| C05 | bernoulliFirstMoment, bernoulliSecondMoment, sampleFirstSucc, sampleSecondSucc, sampleFirstClosed | Increment moments and arbitrary-n raw moment recurrences, closed first-moment identity. |
| C06 | sumLawVarianceNumerator | Raw variance addition from derived moment order, explicit polynomial equalities and exact natural subtraction. |
| C07 | sumLawVariance | Normalized independent-sum variance addition using rational equivalence. |
| C08 | bernoulliVarianceNumerator, bernoulliVariance | Increment variance p*q and normalized p*q/(p+q)^2. |
| C09 | sampleVarianceSucc, sampleVarianceClosed | Arbitrary-n variance recurrence and cross-multiplied closed count-variance identity. |
| C10 | empiricalMeanFormula, empiricalVarianceFormula, zeroTrialsNotEmpirical | For n>0, exact rational empirical mean p/(p+q) and variance p*q/(n*(p+q)^2); zero trial normalization excluded. |
| C11 | fairEmpiricalMean, fairEmpiricalVariance, empiricalVarianceZeroSuccess, empiricalVarianceZeroFailure | Fair mean 1/2 and variance 1/(4n); zero variance at either deterministic endpoint. |

The sum moment equations use equivalent commuted products and repeated cross terms. The variance numerator proof uses accepted weightedMomentOrder and exact subtraction, not a variance-addition assumption. Empirical formulas are stated as RatioEq of positive-denominator representatives. The increment and sample variances are existing FiniteLaw.varianceNumerator/coordinateVariance, not independent summary fields.

## Explicit arithmetic support

SamplingArithmetic.lean contains 13 additional named supporting declarations. Symbolic polynomial equalities are authored by a deterministic rewrite generator and emitted as explicit Lean proof steps using constructive distributivity, associativity and commutativity. No runtime generator or new foundational axiom is introduced. This is intentionally a separate module so existing accepted arithmetic and moment modules remain byte-identical. All 13 exposed support declarations are included in the strict audit:

- FFBBP.SamplingArithmetic.exactDifference
- FFBBP.SamplingArithmetic.squareSum
- FFBBP.SamplingArithmetic.rawSumExpansion
- FFBBP.SamplingArithmetic.varianceSumExpansion
- FFBBP.SamplingArithmetic.firstStepExpand
- FFBBP.SamplingArithmetic.firstStepCollect
- FFBBP.SamplingArithmetic.varianceStepExpand
- FFBBP.SamplingArithmetic.varianceStepCollect
- FFBBP.SamplingArithmetic.empiricalVarianceRegroup
- FFBBP.SamplingArithmetic.empiricalVarianceCollect
- FFBBP.SamplingArithmetic.empiricalMeanCollect
- FFBBP.SamplingArithmetic.fairVarianceCross
- FFBBP.SamplingArithmetic.fairMeanCross

## Verification

Five new exact Fraction tests check arbitrary finite independent-sum moments and variance, small independent binary word enumeration and count support, combinatorial count moments on larger grids, empirical variance including rational rescaling, fair and deterministic endpoints and zero-trial rejection, and a dependence-scope counterexample. These numerical witnesses do not replace the universal Lean propositions.

SUBMITTED — 47 added public theorem candidates, 193 required named empty axiom-dependency reports, 44 Python test methods. All public theorem candidates audited; private proof chains are covered by transitive dependencies of named endpoints. Require native compilation, full named audit, tests, archive integrity and source identity, followed by merge and main replay. No new proof accepted before these gates pass. Original 40-group inventory denominator unchanged. M15.01 general rational finite upgrade is candidate only. General signed and real coordinates, real standard deviation, asymptotics, and conditional total variance (10D) remain outside this submission. No licensing, operational or release change.

## R1 compiler repair — 2026-11-30

[Initial run 46424972395](https://github.com/HMarcusWH/FFBBP/actions/runs/46424972395) passed all 44 Python methods (job 141869481652, Python 3.14.4). Lean job 141869482000 failed at SamplingArithmetic.lean:409:24, with unexpected token 'end' expected ':=', unknown identifier 'exact', invalid calc step, and an unresolved fairMeanCross equality at 398:31. No other compilation failure was reported. The dependent SamplingMoments module was not successfully built and the 193-name axiom audit was skipped. Previously accepted modules compiled.

The [failed-build artifact 15381405485](https://github.com/HMarcusWH/FFBBP/actions/runs/46424972395/artifacts/15381405485) was downloaded and locally inspected. Its 1763-byte archive SHA-256 `df071e5276179d3e2e7809f70a857505c5b919f9ca13d5afd4038de5afa901fd` matches provider; ZIP CRC passed. The archive has exactly two members, since the named audit did not execute:

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-build.log | 3079 | 7453d46da59357c977313937f40981db69a1e63e166d219b6b7cc73ab5f177c6 |

The manifest Git blob matches pinned d0d5afd6f802f8159255011089485e0806a64fc1 (nine packages). Build log Git blob fd4035aefd7f796dba5aa14fae3b730dc75e120a.

R1 replaces only the generated fairMeanCross proof body by a single four-step calc chain: r*2 = r*(1+1) = r*1+r*1 = r+r = 1*(r+r). It uses rfl, existing repairMulAdd/repairAddCongr and Nat.mul_one/Nat.one_mul. The original statement and all other declarations, including the complete SamplingMoments source, are unchanged. Reversing this proof-body substitution recovers the original SamplingArithmetic.lean source. No changes to the earlier 146 declarations, 193-name audit, 44 Python methods, toolchain, lockfile, frozen RC1 or acceptance policy.

**R1 SUBMITTED — fresh native compilation and evidence review pending.** Next inspect any downstream SamplingMoments errors that were masked by the arithmetic build failure. Do not repair speculative issues or relax the gate. Batch 10B remains the accepted baseline until full verification, merge and replay.

## R2 proof-elaboration repair — 2026-11-30

[Run 46426050314](https://github.com/HMarcusWH/FFBBP/actions/runs/46426050314) on R1 head a5651cc7500d8bbfae08e743aacd83ebaf335404 successfully built SamplingArithmetic.lean (2.3 s) and the existing foundational modules. Lean job 141873146125 then failed compiling SamplingMoments.lean at four sites, producing six diagnostics: 55:49 and 84:6 weightedRight application type mismatches; 368:8 mapCompose type mismatch; 408:12 partial Eq.trans application, 407:2 missing succ alternative and 409:6 unexpected '(' (the latter three arise from the same zero-case layout). The 193-name axiom audit was skipped. Python job 141873145622 passed all 44 methods under Python 3.14.4.

[Failed-build artifact 15383036480](https://github.com/HMarcusWH/FFBBP/actions/runs/46426050314/artifacts/15383036480) was downloaded and independently verified in the local container: 2151 bytes, SHA-256 `46538500fb3c3ff41c609fffaf85df6d4139f519eb6fdd0b8a0898e520efd3ff` matches provider; ZIP CRC passed. Both expected members were present; no lean-smoke.log was produced because compilation failed.

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-build.log | 4511 | 60de1729ecc8173e9d272dc3aea2b0540fa29d2a2f087b2e2c0eb6d7690a9788 |

The manifest locally computed Git blob is d0d5afd6f802f8159255011089485e0806a64fc1, matching the pinned nine-package lockfile. Build log Git blob d925c653941a9c902f2d0ff0e2a67cdea30551bf; all six diagnostics and successful SamplingArithmetic build independently confirmed in the archived log.

| Repair | Location in R1 | Change |
| --- | --- | --- |
| R2.01 | sumLawFirstMoment, line 55 | Pass L.atoms, K.atoms and the explicit Nat identity coordinate function to both weighted marginal lemmas. |
| R2.02 | sumLawSecondMoment, lines 82–84 | Pass the same explicit lists and the Nat square function to both weighted marginal lemmas. |
| R2.03 | sampleWordCountAtoms, line 368 | Pass explicitly typed word-count/second-coordinate pair mapping, addition mapping and the product atom list to mapCompose before symmetry. |
| R2.04 | sampleFirstClosed, lines 408–409 | Use a separate zero induction case with explicit reduction to (p+q)*0=(0*p)*1 and a properly indented two-step equality chain. |

All four substitutions are confined to proof bodies; applying their exact inverses reproduces the original SamplingMoments.lean source (Git blob e8bb07147b7d9c39d19ff7a598760c141cbc9746). All 34 sampling theorem statements, 13 arithmetic statements, original 146 named declarations and every prior module remain unchanged. No alteration to the 193-entry audit, 44 Python methods, toolchain, lockfile, frozen RC1 or acceptance policy. No further speculative repair is included.

**R2 SUBMITTED — fresh native compilation, full named audit, regression tests and evidence review pending.** No new mathematical declaration accepted until the gate passes. Batch 10B remains the accepted baseline.

## Observed R2 acceptance and merge — 2026-11-30

**ACCEPTED — all 47 new named declarations, including 13 arithmetic support declarations.** [Run 46431663651](https://github.com/HMarcusWH/FFBBP/actions/runs/46431663651) passed both jobs on candidate head 0ccf2232aaf7efbf0d59ecdbcd076f9c48a558af. Lean job 141892741427: Lean 4.35.0, 171 successful build jobs, 193 distinct expected axiom-free reports, no nonempty axiom reports. Python job 141892741817: 44/44 methods under Python 3.14.4. The previous 146 report lines match the permanent Batch 10B report exactly. R1 and R2 are proof-body repairs only; no theorem weakening, new premises or policy exception.

[Artifact 15384393924](https://github.com/HMarcusWH/FFBBP/actions/runs/46431663651/artifacts/15384393924) downloaded and locally inspected: 5426 bytes, SHA-256 `7e8bed55d1dcd4332ba9debeaf4a4c953801c0caf2ed1fb1dd83421905e54867` matches provider; ZIP CRC passed, three expected members. Locally computed member hashes:

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-smoke.log | 13721 | 7d5874c9a3d8007a2139bf5d9c97a632db41fb52384b14213dca112866039e95 |
| lean-build.log | 19690 | 44e89701661ac37c91b1ded029a9099d750ff7a9b628e0a1ff55dd468aafac0f |

Manifest Git blob d0d5afd6f802f8159255011089485e0806a64fc1 contains nine pinned packages. The exact 193-line report has locally computed Git blob `51b6012ee46438de9be9cd1a7d2be03c6c82a04d`, matching the generated expected audit list and retained at [BATCH10C_R2_AXIOM_REPORT.txt](evidence/BATCH10C_R2_AXIOM_REPORT.txt). Its first 146 lines have Git blob ad866ea04b3856ee077f2cbb6b563a2a988fbfb5, matching Batch 10B. Build log Git blob 5bb56144401b1bebeda8abe8fcdf5b1786e78997; 171 successful jobs.

Tested checkout 9959ed51b9f90dbb48341b607e5b299e596bb1e0, repaired head 0ccf2232aaf7efbf0d59ecdbcd076f9c48a558af, and [PR #8](https://github.com/HMarcusWH/FFBBP/pull/8) merge [4581fa4007a12971b25795f2f8c4f34830f698ce](https://github.com/HMarcusWH/FFBBP/commit/4581fa4007a12971b25795f2f8c4f34830f698ce) share tree `a458b17826b72a63a1c612856fe7acea5a8ebc98`. The actual tested checkout and merge have no file differences. Input identities:

| Path | Git blob |
| --- | --- |
| .github/workflows/mathematics.yml | 0682940a9baac2bfb3384e182d7546f27e4c5c3d |
| FFBBP.lean | 3c98c441b846be2feae730b8bb11265211a3106d |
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
| examples/abstract_counterexamples.py | dff9bccee295cb824c975e8b0bd729b4269e03b6 |
| lake-manifest.json | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lakefile.toml | 327357be180e0cfa63b36fe6e78ad8b1f45f7eb5 |
| lean-toolchain | a6aff065db2882c535684f8c5bcd4f16e9a23915 |

C01–C11 have verified scoped evidence. M15.01 gains the general rational finite sampling theorem, not a real square-root, asymptotic or universal uncertainty-decomposition theorem. The 40-group baseline is unchanged. Extension declarations total 152 (37 + 68 + 47), including support. Post-merge main replay remains a separate check. [Next stage 10D](BATCH10D_PLAN.md) must derive conditional total variance from actual joint weights. No independent review, private-runtime qualification, license or release is established by this acceptance.

## Post-merge native replay — 2026-11-30

[Main push run 46434779761](https://github.com/HMarcusWH/FFBBP/actions/runs/46434779761) on merge commit 4581fa4007a12971b25795f2f8c4f34830f698ce passed both jobs. Lean job 141903723154: 171 successful build jobs, all 193 exact named axiom-free reports, no nonempty axiom reports. Python job 141903723743: 44/44 methods under Python 3.14.4. Hosted report lines exactly match the permanent report.

[Artifact 15385504878](https://github.com/HMarcusWH/FFBBP/actions/runs/46434779761/artifacts/15385504878) was downloaded and locally rehashed in the working container: 5418 bytes, SHA-256 `04bbd51c48ff0648f664ea08f5098f7d933e30a6fcebf4a4e80f6cc13d06206c` matches provider; ZIP CRC passed, three expected members. PR artifact 15384393924 was downloaded again and rehashed in the same execution. Its 5426-byte archive SHA-256 matched provider. Direct comparison of the two archives established byte-identical manifest and compiler-report members.

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-smoke.log | 13721 | 7d5874c9a3d8007a2139bf5d9c97a632db41fb52384b14213dca112866039e95 |
| lean-build.log | 19684 | 17cad375003412678a3bee1fc1268181025e20cb2e6f6cb05f7989b75aada3fb |

Locally computed manifest Git blob d0d5afd6f802f8159255011089485e0806a64fc1 (nine packages); compiler report Git blob 51b6012ee46438de9be9cd1a7d2be03c6c82a04d (193 lines); build log Git blob f5db2ce4154b064b4cf88e610f7ba22f9817f19d. The build log differs from the PR log, as expected. The reconciliation since the merge modified documentation and evidence only. No executable inputs or frozen RC1 changed. 10C closed at scoped mathematical acceptance; repeat hosted verification is not independent third-party reproduction.
