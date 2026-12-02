# Batch 11D.1 — first fixed-example statement audit

Date: 2026-12-01 UTC. Reviewed main tree at cabe012e4ada26db1664f2e1bdc3b10b4f526ee2, containing the merged 11C.2b2 proof sources. The post-merge replay on de96220c8ed5ff88e42d5de9c321011fdb9c6728 passed 667 named empty-axiom reports, 100 regression methods, and 191 native build jobs. This audit is documentary evidence, not a new Lean proof or an independent mathematical review.

## 1. Scope and evidence anchors

Scope: elementary public abstract mathematical counterexamples only. Review exact statements and their assumptions. No application-specific inference, operational estimation, data, integration, or deployment work. Preserve the forty-group historical classification and frozen RC1.

- [FOUNDATIONS.md at reviewed commit](https://github.com/HMarcusWH/FFBBP/blob/cabe012e4ada26db1664f2e1bdc3b10b4f526ee2/mathematics/FOUNDATIONS.md), blob e2926f1542b8809c64b177bd590aed36a5e2f9d5.
- [Original scoped theorem statements](https://github.com/HMarcusWH/FFBBP/blob/cabe012e4ada26db1664f2e1bdc3b10b4f526ee2/FFBBP.lean), blob 697408b90d49367e166d0d3b78938d32e8215c68.
- [Historical inventory and extension overlays](https://github.com/HMarcusWH/FFBBP/blob/cabe012e4ada26db1664f2e1bdc3b10b4f526ee2/verification/ABSTRACT_STATEMENT_INVENTORY.md), blob 80356f24513d65b1089ba391bd1f0fe25be008dd.
- [Exact regression source](https://github.com/HMarcusWH/FFBBP/blob/cabe012e4ada26db1664f2e1bdc3b10b4f526ee2/examples/abstract_counterexamples.py), blob 9cdec20da7d30b73e7913d1a4dec8d49d518a260.
- [667-line report](evidence/BATCH11C2B2_AXIOM_REPORT.txt), blob 1099e5fd8b97477317af8d31e7a5678de5ee3a35.

All twelve original fixed-example endpoints named below appear in the exact accepted report. The later horizon and mixture endpoints also appear there. Their original statement types were inspected; this is not a library-wide dependency audit.

## 2. Statement-to-evidence register

Class A = an actual normalized finite-law result already accepted for the numerical core; do not duplicate it. Class B = accepted scoped count/list result, with a direct normalized fixed-example correspondence still to be documented or kernel-checked. Analytic/general claims are separately recorded, never inferred from finite examples. All arithmetic readings in the interpretation column are review calculations, not additional certified theorem names.

| Group | Accepted exact statement and premises | Normalized mathematical interpretation and residual gap | Classification |
| --- | --- | --- | --- |
| M03.02 | AbstractExamples.m03_coinParityCounts: common parameter denominator 24, both parity numerators 216, product numerators 36 and 24, neither equal nor swapped parameter pairs. | Under independence, denominator 576 yields parity 3/8 for both, products 1/16 and 1/24. The scoped count result establishes the non-swap arithmetic; an actual product-law probability and parity pushforward specialization is not the stated theorem. General parity formula is not proved by these two evaluations alone. | B |
| M04.02 | AbstractExamples.m04_binaryMarginalCounts: equally weighted lists [(0,0),(1,1)] and [(0,1),(1,0)], same first list and reversed second marginals, equality counts 2/0, signed doubled-centered cross sums 2/-2. | With unit weights, means 1/2, equality probabilities 1/0, covariance +1/4 and -1/4 (denominator 2*2^2=8). A law-agreement statement for each marginal and normalized signed covariance statement are not present in the count theorem. | B |
| M05.01 | AbstractExamples.m05_equalMeanCounts: masses [0,2,0] and [1,0,1] on [0,1,2], both sums and first weighted counts 2, L1 count 4. | Both means 1; half-L1 divided by mass 2 gives TV 1. FiniteMoments.expectation and the accepted TV interface apply, but the original result is not stated on actual Law objects. VariationProperties.toyDisjointVariation uses different laws and is not this example. | B |
| M05.02 | MetricExamples.m05_diracMetricSeparation n hn: n>0, two-site unit Dirac counts, L1 count 2, unique off-diagonal coupling count under stated margins; for any positive k there is a positive denominator d with k*gap(1,0)<d. | Finite distinct-site TV reads as 1, and scaling the unit ground cost gives a rational cost example. The chosen d in the threshold proof is not linked to the argument n by the theorem. No general metric-space Wasserstein definition or weak convergence theorem follows. BernoulliVariation.pointVariation supplies the generic finite point-law identity, not the missing real-metric theorem. | B (finite only) |
| M05.03 | AbstractExamples.m05_conditioningAmplification d e he hed: 0<e<d; counts (d-e,e,0) and (d-e,0,e), total d, original L1 2e, conditioning event mass e, restricted L1 2e. | Unconditional TV e/d, conditional event probability e/d>0, conditional TV 1. FiniteConditioning.condition requires strictly positive event mass and conditionProbability provides the normalized semantics. Direct actual-law specialization remains distinct from the count proposition. | B |
| M05.04 | AbstractExamples.m05_horizonGapCounts d e h he hed: positive d^h, all-zero count (d-e)^h and complement, exact two-cell L1 count. BernoulliVariation.pointWordHorizon and bernoulliHorizon prove actual finite full-word TV with positive denominator (p+q)^h and numerator (p+q)^h-q^h, including h=0. | Set p=e, q=d-e so p+q=d; the accepted full-word identity is exactly the finite rational form of 1-(1-e/d)^h. The point law and all-zero Bernoulli word law agree by zeroBernoulliPointAgreement. The older finite count gap is superseded by 11B.1. Both analytic limits remain open. | A |
| M06.02 | AbstractExamples.m06_mixtureCounts: zero within centered sums, mixture centered-square sum 50 on two entries. ConditionalHistory.mixtureLaw has equal unit weights on (0,0),(1,10); mixtureWithin=0, mixtureBetween=25, mixtureTotal=25 are actual normalized ratio statements. | Numerical variance result already accepted in 10D.2; preserve that proof. The observation-law equality is a separate premise in the prose, not a modeled observation variable in this specific mixture definition. General conditional variance outside the existing finite assumptions remains separate. | A (numerical core) |
| M08.01 | AbstractExamples.m08_overlapCounts: die faces [1,2,3,4,5,6], events [2,4,6] and [4,5,6]; counts 3,3,2, and 2 uncovered. | With unit face weights, event probabilities 1/2 each, intersection 1/3, union 2/3, neither disjoint nor exhaustive. Original count theorem does not express normalized event probabilities on the actual Law object. | B |
| M14.02 | AbstractExamples.m14_parityLoss: face lists [1,2] and [3,4] are distinct and disjoint, mapped parity lists agree. | Under equal unit weights, pre-map TV 1 and post-map TV 0; existing finite pushforward and variation foundations give the interpretation. The original list theorem does not state actual-law TV or LawAgree. No stronger inference about other transformations follows. | B |
| M16.01 | AbstractExamples.m16_aggregateAmbiguity: doubled coordinate lists [(1,1),(1,1)] and [(2,0),(0,2)], equal mapped sums and each component sum; equality counts 2/0. | Divide coordinates by two and weight each row equally: aggregate sum 1, means 1/2 for each component, equality event probabilities 1/0. Actual joint/pushforward law and coordinate-scaled mean correspondence remains to be stated explicitly. | B |
| M16.02 | AbstractExamples.m16_centeredSums: two entries each, doubled-centered square sums 0/0 and 2/2; cross sums 0 and -2. | Divide by 8 to obtain component variances 0 versus 1/4, covariance 0 versus -1/4. FiniteMoments.coordinateVariance applies to nonnegative coordinate projections; FiniteLaw.Ratio has a natural numerator, so a negative covariance is not represented by that ratio. Retain the signed integer count evidence rather than claiming a general signed covariance proof. | B |
| M16.03 | AbstractExamples.m16_swapCounts: first list unchanged, second reversed by coordinate swap, equality counts preserved. | Reversal preserves the equal-weight probability law, but list reversal is not itself LawAgree. Explicit normalized fixed-example symmetry correspondence remains. | B |

## 3. Reusable verified interfaces and non-duplication

FiniteLaw.Law requires positive total mass; repeated or zero-weight atoms are permitted. RatioEq is exact cross multiplication for positive-denominator nonnegative representatives. FiniteLaw.probability, pushforwardProbability and LawAgree state normalized event semantics. FiniteProducts.product and productRectProbability give actual independent finite products. FiniteMoments.expectation, expectationPushforward, coordinateMean and coordinateVariance provide the nonnegative coordinate semantics. FiniteConditioning.condition and conditionProbability require a positive conditioning event. VariationProperties.variationZeroIff identifies zero finite TV with agreement of all Boolean event probabilities. These generic endpoints are reusable mathematical evidence, but they are not automatically proofs of every stated fixed example.

Reviewed accepted normalized core results:
- M05.04: [11B.1 acceptance](ABSTRACT_BATCH11B1.md), BernoulliVariation.pointWordHorizon and bernoulliHorizon; keep the two real limit claims open.
- M06.02: [10D.2 acceptance](ABSTRACT_BATCH10D2.md), ConditionalHistory.mixtureWithin, mixtureBetween, mixtureTotal; retain the distinction between the numerical mixture and the separate equal-observation-law premise.

## 4. Disposition and next verification boundary

Twelve groups reviewed: two with already accepted normalized numerical cores (A); ten with scoped count/list evidence and remaining direct interpretation or representation gaps (B). This is a review classification, not a new declaration count and not a revision of the historical forty-group coverage baseline.

For a subsequent finite fixed-example assurance PR, start with the narrow elementary examples M05.01 and M08.01; confirm the actual theorem statements and exact law objects before expanding scope. Review the remaining fixed examples separately, including signed arithmetic and coordinate scaling. Keep the existing accepted proofs and audit inventory unchanged unless a separately reviewed PR adds exact evidence. No new executable source is part of this audit. No arbitrary signed, real, measure-theoretic, or analytic extension claimed.

The other previously listed 11D obligations (M01.02–03, M08.02, M09.02, M10.01, M13.02–03, M14.03, M15.02) remain distinct statement-review entries, not reviewed to completion in this fixed-example pass. No applied inference/estimation or operational implementation is authorized. Independent mathematical review, general analytical statements, structural closure, maintenance, licensing and release authorization remain separate.

## Follow-on candidate submission

[M05.01 and M08.01 candidates](ABSTRACT_BATCH11D1.md) are submitted for the narrow fixed-example assurance gate. Classification B remains until acceptance and replay. No other group has changed classification.


## Batch 11D.1 acceptance — 2026-12-01

[M05.01 and M08.01 accepted and merged](ABSTRACT_BATCH11D1.md) on the first native compilation attempt: 685 exact named empty-axiom reports, 102 tests, 192 build jobs, previous 667 ordered reports and manifest unchanged. Verified actual normalized fixed laws, equal-mean TV-one example, overlapping fair-die event example and original data correspondence. Two new groups pass native verification; main replay passed and reconciled. Eight other reviewed direct interpretation gaps remain. Next [11D.2 fixed parity examples plan](BATCH11D2_PLAN.md). No general inference, signed covariance or analytical result asserted.

## 11D.2 candidate submission

[M03.02 and M14.02 candidates](ABSTRACT_BATCH11D2.md) are submitted for narrow fixed-example proof assurance after the successful 11D.1 replay. Classification B remains until acceptance and replay. No other group has changed classification.


## Batch 11D.2 acceptance — 2026-12-01

[M03.02 and M14.02 accepted and merged](ABSTRACT_BATCH11D2.md) on the first native compilation attempt: 707 exact named empty-axiom reports, 104 tests, 193 build jobs, previous 685 ordered reports and manifest unchanged. Verified actual normalized fixed parity counterexamples and original data correspondence. Two new groups pass native verification; main replay passed and reconciled. Six other reviewed direct interpretation gaps remain. Next [11D.3 finite mathematical review](BATCH11D3_PLAN.md). No general inference, signed covariance or analytical result asserted.

## 11D.3 candidate submission

[Narrow M05.02 and M05.03 fixed example candidates](ABSTRACT_BATCH11D3.md) are submitted against the replayed 707-report baseline. For M05.03, one rational witness at d=4, e=1 is submitted; the arbitrary-parameter normalized interpretation remains outstanding. Do not equate this example with closure of the parameterized group. No classification change until acceptance and replay.


## Batch 11D.3 acceptance — 2026-12-01

[Finite metric interpretation and single fixed conditioning witness accepted and merged](ABSTRACT_BATCH11D3.md) on the first native compilation attempt: 728 exact named empty-axiom reports, 106 tests, 194 build jobs, previous 707 ordered reports and manifest unchanged. Verified M05.02 within the finite rational scope and the M05.03 denominator-four witness only; no full parameterized normalized interpretation asserted. Seven of twelve reviewed groups have accepted normalized finite cores or interpretations (all seven replayed); one further group has partial normalized witness evidence and four retain direct interpretation gaps. Real-metric, signed covariance, other statement reviews and independent mathematical review remain separate. [Main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46699151844) passed and is reconciled.


## Next fixed-example review — 2026-12-01

The 11D.3 main replay passed and is reconciled. [11D.4 fixed bivariate examples plan](BATCH11D4_PLAN.md) stages the four remaining direct fixed-example interpretation gaps, M04.02 and M16.01–03, into a narrow fixed-law/nonnegative-moment review followed by a separate signed fixed-example arithmetic review. Seven of twelve groups have accepted and replayed normalized finite cores or interpretations; M05.03 is partial, and four remain open. No new executable source or general covariance/inference theorem introduced by this planning commit. All other statement reviews and analytic gaps remain open.

## 11D.4a candidate submission

[Normalized fixed bivariate law candidates](ABSTRACT_BATCH11D4A.md) for M04.02 and M16.01–03 submitted against the replayed 728-report baseline. No classification change until native acceptance and replay. M04.02 and M16.02 signed covariance is deferred to 11D.4b; the M05.03 parameterized interpretation remains partial.

## Batch 11D.4a R1 acceptance — 2026-12-02

[Normalized fixed bivariate examples accepted, merged and replayed](ABSTRACT_BATCH11D4A.md): 755 exact named empty-axiom reports, 108 tests, 195 native build jobs. All 27 new named declarations passed after the namespace-only audit repair. Previous 728 reports and dependency manifest preserved byte-for-byte; tested and merged trees identical; failed attempt retained. M16.01 and M16.03 are accepted within the fixed-example finite-law scope. Nine of twelve reviewed groups now have accepted normalized cores or interpretations; M04.02 and M16.02 have partial normalized evidence but retain the signed covariance interpretation gap, and M05.03 remains partial at the arbitrary-parameter level. Next [11D.4b signed fixed-example review](BATCH11D4_PLAN.md). Other statement reviews, general analytical results, structural closure, independent review and release authorization remain separate.

## 11D.4b candidate submission

[Signed fixed-example covariance candidates](ABSTRACT_BATCH11D4B.md) submitted against accepted 11D.4a. No classification change before verification and replay; nine accepted, three partial.

## Batch 11D.4b acceptance — 2026-12-02

[Signed fixed-example covariance accepted, merged and replayed](ABSTRACT_BATCH11D4B.md): 777 exact named empty-axiom reports, 110 tests, 196 native build jobs. All 22 additions passed on the first attempt. Previous 755 reports and dependency manifest preserved byte-for-byte; tested and merged trees identical. M04.02 and M16.02 receive their signed fixed-example interpretation upgrade. Eleven of twelve reviewed groups now have accepted normalized cores or interpretations; M05.03 remains partial at the arbitrary-parameter level. Next is the narrow three-element textbook statement review, designated 11D.5, not a general conditioning method. Other statement reviews, general analytical results, structural closure, independent review and release authorization remain separate.

## 11D.5 candidate submission

[Original three-element rational example](ABSTRACT_BATCH11D5.md) submitted against accepted 11D.4b. Narrow M05.03 actual normalized finite-law statement only, with historical counts preserved. Eleven accepted, one partial until verification and replay.

## Batch 11D.5 R1 acceptance and fixed-example closure — 2026-12-03

[Original three-element rational textbook example accepted, merged and replayed](ABSTRACT_BATCH11D5.md): 794 exact named empty-axiom reports, 111 tests and 196 native build jobs. All 17 additions passed following a one-expression constructive associativity repair; the failed initial report is permanently retained. Two successful PR runs and the final main replay have byte-identical reports, the previous 777 reports are their exact byte prefix, all five checked manifests agree, and candidate, tested and merged trees are identical. M05.03 receives its normalized interpretation upgrade for the original three-element rational family with 0<e<d. Twelve of twelve reviewed example groups now have accepted normalized finite-rational numerical cores or interpretations within the declared scopes. The fixed-example interpretation campaign is closed. This is not closure of all original forty editorial groups at full-statement level, all Batch 11D obligations, general real or measure-theoretic claims, Batch 12 structural closure, independent external review, or release authorization. The historical classifications above remain a record of the earlier audit; see the [current closure register](BATCH11D_FIXED_EXAMPLE_AUDIT.md#current-twelve-group-closure-register). Next: documentary review of the remaining abstract statement obligations listed in section 3 of the Batch 11D plan, without expanding the scope to applied or operational methods.

## Current twelve-group closure register

As of the reconciled Batch 11D.5 R1 main replay, the original twelve groups in section 2 have accepted finite-rational cores or interpretations as follows. The original section 2 table remains an immutable historical review snapshot; this table supersedes its earlier gap statuses only within the listed scopes.

| Group | Accepted scope | Evidence | Current classification |
| --- | --- | --- | --- |
| M03.02 | Original normalized fixed coin-parity examples and correspondence | [11D.2](ABSTRACT_BATCH11D2.md) | A — fixed examples |
| M04.02 | Original normalized binary joint laws, marginal agreement and signed fixed covariance | [11D.4a](ABSTRACT_BATCH11D4A.md), [11D.4b](ABSTRACT_BATCH11D4B.md) | A — fixed examples |
| M05.01 | Original equal-mean point/mixed laws, TV one | [11D.1](ABSTRACT_BATCH11D1.md) | A — fixed example |
| M05.02 | Finite rational point-law separation and stipulated two-site cost | [11D.3](ABSTRACT_BATCH11D3.md) | A — finite only |
| M05.03 | Original three-element rational family, actual normalized laws, historical counts and positive event premise | [11D.5 R1](ABSTRACT_BATCH11D5.md) | A — rational family only |
| M05.04 | Actual finite rational-word TV identity | [11B.1](ABSTRACT_BATCH11B1.md) and original audit | A — finite identity |
| M06.02 | Original numerical mixture variance core | [10D.2](ABSTRACT_BATCH10D2.md) and original audit | A — numerical core only |
| M08.01 | Original normalized overlapping fair-die event example | [11D.1](ABSTRACT_BATCH11D1.md) | A — fixed example |
| M14.02 | Original normalized parity counterexample | [11D.2](ABSTRACT_BATCH11D2.md) | A — fixed example |
| M16.01 | Original aggregate and component mean/equality-event example | [11D.4a](ABSTRACT_BATCH11D4A.md) | A — fixed example |
| M16.02 | Original fixed coordinate variances and signed covariance | [11D.4a](ABSTRACT_BATCH11D4A.md), [11D.4b](ABSTRACT_BATCH11D4B.md) | A — fixed examples |
| M16.03 | Original fixed coordinate-swap invariance | [11D.4a](ABSTRACT_BATCH11D4A.md) | A — fixed examples |

**12/12 accepted within the declared finite scopes; 0 remaining direct finite-example interpretation gaps in this reviewed set.** This does not close real Wasserstein or weak convergence (M05.02), analytic horizon limits (M05.04), the separate observation-law premise of M06.02, general real or measure-theoretic conditioning, or other statements beyond the accepted numerical cores. The scope of the historical forty-group inventory remains unchanged.
