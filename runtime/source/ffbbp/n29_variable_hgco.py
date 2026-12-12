"""N29: source-locked VARIABLE-OBSERVATION H/G/C/O tiny posterior owner.

A NEW normalized observation law on frozen W3 physical 100-state transitions.
NOT the frozen N26 27-case likelihood, original B017, or external science.
Observed H/C return counts >=2 are censored into one OVERFLOW atom;
marked single returns have a Gaussian density and explicit H origin.
The O profile shares field/nuisance and analytically integrates one Gaussian X.
"""
from __future__ import annotations
import copy
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
import numpy as np
from ffbbp_research_reference import w3_joint_tiny as h, w4_count_family as c, w4_operator_family as o

class Refusal(ValueError):
    pass

SCHEMA = 'FFBBP_N29_VARIABLE_HGCO_CASE_V1'
MODEL_ID = 'FFBBP_N29_HGCO_VARIABLE_OBSERVATION_TINY2_TWO_EPOCH'
SOURCE_CLASS = 'SYNTHETIC_GENERATED_SOURCE_SEPARATED_ONLY'
PARENT_N28_SHA = '48a825814d7f56bd2e0f39f16f3ae1c7713969242f0b5dba241e00d9efe7be53'
BASE_SOURCE_HASHES = {
 'ffbbp_research_reference/w3_joint_tiny.py':'f006d0ccebe410282fc0d3ca87e835fd107989089777a4e0945c043860efa804',
 'ffbbp_research_reference/w4_count_family.py':'e6a23b815e0a817054e24ffce9a2ee5569c19c0498005e33f649b5582a0d6f9b',
 'ffbbp_research_reference/w4_operator_family.py':'2c6238a4e5f2770f7e741e1e1602eaad7124798dbd5d36acc13ddc70a2d6b1d8',
}
O_SHIFT = {'A':(.17,.05),'B':(-.11,.03)}
H_REPORT_ZERO = .85
H_REPORT_NONZERO = .90
C_REPORT_ZERO = c.R0
C_REPORT_NONZERO = c.RPOS
STATUSES = {'UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'}
EVENTS = {'EMPTY','SINGLE','OVERFLOW_2PLUS'}
EPS = (100.0,101.0)


def digest(x):
    try:
        s=json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
    except (TypeError,ValueError,OverflowError) as exc:
        raise Refusal('noncanonical or nonfinite case') from exc
    return hashlib.sha256(s.encode()).hexdigest()


def model_digest():
    return digest({'model_id':MODEL_ID,'parent_N28':PARENT_N28_SHA,
      'physical_state_model':h.MODEL_ID,'source_modules':BASE_SOURCE_HASHES,
      'H_observation':'one marked PPP return with origin / censored two-plus; reporting depends on zero/nonzero',
      'C_observation':'marked Poisson count zero/one or censored >=2; reporting depends on zero/nonzero',
      'O_observation':'forced-active A, optionally scheduled B; correlated Gaussian with shared field/nuisance shift',
      'O_shift':O_SHIFT,'C_shared':'F->1[F=+1], U unchanged; no C independent priors',
      'clock':EPS,'H_R0':H_REPORT_ZERO,'H_RPOS':H_REPORT_NONZERO,
      'C_R0':C_REPORT_ZERO,'C_RPOS':C_REPORT_NONZERO})


def source_lock():
    root=Path(__file__).resolve().parent.parent
    for rel,expected in BASE_SOURCE_HASHES.items():
        if hashlib.sha256((root/rel).read_bytes()).hexdigest()!=expected:
            raise Refusal('underlying immutable source altered: '+rel)


def make_op(family,epoch,sensor,status='UNAVAILABLE',event=None,mark=None,reading=None,exposure=None):
    if family not in ('H','C','O'):raise Refusal('unknown family')
    if family=='O':
        if epoch!=1:raise Refusal('O at epoch 1 only')
        return {'sensor':sensor,'status':status,'raw_origin_id':None if status=='UNAVAILABLE' else f'raw-O-{epoch}-{sensor}',
                'reading':reading}
    obj={'sensor':sensor,'status':status,'raw_origin_id':None if status=='UNAVAILABLE' else f'raw-{family}-{epoch}-{sensor}',
         'event':event,'mark':mark}
    if family=='C':obj['exposure']=exposure if exposure is not None else (1.0 if status!='UNAVAILABLE' else 0.0)
    return obj


def make_case(H,C,O,derived=None):
    # H,C lists of 2 epochs, each an array of sensor records; O is epoch1 records.
    ans={'schema':SCHEMA,'model_id':MODEL_ID,'model_sha256':model_digest(),
         'source_class':SOURCE_CLASS,'claim':'SOFT_ONLY','physical_times':[100.0,101.0],
         'H':copy.deepcopy(H),'C':copy.deepcopy(C),'O':copy.deepcopy(O),
         'derived_proposals':copy.deepcopy(derived or []),
         'claim_admission':'REFERENCE_ONLY_CAUSAL_ACTOR_OPERATIONAL_ABSTAIN'}
    ans['case_sha256']=digest(ans)
    return ans


def _numeric(x,bound):
    return type(x) in (int,float) and math.isfinite(x) and abs(x)<=bound


def validate(case):
    required={'schema','model_id','model_sha256','source_class','claim','physical_times','H','C','O','derived_proposals','claim_admission','case_sha256'}
    if type(case)!=dict or set(case)!=required or case['schema']!=SCHEMA or case['model_id']!=MODEL_ID or case['model_sha256']!=model_digest():
        raise Refusal('bad case schema or model identity')
    if case['source_class']!=SOURCE_CLASS or case['claim']!='SOFT_ONLY' or case['claim_admission']!='REFERENCE_ONLY_CAUSAL_ACTOR_OPERATIONAL_ABSTAIN':
        raise Refusal('source role or claim promotion')
    if case['case_sha256']!=digest({k:v for k,v in case.items() if k!='case_sha256'}):
        raise Refusal('case digest mismatch')
    if case['physical_times']!=[100.0,101.0]:raise Refusal('unsupported clock or physical-epoch count')
    source_lock()
    originals=set();bundles={}
    for fam in ('H','C','O'):
        epochs=(case[fam] if fam!='O' else [case[fam]])
        if type(epochs)!=list or len(epochs)!=(2 if fam!='O' else 1):raise Refusal('unexpected epochs')
        bundles[fam]=[]
        for i,ops in enumerate(epochs):
            actual_epoch=i if fam!='O' else 1
            if type(ops)!=list or len(ops)!=2 or {v.get('sensor') for v in ops if type(v)==dict}!={'A','B'}:
                raise Refusal('unsupported same-epoch opportunity bundle')
            rows={}
            for v in ops:
                sen=v['sensor']; st=v.get('status')
                expected_keys={'sensor','status','raw_origin_id','reading'} if fam=='O' else {'sensor','status','raw_origin_id','event','mark'}|({'exposure'} if fam=='C' else set())
                if set(v)!=expected_keys or st not in STATUSES:raise Refusal('invalid opportunity fields/status')
                expected=None if st=='UNAVAILABLE' else f'raw-{fam}-{actual_epoch}-{sen}'
                if v['raw_origin_id']!=expected:raise Refusal('missing or unexpected physical source ID')
                if expected:
                    if expected in originals:raise Refusal('duplicate raw evidence root')
                    originals.add(expected)
                if fam=='O':
                    if sen=='A' and st!='ACTIVE':raise Refusal('O source A must be active under this profile')
                    if st=='ACTIVE' and not _numeric(v['reading'],12):raise Refusal('invalid O Gaussian measurement')
                    if st!='ACTIVE' and v['reading'] is not None:raise Refusal('nonactive O cannot provide measurement')
                else:
                    if st!='ACTIVE' and (v['event'] is not None or v['mark'] is not None):raise Refusal('unavailable/missing reports have no return')
                    if st=='ACTIVE':
                        if v['event'] not in EVENTS:raise Refusal('unsupported H/C return mode')
                        if v['event']=='SINGLE':
                            if not _numeric(v['mark'],10):raise Refusal('invalid finite mark')
                        elif v['mark'] is not None:raise Refusal('only a single-return mark can have density')
                    if fam=='C':
                        val=v['exposure']
                        if not _numeric(val,5) or (st!='UNAVAILABLE' and val<=0) or (st=='UNAVAILABLE' and val!=0):
                            raise Refusal('source exposure and availability mismatch')
                rows[sen]=v
            bundles[fam].append(rows)
    props=case['derived_proposals']
    if type(props)!=list or len(props)>4:raise Refusal('unauthorized derived factors')
    pids=set()
    for p in props:
        if type(p)!=dict or set(p)!={'proposal_id','raw_origin_id','not_evidence','role'} or type(p['proposal_id'])!=str or not p['proposal_id'] or p['proposal_id'] in pids:
            raise Refusal('invalid proposal')
        if p['raw_origin_id'] not in originals or p['role']!='DERIVED_CANDIDATE_ONLY' or p['not_evidence'] is not True:
            raise Refusal('derived physical observation double-count attempted')
        pids.add(p['proposal_id'])
    ledger=[]
    for fam in ('H','C','O'):
        for j,row in enumerate(bundles[fam]):
            epoch=j if fam!='O' else 1
            roots=sorted(p['raw_origin_id'] for p in row.values() if p['raw_origin_id'] is not None)
            ledger.append({'family':fam,'epoch':epoch,'root_ids':roots,'factor_id':digest(['N29',case['case_sha256'],fam,epoch,roots])})
    if len(ledger)!=5 or len({x['factor_id'] for x in ledger})!=5:raise Refusal('source factor DAG invalid')
    return bundles,ledger


def _p2plus(lam):
    if not math.isfinite(lam) or lam<=0:raise Refusal('rate invalid')
    # Avoid catastrophic subtractive cancellation near zero by using expm1.
    q= -math.expm1(-lam) - lam*math.exp(-lam)
    if q<0 and q>-1e-14:q=0.
    if q<0 or q>=1:raise Refusal('invalid censored multireturn mass')
    return q


def H_parts(state,op):
    status=op['status']
    if status=='UNAVAILABLE':return (('UNOBSERVED',1.),)
    rates=h.component_rates(state,op['sensor'])
    lam=math.fsum(k[1] for k in rates)
    p0=math.exp(-lam)
    if status=='SCHEDULED_MISSING':return (('REPORT_MISSING',(1-H_REPORT_ZERO)*p0+(1-H_REPORT_NONZERO)*(1-p0)),)
    if op['event']=='EMPTY':return (('OBSERVED_EMPTY',H_REPORT_ZERO*p0),)
    if op['event']=='OVERFLOW_2PLUS':return (('CENSORED_TWO_PLUS',H_REPORT_NONZERO*_p2plus(lam)),)
    y=op['mark'];f,u=state[1],state[5];group=state[2]; spec=h.SENSORS[op['sensor']]
    out=[]
    for origin,rate,_ in rates:
        if origin=='CLUTTER':mu=spec['bias']+.04*u;sig=.9
        else:
            i=int(origin.split('_')[1]);mu=spec['bias']+.35*f*h.WEIGHT_VALUE[state[3+i]]+.04*u;sig=spec['noise']
        out.append((origin,H_REPORT_NONZERO*p0*rate*h.gaussian(y,mu,sig)))
    return tuple(out)


def H_epoch(state,ops):
    parts={'A':H_parts(state,ops['A']),'B':H_parts(state,ops['B'])}
    return tuple(('A:'+a+'|B:'+b,pa*pb) for a,pa in parts['A'] for b,pb in parts['B'])


def C_factor(state,op):
    if op['status']=='UNAVAILABLE':return 1.
    lam=c.intensity(int(state[1]==1),state[5],{'sensor':op['sensor'],'exposure':op['exposure']})
    p0=math.exp(-lam)
    if op['status']=='SCHEDULED_MISSING':return (1-C_REPORT_ZERO)*p0+(1-C_REPORT_NONZERO)*(1-p0)
    if op['event']=='EMPTY':return C_REPORT_ZERO*p0
    if op['event']=='OVERFLOW_2PLUS':return C_REPORT_NONZERO*_p2plus(lam)
    bias=c.SENSOR[op['sensor']][2];sigma=c.SENSOR[op['sensor']][3]
    mu=bias+(.35 if state[1]==1 else -.30)+.03*state[5]
    return C_REPORT_NONZERO*p0*lam*c.normal(op['mark'],mu,sigma)


def O_conditional(state,ops):
    field,u=state[1],state[5]
    selected=[k for k in ('A','B') if ops[k]['status']=='ACTIVE']
    H=np.stack([o.H[k] for k in selected]);y=np.array([ops[k]['reading'] for k in selected],dtype=float)
    offset=np.array([O_SHIFT[k][0]*field+O_SHIFT[k][1]*u for k in selected])
    R=np.diag([o.VAR[k] for k in selected])+o.COMMON*np.ones((len(selected),len(selected)))
    S=H@o.COV0@H.T+R
    residual=y-(H@o.MEAN0+offset)
    gain=o.COV0@H.T@np.linalg.inv(S)
    post_mu=o.MEAN0+gain@residual
    post_cov=o.COV0-gain@H@o.COV0
    status_mass=1. if ops['B']['status']=='UNAVAILABLE' else (o.DROP if ops['B']['status']=='SCHEDULED_MISSING' else 1-o.DROP)
    emission=float(status_mass*o.evidence_nd(y,H@o.MEAN0+offset,S))
    if emission<=0 or not math.isfinite(emission) or np.linalg.eigvalsh(post_cov).min()<=0:raise Refusal('non-positive O Gaussian evidence')
    return emission,post_mu,post_cov


def run(case):
    (bundles,ledger)=validate(case)
    hr,cr,orow=bundles['H'],bundles['C'],bundles['O'][0]
    h0={s:H_epoch(s,hr[0]) for s in h.STATES};h1={s:H_epoch(s,hr[1]) for s in h.STATES}
    c0={s:math.prod(C_factor(s,cr[0][k]) for k in ('A','B')) for s in h.STATES}
    c1={s:math.prod(C_factor(s,cr[1][k]) for k in ('A','B')) for s in h.STATES}
    op={(f,u):O_conditional((0,f,0,-1,-1,u),orow) for f in (-1,1) for u in (-1,1)}
    mass={}
    for s in h.STATES:
        p=h.prior(s)*c0[s]
        if not p:continue
        for t in h.STATES:
            k=h.transition(s,t)
            if k<=0:continue
            a=p*k*c1[t]*op[(t[1],t[5])][0]
            for orig0,e0 in h0[s]:
                for orig1,e1 in h1[t]:
                    q=a*e0*e1
                    if q>0:mass[(s,t,orig0,orig1)]=q
    evidence=math.fsum(mass.values())
    if evidence<=0 or not math.isfinite(evidence):raise Refusal('evidence not positive finite')
    joint={k:v/evidence for k,v in mass.items()}
    if abs(math.fsum(joint.values())-1)>1e-12:raise Refusal('joint not normalized')
    p=defaultdict(float);ow=defaultdict(float)
    for (s,t,a,b),q in joint.items():
        p['COUNT_1:'+str(t[0].bit_count())]+=q
        p['FIELD_1:'+str(t[1])]+=q
        p['GROUP_1:'+str(t[2])]+=q
        p['NUISANCE_1:'+str(t[5])]+=q
        p['ORIGIN_0:'+a]+=q
        p['ORIGIN_1:'+b]+=q
        p['HISTORY:'+str((s[0],t[0]))]+=q
        p['OVERLAP_WEIGHT:'+str((t[3],t[4]))]+=q
        ow[(t[1],t[5])]+=q
        if t[0]==3:p['BOTH_EXIST']+=q
        if t[0]==3 and t[2]==1:p['BOTH_EXIST_AND_GROUPED']+=q
    p['P_GROUP_GIVEN_BOTH']=(p['BOTH_EXIST_AND_GROUPED']/p['BOTH_EXIST']) if p['BOTH_EXIST'] else None
    mu=sum((v*op[fu][1] for fu,v in ow.items()),np.zeros(2))
    var=sum((v*(op[fu][2]+np.outer(op[fu][1],op[fu][1])) for fu,v in ow.items()),np.zeros((2,2)))-np.outer(mu,mu)
    var=(var+var.T)*.5
    if np.linalg.eigvalsh(var).min()<=0:raise Refusal('O mixture covariance not positive')
    report={'schema':'FFBBP_N29_VARIABLE_JOINT_POSTERIOR_V1','model_id':MODEL_ID,'model_sha256':case['model_sha256'],
        'case_sha256':case['case_sha256'],'evidence_density':evidence,'joint_size':len(joint),
        'one_physical_transition':True,'factor_ledger':ledger,'marginals':dict(sorted(p.items())),
        'operator_mean':mu.tolist(),'operator_covariance':var.tolist(),
        'claim':'SOFT_ONLY','causal_field_attribution':'ABSTAIN',
        'external_physical_source_calibrated':False,
        'posterior_owner':'ONE_SHARED_HGCO_JOINT_INFERENCE',
        'source_law':'NEW_NORMALIZED_CENSORED_POISSON_MARKED_GAUSSIAN_H_C_O_TINY_ONLY'}
    return report,joint


def local_law_mass_checks(lam,H_family=True):
    """Sum outcome masses, having integrated single-return Gaussian density."""
    p0=math.exp(-lam);one=lam*p0;p2=_p2plus(lam)
    a,b=(H_REPORT_ZERO,H_REPORT_NONZERO) if H_family else (C_REPORT_ZERO,C_REPORT_NONZERO)
    missing=(1-a)*p0+(1-b)*(1-p0)
    return missing+a*p0+b*one+b*p2
