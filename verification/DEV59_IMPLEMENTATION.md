# DEV59 implementation-to-mathematics contract

This record identifies the semantics actually executed by
[`dev59_certified_inference.py`](../runtime/source/ffbbp/dev59_certified_inference.py)
and checked by
[`dev59_numerical.py`](diagnostics/dev59_numerical.py).
The Lean statement crosswalk is maintained separately with the mathematical
edition. A matched formula, test or source hash is not a formal proof that all
Python executions implement that Lean statement.

## Semantic crosswalk

| Mathematical object or step | Executable representation | Premises checked or retained |
| --- | --- | --- |
| Finite probability law | Exact `Fraction` vector with nonnegative entries and total one | Explicit normalization of unnormalized weights; positive total |
| Initial family of target laws | Nonnegative weight rectangle, normalized for each permitted member | Positive common lower total; complete finite alphabet |
| Initial worst-case TV | DEV54 event enumeration for up to 12 states; conservative component bound above that size | Independent checker enumerates rectangle vertices for the small case; large-case result is explicitly an upper bound |
| Stochastic transition | Complete rational source-by-destination matrix | Each row has the declared dimension, is nonnegative and sums exactly to one |
| Dobrushin coefficient | Maximum exact TV over all target row pairs | Computed from the supplied target kernel, including rectangular matrices |
| Kernel perturbation | Sum of current approximate probabilities times row TV errors | The actual current approximate law is used, not a uniform row maximum masquerading as a weighted quantity |
| Perturbed likelihood update | Unchanged `dev54_finite_bounds.likelihood_bound` | Target likelihood intervals, actual approximate likelihood, explicit positive target and approximate evidence |
| Pruning | Unchanged DEV54 Q-only pruning calculation | At least one retained positive approximate weight; target unchanged |
| Missing observation | Identity operation | Exact schema requires only `kind: missing`; no hidden likelihood factor |
| TV propagation | Exact formula followed by upward dyadic rounding | Recorded exact bound and nonnegative rounding increase; next operation uses the rounded upper bound |
| Event projection | Approximate event probability plus/minus propagated TV, clipped to `[0,1]` | Current labels only; empty and full events exact |
| Changing finite cardinality | A declared cardinality annotation on each destination state, with a complete rectangular transition | This describes a finite represented model; no infinite-cardinality or continuous-to-atomic claim |
| Polynomial cell mass | Exact integral of prior density over each cell divided by its full-domain integral | Complete dyadic partition and proved cellwise nonnegative density |
| Polynomial cell range | Minimum/maximum rational Bernstein coefficients | Coefficient identity under affine domain transformation; nonnegative basis partition of unity |
| Conditional expectation endpoint | Signed-product root bracket using exact cell masses and likelihood/observable envelopes | Positive common likelihood floor; within-cell dependence allowed |
| Outward likelihood bridge | Common positive scaling, lower floor and upper ceiling to a dyadic grid | Normalized posterior is invariant under common scaling; grid only enlarges the permitted ranges |

The DEV59 finite-history adapter uses the same likelihood and pruning producer
as DEV54. The rectangular transition extension changes the source and
destination dimensions, without changing the contraction argument. The
independent checker recomputes these formulas from the payload rather than
calling those producers.

## Representation and refusal boundaries

Public requests are finite JSON with rational integers or strings. Booleans
and binary floating-point numbers are rejected by this new interface. Thus a
decimal string such as `"0.1"` denotes exactly `1/10`; it is never silently
replaced by the binary64 value nearest one tenth. Schemas enumerate every
permitted field and do not accept caller-supplied acceptance or qualification
flags.

Input numerators and denominators have at most 512 bits. Calculated quantities
have at most 4,096 bits. Existing finite routines preserve their own arithmetic
guards, and the adapter checks all recorded results before serializing them.
Exact approximate-law denominators may eventually exceed the supported cap;
this produces `CertificationRefusal`. The TV dyadic grid controls the bound's
denominator but does not silently alter the approximate posterior.

Input and implementation SHA-256 values bind a receipt to exact bytes. They
are content identifiers, not signatures, proof of data provenance or an
independent administrative decision. The standalone checker compares both
producer hashes against the current files and verifies the complete frozen
case census.

## Composition scope

The finite history starts from a family of actual normalized target laws.
Each target transition changes that law with the supplied target kernel;
each observation changes it with a likelihood inside the supplied intervals;
pruning leaves it intact. The approximate law has a separate explicitly
computed path. At each step, the propagated inequality concerns the current
marginal over the current finite alphabet. Its induction structure does not
turn these marginal inequalities into a joint-path or infinite-horizon result.

The continuous reset example supplies a concrete semantic bridge: its target
cell kernel is derived by integrating a normalized polynomial reset density,
and its pointwise likelihood envelope is derived from polynomial coefficients.
An exact continuous-density calculation independently checks all intermediate
cell marginals. That construction does not generalize to arbitrary node
transition matrices without additional premises.

## What this correspondence establishes

The implementation provides explicit rational witnesses, recorded rounding
directions, independently recomputed arithmetic and exact finite/polynomial
references. The formal theorem work and its exact native compilation receipts
belong to the DEV59 mathematics/edition record. The current crosswalk does not
claim formal verification of Python parsing, `Fraction`, Bernstein conversion,
cache logic, adaptation, the interpreter or upstream physical models.

The new APIs remain opt-in. Scientific qualification, independent acceptance,
default-profile adoption and release authority remain separate programme gates.
