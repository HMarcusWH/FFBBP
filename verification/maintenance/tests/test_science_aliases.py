"""Structural alias checks, small prior weights, and exact decimal reporting."""
from dataclasses import replace
from fractions import Fraction
import math
import unittest

from ffbbp import Refusal
from ffbbp import e7_mechanism_reference as s1
from ffbbp import e7_s2_probe as s2
from ffbbp import e7_s3_calibration as s3
from ffbbp import e7_s7_real_interval as intervals
from ffbbp import e7_s7_observable_law as law
from ffbbp import e7_s8_h_temporal_envelope as temporal


class AliasControls(unittest.TestCase):
    def setUp(self):
        self.base = [dict(epoch=0, channels=[None, None])]
        self.probes = [dict(**self.base[0], physical_probes=[None, None], environment_probe=None)]

    def test_equal_likelihood_of_missing_history_is_insufficient(self):
        for param in ('nuisance_strength', 'latent_persistence'):
            bank = list(s1.default_bank())
            bank[6] = replace(bank[6], **{param: .5})
            first = [dict(epoch=0, channels=[1, 1]), dict(epoch=1, channels=[1, 1])]
            odds = [s1.forward_log_evidence(model, first) for model in bank[5:]]
            self.assertNotAlmostEqual(*odds)
            for compare, data in ((s1.compare_bank, self.base), (s2.compare_s2, self.probes)):
                with self.subTest(param=param, compare=compare.__name__), self.assertRaises(Refusal):
                    compare(data, bank=bank)

    def test_empty_bank_and_boolean_epoch_refused(self):
        with self.assertRaises(Refusal):
            s1.compare_bank(self.base, bank=[])
        with self.assertRaises(Refusal):
            s1.compare_bank([dict(epoch=False, channels=[None, None])])

    def test_extreme_prior_alias_odds_survive_posterior_underflow(self):
        tiny = math.ulp(0.)
        priors = [.2] * 5 + [tiny, 3 * tiny]
        base = [dict(epoch=i, channels=[0, 1]) for i in range(12)]
        probes = [dict(**r, physical_probes=[0, 1], environment_probe=1) for r in base]
        out = s1.compare_bank(base, priors=priors)
        self.assertEqual(out['structural_claims']['equivalent_alias_conditional_probability'], [.25, .75])
        out = s2.compare_s2(probes, priors=priors)
        self.assertEqual(out['alias_conditional_probabilities'], [.25, .75])

    def test_tiny_persistent_world_priors(self):
        grid = dict(probe_gains=(0., 1.), env_gains=(0., 1.),
                    probe_prior=(1., 1e-200), env_prior=(1., 1e-200))
        with self.assertRaises(Refusal):
            s3.calibration_grid(**grid)
        weights = s3.calibration_grid(**grid, log_weights=True)
        self.assertAlmostEqual(weights[-1][2], -400 * math.log(10))
        result = s3.compare_s3(self.probes, **grid)
        self.assertAlmostEqual(result['physical_field_class_probability'], 2 / 7)
        self.assertEqual(len(result['calibration_grid']), 4)

    def test_current_source_bindings(self):
        self.assertEqual(law.check_source_identity()['status'], 'PINNED_SOURCE_IDENTITY_PASS')
        self.assertIs(temporal.check_pinned_code(), True)

    def test_reported_decimal_endpoints_are_outward(self):
        for x in (Fraction(1, 3), Fraction(-1, 7), Fraction(2, 5), Fraction(0)):
            for digits in (6, 12, 17, 18):
                row = intervals.outward_decimal(x, digits)
                low, high = map(Fraction, (row['lower_decimal'], row['upper_decimal']))
                self.assertEqual((low, high), (Fraction(row['lower']), Fraction(row['upper'])))
                self.assertLessEqual(low, x)
                self.assertGreaterEqual(high, x)
