"""D24BA independent source-pinned mathematical reviewer.

No imports from producer, W3/W4 inference backends, or revisioned owner.
Separate state enumeration, direct Poisson/mark arithmetic, hand-coded 2x2
Gaussian marginal and conditional moments, reverse-order path enumeration.
All numeric agreements are FINITE precision diagnostics, not rigorous intervals.
"""
from __future__ import annotations
import copy,hashlib,json,math,sys
from itertools import product
from pathlib import Path

EXPECTED={
'HG':{'ACTIVE':'479dce2fa245975267a41f85ef87478c2802e2843468dd07f8ac766cb9e0b82c',
'SCHEDULED_MISSING':'3d893141cc4de19c272280fe2d85dcc1ae2dae4557e4f2e54f169e87e019d80e',
'UNAVAILABLE':'38259baf77b6493d06aa9820d2b0ba8a9b8ad32e15636065d21e6a5ea55781d1'},
'C':{'ACTIVE':'0a5a69038beac3f064623c35964339a5e00cb91e698618a7f5f1aa24c41e13aa',
'SCHEDULED_MISSING':'a03ba906f4c5f2d4608d115d5d622690e44ca3e1129d2369ba3c9b8bb8bfb1a9',
'UNAVAILABLE':'42fcd932401eb5d06c4e504eda51378300b7bca8071e3dc085ac78bd8bb73df7'},
'O':{'ACTIVE':'40b84ac1fc8cad5f38f5654f9ac01fbc6902e1ebcb048ad9d19c7276d7be7661',
'SCHEDULED_MISSING':'65ae2d19256e0504c5ba90cfb5b1c982a32cef05a2dfc92296b15b812c703724',
'UNAVAILABLE':'94a9f3ec1fbe2602ad5f6b687979648e9ac892fcd76c0db45700668532b00822'}}
MODEL='FFBBP_D24BA_W3_W4_CONDITIONAL_FINITE_GAUSSIAN_JOINT_V1'

class Refusal(ValueError):pass

def stable(o):return json.dumps(o,sort_keys=True,allow_nan=False,separators=(',',':'))

def digest(x):return hashlib.sha256(stable(x).encode()).hexdigest()

def certified_source(bundle):
    if type(bundle)!=dict or set(bundle)!=set(EXPECTED):raise Refusal('missing family')
    modes={}
    for family,item in bundle.items():
        if type(item)!=dict:raise Refusal('invalid source')
        if family=='HG':
            key='case_sha256';mode=next(p['status'] for p in item['epochs'][1]['opportunities'] if p['sensor']=='B')
            # W3 canonicalization ignores sensor order in the same epoch.
            original=copy.deepcopy({k:v for k,v in item.items() if k!=key})
            for e in original['epochs']:e['opportunities'].sort(key=lambda z:z['sensor'])
        elif family=='C':
            key='source_sha256';mode=next(p['status'] for p in item['epochs'][1]['opportunities'] if p['sensor']=='B')
            original={k:v for k,v in item.items() if k!=key}
        else:
            key='source_sha256';mode=next(p['status'] for p in item['opportunities'] if p['sensor']=='B')
            original={k:v for k,v in item.items() if k!=key}
        if mode not in EXPECTED[family] or item[key]!=EXPECTED[family][mode] or digest(original)!=item[key]:
            raise Refusal('independent known-source/hash/role refusal')
        modes[family]=mode
    return modes

# W3 finite state and origin laws from native W3 specification.
SPEC_HG={'A':(.40,.77,.10,.65),'B':(.52,.95,-.17,.70)}
GAIN={0:1.,1:.75,2:1.75}
SPEC_C={'A':(.6,.9,.25,.55),'B':(.38,1.15,-.18,.7)}

def states():
    # Independently enumerate legal partial presence, nonexclusive membership
    # and group states rather than relying on W3.STATES.
    for m in range(4):
        for f in (1,-1):
            for g in (1,0) if m==3 else (0,):
                opts0=(0,1,2) if m&1 else (-1,)
                opts1=(0,1,2) if m&2 else (-1,)
                for w1 in opts1:
                    for w0 in opts0:
                        for u in (1,-1):yield (m,f,g,w0,w1,u)
STATES=tuple(states())
assert len(STATES)==100

def prior(s):
    mask,f,g,a,b,u=s
    value=.5*(.6 if u==1 else .4)
    for k in (0,1):value*= .55 if mask&(1<<k) else .45
    if mask==3:value*=.3 if g else .7
    for k,w in enumerate((a,b)):
        if mask&(1<<k):value/=3
        elif w!=-1:raise AssertionError('invalid state')
    return value

def transition(a,b):
    m,f,g,w0,w1,u=a; n,h,j,q0,q1,v=b
    value=(.8 if f==h else .2)*(.6 if v==1 else .4)
    for k in (0,1):
        old=bool(m&(1<<k));new=bool(n&(1<<k))
        value*= ((.8 if new else .2) if old else (.2 if new else .8))
    if n==3:
        grouped=.8 if (m==3 and g) else (.25 if m==3 else .45)
        value*=grouped if j else (1-grouped)
    for k,(wk,prev) in enumerate(((q0,w0),(q1,w1))):
        if n&(1<<k):
            value*=((.75 if wk==prev else 0.)+(.25/3)) if m&(1<<k) else 1/3
        elif wk!=-1:raise AssertionError('bad state')
    return value

def gaussian(y,mean,std):return math.exp(-((y-mean)/std)**2/2)/(math.sqrt(2*math.pi)*std)

def hg_likelihood(s,row):
    mask,f,g,a,b,u=s
    value=1.
    for sensor in ('B','A'):
        p=next(x for x in row['opportunities'] if x['sensor']==sensor)
        status=p['status']
        if status=='UNAVAILABLE':continue
        clutter,target,bias,noise=SPEC_HG[sensor]
        nuis=1+.12*u
        rates=[(None,clutter*nuis)]
        for k,w in enumerate((a,b)):
            if mask&(1<<k):rates.append((k,target*nuis*math.exp(.18*f*GAIN[w]+.06*g)))
        lam=sum(q for _,q in rates)
        empty=math.exp(-lam)
        if status=='SCHEDULED_MISSING':value*=.1+.05*empty
        elif p['marks']:
            y=p['marks'][0]
            terms=[]
            for k,rate in rates:
                mu=(bias+.04*u) if k is None else (bias+.35*f*GAIN[(a,b)[k]]+.04*u)
                sd=.9 if k is None else noise
                terms.append(rate*gaussian(y,mu,sd))
            value*=.9*empty*sum(terms)
        else:value*=.85*empty
    return value

def c_likelihood(s,row):
    f,u=s[1],s[5]
    factor=1.
    for sensor in ('B','A'):
        p=next(x for x in row['opportunities'] if x['sensor']==sensor)
        if p['status']=='UNAVAILABLE':continue
        base,effect,bias,sd=SPEC_C[sensor]
        lam=p['exposure']*base*math.exp(((.35 if f==1 else -.20)*effect)+.08*u)
        null=math.exp(-lam)
        if p['status']=='SCHEDULED_MISSING':term=.1+.1*null
        else:
            n=p['count']
            m=bias+(.35 if f==1 else -.30)+.03*u
            term=(.8 if n==0 else .9)*null*(lam**n)/math.factorial(n)
            for y in p['marks']:term*=gaussian(y,m,sd)
        factor*=term
    return factor

# Separate 2x2 analytical matrix routines; no numpy or W4 posterior import.
def inverse2(A):
    a,b=A[0];c,d=A[1];det=a*d-b*c
    if det<=0:raise Refusal('nonpositive covariance')
    return [[d/det,-b/det],[-c/det,a/det]],det

def matvec(A,x):return [sum(a*b for a,b in zip(row,x)) for row in A]

def dot(a,b):return sum(x*y for x,y in zip(a,b))

def mm(A,B):return [[sum(A[i][k]*B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]

def transpose(A):return list(map(list,zip(*A)))

def o_conditional(field,group,ocase):
    mean=[.25+.2*field,-.5+.1*field+.07*group]
    P=[[1.2,.3],[.3,.8]]
    row=ocase['opportunities'];active=[v for v in row if v['status']=='ACTIVE']
    H={'A':[1.,.35],'B':[-.2,1.1]};noise={'A':.12,'B':.20}
    R=[[noise[p['sensor']] if i==j else 0. for j,_ in enumerate(active)] for i,p in enumerate(active)]
    for i in range(len(active)):
        for j in range(len(active)):R[i][j]+=.09
    AA=[H[p['sensor']] for p in active];yy=[p['reading'] for p in active]
    S=mm(mm(AA,P),transpose(AA))
    for i in range(len(yy)):
        for j in range(len(yy)):S[i][j]+=R[i][j]
    if len(yy)==1:
        inv=[[1/S[0][0]]];det=S[0][0]
    else:inv,det=inverse2(S)
    innovation=[a-b for a,b in zip(yy,matvec(AA,mean))]
    q=dot(innovation,matvec(inv,innovation))
    report=1.
    for p in row:
        report*=1 if p['status']=='UNAVAILABLE' else (.12 if p['status']=='SCHEDULED_MISSING' else .88)
    evidence=report*math.exp(-q/2)/math.sqrt((2*math.pi)**len(yy)*det)
    if evidence<=0:raise Refusal('nonpositive normal evidence')
    gain=mm(mm(P,transpose(AA)),inv)
    correction=matvec(gain,innovation)
    mu=[a+b for a,b in zip(mean,correction)]
    khp=mm(gain,mm(AA,P))
    cov=[[P[i][j]-khp[i][j] for j in range(2)] for i in range(2)]
    return evidence,mu,cov

def review(bundle,expected=None):
    modes=certified_source(bundle)
    hrows=bundle['HG']['epochs'];crows=bundle['C']['epochs'];ocase=bundle['O']
    gauss={(f,g):o_conditional(f,g,ocase) for f in (-1,1) for g in (0,1)}
    l0={s:hg_likelihood(s,hrows[0])*c_likelihood(s,crows[0]) for s in STATES}
    l1={s:hg_likelihood(s,hrows[1])*c_likelihood(s,crows[1]) for s in STATES}
    # Structurally distinct reverse-order enumeration: iterate terminal states
    # first; do not use precomputed producer transition tables or path engine.
    pairs={}
    for s1 in STATES:
        R=gauss[(s1[1],s1[2])][0]*l1[s1]
        for s0 in STATES:
            val=prior(s0)*l0[s0]*transition(s0,s1)*R
            if val>0:pairs[(s0,s1)]=val
    evidence=math.fsum(pairs.values());p={k:v/evidence for k,v in pairs.items()}
    summaries={
        'F1_HIGH':lambda a,b:b[1]==1,'GROUP1_TOGETHER':lambda a,b:b[2]==1,
        'N1_0':lambda a,b:b[0].bit_count()==0,'N1_1':lambda a,b:b[0].bit_count()==1,
        'N1_2':lambda a,b:b[0].bit_count()==2,'BOTH_LIVE_GROUPED':lambda a,b:b[0]==3 and b[2]==1,
        'U1_POSITIVE':lambda a,b:b[5]==1,
        'SURVIVOR_0':lambda a,b:bool((a[0]&b[0])&1),
        'SURVIVOR_1':lambda a,b:bool((a[0]&b[0])&2),
    }
    marg={k:math.fsum(prob for (a,b),prob in p.items() if fn(a,b)) for k,fn in summaries.items()}
    weighted_mass={(f,g):math.fsum(q for (_,s1),q in p.items() if (s1[1],s1[2])==(f,g)) for f,g in gauss}
    mu=[sum(prob*gauss[k][1][i] for k,prob in weighted_mass.items()) for i in (0,1)]
    cov=[[sum(prob*(gauss[k][2][i][j]+(gauss[k][1][i]-mu[i])*(gauss[k][1][j]-mu[j]))
              for k,prob in weighted_mass.items()) for j in (0,1)] for i in (0,1)]
    report={'schema':'FFBBP_D24BA_INDEPENDENT_NONBACKEND_REVIEW_V1','case_modes':modes,
         'evidence_density':evidence,'state_path_support':len(p),
         'posterior_marginals':marg,'X_posterior_mean':mu,'X_posterior_covariance':cov,
         'probabilities_sum':math.fsum(p.values()),'claim':'PRIVATE_SOFT_ONLY_SYNTHETIC_NOT_OPERATIONAL'}
    if expected is not None:
        if expected['schema']!='FFBBP_D24BA_NATIVE_HGCO_JOINT_WITNESS_V1' or expected['model']!=MODEL:
            raise Refusal('unsupported stronger producer claim or model')
        checks=[('evidence',evidence,expected['evidence_density']),
                ('support',len(p),expected['path_support']),
                ('normalization',math.fsum(p.values()),expected['full_joint_discrete_sum'])]
        for k,v in marg.items():checks.append(('marginal '+k,v,expected['posterior_marginals'][k]))
        for i in (0,1):
            checks.append((f'mean_{i}',mu[i],expected['X_posterior_mean'][i]))
            for j in (0,1):checks.append((f'cov_{i}_{j}',cov[i][j],expected['X_posterior_covariance'][i][j]))
        for name,a,b in checks:
            if not math.isclose(a,b,abs_tol=3e-11,rel_tol=3e-10):raise Refusal('independent posterior disagreement: '+name)
        if expected['claim']!='PRIVATE_SOFT_ONLY_SYNTHETIC_NOT_OPERATIONAL' or expected['general_HGCO_or_empirical_operational_authority'] is not False:
            raise Refusal('scientific claim cannot be promoted')
        if expected['family_source_hashes']!={k:bundle[k]['case_sha256' if k=='HG' else 'source_sha256'] for k in EXPECTED}:
            raise Refusal('source revision digest altered')
    return report

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: verify_d24ba_independent.py WITNESS.json')
    record=json.loads(Path(sys.argv[1]).read_text())
    if record.get('schema')!='FFBBP_D24BA_FROZEN_WITNESS_ENVELOPE_V1':raise SystemExit('wrong envelope')
    out=[]
    for scenario in record['scenarios']:
        out.append(review(scenario['bundle'],scenario['producer']))
    print(stable({'status':'PASS_SCOPED_ONLY','reviews':out,'scenario_count':len(out)}))
