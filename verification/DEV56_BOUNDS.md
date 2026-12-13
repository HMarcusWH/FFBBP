# DEV56 · A bounded event calculation for one newborn

**A four-node approximation can give a poor answer for a threshold event even when its evidence looks plausible.** For the four synthetic inputs below, equal-weight Q2 understates the posterior probability by more than **7.5 percentage points**. Giving each of those same nodes the prior mass of its half-cell bounds the absolute error below **2.8 percentage points**. Both numbers are conditional on the source likelihood enclosures. The second rule reuses the likelihood values and is implemented only in the [verification diagnostic](diagnostics/dev56_bounds.py). The shipped runtime and registered quadrature remain unchanged.

## What was computed

Take epoch 1 in each of the frozen B017 C06 and C08 cases, conditional on a fixed field and exactly one newborn with no survivors. C06 has sensor B unavailable. C08 has the scalar mark $-0.25$ from B. Both have an active empty report at A. The [source loader](../runtime/source/ffbbp/b017_build3_source_bounds.py) checks the original protocol, model, profile and observation identities.

For newborn weights $(X,Y)$ with independent $\mathrm{Beta}(2,2)$ and $\mathrm{Beta}(5/2,2)$ priors, let $L(X,Y)$ be the epoch likelihood summed over both sites and both extents with the source coefficients. The target is the second-coordinate event

$$
P=\frac{\int \mathbf{1}_{Y\ge 1/2} L(X,Y)\,d\mu(X,Y)}
         {\int L(X,Y)\,d\mu(X,Y)}.
$$

The source convention interprets binary64 coefficients as exact dyadics. The extent weights enter the likelihood sum directly. Only the two-dimensional Beta law supplies the normalized cell masses. No normalization of raw extent rows or marginalization over field and population histories is assumed.

| Case | Field | Continuous posterior interval | Q2 estimate | Half-cell estimate | Q2 shortfall at least (pp) | Half-cell error at most (pp) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C06 | 0 | [0.58640, 0.59727] | 0.488545 | 0.591225 | 9.786 | 0.605 |
| C06 | 1 | [0.60863, 0.61832] | 0.512364 | 0.614040 | 9.626 | 0.541 |
| C08 | 0 | [0.57030, 0.61334] | 0.488670 | 0.591346 | 7.582 | 2.762 |
| C08 | 1 | [0.59449, 0.63283] | 0.512737 | 0.614393 | 7.595 | 2.540 |

The [receipt](evidence/DEV56_BOUNDS.json) retains rational endpoints. The table rounds intervals and error limits outwards, and numerical estimates to nearest for display. Error limits compare the full intervals for the two rules to the continuous interval, so they can be wider than the differences between displayed numbers.

## Why reweighting helps here

Q2 places one inverse-CDF node in each quadrant cut at $1/2$ and gives each weight $1/4$. This assigns prior probability $1/2$ to the event. In the continuous law $F_Y(y)=y^{5/2}(7-5y)/2$, so $b=F_Y(1/2)=9\sqrt{1/2}/16$ and the prior probability is $1-b\approx0.60225$. The half-cell rule gives the two lower nodes weight $b/2$ each and the two upper nodes $(1-b)/2$ each. If the equal-weight result is $q$, the reweighted result is

$$
\frac{(1-b)q}{(1-b)q + b(1-q)}.
$$

This corrects the prior mass assigned to the event. Each quadrant still uses a single representative likelihood. The bounds below quantify the remaining error for these four inputs. The full verification work costs more than the four evaluations needed to compute either estimate.

## How the checks work

1. Partition the unit square into 4, 16, 64 and 256 cells. Beta CDF differences enclose each marginal mass. Products give the cell boxes. Every grid includes the threshold as an edge and its boundary has zero prior mass. The [D24AT envelopes](../runtime/source/ffbbp/d24at_birth_cell_envelopes.py) bound the selected likelihood throughout each cell, including the shared nuisance mixture. The four-cell evidence interval must lie inside the existing D24AT newborn integral interval.
2. Use [DEV55](diagnostics/dev55_partition_bounds.py) to optimize over normalized masses and bisect the two posterior sign conditions for 48 steps. Check positive evidence and both returned posterior bounds again with a [separate certificate checker](diagnostics/dev56_certificate.py). Each refinement strictly narrowed both intervals in these four examples.
3. Bracket each ideal Q2 quantile with 32 rational bisections of the analytic CDF against the enclosed uniform node. Require one issued runtime node inside each bracket and its designated quadrant. Use the same source likelihood envelopes on these smaller boxes, then calculate posterior bounds for both weighting rules. For continuous interval $[l,u]$ and approximation interval $[a,b']$, absolute error lies between $\max(0,l-b',a-u)$ and $\max(|l-b'|,|u-a|)$.
4. Separately evaluate the runtime spatial kernel, extent rows and [likelihood algorithms A and B](../runtime/source/ffbbp/e7_e3g_selected_gaussian.py) at the issued nodes. Check the represented likelihoods, evidence and event probabilities against their rational enclosures before rounding for display. Both routes share code and inputs. The tests count 128 fixed-world likelihood calls across the two cases, two fields, two routes, four nodes, two sites and two extents. Reweighting requires no further calls.

## Reproduction and limits

Use the pinned Linux Python 3.12 replay environment from the repository root.

~~~bash
python -I -B verification/diagnostics/test_dev56_bounds.py -v
python -I -B verification/diagnostics/dev56_bounds.py
~~~

The tests replay the full receipt byte for byte, check the prior event mass and posterior odds identity, and reject changed input bytes, malformed node sets and incorrect bounds. The reported error separation is a regression check derived from these examples. It does not establish a prospective acceptance threshold.

This result applies only to the stated conditional event. Survival-dependent weights, the full history posterior, other observables and other observation models need their own bounds. The checks establish neither a continuous-to-atomic total variation guarantee nor a formal proof of the runtime or its source enclosures. Historical dispositions, independent scientific review and the release decision remain unchanged.

## Independent numerical cross-check

The [NumPy calculation](diagnostics/dev56_quadrature.py) reads the frozen protocol directly and imports no FFBBP code. It recomputes the likelihood and integrates on each side of the threshold with $Y=t^2$. Gauss–Legendre orders 12, 24 and 48 per axis agreed within $10^{-13}$ in absolute value for both quantities. All orders fell inside all four levels of the rational intervals. A separate inverse-CDF calculation reproduced both four-node estimates to the ten decimals recorded for A and B.

| Case | Field | Evidence at order 48 | Event probability at order 48 |
| --- | ---: | ---: | ---: |
| C06 | 0 | 0.310954559779 | 0.591910271849 |
| C06 | 1 | 0.287059545860 | 0.613417641430 |
| C08 | 0 | 0.017014724222 | 0.592053406968 |
| C08 | 1 | 0.015700355692 | 0.613771718146 |

Run `python -I -B verification/diagnostics/dev56_quadrature.py` in the same pinned environment. Agreement between orders is an empirical check. The conditional rational intervals above remain the error bounds.
