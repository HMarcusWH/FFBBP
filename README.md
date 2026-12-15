# FFBBP

FFBBP is a research runtime for Bayesian inference over physical histories, group structure, shared fields, aggregate counts and observation operators. It combines executable synthetic reference models with a separate mathematical library studying identifiability and the limits of inference. Start with the [current architecture](docs/CURRENT_ARCHITECTURE.md), [mathematical foundations](mathematics/FOUNDATIONS.md) and [51 statement records](verification/register/BATCH12_46_STATEMENT_RECONCILIATION.json).

## DEV61 engineering candidate

[Build the research runtime from the repository root](verification/DEV61_ENGINEERING.md). DEV61 repairs rare count probabilities and rational evidence displays, reconstructs the joint posterior and adds [finite association and smoothing bounds](verification/dev61/BOUNDS.md). Earlier snapshots remain available for reproducing historical results. Independent review and release are open.

### Earlier DEV60 candidate

The [second DEV60 build](verification/DEV60_INTEGRATION.md#checkpoint-accuracy) refuses unresolved count tails and lost path mass before committing a result.

[Review the integrated evidence](verification/DEV60_INTEGRATION.md) or [build the opt-in package](verification/dev60/distribution/README.md). DEV60 adds joint path and smoothing bounds, replayable H/G/C/O projections and exact polynomial moments. It recovers two synthetic H reference suites, checks a native OC-SORT comparator and prepares four independent studies. The [74-requirement matrix](verification/dev60/programme.json) keeps engineering observations separate from qualification. All independent decisions remain open.

## Research runtime and validation

[DEV59](verification/DEV59_VERIFICATION.md) implements the [fourteen-package plan](verification/DEV59_PLAN.md): sharp finite contraction and likelihood-normalization proofs, arbitrary supported finite-history composition, adaptive polynomial integration, multi-epoch certificates, a bounded cache and adaptive budget allocation. Its [58-module mathematical candidate](verification/DEV59_EDITION.md), [numerical evidence](verification/DEV59_NUMERICAL.md), [resource comparisons](verification/DEV59_PERFORMANCE.md), [portability record](verification/DEV59_PORTABILITY.md) and fresh regression campaigns have separate checkers and scopes.

The [historical ledger](verification/evidence/DEV59_REGRESSION.json) reconstructs 7,989 distinct observed passes from 8,028 original identities. The [DEV59 campaign export](verification/evidence/DEV59_CAMPAIGNS.json) records only fresh candidate executions, with missing contexts and original-owner failures retained. See the [current assessment of all 74 requirements](verification/DEV59_PROGRAMME.md) and [next manuscript inputs](verification/DEV60_PUBLICATION_INPUTS.md). The default Q2 rule, earlier runtime paths and accepted mathematical edition are preserved.


[DEV58 verification](verification/DEV58_VERIFICATION.md) adds an optional conditional partition-to-finite inference API, renews the N21/N22/N23 witness chain, and provides explicit native and mathematical review profiles. The [broader quadrature study](verification/DEV58_QUADRATURE.md) retains all 1,296 comparisons, including 40 regressions and 720 ineligible node placements, so the existing default rule stays unchanged. The [host workflow](verification/DEV58_HOST.md) records all 11 original outcomes and requires every identity to pass its separate qualification gate. See the [DEV58 plan](verification/DEV58_PLAN.md) for the next scoped decisions.

[DEV57 verification](verification/DEV57_VERIFICATION.md) renews seven finite numerical witness chains and records 175 passing counterpart tests, including the intended rejection reasons of 50 previously intercepted controls. A separate native compatibility profile passes 272 tests with warnings treated as errors. Fresh regression observations retain the complete 8,028-identity census, immutable-owner failures and 11 unqualified host obligations. Renewed counterparts and dependency-profile results are recorded separately from original-campaign passes.

The [DEV56 record](verification/DEV56_VERIFICATION.md), its [original owner audit](verification/DEV56_OWNER.md), and the [bounded event study](verification/DEV56_BOUNDS.md) remain historical evidence. DEV57 preserves those receipts and validates them at their exact source commit. The DEV57 [regression export](verification/evidence/DEV57_REGRESSION.json) identifies its local counts. Each later candidate requires its own hosted source-bound receipts for the 18 guest cases.

Development build 54 adds [exact finite error transport](verification/DEV54_MATHEMATICS.md), [verified native GP and graph repairs](verification/DEV54_BACKENDS.md), [reproducible distribution checks](verification/DEV54_DISTRIBUTION.md) and [runtime integration repairs](verification/DEV54_RUNTIME.md). The [candidate verification record](verification/DEV54_VERIFICATION.md) reports the complete source sweep, fresh precision calculation, installed package and remaining qualifications. The [integrated plan](verification/DEV54_PLAN.md) and [dated DEV54 assessment of all 74 requirements](verification/DEV54_PROGRAMME.md) retain the distinction between implementation, measured results and scientific qualification.

The [development build 53 repair record](verification/DEV53_REPAIRS.md) covers the numerical edge cases, journal compatibility, command-line output handling and mathematical review tools. It includes instructions for repeating the checks and a [map of 258 historical references](verification/register/PROGRAMME_PUBLIC_PATHS.csv).

The [Python runtime](runtime/README.md) runs synthetic inference, applies corrections to earlier observations and records how the posterior changes. Start with the six-generation journal in the runtime guide. To verify the file inventory and the historical results table, use Python 3.11 or later from the repository root.

```bash
python3 -I -B runtime/ffbbp_build.py check
python3 -I -B runtime/evidence/r8/check.py
```

[Runtime checks on GitHub](https://github.com/HMarcusWH/FFBBP/actions/workflows/runtime.yml) exercise 192 focused tests, synthetic replay, 28 repair checks, the 695-case expanded selection and [18 strict numerical cases](ci18/README.md). Consult the run for the commit being reviewed. The [historical snapshot](runtime/evidence/r8/README.md) preserves the two R6 source mismatches, the separate results on the original R93 source and the 18 cases pending at capture time.

The [PR #56 verification record](verification/PR56_RUNTIME.md) identifies the tested revisions, the fresh two-backend precision calculation and the evidence needed to close each numerical case. The [research status](RESEARCH_STATUS.md) separates these results from scientific qualification.

The [publication scope](governance/PUBLICATION_SCOPE.md) covers the selected source, tests and synthetic research records. Scientific review, deployment approval and a final release remain open.

## Public mathematics · 13 December 2026

[PR #57](https://github.com/HMarcusWH/FFBBP/pull/57) merged as [00dd28c](https://github.com/HMarcusWH/FFBBP/commit/00dd28cdaa278ef1e995b5d5fbd971af6a27081a). All five [mathematics checks on main](https://github.com/HMarcusWH/FFBBP/actions/runs/49114321729) passed. The accepted proof sources and analytical review categories are preserved in development build 54. The [research status](RESEARCH_STATUS.md) distinguishes accepted mathematics, analytical review and new finite runtime calculations.

| Scope | What has been checked |
| --- | --- |
| [Strict library](verification/BATCH12_48_LIVE_VERIFICATION.md) | All 1,102 named Lean reports have empty axiom lists. The wider inventory includes 2,435 native constants, of which 15 use conventional foundations. |
| [Analytical review](verification/BATCH12_50_REVIEW.md) | 144 project reports across 20 files remain under review. Of the 51 historical statements, 18 match the strict sources and 33 match analytical statements under their recorded hypotheses. |
| [Seven extensions](verification/extensions/README.md) | 20 standalone theorem candidates and 11 exact examples passed their separate checks. |
| [Sampling proof experiment](verification/BATCH12_51_OPTIMIZATION.md) | Ten shorter proofs preserved the 13 public statements and their axiom reports in both hosted comparisons. The accepted library still uses the original proofs. |

### Verify the mathematics

Run these commands in Bash with Git and Python 3.10 or later. A full clone supplies both pinned histories.

```bash
git clone https://github.com/HMarcusWH/FFBBP.git
cd FFBBP
git rev-parse HEAD
bash verification/diagnostics/verify_mathematics.sh
```

This offline check compares the live inputs with the pins, verifies the 19 frozen edition files, runs 145 example checks and runs 32 verifier tests. One more test requires the [six original archives](verification/BATCH12_47_REPRODUCTION.md#recheck-the-retained-evidence). Set `FFBBP_ARCHIVES` to their absolute directory and repeat the last command to run all 33. Compiling Lean is a [separate step](verification/CURRENT_REVIEW_HANDOFF.md).

For the archive and review tools, extension examples and static sampling comparison, run the following from the same directory.

```bash
python3 -I -B verification/diagnostics/test_archive49.py
python3 -I -B verification/diagnostics/test_review50.py
python3 -I -B verification/extensions/check.py
python3 -I -B verification/diagnostics/optimize51.py
```

### Reproduce a result or propose a change

- [Restore both histories and all six captures offline](verification/BATCH12_50_RECOVERY.md).
- [Find a declaration or compare proposed changes](verification/BATCH12_50_REVIEW.md).
- [Rebuild the two snapshots and review the 51 statements](verification/CURRENT_REVIEW_HANDOFF.md).
- [Check the remaining work before a new edition](verification/REMAINING_BUILD.md).

### Scope and licensing

The [publication scope](governance/PUBLICATION_SCOPE.md) covers the public mathematics, research runtime, tests and selected project-owned synthetic evidence. Independent review remains open. The [frozen mathematical edition](editions/ABSTRACT_MATH_0.1.0_RC1.md) is unchanged. No project-wide redistribution license has been selected.

## Historical records

<details>
<summary>Earlier inventories, evidence links and dated milestones</summary>

### Historical baselines — before final 12.45 integration

The dated evidence and counts below are retained historical records, not the current merge queue or inventory.

[Batches 12.45A–C merge reconciliation](verification/BATCH12_45ABC_MERGE_RECONCILIATION.md): PRs #45, #46 and #47 merged. At the pinned merged baseline, 1,087 accepted strict root reports and 15 verified standalone empty-axiom declarations; 126 analytical review-only candidates. The strict-root integration is a draft proposal requiring native delta capture and exact replay before admission. Five mathematical correspondence IDs remain in 12.45D/E. No release or analytical promotion. The earlier baseline below remains historical.

[Integrated closeout](verification/BATCH12_42_INTEGRATED_CLOSEOUT.md): PRs #41, #43 and #42 are merged. The tested finite merge passed 210 native build jobs, 1,087 ordered strict empty-axiom reports, all 2,407 visible native constant records and 131 Python regression methods; the integrated documentary revision changes no tested mathematical inputs. All three final archives were rehashed and all 107 analytical reports matched the pinned references. The 96 analytical candidates remain review-only. The existing public mathematical scope, historical records, frozen RC1 and strict policy are unchanged. Independent external reproduction, statement review, remaining provenance and rights decisions are outstanding. No release is authorized. All dated counts below are historical snapshots.

Public mathematical research and formalization record.

## Purpose

This repository documents abstract mathematical foundations and limitations of statistical inference, with Lean 4 formalization of selected propositions and counterexamples. It is a research record, not an operational system or a claim of universal inference capability.

## Start here

- [Current evidence, obligation register and open mathematics](verification/BATCH12_39_OBLIGATION_REGISTER.md)
- [Versioned abstract mathematics candidate edition 0.1.0-rc.1](editions/ABSTRACT_MATH_0.1.0_RC1.md)
- [Abstract mathematical foundations (M01–M17)](mathematics/FOUNDATIONS.md)
- [Executable abstract examples](examples/abstract_counterexamples.py)
- [Lean project configuration](lakefile.toml)
- [Lean smoke test and abstract mathematical declarations](FFBBP.lean)
- [G08 R1 proof register](verification/G08_R1_PROOF_REGISTER.md)
- [G09 statement and axiom assurance](verification/G09_PROOF_ASSURANCE.md)
- [G10 reproducibility assessment](verification/G10_REPRODUCIBILITY.md)
- [G11 mathematical claim reconciliation](verification/G11_CLAIM_RECONCILIATION.md)
- [Automated mathematical checks](.github/workflows/mathematics.yml)
- [G07 hosted verification receipt](verification/G07_BOOTSTRAP_RECEIPT.md)
- [Statement-level mathematical inventory](verification/ABSTRACT_STATEMENT_INVENTORY.md)
- [Batch 2 verified fixed examples](verification/ABSTRACT_BATCH2.md)
- [Batch 3 verified fixed examples](verification/ABSTRACT_BATCH3.md)
- [Batch 4 R1 verified finite-count results](verification/ABSTRACT_BATCH4.md)
- [Batch 5 R1 verified finite probability and partial identification](verification/ABSTRACT_BATCH5.md)
- [Batch 6 verified structural foundations](verification/ABSTRACT_BATCH6.md)
- [Batch 7 R1 verified finite probability foundations](verification/ABSTRACT_BATCH7.md)
- [Batch 8 R1 verified prefix and conditional-law foundations](verification/ABSTRACT_BATCH8.md)
- [Batch 9 R1 verified finite statistical limits](verification/ABSTRACT_BATCH9.md)
- [Statistical limitation Lean module](FFBBP/Foundations/StatisticalLimits.lean)
- [Remaining mathematical and engineering build roadmap](verification/REMAINING_BUILD.md)
- [G63–G149 mathematical build plan](verification/G63_G149_BUILD_PLAN.md) and [round-by-round crosswalk](archive-index/G63_G149_CROSSWALK.csv)
- [G68–G69 standalone mathematical statement review](verification/G68_G69_STATEMENT_REVIEW.md)
- [Batch 10 finite probability implementation plan](verification/BATCH10_PLAN.md)
- [Batch 10A normalized finite-law acceptance](verification/ABSTRACT_BATCH10A.md)
- [Batch 10B products, conditioning and moments](verification/ABSTRACT_BATCH10B.md)
- [Batch 10C R2 sampling-moment acceptance](verification/ABSTRACT_BATCH10C.md)
- [Batch 10C sampling-moment implementation plan](verification/BATCH10C_PLAN.md)
- [Batch 10D conditional-total-variance implementation plan](verification/BATCH10D_PLAN.md)
- [Batch 10D.1 R1 conditional-group acceptance](verification/ABSTRACT_BATCH10D1.md)
- [Batch 10D.2 finite conditional-total-variance acceptance](verification/ABSTRACT_BATCH10D2.md)
- [Batch 10D.2 detailed conditional-moments plan](verification/BATCH10D2_PLAN.md)
- [Batch 11 finite probability inequalities and decision-theory plan](verification/BATCH11_PLAN.md)
- [Batch 11A R1 finite total-variation acceptance](verification/ABSTRACT_BATCH11A.md)
- [Batch 11B product-law and common-channel plan](verification/BATCH11B_PLAN.md)
- [Batch 11B.1 R2 product and word variation acceptance](verification/ABSTRACT_BATCH11B1.md)
- [Batch 11B.2 normalized finite stochastic-row plan](verification/BATCH11B2_PLAN.md)
- [Batch 11B.2a normalized row laws and TV acceptance](verification/ABSTRACT_BATCH11B2A.md)
- [Batch 11B.2b legacy count-channel bridge plan](verification/BATCH11B2B_PLAN.md)
- [Batch 11B.2b R1 indexed count-law acceptance](verification/ABSTRACT_BATCH11B2B.md)
- [Batch 11C finite randomized decision inequalities plan](verification/BATCH11C_PLAN.md)
- [Batch 11C.1 R1 finite label-law and binary limitation acceptance](verification/ABSTRACT_BATCH11C1.md)
- [Batch 11C.2 finite common-reference limitations plan](verification/BATCH11C2_PLAN.md)
- [Batch 11C.2a common-reference mathematical limitations acceptance](verification/ABSTRACT_BATCH11C2A.md)
- [Batch 11C.2b historical finite score-count correspondence plan](verification/BATCH11C2B_PLAN.md)
- [Batch 11C.2b1 historical count-theorem correspondence acceptance](verification/ABSTRACT_BATCH11C2B1.md)
- [Batch 11C.2b2 textbook finite Bernoulli limitations plan](verification/BATCH11C2B2_PLAN.md)
- [Batch 11C.2b2 finite Bernoulli acceptance](verification/ABSTRACT_BATCH11C2B2.md)
- [Batch 11D mathematical statement audit](verification/BATCH11D_PLAN.md)
- [Batch 11D.1 fixed-example statement audit](verification/BATCH11D_FIXED_EXAMPLE_AUDIT.md)
- [Batch 11D.1 normalized fixed probability examples acceptance](verification/ABSTRACT_BATCH11D1.md)
- [Batch 11D.2 fixed parity examples plan](verification/BATCH11D2_PLAN.md)
- [Batch 11D.2 fixed parity examples acceptance](verification/ABSTRACT_BATCH11D2.md)
- [Batch 11D.3 finite mathematical review](verification/BATCH11D3_PLAN.md)
- [Batch 11D.3 narrow example acceptance](verification/ABSTRACT_BATCH11D3.md)
- [Batch 11D.4 fixed bivariate examples plan](verification/BATCH11D4_PLAN.md)
- [Batch 11D.4a R1 acceptance and replay](verification/ABSTRACT_BATCH11D4A.md)
- [Batch 11D.4b acceptance and replay](verification/ABSTRACT_BATCH11D4B.md)
- [Batch 11D.5 R1 acceptance and replay](verification/ABSTRACT_BATCH11D5.md)
- [Batch 11D.7 scoped documentary reconciliation](verification/BATCH11D7_RECONCILIATION.md)
- [Batch 12.1 structural statement audit](verification/BATCH12_1_STRUCTURAL_AUDIT.md)
- [Batch 12.2 foundational-policy comparison](verification/BATCH12_2_FOUNDATIONAL_POLICY.md)
- [Batch 12.3 foundational classification decision](verification/BATCH12_3_FOUNDATIONAL_DECISION.md)
- [Batch 12.4 retained-evidence assurance](verification/BATCH12_4_EVIDENCE_ASSURANCE.md)
- [Batch 12.5 reproduction attempt and blocker](verification/BATCH12_5_REPRODUCTION_ATTEMPT.md)
- [Batch 12.6 bounded local regression reproduction](verification/BATCH12_6_LOCAL_REGRESSION_REPRODUCTION.md)
- [Batch 12.7 separate M02.03 correspondence review](verification/BATCH12_7_M02_03_REVIEW.md)
- [Batch 12.8 publication-assurance prerequisites](verification/BATCH12_8_PUBLICATION_ASSURANCE.md)
- [Batch 12.9 pinned dependency license inventory](verification/BATCH12_9_DEPENDENCY_LICENSE_INVENTORY.md)
- [Batch 12.10 nested license evidence and distribution boundaries](verification/BATCH12_10_DISTRIBUTION_BOUNDARIES.md)
- [Batch 12.11 independent reviewer handoff](verification/BATCH12_11_REVIEWER_HANDOFF.md)
- [Batch 12.12 fixed periodic-word example acceptance](verification/BATCH12_12_FIXED_PERIODIC_EXAMPLE.md)
- [Batch 12.13 fixed dice endpoint acceptance](verification/BATCH12_13_FIXED_DIE_ENDPOINTS.md)
- [Batch 12.14 finite two-event bounds acceptance](verification/BATCH12_14_FINITE_EVENT_BOUNDS.md)
- [Batch 12.15 elementary two-weight normalization acceptance](verification/BATCH12_15_TWO_WEIGHT_NORMALIZATION.md)
- [Batch 12.16 normalized scaled dice endpoints acceptance](verification/BATCH12_16_SCALED_DIE_ENDPOINTS.md)
- [Batch 12.17 normalized six-face dice grid acceptance](verification/BATCH12_17_NORMALIZED_DIE_GRID.md)
- [Batch 12.18 normalized midpoint acceptance](verification/BATCH12_18_NORMALIZED_MIDPOINT.md)
- [Batch 12.19 normalized squared-distance acceptance](verification/BATCH12_19_FINITE_SQUARED_DISTANCE.md)
- [Batch 12.20 common doubled-grid squared-distance acceptance](verification/BATCH12_20_DOUBLED_GRID_SHARPNESS.md)
- [Batch 12.21 G68 shared-law absolute-distance acceptance](verification/BATCH12_21_SHARED_ABSOLUTE_DISTANCE.md)
- [Batch 12.22 G69 two-law absolute-distance acceptance](verification/BATCH12_22_TWO_LAW_ABSOLUTE_DISTANCE.md)
- [Batch 12.23 consolidated G68–G69 correspondence review](verification/BATCH12_23_G68_G69_CONSOLIDATED_REVIEW.md)
- [Batch 12.24 G95 finite rare-outlier acceptance](verification/BATCH12_24_FINITE_RARE_OUTLIER.md)
- [Finite-law Lean module](FFBBP/Foundations/FiniteLaw.lean)
- [Finite products](FFBBP/Foundations/FiniteProducts.lean), [conditioning](FFBBP/Foundations/FiniteConditioning.lean) and [weighted moments](FFBBP/Foundations/FiniteMoments.lean)
- [Shared constructive arithmetic](FFBBP/Foundations/FiniteArithmetic.lean)
- [Conditional groups from joint weighted rows](FFBBP/Foundations/ConditionalGroups.lean)
- [Conditional scales](FFBBP/Foundations/ConditionalScales.lean), [conditional moments](FFBBP/Foundations/ConditionalMoments.lean) and [positive-history semantics](FFBBP/Foundations/ConditionalHistory.lean)
- [Finite support](FFBBP/Foundations/FiniteSupport.lean), [normalized finite variation](FFBBP/Foundations/FiniteVariation.lean) and [variation properties](FFBBP/Foundations/VariationProperties.lean)
- [Sampling moments](FFBBP/Foundations/SamplingMoments.lean) and [sampling arithmetic](FFBBP/Foundations/SamplingArithmetic.lean)
- [Prefix-law and metric Lean module](FFBBP/Foundations/PrefixLaws.lean)
- [Finite probability Lean module](FFBBP/Foundations/FiniteProbability.lean)
- [Reusable structural Lean module](FFBBP/Foundations/Structural.lean)
- [Research status](RESEARCH_STATUS.md)
- [Publication scope](governance/PUBLICATION_SCOPE.md)
- [Bootstrap plan](docs/BOOTSTRAP.md)

## Verification

The [finite evidence and confidence-diameter review](verification/FINITE_EVIDENCE_AND_DIAMETER.md) records the integrated 1,087-theorem build, new exact examples and the formal scope of each new theorem. The following dated batch records retain their historical counts.

At Batch 12.26 the main branch contained forty original scoped mathematical declarations, 753 extension declarations from Batches 10A–11D.5 (including supporting arithmetic), five fixed-example declarations from Batch 12.12, six fixed-example declarations from Batch 12.13, six finite event-bound declarations from Batch 12.14, six elementary two-weight normalization declarations from Batch 12.15, seven scaled dice endpoint declarations from Batch 12.16, seven normalized dice-grid declarations from Batch 12.17, five normalized midpoint declarations from Batch 12.18, four finite squared-distance declarations from Batch 12.19, five common doubled-grid declarations from Batch 12.20, twelve shared absolute-distance declarations from Batch 12.21, fourteen two-law absolute-distance declarations from Batch 12.22, twenty-seven finite rare-outlier declarations from Batch 12.24, fifty-one signed scalar interval declarations and sixty-six constructive signed arithmetic support declarations from Batch 12.25, twenty-five signed doubled-coordinate midpoint declarations from Batch 12.26, and one arithmetic smoke theorem. All 1,040 named declarations have exact axiom-free reports in [Batch 12.26 main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/47944274324); 125 Python test methods passed. Main replay is reconciled. The original forty-group inventory is unchanged. The [Batch 9 main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46341210110) passed its 41-report, 29-test baseline; the [Batch 10A main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46406656806) passed its 78-report, 34-test baseline. Both had matching manifest and exact compiler report hashes. The [Batch 10B main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46421032681) passed all 146 reports and 39 tests; the downloaded manifest and compiler report match the PR artifact byte-for-byte. The [Batch 10C main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46434779761) passed all 193 named reports and 44 tests; local comparison confirmed identical manifest and compiler-report bytes. The [10D.1 main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46445298169) passed all 223 named reports and 48 tests; local comparison confirmed identical report and manifest bytes. Run `python examples/abstract_counterexamples.py` for the standard-library exact-arithmetic checks. The Lean and Mathlib versions are v4.35.0 and the resolved Lake manifest pins nine package revisions. [Batch 4 R1](verification/ABSTRACT_BATCH4.md) and [Batch 5 R1](verification/ABSTRACT_BATCH5.md) preserve the initial failed strict-gate runs, constructive repairs, successful native verification, independently rehashed evidence ZIPs and the exact merged source identity. [Batch 6](verification/ABSTRACT_BATCH6.md) adds reusable structural propositions, retaining explicit quotient soundness/exactness premises where required. [Batch 7 R1](verification/ABSTRACT_BATCH7.md) adds finite probability, weighted-risk and channel contraction propositions, including a scoped conditional-moment numerator identity. [Batch 8 R1](verification/ABSTRACT_BATCH8.md) adds finite prefix/conditional agreement, generated cylinder-class uniqueness under explicit operation premises, and finite rational-grid Dirac metric separation. The full product sigma-algebra generation step and analytic convergence remain outside these proofs. [Batch 9 R1](verification/ABSTRACT_BATCH9.md) adds finite likelihood, common-law score and coverage-diameter bounds with explicit premises. [Batch 10A](verification/ABSTRACT_BATCH10A.md) adds normalized weighted finite laws, rational equivalence and arithmetic, event algebra, split/rescale invariance and deterministic pushforwards. [Batch 10B](verification/ABSTRACT_BATCH10B.md) adds independent products, positive-event conditioning, weighted integration, coordinate scaling and a constructive weighted pairwise-square identity deriving the variance order. [Batch 10C R2](verification/ABSTRACT_BATCH10C.md) adds independent-sum moment and variance identities, an actual recursively independent weighted binary-word experiment with exact count pushforward, and arbitrary-positive-n rational Bernoulli empirical mean and variance formulas. [Batch 10D.1 R1](verification/ABSTRACT_BATCH10D1.md) adds actual recursive unique-key conditional groups, exact per-key row and weighted-moment accounting, positive-group conditional-law and expectation agreement, and normalized group probabilities. [Batch 10D.2](verification/ABSTRACT_BATCH10D2.md) completes the planned finite rational probability bridge: a constructive common scale, conditional-mean law, finite tower identity, independently constructed normalized within/between variance decomposition, positive-history semantics and boundary cases. Its [post-merge replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46451137144) passed all 306 reports and 54 tests; direct local archive comparison confirmed identical report and manifest bytes. [Batch 11A R1](verification/ABSTRACT_BATCH11A.md) constructs normalized finite TV from actual weighted laws and proves the finite event characterization, bounded-expectation inequalities, triangle inequality, deterministic pushforward contraction and law-representation congruence. Its [post-merge replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46464478952) passed all 386 reports and 60 tests; direct local archive comparison confirmed identical manifest and report bytes. [Batch 11B.1 R2](verification/ABSTRACT_BATCH11B1.md) adds actual independent-product common-factor TV equalities, finite product bounds, actual generic finite-word laws, normalized Bernoulli/count-law bounds and finite horizon identities. All 53 new reports are axiom-free; the tested checkout and actual merge have identical contents, with both failed compiler logs retained. main replay passed and reconciled. [Batch 11B.2a](verification/ABSTRACT_BATCH11B2A.md) verifies normalized finite stochastic-row composition with unequal positive denominators, support independence, common-channel TV contraction and deterministic point-row equivalence. All 27 new reports passed on the first attempt; evidence archive and tested/merged tree match. [Batch 11B.2b R1](verification/ABSTRACT_BATCH11B2B.md) verifies B12 indexed/padded count-channel correspondence under explicit equal positive input totals, derived output masses and exact half-L1 interpretation, and transfer from the original count inequality. All 55 new reports passed after the proof-layout repair; the failed compiler log and successful report are retained. The next [11C plan](verification/BATCH11C_PLAN.md) is proposed; main replay passed and reconciled. [Batch 11C.1 R1](verification/ABSTRACT_BATCH11C1.md) verifies actual finite label-law normalization and complement identities, finite perturbation and the binary error lower bound, with 38 new axiom-free reports. The initial failed log and successful report are retained. The next [11C.2 plan](verification/BATCH11C2_PLAN.md) is proposed; main replay passed and reconciled. [Batch 11C.2a](verification/ABSTRACT_BATCH11C2A.md) verifies finite common-reference mathematical lower bounds, an actual unit-weight uniform finite law and its equality witness, with 27 new axiom-free reports on the initial attempt. The successful compiler report is retained, and the tested and merged trees match. Next [11C.2b](verification/BATCH11C2B_PLAN.md); main replay passed and reconciled. [Batch 11C.2b1](verification/ABSTRACT_BATCH11C2B1.md) verifies the exact historical finite score-count correspondence from actual normalized finite laws, including direct original count-theorem invocations, with 40 new axiom-free reports on the initial attempt. The successful compiler report is retained, and the tested and merged trees match. Next [11C.2b2](verification/BATCH11C2B2_PLAN.md); main replay passed and reconciled. [Batch 11C.2b2](verification/ABSTRACT_BATCH11C2B2.md) verifies the textbook finite rational-grid Bernoulli examples, actual word-law bounds, original count-theorem instantiations and zero-observation/equality boundaries. All 41 new reports passed on the first attempt. All planned finite 11C obligation groups passed native verification; main replay passed and reconciled. The planned finite Batch 11C scope is closed. [11D.1 fixed-example audit](verification/BATCH11D_FIXED_EXAMPLE_AUDIT.md) reviews twelve original groups against their accepted theorem statements; two normalized numerical cores are already accepted, ten retain direct interpretation gaps. [Batch 11D.1](verification/ABSTRACT_BATCH11D1.md) verifies normalized M05.01 and M08.01 fixed probability examples, including exact historical data correspondence, with 18 new axiom-free reports on the initial attempt. main replay passed and reconciled. Next [11D.2 fixed parity examples plan](verification/BATCH11D2_PLAN.md). [Batch 11D.2](verification/ABSTRACT_BATCH11D2.md) verifies normalized M03.02 and M14.02 fixed parity counterexamples and their historical representation correspondence, with 22 new axiom-free reports on the initial attempt. main replay passed and reconciled. Next [11D.3 finite mathematical review](verification/BATCH11D3_PLAN.md). [Batch 11D.3](verification/ABSTRACT_BATCH11D3.md) verifies the finite rational metric interpretation of M05.02 and one fixed normalized M05.03 witness, with 21 new axiom-free reports on the initial attempt. The arbitrary-parameter normalized M05.03 statement and real metric/analytic extensions remain open. main replay passed and reconciled. [Batch 11D.4a R1](verification/ABSTRACT_BATCH11D4A.md) verifies normalized fixed bivariate laws, nonnegative component moments, coordinate swap and historical correspondence; 27 new named declarations, all accepted and replayed after the namespace-only repair. [Batch 11D.4b](verification/ABSTRACT_BATCH11D4B.md) verifies signed covariance for the four original fixed textbook fixtures; all 22 new named declarations accepted and replayed on the first attempt. [Batch 11D.5 R1](verification/ABSTRACT_BATCH11D5.md) verifies the original three-element rational textbook example, including 17 new named declarations accepted and replayed after the constructive associativity repair. The [twelve-group finite-example campaign](verification/BATCH11D_FIXED_EXAMPLE_AUDIT.md#current-twelve-group-closure-register) is closed within its scoped numerical cores and interpretations; other statement reviews and analytic gaps remain open. The zero-axiom gate was not relaxed.

The [forty-group statement inventory](verification/ABSTRACT_STATEMENT_INVENTORY.md) records thirty groups with Lean and Python evidence, ten with Lean evidence only, and zero prose-only groups. Sixteen of seventeen sections have Lean evidence; M17 is synthesis without a separate inventory group. All 40 groups have corresponding scoped evidence, not complete formalization of every analytical claim. Coverage is scoped to exact fixed examples and parameterized finite/rational-count statements and scoped structural propositions; general probability-measure and asymptotic results are not thereby formalized. The initial bootstrap and historical G07–G12 records remain applicable to their respective pinned baselines. The 0.1.0-rc.1 candidate edition remains unchanged; it is not a tagged software release. Independent third-party reproduction, independent mathematical review and library-wide axiom auditing remain outside the accepted scope.

Historical research materials are maintained separately. Their existence does not imply permission to redistribute them, current verification, or independent scientific qualification. No operational deployment, full release, or real-world identification capability is authorized by this repository.

## Licensing

No project-wide redistribution license has been selected. Third-party materials require their own rights review before inclusion.

### Current statement-assurance status

[Batch 11D.7](verification/BATCH11D7_RECONCILIATION.md) completes the scheduled documentary reconciliation, preserving 794 named axiom-free reports and 111 regression methods. The twelve selected finite examples are accepted within their stated scopes; the nine additional statement reviews are complete, with residual limitations retained. This is not full mathematical coverage of all forty editorial groups. Next: documentary structural review.

[Batch 12.1](verification/BATCH12_1_STRUCTURAL_AUDIT.md) documents the four existing structural statements and their retained assumptions; no executable proof changes or claim of larger structural closure.

[Batch 12.13](verification/BATCH12_13_FIXED_DIE_ENDPOINTS.md) is merged and replayed; its exact 805-line report preserves the 799-line predecessor byte-for-byte. The M13.03 normalized fixed endpoints at m = 1 are accepted; the arbitrary-parameter normalized-family interpretation and broader mathematical and independent assurance obligations remain open.

[Batch 12.14](verification/BATCH12_14_FINITE_EVENT_BOUNDS.md) closes the M08.02 finite-law normalized correspondence gap. The exact accepted 811-line report preserves the 805-line predecessor. General probability-measure bounds remain outside the checked scope.

[Batch 12.15](verification/BATCH12_15_TWO_WEIGHT_NORMALIZATION.md) establishes the M01.02 elementary common positive weight correspondence on a two-atom Boolean law, including normalized odds equality. The exact accepted 817-line report preserves the 811-line predecessor. General likelihood and measure-theoretic claims remain outside the checked scope.

[Batch 12.16](verification/BATCH12_16_SCALED_DIE_ENDPOINTS.md) closes the declared M13.03 normalized two-endpoint correspondence for every positive integer scale. The exact accepted 824-line report preserves the 817-line predecessor. The M13.02 unrestricted rational-grid correspondence and broader analytical obligations remain separate.

[Batch 12.17](verification/BATCH12_17_NORMALIZED_DIE_GRID.md) closes the declared M13.02 denominator-2m normalized finite rational grid correspondence. The accepted 831-line report preserves the 824-line predecessor. Real interval and broader analytical obligations remain separate.

[Batch 12.18](verification/BATCH12_18_NORMALIZED_MIDPOINT.md) establishes the M10.01 normalized constant midpoint expectation equality on the declared doubled grid. The accepted 836-line report preserves the 831-line predecessor. The normalized nonconstant-law lower bound and broader real-valued obligations remain separate.

[Batch 12.19](verification/BATCH12_19_FINITE_SQUARED_DISTANCE.md) establishes the M01.03 normalized finite squared-distance inequality under one explicitly shared positive finite law on natural coordinates. The accepted 840-line report preserves the 836-line predecessor. Common doubled-grid sharpness correspondence and broader real-valued obligations remain separate.

[Batch 12.20](verification/BATCH12_20_DOUBLED_GRID_SHARPNESS.md) connects M01.03 and M10.01 on the same doubled natural-coordinate grid under one explicitly shared positive finite law. The accepted 845-line report preserves the 840-line predecessor. This closes the scoped finite sharpness correspondence only; unrestricted real-valued and shared-law premise-discharge obligations remain separate.

[Batch 12.21](verification/BATCH12_21_SHARED_ABSOLUTE_DISTANCE.md) establishes the standalone finite natural-coordinate G68 absolute-distance bound under a single explicitly shared positive law. The accepted 857-line report preserves the 845-line predecessor. This does not establish G69's two-law bound, the shared-law premise, or unrestricted real-valued claims.

## Batch 12.22 final acceptance — 2026-12-07

[G69 finite two-law absolute-distance acceptance](verification/BATCH12_22_TWO_LAW_ABSOLUTE_DISTANCE.md): PR #36 merged and main replay passed; 871 unique exact named empty-axiom reports, 122 Python methods and 203 native build jobs. Three evidence archives freshly rehashed and CRC checked, prior 857-report prefix and dependency manifest byte-identical; candidate, tested PR preview and actual merge contents identical. Fourteen declarations establish the finite natural-coordinate two-law absolute-distance bound, overlap complement identity, unscaled expectation and threshold invariance under full finite-law agreement, and equal-law threshold correspondence. G68 and G69 are accepted within their stated finite scopes. General real-valued and measure-theoretic extensions, independent review/reproduction, licensing and release authorization remain outstanding. Historical M-series review sets, frozen RC1, strict policy and publication boundaries are unchanged.

## Batch 12.23 consolidated review — 2026-12-07

[Consolidated G68–G69 statement review](verification/BATCH12_23_G68_G69_CONSOLIDATED_REVIEW.md) is complete within the declared finite natural-coordinate scopes. No additional theorem or native run is claimed. Next standalone mathematical statement review: G95. Broader analytical and independent assurance obligations remain open.

## Batch 12.24 final acceptance — 2026-12-07

[G95 finite rare-outlier acceptance](verification/BATCH12_24_FINITE_RARE_OUTLIER.md): PR #37 merged and main replay passed; 898 unique exact named empty-axiom reports, 123 Python methods and 204 native build jobs. Three evidence archives freshly rehashed and CRC checked, prior 871-report prefix and dependency manifest byte-identical; candidate, tested PR preview and actual merge contents identical. Twenty-seven named declarations establish the scoped finite natural-coordinate rare-outlier correspondence, including actual independent word-law atoms, exact finite moments, zero-word probability, point-law total variation, and the strict positive-target statement under its explicit bounded-membership hypothesis. The general real-valued, randomized, sequential and asymptotic statements remain outside the checked scope. Independent review/reproduction, licensing and release authorization remain outstanding. Historical M-series review sets, frozen RC1, strict policy and publication boundaries are unchanged. Next proposed standalone mathematical statement review: G84–G86 scalar identified sets.

## Batch 12.25 final acceptance — 2026-12-07

[Signed scalar interval acceptance](verification/BATCH12_25_SIGNED_SCALAR_INTERVALS.md): PR #38 merged and main replay passed; 1,015 unique exact named empty-axiom reports, 124 Python regression methods and 206 native build jobs. Five evidence archives locally rehashed and CRC checked, prior 898-report prefix and dependency manifest byte-identical; passing PR and main reports byte-identical, candidate and actual merge contents identical. This adds 51 scoped signed-integer scalar interval declarations and 66 constructive signed arithmetic support declarations. Both failed attempts are retained. The separate upstream diagnostic reports 19 empty and 49 propext-dependent entries out of 68; none of those dependencies are accepted by the strict named project gate. G84 and G86 are accepted only in the stated signed-integer population compatibility scopes; G85's Gaussian, statistical calibration, minimax and confidence claims remain separate. The unrestricted rational/real extension, independent review/reproduction, licensing and release authorization remain outstanding. Historical M-series review sets, frozen RC1, strict policy and publication boundaries are unchanged. Next: [G76 standalone midpoint statement assessment](verification/BATCH12_26_G76_STATEMENT_PLAN.md), integrated as documentation only; executable candidate not yet constructed.

## Batch 12.26 final acceptance — 2026-12-08

[G76 signed midpoint acceptance](verification/BATCH12_26_SIGNED_MIDPOINT.md): PR #39 merged and main replay passed; 1,040 unique exact named empty-axiom reports, 125 Python regression methods and 207 native build jobs. Three evidence archives locally rehashed and CRC checked, prior 1,015-report prefix and dependency manifest byte-identical; passing PR and main reports byte-identical, candidate and actual merge contents identical. This adds 25 scoped signed doubled-coordinate absolute-loss declarations, proving the attained endpoint maximum, exact minimax value, uniqueness, and the stronger excess-loss identity for arbitrary integer-coordinate subsets with explicitly attained extrema. The general real-line result, arbitrary rational denominators and nonattained extrema remain separate. The inherited upstream primitive diagnostic remains separate from the strict gate (19 empty reports and 49 containing propext). No new warnings or proof repairs. Historical M-series review sets, frozen RC1, strict policy, independent review/reproduction, licensing and release boundaries remain unchanged. Next proposed standalone mathematical statement review: G98–G99 finite counterexamples.

## Batch 12.27 — R3 native PR passed and merged; main replay pending (2026-12-08)

[Fixed G98–G99 finite counterexamples](verification/BATCH12_27_FIXED_EVENT_COUNTEREXAMPLES.md): PR #40 passed native verification (1,075 unique exact named empty-axiom reports, 126 regression methods, 208 build jobs) and merged at `47d7075eb5704debb8f5a458abae20e431763ee4`. The R3 archive and predecessor prefix were independently byte-checked; the candidate, tested preview and actual merge contents match. The 32-entry separate diagnostic confirms the two historical wildcard definitions depend on propext and all 30 other audited entries are axiom-free. All failed attempts remain preserved. [Main replay 48060533302](https://github.com/HMarcusWH/FFBBP/actions/runs/48060533302) was queued; final main reconciliation is outstanding, so 1,040 remains the last fully reconciled count. The 35 new statements concern only the specified closed finite weighted-law fixtures. Broader analytical, independent assurance, licensing and release obligations remain open; the strict policy and frozen RC1 are unchanged.

## Batch 12.27 final acceptance — 2026-12-08

[Fixed G98–G99 finite counterexample acceptance](verification/BATCH12_27_FIXED_EVENT_COUNTEREXAMPLES.md): PR #40 merged and [main replay 48060533302](https://github.com/HMarcusWH/FFBBP/actions/runs/48060533302) passed; 1,075 unique exact named empty-axiom reports, 126 regression methods, 208 native build jobs. All five retained predecessor/R1/R2/PR/main archives rehashed and CRC checked, prior 1,040-report prefix and dependency manifest byte-identical; passing PR/main reports and 32-entry fixed-event diagnostics byte-identical, candidate and actual merge contents identical. Thirty-five new declarations establish the specified fixed finite weighted-law examples only. All three failed attempts remain recorded; the separate diagnostic confirms wildcard-matching propext contamination and its repair. Previous pending status is superseded. No general stochastic-process theorem or operational implementation is admitted. Historical review sets, frozen RC1, strict policy, independent review/reproduction, licensing and release boundaries remain unchanged. Next: standalone mathematical correspondence review of G70–G71, followed by G75 and M15.02.

## Batch 12.28 public G70–G71 correspondence review — 2026-12-08

[Statement-level review](verification/BATCH12_28_G70_G71_CORRESPONDENCE_REVIEW.md) completed for the two public crosswalk entries. G70 retains the accepted M01.02 and Batch 12.15 common-positive-factor correspondence; the explicitly named finite observation-law bridge and general likelihood/information-theoretic extensions remain separate. G71 retains the accepted forward quotient factorization and pointwise uniqueness, with the converse's explicit quotient-soundness premise unchanged. A constructive attained-image formulation may receive separate statement review; no new proof is accepted. Original historical G70/G71 records were not located, so this assessment is limited to the public source and evidence. The 1,075-name ordered empty-axiom inventory and 126-method regression source were rechecked; the 208-job accepted native baseline is unchanged. No new executable source, native run, theorem promotion, foundational policy change, or release claim. Next: separate public statement assessment of G75 and then M15.02, retaining the G70/G71 residual mathematical candidates.

## Batch 12.29 public G75 correspondence review — 2026-12-08

[Statement-level review](verification/BATCH12_29_G75_CORRESPONDENCE_REVIEW.md) completed for the public G75 crosswalk entry. The accepted FiniteLaw.conditionCertain theorem already establishes conditioning-event certainty at positive mass; null events are explicitly excluded. M02.04 supplies conditional count agreement, M14.03 supplies identified-set inclusion under common transformation, and the accepted finite pushforward identity and composition results provide related mathematical support. A specific identified-set equality correspondence for reversible duplication and projection remains a separate statement-level item; conditional mutual information remains analytical work. The original G75 historical text was not inspected; the review is limited to the public source and evidence. The 1,075-name ordered empty-axiom inventory and 126-method regression source were rechecked; the 208-job accepted native baseline is unchanged. No new proof, executable source, native run, theorem promotion, policy change or release claim. Next: separate public M15.02 normalized coverage correspondence assessment, retaining the G70/G71/G75 residual mathematical items.

## Batch 12.30 M15.02 and consolidated correspondence assessment — 2026-12-08

[Statement-level review and four-item gap inventory](verification/BATCH12_30_M15_02_CORRESPONDENCE_REVIEW.md) completed. The accepted StatisticalLimits.m15_coverageDiameterCounts theorem remains a conditional finite-count and weighted-numerator result (historical class C). The related normalized finite event-intersection and expectation foundations are already accepted, but the explicit M15.02 normalized diameter-tail and full expectation correspondence and general measurable confidence-set statements are not established by this review. G70, G71, G75 and M15.02 scheduled public assessments are complete, with residual mathematical and provenance obligations retained separately. The 1,075-name ordered empty-axiom inventory and 126-method source were rechecked; the 208-job accepted native baseline is unchanged. No new theorem, test, executable source, native run, foundational policy change or release claim. Next: consolidated statement provenance and independent assurance review before any separate proof-scope decision.

## Batch 12.31 consolidated provenance and assurance handoff — 2026-12-08

[Current-baseline assurance supplement](verification/BATCH12_31_PROVENANCE_ASSURANCE_HANDOFF.md) completed for the existing public mathematical statements. Five retained predecessor/R1/R2/PR/main archives freshly rehashed and CRC checked; passing report and diagnostic bytes match, predecessor prefix and dependency manifests are preserved, and all 19 frozen RC1 path/size/blob entries match. All 1,075 ordered named empty-axiom reports agree with the root/workflow inventory; 126 regression methods and the 208-job accepted native baseline remain unchanged. The four public correspondence dispositions are retained; targeted historical provenance metadata searches did not locate the original G70/G71/G75 records. No absence or full historical claim closure is asserted. The earlier 794-report reviewer handoff is preserved and supplemented for the current snapshot. Local Lean/Lake/Elan remain unavailable; independent native reproduction and external mathematical review remain outstanding. No new theorem, executable source, native run, policy change, rights clearance or release claim. Next: independently controlled review and reproduction of the existing public mathematics and owner resolution of outstanding provenance/rights prerequisites.

## Batch 12.32 local source-bound regression reproduction — 2026-12-08

[Actual local execution record](verification/BATCH12_32_LOCAL_REGRESSION_REPRODUCTION.md): 12 existing elementary mathematical regression methods extracted from the accepted native revision, verified against the connector-generated source Git blob, executed locally with Python 3.13.5; 12 passed in 0.261 seconds, zero failures/errors/skips. Permanent source excerpt, execution log and machine-readable receipt match their locally computed Git identities. Five retained CI archives freshly rehashed and CRC checked, manifest and passing reports preserved. No new tests, theorem, executable build input, native Lean run, or independent third-party sign-off. The accepted 1,075-name, 126-method, 208-job baseline remains unchanged. Full local regression, independent native reproduction and external review remain outstanding; local Lean/Lake/Elan and GitHub name-resolution blockers persist. Next: independently provisioned reproduction and external review using the current-baseline handoff; outstanding provenance/rights prerequisites retained.

## Batch 12.33 full local regression reproduction — 2026-12-08

[Actual full local execution record](verification/BATCH12_33_FULL_LOCAL_REGRESSION_REPRODUCTION.md): the complete 127,721-byte accepted Python regression file was reconstructed losslessly and its locally computed Git blob matched the pinned original exactly. All 126 original methods passed under Python 3.13.5 in 1.809 seconds, zero failures/errors/skips; all logged names matched the source inventory. The permanent full execution log and receipt match their locally computed Git identities. This closes the full local Python-file reproduction gap, not the independent native Lean or external mathematical review gates. No new tests, proof, executable source changes, native Lean run, or release approval. The accepted 1,075-name, 126-method, 208-job native baseline remains unchanged. Local Lean/Lake/Elan and GitHub name-resolution blockers persist. Next: independently provisioned native reproduction and external review of the existing public mathematics, with the outstanding provenance and rights prerequisites retained.

## Batch 12.34 native reproduction handoff preparation — 2026-12-08

[Replay handoff and actual checker validation](verification/BATCH12_34_INDEPENDENT_NATIVE_REPLAY_HANDOFF.md): prepared a separately delivered review-only replay kit for the exact accepted source and verified reference reports. Evidence checker passed 18/18 content-validation cases, including 15 expected rejections. Fresh local driver preflight stopped with NOT_ACCEPTED, no execution stages, because Lean/Lake/Elan and GitHub DNS remain unavailable. Permanent self-test and blocked-run receipts match their local Git identities. The complete local Python reproduction from 12.33 remains passed, and the accepted 1,075-name, 126-method, 208-job native baseline is unchanged. No new mathematical tests, executable build inputs, native compilation or external sign-off. Next: independently controlled native replay and mathematical review using the handoff; historical provenance, library-wide assurance, licensing and release prerequisites remain open.

## Batch 12.35 public theorem audit coverage — 2026-12-08

[Static source coverage review](verification/BATCH12_35_PUBLIC_THEOREM_AUDIT_COVERAGE.md): all 49 production Lean files retrieved at the accepted revision and provider blob identities matched. A comment/string-masked namespace-aware lexical scan identified 1,075 public theorem/lemma occurrences, all matching named audit entries; zero unmatched public occurrences detected. It separately counted 151 private theorem/lemma occurrences and 401 other explicit public declarations. The root/workflow/permanent 1,075-name audit inventory remains unchanged. This is source-level coverage evidence, not an elaborated-environment inventory or new native execution. Full library-wide dependency assurance, independent native reproduction and external review remain open. No new executable source, proof, test, policy change or release claim. The 126-method and 208-job accepted native baseline is preserved.

## Batch 12.36 native environment audit — 2026-12-08

[Hosted native environment reconciliation](verification/BATCH12_36_NATIVE_ENVIRONMENT_AUDIT.md): isolated review run 48090255653 passed on the unchanged accepted mathematical inputs. All 49 modules and 1,627 explicit source declarations reconciled against 2,365 visible project-owned kernel constants; 2,350 empty dependencies and 15 conventional-only generated theorem records (13 propext, 2 Quot.sound). All 160 private constants report empty dependencies; no additional-trust or unsafe constants detected. The 1,075 named theorem reports and all nine dependency revisions match the accepted baseline; 208 build jobs completed. The downloaded six-member archive was rehashed and CRC checked, and raw inventory, summary and revision records are retained with exact archived Git identities. The separate review branch remains unmerged; the strict policy, source, 126-method regression inventory and prior evidence are unchanged. No new proof acceptance, independent cold reproduction, external review or release approval. Remaining: independently controlled native reproduction, external statement review and broader provenance/rights prerequisites.

</details>
