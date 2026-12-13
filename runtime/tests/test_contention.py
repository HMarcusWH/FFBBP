"""Coordinated races and optional transaction timing for the bounded synthetic journal."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
import statistics
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from ffbbp import advance_runtime as rt
from ffbbp.common import BudgetExceeded, Refusal


def edit(revision=1, value=4):
    return {'source': 'C-A', 'revision': revision, 'status': 'OBSERVED', 'value': value}


@contextmanager
def observe():
    """Instrument serial operations, including commit, after SQLite acquires the lock."""
    connect = rt.BoundedJournal._connect
    compute = rt._compute
    state = {'locked_computations': 0, 'computations': 0, 'write_ms': []}
    mode = None

    @contextmanager
    def timed(path, *, write=False):
        nonlocal mode
        with connect(path, write=write) as db:
            acquired = time.perf_counter_ns()
            mode = 'write' if write else 'read'
            try:
                yield db
            finally:
                end = time.perf_counter_ns()
                if write:
                    state['write_ms'].append((end - acquired) / 1e6)
                mode = None

    def counted(model):
        state['computations'] += 1
        if mode is not None:
            state['locked_computations'] += 1
        return compute(model)

    with patch.object(rt.BoundedJournal, '_connect', staticmethod(timed)), \
            patch.object(rt, '_compute', counted):
        yield state


class ContentionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.anchor = rt.BoundedJournal.initialize_receipt(self.root)
        self.path = self.root / rt.DATABASE

    def race(self, requests, anchor=None):
        # Both writers have validated the same predecessor and solved their
        # candidates before either can append. The loser also replays the winner.
        anchor = self.anchor if anchor is None else anchor
        gate = threading.Barrier(len(requests))
        seen = threading.local()
        compute = rt._compute

        def pause(model):
            result = compute(model)
            if (model.factors[0].revision == anchor['generation'] + 1
                    and not getattr(seen, 'waited', False)):
                seen.waited = True
                gate.wait(timeout=30)
            return result

        def submit(request):
            key, change = request
            try:
                return rt.BoundedJournal.revise(self.root, key, anchor, change)
            except Refusal as exc:
                return str(exc)

        with patch.object(rt, '_compute', pause), ThreadPoolExecutor(len(requests)) as pool:
            return list(pool.map(submit, requests))

    def test_equal_writers_commit_once(self):
        one, two = self.race([('same', edit())] * 2)
        self.assertIsInstance(one, dict)
        self.assertEqual(one, two)
        doc = rt.BoundedJournal.snapshot(self.root)
        self.assertEqual(doc['anchor'], one)
        self.assertEqual(len(doc['entries']), 2)

    def test_different_payload_same_key(self):
        outcomes = self.race([('same', edit()), ('same', edit(value=5))])
        self.assertEqual(outcomes.count('CO_BOUNDS_KEY_SUBSTITUTION'), 1)
        self.assertIn(rt.BoundedJournal.snapshot(self.root)['anchor'], outcomes)

    def test_stale_winner_cannot_be_overwritten(self):
        outcomes = self.race([('one', edit()), ('two', edit(value=5))])
        self.assertEqual(outcomes.count('CO_BOUNDS_STALE'), 1)
        current = rt.BoundedJournal.snapshot(self.root)['anchor']
        self.assertIn(current, outcomes)
        self.assertEqual(current['generation'], 1)

    def test_damage_between_verification_and_publication(self):
        # A writer can acquire and commit while the solve is in progress.
        # Neither an unchanged anchor nor canonical-equivalent text is enough.
        compute = rt._compute
        for i, (sql, reason) in enumerate((
                ("UPDATE history SET entry='{}'", 'HISTORY_CHANGED'),
                ("UPDATE history SET entry=entry || ' '", 'HISTORY_CHANGED'),
                ("UPDATE state SET anchor='{}'", 'HISTORY_CHANGED'),
                ('CREATE TABLE extra(id INTEGER)', 'SCHEMA'),
                ('DELETE FROM history', 'LENGTH'),
        )):
            with self.subTest(sql=sql):
                root = self.root / str(i)
                anchor = rt.BoundedJournal.initialize_receipt(root)

                def mutate(model):
                    if model.factors[0].revision:
                        with closing(sqlite3.connect(root / rt.DATABASE, timeout=1)) as conn:
                            conn.execute(sql)
                            conn.commit()
                    return compute(model)

                with patch.object(rt, '_compute', mutate), self.assertRaisesRegex(Refusal, reason):
                    rt.BoundedJournal.revise(root, 'update', anchor, edit())
                with closing(sqlite3.connect(root / rt.DATABASE)) as conn:
                    self.assertIsNone(conn.execute('SELECT 1 FROM history WHERE generation>0').fetchone())

    def test_unverified_competing_receipt_cannot_be_returned(self):
        # A racing append copies an authentic request, but changes the result.
        compute = rt._compute
        injected = False

        def mutate(model):
            nonlocal injected
            if model.factors[0].revision and not injected:
                injected = True
                rt.BoundedJournal.revise(self.root, 'same', self.anchor, edit())
                with closing(sqlite3.connect(self.path)) as conn:
                    row, = conn.execute('SELECT entry FROM history WHERE generation=1').fetchone()
                    forged = json.loads(row)
                    forged['result']['scope']['production_authorized'] = True
                    conn.execute('UPDATE history SET entry=? WHERE generation=1', (json.dumps(forged),))
                    conn.commit()
            return compute(model)

        with patch.object(rt, '_compute', mutate), self.assertRaisesRegex(Refusal, 'CERTIFICATE_BINDING'):
            rt.BoundedJournal.revise(self.root, 'same', self.anchor, edit())

    def test_rollback_and_retry(self):
        db = rt.BoundedJournal(self.root)
        for stage in ('after_insert', 'before_commit'):
            def interrupt(point):
                if point == stage:
                    raise RuntimeError(stage)
            with self.subTest(stage=stage), patch.object(db, '_checkpoint', interrupt), \
                    self.assertRaisesRegex(RuntimeError, stage):
                db.apply('same', self.anchor, edit())
            self.assertEqual(db.token(), self.anchor)
        receipt = db.apply('same', self.anchor, edit())
        self.assertEqual(receipt, db.token())

    def test_replay_and_solve_keep_all_integrals_outside_transactions(self):
        with observe() as stats:
            receipt = rt.BoundedJournal.revise(self.root, 'one', self.anchor, edit())
            self.assertEqual(stats['computations'], 2)
            self.assertEqual(rt.BoundedJournal.snapshot(self.root)['anchor'], receipt)
            self.assertEqual(stats['computations'], 4)
            self.assertEqual(rt.BoundedJournal.revise(self.root, 'one', self.anchor, edit()), receipt)
            self.assertEqual(stats['computations'], 6)
        self.assertEqual(stats['locked_computations'], 0)
        self.assertEqual(len(stats['write_ms']), 1)

    def test_last_slot_is_idempotent(self):
        anchor = self.anchor
        for revision in range(1, rt.MAX_GENERATIONS):
            anchor = rt.BoundedJournal.revise(self.root, f'edit{revision}', anchor,
                                               edit(revision, 4 + revision % 2))
        command = edit(rt.MAX_GENERATIONS)
        one, two = self.race([('last', command)] * 2, anchor=anchor)
        self.assertEqual(one, two)
        self.assertEqual(one['generation'], rt.MAX_GENERATIONS)
        self.assertEqual(rt.BoundedJournal.revise(self.root, 'last', anchor, command), one)
        with self.assertRaises(BudgetExceeded):
            rt.BoundedJournal.revise(self.root, 'extra', one, edit(rt.MAX_GENERATIONS + 1))


def benchmark(repeats=3):
    """Report originals, medians and exact posterior identities. No timing threshold in CI."""
    observations = []
    hashes = []
    for _ in range(repeats):
        with tempfile.TemporaryDirectory() as path:
            anchor = rt.BoundedJournal.initialize_receipt(path)
            elapsed = []
            posteriors = []
            with observe() as stats:
                for revision in range(1, rt.MAX_GENERATIONS + 1):
                    start = time.perf_counter_ns()
                    anchor = rt.BoundedJournal.revise(path, f'edit{revision}', anchor,
                                                      edit(revision, 4 + revision % 2))
                    elapsed.append((time.perf_counter_ns() - start) / 1e6)
                    posteriors.append(anchor['result_digest'])
            if len(stats['write_ms']) != rt.MAX_GENERATIONS:
                raise RuntimeError('One writer transaction per update expected')
            if hashes and hashes != posteriors:
                raise RuntimeError('Result digests changed across runs')
            hashes = posteriors
            observations.append(dict(stats, elapsed_ms=elapsed))
    median = statistics.median
    return {
        'profile': 'SYNTHETIC_1D_ONLY', 'updates_per_repeat': rt.MAX_GENERATIONS,
        'per_run': observations, 'ordered_result_digest': rt.digest(hashes),
        'median_total_write_ms': median(sum(r['write_ms']) for r in observations),
        'median_total_elapsed_ms': median(sum(r['elapsed_ms']) for r in observations),
        'median_last_write_ms': median(r['write_ms'][-1] for r in observations),
    }


if __name__ == '__main__':
    if sys.argv[1:] == ['--benchmark']:
        print(json.dumps(benchmark(), sort_keys=True))
    else:
        unittest.main()
