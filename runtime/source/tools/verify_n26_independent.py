"""Independently structured N26 H/G/C/O small-world oracle.

Does not import N26 runtime's implementation or its likelihood evaluators.
Uses previously frozen independent W3-history oracle and separately recomputed
count/linear-Gaussian formulas. Numeric parity only; no external science claim.
"""
from __future__ import annotations
import argparse, hashlib, json, math
from collections import defaultdict
from itertools import product
from pathlib import Path
import numpy as np
from ffbbp_research_reference import w3_independent_oracle as history_ref
from ffbbp_research_reference import w3_joint_tiny as hsource
from ffbbp_research_reference import w4_count_family as csource
from ffbbp_research_reference import w4_operator_family as osource

class OracleRefusal(ValueError):pass
O_MATRIX={'A':(1.,.35),'B':(-.2,1.1)}
O_VARIANCE={'A':.12,'B':.20}
O_OFFSET={'A':(.17,.05),'B':(-.11,.03)}
O_DROP=.12
X_MEAN=np.array([.25,-.5]);X_PRIOR=np.array([[1.2,.3],[.3,.8]])
SENSOR_C={'A':(.6,.9,.25,.55),'B':(.38,1.15,-.18,.70)}

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def validate(case):
    if case.get('case_sha256')!=digest({k:v for k,v in case.items() if k!='case_sha256'}):raise OracleRefusal('case changed')
    try:
        hsource.check_case(case['h']);csource.validate(case['c']);osource.check(case['o'])
    except Exception as e:raise OracleRefusal('historical source refusal '+str(e)) from e
    if case.get('schema')!='FFBBP_N26_FROZEN_INFERENCE_CASE_V1' or case.get('source_class')!='SYNTHETIC_SOURCE_LOCKED_TINY_ONLY':raise OracleRefusal('unregistered profile')
    if case.get('clock_map')!={'H':[0.,0.],'C':[100.,100.],'O':[99.]} or case.get('physical_times')!=[100.,101.]:raise OracleRefusal('clock alignment')
    if any(case['c']['epochs'][i]['time']+100!=case['h']['epochs'][i]['time'] for i in (0,1)) or case['o']['event_time']+99!=case['h']['epochs'][1]['time']:raise OracleRefusal('clock mismatch')
    roots=[]
    for ep in case['h']['epochs']:
        roots.extend(op['raw_origin_id'] for op in ep['opportunities'] if op['raw_origin_id'] is not None)
    for ep in case['c']['epochs']:
        roots.extend(op['source_id'] for op in ep['opportunities'] if op['source_id'] is not None)
    roots.extend(op['raw_origin_id'] for op in case['o']['opportunities'] if op['raw_origin_id'] is not None)
    if len(roots)!=len(set(roots)):raise OracleRefusal('duplicate raw source')
    return case

def c_epoch(s,epoch):
    # Fully independent count density and selection mechanism.  Conditional
    # field z=1[f=+1], u=N26/W3 nuisance; C prior/Markov law NOT included.
    z=int(s[1]>0);u=s[5]
    result=1.
    for sensor in ('B','A'):
        op=next(v for v in epoch['opportunities'] if v['sensor']==sensor)
        if op['status']=='UNAVAILABLE':continue
        base,eff,bias,std=SENSOR_C[sensor]
        lam=op['exposure']*base*math.exp((.35 if z else -.20)*eff+.08*u)
        e0=math.exp(-lam)
        if op['status']=='SCHEDULED_MISSING':
            v=.2*e0+.1*(1-e0)
        else:
            n=op['count'];v=(.8 if n==0 else .9)*e0*lam**n/math.factorial(n)
            for y in op['marks']:
                mu=bias+(.35 if z else -.30)+.03*u
                v*=math.exp(-((y-mu)/std)**2/2)/(std*math.sqrt(2*math.pi))
        result*=v
    return result

def o_prec(s,case):
    # Independent precision-form Gaussian posterior, and marginal likelihood
    # from det of the integrated joint covariance.
    f,u=s[1],s[5]
    ops={v['sensor']:v for v in case['o']['opportunities']}
    active=[sensor for sensor in ('A','B') if ops[sensor]['status']=='ACTIVE']
    if not active or 'A' not in active:raise OracleRefusal('unsupported O missing primary')
    H=np.array([O_MATRIX[s] for s in active]); R=np.diag([O_VARIANCE[s] for s in active]) + .09*np.ones((len(active),len(active)))
    raw=np.array([ops[s]['reading'] for s in active]); offs=np.array([O_OFFSET[s][0]*f+O_OFFSET[s][1]*u for s in active]); y=raw-offs
    Pinv=np.linalg.inv(X_PRIOR);Rinv=np.linalg.inv(R)
    cov=np.linalg.inv(Pinv+H.T@Rinv@H)
    mean=cov@(Pinv@X_MEAN+H.T@Rinv@y)
    mu=H@X_MEAN
    S=H@X_PRIOR@H.T+R
    residual=y-mu
    det=float(np.linalg.det(S))
    if det<=0:raise OracleRefusal('nonpositive O covariance determinant')
    density=math.exp(-float(residual.T@np.linalg.inv(S)@residual)/2)/math.sqrt((2*math.pi)**len(active)*det)
    p=math.prod(O_DROP if ops[s]['status']=='SCHEDULED_MISSING' else 1-O_DROP for s in ('A','B') if ops[s]['status']!='UNAVAILABLE')
    return p*density,mean,cov

def exhaustive(case):
    validate(case)
    worlds=list(history_ref.enumerate_states())
    h0={s:history_ref.timed_factor(s,case['h']['epochs'][0]['opportunities']) for s in worlds}
    h1={s:history_ref.timed_factor(s,case['h']['epochs'][1]['opportunities']) for s in worlds}
    c0={s:c_epoch(s,case['c']['epochs'][0]) for s in worlds}
    c1={s:c_epoch(s,case['c']['epochs'][1]) for s in worlds}
    operators={(f,u):o_prec((0,f,0,-1,-1,u),case) for f,u in product((-1,1),(-1,1))}
    mass={}
    # Original independent chronological H/G reference. Compute C/O factors
    # inside the complete history: no three posterior products.
    for old in worlds:
        p=history_ref.init(old)*c0[old]
        for nxt in worlds:
            tr=history_ref.step(old,nxt)
            if tr<=0:continue
            op=operators[(nxt[1],nxt[5])][0]
            for org0,lh in h0[old]:
                for org1,lh1 in h1[nxt]:
                    key=(old,nxt,org0,org1)
                    v=p*tr*lh*lh1*c1[nxt]*op
                    if v>0:mass[key]=v
    e=math.fsum(mass.values());assert e>0 and math.isfinite(e)
    joint={key:v/e for key,v in mass.items()}
    return e,joint,operators

def projections(joint,operators):
    m=defaultdict(float);fu=defaultdict(float)
    for (a,b,x,y),p in joint.items():
        m['F1:'+str(b[1])]+=p
        m['N1:'+str(b[0].bit_count())]+=p
        m['GROUP_AND_FIELD1:'+str((b[2],b[1]))]+=p
        m['ORIGIN0:'+x]+=p;m['ORIGIN1:'+y]+=p
        m['H:'+str((a[0],b[0]))]+=p
        m['W1:'+str((b[3],b[4]))]+=p
        if b[0]==3:
            m['BOTH_EXIST']+=p
            if b[2]==1:m['BOTH_EXIST_AND_GROUPED']+=p
        fu[(b[1],b[5])]+=p
    mean=sum((v*operators[x][1] for x,v in fu.items()),np.zeros(2))
    cov=sum((v*(operators[x][2]+np.outer(operators[x][1],operators[x][1])) for x,v in fu.items()),np.zeros((2,2)))-np.outer(mean,mean)
    return dict(m),mean,cov

def verify(case,report,joint,tol=4e-11):
    evidence,ref,conditionals=exhaustive(case)
    if joint.keys()!=ref.keys():raise OracleRefusal('different joint latent support')
    max_err=max(abs(joint[k]-ref[k]) for k in joint)
    # A/B use different multiplication/order; roundoff expected.
    if max_err>tol or abs(report['single_evidence_normalizer']-evidence)>tol*evidence:raise OracleRefusal('posterior/evidence reference mismatch')
    m,mean,cov=projections(ref,conditionals)
    for k,v in m.items():
        if abs(v-report['posterior_marginals'][k])>tol:raise OracleRefusal('posterior event mismatch '+k)
    if not np.allclose(mean,report['operator_X_posterior_mean'],rtol=0,atol=tol) or not np.allclose(cov,report['operator_X_posterior_covariance'],rtol=0,atol=tol):raise OracleRefusal('O Gaussian mixture mismatch')
    return {'schema':'FFBBP_N26_INDEPENDENT_SCOPED_ORACLE_V1','case_sha256':case['case_sha256'],'model_sha256':case['model_sha256'],
       'result':'PASS_SCOPED_ONLY','joint_entries_checked':len(ref),'max_joint_coordinate_abs_error':max_err,
       'evidence_independent':evidence,'evidence_authoring':report['single_evidence_normalizer'],
       'operator_mean_independent':mean.tolist(),'operator_cov_independent':cov.tolist(),
       'physical_epochs':2,'full_HGCO_cross_family_synthetic_posterior':True,
       'original_D24R_B017_or_real_field_sensitivity_or_external_calibration_or_operational_pass':False}

# Separate standalone independent review of a frozen machine report. This does
# not invoke the N26 runtime; it recreates cases from the original W3/W4
# source fixtures and recomputes all normalized posterior projections.
MODEL_SHA256='9a3a6475c1a8bff8def04e66ed381f950c069b11c76034859af64f34b5c12cb4'
MODEL_ID='FFBBP_N26_JOINT_HGCO_TINY1_2_EPOCH_SHARED_FIELD_NUISANCE'
CLOCK={'H':[0.,0.],'C':[100.,100.],'O':[99.]}

def reconstruct_case(hmode,cmode,omode):
    obj={'schema':'FFBBP_N26_FROZEN_INFERENCE_CASE_V1','claim':'SOFT_ONLY',
       'source_class':'SYNTHETIC_SOURCE_LOCKED_TINY_ONLY','model_id':MODEL_ID,
       'model_sha256':MODEL_SHA256,'physical_times':[100.,101.],
       'clock_map':CLOCK,'h':hsource.build_case(hmode),'c':csource.frozen(cmode),'o':osource.build(omode),
       'claim_admission':'RESEARCH_REFERENCE_ONLY_NO_CAUSAL_OR_ACTOR_OR_OPERATIONAL'}
    obj['case_sha256']=digest(obj)
    return obj

def verify_report_standalone(report_file):
    content=json.loads(Path(report_file).read_text())
    if content.get('schema')!='FFBBP_N26_THREE_FROZEN_SOFT_TRANSACTIONS_V1' or content.get('private') is not True:
        raise OracleRefusal('unrecognized N26 machine evidence')
    cases=content.get('cases')
    if not isinstance(cases,list) or len(cases) not in (3,27):raise OracleRefusal('unexpected frozen campaign size')
    if len(cases)==3:
        modes=[('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'),('ACTIVE','UNAVAILABLE','UNAVAILABLE'),('SCHEDULED_MISSING','ACTIVE','SCHEDULED_MISSING')]
    else:
        modes=list(product(('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'),repeat=3))
    review=[]
    for r,mode in zip(cases,modes):
        case=reconstruct_case(*mode)
        if r.get('case_sha256')!=case['case_sha256'] or r.get('model_sha256')!=MODEL_SHA256 or r.get('claim')!='SOFT_ONLY':
            raise OracleRefusal('wrong case, model, or claim')
        evidence,ref,conditional=exhaustive(case)
        m,mean,cov=projections(ref,conditional)
        if r.get('joint_support_entries')!=len(ref) or abs(r.get('single_evidence_normalizer')-evidence)>4e-11*evidence:
            raise OracleRefusal('incorrect joint support or evidence')
        actual=r.get('posterior_marginals')
        for k,v in m.items():
            if k not in actual or abs(v-actual[k])>4e-11:raise OracleRefusal('wrong independent posterior event '+k)
        if not np.allclose(mean,r.get('operator_X_posterior_mean'),rtol=0,atol=4e-11) or not np.allclose(cov,r.get('operator_X_posterior_covariance'),rtol=0,atol=4e-11):
            raise OracleRefusal('wrong independent Gaussian mixture')
        if r.get('original_B017_or_general_HGCO_or_real_world_calibrated') is not False or r.get('decision')!='ABSTAIN_REAL_WORLD_CAUSAL_ACTOR_AND_OPERATIONAL':
            raise OracleRefusal('unauthorized claim')
        review.append({'case_sha256':case['case_sha256'],'status':'PASS_SCOPED_ONLY',
            'independent_support_entries':len(ref), 'independent_evidence':evidence,
            'source_custody_class':'ORIGINAL_FROZEN_SYNTHETIC_FIXTURES_ONLY'})
    return {'schema':'FFBBP_N26_STANDALONE_INDEPENDENT_REVIEW_V1','result':'PASS_SCOPED_ONLY',
           'cases_verified':len(review),'joint_entries_independently_enumerated':sum(x['independent_support_entries'] for x in review),
           'scope':'NUMERIC_SMALL_WORLD_EVIDENCE_PROJECTION_AND_GAUSSIAN_MIXTURE_PARITY',
           'full_27_case_campaign':len(review)==27,'original_D24R_or_real_source_qualified':False,'cases':review}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--report',required=True);ap.add_argument('--out',required=True);args=ap.parse_args()
    result=verify_report_standalone(args.report)
    Path(args.out).write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'result':result['result'],'cases_verified':result['cases_verified']}))
