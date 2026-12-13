"""B016 independent *full-history* tiny-world Bayesian enumerator.

History enumeration differs from the production sequential/particle recursion;
measurement origins use an independently coded target/clutter enumeration A.
Both implementations share the declared finite model's joint transition law,
so equality is in-model software parity, not an independent derivation of a
unbounded population model or evidence of real-world causal identification.
"""
from __future__ import annotations
from collections import defaultdict
import math

from .common import Refusal,BudgetExceeded,NumericInconclusive
from .variable_group import VariableCardinalityGroupModel,epoch_likelihood


def full_history_oracle(model:VariableCardinalityGroupModel,epochs,*,max_paths=100000,
                        max_transition_terms=80000,max_epochs=2):
    if not isinstance(model,VariableCardinalityGroupModel):raise Refusal('B016 exact model')
    if not isinstance(epochs,(list,tuple)) or not 1<=len(epochs)<=max_epochs:
        raise Refusal('B016 tiny history epochs')
    if model.max_live>2 or model.max_ever_born>2 or model.site_count>2:
        raise BudgetExceeded('B016 full-history oracle restricted to two unique birth IDs/sites')
    histories=[((),1.)]
    log_evidence=0.
    traces=[]
    for time,epoch in enumerate(epochs):
        if epoch.epoch!=time or (time>0 and epoch.event_time<=epochs[time-1].event_time):
            raise Refusal('B016 reference physical epoch order')
        table=[]
        for path,mass in histories:
            predecessor=None if not path else path[-1][0]
            for world,event,p in model.transition_events(predecessor,max_terms=max_transition_terms):
                # Algorithm A enumerates origins; production uses polynomial B.
                emission=epoch_likelihood(model,world,epoch,'A')
                z=mass*p*emission
                if z>0:table.append((path+((world,event),),z))
                if len(table)>max_paths:raise BudgetExceeded('B016 full-history path cap')
        evidence=math.fsum(z for path,z in table)
        if evidence<=0 or not math.isfinite(evidence):raise NumericInconclusive('B016 exact empty support')
        histories=[(path,z/evidence) for path,z in table]
        log_evidence+=math.log(evidence)
        traces.append({'epoch':time,'full_joint_histories':len(histories),
                       'log_predictive':math.log(evidence)})
    posterior=defaultdict(float);events=defaultdict(float)
    for path,p in histories:
        posterior[path[-1][0]]+=p
        events[path[-1][1]]+=p
    cardinality=defaultdict(float)
    for world,p in posterior.items():cardinality[len(world[2])]+=p
    return {'status':'B016_EXACT_TINY_FULL_HISTORY_BINARY64',
            'log_evidence':log_evidence,
            'cardinality_posterior':{str(i):cardinality[i] for i in range(model.max_live+1)},
            'posterior':dict(posterior),'event_posterior':dict(events),
            'histories':len(histories),'trace':traces}


def forward_reference(model,epochs,*,max_worlds=1500,max_transition_terms=80000):
    """Independent dynamic-programming reference with generating-polynomial sensor law."""
    posterior={None:1.};log_evidence=0.;last_events={}
    for time,epoch in enumerate(epochs):
        predicted=defaultdict(float);ev=defaultdict(lambda:defaultdict(float))
        for old,weight in posterior.items():
            for nxt,label,trans in model.transition_events(old,max_terms=max_transition_terms):
                portion=weight*trans
                predicted[nxt]+=portion;ev[nxt][label]+=portion
                if len(predicted)>max_worlds:raise BudgetExceeded('B016 forward world cap')
        weights={s:p*epoch_likelihood(model,s,epoch,'B') for s,p in predicted.items()}
        z=math.fsum(weights.values())
        if z<=0 or not math.isfinite(z):raise NumericInconclusive('B016 no forward mass')
        posterior={s:p/z for s,p in weights.items() if p>0};log_evidence+=math.log(z)
        last_events={event:math.fsum(d[event]*epoch_likelihood(model,s,epoch,'B')/z
                                    for s,d in ev.items()) for event in ('STAY','SPLIT','MERGE')}
    counts={str(i):math.fsum(p for s,p in posterior.items() if len(s[2])==i)
            for i in range(model.max_live+1)}
    return {'log_evidence':log_evidence,'posterior':posterior,
            'cardinality_posterior':counts,'event_posterior':last_events}


def tv_distance(left,right):
    return .5*math.fsum(abs(left.get(s,0.)-right.get(s,0.)) for s in set(left)|set(right))
