# Batch 12.26 — G76 standalone midpoint statement assessment

Date: 2026-12-07. Provisional reviewed parent: `9e0a05badc78923a06932e56590d350205aca865`. Batch 12.25 R2 is merged and has 1,015 exact named empty-axiom reports, 124 regression methods and 206 build jobs at the PR level. Main run 47888009660 is still queued at the time of this assessment. The permanently reconciled predecessor remains 898 names. This documentation is staged separately and does not advance the accepted baseline or authorize a new executable proof branch before reconciliation.

## Source and mathematical disposition

The November 24 G64–G80 consolidated reference, G76, states the classical worst-case absolute-distance midpoint principle for a nonempty bounded scalar subset of the real line. Its infimum and supremum can be unattained. The midpoint need not belong to a disconnected set. This review concerns only a standalone elementary mathematical restriction with explicitly attained signed integer endpoints. It is not a statistical confidence statement, a method for constructing or processing observations, an application claim, or independent qualification. No private source archive, implementation or benchmark is transferred.

## Exact proposed coordinate convention

Let P : Int -> Prop be an arbitrary scalar subset predicate and let l,u : Int satisfy

    P(l), P(u), and for all x, P(x) -> l <= x and x <= u.

These premises imply l <= u and nonemptiness. There is no assumption of connectedness, enumerability, a decidable predicate P, or membership of the midpoint. The candidate represents a center by an arbitrary integer m in doubled units (physical scalar coordinate m/2). Use the existing ordinary Int arithmetic and signedAbs, defined as the maximum of opposite signs. Write

    loss2(m,x) = signedAbs(m-2*x)
    worst2(m,l,u) = maxI(loss2(m,l), loss2(m,u))
    midpoint2(l,u) = l+u
    width(l,u) = u-l.

No natural-number subtraction or clipping is permitted. Loss2 and worst2 are twice the corresponding scalar losses; width is in the original coordinate units. Consequently the minimum doubled loss is width, representing scalar loss (u-l)/2. This convention handles odd endpoint sums exactly, including negative half-integer centers. It does not claim that every real estimate is represented.

## Proposed proof obligations

1. Show ordinary signedAbs is nonnegative, symmetric under sign reversal, and zero exactly at zero, using the existing endpoint selectors and strict integer order. Audit any additional signed arithmetic helpers. Reuse absCapIff rather than assume a new distance axiom.
2. Establish that for every m and every x satisfying l<=x<=u, loss2(m,x)<=worst2(m,l,u). Convert both endpoint loss bounds to two-sided signed inequalities with absCapIff. Transport them through doubled coordinate order and monotonic subtraction. Prove the bound for all x, not just for endpoints.
3. For the declared predicate P, prove that worst2 is an actual attained maximum: it bounds every P-member, and one of the attained endpoints has loss exactly worst2. Select the endpoint by constructive comparison of the two integer losses. Do not introduce a supremum operator or assume choice.
4. Prove the midpoint endpoint equalities loss2(l+u,l)=u-l and loss2(l+u,u)=u-l using signed subtraction and l<=u. Conclude that the midpoint's worst loss is exactly width.
5. For every integer center m prove width<=worst2(m,l,u). Split m<=l+u or l+u<=m. In the first case the upper endpoint's loss is at least width; in the second case the lower endpoint's loss is at least width. This is a universally quantified bound in the doubled integer coordinate convention. Together with obligation 4 it establishes the G76 finite-coordinate counterpart.
6. As a separately stated elementary strengthening, derive worst2(m,l,u)=width+signedAbs(m-(l+u)) under l<=u, or prove equality with width iff m=l+u directly by the two endpoint bounds. This makes uniqueness explicit, including l=u. It is a proposed corollary, not a separately accepted source claim. Failure to close it must remain visible.

The interval [l,u] is a special case, but the main statement is about arbitrary P with attained endpoints. A discrete grid can contain gaps; midpoint2 does not need to equal 2*x for any member x. Empty sets and unbounded sets are outside the premises. The general real-valued G76 statement, existence and approximation of infima/suprema, limiting nonattained endpoints, arbitrary rational denominators and any statistical interpretation remain separate.

## Reviewed prerequisite evidence

The actual merged R2 source was reopened. StrictIntArithmetic.add_comm, add_assoc, two_mul, le_trans, le_total, le_antisymm, add_le_add, sub_le_sub_left/right, sub_le_sub and the signed subtraction/cancellation identities are present. SignedScalarIntervals.maxLeIff, maxEqLeft, maxEqRight, absCapIff, intervalDifferenceBound and the endpoint/diameter statements are present. In particular signedAbs is already defined by maxI (-d) d. They have passing named reports at the merged candidate's PR level; main acceptance of these prerequisites is not yet reconciled. The earlier SharedAbsoluteDistance.absoluteTriangle is a natural-coordinate theorem, not automatically a signed-distance result. DoubledGridSquaredDistance.doubledGridSharpness is an earlier squared-expected-distance correspondence with a different scale and conclusion; do not treat it as the G76 absolute-loss maximum.

## Fresh bounded arithmetic assessment

A new local Python calculation used exact integers, iterating all nonempty subsets of {-4,-3,...,4}. For each subset S, l=min(S), u=max(S), m=l+u, w=u-l. It checked the midpoint endpoint equalities, every member's upper bound, and for all trial doubled centers c=-12,...,12 the lower bound, exact endpoint maximum and equivalence of attaining the optimum with c=m. No real-data or original source benchmark is used.

| Check family | Count |
| --- | ---: |
| Nonempty subsets | 511 |
| Disconnected subsets (proper gaps between endpoints) | 466 |
| Singletons | 9 |
| Odd endpoint sums (half-integer midpoint) | 224 |
| Midpoint outside the original set, including half-integers | 363 |
| Endpoint equality cases | 511 |
| Member-wise midpoint upper bounds | 2,304 |
| Universal-estimate lower-bound checks on the trial grid | 12,775 |
| Exact endpoint-maximum checks on that grid | 12,775 |
| Unique-minimizer equivalence checks on that grid | 12,775 |

All assertions passed. The counts overlap; they are not independent experiments or a universal proof. The test grid is finite; the intended theorem quantifies over all declared integers.

## Native acceptance sequence

First finish and permanently reconcile Batch 12.25 against the actual merged replay, retaining both failures and diagnostic reports. Rebase or transfer this documentation-only assessment onto that reconciled baseline, then construct the new standalone mathematical candidate. Freeze its actual named inventory only after proof review. Preserve all prior statements and proof bodies, accepted report prefix, strict gate, toolchain and dependency lock, frozen RC1, historical failure evidence and publication boundaries. Append a separate exact regression method and require native compilation, all exact empty-axiom reports, full suite, archive verification, source identity, merge, main replay and permanent evidence reconciliation. No alternate foundational track, application implementation, or independent review claim.

**Disposition:** scoped documentary assessment complete and staged; no new executable source, Lean run, theorem acceptance or change to main. Main replay is the current dependency.

## Integration overlay — 2026-12-07

The staged assessment at `eb6eec290e9880287454a64099f85029dbc03782` is integrated into the documentation-only Batch 12.25 reconciliation. The original staging description is retained as historical context. Main run 47888009660 passed and the [permanent acceptance record](BATCH12_25_SIGNED_SCALAR_INTERVALS.md) reconciles the 1,015-name baseline, 124 regression methods and 206 native build jobs. The actual merged parent executable source and prerequisite statements remain unchanged; the former main replay blocker is cleared.

The exact finite calculation was freshly rerun locally before integration. All previously recorded counts match: 511 nonempty sets, 466 with gaps, nine singleton sets, 224 odd endpoint sums, 363 midpoint-outside cases, 511 endpoint checks, 2,304 member-wise checks and 12,775 cases each of the lower bound, attained maximum and unique-minimizer equivalence. In addition the stronger doubled-loss identity was checked on all 12,775 trial-center cases. No assertion failed. These are bounded mathematical checks only.

**Current disposition:** statement assessment integrated, ready for the separate standalone proof candidate; no new native run, named theorem acceptance or executable source change in this integration. The strict gate and all scope limits remain controlling.
