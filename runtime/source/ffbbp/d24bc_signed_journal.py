"""D24BC private SQLite posterior owner with signed synthetic CC opportunities.

SQLite FULL synchronous transactions and full reconstruction from revision events.
An in-DB hash chain is tamper-evidence against accidental changes, NOT
malicious-machine integrity. The synthetic public fixture key is not trusted
identity, and native W3/W4 sources remain pinned, not independently signed.
"""
from __future__ import annotations
import json,os,sqlite3,hashlib
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from . import d24bc_source_authority as auth
from . import d24bc_continuous_clock as cc
from . import d24ba_native_joint as base
from .d24ba_revisioned_native import NativeRevision

SCHEMA='FFBBP_D24BC_SIGNED_SOURCE_POSTERIOR_JOURNAL_V1'
FAMILIES=('HG','C','O','CC')
CLAIM=auth.CLAIM
Refusal=auth.Refusal

def canonical(x):return auth.stable(x)
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def _strict(x,lo=0):
    if type(x)!=int or x<lo:raise Refusal('invalid integer revision/generation')

@dataclass(frozen=True)
class Revision:
    family:str
    revision:int
    supersedes:int|None
    case:dict
    kind:str
    model_digest:str
    source_role:str
    event_epoch:int

    def validate(self,trust):
        if self.family not in FAMILIES or self.kind not in cc.KINDS or self.model_digest!=cc.MODEL_SHA[self.kind]:
            raise Refusal('unregistered model/family')
        _strict(self.revision,1)
        if self.supersedes is not None:_strict(self.supersedes,1)
        if self.event_epoch!=(2 if self.family=='O' else 1):raise Refusal('unsupported physical epoch')
        if self.family=='CC':
            if self.source_role!=auth.ROLE:raise Refusal('unregistered source role')
            auth.validate_envelope(self.case,trust)
            if self.case['unsigned_source']['source_revision']!=self.revision:raise Refusal('source revision/signature mismatch')
        else:
            if self.source_role!='REGISTERED_SYNTHETIC_SOURCE_FACTOR_ONLY':raise Refusal('native source role mismatch')
            try:
                NativeRevision(self.family,self.revision,self.supersedes,self.case,self.event_epoch,
                       base_measure=base.MEASURES[self.family]).validate()
            except (base.Refusal,KeyError,TypeError,ValueError) as exc:
                raise Refusal('native source not admitted') from exc
        return True

    def record(self):
        return {'schema':SCHEMA,'family':self.family,'revision':self.revision,'supersedes':self.supersedes,
           'case':self.case,'kind':self.kind,'model_digest':self.model_digest,'source_role':self.source_role,
           'event_epoch':self.event_epoch,'case_digest':auth.digest(self.case)}

    @classmethod
    def parse(cls,obj,trust):
        if type(obj)!=dict or set(obj)!={'schema','family','revision','supersedes','case','kind',
                'model_digest','source_role','event_epoch','case_digest'} or obj['schema']!=SCHEMA:
            raise Refusal('event encoding schema')
        try:
            r=cls(obj['family'],obj['revision'],obj['supersedes'],obj['case'],obj['kind'],obj['model_digest'],
                   obj['source_role'],obj['event_epoch'])
            r.validate(trust)
            if r.record()!=obj:raise Refusal('event content identity changed')
            return r
        except (TypeError,ValueError,KeyError,IndexError) as exc:raise Refusal('invalid event record') from exc

def issue(family,revision,*,kind='SHARED_CONTINUOUS_TIME',b_status='ACTIVE',signer=None,**opts):
    _strict(revision,1)
    if family not in FAMILIES or kind not in cc.KINDS:raise Refusal('unregistered family/law')
    if family=='CC':
        payload=auth.create_unsigned_source(b_status=b_status,revision=revision,**opts)
        envelope=auth.sign_source(payload,signer=signer)
        case=envelope;role=auth.ROLE
    else:
        if opts or b_status!='ACTIVE' and b_status not in ('SCHEDULED_MISSING','UNAVAILABLE'):
            raise Refusal('unsupported native source parameters')
        case=base.native_case(family,b_status);role='REGISTERED_SYNTHETIC_SOURCE_FACTOR_ONLY'
    return Revision(family,revision,revision-1 if revision>1 else None,case,kind,cc.MODEL_SHA[kind],role,
                     2 if family=='O' else 1)

def snapshot(active,kind,trust):
    if set(active)!=set(FAMILIES):
        return {'schema':SCHEMA+'_SNAPSHOT','status':'PARTIAL_SOFT_ONLY','claim':CLAIM,'kind':kind,
               'missing':sorted(set(FAMILIES)-set(active)),
               'source_revisions':{f:v.revision for f,v in sorted(active.items())}}
    cases={f:v.case for f,v in active.items()}
    report,_=cc.calculate({f:cases[f] for f in base.FAMILIES},cases['CC'],
           kind=kind,trust_registry=trust)
    return {'schema':SCHEMA+'_SNAPSHOT','status':'JOINT_SYNTHETIC_SOFT_ONLY','claim':CLAIM,
          'kind':kind,'source_revisions':{f:r.revision for f,r in sorted(active.items())},
          'source_digests':{f:auth.digest(r.case) for f,r in sorted(active.items())},
          'model_card_digest':cc.MODEL_SHA[kind],'result':report}

def tip_hash(g,prev,body):return auth.digest({'schema':SCHEMA,'generation':g,'previous':prev,'body_sha':sha(body)})

class SignedPosteriorOwner:
    def __init__(self,path,*,kind='SHARED_CONTINUOUS_TIME',trust_registry=None,max_lag_epochs=1):
        if kind not in cc.KINDS:raise Refusal('unknown model kind')
        if type(trust_registry)!=dict or not trust_registry:raise Refusal('missing pinned public keys')
        _strict(max_lag_epochs,0)
        self.kind=kind;self.trust=trust_registry.copy();self.lag=max_lag_epochs
        self.path=Path(path)
        if not self.path.parent.is_dir() or self.path.is_symlink():raise Refusal('unsafe database path')
        if not self.path.exists():
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
        if self.path.is_symlink():raise Refusal('symbolic link substitution')
        self._setup();self.verify()

    def _db(self):
        conn=sqlite3.connect(str(self.path),isolation_level=None,timeout=10)
        conn.execute('PRAGMA journal_mode=DELETE');conn.execute('PRAGMA synchronous=FULL')
        conn.execute('PRAGMA foreign_keys=ON');conn.execute('PRAGMA trusted_schema=OFF')
        return conn
    def _meta(self):return {'schema':SCHEMA,'kind':self.kind,'model_sha':cc.MODEL_SHA[self.kind],
          'trusted_pubkeys_digest':auth.digest(self.trust),'lag':str(self.lag),'claim':CLAIM,
          'inherited_W3_W4_model_sha':base.MODEL_DIGEST}
    def _setup(self):
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS events(generation INTEGER PRIMARY KEY,body TEXT NOT NULL,body_sha TEXT NOT NULL,prev_sha TEXT NOT NULL,tip_sha TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS checkpoints(generation INTEGER PRIMARY KEY,snapshot TEXT NOT NULL,snapshot_sha TEXT NOT NULL)')
            if not db.execute('SELECT COUNT(*) FROM meta').fetchone()[0]:
                for k,v in self._meta().items():db.execute('INSERT INTO meta VALUES (?,?)',(k,v))
                s=canonical(snapshot({},self.kind,self.trust))
                db.execute('INSERT INTO checkpoints VALUES (0,?,?)',(s,sha(s)))
            db.execute('COMMIT')

    def _replay(self,db):
        if dict(db.execute('SELECT key,value FROM meta'))!=self._meta():raise Refusal('changed source authority')
        rows=db.execute('SELECT generation,body,body_sha,prev_sha,tip_sha FROM events ORDER BY generation').fetchall()
        checks=db.execute('SELECT generation,snapshot,snapshot_sha FROM checkpoints ORDER BY generation').fetchall()
        genesis=canonical(snapshot({},self.kind,self.trust))
        if len(checks)!=len(rows)+1 or checks[0]!=(0,genesis,sha(genesis)):
            raise Refusal('checkpoint history incomplete')
        tip='GENESIS';active={}
        for i,(gen,body,b_sha,prev,tip2) in enumerate(rows,1):
            if gen!=i or sha(body)!=b_sha or prev!=tip or tip2!=tip_hash(gen,prev,body):
                raise Refusal('event chain damaged')
            try:r=Revision.parse(json.loads(body),self.trust)
            except (ValueError,TypeError,KeyError) as exc:raise Refusal('invalid stored event') from exc
            if r.kind!=self.kind:raise Refusal('cross-model journal event')
            prev_r=active.get(r.family)
            if r.revision!=(prev_r.revision+1 if prev_r else 1) or r.supersedes!=(prev_r.revision if prev_r else None):
                raise Refusal('reordered/stale revision')
            active[r.family]=r
            expected=canonical(snapshot(active,self.kind,self.trust))
            if checks[i]!=(i,expected,sha(expected)):
                raise Refusal('posterior not reproduced from admitted source revisions')
            tip=tip2
        return active,len(rows),tip,json.loads(checks[-1][1])

    def verify(self):
        with closing(self._db()) as db:
            db.execute('BEGIN');a,n,tip,s=self._replay(db);db.execute('COMMIT')
        return {'status':'VERIFIED_SYNTHETIC_SIGNED_SOURCE_REPLAY_ONLY',
                'generation':n,'tip_hash':tip,'snapshot':s,'active_families':sorted(a),'claim':CLAIM}

    def commit(self,r,*,expected_generation,fail_at:Callable[[str],None]|None=None):
        if not isinstance(r,Revision):raise Refusal('expected typed revision')
        _strict(expected_generation)
        r.validate(self.trust)
        body=canonical(r.record())
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                active,n,tip,_=self._replay(db)
                old=active.get(r.family)
                if old and r.revision==old.revision:
                    if r.record()==old.record():
                        db.execute('ROLLBACK')
                        return {'idempotent':True,**self.verify()}
                    raise Refusal('conflicting repeated source revision')
                if n!=expected_generation:raise Refusal('stale generation')
                if r.kind!=self.kind:raise Refusal('model mixing')
                if r.revision!=(old.revision+1 if old else 1) or r.supersedes!=(old.revision if old else None):
                    raise Refusal('revision gap')
                latest=max((v.event_epoch for v in active.values()),default=r.event_epoch)
                if latest-r.event_epoch>self.lag:raise Refusal('beyond replay lag')
                new={**active,r.family:r}
                current=canonical(snapshot(new,self.kind,self.trust))
                gen=n+1;newtip=tip_hash(gen,tip,body)
                if fail_at:fail_at('AFTER_PREPARE')
                db.execute('INSERT INTO events VALUES (?,?,?,?,?)',(gen,body,sha(body),tip,newtip))
                if fail_at:fail_at('AFTER_EVENT')
                db.execute('INSERT INTO checkpoints VALUES (?,?,?)',(gen,current,sha(current)))
                if fail_at:fail_at('AFTER_CHECKPOINT')
                db.execute('COMMIT')
                if fail_at:fail_at('AFTER_COMMIT')
                return {'idempotent':False,'generation':gen,'tip_hash':newtip,'snapshot':json.loads(current)}
            except BaseException:
                try:db.execute('ROLLBACK')
                except sqlite3.OperationalError:pass
                raise
