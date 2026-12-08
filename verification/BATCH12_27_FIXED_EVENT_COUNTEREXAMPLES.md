# Batch 12.27 — G98–G99 fixed finite event counterexample candidate

Pinned parent: `f6bd525dfb7c477fdbd7cd40738c2e1e48c86792`. Reconciled predecessor: 1,040 exact named empty-axiom reports, 125 regression methods and 207 native build jobs. The [statement assessment](BATCH12_27_G98_G99_STATEMENT_PLAN.md) controls this standalone elementary mathematical scope.

## Named candidate inventory

- `FFBBP.FixedEventCounterexamples.labelsDisjoint`
- `FFBBP.FixedEventCounterexamples.labelsDisjointWitness`
- `FFBBP.FixedEventCounterexamples.g98Mass`
- `FFBBP.FixedEventCounterexamples.g98MarginalFailures`
- `FFBBP.FixedEventCounterexamples.g98MarginalSuccesses`
- `FFBBP.FixedEventCounterexamples.g98Intersection`
- `FFBBP.FixedEventCounterexamples.g98UnionAdditive`
- `FFBBP.FixedEventCounterexamples.g98Union`
- `FFBBP.FixedEventCounterexamples.g98Complement`
- `FFBBP.FixedEventCounterexamples.g98JointSuccess`
- `FFBBP.FixedEventCounterexamples.g98BelowTarget`
- `FFBBP.FixedEventCounterexamples.g99Mass`
- `FFBBP.FixedEventCounterexamples.g99LevelPositive`
- `FFBBP.FixedEventCounterexamples.g99InitialLevel`
- `FFBBP.FixedEventCounterexamples.g99FrozenLevels`
- `FFBBP.FixedEventCounterexamples.g99WeightedNumerators`
- `FFBBP.FixedEventCounterexamples.g99UnitMeans`
- `FFBBP.FixedEventCounterexamples.g99InitialNoCrossing`
- `FFBBP.FixedEventCounterexamples.g99CrossingLabels`
- `FFBBP.FixedEventCounterexamples.g99EverCrossingLabel`
- `FFBBP.FixedEventCounterexamples.g99InitialCrossingProbability`
- `FFBBP.FixedEventCounterexamples.g99IndividualCrossings`
- `FFBBP.FixedEventCounterexamples.g99EverCrossingProbability`
- `FFBBP.FixedEventCounterexamples.g99IndividualBelowTarget`
- `FFBBP.FixedEventCounterexamples.g99FrozenDisjoint`
- `FFBBP.FixedEventCounterexamples.g99WinnerCases`
- `FFBBP.FixedEventCounterexamples.g99TieEqual`
- `FFBBP.FixedEventCounterexamples.g99ReportedUnion`
- `FFBBP.FixedEventCounterexamples.g99ReportedUnionAdditive`
- `FFBBP.FixedEventCounterexamples.g99ReportedProbability`
- `FFBBP.FixedEventCounterexamples.g99ReportedAboveTarget`
- `FFBBP.FixedEventCounterexamples.g99AverageUnitMean`
- `FFBBP.FixedEventCounterexamples.g99AverageBelowThreshold`
- `FFBBP.FixedEventCounterexamples.g99AverageNoCrossing`
- `FFBBP.FixedEventCounterexamples.g99AverageCrossingProbability`

The module formalizes two closed weighted-law counterexamples from the reviewed statement assessment. All actual event probabilities are cross-multiplied rational relations; the two strict comparisons are explicit numerator/denominator inequalities. G98 uses the positive three-atom law with weights 1,1,18, proves the individual 1/20 failure probabilities, the disjoint union and its complement, and the strict joint-success shortfall. Disjoint additivity and complement accounting reuse the accepted FiniteLaw lemmas. G99 uses weights 9,9,182 and the three declared snapshots of the fixed level functions on denominator 191. Positivity, unit means, freeze, individual crossing events and finite-horizon crossing probabilities are separate statements. The fixed comparison selects A on equality, which does not affect the tied reported value. The comparison's crossing predicate is checked pointwise against the union; its actual probability is 9/100, while individual finite-horizon probabilities are 9/200. The equal-average comparison is a separate finite identity with positive denominator 382, unit mean and no crossings. No general martingale, conditional expectation, predictable allocation, sequential confidence construction, empirical validation, inference system or operational claim is advanced. The original source benchmarks were not rerun.

## Regression and static checks

A fresh isolated execution of the appended Python unittest method under Python 3.13.5 completed successfully in approximately 0.0005 seconds. The method independently enumerates the two three-label weighted laws with fractions.Fraction, checks the G98 marginal and joint events, six G99 expert-snapshot cases (18 individual level values), exact expectation and freeze identities, three equal-average snapshots, and the fixed comparison's disjoint-event probability. All assertions passed. Method length 2,881 ASCII bytes; SHA-256 `2b1d4069bd7c0dc97195ffe158d7800f48b816c9803c4e1310cce9966f4f70ef`; FNV-1a 64-bit `92cacf85084a4b5f`. The submitted method matches its byte length and FNV checksum. This is a fixed fixture regression, not a universal proof or full-suite/native run.

The root/workflow named lists agree in order at 1075 names, preserving the 1,040-name prefix from the permanent predecessor report. Removal of the additions and restoration of the count label recover predecessor root, workflow and Python texts exactly. The Python inventory contains 126 methods. The inherited 68-name upstream diagnostic remains unchanged and is not part of the strict gate. No existing proof body, toolchain, dependency lock, historical evidence, publication policy or frozen RC1 was changed. No local Lean or Lake executable is available.

**Native candidate status: pending.** Hosted compilation, all 1075 exact empty-axiom reports, full-suite regression, archive verification, candidate/preview source identity, merge and main replay are required before acceptance. Preserve any failed attempts. Independent reproduction/review, release authorization and broader mathematical obligations remain separate.
