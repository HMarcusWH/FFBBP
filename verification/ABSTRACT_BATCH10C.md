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
