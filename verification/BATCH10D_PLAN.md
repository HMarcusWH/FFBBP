# Batch 10D — finite conditional expectation and total variance

Date: 2026-11-30. Proposed next PR, following [Batch 10 plan](BATCH10_PLAN.md) and accepted [10B](ABSTRACT_BATCH10B.md) and [10C R2](ABSTRACT_BATCH10C.md). 10C has 193 exact named empty-axiom reports and 44 tests; the [main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46434779761) has passed and its evidence is reconciled. This plan is not a new proof or acceptance. It targets M06.01–02 in the original 40-group inventory, preserving that denominator and every accepted declaration.

## 1. Goal and reusable interfaces

Prove the finite rational form of the conditional law of total variance from the actual weighted joint probability law, not precomputed moment summaries. All coordinate values are nonnegative naturals, optionally interpreted on a common positive rational coordinate scale c. Finite labels have an explicit DecidableEq instance. There is no assumption of independence between model labels and outcomes. Only positive conditioning events admit a normalized law. General signed and real coordinates, measure-theoretic conditional expectation, regular conditional distributions and almost-sure uniqueness remain outside this PR.

Proposed modules:
- ConditionalGroups.lean: finite group construction and mass/moment partition identities; import FiniteMoments.
- ConditionalMoments.lean: derived positive common scales, conditional-mean law, tower and normalized total variance; import ConditionalGroups and the existing audited arithmetic. A separate ConditionalArithmetic.lean is optional if necessary to isolate lengthy explicit polynomial equalities; every exposed helper must be audited.

Reuse Law, Ratio, RatioEq, ratioAdd, ratioMul, probability, condition, restrictAtoms, restrictMass, conditionProbability, conditionCongr, pushforward, mapMass, weightedSum, weightedSumAdd, weightedSumAppend, weightedSumMap, firstMoment, secondMoment, varianceNumerator, weightedMomentIdentity, weightedMomentOrder, variance, coordinateMean and coordinateVariance. Use already accepted constructive arithmetic. No refactoring of existing source during this proof campaign.

## 2. B10D.01 — construct actual conditional groups

Input L : Law (G × Nat), with rows ((g,x),w). Build groups recursively by insertion with decidable equality of g; the group for a label contains exactly its weighted outcome rows. Repeated labels and zero-weight rows are legal inputs. Use an explicit recursive predicate for distinct group labels, not a classical set or an assumed external support enumeration. Prove insertion and recursion preserve unique labels and complete row accounting. For every Boolean outcome event E and group key g, the group's event count must equal the original joint event count for label g and E. Include the missing-key zero case. Prove weighted-sum partition identities directly for arbitrary nonnegative natural test functions rather than assuming LawAgree implies arbitrary expectation equality; the latter bridge has not yet been established generally.

For the projected outcome law, let M be total mass, S first-moment numerator and T second-moment numerator. Each derived group row list has m_g, s_g, t_g and v_g=m_g*t_g-s_g*s_g. Prove sum_g m_g=M, sum_g s_g=S, sum_g t_g=T. A zero-mass group has all weights zero, both moment numerators zero and variance numerator zero; it is not normalized. For m_g>0 construct the group Law Nat and prove observational equivalence with the outcome pushforward of the accepted condition constructor on the label event, as well as equality of the normalized first and second moments using directly proved count/weighted-sum identities. The group probabilities are m_g/M. Prove their sum is one. No duplicate label may be counted twice and no positive-mass row may be lost.

## 3. B10D.02 — common scales and finite tower identity

Construct D>0 from the product of group factors f_g, with f_g=m_g if m_g>0 and f_g=1 otherwise. Empty product is one. For each group construct K_g>0 as the product of every other factor by structural recursion: head gets the tail product; each tail factor is multiplied by the head factor. Prove K_g*f_g=D at every row. Do not rely on an unproved division or least-common-multiple operation. Set U_g=K_g*s_g (zero for zero-mass groups). For positive groups, prove RatioEq of U_g/D and s_g/m_g. A zero-weight U_g is a dummy coordinate in the weighted list, not an asserted conditional value.

Construct the actual law of the conditional-mean coordinates as atoms (U_g,m_g) with total mass M, which is positive. Interpret its coordinates on scale D. Define B=sum m_g*U_g and A=sum m_g*U_g^2. Prove B=D*S; therefore the normalized mean of that law is B/(M*D)=S/M. Also prove that this expectation equals the sum over positive groups of their group probability times their normalized conditional mean. Use an explicit finite Ratio sum with ratioAddCommon and ratioAddCongr, or a verified common-denominator fold. Prove the semantic identity, not merely an integer rearrangement.

For zero-mass rows, the group carries no probability; skipping their ratio term is valid because the contribution numerator is zero. No ratio with denominator zero is constructed. Treat the all-zero raw group list as an intermediate object only; the grand normalized input ensures at least one positive group.

## 4. B10D.03 — derive total variance and its normalized semantics

Let C=D^2*T. For each positive group, use weightedMomentIdentity/weightedMomentOrder to prove m_g*t_g=s_g^2+v_g. Derive the exact nonnegative-addend identity

D^2*t_g = m_g*U_g^2 + m_g*K_g^2*v_g.

This identity also holds for a zero-mass group because its s_g,t_g,v_g vanish. Summation gives

C=A+W, where W=sum_g m_g*K_g^2*v_g.

Thus A<=C and C-A=W; the first moment-order premise is derived, not supplied. Apply weightedMomentOrder to the actual mean-coordinate law (U_g,m_g) to prove B^2<=M*A. Use the exact subtraction lemmas after the relevant order is proved to derive

M*C-B^2 = M*(C-A) + (M*A-B^2) = M*W + (M*A-B^2).

Establish that the total on the left is D^2*(M*T-S^2), using B=D*S and constructive multiplication/subtraction identities. No hidden truncation is allowed. All three numerator terms have common positive denominator M^2*D^2; for coordinates originally scaled by c>0 the denominator becomes M^2*D^2*c^2.

Define within variance as the finite Ratio sum over positive groups of (m_g/M)*variance(groupLaw_g). Prove each contribution equals m_g*K_g^2*v_g/(M*D^2), and prove their sum equals W/(M*D^2). This is the same normalized value as M*W/(M^2*D^2). Define between variance using coordinateVariance of the actual conditional-mean law at scale D, which has numerator M*A-B^2. Prove RatioEq of the original outcome variance and ratioAdd of these independently defined within and between variances. Do not define either term simply as a residual of the total. If including original scale c, prove the same normalized identity under common coordinate scaling using accepted scale results.

For the conditional-on-history version, start from a finite joint Law with history, group label and outcome. Restrict on a Boolean outer history event H of strictly positive mass (in particular H={Y=y}). Map the resulting normalized conditional law to (G × Nat) and apply the proved grouping construction. Prove that each positive group law is equivalent to the joint restriction on H and the group label, with its weight equal to the group conditional probability given H. Thus for every such H the theorem genuinely states the conditional law of total variance under the conditioned law. Null histories are excluded by conditionExists/nullConditionRejected. Do not assert an almost-sure regular conditional expectation theorem.

## 5. Frozen proposed obligation map

| ID | Proposed theorem family | Dependency |
| --- | --- | --- |
| D01 | Recursive group insertion and unique-key completeness | FiniteLaw, DecidableEq |
| D02 | Group event-count equality and arbitrary nonnegative weighted-sum accounting | D01, weightedSum |
| D03 | Partition of mass, first and second moments; zero-group vanishing | D02, massZeroIff |
| D04 | Positive group conditional law, conditional probability and conditional-moment agreement; normalized group weights | D01–D03, condition/pushforward |
| D05 | Construct common positive D and per-row positive K_g with K_g*f_g=D | D03, audited arithmetic |
| D06 | Actual conditional-mean law; U_g/D represents each positive-group conditional mean | D04–D05 |
| D07 | Finite tower identity B=D*S and normalized expectation-of-conditional-means identity | D02–D06 |
| D08 | Exact nonnegative per-group variance addend; C=A+W and A<=C | D03–D06, weightedMomentOrder |
| D09 | B^2<=M*A from the actual mean law; exact subtraction and total numerator decomposition | D07–D08, weightedMomentIdentity |
| D10 | Within-variance sum and between-variance law equivalence, normalized total variance including common coordinate scale | D04–D09, RatioEq |
| D11 | Outer positive history conditioning and joint-restriction semantic bridge | D04, D10, conditionMultiplication |
| D12 | Single positive group, zero-mass groups, deterministic groups and original M06.02 mixture (0,10; equal weights): within=0, between=25, total=25 | D10–D11 |

These twelve IDs are proof obligations, not a commitment to exactly twelve declarations. Use a staged implementation (grouping first, then common-scale and tower, then variance and conditional-history wrapper). The proposed next PR is one scoped mathematical campaign; split into smaller gated PRs only if proof dependencies warrant it. Any missing finite equivalence needed by the normalized interpretation must be proved or explicitly left as an open obligation; do not silently substitute precomputed summaries.

## 6. Regression and acceptance contract

Add independent exact Fraction regression methods for (a) group completeness, repeated labels and zero weights, (b) per-key conditional mass and moment agreement including null-group rejection, (c) common-scale factor construction with unequal and repeated positive masses and dummy zero groups, (d) tower identity and normalized within/between variance computed by independent centered-square oracle, (e) positive outer histories and null-history rejection, and (f) the M06.02 mixture, one-group and deterministic cases, coordinate-scale and positive-weight-rescaling invariance. Use exhaustive small finite grids and deterministic fixtures, with at least one group with nonzero internal variance and one with differing means. Include explicit test cases showing that conditional total variance does not imply arbitrary uncertainty sources are additive. Do not treat test enumeration as a proof.

The 10C main replay is verified and recorded. Preserve the 193 prior audit names, theorem bodies, accepted modules and 44 Python test methods. Add every new public theorem and exposed material helper to the exact named axiom check. Freeze the statement map and source blob identities; use explicit typed functions and separate induction branch layouts to avoid the 10C inference/parser issues. Require successful native build, all old and new exact zero-axiom reports, all tests, artifact integrity and tested-tree matching, merge and main replay. Retain the complete report; update M06.01–02 only for verified finite rational claims and keep the original 40-group baseline separate. If the strict gate fails, isolate the proof or dependency, document the failure, and repair without weakening the statement.

## 7. After 10D

If the gates pass, Batch 10's planned finite probability bridge is complete within its scope. Perform a per-claim gap review before Batch 11: identify exactly which finite normalization, expectation, and moment premises are discharged, and which remain. Batch 11 focuses on general abstract finite statistical decision inequalities and product-law bounds, not a private implementation or a release. Standard-foundations analytic work remains subject to a separate foundational decision. No change to toolchain, lockfile, frozen RC1, license, publication boundary or operational authorization.

## Implementation split — 2026-11-30

For independently reviewable proof boundaries, stage 10D.1 will implement D01–D04 in ConditionalGroups.lean and require its own native acceptance and replay before relying on its interface. Stage 10D.2 will implement D05–D12 from that verified grouping layer, including the constructed common scale, tower identity, normalized variance decomposition and outer-history wrapper. This split changes no proposed mathematical target, original inventory denominator or strict gate. 10D.1 alone does not close M06.01 or Batch 10.

## 10D.1 acceptance — 2026-11-30

D01–D04 accepted after R1 proof-only repair: [conditional-group register](ABSTRACT_BATCH10D1.md), 223 exact axiom-free reports, 48 tests, 172 build jobs; PR #9 merged, main replay pending at reconciliation. [Detailed Batch 10D.2 plan](BATCH10D2_PLAN.md) specifies the remaining eight families against the now-accepted group interface. 10D.1 does not close M06.01 or Batch 10 by itself.

10D.1 main replay passed and is reconciled in [the acceptance register](ABSTRACT_BATCH10D1.md); 223 reports and 48 tests. D05–D12 remain proposed in the [10D.2 plan](BATCH10D2_PLAN.md).

10D.2 accepted and merged: [83 added declarations](ABSTRACT_BATCH10D2.md), all 306 reports axiom-free, 54 tests, 175 build jobs. D01–D12 now have scoped mathematical evidence. The final main replay remains pending; no full measure-theoretic claim is implied.

10D.2 main replay passed and is reconciled; D01–D12 accepted within finite rational scope.
