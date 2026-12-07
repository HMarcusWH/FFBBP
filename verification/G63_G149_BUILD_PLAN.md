# G63–G149 mathematical build plan

**Planning snapshot · 6 December 2026.** Review the finite squared-loss proof already in [PR #33](https://github.com/HMarcusWH/FFBBP/pull/33). The first new proof to schedule is the G68–G69 absolute-loss bound. G95 is the next candidate because the existing Bernoulli word-law theorem supplies its hardest finite probability calculation. The [round-by-round crosswalk](../archive-index/G63_G149_CROSSWALK.csv) gives the proposed disposition for all 87 identifiers. G identifiers label research rounds. Mxx.yy identifiers refer to the [40 historical statement groups](ABSTRACT_STATEMENT_INVENTORY.md).

## Starting point

[Batch 12.18](BATCH12_18_NORMALIZED_MIDPOINT.md) records the accepted mathematical baseline at [`0918ded5`](https://github.com/HMarcusWH/FFBBP/commit/0918ded5e4c188df16a9b0909410d881d13d480f): 836 named empty-axiom reports, 118 Python regression methods and 199 Lean build jobs. M10.01 gives the normalized squared loss at the constant midpoint on the doubled nonnegative integer grid. At the planning snapshot, [PR #33](https://github.com/HMarcusWH/FFBBP/pull/33) was a draft at [`9806b236`](https://github.com/HMarcusWH/FFBBP/commit/9806b236c920e8dbe70190235e57157bea9fc6f5). It proposes four M01.03 normalized lower-bound declarations under a shared positive finite law. Its targets are 840 reports and 119 methods. Consult the [candidate run](https://github.com/HMarcusWH/FFBBP/actions/runs/47657389305) for subsequent CI status.

## Finite proof queue

| Order | Work | Acceptance criterion |
|---|---|---|
| 1 | **M01.03 and M10.01 · squared loss.** Review PR #33. After acceptance, express the general finite lower bound and the constant-midpoint equality on the same doubled grid. | State the shared-law premise and the coordinate scaling. Show that the midpoint attains the lower bound even when the endpoint gap is odd. Reconcile PR evidence with the merged source before updating the [residual register](BATCH11D_RESIDUAL_GAPS.md). |
| 2 | **G68–G69 · absolute loss.** Take two normalized finite observation laws, one estimate rule and two target values. Sum the pointwise triangle inequality against the overlap of the laws. Reuse [finite total variation](ABSTRACT_BATCH11A.md). | Derive overlap mass `1 − TV(P,Q)`. Prove that the larger expected absolute loss is at least `abs(θ₁ − θ₂) × (1 − TV(P,Q)) / 2`. G68 follows on setting the laws equal. Check partial overlap, disjoint supports, repeated atoms, zero-weight rows, unequal denominators and coincident targets. |
| 3 | **G95 · rare-outlier witness.** Assign probability ε to μ/ε and the remaining mass to zero, with 0 < ε < 1 and μ nonzero. Use [M05.04 and the Bernoulli word-law construction](ABSTRACT_BATCH11B1.md). | Prove mean μ, finite variance and all-zero probability `(1 − ε)^n` for independent draws. Then fix an interval rule bounded on the zero sample, choose a mean outside that interval and derive a finite-sample coverage upper bound. State the quantifiers and the coordinate domain. |
| 4 | **G84/G86 · identified sets.** Under `a = θ + b` and `abs(b) ≤ B`, characterize the interval of possible θ. An auxiliary observation `d = b + c` with `abs(c) ≤ C` imposes a second interval. Both bias bounds are nonnegative. Use M13.01 and the normalized M13.02–03 examples. | Construct a compatible witness for every point in `[a − B, a + B] ∩ [a − d − C, a − d + C]`. Cover the empty, touching and positive-width cases. G76 adds a separate minimax midpoint statement for a nonempty bounded scalar set. |
| 5 | **G98/G99 · selection.** Reconstruct the two-expert example using the [finite two-event bounds](BATCH12_14_FINITE_EVENT_BOUNDS.md). | Prove the crossing probability 9/200 for each expert and 9/100 for the past-winner level rule from the time-indexed levels and their disjoint crossing events. Proving validity of predictable allocation to incremental returns requires a separate filtration and supermartingale argument. |

Items 4 and 5 can be specified while items 2 and 3 are formalized. A later finite batch can handle G70–G71 (common likelihood and fiber constancy), G75 (duplicate data), and M15.02 (derive normalized diameter-tail bounds from actual finite coverage events). For G115–G117 distinguish a predetermined prefix from a data-selected run. G112/G133 can then use an explicit absorbing-count recurrence with a declared quantile, tie convention, horizon and rejection boundary.

## Disposition of the remaining work

| Rounds | Place in the build |
|---|---|
| G63–G80 | Cite methodology and evidence classifications as background. Use the mathematical examples where the hypothesis can be stated independently. G81 was proposed in the synthesis. The reviewed series contains no G82 report. |
| G83–G114 | Use G104 to record the target, support, moment and dependence assumptions, selection rule and time horizon. G109–G110 are replay and synthesis references. G113 computes path probabilities for supplied boundaries. G114 adds rational enclosures for those boundaries. The finite computations are candidates for exact regressions. Time-uniform guarantees require a process-level proof. |
| G115–G126 and G132 | Prioritize the fixed-prefix bounds. The recurrence, compensator and higher-cumulant material belongs on the probability and asymptotics backlog. G132 indexes G115–G131 and records replay evidence. |
| G105/G112 → G133–G136 | Start the quantile line with the finite-horizon least-favourable law. Subsequent work addresses infinite-horizon bounds and stopped-martingale wealth. Require separate finite-horizon, limiting and stopping arguments. |
| G127–G131 → G137–G149 | Start the Gauss–Hermite line with finite moment identities, the overlap representation and finite-order certificates. Review fixed-argument expansions, the fixed-parameter Brownian crossover, its large-parameter expansion and the moving-subcritical limit as separate statements. Before using any result as an error bound, identify the measure, integrand, dimension, order and error norm. Normalized quantities also need a positive denominator bound and error propagation. |

## Where to record progress

For a new finite result, write the exact statement and residual assumptions in its batch record. Add the Lean module, ordered root and CI axiom checks, and an exact arithmetic regression. Update the [inventory](ABSTRACT_STATEMENT_INVENTORY.md), [residual register](BATCH11D_RESIDUAL_GAPS.md) and [research status](../RESEARCH_STATUS.md) after verifying the native result, preserved report prefix, artifact identities and the replay on the merged main commit.

The [remaining build roadmap](REMAINING_BUILD.md) carries real-valued laws in Batch 13, measure-theoretic probability in Batch 14, and limits and decision theory in Batch 15. Evaluate the required axiom dependencies before scheduling a proof in those tracks. Independent mathematical review, independent cold reproduction and release decisions have their own records. [Foundation decision](BATCH12_3_FOUNDATIONAL_DECISION.md) · [Reviewer handoff](BATCH12_11_REVIEWER_HANDOFF.md) · [Publication scope](../governance/PUBLICATION_SCOPE.md)

## Status overlay — 6 December 2026

[Batch 12.19](BATCH12_19_FINITE_SQUARED_DISTANCE.md) has been merged, replayed and reconciled (840 named empty-axiom reports, 119 regression methods, 200 native build jobs). The original planning snapshot above remains historical. The next scoped candidate is Batch 12.20: the standalone finite doubled-grid correspondence between M01.03 and M10.01. No supplementary statement is thereby admitted or accepted; the strict foundational and publication policy remains controlling.

## Status overlay — Batch 12.20

[Batch 12.20](BATCH12_20_DOUBLED_GRID_SHARPNESS.md) has been merged, replayed and reconciled (845 named empty-axiom reports, 120 regression methods, 201 native build jobs). Queue item 1 closes within its declared finite doubled-grid correspondence scope only. Next: G68–G69 standalone mathematical statement review, checking assumptions, exact correspondence and publication eligibility. The original snapshots remain historical. No supplementary statement is thereby admitted or accepted.

## Status overlay — G68–G69 review

[Statement review](G68_G69_STATEMENT_REVIEW.md) completed. The two absolute-distance lower bounds are distinct from the accepted squared-distance results; finite normalized TV and common-support accounting are existing mathematical prerequisites. Exact finite absolute-distance correspondence remains proposed, not accepted. The strict 845-report baseline and publication policy are unchanged.

## Status overlay — Batch 12.21

[Batch 12.21](BATCH12_21_SHARED_ABSOLUTE_DISTANCE.md) has been merged, replayed and reconciled (857 named empty-axiom reports, 121 regression methods, 202 native build jobs). G68 is accepted within its declared finite shared-law scope. G69 remains a separate open statement; its current evidence boundary is recorded in the [statement review](G68_G69_STATEMENT_REVIEW.md#batch-1221-evidence-overlay-and-g69-review). The earlier planning snapshots and crosswalk remain historical. No new proof or application is admitted by this overlay.

## Batch 12.22 final acceptance — 2026-12-07

[G69 finite two-law absolute-distance acceptance](BATCH12_22_TWO_LAW_ABSOLUTE_DISTANCE.md): PR #36 merged and main replay passed; 871 unique exact named empty-axiom reports, 122 Python methods and 203 native build jobs. Three evidence archives freshly rehashed and CRC checked, prior 857-report prefix and dependency manifest byte-identical; candidate, tested PR preview and actual merge contents identical. Fourteen declarations establish the finite natural-coordinate two-law absolute-distance bound, overlap complement identity, unscaled expectation and threshold invariance under full finite-law agreement, and equal-law threshold correspondence. G68 and G69 are accepted within their stated finite scopes. General real-valued and measure-theoretic extensions, independent review/reproduction, licensing and release authorization remain outstanding. Historical M-series review sets, frozen RC1, strict policy and publication boundaries are unchanged.

## Batch 12.23 consolidated review — 2026-12-07

[Consolidated G68–G69 statement review](BATCH12_23_G68_G69_CONSOLIDATED_REVIEW.md) is complete within the declared finite natural-coordinate scopes. No additional theorem or native run is claimed. Next standalone mathematical statement review: G95. Broader analytical and independent assurance obligations remain open.

## Batch 12.24 final acceptance — 2026-12-07

[G95 finite rare-outlier acceptance](BATCH12_24_FINITE_RARE_OUTLIER.md): PR #37 merged and main replay passed; 898 unique exact named empty-axiom reports, 123 Python methods and 204 native build jobs. Three evidence archives freshly rehashed and CRC checked, prior 871-report prefix and dependency manifest byte-identical; candidate, tested PR preview and actual merge contents identical. Twenty-seven named declarations establish the scoped finite natural-coordinate rare-outlier correspondence, including actual independent word-law atoms, exact finite moments, zero-word probability, point-law total variation, and the strict positive-target statement under its explicit bounded-membership hypothesis. The general real-valued, randomized, sequential and asymptotic statements remain outside the checked scope. Independent review/reproduction, licensing and release authorization remain outstanding. Historical M-series review sets, frozen RC1, strict policy and publication boundaries are unchanged. Next proposed standalone mathematical statement review: G84–G86 scalar identified sets.

## Batch 12.25 final acceptance — 2026-12-07

[Signed scalar interval acceptance](BATCH12_25_SIGNED_SCALAR_INTERVALS.md): PR #38 merged and main replay passed; 1,015 unique exact named empty-axiom reports, 124 Python regression methods and 206 native build jobs. Five evidence archives locally rehashed and CRC checked, prior 898-report prefix and dependency manifest byte-identical; passing PR and main reports byte-identical, candidate and actual merge contents identical. This adds 51 scoped signed-integer scalar interval declarations and 66 constructive signed arithmetic support declarations. Both failed attempts are retained. The separate upstream diagnostic reports 19 empty and 49 propext-dependent entries out of 68; none of those dependencies are accepted by the strict named project gate. G84 and G86 are accepted only in the stated signed-integer population compatibility scopes; G85's Gaussian, statistical calibration, minimax and confidence claims remain separate. The unrestricted rational/real extension, independent review/reproduction, licensing and release authorization remain outstanding. Historical M-series review sets, frozen RC1, strict policy and publication boundaries are unchanged. Next: [G76 standalone midpoint statement assessment](BATCH12_26_G76_STATEMENT_PLAN.md), integrated as documentation only; executable candidate not yet constructed.
