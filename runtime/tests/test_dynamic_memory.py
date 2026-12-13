"""Numerical and serialization parity for the bounded dynamic summary."""
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import statistics
import sys
import time
import tracemalloc
import unittest
from unittest.mock import patch

import numpy as np

from ffbbp import advance_dynamic as d
from ffbbp.common import digest


def scalar_moments(epochs, gp, paths, weights, native=False):
    """Previous per-particle covariance calculation with sequential additions."""
    mean = np.zeros(len(epochs))
    second = np.zeros((len(epochs), len(epochs)))
    for path, weight in zip(paths, weights):
        query = tuple(d._point(s, e) for (s, _), e in zip(path.steps, epochs))
        mu, cov = d._conditional(path.gp_history, query, gp, native)
        mean += weight*mu
        second += weight*(cov + np.outer(mu, mu))
    second -= np.outer(mean, mean)
    return mean, second


class DynamicMemory(unittest.TestCase):
    def test_digest_matches_canonical_array_at_chunk_boundaries(self):
        for count in (0, 1, 63, 64, 65, 128, 129, 513):
            paths = [d._Path(steps=(((1, 2, ((1, 0, (i/900., .33)),), ((1,),)), 'STAY'),))
                     for i in range(count)]
            weights = [(i+.3)/(count*count) for i in range(count)]
            self.assertEqual(d._posterior_digest(paths, weights),
                             digest([(p.steps, w) for p, w in zip(paths, weights)]))
        with self.assertRaises(ValueError):
            d._posterior_digest(paths[:1], [float('nan')])

    def test_moments_bitwise_match_even_under_cancellation(self):
        rng = np.random.default_rng(86421)
        for n in range(1, 5):
            eps = [d.synthetic_epoch(t) for t in range(n)]
            paths = [d._Path(steps=(((0, 0, (), ()), 'STAY'),) * n) for _ in range(129)]
            weights = rng.random(129)
            weights /= weights.sum()
            mu = rng.normal(size=(129, n))
            mu[1::2] *= -1.e7
            outer = rng.normal(size=(129, n, n))
            cov = outer @ outer.transpose(0, 2, 1)
            for k in (1, 63, 64, 65, 128, 129):
                args = eps, d.Kernel(), paths[:k], weights[:k], False
                with patch.object(d, '_conditional', side_effect=zip(mu, cov)):
                    expected = scalar_moments(*args)
                with patch.object(d, '_conditional', side_effect=zip(mu, cov)):
                    result = d._mixture_moments(*args)
                self.assertEqual([x.tobytes() for x in result], [x.tobytes() for x in expected])

    def test_bounded_cache_after_each_epoch(self):
        epochs = [d.synthetic_epoch(t) for t in range(4)]
        model = d.demo_model(continuous=False)
        with patch.object(d, 'CACHE_LIMIT', 8):
            full = d.infer(model, epochs, checkpoint_at=3, particles=72)
            new = d.synthetic_epoch(3, reading=-.5, revision=1)
            revised = d.revise(model, epochs, expected_digest=full['snapshot_sha256'],
                               snapshot=full['revision_snapshot'], position=3, replacement=new,
                               checkpoint=full['checkpoint'], checkpoint_sha256=full['checkpoint_sha256'])
            fresh = d.infer(model, epochs[:3]+[new], particles=72)
            self.assertEqual(fresh, revised)
            self.assertEqual(fresh['work']['target_cache_capacity'], 8)
            self.assertEqual(fresh['work']['target_evaluations'], 1152)

    def test_full_record(self):
        root = Path(__file__).resolve().parents[1]
        run = runpy.run_path(str(root / 'source/scripts/advance_dynamic_study.py'))['run']
        baseline = root / 'records' / 'dynamic.json'
        expected = json.loads(baseline.read_text())
        result = run()
        # Local native package discovery is host-specific. All numerical
        # records, work counts, references, traces and digests must match.
        result.pop('dependency_discovery')
        expected.pop('dependency_discovery')
        self.assertEqual(digest(result), digest(expected))


def benchmark(r2_file, repeats=7):
    """Compare the supplied trusted R2 module with the current module in one environment."""
    if hashlib.sha256(Path(r2_file).read_bytes()).hexdigest() != (
            '4120ef294a58761c4432f183534e0e2ad1cdd3423b2e5113a2a790a712bebeea'):
        raise ValueError('expected the original R2 dynamic module')
    spec = importlib.util.spec_from_file_location('ffbbp._dynamic_baseline', r2_file)
    old = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = old
    spec.loader.exec_module(old)
    finite = [d.synthetic_epoch(0), d.synthetic_epoch(1, marks=(0,), count=0, reading=-.25)]
    epochs = [d.synthetic_epoch(0, marks=(0, 1)), d.synthetic_epoch(1, reading=None, count=None),
              d.synthetic_epoch(2, marks=None), d.synthetic_epoch(3, count=2)]
    cases = [('enumeration', False, finite), ('graph_discrete', False, epochs),
             ('graph_continuous', True, epochs)]
    for case, continuous, observations in cases:
        model = d.demo_model(continuous=continuous)
        funcs = [module.enumerate_paths if case == 'enumeration' else module.infer
                 for module in (old, d)]
        expected = funcs[0](model, observations)
        wall, cpu = [[], []], [[], []]
        peak = [0, 0]
        for i in range(repeats+2):
            for j in (0, 1) if i % 2 == 0 else (1, 0):
                measure_heap = i == repeats+1
                gc.collect()
                if measure_heap:
                    tracemalloc.start()
                start = time.perf_counter()
                before_cpu = time.process_time()
                output = funcs[j](model, observations)
                used_cpu = time.process_time() - before_cpu
                elapsed = time.perf_counter()-start
                if measure_heap:
                    peak[j] = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                elif i > 0:
                    wall[j].append(elapsed)
                    cpu[j].append(used_cpu)
                if output != expected:
                    raise AssertionError('record mismatch')
        print(json.dumps(dict(case=case, repeats=repeats, peak_bytes=peak,
                              median_ms=[round(statistics.median(v)*1e3, 2) for v in wall],
                              median_cpu_ms=[round(statistics.median(v)*1e3, 2) for v in cpu],
                              wall_seconds=wall, cpu_seconds=cpu)), flush=True)


if __name__ == '__main__':
    unittest.main()
