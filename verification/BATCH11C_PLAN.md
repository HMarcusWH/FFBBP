# Batch 11C — finite randomized decision inequalities

Proposed after the verified and merged [11B.2b R1](ABSTRACT_BATCH11B2B.md), merge 917398af63b04fa386b8eaf89f3895c4fe0147d1. The baseline is 521 named empty-axiom reports, 77 exact Python methods, 185 Lean build jobs. The main replay passed and is reconciled; new executable source may proceed. This document is a construction plan, not an accepted proof. Scope: abstract finite rational probability and textbook counterexamples only; no application-specific inference, operational decision procedures, real-data evaluation or deployment.

## 1. Statement-level targets and source of truth

Read mathematics/FOUNDATIONS.md M11–M12 and the historical [statement inventory](ABSTRACT_STATEMENT_INVENTORY.md). The accepted finite score-count theorems in StatisticalLimits.lean (blob 359838c41381028b0b5b3d38333c09a94d30e901) are m11_binaryCommonLimitBound, m12_commonLimitScoreBound and m12_threeLabelBound. They currently require the common-reference score sum and perturbation inequalities as explicit input premises. Their statements and proofs must remain intact. The new objective is to derive actual finite-law normalization and those finite inequalities, rather than treat arbitrary score counts as normalized probabilities.

Use the actual FiniteLaw RatioEq/RatioLE, LawAgree, probability and event complement; FiniteSupport support/occurs/distinct/covers, sumOn and aggregateWeighted/aggregateEvent; FiniteVariation eventUpper and boundedExpectationOn; VariationProperties ratioAddLE, ratioAddCongr, variationCongr and boundedExpectationBoth; FiniteChannels channelLaw and channelOnAgreement; ChannelVariation channelVariationBound and deterministicChannelAgreement; accepted BernoulliVariation grid distances and WordVariation finite product bounds. Use the existing constructive arithmetic and ratio interfaces, not an independent floating point representation.

| Group | Missing finite subclaim |
| --- | --- |
| M11.01 | Finite rational sign/fair one-draw distance already verified in 11B.1; do not redo it. |
| M11.02 | Derive actual randomized finite rule probability normalization and the two-law sum-of-errors inequality. |
| M12.01 | Derive common-reference score normalization and a finite k-label perturbation bound with an actual uniform-law equality witness. |
| M12.02 | Connect the finite rational three-label example to the same actual-law bounds, preserving its stated premises. |

No real convergence, infinite-family minimax supremum or SLLN passage is established by these finite targets. Those remain Batch 15.

## 2. Staged implementation and acceptance gates

Separate 11C.1 (rule-law representation, normalization, binary finite inequality) from 11C.2 (finite common-reference k-label bound, uniform-law witness, historical score-count correspondence and rational-grid instances). Both are required for the proposed 11C scope. This split avoids interleaving label-support/denominator normalization with the later common-reference proof. Proposed 11C.1 modules: FiniteDecisionLaws.lean and BinaryDecisionBounds.lean. Proposed 11C.2 modules: CommonReferenceBounds.lean and FiniteDecisionExamples.lean, with proof-support modules only when necessary. Names are provisional until exact declaration and assumption maps are frozen before source drafting.

### 11C.1 — D01–D04

D01. Actual normalized finite rule law. Use a nonempty distinct finite list of abstract labels and an actual finite rational law over those labels for each abstract observation, with explicit support coverage of every relevant raw row label (including zero-weight rows). Reuse channelLaw on actual observation laws to obtain the output law. Derive label-support closure of its output; distinguish construction of an actual normalized law from a supplied vector of correct-classification scores. Allow repeated raw labels and unequal positive row denominators, but not omitted positive output mass.

D02. Probability accounting. For the actual output law, derive exact normalization on the chosen label list via atom-count aggregation on complete distinct support and the positive actual total mass. Derive success at an abstract label as its atom probability and error as its complement event, prove the normalized success-plus-error identity and both unit bounds. Derive the finite label sum of probabilities as one; do not assume independently normalized or signed scores. Explicitly cover zero-weight labels, empty raw support rejection and singleton label boundary. The common finite probability representation must use RatioEq for equality across different denominators.

D03. Probability perturbation. Use the existing common-channel contraction and two-sided event inequalities to derive the finite abstract output event inequalities. Show exactly which probabilities correspond to the old finite score semantics. Preserve arbitrary finite rational row denominators and duplicate raw rows. The deterministic special case must agree with the accepted pushforward semantics. These are mathematical statements about abstract laws, not an implemented classifier.

D04. Binary finite inequality. Under exactly two distinct complete labels, use normalized success/error complement identities and the accepted TV event estimate to derive the sum-of-errors lower bound from actual probabilities. State the inequality without negative natural subtraction, e.g. oneRatio <= error(P)+error(Q)+TV(P,Q), with the two error events attached to their own labels. Prove the two-label normalization before using the complement relation. Cross-multiplied equivalent forms must be linked by RatioEq/RatioLE. Prove the finite bound only, not the limiting 1/2 minimax statement for an infinite family.

### 11C.2 — D05–D08 (after 11C.1 acceptance and replay)

D05. Common-reference normalization and finite witness. For a finite nonempty distinct list of k abstract labels, derive actual reference-law scores by atom counting on one normalized output law. Prove existence of a represented label with reference success at most 1/k using the actual finite sum, preserving the label witness (not merely an unlabelled minimum score). Use a finite family of actual observation laws with a stipulated common reference and explicit finite rational TV radius. Derive the corresponding perturbation premise from D03, and an error lower bound in additive cross-multiplied form, retaining k=1 and zero-radius boundary cases. Do not equate this finite statement with an infinite-family limit.

D06. Actual uniform-law witness. Construct an actual finite constant law with unit weights on the complete distinct label list. Prove mass k, per-label atom mass one, probability 1/k and complement (k-1)/k, and agreement of the induced output law with that constant law. Check equality at the zero-radius reference bound and separately record the constant error probability on arbitrary finite input laws. This is an existence/sharpness witness in the abstract theorem, not an operational decision recommendation.

D07. Historical count-theorem correspondence. Link the actual normalized reference and alternative-label probabilities to the accepted StatisticalLimits score-count theorem using explicitly constructed positive common denominators and exact cross multiplication. If necessary, construct a product-of-other-denominator scale using the audited constructive factor pattern from 11B.2a. Preserve a positional label correspondence even if several labels have equal score pairs. Prove the reference score sum, each bounded success count, and the common perturbation premise rather than merely supplying them. Establish the legacy binary and three-label specializations only under their original premises. If the full normalized-to-count correspondence needs another substage, retain it as an explicit unresolved obligation.

D08. Finite rational-grid illustrations. Reuse the already proved one-draw sign/fair distances and arbitrary finite word-law bounds. Derive the corresponding finite perturbation inequalities for the specified binary and three-label abstract Bernoulli families (including the neutral label, n=0, permitted positive rational parameters and their stated grid restriction). Distinguish the nonnegative finite upper bound from any assertion of convergence or population-wide uniform recoverability. Never substitute a count-law for a full-word law without the accepted coarsening relation. Uniform guess remains a mathematical equality witness; no model-specific procedure, data or benchmark enters this campaign.

## 3. Regression and assurance

Use small abstract exact Fraction fixtures and independent enumeration to check actual output probability normalization, two-label complement, unequal positive row denominators, repeated and zero-weight rows, finite score perturbation, constant uniform-law normalization, finite k-label lower-bound witnesses and the binary/three-label finite rational-grid identities where formalized. Include invalid empty or duplicate label lists, uncovered output atoms, k=1, zero-radius, n=0 and unequal-denominator cases. Tests are finite witnesses, not universal proofs. No application data or operational evaluation.

Preserve all 521 prior ordered empty-axiom reports, all 77 prior methods, accepted foundation modules, toolchain and nine-package manifest, and frozen RC1. Explicit theorem-to-obligation map and audited assumption discharge are required. No placeholders, sorry, classical choice, native_decide, unapproved quotient/extensionality dependencies or relaxed axiom gate. Use actual positive-denominator Ratio arithmetic; avoid unverified cancellation or simp dependencies. Native compile, exact empty-axiom checks for all new material endpoints, all old and new exact regressions, downloaded archive hash and CRC, exact report and manifest comparison, tested tree identity, merge and main replay are mandatory. Retain all failed evidence. No declaration-count target is imposed before source inventory.

## 4. After 11C

Only after both stages pass may M11.02 and M12.01–02 be updated within their actually discharged finite rational scope. Batch 11D remains normalized risk, coverage and remaining fixed-example interpretation work. Batch 12 structural closure and Batches 13–15 analytical/measure-theoretic extensions remain separate. The optional unequal-input-denominator legacy B12 bridge and broader statement audit, maintenance, licensing and independent review remain explicit outstanding items. No release authorization changes.

## 11C.1 candidate submission — 2026-12-01

D01–D04 source candidates are submitted in [11C.1](ABSTRACT_BATCH11C1.md). FiniteDecisionLaws.lean contains 30 named candidates and BinaryDecisionBounds.lean contains 8. The nonempty distinct label-space contract explicitly requires coverage of every raw row label, even zero-weight occurrences. Actual canonical finite output composition, normalization and complement counts, abstract event perturbation and finite binary error lower bound are linked to accepted finite-law interfaces. The inequality is additive in nonnegative ratios; no limiting minimax result is claimed. D05–D08 remain 11C.2. All 521 prior ordered reports, 77 methods, accepted modules, toolchain, manifest and frozen RC1 are preserved. Native compilation, strict audit, regression, evidence, merge and main replay are required before acceptance.


## Batch 11C.1 R1 acceptance — 2026-12-01

[D01–D04 accepted and merged](ABSTRACT_BATCH11C1.md): 559 exact named empty-axiom reports, 83 tests, 187 build jobs. Earlier 521 ordered reports and manifest unchanged; original failed log and successful report retained. Actual finite label-law normalization, complement identities and binary sum-of-errors lower bound verified in finite rational scope. main replay passed and reconciled. Next [11C.2 detailed plan](BATCH11C2_PLAN.md) after replay. D05–D08, 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.2a acceptance — 2026-12-01

[D05–D06 accepted and merged](ABSTRACT_BATCH11C2A.md) on the first attempt: 586 exact named empty-axiom reports, 88 tests, 188 build jobs, previous 559 ordered reports and manifest unchanged. Verified finite common-reference mathematical lower bounds, represented-label averaging and actual uniform-law equality witness, within finite rational scope. main replay passed and reconciled. Next [11C.2b detailed plan](BATCH11C2B_PLAN.md) after replay. D07–D08, 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.2b1 acceptance — 2026-12-01

[D07 / E01–E05 accepted and merged](ABSTRACT_BATCH11C2B1.md) on the first attempt: 626 exact named empty-axiom reports, 94 tests, 190 build jobs, previous 586 ordered reports and manifest unchanged. Verified actual finite normalized score-count correspondence and original arbitrary-k, binary and three-label finite count-theorem transport. main replay passed and reconciled. Next [11C.2b2 detailed plan](BATCH11C2B2_PLAN.md) after replay. D08 / E06–E09, 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.2b2 acceptance — 2026-12-01

[D08 / E06–E09 accepted and merged](ABSTRACT_BATCH11C2B2.md) on the first attempt: 667 exact named empty-axiom reports, 100 tests, 191 build jobs, previous 626 ordered reports and manifest unchanged. Verified the textbook finite rational-grid Bernoulli mathematical limitations, actual independent word laws, historical theorem instantiations and zero-observation/equality boundaries. All planned D01–D08 groups passed native verification. Main replay passed and reconciled; all planned finite Batch 11C obligations are closed. Next [11D statement audit](BATCH11D_PLAN.md); general risk/coverage interpretation gaps, Batch 12 and analytical extensions remain open.
