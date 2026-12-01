# Batch 11C.2b — historical finite score-count correspondence and textbook Bernoulli limitations

2026-12-01 UTC. Proposed against [11C.2a acceptance](ABSTRACT_BATCH11C2A.md), merge 1fa4bed20d38fc929a05199297f9343ffc0c2b0e. Baseline: 586 named empty-axiom reports, 88 Python regression methods, 188 native build jobs. The main replay passed and is reconciled; executable source may proceed. This document is a proof construction plan, not an accepted proof.

## 1. Exact remaining scope

D05–D06 have been verified; the remaining D07–D08 obligations in [11C.2](BATCH11C2_PLAN.md) concern abstract finite rational probability and textbook mathematical impossibility bounds only. No operational inference, decision procedure, real-data evaluation, system integration or deployment. The finite rational grid results do not prove an analytic limit or an infinite-family minimax theorem.

Read M11–M12 in mathematics/FOUNDATIONS.md; preserve the original StatisticalLimits theorem statements and proofs. Accepted source interfaces:
- FiniteDecisionLaws.ruleLabelCountNormalization, labelSuccessCount, labelSuccessErrorCounts, labelErrorCount, ruleSuccessPerturbation.
- CommonReferenceBounds.referenceSuccessAtMostMean, commonReferenceErrorBound, commonReferenceZeroRadius, uniformRuleError, uniformRuleZeroRadiusEquality.
- StatisticalLimits.m12_commonLimitScoreBound, m11_binaryCommonLimitBound, m12_threeLabelBound and errorBound.
- FiniteLaw RatioEq, RatioLE, scaleRatio, ratioScaleEq, ratioAddCommon and VariationProperties ratioAddLE; FiniteChannels channelScale/rowCoeff positivity and factor identity are a verified constructive denominator pattern.
- BernoulliVariation gridPlus/gridMinus/gridFair and their exact one-draw TV distances; WordVariation.iidWordLaw, iidWordVariationBound, ratioTimesCongr, ratioTimesLE and iidWordZeroAgreement.

## 2. D07 — mathematical correspondence rather than a replacement proof

Proposed module: ScoreCountCorrespondence.lean. These are proof groups, not a frozen declaration count.

| ID | Proof group | Acceptance condition |
| --- | --- | --- |
| E01 | Common positive denominator | Derive one positive common denominator for the actual reference law, finitely many actual alternative laws, and explicit rational radius; prove each required positive factor identity. |
| E02 | Count normalization and perturbation | Derive the actual scaled reference/alternative counts and radius count; prove exact ratio agreement, reference sum, success unit bounds and the old perturbation premises. |
| E03 | Positional correspondence | Build a finite list of score pairs in the same order as the represented distinct label list. Prove length and membership correspondence in both required directions; retain label witnesses even when numerical score pairs coincide. |
| E04 | Invoke the historical theorem | Apply m12_commonLimitScoreBound to the constructed nonempty count list and derived premises; transport its actual witness back to the corresponding label. Relate the historical errorBound to the accepted additive probability form. |
| E05 | Historical specializations | Discharge the exact binary and three-label count theorem premises by the same construction; keep the original grid hypotheses explicit for the three-label theorem. |

Proof boundary: use positive natural counts and audited rational equality/order. Let the reference total and all represented alternative totals be the denominators of actual output laws, and include the radius denominator. Construct a common positive product denominator with explicit factors; reuse or instantiate the accepted finite product-factor pattern rather than relying on division, unstated divisibility, or new axioms. Scale the corresponding counts exactly. The reference sum must be derived from ruleLabelCountNormalization, not postulated; perturbation from the accepted finite inequality and explicit radius premise. Use a single actual common reference. Distinguish the label list from the numerical pair list; equal score pairs do not imply equal labels. The historical witness is existential, not a computable selection requirement. Explicitly type intermediate Ratio terms to avoid the 11C.1 R1 elaboration issue.

The final correspondence must actually invoke the historical finite count theorem and link its conclusion back to the finite rational probability statement. A new proof of a similar inequality alone does not close D07. A proof of all the arbitrary-k, binary and three-label finite premises is required; any incomplete bridge remains recorded as open.

## 3. D08 — fixed finite probability examples

Proposed module: FiniteDecisionExamples.lean.

| ID | Proof group | Acceptance condition |
| --- | --- | --- |
| E06 | Rational-grid hypotheses | Keep center c positive, separation a positive, and 2*a <= c explicit (the original t <= 1/4 restriction). Derive a <= c and the requisite positive law totals. |
| E07 | Actual finite word laws | Use iidWordLaw of the accepted plus, minus and fair laws at arbitrary finite natural n, with the established TV bounds and exact one-draw grid identities. Do not equate count laws with full-word laws. |
| E08 | Binary and neutral-label examples | Instantiate the verified finite binary error limitation and common-reference lower bound in the stipulated abstract textbook families; justify distinct complete label lists and actual finite premises, including the neutral fair law. |
| E09 | Boundary and witness checks | Handle n=0 via iidWordZeroAgreement; keep uniform-law equality at zero radius separate from the arbitrary-radius lower bound. If a finite upper radius exceeds one, it remains a valid possibly uninformative upper bound; do not claim sharpness. |

For D08, the finite product TV bound follows from the already accepted one-draw distance and finite word theorem. Use the same abstract law objects throughout; verify universe/type/denominator agreement. The result is a mathematical limitation for the stipulated finite probability families. The real t -> 0 passage, population identifiability outside the rational grid, pointwise consistency and infinite-family minimax closure remain separate analytical work in Batch 15. Do not present any finite result as a practical inference capability.

## 4. Regression and verification contract

Add small exact Fraction fixtures covering distinct represented labels with repeated numerical score pairs, unequal positive denominators, actual scaled reference counts, old score inequality correspondence, singleton and zero-radius cases, fixed binary/three-label finite rational-grid examples, n=0 and the stated grid endpoint. Numerical fixtures are witnesses, not universal proofs. No application data.

Preserve all 586 ordered existing axiom reports, all 88 test methods, accepted modules, nine-package manifest, toolchain and frozen RC1. Freeze the exact declaration/assumption inventory before implementation. No sorry, placeholders, relaxed axiom gate, classical choice or unapproved extensionality dependencies. Require native build, all exact named empty-axiom reports, full regression, downloaded evidence CRC and hashes, exact prior-report prefix and manifest, tested tree equivalence, merge and main replay. Retain all failed evidence. If E01–E05 require their own native gate, stage D07 first and keep D08 explicitly open; no obligation may disappear due to staging.

## 5. Closure boundary

Only after E01–E09 pass and replay may planned finite rational Batch 11C close. Update M11.02 and M12.01–02 in the statement inventory within the exact verified scope; retain the historical forty-group baseline and frozen RC1. Batch 11D remaining finite risk/coverage mathematical interpretation, Batch 12 structural closure, Batches 13–15 foundational decisions and analytical work, optional legacy unequal-input-denominator bridge, maintenance and independent review remain separate. No release authorization changes.

## Staged source submission — 2026-12-01

D07 / E01–E05 are submitted as [11C.2b1](ABSTRACT_BATCH11C2B1.md) for an independent native acceptance gate. ScoreCountArithmetic.lean contains 15 named candidates for exact denominator, ratio and list identities; ScoreCountCorrespondence.lean contains 25 named candidates linking actual finite probability data to the original arbitrary-k, binary and three-label count theorems. Six additional exact Fraction methods; 626 total audit entries and 94 methods required. D08 / E06–E09 remains a required separate 11C.2b2 stage. No obligation removed or analytical limit asserted. No application-specific inference or operational procedure.


## Batch 11C.2b1 acceptance — 2026-12-01

[D07 / E01–E05 accepted and merged](ABSTRACT_BATCH11C2B1.md) on the first attempt: 626 exact named empty-axiom reports, 94 tests, 190 build jobs, previous 586 ordered reports and manifest unchanged. Verified actual finite normalized score-count correspondence and original arbitrary-k, binary and three-label finite count-theorem transport. main replay passed and reconciled. Next [11C.2b2 detailed plan](BATCH11C2B2_PLAN.md) after replay. D08 / E06–E09, 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.2b2 acceptance — 2026-12-01

[D08 / E06–E09 accepted and merged](ABSTRACT_BATCH11C2B2.md) on the first attempt: 667 exact named empty-axiom reports, 100 tests, 191 build jobs, previous 626 ordered reports and manifest unchanged. Verified the textbook finite rational-grid Bernoulli mathematical limitations, actual independent word laws, historical theorem instantiations and zero-observation/equality boundaries. All planned D01–D08 groups passed native verification. Main replay passed and reconciled; all planned finite Batch 11C obligations are closed. Next [11D statement audit](BATCH11D_PLAN.md); general risk/coverage interpretation gaps, Batch 12 and analytical extensions remain open.
