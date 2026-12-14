# DEV59 adaptive enclosures and multi-epoch conditional inference

DEV59 adds two opt-in interfaces in
[`dev59_certified_inference.py`](../runtime/source/ffbbp/dev59_certified_inference.py):
`adaptive_polynomial_inference(payload)` and `finite_history_inference(payload)`.
They retain exact rational arithmetic, explicit positive normalizers and
bounded resource use. Historical runtime source, Q2 defaults, source owners,
receipts and accepted mathematical edition are unchanged.

The saved, fully reproducible numerical campaign is
[`DEV59_NUMERICAL.json`](evidence/DEV59_NUMERICAL.json). Its checker has a mode
that reads and verifies the receipts without importing either inference
producer. These are source-scoped synthetic measurements and mathematical
arithmetic checks; they do not supply independent external acceptance.

## Adaptive certified integration

### Supported model

The caller supplies a finite interval `[a,b]`, a prior density polynomial,
a nonnegative likelihood polynomial and one or more observable polynomials.
All coefficients are explicit rational numbers in ascending power order.
The prior need not arrive normalized: its exact positive integral is recorded.
At most 17 coefficients per polynomial and 16 observables are accepted.

This reference specialization computes its own enclosures. On each cell it
converts every polynomial to the Bernstein basis under
`x = cell_left + cell_width * t`. For `0 <= t <= 1`, the basis terms are
nonnegative and sum to one, so the smallest and largest coefficients bound the
polynomial throughout the cell. Exact antiderivatives provide each normalized
prior cell mass. Density and likelihood nonnegativity must be established on
every active cell. A negative Bernstein lower bound can mean that the bound is
too loose; refinement may resolve it. Exhausting the resource budget leaves an
explicit unresolved result.

For a bounded observable `g`, the posterior endpoint checker uses signed
products of the likelihood and observable ranges. For example, a proposed
lower endpoint `r` is valid when the sum of cell masses times the lower bound
of `likelihood * (g-r)` is nonnegative. Likelihood and observable dependence
inside a cell is permitted. No within-cell independence is assumed.

The model has compact support exactly on its supplied domain. The certificate
does not estimate unmodelled tail mass, validate a physical data source or
replace a continuous law by point masses. General non-polynomial models need
separately justified enclosure providers; that interface is not silently
inferred from this polynomial reference.

### Refinement, precision and accounting

The `uncertainty` strategy splits the eligible cell with the largest declared
mass-weighted enclosure uncertainty score, with a deterministic spatial tie
break. It is a heuristic choice of where to compute; every returned interval
still has to satisfy the same certificate. The `uniform` strategy splits the
shallowest eligible cell with the same tie break. It provides a baseline for
the separately frozen DEV59 benchmark.

A split replaces one interval by its two midpoint children. Complete cell
enclosures are cached under exact interval endpoints inside one immutable
input invocation. No cache survives a changed model, observation or request.
A complete evaluation includes density, likelihood and every declared
observable; splitting costs two physical evaluations. Cache hits, logical
requests, physical evaluations, polynomial range evaluations, refinement
count and bound recomputations are reported separately.

For `n` final cells, the executed tree has `n-1` splits and `2n-1` distinct
physical cell evaluations. The implemented loop reads each active partition
once, giving `n(n+1)/2` logical cell requests. These identities are checked from
the complete refinement trace, not estimated from wall time.

Before each rounded certificate, every likelihood endpoint is divided by the
same positive scale: the largest current likelihood upper endpoint. This
preserves the normalized posterior. Lower endpoints are rounded down and
upper endpoints up on the grid `k/2^bits`. Precision starts at the caller's
declared value and doubles, up to its declared maximum, when rounding destroys
a positive floor or contributes too much additional interval width. The
unrounded cell certificate is retained beside the rounded result. This permits
very small positive evidence without changing the existing rational bit cap.

The report separates:

| Quantity | Meaning |
| --- | --- |
| `enclosure_width_before_rounding` | Width from the exact cell ranges, including the bisection endpoint allowance |
| `directed_rounding_width_increase` | Extra width caused by the outward likelihood grid |
| `bisection_endpoint_allowance` | Maximum unresolved distance of either endpoint within its root bracket |
| `tolerance_met` | Whether the final full interval width meets the requested tolerance |

The bisection allowance is already included in the certified interval. It is
not added twice or described as a stochastic confidence interval. There is no
unreported approximation error substituted for a rigorous enclosure.

### Resource and refusal contract

| Limit | Supported range |
| --- | --- |
| Active cells | 1–128 |
| Complete cell evaluations | 1–4,096 |
| Dyadic subdivision depth | 0–32 |
| Initial and maximum outward precision | 4–128 bits, initial no larger than maximum |
| Endpoint bisection steps | 1–64 |
| Input rational numerator/denominator | At most 512 bits |
| Calculated rational numerator/denominator | At most 4,096 bits |
| Canonical input JSON | At most 2 MiB |

Floats, booleans used as rational quantities, nonfinite data, decimal exponent
expansion, duplicate identities and undeclared authority fields are refused.
Python's integer-to-string safety guard remains enabled.

The terminal statuses have distinct meanings:

| Status | Result |
| --- | --- |
| `CERTIFIED_TOLERANCE_MET` | Every posterior interval is certified and meets the requested width |
| `CERTIFIED_BUDGET_EXHAUSTED` | The intervals remain valid; at least one requested width was not achieved before a declared resource limit |
| `UNRESOLVED_NONNEGATIVITY` | The available Bernstein ranges do not establish the model's nonnegative density/likelihood premise |
| `UNRESOLVED_EVIDENCE` | The available enclosures do not establish a positive common likelihood normalizer |
| `UNRESOLVED_ROUNDING` | The maximum allowed outward precision still loses the positive normalizer |

An invalid schema, dimension or arithmetic quantity raises
`CertificationRefusal`. A missing evidence floor does not assert that the
actual target has zero evidence.

### Example

```python
from ffbbp.dev59_certified_inference import adaptive_polynomial_inference

report = adaptive_polynomial_inference({
    "schema": "FFBBP_DEV59_ADAPTIVE_POLYNOMIAL_V1",
    "target": {"model": "uniform-affine", "observation": "synthetic"},
    "domain": [0, 1],
    "density": [1],
    "likelihood": [1, 2],
    "observables": [{"name": "x", "coefficients": [0, 1]}],
    "budget": {
        "max_cells": 32, "max_evaluations": 63, "max_depth": 12,
        "initial_precision_bits": 8, "max_precision_bits": 64,
        "bisection_steps": 32, "tolerance": "1/20",
    },
    "strategy": "uncertainty",
})
```

For this explicit model the independent reference integrates the polynomial
products and obtains `E[X|observation] = 7/12`. The producer does not use this
exact posterior shortcut to decide where to refine or to manufacture a narrow
certificate.

## Finite histories with changing state sets

`finite_history_inference` starts with a rectangle of unnormalized target
weights and an explicit approximate law. Each state has a distinct label and a
finite cardinality annotation. An epoch may contain a complete rectangular
target/approximate transition, a likelihood update or an explicitly missing
observation, approximate-only pruning and named events over the resulting
states. State-set changes are represented by rectangular stochastic matrices,
so two states may become three and later become two again.

The target transition coefficient is the maximum total variation distance
between actual target kernel rows. The target/approximate kernel discrepancy
is weighted by the actual approximate source law. The likelihood step calls
the unchanged DEV54 implementation of the perturbed normalization bound;
its positive target floor, approximate evidence and signed likelihood
surpluses appear in every operation receipt. Missing observations preserve
both laws. Pruning changes `Q` while leaving the target unchanged.

After every operation the TV upper bound is rounded **up** to a declared
16–256 bit dyadic grid. The exact pre-rounding bound and the rounding increase
are retained. Approximate laws remain exact rational quantities. If their
denominators grow beyond the 4,096-bit cap, the request refuses; no silent
rounding or process-wide arithmetic-limit relaxation occurs.

Every epoch reports the current marginal law, its TV upper bound and clipped
event intervals. Empty and full events remain exactly zero and one. The
contract covers at most 128 states and 128 epochs per request. It does not
assert joint-path TV, infinite-horizon behavior or unbounded cardinality.

## Actual numerical campaign

The receipt contains six explicit polynomial families under both `uniform`
and `uncertainty` refinement: affine, signed, correlated, an interior zero,
concentrated and extremely small positive evidence. **All 12 runs produce
valid intervals. Seven achieve the declared tolerance; five preserve valid
intervals with an explicit exhausted-budget status.** These counts do not
claim that the adaptive strategy always improves on uniform refinement; that
comparison belongs to the frozen matched-budget benchmark.

The finite birth/death example executes three epochs with state-set sizes
`2 -> 3 -> 2 -> 2`. It includes uncertain likelihoods, an omitted observation,
approximate-only pruning and a likelihood evidence scale near `2^-80`.
An independent exact reference enumerates **128 target histories**, checks
**896 intermediate target/approximate marginal comparisons** and verifies
**768 event projections**. These are finite reference cases, not a population
success estimate.

### A continuous model with justified cell transitions

A separate three-epoch example starts from a continuous polynomial density on
`[0,1]`. Given the current source cell, the next state is drawn from an explicit
normalized nonnegative polynomial reset density. Integrating each reset
density over the destination cells produces the actual cell transition row.
The diagnostic checks **18 such transition entries**, **six pointwise
likelihood envelopes** and **seven intermediate continuous cell marginals**.
The partitions cover the complete compact model domain, so there is no omitted
tail within that model.

The reference propagates the continuous density by polynomial mixture and
multiplication, and integrates it separately from the finite certificate.
The resulting final actual **cell** TV is about `0.01264`, below the certified
upper bound of about `0.08609`. The full exact rational values are in the
receipt. This verifies the cell-kernel interpretation for this particular
constructed model; it does not authenticate arbitrary caller-supplied cell
kernels or equate a continuous measure with an atomic approximation.

## Independent checks and replay

The checker reconstructs polynomial ranges through affine Horner operations
and a triangular Bernstein-basis solve, independently of the producer's
closed-form conversion. It validates complete partitions, exact mass
integrals, positive evidence floors, outward grid endpoints, endpoint signs,
resource accounting and explicit tolerance status. It separately integrates
the full polynomial products to obtain an exact reference posterior.

For finite histories, the checker uses rectangle **vertex** enumeration to
cross-check the producer's initial **event** enumeration, replays the operation
formulas and verifies every event projection. The continuous reset reference
derives its transition rows from the declared density functions. Negative
controls reject altered endpoints, cell masses, transition semantics, lost
partition coverage, accounting and authority claims. Event members must be
distinct current state labels in both the producer and the independent checker;
repeating one label cannot turn a proper subset into an exact full event.

```bash
python -I -B runtime/tests/test_dev59_certified_inference.py -v
python -I -B verification/diagnostics/dev59_numerical.py --check
python -I -B verification/diagnostics/dev59_numerical.py --verify-only
```

`--check` executes the campaign again and requires the complete saved receipt
to match. `--verify-only` checks the saved source-bound case census without
importing or rerunning the inference producer. `--write` is the explicit
receipt-renewal command after an intentional source change.

The implementation/theorem relationship and remaining formalization boundary
are documented in [DEV59_IMPLEMENTATION.md](DEV59_IMPLEMENTATION.md) and the
DEV59 mathematical correspondence record. Differential and oracle tests are
not presented as a proof of the Python interpreter, the complete numerical
implementation or a physical inference system.
