# Batch 12.1 — documentary structural statement and assumption audit

Date: 2026-12-03. Pinned parent `12687fc7ce5117318efbea40953ecf5dfb166f47`, tree `d3f67df311af9cceb3f05a218ae5b28c943856ae`. Entry gate: [11D.7 reconciliation](BATCH11D7_RECONCILIATION.md). Scope: inspection of existing abstract mathematical statements and accepted evidence only. No new proof, executable source, numerical experiment, operational method or application is introduced.

## 1. Evidence anchors

| Inspected source | Git blob |
| --- | --- |
| [FOUNDATIONS.md](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/mathematics/FOUNDATIONS.md#L1) | e2926f1542b8809c64b177bd590aed36a5e2f9d5 |
| [Structural.lean](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/FFBBP/Foundations/Structural.lean#L1) | eea2612c1545242c695249d6da2b517e42672f99 |
| [PrefixLaws.lean](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/FFBBP/Foundations/PrefixLaws.lean#L1) | eec550472181163872079f442816c8eb00048ebf |
| [FFBBP.lean](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/FFBBP.lean#L1) | 8691c52e51cde0f72de98aeb5ca8b93e3ebec3ca |
| [Python regression source](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/examples/abstract_counterexamples.py#L1) | e3d5d7528b51cf224d5511f4cfab49aeec50c0f8 |
| [Permanent named axiom report](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/verification/evidence/BATCH11D5_AXIOM_REPORT.txt#L1) | 3d6887d831d89dbc7aecc5d12d4e97d4e6a055cf |

The accepted [11D.5 R1 main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46958713560) remains the native baseline: 794 named empty-axiom reports, 111 test methods and 196 native build jobs. Direct inspection in this audit matches the full ordered root report inventory to the permanent 794-line report, with 794 unique names. Both original replay jobs succeeded. No new native replay or independent archive-byte verification is claimed.

The [Batch 6 acceptance](ABSTRACT_BATCH6.md) and [Batch 8 acceptance](ABSTRACT_BATCH8.md) records are controlling for the historical statements. All four historical endpoints appear exactly in the accepted report:

| Group | Existing declaration | Report line | Review classification |
| --- | --- | ---: | --- |
| M01.01 | [StructuralFoundations.m01_observationLawFactorization](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/FFBBP/Foundations/Structural.lean#L32) | [22](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/verification/evidence/BATCH11D5_AXIOM_REPORT.txt#L22) | Conditional in the converse |
| M03.01 | [StructuralFoundations.m03_orbitQuotientMap](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/FFBBP/Foundations/Structural.lean#L75) | [23](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/verification/evidence/BATCH11D5_AXIOM_REPORT.txt#L23) | Conditional quotient result |
| M02.01 | [PrefixLaws.m02_prefixMarginalization](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/FFBBP/Foundations/PrefixLaws.lean#L37) | [33](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/verification/evidence/BATCH11D5_AXIOM_REPORT.txt#L33) | Accepted count statement; interpretation limited |
| M02.02 | [PrefixLaws.m02_cylinderDynkinUniqueness](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/FFBBP/Foundations/PrefixLaws.lean#L73) | [34](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/verification/evidence/BATCH11D5_AXIOM_REPORT.txt#L34) | Conditional generated-class result |

## 2. Statement and assumption review

### M01.01 — factorization

The original definition of Identifiable is constancy on fibers. The checked forward implication constructs a factor through the primitive observation quotient and proves uniqueness pointwise. It does not assert equality of functions by extensionality. The checked converse requires the explicitly supplied observation-quotient soundness condition and an existing factorization. The soundness premise is not independently discharged. The mathematical prose presents an equivalence on the mathematical quotient; do not identify the conditional Lean representation with unconditional proof of that entire statement. Ordinary quotient equality and extensionality remain separate foundational issues. No change to the original proposition is made.

### M03.01 — quotient correspondence

The source defines OrbitRelated using existence of a transformation in an indexed family, not a fully specified group action. Under the declared law-preservation premise the first conjunct proves containment in a law fiber. The quotient map and its surjectivity are proved under the observation-quotient soundness premise. The injectivity equivalence further assumes orbit-quotient soundness and exactness. Group-action laws are not established for arbitrary indexed families. These assumptions are visible mathematical hypotheses, not failures of the compiler or empty-axiom checks. Preserve the conditional theorem and the distinction between the primitive Lean quotient and the ordinary mathematical group-orbit quotient.

### M02.01 — finite-prefix count statement

The original theorem assumes decidable equality of symbols, two natural-valued count functions on words, a common enumeration, and pointwise agreement of the two count functions. Its conclusion is equality of the stated prefix masses for each prefix length and word. The count identity itself holds for the supplied enumeration; the source comment separately identifies complete nonduplicating enumeration and common normalization as the usual finite probability interpretation. The theorem does not construct general probability measures or a general law-equality theorem for sequence spaces. The existing `test_m02_prefix_marginalization` method passed in Python job 143740281585, which reported 111 tests in 0.918 s. Its split-enumeration numerical checks are not a proof of a stronger theorem. The report also includes the related existing FiniteLaw.pushforwardProbability at [line 75](https://github.com/HMarcusWH/FFBBP/blob/12687fc7ce5117318efbea40953ecf5dfb166f47/verification/evidence/BATCH11D5_AXIOM_REPORT.txt#L75); this is related finite-law evidence, not an asserted new correspondence proof.

### M02.02 — generated-event uniqueness

The checked theorem works on the supplied abstract event and value types. CylinderGenerated is explicitly inductive, with constructors for the basic cylinder predicate, whole space, complement and countable disjoint join. The existing proof uses its stated induction principle. It assumes agreement on cylinders and whole space, the two complement-evaluation equations, the two disjoint-join evaluation equations and pointwise congruence of the common countable summation operation. The complement, join and disjointness operations are supplied by the event representation. It establishes equality of the evaluations only on that generated class under those assumptions. It does not independently establish a probability-measure representation, measure properties, intersection closure of a cylinder system or equality of the generated class with the full product sigma-algebra. The earlier Batch 8 record explicitly leaves the pi-lambda generation issue separate. No additional closure theorem is claimed here.

## 3. Audit outcome and limits

Four of four scheduled historical statements and their assumptions are reviewed. Three primary dispositions retain explicit conditional structural results (M01.01, M03.01, M02.02); one retains the accepted finite-count statement with a distinct interpretation boundary (M02.01). These are documentary classifications, not new accepted proofs or a subtraction from existing theorem counts. No primary declaration, test or dependency is modified. No unresolved hypothesis is relabeled as discharged.

The residual scope from [11D.6](BATCH11D6_STATEMENT_REVIEW.md), [11D.7](BATCH11D7_RECONCILIATION.md) and the separate M02.03 flag remains unchanged. The review does not certify general structural closure, a full statement-level audit of all forty groups, scientific validation, or any operational system.

## 4. Next review gate

A separate mathematical-scope and foundational-policy decision remains outstanding for the larger roadmap. The existing strict empty-axiom gate is unchanged; explicit theorem premises and standard foundational axioms must be distinguished. The unresolved assumptions above are carried forward as limitations, not as instructions to expand applied functionality. No executable Batch 12 candidate, theorem count or CI target is authorized or frozen by this audit. Independent review, independent reproduction, library-wide assurance, maintenance, licensing and release authorization remain separate.

**Disposition: Batch 12.1 documentary audit complete; structural mathematical closure not asserted.**

## Batch 12.2 foundational-policy review — 2026-12-03

[Documentary foundational-policy comparison](BATCH12_2_FOUNDATIONAL_POLICY.md) distinguishes the existing strict empty-axiom policy from conventional Lean standard-axiom proof classification, incomplete proofs, and additional trust dependencies. Recommendation: preserve the 794-report strict baseline and keep any alternate classification separately labeled and subject to an explicit decision. The workflow, toolchain, mathematical source, tests and accepted reports are unchanged. No alternate policy is activated, no new proof is accepted, and no structural or analytical closure is asserted.
