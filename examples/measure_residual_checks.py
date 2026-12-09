"""Exact finite illustrations for measure correspondence; not a native proof."""
from fractions import Fraction as F
import unittest


class MeasureResidualExamples(unittest.TestCase):
    def test_equal_density_versions(self):
        for k in range(1, 10):
            # Reference measure has mass at three atoms, one common null
            # observation cell, and a fourth reference-null atom.
            reference = [F(2), F(3), F(5), F(0)]
            probability = [F(k, 10), F(10-k, 10), F(0), F(0)]
            f = [probability[i]/reference[i] if reference[i] else F(7)
                 for i in range(4)]
            g = f[:3] + [F(11)]
            self.assertEqual([x*y for x,y in zip(reference, f)], probability)
            self.assertEqual([x*y for x,y in zip(reference, g)], probability)
            self.assertNotEqual(f[3], g[3])
            for i, p in enumerate(probability):
                if p > 0:
                    self.assertGreater(g[i], 0)
                    self.assertEqual(f[i]/g[i], 1)
                    self.assertEqual(F(7, 3)*f[i]/g[i], F(7, 3))

    def test_distinct_dirac_non_domination(self):
        for x in range(-4, 5):
            for y in range(-4, 5):
                if x != y:
                    p = {x: F(1)}
                    q = {y: F(1)}
                    self.assertEqual(p.get(x, F(0)), 1)
                    self.assertEqual(q.get(x, F(0)), 0)
                    self.assertEqual(p.get(y, F(0)), 0)
                    self.assertEqual(q.get(y, F(0)), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
