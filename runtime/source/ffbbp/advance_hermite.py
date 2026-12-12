"""G127. Exact integer witnesses for the standard-normal Hermite rule.

Only standard library imports. These operations never evaluate numerical roots.
"""
from __future__ import annotations

import hashlib
import json
from math import factorial

ORDERS = (24, 36, 48, 72, 80, 120)
MAX_ORDER = 160


def _check(q):
    if type(q) is not int or not 1 <= q <= MAX_ORDER:
        raise ValueError('integer node count in [1,160] required')


def _bytes(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def gaussian_moments(q):
    """E[X^k], standard normal, 0 <= k <= 2q by integration by parts."""
    _check(q)
    values = [1, 0]
    for k in range(2, 2*q+1):
        values.append((k-1)*values[k-2])
    return tuple(values)


def jacobi_moments(q):
    """(J^k)[0,0] in the unnormalized monic basis, computed by integer walks."""
    _check(q)
    column = [1] + [0]*(q-1)
    values = [column[0]]
    for _ in range(2*q):
        out = [0]*q
        for j, v in enumerate(column):
            if j+1 < q:
                out[j+1] += v
            if j:
                out[j-1] += j*v
        column = out
        values.append(out[0])
    return tuple(values)


def hermite(q):
    """He_q in ascending powers via the monic probabilists' recurrence."""
    _check(q)
    previous, current = [1], [0, 1]
    for n in range(1, q):
        result = [0] + current
        for j, c in enumerate(previous):
            result[j] -= n*c
        previous, current = current, result
    return tuple(current)


def remainder_moments(q):
    """Second construction. Integrate x^k mod He_q using exact Gaussian moments."""
    _check(q)
    he = hermite(q)
    normal = gaussian_moments(q)
    result = []
    residue = [1]+[0]*(q-1)
    for k in range(2*q+1):
        result.append(sum(a*b for a, b in zip(residue, normal)))
        # Multiply by x. Replace its degree-q term using He_q(x) = 0.
        lead = residue[-1]
        residue = [0]+residue[:-1]
        residue = [v-lead*a for v, a in zip(residue, he)]
    return tuple(result)


def verify_moments(q, moments):
    """Reject changed normalization, entries, signs, dimensions or numeric types."""
    _check(q)
    if (type(moments) not in (tuple, list) or len(moments) != 2*q+1
            or any(type(v) is not int for v in moments)):
        raise ValueError('exact integer moment vector required')
    normal = gaussian_moments(q)
    for k in range(2*q):
        if moments[k] != normal[k]:
            raise ValueError(f'wrong degree-{k} moment')
    deficit = normal[-1]-moments[-1]
    if deficit != factorial(q):
        raise ValueError('wrong signed first deficit')
    return deficit


def witness(q):
    _check(q)
    normal = gaussian_moments(q)
    moments = jacobi_moments(q)
    remainder = remainder_moments(q)
    if moments != remainder:
        raise ArithmeticError('Jacobi and polynomial witnesses disagree')
    deficit = verify_moments(q, moments)
    coeff = hermite(q)
    # Verify <He_q,x^k> = 0 for k < q, and <He_q,x^q> = q!.
    for k in range(q+1):
        value = sum(c*normal[k+j] for j, c in enumerate(coeff))
        if value != (deficit if k == q else 0):
            raise ArithmeticError('Hermite orthogonality witness failed')
    return dict(order=q, last_matched_degree=2*q-1, matched_degrees=2*q,
                first_deficit_degree=2*q, standard_normal_moment=str(normal[-1]),
                quadrature_moment=str(moments[-1]), gaussian_minus_rule=str(deficit),
                moments_sha256=hashlib.sha256(_bytes(moments)).hexdigest(),
                polynomial_sha256=hashlib.sha256(_bytes(coeff)).hexdigest(),
                exact_integer_constructions_agree=True, orthogonality_checks=q+1)


def verify_witness(record):
    if type(record) is not dict:
        raise ValueError('expected a G127 witness')
    expected = witness(record.get('order'))
    if _bytes(record) != _bytes(expected):
        raise ValueError('witness differs from exact recomputation')
    return True
