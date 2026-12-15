"""Small and large finite object set distances must survive norm evaluation."""
import itertools
import math
import unittest

from ffbbp import Refusal
from ffbbp.metrics import gospa


class GospaScales(unittest.TestCase):
    def test_singleton_metric_is_clipped_euclidean_distance(self):
        for gap, cutoff, order in ((1e-200, 2., 2.), (1e200, 1e300, 1.), (1e200, 1e300, 2.), (3., 2., 2.)):
            with self.subTest(gap=gap):
                self.assertEqual(gospa([[0.]], [[gap]], cutoff, order), min(gap, cutoff))

    def test_very_large_coordinate_difference_is_clipped(self):
        self.assertEqual(gospa([[-1e308]], [[1e308]]), 2.)

    def test_empty_and_unequal_cardinalities(self):
        self.assertEqual(gospa([], [], cutoff=1e300), 0.)
        self.assertEqual(gospa([[1.], [2.]], [], cutoff=1e300), 1e300)
        self.assertEqual(gospa([[1.], [2.]], [], cutoff=1e-200), 1e-200)

    def test_assignment_power_underflow_fails_closed(self):
        with self.assertRaises(Refusal):
            gospa([[0.], [1.]], [[1e-200], [1.]])

    def test_assignment_against_explicit_permutations(self):
        a = [(0., 0.), (2., .1)]
        b = [(2.1, 0.), (-.25, .75), (4., 1.)]
        for order, cutoff, alpha in itertools.product((1., 2., 3.5), (.7, 3.), (.5, 2.)):
            penalty = cutoff**order * (len(b) - len(a)) / alpha
            target = min(sum(min(cutoff, math.dist(x, y))**order for x,y in zip(a, perm))
                         for perm in itertools.permutations(b, len(a)))
            expected = (penalty + target)**(1 / order)
            self.assertAlmostEqual(gospa(a, b, cutoff, order, alpha), expected)
            self.assertAlmostEqual(gospa(b, a, cutoff, order, alpha), expected)
