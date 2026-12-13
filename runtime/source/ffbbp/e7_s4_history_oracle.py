"""Independently reconstructed E7-S4 small-world complete-history enumeration.
No import of S4 transition, emission, forward implementation or generator.
Supports <=2 epochs and explicit 1000000 history terms budget.
"""
from __future__ import annotations
from itertools import product
import math
from .common import Refusal
from .e7_mechanism_reference import sigmoid

PG=(1.10,1.80,2.65)
EG=(0.65,1.20,1.80)
PPR=(.30,.35,.35)
EPR=(.30,.35,.35)

def _states(model):
    fam=model.mechanism
    latent=fam in ('physical_field','sensor_nuisance','field_plus_interaction','equiv_field','equiv_sensor')
    aliases=fam in ('equiv_field','equiv_sensor')
    return tuple((None,None,u) if aliases else (x,y,u)
                 for x,y,u in product((0,) if aliases else (0,1),(0,) if aliases else (0,1),(-1,1) if latent else (0,)))

def _physical(m,old,new,u,initial):
    if new[0] is None:return 1.
    fam=m.mechanism
    def w(x,y):
        p=1.
        for i,b in enumerate((x,y)):
            a=0 if initial else m.physical_memory*(2*old[i]-1)
            if fam in ('physical_field','field_plus_interaction'):a+=m.field_strength*u
            z=sigmoid(a)
            p*=z if b==1 else 1-z
        if fam in ('interaction_only','field_plus_interaction'):
            p*=math.exp(m.interaction_strength*(2*x-1)*(2*y-1))
        return p
    norm=sum(w(x,y) for x in (0,1) for y in (0,1))
    return w(new[0],new[1])/norm

def _latent_initial(m,s):
    return 0.5 if s[2] in (-1,1) else 1.

def _latent_step(m,prev,new):
    if prev[2]==0:return 1.
    return m.latent_persistence if prev[2]==new[2] else 1-m.latent_persistence

def _emission(m,s,row,pg,eg):
    p=1.
    for k,v in enumerate(row['channels']):
        if v is None:continue
        if s[k] is None:z=m.nuisance_strength*s[2]
        else:z=m.observable_strength*(2*s[k]-1)+(m.nuisance_strength*s[2] if m.mechanism=='sensor_nuisance' else 0)
        prob=sigmoid(z);p*=prob if v==1 else 1-prob
    for k,v in enumerate(row['physical_probes']):
        if v is None:continue
        prob=0.5 if s[k] is None else sigmoid(pg*(2*s[k]-1))
        p*=prob if v==1 else 1-prob
    v=row['environment_probe']
    if v is not None:
        prob=sigmoid(eg*s[2]) if s[2] else .5
        p*=prob if v==1 else 1-prob
    for name,g in (('physical_probe',pg),('environment_probe',eg)):
        for stimulus,v in enumerate(row['calibration_checks'][name]):
            if v is None:continue
            prob=sigmoid(g*(2*stimulus-1));p*=prob if v==1 else 1-prob
    return p

def reference_evidence(model,records,*,probe_stay=.82,environment_stay=.82,max_histories=1000000):
    if not isinstance(records,list) or not 1<=len(records)<=2:raise Refusal('S4 history oracle admits only one or two epochs')
    if any(set(x)!={'epoch','channels','physical_probes','environment_probe','calibration_checks'} or x['epoch']!=i for i,x in enumerate(records)):
        raise Refusal('S4 independent history reference source schema refusal')
    states=_states(model);gains=tuple(product(range(3),range(3)))
    component_count=len(states)*len(gains)
    if component_count**len(records)>max_histories:raise Refusal('independent S4 enumeration budget exceeded')
    def prior_g(g):return PPR[g[0]]*EPR[g[1]]
    def step_g(a,b):
        return (probe_stay if a[0]==b[0] else (1-probe_stay)/2)*(environment_stay if a[1]==b[1] else (1-environment_stay)/2)
    def source(s,g,t):return _emission(model,s,records[t],PG[g[0]],EG[g[1]])
    total=0.
    for statepath in product(range(len(states)),repeat=len(records)):
        sp=tuple(states[i] for i in statepath)
        px=_latent_initial(model,sp[0])*_physical(model,None,sp[0],sp[0][2],True)
        for t in range(1,len(sp)):
            px*=_latent_step(model,sp[t-1],sp[t])*_physical(model,sp[t-1],sp[t],sp[t][2],False)
        if px==0:continue
        for gp in product(gains,repeat=len(records)):
            mass=px*prior_g(gp[0])
            for t,(s,g) in enumerate(zip(sp,gp)):
                if t:mass*=step_g(gp[t-1],g)
                mass*=source(s,g,t)
            total+=mass
    if not total>0 or not math.isfinite(total):raise Refusal('S4 history oracle nonpositive evidence')
    return math.log(total)
