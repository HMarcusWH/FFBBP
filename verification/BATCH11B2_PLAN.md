# Batch 11B.2 — normalized finite stochastic-row laws

Date: 2026-11-30. Proposed abstract finite rational probability campaign following [11B.1 R2](ABSTRACT_BATCH11B1.md), accepted and merged at fc9fd7ce39203fbe9db08475343b1541f8a619ed. The 439 exact named empty-axiom reports, 66 Python methods and 181 build jobs passed PR verification; post-merge native replay has passed and is reconciled. No proof is accepted by this plan.

## 1. Scope and interfaces

Use FiniteLaw.Law, RatioEq, RatioLE, totalMass, eventCount, probability, scaleAtoms, scaleMass, scaleEventCount, LawAgree and pushforward; FiniteProducts.eventCountAppend and weightedSum; FiniteSupport.support, commonSupport, covers, distinct, aggregateWeighted, commonCountMass and commonCountEvent; FiniteVariation.scaledExpectation, boundedExpectationOn, eventUpper and variationOnHalfL1; VariationProperties.variationLeast, variationCongr and ratio arithmetic. The accepted ConditionalScales construction supplies a recursive product-of-other-factors precedent, not a generic channel theorem. FiniteProbability.CountChannelRow and m14_finiteTVContraction retain their exact prior types.

Suggested files: FiniteChannels.lean (B09–B10); ChannelVariation.lean (B11); CountChannelBridge.lean (B12, if needed to keep the legacy representation separate). Freeze the declaration and assumption map before implementation. Existing files, toolchain, lockfile, original forty-group denominator and frozen RC1 must be preserved.

## 2. B09 — actual common-mass row composition

For arbitrary finite X and Y labels and K : X → Law Y, start with a positive common row mass c on an explicitly covering finite input support. Construct raw output atoms by concatenating each actual row after multiplying its weights by the corresponding raw input weight. Use structural recursion, not a supplied output-count premise. Prove total mass M*c where M is the actual positive input mass; derive positivity, and show arbitrary Boolean output-event count equals the actual input weighted sum of row-event counts. Include repeated labels and zero input weights. Normalized event probability must agree with the scaled expectation of the row-event count divided by c. Establish the deterministic point-row boundary.

## 3. B10 — unequal positive row denominators

For a distinct finite support covering both input laws, construct a positive common scale D as the product of actual row masses. Derive a positive coefficient k_x with k_x*m_x=D for each supported key by a structural product-of-other-factors recursion, recording key correspondence, uniqueness and coverage. Avoid division, classical choice, unchecked lookup and externally supplied normalization. A raw empty support may have product one but cannot cover a positive law. Build rescaled actual row laws and use B09. Show normalized row-event agreement with the original rows. Prove support independence via cross-multiplication of the derived scaled event counts and positive denominators, including added absent keys, reorderings and duplicate raw input labels. A support-dependent definition is permissible only with proved LawAgree equivalence to the canonical single-input construction. Separate law-representation congruence from raw list equality.

## 4. B11 — normalized common-channel variation

For the same K and common covering support, show each row-event count is at most D. Apply the existing support-local bounded-expectation inequality and the least-uniform-event-bound characterization to derive TV(PK,QK) ≤ TV(P,Q). Use actual normalized output laws from B09–B10; transfer across support-independent LawAgree. Prove the deterministic point-row channel agrees with the existing pushforward (not merely the inequality). All statements are about abstract finite rational laws, not real or measure-valued kernels.

## 5. B12 — legacy count-channel correspondence

FiniteProbability.CountChannelRow stores p, q and a List Nat of weights. The previous m14_finiteTVContraction proves pairRowL1(channelOutput rows) ≤ d*inputL1 rows under common positive row mass d and right-zero-padding. Derive actual indexed input and output laws when the input count sums coincide at a positive M. Show explicit column enumeration with the maximum represented row length and missing coordinates interpreted as zero; prove correspondence of the two scaled/added output count lists to actual weighted-law output atom counts. Derive input masses M and output masses M*d, match half-L1 normalization on both sides, and transfer the count inequality into RatioLE. For initially unequal rational input masses, require explicit common-denominator construction before this correspondence. Retain the old count theorem and all original premises. If the full padding or normalization bridge is not established, state the remaining representation obligation instead of marking B12 closed.

## 6. Regression and acceptance

Use independent exact Fraction aggregation on small toy laws only. Fixtures: equal row totals; unequal positive row totals; repeated input/output labels; zero input/row atom weights; disjoint and overlapping supports; added absent keys and reordered supports; deterministic point rows and constant rows; identical and unequal input normalization; ragged count matrices with explicit zero-padding and hand-checked normalized half-L1 agreement. Test universal propositions through native Lean, not finite numerical witnesses alone.

Preserve all 439 prior exact named reports and 66 methods. Require new named theorem map, exact empty-axiom reports for all new exposed material lemmas, successful native build, all old and new exact regressions, archive SHA-256/CRC, exact report and manifest identity, tested tree versus merge equality, retained failed evidence, main replay and explicit per-family scope reconciliation. No relaxation of the strict policy: constructive arithmetic and explicit equality transport; no unchecked quotient/extensionality, classical choice, native_decide, placeholders, or axiom allowlists. Do not mix warning cleanup, real/measure-theoretic extensions, private runtime, or release decisions into this campaign.

After B09–B12 acceptance, review M14.01 only within the proven finite rational scope; 11C (abstract randomized finite decision inequalities) and 11D (normalized risk/coverage) remain planned. Independent mathematical review and analytical Batches 13–15 remain open.

## Staged implementation decision — 2026-11-30

B09–B11 are submitted independently as 11B.2a to keep the constructive generic row-law normalization and contraction isolated from the legacy indexed ragged-matrix encoding. B12 remains required for full 11B.2 closure and will have a separate 11B.2b proof campaign after 11B.2a acceptance/replay. No obligation removed or counted as discharged. See [11B.2a candidates](ABSTRACT_BATCH11B2A.md) and [B12 staged plan](BATCH11B2B_PLAN.md).


## Batch 11B.2a acceptance — 2026-11-30

[B09–B11 accepted and merged](ABSTRACT_BATCH11B2A.md) on first attempt: 466 exact named empty-axiom reports, 71 tests, 183 build jobs, previous 439 ordered reports and manifest unchanged. main replay passed and reconciled. Actual normalized finite rational common-kernel TV contraction with unequal row denominators, support independence and deterministic-row agreement are verified. Proceed to [11B.2b detailed B12 plan](BATCH11B2B_PLAN.md) after replay. Legacy count-channel indexed/padded correspondence, 11C–D and later analytical and independent review remain open.


## Batch 11B.2b R1 acceptance

[B12 accepted and merged](ABSTRACT_BATCH11B2B.md): 521 exact named empty-axiom reports, 77 tests, 185 build jobs. The earlier 466 ordered reports and manifest are unchanged; initial failed compiler log and successful report retained. C01–C07 verified in equal-positive-input-total finite rational scope; optional unequal-input-denominator legacy generalization not asserted. B01–B12 accepted within planned finite scope, with final main replay passed and reconciled. Next [11C detailed staged plan](BATCH11C_PLAN.md) after replay. 11D, Batch 12 and analytical extensions remain open.
