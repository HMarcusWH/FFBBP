"""Checked exact intervals, event typing, and the domain of equality certificates."""
from fractions import Fraction as Q

import pytest

from ffbbp.e7_s7_real_interval import IR, CertificateRefusal, outward_decimal
from ffbbp.e7_s7_s5_nonalias import ideal_real_one_epoch, total_variation_one_epoch


@pytest.mark.parametrize('denominator', [3, -7])
def test_direct_interval_reciprocal_contains_the_true_value(denominator):
    x = IR(denominator, denominator).inverse()
    exact = Q(1, denominator)
    assert x.low == x.high == exact
    rounded = outward_decimal(x, 18)
    assert Q(rounded['lower']) <= exact <= Q(rounded['upper'])


@pytest.mark.parametrize('endpoint', [False, 0., 1.])
def test_no_implicit_binary64_or_boolean_endpoints(endpoint):
    with pytest.raises(CertificateRefusal):
        IR(endpoint, 1)


@pytest.mark.parametrize('value', [False, 0., Q(0), [0]])
def test_cached_probability_requires_integer_marks(value):
    canonical = (0, None, None, None, None)
    a = ideal_real_one_epoch('independent', canonical)
    assert a.low <= Q(1, 2) <= a.high
    with pytest.raises(CertificateRefusal):
        ideal_real_one_epoch('independent', (value,) + canonical[1:])


def test_cached_probability_requires_integer_taylor_terms():
    event = (0, None, None, None, None)
    ideal_real_one_epoch('independent', event, terms=24)
    with pytest.raises(CertificateRefusal):
        ideal_real_one_epoch('independent', event, terms=24.0)


@pytest.mark.parametrize('a,b,mask', [
    ('unknown', 'unknown', (True,)*5),
    ('independent', 'independent', ()),
    ('equiv_field', 'equiv_sensor', (1,)*5),
])
def test_equality_shortcut_requires_a_declared_family_and_mask(a, b, mask):
    with pytest.raises(CertificateRefusal):
        total_variation_one_epoch(a, b, mask)
