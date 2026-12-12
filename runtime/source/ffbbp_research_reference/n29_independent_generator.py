"""Source-separated N29 synthetic generator; never imports the N29 inference engine.

Samples W3 physical histories by independent W3 chronological probabilities,
then a NEW normalized/censored marked H/C observation model and conditional
linear Gaussian O source. Returns observations and EVALUATOR_ONLY truth separately.
"""
from __future__ import annotations
import hashlib,json,random,math
from ffbbp_research_reference import w3_independent_oracle as w3
from ffbbp_research_reference.n29_independent_variable_oracle import H_SPECS,C_SPECS,VALUES,O_SHIFT

MODEL_ID='FFBBP_N29_HGCO_VARIABLE_OBSERVATION_TINY2_TWO_EPOCH'
MODEL_SHA='3828f5b33cf4200ac88878fd2a84a368654e1c084dcfc1eb90cbf96ff7dbbd55'
SCHEMA='FFBBP_N29_VARIABLE_HGCO_CASE_V1'
SOURCE_CLASS='SYNTHETIC_GENERATED_SOURCE_SEPARATED_ONLY'


def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def _pick(rng,vals,weights):
    x=rng.random()*sum(weights)
    for v,w in zip(vals,weights):
        x-=w
        if x<=0:return v
    return vals[-1]


def _poisson(rng,rate):
    t=0;s=0.
    while True:
        if s>=rate:return t
        s+=rng.expovariate(1.)
        if s<=rate:t+=1
        else:return t


def _origin_rng(rng,components):
    return _pick(rng,components,[q[1] for q in components])


def _build_op(fam,epoch,sen,available,reported,event=None,mark=None,reading=None,exposure=1.0):
    st='UNAVAILABLE' if not available else ('ACTIVE' if reported else 'SCHEDULED_MISSING')
    x={'sensor':sen,'status':st,'raw_origin_id':None if not available else f'raw-{fam}-{epoch}-{sen}'}
    if fam=='O':x['reading']=reading if available and reported else None
    else:
        x.update(event=event if reported else None,mark=mark if reported else None)
        if fam=='C':x['exposure']=exposure if available else 0.
    return x


def _H_draw(rng,state,epoch,sen,available):
    if not available:return _build_op('H',epoch,sen,False,False),{'available':False}
    mask,f,g,w0,w1,u=state;cl,tar,bias,noise=H_SPECS[sen]
    components=[('CLUTTER',cl*(1+.12*u),bias+.04*u,.90)]
    for i,w in enumerate((w0,w1)):
        if mask&(1<<i):
            response=VALUES[w]
            components.append((f'ENTITY_{i}',tar*(1+.12*u)*math.exp(.18*f*response+.06*g),bias+.35*f*response+.04*u,noise))
    rate=sum(q[1] for q in components)
    count=_poisson(rng,rate)
    reported=rng.random() < (.85 if count==0 else .90)
    event=('EMPTY' if count==0 else 'SINGLE' if count==1 else 'OVERFLOW_2PLUS') if reported else None
    mark=None;origin=None
    if reported and count==1:
        selected=_origin_rng(rng,components);origin=selected[0]
        mark=rng.gauss(selected[2],selected[3])
    return _build_op('H',epoch,sen,True,reported,event,mark),{'available':True,'unobserved_count':count,'origin':origin,'reported':reported}


def _C_draw(rng,state,epoch,sen,available,exposure):
    if not available:return _build_op('C',epoch,sen,False,False,exposure=0.),{'available':False}
    _,f,_,_,_,u=state;base,effect,bias,std=C_SPECS[sen]
    rate=exposure*base*math.exp((.35 if f==1 else -.20)*effect+.08*u)
    count=_poisson(rng,rate)
    reported=rng.random() < (.80 if count==0 else .90)
    event=('EMPTY' if count==0 else 'SINGLE' if count==1 else 'OVERFLOW_2PLUS') if reported else None
    mark=rng.gauss(bias+(.35 if f==1 else -.30)+.03*u,std) if reported and count==1 else None
    return _build_op('C',epoch,sen,True,reported,event,mark,exposure=exposure),{'available':True,'unobserved_count':count,'reported':reported}


def generate(index=0,seed=0):
    rng=random.Random(seed)
    states=list(w3.enumerate_states())
    s0=_pick(rng,states,[w3.init(x) for x in states])
    s1=_pick(rng,states,[w3.step(s0,t) for t in states])
    phys=(s0,s1)
    # Availability is exogenous, predeclared by case ordinal, not inferred from hidden state.
    avail_H=((True,True),(True,index%4!=0))
    avail_C=((True,True),(True,index%5!=0))
    H=[];C=[];latent={'H':[],'C':[]}
    for epoch in (0,1):
        rowH=[];rowC=[];truthH={};truthC={}
        for ix,sen in enumerate(('A','B')):
            ho,ht=_H_draw(rng,phys[epoch],epoch,sen,avail_H[epoch][ix])
            exposure=round(.65+((index+epoch+ix)%5)*.25,2)
            co,ct=_C_draw(rng,phys[epoch],epoch,sen,avail_C[epoch][ix],exposure)
            rowH.append(ho);rowC.append(co);truthH[sen]=ht;truthC[sen]=ct
        H.append(rowH);C.append(rowC);latent['H'].append(truthH);latent['C'].append(truthC)
    # A is forced active by the registered O acquisition policy. B follows
    # a separate exogenous availability and Bernoulli dropout observation law.
    x0=.25+math.sqrt(1.2)*rng.gauss(0,1)
    x1=-.5+(.3/math.sqrt(1.2))*(x0-.25)+math.sqrt(.8-.3**2/1.2)*rng.gauss(0,1)
    field,u=s1[1],s1[5];common=.3*rng.gauss(0,1)
    O=[]
    for sen,available in [('A',True),('B',index%3!=0)]:
        active=(sen=='A') or (rng.random()>=.12)
        hvec=(1.,.35) if sen=='A' else (-.2,1.1)
        offset=O_SHIFT[sen][0]*field+O_SHIFT[sen][1]*u
        variance=.12 if sen=='A' else .20
        reading=hvec[0]*x0+hvec[1]*x1+offset+common+math.sqrt(variance)*rng.gauss(0,1)
        O.append(_build_op('O',1,sen,available,active,reading=reading))
    derived=[]
    if H[1][0]['raw_origin_id'] is not None:
        derived=[{'proposal_id':'h_a1_feature','raw_origin_id':'raw-H-1-A','not_evidence':True,'role':'DERIVED_CANDIDATE_ONLY'}]
    case={'schema':SCHEMA,'model_id':MODEL_ID,'model_sha256':MODEL_SHA,
      'source_class':SOURCE_CLASS,'claim':'SOFT_ONLY','physical_times':[100.0,101.0],
      'H':H,'C':C,'O':O,'derived_proposals':derived,
      'claim_admission':'REFERENCE_ONLY_CAUSAL_ACTOR_OPERATIONAL_ABSTAIN'}
    case['case_sha256']=digest(case)
    truth={'schema':'FFBBP_N29_EVALUATOR_ONLY_GENERATOR_TRUTH_V1',
      'case_sha256':case['case_sha256'],'generator_seed':seed,'generator_index':index,
      's0':list(s0),'s1':list(s1),'O_X':[x0,x1],
      'measurement_generation':latent,
      'no_inference_access':True,'synthetic_only':True}
    return case,truth
