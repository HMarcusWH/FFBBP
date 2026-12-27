"""Small posterior moments can survive a much larger innovation or prior."""
from fractions import Fraction

import numpy as np
import pytest

from ffbbp.common import NumericInconclusive
from ffbbp.kalman import filter_smooth


@pytest.mark.parametrize('power', (32, 54, 60, 120))
def test_exact_scalar_conditioning_at_both_ends_of_deterministic_step(power):
    prior = 2 ** power
    noise = Fraction(1, prior)
    expected = float(prior * noise / (1 + noise))
    variance = float(noise / (1 + noise))
    answer = filter_smooth([[np.nan], [0.]], [[1.]], [[0.]], [[1.]],
                           [[float(noise)]], [prior], [[1.]])
    np.testing.assert_array_equal(answer['filtered_mean'], [[prior], [expected]])
    np.testing.assert_array_equal(answer['mean'], [[expected], [expected]])
    np.testing.assert_allclose(answer['covariance'], [[[variance]], [[variance]]],
                               rtol=2e-15, atol=0)


def test_partial_observation_and_rotated_deterministic_step():
    rotation = [[0., -1.], [1., 0.]]
    y = [[np.nan, np.nan], [np.nan, 1.]]
    answer = filter_smooth(y, rotation, np.zeros((2, 2)), np.eye(2),
                           np.zeros((2, 2)), [2.**60, 4.], np.eye(2))
    np.testing.assert_array_equal(answer['mean'], [[1., 4.], [-4., 1.]])
    np.testing.assert_array_equal(answer['covariance'],
                                  [np.diag([0., 1.]), np.diag([1., 0.])])


def test_nonzero_process_noise_survives_exact_last_observation():
    noise = 2.**-60
    answer = filter_smooth([[np.nan], [0.]], [[1.]], [[noise]], [[1.]],
                           [[0.]], [2.**60], [[1.]])
    np.testing.assert_array_equal(answer['mean'], [[1.], [0.]])
    np.testing.assert_array_equal(answer['covariance'], [[[noise]], [[0.]]])


def test_coupled_channels_after_innovation_rounding():
    # The noiseless observation determines both state coordinates exactly.
    answer = filter_smooth([[2., 4.]], np.eye(2), np.eye(2), [[1., 1.], [1., -1.]],
                           np.zeros((2, 2)), [2.**60, 2.**60], np.eye(2))
    np.testing.assert_array_equal(answer['mean'], [[3., -1.]])


def test_singular_prediction_stays_inconclusive():
    with pytest.raises(NumericInconclusive, match='RTS'):
        filter_smooth([[np.nan], [np.nan]], [[0.]], [[0.]], [[1.]], [[1.]], [0.], [[1.]])
