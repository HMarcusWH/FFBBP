"""Prefix replay and full recomputation must have identical observable results."""
import hashlib
import json
import statistics
import time
import unittest
from unittest.mock import patch

from ffbbp import advance_dynamic as d
from ffbbp.common import BudgetExceeded, Refusal


def observations():
    return [d.synthetic_epoch(0, marks=(0, 1)), d.synthetic_epoch(1, reading=None, count=None),
            d.synthetic_epoch(2, marks=None), d.synthetic_epoch(3, count=2)]


def request(first, pos=3, revision=1):
    return dict(expected_digest=first['snapshot_sha256'], snapshot=first['revision_snapshot'],
                position=pos, replacement=d.synthetic_epoch(pos, reading=2., revision=revision))


def saved(first):
    return dict(checkpoint=first['checkpoint'], checkpoint_sha256=first['checkpoint_sha256'])


class Incremental(unittest.TestCase):
    def setUp(self):
        self.epochs = observations()
        self.m = d.demo_model(continuous=False)
        self.opts = dict(particles=16, seed=9)
        self.first = d.infer(self.m, self.epochs, checkpoint_at=2, **self.opts)

    def test_exact_equivalence_every_boundary(self):
        for continuous in (False, True):
            model = d.demo_model(continuous=continuous, max_live=3, max_ever_born=4)
            for method, k, move in [('UNIFORM', 1, False), ('LOCAL_LIKELIHOOD', 2, False),
                                    ('TEMPORAL_GRAPH', 3, True)]:
                options = dict(self.opts, method=method, candidates=k, move=move,
                               kernel=d.Kernel(metres=1.5, seconds=.99))
                for n in (1, 2, 3):
                    with self.subTest(continuous=continuous, method=method, n=n):
                        first = d.infer(model, self.epochs, checkpoint_at=n, **options)
                        original = json.dumps(first)
                        retained = json.loads(original)
                        req = request(retained, n)
                        revised = d.revise(model, self.epochs, **req, **saved(retained))
                        current = self.epochs.copy()
                        current[n] = req['replacement']
                        direct = d.infer(model, current, **options)
                        self.assertEqual(json.dumps(revised), json.dumps(direct))
                        self.assertEqual(json.dumps(retained), original)

    def test_capture_is_opt_in(self):
        first = self.first.copy()
        raw = first.pop('checkpoint')
        self.assertEqual(first.pop('checkpoint_sha256'), hashlib.sha256(raw.encode()).hexdigest())
        self.assertEqual(first, d.infer(self.m, self.epochs, **self.opts))
        self.assertEqual(self.first, d.infer(self.m, tuple(self.epochs), checkpoint_at=2, **self.opts))
        for n in (True, 0, -1, 1., 4, '1'):
            with self.subTest(n=n), self.assertRaises(Refusal):
                d.infer(self.m, self.epochs, checkpoint_at=n, **self.opts)
        with self.assertRaises(Refusal):
            d.infer(self.m, self.epochs, checkpoint_at=2, native=True, **self.opts)

    def test_no_prefix_sampling_or_target_evaluations(self):
        for continuous, cls in [(False, d.VariableGTransitionSampler),
                                (True, d.ContinuousTransitionSampler)]:
            model = d.demo_model(continuous=continuous)
            first = d.infer(model, self.epochs, checkpoint_at=3, **self.opts)
            state = json.loads(first['checkpoint'])
            with patch.object(d, '_increment', wraps=d._increment) as target, \
                    patch.object(cls, 'sample', autospec=True, side_effect=cls.sample) as draws:
                result = d.revise(model, self.epochs, **request(first), **saved(first))
            self.assertEqual(draws.call_count, 16 * 4)
            self.assertEqual({args[1].epoch for args, _ in target.call_args_list}, {3})
            self.assertEqual(result['work']['physical_target_evaluations'],
                             state['misses'] + target.call_count)
            self.assertEqual(result['work']['target_evaluations'], 4 * 16 * 4)

    def test_reuse_across_suffix_only(self):
        req = request(self.first, pos=2)
        second = d.revise(self.m, self.epochs, **req, **saved(self.first))
        current = self.epochs.copy()
        current[2] = req['replacement']
        req2 = request(second)
        self.assertEqual(d.revise(self.m, current, **req2, **saved(self.first)),
                         d.revise(self.m, current, **req2))
        stale = [d.synthetic_epoch(0, reading=-1., revision=1)] + current[1:]
        third = d.infer(self.m, stale, **self.opts)
        with self.assertRaisesRegex(Refusal, 'prefix'):
            d.revise(self.m, stale, **request(third), **saved(self.first))

    def test_work_budget_is_cumulative(self):
        # The changed epoch 2 induces more spatial rejection draws at epoch 3.
        cap = self.first['work']['spatial_draws']
        first = d.infer(self.m, self.epochs, checkpoint_at=2, max_draws=cap, **self.opts)
        for kwargs in ({}, saved(first)):
            with self.assertRaises(BudgetExceeded):
                d.revise(self.m, self.epochs, **request(first, pos=2), **kwargs)

    def test_missing_or_changed_trusted_anchors_and_prefix_overlap(self):
        good = saved(self.first)
        bad = [dict(checkpoint=good['checkpoint']), dict(checkpoint_sha256=good['checkpoint_sha256']),
               dict(good, checkpoint=good['checkpoint']+' '), dict(good, checkpoint_sha256='0'*64)]
        for kwargs in bad:
            with self.assertRaises(Refusal):
                d.revise(self.m, self.epochs, **request(self.first), **kwargs)
        for pos in (0, 1):
            with self.assertRaises(Refusal):
                d.revise(self.m, self.epochs, **request(self.first, pos), **good)
        with self.assertRaises(Refusal):
            d.revise(self.m, self.epochs, **dict(request(self.first), expected_digest='0'*64), **good)

    def test_checkpoint_bound_to_model_settings_and_implementation(self):
        for model, kwargs in [(self.m, dict(self.opts, seed=11)),
                              (self.m, dict(self.opts, max_draws=10000)),
                              (d.demo_model(continuous=True), self.opts)]:
            first = d.infer(model, self.epochs, **kwargs)
            with self.assertRaisesRegex(Refusal, 'prefix'):
                d.revise(model, self.epochs, **request(first), **saved(self.first))
        with patch.object(d, 'CACHE_LIMIT', 8), self.assertRaisesRegex(Refusal, 'prefix'):
            d.revise(self.m, self.epochs, **request(self.first), **saved(self.first))

    def test_structural_validation_after_digest(self):
        for mutate in [lambda s: s.update(draws=-1), lambda s: s.update(misses=1000),
                       lambda s: s.update(scores=-1), lambda s: s.update(extra=True),
                       lambda s: s['weights'].pop(), lambda s: s['weights'].append(0.),
                       lambda s: s['weights'].__setitem__(0, -0.5),
                       lambda s: s['trace'][0].update(epoch=1),
                       lambda s: s['layers'][-1][0].__setitem__(0, -1),
                       lambda s: s['layers'][-1][0].__setitem__(1, None),
                       lambda s: s['rng'][1].pop(), lambda s: s['sampler_rng'][1].pop()]:
            state = json.loads(self.first['checkpoint'])
            mutate(state)
            raw = json.dumps(state, separators=(',', ':'))
            with self.subTest(mutate=mutate), self.assertRaises(Refusal):
                d.revise(self.m, self.epochs, **request(self.first), checkpoint=raw,
                         checkpoint_sha256=hashlib.sha256(raw.encode()).hexdigest())
        with patch.object(d, 'MAX_CHECKPOINT_BYTES', 128):
            with self.assertRaises(BudgetExceeded):
                d.revise(self.m, self.epochs, **request(self.first), **saved(self.first))
            with self.assertRaises(BudgetExceeded):
                d.infer(self.m, self.epochs, checkpoint_at=2, **self.opts)


def benchmark(repeats=9):
    """Paired warm-process timings with alternating order and complete output checks."""
    for continuous in (False, True):
        m, epochs = d.demo_model(continuous=continuous), observations()
        first = d.infer(m, epochs, checkpoint_at=3)
        req, cp = request(first), saved(first)
        samples = {'full': [], 'resume': [], 'initial': [], 'capture': []}
        for i in range(repeats+1):
            outputs = {}
            for key in list(samples)[::(-1 if i % 2 else 1)]:
                start = time.perf_counter()
                if key in ('full', 'resume'):
                    value = d.revise(m, epochs, **req, **(cp if key == 'resume' else {}))
                else:
                    value = d.infer(m, epochs, checkpoint_at=3 if key == 'capture' else None)
                elapsed = time.perf_counter() - start
                if i:
                    samples[key].append(elapsed)
                outputs[key] = value
            if (outputs['full'] != outputs['resume'] or outputs['capture'] != first
                    or outputs['initial'] != {k: v for k, v in first.items() if k not in cp}):
                raise AssertionError('paired results differ')
        print(json.dumps(dict(continuous=continuous, repeats=repeats, bytes=len(cp['checkpoint']),
                              median_ms={k: round(statistics.median(v)*1e3, 2)
                                         for k, v in samples.items()}, seconds=samples)))


if __name__ == '__main__':
    unittest.main()
