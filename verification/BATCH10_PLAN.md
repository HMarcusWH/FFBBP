# Batch 10 — exact finite probability bridge

Date: 2026-11-30. Proposed implementation plan, not a proof or release approval. Based on the accepted Batch 9 source and [remaining build roadmap](REMAINING_BUILD.md). The preceding campaign has 40/40 editorial groups with scoped evidence, 41 named empty axiom-dependency reports (including smoke), and 29 Python methods. Main replay passed; see [Batch 9 register](ABSTRACT_BATCH9.md).

## 1. Why this batch exists

Existing FiniteProbability.lean has weighted risk numerators, finite channel rows and moment summaries. PrefixLaws.lean uses a common enumeration and positive history totals. StatisticalLimits.lean has score bounds conditional on explicit perturbation premises. The existing m06_totalVarianceNumerators assumes the needed moment-order inequalities; m15_samplingVarianceCounts proves selected fair-coin moments only. The next layer supplies shared finite probability semantics and proofs of missing finite assumptions. It does not change those accepted theorem statements or claim to solve the full real-valued or measure-theoretic results.

## 2. Representation contract

Proposed new module FFBBP/Foundations/FiniteLaw.lean, with further SamplingMoments.lean and ConditionalMoments.lean modules when the dependencies justify them. Use small constructive Nat lemmas (reuse already verified proof bodies where necessary, no simultaneous refactor of accepted code). A weighted atom list contains pairs (x,w), where w is a nonnegative natural weight. Total mass M is derived by summation, not independently declared; a normalized finite law requires M>0. Repeated labels add their contributions rather than being interpreted as distinct events. Empty and zero-mass raw lists are allowed as intermediate objects but cannot construct normalized laws.

Represent nonnegative rational values by numerator and positive denominator. Equality and order use cross multiplication; prove equivalence properties and multiplication/scale compatibility as needed. No quotient equality, function extensionality, classical choice, floor division or floating point used to encode probability. A canonical reduced fraction is not required. Define event and atom masses by weighted summation; use decidable events and equality where required. Define observational agreement extensionally by event values, not raw list equality; any completeness or congruence condition must be explicit. Coordinate moments initially cover nonnegative integer coordinates and common positive rational coordinate scales. Signed rational coordinates require a later proved translation/scaling bridge, and general real coordinates are outside this batch.

## 3. Four sequential acceptance stages

| Stage | Proposed proof families | Dependencies and intended closure |
| --- | --- | --- |
| 10A — normalized finite laws | B10A.01 total mass, unit probability and bounds; B10A.02 complement and disjoint-event additivity; B10A.03 positive rational equivalence and invariance under positive rescaling; B10A.04 pushforward preservation of mass and pullback event probabilities | FiniteLaw.lean. Prove identities for arbitrary lists, not only fixtures. Validate repeated labels and zero weights. The first PR establishes the representation contract and a reusable common-denominator bridge. M02.01, M08.02 finite interpretations. |
| 10B — products, conditioning and moments | B10B.01 product mass and marginal consistency; B10B.02 conditioning on a positive event and conditional normalization; B10B.03 weighted first/second moment aggregation and coordinate scaling; B10B.04 moment inequality M*S2 >= S1*S1 | Depends on 10A. Show weighted product construction implements independent finite product laws. Exclude null-event normalization. Derive moment nonnegativity constructively from weighted pairwise square identity; do not assume the Jensen inequality to be proved. M01.03, M02.04, M06.01. |
| 10C — sampling moments | B10C.01 weighted Bernoulli product recurrence for arbitrary natural trial count and p/q; B10C.02 empirical-mean variance identity and fair-coin specialization | SamplingMoments.lean depends on 10B. Prove exact finite product count moments and variance for all valid rational Bernoulli parameters and n>0. No analytic square-root or asymptotic claim. Upgrades M15.01 beyond selected examples. |
| 10D — finite conditional total variance | B10D.01 conditional groups derived from finite joint weights and positive conditional denominators; B10D.02 finite tower/conditional mean moment identity with explicit constructed common scale; B10D.03 within/between variance identity with derived moment order | ConditionalMoments.lean depends on 10B. Derive conditional mean summaries from actual group rows, prove the ordering premises currently assumed in m06_totalVarianceNumerators, and establish the normalized within/between equality. State the finite conditional identity for each positive outer-history group by applying the construction to its normalized conditional law. Null groups contribute zero mass; no conditional value at a null history is asserted. Upgrades M06.01–02. |

These 13 IDs are proposed proof families, not a promise of exactly 13 theorem declarations. Split or add named theorems when faithful mathematical closure requires it. Every added public theorem and each material helper chain must have explicit audit coverage. Do not inflate the 40-group denominator or count a helper as a new editorial group.

## 4. Exact proof targets

### Weighted moments

For rows (x_i,w_i), M=sum w_i, S1=sum w_i*x_i, S2=sum w_i*x_i*x_i. Prove M*S2 >= S1*S1, then define variance numerator V=M*S2-S1*S1. Normalized variance is the rational pair (V,M*M) for M>0; with coordinate scale c>0 use denominator c*c*M*M. Use the pairwise identity gap(x,y)^2 + 2*x*y = x*x+y*y and weighted double sums, or an equivalent constructive induction. Establish order before natural subtraction; no truncation-based hidden negative value. Demonstrate both the exact numerator equality and equivalence of positive-denominator rational representations.

### Bernoulli sample variance

Let p,q be nonnegative integer weights, d=p+q>0. Start with a unit-mass zero-success atom and append a failure (weight q, no increment) or success (weight p, increment by one) each trial. Let M_n, S1_n, S2_n be the moments of the resulting weighted success-count law. Prove base cases and recurrence:

- M_(n+1)=d*M_n
- S1_(n+1)=d*S1_n+p*M_n
- S2_(n+1)=d*S2_n+2*p*S1_n+p*M_n

Derive M_n=d^n, d*S1_n=n*p*M_n, and d^2*(M_n*S2_n-S1_n^2)=n*p*q*M_n^2. For n>0 establish rational equality between empirical proportion variance (V, n^2*M_n^2) and (p*q,n*d^2) by cross multiplication. Include p=0, q=0, n=0 product moments and explicit exclusion of n=0 empirical proportions. Fair case p=q>0 gives variance 1/(4n); real square-root statement remains prose.

### Conditional variance from joint weights

Partition a finite weighted joint law into groups of equal model label, optionally within a fixed positive history. For each positive group mass M_g and moments S_g,T_g, construct a common positive scale D using the product of positive group masses (empty product 1). For each positive group, construct a natural factor K_g with K_g*M_g=D rather than relying on unproved divisibility or natural quotient. Let U_g=K_g*S_g. Then U_g/D equals the group conditional mean. Zero-mass groups have zero weighted contribution and no normalized conditional law.

For grand mass M and raw moments S,T, use scaled raw second numerator C=D^2*T, conditional-mean second numerator A=sum M_g*U_g^2, and first numerator B=sum M_g*U_g=D*S. Prove A<=C and B^2<=M*A using the derived moment inequality; derive:

M*C-B^2 = M*(C-A) + (M*A-B^2).

All three terms share the positive denominator M^2*D^2. Prove that within and between terms actually represent weighted conditional variances and variance of conditional means through the per-group normalization identities, not just an algebraic rearrangement. Explicitly handle zero-mass groups, one-group and deterministic-group cases. The finite proof on a positive history is not the general regular conditional distribution theorem.

## 5. Test and assurance contract

New exact Python Fraction tests should compare the proposed semantics against independently computed finite probabilities and moments. Required fixtures/properties include positive mass normalization, all-zero and empty rejection, duplicate/split-label and positive scaling invariance, event complements, pushforward composition, positive/null conditioning, nonuniform product marginals, deterministic and unequal-mass groups, and independent arbitrary-n small-grid Bernoulli comparisons. Test both boundary probabilities, n=0 base law and invalid empirical n=0. Use deterministic enumeration or seeded fixtures; do not substitute numerical regression for the general proofs.

For each stage: freeze the statement/assumption map; implement on a draft branch; extend the strict named axiom audit without changing earlier proof statements or accepted report list; run native Lean build and exact Python checks; retain complete logs and lockfile; inspect/download/rehash evidence and compare actual tested source; merge only after all gates pass; reconcile proof-gap status and perform main replay. Earlier 41 report names and 29 tests must remain and pass. Keep a separate per-family status (proposed, candidate, verified scoped, assumption discharged) and record actual theorem names and dependency reports. No incomplete proof placeholders, new foundational exceptions or skipped tests. Avoid unrelated module-system/action upgrades in the mathematical PRs.

## 6. Implementation order and exclusions

Start with 10A only. 10B establishes reusable product and moment machinery, after which 10C and 10D can be developed with separate gates. If a stage fails the strict axiom audit, isolate the dependency and repair the earliest helper without weakening a theorem. If a proposed definition cannot support constructive proof under the existing policy, report the design blocker before altering the scope.

Batch 11 depends on this bridge for score inequalities and product-law decision bounds. Batches 12–15, maintenance migrations, complete project/library-wide dependency audit, independent human review/reproduction and licensing remain separate. The original private runtime and project-specific obligations are outside this roadmap. Frozen 0.1.0-rc.1 remains unchanged. This plan is not a new candidate edition or license grant.

## Stage tracking — 2026-11-30

10A accepted and merged: [37 finite-law declarations](ABSTRACT_BATCH10A.md), 78 named reports and 34 tests; main replay pending at reconciliation. 10B next. 10C and 10D remain planned. No change to the original 40-group inventory or foundational policy.

10A post-merge replay passed: [run 46406656806](https://github.com/HMarcusWH/FFBBP/actions/runs/46406656806), 78 reports and 34 tests; verified archive and identical report/manifest bytes recorded in [10A acceptance](ABSTRACT_BATCH10A.md). 10B implementation is submitted separately as [draft PR #7](https://github.com/HMarcusWH/FFBBP/pull/7), not accepted pending its native verification.

10B accepted and merged: [68 added declarations](ABSTRACT_BATCH10B.md), including 19 reusable arithmetic helpers; 146 exact axiom-free reports and 39 Python methods, 169 build jobs. 10A replay is closed. 10B replay pending at this reconciliation. 10C implementation is now specified in [the detailed sampling-moment plan](BATCH10C_PLAN.md), with 10D remaining separate. No new 10C proofs have been implemented or accepted.

10B post-merge replay passed: [run 46421032681](https://github.com/HMarcusWH/FFBBP/actions/runs/46421032681), 146 named axiom-free reports and 39 tests; exact archive comparison recorded in [10B acceptance](ABSTRACT_BATCH10B.md). 10C is ready for implementation; no new 10C proofs are accepted yet.

10C R2 accepted and merged: [47 added declarations](ABSTRACT_BATCH10C.md), including 13 arithmetic support, 193 exact axiom-free reports, 44 tests and 171 build jobs. C01–C11 scoped obligations verified; R1/R2 changed proof bodies only. 10C main replay pending at reconciliation. [Detailed Batch 10D implementation plan](BATCH10D_PLAN.md) prepared; no new conditional-total-variance theorem accepted yet.

10C main replay passed: [run 46434779761](https://github.com/HMarcusWH/FFBBP/actions/runs/46434779761), 193 named reports and 44 tests, local direct archive comparison recorded. 10D will use separately gated grouping (D01–D04) and conditional-moment (D05–D12) stages; see [10D plan](BATCH10D_PLAN.md).

10D.1 R1 accepted and merged: [30 added declarations](ABSTRACT_BATCH10D1.md), 223 exact axiom-free reports and 48 tests. The original strict audit failed at 211/223; a proof-body repair of lookupInsert resolved all twelve affected dependencies. Main replay pending. The [10D.2 plan](BATCH10D2_PLAN.md) covers D05–D12 and remains proposed.

10D.1 main replay passed: [run 46445298169](https://github.com/HMarcusWH/FFBBP/actions/runs/46445298169), 223 named reports and 48 tests, local archive comparison confirmed. 10D.2 can proceed.

10D.2 accepted and merged: [83 added declarations](ABSTRACT_BATCH10D2.md), 306 exact axiom-free reports, 54 tests and 175 build jobs, no repairs needed. The planned finite probability bridge 10A–D.2 is accepted within scope; final main replay pending at reconciliation. M06.01–02 and M15.01 have their finite rational upgrades. Continue with [Batch 11](BATCH11_PLAN.md). General real, measure-theoretic, structural and analytical obligations remain separate.

10D.2 main replay passed: [run 46451137144](https://github.com/HMarcusWH/FFBBP/actions/runs/46451137144), 306 exact named reports and 54 tests, local archive comparison confirmed. Batch 10's planned finite bridge is closed within scope. Proceed to [11A](BATCH11_PLAN.md).
