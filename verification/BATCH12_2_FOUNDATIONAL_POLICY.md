# Batch 12.2 — documentary foundational-policy comparison

Date: 2026-12-03. Pinned parent `6b366641f19315c5f89282a585c322c354b5d153`. Follows [Batch 12.1](BATCH12_1_STRUCTURAL_AUDIT.md). This is a policy comparison and recommendation for the existing abstract mathematical proof evidence. It does not activate a new policy, introduce proofs, alter theorem hypotheses, or authorize applied implementation.

## 1. Current controlling policy

The current workflow `.github/workflows/mathematics.yml` requires the exact empty-axiom report for each named declaration. The project is pinned to Lean 4.35.0. The accepted [11D.5 R1 main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46958713560) remains the native baseline: 794 named empty-axiom reports, 111 regression methods and 196 native build jobs. Direct comparison in this review confirms 794 unique report lines matching the root audit inventory in order and 111 test methods in source. No new build, replay or independent archive rehash is claimed.

Evidence anchors:

| Input | Git blob |
| --- | --- |
| Root proof source | 8691c52e51cde0f72de98aeb5ca8b93e3ebec3ca |
| Permanent 794-line report | 3d6887d831d89dbc7aecc5d12d4e97d4e6a055cf |
| Python regression source | e3d5d7528b51cf224d5511f4cfab49aeec50c0f8 |
| Workflow | d8aa9ad7951d4a07d01817b4baffca885b5e73a1 |
| Lean toolchain | a6aff065db2882c535684f8c5bcd4f16e9a23915 |

The [11D.5 acceptance record](ABSTRACT_BATCH11D5.md) documents a concrete historical example: the initial beforeTV declaration reported propext, failed the stricter project gate, and was subsequently repaired without changing the theorem statement. The initial result was not an incomplete Lean proof merely because it used a standard axiom; it was unacceptable under the project's stricter rule.

## 2. External reference and interpretation

The official [Lean Axioms reference](https://lean-lang.org/doc/reference/latest/Axioms/), [proof validation guide](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) and [Theorem Proving in Lean 4: Axioms and Computation](https://lean-lang.org/theorem_proving_in_lean4/Axioms-and-Computation/) were consulted on 2026-12-03. The current public reference distinguishes standard logical axioms, incomplete proof placeholders, custom axioms and native-evaluation trust. The version-specific 4.35.0 reference pages were not accessible during this review; the public reference is therefore explanatory, not evidence that any proposed additional proof has been checked under the pinned compiler.

Lean's axiom report records direct and transitive axiom dependencies. An empty report is a precise dependency claim about a named declaration, not a claim that the logical framework is assumption-free. The report does not determine whether its statement is mathematically adequate, whether explicit theorem hypotheses have been established, or whether the broader research exposition is true.

## 3. Comparison

| Report category | Existing project gate | Conventional interpretation |
| --- | --- | --- |
| Empty dependency set | Accepted if all other gates pass | Kernel-checked result without reported axioms |
| propext | Rejected | Standard propositional extensionality |
| Quot.sound | Rejected | Standard quotient soundness |
| Classical.choice | Rejected | Standard choice principle |
| sorryAx | Rejected | Incomplete proof dependency |
| Custom axioms | Rejected | Additional assumptions requiring explicit justification |
| Compiler-dependent native axioms | Rejected | Additional trust in native evaluation |

A theorem depending on standard axioms is not equivalent to a theorem depending on sorryAx. Conversely, standard axioms do not by themselves establish the domain-specific premises of a proposition. The current gate remains stricter than the conventional standard-axiom classification. No standard-axiom dependency is accepted under the current gate by this comparison.

## 4. Relation to the four reviewed statements

The findings of Batch 12.1 remain intact. M01.01 and M03.01 retain the explicitly stated quotient premises; the present review does not discharge those premises. M02.01 remains an accepted finite-count statement with a distinct probability interpretation boundary. M02.02 remains conditional on its supplied event and evaluation operations and is not a full measure-theoretic uniqueness result. Merely changing foundational labels would not establish these missing mathematical facts.

## 5. Recommendation, not activation

Preserve the accepted strict empty-axiom baseline, all historical reports (including rejected reports) and the frozen RC1. If a separate conventional Lean proof classification is considered later, label it distinctly, report its exact dependencies, and do not count it as strict empty-axiom evidence. Keep explicit theorem hypotheses, completeness of proofs, statement correspondence, dependency provenance, and independent review as separate assurance questions. No decision to authorize a new proof track or modify the executable gate is made here.

The current review recommends retaining the strict policy as controlling. A separate conventional classification remains a proposal requiring an explicit decision and version-specific verification. Incomplete proofs and unknown additional trust assumptions are not to be silently accepted. No new theorem inventory, implementation instructions, or CI threshold are frozen.

**Disposition: Batch 12.2 documentary comparison complete; strict policy unchanged; any alternate classification remains unapproved.** Structural and analytical closure, residual statement gaps, independent review, reproducibility, licensing and release assurance remain outstanding.

## Batch 12.3 foundational classification decision — 2026-12-03

[Decision record](BATCH12_3_FOUNDATIONAL_DECISION.md): retain the strict empty-axiom policy as controlling; recognize a separately labeled conventional Lean foundations category for documentary assessment only. The existing 794 named reports, 111 test methods, workflow and pinned dependencies are unchanged. No alternate executable track is enabled and no additional mathematical claim is accepted. Structural/analytical closure, residual statement gaps and independent assurance remain outstanding.
