import math
import unittest
from unittest.mock import patch

from ffbbp.advance_hermite import (ORDERS, gaussian_moments, hermite, jacobi_moments,
                                   remainder_moments, verify_moments, verify_witness, witness)
from scripts.advance_hermite import run


class HermiteProof(unittest.TestCase):
    def test_small_witnesses(self):
        self.assertEqual(hermite(4), (3, 0, -6, 0, 1))
        self.assertEqual(jacobi_moments(1), (1, 0, 0))
        self.assertEqual(jacobi_moments(2), (1, 0, 1, 0, 1))
        self.assertEqual(jacobi_moments(3), (1, 0, 1, 0, 3, 0, 9))

    def test_each_campaign_order(self):
        for q in ORDERS:
            m = jacobi_moments(q)
            self.assertEqual(m, remainder_moments(q))
            self.assertEqual(m[:-1], gaussian_moments(q)[:-1])
            exact = math.factorial(2*q)//(2**q * math.factorial(q))
            self.assertEqual(exact-m[-1], math.factorial(q))
            self.assertTrue(verify_witness(witness(q)))

    def test_campaign_binding(self):
        report = run()
        self.assertEqual(report['checked_moments_including_first_deficits'], 766)
        pairs = [(r['dimension'], *r['orders']) for r in report['cases']]
        self.assertEqual(pairs, [(1,48,72)]*8+[(1,80,120)]+[(2,24,36)]*2)
        self.assertFalse(report['floating_nodes_verified'])
        self.assertFalse(report['nonlinear_error_bound'])

    def test_wrong_rule_rejected(self):
        for degree in (0, 1, 2, 47, 48):
            changed = list(jacobi_moments(24))
            changed[degree] += 1
            with self.assertRaises(ValueError):
                verify_moments(24, changed)
        with self.assertRaises(ValueError):
            verify_moments(3, gaussian_moments(3))
        with self.assertRaises(ValueError):
            verify_moments(2, [1,0,1,0,5])
        with self.assertRaises(ValueError):
            verify_moments(2, [True,0,1,0,1])
        with self.assertRaises(ValueError):
            verify_moments(2, [1.,0,1,0,1])

    def test_mutated_evidence(self):
        w = witness(36)
        for key, v in [('order',24),('gaussian_minus_rule','-1'),('moments_sha256','0'*64),
                       ('last_matched_degree',72),('floating_nodes_verified',True)]:
            with self.assertRaises(ValueError):
                verify_witness({**w, key:v})
        with patch('ffbbp.advance_hermite.remainder_moments', return_value=gaussian_moments(3)):
            with self.assertRaises(ArithmeticError):
                witness(3)

    def test_invalid_budget(self):
        for q in (True, 0, -1, 3., 161, '72'):
            with self.assertRaises(ValueError):
                witness(q)
