# Batch 10C — arbitrary-sample Bernoulli moments and empirical variance

Date: 2026-11-30. Proposed implementation plan, based on [accepted Batch 10B](ABSTRACT_BATCH10B.md), the existing finite-law and moment interfaces and [Batch 10 plan](BATCH10_PLAN.md). Batch 10B passed 146 named zero-axiom checks and 39 Python methods; its [main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46421032681) has passed and is reconciled. This is a plan, not accepted new mathematics or a release authorization.

## Goal and exact scope

Upgrade M15.01 from selected fair-coin finite moments to the exact empirical-proportion mean and variance for every positive natural sample size and every rational Bernoulli parameter, including both endpoints. Build a reusable theorem for the sum of two independent finite natural-coordinate variables. Preserve all existing 146 audit names and 39 tests. Keep the existing 40 editorial groups and track new obligations separately. General signed/real coordinates, real square roots, asymptotic convergence and the full conditional-variance decomposition remain out of scope.

## 1. Interfaces already available

| Existing module | Reused interface |
| --- | --- |
| FiniteLaw.lean | Law, Ratio, RatioEq, ratioAdd, ratioMul, totalMass, probability, mapAtoms, pushforward; normalized positive denominators |
| FiniteProducts.lean | productAtoms, product, productMass, productRectProbability, productMarginalLeft, productMarginalRight |
| FiniteMoments.lean | weightedSum, expectation, weightedSumAdd, weightedSumMulLeft, weightedSumConst, weightedSumProduct, weightedSumMap, firstMoment, secondMoment, weightedMomentIdentity, weightedMomentOrder, varianceNumerator, varianceNumeratorPairwise, variance, coordinateMean, coordinateVariance |
| FiniteArithmetic.lean | constructive distributivity, regrouping, multiplicative congruence, positive-factor cancellation and exact subtraction |

Proposed new module: FFBBP/Foundations/SamplingMoments.lean, importing FiniteMoments.lean and using the existing Arithmetic namespace. Add any new shared arithmetic lemma only with an explicit audit name. Do not refactor or change the accepted modules during this batch.

## 2. B10C.01 — weighted independent Bernoulli sample construction

Use natural success/failure weights p,q with d=p+q>0. Define a Bernoulli Law Nat with atoms [(0,q),(1,p)] and positive mass d. The parameter represented by p/d is a probability, not the integer weight p itself. The n=0 sample-count law is the unit atom [(0,1)]. Recursively define the n+1 count law by pushing forward the independent product of the n-count law and the Bernoulli law through (s,b) -> s+b. Multiplicities are preserved; zero-weight branches are legal; no unique-support assumption. This supplies a constructive recursively independent sum law, not an assumption of independence from merely matching marginal laws.

Freeze these subtargets (proposed names may be split or renamed before implementation):

| ID | Target |
| --- | --- |
| C01 | Bernoulli mass and event probabilities: total d, success p/d, failure q/d, including p=0 and q=0; prove 0<=p/d<=1 from normalization. |
| C02 | Sample-count base, recursive independent product/pushforward, positivity and count support: each listed coordinate <=n; M_0=1, M_(n+1)=d*M_n, M_n=d^n. |
| C03 | Full-word witness: construct the weighted binary word law by the analogous recursive independent product and list extension, prove word length n and prove its count pushforward agrees with sampleCountLaw n. Prefer raw list identity proved by induction (consistent product ordering); alternatively prove all-event LawAgree without funext. Do not assert product congruence under arbitrary LawAgree unless proved. |
| C04 | Generic independent-sum moments: define sumLaw L K as pushforward of product L K by addition. Prove mass, first and second moment equations below for arbitrary finite weighted natural-coordinate laws. |
| C05 | Bernoulli and sample moments: prove S_1=p, T_1=p for the Bernoulli increment; sample base moments zero; derive the first/second moment recurrences and d*S_n=n*p*M_n for every n. |

For independent laws with masses A,B, first moments S,U and second moments T,W, derive the exact raw moment equations using the accepted weighted product and pushforward identities:

M'=A*B
S'=B*S+A*U
T'=B*T+2*S*U+A*W

The square-expansion proof must be constructive and the identities proven for actual weighted laws. In particular for the sample law:
M_(n+1)=d*M_n
S_(n+1)=d*S_n+p*M_n
T_(n+1)=d*T_n+2*p*S_n+p*M_n.
Show d*S_n=n*p*M_n by induction; no division by n or d is used inside these integer identities.

## 3. B10C.02 — derive independent variance addition and the general sampling formula

Prefer a reusable raw independent-sum variance identity over a separate lengthy specialized second-moment expansion. Let V_L=A*T-S*S and V_K=B*W-U*U. By the accepted pairwise moment theorem, subtraction is exact:
A*T=S*S+V_L
B*W=U*U+V_K.
Expand M'*T' and S'*S' using the moment equations above, and derive the nonnegative-addend identity
M'*T'=S'*S'+B*B*V_L+A*A*V_K.
Then use proved exact subtraction to establish
V_sum=B*B*V_L+A*A*V_K.
Prove normalized variance addition through RatioEq, with positive product denominator and explicit multiplication regrouping. This is variance addition for the constructed independent sum law only, not arbitrary variables with given marginals.

| ID | Target |
| --- | --- |
| C06 | Exact varianceNumerator identity for the independent sum law, using derived order and weightedMomentIdentity/varianceNumeratorPairwise. |
| C07 | Normalized variance addition: RatioEq (variance (sumLaw L K)) (ratioAdd (variance L) (variance K)). |
| C08 | Bernoulli increment variance numerator p*q, normalized as p*q/d^2 (zero at either endpoint). |
| C09 | Sample count variance recurrence V_(n+1)=d^2*V_n+M_n^2*p*q and closed cross-multiplied identity d^2*V_n=n*p*q*M_n^2 for every n. Prove by induction using M_(n+1)=M_n*d, including n=0. |
| C10 | For n>0, define empirical proportion as count coordinate with positive scale n; RatioEq (coordinateMean (sampleCountLaw n ...) n hn) (p/d) and RatioEq (coordinateVariance (sampleCountLaw n ...) n hn) (p*q/(n*d^2)). Denominator positivity follows from n>0 and d>0. |
| C11 | Fair case p=q>0 gives RatioEq empirical variance 1/(4*n) and empirical mean 1/2; endpoint weights give deterministic variance zero. No real square-root formula or asymptotic claim. |

Here V_n is the accepted varianceNumerator of the sample-count atoms, not a separately stipulated variance. Empirical variance has numerator V_n and denominator M_n^2*n^2. To obtain C10, multiply the C09 identity by n and regroup factors: V_n*(n*d^2)=(p*q)*(M_n^2*n^2). Likewise d*S_n=p*(M_n*n) establishes the empirical mean. Both are directly cross-multiplied equality of positive-denominator rational representatives. For p=q=r>0, use d=r+r=2*r and prove equivalence of (r*r)/(n*(r+r)^2) and 1/(4*n), not a cancellation by an unchecked zero factor. n=0 has a valid deterministic count law but no normalized empirical proportion. No theorem claims a finite-sample confidence interval or a real standard deviation.

The C01–C11 IDs are proposed proof obligations, not a fixed count of new Lean declarations. Every public theorem and any newly exposed material helper must be added to the exact axiom audit. Retain all 146 previous declarations and their types, proofs and audit names. If a direct proof introduces an axiom dependency, isolate the helper and repair it constructively without changing the theorem. Keep the existing strict policy.

## 4. Independent test contract

Add exact Python Fraction tests for arbitrary finite independent-sum moments and variance addition; recursive Bernoulli count law versus independent word enumeration with identical weighted multiplicities; the mass and raw moment recurrences; the closed cross-multiplied mean/variance identities and empirical mean/variance; fair case, deterministic endpoints, zero-trial base and explicit rejection of zero-trial empirical normalization. Use p,q in a small nonnegative integer grid with p+q>0, asymmetric cases, duplicate atoms and zero weights; enumerate words for small n (including 0), then use an independent combinatorial/count aggregation oracle for larger n to avoid exponential test growth. Test rationally equivalent positive weight rescalings. Include a nonindependent counterexample in tests if clearly labeled as a scope boundary; do not substitute it for the general proof. Numerical tests are witnesses, not theorem proofs.

## 5. Acceptance and dependency order

1. Batch 10B main replay closed and recorded. Preserve the verified merged executable inputs, which match the tested PR source.
2. Implement C01–C05 first, then C06–C11 in the same isolated 10C development branch (or separately gated sub-batches if needed); test the product/pushforward witness and boundary cases before the variance formulas.
3. Freeze the statement and assumption map, enumerate exact new audit names and compare to source, preserve the original 40-group denominator, and run native CI with all prior 146 reports and 39 tests plus every new required check.
4. Require compilation, exact zero-axiom reports, all Python methods, artifact hash/CRC/manifest verification, source identity and documented limitations before merge. Retain an exact durable report and run a main replay. Reconcile M15.01 only for its rational finite sampling result after verification.
5. Proceed to 10D: construct conditional-group mean scales from actual joint weights and derive conditional total variance using Batch 10B's moment order. 10D does not logically require the specialized Bernoulli formulas, but remains a separate acceptance campaign.

No change to the frozen RC1, toolchain or lockfile. Do not mix refactoring, Node runtime or Lean module-system migrations with the new proof construction. The full original project-specific obligations, private runtime, real/measure-theoretic extensions, independent review and licensing remain outside this plan.

## Acceptance update — 2026-11-30

C01–C11 implemented and accepted after two proof-body repair rounds. [Batch 10C R2 register](ABSTRACT_BATCH10C.md) retains the original failures and exact verified evidence. 193 named reports, 44 tests, 171 successful build jobs; PR #8 merged, main replay pending at this reconciliation. [Batch 10D plan](BATCH10D_PLAN.md) is the next proposed work. No analytical or original project-specific closure is implied.

10C main replay passed and is reconciled in the [10C acceptance register](ABSTRACT_BATCH10C.md). All 193 named reports and 44 tests passed; the PR and replay manifest/report members were compared directly and match byte-for-byte. 10D can proceed.
