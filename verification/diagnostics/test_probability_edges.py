"""Analytic checks for the general U07 API outside the frozen journal profile."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "runtime" / "source"))
from ffbbp.common import NumericInconclusive, Refusal
from ffbbp.u07_count_laws import CountFactor, cox_count_moments, log_count_interval
from ffbbp.u07_joint_reference import COModel, solve
from ffbbp.u07_operator_laws import OperatorFactor, student_log_interval


def t5_from_zero(width):
    """Integral of the standard t5 density, with positive terms for width > 0."""
    u = width / math.sqrt(5)
    d = 1 + u*u
    return (math.atan(u) + u/d + 2*u/(3*d*d)) / math.pi


class ProbabilityEdges(unittest.TestCase):
    def assert_mass(self, log_mass, reference):
        # An absolute probability tolerance would let zero pass on this grid.
        self.assertTrue(math.isfinite(log_mass))
        self.assertAlmostEqual(math.exp(log_mass) / reference, 1., delta=5e-13)

    def test_small_scalar_probabilities(self):
        for power in range(6, 20):
            for multiplier in (5, 3, 2, 1):
                value = float(f"{multiplier}e-{power}")
                with self.subTest(law="NB", mean=value):
                    q = value / (2 + value)
                    self.assert_mass(log_count_interval(2, None, value, 2.), q*q*(3-2*q))
                with self.subTest(law="t5", width=value):
                    self.assert_mass(student_log_interval(0., value, 0., 1., 5.),
                                     t5_from_zero(value))

    def test_integrated_negative_binomial_tail(self):
        variance = 1e-6
        for exposure in (3e-16, 1e-8):
            with self.subTest(exposure=exposure):
                factor = CountFactor("x", 0, 0, "A", exposure=exposure, lower=2, upper=None)
                model = COModel((0.,), ((variance,),), ("x",), (factor,))
                summary = solve(model)["numerical_summary"]
                # For mean u >= 0, subtract 3u²/4 - u³ from u²(6+u)/(2+u)³.
                # The remainder u⁴(15/2 + 21u/4 + u²)/(2+u)³ lies in [0,15u⁴/16].
                def moment(k):
                    return exposure**k * math.exp(k*k*variance/2)

                lower = .75 * moment(2) - moment(3)
                upper = lower + 15 * moment(4) / 16
                self.assert_mass(summary["log_evidence_estimate"], lower)
                self.assert_mass(summary["log_evidence_estimate"], upper)
                # E[X u^k] = k Var(X) E[u^k]. Cauchy-Schwarz bounds the
                # omitted numerator by 15 sqrt(Var(X) E[u^8])/16.
                mean = variance * (1.5 * moment(2) - 3 * moment(3)) / lower
                self.assertAlmostEqual(summary["posterior_mean_estimate"][0], mean, delta=2e-15)

    def test_integrated_t5_interval(self):
        for width in (1e-16, 1e-8):
            with self.subTest(width=width):
                factor = OperatorFactor("y", 0, (0.,), ((0.,),), event="INTERVAL",
                                        reading=None, lower=0., upper=width)
                model = COModel((0.,), ((1.,),), ("x",), (factor,))
                result = solve(model)
                self.assert_mass(result["numerical_summary"]["log_evidence_estimate"],
                                 t5_from_zero(width))
                self.assertFalse(result["scope"]["certified_total_error"])

    def test_geometric_tail_and_underflow(self):
        # Shape one has the geometric survival law q**lo.
        for mean in (1e-16, .01, .1, 20.):
            self.assert_mass(log_count_interval(7, None, mean, 1.), (mean/(1+mean))**7)
        self.assertEqual(log_count_interval(2, None, 0., 2.), -math.inf)
        self.assertEqual(log_count_interval(1, None, 5e-324, 2.), math.log(5e-324))
        with self.assertRaises(NumericInconclusive):
            log_count_interval(2, None, 1e-160, 2.)

    def test_narrow_cauchy_intervals_across_locations_and_scales(self):
        # Use the arctangent subtraction identity and preserve endpoint width.
        for low, high in ((1., math.nextafter(1., 2.)), (-3., -3.+1e-11),
                          (.5-1e-10, .5+1e-10), (1e8, 1e8+1)):
            with self.subTest(low=low, high=high):
                location, scale = .5, .75
                mass = math.atan2((high-low)*scale,
                                  scale**2 + (low-location)*(high-location)) / math.pi
                self.assert_mass(student_log_interval(low, high, location, scale, 1.), mass)

    def test_cox_rejects_invalid_covariances(self):
        # The 3D example has nonnegative principal minors of order one and two.
        for covariance in ([[-1e-12]], [[1e-13, 1e-12], [1e-12, 1e-13]],
                           [[1., 0.], [1e-13, 1.]],
                           [[1., -.75, -.75], [-.75, 1., -.75], [-.75, -.75, 1.]]):
            with self.subTest(covariance=covariance), self.assertRaises(Refusal):
                n = len(covariance)
                cox_count_moments([30.]*n, covariance, [1.]*n)

    def test_cox_singular_covariance_and_zero_effort(self):
        means, cov = cox_count_moments([0.]*3, [[.5]*3 for _ in range(3)], [1., 2., 0.])
        self.assertEqual(means[2], 0.)
        for i in range(3):
            for j in range(3):
                expected = means[i]*means[j]*math.expm1(.5) + (means[i] if i == j else 0.)
                self.assertAlmostEqual(cov[i, j], expected, delta=1e-14)


if __name__ == "__main__":
    unittest.main()
