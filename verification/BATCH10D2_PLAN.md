# Batch 10D.2 — constructive finite tower and total variance

Date: 2026-11-30. Proposed next PR, based on [accepted Batch 10D.1 R1](ABSTRACT_BATCH10D1.md) and the [parent Batch 10D plan](BATCH10D_PLAN.md). 10D.1 has 223 exact named axiom-free reports and 48 Python tests; its [main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46445298169) has passed and is reconciled. D01–D04 are accepted; D05–D12 are not implemented or accepted by this plan. Keep the 40 original editorial groups, previous named audit, frozen RC1, dependency pins and publication boundaries unchanged.

## 1. Scope and fixed dependencies

The target is the finite rational conditional law of total variance, for an actual weighted joint law L : Law (G × Nat) with explicit DecidableEq G and positive total mass. Coordinates are naturals, optionally interpreted as x/c for a common positive natural c. No independence of G and the outcome is assumed. The outer-history wrapper conditions on an explicitly positive Boolean event. This is not a real-valued or measure-theoretic conditional expectation theorem, and does not qualify any external data, application or private runtime.

Use the accepted ConditionalGroups.lean blob 61bcb54362236d0e1e4b41870266ae555b1ea165 as the source interface:
- groupRows, lookupRows, occurs, groupedUnique, groupedOccurrenceRows, lookupGrouped: actual unique groups and per-key row identity.
- groupMassAccounting, groupFirstAccounting, groupSecondAccounting: total/first/second raw moments.
- lookupMass, lookupEventCount, lookupWeightedRestriction, groupPositiveIff, groupNullRejected, groupConditionalMass, groupConditionalAgreement, groupConditionalExpectation, groupLabelProbability, groupWeightsNormalize: positive conditional laws and semantic agreement.
- zeroMassMoments: zero-mass groups have zero first/second moments and variance numerator.

Reuse FiniteLaw.Ratio, RatioEq, ratioAddCommon, ratioAddCongr, ratioMulCongr, ratioScaleEq, probability, condition, restrictAtoms, pushforward, mapMass, mapEventCount, weightedSumMap, weightedMomentOrder, weightedMomentIdentity, varianceNumerator, coordinateMean/Variance and verified arithmetic. SamplingArithmetic.exactDifference is an available exact-subtraction lemma. Do not rely on arbitrary LawAgree implying weighted expectation equality, a bridge not established in the current library.

Suggested files: ConditionalScales.lean (D05–D07), ConditionalMoments.lean (D08–D10), ConditionalHistory.lean (D11–D12); optional ConditionalArithmetic.lean only for explicit reusable polynomial equalities. These are proposed boundaries, not an instruction to rewrite existing modules. One draft PR after the replay; split further only if independently gated dependencies warrant it.

## 2. D05 — common scale constructed without division

For a Group a, define m(a)=totalMass a.rows, s(a)=firstMoment a.rows, t(a)=secondMoment a.rows and v(a)=varianceNumerator a.rows. Define f(a)=m(a) when m(a)>0, and 1 when m(a)=0. Use a Nat pattern or an explicit decidable split, prove f(a)>0 and the positive/zero branch identities.

Define commonScale []=1; commonScale (a::as)=f(a)*commonScale as. Prove strict positivity for arbitrary raw group lists, including empty and all-zero-mass lists.

Construct a list of scaled groups (actual Group, natural coefficient K), not a parallel list indexed by unchecked position. The head coefficient is commonScale as; recurse on the tail and multiply all tail coefficients by f(a). Prove:
1. Erasing coefficients recovers the original group list exactly (including order).
2. A recursive all-row invariant: 0<K and K*f(a)=commonScale gs for each paired group. For the tail use the induction invariant and explicit multiplication regrouping, not a division algorithm.
3. For any positive group, K*m(a)=D with D=commonScale gs. Null groups have f=1, and no positive-normalizer equality K*m=D is asserted for them.
4. Scaling the coefficient list by a positive factor preserves projection and scales the invariant; use this reusable lemma in the recursive construction.

Keep a constructive all-row predicate or explicit recursive proof bundle rather than classical sets, quotient representations or global proof search. No minimum common denominator is required; the product may grow rapidly and is an exact proof representation, not an efficiency claim.

## 3. D06–D07 — actual conditional-mean law and tower identity

From the scaled-group list construct meanAtoms as (U,m), where U=K*s. Prove its totalMass equals groupMass gs and hence totalMass L.atoms for gs=groupRows L.atoms. Construct meanLaw with that derived positivity. All listed groups, even null groups, remain represented; null groups have zero mass and U=0, by zeroMassMoments, and this is a dummy coordinate, not a conditional mean at a null event.

For each positive scaled group prove RatioEq of U/D and s/m. Use the actual Group row lookup and the accepted per-key conditional expectation theorem to link this to the outcome law from condition L (keyEvent key). For c>0, the corresponding rational mean is U/(D*c), agreeing with s/(m*c). Establish group weights as label probabilities using groupLabelProbability and groupedOccurrenceRows/lookupOccurrence. For the arbitrary-natural integral bridge use the accepted exact weighted sums, not only law agreement.

Define B=firstMoment meanAtoms and A=secondMoment meanAtoms. Prove the row-level identity m*U=D*s (case m=0 uses s=0). Sum it by induction using erasure and common-scale invariants:
B=D*groupFirst gs=D*S,
where S is the first moment of the outcome pushforward of L. Thus coordinateMean meanLaw D is RatioEq to the original outcome expectation, and coordinateMean meanLaw (D*c) agrees with coordinateMean outcomeLaw c.

Separately define the semantic mean fold on the *actual groups*, with zeroRatio on null groups and otherwise ratioMul of the group weight m/M and the normalized conditional mean s/m. Prove each contribution equals s/M, including the zero case. Prove the fold equals S/M using the exact partition and ratioAddCommon/ratioAddCongr by list induction. Then prove its agreement with coordinateMean meanLaw D. For original scale c, use s/(M*c), or an independently proved ratio-multiplication distributivity over the fold. A fold whose terms are already defined as the aggregate numerator is not sufficient.

## 4. D08–D09 — derive the moment order and exact decomposition

Work first over arbitrary raw group lists and a supplied *proved* scale invariant from D05, then specialize to groupRows L.atoms. Define W by summing m*K*K*v over the paired groups, not as C-A. For m>0 the accepted weightedMomentOrder and repairAddSubOfLe give m*t=s*s+v, and K*m=D. Prove
D*D*t = m*U*U + m*K*K*v
by explicit distributivity and multiplication reassociation. For m=0, all of s,t,v vanish and both sides are zero; do not cancel by m or construct a ratio there. All integer identities are nonnegative sums.

Sum over the actual paired groups to get C=A+W where C=D*D*T and T is the outcome second moment. Derive A<=C and exact C-A=W. Apply weightedMomentOrder to the actual meanAtoms for B*B<=M*A. Define E=varianceNumerator meanAtoms=M*A-B*B; the accepted order lemma makes the subtraction exact.

Using B=D*S, the original outcome variance numerator V=M*T-S*S, and the already established original moment order, prove two *additive* identities:
D*D*(M*T) = D*D*(S*S) + D*D*V;
M*C = B*B + (E + M*W).
Identify the leading terms by reassociation. Derive D*D*V=E+M*W using constructive cancellation of addition (or exactDifference applied to the two identities). Also expose the equivalent common-scale numerator equation M*C-B*B=M*(C-A)+(M*A-B*B). No unchecked Nat subtraction, assumed Jensen inequality, or arbitrary assumed moment summaries. Audit any exposed supporting algebra lemma; favor short explicit reusable equalities over a generated long normalizer.

## 5. D10 — independent definitions of within and between variance

Let M=totalMass L.atoms, D=commonScale (groupRows L.atoms), Q=M*M*D*D. All denominators require explicit positivity. Define the within variance as a Ratio fold over the original group list:
- null group contributes zeroRatio;
- positive group contributes ratioMul (m/M) (variance of the actual positive group Law Nat).
For each paired group prove this actual contribution is RatioEq to (m*K*K*v)/(M*D*D) by K*m=D; for a null group show the numerator is zero. Use the erasure identity to prove a fold over paired groups represents the original group fold; then use ratioAddCommon/ratioAddCongr induction to establish within=W/(M*D*D), and ratioScaleEq or direct cross multiplication to represent it as M*W/Q. Do not define within as total minus between.

Define between independently as coordinateVariance meanLaw D, whose numerator is E and denominator is Q. Use the moment partition, derived raw decomposition and ratio equivalence to show the original outcome variance equals (E+M*W)/Q. Regroup order of addends via Nat.add_comm and use the accepted ratioAddCommon to conclude RatioEq (variance outcomeLaw) (ratioAdd within between). For c>0 define withinScale as the same group fold using coordinateVariance groupLaw c; betweenScale as coordinateVariance meanLaw (D*c). Prove normalized total variance with common denominator Q*c*c. Prefer one parameterized scaled theorem and a c=1 specialization; ensure the formal unscaled definitions agree, not only the informal expressions.

Also prove the per-occurrence normalized positive-group variance agrees with the existing condition/pushforward law. Use exact equality of masses and first/second weighted sums from lookupWeightedRestriction and weightedSumMap (or an explicit raw moment agreement lemma); no unproved LawAgree-to-variance principle.

## 6. D11 — conditioning on positive outer histories

Use arbitrary finite L : Law X and explicit functions g : X -> G, z : X -> Nat, H : X -> Bool with hH : 0 < eventCount L.atoms H. Define J=pushforward (condition L H hH) (fun x => (g x,z x)). Apply D10 to J and its outcome projection. The outer conditional law has positive mass by construction.

Prove the group conditional mass equals the original joint restriction count for I_k(x)=H x && decide(k=g x). For arbitrary outcome event E and arbitrary natural test f, prove weighted restriction/mapping identities directly by induction on the original raw joint rows and Boolean cases; relate the nested conditional groups to pushforward (condition L I_k hIk) z when the intersection is positive. Prove event-wise law agreement and normalized moment agreement, plus RatioEq of group weight m_k/M_H to the conditional label probability given H. Use those identities and the group fold interpretation in D10 to state the actual positive-history finite total-variance theorem. No nonempty intersection can be inferred from hH alone: null intersections have zero contribution and no normalized group law. Prove the null outer-history rejection via existing nullConditionRejected. Specialize H to decidable history equality when a history-coordinate function is given. General almost-sure and measure-theoretic semantics remain excluded.

## 7. D12 — boundary theorems and fixtures

Prove a single positive group (all other groups zero weight) has zero between variance and within equal to total; use zeroMassMoments plus pairwiseNumerator or the exact mean-atom moment identity. Prove deterministic positive groups (each supported on a single outcome value, permitting repeated rows and zero weights) have zero within variance; derive within=0 via the semantic fold, not from a guessed residual. For the original M06.02 fixture of equally weighted distinct labels at outcomes 0 and 10, prove within=0, between=25 and total=25 in the actual constructors. Include explicit null-group and null-history boundaries. Closed concrete equalities may use constructive definitional computation; no native_decide.

Regression contract: preserve all 48 prior test methods; add exact Fraction tests for coefficient construction/erasure and positive factors, positive group mean and tower agreement, within/between contributions compared against independent centered-square oracles, common coordinate scale and uniform positive weight rescaling, actual outer-history intersections including empty/null ones, single positive group and deterministic/equal-weight mixture fixtures. Include duplicate labels, duplicate atoms, zero weights, unequal positive group masses, unequal means and nonzero internal variance. Use exhaustive small finite grids with independently filtered rows, direct Fraction conditional expectations and variances, plus a scoped nonadditive arbitrary-uncertainty counterexample. Tests are witnesses, not universal proofs.

## 8. Proposed obligation and acceptance map

| ID | Deliverables | Dependency |
| --- | --- | --- |
| D05 | f>0, D>0, scaled-group erasure, positive K and K*f=D | accepted groups, constructive multiplication |
| D06 | Mean-atom mass, normalized mean law, positive-group coordinate meaning, null dummy coordinates | D05, group lookup and moment agreement |
| D07 | Per-row mass*U identity, B=D*S, normalized tower and semantic group-mean fold | D06, partition |
| D08 | Nonnegative per-group identity, C=A+W and exact C-A=W | D05–D07, zeroMassMoments and weightedMomentOrder |
| D09 | Derived mean-law moment inequality and exact D^2*V=E+M*W | D07–D08, exact subtraction |
| D10 | Positive-group conditional variance agreement; semantic within fold; actual between law; normalized total variance, c-scaled and unscaled | D04–D09, RatioEq |
| D11 | Outer positive history and intersection restriction/normalization bridge, null rejection | D04, D10 |
| D12 | Single positive group, deterministic groups, M06.02 actual fixture and edge cases | D06–D11 |

These are eight proof families, not a predetermined theorem count. The 10D.1 main replay is closed and recorded. Start with the factor construction and proof map, verify the semantic mean layer, then build variance and history wrappers. Preserve all 223 names, previous source declarations and 48 tests exactly. Audit every new public theorem and exposed material support lemma. Use explicit typed functions, proper induction case layout, and branch-specific equality transport: no simp, classical, unchecked axioms, placeholders or allowlist relaxation. If compilation or dependency reports fail, repair the earliest helper and retain original failed reports. Nonblocking if_pos/if_neg deprecations, module-system and Node.js migrations remain separate maintenance; do not refactor accepted modules during this PR.

Require native compilation, exact named axiom-free reports, all tests, independently inspected archive hash/CRC/manifest and exact tested source identities, acceptance receipt, merge and main replay. Only then update M06.01–02 for the verified finite rational statements and mark Batch 10's planned finite bridge complete within scope. The next campaign is a statement-level gap review and Batch 11's abstract finite statistical decision inequalities. General real/analytic mathematics, independent review, rights and release decisions remain open. No private implementation or operational changes.

## Acceptance update — 2026-11-30

D05–D12 implemented and accepted on first submission: [10D.2 register](ABSTRACT_BATCH10D2.md), 306 exact named reports, 54 tests and 175 build jobs. PR #10 merged at b5c1d33cdd8ee18bc81cf6a4e5b08111682a77b4; main replay pending at reconciliation. No proof-body repairs required. The planned Batch 10 finite bridge is accepted within its finite rational scope; next is [Batch 11](BATCH11_PLAN.md), with 11A first and replay closure required before opening that mathematical PR.

10D.2 main replay passed and is reconciled in [the acceptance register](ABSTRACT_BATCH10D2.md). All 306 reports and 54 tests passed; the finite bridge is closed within scope.
