"""Exact finite checks for the abstract 12.45E correspondence.

These checks do not prove an almost-sure limit or simulate one.
"""
from fractions import Fraction as F
from itertools import product
import unittest


def word_moments(n, p):
    if n <= 0:
        raise ValueError("a positive sample size is required")
    total = mean = second = F(0)
    for word in product((False, True), repeat=n):
        k = sum(word)
        mass = p**k * (1-p)**(n-k)
        proportion = F(k, n)
        total += mass
        mean += mass * proportion
        second += mass * proportion**2
    return total, mean, second - mean**2


class StrongLawResidualChecks(unittest.TestCase):
    def test_exact_finite_proportion_moments(self):
        probabilities = [F(k, 8) for k in (0, 1, 2, 4, 6, 7, 8)]
        for p in probabilities:
            for n in range(1, 7):
                total, mean, variance = word_moments(n, p)
                self.assertEqual(total, 1)
                self.assertEqual(mean, p)
                self.assertEqual(variance, p*(1-p)/n)
        with self.assertRaises(ValueError):
            word_moments(0, F(1, 2))

    def test_fixed_bias_proximity(self):
        half = F(1, 2)
        for k in range(1, 65):
            t = F(1, 4*k)
            for side in (-1, 1):
                p = half + side*t
                # The arithmetic of a fixed limit neighborhood, not an
                # estimate of the probability or time of eventual entry.
                lo, hi = p-t/2, p+t/2
                self.assertTrue(F(1, 4) <= p <= F(3, 4))
                if side == 1:
                    self.assertGreater(lo, half)
                else:
                    self.assertLess(hi, half)

    def test_six_face_parity_laws(self):
        checked = 0
        for weights in product(range(5), repeat=6):
            if sum(weights) != 4:
                continue
            face_mass = [F(w, 4) for w in weights]
            # Index i represents face i+1, as in the Lean statement.
            indicators = [int((i+1) % 2 == 0) for i in range(6)]
            self.assertEqual(indicators, [0, 1, 0, 1, 0, 1])
            p = sum((m*x for m, x in zip(face_mass, indicators)), F(0))
            self.assertEqual(p, face_mass[1]+face_mass[3]+face_mass[5])
            total, mean, variance = word_moments(3, p)
            self.assertEqual(total, 1)
            self.assertEqual(mean, p)
            self.assertEqual(variance, p*(1-p)/3)
            checked += 1
        self.assertEqual(checked, 126)


if __name__ == "__main__":
    unittest.main(verbosity=2)
