"""Exact abstract correspondence fixtures; not a native Lean replay."""
from fractions import Fraction as F
import unittest


def project(law, n):
    out = {}
    for word, mass in law.items():
        key = word[:n]
        out[key] = out.get(key, F(0)) + mass
    return out


def coin(p):
    return {False: 1 - p, True: p}


def tv(p, q):
    return sum(abs(p[b] - q[b]) for b in (False, True)) / 2


def label(p):
    return (p > F(1, 2)) - (p < F(1, 2))


class StructuralCorrespondenceChecks(unittest.TestCase):
    def test_single_prefix(self):
        a = {(0, 0, 0): F(1, 4), (0, 1, 1): F(1, 4), (1, 0, 0): F(1, 2)}
        b = {(0, 0, 1): F(1, 4), (0, 1, 0): F(1, 4), (1, 0, 1): F(1, 2)}
        self.assertNotEqual(a, b)
        self.assertEqual(project(a, 2), project(b, 2))
        for m in range(3):
            self.assertEqual(project(project(a, 2), m), project(a, m))
            self.assertEqual(project(a, m), project(b, m))
        self.assertEqual(project(a, 0), {(): F(1)})

    def test_common_randomized_rule(self):
        for k in range(9):
            weights = [F(k, 8), 1 - F(k, 8)]
            for i in range(9):
                for j in range(9):
                    rule = [F(i, 8), F(j, 8)]
                    r = sum(p * s for p, s in zip(weights, rule))
                    other = sum(p * (1 - s) for p, s in zip(weights, rule))
                    self.assertTrue(0 <= r <= 1)
                    self.assertEqual(other, 1 - r)
                    self.assertEqual(r + other, 1)
                    self.assertGreaterEqual(max(r, other), F(1, 2))
                    self.assertEqual(max(r, other) == F(1, 2), r == F(1, 2))
        self.assertEqual(max(F(1, 2), F(1, 2)), F(1, 2))

    def test_boundary_extensions(self):
        fair = F(1, 2)
        self.assertEqual(coin(fair - 0), coin(fair + 0))
        self.assertNotEqual(-1, 1)
        self.assertEqual(label(fair), 0)
        for n in range(1, 65):
            eps = F(1, n)
            t = min(eps / 2, F(1, 4))
            for side in (-1, 1):
                p = fair + side * t
                self.assertTrue(F(1, 4) <= p <= F(3, 4))
                self.assertEqual(sum(coin(p).values()), 1)
                self.assertEqual(tv(coin(p), coin(fair)), t)
                self.assertLess(t, eps)
                self.assertEqual(label(p), side)
                self.assertNotEqual(coin(p), coin(fair))


if __name__ == "__main__":
    unittest.main(verbosity=2)
