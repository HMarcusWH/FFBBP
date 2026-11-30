# Batch 11C.1 — actual finite label laws and binary error limitation candidates

Baseline: accepted and replayed 11B.2b R1, main f1bf801f8619f69a7967badebadbb12d011a426d. Scope: abstract finite rational probability and textbook counterexamples only. This is a source candidate submission, not acceptance. [11C staged plan](BATCH11C_PLAN.md).

## Representation and theorem boundary

A label space has a nonempty distinct list of labels. A finite rule is a family of actual positive finite row laws over those labels, with coverage of every raw occurrence (including zero weights) for every row. The output law is exactly the existing canonical finite composition; no separate operational inference algorithm or assumed normalized vector of scores is introduced. Coverage is proved on raw scaled atoms and the actual recursive concatenation. Probability normalization is derived from the accepted complete-support count aggregation, and a finite recursive sum of the actual label probabilities is linked to the normalized count sum by RatioEq.

Success is the atom probability of an abstract label, and error its complementary event. The complement count, both unit bounds, singleton and absent-label boundaries, and rejection of empty covers or all-zero laws are explicit. The common abstract row family inherits the existing finite channel contraction, yielding two-sided output-event perturbation inequalities and the deterministic point-row equivalence. The binary error lower bound first establishes complete two-label count normalization and complement identities, then derives the additive finite inequality via the existing TV event upper bound. The final result is oneRatio <= error(P,a)+error(Q,b)+TV(P,Q), stated via RatioLE and its exact cross-multiplied form. No infinite-family minimax or real analytical limit is claimed.

## Obligation map

| Obligation | Candidate endpoints | Boundary |
| --- | --- | --- |
| D01 | FiniteDecisionLaws.scaledAtomsOccurrence, scaledAtomsCover, channelAtomsLabelCover, ruleOutputCover, ruleOutputMass, ruleOutputEventScore | Actual normalized output construction and complete raw label cover. |
| D02 | FiniteDecisionLaws.labelSuccessCount, labelSuccessErrorCounts, labelErrorCount, labelSuccessError, labelSuccessBounds, labelErrorBounds, labelProbabilitySumCount, labelMassUnit, labelCountNormalization, labelProbabilityNormalization, ruleLabelCountNormalization, ruleLabelProbabilityNormalization, labelZeroSuccess, ruleOutsideLabelZero, noEmptyLabelCover, noZeroWeightLaw, singletonCount, singletonSuccess, singletonError | Derived exact count and probability normalization, complement, unit bounds and boundary cases. |
| D03 | FiniteDecisionLaws.ruleSuccessScore, ruleEventPerturbation, ruleSuccessPerturbation, ruleErrorPerturbation, deterministicRuleAgreement | Actual finite probability and score interpretation, two-sided TV perturbation and point-row law agreement. |
| D04 | BinaryDecisionBounds.binaryKeysDistinct, binaryCountNormalization, binarySuccessNormalization, binaryErrorIdentities, binaryLawErrorBound, binaryRuleNormalization, binaryRuleErrorBound, binaryRuleErrorCrossBound | Complete two-label normalization, errors on their own labels and finite error lower bound. |

The full historical score-count correspondence, finite common-reference k-label bound, uniform-law equality witness and finite rational-grid illustrations remain D05–D08 in 11C.2. Analytical convergence and infinite-family minimax results remain Batch 15. No application-specific inference, operational decision procedure, real-data evaluation or deployment is included.

## Exact named audit inventory

- FFBBP.FiniteDecisionLaws.scaledAtomsOccurrence
- FFBBP.FiniteDecisionLaws.scaledAtomsCover
- FFBBP.FiniteDecisionLaws.channelAtomsLabelCover
- FFBBP.FiniteDecisionLaws.ruleOutputCover
- FFBBP.FiniteDecisionLaws.ruleOutputMass
- FFBBP.FiniteDecisionLaws.ruleOutputEventScore
- FFBBP.FiniteDecisionLaws.labelSuccessCount
- FFBBP.FiniteDecisionLaws.labelSuccessErrorCounts
- FFBBP.FiniteDecisionLaws.labelErrorCount
- FFBBP.FiniteDecisionLaws.labelSuccessError
- FFBBP.FiniteDecisionLaws.labelSuccessBounds
- FFBBP.FiniteDecisionLaws.labelErrorBounds
- FFBBP.FiniteDecisionLaws.labelProbabilitySumCount
- FFBBP.FiniteDecisionLaws.labelMassUnit
- FFBBP.FiniteDecisionLaws.labelCountNormalization
- FFBBP.FiniteDecisionLaws.labelProbabilityNormalization
- FFBBP.FiniteDecisionLaws.ruleLabelCountNormalization
- FFBBP.FiniteDecisionLaws.ruleLabelProbabilityNormalization
- FFBBP.FiniteDecisionLaws.labelZeroSuccess
- FFBBP.FiniteDecisionLaws.ruleOutsideLabelZero
- FFBBP.FiniteDecisionLaws.noEmptyLabelCover
- FFBBP.FiniteDecisionLaws.noZeroWeightLaw
- FFBBP.FiniteDecisionLaws.singletonCount
- FFBBP.FiniteDecisionLaws.singletonSuccess
- FFBBP.FiniteDecisionLaws.singletonError
- FFBBP.FiniteDecisionLaws.ruleSuccessScore
- FFBBP.FiniteDecisionLaws.ruleEventPerturbation
- FFBBP.FiniteDecisionLaws.ruleSuccessPerturbation
- FFBBP.FiniteDecisionLaws.ruleErrorPerturbation
- FFBBP.FiniteDecisionLaws.deterministicRuleAgreement
- FFBBP.BinaryDecisionBounds.binaryKeysDistinct
- FFBBP.BinaryDecisionBounds.binaryCountNormalization
- FFBBP.BinaryDecisionBounds.binarySuccessNormalization
- FFBBP.BinaryDecisionBounds.binaryErrorIdentities
- FFBBP.BinaryDecisionBounds.binaryLawErrorBound
- FFBBP.BinaryDecisionBounds.binaryRuleNormalization
- FFBBP.BinaryDecisionBounds.binaryRuleErrorBound
- FFBBP.BinaryDecisionBounds.binaryRuleErrorCrossBound

## Regression contract and disposition

Six new exact Fraction methods cover label-contract rejection and raw occurrence closure, normalized label probabilities and complements including singleton/zero weights, independent rational mixture score identity, two-sided event perturbation, deterministic point-row agreement, and the finite binary error lower bound on small abstract laws. These are numerical witnesses, not universal proofs. The original 40-group historical denominator is unchanged.

SUBMITTED — 38 new named candidate declarations (30 finite law and 8 binary bound), 559 required exact empty-axiom reports, 83 Python regression methods. All 521 prior audit entries and 77 methods preserved; existing foundation modules, lockfile, toolchain and frozen RC1 unchanged. Require successful native build, all exact named empty-axiom reports, all regression methods, actual downloaded archive SHA-256 and CRC, exact report and manifest identity, tested tree versus merge equality, retained failed evidence, main replay and scope reconciliation before D01–D04 acceptance. No new axioms or relaxed policy.
