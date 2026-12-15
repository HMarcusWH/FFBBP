"""Identity accounting and artifact lineage refusal controls."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev59_reconcile as subject
import dev59_artifacts as captures


class ReconciliationTests(unittest.TestCase):
    def test_exact_frozen_census_and_anonymized_displays(self):
        rows, _, _ = subject.frozen()
        self.assertEqual(len(rows), 8028)
        self.assertEqual(len({r['frozen_identity_sha256'] for r in rows}), 8028)
        self.assertTrue(any(subject.sha(r['historical_identity'].encode()) !=
                            r['frozen_identity_sha256'] for r in rows))

    def test_distinct_first_pass_accounting_retains_nonpasses(self):
        rows = dict.fromkeys(('a', 'b', 'c'))
        groups, remaining = subject.previous.reconciliation_groups(rows, {
            'older': {'a': 'passed', 'b': 'failed'}, 'newer': {'a': 'passed', 'b': 'passed', 'c': 'skipped'}})
        self.assertEqual(groups, {'older': {'a'}, 'newer': {'b'}})
        self.assertEqual(remaining, {'c'})

    def test_unknown_identity_or_outcome_refused(self):
        for observations in ({'run': {'outside': 'passed'}}, {'run': {'a': 'assumed_passed'}}):
            with self.assertRaises(ValueError):
                subject.previous.reconciliation_groups({'a': {}}, observations)

    def test_saved_ledger_has_exact_disjoint_coverage(self):
        ledger = json.loads(subject.SAVED.read_bytes())
        rows = ledger['identities']
        self.assertEqual(len(rows), len({r['original_identity_sha256'] for r in rows}))
        self.assertEqual(sum(r['first_pass_contribution'] is not None for r in rows), 7989)
        self.assertEqual(sum(r['remaining_category'] == 'common_owner' for r in rows), 35)
        self.assertEqual(sum(r['remaining_category'] == 'other_owner' for r in rows), 4)
        self.assertTrue(all(r['executed_on_dev59_by_this_ledger'] is False for r in rows))
        self.assertFalse(ledger['full_original_suite_passed'])

    def test_artifact_lineage_tampering_refused(self):
        original = Path.read_bytes
        record = json.loads(captures.RECORD.read_bytes())
        for key in ('reviewed_head', 'merged_head', 'common_tree'):
            changed = copy.deepcopy(record); changed[key] = '0' * 40
            def read(path):
                return json.dumps(changed).encode() if path == captures.RECORD else original(path)
            with self.subTest(key=key), patch.object(Path, 'read_bytes', read), self.assertRaises(ValueError):
                captures.check()


if __name__ == '__main__':
    unittest.main()
