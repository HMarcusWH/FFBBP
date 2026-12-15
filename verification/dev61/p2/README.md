# DEV61 P2 research reference

From the repository root, run the replay with the Python environment in
`runtime/requirements-replay.txt`. A temporary source tree is the default.
Use a fresh destination outside the checkout to keep the tested tree for later imports.

```bash
python -I -B verification/dev61/p2/replay.py --out /tmp/ffbbp-p2-dev61
```

For source only, run `python -I -B verification/dev61/p2/edition.py DESTINATION`.
In a dedicated Python process, put that directory first on the import path.

```python
import sys
sys.path.insert(0, "/tmp/ffbbp-p2-dev61")
from ffbbp_r4.reference_a import solve_a
from ffbbp_r4.reference_b import solve_b
from ffbbp.p2_r4_finite_h_gateway import solve_reference
```

The builder verifies the hashes of all 20 files in the DEV60 recovery inventory.
It replaces the two R4 display calculations and leaves the original tree untouched.
The synthetic gateway compares independently computed rational posteriors, evidence
polynomials and clutter rates. Its output schema and scope stay unchanged.
Both solvers share the final conversion to binary64. The P2 replay checks
the 401 original selectors by digest and runs 29 additional controls.

## Numerical argument

Let the rational polynomial be $Q>0$ and the rational Poisson void rate be
$V\ge0$. The exact evidence is $Q\exp(-V)$. Either factor alone may fall
outside the binary64 range even when the product is representable.

Directed division gives lower and upper decimal endpoints for $Q$ and $V$.
The decimal library rounds the logarithm and exponential to nearest even.
Expanding each result by one adjacent decimal step therefore encloses the
true value. Since the logarithm increases, subtracting the upper rate from
the lower log with downward rounding gives a lower bound on $L=\log(Q)-V$.
The reverse operations give the upper bound. Monotonicity carries the
interval through the exponential. When $V=0$, direct conversion of the exact
fraction preserves midpoint ties. When the upper log is below $-800$, the
probability is below $2^{-1075}$ and rounds to zero.

A display is accepted when the enclosing endpoints give the same binary64
value. Precision doubles from 48 to 1,536 decimal digits as needed. A log
outside the binary64 range and an unresolved rounding boundary trigger
distinct typed errors. A displayed probability of zero can represent
underflow. Only the exact zero polynomial triggers `ZERO_EVIDENCE_REFUSE`.

The controls include rational series bounds on $\log(10)$, integral bounds
near one, alternating series bounds when $\log(1+t)$ nearly cancels $t$,
and an 800-digit comparison with a different factorization. They also check
physical paths, an unequal likelihood across fields, a two-epoch product,
and the originating gateway's complete joint-history mass.
