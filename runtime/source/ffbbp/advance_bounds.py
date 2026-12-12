"""Finite enclosures for the one-dimensional U07 research models.

The reported error applies to the actual numeric output, including quadrature
and floating-point effects. No trust in the solver's refinement flag is needed.
See docs/bounds.md for the analytic bounds and exact domain.
"""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from math import isqrt, isfinite
from typing import NamedTuple

from ffbbp.common import NumericInconclusive, Refusal, canonical, digest
from ffbbp.u07_count_laws import CountFactor
from ffbbp.u07_operator_laws import OperatorFactor
from ffbbp.u07_joint_reference import COModel, MODEL_ID, RESULT_SCHEMA

DIGITS = 48
S = 10 ** DIGITS
DEGREE = 19
PANELS = 256
GATE = S // 50000
ZERO = (0, 0)
ONE = (S, S)


def _ratio(p, q):
    if q <= 0:
        raise NumericInconclusive("nonpositive denominator")
    return p * S // q, -((-p * S) // q)


def _iv(x):
    return _ratio(*x.as_integer_ratio())


def _add(a, b):
    return a[0] + b[0], a[1] + b[1]


def _neg(a):
    return -a[1], -a[0]


def _scale(a, k):
    return (a[0] * k, a[1] * k) if k >= 0 else (a[1] * k, a[0] * k)


def _shrink(a, k):
    if k <= 0:
        raise NumericInconclusive("invalid rescaling")
    return a[0] // k, -((-a[1]) // k)


def _extrema(a, b):
    """Integer extrema before rounding. Only two sign-straddling inputs need four products."""
    l, u = a
    v, w = b
    if l >= 0:
        if v >= 0:
            return l*v, u*w
        if w <= 0:
            return u*v, l*w
        return u*v, u*w
    if u <= 0:
        if v >= 0:
            return l*w, u*v
        if w <= 0:
            return u*w, l*v
        return l*w, l*v
    if v >= 0:
        return l*w, u*w
    if w <= 0:
        return u*v, l*v
    return min(l*w, u*v), max(l*v, u*w)


def _mul(a, b):
    low, high = _extrema(a, b)
    return low // S, -((-high) // S)


def _inv(a):
    if a[0] <= 0:
        raise NumericInconclusive("denominator not separated from zero")
    return S*S // a[1], -((-S*S) // a[0])


def _div(a, b):
    return _mul(a, _inv(b))


def _sqrt(a):
    if a[0] < 0:
        raise NumericInconclusive("negative radicand")
    return isqrt(a[0]*S), isqrt(a[1]*S) + 1


def _expand(a, error):
    return a[0] - error, a[1] + error


_HORNER_DIVISORS = tuple(S*j for j in range(42, 0, -1))


def _exp(a):
    # For |t| <= 1/2, 2*(1/2)^43 / 43! < 10^-48.
    l, h = _shrink(a, 256)
    if l < -S//2 or h > S//2:
        raise NumericInconclusive("exponential outside fixed range")
    # Horner factors stay positive. For j >= 2 the interval [1/2,3/2]
    # maps into [5/8,11/8] before rounding, and j = 1 is the last step.
    # For positive j, floor(floor(p/S)/j) = floor(p/(S*j)), likewise ceil.
    u = v = S
    if h <= 0:
        for d in _HORNER_DIVISORS:
            u, v = S + (v*l)//d, S - ((-u*h)//d)
    elif l >= 0:
        for d in _HORNER_DIVISORS:
            u, v = S + (u*l)//d, S - ((-v*h)//d)
    else:
        for d in _HORNER_DIVISORS:
            u, v = S + (v*l)//d, S - ((-v*h)//d)
    out = _expand((u,v), 1)
    for _ in range(8):
        out = _mul(out, out)
    return out


def _atan_reciprocal(q):
    # Alternating Taylor sum at 1/q. The next term is below one unit.
    v = ZERO
    for k in range(40):
        v = _add(v, _ratio((-1)**k, (2*k+1)*q**(2*k+1)))
    return _expand(v, 1)


PI = _add(_scale(_atan_reciprocal(5), 16), _scale(_atan_reciprocal(239), -4))
T5 = _div(_iv(8), _scale(_mul(PI, _sqrt(_iv(5))), 3))


def _sum_products(xs, ys):
    # Accumulate exact integer products, then round the sum outwards once.
    lo = hi = 0
    for x, y in zip(xs, ys):
        low, high = _extrema(x, y)
        lo += low
        hi += high
    return lo // S, -((-hi) // S)


def _product(a, b):
    return [_sum_products(a[max(0, k+1-len(b)):k+1], b[max(0, k+1-len(a)):k+1][::-1])
            for k in range(min(DEGREE+1, len(a)+len(b)-1))]


def _power(a, n):
    if n == 0:
        return [ONE]
    if n == 1:
        return a
    v = _power(a, n//2)
    v = _product(v, v)
    return _product(v, a) if n % 2 else v


def _quotient(num, den):
    # Exact triangular recurrence in the ring of truncated Taylor series.
    inv = _inv(den[0])
    out = []
    for k in range(DEGREE+1):
        known = _sum_products(den[1:k+1], out[::-1])
        out.append(_mul(_add(num[k] if k < len(num) else ZERO, _neg(known)), inv))
    return out


def _plus(a, b):
    return [_add(a[k] if k < len(a) else ZERO, b[k] if k < len(b) else ZERO)
            for k in range(max(len(a), len(b)))]


def _times(a, factor):
    return [_mul(v, factor) for v in a]


@lru_cache(maxsize=2*PANELS)
def _gaussian(center, mean, var):
    u = _add(center, _neg(mean))
    normalizer = _inv(_sqrt(_scale(_mul(PI, var), 2)))
    start = _mul(normalizer, _exp(_neg(_div(_mul(u, u), _scale(var, 2)))))
    out = [start]
    for k in range(1, DEGREE+1):
        rhs = _add(_mul(u, out[-1]), out[-2] if k >= 2 else ZERO)
        out.append(_neg(_shrink(_div(rhs, var), k)))
    return tuple(out)


class Law(NamedTuple):
    count: str
    n: int
    operator: str
    y: float
    alias: bool


def _law(model):
    # Closed list. Comparing canonical specifications also distinguishes
    # booleans from integers, changed calibration, units, domains and axes.
    if type(model) is not COModel:
        raise Refusal("COModel required")
    c0 = CountFactor('C-A', 0, 0, 'A', lower=2, upper=2, dispersion=2., exposure=1.3)
    o0 = OperatorFactor('O-A', 0, (.6,), ((.15,),), reading=.7, scale=1.2)
    ckind, okind, n, y = 'unit', 'unit', 0, 0.
    alias = model.axes == ('latent',)
    if alias:
        o0 = replace(o0, linear=(0.,), quadratic=((1.,),), reading=1., scale=.8)
    expected = []
    for f in model.factors:
        if type(f) is CountFactor and not alias:
            c = replace(c0, revision=f.revision)
            if f.status in ('UNAVAILABLE', 'WITHDRAWN'):
                c = replace(c, status=f.status, lower=None, upper=None)
            elif f.status == 'SCHEDULED_MISSING':
                ckind = 'missing'
                c = replace(c, status=f.status, lower=None, upper=None, report_zero=.3, report_positive=.85)
            elif f.upper is None:
                ckind = 'tail'
                c = replace(c, lower=3, upper=None, report_zero=.3, report_positive=.85)
            elif f.mark_counts is not None:
                ckind, n = 'marks', 3
                c = replace(c, lower=3, upper=3, mark_probabilities=(.3,.7), mark_counts=(1,2))
            elif f.selected_upper is not None:
                ckind, n = 'selected', 2
                c = replace(c, selected_lower=1, selected_upper=5)
            elif type(f.lower) is int and 0 <= f.lower <= 10:
                ckind, n = 'exact', f.lower
                c = replace(c, lower=n, upper=n)
            else:
                raise Refusal("unbounded count profile")
            expected.append(c)
        elif type(f) is OperatorFactor:
            o = replace(o0, revision=f.revision)
            if f.status in ('UNAVAILABLE', 'WITHDRAWN'):
                o = replace(o, status=f.status, reading=None)
            elif f.event == 'INTERVAL' and not alias:
                okind = 'interval'
                o = replace(o, event='INTERVAL', reading=None, lower=-.5, upper=1.5, reporting_probability=.9)
            elif type(f.reading) in (float, int) and -3 <= f.reading <= 3:
                okind, y = 'point', float(f.reading)
                o = replace(o, reading=f.reading)
            else:
                raise Refusal("operator outside certificate domain")
            expected.append(o)
        else:
            raise Refusal("unsupported factor")
    fixed = (COModel((0.,), ((.5,),), ('latent',), tuple(expected)) if alias else
             COModel((.1,), ((.45,),), ('log_rate_A',), tuple(expected)))
    if canonical(model.spec()) != canonical(fixed.spec()):
        raise Refusal("unreviewed model, source or calibration")
    return Law(ckind, n, okind, y, alias)


@lru_cache(maxsize=2*PANELS)
def _count_coefficients(center, count, n):
    return tuple(_count(center, count, n))


def _count(center, count, n):
    if count == 'unit':
        return [ONE]
    mu = [_mul(_iv(1.3), _exp(center))]
    for k in range(1, DEGREE+1):
        mu.append(_shrink(mu[-1], k))
    den = _plus([_iv(2)], mu)
    p = _quotient([_iv(2)], den)
    q = _quotient(mu, den)
    if count == 'tail':
        # P(N>=3) for shape 2, multiplied by the positive reporting probability.
        return _times(_product(_power(q, 3), _plus([ONE], _times(p, _iv(3)))), _iv(.85))
    if count == 'missing':
        pzero = _power(p, 2)
        return _plus([_add(ONE, _neg(_iv(.85)))], _times(pzero, _add(_iv(.85), _neg(_iv(.3)))))
    if count == 'selected':
        poly = [_iv(6)]
        for j in (5, 4, 3, 2):
            poly = _plus([_iv(j)], _product(poly, q))
        return _quotient(_times(q, _iv(3)), poly)
    factor = _iv(n + 1)
    if count == 'marks':
        factor = _mul(factor, _scale(_mul(_iv(.3), _mul(_iv(.7), _iv(.7))), 3))
    return _times(_product(_power(p, 2), _power(q, n)), factor)


def _point(location, reading, scale):
    residual = _plus([reading], [_neg(v) for v in location])
    d = _plus([ONE], _times(_power(residual, 2), _inv(_scale(_mul(scale, scale), 5))))
    return _quotient([_div(T5, scale)], _power(d, 3))


def _atan(x):
    # Four exact half-angle reductions, then the alternating series.
    for _ in range(4):
        x = _div(x, _add(ONE, _sqrt(_add(ONE, _mul(x, x)))))
    if max(abs(a) for a in x) > S//8:
        raise NumericInconclusive("arctangent reduction")
    m = _neg(_mul(x, x))
    s = ZERO
    for k in range(29, -1, -1):
        s = _add(_ratio(1, 2*k+1), _mul(m, s))
    return _scale(_expand(_mul(x, s), 1), 16)


def _primitive(residual, scale):
    # A centered t5 CDF. The additive 1/2 cancels at interval endpoints.
    u = _div(residual, _mul(scale, _sqrt(_iv(5))))
    d = _inv(_add(ONE, _mul(u, u)))
    return _div(_add(_atan(u), _mul(u, _add(d, _shrink(_scale(_mul(d, d), 2), 3)))), PI)


@lru_cache(maxsize=2*PANELS)
def _operator_coefficients(center, operator, y, alias):
    return tuple(_operator(center, operator, y, alias))


def _operator(center, operator, y, alias):
    if operator == 'unit':
        return [ONE]
    scale = _iv(.8 if alias else 1.2)
    x = [center, ONE]
    location = _power(x, 2)
    if not alias:
        location = _plus(_times(location, _iv(.15)), _times(x, _iv(.6)))
    if operator == 'point':
        return _point(location, _iv(y), scale)
    # Differentiate the interval probability with respect to x and integrate
    # its power series back, using the CDF solely for the constant term.
    lo, hi = _iv(-.5), _iv(1.5)
    base = _add(_primitive(_add(hi, _neg(location[0])), scale),
                _neg(_primitive(_add(lo, _neg(location[0])), scale)))
    derivative = _product([location[1], _scale(location[2], 2)],
                          _plus(_point(location, lo, scale),
                                [_neg(x) for x in _point(location, hi, scale)]))
    return _times([base] + [_shrink(v, k+1) for k,v in enumerate(derivative[:DEGREE])], _iv(.9))


def _format(v):
    magnitude = str(abs(v)).zfill(DIGITS+1)
    return ('-' if v < 0 else '') + magnitude[:-DIGITS] + '.' + magnitude[-DIGITS:]


def _show(bounds):
    return [_format(x) for x in bounds]


@lru_cache(maxsize=64)
def _enclose(law):
    # No model or receipt objects in the cache. Only immutable bounds on a
    # validated likelihood enter or leave this function.
    mean, var = (_iv(0.), _iv(.5)) if law.alias else (_iv(.1), _iv(.45))
    total = [ZERO]*4
    for j in range(PANELS):
        center = _ratio(2*j+1-PANELS, 32)
        # Cache only immutable coefficient tuples, keyed by every parameter
        # of that factor in this closed family. Revalidate the model per call.
        gaussian = _gaussian(center, mean, var)
        count = _count_coefficients(center, law.count, law.n)
        reading = _operator_coefficients(center, law.operator, law.y, law.alias)
        f = _product(_product(gaussian, count), reading)
        for k in range(3):
            # Integrate even terms up to degree 19 on [-1/32, 1/32].
            panel = ZERO
            for m in range(0, DEGREE+1, 2):
                panel = _add(panel, _shrink(_scale(f[m], 2), (m+1)*32**(m+1)))
            total[k] = _add(total[k], panel)
            if k == 0 and j >= PANELS//2:
                total[3] = _add(total[3], panel)
            if k < 2:
                f = _product(f, [center, ONE])
    errors = []
    for k in (0, 1, 2, 0):
        # Cauchy on radius 1/4. |complex Gaussian| < 2, count <= 11,
        # operator <= 4, |z| <= 9. Two-sided tails share a loose common bound.
        analytic = _ratio(16*88*(9**k)*8, 7*8**(DEGREE+1))[1]
        tail = 16*_exp(_iv(-60))[1]
        errors.append(analytic+tail)
    z, first, second, positive = (_expand(x, e) for x,e in zip(total, errors))
    if z[0] < S//10**12:
        raise NumericInconclusive("insufficient evidence floor")
    m = _div(first, z)
    v = _add(_div(second, z), _neg(_mul(m, m)))
    if v[0] < 0:
        raise NumericInconclusive("variance sign unresolved")
    return (z, first, second, m, v, _div(positive, z), tuple(errors),
            tuple(u-l for l,u in total))


def _error(interval, estimate):
    lo, hi = _iv(estimate)
    return max(abs(hi-interval[0]), abs(lo-interval[1]))


def _axis_report(intervals):
    rows = []
    for axis, (l, u) in enumerate(intervals):
        l, u = max(0, l), min(S, u)
        if l > u or u-l > GATE:
            raise NumericInconclusive('sign probability width')
        rows.append(dict(axis=axis, probability_interval=_show((l,u)),
                         midpoint=_format((l+u)//2), midpoint_error_upper=_format((u-l+1)//2),
                         use='SPLIT_INTERVAL_ONLY'))
    return rows


def split_axes(model):
    """Evaluate the indicator separately, after matching the complete target."""
    n = len(model.axes)
    unavailable = [dict(axis=i, use='UNAVAILABLE') for i in range(n)]
    if n == 1:
        try:
            law = _law(model)
        except Refusal:
            return unavailable
        return _axis_report([_enclose(law)[5]])
    if n == 2:
        from .advance_bounds_pair import _pair_key, _pair_moments
        try:
            op = _pair_key(model)
        except Refusal:
            return unavailable
        return _axis_report(_pair_moments(op).positive)
    return unavailable


def _validated_axes(summary, intervals):
    """Bind the supported output to recomputed bounds, audit opt-in diagnostics separately."""
    rows = _axis_report(intervals)
    supplied = summary.get('positive_axes')
    try:
        matches = type(supplied) is list and canonical(supplied) == canonical(rows)
    except (TypeError, ValueError, OverflowError) as exc:
        raise Refusal('malformed sign interval') from exc
    if not matches or 'positive_axis_probability_estimate' in summary:
        raise Refusal('unmatched sign interval')
    if 'diagnostics' not in summary:
        return rows
    diagnostics = summary['diagnostics']
    if type(diagnostics) is not dict or set(diagnostics) != {'legacy_positive_node_sum'}:
        raise Refusal('malformed sign diagnostic')
    old = diagnostics['legacy_positive_node_sum']
    if (type(old) is not list or len(old) != len(intervals) or
            any(type(x) is not float or not isfinite(x) or not 0 <= x <= 1 for x in old)):
        raise Refusal('malformed sign diagnostic')
    for row, estimate, (l,u) in zip(rows, old, intervals):
        l, u = max(0,l), min(S,u)
        a, b = _iv(estimate)
        lo, hi = max(0, a-u, l-b), max(abs(a-u), abs(b-l))
        status = 'OUTSIDE' if lo > GATE else 'WITHIN' if hi <= GATE else 'UNRESOLVED'
        row['diagnostics'] = dict(legacy_estimate=estimate, legacy_error_interval=_show((lo,hi)),
                                   legacy_gate=status)
    return rows


def certify(model, result):
    """Bound this exact target and the supplied estimate, without promoting the solver."""
    law = _law(model)
    if (type(result) is not dict or result.get('schema') != RESULT_SCHEMA
        or result.get('model_id') != MODEL_ID or result.get('model_digest') != model.model_digest
        or result.get('source_digest') != model.source_digest
        or canonical(result.get('functional_target')) != canonical(model.spec())):
        raise Refusal("estimate belongs to a different target")
    try:
        summary = result['numerical_summary']
        if (type(summary) is not dict or type(summary['posterior_mean_estimate']) is not list
                or type(summary['posterior_covariance_estimate']) is not list
                or any(type(row) is not list for row in summary['posterior_covariance_estimate'])):
            raise Refusal('malformed moment containers')
        mu, = summary['posterior_mean_estimate']
        (var,), = summary['posterior_covariance_estimate']
        logz = summary['log_evidence_estimate']
        if (any(type(x) is not float or not isfinite(x) or abs(x)>100 for x in (mu, var, logz))
                or summary['method'] != 'TENSOR_GAUSS_HERMITE_PROBABILISTS'
                or type(summary['order']) is not int or not 8 <= summary['order'] <= 160):
            raise Refusal("unknown or nonfinite numeric estimate")
    except (TypeError, KeyError, ValueError) as exc:
        raise Refusal("invalid numerical summary") from exc
    z, first, second, m, v, prob, rem, rounding = _enclose(law)
    e = _exp(_iv(logz))
    delta = max(abs(e[1]-z[0]), abs(z[1]-e[0]))
    floor = min(e[0], z[0])
    if floor <= 0:
        raise NumericInconclusive("log comparison floor")
    log_err = _ratio(delta, floor)[1]
    me, ve = _error(m, mu), _error(v, var)
    if max(me, ve, log_err) > GATE:
        raise NumericInconclusive("absolute error budget exceeded")
    axes = _validated_axes(summary, [prob])
    return dict(schema='FFBBP_U07_BOUNDED_MOMENTS_V2', status='BOUNDED',
                algorithm='INTEGER_INTERVAL_TAYLOR_CAUCHY_V1', source_digest=model.source_digest,
                model_digest=model.model_digest, result_digest=digest(result), order=summary['order'],
                positive_axes=axes, law=law._asdict(), panels=PANELS, degree=DEGREE, decimal_places=DIGITS,
                evidence_interval=_show(z), numerator_interval=_show(first), second_numerator_interval=_show(second),
                mean_interval=_show(m), variance_interval=_show(v), positive_probability_interval=list(axes[0]['probability_interval']),
                mean_error_upper=_format(me), variance_error_upper=_format(ve),
                log_evidence_error_upper=_format(log_err), absolute_budget='0.00002',
                integration_error_addends=[_format(x) for x in rem],
                polynomial_integral_interval_widths=[_format(x) for x in rounding],
                scope='SYNTHETIC_1D_ONLY', programme_release='DENY_FULL_RELEASE')


def verify(model, result, record):
    """Recompute all fields. The caller must independently replay the supplied solver result."""
    if canonical(certify(model, result)) != canonical(record):
        raise Refusal("changed enclosure")
    return True
