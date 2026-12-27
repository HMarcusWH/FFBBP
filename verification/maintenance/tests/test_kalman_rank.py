"""Linearly dependent noiseless channels must never give a finite likelihood."""
import math

import numpy as np
import pytest

from ffbbp.common import NumericInconclusive
from ffbbp.kalman import filter_smooth


def test_singular_observation_inconsistent_with_exact_channel_copy():
    # The exact innovation [[22,66],[66,198]] has determinant zero. Some
    # LAPACK builds return a positive second Cholesky pivot and a finite solve.
    with pytest.raises(NumericInconclusive, match='innovation covariance'):
        filter_smooth([[0., 1.]], [[1.]], [[0.]], [[1.], [3.]],
                      np.zeros((2, 2)), [0.], [[22.]])


def test_singular_rts_prediction_needs_more_than_a_successful_solve():
    with pytest.raises(NumericInconclusive, match='RTS prediction covariance'):
        filter_smooth([[np.nan], [np.nan]], [[1., 0.], [3., 0.]], np.zeros((2, 2)),
                      [[1., 0.]], [[1.]], [1., 0.], np.diag([22., 1.]))


def test_resolved_nearby_observation_with_independent_noise_is_accepted():
    noise = 2.**-10
    answer = filter_smooth([[0., 1.]], [[1.]], [[0.]], [[1.], [3.]],
                           np.diag([0., noise]), [0.], [[22.]])
    expected = -.5 * (2 * math.log(2 * math.pi) + math.log(22 * noise) + 1 / noise)
    assert answer['log_evidence'] == pytest.approx(expected, rel=1e-9)
    assert answer['mean'][0, 0] == pytest.approx(0., abs=1e-9)


def test_independent_channels_with_very_different_units_keep_full_rank():
    units = np.diag([2.**-40, 2.**40])
    answer = filter_smooth([[2.**-40, 2.**40]], np.eye(2), np.eye(2), units,
                           np.zeros((2, 2)), [0., 0.], np.eye(2))
    np.testing.assert_array_equal(answer['mean'], [[1., 1.]])
    assert answer['log_evidence'] == pytest.approx(-math.log(2 * math.pi) - 1)
