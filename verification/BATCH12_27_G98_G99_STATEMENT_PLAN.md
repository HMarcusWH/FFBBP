# Batch 12.27 — G98–G99 finite counterexample statement assessment

Date: 2026-12-08. Pinned parent: `314d104b2718daad97ff5e47e305c80812c18dde`. Reconciled predecessor: 1,040 exact named empty-axiom reports, 125 regression methods and 207 native build jobs. Predecessor acceptance: [Batch 12.26 signed midpoint](BATCH12_26_SIGNED_MIDPOINT.md). This is a standalone elementary mathematical assessment only. No operational inference procedure or application implementation is included.

## Source and disposition

The original November 25 G98 Combined Confidence and G99 Adaptive Aggregation reports were reopened, along with the [round crosswalk](../archive-index/G63_G149_CROSSWALK.csv), [build plan](G63_G149_BUILD_PLAN.md), and [Batch 12.14 finite event-bound acceptance](BATCH12_14_FINITE_EVENT_BOUNDS.md). The source describes standard probability arguments, not original discovery. The original simulations, confidence-sequence algorithms, and adaptive incremental-allocation examples have not been rerun or imported. G98 is a statistical supplement; G99 contains the designated finite proof candidate.

The proposed formalization concerns the fixed negative examples only: an unadjusted intersection need not preserve the individual error rate, and reporting one previously observed frozen level need not preserve an individual crossing bound. The general process-level guarantees remain separate, including the common-null, adaptedness, conditional-expectation, positivity, predictability and filtration premises. No actual supermartingale API or confidence-sequence construction is advanced here.

## G98 — exact two-event sharpness example

Use three distinct labels A, B and N, with natural weights 1, 1 and 18, respectively, and total mass 20. Define the two failure events by their respective labels, and define joint success as the complement of the union. Under the actual existing finite Law representation, prove:

- Each marginal failure probability is 1/20.
- The intersection has probability zero.
- The union has probability 1/10.
- Joint success has probability 9/10, strictly below 19/20.

This is the stipulated abstract disjoint-event example from G98, not a claim that the specific beta-mixture and empirical Bernstein processes realize disjoint failures. Reuse the accepted finite event-accounting and complement statements rather than treating event probabilities as free parameters.

## G99 — fixed three-state frozen-level counterexample

The source fixes disjoint events of probability 9/200 each. Use three labels A, B and N with weights 9, 9 and 182, total mass 200. Both level functions have value one initially; at time 1 the two respective values are 21 on their own labelled event and 11/191 elsewhere. Time 2 repeats the time-1 levels exactly.

Represent levels by natural numerators on a common positive denominator 191: initial 191, high 4011, low 11. The threshold 20 has numerator 3820. The expected numerator at each of the three times is 191; at either frozen time the weighted numerator sum is 38,200. Use actual finite weighted expectation and normalized event probabilities with explicit denominator transport.

The proposed statements concern only this closed three-label, three-time example:

- The law has positive mass and the level functions are positive at each time. The levels have unit normalized means at all declared times and freeze after time 1.
- The strict threshold crossing probability for each individual frozen level is 9/200, while the initial crossing is empty. The frozen crossing events are disjoint.
- Define the fixed past-winner comparison in the stated example at time 1 and use its recorded level at time 2. Choose A on equality (the source does not specify a tie convention; both tied levels are equal, so this choice cannot affect the reported level). The crossing predicate equals the union of the two frozen events pointwise, giving probability 9/100, strictly above 1/20.
- As a check on the source's fixed-mixture comparison, the equal average of the two levels never exceeds 20 in this finite example. Its denominator is 382, and the sum of numerators on A or B is 4022, below 7640; on N the sum is 22. This proves only the particular finite comparison, not a process-level validity guarantee.

For the trivial initial information and the three-state full information at time 1, the unit means and the exact freeze provide the elementary identities behind the source's finite martingale example. Do not equate these identities with a general formal theorem of conditional expectation. No general adaptive selection, allocation, or evidence aggregation mechanism is included. The original G99 benchmark and its descriptive results remain outside scope.

## Reusable accepted prerequisites

FiniteEventBounds.eventCellAccounting and eventCellTotal give actual finite cell masses; probabilityIntersectionBounds gives the normalized finite intersection bounds. FiniteLaw.Law, probability, eventCount, probabilityDisjointUnion and probabilityComplement supply the finite-law representation. FiniteLaw.RatioEq and RatioLE are cross-multiplication relations. Use explicit positive denominators, actual weighted sums, and constructive finite case analysis. Batch 12.14 is already reconciled; the current accepted report includes those names. No general measure-space probability theorem is assumed.

## Fresh exact arithmetic check

A local Python calculation used fractions.Fraction and direct enumeration of the two three-row laws, with no floating point arithmetic. All assertions passed.

| Check | Result |
| --- | --- |
| G98 marginal failures | 1/20 each |
| G98 intersection and union | 0 and 1/10 |
| G98 joint success | 9/10 |
| G99 individual expert-time mean, positivity and crossing checks | Six expert-time cases passed |
| G99 freeze and disjoint crossing checks | Passed |
| G99 selected-level crossing | 9/100 |
| G99 equal fixed average crossing | 0 at all three times |

The exact arithmetic also checks that the fixed average has mean one at each time. These are bounded fixture checks, not a native Lean run or independent scientific validation. The original simulations have not been replayed.

## Candidate gates

Construct a standalone finite-law candidate restricted to the above fixtures. Freeze the actual named theorem inventory after statement review. Use a separate exact regression method and require all existing and appended names to report empty axiom dependencies, native compilation, full regression, archive verification, candidate/preview source identity, merge, main replay and permanent evidence reconciliation. Preserve the 1,040-report prefix, prior proofs, dependency lock, historical failures, separate primitive diagnostic, frozen RC1 and strict policy. General process-level and analytical claims, independent review/reproduction, licensing and release authorization remain separate.

**Disposition:** documentary assessment complete. No new executable file, native declaration or accepted count is claimed.
