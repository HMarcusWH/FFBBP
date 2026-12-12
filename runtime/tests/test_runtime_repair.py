"""Genesis publication, read consistency and sign support in the private C/O owners."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from ffbbp import advance_runtime as rt, u08_co_journal as u08
from ffbbp.common import Refusal
from scripts import advance_runtime as cli


def command(*args):
    with redirect_stdout(io.StringIO()) as stream:
        status = cli.main(list(map(str, args)))
    if status != 0:
        raise AssertionError('CLI status ' + str(status))
    return json.loads(stream.getvalue())


class PublicationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_incomplete_database_is_never_published(self):
        with patch.object(rt.BoundedJournal, '_connect', side_effect=OSError('injected')):
            with self.assertRaisesRegex(OSError, 'injected'):
                rt.BoundedJournal.initialize(self.root)
        self.assertEqual(list(self.root.iterdir()), [])
        with patch.object(rt.BoundedJournal, '_load', side_effect=Refusal('readback')):
            with self.assertRaisesRegex(Refusal, 'readback'):
                rt.BoundedJournal.initialize(self.root)
        self.assertEqual(list(self.root.iterdir()), [])
        with patch.object(u08.os, 'fsync', side_effect=OSError('sync')):
            with self.assertRaisesRegex(OSError, 'sync'):
                rt.BoundedJournal.initialize(self.root)
        self.assertEqual(list(self.root.iterdir()), [])
        db = rt.BoundedJournal.initialize(self.root)
        self.assertEqual(db.token()['generation'], 0)
        self.assertEqual(db.path.stat().st_mode & 0o777, 0o600)

    def test_orphan_sidecar_and_existing_symlink_are_preserved(self):
        for suffix in ('-journal', '-shm', '-wal'):
            sidecar = self.root / (rt.DATABASE + suffix)
            sidecar.write_bytes(b'other store')
            with self.assertRaisesRegex(Refusal, 'ORPHAN_SIDECAR'):
                rt.BoundedJournal.initialize(self.root)
            self.assertEqual(sidecar.read_bytes(), b'other store')
            sidecar.unlink()
        final = self.root / rt.DATABASE
        final.symlink_to('absent')
        with self.assertRaisesRegex(Refusal, 'ALREADY_INITIALIZED'):
            rt.BoundedJournal.initialize(self.root)
        self.assertTrue(final.is_symlink())

    def test_competing_creators_cannot_overwrite(self):
        gate = threading.Barrier(2)
        def pause(stage):
            if stage == 'before_publish':
                gate.wait(timeout=30)
        def open_store(_):
            try:
                return rt.BoundedJournal.initialize_receipt(self.root)
            except Refusal as exc:
                return str(exc)
        with patch.object(u08, '_bootstrap_checkpoint', side_effect=pause):
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(open_store, (1, 2)))
        self.assertEqual(results.count('CO_BOUNDS_ALREADY_INITIALIZED'), 1)
        self.assertIn(rt.BoundedJournal(self.root).token(), results)
        self.assertEqual(list(self.root.iterdir()), [self.root / rt.DATABASE])

    def test_exits_on_each_side_of_publication(self):
        code = """import os,sys
from ffbbp import advance_runtime as rt, u08_co_journal as u08
u08._bootstrap_checkpoint=lambda p: os._exit(73) if p==sys.argv[2] else None
if sys.argv[3]=='bounded':
    rt.BoundedJournal.initialize(sys.argv[1])
else:
    u08.COJournal.initialize(sys.argv[1], rt.initial_model(), rt.POLICY)
"""
        for route, filename, cls in [('bounded',rt.DATABASE,rt.BoundedJournal),
                                     ('u08','u08_co.sqlite',u08.COJournal)]:
            for stage in ('before_setup', 'before_publish', 'after_publish'):
                with self.subTest(route=route, stage=stage):
                    root = self.root / route / stage
                    run = subprocess.run(
                        [sys.executable, '-B', '-c', code, str(root), stage, route],
                        capture_output=True, timeout=120,
                        env={**os.environ,'PYTHONPATH':str(Path(rt.__file__).resolve().parents[1])},
                    )
                    self.assertEqual(run.returncode, 73, run.stderr.decode())
                    self.assertEqual((root / filename).exists(), stage == 'after_publish')
                    args = () if route == 'bounded' else (rt.initial_model(), rt.POLICY)
                    if stage == 'after_publish':
                        with self.assertRaisesRegex(Refusal, 'ALREADY_INITIALIZED'):
                            cls.initialize(root, *args)
                    else:
                        cls.initialize(root, *args)
                    self.assertEqual(cls(root).token()['generation'], 0)

    def test_directory_sync_error_after_publication_keeps_complete_genesis(self):
        with patch.object(u08, '_sync_directory', side_effect=OSError('sync')):
            with self.assertRaisesRegex(OSError, 'sync'):
                rt.BoundedJournal.initialize_receipt(self.root)
        db = rt.BoundedJournal(self.root)
        self.assertEqual(db.token()['generation'], 0)
        with self.assertRaisesRegex(Refusal, 'ALREADY_INITIALIZED'):
            rt.BoundedJournal.initialize(self.root)

    def test_u08_reads_are_transactional(self):
        db = u08.COJournal.initialize(self.root, rt.initial_model(), rt.POLICY)
        with db._db(readonly=True) as conn:
            self.assertTrue(conn.in_transaction)
        self.assertEqual(u08.verify_export(db.export(), db.token())['verified_generations'], 1)
        with patch.object(db, '_rows_checked', wraps=db._rows_checked) as check:
            current = db.current()
            self.assertEqual(check.call_count, 1)
        self.assertEqual(current, {'snapshot':db.inspect(), 'token':db.token()})
        bad = {**db.token(), 'generation':False}
        candidate = rt._revise(rt.initial_model(), dict(source='C-A', revision=1,
                                                       status='OBSERVED', value=4))
        with self.assertRaisesRegex(Refusal, 'STALE_SOURCE_TOKEN'):
            db.reserve('bad', bad, candidate.spec())

    def test_u08_cli_and_wsgi_current_match(self):
        from ffbbp.u08_co_wsgi import COApplication
        db = u08.COJournal.initialize(self.root, rt.initial_model(), rt.POLICY)
        expected = db.current()
        secret = 'x' * 40
        app = COApplication(self.root, secret)
        status = []
        env = {'REMOTE_ADDR':'127.0.0.1', 'HTTP_AUTHORIZATION':'Bearer ' + secret,
               'REQUEST_METHOD':'GET', 'PATH_INFO':'/current'}
        with patch.object(u08.COJournal, 'token', side_effect=AssertionError('second read')):
            response = app(env, lambda code, headers: status.append(code))
        self.assertEqual(status, ['200 OK'])
        self.assertEqual(rt.read_json(b''.join(response)), expected)
        source = Path(rt.__file__).resolve().parents[1]
        run = subprocess.run(
            [sys.executable,'-B',str(source / 'scripts/u08_co_cli.py'),'inspect','--root',str(self.root)],
            capture_output=True, timeout=120, env={**os.environ,'PYTHONPATH':str(source)})
        self.assertEqual(run.returncode, 0, run.stderr.decode())
        self.assertEqual(rt.read_json(run.stdout), expected)



class SnapshotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_one_verified_snapshot_per_command_no_stale_cache(self):
        with patch.object(rt, '_replay', wraps=rt._replay) as verify:
            t = command('init', self.root)
            self.assertEqual(verify.call_count, 1)
            token_file = self.root / 'anchor'
            token_file.write_text(json.dumps(t))
            change = dict(source='O-A', revision=1, status='UNAVAILABLE', value=None)
            verify.reset_mock()
            t2 = command('revise', self.root, 'adjust', token_file, json.dumps(change))
            self.assertEqual(verify.call_count, 1)
            self.assertEqual(t2['generation'], 1)
            verify.reset_mock()
            doc = command('export', self.root)
            self.assertEqual(verify.call_count, 1)
            for op, expected in [('token', t2), ('current', doc['entries'][-1])]:
                verify.reset_mock()
                with patch.object(rt, '_compute', wraps=rt._compute) as compute:
                    self.assertEqual(command(op, self.root), expected)
                self.assertEqual(compute.call_count, 2)
                self.assertEqual(verify.call_count, 1)
            self.assertEqual(rt.verify_export(doc, t2)['anchor'], t2)
            self.assertEqual(verify.call_count, 2)
            doc['anchor'].clear()
            self.assertEqual(command('token', self.root), t2)

    def test_only_supported_positive_event_is_exposed(self):
        rt.BoundedJournal.initialize_receipt(self.root)
        for record in (command('current', self.root), rt.BoundedJournal(self.root).current()):
            self.assertNotIn('legacy_', json.dumps(record))
            self.assertNotIn('positive_axis_probability_estimate', json.dumps(record))
            axes = record['result']['numerical_summary']['positive_axes']
            self.assertEqual(axes, record['certificate']['positive_axes'])
            self.assertEqual(axes[0]['use'], 'SPLIT_INTERVAL_ONLY')
            lo, hi = map(rt._decimal, axes[0]['probability_interval'])
            self.assertTrue(0.69178 < lo <= hi < 0.69179)
            self.assertLessEqual(hi - lo, rt.TOLERANCE)

    def test_unsupported_or_rebound_sign_cannot_enter_journal(self):
        result, bound = rt._compute(rt.initial_model())
        for mutation in [{'axis':False}, {'legacy_estimate':0.25}, {'use':'UNAVAILABLE'},
                         {'probability_interval':['0','1']}, {'midpoint':'0.5'},
                         {'midpoint_error_upper':'0'}, {'midpoint_error_upper':'1'}]:
            with self.subTest(mutation=mutation), self.assertRaises(Refusal):
                candidate = copy.deepcopy(result)
                candidate['numerical_summary']['positive_axes'][0].update(mutation)
                forged = {**bound, 'positive_axes':candidate['numerical_summary']['positive_axes'],
                          'result_digest':rt.digest(candidate)}
                rt._check_bound(rt.initial_model(), candidate, forged)
        with self.assertRaises(Refusal):
            rt._check_bound(rt.initial_model(), result, {**bound, 'positive_axes':[]})
        legacy = copy.deepcopy(result)
        legacy['numerical_summary']['diagnostics'] = {'legacy_positive_node_sum':[0.5]}
        with self.assertRaises(Refusal):
            rt._check_bound(rt.initial_model(), legacy, {**bound, 'result_digest':rt.digest(legacy)})


if __name__ == '__main__':
    unittest.main()
