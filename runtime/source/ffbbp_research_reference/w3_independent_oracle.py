"""W3-TINY-1 independent brute-force *joint* posterior oracle.

No imports from or calls to the implementation module. It separately enumerates
all latent/physical histories, field/nuisance paths, dynamic groups, response
weights and observation origins. Model formulas and case data are documented
in the W3 protocol. FLOATING exact finite-sum reference, not formal proof.
"""
import math,itertools
from collections import defaultdict

RESPONSE={0:(1,0),1:(0,1),2:(1,1)}
SOURCE={'A':(.4,.77,.1,.65),'B':(.52,.95,-.17,.70)}


def enumerate_states():
    for live in (0,1,2,3):
        for field in (-1,1):
            groups=(0,1) if live==3 else (0,)
            for group in groups:
                for w0 in ((0,1,2) if live&1 else (-1,)):
                    for w1 in ((0,1,2) if live&2 else (-1,)):
                        for nuisance in (-1,1):
                            yield live,field,group,w0,w1,nuisance


def init(x):
    live,field,group,w0,w1,u=x
    pr=(.6 if u==1 else .4)*.5
    pr*=(.55 if live&1 else .45)*(.55 if live&2 else .45)
    if live==3:pr*=.3 if group==1 else .7
    if live&1:pr/=3
    if live&2:pr/=3
    return pr


def step(a,b):
    l,f,g,w0,w1,u=a;ll,ff,gg,ww0,ww1,uu=b
    p=(.8 if ff==f else .2)*(.6 if uu==1 else .4)
    for ix in range(2):
        previous=(l>>ix)&1
        next_=(ll>>ix)&1
        if previous:p*=.8 if next_ else .2
        else:p*=.2 if next_ else .8
    if ll==3:
        q=(.8 if g else .25) if l==3 else .45
        p*=q if gg else 1-q
    for ix,(oldw,neww) in enumerate(((w0,ww0),(w1,ww1))):
        if (ll>>ix)&1:
            p*= ((.75 if oldw==neww else 0)+.25/3) if (l>>ix)&1 else 1/3
    return p


def phi(y,mean,std):
    z=(y-mean)/std
    return math.exp(-z*z/2)/(std*math.sqrt(2*math.pi))


def likelihood_with_origin(x,op):
    live,f,grp,w0,w1,u=x
    if op['status']=='UNAVAILABLE':return [('UNOBSERVED',1.)]
    clutter_rate,entity_rate,bias,std=SOURCE[op['sensor']]
    common=1+.12*u
    clutter=clutter_rate*common
    targets=[]
    for ix,w in enumerate((w0,w1)):
        if live>>ix&1:
            importance=sum(RESPONSE[w][j]*v for j,v in enumerate((1.,.75)))
            rate=entity_rate*common*math.exp(.18*f*importance+.06*grp)
            targets.append((ix,rate,importance))
    no_return=math.exp(-(clutter+sum(t[1] for t in targets)))
    if op['status']=='SCHEDULED_MISSING':
        return [('REPORT_MISSING',.1+.05*no_return)]
    if len(op['marks'])==0:
        return [('OBSERVED_EMPTY',.85*no_return)]
    y=op['marks'][0]
    out=[('CLUTTER',.9*no_return*clutter*phi(y,bias+.04*u,.9))]
    for i,rate,importance in targets:
        out.append((f'ENTITY_{i}',.9*no_return*rate*phi(y,bias+.35*f*importance+.04*u,std)))
    return out


def timed_factor(x,opps):
    possibilities=[('',1.)]
    # Deliberately iterate the independent oracle in reverse sensor order.
    # Canonicalize the origin tuple for comparison to forward source owner.
    partial=[]
    for sensor in ('B','A'):
        op=next(q for q in opps if q['sensor']==sensor)
        if not partial:
            partial=[({sensor:o},m) for o,m in likelihood_with_origin(x,op)]
        else:
            nxt=[]
            for prev,mass in partial:
                for origin,p in likelihood_with_origin(x,op):
                    obj=dict(prev);obj[sensor]=origin
                    nxt.append((obj,mass*p))
            partial=nxt
    return [('A:'+v['A']+'|B:'+v['B'],p) for v,p in partial]


def exhaustive_joint(case):
    levels=list(enumerate_states())
    terms=defaultdict(float)
    for old in levels:
        p0=init(old)
        for new in levels:
            pt=p0*step(old,new)
            if pt==0:continue
            for origin0,obs0 in timed_factor(old,case['epochs'][0]['opportunities']):
                for origin1,obs1 in timed_factor(new,case['epochs'][1]['opportunities']):
                    terms[(old,new,origin0,origin1)]+=pt*obs0*obs1
    norm=math.fsum(terms.values())
    assert norm>0 and math.isfinite(norm)
    return norm,{k:w/norm for k,w in terms.items()}
