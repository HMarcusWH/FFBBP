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

## Observed R1 acceptance and merge — 2026-11-30

**ACCEPTED — all 30 new named declarations for D01–D04.** [Run 46444182856](https://github.com/HMarcusWH/FFBBP/actions/runs/46444182856) passed both jobs on candidate head 6973a66c7a0d38095e2c4ac86ee111a7a2e030d9. Lean job 141937009922: Lean 4.35.0, 172 successful build jobs, 223 distinct expected axiom-free reports, no nonempty axiom report. Python job 141937011492: 48/48 methods under Python 3.14.4. The first 193 reports match the permanent Batch 10C R2 report exactly. R1 removes the unwanted dependencies from lookupInsert and all eleven downstream declarations without changing any theorem statements or definitions.

Both initial and R1 evidence archives were downloaded and rehashed in the working container during acceptance, with exact provider digest and ZIP CRC checks. Each has exactly lake-manifest.json, lean-smoke.log and lean-build.log. Initial artifact 15388127307: 6328 bytes, SHA-256 75528b4b6ce49c1f7533cacb1a162b51d214cb0407abbce3307c26c0cdbd9aeb; R1 [artifact 15390028405](https://github.com/HMarcusWH/FFBBP/actions/runs/46444182856/artifacts/15390028405): 6277 bytes, SHA-256 f67d24db1fcb548b3e0aa807c9849d366b24c86c4a076d4e989fd6f3d568ea72. Computed member identities:

| Archive | Member | Bytes | SHA-256 | Git blob |
| --- | --- | ---: | --- | --- |
| Both | lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| Initial | lean-smoke.log | 16093 | f0e6ac7fb91a50ee39a90a4abab88ec46346cde6bcd72de353ee8198967acdd5 | 669b97e5d9847b0c23dd9295cd03aa01088bb1d6 |
| Initial | lean-build.log | 27780 | 3771ac7e0e9f808f08f6ba2239c45580940bd19d34ba5cc916fb39c7066974ff | 4ef09d7549a27bd571d4fb35ca2c6a695657aac8 |
| R1 | lean-smoke.log | 15961 | f700f7be43c823d6314ec492e22ca3e7f164de7cc343ec360c7887e226072c33 | 63d7f3a29f2fbb42eed364afa94dd120cdfb3b8e |
| R1 | lean-build.log | 28472 | ec85373d07263d5d14aea11b4846a448fb093f876fc4f18d1a5d5938cb38f383 | 417fe6e8da9bcab8f37987ea1b8aee001c1c2d7d |

The initial archived report exactly matches [the permanent failed report](evidence/BATCH10D1_INITIAL_AXIOM_REPORT.txt). The R1 archive report matches the expected list from the root source exactly (223 lines) and is retained at [BATCH10D1_R1_AXIOM_REPORT.txt](evidence/BATCH10D1_R1_AXIOM_REPORT.txt). The pinned manifest contains nine packages; the first 193 lines of both compiler reports have Git blob 51b6012ee46438de9be9cd1a7d2be03c6c82a04d.

Tested checkout c1c9d505ea9b0971f70a307c341b943dfa18392b, repaired head 6973a66c7a0d38095e2c4ac86ee111a7a2e030d9, and [PR #9](https://github.com/HMarcusWH/FFBBP/pull/9) merge [f87818a7c61b3eb9f9f27efc333a0b838da426ef](https://github.com/HMarcusWH/FFBBP/commit/f87818a7c61b3eb9f9f27efc333a0b838da426ef) share tree `2ae7d9dfb0333ed9a8e4d3e21f575d7497c43d6b`. The actual tested checkout and merge have no file differences. Input identities:

| Path | Git blob |
| --- | --- |
| .github/workflows/mathematics.yml | 496c2a552f3f716d3f1e6303dd08e4ef294f77ac |
| FFBBP.lean | dd0e06ee46e7d0bd64c395e4238750eadc7c0150 |
| FFBBP/Foundations/ConditionalGroups.lean | 61bcb54362236d0e1e4b41870266ae555b1ea165 |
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
| examples/abstract_counterexamples.py | bc76dbee4be49c24e62fa58e2be8823c698999c7 |
| lake-manifest.json | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lakefile.toml | 327357be180e0cfa63b36fe6e78ad8b1f45f7eb5 |
| lean-toolchain | a6aff065db2882c535684f8c5bcd4f16e9a23915 |

D01–D04 have verified scoped evidence. D05–D12 are separate proposed obligations in [the detailed 10D.2 plan](BATCH10D2_PLAN.md), not accepted by this register. The original 40-group denominator is unchanged; 182 extension declarations plus forty original mathematical declarations and one smoke theorem make 223 named reports. M06.01's finite total-variance derivation is still open. Nonblocking maintenance warnings remain for if_pos/if_neg deprecations, old Lean module style and Node.js action runtime migration. No warning-driven refactoring was mixed into the mathematical repair. Main replay is pending at acceptance; no independent third-party reproduction, general measure-theoretic result or release authorization is established.

## Post-merge native replay — 2026-11-30

[Main push run 46445298169](https://github.com/HMarcusWH/FFBBP/actions/runs/46445298169) on merge f87818a7c61b3eb9f9f27efc333a0b838da426ef passed both jobs. Lean job 141940999999: 172 successful build jobs and 223 exact named axiom-free reports, identical to the permanent report. Python job 141941000325: 48/48 methods under Python 3.14.4.

[Artifact 15389859746](https://github.com/HMarcusWH/FFBBP/actions/runs/46445298169/artifacts/15389859746) was downloaded and locally rehashed with Python hashlib and zipfile: 6271 bytes, SHA-256 `35f30da9e2f909a0aeeddc4d9d2567fd1fbe7ac42e804ca90c1a494c71908b94` matches provider; ZIP CRC passed. PR artifact 15390028405 was downloaded again and rehashed in the same execution: 6277 bytes, SHA-256 f67d24db1fcb548b3e0aa807c9849d366b24c86c4a076d4e989fd6f3d568ea72; ZIP CRC passed. Each has exactly three expected members. Direct comparison confirms byte-identical manifest and compiler report.

| Replay member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-smoke.log | 15961 | f700f7be43c823d6314ec492e22ca3e7f164de7cc343ec360c7887e226072c33 | 63d7f3a29f2fbb42eed364afa94dd120cdfb3b8e |
| lean-build.log | 28471 | ba18deded5ed41de8748313020cfcaddaea676089f123b712cd31939ef4e433f | f513cc87db6035ba7b04afda4c9602d793f84464 |

10D.1 closed within its scoped mathematical acceptance. No executable inputs or frozen RC1 changed in reconciliation; repeated hosted execution is not independent third-party reproduction. D05–D12 remain 10D.2 obligations.
