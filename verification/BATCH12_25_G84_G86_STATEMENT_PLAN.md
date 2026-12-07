# Batch 12.25 — G84–G86 scalar identified-set statement assessment

Date: 2026-12-07. Pinned parent: `54f6b44e6743363a51cfc32718034dbf99e537cc`. Accepted baseline: 898 named empty-axiom reports, 123 Python regression methods and 204 native build jobs. Predecessor: [Batch 12.24 finite rare-outlier acceptance](BATCH12_24_FINITE_RARE_OUTLIER.md). This is a standalone abstract mathematical assessment, not an estimation procedure, operational design or independent qualification.

## Source and disposition

The three November 24 reports were reopened: G84 (Systematic bias and the limits of repeated evidence), G85 (Independent calibration and systematic uncertainty), and G86 (Auxiliary systematic bias and partial identification). Their results are standard mathematical statistics or direct derivations; no originality is claimed. The [round crosswalk](../archive-index/G63_G149_CROSSWALK.csv) and [build plan](G63_G149_BUILD_PLAN.md) separate finite proof candidates G84/G86 from statistical supplement G85.

G84 and G86 concern population compatibility with explicitly stipulated bounds. G85 additionally discusses independent unbiased Gaussian auxiliary information, the variance of subtraction, a bounded-bias minimax linear estimator and confidence intervals. The present candidate scope includes only the population scalar algebra of G84 and G86, with the zero-auxiliary-offset algebraic boundary of G86; it does not accept the Gaussian distribution, variance, shrinkage, confidence or asymptotic statements in G84–G86. The original simulations and numerical benchmarks were not rerun. No private source text, original executable materials, private storage references or application claims are transferred.

## Proposed exact mathematical scope

Use signed integer coordinates (Lean Int) for a, d, theta, b, c and bounds B,C, with explicit hypotheses 0 <= B and 0 <= C where appropriate. This avoids truncation at zero and represents both signs of the original additive offsets. A common positive denominator may provide a fixed rational-grid interpretation, but this is not a theorem about the unrestricted rational or real line. All integer arithmetic dependencies, including order and subtraction, remain subject to the existing strict empty-axiom gate; no conventional-foundations executable track is authorized.

Write I(l,u,t) for l <= t and t <= u; allow l>u, in which case membership is impossible. Write Cap(B,x) for -B <= x and x <= B. Proposed statements quantify over all signed integer coordinates and all nonnegative caps, not just the finite regression grid.

### G84 — one exact additive equation

Define compatibility at exact population coordinate a by existence of b such that theta+b=a and Cap(B,b). The target equivalence is

    (exists b, theta+b=a and Cap(B,b)) <-> I(a-B,a+B,theta).

Necessity follows by rearrangement; sufficiency must construct b=a-theta and prove both cap inequalities. Endpoints are attained, the set is nonempty for B>=0, its diameter in integer coordinate units is 2B, and it is a singleton iff B=0. The width is an endpoint difference, not the number of grid points. The separate G76 minimax statement is not advanced here.

### G86 — two exact additive equations

Define compatibility at the exact pair (a,d) by existence of b,c satisfying theta+b=a, b+c=d, Cap(B,b), Cap(C,c). The target equivalence is

    (exists b c, theta+b=a and b+c=d and Cap(B,b) and Cap(C,c))
      <-> I(a-B,a+B,theta) and I(a-d-C,a-d+C,theta).

The bias-coordinate interval is [max(-B,d-C), min(B,d+C)]. The target-coordinate interval is [L,U] with L=max(a-B,a-d-C) and U=min(a+B,a-d+C). The converse constructs b=a-theta and c=d-b; both equalities and both caps must follow from membership, not be added as assumptions.

The following separate corollaries are proposed for review:

- Nonempty iff -(B+C)<=d<=B+C; empty iff d<-(B+C) or B+C<d. This follows by comparing the two component intervals and using the endpoint itself as a compatible witness.
- For a nonempty interval, both endpoints belong and U-L=min(2B,2C,B+C-abs(d)), where abs is signed integer absolute value. Derive the endpoint difference by taking the minimum of the four upper-minus-lower differences; the final equality uses the sign of d. Never treat a negative endpoint difference as a diameter of an empty set.
- For compatible coordinates, singleton iff B=0 or C=0 or abs(d)=B+C. Strict positive width gives distinct endpoint witnesses; exact touching and equal caps are included.
- For C=0, compatibility requires abs(d)<=B and gives theta=a-d. For B=0, compatibility requires abs(d)<=C and gives theta=a. In particular the zero-auxiliary-offset case recovers the algebraic inversion, not the G85 Gaussian claim.

### Generic M13.01 connection

The accepted StructuralFoundations.IdentifiedSet is the existential predicate on a specified map and scalar target. Its theorem m13_identifiedSetCharacterization distinguishes singleton, ambiguity and emptiness for arbitrary types. A model type for the present scalar problem can carry the cap premises explicitly, with map theta+b or (theta+b,b+c) and target theta. The desired correspondence is pointwise Iff between that predicate and the displayed scalar compatibility predicate. The map here is to exact population summaries, not automatically a full observed-data distribution. No general observation-law equivalence is inferred.

## Existing accepted mathematical evidence

The [898-name report](evidence/BATCH12_24_AXIOM_REPORT.txt) includes the following inspected statements:

- StructuralFoundations.m13_identifiedSetCharacterization: generic existential compatibility, constancy, ambiguity and emptiness. This supports the conceptual classification but does not calculate the new interval endpoints.
- AbstractExamples.m13_parityIdentifiedGrid and m13_endpointIdentifiedSet: constructive existence on the original restricted dice count grid. Neither proves arbitrary signed additive scalar bounds.
- NormalizedDieGridExample.normalizedGridValues and the reviewed M13.02–03 normalized examples: restricted positive-denominator rational grids, not a general signed-rational foundation.
- The accepted fixed signed covariance examples and m15_samplingVarianceCounts use Int in specific finite fixtures. Those are evidence that signed coordinates occur in the repository, not a general audit of Int order lemmas.
- SharedAbsoluteDistance.absoluteTriangle is an existing natural-coordinate gap statement. It is not a signed-interval theorem and must not silently be used as one.

## Fresh bounded arithmetic assessment

An isolated Python execution enumerated signed integer offset witnesses independently of the interval formulas. For G84 use a in [-8,8], B in [0,5]. For G86 use a,d in [-8,8], B,C in [0,5]. In each case enumerate all b (and c where applicable) in their cap ranges; retain exact compatibility and project to theta. Compare against the proposed interval membership over theta in [-15,15], the complete enumerated feasible sets, endpoint and diameter formulas, and explicit inverse witnesses. The membership grid need not contain the whole G86 proposed interval independently: equality to the complete projected set also checks the entire integer interval, including negative endpoints. No floating point arithmetic is used.

| Check family | Cases |
| --- | ---: |
| G84 parameter families, including exact interval and width | 102 |
| G84 membership comparisons | 3,162 |
| G86 parameter families, including exact bias/target sets and classification | 10,404 |
| G86 membership comparisons | 322,524 |
| G86 explicit inverse witnesses | 21,862 |
| G86 zero auxiliary cap boundary | 1,734 |
| G86 zero primary cap boundary | 1,734 |
| Total check-family case instances (overlap between families allowed) | 361,522 |

G86 classification: 3,808 empty, 1,955 singleton, 4,641 positive-width families; sum 10,404. All assertions passed. The isolated execution took approximately 0.163 seconds in this working container (not a benchmark or native Lean run). These bounded calculations are checks of the proposed mathematics, not a committed regression method or a proof of the universal statements.

## Next candidate and acceptance gates

1. Confirm a constructive signed-integer arithmetic route under the actual pinned Lean/Mathlib toolchain, including addition cancellation, order transport, signed subtraction, endpoint min/max and absolute value. Prefer direct arithmetic and explicit case splits. Inspect all named dependencies; any unapproved axiom must block acceptance. Do not silently replace negative endpoints by zero or weaken the intended theorem.
2. Prove the two compatibility equivalences with explicit witnesses. Establish the connection to the existing generic IdentifiedSet predicate for the declared population-summary maps.
3. Prove compatibility, endpoint attainment, empty/touching/positive-width cases and the nonempty width formula, including both zero-cap boundaries. If an obligation cannot be proved under the strict gate, record it separately as open rather than calling the batch universally complete.
4. Freeze the actual named theorem inventory after statement review, append a self-contained integer regression method, and preserve the 898-report prefix, existing proof statements and bodies, pinned dependencies, historical failures and frozen RC1.
5. Require native compilation, exact empty-axiom reports, full regression, archive verification, tested/merged source identity, main replay and permanent evidence reconciliation before acceptance.

**Disposition:** documentary statement and prerequisite review complete; no new kernel-checked declarations or executable files. The signed integer scope is a proposed representation decision. General real-valued results, Gaussian inference and G85 minimax claims, confidence-region projection, G76 minimax midpoint, independent mathematical review/reproduction, licensing and release authorization remain separate. The original 898-report baseline is unchanged.
