"""Check partition results against the DEV56 pivot and sign conditions.

Construct witnesses by a search over coefficient pivots. This does not call
the DEV55 residual allocator or repeat its posterior bisection.
"""

from fractions import Fraction as F


def _pair(pair):
    if type(pair) not in (tuple, list) or len(pair) != 2:
        raise ValueError("expected an interval")
    if any(type(x) not in (int, F, str) for x in pair):
        raise ValueError("expected exact interval endpoints")
    try:
        lo, hi = map(F, pair)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("invalid endpoint") from exc
    if lo > hi:
        raise ValueError("reversed interval")
    return lo, hi


def _optimum(box, coefficients, maximum=False):
    """Find a feasible Saturated witness and evaluate its exact objective."""
    first, second = zip(*((hi, lo) if maximum else (lo, hi) for lo, hi in box))
    pivots = sorted(set(coefficients))
    left, right = 0, len(pivots)
    while left < right:
        mid = (left + right) // 2
        pivot = pivots[mid]
        # Above and below the pivot, all weights are forced. At the pivot
        # every point of the interval is eligible, even for a zero-width box.
        weights = []
        ties = []
        for i, c in enumerate(coefficients):
            if c == pivot:
                ties.append(i)
                weights.append(box[i][0])
            else:
                weights.append(first[i] if c > pivot else second[i])
        residual = 1 - sum(weights)
        capacity = sum(box[i][1] - box[i][0] for i in ties)
        if 0 <= residual <= capacity:
            share = residual / capacity if capacity else F(0)
            for i in ties:
                weights[i] += share * (box[i][1] - box[i][0])
            break
        # Increasing the pivot increases the forced mass for a minimum
        # and decreases it for a maximum.
        if (residual > capacity) != maximum:
            left = mid + 1
        else:
            right = mid
    else:
        raise ValueError("no feasible pivot")

    if sum(weights) != 1:
        raise ValueError("allocation does not normalize")
    for i, (w, c) in enumerate(zip(weights, coefficients, strict=True)):
        if not box[i][0] <= w <= box[i][1]:
            raise ValueError("weight outside box")
        if not (c == pivot or (w == first[i] and pivot <= c)
                or (w == second[i] and c <= pivot)):
            raise ValueError("unsaturated allocation")
    return sum(w * c for w, c in zip(weights, coefficients, strict=True))


def verify_bounds(masses, likelihoods, observables, result):
    """Reject incorrect evidence extrema or unsupported posterior endpoints."""
    if any(type(group) not in (tuple, list) for group in (masses, likelihoods, observables)):
        raise ValueError("invalid partition")
    if not 1 <= len(masses) == len(likelihoods) == len(observables) <= 256:
        raise ValueError("invalid partition size")
    p, f, g = ([_pair(x) for x in group] for group in (masses, likelihoods, observables))
    if any(a < 0 or b > 1 for a, b in p) or any(a < 0 for a, _ in f):
        raise ValueError("invalid masses or likelihoods")
    if type(result) is not dict or not {"evidence", "posterior"} <= result.keys():
        raise ValueError("missing output intervals")
    z_lo, z_hi = _pair(result["evidence"])
    low, high = _pair(result["posterior"])
    if (z_lo <= 0 or z_lo != _optimum(p, [a for a, _ in f])
            or z_hi != _optimum(p, [b for _, b in f], maximum=True)):
        raise ValueError("incorrect or nonpositive evidence")
    if low < min(a for a, _ in g) or high > max(b for _, b in g):
        raise ValueError("posterior exceeds the observable range")

    # Select the worse likelihood endpoint by sign instead of evaluating
    # both products. The shared constant shifts in Lean cancel at mass one.
    lower, upper = [], []
    for (a, b), (u, v) in zip(f, g, strict=True):
        lower.append((a if u >= low else b) * (u - low))
        upper.append((b if v >= high else a) * (v - high))
    if _optimum(p, lower) < 0 or _optimum(p, upper, maximum=True) > 0:
        raise ValueError("posterior sign certificate failed")
