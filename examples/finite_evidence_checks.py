"""Exact finite checks for the G70 and G75 written information identities."""

from fractions import Fraction
from itertools import product
from math import prod
import unittest


def positive_tables(shape, largest_weight):
    coordinates = list(product(*(range(length) for length in shape)))
    for weights in product(range(largest_weight + 1), repeat=len(coordinates)):
        table = {point: weight for point, weight in zip(coordinates, weights) if weight}
        if table:
            yield table


def marginal(table, *axes):
    result = {}
    for point, weight in table.items():
        label = tuple(point[i] for i in axes)
        result[label] = result.get(label, 0) + weight
    return result


def information_product(table):
    """exp(N I(H;Y)) for a positive-mass two-way count table."""
    total = sum(table.values())
    row = marginal(table, 0)
    col = marginal(table, 1)
    return prod(Fraction(n * total, row[h,] * col[y,]) ** n
                for (h, y), n in table.items())


def entropy_product(counts):
    total = sum(counts.values())
    return prod(Fraction(total, n) ** n for n in counts.values())


def conditional_entropy_product(table):
    col = marginal(table, 1)
    return prod(Fraction(col[y,], n) ** n for (_, y), n in table.items())


def expected_posterior_kl_product(table):
    total = sum(table.values())
    row = marginal(table, 0)
    col = marginal(table, 1)
    result = Fraction(1)
    for (h, y), n in table.items():
        posterior = Fraction(n, col[y,])
        prior = Fraction(row[h,], total)
        result *= (posterior / prior) ** n
    return result


def conditional_information_product(triples):
    """exp(N I(H;Z|Y)) from the conditional joint and its two marginals."""
    xy = marginal(triples, 0, 1)
    yz = marginal(triples, 1, 2)
    y_mass = marginal(triples, 1)
    return prod(Fraction(n * y_mass[y,], xy[h, y] * yz[y, z]) ** n
                for (h, y, z), n in triples.items())


def pair_observations(triples):
    return {(h, (y, z)): n for (h, y, z), n in triples.items()}


class FiniteInformationTests(unittest.TestCase):
    def test_posterior_odds_and_common_laws(self):
        laws = [pair for pair in product(range(3), repeat=2) if sum(pair)]
        cases = 0
        for a, b in product(laws, repeat=2):
            for p, q in product(range(1, 4), repeat=2):
                for y in range(2):
                    left = Fraction(a[y], sum(a))
                    right = Fraction(b[y], sum(b))
                    if not left or not right:
                        continue
                    evidence = p * left + q * right
                    odds = (p * left / evidence) / (q * right / evidence)
                    self.assertEqual(odds, Fraction(p, q) * left / right)
                    if all(a[i] * sum(b) == b[i] * sum(a) for i in range(2)):
                        self.assertEqual(odds, Fraction(p, q))
                    cases += 1
        self.assertEqual(cases, 648)

    def test_information_and_independence(self):
        cases = 0
        for table in positive_tables((2, 3), 2):
            total = sum(table.values())
            rows = marginal(table, 0)
            cols = marginal(table, 1)
            information = information_product(table)
            entropy_drop = entropy_product(rows) / conditional_entropy_product(table)
            self.assertEqual(information, entropy_drop)
            self.assertEqual(information, expected_posterior_kl_product(table))
            self.assertGreaterEqual(information, 1)
            independent = all(table.get((h, y), 0) * total ==
                              rows.get((h,), 0) * cols.get((y,), 0)
                              for h, y in product(range(2), range(3)))
            self.assertEqual(information == 1, independent)
            cases += 1
        self.assertEqual(cases, 728)

    def test_entropy_can_rise_at_one_observation(self):
        # Rows total nine and one. At observation zero the posterior is uniform.
        table = {(0, 0): 1, (0, 1): 8, (1, 0): 1}
        rows = marginal(table, 0)
        posterior = {h: n for (h, y), n in table.items() if y == 0}
        self.assertGreater(entropy_product(posterior) ** sum(rows.values()),
                           entropy_product(rows) ** sum(posterior.values()))
        self.assertGreater(information_product(table), 1)

    def test_chain_rule(self):
        cases = 0
        for table in positive_tables((2, 2, 2), 2):
            joint = information_product(pair_observations(table))
            first = information_product(marginal(table, 0, 1))
            conditional = conditional_information_product(table)
            self.assertEqual(joint, first * conditional)
            self.assertGreaterEqual(conditional, 1)
            row = marginal(table, 0)
            first_masses = marginal(table, 0, 1)
            for y, z in product(range(2), repeat=2):
                a = table.get((0, y, z), 0)
                b = table.get((1, y, z), 0)
                if a and b:
                    ay, by = first_masses[0, y], first_masses[1, y]
                    joint_bf = Fraction(a, row[0,]) / Fraction(b, row[1,])
                    first_bf = Fraction(ay, row[0,]) / Fraction(by, row[1,])
                    next_bf = Fraction(a, ay) / Fraction(b, by)
                    self.assertEqual(joint_bf, first_bf * next_bf)
            cases += 1
        self.assertEqual(cases, 6560)

    def test_deterministic_copy(self):
        cases = 0
        for table in positive_tables((2, 3), 2):
            before = information_product(table)
            for copy_map in product(range(2), repeat=3):
                triples = {(h, y, copy_map[y]): n for (h, y), n in table.items()}
                self.assertEqual(conditional_information_product(triples), 1)
                self.assertEqual(information_product(pair_observations(triples)), before)
                for (h, y), n in table.items():
                    conditional_copy = Fraction(triples[h, y, copy_map[y]], n)
                    self.assertEqual(conditional_copy, 1)
                    self.assertEqual(triples.get((h, y, 1 - copy_map[y]), 0), 0)
                cases += 1
        self.assertEqual(cases, 5824)


if __name__ == '__main__':
    unittest.main(verbosity=2)
