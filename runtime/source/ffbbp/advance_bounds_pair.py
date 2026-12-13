"""Rigorous tensor integration of the two frozen correlated U07 cases."""
from __future__ import annotations

from typing import NamedTuple
from functools import lru_cache
from math import comb, isfinite
import numpy as np
from .common import NumericInconclusive, Refusal, canonical, digest
from .u07_joint_reference import COModel, MODEL_ID, RESULT_SCHEMA
from .u07_count_laws import CountFactor
from .u07_operator_laws import OperatorFactor
from .advance_bounds import (S, PI, T5, ONE, ZERO, GATE, _sqrt, _iv, _inv, _div,
                             _mul, _add, _neg, _scale, _shrink, _exp, _expand,
                             _ratio, _show, _format, _error, _validated_axes)

ORDER = 32


def pair(operator):
    c = CountFactor('C-A', 0, 0, 'A', law='CELL_POISSON', dispersion=None, exposure=1.3,
                    lower=3, upper=3)
    b = CountFactor('C-B', 0, 1, 'B', law='CELL_POISSON', dispersion=None, exposure=.7,
                    cell_measure=1.2, lower=0, upper=0)
    o = OperatorFactor('O-AB', 0, (.2,.8), ((.05,0.),(0.,.1)), reading=-.4, scale=1.5)
    return COModel((0.,0.), ((.3,.15),(.15,.4)), ('log_rate_A','log_rate_B'),
                   (c,b,o) if operator else (c,b))


def _poly(n):
    return [(-1)**(n-k)*comb(n,k)*comb(n+k,k) for k in range(n+1)]


def _sign(coefs, x):
    # Sign of S^n P_n(2*x/S - 1) by exact integer evaluation.
    y, u = coefs[-1], S
    for v in coefs[-2::-1]:
        y = y*x + u*v
        u *= S
    return (y > 0) - (y < 0)


@lru_cache(maxsize=1)
def _rule():
    coefs = _poly(ORDER)
    diff = [(k+1)*v for k,v in enumerate(coefs[1:])]
    nodes = []
    # Floats only locate candidates. The sign changes, disjointness and
    # degree establish exactly one simple real root per interval.
    for approx in np.polynomial.legendre.leggauss(ORDER)[0]:
        p = int((float(approx)+1)*.5*S)
        l, h = p-S//10**8, p+S//10**8
        sign = _sign(coefs, l)
        if not (0 < l < h < S and (not nodes or nodes[-1][0][1] < l)
                and sign and _sign(coefs, h) == -sign):
            raise NumericInconclusive('root not isolated')
        while h-l > 1:
            mid = (h+l)//2
            s = _sign(coefs, mid)
            if s == 0:
                l = h = mid
                break
            if s == sign:
                l = mid
            else:
                h = mid
        x = l, h
        derivative = ZERO
        for a in reversed(diff):
            derivative = _add(_iv(a), _mul(x, derivative))
        denom = _mul(_mul(derivative, derivative), _mul(x, _add(ONE, _neg(x))))
        w = _inv(denom)
        if w[0] <= 0:
            raise NumericInconclusive('weight sign')
        nodes.append((x, w))
    if (len(nodes) != ORDER or not sum(w[0] for _,w in nodes) <= S <= sum(w[1] for _,w in nodes)):
        raise NumericInconclusive('unit integral')
    return tuple(nodes)


def _small_exp(x):
    # For very negative arguments never compute exp by an unchecked float.
    if x[1] < -80*S:
        return 0, 2*10**13  # e^-80 < 2e-35 at scale 10^48
    return _exp(x)


def _axis(first):
    coeff = _iv(.2 if first else .8)
    quad = _iv(.05 if first else .1)
    exposure = _iv(1.3) if first else _mul(_iv(.7), _iv(1.2))
    for k in range(-8,8):
        for t, w in _rule():
            x = _add(t, _iv(k))
            intensity = _mul(exposure, _exp(x))
            mass = _small_exp(_neg(intensity))
            if first:
                mass = _shrink(_mul(mass, _mul(intensity, _mul(intensity, intensity))), 6)
            xx = _mul(x, x)
            yield (x, xx, _mul(w, mass), _add(_mul(coeff, x), _mul(quad, xx)))


def _symmetric_axis(first):
    points = tuple(_axis(first))
    if (len(points) != ORDER*16 or len(points) % 2 or
            any(_neg(x[0]) != xm[0] or x[1] != xm[1] for x, xm in zip(points, reversed(points)))):
        raise NumericInconclusive('paired coordinates failed interval symmetry check')
    return points


@lru_cache(maxsize=1)
def _integrals():
    a, b, d = _iv(.3), _iv(.15), _iv(.4)
    det = _add(_mul(a, d), _neg(_mul(b, b)))
    norm = _inv(_scale(_mul(PI, _sqrt(det)), 2))
    cross = _div(b, det)
    xdiag = _neg(_div(d, _scale(det, 2)))
    ydiag = _neg(_div(a, _scale(det, 2)))
    scale = _iv(1.5)
    peak, stretch = _div(T5, scale), _inv(_scale(_mul(scale, scale), 5))
    xs = _symmetric_axis(True)
    yy = [(y, y2, w, _add(_iv(-.4), _neg(g)), _mul(y2, ydiag))
          for y, y2, w, g in _symmetric_axis(False)]
    sums = [[ZERO]*8 for _ in range(2)]
    # Only the centered Gaussian kernel is invariant at (-x,-y). Process
    # opposite rows together and keep at most one row of exponentials.
    for i in range(len(xs)//2):
        reflected = []
        for mirror in (False, True):
            x, x2, wx, gx = xs[-1-i if mirror else i]
            d1 = _mul(x2, xdiag)
            wa = _mul(norm, wx)
            for y, y2, wy, rem, d2 in yy:
                xy = _mul(x, y)
                if mirror:
                    phi = reflected.pop()
                else:
                    phi = _small_exp(_add(_add(d1, d2), _mul(cross, xy)))
                    reflected.append(phi)
                w = _mul(phi, _mul(wa, wy))
                z = _add(rem, _neg(gx))
                t = _inv(_add(ONE, _mul(stretch, _mul(z, z))))
                wt = _mul(w, _mul(peak, _mul(_mul(t, t), t)))
                for acc, q in zip(sums, (w, wt)):
                    acc[0] = _add(acc[0], q)
                    # Zero is a panel boundary and the rules use interior nodes.
                    if x[0] > 0:
                        acc[6] = _add(acc[6], q)
                    if y[0] > 0:
                        acc[7] = _add(acc[7], q)
                    for j, g in enumerate((x,y,x2,xy,y2), 1):
                        acc[j] = _add(acc[j], _mul(q, g))
    return tuple(tuple(s) for s in sums)


def _checked(result, target):
    if (type(result) is not dict or result.get('schema') != RESULT_SCHEMA
        or result.get('model_id') != MODEL_ID or result.get('model_digest') != target.model_digest
        or result.get('source_digest') != target.source_digest
        or canonical(result.get('functional_target')) != canonical(target.spec())):
        raise Refusal('unmatched correlated target')
    try:
        s = result['numerical_summary']
        if (type(s) is not dict or type(s['posterior_mean_estimate']) is not list
                or type(s['posterior_covariance_estimate']) is not list
                or any(type(row) is not list for row in s['posterior_covariance_estimate'])):
            raise Refusal('malformed moment containers')
        (x,y) = s['posterior_mean_estimate']
        (xx,xy),(yx,yy) = s['posterior_covariance_estimate']
        l = s['log_evidence_estimate']
        if (s['method'] != 'TENSOR_GAUSS_HERMITE_PROBABILISTS'
            or type(s['order']) is not int or s['order'] != 36
            or any(type(f) is not float or not isfinite(f) or abs(f)>100 for f in (x,y,xx,xy,yx,yy,l))):
            raise Refusal('invalid estimate')
        return (x,y,xx,xy,yx,yy,l)
    except (TypeError, KeyError, ValueError) as exc:
        raise Refusal('malformed estimate') from exc


def _pair_key(target):
    if type(target) is not COModel:
        raise Refusal('frozen pair required')
    op = len(target.factors) == 3
    if canonical(target.spec()) != canonical(pair(op).spec()):
        raise Refusal('only the two frozen correlated targets are supported')
    return op


class _PairMoments(NamedTuple):
    raw: tuple
    errors: tuple
    evidence: tuple
    means: tuple
    covariance: tuple
    positive: tuple


def _pair_moments(op):
    raw = _integrals()[int(op)]
    # For each direction use a disk of radius 1 on each unit panel. The
    # polynomial integrates exactly through degree 63. Full proof in bounds.md.
    errors = tuple(_ratio(256*8*100*9**k, 2**(2*ORDER))[1] + S//10**16
                   for k in (0,1,1,2,2,2,0,0))
    z, *r = [_expand(v,e) for v,e in zip(raw, errors)]
    if z[0] < S//10**12:
        raise NumericInconclusive('insufficient joint evidence')
    x,y,x2,xy,y2,px,py = [_div(v,z) for v in r]
    vxx = _add(x2, _neg(_mul(x,x)))
    vyy = _add(y2, _neg(_mul(y,y)))
    vxy = _add(xy, _neg(_mul(x,y)))
    if min(vxx[0],vyy[0],_add(_mul(vxx,vyy), _neg(_mul(vxy,vxy)))[0]) < 0:
        raise NumericInconclusive('second moment budget')
    return _PairMoments(raw, errors, z, (x, y), (vxx, vxy, vyy), (px, py))


def certify_pair(target, result):
    op = _pair_key(target)
    values = _checked(result, target)
    raw, errors, z, (x, y), (vxx, vxy, vyy), positive = _pair_moments(op)
    ex = _exp(_iv(values[-1]))
    dl = _ratio(max(abs(ex[1]-z[0]),abs(z[1]-ex[0])), min(ex[0], z[0]))[1]
    err = [_error(i, v) for i,v in zip((x,y,vxx,vxy,vxy,vyy),values)]
    if max(*err,dl) > GATE:
        raise NumericInconclusive('correlated error budget exceeded')
    axes = _validated_axes(result['numerical_summary'], positive)
    return dict(schema='FFBBP_U07_BOUNDED_PAIR_V2', status='BOUNDED', source_digest=target.source_digest,
                model_digest=target.model_digest, result_digest=digest(result), evidence_interval=_show(z),
                positive_axes=axes,
                mean_intervals=[_show(x),_show(y)], covariance_intervals=[[_show(vxx),_show(vxy)],[_show(vxy),_show(vyy)]],
                mean_error_upper=_format(max(err[:2])), variance_error_upper=_format(max(err[2:])),
                log_evidence_error_upper=_format(dl), absolute_budget='0.00002',
                integration_error_addends=[_format(v) for v in errors],
                polynomial_rule_interval_widths=[_format(h-l) for l,h in raw],
                algorithm='PANEL_LEGENDRE_32_CAUCHY_TENSOR_V1', node_pairs=(ORDER*16)**2,
                scope='SYNTHETIC_2D_FROZEN_ONLY', programme_release='DENY_FULL_RELEASE')
