# Batch 11D.4 — fixed bivariate probability and covariance examples

2026-12-01 UTC. Proposed against [11D.3 accepted and replayed scope](ABSTRACT_BATCH11D3.md), merge e8d79163375f9685907c2e046473fe7ea9c90489. Accepted baseline: 728 exact named empty-axiom reports, 106 regression methods, 194 native build jobs. Main replay 46699151844 passed and its evidence was compared byte for byte. This plan is documentary only, not a new proof or authorization for applied inference.

## 1. Scope and sequencing

The four remaining direct fixed-example gaps are M04.02 and M16.01–03 in the [fixed-example audit](BATCH11D_FIXED_EXAMPLE_AUDIT.md). They use two original pairs of equally weighted two-variable textbook fixtures. Split their review into 11D.4a, the already-supported finite-law and nonnegative moment interpretation, and 11D.4b, the separate signed fixed-example arithmetic review. The M05.03 arbitrary-parameter normalized-law extension remains open and is outside this campaign. No new application-specific inference, estimation, optimization, or deployment method. No new general covariance or signed arithmetic library is proposed.

Reviewed primary sources: mathematics/FOUNDATIONS.md (M04, M16); the four exact historical statements in FFBBP.lean; FiniteMoments.lean and FiniteLaw.lean; VariationProperties.lean; the existing fixed-example regressions.

## 2. First stage: 11D.4a — normalized fixed laws

| ID | Source group | Review/acceptance criterion |
| --- | --- | --- |
| B01 | M04.02 | Preserve the original equalBits and oppositeBits lists and equal unit weights, with positive total mass and direct original row correspondence. |
| B02 | M04.02 | Review normalized marginal agreement of the two fixed binary examples, their equality-event probabilities and distinct joint laws. Do not equate marginal agreement with joint agreement. |
| B03 | M16.01 | Preserve the original allocationA and allocationB lists, including repeated rows, unit weights and coordinate scale two. Review the exact normalized sum law, component means and equality-event probabilities for these fixtures. |
| B04 | M16.02 | Review the nonnegative coordinate variances for the four fixed component projections using the accepted coordinateVariance definition; signed covariance is deferred to 11D.4b. |
| B05 | M16.03 | Review the coordinate-swap symmetry of each fixed law using the existing pushforward and LawAgree statements. Distinguish each law's invariance from equivalence of the two laws. |
| B06 | M04.02 / M16.01–03 | Trace every accepted fixed-example statement to the original row lists, weights, coordinate conventions and applicable historical count theorem. Preserve original proof statements unchanged. |

Expected mathematical values are drawn from the existing public textbook exposition and historical count statements. In M04.02 the rows are [(0,0),(1,1)] and [(0,1),(1,0)], with mass two each, matching individual Bernoulli(1/2) marginals and equality-event probabilities one and zero. In M16 the rows are [(1,1),(1,1)] and [(2,0),(0,2)] with unit weights and coordinate scale two. The actual component values are the natural-coordinate labels divided by two. The sum is one and both component means are one-half in each example; component variances are zero in the first and one-quarter in the second. Equality-event probabilities are one and zero; each original joint law is invariant under exchange of its two coordinates. No claim follows for arbitrary families merely from these fixed examples.

Proposed narrow module name: FixedBivariateExamples.lean. Reuse accepted finite law, pushforward, LawAgree, coordinateMean and coordinateVariance semantics. The exact declaration inventory must be frozen from reviewed source before submission; no predicted theorem or test count.

## 3. Second stage: 11D.4b — signed fixed-example review

Only after acceptance and replay of 11D.4a, review the historical signed centered-product count statements and the corresponding scalar values for these same four fixtures. For M04.02 the doubled-centered cross sums are +2 and -2, with denominator 8, giving +1/4 and -1/4. For M16.02 the centered cross sums are 0 and -2, with denominator 8, giving 0 and -1/4. Trace the scaling to the original row count and centered-coordinate convention. FiniteLaw.Ratio has a Nat numerator, so a negative covariance cannot be represented directly by that type. Do not silently erase the sign, introduce a new unrestricted numeric abstraction, or infer a general covariance theorem. The signed interpretation is a separate statement-level review; any executable fixed-example candidate requires its own exact inventory and native gates. If no suitable narrow representation is established, retain the signed arithmetic evidence and record the normalized interpretation as open.

## 4. Verification and closure

Preserve the 728 existing ordered named reports, 106 prior regression methods, previously accepted modules and theorem types, pinned manifest and toolchain, and frozen RC1. Each submitted stage requires native compilation, exact named empty-axiom audit, full numerical regression, actual archive SHA-256 and CRC checks, prior-report prefix and manifest equality, tested/merged tree equality, final main replay and evidence reconciliation. Retain all failed evidence. No relaxed gate or theorem count until exact source inventory exists. Repeat hosted execution is not independent mathematical review.

If 11D.4a passes, M16.01 and M16.03 may be upgraded within the fixed mathematical scope after replay; M04.02 and M16.02 remain partial until their signed interpretation is separately resolved. If both stages pass their scoped obligations, eleven of the twelve reviewed fixed-example groups would have accepted normalized cores or interpretations, with M05.03 remaining partial. This is not completion of all M01–M17 claims, all 11D statement reviews, Batch 12 structural closure, later analytical work or release readiness. The real-metric and analytical gaps, independent review, maintenance, licensing and release authorization remain separate.

## 5. Stage 11D.4a acceptance — 2026-12-02

[Stage 11D.4a R1](ABSTRACT_BATCH11D4A.md) passed, merged and replayed: 755 exact named reports, 108 tests, 195 build jobs. Stage 11D.4b must preserve this updated baseline, the exact 755-name prefix and all 108 prior methods. Nine of twelve fixed-example groups are accepted; the remaining three have partial evidence only. Signed review is the next stage; no signed representation has yet been selected or accepted.

## 6. 11D.4b representation review and candidate

[Signed fixed-example candidate register](ABSTRACT_BATCH11D4B.md) records the fixed-fixture integer-numerator/positive-denominator representation, independent centered and moment calculations, exact signed correspondence and native acceptance gates. No general signed library or covariance theorem introduced. Acceptance pending.

## Batch 11D.4b acceptance — 2026-12-02

[Signed fixed-example covariance accepted, merged and replayed](ABSTRACT_BATCH11D4B.md): 777 exact named empty-axiom reports, 110 tests, 196 native build jobs. All 22 additions passed on the first attempt. Previous 755 reports and dependency manifest preserved byte-for-byte; tested and merged trees identical. M04.02 and M16.02 receive their signed fixed-example interpretation upgrade. Eleven of twelve reviewed groups now have accepted normalized cores or interpretations; M05.03 remains partial at the arbitrary-parameter level. Next is the narrow three-element textbook statement review, designated 11D.5, not a general conditioning method. Other statement reviews, general analytical results, structural closure, independent review and release authorization remain separate.

## Batch 11D.5 R1 acceptance and fixed-example closure — 2026-12-03

[Original three-element rational textbook example accepted, merged and replayed](ABSTRACT_BATCH11D5.md): 794 exact named empty-axiom reports, 111 tests and 196 native build jobs. All 17 additions passed following a one-expression constructive associativity repair; the failed initial report is permanently retained. Two successful PR runs and the final main replay have byte-identical reports, the previous 777 reports are their exact byte prefix, all five checked manifests agree, and candidate, tested and merged trees are identical. M05.03 receives its normalized interpretation upgrade for the original three-element rational family with 0<e<d. Twelve of twelve reviewed example groups now have accepted normalized finite-rational numerical cores or interpretations within the declared scopes. The fixed-example interpretation campaign is closed. This is not closure of all original forty editorial groups at full-statement level, all Batch 11D obligations, general real or measure-theoretic claims, Batch 12 structural closure, independent external review, or release authorization. The historical classifications above remain a record of the earlier audit; see the [current closure register](BATCH11D_FIXED_EXAMPLE_AUDIT.md#current-twelve-group-closure-register). Next: documentary review of the remaining abstract statement obligations listed in section 3 of the Batch 11D plan, without expanding the scope to applied or operational methods.
