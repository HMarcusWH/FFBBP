"""Independent reference B: physical-path enumeration + multiset convolution.

No imports of Reference A likelihood, assignment, or filtering. Clutter is
Poisson-counting by discrete mark. Target-generated counts are convolved with
clutter via a mark-count DP, not injection of object labels into record slots.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import product
from math import factorial, exp, log
from .model import ABSENT, ModelError, prob, validate_opportunities


def multiset_probability_and_origins(world,sen,marks,h,z,xs):
    counts=Counter(marks)
    alphabet=tuple(sen.clutter)
    desired=tuple(counts.get(k,0) for k in alphabet)
    active=tuple((lab,x) for lab,x in zip(world.labels,xs) if x!=ABSENT)
    # DP state stores (produced mark count vector, labelled origin events).
    # Event choices carry no record ID; duplicate marks receive equal marginals.
    dp={(tuple(0 for _ in alphabet),()):F(1)}
    for lab,x in active:
        ndp=defaultdict(lambda:F(0))
        if sen.extended is None:
            d=prob(sen.detect[h,z,x])
            choices=[((),1-d)]+[((k,),d*prob(sen.emission[h,z,x,k])) for k in alphabet]
        else:
            choices=[(marks,prob(p)) for (hh,zz,xx,marks),p in sen.extended.items() if (hh,zz,xx)==(h,z,x)]
        for (ct,events),v in dp.items():
            for returned,p in choices:
                rc=Counter(returned)
                nt=tuple(n+rc.get(k,0) for n,k in zip(ct,alphabet))
                if any(n>cap for n,cap in zip(nt,desired)):continue
                ndp[(nt,events+((lab,returned),))]+=v*p
        dp=dict(ndp)
    total=F(0);event_weights=defaultdict(lambda:F(0))
    for (ct,events),p in dp.items():
        left=[n-m for n,m in zip(desired,ct)]
        if any(n<0 for n in left): continue
        clutter=F(1)
        for k,n in zip(alphabet,left):
            clutter*=prob(sen.clutter[k])**n/factorial(n)
        w=p*clutter
        total+=w
        for lab,returned in events:
            if not returned:
                event_weights[(lab,None)]+=w
            else:
                for k in returned:event_weights[(lab,k)]+=w
    return total,dict(event_weights)


def sensor_factor_b(world,sen,opp,h,z,xs):
    if opp.status=='unavailable': return F(1)
    missing=prob(sen.missing[h,z])
    if opp.status=='scheduled_missing': return missing
    v,_=multiset_probability_and_origins(world,sen,opp.marks,h,z,xs)
    return (1-missing)*v


def scan_factor_b(world,epoch,state):
    h,xs=state
    ans=F(0)
    for z,pz in world.nuisance_prior.items():
        p=prob(pz)
        for opp in epoch:
            p*=sensor_factor_b(world,world.sensor(opp.sensor),opp,h,z,xs)
        ans+=p
    return ans


def solve_b(world,epochs):
    world.validate();validate_opportunities(world,epochs)
    states=world.states()
    scan=[{s:scan_factor_b(world,e,s) for s in states} for e in epochs]
    path_weights={}
    # Direct complete physical-history sum with no filtering recursion.
    for path in product(states,repeat=len(epochs)):
        w=world.initial_probability(path[0])
        for i in range(1,len(path)):
            w*=world.transition_probability(path[i-1],path[i])
        for i,state in enumerate(path):
            w*=scan[i][state]
        if w: path_weights[path]=w
    Z=sum(path_weights.values(),F(0))
    if Z<=0: raise ModelError('ZERO_EVIDENCE_REFUSE')
    paths={k:w/Z for k,w in path_weights.items()}
    smooth=[]
    for t in range(len(epochs)):
        marginal=defaultdict(lambda:F(0))
        for p,w in paths.items(): marginal[p[t]]+=w
        smooth.append(dict(marginal))
    vr=sum((sum(map(prob,world.sensor(o.sensor).clutter.values())) for epoch in epochs for o in epoch if o.status=='observed'),F(0))
    return dict(evidence_poly=Z,void_rate=vr,evidence_float=float(Z)*exp(-float(vr)),
                log_evidence=log(float(Z))-float(vr),smoothed=smooth,paths=paths)


def origin_marginals_b(world,epochs,solution):
    out=[]
    for t,epoch in enumerate(epochs):
        entries=defaultdict(lambda:F(0))
        for opp in epoch:
            if opp.status!='observed': continue
            sen=world.sensor(opp.sensor)
            for lab in world.labels:
                entries[('miss',opp.sensor,lab)]=F(0)
                for j in range(len(opp.marks)):
                    entries[('assigned',opp.sensor,lab,j)]=F(0)
            for j in range(len(opp.marks)): entries[('clutter',opp.sensor,j)]=F(0)
        for state,sp in solution['smoothed'][t].items():
            h,xs=state
            total=scan_factor_b(world,epoch,state)
            if total==0: continue
            for z,pz in world.nuisance_prior.items():
                fac={};details={};joint=prob(pz)
                for opp in epoch:
                    sen=world.sensor(opp.sensor)
                    fac[opp.sensor]=sensor_factor_b(world,sen,opp,h,z,xs)
                    joint*=fac[opp.sensor]
                    if opp.status=='observed':
                        details[opp.sensor]=multiset_probability_and_origins(world,sen,opp.marks,h,z,xs)
                wstate=sp*joint/total
                if not wstate: continue
                for opp in epoch:
                    if opp.status!='observed':continue
                    likelihood,events=details[opp.sensor]
                    if likelihood==0: continue
                    for lab,x in zip(world.labels,xs):
                        if x==ABSENT: continue
                        entries[('miss',opp.sensor,lab)]+=wstate*events.get((lab,None),F(0))/likelihood
                        # A duplicated mark is not a distinguishable physical observation.
                        for j,k in enumerate(opp.marks):
                            n=opp.marks.count(k)
                            entries[('assigned',opp.sensor,lab,j)]+=wstate*events.get((lab,k),F(0))/likelihood/n
                    for j,k in enumerate(opp.marks):
                        assigned=sum((events.get((lab,k),F(0))/likelihood/opp.marks.count(k)
                                      for lab in world.labels),F(0))
                        entries[('clutter',opp.sensor,j)]+=wstate*(1-assigned)
        out.append(dict(entries))
    return out
