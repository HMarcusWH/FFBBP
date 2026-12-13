"""R8.1 additive fifth-profile bounded synthetic joint H/G/C/O journal.

Persists the *functional* Poisson-tilted-Gaussian posterior (base full covariance,
origin history, count-tilt parameters and integral), not a Gaussian projection.
Local SQLite/journal custody is not an independent trust root. No full release.
"""
from __future__ import annotations

import copy
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sqlite3
from typing import Any

import numpy as np
from numpy.polynomial.hermite import hermgauss
from ffbbp import p1p2_r80_contract as C
from ffbbp import p1p2_r80_ref_a as A
from ffbbp_research_reference import p1p2_r80_oracle_b as B

SCHEMA = 'FFBBP_P1P2_R81_FIFTH_JOINT_HGCO_FUNCTIONAL_POSTERIOR_JOURNAL_V1'
PROFILE_ID = C.PROFILE_ID
RELEASE = 'DENY_FULL_RELEASE'
SOURCE_CLASS = 'SYNTHETIC_ONLY'
TOL = 2e-11
MAX_COMPONENTS = 15000
MAX_COMPRESSED_BYTES = 24_000_000
MAX_RAW_BYTES = 180_000_000
EVENT_ID = re.compile(r'[A-Za-z0-9_.:-]{1,100}\Z')
ROOTS = C.ROOT_KEYS
MATH_SHA = {
    'ffbbp/p1p2_r74_contract.py':'41f67f628e619264d0739751941207bbdf91f9d491f003e4fb21bcb29ff961ac',
    'ffbbp/p1p2_r74_ref_a.py':'de6a494bf1b02140122d9c7c43945567ce0dbe6bbf26d76a4e24fac3f01b268a',
    'ffbbp_research_reference/p1p2_r74_oracle_b.py':'21dfa50a90fff5dd1f39951f3df807d2b03363e484773cfb1e08053044ee285f',
}
# Freeze the exact inherited R8.0 math source (filled during additive seal).
R80_MATH_SHA = {
    'ffbbp/p1p2_r80_contract.py':'8448764f6ed50c6f089042c85001a88765043aae3a8ead2b54ede0e58c51fe26',
    'ffbbp/p1p2_r80_ref_a.py':'a60df39b05f20c44da0077d122023a219522690f71c203bd34b373843ffb097d',
    'ffbbp_research_reference/p1p2_r80_oracle_b.py':'8af8d077ee0d0c149366c3a525370b3abd95adbf109b3d973990e77404e187a6',
}

class Refusal(ValueError):pass
class Stale(Refusal):pass
class Corrupt(Refusal):pass


def canonical(v:Any)->bytes:
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf8')

def digest(b:bytes)->str:return hashlib.sha256(b).hexdigest()
def identity(v:Any)->str:return digest(canonical(v))
def valid_sha(x)->bool:return type(x) is str and len(x)==64 and all(c in '0123456789abcdef' for c in x)

def parse(s:str)->Any:
    if type(s) is not str or len(s)>MAX_RAW_BYTES:raise Corrupt('R81_NONCANONICAL_OR_OVERSIZE_JSON')
    try:
        obj=json.loads(s)
        if canonical(obj)!=s.encode('utf8'):raise Corrupt('R81_NONCANONICAL_JSON')
        return obj
    except (UnicodeError,ValueError,OverflowError,TypeError) as exc:
        if isinstance(exc,Corrupt):raise
        raise Corrupt('R81_UNPARSABLE_JSON') from exc


def math_lock():
    root=Path(__file__).resolve().parent.parent
    for rel,pin in {**MATH_SHA,**R80_MATH_SHA}.items():
        f=root/rel
        if not f.is_file() or digest(f.read_bytes())!=pin:
            raise Refusal('R81_FROZEN_MATH_SOURCE_MISMATCH:'+rel)
    if C.PROFILE_ID!=PROFILE_ID or C.RELEASE!=RELEASE:
        raise Refusal('R81_WRONG_MATHEMATICAL_PROFILE')


def profile_identity():
    return identity({'schema':SCHEMA,'profile_id':PROFILE_ID,'model_id':C.MODEL_ID,
                     'math_sha':{**MATH_SHA,**R80_MATH_SHA},'source_roots':list(ROOTS),
                     'posterior':'COMPLETE_ORIGIN_GAUSSIAN_BASE_TIMES_POISSON_EXP_LINEAR_FUNCTIONAL',
                     'source_class':SOURCE_CLASS,'programme_release':RELEASE})


def initial_head(base_sha):
    return identity({'schema':SCHEMA,'profile_identity':profile_identity(),'baseline_sha256':base_sha})


def source_payload(case,slot):
    if slot not in ROOTS:raise Refusal('R81_UNKNOWN_SOURCE_ROOT')
    if slot in C.H.OPPORTUNITIES:
        return {'source_root':case['source_roots'][slot],
                'status':case['h_case']['opportunities'][slot]['status'],
                'sensor_config':case['h_case']['opportunities'][slot],
                'marks':case['h_case']['observations'][slot]}
    fam=slot[-1].lower()
    return {'source_root':case['source_roots'][slot], 'family':fam,
            'report':case[fam]}


def factor_manifest(case,revisions):
    if type(revisions) is not dict or set(revisions)!=set(ROOTS) or any(type(v) is not int or v<0 for v in revisions.values()):
        raise Refusal('R81_SOURCE_REVISIONS_SCHEMA')
    rows=[]
    for slot in ROOTS:
        p=source_payload(case,slot)
        status=p['status'] if slot in C.H.OPPORTUNITIES else p['report']['status']
        if slot in C.H.OPPORTUNITIES:role='H_POINT_SET_JANOSSY'
        elif slot=='E1_G':role='G_ORIGIN_RELATIONAL_GAUSSIAN'
        elif slot=='E1_C':role='C_UNTRUNCATED_EXPOSURE_POISSON'
        else:role='O_INVERSE_OPERATOR_GAUSSIAN'
        if status=='UNAVAILABLE':role='UNAVAILABLE_NO_EVIDENCE'
        elif status=='SCHEDULED_MISSING':role='SCHEDULED_MISSING_REPORT_LIKELIHOOD'
        payload_sha=identity(p)
        factor_id=identity({'schema':SCHEMA,'source_root':p['source_root'],
                            'source_revision':revisions[slot],
                            'payload_sha256':payload_sha,'conditional_factor_role':role,
                            'single_joint_law':C.MODEL_ID})
        rows.append({'slot':slot,'source_root':p['source_root'],'source_revision':revisions[slot],
                     'payload_sha256':payload_sha,'factor_id':factor_id,'status':status,
                     'factor_role':role,'physical_epoch':int(slot[1]),
                     'shared_latent_dependencies':'JOINT_F0_F1_Z_B0_B1_Q_AND_H_ORIGINS',
                     'source_class':SOURCE_CLASS})
    if len(rows)!=7 or len({f['source_root'] for f in rows})!=7 or len({f['factor_id'] for f in rows})!=7:
        raise Refusal('R81_MISSING_OR_REUSED_SOURCE_ROOT')
    return rows


def edit_case(case,slot,status,value):
    if slot not in ROOTS:raise Refusal('R81_INVALID_SOURCE_SLOT')
    c=copy.deepcopy(case)
    if slot in C.H.OPPORTUNITIES:
        if status not in ('ACTIVE','UNAVAILABLE'):raise Refusal('R81_H_STATUS_NOT_SUPPORTED')
        c['h_case']['opportunities'][slot]['status']=status
        c['h_case']['observations'][slot]=copy.deepcopy(value)
    else:
        if status not in C.STATES:raise Refusal('R81_GCO_STATUS_NOT_SUPPORTED')
        f=c[slot[-1].lower()];f['status']=status
        f['count' if slot=='E1_C' else 'marks']=copy.deepcopy(value)
    c['source_revision']+=1
    try:C.validate(c)
    except (C.Refusal,C.H.Refusal) as exc:raise Refusal('R81_SOURCE_PAYLOAD_NOT_ADMITTED') from exc
    return c


def event_body(case,generation,head,event_id,slot,action,payload):
    if (type(generation) is not int or generation<=0 or type(event_id) is not str
            or not EVENT_ID.fullmatch(event_id) or slot not in ROOTS):
        raise Refusal('R81_EVENT_ID_GENERATION_ROOT')
    old=source_payload(case,slot)
    previous=old['status'] if slot in C.H.OPPORTUNITIES else old['report']['status']
    prev_val=old['marks'] if slot in C.H.OPPORTUNITIES else old['report']['count' if slot=='E1_C' else 'marks']
    field='count' if slot=='E1_C' else 'marks'
    if action=='WITHDRAW':
        if payload is not None:raise Refusal('R81_WITHDRAW_REQUIRES_NULL_ARGUMENT')
        payload={'status':'UNAVAILABLE',field:None}
    if type(payload) is not dict or set(payload)!={'status',field}:
        raise Refusal('R81_NONRAW_OR_INCOMPLETE_SOURCE_PAYLOAD')
    status,value=payload['status'],payload[field]
    if action=='CORRECT':
        if previous!='ACTIVE' or status!='ACTIVE':raise Refusal('R81_CORRECT_ACTIVE_ONLY')
    elif action=='WITHDRAW':
        if previous not in ('ACTIVE','SCHEDULED_MISSING') or status!='UNAVAILABLE' or value is not None:
            raise Refusal('R81_WITHDRAW_INVALID_TRANSITION')
    elif action=='RETURN':
        if previous!='UNAVAILABLE' or status not in ('ACTIVE','SCHEDULED_MISSING'):
            raise Refusal('R81_RETURN_INVALID_TRANSITION')
    elif action=='MARK_MISSING':
        if slot in C.H.OPPORTUNITIES or previous!='ACTIVE' or status!='SCHEDULED_MISSING' or value is not None:
            raise Refusal('R81_MISSING_INVALID_TRANSITION')
    elif action=='REPORT':
        if previous!='SCHEDULED_MISSING' or status!='ACTIVE':
            raise Refusal('R81_REPORT_INVALID_TRANSITION')
    else:raise Refusal('R81_UNKNOWN_EVENT_ACTION')
    if previous==status and prev_val==value:raise Refusal('R81_NOOP_SOURCE_EVENT')
    next_case=edit_case(case,slot,status,value)
    if next_case['source_roots']!=case['source_roots']:
        raise Refusal('R81_SOURCE_ROOT_CHANGED')
    return {'generation':generation,'event_id':event_id,'slot':slot,'action':action,
            'source_root':case['source_roots'][slot], 'payload':copy.deepcopy(payload),
            'prior_case_sha256':identity(case),'after_case_sha256':identity(next_case),
            'previous_head':head,'source_role':'SYNTHETIC_RAW_FAMILY_OBSERVATION_ONLY'}


def apply_event(case,e):
    keys={'generation','event_id','slot','action','source_root','payload',
          'prior_case_sha256','after_case_sha256','previous_head','source_role'}
    if type(e) is not dict or set(e)!=keys:raise Corrupt('R81_EVENT_SCHEMA')
    if e['source_role']!='SYNTHETIC_RAW_FAMILY_OBSERVATION_ONLY' or e['source_root']!=case['source_roots'].get(e['slot']):
        raise Corrupt('R81_FOREIGN_OR_DERIVED_FACTOR_ADMISSION')
    if e['prior_case_sha256']!=identity(case):raise Corrupt('R81_EVENT_PRIOR_CASE_DIGEST')
    rebuilt=event_body(case,e['generation'],e['previous_head'],e['event_id'],e['slot'],e['action'],
                       None if e['action']=='WITHDRAW' else e['payload'])
    if rebuilt!=e:raise Corrupt('R81_EVENT_MUTATION_OR_BAD_AFTER_HASH')
    f='count' if e['slot']=='E1_C' else 'marks'
    return edit_case(case,e['slot'],e['payload']['status'],e['payload'][f])


def _connect(path,readonly=False):
    if readonly:
        db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,isolation_level=None)
        db.execute('PRAGMA query_only=ON')
    else:
        db=sqlite3.connect(str(path),isolation_level=None,timeout=20)
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA busy_timeout=20000')
    return db

TRIGGERS={
 'r81_source_requires_current_snapshot':"CREATE TRIGGER r81_source_requires_current_snapshot BEFORE INSERT ON source_events WHEN NOT EXISTS(SELECT 1 FROM joint_snapshots WHERE source_gen=(SELECT source_gen FROM source_meta WHERE id=1)) BEGIN SELECT RAISE(ABORT,'R81_UNCOMMITTED_SOURCE'); END",
 'r81_snapshot_must_bind_head':"CREATE TRIGGER r81_snapshot_must_bind_head BEFORE INSERT ON joint_snapshots WHEN NEW.source_gen!=(SELECT source_gen FROM source_meta WHERE id=1) OR NEW.source_head!=(SELECT source_head FROM source_meta WHERE id=1) OR NEW.case_sha!=(SELECT active_case_sha FROM source_meta WHERE id=1) BEGIN SELECT RAISE(ABORT,'R81_STALE_SNAPSHOT'); END",
 'r81_no_update_snapshot':"CREATE TRIGGER r81_no_update_snapshot BEFORE UPDATE ON joint_snapshots BEGIN SELECT RAISE(ABORT,'R81_IMMUTABLE_SNAPSHOT'); END",
 'r81_no_delete_snapshot':"CREATE TRIGGER r81_no_delete_snapshot BEFORE DELETE ON joint_snapshots BEGIN SELECT RAISE(ABORT,'R81_IMMUTABLE_SNAPSHOT'); END",
 'r81_no_update_event':"CREATE TRIGGER r81_no_update_event BEFORE UPDATE ON source_events BEGIN SELECT RAISE(ABORT,'R81_IMMUTABLE_EVENT'); END",
 'r81_no_delete_event':"CREATE TRIGGER r81_no_delete_event BEFORE DELETE ON source_events BEGIN SELECT RAISE(ABORT,'R81_IMMUTABLE_EVENT'); END",
 'r81_no_update_factor':"CREATE TRIGGER r81_no_update_factor BEFORE UPDATE ON source_factor_versions BEGIN SELECT RAISE(ABORT,'R81_IMMUTABLE_FACTOR'); END",
 'r81_no_delete_factor':"CREATE TRIGGER r81_no_delete_factor BEFORE DELETE ON source_factor_versions BEGIN SELECT RAISE(ABORT,'R81_IMMUTABLE_FACTOR'); END",
}

def guard_digest():return identity({'schema':SCHEMA,'triggers':TRIGGERS})

def guard(db):
    try:
        got=dict(db.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' AND name LIKE 'r81_%'").fetchall())
        if got!=TRIGGERS:raise Corrupt('R81_TAMPERED_SQL_TRIGGERS')
        r=db.execute('SELECT schema,profile_id,profile_sha,guard_sha FROM journal_identity WHERE id=1').fetchone()
        if r!=(SCHEMA,PROFILE_ID,profile_identity(),guard_digest()):
            raise Corrupt('R81_JOURNAL_PROFILE_IDENTITY_MISMATCH')
    except sqlite3.DatabaseError as exc:raise Corrupt('R81_SQLITE_GUARD_READ') from exc


def state(db):
    guard(db)
    try:
        row=db.execute('SELECT schema,profile_id,profile_sha,source_gen,source_head,active_case_sha,baseline_json,baseline_sha FROM source_meta WHERE id=1').fetchone()
        if row is None or row[:3]!=(SCHEMA,PROFILE_ID,profile_identity()):raise Corrupt('R81_SOURCE_META_PROFILE')
        _,_,_,g,head,case_sha,base,base_sha=row
        if type(g) is not int or g<0 or digest(base.encode())!=base_sha:raise Corrupt('R81_SOURCE_BASELINE_SHA')
        case=parse(base);C.validate(case)
        revisions={slot:0 for slot in ROOTS};prev=initial_head(base_sha)
        cases={0:copy.deepcopy(case)};factors={0:factor_manifest(case,revisions)}
        seen=set();idx=0
        for gen,eid,body,eh in db.execute('SELECT generation,event_id,body_json,event_sha FROM source_events ORDER BY generation'):
            idx+=1
            if gen!=idx or eid in seen or type(eid) is not str or not EVENT_ID.fullmatch(eid):
                raise Corrupt('R81_NONLINEAR_SOURCE_REVISIONS')
            evt=parse(body)
            if evt['generation']!=gen or evt['event_id']!=eid or evt['previous_head']!=prev or identity(evt)!=eh:
                raise Corrupt('R81_SOURCE_EVENT_CHAIN')
            case=apply_event(case,evt);revisions[evt['slot']]+=1
            cases[gen]=copy.deepcopy(case);factors[gen]=factor_manifest(case,revisions)
            seen.add(eid);prev=eh
        if idx!=g or prev!=head or identity(case)!=case_sha:
            raise Corrupt('R81_ACTIVE_SOURCE_REVISION_DISAGREEMENT')
        expected=sorted((i,f['slot'],canonical(f).decode()) for i,fs in factors.items() for f in fs)
        observed=db.execute('SELECT source_gen,slot,factor_json FROM source_factor_versions ORDER BY source_gen,slot').fetchall()
        if expected!=observed:raise Corrupt('R81_SOURCE_FACTOR_ANCESTRY_CORRUPT')
        versions=[x[0] for x in db.execute('SELECT source_gen FROM joint_snapshots ORDER BY source_gen')]
        if versions not in (list(range(g)),list(range(g+1))):raise Corrupt('R81_MISSING_FULL_POSTERIOR_GENERATION')
        token={'schema':SCHEMA,'profile_id':PROFILE_ID,'profile_identity_sha256':profile_identity(),
               'source_generation':g,'source_head':head,'case_sha256':case_sha,
               'model_identity':C.model_identity(case),'observation_identity':C.observation_identity(case),
               'initial_posterior_committed':0 in versions,'current_posterior_committed':g in versions,
               'claim':'SOFT_ONLY' if g in versions else 'ABSTAIN',
               'programme_release':RELEASE}
        return cases,factors,token
    except (sqlite3.DatabaseError,KeyError,TypeError,IndexError,OverflowError) as exc:
        if isinstance(exc,Corrupt):raise
        raise Corrupt('R81_CORRUPT_SQLITE_OR_SOURCE_FIELDS') from exc


_NODES,_WEIGHTS=hermgauss(96)

def poisson_tilt_spec(case,component):
    """Exact functional form, numerically normalized under declared 96-node scope."""
    c=case['c']
    common={'kind':'EXP_LINEAR_POISSON_TILT_OVER_FULL_GAUSSIAN_BASE' if c['status']=='ACTIVE' else 'IDENTITY_TILT',
            'status':c['status'],'coordinate_basis':component['coordinates'],
            'pair_indicator':bool(component['paired_report_origins']),
            'normalization_scope':'BINARY64_HERMITE_NOT_CERTIFIED_INTERVAL'}
    if c['status']!='ACTIVE':return common
    n=int(c['count']);e=float(c['exposure']);p=component['gaussian_base_mean'];P=component['gaussian_base_covariance']
    idx=(1,2,len(p)-1)
    gains=(float(c['field_gain']),float(c['nuisance_gain']),float(c['operator_gain']))
    coeff=np.zeros(len(p))
    for i,w in zip(idx,gains):coeff[i]+=w
    mu=float(np.dot(coeff,np.asarray(p,dtype=float)))
    variance=float(coeff @ np.asarray(P,dtype=float) @ coeff)
    if variance<-1e-12:raise Refusal('R81_TILT_NEGATIVE_BASE_VARIANCE')
    if e==0:logn=0.
    else:
        offset=math.log(e)+float(c['log_rate'])+float(c['pair_log_rate_gain'])*int(common['pair_indicator'])
        nodes=mu+math.sqrt(2*max(variance,0.))*_NODES
        l=-np.exp(np.clip(offset+nodes,-700,600))+n*(offset+nodes)-math.lgamma(n+1)
        peak=float(np.max(l))
        z=float(np.dot(_WEIGHTS,np.exp(l-peak))/math.sqrt(math.pi))
        if not math.isfinite(z) or z<=0:raise Refusal('R81_TILT_ZERO_INTEGRAL')
        logn=peak+math.log(z)
    return {**common,'count':n,'exposure':e,'log_rate':float(c['log_rate']),
            'pair_log_rate_gain':float(c['pair_log_rate_gain']),
            'linear_indices':list(idx),'linear_gains':list(gains),
            'normalizer_log_integral':float(logn)}


def decorate(case,p):
    if p.get('schema')!=C.SCHEMA or p.get('profile_id')!=PROFILE_ID or p.get('programme_release')!=RELEASE:
        raise Refusal('R81_WRONG_NATIVE_POSTERIOR_SCHEMA')
    out=copy.deepcopy(p)
    out['journal_functional_schema']='FFBBP_R81_FULL_POISSON_TILTED_GAUSSIAN_ORIGIN_DENSITY_V1'
    out['joint_source_root_order']=list(ROOTS)
    out['joint_source_root_sha256']=identity(case['source_roots'])
    out['count_model_frozen_parameters']=copy.deepcopy(case['c'])
    out['synthetic_joint_model_source_sha256']=profile_identity()
    for component in out['components']:
        component['functional_tilt']=poisson_tilt_spec(case,component)
    return out


def compare_complete(a,b):
    global_names=('schema','profile_id','model_identity','observation_identity','common_coordinates',
                  'posterior_family','unconditional_gaussian_posterior_claim',
                  'unconditional_independent_ppp_claim','physically_calibrated','runtime_registered',
                  'programme_release','journal_functional_schema','joint_source_root_order',
                  'joint_source_root_sha256','count_model_frozen_parameters','synthetic_joint_model_source_sha256')
    for k in global_names:
        if a.get(k)!=b.get(k):raise Refusal('R81_FULL_POSTERIOR_METADATA_DISAGREEMENT:'+k)
    if a['unconditional_gaussian_posterior_claim'] is not False or a['unconditional_independent_ppp_claim'] is not False:
        raise Refusal('R81_GAUSSIAN_OR_UNDETECTED_PPP_PROMOTION')
    if len(a['components'])!=len(b['components']) or not 1<=len(a['components'])<=MAX_COMPONENTS:
        raise Refusal('R81_COMPLETE_ORIGIN_SUPPORT_NOT_EQUAL')
    err={'log_evidence':abs(a['log_evidence_density']-b['log_evidence_density']),
         'log_mass':0.,'probability':0.,'base_mean':0.,'base_covariance':0.,
         'tilted_mean':0.,'tilted_covariance':0.,'mixture_mean':0.,'mixture_covariance':0.,'tilt_integral':0.}
    for left,right in zip(a['components'],b['components']):
        for key in ('id','groups','bernoulli_path','coordinates','paired_report_origins'):
            if left[key]!=right[key]:raise Refusal('R81_COMPONENT_ORIGIN_OR_PATH_MISMATCH')
        sl=left['functional_tilt'];sr=right['functional_tilt']
        if sl.keys()!=sr.keys():raise Refusal('R81_FUNCTIONAL_TILT_SCHEMA')
        for key in sl:
            if key=='normalizer_log_integral':
                err['tilt_integral']=max(err['tilt_integral'],abs(sl[key]-sr[key]))
            elif sl[key]!=sr[key]:raise Refusal('R81_FUNCTIONAL_LIKELIHOOD_CHANGED:'+key)
        for key,tag in (('log_mass','log_mass'),('probability','probability')):
            if not math.isfinite(left[key]) or not math.isfinite(right[key]):raise Refusal('R81_NONFINITE_MASS')
            err[tag]=max(err[tag],abs(left[key]-right[key]))
        for key,name in (('gaussian_base_mean','base_mean'),('gaussian_base_covariance','base_covariance'),
                         ('posterior_mean','tilted_mean'),('posterior_covariance','tilted_covariance')):
            x=np.asarray(left[key],dtype=float);y=np.asarray(right[key],dtype=float)
            if x.shape!=y.shape or not np.isfinite(x).all() or not np.isfinite(y).all():
                raise Refusal('R81_NONFINITE_OR_SHAPE_MISMATCH:'+key)
            n=len(left['coordinates']);wanted=(n,n) if key.endswith('covariance') else (n,)
            if x.shape!=wanted:raise Refusal('R81_POSTERIOR_FULL_COVARIANCE_REQUIRED')
            if key.endswith('covariance') and (np.max(np.abs(x-x.T))>TOL or np.linalg.eigvalsh(x).min() < -1e-8):
                raise Refusal('R81_INVALID_GAUSSIAN_BASE_COVARIANCE')
            err[name]=max(err[name],float(np.max(np.abs(x-y))))
    for key,name in (('common_posterior_mean','mixture_mean'),('common_posterior_covariance','mixture_covariance')):
        x=np.asarray(a[key],dtype=float);y=np.asarray(b[key],dtype=float)
        if x.shape!=((6,6) if key.endswith('covariance') else (6,)) or x.shape!=y.shape:
            raise Refusal('R81_WRONG_COMMON_FIELD_COVARIANCE_SHAPE')
        err[name]=float(np.max(np.abs(x-y)))
    if (abs(math.fsum(x['probability'] for x in a['components'])-1)>TOL
            or abs(math.fsum(x['probability'] for x in b['components'])-1)>TOL
            or max(err.values())>TOL):
        raise Refusal('R81_FULL_NON_GAUSSIAN_POSTERIOR_PARITY_FAILED')
    return {'schema':SCHEMA,'profile_id':PROFILE_ID,'components':len(a['components']),
            'max_absolute_component_differences':err,'tolerance':TOL,
            'complete_full_functional_posterior_reviewed':True,
            'gaussian_projection_only':False,'external_scientific_qualification':False,
            'programme_release':RELEASE}


def serialize(p):
    if type(p) is not dict or p.get('journal_functional_schema')!='FFBBP_R81_FULL_POISSON_TILTED_GAUSSIAN_ORIGIN_DENSITY_V1':
        raise Refusal('R81_FUNCTIONAL_SNAPSHOT_REQUIRED')
    comp=p.get('components')
    if type(comp) is not list or not 1<=len(comp)<=MAX_COMPONENTS or len({x['id'] for x in comp})!=len(comp):
        raise Refusal('R81_FUNCTIONAL_ORIGIN_SUPPORT')
    raw=canonical(p)
    if len(raw)>MAX_RAW_BYTES:raise Refusal('R81_POSTERIOR_UNCOMPRESSED_BUDGET')
    archive=gzip.compress(raw,compresslevel=6,mtime=0)
    if len(archive)>MAX_COMPRESSED_BYTES:raise Refusal('R81_POSTERIOR_COMPRESSED_BUDGET')
    return archive,digest(raw),len(comp)


def decode(blob,sha,count):
    if type(blob) is not bytes or len(blob)>MAX_COMPRESSED_BYTES or not valid_sha(sha) or type(count) is not int or not 1<=count<=MAX_COMPONENTS:
        raise Corrupt('R81_POSTERIOR_ARCHIVE_BUDGET')
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as f:
            raw=f.read(MAX_RAW_BYTES+1)
            if len(raw)>MAX_RAW_BYTES or f.read(1):raise Corrupt('R81_POSTERIOR_DECOMPRESSION_BUDGET')
        if digest(raw)!=sha:raise Corrupt('R81_POSTERIOR_SHA_MISMATCH')
        obj=parse(raw.decode('utf8'))
        if len(obj['components'])!=count or serialize(obj)!=(blob,sha,count):
            raise Corrupt('R81_NONCANONICAL_FUNCTIONAL_SNAPSHOT')
        return obj
    except Corrupt:raise
    except (OSError,EOFError,UnicodeError,TypeError,KeyError,ValueError) as exc:
        raise Corrupt('R81_FUNCTIONAL_POSTERIOR_DECODE') from exc


def build_prepared(case,token,factors):
    math_lock()
    a=decorate(case,A.solve(case));b=decorate(case,B.solve(case))
    review=compare_complete(a,b)
    blob,sha,n=serialize(a)
    metadata={'source_generation':token['source_generation'],'source_head':token['source_head'],
              'case_sha256':token['case_sha256'],'posterior_sha256':sha,
              'factor_manifest_sha256':identity(factors),'review_sha256':identity(review)}
    return {'source_generation':token['source_generation'],'source_head':token['source_head'],
            'case_sha256':token['case_sha256'],'model_identity':C.model_identity(case),
            'observation_identity':C.observation_identity(case),'source_factors':copy.deepcopy(factors),
            'posterior_blob':blob,'posterior_sha':sha,'component_count':n,
            'review':review,'prepared_digest':identity(metadata),
            'programme_release':RELEASE}


class Transaction:
    def __init__(self,path):
        math_lock()
        self.path=Path(path)
        if not self.path.is_file() or self.path.is_symlink():raise Refusal('R81_DATABASE_NOT_REGULAR_FILE')
        self.db=_connect(self.path)
        try:state(self.db)
        except Exception:self.db.close();raise

    @classmethod
    def initialize(cls,path,case):
        math_lock();case=C.validate(case)
        p=Path(path)
        if p.exists() or p.is_symlink():raise Refusal('R81_JOURNAL_ALREADY_EXISTS')
        if not p.parent.is_dir():raise Refusal('R81_PARENT_DIRECTORY_MISSING')
        base=canonical(case);base_sha=digest(base);head=initial_head(base_sha)
        factors=factor_manifest(case,{slot:0 for slot in ROOTS})
        db=_connect(p)
        try:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE journal_identity (id INTEGER PRIMARY KEY CHECK(id=1),schema TEXT NOT NULL,profile_id TEXT NOT NULL,profile_sha TEXT NOT NULL,guard_sha TEXT NOT NULL)')
            db.execute('CREATE TABLE source_meta (id INTEGER PRIMARY KEY CHECK(id=1),schema TEXT NOT NULL,profile_id TEXT NOT NULL,profile_sha TEXT NOT NULL,source_gen INTEGER NOT NULL,source_head TEXT NOT NULL,active_case_sha TEXT NOT NULL,baseline_json TEXT NOT NULL,baseline_sha TEXT NOT NULL)')
            db.execute('CREATE TABLE source_events (generation INTEGER PRIMARY KEY,event_id TEXT UNIQUE NOT NULL,body_json TEXT NOT NULL,event_sha TEXT UNIQUE NOT NULL)')
            db.execute('CREATE TABLE source_factor_versions (source_gen INTEGER NOT NULL,slot TEXT NOT NULL,factor_json TEXT NOT NULL,PRIMARY KEY(source_gen,slot))')
            db.execute('CREATE TABLE joint_snapshots (source_gen INTEGER PRIMARY KEY,source_head TEXT NOT NULL,case_sha TEXT NOT NULL,model_identity TEXT NOT NULL,observation_identity TEXT NOT NULL,posterior_blob BLOB NOT NULL,posterior_sha TEXT NOT NULL,component_count INTEGER NOT NULL,review_sha TEXT NOT NULL,review_json TEXT NOT NULL,source_factors_json TEXT NOT NULL,prepared_sha TEXT NOT NULL,previous_receipt_sha TEXT,receipt_sha TEXT UNIQUE NOT NULL)')
            db.execute('INSERT INTO journal_identity VALUES (1,?,?,?,?)',(SCHEMA,PROFILE_ID,profile_identity(),guard_digest()))
            db.execute('INSERT INTO source_meta VALUES (1,?,?,?,?,?,?,?,?)',(SCHEMA,PROFILE_ID,profile_identity(),0,head,identity(case),base.decode(),base_sha))
            for f in factors:db.execute('INSERT INTO source_factor_versions VALUES (?,?,?)',(0,f['slot'],canonical(f).decode()))
            for ddl in TRIGGERS.values():db.execute(ddl)
            db.execute('COMMIT')
        except Exception:
            if db.in_transaction:db.execute('ROLLBACK')
            db.close()
            try:p.unlink()
            except OSError:pass
            raise
        db.close();return cls(p)

    def close(self):self.db.close()
    def token(self):return state(self.db)[2]
    def _must_token(self,expected,actual):
        if type(expected) is not dict or set(expected)!=set(actual) or expected!=actual:
            raise Stale('R81_STALE_OR_CROSS_PROFILE_TOKEN')

    def _last_receipt(self):
        row=self.db.execute('SELECT receipt_sha FROM joint_snapshots ORDER BY source_gen DESC LIMIT 1').fetchone()
        return row[0] if row else None

    def anchor(self):
        t=self.token()
        return {'schema':SCHEMA,'profile_id':PROFILE_ID,'profile_identity_sha256':profile_identity(),
                'source_generation':t['source_generation'],'source_head':t['source_head'],
                'case_sha256':t['case_sha256'],
                'current_receipt_sha256':self._last_receipt() if t['current_posterior_committed'] else None,
                'last_retained_receipt_sha256':self._last_receipt(),
                'external_administration':False,'source_class':SOURCE_CLASS,'programme_release':RELEASE}

    def status(self):
        t=self.token()
        return {'schema':SCHEMA,'profile_id':PROFILE_ID,'source':t,'posterior':self.inspect(),
                'source_factor_count':7,'programme_release':RELEASE,
                'source_class':SOURCE_CLASS}

    def prepare(self,expected):
        cases,factors,token=state(self.db)
        self._must_token(expected,token)
        if token['current_posterior_committed']:raise Refusal('R81_ALREADY_CURRENT_FULL_POSTERIOR')
        return build_prepared(cases[token['source_generation']],token,factors[token['source_generation']])

    def commit(self,prepared,expected,crash_before_commit=False):
        if type(prepared) is not dict:raise Refusal('R81_PREPARED_REQUIRED')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            cases,factors,token=state(self.db)
            self._must_token(expected,token)
            if token['current_posterior_committed']:raise Refusal('R81_POSTERIOR_ALREADY_COMMITTED')
            g=token['source_generation']
            new=build_prepared(cases[g],token,factors[g])
            if prepared!=new:raise Refusal('R81_PREPARED_POSTERIOR_NOT_SOURCE_BOUND')
            prev=self._last_receipt()
            record={'source_gen':g,'source_head':token['source_head'],'case_sha':token['case_sha256'],
                    'model_identity':new['model_identity'],'observation_identity':new['observation_identity'],
                    'posterior_sha':new['posterior_sha'],'component_count':new['component_count'],
                    'review_sha':identity(new['review']),'source_factors_sha':identity(new['source_factors']),
                    'prepared_sha':new['prepared_digest'],'previous_receipt_sha':prev,
                    'claim':'PRIVATE_SOFT_ONLY_SYNTHETIC_JOINT_HGCO_FUNCTIONAL_REFERENCE',
                    'programme_release':RELEASE}
            receipt=identity({'schema':SCHEMA,'record':record})
            self.db.execute('INSERT INTO joint_snapshots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                            (g,token['source_head'],token['case_sha256'],new['model_identity'],
                             new['observation_identity'],new['posterior_blob'],new['posterior_sha'],
                             new['component_count'],identity(new['review']),canonical(new['review']).decode(),
                             canonical(new['source_factors']).decode(),new['prepared_digest'],prev,receipt))
            if crash_before_commit:raise Refusal('R81_INJECTED_CRASH_BEFORE_COMMIT')
            self.db.execute('COMMIT')
            return {**record,'receipt_sha256':receipt}
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise

    def run(self,expected):return self.commit(self.prepare(expected),expected)

    def correct(self,expected,event_id,slot,action,payload=None):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            cases,factors,t=state(self.db)
            self._must_token(expected,t)
            if not t['current_posterior_committed']:raise Refusal('R81_MUST_COMMIT_COMPLETE_POSTERIOR_FIRST')
            if self.db.execute('SELECT 1 FROM source_events WHERE event_id=?',(event_id,)).fetchone():
                raise Refusal('R81_DUPLICATE_SOURCE_EVENT')
            g=t['source_generation']+1
            e=event_body(cases[g-1],g,t['source_head'],event_id,slot,action,payload)
            new=apply_event(cases[g-1],e);eid=identity(e)
            self.db.execute('INSERT INTO source_events VALUES (?,?,?,?)',(g,event_id,canonical(e).decode(),eid))
            self.db.execute('UPDATE source_meta SET source_gen=?,source_head=?,active_case_sha=? WHERE id=1',
                            (g,eid,identity(new)))
            revisions={f['slot']:f['source_revision'] for f in factors[g-1]}
            revisions[slot]+=1
            for f in factor_manifest(new,revisions):
                self.db.execute('INSERT INTO source_factor_versions VALUES (?,?,?)',(g,f['slot'],canonical(f).decode()))
            self.db.execute('COMMIT')
            return self.token()
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise

    def inspect(self,generation=None):
        cases,factors,t=state(self.db)
        g=t['source_generation'] if generation is None else generation
        if type(g) is not int or not 0<=g<=t['source_generation']:
            raise Refusal('R81_INVALID_RETAINED_GENERATION')
        row=self.db.execute('SELECT source_head,case_sha,model_identity,observation_identity,posterior_blob,posterior_sha,component_count,review_sha,review_json,source_factors_json,prepared_sha,previous_receipt_sha,receipt_sha FROM joint_snapshots WHERE source_gen=?',(g,)).fetchone()
        if row is None:
            return {'schema':SCHEMA,'generation':g,'status':'SOURCE_PENDING_RECOMPUTE',
                    'claim':'ABSTAIN','posterior':None,'source_factors':factors[g],
                    'programme_release':RELEASE}
        head,cs,mi,oi,blob,sha,n,rsha,review_json,fjson,prepared,prior,receipt=row
        expected_head=initial_head(self.db.execute('SELECT baseline_sha FROM source_meta WHERE id=1').fetchone()[0]) if g==0 else self.db.execute('SELECT event_sha FROM source_events WHERE generation=?',(g,)).fetchone()[0]
        if head!=expected_head or cs!=identity(cases[g]) or mi!=C.model_identity(cases[g]) or oi!=C.observation_identity(cases[g]) or parse(fjson)!=factors[g] or identity(parse(review_json))!=rsha:
            raise Corrupt('R81_SNAPSHOT_MODEL_OR_SOURCE_MISMATCH')
        p=decode(blob,sha,n)
        if p['model_identity']!=mi or p['observation_identity']!=oi or p['joint_source_root_sha256']!=identity(cases[g]['source_roots']):
            raise Corrupt('R81_SNAPSHOT_FUNCTIONAL_MODEL_MISMATCH')
        return {'schema':SCHEMA,'generation':g,
                'status':'COMMITTED_CURRENT_SYNTHETIC' if g==t['source_generation'] else 'SUPERSEDED_NOT_CURRENT',
                'claim':'SOFT_ONLY' if g==t['source_generation'] else 'HISTORICAL_ONLY',
                'posterior':p,'source_factors':factors[g], 'posterior_sha256':sha,
                'posterior_component_count':n,'receipt_sha256':receipt,'programme_release':RELEASE}

    def verify(self,expected_anchor=None):
        from ffbbp_research_reference import p1p2_r81_offline as O
        return O.verify_database(self.path,expected_anchor)
