# Batch 11B — independent-product and common-channel variation

Date: 2026-11-30. Proposed construction campaign following [Batch 11](BATCH11_PLAN.md) and [accepted 11A R1](ABSTRACT_BATCH11A.md). Current accepted baseline: 386 exact named empty-axiom reports, 60 Python test methods and 178 Lean build jobs. PR #11 is merged and its [main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46464478952) passed and is reconciled. This plan is not an implemented proof or acceptance. All work is abstract finite rational probability on generic types and small mathematical examples.

## 1. Stage boundary and verified interface

Separate two independently gated proof stages:

- **11B.1 (next PR):** arbitrary Boolean event sections on actual independent products, equality for a common factor, general two-factor additive TV bound, recursively constructed finite independent word laws, and explicit Bernoulli/count-law and finite horizon identities.
- 11B.2: common finite stochastic-row laws. Derive normalized output weights and an expectation identity, then contract TV; bridge the earlier CountChannelRow theorem to the normalized representation where exact correspondence can be proved.

This split keeps the product proof independent of the more elaborate unequal-row-denominator normalization. Both stages are required for the proposed 11B scope. Do not equate any finite-n inequality with a real convergence theorem or a minimax result.

Use the actual accepted interfaces:
- FiniteProducts.lean (41a6dbf9d827d4af10739c6ce525c633fa880ba2): rowAtoms, productAtoms, rowMass, productMass, product, eventCountAppend, eventCountCongr, probabilityCongr, productRectCount, productRectProbability, productMarginalLeft/Right.
- FiniteSupport.lean (eecaf651c790d8998ca7e4fa39e1349fc60870e4): commonSupport, supportDistinct/Exact, commonSupportCoversLeft/Right, atomCount, sumOn, aggregateWeighted/Mass/Event, commonCountEvent/Weighted/Mass, commonDenPositive.
- FiniteVariation.lean (0e2ff25dafffde2106610a840d70583eef3a6d3b): totalVariationOn, totalVariation, variationOnHalfL1, scaledExpectation, boundedExpectationOn, boundedExpectation, eventUpper, eventAttainment.
- VariationProperties.lean (552ee1d1b495431bf798aeab9c4dbd380ca0f615): ratioAddLE/Comm/Assoc, variationLeast, variationCharacterization, variationZeroIff, variationSymmetry, variationReflexive, variationTriangle, variationPushforward, variationCongr, variationUnitBound.
- SamplingMoments.lean (1398d97a6bf16f24813e91e9faea3ee40e77e918): actual Bernoulli law, sampleWordLaw, sampleCountLaw, sampleWordCountAtoms/Agreement, sampleMassPower, sampleWordSupport.
- Reuse FiniteLaw, FiniteMoments, FiniteArithmetic, SamplingArithmetic.exactDifference, and audited ratio equality/order/scale lemmas. Use explicit typed equality chains. Do not repeat the unverified Nat.add_left_cancel route that introduced propext in 11A.

Suggested new modules: ProductVariation.lean (B01–B04), WordVariation.lean (B05–B08); subsequently FiniteChannels.lean and ChannelVariation.lean (B09–B12). No changes to existing accepted modules. Further proof-support module only if necessary, with every exposed theorem audited.

## 2. B01 — product event sections

For actual raw lists xs : List (X × Nat), ys : List (Y × Nat), and arbitrary Boolean E : X × Y -> Bool, prove the exact section identity
  eventCount (productAtoms xs ys) E
    = weightedSum xs (fun x => eventCount ys (fun y => E (x,y))).
Prove the inner row identity by list recursion and selected multiplication, then the full identity using eventCountAppend and explicit distributivity. Prove the reversed section sum over ys by a second finite recursion or a constructive double-sum interchange with no unproved function extensionality or list permutation. Unlike productRectProbability this covers every Boolean event, not only rectangles.

For laws L and R, set f_E(x)=eventCount R.atoms (fun y => E(x,y)) and c=totalMass R.atoms>0. The accepted eventCountBounds gives f_E<=c for all x. Derive RatioEq of probability (product L R) E and scaledExpectation L f_E c R.positive, from the raw identity and productMass. Derive the corresponding formula for the opposite coordinate, with the correct denominator order. No row score or normalized mass premise may be independently supplied in place of this derivation.

## 3. B02–B04 — common factor and two-factor inequality

Apply boundedExpectation to the event-section score and then variationLeast to obtain
  TV(product L R, product K R) <= TV(L,K)
for arbitrary finite L,K : Law X and R : Law Y, with explicit DecidableEq instances for X,Y. The reverse inequality follows by variationPushforward on Prod.fst and variationCongr using the two accepted productMarginalLeft equalities. Thus prove RatioEq, not merely an upper bound. Repeat on the other coordinate using the reversed section formula and productMarginalRight.

For arbitrary L,K : Law X and R,S : Law Y, choose the actual intermediate product (K,R), apply variationTriangle, the two common-factor equalities, and ratioAddLE or ratioLeCongr to obtain
  TV(product L R, product K S) <= TV(L,K) + TV(R,S).
Also record the independent unit upper bound (already established for every pair of laws). No assumption of identical normalizing masses, distinct raw atoms, or common input support. Establish product-law congruence from zero-TV iff LawAgree and the proved bound, if needed to identify the word constructors. Any stronger overlap or coupling inequality is optional, not part of this acceptance target.

## 4. B05–B06 — arbitrary finite independent word length

Construct a generic iidWordLaw (L : Law X) : Nat -> Law (List X), using the unit-mass empty word at zero and the same recursion as the accepted sampleWordLaw: take the actual independent product with L and push forward along cons (new symbol :: previous word). Prove:
- the actual mass recurrence and mass (totalMass L.atoms)^n;
- every raw label is a length-n word, including zero-weight rows;
- agreement at n=0 for any L,K;
- for arbitrary n, TV(iidWordLaw L n, iidWordLaw K n) <= n*TV(L,K), with n multiplication represented by a positive-denominator Ratio (numerator n*r.num, denominator r.den or equivalently ratioMul by n/1). Establish the zero and successor arithmetic identities and monotonicity needed for induction; do not assume powers of raw law mass already form normalized probability.
Use deterministic pushforward contraction on cons, the actual two-factor inequality, and the induction hypothesis. Preserve n=0, endpoint probabilities and duplicate labels. The n*TV bound may exceed one; keep the unit bound separate. This is a fixed finite-n theorem, not an asymptotic limit.

## 5. B07 — Bernoulli and count-law specialization

For actual bernoulliLaw p q hp, bernoulliLaw r s hr with hp : 0<p+q, hr : 0<r+s, use the complete distinct support [0,1] and the accepted support independence and half-L1 identity. Prove the one-draw distance is exactly
  gap(p*(r+s), r*(p+q)) / ((p+q)*(r+s)).
Establish the complementary coordinate difference by explicit mass equality; support both positive-denominator laws even at p=0 or q=0. Specialize to the equal-mass rational grid p=(c+a), q=(c-a), r=(c-a), s=(c+a), c>0 and 0<a<=c/2 (M11's t=a/(2c)), and compare to the fair Bernoulli(c,c). Prove exact one-draw sign-versus-sign distance 2t and sign-versus-fair distance t using constructive arithmetic. If any specialized grid correspondence needs a separate lemma, expose and audit it; never infer it merely from the original fixed count theorem.

Prove the generic iidWordLaw agrees with the existing actual sampleWordLaw at each n, preferably by structural raw equality or an explicit event-law congruence proof. Apply the arbitrary-n bound to sampleWordLaw for any rational weights and obtain the corresponding sampleCountLaw bound using sampleWordCountAgreement plus variationPushforward on wordCount and variationCongr. Verify word and count laws are distinct objects; the full-word law, not the coarsened count law, is the source of the full-product bound.

## 6. B08 — finite horizon special case (M05.04)

For actual Bernoulli(p,q) word law and the all-zero word law at the same n, prove the all-zero word event mass is q^n with total mass (p+q)^n. Use the actual word recursion and product/section identity; prove that the zero-endpoint law is concentrated on the unique all-zero length-n word (allow zero-weight nonzero words). Derive the TV identity between a point law and any finite law as one minus its probability of that point, in positive-denominator natural form, using event attainment or the explicit support formula. Then prove
  TV(zero-word law, sampleWordLaw p q n)
      = ((p+q)^n - q^n)/(p+q)^n
with the needed order q^n <= (p+q)^n proved, and denominator positivity derived. Cover n=0, p=0, q=0. This links the old M05.04 rational count horizon identity to the actual normalized full word distribution. Neither limiting behavior is established here; leave the real convergence arguments to the analytical track.

| ID | 11B.1 proof family |
| --- | --- |
| B01 | Exact arbitrary event-section and normalized score identities, both coordinates |
| B02 | Common-right-factor TV equality via section bound and marginal |
| B03 | Common-left-factor TV equality via reversed sections and marginal |
| B04 | General independent two-factor sum bound, unit bound and needed congruence |
| B05 | Generic independent word-law construction, actual mass and length accounting |
| B06 | Arbitrary finite-length n*TV bound by induction from actual laws |
| B07 | Exact Bernoulli one-draw and rational midpoint-grid distances; actual word/count specializations |
| B08 | Actual finite horizon TV identity and endpoint/zero-length cases |

These are eight proof families, not a prescribed theorem count. If the arbitrary event-section layer requires a helper campaign, record that split explicitly rather than weakening a statement.

## 7. 11B.2 — normalized common finite stochastic rows (following 11B.1)

Proposed second-stage obligations:
- B09: actual row kernel K : X -> Law Y. First construct a raw common-row-mass channel, with explicit c>0 and proof that row masses equal c on the required input support. Multiply each input atom weight by each actual row weight and concatenate. Prove total output mass M*c and the arbitrary output-event count equals weightedSum of row event counts. Duplicates and zero input weights are permitted.
- B10: remove the equal-row-mass restriction on arbitrary finite rational row laws by using actual finite input support. Reuse the constructive factor idea from ConditionalScales (not its Nat-specific group representation): form a positive product D of row masses over distinct common input keys and explicit positive coefficient witnesses K_x*m_x=D. Use key-associated factors, prove lookup completeness and uniqueness, scale actual row weights and prove normalized row-event agreement. Use one common covering support for both input laws. Prove support-independence of the normalized output (or give exact support-dependent definitions with proved LawAgree equivalence to the canonical single-input support). No division, unchecked row lookup, or assumed least common multiple. Empty raw support is permissible only before normalization; positive input laws have nonempty covering support.
- B11: output-event scores bounded by the derived common row denominator; apply 11A boundedExpectationOn and variationLeast, establishing actual normalized TV contraction for the same finite stochastic kernel. Show deterministic point-row kernels agree with pushforward; do not assume a general channel equals a deterministic map. Common support may contain absent or zero-mass input labels; require only the actual finite row normalization.
- B12: link M14.01's accepted CountChannelRow numerator bound to the normalized representation when the row encoding, common denominator, padding convention and label enumeration are explicitly proved to match. Verify normalized input/output correspondence and half-L1 interpretation. Preserve the existing theorem and its premises. If the full correspondence is not established, document precisely which representation bridge remains open, not a false closure. Small finite examples only.

Freeze exact theorem statements against the accepted 11B.1 interface before implementing 11B.2. No general measure-valued kernel, application, or operational decision procedure is in scope.

## 8. Regression and acceptance contract

11B.1 regression fixtures: compare exact Fraction probabilities on small independently enumerated Cartesian products for arbitrary Boolean events; test both section identities and common-factor equalities (including disjoint, identical, overlapping and unequal-denominator laws); compare general product TV against the independent dictionary oracle, checking triangle-derived bound; enumerate small word laws for n=0..5 with rational Bernoulli and generic small alphabet cases, count pushforward, mass and length; verify sign/fair-grid distances and actual finite zero-word horizon formula including endpoints. 11B.2 later adds common-row-mass, unequal row-mass, repeated/zero weight, support-independence, deterministic-row and normalized matrix correspondence examples. Tests are finite witnesses, not the universal proofs.

The 11A main replay is verified and recorded. Preserve all 386 prior report names and 60 test methods, existing modules and theorem statements, toolchain, lockfile, frozen RC1 and original 40-group denominator. Use explicit constructive arithmetic; avoid simp-generated dependencies, Nat.add_left_cancel, unchecked quotient/extensionality, classical choice, native_decide, placeholders, and axiom allowlists. Reuse accepted exactDifference when cancellation is required. Freeze the per-family theorem and assumption map, audit all new named public theorems/material support endpoints, require successful native compilation, exact empty-axiom audit, regression, actual archive hash/CRC/manifest and report verification, tested source identity, merge and main replay. Retain every failed report and repair the earliest helper without weakening a statement.

## 9. Subsequent campaign

After both 11B stages pass, update M05.04, M11.01–02, M12.01–02 and M14.01 only for their actually verified finite claims. The separate 11C finite rule-normalization/decision inequality stage and 11D normalized risk and coverage/fixed-example interpretations remain proposed; real weak/Wasserstein, strong-law, measure-theoretic and asymptotic minimax steps remain open. No changes to foundational policy, private runtime, scientific qualification, license or release authorization. Independent review, full statement-level audit and maintenance migrations remain separate.


## Batch 11B.1 R2 acceptance — 2026-11-30

[11B.1 R2](ABSTRACT_BATCH11B1.md) accepted and merged, 439 exact named empty-axiom reports, 66 Python tests, 181 build jobs. Previous 386 ordered reports identical; failed compilation logs retained. main replay passed and reconciled. B01–B08 closed within finite rational scope. Proceed to [11B.2 detailed plan](BATCH11B2_PLAN.md) after replay; B09–B12, 11C–D and analytical extensions remain open.


## Batch 11B.2a acceptance — 2026-11-30

[B09–B11 accepted and merged](ABSTRACT_BATCH11B2A.md) on first attempt: 466 exact named empty-axiom reports, 71 tests, 183 build jobs, previous 439 ordered reports and manifest unchanged. main replay passed and reconciled. Actual normalized finite rational common-kernel TV contraction with unequal row denominators, support independence and deterministic-row agreement are verified. Proceed to [11B.2b detailed B12 plan](BATCH11B2B_PLAN.md) after replay. Legacy count-channel indexed/padded correspondence, 11C–D and later analytical and independent review remain open.


## Batch 11B.2b R1 acceptance

[B12 accepted and merged](ABSTRACT_BATCH11B2B.md): 521 exact named empty-axiom reports, 77 tests, 185 build jobs. The earlier 466 ordered reports and manifest are unchanged; initial failed compiler log and successful report retained. C01–C07 verified in equal-positive-input-total finite rational scope; optional unequal-input-denominator legacy generalization not asserted. B01–B12 accepted within planned finite scope, with final main replay passed and reconciled. Next [11C detailed staged plan](BATCH11C_PLAN.md) after replay. 11D, Batch 12 and analytical extensions remain open.
