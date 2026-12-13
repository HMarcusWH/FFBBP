"""Negative checks for the multi-profile DEV56 coverage census."""
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev56_reconcile as audit
from dev56_reconcile import replay


class TestReconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = replay.baseline()
        cls.data = audit.pinned(audit.EVIDENCE / 'DEV56_REPLAY.json', audit.REPLAY)

    def test_recovered_selection(self):
        observed, legacy = audit.check_private(self.data, self.rows)
        self.assertEqual(len(observed), 970)
        self.assertEqual(len(legacy), 109)
        self.assertFalse(observed.keys() & legacy.keys())
        new = {k for k, status in observed.items() if status == 'passed'} - audit.ids(self.rows, 'CURRENT_PASS')
        self.assertEqual(len(new), 329)
        self.assertLessEqual(audit.ids(self.rows, 'D24K_PRIOR_SOURCE'), new)
        self.assertLessEqual(audit.ids(self.rows, 'N33_FROZEN_JOURNAL'), new)
        self.assertEqual(len(audit.custody(self.rows)), 40)

    def test_missing_duplicate_and_unregistered_identities(self):
        rows = {'x': None, 'y': None}
        for groups in ({'a': {'x'}}, {'a': {'x'}, 'b': {'x', 'y'}}, {'a': {'x', 'y', 'z'}}):
            with self.assertRaises(ValueError):
                audit.join(rows, groups)

    def test_other_owner_or_approval_cannot_substitute(self):
        for key, value in [('source_sha256', replay.recovery.PUBLIC_SHA),
                           ('prior_sha256', [replay.D24J]), ('r6_sha256', '0' * 64),
                           ('runner_sha256', '1' * 64), ('release_authorized', True),
                           ('independent_acceptance', True)]:
            with self.assertRaisesRegex(ValueError, 'context'):
                audit.check_private(dict(self.data, **{key: value}), self.rows)

    def test_cannot_promote_legacy_or_skipped_case(self):
        for change in ('status', 'host', 'receipt'):
            altered = deepcopy(self.data)
            if change == 'status':
                altered['legacy'].update(status='PASS', returncode=0)
            elif change == 'host':
                key = next(k for k, v in altered['legacy']['outcomes'].items() if v == 'skipped')
                altered['legacy']['outcomes'][key] = 'passed'
            else:
                altered['modules'].popitem()
            with self.assertRaises(ValueError):
                audit.check_private(altered, self.rows)

    def test_identity_swap_and_exit_code_not_just_counts(self):
        for swap in (False, True):
            altered = deepcopy(self.data)
            record = altered['modules']['tests/test_u01_branch_integration.py']
            if swap:
                outcomes = record['outcomes']
                outcomes['0' * 64] = outcomes.pop(next(iter(outcomes)))
            else:
                record['returncode'] = 0
            with self.assertRaises(ValueError):
                audit.check_private(altered, self.rows)

    def test_public_receipt_cannot_replace_private_inputs(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(ValueError, 'R6 archive'):
                replay.stage(root / 'runtime', audit.EVIDENCE / 'DEV56_REPLAY.json')
            self.assertFalse((root / 'runtime').exists())

    def test_no_overwrite_and_no_unsafe_staging(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = b'original'
            pin = audit.digest(data)
            replay.write_verified(root, 'a/input', data, pin)
            with self.assertRaises(FileExistsError):
                replay.write_verified(root, 'a/input', data, pin)
            for name in ('bad/../path', '/absolute', 'a//b', 'a/./path'):
                with self.assertRaises(ValueError):
                    replay.write_verified(root, name, data, pin)
            with self.assertRaises(ValueError):
                replay.write_verified(root, 'wrong', b'modified', pin)
            self.assertEqual((root / 'a/input').read_bytes(), data)
            self.assertFalse((root / 'wrong').exists())

    def test_no_guest_credit_from_missing_inputs(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(audit.verify.VerificationError):
                audit.verify.aggregate(Path(tmp), replay.SOURCE)


if __name__ == '__main__':
    unittest.main()
