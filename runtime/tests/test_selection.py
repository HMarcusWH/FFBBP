"""Private development policy, finite-reference parity and refusal tests."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
from unittest.mock import patch

import numpy as np

from ffbbp.advance_dynamic import Kernel, LAW, demo_model, infer, synthetic_epoch
from ffbbp.advance_selection import (METRICS, SCHEMA, choose_sampler, designs,
                                     environment, infer_selected)
from ffbbp.common import BudgetExceeded, NumericInconclusive, Refusal, digest
from ffbbp_research_reference.advance_dynamic_oracle import batch_reference
from scripts.advance_selection_study import budgets, calibrate, finite_reference, fixtures, stats


class SamplerPolicy(unittest.TestCase):
    def setUp(self):
        self.model = demo_model(continuous=False)
        self.eps = fixtures()['held_out']['gap']
        cal = fixtures()['calibration']
        self.profile = dict(schema=SCHEMA, environment=environment(),
            calibration_ids=[digest(v) for v in cal.values()],
            designs_sha256=digest(designs()), seeds_per_case=8,
            model_sha256=digest([LAW, self.model, Kernel()]),
            estimates={label: dict(p95_seconds=seconds, peak_traced_bytes=peak,
                                   p95_error=dict.fromkeys(METRICS, err))
                       for label, seconds, peak, err in (
                           ('graph_default', .4, 800000, .09),
                           ('bootstrap_512', .3, 1400000, .08),
                           ('bootstrap_1024', .6, 3000000, .04))})
        self.options = dict(profile=self.profile, expected_digest=digest(self.profile),
                            **budgets()['standard'])

    def choose(self, **kw):
        return choose_sampler(self.model, self.eps, **(self.options | kw))

    def test_budget_changes_route(self):
        self.assertEqual(self.choose()['design'], 'bootstrap_1024')
        self.assertEqual(self.choose(max_peak_bytes=800000)['design'], 'graph_default')
        self.assertEqual(self.choose(max_p95_seconds=.3)['design'], 'bootstrap_512')
        self.assertEqual(self.choose(max_evaluations=2048)['design'], 'bootstrap_512')
        self.assertEqual(self.choose(max_peak_bytes=1400000)['target_evaluations'], 2048)
        self.assertEqual(self.choose(profile=json.loads(json.dumps(self.profile))), self.choose())

    def test_full_dispatch_is_reproducible_and_retains_default(self):
        req = self.options | dict(max_peak_bytes=800000)
        selected = infer_selected(self.model, list(self.eps), seed=42, **req)
        self.assertEqual(selected['result'], infer(self.model, self.eps, seed=42, max_evaluations=4096))
        self.assertEqual(selected['decision']['design'], 'graph_default')
        self.assertEqual(selected['result']['release'], 'DENY_FULL_RELEASE')
        self.assertFalse(selected['decision']['certified_error'])

    def test_no_retry_or_downgrade(self):
        with patch('ffbbp.advance_selection.infer', side_effect=NumericInconclusive('stop')) as fn:
            with self.assertRaises(NumericInconclusive):
                infer_selected(self.model, self.eps, seed=2, **self.options)
            fn.assert_called_once()
            self.assertEqual(fn.call_args.kwargs['particles'], 1024)
        for kw in (dict(max_peak_bytes=799999), dict(max_evaluations=2047),
                   dict(max_p95_seconds=.29), dict(max_errors=dict.fromkeys(METRICS, .01))):
            with self.assertRaises(BudgetExceeded):
                self.choose(**kw)

    def test_invalid_budget(self):
        for kw in (dict(max_peak_bytes=True), dict(max_evaluations=4096.),
                   dict(max_p95_seconds=float('nan')), dict(max_errors={}),
                   dict(max_errors=dict.fromkeys(METRICS, True)),
                   dict(max_errors=dict.fromkeys(METRICS, float('inf'))),
                   dict(max_errors=dict.fromkeys(METRICS, 10**400)),
                   dict(max_errors=dict.fromkeys(METRICS, 0.))):
            with self.assertRaises(Refusal):
                self.choose(**kw)

    def test_profile_binding_and_shape(self):
        for key, value in (('schema', 'legacy'), ('environment', {}), ('model_sha256', 'fake'),
                           ('designs_sha256', 'unsupported'), ('calibration_ids', ['a'*64]*2),
                           ('estimates', {}), ('seeds_per_case', 7)):
            bad = self.profile | {key: value}
            with self.assertRaises(Refusal):
                self.choose(profile=bad, expected_digest=digest(bad))
        for value in (None, -1, True, 0):
            bad = deepcopy(self.profile)
            bad['estimates']['graph_default']['peak_traced_bytes'] = value
            with self.assertRaises(Refusal):
                self.choose(profile=bad, expected_digest=digest(bad))
        self.profile['estimates']['bootstrap_512']['p95_seconds'] = .015
        with self.assertRaises(Refusal):
            self.choose()

    def test_unmatched_domains_and_reused_calibration_inputs(self):
        for eps in (fixtures()['calibration']['concentrated'], self.eps[:3],
                    (*self.eps[:3], synthetic_epoch(3, reading=1.2)),
                    (*self.eps[:3], synthetic_epoch(3, count=6, reading=None)),
                    (*self.eps[:3], synthetic_epoch(3, marks=(1,)*4, reading=None)),
                    (self.eps[0], synthetic_epoch(1, reading=2.), *self.eps[2:])):
            with self.assertRaises(Refusal):
                choose_sampler(self.model, eps, **self.options)
        with self.assertRaises(Refusal):
            choose_sampler(demo_model(continuous=True), self.eps, **self.options)
        with self.assertRaises(Refusal):
            self.choose(role='OPERATIONS')

    def test_calibration_keeps_worst_case_and_rejects_unpaired_seeds(self):
        sample = {name: dict(observations_sha256=digest(eps),
                  trials={k: [dict(seed=i) for i in range(8)] for k in designs()},
                  summary={k: dict(seconds=dict(p95=.5), peak_traced_bytes=1000,
                                    errors={metric:dict(p95=.1) for metric in METRICS})
                           for k in designs()})
                  for name, eps in fixtures()['calibration'].items()}
        sample['concentrated']['summary']['bootstrap_512']['errors']['field']['p95'] = .6
        profile = calibrate(sample)
        self.assertEqual(profile['estimates']['bootstrap_512']['p95_error']['field'], .6)
        self.assertEqual(profile, calibrate(json.loads(json.dumps(sample, sort_keys=True))))
        sample['intermittent']['trials']['graph_default'].pop()
        with self.assertRaises(Refusal):
            calibrate(sample)


class SelectionRecord(unittest.TestCase):
    def test_trial_accounting(self):
        record = Path(__file__).resolve().parents[1] / 'records' / 'selection.json'
        report = json.loads(record.read_text())
        self.assertEqual(digest(report['profile']), report['profile_sha256'])
        self.assertEqual(report['designs'], designs())
        self.assertEqual(report['budgets'], budgets())
        for split, cases in fixtures().items():
            for name, epochs in cases.items():
                case = report[split][name]
                self.assertEqual(case['observations_sha256'], digest(epochs))
                self.assertEqual(case['oracle_sha256'], digest(case['oracle']))
                self.assertEqual(case['oracle']['observations_sha256'], digest(epochs))
                self.assertEqual(set(case['trials']), set(designs()))
                for label, rows in case['trials'].items():
                    first = 8101 if split == 'calibration' else 9101
                    self.assertEqual([r['seed'] for r in rows], list(range(first, first+8)))
                    self.assertTrue(all(r['target_calls'] ==
                        (2048 if label == 'bootstrap_512' else 4096) for r in rows))
                    self.assertEqual(case['summary'][label], dict(
                        peak_traced_bytes=max(rows[0]['peak_traced_bytes'], rows[-1]['peak_traced_bytes']),
                        seconds=stats([r['seconds'] for r in rows]),
                        errors={k:stats([r['errors'][k] for r in rows]) for k in METRICS}))
        # Reconstruct the arithmetic while preserving the original host record.
        profile = calibrate(report['calibration'])
        profile['environment'] = report['profile']['environment']
        self.assertEqual(profile, report['profile'])


class FiniteFourEpochReference(unittest.TestCase):
    def test_two_epoch_batch_parity_and_invisible_future(self):
        model = demo_model(continuous=False)
        eps = (synthetic_epoch(0, marks=(0, 1), count=2),
               synthetic_epoch(1, marks=(1,), count=3, reading=-.6, variance=.18))
        batch = batch_reference(model, eps)
        four = eps + tuple(synthetic_epoch(t, marks=None, reading=None, count=None) for t in (2, 3))
        for target, paths in ((eps, 6052), (four, 26229264)):
            ref = finite_reference(model, target)
            self.assertEqual(ref['paths'], paths)
            self.assertAlmostEqual(ref['log_evidence'], batch['log_evidence'], places=11)
            for x, y in zip(ref['smoothed'], batch['smoothed']):
                for key in ('field', 'cardinality', 'group_events'):
                    for index, value in y[key].items():
                        self.assertAlmostEqual(x[key][index], value, places=11)
                self.assertAlmostEqual(x['p_joined'], y['p_joined'], places=11)
            for key in ('mean', 'covariance'):
                observed = np.asarray(ref['gp_at_latent_centroids'][key])
                np.testing.assert_allclose(observed[(slice(2),)*observed.ndim],
                                           batch['gp_at_latent_centroids'][key],
                                           rtol=0, atol=1e-11)

    def test_all_cases_have_valid_moments_and_unique_histories(self):
        seen = set()
        for cases in fixtures().values():
            for epochs in cases.values():
                ref = finite_reference(demo_model(continuous=False), epochs)
                self.assertNotIn(ref['observations_sha256'], seen)
                seen.add(ref['observations_sha256'])
                self.assertEqual(ref['paths'], 26229264)
                self.assertGreater(min(np.linalg.eigvalsh(ref['gp_at_latent_centroids']['covariance'])), 0)
                for row in ref['smoothed']:
                    for key in ('field', 'group_events', 'cardinality'):
                        self.assertAlmostEqual(sum(row[key].values()), 1., places=11)

    def test_unsupported_reference_scope(self):
        with self.assertRaises(Refusal):
            finite_reference(demo_model(continuous=True), fixtures()['held_out']['gap'])
        with self.assertRaises(Refusal):
            finite_reference(demo_model(continuous=False), [synthetic_epoch(0)])


if __name__ == '__main__':
    unittest.main()
