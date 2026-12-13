"""D24BB: add-only 4-source journal with model-scoped replay and event-time cap.

SQLite FULL synchronous transaction with a hash chain + recomputed checkpoint.
The chain detects accidental/naive tampering; it is NOT authentication, signing,
filesystem isolation or a malicious-user defense.
"""
from __future__ import annotations
import hashlib,json,os,sqlite3
from dataclasses import dataclass
from contextlib import closing
from pathlib import Path
from typing import Callable
from . import d24ba_native_joint as base
from . import d24bb_registered_clock as clock
from .d24ba_revisioned_native import NativeRevision,issue as native_issue

SCHEMA='FFBBP_D24BB_4_SOURCE_CLOCKED_JOURNAL_V1'
FAMILIES=('HG','C','O','CC')
CLAIM=clock.CLAIM

Refusal=clock.Refusal  # single typed refusal across source, card, and journal

def canonical(x):return clock.stable(x)
def digest(x):return clock.sha(x)
def sha_bytes(x):return hashlib.sha256(x.encode()).hexdigest()

def strict_int(x,lo=0):
    if type(x)!=int or x<lo:raise Refusal('invalid negative/noninteger revision/generation')
    return x

@dataclass(frozen=True)
class Revision:
    family:str
    revision:int
    supersedes:int|None
    case:dict
    model_kind:str
    model_card_digest:str
    source_role:str
    event_epoch:int

    def validate(self):
        if self.family not in FAMILIES:raise Refusal('unregistered source family')
        clock.validate_card(self.model_kind,clock.CARDS.get(self.model_kind))
        if self.model_card_digest!=clock.CARD_SHA[self.model_kind]:raise Refusal('model card binding mismatch')
        strict_int(self.revision,1)
        if self.supersedes is not None:strict_int(self.supersedes,1)
        if self.event_epoch!=(2 if self.family=='O' else 1):raise Refusal('wrong event time/replay epoch')
        if self.family=='CC':
            if self.source_role!=clock.ROLE:raise Refusal('clock source role mismatch')
            clock.validate_source(self.case)
            if self.case['source_revision']!=self.revision:raise Refusal('clock source revision mismatch')
        else:
            if self.source_role!='REGISTERED_SYNTHETIC_SOURCE_FACTOR_ONLY':raise Refusal('native source role mismatch')
            b=NativeRevision(self.family,self.revision,self.supersedes,self.case,self.event_epoch,
                base_measure=base.MEASURES[self.family])
            try:b.validate()
            except (base.Refusal,TypeError,KeyError,ValueError) as exc:raise Refusal('source not native registered') from exc
        return True

    def record(self):
        return {'schema':SCHEMA,'family':self.family,'revision':self.revision,
                'supersedes':self.supersedes,'model_kind':self.model_kind,
                'model_card_digest':self.model_card_digest,'source_role':self.source_role,
                'event_epoch':self.event_epoch,'case':self.case,
                'case_digest':(self.case['source_sha256'] if self.family!='HG'
                    else self.case['case_sha256'])}

    @classmethod
    def parse(cls,rec):
        keys={'schema','family','revision','supersedes','model_kind','model_card_digest',
              'source_role','event_epoch','case','case_digest'}
        if type(rec)!=dict or set(rec)!=keys or rec['schema']!=SCHEMA:
            raise Refusal('journal event record schema')
        try:
            evt=cls(rec['family'],rec['revision'],rec['supersedes'],rec['case'],
                rec['model_kind'],rec['model_card_digest'],rec['source_role'],rec['event_epoch'])
            evt.validate()
        except (TypeError,ValueError,KeyError,IndexError) as exc:raise Refusal('invalid journal event fields') from exc
        if rec!=evt.record():raise Refusal('journal factor commitment altered')
        return evt

def issue(family,revision,mode='ACTIVE',*,kind='SHARED_CLOCK',**synthetic_kwargs):
    strict_int(revision,1)
    if kind not in clock.MODEL_KIND or family not in FAMILIES:raise Refusal('not a registered profile/family')
    if family=='CC':
        case=clock.make_clock_source(mode,source_revision=revision,**synthetic_kwargs)
        role=clock.ROLE
    else:
        if synthetic_kwargs:raise Refusal('native source parameters are not adjustable')
        case=base.native_case(family,mode)
        role='REGISTERED_SYNTHETIC_SOURCE_FACTOR_ONLY'
    evt=Revision(family,revision,revision-1 if revision>1 else None,
        case,kind,clock.CARD_SHA[kind],role,2 if family=='O' else 1)
    evt.validate();return evt

def snapshot(active,kind):
    if not active or set(active)!=set(FAMILIES):
        return {'schema':SCHEMA+'_SNAPSHOT','status':'PARTIAL_SOFT_ONLY','decision':CLAIM,
                'kind':kind,'present':sorted(active),'missing':sorted(set(FAMILIES)-set(active)),
                'source_revisions':{fam:r.revision for fam,r in active.items()}}
    cases={f:r.case for f,r in active.items()}
    report,_=clock.calculate({f:cases[f] for f in base.FAMILIES},cases['CC'],kind)
    return {'schema':SCHEMA+'_SNAPSHOT','status':'JOINT_SYNTHETIC_SOFT_ONLY',
            'decision':CLAIM,'kind':kind,'source_revisions':{f:r.revision for f,r in active.items()},
            'source_digests':{f:r.record()['case_digest'] for f,r in active.items()},
            'model_card_digest':clock.CARD_SHA[kind],'result':report}

def tip_hash(i,prev,body_sha):return digest({'schema':SCHEMA,'generation':i,'prev':prev,'body_sha':body_sha})

class ClockPosteriorOwner:
    def __init__(self,path,*,kind='SHARED_CLOCK',max_lag_epochs=1):
        clock.validate_card(kind,clock.CARDS.get(kind));strict_int(max_lag_epochs)
        self.kind=kind;self.max_lag_epochs=max_lag_epochs;self.path=Path(path)
        if self.path.is_symlink() or not self.path.parent.is_dir():raise Refusal('untrusted database path')
        if not self.path.exists():
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
        self._init();self.verify()

    def connect(self):
        c=sqlite3.connect(str(self.path),isolation_level=None,timeout=5)
        c.execute('PRAGMA trusted_schema=OFF');c.execute('PRAGMA busy_timeout=5000')
        c.execute('PRAGMA journal_mode=DELETE');c.execute('PRAGMA synchronous=FULL')
        c.execute('PRAGMA foreign_keys=ON')
        return c

    def expected_meta(self):
        return {'schema':SCHEMA,'kind':self.kind,'card_digest':clock.CARD_SHA[self.kind],
                'max_lag_epochs':str(self.max_lag_epochs),'claim':CLAIM}

    def _init(self):
        with closing(self.connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY,value TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS events (generation INTEGER PRIMARY KEY,family TEXT NOT NULL,revision INTEGER NOT NULL,body TEXT NOT NULL,body_sha TEXT NOT NULL,prev_sha TEXT NOT NULL,tip_sha TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS active (family TEXT PRIMARY KEY,revision INTEGER NOT NULL,generation INTEGER NOT NULL,body TEXT NOT NULL,body_sha TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS checkpoints (generation INTEGER PRIMARY KEY,snapshot TEXT NOT NULL,snapshot_sha TEXT NOT NULL)')
            if not db.execute('SELECT COUNT(*) FROM meta').fetchone()[0]:
                for k,v in self.expected_meta().items():db.execute('INSERT INTO meta VALUES (?,?)',(k,v))
                s=canonical(snapshot({},self.kind));db.execute('INSERT INTO checkpoints VALUES (0,?,?)',(s,sha_bytes(s)))
            db.execute('COMMIT')

    def _replay(self,db):
        if dict(db.execute('SELECT key,value FROM meta'))!=self.expected_meta():raise Refusal('tampered model/clock/lag authority')
        evs=db.execute('SELECT generation,family,revision,body,body_sha,prev_sha,tip_sha FROM events ORDER BY generation').fetchall()
        checkpoints=db.execute('SELECT generation,snapshot,snapshot_sha FROM checkpoints ORDER BY generation').fetchall()
        if len(checkpoints)!=len(evs)+1:raise Refusal('missing checkpoint sequence')
        genesis=canonical(snapshot({},self.kind))
        if checkpoints[0]!=(0,genesis,sha_bytes(genesis)):raise Refusal('genesis checkpoint changed')
        active={};tip='GENESIS';act={}
        for i,(gen,fam,rev,body,bsha,prev,tipsha) in enumerate(evs,1):
            if (gen!=i or bsha!=sha_bytes(body) or prev!=tip or tipsha!=tip_hash(i,prev,bsha)):
                raise Refusal('event hash chain corrupted')
            try:r=Revision.parse(json.loads(body))
            except (KeyError,ValueError,TypeError,IndexError) as exc:raise Refusal('invalid event encoding') from exc
            old=active.get(fam)
            if r.family!=fam or r.model_kind!=self.kind or r.revision!=rev or \
               rev!=(old.revision+1 if old else 1) or r.supersedes!=(old.revision if old else None):
                raise Refusal('invalid generation/source correction ordering')
            active[fam]=r
            # ALL source factors must be accounted for in each joint snapshot.
            s=canonical(snapshot(active,self.kind))
            if checkpoints[i]!=(i,s,sha_bytes(s)):
                raise Refusal('stored posterior does not equal source replay')
            tip=tipsha;act[fam]=(fam,rev,gen,body,bsha)
        actual=db.execute('SELECT family,revision,generation,body,body_sha FROM active ORDER BY family').fetchall()
        if actual!=sorted(act.values()):raise Refusal('active projection corrupted')
        return active,len(evs),tip,json.loads(checkpoints[-1][1])

    def verify(self):
        with closing(self.connect()) as db:
            db.execute('BEGIN');active,n,tip,current=self._replay(db);db.execute('COMMIT')
        return {'status':'VERIFIED_SCOPED_CLOCKED_SOURCE_JOURNAL','generation':n,
            'tip_sha256':tip,'snapshot':current,'claim':CLAIM,'active_families':sorted(active)}

    def commit(self,evt,*,expected_generation,fail_at:Callable[[str],None]|None=None):
        strict_int(expected_generation)
        if not isinstance(evt,Revision):raise Refusal('typed journal event required')
        evt.validate()
        if evt.model_kind!=self.kind:raise Refusal('cross-model evidence commitment not permitted')
        body=canonical(evt.record());bsha=sha_bytes(body)
        with closing(self.connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            active,n,tip,_=self._replay(db)
            old=active.get(evt.family)
            if old is not None and evt.revision==old.revision:
                if evt.record()==old.record():
                    db.execute('ROLLBACK');return {'idempotent':True,**self.verify()}
                raise Refusal('same revision conflicting source; double count refused')
            if n!=expected_generation:raise Refusal('stale generation')
            if evt.revision!=(old.revision+1 if old else 1) or evt.supersedes!=(old.revision if old else None):
                raise Refusal('source revision not the next strictly linear revision')
            latest=max((v.event_epoch for v in active.values()),default=evt.event_epoch)
            if latest-evt.event_epoch>self.max_lag_epochs:raise Refusal('out-of-sequence beyond declared replay horizon')
            new={**active,evt.family:evt}
            check=canonical(snapshot(new,self.kind));gen=n+1;newtip=tip_hash(gen,tip,bsha)
            if fail_at:fail_at('AFTER_PREPARE')
            db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?)',(gen,evt.family,evt.revision,body,bsha,tip,newtip))
            db.execute('INSERT OR REPLACE INTO active VALUES (?,?,?,?,?)',(evt.family,evt.revision,gen,body,bsha))
            if fail_at:fail_at('AFTER_EVENT_AND_ACTIVE')
            db.execute('INSERT INTO checkpoints VALUES (?,?,?)',(gen,check,sha_bytes(check)))
            if fail_at:fail_at('AFTER_CHECKPOINT_BEFORE_COMMIT')
            db.execute('COMMIT')
            if fail_at:fail_at('AFTER_COMMIT')
        return {'idempotent':False,'generation':gen,'tip_sha256':newtip,
                'snapshot':json.loads(check),'claim':CLAIM}
