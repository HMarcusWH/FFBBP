"""Independently authored, read-only, complete R8.1 functional-posterior reviewer.

Never imports R8.1 transaction/facade/A producer. Reconstructs source events,
seven factor roots, whole Poisson-tilted-Gaussian functions and full B mixtures.
Scientific calibration/external custody are not inferred by these same-owner tests.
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
from numpy.polynomial.hermite import hermgauss
from ffbbp import p1p2_r80_contract as C
from ffbbp_research_reference import p1p2_r80_oracle_b as B

SCHEMA='FFBBP_P1P2_R81_FIFTH_JOINT_HGCO_FUNCTIONAL_POSTERIOR_JOURNAL_V1'
PROFILE=C.PROFILE_ID
RELEASE='DENY_FULL_RELEASE'
ROOTS=C.ROOT_KEYS
TOL=2e-11
GUARD_SHA='b83d5e060062ee14b1947ba8652fe3c059780cc70aebf7135c57d0478d428749'
MATH_SHA={
    'ffbbp/p1p2_r74_contract.py':'41f67f628e619264d0739751941207bbdf91f9d491f003e4fb21bcb29ff961ac',
    'ffbbp/p1p2_r74_ref_a.py':'de6a494bf1b02140122d9c7c43945567ce0dbe6bbf26d76a4e24fac3f01b268a',
    'ffbbp_research_reference/p1p2_r74_oracle_b.py':'21dfa50a90fff5dd1f39951f3df807d2b03363e484773cfb1e08053044ee285f',
    'ffbbp/p1p2_r80_contract.py':'8448764f6ed50c6f089042c85001a88765043aae3a8ead2b54ede0e58c51fe26',
    'ffbbp/p1p2_r80_ref_a.py':'a60df39b05f20c44da0077d122023a219522690f71c203bd34b373843ffb097d',
    'ffbbp_research_reference/p1p2_r80_oracle_b.py':'8af8d077ee0d0c149366c3a525370b3abd95adbf109b3d973990e77404e187a6',
}
EVENT_ID=re.compile(r'[A-Za-z0-9_.:-]{1,100}\Z')
_NODES,_WEIGHTS=hermgauss(104)

class Refusal(ValueError):pass

def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf8')
def digest(x):return sha256(x).hexdigest()
def h(x):return digest(canon(x))
def parse(s):
    if type(s) is not str:raise Refusal('R81_OFFLINE_BAD_JSON_TYPE')
    try:
        v=json.loads(s)
        if canon(v)!=s.encode('utf8'):raise Refusal('R81_OFFLINE_NOT_CANONICAL')
        return v
    except (UnicodeError,ValueError,OverflowError,TypeError) as exc:
        if isinstance(exc,Refusal):raise
        raise Refusal('R81_OFFLINE_BAD_JSON') from exc

def identity():
    return h({'schema':SCHEMA,'profile_id':PROFILE,'model_id':C.MODEL_ID,
              'math_sha':MATH_SHA,'source_roots':list(ROOTS),
              'posterior':'COMPLETE_ORIGIN_GAUSSIAN_BASE_TIMES_POISSON_EXP_LINEAR_FUNCTIONAL',
              'source_class':'SYNTHETIC_ONLY','programme_release':RELEASE})

def original_head(base_sha):return h({'schema':SCHEMA,'profile_identity':identity(),'baseline_sha256':base_sha})


def factor_rows(case,revisions):
    result=[]
    for slot in ROOTS:
        source_root=case['source_roots'][slot]
        if slot in C.H.OPPORTUNITIES:
            data={'source_root':source_root,
                  'status':case['h_case']['opportunities'][slot]['status'],
                  'sensor_config':case['h_case']['opportunities'][slot],
                  'marks':case['h_case']['observations'][slot]}
            status=data['status'];role='H_POINT_SET_JANOSSY'
        else:
            fam=slot[-1].lower()
            data={'source_root':source_root,'family':fam,'report':case[fam]}
            status=data['report']['status']
            role={'g':'G_ORIGIN_RELATIONAL_GAUSSIAN','c':'C_UNTRUNCATED_EXPOSURE_POISSON',
                  'o':'O_INVERSE_OPERATOR_GAUSSIAN'}[fam]
        if status=='UNAVAILABLE':role='UNAVAILABLE_NO_EVIDENCE'
        if status=='SCHEDULED_MISSING':role='SCHEDULED_MISSING_REPORT_LIKELIHOOD'
        payload_sha=h(data)
        fid=h({'schema':SCHEMA,'source_root':source_root,'source_revision':revisions[slot],
               'payload_sha256':payload_sha,'conditional_factor_role':role,
               'single_joint_law':C.MODEL_ID})
        result.append({'slot':slot,'source_root':source_root,'source_revision':revisions[slot],
                       'payload_sha256':payload_sha,'factor_id':fid,'status':status,
                       'factor_role':role,'physical_epoch':int(slot[1]),
                       'shared_latent_dependencies':'JOINT_F0_F1_Z_B0_B1_Q_AND_H_ORIGINS',
                       'source_class':'SYNTHETIC_ONLY'})
    if len(set(x['source_root'] for x in result))!=7 or len(set(x['factor_id'] for x in result))!=7:
        raise Refusal('R81_OFFLINE_SEVEN_ROOTS_REQUIRED')
    return result


def replay_source(case,e):
    keys={'generation','event_id','slot','action','source_root','payload',
          'prior_case_sha256','after_case_sha256','previous_head','source_role'}
    if type(e) is not dict or set(e)!=keys:raise Refusal('R81_OFFLINE_EVENT_SCHEMA')
    slot=e['slot'];action=e['action']
    if slot not in ROOTS or e['source_root']!=case['source_roots'][slot] or e['source_role']!='SYNTHETIC_RAW_FAMILY_OBSERVATION_ONLY':
        raise Refusal('R81_OFFLINE_WRONG_SOURCE_ROLE')
    if e['prior_case_sha256']!=h(case):raise Refusal('R81_OFFLINE_WRONG_PRIOR_SHA')
    key='count' if slot=='E1_C' else 'marks'
    payload=e['payload']
    if type(payload) is not dict or set(payload)!={'status',key}:
        raise Refusal('R81_OFFLINE_CHANGED_PARAMETER_NOT_SOURCE')
    old=case['h_case']['opportunities'][slot]['status'] if slot in C.H.OPPORTUNITIES else case[slot[-1].lower()]['status']
    old_val=case['h_case']['observations'][slot] if slot in C.H.OPPORTUNITIES else case[slot[-1].lower()][key]
    status=payload['status'];value=payload[key]
    if action=='CORRECT' and not (old=='ACTIVE' and status=='ACTIVE'):raise Refusal('R81_OFFLINE_BAD_CORRECTION')
    elif action=='WITHDRAW' and not (old in ('ACTIVE','SCHEDULED_MISSING') and status=='UNAVAILABLE' and value is None):raise Refusal('R81_OFFLINE_BAD_WITHDRAWAL')
    elif action=='RETURN' and not (old=='UNAVAILABLE' and status in ('ACTIVE','SCHEDULED_MISSING')):raise Refusal('R81_OFFLINE_BAD_RETURN')
    elif action=='MARK_MISSING' and not (slot not in C.H.OPPORTUNITIES and old=='ACTIVE' and status=='SCHEDULED_MISSING' and value is None):raise Refusal('R81_OFFLINE_BAD_MISSING')
    elif action=='REPORT' and not (old=='SCHEDULED_MISSING' and status=='ACTIVE'):raise Refusal('R81_OFFLINE_BAD_REPORT')
    elif action not in ('CORRECT','WITHDRAW','RETURN','MARK_MISSING','REPORT'):raise Refusal('R81_OFFLINE_UNKNOWN_ACTION')
    if old==status and old_val==value:raise Refusal('R81_OFFLINE_NOOP')
    new=copy.deepcopy(case)
    if slot in C.H.OPPORTUNITIES:
        new['h_case']['opportunities'][slot]['status']=status
        new['h_case']['observations'][slot]=copy.deepcopy(value)
    else:
        new[slot[-1].lower()]['status']=status
        new[slot[-1].lower()][key]=copy.deepcopy(value)
    new['source_revision']+=1
    C.validate(new)
    if h(new)!=e['after_case_sha256'] or new['source_roots']!=case['source_roots']:
        raise Refusal('R81_OFFLINE_EVENT_AFTER_SHA')
    return new


def decode(blob,sha,n):
    if type(blob) is not bytes or len(blob)>24_000_000 or type(n) is not int or not 1<=n<=15000:
        raise Refusal('R81_OFFLINE_INVALID_POSTERIOR_ARCHIVE')
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as f:
            raw=f.read(180_000_001)
            if len(raw)>180_000_000 or f.read(1):raise Refusal('R81_OFFLINE_DECOMPRESSION_BUDGET')
        if digest(raw)!=sha:raise Refusal('R81_OFFLINE_POSTERIOR_SHA')
        out=parse(raw.decode())
        if len(out['components'])!=n or gzip.compress(raw,compresslevel=6,mtime=0)!=blob:
            raise Refusal('R81_OFFLINE_NONCANONICAL_FUNCTIONAL_ARCHIVE')
        return out
    except Refusal:raise
    except (EOFError,OSError,UnicodeError,ValueError,TypeError) as exc:
        raise Refusal('R81_OFFLINE_DECODING') from exc


def tilt_from_case(case,r):
    """Independently derive full Poisson functional density and 104-node norm."""
    c=case['c'];paired=r['paired_report_origins']
    spec={'kind':'EXP_LINEAR_POISSON_TILT_OVER_FULL_GAUSSIAN_BASE' if c['status']=='ACTIVE' else 'IDENTITY_TILT',
          'status':c['status'],'coordinate_basis':r['coordinates'],
          'pair_indicator':paired,'normalization_scope':'BINARY64_HERMITE_NOT_CERTIFIED_INTERVAL'}
    if c['status']!='ACTIVE':return spec
    idx=(1,2,len(r['coordinates'])-1)
    w=(float(c['field_gain']),float(c['nuisance_gain']),float(c['operator_gain']))
    mean=np.asarray(r['gaussian_base_mean'],dtype=float)
    P=np.asarray(r['gaussian_base_covariance'],dtype=float)
    gain=np.zeros(len(mean))
    for i,v in zip(idx,w):gain[i]+=v
    m=float(gain@mean);variance=max(0.,float(gain@P@gain))
    exposure=float(c['exposure']);count=int(c['count'])
    if exposure==0:logz=0.
    else:
        shift=math.log(exposure)+float(c['log_rate'])+float(c['pair_log_rate_gain'])*int(paired)
        s=m+np.sqrt(2*variance)*_NODES
        ll=count*(shift+s)-np.exp(np.clip(shift+s,-700,600))-math.lgamma(count+1)
        peak=float(np.max(ll))
        logz=peak+math.log(float(np.dot(_WEIGHTS,np.exp(ll-peak))/math.sqrt(math.pi)))
    return {**spec,'count':count,'exposure':exposure,'log_rate':float(c['log_rate']),
            'pair_log_rate_gain':float(c['pair_log_rate_gain']),
            'linear_indices':list(idx),'linear_gains':list(w),
            'normalizer_log_integral':float(logz)}


def review_functional(stored,reference,case):
    global_keys=['schema','profile_id','model_identity','observation_identity','common_coordinates',
        'posterior_family','unconditional_gaussian_posterior_claim',
        'unconditional_independent_ppp_claim','physically_calibrated',
        'runtime_registered','programme_release']
    for key in global_keys:
        if stored.get(key)!=reference.get(key):raise Refusal('R81_OFFLINE_GLOBAL_MATHEMATICAL_DISAGREEMENT:'+key)
    if (stored['algorithm']!='A_BERNOULLI_FIRST_JOSEPH_G_O_SCALAR_POISSON_TILT_56' or
        stored['programme_release']!=RELEASE or stored['unconditional_gaussian_posterior_claim'] is not False or
        stored.get('journal_functional_schema')!='FFBBP_R81_FULL_POISSON_TILTED_GAUSSIAN_ORIGIN_DENSITY_V1' or
        stored.get('joint_source_root_order')!=list(ROOTS) or
        stored.get('joint_source_root_sha256')!=h(case['source_roots']) or
        stored.get('count_model_frozen_parameters')!=case['c'] or
        stored.get('synthetic_joint_model_source_sha256')!=identity()):
        raise Refusal('R81_OFFLINE_NOT_COMPLETE_FUNCTIONAL_POSTERIOR')
    ac=stored['components'];bc=reference['components']
    if len(ac)!=len(bc) or not 1<=len(ac)<=15000:raise Refusal('R81_OFFLINE_SUPPORT_SIZE')
    errs={'log_evidence':abs(stored['log_evidence_density']-reference['log_evidence_density']),
          'log_mass':0.,'probability':0.,'base_mean':0.,'base_covariance':0.,
          'tilted_mean':0.,'tilted_covariance':0.,'mixture_mean':0.,'mixture_covariance':0.,'tilt_integral':0.}
    for x,y in zip(ac,bc):
        for key in ('id','groups','bernoulli_path','coordinates','paired_report_origins'):
            if x[key]!=y[key]:raise Refusal('R81_OFFLINE_ORIGIN_GROUP_CHANGED')
        exact=tilt_from_case(case,y)
        s=x['functional_tilt']
        if s.keys()!=exact.keys():raise Refusal('R81_OFFLINE_FUNCTIONAL_TILT_FIELDS')
        for key in exact:
            if key=='normalizer_log_integral':
                errs['tilt_integral']=max(errs['tilt_integral'],abs(s[key]-exact[key]))
            elif s[key]!=exact[key]:raise Refusal('R81_OFFLINE_POISSON_DENSITY_CHANGED:'+key)
        for key in ('log_mass','probability'):
            if not math.isfinite(x[key]) or not math.isfinite(y[key]):raise Refusal('R81_OFFLINE_NONFINITE_WEIGHT')
            errs[key]=max(errs[key],abs(x[key]-y[key]))
        for name,k in [('base_mean','gaussian_base_mean'),('base_covariance','gaussian_base_covariance'),
                       ('tilted_mean','posterior_mean'),('tilted_covariance','posterior_covariance')]:
            a=np.asarray(x[k],dtype=float);b=np.asarray(y[k],dtype=float)
            n=len(x['coordinates']);target=(n,n) if k.endswith('covariance') else (n,)
            if a.shape!=target or b.shape!=target or not np.isfinite(a).all() or not np.isfinite(b).all():
                raise Refusal('R81_OFFLINE_MISSING_FULL_MATRIX')
            if k.endswith('covariance') and (np.max(np.abs(a-a.T))>TOL or np.linalg.eigvalsh(a).min() < -1e-8):
                raise Refusal('R81_OFFLINE_INVALID_COVARIANCE')
            errs[name]=max(errs[name],float(np.max(np.abs(a-b))))
    for key,tag in [('common_posterior_mean','mixture_mean'),('common_posterior_covariance','mixture_covariance')]:
        x=np.asarray(stored[key],dtype=float);y=np.asarray(reference[key],dtype=float)
        if x.shape!=((6,6) if key.endswith('covariance') else (6,)) or x.shape!=y.shape:
            raise Refusal('R81_OFFLINE_COMMON_MOMENTS_SHAPE')
        errs[tag]=float(np.max(np.abs(x-y)))
    if (abs(math.fsum(x['probability'] for x in ac)-1)>TOL or max(errs.values())>TOL):
        raise Refusal('R81_OFFLINE_FULL_NON_GAUSSIAN_MATH_MISMATCH')
    result={'schema':SCHEMA,'profile_id':PROFILE,'components':len(ac),
            'max_absolute_component_differences':errs,'tolerance':TOL,
            'complete_full_functional_posterior_reviewed':True,
            'gaussian_projection_only':False,'external_scientific_qualification':False,
            'programme_release':RELEASE}
    return result,errs


def verify_database(path,expected_anchor=None):
    root=Path(__file__).resolve().parent.parent
    for rel,pin in MATH_SHA.items():
        f=root/rel
        if not f.is_file() or digest(f.read_bytes())!=pin:
            raise Refusal('R81_OFFLINE_UNPINNED_MATH_SOURCE:'+rel)
    p=Path(path)
    if not p.is_file() or p.is_symlink():raise Refusal('R81_OFFLINE_DB_NOT_REGULAR')
    con=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
    con.execute('PRAGMA query_only=ON')
    try:
        guards=dict(con.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' AND name LIKE 'r81_%'").fetchall())
        if len(guards)!=8 or h({'schema':SCHEMA,'triggers':guards})!=GUARD_SHA:
            raise Refusal('R81_OFFLINE_SQL_GUARD_TAMPERED')
        meta=con.execute('SELECT schema,profile_id,profile_sha,source_gen,source_head,active_case_sha,baseline_json,baseline_sha FROM source_meta WHERE id=1').fetchone()
        if meta is None or meta[:3]!=(SCHEMA,PROFILE,identity()):raise Refusal('R81_OFFLINE_PROFILE_IDENTITY')
        _,_,_,generation,head,case_sha,baseline,baseline_sha=meta
        if type(generation) is not int or generation<0 or digest(baseline.encode())!=baseline_sha:
            raise Refusal('R81_OFFLINE_BASELINE_HASH')
        if con.execute('SELECT schema,profile_id,profile_sha,guard_sha FROM journal_identity WHERE id=1').fetchone()!=(SCHEMA,PROFILE,identity(),GUARD_SHA):
            raise Refusal('R81_OFFLINE_JOURNAL_IDENTITY')
        case=parse(baseline);C.validate(case)
        cases={0:copy.deepcopy(case)};revisions={slot:0 for slot in ROOTS}
        factors={0:factor_rows(case,revisions)};prior_head=original_head(baseline_sha)
        seen=set();idx=0
        for g,eid,raw,sha in con.execute('SELECT generation,event_id,body_json,event_sha FROM source_events ORDER BY generation'):
            idx+=1
            if g!=idx or eid in seen or type(eid) is not str or not EVENT_ID.fullmatch(eid):
                raise Refusal('R81_OFFLINE_GAPPED_SOURCE_REVISIONS')
            event=parse(raw)
            if event['generation']!=g or event['event_id']!=eid or event['previous_head']!=prior_head or sha!=h(event):
                raise Refusal('R81_OFFLINE_BAD_EVENT_CHAIN')
            case=replay_source(case,event);seen.add(eid);prior_head=sha
            revisions[event['slot']]+=1
            cases[g]=copy.deepcopy(case);factors[g]=factor_rows(case,revisions)
        if idx!=generation or prior_head!=head or h(case)!=case_sha:
            raise Refusal('R81_OFFLINE_CURRENT_SOURCE_HEAD')
        expected=sorted((g,f['slot'],canon(f).decode()) for g,fs in factors.items() for f in fs)
        actual=con.execute('SELECT source_gen,slot,factor_json FROM source_factor_versions ORDER BY source_gen,slot').fetchall()
        if expected!=actual:raise Refusal('R81_OFFLINE_FACTOR_REUSE_OR_CORRUPT_SOURCE')
        snapshots=con.execute('SELECT source_gen,source_head,case_sha,model_identity,observation_identity,posterior_blob,posterior_sha,component_count,review_sha,review_json,source_factors_json,prepared_sha,previous_receipt_sha,receipt_sha FROM joint_snapshots ORDER BY source_gen').fetchall()
        if [r[0] for r in snapshots] not in (list(range(generation)),list(range(generation+1))):
            raise Refusal('R81_OFFLINE_MISSING_GENERATION')
        prev_receipt=None;max_error=0.;max_components=0;checks=[]
        for r in snapshots:
            g,head_at,stored_case_sha,mi,oi,blob,blob_sha,n,rsha,review_json,fjson,p_sha,prior,receipt=r
            case=cases[g]
            expected_head=original_head(baseline_sha) if g==0 else con.execute('SELECT event_sha FROM source_events WHERE generation=?',(g,)).fetchone()[0]
            if (head_at!=expected_head or stored_case_sha!=h(case) or mi!=C.model_identity(case) or oi!=C.observation_identity(case)):
                raise Refusal('R81_OFFLINE_SNAPSHOT_SOURCE_MISMATCH')
            fac=parse(fjson)
            if fac!=factors[g] or prior!=prev_receipt:raise Refusal('R81_OFFLINE_SNAPSHOT_FACILITY_OR_PARENT')
            p=decode(blob,blob_sha,n);b=B.solve(case)
            review,errs=review_functional(p,b,case)
            published_review=parse(review_json)
            if h(published_review)!=rsha or published_review.keys()!=review.keys():
                raise Refusal('R81_OFFLINE_REVIEW_RECEIPT_FORGED')
            for key in review:
                if key=='max_absolute_component_differences':
                    if published_review[key].keys()!=review[key].keys():
                        raise Refusal('R81_OFFLINE_REVIEW_DIFFERENCES')
                    if any(abs(published_review[key][metric]-review[key][metric])>TOL for metric in review[key]):
                        raise Refusal('R81_OFFLINE_REVIEW_NUMERICAL_DIFFERENCES')
                elif published_review[key]!=review[key]:
                    raise Refusal('R81_OFFLINE_REVIEW_SCOPE_CHANGED')
            prep=h({'source_generation':g,'source_head':head_at,'case_sha256':stored_case_sha,
                    'posterior_sha256':blob_sha,'factor_manifest_sha256':h(fac),'review_sha256':rsha})
            if prep!=p_sha:raise Refusal('R81_OFFLINE_PREPARED_SOURCE_BINDING')
            record={'source_gen':g,'source_head':head_at,'case_sha':stored_case_sha,
                    'model_identity':mi,'observation_identity':oi,'posterior_sha':blob_sha,
                    'component_count':n,'review_sha':rsha,'source_factors_sha':h(fac),
                    'prepared_sha':p_sha,'previous_receipt_sha':prior,
                    'claim':'PRIVATE_SOFT_ONLY_SYNTHETIC_JOINT_HGCO_FUNCTIONAL_REFERENCE',
                    'programme_release':RELEASE}
            if receipt!=h({'schema':SCHEMA,'record':record}):raise Refusal('R81_OFFLINE_RECEIPT_FORGED')
            prev_receipt=receipt;max_error=max(max_error,max(errs.values()));max_components=max(max_components,n)
            checks.append({'generation':g,'source_head':head_at,'components':n,
                           'posterior_sha256':blob_sha,'receipt_sha256':receipt,
                           'full_functional_gaussian_base_and_poisson_tilt_recomputed':True})
        anchor={'schema':SCHEMA,'profile_id':PROFILE,'profile_identity_sha256':identity(),
                'source_generation':generation,'source_head':head,'case_sha256':case_sha,
                'current_receipt_sha256':prev_receipt if snapshots and snapshots[-1][0]==generation else None,
                'last_retained_receipt_sha256':prev_receipt,'external_administration':False,
                'source_class':'SYNTHETIC_ONLY','programme_release':RELEASE}
        if expected_anchor is not None and (type(expected_anchor) is not dict or expected_anchor!=anchor):
            raise Refusal('R81_OFFLINE_EXPECTED_ANCHOR_MISMATCH')
        return {'status':'PASS_SCOPED_R81_INDEPENDENT_FULL_FUNCTIONAL_POISSON_TILT_REPLAY',
                'schema':SCHEMA,'profile_id':PROFILE,'source_generations':generation+1,
                'full_functional_snapshots_recomputed':len(checks),
                'source_factor_rows':len(expected),'maximum_origin_components':max_components,
                'maximum_absolute_posterior_difference':max_error,'snapshots':checks,
                'anchor':anchor,'external_administration':False,
                'independent_scientific_qualification':False,'programme_release':RELEASE}
    except sqlite3.DatabaseError as exc:raise Refusal('R81_OFFLINE_SQLITE_CORRUPTION') from exc
    finally:con.close()
