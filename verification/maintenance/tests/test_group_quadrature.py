"""Normalize each quadrature row once at its original binary64 values."""
import math

from ffbbp import gaussian_group_bridge_reference as bridge


def test_single_normalizer_per_beta_row(monkeypatch):
    x, w = bridge.roots_jacobi(8, 2., 1.)
    expected = tuple(((float(xi)+1)/2, float(wi)/math.fsum(float(v) for v in w))
                     for xi, wi in zip(x, w))
    calls = []
    original = math.fsum

    def counted(values):
        calls.append(1)
        return original(values)

    monkeypatch.setattr(bridge, 'roots_jacobi', lambda *args: (x, w))
    monkeypatch.setattr(bridge.math, 'fsum', counted)
    assert bridge.independent_beta_nodes(2., 3., 8) == expected
    assert len(calls) == 1
