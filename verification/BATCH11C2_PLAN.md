# Batch 11C.2 — finite common-reference mathematical limitations

Date: 2026-12-01 UTC. Proposed follow-on to [11C.1 R1 acceptance](ABSTRACT_BATCH11C1.md), merge 747a753022b354ee43db85fb27c002d1e26b54d3. The baseline is 559 named empty-axiom reports, 83 Python methods and 187 build jobs. The main replay passed and is reconciled; new executable source may proceed. This document is a plan, not an accepted proof.

## 1. Scope and source dependencies

D05–D08 in [Batch 11C](BATCH11C_PLAN.md) concern mathematical lower bounds for finite probability families, using actual finite rational laws and textbook counterexamples only. The source of truth is the accepted FiniteDecisionLaws and BinaryDecisionBounds modules, the original M11–M12 exposition and StatisticalLimits.m12_commonLimitScoreBound, m11_binaryCommonLimitBound and m12_threeLabelBound. No operational decision procedure, applied inference or real-data benchmark is in scope. No real convergence, infinite-family minimax equality or universal recoverability claim is made.

| Obligation | Proposed proof family | Exit requirement |
| --- | --- | --- |
| D05 | Finite reference-law normalization and existence bound | Actual normalized probabilities, explicit positive label count, finite common-reference premises, a represented-label error lower-bound witness. |
| D06 | Uniform finite law equality example | Actual unit-weight finite law, exact normalization and success/error probabilities; equality at zero radius. |
| D07 | Historical score-count correspondence | Proved positive common denominator, exact reference sum and perturbation inequalities, label-preserving correspondence to the old finite count theorem. |
| D08 | Abstract finite rational Bernoulli examples | Binary and three-label finite bounds under the original rational grid and finite length premises, neutral label and n=0 boundary. |

## 2. Proposed module and gate boundaries

First prove D05–D06 in CommonReferenceBounds.lean: finite averaging of already normalized actual label probabilities and a finite common-reference error limitation. Verify the nonempty/distinct cover contract, singleton and zero-radius cases. The uniform-law construction is a mathematical equality witness, not a policy or applied decision algorithm.

Then prove D07–D08 using a separate ScoreCountCorrespondence.lean (if needed) and FiniteDecisionExamples.lean. These must connect the old explicit finite score-count premises to the accepted probability-law statements, not replace the old theorem with a similar inequality. All exact ratio equalities are expressed using the audited RatioEq/RatioLE interfaces; both intermediate ratio arguments must be explicit at elaboration-sensitive proof sites (11C.1 R1 lesson). Preserve each historical hypothesis and positional label witness. Use already accepted finite word-law variation bounds for the textbook examples; do not identify a count law with the full word law or silently assume a limiting theorem.

Proposed sequence: D05–D06 first; D07–D08 second. A separate PR for the latter is permissible only if the first proof family needs an independent native acceptance gate. No obligation removed by staging. Freeze exact theorem and assumption inventory before source submission; no unsupported declaration-count estimate.

## 3. Regression and proof assurance

Use small exact rational textbook fixtures for finite reference normalization, positive label counts, singleton and zero-radius boundaries, the uniform equality example, denominator representation and the fixed binary/three-label finite examples. Independent finite numerical witnesses do not establish universal propositions. No application data or operational performance work.

Preserve all 559 ordered empty-axiom reports, all 83 prior tests, accepted modules, toolchain, nine-package manifest and frozen RC1. Require native compilation, exact named axiom-free checks for all new material endpoints, all regressions, downloaded archive SHA-256 and CRC, exact manifest/report identity, tested tree equivalence, retained failed evidence, merge, main replay and scope reconciliation. No placeholders, unapproved choice/extensionality dependencies, or relaxed axiom gate.

## 4. Closure

After both proof families pass, reconcile M11.02 and M12.01–02 only within the actually proved finite rational scope. Keep infinite-family and real-valued analytical limits in Batch 15. Batch 11D (remaining finite interpretation obligations), Batch 12 structural closure, later foundational decisions, optional legacy unequal-input-denominator extension, maintenance and independent mathematical review remain separate. No release authorization changes.

## Staged source submission — 2026-12-01

D05–D06 are submitted as [11C.2a](ABSTRACT_BATCH11C2A.md) for a separate native acceptance gate. The source derives a represented-label averaging witness from the actual finite count sum, both additive and equivalent finite error lower bounds, zero-radius and singleton boundary identities, and an actual uniform unit-weight law equality witness. CommonReferenceBounds.lean contains 27 named candidate declarations. Five new exact Fraction methods; 586 total required audit entries and 88 test methods. D07–D08 are explicitly deferred to the required 11C.2b stage after acceptance and replay; no obligation removed. No analytical limit or application-specific inference claim.


## Batch 11C.2a acceptance — 2026-12-01

[D05–D06 accepted and merged](ABSTRACT_BATCH11C2A.md) on the first attempt: 586 exact named empty-axiom reports, 88 tests, 188 build jobs, previous 559 ordered reports and manifest unchanged. Verified finite common-reference mathematical lower bounds, represented-label averaging and actual uniform-law equality witness, within finite rational scope. main replay passed and reconciled. Next [11C.2b detailed plan](BATCH11C2B_PLAN.md) after replay. D07–D08, 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.2b1 acceptance — 2026-12-01

[D07 / E01–E05 accepted and merged](ABSTRACT_BATCH11C2B1.md) on the first attempt: 626 exact named empty-axiom reports, 94 tests, 190 build jobs, previous 586 ordered reports and manifest unchanged. Verified actual finite normalized score-count correspondence and original arbitrary-k, binary and three-label finite count-theorem transport. main replay passed and reconciled. Next [11C.2b2 detailed plan](BATCH11C2B2_PLAN.md) after replay. D08 / E06–E09, 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.2b2 acceptance — 2026-12-01

[D08 / E06–E09 accepted and merged](ABSTRACT_BATCH11C2B2.md) on the first attempt: 667 exact named empty-axiom reports, 100 tests, 191 build jobs, previous 626 ordered reports and manifest unchanged. Verified the textbook finite rational-grid Bernoulli mathematical limitations, actual independent word laws, historical theorem instantiations and zero-observation/equality boundaries. All planned D01–D08 groups passed native verification. Main replay passed and reconciled; all planned finite Batch 11C obligations are closed. Next [11D statement audit](BATCH11D_PLAN.md); general risk/coverage interpretation gaps, Batch 12 and analytical extensions remain open.
