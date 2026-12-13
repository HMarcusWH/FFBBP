"""One private journal for the frozen U07-A shared count/operator example.

A command replaces exactly one source, never the estimate or the certificate.
U08's correction and file checks are reused. Existing journals are untouched.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict, replace
from fractions import Fraction
from pathlib import Path

from .advance_bounds import certify, verify as verify_bound
from .common import BudgetExceeded, NumericInconclusive, Refusal, canonical, digest
from .u07_count_laws import CountFactor
from .u07_joint_reference import COModel, QuadraturePolicy, solve
from .u07_operator_laws import OperatorFactor
from .u08_co_journal import (MAX_GENERATIONS, _initial_database, _journal_directory,
                             new_target, owner_identity, private_file,
                             require_private_dir, valid_key)

SCHEMA = 'FFBBP_SHARED_NB_NONLINEAR_O_JOURNAL_V3'
DATABASE = 'bounded_co.sqlite'
POLICY = QuadraturePolicy(48, 72, 1000, 2e-5)
TOLERANCE = Fraction(1, 50_000)
MAX_BYTES = 2_000_000
_TABLES = {
    'history': 'CREATE TABLE history(generation INTEGER PRIMARY KEY, entry TEXT NOT NULL)',
    'state': 'CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1), anchor TEXT NOT NULL)',
}


def initial_model() -> COModel:
    """Exact SHARED_NB_NONLINEAR_O input from scripts/u07_campaign.py."""
    count = CountFactor('C-A', 0, 0, 'A', lower=2, upper=2, exposure=1.3)
    observation = OperatorFactor('O-A', 0, (.6,), ((.15,),), reading=.7, scale=1.2)
    return COModel((.1,), ((.45,),), ('log_rate_A',), (count, observation))


def contract() -> dict:
    here = Path(__file__).parent
    files = ('advance_runtime.py', 'advance_bounds.py', 'u08_co_journal.py')
    hashes = {f: hashlib.sha256((here / f).read_bytes()).hexdigest() for f in files}
    return {
        'schema': SCHEMA, 'profile': 'SHARED_NB_NONLINEAR_O',
        'model_digest': initial_model().model_digest,
        'initial_source_digest': initial_model().source_digest,
        'policy': asdict(POLICY), 'maximum_mean_error': '0.00002',
        'maximum_variance_error': '0.00002', 'maximum_log_evidence_error': '0.00002',
        'maximum_revisions': MAX_GENERATIONS, 'maximum_sign_error': '0.00002',
        'owner_digest': digest({'u08': owner_identity(), 'additions': hashes}),
        'bounded_outputs': ['posterior_mean_axis_0', 'posterior_variance_axis_0',
                            'log_evidence', 'evidence', 'split_positive_probability_interval'],
        'scope': {'synthetic_only': True, 'physical_epochs_added': 0,
                  'external_custody': False, 'production_authorized': False,
                  'programme_release': 'DENY_FULL_RELEASE'},
    }


def _require(condition, code):
    if not condition:
        raise Refusal('CO_BOUNDS_' + code)


def _unique(items):
    result = dict(items)
    _require(len(result) == len(items), 'DUPLICATE_JSON_FIELD')
    return result


def read_json(raw: bytes | str):
    """Bounded, duplicate-free transport for CLI requests and receipts."""
    _require(type(raw) in (str, bytes), 'JSON_TYPE')
    if len(raw) > MAX_BYTES:
        raise BudgetExceeded('CO_BOUNDS_JSON_BUDGET')
    try:
        value = json.loads(raw, object_pairs_hook=_unique)
        canonical(value)  # Reject NaN and overflow to infinity, including nested fields.
        return value
    except (ValueError, RecursionError, OverflowError) as exc:
        raise Refusal('CO_BOUNDS_JSON') from exc


def _revise(old: COModel, change: dict) -> COModel:
    _require(type(change) is dict and set(change) == {'source', 'revision', 'status', 'value'},
             'COMMAND_FIELDS')
    source, revision = change['source'], change['revision']
    status, value = change['status'], change['value']
    _require(type(source) is str and source in ('C-A', 'O-A'), 'SOURCE')
    _require(type(status) is str and status in ('OBSERVED', 'UNAVAILABLE', 'WITHDRAWN'),
             'STATUS')
    _require(type(revision) is int and revision >= 1, 'REVISION')
    if status != 'OBSERVED':
        _require(value is None, 'NONOBSERVATION_VALUE')
    elif source == 'C-A':
        _require(type(value) is int and 0 <= value <= 10, 'COUNT')
    else:
        _require(type(value) in (float, int) and -3 <= value <= 3 and math.isfinite(value),
                 'READING')
    c, o = old.factors
    if source == 'C-A':
        c = replace(c, revision=revision, status=status, lower=value, upper=value)
    else:
        o = replace(o, revision=revision, status=status, reading=value)
    candidate = replace(old, factors=(c, o))
    # U08 enforces one changed source with a consecutive per-source revision.
    return new_target(old, candidate.spec())


def _decimal(value):
    # Limit exponent and mantissa before constructing an exact rational.
    _require(type(value) is str and len(value) <= 256 and
             re.fullmatch(r'-?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,3})?', value),
             'DECIMAL')
    return Fraction(value)


def _check_sign(result, bound):
    """The journal requires one supported split event, independent of smooth moments."""
    summary = result.get('numerical_summary')
    axes = bound.get('positive_axes')
    _require(result.get('schema') == 'U07_JOINT_REFERENCE_RESULT_V2'
             and type(summary) is dict and 'diagnostics' not in result and 'diagnostics' not in summary
             and 'positive_axis_probability_estimate' not in summary
             and type(axes) is list and len(axes) == 1
             and canonical(summary.get('positive_axes')) == canonical(axes),
             'SIGN_BINDING')
    row = axes[0]
    _require(type(row) is dict and set(row) == {
        'axis', 'use', 'probability_interval', 'midpoint', 'midpoint_error_upper'}
        and type(row['axis']) is int and row['axis'] == 0
        and row['use'] == 'SPLIT_INTERVAL_ONLY'
        and type(row['probability_interval']) is list and len(row['probability_interval']) == 2,
        'SIGN_SCHEMA')
    low, high = map(_decimal, row['probability_interval'])
    mid, error = _decimal(row['midpoint']), _decimal(row['midpoint_error_upper'])
    if not (0 <= low <= mid <= high <= 1 and high-low <= TOLERANCE
            and max(mid-low, high-mid) <= error <= TOLERANCE):
        raise NumericInconclusive('CO_BOUNDS_SIGN_PRECISION')


def _check_bound(model, result, bound):
    _require(type(bound) is dict and bound.get('status') == 'BOUNDED'
             and bound.get('source_digest') == model.source_digest
             and bound.get('model_digest') == model.model_digest
             and bound.get('result_digest') == digest(result)
             and bound.get('programme_release') == 'DENY_FULL_RELEASE'
             and bound.get('scope') == 'SYNTHETIC_1D_ONLY'
             and bound.get('order') == POLICY.high_order,
             'CERTIFICATE_BINDING')
    for k in ('mean_interval', 'variance_interval', 'evidence_interval'):
        _require(type(bound.get(k)) is list and len(bound[k]) == 2, 'INTERVAL')
    zlo, zhi = map(_decimal, bound['evidence_interval'])
    log_error = _decimal(bound.get('log_evidence_error_upper'))
    if not (0 < zlo <= zhi and 0 <= log_error <= TOLERANCE):
        raise NumericInconclusive('CO_BOUNDS_UNSUPPORTED_PRECISION')
    _check_sign(result, bound)
    summary = result['numerical_summary']
    for name, value in (('mean', summary['posterior_mean_estimate'][0]),
                        ('variance', summary['posterior_covariance_estimate'][0][0])):
        lo, hi = map(_decimal, bound[name + '_interval'])
        error = _decimal(bound.get(name + '_error_upper'))
        estimate = Fraction(value)
        if (lo > hi or (name == 'variance' and lo < 0)
                or not max(abs(estimate - lo), abs(estimate - hi)) <= error <= TOLERANCE):
            raise NumericInconclusive('CO_BOUNDS_UNSUPPORTED_PRECISION')


def _compute(model):
    result = solve(model, POLICY)
    bound = certify(model, result)
    _check_bound(model, result, bound)
    verify_bound(model, result, bound)
    return result, bound


def _entry(context, previous, key, change, result, certificate):
    generation = 0 if previous is None else previous['generation'] + 1
    request = {'key': key, 'expected': previous, 'change': change}
    binding = {'contract_digest': digest(context), 'generation': generation,
               'request_digest': digest(request), 'source_digest': result['source_digest'],
               'result_digest': digest(result), 'certificate_digest': digest(certificate)}
    receipt = {**binding, 'head': digest(binding)}
    return {'request': request, 'result': result, 'certificate': certificate,
            'receipt': receipt}


def _replay(document, expected_anchor):
    _require(type(document) is dict and set(document) == {'contract', 'entries', 'anchor'},
             'DOCUMENT')
    context = contract()
    _require(canonical(document['contract']) == canonical(context), 'CONTRACT')
    _require(canonical(document['anchor']) == canonical(expected_anchor), 'ANCHOR')
    entries = document['entries']
    _require(type(entries) is list and 1 <= len(entries) <= MAX_GENERATIONS + 1, 'LENGTH')
    previous, seen, model = None, set(), initial_model()
    for i, row in enumerate(entries):
        request = row['request']
        key, change = request['key'], request['change']
        valid_key(key)
        _require(key not in seen, 'REQUEST_KEY_REUSE')
        seen.add(key)
        if i == 0:
            _require(key == 'INITIALIZE' and change is None, 'GENESIS')
        else:
            model = _revise(model, change)
        result, bound = row['result'], row['certificate']
        # Reconstruct first from the commands, then from the saved model description.
        stored = COModel.from_spec(result['functional_target'])
        _require(canonical(model.spec()) == canonical(result['functional_target'])
                 and stored.source_digest == model.source_digest == result['source_digest']
                 and model.model_digest == result['model_digest'], 'SOURCE_TARGET')
        _check_bound(stored, result, bound)
        result, bound = _compute(stored)
        expected = _entry(context, previous, key, change, result, bound)
        _require(canonical(expected) == canonical(row), 'REPLAY_MISMATCH')
        previous = expected['receipt']
    _require(canonical(previous) == canonical(expected_anchor), 'FINAL_RECEIPT')
    return model


def _checked(document, expected_anchor):
    try:
        return _replay(document, expected_anchor)
    except Refusal:
        raise
    except (KeyError, ValueError, TypeError, ArithmeticError, IndexError, AttributeError,
            RecursionError) as exc:
        raise Refusal('CO_BOUNDS_MALFORMED_RECORD') from exc


def verify_export(document: dict, expected_anchor: dict, *, crosscheck=False):
    """Replay all receipts under a separately supplied head. Never writes a database."""
    _checked(document, expected_anchor)
    records = document['entries']
    report = {'verified_generations': len(records), 'anchor': expected_anchor,
              'full_targets_recomputed': True, 'certificates_recomputed': True,
              'independent_administration': False, 'programme_release': 'DENY_FULL_RELEASE'}
    if crosscheck:
        from ffbbp_research_reference.u07_independent_oracle import adaptive_reference
        deviations = []
        for row in records:
            original = row['result']
            model = COModel.from_spec(original['functional_target'])
            q = adaptive_reference(model, cutoff=10., epsabs=1e-11)
            s = original['numerical_summary']
            deltas = {'log_evidence': abs(s['log_evidence_estimate'] - q['log_evidence_estimate']),
                      'mean': abs(s['posterior_mean_estimate'][0] - q['mean_estimate'][0]),
                      'covariance': abs(s['posterior_covariance_estimate'][0][0]
                                        - q['covariance_estimate'][0][0])}
            if not all(math.isfinite(x) and x <= POLICY.diagnostic_tolerance
                       for x in deltas.values()):
                raise NumericInconclusive('CO_BOUNDS_ALTERNATE_INTEGRATION')
            deviations.append(deltas)
        report['adaptive_oracle'] = {'absolute_differences': deviations,
                                     'tolerance': POLICY.diagnostic_tolerance,
                                     'cutoff_sd': 10, 'rigorous_bound': False}
    return report


class BoundedJournal:
    """Single-writer SQLite transactions, bounded history, no external witness."""

    def __init__(self, root):
        self.root = require_private_dir(root)
        self.path = private_file(self.root / DATABASE)
        # Constructing an owner still immediately verifies the existing history.
        self.export()

    @classmethod
    def initialize(cls, root):
        cls.initialize_receipt(root)
        return cls(root)

    @classmethod
    def initialize_receipt(cls, root):
        """Publish verified genesis and return its own receipt, even with racing updates."""
        path = _journal_directory(root) / DATABASE
        with _initial_database(path, 'CO_BOUNDS') as staged:
            context = contract()
            result, bound = _compute(initial_model())
            first = _entry(context, None, 'INITIALIZE', None, result, bound)
            with cls._connect(staged, write=True) as db:
                for statement in _TABLES.values():
                    db.execute(statement)
                db.execute('INSERT INTO history VALUES(0,?)', (canonical(first).decode(),))
                db.execute('INSERT INTO state VALUES(1,?)', (canonical(first['receipt']).decode(),))
                db.commit()
            # Reopen the closed staged file and replay before exposing the final name.
            with cls._connect(staged) as db:
                document, _ = cls._load(db)
                _require(canonical(document['anchor']) == canonical(first['receipt']),
                         'STAGED_INITIAL_STATE')
        return first['receipt']

    @staticmethod
    @contextmanager
    def _connect(path, *, write=False):
        private_file(path)
        # Recovery from a hot rollback journal needs write permission even on open.
        uri = path.resolve().as_uri() + '?mode=rw'
        try:
            db = sqlite3.connect(uri, uri=True, timeout=30, isolation_level=None)
        except sqlite3.DatabaseError as exc:
            raise Refusal('CO_BOUNDS_OPEN') from exc
        try:
            db.execute('PRAGMA trusted_schema=OFF')
            if not write:
                db.execute('PRAGMA query_only=ON')
            db.execute('PRAGMA synchronous=FULL')
            db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            try:
                yield db
            finally:
                if db.in_transaction:
                    db.rollback()
        except sqlite3.DatabaseError as exc:
            raise Refusal('CO_BOUNDS_DATABASE') from exc
        finally:
            db.close()

    @staticmethod
    def _read_rows(db):
        """Copy the whole bounded state in one transaction, retaining exact JSON text."""
        actual = dict(db.execute('SELECT name,sql FROM sqlite_master'))
        _require(actual == _TABLES, 'SCHEMA')
        rows = db.execute('SELECT generation,entry FROM history ORDER BY generation LIMIT ?',
                          (MAX_GENERATIONS + 2,)).fetchall()
        anchors = db.execute('SELECT id,anchor FROM state').fetchall()
        _require(len(anchors) == 1 and anchors[0][0] == 1, 'STATE')
        _require(1 <= len(rows) <= MAX_GENERATIONS + 1, 'LENGTH')
        _require(all(index == i for i, (index, _) in enumerate(rows)), 'SEQUENCE')
        return tuple(entry for _, entry in rows), anchors[0][1]

    @staticmethod
    def _validate_rows(snapshot):
        entries, anchor = snapshot
        document = {'contract': contract(), 'anchor': read_json(anchor),
                    'entries': [read_json(entry) for entry in entries]}
        model = _checked(document, document['anchor'])
        return document, model

    @classmethod
    def _load(cls, db):
        return cls._validate_rows(cls._read_rows(db))

    @classmethod
    def _capture(cls, root):
        with cls._connect(require_private_dir(root) / DATABASE) as db:
            return cls._read_rows(db)

    @classmethod
    def snapshot(cls, root):
        """Single verified snapshot for one-shot readers. Never reused by later calls."""
        # Release the SQLite read lock before recomputing the historical integrals.
        return cls._validate_rows(cls._capture(root))[0]

    def export(self):
        return self.snapshot(self.root)

    def current(self):
        return self.export()['entries'][-1]

    def token(self):
        return self.current()['receipt']

    @staticmethod
    def _checkpoint(stage):
        """For process-death tests. No runtime request can specify a callback."""

    def apply(self, key: str, expected: dict, change: dict):
        """One atomic source replacement. Retry with original receipt and same key."""
        return self._transaction(self.root, key, expected, change, self._checkpoint)

    @classmethod
    def revise(cls, root, key: str, expected: dict, change: dict):
        """Verify and solve off-lock, then recheck the complete snapshot before append."""
        return cls._transaction(root, key, expected, change, cls._checkpoint)

    @staticmethod
    def _prior(document, key, expected, change):
        for entry in document['entries']:
            old = entry['request']
            if old['key'] == key:
                request = {'key': key, 'expected': expected, 'change': change}
                _require(canonical(old) == canonical(request), 'KEY_SUBSTITUTION')
                return entry['receipt']
        return None

    @classmethod
    def _transaction(cls, root, key, expected, change, checkpoint):
        valid_key(key)
        _require(key != 'INITIALIZE', 'RESERVED_KEY')
        _require(type(expected) is dict and type(change) is dict, 'REQUEST')
        # Reject Python-specific payloads and freeze before database work.
        try:
            expected = read_json(json.dumps(expected, allow_nan=False))
            change = read_json(json.dumps(change, allow_nan=False))
        except (ValueError, TypeError, RecursionError, OverflowError) as exc:
            raise Refusal('CO_BOUNDS_REQUEST_JSON') from exc
        root = require_private_dir(root)
        snapshot = cls._capture(root)
        document, model = cls._validate_rows(snapshot)
        prior = cls._prior(document, key, expected, change)
        if prior is not None:
            # A retry is a read of an already committed receipt, even at capacity.
            return prior
        _require(canonical(expected) == canonical(document['anchor']), 'STALE')
        if expected['generation'] >= MAX_GENERATIONS:
            raise BudgetExceeded('CO_BOUNDS_GENERATION_LIMIT')
        target = _revise(model, change)
        result, bound = _compute(target)
        new = _entry(document['contract'], expected, key, change, result, bound)
        receipt = new['receipt']
        entry_text = canonical(new).decode()
        receipt_text = canonical(receipt).decode()
        with cls._connect(require_private_dir(root) / DATABASE, write=True) as db:
            # Compare every row and the anchor. A matching head alone would let a
            # damaged historical row pass between verification and the commit.
            current = cls._read_rows(db)
            _require(canonical(contract()) == canonical(document['contract']), 'CONTRACT')
            if current == snapshot:
                db.execute('INSERT INTO history VALUES(?,?)', (receipt['generation'], entry_text))
                checkpoint('after_insert')
                db.execute('UPDATE state SET anchor=? WHERE id=1', (receipt_text,))
                checkpoint('before_commit')
                db.commit()
                checkpoint('after_commit')
                return receipt

        # A competing writer may have committed this same request. Only an
        # append to the exact original prefix is eligible. Replay the winner's
        # snapshot outside the writer transaction. Never rebase a stale edit.
        prefix = snapshot[0]
        _require(len(current[0]) > len(prefix) and current[0][:len(prefix)] == prefix,
                 'HISTORY_CHANGED')
        updated, _ = cls._validate_rows(current)
        prior = cls._prior(updated, key, expected, change)
        _require(prior is not None, 'STALE')
        return prior
