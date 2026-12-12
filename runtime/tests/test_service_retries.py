"""Private R90/R92 read isolation and lost-reply recovery, using the frozen synthetic fixtures."""
from contextlib import closing
import io
import json
import os
from pathlib import Path
import runpy
import secrets
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from ffbbp import p1_c1_six_profile_v2 as shapes
from ffbbp import r90_native_owner as owner
from ffbbp import r92_synthetic_service_v1 as service
from ffbbp.r93_external_custody_v1 import snapshot_db


BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / 'regression/legacy/fixtures'
INPUTS = FIXTURES / 'r90/external'
MODEL = INPUTS / 'r83/fixtures/R83_SYNTHETIC_JOINT_LAW.json'
PROTOCOL = INPUTS / 'r88/fixtures/R88_FROZEN_PROTOCOL.json'
WORKER = FIXTURES / 'r93/code/r92_process_worker.py'
ENCODE = runpy.run_path(str(INPUTS / 'r88/code/r88_bridge.py'))['event_payload']
SOURCE = json.loads(PROTOCOL.read_bytes())


def open_service(root, mode='all_scores', *, create=False):
    return service.SyntheticResearchService(
        root, fixture_path=MODEL, source_protocol_path=PROTOCOL, mode=mode, create=create)


def packet(svc, epoch, revision, kind='UNAVAILABLE', high=None, low=None):
    return dict(schema=service.MUTATION,
                shape_request=shapes.synthetic_request('INSPECT_SYNTHETIC_SOFT_POSTERIOR'),
                event=ENCODE(SOURCE, epoch, revision, svc.mode, kind, high, low),
                expected_head=svc.state()['journal_head'])


class ServiceRetries(unittest.TestCase):
    def root(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name).resolve()

    def worker(self, svc, req, action, name='lost', wait=False):
        file = svc.root / name
        file.write_text(json.dumps(req))
        args = [sys.executable, '-B', str(WORKER), '--root', str(svc.root),
                '--fixture', str(MODEL), '--protocol', str(PROTOCOL),
                '--mode', svc.mode, '--action', action, '--packet', str(file)]
        if wait:
            args += ['--ready', str(file.with_suffix('.ready')), '--go', str(svc.root / 'go')]
        return subprocess.Popen(args, env=dict(os.environ, PYTHONPATH=str(BASE / 'source')),
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def test_exact_retry_recovers_the_original_prefix_after_corrections(self):
        for mode in ('all_scores', 'high_only'):
            with self.subTest(mode=mode):
                s = open_service(self.root(), mode, create=True)
                first = packet(s, 0, 1)
                receipt = s.submit_revision(first)
                s.submit_revision(packet(s, 0, 2, 'RETRACT'))
                s.submit_revision(packet(s, 1, 1))
                now = s.state()
                self.assertEqual(open_service(s.root, mode).submit_revision(first),
                                 dict(receipt, status='IDEMPOTENT_DUPLICATE'))
                self.assertEqual(s.state(), now)
                self.assertEqual(now['active_epoch_ids'], [1])
                # The original event cannot be reattached to a different parent.
                for head, reason in [(receipt['head'], 'STALE_EXPECTED_HEAD'),
                                     (now['journal_head'], 'STALE_REVISION')]:
                    with self.assertRaisesRegex(owner.Refusal, reason):
                        s.submit_revision(dict(first, expected_head=head))

    def test_same_revision_different_content_is_never_an_acknowledgement(self):
        s = open_service(self.root(), create=True)
        a = packet(s, 0, 1)
        b = packet(s, 0, 1, 'AVAILABLE_EMPTY', 0, 0)
        s.submit_revision(a)
        now = s.state()
        with self.assertRaisesRegex(owner.Refusal, 'STALE_EXPECTED_HEAD'):
            s.submit_revision(b)
        with self.assertRaisesRegex(owner.Refusal, 'CONFLICTING_DUPLICATE'):
            s.submit_revision(dict(b, expected_head=now['journal_head']))
        with self.assertRaisesRegex(owner.Refusal, 'SOURCE_EVENT_DIGEST_INVALID'):
            s.submit_revision(dict(a, event=dict(a['event'], factor_digest='f' * 64)))
        shape = dict(a['shape_request'], operation='READ_ONLY_SYNTHETIC_REPLAY')
        with self.assertRaisesRegex(service.Refusal, 'OPERATION_NOT_MUTATION_ELIGIBLE'):
            s.submit_revision(dict(a, shape_request=shape))
        self.assertEqual(s.state(), now)

    def test_lost_final_ack_in_both_score_modes_and_independent_read(self):
        for mode in ('all_scores', 'high_only'):
            with self.subTest(mode=mode):
                s = open_service(self.root(), mode, create=True)
                for i in range(1, 12):
                    s.submit_revision(packet(s, 0, i))
                final = packet(s, 0, 12)
                with self.worker(s, final, 'crash-postcommit') as worker:
                    result = worker.communicate(timeout=20)
                    self.assertEqual(worker.returncode, 63, result)
                reopened = open_service(s.root, mode)
                before = reopened.state()
                self.assertEqual(before['journal_length'], 12)
                for req in (final, dict(final, expected_head=before['journal_head'])):
                    duplicate = reopened.submit_revision(req)
                    self.assertEqual(duplicate['status'], 'IDEMPOTENT_DUPLICATE')
                    self.assertEqual(duplicate['head'], before['journal_head'])
                    self.assertEqual(duplicate['journal_length'], 12)
                    self.assertFalse(duplicate['full_release_authorized'])
                with self.assertRaisesRegex(service.Refusal, 'R92_REVISION_BUDGET_EXHAUSTED'):
                    reopened.submit_revision(packet(reopened, 0, 13))
                self.assertEqual(reopened.state(), before)
                witness = snapshot_db(reopened.path, s.policy['fixture_sha256'],
                                      s.policy['source_protocol_sha256'], PROTOCOL)
                self.assertEqual(witness['head'], before['journal_head'])
                self.assertEqual(witness['length'], 12)

    def test_concurrent_exact_retries_on_last_slot_append_once(self):
        s = open_service(self.root(), create=True)
        for i in range(1, 12):
            s.submit_revision(packet(s, 0, i))
        final = packet(s, 0, 12)
        workers = []
        try:
            for name in ('one', 'two'):
                workers.append(self.worker(s, final, 'apply', name, wait=True))
            deadline = time.monotonic() + 15
            while not all((s.root / (name + '.ready')).exists() for name in ('one', 'two')):
                self.assertLess(time.monotonic(), deadline)
                time.sleep(.01)
            (s.root / 'go').touch()
            replies = []
            for child in workers:
                out, err = child.communicate(timeout=20)
                self.assertEqual(child.returncode, 0, err)
                result = json.loads(out)
                self.assertEqual(result['status'], 'DONE', result)
                replies.append(result['data'])
        finally:
            for child in workers:
                if child.poll() is None:
                    child.kill()
                child.communicate()
        self.assertCountEqual([r['status'] for r in replies], ['ACCEPTED_UNAVAILABLE', 'IDEMPOTENT_DUPLICATE'])
        self.assertEqual(replies[0]['head'], replies[1]['head'])
        self.assertEqual(s.state()['journal_length'], 12)

    def test_reader_keeps_a_consistent_snapshot_across_a_concurrent_commit(self):
        for read in ('verify', 'snapshot'):
            with self.subTest(read=read):
                s = open_service(self.root(), create=True)
                # WAL here lets a second connection commit while the reader is open.
                # Production databases keep their normal SQLite rollback journal.
                with closing(sqlite3.connect(s.path)) as db:
                    self.assertEqual(db.execute('PRAGMA journal_mode=WAL').fetchone()[0], 'wal')
                reader = s._open_owner()
                first = packet(s, 0, 1)
                before = getattr(reader, read)()
                writes = []

                class Interleaved(sqlite3.Connection):
                    def execute(db, sql, *args):
                        if 'FROM revisions' in sql:
                            self.assertTrue(db.in_transaction)
                            writes.append(s.submit_revision(first))
                        return super().execute(sql, *args)

                conn = sqlite3.connect(s.path, isolation_level=None, factory=Interleaved)
                with patch.object(reader, '_db', return_value=conn):
                    self.assertEqual(getattr(reader, read)(), before)
                self.assertEqual(len(writes), 1)
                self.assertEqual(reader.verify()['head'], writes[0]['head'])
                self.assertEqual(reader.snapshot()['journal_length'], 1)

    def test_io_failure_before_publication_leaves_room_for_initialization(self):
        root = self.root()
        with patch.object(owner.R90NativeOwner, '_scan', side_effect=OSError('bootstrap failure')):
            with self.assertRaisesRegex(OSError, 'bootstrap failure'):
                open_service(root, create=True)
        self.assertEqual(list(root.iterdir()), [])
        s = open_service(root, create=True)
        self.assertEqual(stat.S_IMODE(s.path.stat().st_mode), 0o600)
        self.assertEqual(s.state()['journal_head'], owner.GENESIS)

    def test_process_exit_on_either_side_of_publication(self):
        # A forced exit skips Python cleanup. Check the real public filename
        # independently of any private staging directory left behind.
        script = """
import os, sys
from ffbbp import r92_synthetic_service_v1 as s
link = os.link
def publish(staged, destination):
    if sys.argv[4] == 'after':
        link(staged, destination)
    os._exit(73)
os.link = publish
s.SyntheticResearchService(sys.argv[1], fixture_path=sys.argv[2],
    source_protocol_path=sys.argv[3], mode='all_scores', create=True)
"""
        for stage in ('before', 'after'):
            with self.subTest(stage=stage):
                root = self.root()
                run = subprocess.run([sys.executable, '-B', '-c', script,
                                      str(root), str(MODEL), str(PROTOCOL), stage],
                                     env=dict(os.environ, PYTHONPATH=str(BASE / 'source')),
                                     capture_output=True, timeout=20)
                self.assertEqual(run.returncode, 73, run.stderr)
                self.assertEqual((root / 'r92_exact_r90_owner.sqlite3').exists(), stage == 'after')
                recovered = open_service(root, create=(stage == 'before'))
                self.assertEqual(recovered.state()['journal_head'], owner.GENESIS)
                self.assertEqual(recovered.submit_revision(packet(recovered, 0, 1))['journal_length'], 1)

    def test_routing_requires_operator_even_for_exact_retry(self):
        s = open_service(self.root(), create=True)
        tokens = {key: secrets.token_urlsafe(48) for key in ('operator', 'reader', 'auditor')}
        app = service.LocalAuthenticatedApp(s, tokens)

        def call(role, req):
            raw = json.dumps(req, sort_keys=True).encode()
            env = {'REMOTE_ADDR': '127.0.0.1', 'HTTP_HOST': 'localhost',
                   'HTTP_AUTHORIZATION': 'Bearer ' + tokens[role],
                   'PATH_INFO': '/r92/v1/revisions', 'REQUEST_METHOD': 'POST',
                   'CONTENT_TYPE': 'application/json', 'CONTENT_LENGTH': str(len(raw)),
                   'wsgi.input': io.BytesIO(raw)}
            status = []
            result = b''.join(app(env, lambda code, headers: status.append(code)))
            return status[0], json.loads(result)

        request = packet(s, 0, 1)
        code, original = call('operator', request)
        self.assertEqual(code, '200 OK')
        self.assertEqual(call('reader', request)[0], '403 Forbidden')
        self.assertEqual(call('auditor', request)[0], '403 Forbidden')
        self.assertEqual(call('operator', request),
                         ('200 OK', dict(original, status='IDEMPOTENT_DUPLICATE')))
        self.assertEqual(s.state()['journal_length'], 1)

    def test_competing_initializer_never_replaces_a_file(self):
        root = self.root()
        link = os.link

        def publish(staged, destination):
            destination.write_bytes(b'other writer')
            link(staged, destination)

        with patch.object(owner.os, 'link', side_effect=publish):
            with self.assertRaisesRegex(owner.Refusal, 'EXISTING_OR_NONFILE_JOURNAL'):
                open_service(root, create=True)
        winner, = root.iterdir()
        self.assertEqual(winner.read_bytes(), b'other writer')

    def test_no_retry_before_full_chain_verification(self):
        s = open_service(self.root(), create=True)
        req = packet(s, 0, 1)
        s.submit_revision(req)
        with closing(sqlite3.connect(s.path)) as db, db:
            db.execute("UPDATE identity SET count=0")
        with self.assertRaisesRegex(owner.Refusal, 'COMMITTED_HEAD_OR_COUNT_MISMATCH'):
            s.submit_revision(req)


if __name__ == '__main__':
    unittest.main()
