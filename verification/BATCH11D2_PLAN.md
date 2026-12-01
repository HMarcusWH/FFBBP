# Batch 11D.2 — normalized fixed parity examples

2026-12-01 UTC. Proposed against [11D.1 acceptance](ABSTRACT_BATCH11D1.md), merge 913bf04271f2bfcfc2cba934bf6fc52ba83ee2fd. Native pre-merge baseline: 685 exact named empty-axiom reports, 102 Python methods and 192 native build jobs. The main replay passed and is reconciled; executable source may proceed. This document proposes a narrowly scoped mathematical proof-assurance stage, not accepted proofs.

## 1. Scope and choice

Select M03.02 and M14.02 from the eight remaining direct interpretation gaps in the [11D fixed-example audit](BATCH11D_FIXED_EXAMPLE_AUDIT.md). Both are elementary, fixed finite probability counterexamples in the public exposition, share parity pushforward semantics and require no signed covariance representation or analytic extension. This staging choice leaves the other six reviewed gaps and the separately recorded 11D statement-review entries open.

Sources: mathematics/FOUNDATIONS.md (M03 and M14); AbstractExamples.m03_coinParityCounts and m14_parityLoss in FFBBP.lean; the accepted finite probability, product, pushforward, and variation interfaces. Work is confined to the fixed textbook examples and their proof/representation correspondence. No applied inference, estimation, optimization, operational integration or real-world data.

## 2. Fixed example obligations

| ID | Mathematical review/proof obligation | Required boundary |
| --- | --- | --- |
| P01 | Original M03.02 coin parameters and normalized product-law example | Retain exactly the two stipulated independent Bernoulli pairs and their positive finite weights; show correspondence to the historical denominator-24 coordinates and normalized joint law. |
| P02 | Equal parity laws and differing joint probabilities | Verify the two fixed parity probabilities, actual parity-law agreement, and the distinct fixed product probabilities; retain the existing non-swap evidence. Do not infer a general identified-set or recovery procedure. |
| P03 | Original M14.02 face-law example | Use the two fixed equally weighted face lists and the same parity map from the original statement, with actual positive finite law normalization and exact historical row correspondence. |
| P04 | Fixed TV separation and equality after the map | Verify the stipulated pre-map and post-map TV values and the actual mapped-law agreement for these two laws. Keep the existing general finite contraction theorem separate. |

For M03.02, the original theorem checks the two parity numerators 216 and 216, product numerators 36 and 24, and non-swap coordinates (6,6) and (3,8) on the denominator-24 grid. The normalized fixed example has parity 3/8 for each and product probabilities 1/16 versus 1/24. The exact law and parity-event correspondence are the new assurance obligations; the previous count theorem remains unchanged. Do not present the two evaluations as a proof of all real-parameter parity formulas.

For M14.02, the original face lists [1,2] and [3,4] are distinct and disjoint, and their mapped parity lists agree. The two fixed unit-weight finite laws should be verified to have TV one before the map and zero afterward, and actual LawAgree of their pushforwards. A list equality alone is not the final normalized statement.

## 3. Reuse and source boundary

Proposed separate module FixedParityExamples.lean, with additive historical-representation correspondence statements in the root where the old AbstractExamples data are defined. Use existing FiniteLaw, FiniteProducts, SamplingMoments, FiniteVariation and VariationProperties; actual names inspected at the accepted merge include SamplingMoments.bernoulliLaw and bernoulliSuccess, product and productRectProbability, pushforward and pushforwardProbability, LawAgree, totalVariation and variationZeroIff. Preserve all original declarations. Freeze the exact theorem inventory before submission; no unsupported declaration or test count.

Review exact rational fixed-fixture calculations independently in the existing Python regression source. Include the two original coin pairs, the two original face lists, positive mass, parity probability and law correspondence, differing product probabilities, and original/mapped TV values. Numerical checks are finite witnesses, not universal proofs.

## 4. Gates and next boundary

Preserve the 685 ordered existing axiom reports, all 102 previous regression methods, accepted modules, nine-package manifest, Lean/Mathlib toolchain, and frozen RC1. Require native compilation, strict exact named empty-axiom audit, full regression, downloaded evidence SHA-256 and CRC, exact prior-report prefix and manifest, tested tree equality, merge and main replay. Retain all failed evidence; no relaxed axiom gate.

The remaining reviewed groups M04.02, M05.02–03 and M16.01–03 retain their separate interpretation gaps. M05.04 and the numerical mixture core M06.02 already have accepted actual-law evidence; do not duplicate them. Other 11D statement reviews, Batch 12 structural closure, later real/measure-theoretic/analytic decisions, maintenance, licensing, independent review and release authorization remain separate. No operational capability or general inference theorem is introduced.

## Source submission

[11D.2 candidates](ABSTRACT_BATCH11D2.md): M03.02 and M14.02 only, using the original fixed Bernoulli pairs and face lists, actual normalized finite laws and direct data correspondence to the historical examples. Nineteen named theorem candidates in FixedParityExamples.lean, three additive historical correspondence theorem candidates in FFBBP.lean, and two additional exact Fraction regression methods. 707 exact named audit entries and 104 test methods required. Other fixed examples and statement-review obligations remain open. No new proof accepted before native verification and replay.


## Batch 11D.2 acceptance — 2026-12-01

[M03.02 and M14.02 accepted and merged](ABSTRACT_BATCH11D2.md) on the first native compilation attempt: 707 exact named empty-axiom reports, 104 tests, 193 build jobs, previous 685 ordered reports and manifest unchanged. Verified actual normalized fixed parity counterexamples and original data correspondence. Two new groups pass native verification; main replay passed and reconciled. Six other reviewed direct interpretation gaps remain. Next [11D.3 finite mathematical review](BATCH11D3_PLAN.md). No general inference, signed covariance or analytical result asserted.
