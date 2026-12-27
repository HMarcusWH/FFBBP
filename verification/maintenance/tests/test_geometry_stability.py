"""Distance ranking and covariance propagation at the binary64 boundary."""
import numpy as np
import pytest

from ffbbp.common import NumericInconclusive
from ffbbp.geometry import SignatureMap, fit_signatures, similarity_graph
from ffbbp.observations import checked_psd


@pytest.mark.parametrize('points', ([[1e308], [5e307], [9e307]], [[0.], [1e-300], [2e-300]]))
def test_no_edges_with_unrepresentable_squared_distance(points):
    with pytest.raises(NumericInconclusive, match='squared signature distance'):
        similarity_graph(points, 1)


def test_overflow_of_unselected_distances_does_not_spoil_neighbours():
    points = [[-1e308, 0.], [1e308, 0.], [-1e308, 1.], [1e308, 3.]]
    edges = similarity_graph(points, 1)
    assert [edge['target'] for edge in edges] == [2, 3, 0, 1]
    assert [edge['distance_squared'] for edge in edges] == [1., 9., 1., 9.]


def test_coincident_points_win_over_positive_underflow_and_keep_stable_ties():
    edges = similarity_graph([[0.], [1e-300], [0.], [1e-300], [0.]], 1)
    assert [edge['target'] for edge in edges] == [2, 3, 0, 1, 0]
    assert all(edge['distance_squared'] == 0 and edge['weight'] == 1 for edge in edges)


def test_transformed_covariance_passes_the_same_admission_rule():
    signature = fit_signatures([{'partition':'TRAIN', 'record_id':i, 'features':[i, i*i]}
                                for i in range(5)])
    for covariance in (np.eye(2), np.ones((2, 2))):
        try:
            _, result = signature.transform([.2, .3], covariance)
        except NumericInconclusive as error:
            # SVD and multiplication rounding depend on the linked LAPACK/BLAS.
            assert np.array_equal(covariance, np.ones((2, 2)))
            assert 'indefinite transformed signature covariance' in str(error)
        else:
            checked_psd(result, 'round trip')
            np.testing.assert_array_equal(result, result.T)


def test_no_noise_added_to_force_a_rounded_singular_transform_positive():
    # For rank-one [1, .7]^T[1, .7], the lower diagonal rounds downward.
    signature = SignatureMap((0., 0.), (1., 1.), ((1., 0.), (.7, 0.)),
                             (1., 1.), 5., 'train')
    with pytest.raises(NumericInconclusive, match='indefinite'):
        signature.transform([0., 0.], np.eye(2))
