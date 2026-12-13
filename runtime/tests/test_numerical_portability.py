"""Numerical controls and strict identity checks have independent outcomes."""
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('portability',Path(__file__).resolve().parents[1]/'regression/portability.py')
port=importlib.util.module_from_spec(spec)
spec.loader.exec_module(port)


class NumericalPortability(unittest.TestCase):
    def test_tilt_even_on_digest_mismatch(self):
        r=port.r83()
        self.assertEqual(len(r['components']),8)
        self.assertEqual(r['exact_pass'],all(x['same'] for x in r['components']))
        self.assertTrue(r['numerical_tilt_pass'])
        for x in r['components']:
            self.assertTrue(x['numerical_check']['inside_numerical_tolerance'])
            self.assertEqual(x['numerical_check']['tolerance'],1e-6)

    def test_d18_enclosure(self):
        self.assertTrue(port.d18()['both_inside_rational_bounds'])

    def test_s8e_decisions(self):
        s=port.s8e()
        self.assertEqual(s['abstentions'],56)
        self.assertFalse(s['decision_changes'])
        self.assertTrue(s['own_seals_valid'])
