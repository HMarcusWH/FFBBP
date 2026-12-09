"""Exact abstract probability fixtures for the 12.45A review candidate."""
from fractions import Fraction as F
import unittest


def law(rows):
    total = sum(weight for _, weight in rows)
    if total <= 0 or any(weight < 0 for _, weight in rows):
        raise ValueError("positive nonnegative mass required")
    out = {}
    for value, weight in rows:
        out[value] = out.get(value, F(0)) + F(weight, total)
    return {value: mass for value, mass in out.items() if mass}


def push(distribution, f):
    return law([(f(x), mass) for x, mass in distribution.items()])


def condition(distribution, event):
    return law([(x, mass) for x, mass in distribution.items() if event(x)])


def probability(distribution, event):
    return sum((mass for x, mass in distribution.items() if event(x)), F(0))


class ResidualFiniteChecks(unittest.TestCase):
    def test_hidden_mixtures(self):
        reduction = {"a": 0, "b": 0, "c": 1}
        transition = {"a": "a", "b": "c", "c": "c"}
        for a in range(7):
            for b in range(7):
                if a + b == 0:
                    continue
                initial = law([("a", a), ("b", b)])
                self.assertEqual(push(initial, reduction.__getitem__), {0: F(1)})
                next_law = push(initial, lambda x: reduction[transition[x]])
                self.assertEqual(next_law.get(0, F(0)), F(a, a+b))
                self.assertEqual(next_law.get(1, F(0)), F(b, a+b))
        low = law([("a", 1), ("b", 3)])
        high = law([("a", 3), ("b", 1)])
        self.assertEqual(push(low, reduction.__getitem__), push(high, reduction.__getitem__))
        self.assertNotEqual(push(low, lambda x: reduction[transition[x]]),
                            push(high, lambda x: reduction[transition[x]]))
        with self.assertRaises(ValueError):
            law([("a", 0), ("b", 0)])

    def test_misspecified_point(self):
        parameter = law([(F(9, 10), 1)])
        mean = sum(x*mass for x, mass in parameter.items())
        variance = sum((x-mean)**2*mass for x, mass in parameter.items())
        assumed = law([(False, 1), (True, 9)])
        hypothetical = law([(False, 5), (True, 5)])
        self.assertEqual(mean, assumed[True])
        self.assertEqual(mean, F(9, 10))
        self.assertEqual(variance, 0)
        self.assertEqual(hypothetical[True], F(1, 2))
        self.assertEqual(abs(mean-hypothetical[True]), F(2, 5))
        # Parameter variance is not Bernoulli observation variance.
        self.assertEqual(mean*(1-mean), F(9, 100))

    def test_conditioned_die(self):
        die = law([(x, 1) for x in range(1, 7)])
        kept = condition(die, lambda x: x != 1)
        self.assertEqual(probability(die, lambda x: x != 1), F(5, 6))
        self.assertEqual(probability(kept, lambda x: x == 2), F(1, 5))
        self.assertEqual(probability(kept, lambda x: x in (3, 4, 5, 6)), F(4, 5))
        self.assertEqual(probability(kept, lambda x: x == 1), 0)
        self.assertEqual(probability(kept, lambda x: x >= 2), 1)
        self.assertEqual(probability(kept, lambda x: x == 2 and x >= 3), 0)
        with self.assertRaises(ValueError):
            condition(die, lambda x: x == 7)


if __name__ == "__main__":
    unittest.main(verbosity=2)
