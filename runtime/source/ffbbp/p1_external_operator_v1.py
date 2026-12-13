"""Authenticated local DRY-RUN-only operator boundary for external enrollment.

Mandatory out-of-band public root hash and revocation head. No production import
or posterior route. Local SQLite audit detects ordinary replay and corruption;
not protection against a malicious local database administrator.
"""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
from . import p1_external_enrollment_v1 as e

SCHEMA=e.SCHEMA+'_OPERATOR_AUDIT'
REQUEST_SCHEMA=e.SCHEMA+'_OPERATOR_REQUEST'
AUDIT_GENESIS=e.GENESIS


def verify_operator(envelope, root, root_digest, chain, head, now_ns, dossier_digest):
    e.validate_root(root,root_digest)
    keys,revoked,anchor=e.verify_revocation_chain(chain,root,head,now_ns)
    e.obj(envelope,('schema','role','key_id','claims','signature'),'SIGNED_ENVELOPE_SCHEMA_INVALID')
    if envelope.get('key_id') in keys or e.sha(envelope) in revoked:
        e.fail('OPERATOR_REVOKED')
    c=e.verify_signed(envelope,'OPERATOR',root,now_ns)
    e.obj(c,('schema','operation','nonce','dossier_sha256','revocation_head_sha256',
             'issued_at_ns','expires_at_ns'),'OPERATOR_REQUEST_SCHEMA_INVALID')
    if c['schema']!=REQUEST_SCHEMA or c['operation']!='DRY_RUN_REAL_SOURCE':
        e.fail('OPERATOR_UNAUTHORIZED_OPERATION')
    e.hex64(c['dossier_sha256'])
    if c['dossier_sha256']!=dossier_digest or c['revocation_head_sha256']!=anchor:
        e.fail('OPERATOR_REQUEST_BINDING_MISMATCH')
    e.ident(c['nonce'],'OPERATOR_NONCE_INVALID')
    e.interval(c['issued_at_ns'],c['expires_at_ns'],'OPERATOR_REQUEST_VALIDITY_INVALID')
    if not c['issued_at_ns']<=now_ns<c['expires_at_ns'] or now_ns-c['issued_at_ns']>300_000_000_000:
        e.fail('OPERATOR_REQUEST_EXPIRED_OR_FUTURE')
    return c

class DryRunOperatorService:
    """All privilege is fixed at construction; the request cannot supply new roots."""
    def __init__(self, root,root_digest,revocations,expected_head,audit_db):
        self.root=e.strict_loads(e.canonical(root))
        self.root_digest=e.hex64(root_digest)
        self.chain=e.strict_loads(e.canonical(revocations))
        self.expected_head=e.hex64(expected_head)
        self.path=Path(audit_db)
        if self.path.is_symlink() or not self.path.parent.is_dir():e.fail('AUDIT_PATH_UNSAFE')
        e.validate_root(self.root,self.root_digest)
        self._init_db()

    def _db(self):
        db=sqlite3.connect(self.path,timeout=3,isolation_level=None)
        db.execute('PRAGMA busy_timeout=3000')
        db.execute('PRAGMA foreign_keys=ON')
        return db

    def _init_db(self):
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('''CREATE TABLE IF NOT EXISTS authority_lock(
                       id INTEGER PRIMARY KEY CHECK(id=1),root_sha TEXT NOT NULL,
                       revocation_head TEXT NOT NULL, schema TEXT NOT NULL)''')
            db.execute('''CREATE TABLE IF NOT EXISTS operator_audit(
                       sequence INTEGER PRIMARY KEY, nonce TEXT NOT NULL UNIQUE,
                       request_digest TEXT NOT NULL,decision_json TEXT NOT NULL,
                       previous_head TEXT NOT NULL,entry_hash TEXT NOT NULL)''')
            prior=db.execute('SELECT root_sha,revocation_head,schema FROM authority_lock WHERE id=1').fetchone()
            expected=(self.root_digest,self.expected_head,SCHEMA)
            if prior is None:
                db.execute('INSERT INTO authority_lock VALUES(1,?,?,?)',expected)
            elif prior!=expected:
                db.execute('ROLLBACK');e.fail('OPERATOR_AUDIT_ROOT_CHANGED')
            if db.execute('SELECT COUNT(*) FROM authority_lock').fetchone()[0]!=1:
                db.execute('ROLLBACK');e.fail('AUDIT_ROOT_ROW_INVALID')
            db.execute('COMMIT')
        self.audit_replay()

    def audit_replay(self,expected_audit_head=None):
        with closing(self._db()) as db:
            lock=db.execute('SELECT root_sha,revocation_head,schema FROM authority_lock WHERE id=1').fetchone()
            if lock!=(self.root_digest,self.expected_head,SCHEMA):e.fail('OPERATOR_AUDIT_ROOT_CHANGED')
            last=AUDIT_GENESIS
            entries=db.execute('''SELECT sequence,nonce,request_digest,decision_json,
                                         previous_head,entry_hash FROM operator_audit ORDER BY sequence''').fetchall()
            for i,(seq,nonce,rhash,body,parent,entry_hash) in enumerate(entries,1):
                if seq!=i or parent!=last or e.hex64(rhash)!=rhash:e.fail('OPERATOR_AUDIT_CHAIN_BROKEN')
                decision=e.strict_loads(body.encode())
                if body!=e.canonical(decision).decode():e.fail('AUDIT_NONCANONICAL_DECISION')
                expected=e.sha({'sequence':seq,'nonce':nonce,'request_digest':rhash,
                                'decision':decision,'previous_head':parent})
                if expected!=entry_hash:e.fail('OPERATOR_AUDIT_DIGEST_MISMATCH')
                last=expected
            if expected_audit_head is not None and last!=e.hex64(expected_audit_head):
                e.fail('EXPECTED_OPERATOR_AUDIT_HEAD_MISMATCH')
            return {'schema':SCHEMA,'entries':len(entries),'audit_head_sha256':last,
                    'root_sha256':self.root_digest,'external_head_sha256':self.expected_head,
                    'independently_custodied_head':False,'real_source_admission':False}

    def handle(self, operator_envelope, dossier,*,now_ns, source_bytes=None):
        """Reject unverified operators, and DENY all real-source inference even if consistent.

        Authenticated nonce and refusal are persisted atomically to an append-only
        local audit chain. The only possible decision is non-operational denial.
        """
        d_hash=e.sha(dossier)
        auth=verify_operator(operator_envelope,self.root,self.root_digest,self.chain,
                             self.expected_head,now_ns,d_hash)
        reply=e.decision(dossier,self.root,self.root_digest,self.chain,self.expected_head,
                         now_ns,source_bytes)
        assert reply['posterior_allowed'] is False and reply['real_source_admitted'] is False
        nonce=auth['nonce'];req_sha=e.sha(operator_envelope)
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                lock=db.execute('SELECT root_sha,revocation_head,schema FROM authority_lock WHERE id=1').fetchone()
                if lock!=(self.root_digest,self.expected_head,SCHEMA):e.fail('OPERATOR_AUDIT_ROOT_CHANGED')
                if db.execute('SELECT 1 FROM operator_audit WHERE nonce=?',(nonce,)).fetchone():
                    e.fail('OPERATOR_NONCE_REPLAY')
                rows=db.execute('SELECT sequence,entry_hash FROM operator_audit ORDER BY sequence DESC LIMIT 1').fetchone()
                seq=(rows[0]+1) if rows else 1
                prev=rows[1] if rows else AUDIT_GENESIS
                entry={'sequence':seq,'nonce':nonce,'request_digest':req_sha,
                       'decision':reply,'previous_head':prev}
                db.execute('INSERT INTO operator_audit VALUES(?,?,?,?,?,?)',
                           (seq,nonce,req_sha,e.canonical(reply).decode(),prev,e.sha(entry)))
                db.execute('COMMIT')
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise
        # A successful write without a valid audit replay is never a successful return.
        review=self.audit_replay()
        return {'result':reply,'audit_entry_sequence':seq,'audit_head_sha256':review['audit_head_sha256'],
                'authenticated_role':'OPERATOR','operational_authority':False}


def wsgi_app(service,now_provider):
    """Local loopback prototype. Never expose to an untrusted/public network."""
    def app(environ,start_response):
        if environ.get('REQUEST_METHOD')!='POST' or environ.get('PATH_INFO')!='/v1/dry-run':
            start_response('404 Not Found',[('Content-Type','application/json')]);return [b'{"decision":"NO_ROUTE"}']
        try:
            length=int(environ.get('CONTENT_LENGTH') or '-1')
            if not (0<=length<=1_000_000):e.fail('HTTP_BODY_LIMIT')
            inp=e.strict_loads(environ['wsgi.input'].read(length))
            e.obj(inp,('dossier','operator_request'),'HTTP_REQUEST_SCHEMA_INVALID')
            result=service.handle(inp['operator_request'],inp['dossier'],now_ns=now_provider(),source_bytes=None)
            status='200 OK'
        except (e.Refusal,TypeError,KeyError,ValueError) as ex:
            result={'decision':'REFUSED','reason':getattr(ex,'code','INVALID_HTTP_REQUEST'),
                    'operational_authority':False};status='403 Forbidden'
        payload=e.canonical(result)
        start_response(status,[('Content-Type','application/json'),('Content-Length',str(len(payload))),
                               ('Cache-Control','no-store')]);return [payload]
    return app
