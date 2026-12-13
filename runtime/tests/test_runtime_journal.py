"""Transactional correction, replay, and scope checks for the bounded C/O journal."""
from __future__ import annotations

import copy
import json
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from ffbbp import advance_runtime as rt
from ffbbp.common import NumericInconclusive, Refusal, canonical
from ffbbp.u07_joint_reference import solve


def edit(value=5, source='C-A', status='OBSERVED', rev=1):
    return {'source': source, 'revision': rev, 'status': status, 'value': value}


def rebind(document):
    """An owner could re-hash an edited result. The verifier must still reject it."""
    row = document['entries'][-1]
    command = row['request']
    forged = rt._entry(document['contract'], command['expected'], command['key'],
                       command['change'], row['result'], row['certificate'])
    document['entries'][-1] = forged
    document['anchor'] = forged['receipt']


class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'journal'
        self.db = rt.BoundedJournal.initialize(self.root)
        self.anchor = self.db.token()

    def test_exact_frozen_case_and_unpromoted_diagnostics(self):
        row = self.db.current()
        self.assertEqual(self.anchor['source_digest'],
                         'f9f18d7d3768f42bb7cf0d24cb93ec232474875afa832059c348fd19378fa72a')
        self.assertEqual(row['result'], solve(rt.initial_model(), rt.POLICY))
        self.assertFalse(row['result']['scope']['certified_total_error'])
        self.assertFalse(row['result']['scope']['production_authorized'])
        self.assertEqual(row['certificate']['status'], 'BOUNDED')
        self.assertEqual(rt.contract()['scope']['programme_release'], 'DENY_FULL_RELEASE')

    def test_revise_withdraw_restore_and_reopen(self):
        first = self.db.current()['result']
        t = self.anchor
        for i, change in enumerate([edit(), edit(None, status='WITHDRAWN', rev=2), edit(2, rev=3)]):
            t = self.db.apply('k' + str(i), t, change)
        reopened = rt.BoundedJournal(self.root)
        self.assertEqual(reopened.token(), t)
        self.assertNotEqual(t['source_digest'], self.anchor['source_digest'])
        self.assertEqual(first['numerical_summary'], reopened.current()['result']['numerical_summary'])
        self.assertEqual(rt.verify_export(reopened.export(), t)['verified_generations'], 4)

    def test_unavailable_is_not_zero_and_neutral_updates_restore_prior(self):
        a = self.db.apply('zero', self.anchor, edit(0))
        zero = self.db.current()['result']['numerical_summary']['posterior_mean_estimate']
        b = self.db.apply('gone', a, edit(None, status='UNAVAILABLE', rev=2))
        gone = self.db.current()['result']['numerical_summary']['posterior_mean_estimate']
        self.assertNotEqual(zero, gone)
        self.db.apply('withdraw-o', b, edit(None, 'O-A', 'WITHDRAWN'))
        row = self.db.current()
        self.assertAlmostEqual(row['result']['numerical_summary']['posterior_mean_estimate'][0],
                               .1, places=12)
        lo, hi = map(rt._decimal, row['certificate']['evidence_interval'])
        self.assertTrue(lo <= 1 <= hi)

    def test_idempotent_after_later_revision(self):
        a = self.db.apply('first', self.anchor, edit())
        b = self.db.apply('second', a, edit(-.4, 'O-A'))
        self.assertEqual(a, self.db.apply('first', self.anchor, edit()))
        with self.assertRaises(Refusal):
            self.db.apply('first', self.anchor, edit(3))
        with self.assertRaises(Refusal):
            self.db.apply('stale', a, edit(2, rev=2))
        self.assertEqual(self.db.token(), b)

    def test_malformed_and_unsupported_commands(self):
        for bad in (edit(True), edit(11), edit(-1), edit(1.0), edit(3.1, 'O-A'),
                    edit(float('nan'), 'O-A'), edit(True, 'O-A'), edit(source='C-B'),
                    edit(status='WITHDRAWN'), edit(None, status='SCHEDULED_MISSING'),
                    edit(rev=2), edit(rev=True), edit(rev=0), edit() | {'exposure': 2},
                    edit() | {'certificate': {}}, {}, None):
            with self.subTest(change=bad), self.assertRaises(Refusal):
                self.db.apply('bad', self.anchor, bad)
        for key in ('INITIALIZE', '', 'x\n', '../', 'x' * 97):
            with self.subTest(key=key), self.assertRaises(Refusal):
                self.db.apply(key, self.anchor, edit())
        with self.assertRaises(Refusal):
            self.db.apply('boolean-generation', self.anchor | {'generation': False}, edit())
        self.assertEqual(self.anchor, self.db.token())

    def test_certificate_failure_leaves_no_effect_and_key_can_retry(self):
        original = rt.certify

        def fail(model, result):
            if model.factors[0].revision:
                raise NumericInconclusive('injected')
            return original(model, result)

        with patch.object(rt, 'certify', side_effect=fail), self.assertRaisesRegex(
                NumericInconclusive, 'injected'):
            self.db.apply('correct', self.anchor, edit())
        self.assertEqual(self.anchor, self.db.token())
        self.assertEqual(self.db.apply('correct', self.anchor, edit())['generation'], 1)

    def test_unrelated_enclosure_is_never_committed(self):
        original = rt.certify

        def substitute(model, result):
            certificate = original(model, result)
            if model.factors[0].revision:
                # A plausible, well-formed wrong lower bound with all digest labels intact.
                certificate['evidence_interval'] = ['0.11', '0.12']
            return certificate

        with patch.object(rt, 'certify', side_effect=substitute), self.assertRaises(Refusal):
            self.db.apply('swap', self.anchor, edit())
        self.assertEqual(self.anchor, self.db.token())

    def test_fail_closed_certificate_validation(self):
        row = self.db.current()
        mutations = [{'source_digest': 'other'}, {'status': 'PASS'}, {'evidence_interval': ['0', '1']},
                     {'mean_interval': ['-1', '1']}, {'mean_interval': ['0', '-1']},
                     {'mean_error_upper': 'NaN'}, {'mean_error_upper': '1e10000'},
                     {'mean_error_upper': '0.1'}, {'mean_error_upper': '-1'}]
        mutations += [{'variance_error_upper': '1'}, {'variance_interval': ['-1', '0']},
                      {'log_evidence_error_upper': '0.1'}, {'result_digest': 'wrong'},
                      {'programme_release': 'ACCEPTED'}, {'scope': 'REAL'}]
        for mutation in mutations:
            with self.subTest(mutation=mutation), self.assertRaises(Refusal):
                rt._check_bound(rt.initial_model(), row['result'], row['certificate'] | mutation)

    def test_rebound_false_certificates_and_results_fail_offline_recomputation(self):
        a = self.db.apply('a', self.anchor, edit())
        original = self.db.export()
        self.assertEqual(rt.verify_export(original, a)['anchor'], a)
        for attack in ('scope', 'covariance', 'arbitrary_evidence', 'different_request', 'ancestry'):
            doc = copy.deepcopy(original)
            entry = doc['entries'][-1]
            if attack == 'scope':
                entry['result']['scope']['production_authorized'] = True
            if attack == 'covariance':
                entry['result']['numerical_summary']['posterior_covariance_estimate'][0][0] += .2
            if attack == 'arbitrary_evidence':
                entry['certificate']['evidence_interval'] = ['2', '3']
            if attack == 'different_request':
                entry['request']['change']['value'] = 1
            if attack == 'ancestry':
                entry['request']['expected']['head'] = '0' * 64
            rebind(doc)
            with self.subTest(attack=attack), self.assertRaises(Refusal):
                rt.verify_export(doc, doc['anchor'])

    def test_anchor_prevents_truncation_and_document_injection(self):
        earlier = self.db.export()
        a = self.db.apply('a', self.anchor, edit())
        with self.assertRaises(Refusal):
            rt.verify_export(earlier, a)
        for bad in (None, {}, {'entries': []}, earlier | {'bad': 1},
                    earlier | {'contract': {}}):
            with self.assertRaises(Refusal):
                rt.verify_export(bad, self.anchor)

    def test_damaged_journal_and_insecure_files_refused(self):
        with self.assertRaises(Refusal):
            rt.BoundedJournal.initialize(self.root)
        self.db.path.chmod(0o644)
        with self.assertRaises(Refusal):
            rt.BoundedJournal(self.root)
        self.db.path.chmod(0o600)
        with closing(sqlite3.connect(self.db.path)) as conn:
            conn.execute("UPDATE history SET entry='{}' WHERE generation=0")
            conn.commit()
        with self.assertRaises(Refusal):
            rt.BoundedJournal(self.root)

    def test_duplicate_keys_nonfinite_and_oversize_transport_refused(self):
        for raw in ('{"status":1,"status":2}', '[NaN]', '[1e309]', ' ' * (rt.MAX_BYTES + 1)):
            with self.assertRaises(Refusal):
                rt.read_json(raw)

    def test_concurrent_writers_one_head(self):
        def attempt(n):
            try:
                return self.db.apply('r' + str(n), self.anchor, edit(n))
            except Refusal as exc:
                return str(exc)

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(attempt, (3, 5)))
        self.assertEqual(outcomes.count('CO_BOUNDS_STALE'), 1)
        self.assertIn(self.db.token(), outcomes)
        self.assertEqual(self.db.token()['generation'], 1)

    def test_real_process_exit_transaction_boundaries(self):
        code = """import json,os,sys
from ffbbp.advance_runtime import BoundedJournal
j=BoundedJournal(sys.argv[1])
j._checkpoint=lambda stage: os._exit(74) if stage==sys.argv[2] else None
j.apply('once',json.loads(sys.argv[3]),json.loads(sys.argv[4]))
"""
        for point in ('after_insert', 'before_commit', 'after_commit'):
            with self.subTest(point=point):
                root = self.root / point
                rt.BoundedJournal.initialize(root)
                run = subprocess.run([sys.executable, '-B', '-c', code, str(root), point,
                                      json.dumps(self.anchor), json.dumps(edit())],
                                     env={**os.environ, 'PYTHONPATH': str(Path(rt.__file__).resolve().parents[1])},
                                     capture_output=True, timeout=120)
                self.assertEqual(run.returncode, 74, run.stderr.decode())
                reopened = rt.BoundedJournal(root)
                self.assertEqual(reopened.token()['generation'], int(point == 'after_commit'))
                receipt = reopened.apply('once', self.anchor, edit())
                self.assertEqual(reopened.token(), receipt)
                exported = rt.read_json(canonical(reopened.export()))
                self.assertEqual(rt.verify_export(exported, receipt)['verified_generations'], 2)


if __name__ == '__main__':
    unittest.main()
