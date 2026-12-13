"""Conditional exact-rational integral and posterior bounds on a finite partition.

The caller supplies exhaustive cell-mass and pointwise integrand enclosures.
This module does not certify their provenance, discretization model or tails.
"""
from fractions import Fraction as F


def rational(x):
    if type(x) not in (int, str, F):
        raise ValueError('use explicit rational inputs, not floats or booleans')
    if isinstance(x, str) and (len(x) > 1024 or 'e' in x.lower()):
        raise ValueError('rational text limit or unsupported exponent')
    try:
        value = F(x)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError('invalid rational') from exc
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > 4096:
        raise ValueError('rational bit limit')
    return value


def intervals(bounds):
    if not 1 <= len(bounds) <= 256:
        raise ValueError('cell count outside 1..256')
    result = []
    for box in bounds:
        if len(box) != 2:
            raise ValueError('expected two endpoints')
        lo, hi = map(rational, box)
        if lo > hi:
            raise ValueError('reversed interval')
        result.append((lo, hi))
    return result


def masses(bounds):
    p = intervals(bounds)
    if any(lo < 0 or hi > 1 for lo, hi in p):
        raise ValueError('invalid probability bounds')
    if not sum(lo for lo, _ in p) <= 1 <= sum(hi for _, hi in p):
        raise ValueError('mass box excludes normalization')
    return p


def extreme(p, values, maximum=False):
    """Linear objective on a probability box: exact sorted residual allocation."""
    if len(p) != len(values):
        raise ValueError('cell membership mismatch')
    weights = [lo for lo, _ in p]
    remaining = 1 - sum(weights)
    for i in sorted(range(len(p)), key=values.__getitem__, reverse=maximum):
        take = min(remaining, p[i][1] - weights[i])
        weights[i] += take
        remaining -= take
    if remaining != 0:
        raise ValueError('infeasible mass allocation')
    return sum((w*v for w, v in zip(weights, values)), F(0))


def integral_bounds(mass_box, value_box):
    p, v = masses(mass_box), intervals(value_box)
    return extreme(p, [x[0] for x in v]), extreme(p, [x[1] for x in v], True)


def posterior_bounds(mass_box, likelihood_box, observable_box, steps=48):
    """Bound the posterior expectation without assuming an atomic approximation.

    Return exact evidence endpoints and a certified outer ratio interval. The
    extremal sign calculation uses all normalized cell-mass allocations.
    """
    if type(steps) is not int or not 1 <= steps <= 128:
        raise ValueError('invalid bisection budget')
    p, f, g = masses(mass_box), intervals(likelihood_box), intervals(observable_box)
    if not len(p) == len(f) == len(g) or any(lo < 0 for lo, _ in f):
        raise ValueError('invalid likelihood or cell membership')
    evidence = extreme(p, [x[0] for x in f]), extreme(p, [x[1] for x in f], True)
    if evidence[0] <= 0:
        raise ValueError('positive common evidence lower bound unavailable')
    floor, ceiling = min(lo for lo, _ in g), max(hi for _, hi in g)
    # All actual weighted expectations obey the extrema of these abstract boxes.
    # A nonnegative minimum of E[f(g-t)] proves every ratio >= t.
    def min_sign(t):
        values = [min(a*(lo-t), b*(lo-t)) for (a,b),(lo,_) in zip(f,g)]
        return extreme(p, values)
    # A nonpositive maximum proves every ratio <= t.
    def max_sign(t):
        values = [max(a*(hi-t), b*(hi-t)) for (a,b),(_,hi) in zip(f,g)]
        return extreme(p, values, True)
    low, high = floor, ceiling
    for _ in range(steps):
        mid = (low+high)/2
        if min_sign(mid) >= 0:
            low = mid
        else:
            high = mid
    lower = low
    low, high = floor, ceiling
    for _ in range(steps):
        mid = (low+high)/2
        if max_sign(mid) <= 0:
            high = mid
        else:
            low = mid
    return {'evidence': evidence, 'posterior': (lower, high),
            'upstream_enclosure_provenance_verified': False,
            'continuous_to_atomic_tv_certified': False,
            'scientific_qualification': False, 'release_authorized': False}
