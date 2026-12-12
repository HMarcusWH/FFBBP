"""R6A: atomic fail-closed generation-zero commitment guard for the two R5 journals.

Adds a transaction-enforced SQLite pre-initial-correction refusal, without
modifying either native H/G/C/O law or the R5 source. Strictly private synthetic
reference, with no independently administered SQLite administrator/trust root.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import sqlite3
from typing import Any

from ffbbp import p1p2_r5_dispatch as r5

SCHEMA = 'FFBBP_P1P2_R6A_INITIAL_COMMIT_CONTINUITY_V1'
RELEASE = 'DENY_FULL_RELEASE'
TRIGGER_PREFIX = 'r6a_guard_'


class Refusal(ValueError):
    """Fail-closed R6A boundary, not an inference result."""


class Stale(Refusal):
    pass


# These are persistent database triggers, not connection-local TEMP guards.
# SQLite evaluates the source-events predicate within the native BEGIN IMMEDIATE
# correction transaction; it therefore has no precheck/commit TOCTOU gap.
TRIGGERS = {
    'r6a_guard_preinitial_source_event':
        "CREATE TRIGGER r6a_guard_preinitial_source_event BEFORE INSERT ON source_events "
        "WHEN NOT EXISTS (SELECT 1 FROM joint_snapshots WHERE source_gen=0) "
        "BEGIN SELECT RAISE(ABORT, 'R6A_INITIAL_POSTERIOR_REQUIRED'); END",
    'r6a_guard_initial_posterior_update':
        "CREATE TRIGGER r6a_guard_initial_posterior_update BEFORE UPDATE ON joint_snapshots "
        "WHEN OLD.source_gen=0 "
        "BEGIN SELECT RAISE(ABORT, 'R6A_INITIAL_POSTERIOR_IMMUTABLE'); END",
    'r6a_guard_initial_posterior_delete':
        "CREATE TRIGGER r6a_guard_initial_posterior_delete BEFORE DELETE ON joint_snapshots "
        "WHEN OLD.source_gen=0 "
        "BEGIN SELECT RAISE(ABORT, 'R6A_INITIAL_POSTERIOR_IMMUTABLE'); END",
}


def guard_fingerprint() -> str:
    payload={'schema':SCHEMA, 'triggers':TRIGGERS}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _guarded_meta(db:sqlite3.Connection, spec:r5.Profile) -> dict:
    try:
        rows=db.execute('SELECT schema, profile_id,registry_sha256,trigger_fingerprint FROM r6a_guard_identity WHERE id=1').fetchall()
        if len(rows)!=1 or rows[0]!=(SCHEMA,spec.profile_id,spec.identity,guard_fingerprint()):
            raise Refusal('R6A_GUARD_IDENTITY_MISMATCH')
        actual=dict(db.execute("SELECT name, sql FROM sqlite_master WHERE type='trigger' AND name LIKE 'r6a_guard_%'").fetchall())
        if actual!=TRIGGERS:
            raise Refusal('R6A_GUARD_TRIGGER_MISSING_OR_MODIFIED')
        base=db.execute('SELECT schema,source_gen,model_sha,profile_sha FROM source_meta WHERE id=1').fetchone()
        if base is None or base[0]!=spec.transaction_schema or base[2]!=spec.model_sha256 or base[3]!=spec.native_profile_sha256:
            raise Refusal('R6A_BASE_NATIVE_MODEL_OR_JOURNAL_CHANGED')
        gen=base[1]
        if type(gen) is not int or gen<0:raise Refusal('R6A_INVALID_SOURCE_GENERATION')
        initial=db.execute('SELECT source_gen,source_head,joint_rows FROM joint_snapshots WHERE source_gen=0').fetchone()
        if gen>0 and (initial is None or initial[0]!=0 or initial[2]!=287296):
            raise Refusal('R6A_PREINITIAL_EVENT_HISTORY_NOT_SUPPORTED')
        if gen==0 and initial is not None and (initial[0]!=0 or initial[2]!=287296):
            raise Refusal('R6A_INVALID_INITIAL_POSTERIOR')
        return {'schema':SCHEMA,'guard_fingerprint':guard_fingerprint(),
                'profile_id':spec.profile_id,'source_generation':gen,
                'initial_posterior_committed':initial is not None,
                'programme_release':RELEASE}
    except (sqlite3.DatabaseError,sqlite3.OperationalError) as exc:
        raise Refusal('R6A_GUARD_OR_DATABASE_MALFORMED') from exc


def _install(broker:r5.Broker) -> None:
    db=broker.tx.db
    db.execute('BEGIN IMMEDIATE')
    try:
        source_gen=db.execute('SELECT source_gen FROM source_meta WHERE id=1').fetchone()
        if source_gen is None or source_gen[0]!=0 or db.execute('SELECT 1 FROM source_events LIMIT 1').fetchone():
            raise Refusal('R6A_ONLY_FRESH_UNCORRECTED_INITIALIZATION')
        if db.execute('SELECT 1 FROM joint_snapshots LIMIT 1').fetchone():
            raise Refusal('R6A_INITIALIZATION_ALREADY_COMMITTED')
        db.execute('CREATE TABLE r6a_guard_identity (id INTEGER PRIMARY KEY CHECK(id=1),schema TEXT NOT NULL,profile_id TEXT NOT NULL,registry_sha256 TEXT NOT NULL,trigger_fingerprint TEXT NOT NULL)')
        db.execute('INSERT INTO r6a_guard_identity VALUES (1,?,?,?,?)',
                   (SCHEMA,broker.spec.profile_id,broker.spec.identity,guard_fingerprint()))
        for sql in TRIGGERS.values():db.execute(sql)
        db.execute('COMMIT')
    except Exception:
        if db.in_transaction:db.execute('ROLLBACK')
        raise
    _guarded_meta(db,broker.spec)


class Broker:
    """Versioned guarded R5 operator, preserving each native transaction engine."""
    def __init__(self, native:r5.Broker):
        self.native=native
        self.spec=native.spec
        _guarded_meta(native.tx.db,native.spec)

    @classmethod
    def initialize(cls,path:str|Path,case:dict,profile_id:str)->'Broker':
        try:
            native=r5.Broker.initialize(path,case,profile_id)
        except ValueError as exc:
            if str(exc)=='DATABASE_EXISTS':
                raise Refusal('R6A_DATABASE_EXISTS') from exc
            raise
        try:
            _install(native)
            return cls(native)
        except Exception:
            native.close()
            # Preserve any incomplete database for forensic inspection; never
            # silently delete or regenerate it under the old path.
            raise

    @classmethod
    def open(cls,path:str|Path,profile_id:str|None=None)->'Broker':
        native=r5.Broker.open(path,profile_id)
        try:return cls(native)
        except Exception:
            native.close()
            raise

    def close(self)->None:self.native.close()

    def status(self)->dict:
        guard=_guarded_meta(self.native.tx.db,self.spec)
        return {**self.native.status(),'r6a_continuity_guard':guard}

    def token(self)->dict:
        _guarded_meta(self.native.tx.db,self.spec)
        return {**self.native.token(),'r6a_schema':SCHEMA,'r6a_guard_fingerprint':guard_fingerprint()}

    def _unwrap(self,token:dict)->dict:
        expected=self.token()
        if type(token) is not dict or set(token)!=set(expected):
            raise Stale('R6A_TOKEN_FIELDS_INCOMPATIBLE')
        if token.get('r6a_schema')!=SCHEMA or token.get('r6a_guard_fingerprint')!=guard_fingerprint():
            raise Stale('R6A_WRONG_GUARD_IDENTITY')
        if token!=expected:raise Stale('R6A_STALE_SOURCE_TOKEN')
        return {k:v for k,v in expected.items() if not k.startswith('r6a_')}

    def run(self,token:dict)->dict:
        inner=self._unwrap(token)
        out=self.native.run(inner)
        return {**out,'r6a_schema':SCHEMA,'r6a_guard_fingerprint':guard_fingerprint()}

    def correct(self,token:dict,event_id:str,family:str,epoch:int,sensor:str,
                action:str,payload:dict|None=None)->dict:
        inner=self._unwrap(token)
        try:
            new=self.native.correct(inner,event_id,family,epoch,sensor,action,payload)
        except sqlite3.IntegrityError as exc:
            if 'R6A_INITIAL_POSTERIOR_REQUIRED' in str(exc):
                raise Refusal('R6A_INITIAL_POSTERIOR_REQUIRED') from exc
            raise
        return {**new,'r6a_schema':SCHEMA,'r6a_guard_fingerprint':guard_fingerprint()}

    def inspect(self,generation:int|None=None)->dict:
        _guarded_meta(self.native.tx.db,self.spec)
        return {**self.native.inspect(generation),'r6a_schema':SCHEMA}

    def anchor(self)->dict:
        _guarded_meta(self.native.tx.db,self.spec)
        return {**self.native.anchor(),'r6a_schema':SCHEMA,
                'r6a_guard_fingerprint':guard_fingerprint(),
                'independent_custody':False}

    def verify(self,anchor:dict)->dict:
        _guarded_meta(self.native.tx.db,self.spec)
        if type(anchor) is not dict or anchor.get('r6a_schema')!=SCHEMA or anchor.get('r6a_guard_fingerprint')!=guard_fingerprint():
            raise Refusal('R6A_EXPECTED_GUARD_IDENTITY_INVALID')
        inner={k:v for k,v in anchor.items() if not k.startswith('r6a_')}
        review=self.native.verify(inner)
        return {**review,'r6a_schema':SCHEMA,'r6a_guard_checked':True,
                'independent_custody':False,'programme_release':RELEASE}
