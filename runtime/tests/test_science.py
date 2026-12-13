"""Finite science, calibration, refusal and full deterministic replay checks."""
import unittest
from fractions import Fraction as Q
from itertools import chain, islice, product
from unittest.mock import patch

from ffbbp import advance_science as s, advance_science_design as d
from ffbbp.common import Refusal


class FiniteScience(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = s.fixture()
        cls.bank = {}
        for world in s.WORLDS:
            chain = s.detailed_chain(cls.model, world)
            reduced = s.reduce_chain(*chain, 'high_only')
            cls.bank[world] = s.history_distribution(*reduced, 'high_only')[0]

    def test_exact_or_refuse(self):
        for val in [1.0, True, 1, '1', Q(-1)]:
            with self.subTest(value=val), self.assertRaises(Refusal):
                s.check_law({'a': val}, ['a'])
        with self.assertRaises(Refusal):
            s.check_law({'a': Q(1)}, ['a', 'b'])
        with self.assertRaises(Refusal):
            s.check_law({'a': Q(1, 2)}, ['a'])

    def test_independent_slot_marginalization(self):
        model = self.model
        for z in (0, 1):
            # One field slot has detection p, the instrument marginalizes
            # over independent signs. Both full distributions coincide.
            field = s.conditional_marks(model, 'field', z)
            self.assertEqual(field, s.conditional_marks(model, 'sensor', z))
            self.assertNotEqual(field, s.conditional_marks(model, 'hybrid', z))
            marg = sum(v for marks, v in field.items() if marks[0] != 'absent')
            self.assertEqual(marg, Q(model['detection']['abstract_small'][z]))

    def test_unavailable_is_neither_empty_nor_censored_zero(self):
        field = self.bank['field']
        self.assertNotEqual(field[None, None, None], field[0, 0, 0])
        self.assertEqual(len(s.alphabet('all_scores')), 11)
        self.assertEqual(len(s.alphabet('high_only')), 5)
        self.assertEqual(s.observation(('low',) * 3, 'all_scores'), (0, 3))
        self.assertEqual(s.observation(('low',) * 3, 'high_only'), 0)
        self.assertIsNone(s.observation(None, 'high_only'))

    def test_missing_rival_and_bad_history_refuse(self):
        with self.assertRaises(Refusal):
            s.classes({k: p for k, p in self.bank.items() if k != 'sensor'}, 'high_only')
        for bad in ((False, 1, 0), (0, 0), ('1', 1, None), (0, 0, 4), ((0, 0), 0, 0)):
            with self.subTest(word=bad), self.assertRaises(Refusal):
                s.infer(self.bank, bad, 'high_only')
        with self.assertRaises(Refusal):
            s.infer(self.bank, (None, None, None), 'all_scores')
        with self.assertRaises(Refusal):
            s.alphabet('unknown')

    def test_unequal_alias_priors_and_structural_abstention(self):
        for word in [(3, 0, 1), (None, 2, None), (None,) * 3]:
            report = s.infer(self.bank, word, 'high_only')
            weights = report['model_mass']
            self.assertEqual(sum(weights.values()), 1)
            self.assertEqual(weights['field'], 3 * weights['sensor'])
            self.assertEqual(report['class_mass']['field+sensor'], weights['field'] + weights['sensor'])
            self.assertEqual(report['field_identification'], 'ABSTAIN_ALIAS')

    def test_alias_and_near_alias_have_distinct_exact_bounds(self):
        field = self.bank['field']
        alias = s.compare_laws(field, self.bank['sensor'], 'high_only')
        self.assertEqual(alias['tv'], 0)
        self.assertEqual(alias['equal_prior_binary_error'], Q(1, 2))
        self.assertEqual(alias['optimal_randomized_power'], Q(1, 20))
        near = s.compare_laws(field, self.bank['common_nuisance'], 'high_only')
        self.assertGreater(near['tv'], 0)
        self.assertLess(near['tv'], Q(3, 1000))
        self.assertLess(near['optimal_randomized_power'], near['sensitivity_ceiling_at_5pct_fpr'])

    def test_power_bound_handles_zero_support_and_partial_atom(self):
        space = tuple(product(s.alphabet('high_only'), repeat=3))
        a, b = [dict.fromkeys(space, Q(0)) for _ in range(2)]
        a[space[0]] = b[space[1]] = Q(1)
        disjoint = s.compare_laws(a, b, 'high_only')
        self.assertEqual(disjoint['tv'], 1)
        self.assertEqual(disjoint['optimal_randomized_power'], 1)
        a[space[0]] = a[space[1]] = Q(1, 2)
        partial = s.compare_laws(a, b, 'high_only')
        self.assertEqual(partial['optimal_randomized_power'], Q(21, 40))

    def test_intertwining_intervention_and_observation_refusals(self):
        initial, kernel = s.detailed_chain(self.model, 'field')
        for mode, count in zip(s.MODES, (22, 10)):
            pi, reduced = s.reduce_chain(initial, kernel, mode)
            self.assertEqual(len(reduced), count)
            self.assertEqual(sum(pi.values()), 1)
            self.assertEqual(s.rejection_controls(kernel, mode),
                             {'forget_driver': ['transition'], 'forget_marks': ['observation'],
                              'origin_flip': ['transition']})
        modified = dict(kernel)
        modified[(0, ('high', 'low', 'low'))] = kernel[(1, ('high', 'low', 'low'))]
        with self.assertRaises(Refusal):
            s.reduce_chain(initial, modified, 'all_scores')

    def test_conditioned_terminal_brier_comparison(self):
        scores = s.brier(self.bank, 'high_only')
        self.assertGreater(scores['gain']['lower_ticks'], 0)
        self.assertLess(scores['mixture']['upper_ticks'], scores['independent']['lower_ticks'])
        self.assertLessEqual(scores['gain']['upper_ticks'] - scores['gain']['lower_ticks'], 1)


class ClusterProtocol(unittest.TestCase):
    def test_radius_requires_independent_clusters(self):
        r = d.concentration_check()
        self.assertEqual(r['simultaneous_means'], 84)
        self.assertEqual(r['exponential_argument'], 9)
        self.assertLessEqual(r['family_error_bound'], d.ALPHA)
        with self.assertRaises(Refusal):
            d.concentration_check(d.N // d.REPLICAS)
        with self.assertRaises(Refusal):
            d.concentration_check(d.N * d.REPLICAS)

    def test_partial_extended_duplicate_switched_and_altered_panels_refused(self):
        sample = next(d.panel(0))
        for rows in [islice(d.panel(0), 2), chain(d.panel(0), [sample]),
                     [sample, sample], [next(d.panel(1))],
                     [((0, 0), (0, 0, 1), 0)], [((0, 0), (True,) * 3, 0)],
                     [((0, 0), (0,) * 3, 45)], [((0, False), (0,) * 3, 1)]]:
            with self.assertRaises(Refusal):
                d.summarize(rows, 0, 1)
        with self.assertRaises(Refusal):
            d.summarize(d.panel(0), 0, 0.1)

    def test_calibrated_control_replays(self):
        oracle = d.assessment('oracle')
        self.assertTrue(all(oracle['criteria'].values()))
        self.assertGreater(oracle['sensitivity_lower'], Q(4, 5))
        self.assertLess(oracle['false_alarm_upper'], Q(1, 5))
        for row in oracle['strata']:
            self.assertEqual(row['rows'], d.REPLICAS * d.N)
            self.assertEqual(row['effective_n'], d.N)
            self.assertEqual(sum(row['pit_bins']), 1)

    def test_full_set_cannot_win_with_perfect_coverage(self):
        vacuous = d.assessment('vacuous')
        self.assertTrue(all(s['coverage'] == 1 for s in vacuous['strata']))
        self.assertFalse(vacuous['criteria']['sharpness'])
        self.assertFalse(vacuous['criteria']['gain'])
        self.assertEqual(vacuous['result'], 'CONTROL_FAIL')
        reversed_control = d.assessment('reversed')
        self.assertFalse(reversed_control['criteria']['false_alarm'])
        self.assertFalse(reversed_control['criteria']['pit'])
        self.assertTrue(reversed_control['criteria']['sharpness'])

    def test_zero_denominator_uncertainty_is_not_success(self):
        with self.assertRaises(Refusal):
            d.conditional_rates([{'positive_rate': Q(), 'posterior': Q(1, 10)}] * 2)

    def test_design_and_source_lock(self):
        self.assertEqual((d.RECORDS / 'science_design.json').read_bytes(), d.serialized(d.design()))
        with patch.object(d, 'N', d.N + 1), self.assertRaises(Refusal):
            d.run()
        with patch.object(s, 'FIXTURE', d.RECORDS / 'science_design.json'), self.assertRaises(Refusal):
            s.fixture()

    def test_exhaustive_native_and_receipt_replay(self):
        result = d.run()
        self.assertEqual(d.serialized(result), (d.RECORDS / 'science_receipt.json').read_bytes())
        self.assertFalse(result['population_claim'] or result['causal_claim'] or result['independent_study'])
        for mode, n in zip(s.MODES, [1331, 125]):
            row = result['finite'][mode]
            self.assertEqual(row['native_histories_checked'], n)
            self.assertEqual(row['class_decision_word_counts'], {'ABSTAIN_THRESHOLD': n})
            self.assertEqual(row['field_identification'], 'ABSTAIN_ALIAS_ON_EVERY_WORD')


if __name__ == '__main__':
    unittest.main()


class MatchedForecastTests(unittest.TestCase):
    def test_matched_controls_and_stress(self):
        from fractions import Fraction
        result=s.run_finite()
        for mode, prefixes in (('all_scores',121),('high_only',25)):
            r=result[mode]['forecast_controls']
            self.assertEqual(list(r['prefix_counts'].values()),[1,1,4,25,prefixes])
            self.assertEqual(r['shift_to_independent']['0'],r['expected_loss']['mixture'])
            independent=r['expected_loss']['independent']
            self.assertEqual(r['shift_to_independent']['1'],independent)
            self.assertGreater(independent['complete'], independent['independent'])
            self.assertEqual(r['expected_loss']['field'],r['expected_loss']['sensor'])
            self.assertEqual(r['gain_share']['complete'],1)
            ctrl=result[mode]['hypothetical_channel']
            self.assertFalse(ctrl['physical_identification'] or ctrl['changes_field_decisions'])
            self.assertEqual(ctrl['scenarios'][0]['power_at_fixed_size'],Fraction(1,20))
            self.assertEqual(ctrl['scenarios'][-1]['power_at_fixed_size'],Fraction(3,20))
        shares=result['all_scores']['forecast_controls']['gain_share']
        self.assertAlmostEqual(float(shares['availability']),.9773401693890797)
        self.assertAlmostEqual(float(shares['matched_rate']),.8125859805049889)
