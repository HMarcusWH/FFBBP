"""D24BA synthetic W3/W4 revisioned single-owner transactional reference.

The versioned record is an admitted raw SOURCE CASE, not a score or an
already-normalized specialist posterior.  The central posterior owner always
reconstructs the one joint generative law from currently active source cases.
Only registered/byte-pinned W3/W4 synthetic fixtures are admitted.
SQLite integrity hashes are not authentication signatures or tenant isolation.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from contextlib import closing
from typing import Callable
import hashlib,json,os,sqlite3

from .d24ba_native_joint import (MODEL,MODEL_DIGEST,CLAIM,FAMILIES,MEASURES,
    Refusal,native_case,inspect_bundle,calculate,stable,digest,family_source_sha)
from ffbbp_research_reference import w3_joint_tiny as hg
from ffbbp_research_reference import w4_count_family as cnt
from ffbbp_research_reference import w4_operator_family as op

SCHEMA='FFBBP_D24BA_NATIVE_W3_W4_REVISIONED_OWNER_V1'
ROLE='REGISTERED_SYNTHETIC_SOURCE_FACTOR_ONLY'
CLOCK='REGISTERED_SYNTHETIC_EXACT_CLOCK_MAP_NOT_REAL_ALIGNMENT'
MODE=('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE')

def asint(v,lo=0):
    if type(v) is not int or v<lo:raise Refusal('negative/noninteger generation or revision')
    return v

@dataclass(frozen=True)
class NativeRevision:
    family:str
    revision:int
    supersedes:int|None
    case:dict
    event_epoch:int
    model_digest:str=MODEL_DIGEST
    role:str=ROLE
    clock_contract:str=CLOCK
    base_measure:str|None=None
    def validate(self):
        if self.family not in FAMILIES or self.model_digest!=MODEL_DIGEST or self.role!=ROLE or self.clock_contract!=CLOCK:
            raise Refusal('unauthorized model/source/clock/worker role')
        asint(self.revision,1)
        if self.supersedes is not None:asint(self.supersedes,1)
        if self.event_epoch != (2 if self.family=='O' else 1):raise Refusal('unsupported exact correction epoch')
        if self.base_measure!=MEASURES[self.family]:raise Refusal('changed factor base measure')
        try:
            if self.family=='HG':
                x=hg.check_case(self.case)
                mode=x[1]['B']['status']
            elif self.family=='C':
                x=cnt.validate(self.case)
                mode=x[1]['B']['status']
            else:
                x=op.check(self.case)
                mode=x['B']['status']
        except (hg.Refusal,cnt.Refusal,op.Refusal,TypeError,ValueError,KeyError,IndexError) as exc:
            raise Refusal('unadmitted model source/case: '+str(exc)) from exc
        if self.case!=native_case(self.family,mode):raise Refusal('not an original registered native source fixture')
        return True
    def record(self):
        return {'schema':SCHEMA,'family':self.family,'revision':self.revision,
            'supersedes':self.supersedes,'event_epoch':self.event_epoch,
            'source_sha256':family_source_sha(self.family,self.case),
            'model_digest':self.model_digest,'role':self.role,
            'clock_contract':self.clock_contract,'base_measure':self.base_measure,
            'case':self.case}
    @staticmethod
    def parse(data):
        if type(data)!=dict or set(data)!={'schema','family','revision','supersedes','event_epoch',
            'source_sha256','model_digest','role','clock_contract','base_measure','case'} or data['schema']!=SCHEMA:
            raise Refusal('native source event shape invalid')
        r=NativeRevision(data['family'],data['revision'],data['supersedes'],data['case'],
            data['event_epoch'],data['model_digest'],data['role'],data['clock_contract'],data['base_measure'])
        r.validate()
        if stable(r.record())!=stable(data):raise Refusal('source event not canonically serialized')
        return r

def issue(family,rev,mode='ACTIVE'):
    asint(rev,1)
    return NativeRevision(family,rev,rev-1 if rev>1 else None,native_case(family,mode),
                          2 if family=='O' else 1,base_measure=MEASURES.get(family))

def snapshot(blocks):
    if not blocks or set(blocks)!=set(FAMILIES):
        return {'status':'PARTIAL_SOFT_ONLY','claim':CLAIM,'present':sorted(blocks),
                'missing':sorted(set(FAMILIES)-set(blocks))}
    raw_cases={k:v.case for k,v in blocks.items()}
    result=calculate(raw_cases,return_joint=False).report
    return {'status':'JOINT_SYNTHETIC_SOFT_ONLY','claim':CLAIM,'source_revisions':{
                family:{'revision':blocks[family].revision,'source_sha256':family_source_sha(family,raw_cases[family])}
                for family in FAMILIES},'result':result}

def evt_sha(generation,prev_sha,body_sha):
    return digest({'schema':SCHEMA,'generation':generation,'previous':prev_sha,'event_body_sha':body_sha})

class NativePosteriorOwner:
    def __init__(self,path,*,max_lag_epochs=1):
        asint(max_lag_epochs)
        self.path=Path(path)
        self.max_lag_epochs=max_lag_epochs
        if self.path.is_symlink():raise Refusal('symlink database disallowed')
        if not self.path.parent.is_dir():raise Refusal('database parent does not exist')
        if not self.path.exists():
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
        self._init();self.verify()

    def connect(self):
        c=sqlite3.connect(str(self.path),timeout=5,isolation_level=None)
        c.execute('PRAGMA trusted_schema=OFF')
        c.execute('PRAGMA busy_timeout=5000')
        c.execute('PRAGMA journal_mode=DELETE')
        c.execute('PRAGMA synchronous=FULL')
        c.execute('PRAGMA foreign_keys=ON')
        return c

    def _init(self):
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE')
            c.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS events(generation INTEGER PRIMARY KEY,family TEXT NOT NULL,revision INTEGER NOT NULL,body TEXT NOT NULL,body_sha TEXT NOT NULL,prev_sha TEXT NOT NULL,event_sha TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS active(family TEXT PRIMARY KEY,revision INTEGER NOT NULL,generation INTEGER NOT NULL,body TEXT NOT NULL,body_sha TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS checkpoints(generation INTEGER PRIMARY KEY,snapshot TEXT NOT NULL,snapshot_sha TEXT NOT NULL)')
            if not c.execute('SELECT COUNT(*) FROM meta').fetchone()[0]:
                for k,v in {'schema':SCHEMA,'model_digest':MODEL_DIGEST,
                            'clock_contract':CLOCK,'max_lag_epochs':str(self.max_lag_epochs),
                            'decision':CLAIM}.items():c.execute('INSERT INTO meta VALUES (?,?)',(k,v))
                s=stable(snapshot({}))
                c.execute('INSERT INTO checkpoints VALUES (0,?,?)',(s,hashlib.sha256(s.encode()).hexdigest()))
            c.execute('COMMIT')

    def _load(self,c):
        expected={'schema':SCHEMA,'model_digest':MODEL_DIGEST,'clock_contract':CLOCK,
                  'max_lag_epochs':str(self.max_lag_epochs),'decision':CLAIM}
        if dict(c.execute('SELECT key,value FROM meta'))!=expected:raise Refusal('meta/source/model/policy mismatch')
        events=c.execute('SELECT generation,family,revision,body,body_sha,prev_sha,event_sha FROM events ORDER BY generation').fetchall()
        checks=c.execute('SELECT generation,snapshot,snapshot_sha FROM checkpoints ORDER BY generation').fetchall()
        if len(checks)!=len(events)+1:raise Refusal('checkpoint sequence incomplete')
        starting=stable(snapshot({}))
        if checks[0]!=(0,starting,hashlib.sha256(starting.encode()).hexdigest()):raise Refusal('initial checkpoint corrupted')
        blocks={};last='GENESIS';active={}
        for i,(gen,kind,rev,body,sha,prev,evsha) in enumerate(events,1):
            if gen!=i or sha!=hashlib.sha256(body.encode()).hexdigest() or prev!=last or evsha!=evt_sha(gen,last,sha):
                raise Refusal('event audit chain invalid')
            try:evt=NativeRevision.parse(json.loads(body))
            except (ValueError,TypeError,IndexError,KeyError) as exc:raise Refusal('invalid source journal event') from exc
            old=blocks.get(kind)
            if evt.family!=kind or evt.revision!=rev or rev!=(old.revision+1 if old else 1) or evt.supersedes!=(old.revision if old else None):
                raise Refusal('revision/overwrite not linear and exact')
            blocks[kind]=evt
            s=stable(snapshot(blocks));h=hashlib.sha256(s.encode()).hexdigest()
            if checks[i]!=(i,s,h):raise Refusal('checkpoint differs from independent reconstruction')
            active[kind]=(kind,rev,gen,body,sha)
            last=evsha
        actual=c.execute('SELECT family,revision,generation,body,body_sha FROM active ORDER BY family').fetchall()
        if actual!=sorted(active.values()):raise Refusal('active source projection corrupted')
        return blocks,len(events),last,json.loads(checks[-1][1])

    def verify(self):
        with closing(self.connect()) as c:
            c.execute('BEGIN')
            blocks,gen,tip,s=self._load(c)
            c.execute('COMMIT')
        return {'verified':True,'generation':gen,'journal_tip':tip,'active_families':sorted(blocks),
                'snapshot':s,'claim':CLAIM}

    def commit(self,event:NativeRevision,*,expected_generation:int,
               fault_hook:Callable[[str],None]|None=None):
        asint(expected_generation)
        if not isinstance(event,NativeRevision):raise Refusal('typed source revision required')
        event.validate()
        body=stable(event.record());sha=hashlib.sha256(body.encode()).hexdigest()
        with closing(self.connect()) as c:
            c.execute('BEGIN IMMEDIATE')
            blocks,gen,prev,_=self._load(c)
            old=blocks.get(event.family)
            if old is not None and event.revision==old.revision:
                if body==stable(old.record()):
                    c.execute('ROLLBACK')
                    return {'idempotent':True,**self.verify()}
                raise Refusal('same source revision altered; cannot double count')
            if expected_generation!=gen:raise Refusal('stale expected generation')
            if event.revision!=(old.revision+1 if old else 1) or event.supersedes!=(old.revision if old else None):
                raise Refusal('missing/incorrect supersedes revision')
            highest=max((v.event_epoch for v in blocks.values()),default=event.event_epoch)
            if highest-event.event_epoch>self.max_lag_epochs:raise Refusal('late source beyond admitted replay window')
            updated={**blocks,event.family:event}
            s=stable(snapshot(updated))
            newgen=gen+1;ev_sha=evt_sha(newgen,prev,sha)
            if fault_hook:fault_hook('AFTER_PREPARE')
            c.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?)',(newgen,event.family,event.revision,body,sha,prev,ev_sha))
            c.execute('INSERT OR REPLACE INTO active VALUES (?,?,?,?,?)',(event.family,event.revision,newgen,body,sha))
            if fault_hook:fault_hook('AFTER_EVENT_AND_ACTIVE')
            c.execute('INSERT INTO checkpoints VALUES (?,?,?)',(newgen,s,hashlib.sha256(s.encode()).hexdigest()))
            if fault_hook:fault_hook('AFTER_CHECKPOINT_BEFORE_COMMIT')
            c.execute('COMMIT')
            if fault_hook:fault_hook('AFTER_COMMIT')
        return {'idempotent':False,'generation':newgen,'journal_tip':ev_sha,
                'snapshot':json.loads(s),'claim':CLAIM,'recomputed_from_native_law':True}
