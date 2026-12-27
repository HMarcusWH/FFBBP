"""Distance and signature-uncertainty invariants independent of coordinate units."""
import math

import numpy as np
import pytest

from ffbbp import example_model
from ffbbp.geometry import SignatureMap, spatial_basis_model


@pytest.mark.parametrize('point', [-20., 20., 30.])
def test_saturated_transform_keeps_nonzero_propagated_variance(point):
    model = SignatureMap((0.,), (1.,), ((1.,),), (1.,), 1., 'train')
    _, covariance = model.transform([point], [[1.e34]])
    expected = 1.e34 / math.cosh(point)**4
    assert math.isclose(covariance[0, 0], expected, rel_tol=2e-15)


@pytest.mark.parametrize('unit', [1.e-200, 1.e200, 1.e308])
def test_spatial_basis_depends_only_on_scaled_distance(unit):
    base = example_model(D=3)
    model = spatial_basis_model(base, [[-unit], [0.], [unit]], [[unit]], lengthscale=unit)
    expected = [math.exp(-2), math.exp(-.5), 1.]
    np.testing.assert_allclose(model.field_response[:, 0, 0], expected, rtol=2e-15)
