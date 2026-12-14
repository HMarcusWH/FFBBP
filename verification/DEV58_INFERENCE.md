# DEV58 optional partition inference API

`ffbbp.dev58_certified_inference.certify_partition_inference(payload)` connects
normalized partition bounds to the existing finite-cell error-budget runtime.
It is an **optional, conditional interface**. It does not replace a historical
solver, quadrature rule, journal owner or default inference profile.

## Input and output contract

The caller supplies 1–128 distinct cell labels, intervals for their prior
masses, nonnegative likelihood intervals, approximate unnormalized cell
weights, optional finite transition/likelihood/pruning steps and named events
that are unions of cells. Prior-mass intervals must admit a normalized vector.
`target.model`, `target.observation` and `target.partition` are explicit
identifiers. The complete input and implementation receive SHA-256 bindings.

Each mass interval must enclose the true prior mass of its cell. Each likelihood
interval must hold throughout that cell. The cells must form the intended
exhaustive partition. These are supplied premises: hashing an input does not
prove them. Later target transition kernels must describe the target **cell
probabilities**, not merely node-to-node movement.

For example, after installing the runtime or putting `runtime/source` on the
Python import path:

```python
from ffbbp.dev58_certified_inference import certify_partition_inference

report = certify_partition_inference({
    "schema": "FFBBP_DEV58_PARTITION_INFERENCE_V1",
    "target": {
        "model": "synthetic-two-cells",
        "observation": "epoch-1",
        "partition": "left-right",
    },
    "cells": [
        {"label": "left", "prior_mass": ["1/4", "3/4"], "likelihood": [1, 2]},
        {"label": "right", "prior_mass": ["1/4", "3/4"], "likelihood": [2, 3]},
    ],
    "approximate_weights": [1, 2],
    "steps": [],
    "events": [{"name": "right", "members": ["right"]}],
})
```

`initial_partition_events` contains direct evidence and posterior-event
intervals. These retain normalized cell-mass constraints and are checked by a
separate supporting-pivot calculation. Likelihood and observable dependence
within a cell is permitted; no within-cell independence is assumed.

`finite_cell_budget` tracks the supplied approximate cell law and its conditional
total-variation upper bound after any requested steps. The direct initial
partition interval and the finite budget are different calculations: the
finite initialization relaxes some coupling constraints and can be wider.
`continuous_to_atomic_tv_certified` remains false. A cell-event probability
bound does not identify a continuous law with a finite collection of point
masses.

## Explicit finite-rectangle rounding

The first B017 integration run exposed denominator growth in the finite
component-TV sum: a valid 16-cell case produced a 5,275-bit result, and a
64-cell case produced a 21,621-bit result. The existing finite runtime correctly
refused those results under its 4,096-bit limit.

The new interface therefore constructs an explicitly conservative bridge. For
raw unnormalized cell intervals `[L_i, U_i]`, it sets `S = sum(U_i) > 0`, divides
every endpoint by that **same** `S`, then rounds lower endpoints down and upper
endpoints up on the grid `k / 65536`. Common scaling preserves the normalized
law; outward rounding enlarges the permitted family. The finite calculation
retains its 4,096-bit guard.

The report's `finite_rectangle_bridge` records the scale, 16-bit grid,
rounding direction and resulting intervals. The direct partition-event
calculation remains unchanged. If rounding destroys the strictly positive
common evidence floor, the bridge refuses. The grid spacing is not a claimed
posterior-error tolerance: normalization can amplify uncertainty.

## Actual B017 integration campaign

[dev58_b017.py](diagnostics/dev58_b017.py) exercises the API on the four admitted
DEV56 combinations: C06 and C08, each at fixed field 0 and 1. Each calculation
conditions on exactly one newborn, no survivors, the epoch-one observation and
the event `Y >= 1/2`.

The campaign actually executed **12 API calls**, at **4, 16 and 64 cells** for
each combination, and **336 integrated midpoint-likelihood evaluations** using
the existing runtime's route A. The approximate cell weights are the midpoint
of each certified prior-mass interval multiplied by the exact dyadic value of
the binary64 likelihood evaluated at the cell's geometric midpoint. These
weights define the explicit approximation `Q`; they are not an assertion that
the unknown continuous posterior equals that approximation.

Every direct evidence/posterior interval matched, exactly:

1. The original DEV55 partition calculator.
2. The independent DEV56 pivot and sign checker.
3. The corresponding interval in the frozen DEV56 receipt.

Every native midpoint likelihood also lay within its source cell envelope.
The adapter independently reconstructs the common scale, directed rounding,
finite-input digest, positive rounded floor, approximate normalization and
event projection. It binds the admitted model/profile/observation digests,
source premise files, actually imported project modules, full runtime source
manifest and numerical environment.

The 64-cell interval endpoints below are rounded outwards, and TV upper bounds
are rounded upwards, for decimal display. Approximate event probabilities are
ordinary decimal displays. The complete exact rational endpoints and payloads
are in [DEV58_B017.json](evidence/DEV58_B017.json).

| Case | Fixed field | Direct conditional event interval | Midpoint approximate event probability | Finite-cell TV upper bound |
| --- | ---: | --- | ---: | ---: |
| C06 | 0 | [0.5807642009, 0.6024764697] | 0.5916669292 | 0.0230623060 |
| C06 | 1 | [0.6039624599, 0.6233113630] | 0.6136805226 | 0.0207423800 |
| C08 | 0 | [0.5539116961, 0.6286520684] | 0.5918144060 | 0.0823096859 |
| C08 | 1 | [0.5807413217, 0.6463128080] | 0.6140430053 | 0.0727389124 |

These are integrations of existing conditional source bounds into the optional
runtime. They are not new independent evidence that the upstream envelopes
describe a physical process. The B017 campaign executes **zero subsequent
transition steps**. It does not certify the full B017 posterior, survival
histories or a two-epoch continuous inference process.

The API limit is **128 cells**. The prior DEV56 **256-cell** result remains a
separate historical reference and is **not** a new API measurement. The generic
runtime tests independently exercise 64- and 128-cell finite budgets; the B017
source adapter deliberately measures only the admitted 4/16/64-cell grids.

## Verification commands

```bash
python -I -B runtime/tests/test_dev58_certified_inference.py -v
python -I -B verification/diagnostics/test_dev58_b017.py -v
python -I -B verification/diagnostics/dev58_b017.py --check
```

`--check` performs all 12 API calls again and compares the numerical results and
source bindings with the saved receipt. Environment descriptions may differ;
the recorded numerical values must agree. The 14 runtime tests include exact
finite-microstate oracles, dependence within cells, wrong endpoints, distinct
positive-floor requirements, conservative directed rounding and 64/128-cell
budget containment. The seven adapter tests reject false endpoints, changed
events, inward rounding, normalization corruption and unsupported scope.

Upstream enclosure authentication, continuous-to-atomic TV certification,
scientific qualification, default-profile admission and release authorization
remain ungranted.
