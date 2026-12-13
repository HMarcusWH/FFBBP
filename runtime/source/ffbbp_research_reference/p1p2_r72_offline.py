"""R7.2 separately authored read-only offline source/journal mathematical auditor.

Does NOT import the R7.2 transaction, facade, or Gaussian reference A. Replays
source events, audits all four source-factor slots in every generation,
independently computes R7.1 B full Gaussian-mixture posterior for each retained
generation, and compares every component (not merely an evidence digest).
Same-owner software independence does not establish external source custody.
"""
from __future__ import annotations

import copy
import gzip
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
import sqlite3

import numpy as np
from ffbbp import p1p2_r71_contract as C
from ffbbp_research_reference import p1p2_r71_oracle_b as B

SCHEMA='FFBBP_P1P2_R72_THIRD_H_GAUSSIAN_JOURNAL_V1'
PROFILE_ID='P1P2_R71_POINT_TRAJECTORY_PPP_BERNOULLI_MARKOV_FIELD_SHARED_GAUSSIAN_SYNTHETIC'
RELEASE='DENY_FULL_RELEASE'
SOURCE_CLASS='SYNTHETIC_ONLY'
TOL=2e-11
MAX_COMP=15000
MATH_HASHES={
 'ffbbp/p1p2_r71_contract.py':'3d6afc33bbc83afeda698b747b7f50b1aa2388338e9a0b820dc48e7bca899e12',
 'ffbbp/p1p2_r71_ref_a.py':'75c9c30b907914e7b730b3cd02fe55f113538169e834573b9ae2a18a1c756098',
 'ffbbp_research_reference/p1p2_r71_oracle_b.py':'56d5840eb097a7bb2f6f913584cc469934c2e02b40303f6e4ade6f1f312d7149'
}
EXPECTED_GUARD_SHA='3efe08effaa0d121246afaf2a81be04ad33c5a431dbdcc2764fa6f94e544c790'
VALID_EVENT_ID=re.compile(r'[A-Za-z0-9_.:-]{1,100}\Z')

class Refusal(ValueError):pass


def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=False).encode('utf8')
def sha(b):return sha256(b).hexdigest()
def digest(x):return sha(canon(x))


def canonical_load(s):
    if type(s) is not str:
        raise Refusal('OFFLINE_INVALID_JSON_TYPE')
    try:
        v=json.loads(s)
        if canon(v)!=s.encode():raise Refusal('OFFLINE_NONCANONICAL_JSON')
        return v
    except (ValueError,TypeError,OverflowError) as exc:
        if isinstance(exc,Refusal):raise
        raise Refusal('OFFLINE_INVALID_JSON') from exc


def profile_sha():
    return digest({'schema':SCHEMA,'profile_id':PROFILE_ID,'model_id':C.MODEL_ID,
                   'r71_schema':C.SCHEMA,'math_source_sha256':MATH_HASHES,
                   'scope':'TWO_EPOCH_TWO_SENSOR_SYNTHETIC_GAUSSIAN_H_POINT_ONLY',
                   'release':RELEASE})


def _base_head(base_sha):
    return digest({'schema':SCHEMA,'baseline_sha256':base_sha,
                   'profile_identity':profile_sha()})


def _factor_rows(case,revisions):
    rows=[]
    for op in C.OPPORTUNITIES:
        config=case['opportunities'][op]
        status=config['status']
        marks=case['observations'][op]
        payload={'slot':op,'sensor':config,'marks':marks,'source_class':SOURCE_CLASS}
        psha=digest(payload)
        revision=revisions[op]
        fid=digest({'profile':PROFILE_ID,'slot':op,'revision':revision,
                    'payload_sha256':psha,'role':'H_POINT_SET_JANOSSY' if status=='ACTIVE' else 'UNAVAILABLE'})
        rows.append({'slot':op,'physical_epoch':C.EPOCH[op],
                     'source_id':'SYNTHETIC/H/'+op,'revision':revision,
                     'source_payload_sha256':psha,'factor_id':fid,
                     'status':status,
                     'factor_role':'H_POINT_SET_JANOSSY' if status=='ACTIVE' else 'UNAVAILABLE_NO_EVIDENCE',
                     'mark_count':len(marks) if marks is not None else None,
                     'shared_nuisance_dependency':'SINGLE_GLOBAL_Z',
                     'source_class':SOURCE_CLASS})
    if len({r['factor_id'] for r in rows})!=4:raise Refusal('OFFLINE_FACTOR_ALIAS')
    return rows


def _replay_source(case,e):
    if type(e) is not dict or set(e)!={'generation','event_id','slot','action','payload',
        'prior_case_sha256','after_case_sha256','previous_head','source_role'}:
        raise Refusal('OFFLINE_EVENT_SCHEMA')
    slot=e['slot']
    if slot not in C.OPPORTUNITIES or e['source_role']!='SYNTHETIC_RAW_H_OBSERVATION_ONLY':
        raise Refusal('OFFLINE_SOURCE_ROLE_OR_SLOT')
    if e['prior_case_sha256']!=digest(case):raise Refusal('OFFLINE_EVENT_PRIOR_DIGEST')
    payload=e['payload']
    if type(payload) is not dict or set(payload)!={'status','marks'}:
        raise Refusal('OFFLINE_PAYLOAD_FIELDS')
    old=case['opportunities'][slot]['status']
    s=payload['status'];a=e['action']
    if ((a=='CORRECT' and (old!='ACTIVE' or s!='ACTIVE')) or
        (a=='WITHDRAW' and (old!='ACTIVE' or s!='UNAVAILABLE' or payload['marks'] is not None)) or
        (a=='RETURN' and (old!='UNAVAILABLE' or s!='ACTIVE')) or
        a not in ('CORRECT','WITHDRAW','RETURN')):
        raise Refusal('OFFLINE_ILLEGAL_SOURCE_CHANGE')
    if old==s and case['observations'][slot]==payload['marks']:
        raise Refusal('OFFLINE_NO_OP')
    new=copy.deepcopy(case)
    new['opportunities'][slot]['status']=s
    new['observations'][slot]=copy.deepcopy(payload['marks'])
    C.validate(new)
    if digest(new)!=e['after_case_sha256']:raise Refusal('OFFLINE_EVENT_AFTER_DIGEST')
    return new


def _decode_complete_gzip(z, expected_sha, n):
    if type(z) is not bytes or len(z)>16_000_000 or type(n) is not int or not 1<=n<=MAX_COMP:
        raise Refusal('OFFLINE_POSTERIOR_ARCHIVE_SIZE')
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(z)) as f:
            raw=f.read(120_000_001)
            if len(raw)>120_000_000 or f.read(1):raise Refusal('OFFLINE_POSTERIOR_BOMB')
        if sha(raw)!=expected_sha:raise Refusal('OFFLINE_POSTERIOR_HASH')
        obj=canonical_load(raw.decode('utf8'))
        if type(obj) is not dict or type(obj.get('components')) is not list or len(obj['components'])!=n:
            raise Refusal('OFFLINE_POSTERIOR_COMPONENT_COUNT')
        if gzip.compress(raw,compresslevel=6,mtime=0)!=z:
            raise Refusal('OFFLINE_NONCANONICAL_GZIP')
        return obj
    except Refusal:raise
    except (UnicodeError,ValueError,EOFError,OSError,TypeError) as exc:
        raise Refusal('OFFLINE_POSTERIOR_DECODING') from exc


def _compare_full(stored,ref):
    if (stored['schema']!=C.SCHEMA or stored['profile_id']!=PROFILE_ID or
        stored['algorithm']!='A_PHYSICAL_HISTORY_BERNOULLI_FIRST_SEQUENTIAL_JOSEPH' or
        stored['programme_release']!=RELEASE or stored.get('scientific_qualification') is not False or
        stored['physical_epochs']!=[0,1] or stored['number_of_physical_transitions']!=1 or
        stored['model_identity']!=ref['model_identity'] or
        stored['observation_identity']!=ref['observation_identity'] or
        stored['undetected_ppp_path_rates']!=ref['undetected_ppp_path_rates']):
        raise Refusal('OFFLINE_POSTERIOR_PROFILE_OR_SCOPE')
    aa=stored['components'];bb=ref['components']
    if len(aa)!=len(bb):raise Refusal('OFFLINE_COMPONENT_CARDINALITY')
    totals={'log_mass':0.,'probability':0.,'mean':0.,'full_covariance':0.}
    for a,b in zip(aa,bb):
        for k in ('id','field_path','groups','bernoulli_path','coordinates','detected_ppp_objects',
                  'bernoulli_exists','bernoulli_alive_epoch1'):
            if a[k]!=b[k]:raise Refusal('OFFLINE_COMPONENT_SEMANTIC_MISMATCH:'+k)
        for k in ('log_mass','probability'):
            if not math.isfinite(a[k]):raise Refusal('OFFLINE_COMPONENT_NONFINITE')
            totals[k]=max(totals[k],abs(a[k]-b[k]))
        x=np.array(a['mean'],dtype=float);y=np.array(b['mean'],dtype=float)
        xx=np.array(a['covariance'],dtype=float);yy=np.array(b['covariance'],dtype=float)
        if x.shape!=y.shape or xx.shape!=yy.shape or xx.shape!=(x.size,x.size) or not np.isfinite(xx).all():
            raise Refusal('OFFLINE_FULL_COVARIANCE_SHAPE')
        totals['mean']=max(totals['mean'],float(np.max(np.abs(x-y))))
        totals['full_covariance']=max(totals['full_covariance'],float(np.max(np.abs(xx-yy))))
    err=abs(stored['log_evidence_density']-ref['log_evidence_density'])
    if err>TOL or max(totals.values())>TOL or abs(math.fsum(a['probability'] for a in aa)-1)>TOL:
        raise Refusal('OFFLINE_FULL_POSTERIOR_MATH_MISMATCH')
    review={'algorithm_A':stored['algorithm'],'algorithm_B':ref['algorithm'],
        'component_count':len(aa),'maximum_component_errors':totals,
        'absolute_log_evidence_difference':err,'tolerance':TOL,
        'status':'PASS_SCOPED_SAME_MODEL_INDEPENDENT_ALGORITHMS',
        'scientific_qualification':False,'programme_release':RELEASE}
    return review,totals


def verify_database(path,expected_anchor=None):
    root=Path(__file__).resolve().parent.parent
    for rel,h in MATH_HASHES.items():
        if sha((root/rel).read_bytes())!=h:
            raise Refusal('OFFLINE_REFERENCE_MATH_SOURCE_CHANGED:'+rel)
    p=Path(path)
    if not p.is_file() or p.is_symlink():raise Refusal('OFFLINE_DATABASE_NOT_REGULAR')
    con=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
    con.execute('PRAGMA query_only=ON')
    try:
        guards=dict(con.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' AND name LIKE 'r72_guard_%'").fetchall())
        if len(guards)!=8 or digest({'schema':SCHEMA,'triggers':guards})!=EXPECTED_GUARD_SHA:
            raise Refusal('OFFLINE_TRIGGER_SET_INVALID')
        meta=con.execute('SELECT schema,profile_id,profile_sha,source_gen,source_head,active_case_sha,baseline_json,baseline_sha FROM source_meta WHERE id=1').fetchone()
        if meta is None or meta[0:3]!=(SCHEMA,PROFILE_ID,profile_sha()):
            raise Refusal('OFFLINE_PROFILE_SCHEMA')
        _,_,_,gen,head,case_sha,base,base_sha=meta
        if type(gen) is not int or gen<0 or sha(base.encode())!=base_sha:
            raise Refusal('OFFLINE_SOURCE_BASE')
        expected_identity=(SCHEMA,PROFILE_ID,profile_sha(),EXPECTED_GUARD_SHA)
        if con.execute('SELECT schema,profile_id,profile_sha,guard_sha FROM journal_identity WHERE id=1').fetchone()!=expected_identity:
            raise Refusal('OFFLINE_JOURNAL_IDENTITY')
        c=canonical_load(base);C.validate(c)
        prev=_base_head(base_sha)
        revisions={slot:0 for slot in C.OPPORTUNITIES}
        cases={0:copy.deepcopy(c)};factor_sets={0:_factor_rows(c,revisions)}
        eids=set();last=0
        for row in con.execute('SELECT generation,event_id,body_json,event_sha FROM source_events ORDER BY generation'):
            g,eid,body,event_sha=row
            if g!=last+1 or eid in eids or not VALID_EVENT_ID.fullmatch(eid):
                raise Refusal('OFFLINE_EVENT_SEQUENCE')
            e=canonical_load(body)
            if (e['generation']!=g or e['event_id']!=eid or e['previous_head']!=prev or
                    event_sha!=digest(e)):
                raise Refusal('OFFLINE_EVENT_CHAIN')
            c=_replay_source(c,e)
            last=g;prev=event_sha;eids.add(eid)
            revisions[e['slot']]+=1
            cases[g]=copy.deepcopy(c);factor_sets[g]=_factor_rows(c,revisions)
        if gen!=last or case_sha!=digest(c) or head!=prev:
            raise Refusal('OFFLINE_ACTIVE_SOURCE_MISMATCH')
        expected_factors=[(g,f['slot'],canon(f).decode()) for g,rows in factor_sets.items() for f in rows]
        factor_rows=con.execute('SELECT source_gen,slot,factor_json FROM source_factor_versions ORDER BY source_gen,slot').fetchall()
        if expected_factors!=factor_rows:
            raise Refusal('OFFLINE_FACTOR_LINEAGE_OR_DOUBLE_COUNT')
        rows=con.execute('SELECT source_gen,source_head,case_sha,model_identity,observation_identity,posterior_blob,posterior_sha,component_count,review_sha,source_factors_json,prepared_sha,previous_receipt_sha,receipt_sha FROM joint_snapshots ORDER BY source_gen').fetchall()
        if [r[0] for r in rows] not in (list(range(gen)),list(range(gen+1))):
            raise Refusal('OFFLINE_SNAPSHOT_GAP')
        earlier=None;maxerr=0.;maxn=0
        checks=[]
        for row in rows:
            g,sh,ch,mi,oi,blob,blob_sha,n,review_sha,fjson,prepared_sha,prev_receipt,receipt=row
            case=cases[g]
            expected_head=_base_head(base_sha) if g==0 else con.execute('SELECT event_sha FROM source_events WHERE generation=?',(g,)).fetchone()[0]
            if (sh!=expected_head or ch!=digest(case) or mi!=C.model_identity(case) or oi!=C.observation_identity(case)):
                raise Refusal('OFFLINE_SNAPSHOT_SOURCE_CASE')
            fac=canonical_load(fjson)
            if fac!=factor_sets[g] or prev_receipt!=earlier:
                raise Refusal('OFFLINE_SNAPSHOT_FACTORS_OR_PARENT')
            stored=_decode_complete_gzip(blob,blob_sha,n)
            ref=B.solve(case)
            review,errs=_compare_full(stored,ref)
            if review_sha!=digest(review):raise Refusal('OFFLINE_INDEPENDENT_REVIEW_CHANGED')
            prep=digest({'source_generation':g,'source_head':sh,'case_sha256':ch,
                         'posterior_sha256':blob_sha,'factor_manifest_sha256':digest(fac),
                         'review_sha256':review_sha})
            if prepared_sha!=prep:
                raise Refusal('OFFLINE_PREPARED_BINDING_CHANGED')
            record={'source_gen':g,'source_head':sh,'case_sha':ch,'model_identity':mi,
                    'observation_identity':oi,'posterior_sha':blob_sha,
                    'component_count':n,'review_sha':review_sha,
                    'source_factors_sha':digest(fac),'prepared_sha':prepared_sha,
                    'previous_receipt_sha':prev_receipt,
                    'claim':'PRIVATE_SOFT_ONLY_SYNTHETIC_REFERENCE','programme_release':RELEASE}
            if receipt!=digest({'schema':SCHEMA,'record':record}):
                raise Refusal('OFFLINE_RECEIPT_CONTENT_DEFECT')
            earlier=receipt
            maxerr=max(maxerr, max(errs.values()));maxn=max(maxn,n)
            checks.append({'generation':g,'source_head':sh,'component_count':n,
                           'posterior_sha256':blob_sha,'receipt_sha256':receipt,
                           'full_mixture_checked':True,'complete_covariance_checked':True})
        last_receipt=rows[-1][12] if rows else None
        anchor={'schema':SCHEMA,'profile_id':PROFILE_ID,'profile_identity_sha256':profile_sha(),
                'source_generation':gen,'source_head':head,'case_sha256':case_sha,
                'current_receipt_sha256':last_receipt if (rows and rows[-1][0]==gen) else None,
                'last_retained_receipt_sha256':last_receipt,'external_administration':False,
                'source_class':SOURCE_CLASS,'programme_release':RELEASE}
        if expected_anchor is not None and (type(expected_anchor) is not dict or expected_anchor!=anchor):
            raise Refusal('OFFLINE_EXPECTED_ANCHOR_MISMATCH')
        return {'status':'PASS_SCOPED_R72_OFFLINE_FULL_MIXTURE_AND_REPLAY',
                'profile_id':PROFILE_ID,'schema':SCHEMA,
                'source_generations':gen+1,'fully_recomputed_snapshots':len(rows),
                'source_factor_rows':len(expected_factors),
                'maximum_complete_posterior_components':maxn,
                'max_component_difference':maxerr,
                'snapshots':checks,'anchor':anchor,
                'external_administration':False,'independent_scientific_qualification':False,
                'programme_release':RELEASE}
    except sqlite3.DatabaseError as exc:
        raise Refusal('OFFLINE_SQLITE_MALFORMED') from exc
    finally:con.close()
