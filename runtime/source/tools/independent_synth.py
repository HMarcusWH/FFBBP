"""Separately written sampled finite H/G world for integration smoke tests.

Generator uses direct conditional simulation rather than posterior transitions()
or either likelihood_A/likelihood_B. Truth remains in a separate oracle output;
these are in-model synthetic checks, not external scientific discrimination.
"""
from __future__ import annotations
from dataclasses import asdict
from itertools import combinations
import math
import random

from ffbbp.common import digest
from ffbbp.multisensor_group import PhysicalEpoch, ObservationOpportunity, all_partitions


def logistic(v):
    return 1/(1+math.exp(-v)) if v>=0 else math.exp(v)/(1+math.exp(v))


def change(base,z):
    if base==0 or base==1:return base
    return logistic(math.log(base/(1-base))+z)


def pick(rng, values, weights):
    return rng.choices(values,weights=weights,k=1)[0]


def poisson_small(rng,mu):
    if mu==0:return 0
    floor=math.exp(-mu);count=0;p=1.
    while True:
        p*=rng.random()
        if p<=floor:return count
        count+=1


def generate(model,seed:int,horizon=3,*,outage_epochs=()):
    if not 1<=horizon<=4:raise ValueError('generator horizon')
    rng=random.Random(seed)
    prior=[-1]*len(model.entity_ids)
    previous_group=()
    previous_f=None
    records=[];truth=[]
    for t in range(horizon):
        f=pick(rng,range(len(model.field_values)),model.field_initial if t==0 else model.field_transition[previous_f])
        new=[]
        for i,old in enumerate(prior):
            response=sum(a*b for a,b in zip(model.response_weights[i],model.field_values[f]))
            if old<0:
                p=change(model.birth_probability[i],model.birth_field_gain*response)
                new.append(-1 if rng.random()>=p else pick(rng,range(model.state_count),model.birth_state))
            else:
                p=change(model.survival_probability[i],model.survival_field_gain*response)
                if rng.random()>=p:new.append(-1)
                else:
                    weights=[]
                    for target in range(model.state_count):
                        peers=sum(1 for g in previous_group if i in g for j in g if j!=i and prior[j]==target)
                        weights.append(model.motion_transition[old][target]*math.exp(
                            model.motion_field_gain*response*(2*target/max(1,model.state_count-1)-1)
                            +model.group_motion_coupling*peers))
                    new.append(pick(rng,range(model.state_count),weights))
        live=tuple(i for i,x in enumerate(new) if x>=0)
        group_candidates=all_partitions(live)
        group_scores=[]
        for group in group_candidates:
            consistency=sum(
                (any(i in b and j in b for b in group)==any(i in b and j in b for b in previous_group))
                for i,j in combinations(live,2))
            similarity=sum(any(i in b and j in b for b in group) and new[i]==new[j] for i,j in combinations(live,2))
            group_scores.append(math.exp(model.group_inertia*consistency+model.group_same_state*similarity))
        group=pick(rng,group_candidates,group_scores)
        opportunities=[]
        for law in model.sensors:
            status='INACTIVE' if (t,law.source_id) in outage_epochs else 'ACTIVE'
            marks=[]
            if status=='ACTIVE':
                for i,x in enumerate(new):
                    if x<0:continue
                    if rng.random()<law.detection_by_state[x]:
                        response=sum(a*b for a,b in zip(model.response_weights[i],model.field_values[f]))
                        p=change(law.mark_one_by_state[x],law.field_gain*response)
                        marks.append(1 if rng.random()<p else 0)
                for val,clutter_ratio in enumerate(law.clutter_mix):
                    marks.extend([val]*poisson_small(rng,law.clutter_rate*clutter_ratio))
            marks.sort()
            event=f'{law.source_id}-{t}'
            opportunities.append(ObservationOpportunity(law.source_id,event,status,tuple(marks),
                source_sha256=digest(['synthetic',seed,t,law.source_id,marks,status])))
        records.append(PhysicalEpoch(t,float(t),tuple(opportunities)))
        truth.append({'epoch':t,'field_index':f,'entity_states':list(new),'group':[list(g) for g in group]})
        previous_f=f;prior=new;previous_group=group
    return records,truth
