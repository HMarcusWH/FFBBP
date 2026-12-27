"""Directed bounds for normalized binary64 weights, without a tolerance."""
from fractions import Fraction
from itertools import product
import math
import sys

import pytest

from ffbbp.certificates import posterior_box
from ffbbp.common import Refusal


@pytest.mark.parametrize('lo,hi', [
    ([1., 2.], [1., 2.]),
    ([1., 2.**-60], [1., 2.**-60]),
    ([0., 1., 2.], [1., 3., 12.]),
    ([math.ulp(0.), 1.], [math.ulp(0.), sys.float_info.max]),
    ([sys.float_info.max, sys.float_info.max], [sys.float_info.max, sys.float_info.max]),
])
def test_every_corner_is_enclosed_tightly(lo, hi):
    result = posterior_box(lo, hi)
    columns = [[] for _ in lo]
    for corner in product(*zip(lo, hi, strict=True)):
        total = sum(map(Fraction, corner))
        for column, weight in zip(columns, corner, strict=True):
            column.append(Fraction(weight) / total)
    for lower, upper, values in zip(result['lower'], result['upper'], columns, strict=True):
        assert lower <= min(values) < math.nextafter(lower, math.inf)
        assert math.nextafter(upper, -math.inf) < max(values) <= upper


@pytest.mark.parametrize('lo,hi', [
    ([], []), ([0., 0.], [1., 1.]), ([1.], [0.]), ([-1., 2.], [1., 2.]),
    ([1.], [math.inf]), ([math.nan], [1.]), ([1.], [1., 2.]),
])
def test_box_keeps_the_positive_lower_mass_premise(lo, hi):
    with pytest.raises(Refusal):
        posterior_box(lo, hi)
