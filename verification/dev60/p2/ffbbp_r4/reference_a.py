"""Reference A: record-index injection + forward/backward exact-rational messages.

The stored rational likelihood excludes the *state-independent* Poisson void
multiplier exp(-sum observed clutter rates); it is restored for evidence reports.
No global approximation claims. No PMBM filtering closure is claimed.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import product,combinations
from math import factorial, exp, log
from .model import ABSENT, ModelError, prob, validate_opportunities


def assignment_terms(world,sensor,marks,h,z,xs):
    """Yield (assignment per active label, rational unnormalized contribution)."""
    active = [(lab,x) for lab,x in zip(world.labels,xs) if x!=ABSENT]
    # Repeated recorded marks are distinguished only inside the enumeration;
    # division by multiplicity factorial gives the multiset measure.
    repeated=Counter(marks)
    count_den=1
    for n in repeated.values(): count_den *= factorial(n)
    if sensor.extended is None:
        options=(None,)+tuple(range(len(marks)))
        for decisions in product(options,repeat=len(active)):
            occupied=[j for j in decisions if j is not None]
            if len(occupied)!=len(set(occupied)):continue
            w=F(1)
            for ((lab,x),j) in zip(active,decisions):
                d=prob(sensor.detect[h,z,x])
                w *= (1-d) if j is None else d*prob(sensor.emission[h,z,x,marks[j]])
            for j,k in enumerate(marks):
                if j not in occupied:w*=prob(sensor.clutter[k])
            w/=count_den
            if w:yield dict(zip((lab for lab,_ in active),decisions)),w
    else:
        subsets=tuple(c for r in range(min(2,len(marks))+1) for c in combinations(range(len(marks)),r))
        for decisions in product(subsets,repeat=len(active)):
            selected=[j for indices in decisions for j in indices]
            if len(selected)!=len(set(selected)):continue
            w=F(1)
            for ((lab,x),idx) in zip(active,decisions):
                returned=tuple(sorted(marks[j] for j in idx))
                pw=prob(sensor.extended.get((h,z,x,returned),F(0)))
                multiplicity=1
                for n in Counter(returned).values():multiplicity*=factorial(n)
                w*=pw*multiplicity
            for j,k in enumerate(marks):
                if j not in selected:w*=prob(sensor.clutter[k])
            w/=count_den
            if w:yield dict(zip((lab for lab,_ in active),decisions)),w


def sensor_factor(world,sensor,opp,h,z,xs):
    if opp.status=='unavailable': return F(1)
    miss=prob(sensor.missing[h,z])
    if opp.status=='scheduled_missing': return miss
    return (1-miss)*sum((v for _,v in assignment_terms(world,sensor,opp.marks,h,z,xs)),F(0))


def observation_factor(world,epoch,state):
    h,xs=state
    out=F(0)
    for z,pz in world.nuisance_prior.items():
        factor=prob(pz)
        for opp in epoch: factor *= sensor_factor(world,world.sensor(opp.sensor),opp,h,z,xs)
        out += factor
    return out


def _normalize(values):
    z=sum(values.values(),F(0))
    if z<=0: raise ModelError('ZERO_EVIDENCE_REFUSE')
    return {k:v/z for k,v in values.items() if v}


def solve_a(world,epochs):
    world.validate(); validate_opportunities(world,epochs)
    states=world.states()
    obs=[{s:observation_factor(world,e,s) for s in states} for e in epochs]
    initial={s:world.initial_probability(s) for s in states}
    alpha=[]; predictive=[]
    for t in range(len(epochs)):
        prior=initial if t==0 else {
            b:sum((alpha[t-1].get(a,F(0))*world.transition_probability(a,b) for a in states),F(0)) for b in states}
        predictive.append(prior)
        alpha.append({s:prior[s]*obs[t][s] for s in states})
    evidence_poly=sum(alpha[-1].values(),F(0))
    if evidence_poly<=0: raise ModelError('ZERO_EVIDENCE_REFUSE')
    beta=[None]*len(epochs)
    beta[-1]={s:F(1) for s in states}
    for t in range(len(epochs)-2,-1,-1):
        beta[t]={a:sum((world.transition_probability(a,b)*obs[t+1][b]*beta[t+1][b] for b in states),F(0)) for a in states}
    smoothed=[_normalize({s:alpha[t][s]*beta[t][s] for s in states}) for t in range(len(epochs))]
    filtered=[_normalize(a) for a in alpha]
    # FFBS path reconstruction; no enumerated observation-origin histories here.
    paths={(s,):p for s,p in smoothed[-1].items()}
    for t in range(len(epochs)-2,-1,-1):
        nxt=defaultdict(lambda:F(0))
        for suffix,posterior in paths.items():
            b=suffix[0]; pred=predictive[t+1][b]
            if pred<=0: continue
            for a in states:
                joint=alpha[t][a]*world.transition_probability(a,b)
                if joint: nxt[(a,)+suffix] += posterior*joint/pred
        paths=dict(nxt)
    assert sum(paths.values(),F(0))==1
    # Joint posterior probability for each complete physical state path.
    void_rate=sum((sum(map(prob,world.sensor(o.sensor).clutter.values())) for e in epochs for o in e if o.status=='observed'),F(0))
    return dict(evidence_poly=evidence_poly,void_rate=void_rate,evidence_float=float(evidence_poly)*exp(-float(void_rate)),
                log_evidence=log(float(evidence_poly))-float(void_rate),filtered=filtered,smoothed=smoothed,paths=paths)


def origin_marginals_a(world,epochs,solution):
    """Per observed record/label *and* miss posterior; integrates common z once."""
    out=[]
    for t,epoch in enumerate(epochs):
        entries={}
        for opp in epoch:
            if opp.status!='observed': continue
            sen=world.sensor(opp.sensor)
            for lab in world.labels:
                entries[('miss',opp.sensor,lab)]=F(0)
                for j in range(len(opp.marks)):
                    entries[('assigned',opp.sensor,lab,j)]=F(0)
            for j in range(len(opp.marks)):
                entries[('clutter',opp.sensor,j)]=F(0)
        for state,sp in solution['smoothed'][t].items():
            h,xs=state
            for z,pz in world.nuisance_prior.items():
                norms={}; factors={}
                for opp in epoch:
                    sen=world.sensor(opp.sensor)
                    factors[opp.sensor]=sensor_factor(world,sen,opp,h,z,xs)
                    if opp.status=='observed':
                        norms[opp.sensor]=sum((w for _,w in assignment_terms(world,sen,opp.marks,h,z,xs)),F(0))
                joint=prob(pz)
                for f in factors.values(): joint*=f
                global_norm=observation_factor(world,epoch,state)
                if global_norm<=0: continue
                wsp=sp*joint/global_norm
                for opp in epoch:
                    if opp.status!='observed': continue
                    den=norms[opp.sensor]
                    if den<=0 or wsp==0: continue
                    sen=world.sensor(opp.sensor)
                    for assn,w in assignment_terms(world,sen,opp.marks,h,z,xs):
                        wp=wsp*w/den
                        active=set(assn)
                        for lab in world.labels:
                            if lab in active:
                                if assn[lab] is None or assn[lab]==(): entries[('miss',opp.sensor,lab)]+=wp
                                elif isinstance(assn[lab],int): entries[('assigned',opp.sensor,lab,assn[lab])]+=wp
                                else:
                                    for j in assn[lab]:entries[('assigned',opp.sensor,lab,j)]+=wp
                        for j in range(len(opp.marks)):
                            if all((v is None or (j!=v if isinstance(v,int) else j not in v)) for v in assn.values()):
                                entries[('clutter',opp.sensor,j)]+=wp
        out.append(entries)
    return out
