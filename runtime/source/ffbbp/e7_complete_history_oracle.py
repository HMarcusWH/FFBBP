"""Independent alternate E7-S1 likelihood construction: complete histories.

Enumerates all latent physical/shock histories instead of calling the E7
reference's normalized forward recursion, transition_matrix, emit_prob or
initial_distribution. For <=3 epochs only; exponential reference costs are
explicitly refused. Scientific scope identical to declared finite model.
"""
from __future__ import annotations
import math
from itertools import product
from .common import Refusal


def sig(z):
    if z<0:
        a=math.exp(z);return a/(1+a)
    return 1/(1+math.exp(-z))


def states_of(m):
    k=m.mechanism
    common=k not in ('independent','interaction_only')
    vals=(-1,1) if common else (0,)
    if k in ('equiv_field','equiv_sensor'):
        return tuple((None,None,b) for b in vals)
    return tuple((a,b,u) for a,b,u in product((0,1),(0,1),vals))


def conditional_pair_distribution(m,previous,shock):
    field=(m.field_strength*shock if m.mechanism in ('physical_field','field_plus_interaction') else 0)
    J=(m.interaction_strength if m.mechanism in ('interaction_only','field_plus_interaction') else 0)
    rows={}
    for x in product((0,1),repeat=2):
        probability=1.
        for i in (0,1):
            z=field + (m.physical_memory*(2*previous[i]-1) if previous is not None else 0)
            a=sig(z)
            probability*=a if x[i]==1 else 1-a
        rows[x]=probability*math.exp(J*(2*x[0]-1)*(2*x[1]-1))
    z=math.fsum(rows.values())
    return {x:p/z for x,p in rows.items()}


def start(m,state):
    prior_shock=.5 if state[2] else 1.
    if state[0] is None:return prior_shock
    return prior_shock*conditional_pair_distribution(m,None,state[2])[state[:2]]


def jump(m,s,t):
    if m.mechanism in ('independent','interaction_only'):
        common=1.
    else:
        common=m.latent_persistence if s[2]==t[2] else 1-m.latent_persistence
    if s[0] is None:return common
    return common*conditional_pair_distribution(m,s[:2],t[2])[t[:2]]


def observe(m,state,row):
    likelihood=1.
    for i,bit in enumerate(row):
        if bit is None:continue
        if m.mechanism.startswith('equiv_'):
            a=sig(m.nuisance_strength*state[2])
        else:
            b=m.nuisance_strength*state[2] if m.mechanism=='sensor_nuisance' else 0
            a=sig(m.observable_strength*(2*state[i]-1)+b)
        likelihood*=a if bit==1 else (1-a)
    return likelihood


def complete_history_log_evidence(m,epochs,max_histories=25000):
    if not isinstance(epochs,(tuple,list)) or not 1<=len(epochs)<=3:
        raise Refusal('independent complete-history reference restricted to 1..3 epochs')
    if any(type(x) is not dict or set(x)!={'epoch','channels'} or x['epoch']!=i or
       not isinstance(x['channels'],list) or len(x['channels'])!=2 or
       any((v is not None and (type(v) is not int or v not in (0,1))) for v in x['channels'])
       for i,x in enumerate(epochs)):
        raise Refusal('invalid independent E7 observed histories')
    states=states_of(m)
    if len(states)**len(epochs)>max_histories:raise Refusal('reference history work-budget refusal')
    z=[]
    for path in product(states,repeat=len(epochs)):
        value=start(m,path[0])*observe(m,path[0],epochs[0]['channels'])
        for i in range(1,len(path)):
            value*=jump(m,path[i-1],path[i])*observe(m,path[i],epochs[i]['channels'])
        z.append(value)
    total=math.fsum(z)
    if not (total>0 and math.isfinite(total)):raise Refusal('invalid alternate E7 reference total')
    return math.log(total)
