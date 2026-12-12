"""Independent finite exact E4 joint *smoothing* reference for B020 tests.

This references only independent E4 enumeration/PGF, not B020's approximate
backward code, genealogies, model.transition_events or model.epoch_likelihood.
No general PMBM theorem or continuous-field error certificate is asserted.
"""
from __future__ import annotations

from collections import defaultdict
import math

from .common import Refusal, BudgetExceeded, NumericInconclusive
from .interacting_group_reference import (independent_transition_events,
                                          independent_epoch_likelihood)


def exact_forward_backward(model,epochs,*,max_states=800,max_terms=600000):
    if not epochs or model.n>3:raise Refusal('B020 independent exact reference only 1..3 slots')
    beliefs=[];evidence=0.;used=0
    cache={}
    def arcs(old):
        nonlocal used
        if old not in cache:
            d=independent_transition_events(model,old)
            used+=len(d)
            if used>max_terms:raise BudgetExceeded('B020 reference transition budget')
            cache[old]=d
        return cache[old]
    for t,epoch in enumerate(epochs):
        if epoch.epoch!=t:raise Refusal('reference scan sequence malformed')
        predicted=defaultdict(float)
        priors=((None,1.),) if t==0 else tuple(beliefs[-1].items())
        for old,p_old in priors:
            for (new,event),p in arcs(old).items():predicted[new]+=p_old*p
        if len(predicted)>max_states:raise BudgetExceeded('reference state cloud too large')
        observed={s:p*independent_epoch_likelihood(model,s,epoch) for s,p in predicted.items()}
        z=math.fsum(observed.values())
        if z<=0:raise NumericInconclusive('reference observed probability zero')
        beliefs.append({s:p/z for s,p in observed.items() if p>0})
        evidence+=math.log(z)
    backward=[None]*len(epochs);events=[None]*len(epochs)
    backward[-1]=dict(beliefs[-1])
    for t in range(len(epochs)-2,-1,-1):
        d=defaultdict(float);label=defaultdict(float)
        for nxt,post in backward[t+1].items():
            denom=0.;connection=[]
            for old,p in beliefs[t].items():
                ev={tag:p*k for (s,tag),k in arcs(old).items() if s==nxt}
                mass=math.fsum(ev.values())
                denom+=mass
                if mass:connection.append((old,mass,ev))
            if denom<=0:raise NumericInconclusive('reference backward support zero')
            for old,mass,ev in connection:
                d[old]+=post*mass/denom
                for tag,w in ev.items():label[tag]+=post*w/denom
        total=math.fsum(d.values());backward[t]={s:p/total for s,p in d.items()}
        total=math.fsum(label.values());events[t+1]={k:p/total for k,p in label.items()}
    init=defaultdict(float)
    for s,prob in backward[0].items():
        choices={tag:w for (nxt,tag),w in arcs(None).items() if nxt==s}
        z=math.fsum(choices.values())
        if z<=0:raise NumericInconclusive('reference initial event zero support')
        for tag,p in choices.items():init[tag]+=prob*p/z
    events[0]=dict(init)
    for t in range(len(epochs)):
        if abs(math.fsum(backward[t].values())-1)>1e-9 or abs(math.fsum(events[t].values())-1)>1e-9:
            raise NumericInconclusive('independent reference invalid normalization')
    return {'states':backward,'events':events,'filters':beliefs,
            'log_evidence':evidence,'transition_terms':used}


def exhaustive_full_history(model,epochs,*,max_paths=150000):
    """Truly brute history enumeration; only feasible for extremely tiny worlds."""
    if not epochs or model.n>3:raise Refusal('full history exact reference out of scope')
    paths=[((),(),1.)]
    for t,epoch in enumerate(epochs):
        if epoch.epoch!=t:raise Refusal('nonconsecutive input')
        out=[]
        for history,events,prefix_mass in paths:
            old=history[-1] if history else None
            for (nxt,label),prob in independent_transition_events(model,old).items():
                mass=prefix_mass*prob*independent_epoch_likelihood(model,nxt,epoch)
                if mass>0:out.append((history+(nxt,),events+(label,),mass))
                if len(out)>max_paths:raise BudgetExceeded('independent brute paths budget')
        paths=out
    z=math.fsum(p for _,_,p in paths)
    if z<=0:raise NumericInconclusive('no positive full paths')
    states=[defaultdict(float) for _ in epochs];events=[defaultdict(float) for _ in epochs]
    for history,labels,p in paths:
        for t in range(len(epochs)):
            states[t][history[t]]+=p/z;events[t][labels[t]]+=p/z
    return {'states':[dict(x) for x in states], 'events':[dict(x) for x in events],
            'log_evidence':math.log(z),'history_paths':len(paths)}
