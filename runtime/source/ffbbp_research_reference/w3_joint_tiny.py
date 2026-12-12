"""FFBBP W3-TINY-1: complete H/G/A/W/F/eta posterior for a NEW finite world.

This is a deliberately distinct, normalized finite synthetic subfamily. It
uses C05/C06/C07 OPPORTUNITY SEMANTICS, but NOT the original D24R B017 source
model and does not claim the old C05/C06/C07 numerical certificates. Every
physical epoch has one state; co-timed sensors share nuisance and do not
trigger population transitions. No language model mutates posterior or claims.
"""
from __future__ import annotations
from dataclasses import dataclass
from itertools import product
from collections import defaultdict
import hashlib,json,math
from typing import Any

STATUSES={'ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'}
SENSORS={
 'A':{'clutter':0.40,'target':0.77,'bias':0.10,'noise':0.65},
 'B':{'clutter':0.52,'target':0.95,'bias':-0.17,'noise':0.70},
}
REPORT_EMPTY=0.85
REPORT_NONEMPTY=0.90
WEIGHT_VALUE={0:1.,1:0.75,2:1.75}
MODEL_ID='W3-TINY-1-NORMALIZED-2-EPOCH-2-LABELS-2-FIELDS-OVERLAP'
CLAIM='SOFT_ONLY'
State=tuple[int,int,int,int,int,int]  # live mask; field; grouped; W0; W1; nuisance U

class Refusal(ValueError):pass

def canonical_digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()).hexdigest()


def semantic_case_copy(obj):
    # Only sensor ordering within the same physical epoch is nonsemantic.
    result=json.loads(json.dumps(obj,sort_keys=True))
    for ep in result.get('epochs',[]):
        if isinstance(ep.get('opportunities'),list):
            ep['opportunities'].sort(key=lambda o:o.get('sensor',''))
    return result

def source_case_digest(obj):
    return canonical_digest(semantic_case_copy(obj))

def build_case(mode='UNAVAILABLE'):
    if mode not in ('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'):raise Refusal('unknown frozen mode')
    rows=[{'physical_epoch':0,'time':100.0,'opportunities':[
       {'sensor':'A','status':'SCHEDULED_MISSING','marks':[],'raw_origin_id':'raw-A0'},
       {'sensor':'B','status':'ACTIVE','marks':[0.25],'raw_origin_id':'raw-B0'}]},
      {'physical_epoch':1,'time':101.0,'opportunities':[
       {'sensor':'A','status':'ACTIVE','marks':[-0.35],'raw_origin_id':'raw-A1'},
       {'sensor':'B','status':mode,'marks':[],
         'raw_origin_id':None if mode=='UNAVAILABLE' else 'raw-B1'}]}]
    case={'schema':'FFBBP_W3_TINY_FROZEN_SOURCE_CASE_V1','source_class':'SYNTHETIC_TEST_ONLY',
          'model_id':MODEL_ID,'case_id':f'W3_TINY_B1_{mode}',
          'epochs':rows,'derived_proposals':[
             {'proposal_id':'candidate-A1','raw_origin_id':'raw-A1','role':'DERIVED_CANDIDATE_ONLY','not_evidence':True}]}
    case['case_sha256']=source_case_digest(case)
    return case


def check_case(case):
    if not isinstance(case,dict) or set(case)!={'schema','source_class','model_id','case_id','epochs','derived_proposals','case_sha256'}:
        raise Refusal('unsupported whole-case schema')
    if case['schema']!='FFBBP_W3_TINY_FROZEN_SOURCE_CASE_V1' or case['source_class']!='SYNTHETIC_TEST_ONLY' or case['model_id']!=MODEL_ID:
        raise Refusal('unrecognized source / changed physical model')
    supplied=case['case_sha256']
    if type(supplied)!=str or source_case_digest({k:v for k,v in case.items() if k!='case_sha256'})!=supplied:
        raise Refusal('source revision/content digest mismatch')
    eps=case['epochs']
    if type(eps) is not list or len(eps)!=2:raise Refusal('exact two epochs required')
    roots=set();previous=-float('inf');status=[]
    for i,e in enumerate(eps):
        if type(e) is not dict or set(e)!={'physical_epoch','time','opportunities'} or e['physical_epoch']!=i or type(e['time']) not in (float,int) or not math.isfinite(e['time']) or e['time']<=previous:
            raise Refusal('clock / one-physical-epoch ordering failure')
        previous=e['time'];ops=e['opportunities']
        if type(ops) is not list or len(ops)!=2 or {p.get('sensor') for p in ops}!={'A','B'}:
            raise Refusal('exact two source opportunities per epoch')
        row={}
        for p in ops:
            if set(p)!={'sensor','status','marks','raw_origin_id'} or p['status'] not in STATUSES or type(p['marks']) is not list or len(p['marks'])>1:
                raise Refusal('malformed sensor opportunity')
            if p['status']=='UNAVAILABLE':
                if p['raw_origin_id'] is not None or p['marks']:raise Refusal('unscheduled source cannot supply evidence')
            else:
                key=p['raw_origin_id']
                if type(key)!=str or not key or key in roots:raise Refusal('duplicate or missing raw origin')
                roots.add(key)
                if p['status']=='SCHEDULED_MISSING' and p['marks']:raise Refusal('missing scheduled report cannot contain marks')
            if any(type(m) not in (int,float) or not math.isfinite(m) or abs(m)>10 for m in p['marks']):
                raise Refusal('invalid mark measurement')
            row[p['sensor']]=p
        status.append(row)
    if status[0]['A']['status']!='SCHEDULED_MISSING' or status[0]['B']['status']!='ACTIVE' or status[0]['B']['marks']!=[0.25]:raise Refusal('source t0 revised')
    if status[1]['A']['status']!='ACTIVE' or status[1]['A']['marks']!=[-0.35] or status[1]['B']['marks']:raise Refusal('source t1 revised')
    mode=status[1]['B']['status']
    if case['case_id']!=f'W3_TINY_B1_{mode}' or semantic_case_copy(case) != build_case(mode):raise Refusal('new source case not frozen')
    proposals=case['derived_proposals']
    if not isinstance(proposals,list) or len(proposals)!=1 or proposals[0]['raw_origin_id']!='raw-A1' or proposals[0]['role']!='DERIVED_CANDIDATE_ONLY' or proposals[0].get('not_evidence') is not True:
        raise Refusal('derived source origin became an unauthorized independent factor')
    return status


def all_states():
    out=[]
    for mask in range(4):
        choices=[(0,1,2) if mask&(1<<i) else (-1,) for i in range(2)]
        for f in (-1,1):
            for together in ((0,1) if mask==3 else (0,)):
                for w0,w1 in product(*choices):
                    for u in (-1,1):out.append((mask,f,together,w0,w1,u))
    return tuple(out)

STATES=all_states()

def nuisance_prior(u):return {1:.6,-1:.4}[u]

def prior(s):
    mask,f,group,w0,w1,u=s
    pr=(.5 * nuisance_prior(u))
    for i in range(2):pr*=.55 if mask&(1<<i) else .45
    if mask==3:pr*=.30 if group else .70
    for i,w in enumerate((w0,w1)):
        if mask&(1<<i):pr/=3.
        elif w!=-1:return 0.
    return pr


def transition(s,t):
    oldmask,oldf,oldgroup,oldw0,oldw1,oldu=s
    mask,f,group,w0,w1,u=t
    p=.8 if oldf==f else .2
    p*=nuisance_prior(u)
    for i in range(2):
        old=bool(oldmask&(1<<i));new=bool(mask&(1<<i))
        p*= (.8 if new else .2) if old else (.20 if new else .80)
    if mask==3:
        if oldmask==3:p_together=.80 if oldgroup else .25
        else:p_together=.45
        p*=p_together if group else 1-p_together
    elif group:return 0.
    for i,(w,oldw) in enumerate(((w0,oldw0),(w1,oldw1))):
        if mask&(1<<i):
            p*=((.75 if w==oldw else 0.)+.25/3) if oldmask&(1<<i) else 1/3
        elif w!=-1:return 0.
    return p


def gaussian(y,mu,sigma):return math.exp(-.5*((y-mu)/sigma)**2)/(math.sqrt(2*math.pi)*sigma)

def component_rates(s,sensor):
    mask,f,group,w0,w1,u=s
    spec=SENSORS[sensor];nuis=1+.12*u
    clutter=spec['clutter']*nuis
    comp=[('CLUTTER',clutter,gaussian)]
    for i,w in enumerate((w0,w1)):
        if mask&(1<<i):
            r=WEIGHT_VALUE[w]
            rate=spec['target']*nuis*math.exp(.18*f*r+.06*group)
            comp.append((f'ENTITY_{i}',rate,gaussian))
    return comp

def observation_parts(s,op):
    mode=op['status']
    if mode=='UNAVAILABLE':return {'UNOBSERVED':1.0}
    sensor=op['sensor'];spec=SENSORS[sensor];mask,f,group,w0,w1,u=s
    items=component_rates(s,sensor)
    lam=sum(rate for origin,rate,_ in items)
    q0=math.exp(-lam)
    if mode=='SCHEDULED_MISSING':return {'REPORT_MISSING':(1-REPORT_NONEMPTY)+(REPORT_NONEMPTY-REPORT_EMPTY)*q0}
    marks=op['marks']
    if not marks:return {'OBSERVED_EMPTY':REPORT_EMPTY*q0}
    y=marks[0];prob={}
    for origin,rate,_ in items:
        if origin=='CLUTTER':mu=spec['bias']+.04*u;sig=0.90
        else:
            i=int(origin.split('_')[1]);wi=(w0,w1)[i]
            mu=spec['bias']+.35*f*WEIGHT_VALUE[wi]+.04*u;sig=spec['noise']
        prob[origin]=REPORT_NONEMPTY*q0*rate*gaussian(y,mu,sig)
    return prob

def epoch_factor(s,ops):
    # Construct one origin-augmented likelihood factor for all co-timed sensors.
    terms=[('',1.0)]
    for sensor in ('A','B'):
        nxt=[]
        for previous,mass in terms:
            for origin,q in observation_parts(s,ops[sensor]).items():
                nxt.append(((previous+'|' if previous else '')+sensor+':'+origin,mass*q))
        terms=nxt
    return tuple(terms)


def run(case):
    rows=check_case(case)
    eps=[];posterior_mass=defaultdict(float)
    # Different sparse accumulator from oracle: time-0 weights followed by
    # conditional prediction into time-1. Both origins retained in joint keys.
    E0={s:epoch_factor(s,rows[0]) for s in STATES}
    E1={s:epoch_factor(s,rows[1]) for s in STATES}
    priors={s:prior(s) for s in STATES}
    for s,p0 in priors.items():
        if p0==0:continue
        for orig0,l0 in E0[s]:
            mass0=p0*l0
            for t in STATES:
                k=transition(s,t)
                if not k:continue
                mass=mass0*k
                for orig1,l1 in E1[t]:
                    key=(s,t,orig0,orig1)
                    posterior_mass[key]+=mass*l1
    evidence=math.fsum(posterior_mass.values())
    if not 0<evidence<math.inf:raise Refusal('nonpositive or nonfinite source evidence')
    joint={key:mass/evidence for key,mass in posterior_mass.items()}
    if abs(math.fsum(joint.values())-1)>5e-12:raise Refusal('joint posterior normalization failure')
    prob=defaultdict(float)
    for (s,t,a,b),w in joint.items():
        prob['N0:'+str(s[0].bit_count())]+=w
        prob['N1:'+str(t[0].bit_count())]+=w
        prob['F0:'+str(s[1])]+=w;prob['F1:'+str(t[1])]+=w
        prob['C0:'+str(s[2])]+=w;prob['C1:'+str(t[2])]+=w
        prob['U0:'+str(s[5])]+=w;prob['U1:'+str(t[5])]+=w
        prob['H:'+str((s[0],t[0]))]+=w
        prob['W1:'+str((t[3],t[4]))]+=w
        prob['ORIGIN0:'+a]+=w;prob['ORIGIN1:'+b]+=w
        prob['GROUP_AND_FIELD1:'+str((t[2],t[1]))]+=w
    ledger=[{'physical_epoch':i,'raw_ids':sorted(op['raw_origin_id'] for op in rows[i].values() if op['raw_origin_id'] is not None),
             'joint_factor_id':canonical_digest({'case':case['case_sha256'],'epoch':i}),
             'sources_used_once':True,'same_epoch_nuisance_shared':True} for i in (0,1)]
    report={'schema':'FFBBP_W3_TINY_TRUE_JOINT_TRANSACTION_V1','case_id':case['case_id'],'case_sha256':case['case_sha256'],
            'claim':'SOFT_ONLY','decision':'ABSTAIN_FULL_JOINT_GENERALIZATION_AND_OPERATIONAL',
            'source_class':'SYNTHETIC_TEST_ONLY','model_id':MODEL_ID,
            'physical_epochs':2,'physical_transitions':1,'contributing_factors_per_epoch':1,
            'joint_support_entries':len(joint),'likelihood_evidence':evidence,
            'posterior_marginals':dict(sorted(prob.items())),
            'factor_ancestry':ledger,'derived_proposals_ingested_as_likelihood':False,
            'posterior_includes':['physical_entity_history','group_co_membership','overlapping_responses','dynamic_field','nuisance','sensor_mark_origins'],
            'new_B017_model_certificate_or_real_world_inference':False,'full_joint':True,
            'full_joint_under_exact_new_finite_toy_model_only':True}
    return report,joint


def assert_kernels_normalized():
    if not abs(math.fsum(prior(s) for s in STATES)-1)<1e-12:raise Refusal('initial law not normalized')
    for s in STATES:
        mass=math.fsum(transition(s,t) for t in STATES)
        if not abs(mass-1)<1e-12:raise Refusal('transition kernel not normalized')
    return True
