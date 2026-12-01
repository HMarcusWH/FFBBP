# Batch 11C.2b2 — textbook finite Bernoulli limitations

2026-12-01 UTC. Proposed against [11C.2b1 acceptance](ABSTRACT_BATCH11C2B1.md), merge b01d12bc44f48adc88255823e0a19f8e90b7b691. Baseline: 626 named empty-axiom reports, 94 Python methods, 190 native build jobs. The main replay passed and is reconciled; executable source may proceed. This document is a proof construction plan, not an accepted proof.

## 1. Scope and source dependencies

D08 / E06–E09 is the remaining planned finite mathematical obligation in Batch 11C. Read M11–M12 in mathematics/FOUNDATIONS.md and the existing [11C.2b plan](BATCH11C2B_PLAN.md). Work is confined to the abstract textbook fair-coin and opposite-bias probability families, mathematical impossibility bounds, and exact rational proof assurance. No applied inference algorithm, operational data or integration, classifier optimization, deployment, or real-world performance claims.

Accepted interfaces:
- BernoulliVariation.gridPlus, gridMinus, gridFair, gridMassPlus, gridMassMinus, gridDenPositive, gridOppositeDistance, gridPlusFairDistance, gridMinusFairDistance.
- WordVariation.iidWordLaw, iidWordMassPower, iidWordVariationBound, iidWordZeroAgreement, ratioTimesCongr, ratioTimesZero.
- FiniteDecisionLaws actual finite law and label coverage, BinaryDecisionBounds.binaryRuleErrorBound, CommonReferenceBounds.commonReferenceErrorBound, commonReferenceZeroRadius and uniform-law equality witness.
- ScoreCountCorrespondence.tableFromRule, tableFromRulePerturbation, binaryHistoricalErrorBound, threeHistoricalErrorBound and ruleHistoricalErrorBound. The historical count correspondence is now accepted; do not rebuild or weaken it.

Proposed module: FiniteDecisionExamples.lean, importing accepted foundations. Freeze the exact candidate names and assumptions before source submission. No new dependency or change to accepted theorem bodies.

## 2. Mathematical obligation inventory

| Group | Proof objective | Acceptance condition |
| --- | --- | --- |
| E06 | Rational-grid hypotheses | Preserve the original positive center c, positive separation a, and 2*a <= c restriction (t = a/(2*c), 0 < t <= 1/4). Derive a <= c, positive mass, and reuse the exact one-draw distance results. Distinguish the three population laws on this rational grid only. |
| E07 | Actual finite word laws | Use the same accepted plus, minus and fair one-draw law objects in the actual finite independent word construction at arbitrary natural n. Derive the finite total-variation upper bounds by instantiation of the accepted word-law theorem. Do not equate the count law with the full word law. |
| E08 | Binary and neutral-label mathematical limitations | Instantiate the already accepted binary and common-reference finite lower-bound theorems in the stipulated two- and three-label toy examples. Use complete distinct finite labels, actual positive law normalization and the fair reference, and explicitly discharge the historical binary and three-label example premises. |
| E09 | Boundary conditions and equality witness | Use the actual empty-word agreement at n=0. Distinguish zero-radius lower bounds and uniform-law equality witnesses from the finite nonzero-radius inequalities; verify the admitted grid endpoint. |

## 3. Exact theorem scope and checks

E06–E07 are construction and identity obligations: no new model of observations is necessary. Use the already accepted finite Bernoulli laws and independent-word theorem as mathematical objects. The finite n upper bounds are not assumed equalities for general n, and a bound larger than one remains a possibly uninformative bound, not a contradiction.

E08 is an impossibility-result instantiation only. The binary and three-label lower bounds must be attached to the original abstract probability families with their correct normalization, complete support and finite hypotheses. Use the historical count bridge rather than treating unconstrained score numbers as probabilities. Keep the two-law binary sum-of-errors statement separate from the common-reference existence statement. Do not claim that either establishes a real-valued limit, a uniform recovery procedure, a practical sample requirement, or an optimization result.

E09 must keep the zero-observation case (n=0) and the uniform finite equality witness explicit. Equality at zero radius is a mathematical example, not a recommendation for a decision system. Any finite claim of sharpness beyond the verified equality case is out of scope. The neutral law is the actual fair reference, not a separate unnormalized row or a new observation type.

## 4. Regression and assurance

Use small exact Fraction textbook coin-law fixtures, including n=0, n=1, several small fixed finite lengths, the rational-grid endpoint, the distinct plus/minus/fair one-draw law identities, normalized finite-word masses, and the accepted lower-bound and uniform-law equality identities. Include invalid center/separation and grid restriction fixtures where the formal contract excludes them. Any numerical regression is only a finite witness, not a universal proof. No application data, optimization or operational performance evaluation.

Preserve all 626 ordered existing axiom reports, all 94 previous test methods, accepted modules, nine-package manifest, Lean/Mathlib toolchain, and frozen RC1. Explicit theorem/assumption inventory and exact source-to-audit correspondence required. Native compile, strict named empty-axiom audit, full regression, downloaded evidence SHA-256 and CRC, exact prior-report prefix and manifest, tested tree equality, merge and main replay are mandatory. Retain all failed evidence. No placeholders, unapproved choice/extensionality dependencies or relaxed axiom gate.

## 5. Closure boundary

After D08 passes and replays, reconcile all D01–D08 and E01–E09 in the statement inventory within the exact verified finite rational mathematical scope. Preserve the forty-group historical denominator and original RC1. Finite word-law bounds and finite mathematical limitation examples do not establish the real t -> 0 passage, general population identifiability outside the grid, pointwise consistency or infinite-family minimax limits. Those remain Batch 15. Batch 11D remaining finite risk/coverage mathematical interpretation, Batch 12 structural closure, later foundational choices, optional legacy unequal-input-denominator bridge, maintenance and independent mathematical review remain separate. No release authorization changes.

## Candidate submission — 2026-12-01

D08 / E06–E09 source candidates are submitted in [11C.2b2](ABSTRACT_BATCH11C2B2.md). FiniteDecisionExamples.lean contains 41 named declarations. The CoinGrid contract preserves positive center, positive separation and 2*delta <= center, the original one-draw laws and actual independent finite word laws are reused, and finite binary and three-label lower bounds invoke the accepted mathematical limitation and historical count-correspondence theorems. Six additional exact Fraction regression methods; 667 total required audit entries and 100 test methods. Empty-word agreement, zero-radius bounds, the actual uniform-law equality example and the admitted grid endpoint are explicit. Native verification, evidence checks, merge and main replay required before closure. No analytical limit or application-specific procedure is asserted.


## Batch 11C.2b2 acceptance — 2026-12-01

[D08 / E06–E09 accepted and merged](ABSTRACT_BATCH11C2B2.md) on the first attempt: 667 exact named empty-axiom reports, 100 tests, 191 build jobs, previous 626 ordered reports and manifest unchanged. Verified the textbook finite rational-grid Bernoulli mathematical limitations, actual independent word laws, historical theorem instantiations and zero-observation/equality boundaries. All planned D01–D08 groups passed native verification. Main replay passed and reconciled; all planned finite Batch 11C obligations are closed. Next [11D statement audit](BATCH11D_PLAN.md); general risk/coverage interpretation gaps, Batch 12 and analytical extensions remain open.
