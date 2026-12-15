"""Negative controls for comparison tables, including a failed worker."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import results


class Tables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = results.read(results.OLD)['sections']['dynamic']['trials']
        cls.paired = results.read(results.NEW)

    def test_lost_trial(self):
        with self.assertRaisesRegex(ValueError, 'Missing paired'):
            results.measure(self.old[:-1], self.paired)

    def test_changed_request(self):
        run = deepcopy(self.paired)
        run['trials'][0]['cached']['request']['seed'] += 1
        with self.assertRaisesRegex(ValueError, 'Changed workload'):
            results.measure(self.old, run)

    def test_mismatched_results(self):
        run = deepcopy(self.paired)
        run['trials'][42]['direct']['work'] = {}
        with self.assertRaisesRegex(ValueError, 'Solver outputs differ'):
            results.measure(self.old, run)

    def test_timeout_remains_in_denominator(self):
        run = deepcopy(self.paired)
        timed = run['trials'][0]['cached']
        timed['status'] = 'TIME_LIMIT'
        with self.assertRaisesRegex(ValueError, 'Scored failure'):
            results.measure(self.old, run)
        del timed['posterior_sha256'], timed['errors']
        axes, rows = results.measure(self.old, run)
        self.assertEqual(len(rows), 180)
        self.assertEqual(axes['evaluations']['both'], 107)
        self.assertEqual(axes['evaluations']['planned'], 108)
        self.assertEqual(rows[0]['cached_seconds'], '')

    def test_shortfall_cannot_be_promoted(self):
        run = deepcopy(self.paired)
        run['polynomials']['numerical']['rows'][0]['report']['tolerance_met'] = False
        with self.assertRaisesRegex(ValueError, 'Invalid certificate'):
            results.polynomials(run)

    def test_duplicate_accounting(self):
        rows = results.read(results.CENSUS)['groups']
        with self.assertRaisesRegex(ValueError, 'population'):
            results.tally(rows + rows[:1])


if __name__ == '__main__':
    unittest.main()
