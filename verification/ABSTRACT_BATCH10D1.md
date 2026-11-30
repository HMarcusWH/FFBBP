# Batch 10D.1 — conditional groups from actual finite joint weights

Date: 2026-11-30. Candidate from [accepted and replayed Batch 10C baseline](https://github.com/HMarcusWH/FFBBP/commit/7224544fc50e3c684fd44918bec6b0d6af6c9b08), following the [Batch 10D plan](BATCH10D_PLAN.md) and its explicit two-stage implementation split. All 193 previous audit names, 44 prior test methods, accepted modules, lockfile, toolchain and frozen RC1 are preserved.

## Representation and scope

The new ConditionalGroups.lean module takes a weighted list of actual joint atoms ((g,x),w) with g of arbitrary type G carrying DecidableEq and x,w natural. Groups contain the actual weighted outcome rows, not independent moment summaries. Recursive insertion from the right preserves per-key input row order. The independent filtered-list specification checks all labels, including absent labels; the grouped list has unique keys and no empty groups. Repeated labels and zero-weight rows are allowed. The positive group Law Nat is recovered by key, and the per-key occurrence theorem ties that lookup to each actual group in the partition.

| Obligation | Candidate names in FFBBP.ConditionalGroups | Exact intended scope |
| --- | --- | --- |
| D01 | insertAbsent, insertUnique, groupedUnique, insertNonempty, groupedNonempty, lookupInsert, lookupGrouped, lookupAbsent, lookupOccurrence, groupedOccurrenceRows | Recursive insertion from actual joint rows; unique keys, nonempty groups, exact per-key ordered rows, absence and occurrence accounting. DecidableEq G is explicit. |
| D02 | groupWeightedInsert, groupWeightedAccounting, selectedRowsWeighted, lookupWeightedRestriction, lookupEventCount | Partition of every nonnegative natural weighted sum and exact per-key restriction and Boolean event counts. Direct proof from rows, not an assumed implication from LawAgree. |
| D03 | groupMassWeightedOne, groupMassAccounting, groupFirstAccounting, groupSecondAccounting, lookupMass, weightedAllZero, zeroMassMoments | Grand and per-key mass and moment identities; zero-weight raw lists have zero weighted sums, first/second moments and variance numerator. |
| D04 | groupPositiveIff, groupNullRejected, groupConditionalMass, groupConditionalAgreement, groupConditionalExpectation, groupLabelProbability, groupWeightSumCommon, groupWeightsNormalize | A positive group normalizes and agrees with the existing joint label-event condition followed by outcome projection; arbitrary natural integrals match; group weight equals label probability, and group weights sum to one. Null-event normalization rejected. |

No positivity assumption on individual raw group rows is made. Only positive group masses construct a normalized conditional law. Normalized group expectations for arbitrary natural coordinate functions are compared directly to the existing condition/pushforward constructor through raw weighted-sum identities; no general LawAgree-to-expectation converse is assumed. The finite sum of normalized group probabilities uses explicit Ratio addition and positive denominators. No classical set enumeration, signed or real coordinate integration, regular conditional distribution or operational work is included.

## Independent tests

Four new exact Fraction/finite-grid methods cover recursive grouping against an independent per-key row filter, total row counts and unique/nonempty keys, arbitrary nonnegative weighted sums, event counts, conditional probabilities and moments under positive-event restriction, null normalization rejection and zero-mass moment identities. The Python insertion helper mirrors the constructive grouping definition; the independent oracles use direct filtering and joint weighted sums. These tests are finite witnesses rather than proofs of the universal Lean statements.

## Disposition

SUBMITTED — 30 new named theorem candidates, 223 required exact empty-axiom reports, 48 Python test methods. Require native compilation, full named audit, regression tests, local artifact verification, tested-tree matching, merge and main replay. All new public theorem candidates included in the exact audit; private helper dependency chains are covered by the named endpoints. No new proof accepted until these gates pass.

This is only the first stage of Batch 10D. D05–D12 (common positive factors, actual conditional-mean law, tower identity, normalized within/between variance, outer-history theorem and boundary mixture) remain separate proof obligations for 10D.2. M06.01 and M06.02 are not yet upgraded to the full finite conditional-total-variance theorem. Original 40-group inventory and publication scope remain unchanged; no license or release granted.

## R1 strict axiom-dependency repair — 2026-11-30

[Initial run 46438052892](https://github.com/HMarcusWH/FFBBP/actions/runs/46438052892) on head 9a121459f88255022f112b01466a04dd31fafbf7 completed 172 Lean build jobs. Python job 141915268787 passed all 48 methods under Python 3.14.4. Lean job 141915268980 produced all 223 named reports, of which 211 were empty-axiom and 12 reported exactly [propext, Quot.sound]. All earlier 193 accepted reports remained exact and empty-axiom. The new group-accounting definitions compiled successfully; the failure was the strict axiom audit, not a compiler error.

[Failed audit artifact 15388127307](https://github.com/HMarcusWH/FFBBP/actions/runs/46438052892/artifacts/15388127307) has provider-reported size 6328 bytes and SHA-256 `75528b4b6ce49c1f7533cacb1a162b51d214cb0407abbce3307c26c0cdbd9aeb`. The complete 223-line failed report was reconstructed exactly from the hosted compiler log in root audit order and retained as [BATCH10D1_INITIAL_AXIOM_REPORT.txt](evidence/BATCH10D1_INITIAL_AXIOM_REPORT.txt), Git blob `669b97e5d9847b0c23dd9295cd03aa01088bb1d6`. Unlike a successful report, it explicitly retains all twelve nonempty dependency lists:

- FFBBP.ConditionalGroups.lookupInsert
- FFBBP.ConditionalGroups.lookupGrouped
- FFBBP.ConditionalGroups.groupedOccurrenceRows
- FFBBP.ConditionalGroups.lookupWeightedRestriction
- FFBBP.ConditionalGroups.lookupEventCount
- FFBBP.ConditionalGroups.lookupMass
- FFBBP.ConditionalGroups.groupPositiveIff
- FFBBP.ConditionalGroups.groupNullRejected
- FFBBP.ConditionalGroups.groupConditionalMass
- FFBBP.ConditionalGroups.groupConditionalAgreement
- FFBBP.ConditionalGroups.groupConditionalExpectation
- FFBBP.ConditionalGroups.groupLabelProbability

The earliest affected declaration is lookupInsert; the remaining eleven depend directly or transitively on it. Its four simp only invocations are the suspected origin of the dependencies. R1 retains the original statement, induction, decidable-equality cases and all definitions. Each of the four simplifier calls is replaced by explicit branch equalities using if_pos/if_neg, congrArg, a calc chain, and the original induction hypothesis where applicable. These are explicit proof terms, with no simplifier or propositional-equivalence rewrite. Reversing the four exact substitutions reproduces original ConditionalGroups.lean Git blob d292dfda91d27847742f4699c4b4d8bdfccdfe03. All 30 new theorem names and statements, every other proof body, all accepted modules, root audit list, workflow, Python methods, toolchain, lockfile and frozen RC1 are unchanged.

**R1 SUBMITTED — require fresh compilation and all 223 named axiom-free reports and 48 regression methods.** The suspected dependency source is not confirmed until the repaired audit passes. No new theorem acceptance, policy exception or merge authorized by this record.
