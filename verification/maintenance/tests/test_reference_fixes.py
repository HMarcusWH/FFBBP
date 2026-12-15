"""Numerical controls for R80 and the conditional R83/R84 scope.

Use a staged source edition, or set FFBBP_REFERENCE_ROOT to its root when
importing the maintenance package from a wheel with external research cases.
"""
from fractions import Fraction
import json
import math
import os
from pathlib import Path

from mpmath import iv
import pytest

from ffbbp import p1p2_r80_contract as contract, p1p2_r80_ref_a as a
from ffbbp_research_reference import (
    p1p2_r80_oracle_b as b,
    p1p2_r83_interval_count as scalar,
    p1p2_r84_mixture_bounds as mixture,
)


def case(prefix):
    root = Path(os.environ.get("FFBBP_REFERENCE_ROOT", Path(__file__).resolve().parents[3] / "runtime/source"))
    path, = (root / "research_cases").glob(prefix + "*.json")
    return json.loads(path.read_bytes())


def isolated_operator(gain, exposure, log_rate):
    data = case("R80_CASE_11")
    data["c"].update(field_gain=0, nuisance_gain=0, pair_log_rate_gain=0,
                     operator_gain=gain, exposure=exposure, log_rate=log_rate, count=0)
    data["o"].update(operator_mean=0, operator_sd=2.5)
    contract.validate(data)
    return data


@pytest.mark.parametrize("solve", [a.solve, b.solve], ids=["A", "B"])
@pytest.mark.parametrize("gain", [1e-8, -1e-8, 1e-165])
def test_small_nonzero_projection_retains_first_order_mean(solve, gain):
    result = solve(isolated_operator(gain, 3.0, 1.5))
    # For a zero count, the derivative of the tilted mean at b=0 is
    # -exposure * exp(log_rate) * Var(Q). Symmetry eliminates the quadratic term.
    slope = -3 * math.exp(1.5) * 2.5**2
    assert result["common_posterior_mean"][-1] / gain == pytest.approx(slope, abs=1e-10)
    assert result["common_posterior_covariance"][-1][-1] == pytest.approx(6.25, abs=1e-12)


@pytest.mark.parametrize("solve", [a.solve, b.solve], ids=["A", "B"])
def test_minimum_exposure_zero_count_is_finite(solve):
    data = isolated_operator(0., math.ulp(0.), -3.)
    result = solve(data)
    data["c"]["exposure"] = 0.
    assert result["log_evidence_density"] == solve(data)["log_evidence_density"]
    assert result["common_posterior_mean"][-1] == 0.


def scalar_case(limit):
    return scalar.integrate(mu=0., variance=.1, exposure=1., log_rate=0.,
                            field_offset=0., count=1, N=2048, dps=40,
                            max_normalized_width=limit)


def test_scalar_gate_checks_exact_width_and_preserves_caller_precision():
    precision = iv.dps
    result = scalar_case(1.)
    assert iv.dps == precision
    width = max(Fraction(result[k]["hi"]) - Fraction(result[k]["lo"])
                for k in ("normalized_t_mean", "normalized_t_variance"))
    assert float(width) < width
    with pytest.raises(scalar.Refusal, match="R83_CERTIFIED_WIDTH_OVER_GATE"):
        scalar_case(float(width))
    assert iv.dps == precision


def test_mixture_gate_includes_components_before_float_conversion():
    data = case("R84_R80_CASE_02_THREE")
    row = data["components"][0]
    row["precount_mass"] = {"lo": "1/1000000000", "hi": "2/1000000000"}
    row["mean_base"][0] = {"lo": "-0.01", "hi": "0"}
    result = mixture.propagate(data, maximum_width=1.)
    interval = result["components"][0]["common_mean"][0]
    width = Fraction(int(interval["upper"]) - int(interval["lower"]), int(interval["scale"]))
    assert float(width) < width <= result["max_output_width"]
    for limit in (1e-6, float(width)):
        with pytest.raises(mixture.Refusal, match="R84_MIXTURE_WIDTH_GATE"):
            mixture.propagate(data, maximum_width=limit)
    mixture.propagate(data, maximum_width=result["max_output_width"])
