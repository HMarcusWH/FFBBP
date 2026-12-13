# Error bounds for the eleven frozen U07-A targets

**The old positive-axis statistic fails on 12 of 13 axes.** In the shared count and nonlinear reading example, the old 72-node sum gave 0.62611521. Integrating on each side of zero gives 0.69178155 to eight decimal places. The difference is approximately 6.57 percentage points. The mean, every covariance entry and the log evidence meet the original absolute target of 0.00002 in all eleven cases.

## Reading a probability

Use `result["numerical_summary"]["positive_axes"][i]` from `U07_JOINT_REFERENCE_RESULT_V2`. The corresponding default certificate has the same row under `positive_axes`. Each supported event carries a `probability_interval`, a decimal `midpoint` and an absolute `midpoint_error_upper`. These decimal strings preserve the outward bounds. An unsupported model returns `{"axis": i, "use": "UNAVAILABLE"}` with no numeric fallback. An arithmetic failure during an admitted integration raises a numerical refusal.

~~~python
from decimal import Decimal
from ffbbp.u07_joint_reference import solve
from scripts.u07_campaign import cases

_, model, policy = cases()[6]
result = solve(model, policy)
event = result["numerical_summary"]["positive_axes"][0]
if event["use"] == "SPLIT_INTERVAL_ONLY":
    lower, upper = map(Decimal, event["probability_interval"])
    print(lower, upper)
~~~

`solve` and `quadrature` omit the legacy node sum by default. Pass `diagnostics=True` to examine it under `diagnostics.legacy_positive_node_sum` in the numerical summary. The frozen campaign requests that diagnostic for comparison. Only that explicit path adds `diagnostics.legacy_gate`, `diagnostics.legacy_estimate` and `diagnostics.legacy_error_interval` to each certificate row. A V1 receipt must be replayed with its original verifier. V2 checks reject stale result identifiers and altered probability intervals.

The Hermite node and factor counts describe the smooth estimates only. The `positive_axis_work` field separately reports 256 scalar panels or 262,144 tensor pairs for registered inputs. Those are logical costs, including on a cache hit. Unsupported laws skip both integrations. A split-event bound does not certify the other numerical fields. Use `certify` or `certify_pair` for the additional smooth-moment checks.

## Replay

Reproduce the [current comparison](../records/dev53/bounds.json) from the runtime directory. The [previous comparison](../records/bounds.json) retains the old source digests. All eleven numerical payloads are identical across these versions.

~~~sh
export PYTHONPATH="$PWD/source"
export OPENBLAS_NUM_THREADS=1
python3 -B source/scripts/advance_bounds.py
python3 -B -m unittest discover -s tests -p test_bounds.py -v
~~~

The script recomputes all cases and checks the shipped record byte-for-byte after canonical JSON serialization. On a different stack, use the --write option with an unused path to produce a separate record. Each comparison is tied to the functional target, the original result, the calculation source bytes and the observed orders. The script runs both solvers anew. For direct Python calls, certify bounds the values presented to it. It cannot authenticate their provenance. The durable journal recomputes the original solve before comparing records.

## What is bounded

The real constants are the exact rational values of the specified finite binary inputs, including the coefficients and exposures. This choice avoids silently changing an input such as 0.1. The declared probability formulas are interpreted over the real numbers. For the marked likelihood the supplied allocation weights are used as supplied, including their binary representation. Their common constant cancels from posterior expectations.

Let $F=\phi L$ be the normalized Gaussian prior density times all active likelihood factors. Compute the integrals of $F$, $x_iF$, $x_ix_jF$ and $1_{x_i>0}F$. Let $Z$ be the first integral. All enclosures include the arithmetic interval, the finite integration remainder and an analytic tail. A positive lower bound of at least $10^{-12}$ is required for $Z$. Divide moment numerators by the same $Z$ and use $C_{ij}=E[X_iX_j]-E[X_i]E[X_j]$. The code requires nonnegative variance bounds and, for the pair, a nonnegative lower determinant bound.

For an estimate $v$ and a true value in $[l,u]$, the greatest distance from $v$ to an endpoint bounds the absolute error. This includes any finite-order and floating-point effects that influenced that particular estimate. For log evidence, enclose $A=\exp(\widehat{\log Z})$ and use $|\log A-\log Z|\le |A-Z|/\min(A,Z)$ with an outward upper bound and positive floor. No error cancellation or independence assumption is needed.

This is an a posteriori bound on specific observed outputs. It provides neither a global Gaussian quadrature rate nor a total variation bound on the posterior. There is no continuum mesh claim. The earlier three-scan estimator has a different observation law. The archived B15 calculation failed. Its B16 successor and the restored precision check are documented in [the three-scan replay](precision.md).

## Integer arithmetic

All scalar enclosures use signed integer endpoints divided by $10^{48}$. Each division rounds a lower endpoint down by floor division and an upper endpoint up via negated floor division. Each product considers all four endpoints. Polynomial convolutions accumulate exact products before rescaling. Square roots use integer floor roots with an outward upper unit. An inverse requires a strictly positive lower endpoint.

Machin's identity $\pi=16\arctan(1/5)-4\arctan(1/239)$ uses 40 alternating terms with a one-unit remainder for each series. For $\exp(x)$ the argument is divided by 256 and the reduced magnitude must be at most $1/2$. Horner evaluation through degree 42 includes a unit for the remainder since $2(1/2)^{43}/43!<10^{-48}$. Eight interval squarings restore the scale. In the pair, exponents below $-80$ may instead use $[0,2\cdot10^{-35}]$. For arbitrary real arctangents, four half-angle transformations give a reduced argument at most $1/8$ in magnitude. Thirty alternating terms leave at most $(1/8)^{61}/61<10^{-48}$ before restoring the factor of 16.

## Nine scalar laws

The overlay admits only the checked source and calibration templates. The Gaussian prior is $N(0.1,0.45)$, or $N(0,0.5)$ for the sign example, using variance as the second parameter. For the negative binomial define $\mu=1.3\exp(x)$, $p=2/(2+\mu)$ and $q=\mu/(2+\mu)$. Its mass is $(n+1)p^2q^n$. The right tail starting at 3 is $q^3(1+3p)$. Missingness contributes $1-r_+ +(r_+-r_0)p^2$. The selection case cancels the common $p^2q$ before division. The sensor factor uses the normalized Student density with five degrees of freedom and scale $s$,

$$
\frac{8}{3\pi\sqrt{5}s}
\left(1+\frac{(y-g(x))^2}{5s^2}\right)^{-3}.
$$

The interval observation integrates this density between fixed bounds. At each panel center its CDF difference uses the antiderivative
$[\arctan u+u/(1+u^2)+2u/(3(1+u^2)^2)]/\pi$ with $u=(y-g)/(\sqrt{5}s)$. Higher coefficients follow by integrating $g'(x)(f_{\rm low}-f_{\rm high})$ and multiplying the resulting series by the reporting probability. Unavailable and withdrawn factors are neutral.

Use 256 panels of width $1/16$ in $[-8,8]$. On the circle of radius $1/4$ about any panel center, the complex Gaussian modulus is below 2. Positive real part of $\mu$ gives $|p|,|q|\le1$ and $|\arg q|\le1/4$. For the selected count the denominator after cancellation is $2+3q+4q^2+5q^3+6q^4$ with real part at least 2. All admitted count factors have modulus at most 11, including exact counts through ten.

For $g=0.6z+0.15z^2$ the imaginary displacement is below 0.77. With $s=1.2$ the real part of the Student denominator exceeds 0.91. Integrating over the interval of length two still gives modulus below 4. For $g=z^2$, $s=0.8$ and $|\Re z|\le2.5$, the imaginary displacement is at most 1.25, so the real part of the denominator is at least $1-1.25^2/3.2$. This gives density modulus below 4. Beyond 2.5 the real residual dominates the imaginary part for all admitted readings in $[-3,3]$. These bounds apply throughout the disks and rule out poles.

The analytic integrand for a degree-$k$ raw moment is therefore bounded by $M_k=88\cdot9^k$. For half-width $h=1/32$ and radius $R=1/4$, Cauchy's coefficient estimate bounds the integrated remainder after degree 19 by

$$16 M_k\frac{(h/R)^{20}}{1-h/R}.$$

The recurrence stores ordinary Taylor coefficients. It follows by differentiating the Gaussian, using $\mu'=\mu$, multiplying series and solving the triangular recurrence for each quotient. Odd powers integrate to zero on a centered panel. For $|x|=8+t$, $t\ge0$, the prior is bounded by $\exp(-62-15t)$. Real observation factors are at most one. Even the second absolute tail fits inside $2\int_0^\infty(8+t)^2e^{-62-15t}\,dt<16e^{-60}$. Zero is a panel boundary. Positive half-line integrals use only the positive panels and the same conservative error.

## Two correlated laws

The only allowed covariance matrix has diagonal $(0.3,0.4)$ and off-diagonal 0.15. The counts are 3 and 0, with intensities $1.3e^x$ and $0.7\cdot1.2e^y$. The optional Student reading has location $0.2x+0.8y+0.05x^2+0.1y^2$, scale 1.5 and observed value $-0.4$. The calculations retain the Gaussian cross term.

The square $[-8,8]^2$ is divided into 256 unit squares. On each axis a shifted Legendre rule of order 32 uses the polynomial
$P_{32}(2t-1)=\sum_{k=0}^{32}(-1)^{32-k}{32\choose k}{32+k\choose k}t^k$.
Approximate nodes only propose brackets. Integer sign tests and disjointness isolate all 32 simple roots in $(0,1)$, followed by exact sign bisection. The shifted weights are $1/[t(1-t)P'(t)^2]$ where the derivative is of the shifted polynomial. The calculation checks positivity and enclosure of their unit sum. Moment tests check degrees zero through 63. Exactness follows from Legendre orthogonality and polynomial division by the degree-32 polynomial. All 262,144 node pairs contribute to both models.

For a fixed real coordinate, extend the other to a complex disk of radius one about its panel center. The real part has magnitude at most 8.5. The Gaussian modulus is below 5 because the largest diagonal precision is below 4.11 and its density normalizer is below 0.511. The count-3 mass is bounded by $(3/(e\cos 1))^3/6<2$, and the count-0 mass by one. The largest imaginary shift in the reading location is below 2.51. The Student denominator has real part at least $1-2.51^2/11.25$, so the density modulus is below 4. Use $M_k=100\cdot9^k$ for both laws.

Cauchy's bound on the degree-63 Taylor remainder is $2 M_k/2^{64}$ on a unit interval. The integral and the quadrature each have operator norm one there. Subtract the tensor products by changing one direction at a time, keeping the other coordinate real. Over 256 panels the bound becomes $256\cdot8 M_k/2^{64}$. Positive-axis integrals sum the applicable panels only. For the omitted region $A$ the Gaussian union bound gives $P(A)\le4e^{-79}$ using marginal variance below 0.401. Gaussian second and fourth moments give $E[(1+X^2+Y^2)^2]<4$. By Cauchy–Schwarz each omitted absolute integral is below $10^{-16}$.

## Exact arithmetic optimizations

When one interval has fixed sign, two corner products determine the extrema. If both straddle zero, all four corners enter the comparison. The Taylor convolution accumulates raw integer extrema across terms and rounds only at the end. In the exponential recurrence, division by a positive integer $j$ after rounding down at scale $S$ gives the same result as rounding down once after division by $Sj$. Negating the numerator gives the corresponding upper endpoint. The signed Horner factors stay positive on the range-reduced interval.

Separate caches hold immutable Gaussian, count and measurement coefficient tuples. Each is bounded at 512 entries. Keys include the panel center and the parameters used by that factor. Every call still verifies the full model against the admitted specifications. The full scalar enclosure cache holds at most 64 distinct laws and the correlated grid cache holds one result for the frozen pair of laws.

The correlated calculation verifies exact coordinate reflection on both axes before reusing a row of Gaussian kernel values at $(-x,-y)$. Observation terms, quadrature weights, moments and sign contributions are evaluated at every pair. The regression checks pin the complete 16 raw interval pairs and the prior 11-case numerical payload after accounting for V2 field locations and record identifiers. The sign, exponential and accumulation tests compare the arithmetic against the unoptimized operations.

## Interpretation and failure behavior

The sign indicator has a jump at zero. Neither smooth-moment agreement nor exact polynomial moments justify a node sum across this jump. Each corrected probability uses its own split integral. The previous error is classified as OUTSIDE only when a lower bound exceeds the tolerance. If the upper bound meets the tolerance the label is WITHIN. Otherwise it is UNRESOLVED. The bounds apply to these finite inputs and the mathematical formulas above, with no validity implied for real data, unknown acquisition laws or unregistered covariance structures. The arithmetic and supporting arguments remain available for independent review. There is no Lean proof of this Python implementation.
