"""R7.5 bounded, source-revisioned Gaussian H posterior journal.

Separate third profile. Does not alter R1/R4 or R5/R6A. Transactions commit
complete A-reference Gaussian-mixture posteriors after full B-reference parity.
SQLite is same-owner local custody, not an external signing/administrative root.
"""
from __future__ import annotations

import copy
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
from typing import Any

import numpy as np
from ffbbp import p1p2_r74_contract as C
from ffbbp import p1p2_r74_ref_a as A
from ffbbp_research_reference import p1p2_r74_oracle_b as B

SCHEMA = 'FFBBP_P1P2_R75_FOURTH_H_CONTINUOUS_FIELD_CORRELATED_JOURNAL_V1'
PROFILE_ID = C.PROFILE_ID
RELEASE = 'DENY_FULL_RELEASE'
SOURCE_CLASS = 'SYNTHETIC_ONLY'
NUMERIC_TOL = 2e-11
EVENT_ID = re.compile(r'[A-Za-z0-9_.:-]{1,100}\Z')
MAX_COMPONENTS = 15000
MAX_ARCHIVE_BYTES = 16_000_000
MAX_DECOMPRESSED_BYTES = 120_000_000
MATH_SOURCE_SHA256 = {
    'ffbbp/p1p2_r74_contract.py': '41f67f628e619264d0739751941207bbdf91f9d491f003e4fb21bcb29ff961ac',
    'ffbbp/p1p2_r74_ref_a.py': 'de6a494bf1b02140122d9c7c43945567ce0dbe6bbf26d76a4e24fac3f01b268a',
    'ffbbp_research_reference/p1p2_r74_oracle_b.py': '21dfa50a90fff5dd1f39951f3df807d2b03363e484773cfb1e08053044ee285f',
}


class Refusal(ValueError):
    pass


class Stale(Refusal):
    pass


class Corrupt(Refusal):
    pass


def canonical(x: Any) -> bytes:
    return json.dumps(x, ensure_ascii=False, separators=(',', ':'),
                      sort_keys=True, allow_nan=False).encode('utf-8')


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def identity(x: Any) -> str:
    return digest(canonical(x))


def _hex_sha(s: str) -> bool:
    return type(s) is str and len(s) == 64 and all(c in '0123456789abcdef' for c in s)


def math_lock() -> None:
    root=Path(__file__).resolve().parent.parent
    for rel,expected in MATH_SOURCE_SHA256.items():
        if not _hex_sha(expected) or not (root/rel).is_file() or digest((root/rel).read_bytes())!=expected:
            raise Refusal('R75_H_MATHEMATICAL_SOURCE_LOCK_REFUSED:'+rel)
    if C.PROFILE_ID!=PROFILE_ID or C.RELEASE!=RELEASE or C.SCHEMA!='FFBBP_P1P2_R74_CONTINUOUS_FIELD_CORRELATED_RESIDUAL_H_V1':
        raise Refusal('R75_INHERITED_MODEL_IDENTITY_CHANGED')


def profile_identity() -> str:
    return identity({'schema':SCHEMA,'profile_id':PROFILE_ID,'model_id':C.MODEL_ID,
                     'r71_schema':C.SCHEMA,'math_source_sha256':MATH_SOURCE_SHA256,
                     'scope':'TWO_EPOCH_TWO_SENSOR_CONTINUOUS_GAUSSIAN_FIELD_CORRELATED_RESIDUAL_H_POINT_ONLY',
                     'release':RELEASE})


def _canonical_json(raw: str) -> Any:
    if type(raw) is not str or len(raw)>MAX_DECOMPRESSED_BYTES:
        raise Corrupt('R75_JSON_SIZE')
    try:
        value=json.loads(raw)
        if canonical(value)!=raw.encode():raise Corrupt('R75_NONCANONICAL_JSON')
        return value
    except (ValueError,TypeError,OverflowError) as exc:
        if isinstance(exc,Corrupt):raise
        raise Corrupt('R75_JSON_DECODE') from exc


def _base_head(baseline_sha: str) -> str:
    return identity({'schema':SCHEMA,'baseline_sha256':baseline_sha,
                     'profile_identity':profile_identity()})


def _slot_index(slot: str) -> tuple[int, str]:
    if type(slot) is not str or slot not in C.OPPORTUNITIES:
        raise Refusal('R75_UNSUPPORTED_SOURCE_SLOT')
    return C.EPOCH[slot], slot[3:]


def _source_payload(case: dict, slot: str) -> dict:
    return {'slot':slot,'sensor':case['opportunities'][slot],
            'marks':case['observations'][slot],
            'source_class':SOURCE_CLASS}


def factor_manifest(case: dict, revisions: dict[str,int]) -> list[dict]:
    """One current factor per source opportunity; no derived-evidence duplication."""
    if set(revisions)!=set(C.OPPORTUNITIES) or any(type(x) is not int or x<0 for x in revisions.values()):
        raise Refusal('R75_FACTOR_REVISIONS_INVALID')
    out=[]
    for slot in C.OPPORTUNITIES:
        s=case['opportunities'][slot]['status']
        marks=case['observations'][slot]
        payload_sha=identity(_source_payload(case,slot))
        r=revisions[slot]
        fid=identity({'profile':PROFILE_ID,'slot':slot,'revision':r,
                      'payload_sha256':payload_sha,'role':'H_POINT_SET_JANOSSY' if s=='ACTIVE' else 'UNAVAILABLE'})
        out.append({'slot':slot,'physical_epoch':C.EPOCH[slot],
                    'source_id':'SYNTHETIC/H/'+slot,'revision':r,
                    'source_payload_sha256':payload_sha,'factor_id':fid,
                    'status':s,'factor_role':'H_POINT_SET_JANOSSY' if s=='ACTIVE' else 'UNAVAILABLE_NO_EVIDENCE',
                    'mark_count':len(marks) if marks is not None else None,
                    'shared_nuisance_dependency':'SINGLE_GLOBAL_Z_AND_CORRELATED_B0_B1_WITH_F0_F1',
                    'source_class':SOURCE_CLASS})
    if len({a['source_id'] for a in out})!=4 or len({a['factor_id'] for a in out})!=4:
        raise Refusal('R75_FACTOR_ALIAS_OR_DUPLICATION')
    return out


def apply_event(case: dict, event: dict) -> dict:
    required={'generation','event_id','slot','action','payload','prior_case_sha256',
              'after_case_sha256','previous_head','source_role'}
    if type(event) is not dict or set(event)!=required:
        raise Corrupt('R75_EVENT_SCHEMA')
    slot=event['slot'];_slot_index(slot)
    action=event['action']
    if action not in ('CORRECT','WITHDRAW','RETURN'):
        raise Refusal('R75_INVALID_ACTION')
    if event['source_role']!='SYNTHETIC_RAW_H_OBSERVATION_ONLY':
        raise Refusal('R75_DERIVED_FACTOR_NOT_ADMITTED')
    if event['prior_case_sha256']!=identity(case):
        raise Corrupt('R75_EVENT_PRIOR_CASE_SHA')
    old=case['opportunities'][slot]['status']
    payload=event['payload']
    if type(payload) is not dict or set(payload)!={'status','marks'}:
        raise Refusal('R75_EVENT_PAYLOAD_SCHEMA')
    status=payload['status'];marks=payload['marks']
    if action=='CORRECT':
        if old!='ACTIVE' or status!='ACTIVE':raise Refusal('R75_CORRECT_REQUIRES_ACTIVE')
    elif action=='WITHDRAW':
        if old!='ACTIVE' or status!='UNAVAILABLE' or marks is not None:
            raise Refusal('R75_WITHDRAW_MUST_REMOVE_OPPORTUNITY')
    elif action=='RETURN':
        if old!='UNAVAILABLE' or status!='ACTIVE':raise Refusal('R75_RETURN_REQUIRES_ACTIVE')
    if status not in ('ACTIVE','UNAVAILABLE'):
        raise Refusal('R75_OPPORTUNITY_STATUS')
    if old==status and case['observations'][slot]==marks:
        raise Refusal('R75_NO_OP_EVENT')
    nxt=copy.deepcopy(case)
    nxt['opportunities'][slot]['status']=status
    nxt['observations'][slot]=copy.deepcopy(marks)
    C.validate(nxt)
    if identity(nxt)!=event['after_case_sha256']:
        raise Corrupt('R75_EVENT_AFTER_CASE_SHA')
    return nxt


def create_event(case:dict,generation:int,head:str,event_id:str,slot:str,action:str,payload:dict|None) -> dict:
    if type(generation) is not int or generation<=0 or type(event_id) is not str or not EVENT_ID.fullmatch(event_id):
        raise Refusal('R75_EVENT_ID_OR_GENERATION')
    _slot_index(slot)
    if action=='WITHDRAW':
        if payload is not None:
            raise Refusal('R75_WITHDRAW_REQUIRES_NO_PAYLOAD')
        payload={'status':'UNAVAILABLE','marks':None}
    if type(payload) is not dict:raise Refusal('R75_MISSING_EVENT_PAYLOAD')
    event={'generation':generation,'event_id':event_id,'slot':slot,'action':action,
           'payload':copy.deepcopy(payload),'prior_case_sha256':identity(case),
           'after_case_sha256':'PENDING','previous_head':head,
           'source_role':'SYNTHETIC_RAW_H_OBSERVATION_ONLY'}
    # Derive rather than trust after-hash supplied by a caller.
    tmp=copy.deepcopy(case)
    if set(payload)!={'status','marks'}:raise Refusal('R75_EVENT_PAYLOAD_SCHEMA')
    tmp['opportunities'][slot]['status']=payload['status']
    tmp['observations'][slot]=copy.deepcopy(payload['marks'])
    event['after_case_sha256']=identity(tmp)
    apply_event(case,event)
    return event


def _connect(path:Path,ro:bool=False)->sqlite3.Connection:
    if ro:
        db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,isolation_level=None)
        db.execute('PRAGMA query_only=ON')
    else:
        db=sqlite3.connect(str(path),timeout=15,isolation_level=None)
        db.execute('PRAGMA journal_mode=DELETE')  # Portable self-contained offline journal file.
        db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA busy_timeout=15000')
    return db


TRIGGERS={
 'r75_guard_preinitial_or_uncommitted_event':
     "CREATE TRIGGER r75_guard_preinitial_or_uncommitted_event BEFORE INSERT ON source_events "
     "WHEN NOT EXISTS(SELECT 1 FROM joint_snapshots WHERE source_gen=(SELECT source_gen FROM source_meta WHERE id=1)) "
     "BEGIN SELECT RAISE(ABORT,'R75_CURRENT_FULL_POSTERIOR_REQUIRED'); END",
 'r75_guard_snap_update':
     "CREATE TRIGGER r75_guard_snap_update BEFORE UPDATE ON joint_snapshots "
     "BEGIN SELECT RAISE(ABORT,'R75_IMMUTABLE_POSTERIOR'); END",
 'r75_guard_snap_delete':
     "CREATE TRIGGER r75_guard_snap_delete BEFORE DELETE ON joint_snapshots "
     "BEGIN SELECT RAISE(ABORT,'R75_IMMUTABLE_POSTERIOR'); END",
 'r75_guard_event_update':
     "CREATE TRIGGER r75_guard_event_update BEFORE UPDATE ON source_events "
     "BEGIN SELECT RAISE(ABORT,'R75_IMMUTABLE_SOURCE_EVENT'); END",
 'r75_guard_event_delete':
     "CREATE TRIGGER r75_guard_event_delete BEFORE DELETE ON source_events "
     "BEGIN SELECT RAISE(ABORT,'R75_IMMUTABLE_SOURCE_EVENT'); END",
 'r75_guard_factor_update':
     "CREATE TRIGGER r75_guard_factor_update BEFORE UPDATE ON source_factor_versions "
     "BEGIN SELECT RAISE(ABORT,'R75_IMMUTABLE_SOURCE_FACTOR'); END",
 'r75_guard_factor_delete':
     "CREATE TRIGGER r75_guard_factor_delete BEFORE DELETE ON source_factor_versions "
     "BEGIN SELECT RAISE(ABORT,'R75_IMMUTABLE_SOURCE_FACTOR'); END",
 'r75_guard_snap_identity':
     "CREATE TRIGGER r75_guard_snap_identity BEFORE INSERT ON joint_snapshots "
     "WHEN NEW.source_gen!=(SELECT source_gen FROM source_meta WHERE id=1) OR "
     "NEW.source_head!=(SELECT source_head FROM source_meta WHERE id=1) OR "
     "NEW.case_sha!=(SELECT active_case_sha FROM source_meta WHERE id=1) "
     "BEGIN SELECT RAISE(ABORT,'R75_SNAPSHOT_SOURCE_MISMATCH'); END",
}


def guard_fingerprint()->str:return identity({'schema':SCHEMA,'triggers':TRIGGERS})


def _guard(db:sqlite3.Connection) -> None:
    actual=dict(db.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' AND name LIKE 'r75_guard_%'").fetchall())
    if actual!=TRIGGERS:
        raise Corrupt('R75_SQLITE_GUARD_DEFECT')
    row=db.execute('SELECT schema,profile_id,profile_sha,guard_sha FROM journal_identity WHERE id=1').fetchone()
    if row!=(SCHEMA,PROFILE_ID,profile_identity(),guard_fingerprint()):
        raise Corrupt('R75_JOURNAL_IDENTITY_DEFECT')


def state(db:sqlite3.Connection, verify_snapshots:bool=False):
    """Reconstruct active source and exact factor ancestry from immutable baseline/events."""
    try:
        _guard(db)
        row=db.execute('SELECT schema,profile_id,profile_sha,source_gen,source_head,active_case_sha,baseline_json,baseline_sha FROM source_meta WHERE id=1').fetchone()
        if row is None:raise Corrupt('R75_MISSING_SOURCE_META')
        schema,profile,psha,gen,head,csha,base_json,base_sha=row
        if schema!=SCHEMA or profile!=PROFILE_ID or psha!=profile_identity() or type(gen) is not int or gen<0:
            raise Corrupt('R75_MODEL_OR_SOURCE_IDENTITY')
        if digest(base_json.encode())!=base_sha:
            raise Corrupt('R75_BASELINE_BYTES_HASH')
        case=_canonical_json(base_json)
        C.validate(case)
        prev=_base_head(base_sha);rev={o:0 for o in C.OPPORTUNITIES}
        cases={0:copy.deepcopy(case)};factor_sets={0:factor_manifest(case,rev)}
        seen=set();n=0
        for g,eid,body_json,eh in db.execute('SELECT generation,event_id,body_json,event_sha FROM source_events ORDER BY generation'):
            n+=1
            if type(g) is not int or g!=n or type(eid) is not str or eid in seen or not EVENT_ID.fullmatch(eid):
                raise Corrupt('R75_EVENT_SEQUENCE')
            evt=_canonical_json(body_json)
            if evt['generation']!=g or evt['event_id']!=eid or evt['previous_head']!=prev or identity(evt)!=eh:
                raise Corrupt('R75_EVENT_CHAIN')
            case=apply_event(case,evt);seen.add(eid);prev=eh
            rev[evt['slot']]+=1
            cases[g]=copy.deepcopy(case);factor_sets[g]=factor_manifest(case,rev)
        if n!=gen or prev!=head or identity(case)!=csha:
            raise Corrupt('R75_ACTIVE_SOURCE_HEAD_MISMATCH')
        expected_factors=[(g,entry['slot'],canonical(entry).decode()) for g,manifest in factor_sets.items() for entry in manifest]
        actual_factors=db.execute('SELECT source_gen,slot,factor_json FROM source_factor_versions ORDER BY source_gen,slot').fetchall()
        if expected_factors!=actual_factors:
            raise Corrupt('R75_FACTOR_VERSION_RECONSTRUCTION_MISMATCH')
        # Every earlier source generation must have exactly one retained complete posterior;
        # only the current one may legitimately be pending.
        generations=[x[0] for x in db.execute('SELECT source_gen FROM joint_snapshots ORDER BY source_gen').fetchall()]
        if generations not in (list(range(gen)),list(range(gen+1))):
            raise Corrupt('R75_SNAPSHOT_GENERATION_GAP_OR_DUPLICATE')
        if verify_snapshots:
            for g in generations:
                record=db.execute('SELECT source_head,case_sha,model_identity,observation_identity,posterior_blob,posterior_sha,component_count,review_sha,source_factors_json,previous_receipt_sha,receipt_sha FROM joint_snapshots WHERE source_gen=?',(g,)).fetchone()
                if record[1]!=identity(cases[g]) or record[2]!=C.model_identity(cases[g]) or record[3]!=C.observation_identity(cases[g]):
                    raise Corrupt('R75_STORED_CASE_IDENTITY')
                if _canonical_json(record[8])!=factor_sets[g]:
                    raise Corrupt('R75_STORED_FACTORS_CHANGED')
                decode_posterior(record[4],record[5],record[6])
        return cases, factor_sets, {'schema':SCHEMA,'profile_id':PROFILE_ID,'source_generation':gen,
                                    'source_head':head,'case_sha256':csha,
                                    'model_identity':C.model_identity(case),
                                    'observation_identity':C.observation_identity(case),
                                    'profile_identity_sha256':profile_identity(),
                                    'initial_posterior_committed':0 in generations,
                                    'current_posterior_committed':gen in generations,
                                    'claim':'SOFT_ONLY' if gen in generations else 'ABSTAIN',
                                    'programme_release':RELEASE}
    except (sqlite3.DatabaseError,sqlite3.OperationalError,KeyError,TypeError,IndexError) as exc:
        if isinstance(exc,Corrupt):raise
        raise Corrupt('R75_SQLITE_SOURCE_OR_FACTOR_CORRUPTION') from exc


def serialize_posterior(p:dict)->tuple[bytes,str,int]:
    if p.get('schema')!=C.SCHEMA or p.get('profile_id')!=PROFILE_ID or p.get('programme_release')!=RELEASE:
        raise Refusal('R75_POSTERIOR_SCHEMA_OR_CLAIM')
    comps=p.get('components')
    if type(comps) is not list or not (1<=len(comps)<=MAX_COMPONENTS):
        raise Refusal('R75_POSTERIOR_COMPONENT_LIMIT')
    if len(set(x['id'] for x in comps))!=len(comps):raise Refusal('R75_DUPLICATE_POSTERIOR_COMPONENTS')
    if abs(math.fsum(x['probability'] for x in comps)-1)>NUMERIC_TOL:
        raise Refusal('R75_POSTERIOR_NOT_NORMALIZED')
    raw=canonical(p)
    if len(raw)>MAX_DECOMPRESSED_BYTES:raise Refusal('R75_POSTERIOR_RAW_SIZE_LIMIT')
    z=gzip.compress(raw,compresslevel=6,mtime=0)
    if len(z)>MAX_ARCHIVE_BYTES:raise Refusal('R75_POSTERIOR_ARCHIVE_LIMIT')
    return z,digest(raw),len(comps)


def decode_posterior(z:bytes,sha:str,count:int)->dict:
    if type(z) is not bytes or len(z)>MAX_ARCHIVE_BYTES or not _hex_sha(sha) or type(count) is not int or not (1<=count<=MAX_COMPONENTS):
        raise Corrupt('R75_POSTERIOR_ARCHIVE_CONTRACT')
    try:
        # Bounded gzip streaming decompression to resist short zip bombs.
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(z)) as stream:
            raw=stream.read(MAX_DECOMPRESSED_BYTES+1)
            if len(raw)>MAX_DECOMPRESSED_BYTES or stream.read(1):raise Corrupt('R75_POSTERIOR_DECOMPRESSION_BUDGET')
        if digest(raw)!=sha:raise Corrupt('R75_POSTERIOR_HASH')
        p=_canonical_json(raw.decode('utf8'))
        if len(p['components'])!=count:raise Corrupt('R75_POSTERIOR_COMPONENT_COUNT')
        if serialize_posterior(p)!=(z,sha,count):raise Corrupt('R75_POSTERIOR_NONCANONICAL_GZIP')
        return p
    except Corrupt:raise
    except (UnicodeError,ValueError,TypeError,OSError,EOFError,KeyError) as exc:
        raise Corrupt('R75_POSTERIOR_DECODE_FAILURE') from exc


def independent_parity(a:dict,b:dict) -> dict:
    """Compare complete represented origins, full Gaussian blocks and common mixture.

    This is source-algorithm agreement, not a global numerical certificate.
    """
    req={'schema','profile_id','model_identity','observation_identity','components',
         'common_coordinates','common_posterior_mean','common_posterior_covariance',
         'field_representation','sensor_residual_representation',
         'undetected_ppp_conditional_path_rates','unconditional_undetected_PPP_claim',
         'number_of_physical_transitions','runtime_registered','programme_release'}
    if not req.issubset(a) or not req.issubset(b):
        raise Refusal('R75_PARITY_SCHEMA_MISSING')
    for k in ('schema','profile_id','model_identity','observation_identity','common_coordinates',
              'field_representation','sensor_residual_representation',
              'undetected_ppp_conditional_path_rates','unconditional_undetected_PPP_claim',
              'number_of_physical_transitions','runtime_registered','programme_release'):
        if a[k]!=b[k]:raise Refusal('R75_POSTERIOR_GLOBAL_SEMANTIC_DISAGREEMENT:'+k)
    if (a['schema']!=C.SCHEMA or a['profile_id']!=PROFILE_ID or
        a['common_coordinates']!=['F0','F1','Z','B0','B1'] or
        a['unconditional_undetected_PPP_claim'] is not False or
        a['number_of_physical_transitions']!=1 or
        len(a['components'])!=len(b['components']) or
        [x['id'] for x in a['components']] != [y['id'] for y in b['components']]):
        raise Refusal('R75_FULL_POSTERIOR_SUPPORT_DISAGREEMENT')
    errors={'log_mass':0.,'probability':0.,'mean':0.,'full_covariance':0.,
            'common_mean':0.,'common_full_covariance':0.}
    for x,y in zip(a['components'],b['components']):
        for key in ('id','groups','coordinates','bernoulli_path','detected_ppp_objects',
                    'bernoulli_exists','bernoulli_alive_epoch1'):
            if x[key]!=y[key]:raise Refusal('R75_POSTERIOR_SEMANTIC_DISAGREEMENT:'+key)
        for key in ('log_mass','probability'):
            if not math.isfinite(x[key]) or not math.isfinite(y[key]):
                raise Refusal('R75_NONFINITE_COMPONENT')
            errors[key]=max(errors[key],abs(x[key]-y[key]))
        xx=np.asarray(x['mean'],dtype=float);yy=np.asarray(y['mean'],dtype=float)
        cx=np.asarray(x['covariance'],dtype=float);cy=np.asarray(y['covariance'],dtype=float)
        if (xx.shape!=yy.shape or cx.shape!=cy.shape or cx.shape!=(len(xx),len(xx))
                or not np.isfinite(cx).all() or not np.isfinite(cy).all()):
            raise Refusal('R75_GAUSSIAN_DIMENSIONS')
        errors['mean']=max(errors['mean'],float(np.max(np.abs(xx-yy))))
        errors['full_covariance']=max(errors['full_covariance'],float(np.max(np.abs(cx-cy))))
    for name,key in [('common_mean','common_posterior_mean'),
                     ('common_full_covariance','common_posterior_covariance')]:
        x=np.asarray(a[key],dtype=float);y=np.asarray(b[key],dtype=float)
        shape=(5,) if name=='common_mean' else (5,5)
        if x.shape!=shape or y.shape!=shape or not np.isfinite(x).all() or not np.isfinite(y).all():
            raise Refusal('R75_COMMON_GAUSSIAN_DIMENSIONS')
        errors[name]=float(np.max(np.abs(x-y)))
    z=abs(a['log_evidence_density']-b['log_evidence_density'])
    if max([z]+list(errors.values()))>NUMERIC_TOL:
        raise Refusal('R75_A_B_REFERENCE_DISAGREEMENT')
    return {'algorithm_A':a['algorithm'],'algorithm_B':b['algorithm'],
            'component_count':len(a['components']),'maximum_component_errors':errors,
            'absolute_log_evidence_difference':z,'tolerance':NUMERIC_TOL,
            'status':'PASS_SCOPED_SAME_MODEL_INDEPENDENT_ALGORITHMS',
            'scientific_qualification':False,'programme_release':RELEASE}


def _build_prepared(case:dict,token:dict,factors:list[dict]) -> dict:
    a=A.solve(case)
    b=B.solve(case)
    review=independent_parity(a,b)
    blob,p_sha,n=serialize_posterior(a)
    return {'source_generation':token['source_generation'],'source_head':token['source_head'],
            'case_sha256':token['case_sha256'],'model_identity':C.model_identity(case),
            'observation_identity':C.observation_identity(case),'posterior_blob':blob,
            'posterior_sha':p_sha,'component_count':n,'review':review,
            'source_factors':factors,
            'prepared_digest':identity({'source_generation':token['source_generation'],
                                        'source_head':token['source_head'],'case_sha256':token['case_sha256'],
                                        'posterior_sha256':p_sha,'factor_manifest_sha256':identity(factors),
                                        'review_sha256':identity(review)})}


class Transaction:
    def __init__(self,path:str|Path):
        math_lock()
        self.path=Path(path)
        if not self.path.is_file() or self.path.is_symlink():raise Refusal('R75_DB_NOT_REGULAR_FILE')
        self.db=_connect(self.path)
        try:state(self.db)
        except Exception:
            self.db.close();raise

    @classmethod
    def initialize(cls,path:str|Path,raw:dict)->'Transaction':
        math_lock()
        case=C.validate(raw)
        p=Path(path)
        if p.exists() or p.is_symlink():raise Refusal('R75_DB_ALREADY_EXISTS')
        p.parent.mkdir(parents=True,exist_ok=True)
        baseline=canonical(case);base_sha=digest(baseline);head=_base_head(base_sha)
        factors=factor_manifest(case,{op:0 for op in C.OPPORTUNITIES})
        db=_connect(p)
        try:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE journal_identity (id INTEGER PRIMARY KEY CHECK(id=1),schema TEXT NOT NULL,profile_id TEXT NOT NULL,profile_sha TEXT NOT NULL,guard_sha TEXT NOT NULL)')
            db.execute('CREATE TABLE source_meta (id INTEGER PRIMARY KEY CHECK(id=1),schema TEXT NOT NULL,profile_id TEXT NOT NULL,profile_sha TEXT NOT NULL,source_gen INTEGER NOT NULL,source_head TEXT NOT NULL,active_case_sha TEXT NOT NULL,baseline_json TEXT NOT NULL,baseline_sha TEXT NOT NULL)')
            db.execute('CREATE TABLE source_events (generation INTEGER PRIMARY KEY,event_id TEXT UNIQUE NOT NULL,body_json TEXT NOT NULL,event_sha TEXT UNIQUE NOT NULL)')
            db.execute('CREATE TABLE source_factor_versions (source_gen INTEGER NOT NULL,slot TEXT NOT NULL,factor_json TEXT NOT NULL,PRIMARY KEY(source_gen,slot))')
            db.execute('CREATE TABLE joint_snapshots (source_gen INTEGER PRIMARY KEY,source_head TEXT NOT NULL,case_sha TEXT NOT NULL,model_identity TEXT NOT NULL,observation_identity TEXT NOT NULL,posterior_blob BLOB NOT NULL,posterior_sha TEXT NOT NULL,component_count INTEGER NOT NULL,review_sha TEXT NOT NULL,source_factors_json TEXT NOT NULL,prepared_sha TEXT NOT NULL,previous_receipt_sha TEXT,receipt_sha TEXT UNIQUE NOT NULL)')
            db.execute('INSERT INTO journal_identity VALUES(1,?,?,?,?)',(SCHEMA,PROFILE_ID,profile_identity(),guard_fingerprint()))
            db.execute('INSERT INTO source_meta VALUES(1,?,?,?,?,?,?,?,?)',(SCHEMA,PROFILE_ID,profile_identity(),0,head,identity(case),baseline.decode(),base_sha))
            for entry in factors:
                db.execute('INSERT INTO source_factor_versions VALUES(?,?,?)',(0,entry['slot'],canonical(entry).decode()))
            for ddl in TRIGGERS.values():db.execute(ddl)
            db.execute('COMMIT')
        except Exception:
            if db.in_transaction:db.execute('ROLLBACK')
            db.close();raise
        db.close()
        return cls(p)

    def close(self):self.db.close()
    def token(self)->dict:return state(self.db)[2]
    def status(self)->dict:
        cases,factors,tok=state(self.db)
        return {'schema':SCHEMA,'profile_id':PROFILE_ID,'source':tok,
                'posterior':self.inspect(),'source_factor_count':4,
                'n_generations':tok['source_generation']+1,
                'programme_release':RELEASE,'source_class':SOURCE_CLASS}

    def _current_receipt(self):
        row=self.db.execute('SELECT receipt_sha FROM joint_snapshots ORDER BY source_gen DESC LIMIT 1').fetchone()
        return row[0] if row else None

    def anchor(self)->dict:
        token=self.token()
        return {'schema':SCHEMA,'profile_id':PROFILE_ID,'profile_identity_sha256':profile_identity(),
                'source_generation':token['source_generation'],'source_head':token['source_head'],
                'case_sha256':token['case_sha256'],'current_receipt_sha256':self._current_receipt() if token['current_posterior_committed'] else None,
                'last_retained_receipt_sha256':self._current_receipt(),
                'external_administration':False,'source_class':SOURCE_CLASS,'programme_release':RELEASE}

    def _require_token(self,expected:dict,actual:dict)->None:
        if type(expected) is not dict or set(expected)!=set(actual):raise Stale('R75_TOKEN_SCHEMA_REFUSAL')
        if expected!=actual:raise Stale('R75_STALE_OR_CROSS_PROFILE_TOKEN')

    def prepare(self,expected:dict)->dict:
        cases,factors,token=state(self.db)
        self._require_token(expected,token)
        if token['current_posterior_committed']:
            raise Refusal('R75_CURRENT_POSTERIOR_ALREADY_COMMITTED')
        return _build_prepared(cases[token['source_generation']],token,factors[token['source_generation']])

    def commit(self,prepared:dict,expected:dict,crash_before_commit:bool=False)->dict:
        if type(prepared) is not dict:raise Refusal('R75_PREPARED_MISSING')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            cases,factors,token=state(self.db)
            self._require_token(expected,token)
            if token['current_posterior_committed']:raise Refusal('R75_ALREADY_COMMITTED')
            g=token['source_generation']
            candidate=_build_prepared(cases[g],token,factors[g])
            if prepared!=candidate:raise Refusal('R75_PREPARED_FULL_POSTERIOR_OR_FACTORS_CHANGED')
            prior=self._current_receipt()
            record={'source_gen':g,'source_head':token['source_head'],'case_sha':token['case_sha256'],
                    'model_identity':candidate['model_identity'],
                    'observation_identity':candidate['observation_identity'],
                    'posterior_sha':candidate['posterior_sha'],
                    'component_count':candidate['component_count'],
                    'review_sha':identity(candidate['review']),
                    'source_factors_sha':identity(candidate['source_factors']),
                    'prepared_sha':candidate['prepared_digest'],
                    'previous_receipt_sha':prior,
                    'claim':'PRIVATE_SOFT_ONLY_SYNTHETIC_CONTINUOUS_FIELD_REFERENCE','programme_release':RELEASE}
            receipt=identity({'schema':SCHEMA,'record':record})
            self.db.execute('INSERT INTO joint_snapshots VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                            (g,token['source_head'],token['case_sha256'],
                             candidate['model_identity'],candidate['observation_identity'],
                             candidate['posterior_blob'],candidate['posterior_sha'],candidate['component_count'],
                             identity(candidate['review']),canonical(candidate['source_factors']).decode(),
                             candidate['prepared_digest'],prior,receipt))
            if crash_before_commit:raise Refusal('R75_TEST_CRASH_ROLLBACK')
            self.db.execute('COMMIT')
            return {**record,'receipt_sha256':receipt}
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise

    def run(self,expected:dict)->dict:return self.commit(self.prepare(expected),expected)

    def correct(self,expected:dict,event_id:str,slot:str,action:str,payload:dict|None)->dict:
        self.db.execute('BEGIN IMMEDIATE')
        try:
            cases,factors,token=state(self.db)
            self._require_token(expected,token)
            if not token['current_posterior_committed']:
                raise Refusal('R75_CURRENT_FULL_POSTERIOR_REQUIRED')
            g=token['source_generation']+1
            if self.db.execute('SELECT 1 FROM source_events WHERE event_id=?',(event_id,)).fetchone():
                raise Refusal('R75_DUPLICATE_EVENT_ID')
            event=create_event(cases[g-1],g,token['source_head'],event_id,slot,action,payload)
            new=apply_event(cases[g-1],event)
            event_sha=identity(event)
            self.db.execute('INSERT INTO source_events VALUES(?,?,?,?)',(g,event_id,canonical(event).decode(),event_sha))
            self.db.execute('UPDATE source_meta SET source_gen=?,source_head=?,active_case_sha=? WHERE id=1',(g,event_sha,identity(new)))
            rev={x['slot']:x['revision'] for x in factors[g-1]};rev[slot]+=1
            new_factors=factor_manifest(new,rev)
            for e in new_factors:
                self.db.execute('INSERT INTO source_factor_versions VALUES(?,?,?)',(g,e['slot'],canonical(e).decode()))
            self.db.execute('COMMIT')
            return self.token()
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise

    def inspect(self,generation:int|None=None)->dict:
        cases,factors,token=state(self.db)
        g=token['source_generation'] if generation is None else generation
        if type(g) is not int or not 0<=g<=token['source_generation']:
            raise Refusal('R75_GENERATION_OUT_OF_SCOPE')
        record=self.db.execute('SELECT source_head,case_sha,model_identity,observation_identity,posterior_blob,posterior_sha,component_count,review_sha,source_factors_json,prepared_sha,previous_receipt_sha,receipt_sha FROM joint_snapshots WHERE source_gen=?',(g,)).fetchone()
        if record is None:
            return {'schema':SCHEMA,'generation':g,'status':'SOURCE_PENDING_RECOMPUTE',
                    'claim':'ABSTAIN','programme_release':RELEASE,
                    'posterior':None,'source_factors':factors[g]}
        sh,cs,mi,oi,blob,psha,n,rsha,fjson,prepared,prev,receipt=record
        if sh!=(token['source_head'] if g==token['source_generation'] else _head_at(self.db,g)) or cs!=identity(cases[g]) or mi!=C.model_identity(cases[g]) or oi!=C.observation_identity(cases[g]):
            raise Corrupt('R75_INSPECT_MODEL_SOURCE_MISMATCH')
        if _canonical_json(fjson)!=factors[g] or not _hex_sha(rsha) or not _hex_sha(prepared):
            raise Corrupt('R75_INSPECT_FACTOR_OR_REVIEW_SHA')
        posterior=decode_posterior(blob,psha,n)
        if posterior['model_identity']!=mi or posterior['observation_identity']!=oi:
            raise Corrupt('R75_INSPECT_POSTERIOR_MODEL_MISMATCH')
        return {'schema':SCHEMA,'generation':g,
                'status':'COMMITTED_CURRENT_SYNTHETIC' if g==token['source_generation'] else 'SUPERSEDED_NOT_CURRENT',
                'claim':'SOFT_ONLY' if g==token['source_generation'] else 'HISTORICAL_ONLY',
                'posterior':posterior,'source_factors':factors[g],
                'posterior_sha256':psha,'posterior_component_count':n,
                'receipt_sha256':receipt,'programme_release':RELEASE}

    def verify(self,expected_anchor:dict|None=None)->dict:
        from ffbbp_research_reference import p1p2_r75_offline as offline
        return offline.verify_database(self.path,expected_anchor)


def _head_at(db:sqlite3.Connection,g:int)->str:
    if g==0:return _base_head(db.execute('SELECT baseline_sha FROM source_meta WHERE id=1').fetchone()[0])
    row=db.execute('SELECT event_sha FROM source_events WHERE generation=?',(g,)).fetchone()
    if row is None:raise Corrupt('R75_MISSING_GENERATION_HEAD')
    return row[0]
