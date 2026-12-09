"""Exact scalar and finite-coin checks for Batch 12.45C."""
from fractions import Fraction as F
import unittest


class RealResidualChecks(unittest.TestCase):
    def test_absolute_half_gap(self):
        grid = [F(i, 8) for i in range(-4, 13)]
        for p in grid:
            for q in grid:
                for r in grid:
                    self.assertLessEqual(abs(p-q), abs(r-p)+abs(r-q))
                    self.assertGreaterEqual(max(abs(r-p), abs(r-q)), abs(p-q)/2)

    def test_midpoint_attainment(self):
        grid = [F(i, 8) for i in range(-4, 13)]
        for p in grid:
            for q in grid:
                m = (p+q)/2
                self.assertEqual(abs(m-p), abs(p-q)/2)
                self.assertEqual(abs(m-q), abs(p-q)/2)

    def test_fair_coin_log_arguments(self):
        p, a, b = F(1, 2), F(3, 5), F(4, 5)
        pa = (p/a) * ((1-p)/(1-a))
        pb = (p/b) * ((1-p)/(1-b))
        lr = (a/b) * ((1-a)/(1-b))
        self.assertEqual(pa, F(25, 24))
        self.assertEqual(pb, F(25, 16))
        self.assertEqual(pb/pa, lr)
        self.assertEqual(lr, F(3, 2))
        self.assertGreater(pb, pa)
        self.assertGreater(pa, 1)
        self.assertGreater(pb, 1)
        self.assertEqual(abs(p-a), F(1, 10))
        self.assertEqual(abs(p-b), F(3, 10))


if __name__ == "__main__":
    unittest.main(verbosity=2)
