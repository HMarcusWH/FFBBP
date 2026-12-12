"""Private dynamic study. No training data, network or GPU is required."""
import math
import json
from unittest.mock import patch

from ffbbp import advance_dynamic as dynamic
import unittest
from dataclasses import replace
from importlib.util import find_spec

import numpy as np

from ffbbp.common import BudgetExceeded, NumericInconclusive, Refusal, digest
from ffbbp.advance_dynamic import (
    METHODS, Kernel, _graph_message, _k, demo_model, enumerate_paths, infer,
    proposal, revise, synthetic_epoch)
from ffbbp_research_reference.advance_dynamic_oracle import (
    batch_reference, differences, predictive_calibration)


class DynamicStudy(unittest.TestCase):
    def setUp(self):
        self.epochs = [synthetic_epoch(0), synthetic_epoch(1, marks=(0,), count=0, reading=-.25)]
        self.m = demo_model(continuous=False, max_live=1, max_ever_born=1)

    def test_exact_parity_all_group_transitions(self):
        model = demo_model(continuous=False)
        result = enumerate_paths(model, self.epochs)
        ref = batch_reference(model, self.epochs)
        self.assertEqual(ref['paths'], 6052)
        self.assertAlmostEqual(ref['log_evidence'], -7.538845970669003, places=11)
        self.assertLess(max(differences(result, ref).values()), 1e-11)
        self.assertGreater(min(result['smoothed'][1]['group_events'].values()), 0)
        self.assertEqual(result['work']['paths'], 6052)
        self.assertFalse(result['physical_validation'])

    def test_gp_scale_has_real_effect(self):
        base = enumerate_paths(self.m, self.epochs)
        for k in (Kernel(seconds=.01), Kernel(metres=10.), Kernel(variance=1.)):
            changed = enumerate_paths(self.m, self.epochs, kernel=k)
            self.assertNotEqual(base['model_sha256'], changed['model_sha256'])
            self.assertGreater(abs(changed['log_evidence']-base['log_evidence']), 1e-6)
            self.assertLess(max(differences(changed, batch_reference(
                self.m, self.epochs, kernel=k)).values()), 1e-11)
            with self.assertRaises(Refusal):
                differences(base, batch_reference(self.m, self.epochs, kernel=k))

    def test_unknown_or_shared_raw_evidence(self):
        second = self.epochs[1]
        bad = [
            replace(second.o, raw_evidence_id=None),
            replace(second.o, raw_evidence_id=self.epochs[0].c.raw_evidence_id),
            replace(second.o, source_sha256=self.epochs[0].c.source_sha256),
            replace(second.o, event_id=self.epochs[0].o.event_id),
            replace(second.o, calibration_id='unverified')]
        for op in bad:
            with self.assertRaises(Refusal):
                infer(self.m, [self.epochs[0], replace(second, o=op)])

    def test_no_active_operators(self):
        epochs = [synthetic_epoch(0, reading=None, count=None, marks=None),
                  synthetic_epoch(1, reading=None, count=None, marks=None)]
        result = enumerate_paths(self.m, epochs)
        self.assertAlmostEqual(result['log_evidence'], 0., places=12)
        self.assertEqual(result['gp_at_latent_centroids']['mean'], [0.,0.])
        self.assertAlmostEqual(result['gp_at_latent_centroids']['covariance'][0][0], .32)
        self.assertLess(max(differences(result, batch_reference(self.m, epochs)).values()), 1e-11)
        self.assertIsNone(result['smoothed'][0]['mark_origins'])
        empty = enumerate_paths(self.m, [synthetic_epoch(0, reading=None, count=None, marks=())])
        self.assertLess(empty['log_evidence'], 0.)
        self.assertEqual(empty['smoothed'][0]['mark_origins']['expected_clutter'], [0.,0.])

    def test_active_vs_absent_gp_information(self):
        for slot in (0, 1):
            es = list(self.epochs)
            es[slot] = synthetic_epoch(slot, reading=None)
            out = enumerate_paths(self.m, es)
            self.assertLess(max(differences(out, batch_reference(self.m, es)).values()), 1e-11)
            cov = out['gp_at_latent_centroids']['covariance']
            self.assertGreater(abs(cov[0][1]), 1e-6)
            self.assertGreaterEqual(float(np.linalg.eigvalsh(cov).min()), 0.)

    def test_soft_sensor_origin_conservation(self):
        for con in [False, True]:
            m = demo_model(continuous=con)
            r = infer(m, [synthetic_epoch(0, marks=(0,1,1))], seed=2, particles=96)
            origins = r['smoothed'][0]['mark_origins']
            self.assertTrue(all(v > 0 for v in origins['expected_clutter']))
            for v in origins['by_birth_ordinal']:
                self.assertTrue(0 < sum(v) <= 1.)
            np.testing.assert_allclose(np.sum(origins['by_birth_ordinal'], axis=0)
                                       +origins['expected_clutter'], [1.,2.], atol=1e-11, rtol=0.)

    def test_smc_ess_and_continuous_influence(self):
        m = demo_model(continuous=True, max_live=3, max_ever_born=4)
        res = infer(m, self.epochs, particles=64)
        self.assertEqual(res, infer(m, self.epochs, particles=64))
        self.assertEqual(res['work']['target_evaluations'], 512)
        self.assertTrue(all(.99 <= entry['ess'] <= 64.000001 for entry in res['trace']))
        self.assertTrue(all(entry['min_selection_mass'] >= .05/3-1e-12 for entry in res['trace']))
        self.assertTrue(0 < res['smoothed'][0]['distinct_ancestors'] < 64)
        self.assertEqual(len(res['smoothed'][0]['continuous_W']['0']['mean_given_present']), 2)
        with self.assertRaises(Refusal):
            enumerate_paths(m, self.epochs)

    def test_temporal_and_group_graph(self):
        split = (0,2,((0,0,0),(1,0,0)),((0,),(1,)))
        merge = (*split[:3], ((0,1),))
        self.assertEqual(_graph_message(None, split), 0.)
        self.assertGreater(_graph_message(None, merge), 0.)
        self.assertGreater(_graph_message(split, merge), _graph_message(None, merge))

    def test_candidate_correction_arbitrary_batch(self):
        masses, messages = [1., 1e-90, .02], [-1., .2, .5]
        for method in METHODS:
            q = proposal(list(map(math.log, masses)), messages, method)
            self.assertAlmostEqual(math.fsum(q), 1.)
            self.assertGreater(min(q), .015)
            for x in ([1.,1.,1.], [1.,-1.,2.]):
                self.assertAlmostEqual(sum(x[i]*q[i]*masses[i]/(len(q)*q[i])
                                           for i in range(len(q))),
                                       sum(a*b for a,b in zip(masses,x))/len(q))

    def test_no_move_and_single_candidate(self):
        for method in METHODS:
            result = infer(self.m, self.epochs, particles=16, seed=4,
                           candidates=1, move=False, method=method)
            self.assertEqual(result['work']['target_evaluations'], 32)
            self.assertIsNone(result['trace'][-1]['move_acceptance'])
            self.assertEqual(result['trace'][0]['min_selection_mass'], 1.)
            if method == 'UNIFORM':
                baseline = result['posterior_sha256']
            self.assertEqual(result['posterior_sha256'], baseline)

    def test_revision_restarts_memory(self):
        changed = synthetic_epoch(0, marks=(0,), reading=None, revision=1)
        options = dict(kernel=Kernel(variance=.7, seconds=.9, metres=1.2), particles=64,
                       seed=4, candidates=2, move=False, method='LOCAL_LIKELIHOOD',
                       max_evaluations=256, max_draws=4000)
        first = infer(self.m, self.epochs, **options)
        snapshot = json.loads(json.dumps(first['revision_snapshot']))
        anchor = first['snapshot_sha256']
        result = revise(self.m, self.epochs, expected_digest=anchor, snapshot=snapshot,
                        position=0, replacement=changed)
        direct = infer(self.m, [changed,self.epochs[1]], **options)
        self.assertEqual(result, direct)
        self.assertNotEqual(anchor, result['snapshot_sha256'])
        self.assertEqual(digest(snapshot), anchor)
        for bad in [self.epochs[0], synthetic_epoch(0, revision=2), synthetic_epoch(1, revision=1)]:
            with self.assertRaises(Refusal):
                revise(self.m, self.epochs, expected_digest=anchor, snapshot=snapshot,
                       position=0, replacement=bad)
        with self.assertRaises(Refusal):
            revise(self.m, self.epochs, expected_digest='stale', snapshot=snapshot,
                   position=0, replacement=changed)
        self.assertEqual(self.epochs[0].o.revision, 0)

    def test_revision_settings_and_source_are_bound(self):
        first = infer(self.m, self.epochs, seed=161, particles=128)
        anchor = first['snapshot_sha256']
        snap = first['revision_snapshot']
        changed = synthetic_epoch(0, marks=(0,), reading=None, revision=1)
        req = dict(expected_digest=anchor, position=0, replacement=changed)
        result = revise(self.m, self.epochs, snapshot=snap, **req)
        work = result['work']
        self.assertEqual((work['seed'], work['particles'], work['target_evaluations']),
                         (161, 128, 1024))
        for key, value in dict(seed=911, particles=256, move=False, method='UNIFORM',
                               native=True, max_evaluations=1023, max_draws=123,
                               candidates=1, role='OTHER', kernel={'variance':1.,
                               'metres':.65, 'seconds':1.8}).items():
            modified = json.loads(json.dumps(snap))
            modified['settings'][key] = value
            with self.subTest(key=key), self.assertRaises(Refusal):
                revise(self.m, self.epochs, snapshot=modified, **req)
        for invalid in [None, {}, dict(snap, settings={}), dict(snap, extra='unknown'),
                        dict(snap, observations_sha256='0'*64)]:
            with self.assertRaises(Refusal):
                revise(self.m, self.epochs, snapshot=invalid, **req)
        with self.assertRaises(Refusal):
            revise(self.m, self.epochs, snapshot=snap, seed=4, **req)
        with self.assertRaises(Refusal):
            revise(demo_model(continuous=True), self.epochs, snapshot=snap, **req)
        with self.assertRaises(Refusal):
            revise(self.m, [self.epochs[0], synthetic_epoch(1)], snapshot=snap, **req)
        with self.assertRaises(Refusal):
            revise(self.m, self.epochs, expected_digest=digest(self.epochs), snapshot=snap,
                   position=0, replacement=changed)

    def test_discrete_cache_never_changes_estimate_or_work_budget(self):
        options = dict(particles=128, seed=161)
        model = demo_model(continuous=False)
        with patch.object(dynamic, '_increment', wraps=dynamic._increment) as calls:
            cached = infer(model, self.epochs, **options)
            work = cached['work']
            self.assertEqual(work['physical_target_evaluations'], calls.call_count)
            self.assertEqual(work['target_evaluations'], calls.call_count + work['target_cache_hits'])
            self.assertGreater(work['target_cache_hits'], 0)
            self.assertEqual(work['graph_evaluations'], 768)
            calls.reset_mock()
            self.assertEqual(cached, infer(model, self.epochs, **options))
            self.assertEqual(calls.call_count, work['physical_target_evaluations'])
        with patch.object(dynamic, 'CACHE_LIMIT', 0):
            uncached = infer(model, self.epochs, **options)
        self.assertEqual(uncached['work']['physical_target_evaluations'], 1024)
        self.assertEqual(uncached['work']['target_cache_hits'], 0)
        self.assertEqual({k:v for k,v in cached.items() if k != 'work'},
                         {k:v for k,v in uncached.items() if k != 'work'})
        with self.assertRaises(BudgetExceeded):
            infer(model, self.epochs, max_evaluations=1023, **options)

    def test_graph_work_is_accounted_and_unneeded_scores_are_skipped(self):
        for method,k in [('UNIFORM',3), ('LOCAL_LIKELIHOOD',3), ('TEMPORAL_GRAPH',1),
                         ('TEMPORAL_GRAPH',2)]:
            with patch.object(dynamic, '_graph_message', wraps=_graph_message) as calls:
                work = infer(self.m, self.epochs, method=method, candidates=k,
                             particles=16)['work']
            self.assertEqual(work['graph_candidate_slots'], 32*k)
            self.assertEqual(work['graph_evaluations'], calls.call_count)
            self.assertEqual(calls.call_count, 64 if (method,k)==('TEMPORAL_GRAPH',2) else 0)

    def test_continuous_reuses_rejection_scores_not_observation_histories(self):
        model = demo_model(continuous=True)
        record = infer(model, self.epochs, particles=64)
        work = record['work']
        self.assertEqual(work['target_cache_hits'], 0)
        self.assertEqual(work['physical_target_evaluations'], work['target_evaluations'])
        self.assertGreater(work['spatial_score_evaluations'], 0)
        self.assertLess(work['spatial_score_evaluations'], work['spatial_draws'])
        with self.assertRaises(BudgetExceeded):
            infer(model, self.epochs, particles=64, max_draws=work['spatial_draws']-1)

    def test_caps_and_partition(self):
        for kwargs in [dict(max_evaluations=3), dict(max_draws=1), dict(particles=1),
                       dict(candidates=9), dict(seed=True)]:
            with self.assertRaises(BudgetExceeded):
                infer(self.m, self.epochs, **kwargs)
        with self.assertRaises(BudgetExceeded):
            enumerate_paths(self.m, self.epochs, max_paths=7)
        with self.assertRaises(BudgetExceeded):
            batch_reference(self.m, self.epochs, max_paths=7)
        for kwargs in [dict(method='OTHER'), dict(role='PROTECTED')]:
            with self.assertRaises(Refusal):
                infer(self.m, self.epochs, **kwargs)
        with self.assertRaises(Refusal):
            infer(self.m, self.epochs[::-1])
        with self.assertRaises(NumericInconclusive):
            e = self.epochs[0]
            infer(self.m, [replace(e,c=replace(e.c, exposure=0.))])

    def test_kernel_range_psd_and_clock(self):
        for bad in [False, 0., math.nan, math.inf, -.1]:
            with self.assertRaises(Refusal):
                Kernel(seconds=bad)
        gp = Kernel()
        points = [(1.,.1,0.),(1.,.1,0.),(2.,0.,1.),(3.,.1,0.)]
        gram = [[_k(p,q,gp) for p in points] for q in points]
        self.assertGreaterEqual(np.linalg.eigvalsh(gram).min(), -1e-12)

    def test_native_unavailable_fails_closed(self):
        if any(find_spec(x) is None for x in ('torch','gpytorch','linear_operator','torch_geometric')):
            with self.assertRaisesRegex(Refusal, 'native worker unavailable'):
                infer(self.m, self.epochs, native=True, particles=8)
        else:
            result = infer(self.m, self.epochs, native=True, particles=8)
            self.assertFalse(result['native_qualified'])

    def test_predictive_calibration_accounting(self):
        cal = predictive_calibration()
        self.assertEqual(sum(cal['pit_deciles']), cal['simulations'])
        self.assertEqual(cal['covered'],233)
        self.assertFalse(cal['smc_calibration'])
        self.assertTrue(cal['wilson_95'][0] < cal['coverage'] < cal['wilson_95'][1])


if __name__ == '__main__':
    unittest.main()
