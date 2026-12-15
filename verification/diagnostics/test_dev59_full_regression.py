"""Guard against false pass summaries and hidden historical regressions."""
import copy
from collections import Counter
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev59_full_regression as subject
import dev59_reconcile as ledger


class FullRegressionControls(unittest.TestCase):
    def report(self):
        rows = [r for r in subject.sweep.historical()
                if subject.sweep.module_path(r['test_identity']) is not None][:2]
        runs = {}
        for row, value in zip(rows, ('passed', 'skipped'), strict=True):
            name = subject.sweep.module_path(row['test_identity'])
            run = runs.setdefault(name, dict(receipt_valid=True, complete=True, returncode=0,
                                             outcomes={}, all_passed=True))
            run['outcomes'][row['test_identity']] = dict(outcome=value, detail='')
            run['all_passed'] &= value == 'passed'
        covered, extra = subject.sweep.coverage(rows, runs)
        return rows, dict(finished=True, planned_modules=list(runs), runs=runs,
                          complete_selected_collection=True, selected_all_passed=False,
                          historical_counts=dict(Counter(r['current_outcome'] for r in covered)),
                          historical_identities=covered, new_or_unmatched_observations=extra)

    def test_retained_skip_cannot_be_promoted_to_all_passed(self):
        rows, report = self.report()
        self.assertEqual(subject.checked_totals(report, rows), ({'passed': 1, 'skipped': 1}, True, False))
        report['selected_all_passed'] = True
        with self.assertRaises(ValueError):
            subject.checked_totals(report, rows)

    def test_aggregate_or_module_summary_tampering_refused(self):
        rows, original = self.report()
        changes = (
            lambda r: r['historical_counts'].__setitem__('passed', 2),
            lambda r: r['historical_identities'].pop(),
            lambda r: r['new_or_unmatched_observations'].append({'outcome': 'passed'}),
            lambda r: r['runs'][next(reversed(r['runs']))].__setitem__('all_passed', True),
        )
        for change in changes:
            report = copy.deepcopy(original)
            change(report)
            with self.assertRaises(ValueError):
                subject.checked_totals(report, rows)

    def test_lost_pass_and_changed_nonpass_are_separate_failures(self):
        lost, changed = subject.compare_outcomes('tests/sample.py',
            {'a': 'passed', 'b': 'failed', 'c': 'skipped'},
            {'a': 'failed', 'b': 'error', 'c': 'passed', 'd': 'skipped'})
        self.assertEqual(len(lost), 1)
        self.assertEqual(len(changed), 2)
        self.assertEqual({r['previous'] for r in changed}, {'failed', 'absent'})

    def test_missing_identity_refuses_and_improvements_are_allowed(self):
        with self.assertRaises(ValueError):
            subject.compare_outcomes('tests/sample.py', {'a': 'passed'}, {})
        self.assertEqual(subject.compare_outcomes('tests/sample.py', {'a': 'failed'}, {'a': 'passed'}), ([], []))

    def test_changed_parent_archive_is_rejected_before_use(self):
        original = Path.read_bytes
        def read(path):
            return b'changed archive' if path == ledger.EVIDENCE / 'DEV57_REGRESSION.zip' else original(path)
        with patch.object(Path, 'read_bytes', read), self.assertRaisesRegex(ValueError, 'changed historical evidence'):
            ledger.frozen()


if __name__ == '__main__':
    unittest.main()
