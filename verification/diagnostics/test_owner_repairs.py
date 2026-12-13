"""Numerical and journal regressions for the dev53 owner. Run with -I -B."""
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[2] / 'runtime'
sys.path.insert(0, str(ROOT / 'source'))

from ffbbp import advance_runtime as bounded
from ffbbp.common import Budget, NumericInconclusive, Refusal, canonical, normalized
from ffbbp.u07_count_laws import CountFactor
from ffbbp.u07_joint_reference import COModel, RevisionedCOReference, solve
from ffbbp.u07_operator_laws import OperatorFactor
from ffbbp.u08_co_journal import COJournal, new_target


class Arithmetic(unittest.TestCase):
    def test_normalization_handles_overflow_without_mutation(self):
        limit = sys.float_info.max
        tiny = math.ulp(0.)
        for weights, expected in (
            ([1e308, 1e308], [.5, .5]), ([limit, limit / 2, 0.], [2/3, 1/3, 0.]),
            ([tiny, tiny], [.5, .5]), ([limit, tiny], [1., 0.]),
            ([[limit, limit], [limit, limit]], [[.25, .25], [.25, .25]]),
        ):
            a = np.asarray(weights)
            with self.subTest(weights=weights), np.errstate(all='raise'):
                result = normalized(a)
                np.testing.assert_array_equal(result, expected)
                np.testing.assert_array_equal(a, weights)
                self.assertEqual(float(result.sum()), 1.)

    def test_invalid_weights_still_refused(self):
        for weights in ([], [0, 0], [1, -1], [1, math.inf], [math.nan]):
            with self.subTest(weights=weights), self.assertRaises(NumericInconclusive):
                normalized(weights)

    def test_timeout_is_a_positive_finite_number(self):
        for value in (True, False, '1', None, 0, -1, math.nan, math.inf, 10**500):
            with self.subTest(value=value), self.assertRaisesRegex(Refusal, 'timeout_seconds'):
                Budget(timeout_seconds=value)
        for value in (.125, 1):
            self.assertEqual(Budget(timeout_seconds=value).timeout_seconds, value)

    def test_prior_identity_and_small_displacements(self):
        m = COModel((1.,), ((1e-34,),), ('rate',), ())
        prior = solve(m)['numerical_summary']
        self.assertEqual(prior['posterior_mean_estimate'], [1.])
        self.assertEqual(prior['posterior_covariance_estimate'], [[1e-34]])
        # A constant likelihood also leaves the prior unchanged, even when
        # adding the mean would round every central node to the same float.
        fixed = OperatorFactor('y', 0, (0.,), ((0.,),), reading=.7)
        posterior = solve(replace(m, factors=(fixed,)))['numerical_summary']
        self.assertEqual(posterior['posterior_mean_estimate'], [1.])
        self.assertAlmostEqual(posterior['posterior_covariance_estimate'][0][0] / 1e-34,
                               1., places=13)

    def test_joint_evaluates_each_factor_once(self):
        model = bounded.initial_model()
        x = np.array([.6])
        expected = model.log_likelihood(x) - .5 * (math.log(2*math.pi*.45) + .5**2/.45)
        with patch.object(COModel, 'log_likelihood', wraps=model.log_likelihood) as fn:
            self.assertAlmostEqual(model.log_joint(x), expected, places=14)
            fn.assert_called_once()
        with self.assertRaises(Refusal):
            model.log_joint([math.nan])


class Owners(unittest.TestCase):
    def test_revision_admission_is_identical_and_atomic(self):
        f = CountFactor('X', 0, 0, 'x', exposure=1., lower=1, upper=1)
        m = COModel((0.,), ((1.,),), ('x',), (f,))
        ref = RevisionedCOReference(m)
        before = ref.export()
        replacement = replace(f, exposure=1, revision=1, lower=2, upper=2)
        spec = replace(m, factors=(replacement,)).spec()
        self.assertNotEqual(m.model_digest, COModel.from_spec(spec).model_digest)
        with self.assertRaisesRegex(Refusal, 'CALIBRATION_CHANGE'):
            new_target(m, spec)
        with patch('ffbbp.u07_joint_reference.solve', side_effect=AssertionError('premature solve')):
            with self.assertRaisesRegex(Refusal, 'CALIBRATION_CHANGE'):
                ref.replace('X', replacement, expected_source_digest=m.source_digest)
        self.assertEqual(ref.export(), before)
        valid = replace(replacement, exposure=1.)
        self.assertEqual(ref.replace('X', valid, expected_source_digest=m.source_digest)['generation'], 1)
        self.assertEqual(ref.model.spec(), new_target(m, ref.model.spec()).spec())

    def test_durable_owner_refuses_a_different_implementation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'owner'
            journal = COJournal.initialize(root, bounded.initial_model())
            token = journal.token()
            with patch('ffbbp.u08_co_journal.owner_identity', return_value='0' * 64):
                with self.assertRaisesRegex(Refusal, 'NO_AUTOMATIC_MIGRATION'):
                    COJournal(root)
            self.assertEqual(COJournal(root).token(), token)

    def records(self, name, expected):
        p = ROOT / 'records' / (name + '.json')
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), expected)
        return json.loads(p.read_bytes()), json.loads((p.parent / 'dev53' / p.name).read_bytes())

    def test_all_bounds_numerics_preserved(self):
        old, new = self.records('bounds', '33ef51e4ce811c6157a9fc6c7ea9f50e5f898c16549894efa9ce376e6fec64eb')
        self.assertEqual(len(new['cases']), 11)
        old_sources, new_sources = old.pop('sources'), new.pop('sources')
        self.assertEqual(old_sources.keys(), new_sources.keys())
        self.assertNotEqual(old_sources, new_sources)
        for name, expected in new_sources.items():
            self.assertEqual(hashlib.sha256((ROOT / 'source' / name).read_bytes()).hexdigest(), expected)
        self.assertEqual(canonical(old), canonical(new))

    def test_journal_owner_changes_without_rewriting_results(self):
        old, new = self.records('runtime_demo', '15df039ec62fd26eafa8a64e7bc20ce5623e6b63619fcbca7a4d898a0247903c')
        self.assertEqual(new['contract'], bounded.contract())
        self.assertEqual(new['contract']['schema'], 'FFBBP_SHARED_NB_NONLINEAR_O_JOURNAL_V3')
        self.assertEqual(old['contract']['schema'], 'FFBBP_SHARED_NB_NONLINEAR_O_JOURNAL_V2')
        self.assertEqual(len(new['journey']), 6)
        self.assertEqual(new['replay']['anchor']['head'], new['journey'][-1]['head'])
        # The public replay tests bind the entire new record. Here require exact
        # cross-version identity of everything outside the changed hash chain.
        for path in [('contract', 'schema'), ('contract', 'owner_digest'),
                     ('replay', 'anchor', 'contract_digest'), ('replay', 'anchor', 'head'),
                     ('replay', 'anchor', 'request_digest'),
                     *(('journey', i, 'head') for i in range(6))]:
            a, b = old, new
            for key in path[:-1]:
                a, b = a[key], b[key]
            self.assertNotEqual(a.pop(path[-1]), b.pop(path[-1]))
        self.assertEqual(canonical(old), canonical(new))


if __name__ == '__main__':
    unittest.main()
