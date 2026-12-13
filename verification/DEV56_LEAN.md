# DEV56 conditional partition certificates

The [Lean candidate](diagnostics/Dev56Partition.lean.in) proves sufficient conditions for the integral and posterior bounds of a finite partition. It imports the existing FFBBP finite arithmetic and uses its `RatioLE` comparison. It remains separate from the frozen library. Its [expected report](evidence/DEV56_PARTITION_EXPECTED.txt) covers all 14 named theorems and 10 definitions in the candidate. The accepted inventory and prior experimental results are unchanged.

## Conditions and conclusions

Let the probability mass of cell $i$ be $p_i/M$, with $\sum_i p_i=M$ and $l_i\le p_i\le u_i$. For a coefficient vector $c$, a minimizing witness $q$ has the same total and obeys the box. At some pivot $r$ it takes the upper mass endpoint where $c_i<r$ and the lower endpoint where $c_i>r$. Tied cells may share the residual in any feasible way. Then

$$
\sum_i (p_i-q_i)c_i=\sum_i (p_i-q_i)(c_i-r)\ge 0.
$$

The reverse endpoint rule gives a maximizing witness. The Lean proof clears denominators and moves negative terms across the comparison. Theorems `minimumCost` and `maximumCost` justify the two witnesses against every feasible allocation. Theorem `integralBounds` combines these inequalities with bounds on cell integrals.

For a nonnegative likelihood, take $a_i,b_i$ as its lower and upper bounds in units of $1/F$. Let $e_i$ be the cell's evidence contribution in units of $1/(MF)$. Translate a signed observable and both thresholds by the same constant so they are nonnegative. Use a common observable denominator $D>0$. Write $g_i,h_i$ for the scaled observable endpoints and $n_i$ for the cell's likelihood-weighted observable moment in units of $1/(MFD)$. The required local inequalities are

$$
p_i a_i\le e_i\le p_i b_i,\qquad
e_i g_i\le n_i\le e_i h_i.
$$

No within-cell independence is assumed. For a proposed scaled lower threshold $t$, the certificate gives $c_i,k$ with $c_i-k\le a_i(g_i-t)$ and $c_i-k\le b_i(g_i-t)$. A minimizing witness must give $\sum_i q_i c_i\ge Mk$. Theorem `cell` transports the worse endpoint inequality to each actual $e_i$. Theorem `lowerMoment` yields $t\sum_i e_i\le\sum_i n_i$. The upper threshold uses $h_i$, both reversed inequalities, a maximizing witness and its own shift. With a strictly positive certified evidence floor, `posteriorBounds` returns the evidence bracket and both bounds on $\sum_i n_i/(D\sum_i e_i)$. Subtract the common observable translation to read the original interval.

The Lean result applies to integer data on these scales, including rational inputs after clearing denominators. It is conditional on the supplied local inequalities. It does not prove arbitrary real-valued integration, cell coverage, input provenance, the equivalence of Python execution to Lean, or continuous-to-atomic total variation control.

## Executable comparison

The [rational checker](diagnostics/dev56_certificate.py) searches coefficient pivots and divides residual mass proportionally across tied capacities. It verifies feasibility, saturation, both evidence extrema and both returned posterior signs. This uses a separate implementation from the sorted residual allocator and bisection in [DEV55](diagnostics/dev55_partition_bounds.py). The [B017 diagnostic](diagnostics/dev56_bounds.py) applies the checker to each of its 24 results. These are rational witness checks. No native proof of a B017 continuous likelihood model is claimed.

Theorem `twoCell` instantiates the certificates for all admissible mass and evidence contributions on the quarter grid, with both masses in $[1/4,3/4]$, likelihood intervals $[1,2]$ and $[2,3]$, and observable values 0 and 1. The evidence lies in $[5/4,11/4]$ and the posterior in $[1/4,9/10]$. The lower posterior endpoint is attained at masses $(3/4,1/4)$ with likelihoods $(2,2)$. The upper endpoint is attained at $(1/4,3/4)$ with likelihoods $(1,3)$. The Python comparison checks the nearest enclosing dyadic endpoints at 1, 2, 7, 48 and 128 bisections. It also checks both objective directions on 5,922 feasible grid cases and requires refusal in both directions on 4,203 infeasible cases.

## Reproduction

From the repository root, run the inventory and arithmetic checks with Python 3.11 or later.

```bash
python3 -I -B verification/diagnostics/check_dev56_partition.py
```

To check the theorem bodies, use the pinned Lean 4.35.0 environment and dependencies.

```bash
lake build FFBBP
python3 -I -B verification/diagnostics/check_dev56_partition.py --lean
```

The second command stages the candidate in a temporary directory below `.lake`, treats warnings as errors and compares the entire emitted axiom report byte for byte. The expected report alone is no evidence of a native run. The local development preflight used Lean 4.34.0 and passed all 24 checks. The pinned build record is produced separately by the Lean bootstrap job.
