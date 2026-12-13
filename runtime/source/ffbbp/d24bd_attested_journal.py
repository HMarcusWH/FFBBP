"""D24BD atomic source+review+posterior journal, synthetic scope only.

Every revision stores its signed review set in the SAME SQLite transaction as
its factor and posterior checkpoint; no separate policy sidecar can be forgotten
on restart. Replay recomputes the entire evidence target from current revisions.
An SQLite hash chain is not malicious-host signing or tenant isolation.
"""
from __future__ import annotations
import json,hashlib,os,sqlite3,copy
from contextlib import closing
from pathlib import Path
from typing import Callable
from . import d24bd_admission as adm
from . import d24bc_signed_journal as bc
from . import d24bc_continuous_clock as model

SCHEMA='FFBBP_D24BD_DUAL_REVIEWED_SOURCE_POSTERIOR_OWNER_V1'
Refusal=adm.Refusal

def stable(obj):return adm.stable(obj)
def digest(obj):return adm.digest(obj)
def sha_text(s):return hashlib.sha256(s.encode()).hexdigest()

def record(r,reviews):
    return {'schema':SCHEMA+'_EVENT','revision':r.record(),
       'reviews':copy.deepcopy(reviews),'claim':adm.CLAIM}

def checkpoint(active,kind,policy,expected_policy_sha256):
    trust=adm.trust_registry(policy,expected_sha256=expected_policy_sha256)
    post=bc.snapshot(active,kind,trust)
    if post['status']=='JOINT_SYNTHETIC_SOFT_ONLY':
        assert post['claim']==bc.CLAIM
    return {'schema':SCHEMA+'_CHECKPOINT','posterior':post,
            'authority_profile_sha256':expected_policy_sha256,
            'claim':adm.CLAIM,'real_world_admitted':False,
            'operational_permission':False}

def _tip(index,prev,event_blob):
    return digest({'schema':SCHEMA,'sequence':index,'prev':prev,
                   'event_sha256':sha_text(event_blob)})

class ReviewedPosteriorOwner:
    def __init__(self,path,policy,*,expected_policy_sha256,kind='SHARED_CONTINUOUS_TIME',max_lag_epochs=1):
        adm.validate_policy(policy,expected_sha256=expected_policy_sha256)
        if kind not in model.KINDS:raise Refusal('model law not admitted')
        if type(max_lag_epochs)!=int or not 0<=max_lag_epochs<=2:
            raise Refusal('unregistered lag profile')
        self.path=Path(path)
        if not self.path.parent.is_dir() or self.path.is_symlink():raise Refusal('unsafe journal directory')
        if self.path.exists() and (not self.path.is_file() or self.path.is_symlink()):
            raise Refusal('unsafe journal file')
        self.policy=copy.deepcopy(policy)
        self.expected_policy_sha256=expected_policy_sha256
        self.kind=kind;self.max_lag_epochs=max_lag_epochs
        if not self.path.exists():
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
        self._init();self.verify()

    def _conn(self):
        db=sqlite3.connect(str(self.path),timeout=12,isolation_level=None)
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA foreign_keys=ON')
        return db
    def _meta(self):
        return {'schema':SCHEMA,'policy_sha256':self.expected_policy_sha256,
            'kind':self.kind,'model_sha256':model.MODEL_SHA[self.kind],
            'max_lag_epochs':str(self.max_lag_epochs),'claim':adm.CLAIM}
    def _init(self):
        with closing(self._conn()) as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS events(i INTEGER PRIMARY KEY,event TEXT NOT NULL,event_sha TEXT NOT NULL,prev TEXT NOT NULL,tip TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS snapshots(i INTEGER PRIMARY KEY,snapshot TEXT NOT NULL,snapshot_sha TEXT NOT NULL)')
            if not db.execute('SELECT COUNT(*) FROM meta').fetchone()[0]:
                for k,v in self._meta().items():db.execute('INSERT INTO meta VALUES (?,?)',(k,v))
                zero=stable(checkpoint({},self.kind,self.policy,self.expected_policy_sha256))
                db.execute('INSERT INTO snapshots VALUES (0,?,?)',(zero,sha_text(zero)))
            db.execute('COMMIT')
    def _replay(self,db):
        if dict(db.execute('SELECT k,v FROM meta'))!=self._meta():
            raise Refusal('policy/law fingerprint changed')
        events=db.execute('SELECT i,event,event_sha,prev,tip FROM events ORDER BY i').fetchall()
        snapshots=db.execute('SELECT i,snapshot,snapshot_sha FROM snapshots ORDER BY i').fetchall()
        initial=stable(checkpoint({},self.kind,self.policy,self.expected_policy_sha256))
        if len(snapshots)!=len(events)+1 or snapshots[0]!=(0,initial,sha_text(initial)):
            raise Refusal('invalid empty checkpoint or incomplete journal')
        active={};old_tip='GENESIS'
        trust=adm.trust_registry(self.policy,expected_sha256=self.expected_policy_sha256)
        for i,(seq,blob,d,prev,tip) in enumerate(events,1):
            if seq!=i or sha_text(blob)!=d or prev!=old_tip or tip!=_tip(i,prev,blob):
                raise Refusal('revision journal chain broken')
            try:
                item=json.loads(blob)
                if type(item)!=dict or set(item)!={'schema','revision','reviews','claim'} or \
                   item['schema']!=SCHEMA+'_EVENT' or item['claim']!=adm.CLAIM:
                    raise Refusal('journal event encoding mismatch')
                r=bc.Revision.parse(item['revision'],trust)
                if r.kind!=self.kind:raise Refusal('cross-model event')
                adm.admit(r,item['reviews'],self.policy,expected_policy_sha256=self.expected_policy_sha256)
                prior=active.get(r.family)
                if (r.revision!=(prior.revision+1 if prior else 1) or
                    r.supersedes!=(prior.revision if prior else None)):
                    raise Refusal('source revisions out of order')
                active[r.family]=r
                expect=stable(checkpoint(active,self.kind,self.policy,self.expected_policy_sha256))
            except (ValueError,TypeError,KeyError,IndexError,OverflowError,AssertionError) as e:
                raise Refusal('unadmitted journal event or numerical target') from e
            if snapshots[i]!=(i,expect,sha_text(expect)):
                raise Refusal('admission or posterior replay checkpoint differs')
            old_tip=tip
        return active,len(events),old_tip,json.loads(snapshots[-1][1])
    def verify(self):
        with closing(self._conn()) as db:
            db.execute('BEGIN')
            active,n,tip,latest=self._replay(db)
            db.execute('COMMIT')
        return {'status':'VERIFIED_SOURCE_SCOPE_ATTESTED_SYNTHETIC_ONLY',
                'generation':n,'tip_sha256':tip,'active':sorted(active),
                'checkpoint':latest,'claim':adm.CLAIM}
    def commit(self,r,reviews,*,expected_generation,fail_at:Callable[[str],None]|None=None):
        if type(expected_generation)!=int or expected_generation<0:raise Refusal('expected generation invalid')
        adm.admit(r,reviews,self.policy,expected_policy_sha256=self.expected_policy_sha256)
        blob=stable(record(r,reviews))
        with closing(self._conn()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                active,n,tip,_=self._replay(db)
                old=active.get(r.family)
                if old and old.revision==r.revision:
                    # Idempotence only for the identical revision AND review bytes.
                    match=db.execute('SELECT event FROM events ORDER BY i DESC').fetchall()
                    for (prior_blob,) in match:
                        e=json.loads(prior_blob)
                        if e['revision']['family']==r.family and e['revision']['revision']==r.revision:
                            if prior_blob==blob:
                                db.execute('ROLLBACK')
                                return {'idempotent':True,**self.verify()}
                            raise Refusal('conflicting same revision or review')
                    raise Refusal('prior revision missing')
                if n!=expected_generation:raise Refusal('stale optimistic generation')
                if r.kind!=self.kind:raise Refusal('cross-model revision')
                if (r.revision!=(old.revision+1 if old else 1) or
                    r.supersedes!=(old.revision if old else None)):
                    raise Refusal('revision gap or wrong supersedes')
                latest=max((v.event_epoch for v in active.values()),default=r.event_epoch)
                if latest-r.event_epoch>self.max_lag_epochs:
                    raise Refusal('source event past bounded lag')
                fresh={**active,r.family:r}
                new_check=stable(checkpoint(fresh,self.kind,self.policy,self.expected_policy_sha256))
                i=n+1;newtip=_tip(i,tip,blob)
                if fail_at:fail_at('AFTER_PREPARE')
                db.execute('INSERT INTO events VALUES (?,?,?,?,?)',(i,blob,sha_text(blob),tip,newtip))
                if fail_at:fail_at('AFTER_EVENT')
                db.execute('INSERT INTO snapshots VALUES (?,?,?)',(i,new_check,sha_text(new_check)))
                if fail_at:fail_at('AFTER_CHECKPOINT')
                db.execute('COMMIT')
                if fail_at:fail_at('AFTER_COMMIT')
                return {'idempotent':False,'generation':i,'tip_sha256':newtip,
                        'checkpoint':json.loads(new_check)}
            except BaseException:
                try:db.execute('ROLLBACK')
                except sqlite3.OperationalError:pass
                raise
