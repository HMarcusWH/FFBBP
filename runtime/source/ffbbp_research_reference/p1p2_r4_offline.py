"""Independently organized read-only P1/P2-R4 calibration transaction auditor.

Does not import the R4 transaction implementation, R4 native inference code,
or N29 source update logic. It reconstructs source revisions, independently
recomputes the complete discrete joint using the distinct R4 independent oracle, and checks
the *entire* retained Gaussian-mixture table. Same-model/local-host test only.
"""
from __future__ import annotations
import copy
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import sqlite3
from ffbbp_research_reference import p1p2_r4_calibration_oracle as oracle

SCHEMA='FFBBP_P1P2_R4_CALIBRATION_TRANSACTION_V1'
MODEL_SHA='99c9d3082ac1c5c8ef6b4c15720f1f8e21fe4a5309239d10b1635e514838c3a8'
PROFILE_SHA='6a6c4a0d830f09a0656f45aa96885e29fdcb55ad17c249ffd652033b165aeca3'
CASE_SCHEMA='FFBBP_P1P2_R4_CALIBRATION_CASE_V1'
CASE_MODEL='FFBBP_P1P2_R4_SHARED_CALIBRATION_HO_TWO_EPOCH_SYNTHETIC'
SOURCE_CLASS='SYNTHETIC_OBSERVATION_ONLY'
SOURCE_REVISION='P1P2_R4_SYNTHETIC_SOURCE_REV_1'

class Refusal(ValueError): pass

def json_bytes(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return sha256(b).hexdigest()

def atom(x):
    if type(x) is float:
        if not math.isfinite(x):raise Refusal('NONFINITE')
        return {'$float64':x.hex()}
    if x is None or type(x) in (str,int,bool):return x
    if type(x) in (list,tuple):return [atom(v) for v in x]
    if type(x) is dict and all(type(k) is str for k in x):return {k:atom(v) for k,v in sorted(x.items())}
    raise Refusal('UNSUPPORTED_CANONICAL_TYPE')

def digest(x):return sha(json_bytes(atom(x)))

def strict_case(c):
    required={'schema','model_id','model_sha256','case_id','source_class','source_revision_id','partition',
              'rights','physical_times','H','C','O','derived_proposals','claim','case_sha256'}
    if type(c)!=dict or set(c)!=required or c['schema']!=CASE_SCHEMA or c['model_id']!=CASE_MODEL or c['model_sha256']!=MODEL_SHA:
        raise Refusal('BAD_MODEL_CASE')
    if c['source_class']!=SOURCE_CLASS or c['source_revision_id']!=SOURCE_REVISION or c['partition']!='RESEARCH' or c['rights']!='SYNTHETIC_ONLY' or c['claim']!='PRIVATE_SOFT_ONLY_RESEARCH_SYNTHETIC':
        raise Refusal('UNAUTHORIZED_SOURCE_CLASS_OR_CLAIM')
    if c['physical_times']!=[100.0,101.0]:raise Refusal('CLOCK_CHANGED')
    if c['case_sha256']!=digest({k:v for k,v in c.items() if k!='case_sha256'}):raise Refusal('CASE_HASH_CHANGED')
    roots=set()
    for f in ('H','C','O'):
        groups=[c[f]] if f=='O' else c[f]
        if type(groups)!=list or len(groups)!=(1 if f=='O' else 2):raise Refusal('INVALID_EPOCHS')
        for i,group in enumerate(groups):
            if type(group)!=list or len(group)!=2 or {v.get('sensor') for v in group}!={'A','B'}:raise Refusal('INVALID_SENSOR_SET')
            epoch=1 if f=='O' else i
            for op in group:
                s=op['sensor'];status=op.get('status')
                if status not in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):raise Refusal('INVALID_OPPORTUNITY')
                must={'sensor','status','raw_origin_id','reading'} if f=='O' else {'sensor','status','raw_origin_id','event','mark'}|({'exposure'} if f=='C' else set())
                if set(op)!=must:raise Refusal('INVALID_OP_FIELDS')
                raw=None if status=='UNAVAILABLE' else f'raw-{f}-{epoch}-{s}'
                if op['raw_origin_id']!=raw:raise Refusal('RAW_ORIGIN_CHANGED')
                if raw is not None:
                    if raw in roots:raise Refusal('DUPLICATE_RAW_ROOT')
                    roots.add(raw)
                if f=='O':
                    if s=='A' and status!='ACTIVE':raise Refusal('O_A_MUST_ACTIVE')
                    if status=='ACTIVE':
                        if type(op['reading']) not in (int,float) or not math.isfinite(op['reading']) or abs(op['reading'])>12:raise Refusal('INVALID_O')
                    elif op['reading'] is not None:raise Refusal('MISSING_READING')
                else:
                    if status=='ACTIVE':
                        if op['event'] not in ('EMPTY','SINGLE','OVERFLOW_2PLUS'):raise Refusal('INVALID_EVENT_MODE')
                        if op['event']=='SINGLE':
                            if type(op['mark']) not in (int,float) or not math.isfinite(op['mark']) or abs(op['mark'])>10:raise Refusal('INVALID_MARK')
                        elif op['mark'] is not None:raise Refusal('MARK_ON_EMPTY')
                    elif op['event'] is not None or op['mark'] is not None:raise Refusal('MISSINGNESS_CONFLATED')
                    if f=='C':
                        v=op['exposure']
                        if type(v) not in (int,float) or not math.isfinite(v) or (status!='UNAVAILABLE' and not 0<v<=5) or (status=='UNAVAILABLE' and v!=0):raise Refusal('INVALID_EXPOSURE')
    derived=c['derived_proposals']
    if type(derived)!=list or len(derived)>4:raise Refusal('DERIVED_INVALID')
    seen=set()
    for d in derived:
        if type(d)!=dict or set(d)!={'proposal_id','raw_origin_id','role','not_evidence'} or d['raw_origin_id'] not in roots or d['role']!='DERIVED_CANDIDATE_ONLY' or d['not_evidence'] is not True or d['proposal_id'] in seen:raise Refusal('DERIVED_LEAK')
        seen.add(d['proposal_id'])
    return True

def apply(c,e):
    required={'generation','event_id','family','epoch','sensor','action','payload','prior_case_sha256','after_case_sha256','previous_head'}
    if type(e)!=dict or set(e)!=required:raise Refusal('INVALID_SOURCE_EVENT_SCHEMA')
    f,epoch,s=e['family'],e['epoch'],e['sensor']
    if f not in ('H','C','O') or (f=='O' and epoch!=1) or (f!='O' and epoch not in (0,1)) or s not in ('A','B'):raise Refusal('INVALID_SLOT')
    group=c[f] if f=='O' else c[f][epoch]
    old=next((x for x in group if x['sensor']==s),None)
    new=e['payload']
    if type(new)!=dict or new.get('sensor')!=s or old is None:raise Refusal('INVALID_REPLACEMENT')
    if c['case_sha256']!=e['prior_case_sha256']:raise Refusal('PRIOR_SHA')
    act=e['action']
    if act=='CORRECT':
        if old['status']=='UNAVAILABLE' or new['status']=='UNAVAILABLE':raise Refusal('CORRECT_INVALID')
    elif act=='WITHDRAW':
        if old['status']=='UNAVAILABLE' or new['status']!='UNAVAILABLE':raise Refusal('WITHDRAW_INVALID')
    elif act=='RETURN':
        if old['status']!='UNAVAILABLE' or new['status']=='UNAVAILABLE':raise Refusal('RETURN_INVALID')
    else:raise Refusal('UNKNOWN_EVENT_ACTION')
    if old==new:raise Refusal('NO_OP')
    x=copy.deepcopy(c)
    group=x[f] if f=='O' else x[f][epoch]
    idx=next(i for i,v in enumerate(group) if v['sensor']==s)
    group[idx]=copy.deepcopy(new)
    x['case_sha256']=digest({k:v for k,v in x.items() if k!='case_sha256'})
    strict_case(x)
    if x['case_sha256']!=e['after_case_sha256']:raise Refusal('AFTER_SHA')
    return x

def rowbytes(joint):
    for (s0,s1,d0,d1,a0,a1),p in sorted(joint.items()):
        yield json_bytes([list(s0),list(s1),d0,d1,a0,a1,float(p).hex()])+b'\n'

def decode(z,expected_sha,expected_rows):
    if type(z)!=bytes or len(z)>80_000_000:raise Refusal('COMPRESSED_SIZE')
    try:
        raw=gzip.decompress(z)
        if len(raw)>100_000_000 or sha(raw)!=expected_sha:raise Refusal('JOINT_SOURCE_DIGEST')
        out={}
        for line in raw.splitlines():
            a=json.loads(line)
            if not isinstance(a,list) or len(a)!=7:raise Refusal('INVALID_JOINT_ROW')
            s0,s1,d0,d1,o0,o1,v=a
            if len(s0)!=6 or len(s1)!=6 or type(d0)!=int or type(d1)!=int or type(o0)!=str or type(o1)!=str or type(v)!=str:raise Refusal('JOINT_COORDINATE_INVALID')
            p=float.fromhex(v)
            if not math.isfinite(p) or p<=0:raise Refusal('NONPOSITIVE_COORDINATE')
            key=(tuple(s0),tuple(s1),d0,d1,o0,o1)
            if key in out:raise Refusal('DUPLICATE_JOINT')
            out[key]=p
        if len(out)!=expected_rows or b''.join(rowbytes(out))!=raw:raise Refusal('NONCANONICAL_JOINT')
        return out
    except Refusal:raise
    except Exception as e:raise Refusal('JOINT_DECODE_FAILURE') from e

def verify_database(path,expected_anchor=None):
    p=Path(path)
    if not p.is_file():raise Refusal('DB_NOT_FOUND')
    con=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
    con.execute('PRAGMA query_only=ON')
    try:
        row=con.execute('SELECT schema,source_gen,source_head,active_case_sha,baseline_json,baseline_sha,model_sha,profile_sha,descriptor_json FROM source_meta WHERE id=1').fetchone()
        if row is None:raise Refusal('META_ABSENT')
        schema,gen,head,case_sha,baseline,base_sha,msha,psha,desc=row
        if schema!=SCHEMA or msha!=MODEL_SHA or psha!=PROFILE_SHA or type(gen)!=int or gen<0:raise Refusal('MODEL_OR_SCHEMA')
        if sha(baseline.encode())!=base_sha or json_bytes(json.loads(baseline))!=baseline.encode():raise Refusal('BASELINE_BYTES')
        b=json.loads(baseline);strict_case(b)
        described=json.loads(desc)
        expected_description={'source_id':'SYNTHETIC_P1P2_R4/'+b['case_id'], 'revision_id':SOURCE_REVISION,
             'byte_root_sha256':base_sha,'source_class':'SYNTHETIC','partition':'RESEARCH','rights_status':'GRANTED',
             'calibration_id':None,'is_truth_bearing':False}
        if described!=expected_description:raise Refusal('SOURCE_ADMISSION_RECORD')
        initial=digest({'schema':SCHEMA,'source_base_sha256':base_sha,'model_sha256':MODEL_SHA,'profile_sha256':PROFILE_SHA})
        prev=initial;cases={0:b};seen=set();n=0
        for g,eid,payload,eh in con.execute('SELECT generation,event_id,body_json,event_sha FROM source_events ORDER BY generation'):
            n+=1
            if g!=n or type(eid)!=str or eid in seen:raise Refusal('EVENT_ORDER')
            if json_bytes(json.loads(payload))!=payload.encode():raise Refusal('EVENT_CANONICAL')
            e=json.loads(payload)
            if e['event_id']!=eid or e['generation']!=g or e['previous_head']!=prev or eh!=digest({'schema':SCHEMA,'event':e}):raise Refusal('EVENT_CHAIN')
            b=apply(b,e);cases[g]=b;prev=eh;seen.add(eid)
        if n!=gen or prev!=head or b['case_sha256']!=case_sha:raise Refusal('ACTIVE_SOURCE_REVISION')
        prior=None;checked=0;last_generation=-1;details=[]
        for g,source_head,csha,result_json,review_json,joint_zip,jsha,nrows,prev_receipt,rec_sha in con.execute('SELECT source_gen,source_head,case_sha,result_json,review_json,joint_gzip,joint_sha,joint_rows,previous_receipt_sha,receipt_sha FROM joint_snapshots ORDER BY source_gen'):
            if type(g)!=int or g>gen or g<=last_generation or g not in cases:raise Refusal('POSTERIOR_GENERATION')
            c=cases[g]
            if csha!=c['case_sha256'] or source_head!=(initial if g==0 else con.execute('SELECT event_sha FROM source_events WHERE generation=?',(g,)).fetchone()[0]):raise Refusal('POSTERIOR_SOURCE_BINDING')
            if prev_receipt!=prior:raise Refusal('POSTERIOR_RECEIPT_ANCESTRY')
            if json_bytes(json.loads(result_json))!=result_json.encode() or json_bytes(json.loads(review_json))!=review_json.encode():raise Refusal('POSTERIOR_NONCANONICAL')
            result=json.loads(result_json);review=json.loads(review_json)
            if (result.get('case_sha256')!=csha or result.get('model_sha256')!=MODEL_SHA or result.get('profile_sha256')!=PROFILE_SHA or result.get('claim')!='SOFT_ONLY' or result.get('causal_attribution')!='ABSTAIN' or result.get('real_source_admission')!='DENIED' or result.get('full_programme_release')!='DENY_FULL_RELEASE' or result.get('physical_calibration_verified') is not False or result.get('one_physical_transition') is not True):
                raise Refusal('POSTERIOR_CLAIM_PROMOTION')
            joint=decode(joint_zip,jsha,nrows)
            # Independent full-joint computation; no native R1/R3 posterior imported.
            independent_review=oracle.review(c,result,joint)
            if independent_review!=review:raise Refusal('INDEPENDENT_REVIEW_FORGED')
            receipt={'source_gen':g,'source_head':source_head,'case_sha':csha,'result_sha':digest(result),
                     'review_sha':digest(review),'joint_sha':jsha,'joint_rows':nrows,'prev_receipt_sha':prior,
                     'claim':'SOFT_ONLY','programme_release':'DENY_FULL_RELEASE'}
            expected_receipt=digest({'schema':SCHEMA,'snapshot':receipt})
            if rec_sha!=expected_receipt:raise Refusal('RECEIPT_NOT_BOUND')
            details.append({'source_generation':g,'case_sha256':csha,'joint_rows':nrows,
                            'max_full_coordinate_abs_error':review['metrics']['full_coordinate_max_abs_error'],
                            'joint_sha256':jsha,'receipt_sha256':rec_sha})
            prior=rec_sha;last_generation=g;checked+=1
        # Retained posterior generations must form an unbroken committed prefix.
        # A corrected but not yet recomputed *current* source may have no snapshot.
        if [x['source_generation'] for x in details] != list(range(checked)):
            raise Refusal('MISSING_RETAINED_POSTERIOR_GENERATION')
        if expected_anchor is not None:
            if type(expected_anchor)!=dict or expected_anchor.get('source_generation')!=gen or expected_anchor.get('source_head')!=head or expected_anchor.get('case_sha256')!=case_sha or expected_anchor.get('current_receipt_sha256')!=prior:
                raise Refusal('EXTERNAL_ANCHOR_MISMATCH')
        return {'schema':'FFBBP_P1P2_R4_READONLY_REVIEW_V1','status':'PASS_SCOPED_LOCAL_SYNTHETIC_JOINT_TRANSACTION',
                'source_generation':gen,'source_head':head,'source_case_sha256':case_sha,
                'verified_source_events':n,'full_discrete_joint_snapshots_independently_recomputed':checked,
                'snapshots':details,'external_pin_provided':expected_anchor is not None,
                'external_administrator_authenticated':False,'programme_release':'DENY_FULL_RELEASE',
                'scientific_claims':'SOFT_ONLY_SYNTHETIC_ONLY','real_source_qualified':False}
    finally:con.close()
