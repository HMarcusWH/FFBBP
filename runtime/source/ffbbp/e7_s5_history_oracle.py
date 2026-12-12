"""Separate complete-history E7-S5 likelihood checker, restricted to <=2 epochs.

Deliberately does not import production S5 inference, transition, emission,
or source generator. Reconstructs physical and instrument laws explicitly.
The bank parameter objects and sigmoid numerical primitive are shared.
"""
from __future__ import annotations
import math
from itertools import product
import numpy as np
from .common import Refusal
from .e7_mechanism_reference import sigmoid

PG=(.15,1.10,2.65);EG=(.12,.65,1.80)
PPR=(.25,.40,.35);EPR=(.25,.40,.35)
TP=(.90,.10);TT=((.96,.04),(.25,.75));FLIPS=(0.,.40)
WIT=.94

def _states(m):
    mechanism=m.mechanism
    latent=mechanism in ('physical_field','sensor_nuisance','field_plus_interaction','equiv_field','equiv_sensor')
    aliases=mechanism in ('equiv_field','equiv_sensor')
    return tuple((None,None,u) if aliases else (x,y,u)
                 for x,y,u in product((0,) if aliases else (0,1),(0,) if aliases else (0,1),(-1,1) if latent else (0,)))

def _physical(m,old,s,initial):
    if s[0] is None:return 1.
    fam=m.mechanism
    def w(x,y):
        p=1.
        for i,b in enumerate((x,y)):
            v=0 if initial else m.physical_memory*(2*old[i]-1)
            if fam in ('physical_field','field_plus_interaction'):v+=m.field_strength*s[2]
            f=sigmoid(v);p*=f if b else 1-f
        if fam in ('interaction_only','field_plus_interaction'):
            p*=math.exp(m.interaction_strength*(2*x-1)*(2*y-1))
        return p
    d=sum(w(x,y) for x,y in product((0,1),repeat=2))
    return w(s[0],s[1])/d

def _physical_prior(m,s):return (.5 if s[2] in (-1,1) else 1.)*_physical(m,None,s,True)

def _physical_step(m,old,s):
    p=(m.latent_persistence if old[2]==s[2] else 1-m.latent_persistence) if s[2]!=0 else 1.
    return p*_physical(m,old,s,False)

def _mark(x,p):return 1. if x is None else (p if x==1 else 1-p)

def _emission(m,s,record,pg,eg,z):
    out=1.
    for k,v in enumerate(record['channels']):
        if v is None:continue
        logits=m.nuisance_strength*s[2] if s[k] is None else m.observable_strength*(2*s[k]-1)+(m.nuisance_strength*s[2] if m.mechanism=='sensor_nuisance' else 0.)
        out*=_mark(v,sigmoid(logits))
    for k,v in enumerate(record['physical_probes']):
        if v is not None:out*=_mark(v,.5 if s[k] is None else sigmoid(pg*(2*s[k]-1)))
    e=record['environment_probe']
    if e is not None:out*=_mark(e,sigmoid(eg*s[2]) if s[2]!=0 else .5)
    for typ,g in (('physical_probe',pg),('environment_probe',eg)):
        for nominal in (0,1):
            measured=record['calibration_checks'][typ][nominal]
            witness=record['reference_audits'][typ][nominal]
            if measured is None and witness is None:continue
            local=0.
            for actual in (0,1):
                label_prob=(1-FLIPS[z]) if actual==nominal else FLIPS[z]
                actual_y=sigmoid(g*(2*actual-1))
                audit_p=WIT if actual==1 else 1-WIT
                local+=label_prob*_mark(measured,actual_y)*_mark(witness,audit_p)
            out*=local
    return out

def _tcal(g1,g2):
    def axis(a,b,stay):return stay if a==b else (1-stay)/2
    return axis(g1[0],g2[0],.80)*axis(g1[1],g2[1],.80)*TT[g1[2]][g2[2]]

def reference_evidence(model,records,*,max_histories=1000000):
    if not isinstance(records,list) or not 1<=len(records)<=2:raise Refusal('S5 oracle limited to <=2 epochs')
    expected={'epoch','channels','physical_probes','environment_probe','calibration_checks','reference_audits'}
    if any(not isinstance(r,dict) or set(r)!=expected or r['epoch']!=i for i,r in enumerate(records)):
        raise Refusal('S5 independent oracle exact source schema')
    states=_states(model);gains=tuple(product(range(3),range(3),range(2)))
    if (len(states)*len(gains))**len(records)>max_histories:raise Refusal('S5 history budget exceeded')
    # Enumerate the finite Cartesian product in matrix form. This is a
    # single complete-history contraction, not the production forward filter.
    # Both physical and calibration transition matrices are reconstructed here.
    p0=np.asarray([_physical_prior(model,s) for s in states],dtype=float)
    gp=np.asarray([PPR[g[0]]*EPR[g[1]]*TP[g[2]] for g in gains],dtype=float)
    e0=np.asarray([[_emission(model,s,records[0],PG[g[0]],EG[g[1]],g[2])
                   for g in gains] for s in states],dtype=float)
    a=np.outer(p0,gp)*e0
    if len(records)==1:
        total=float(np.sum(a))
    else:
        e1=np.asarray([[_emission(model,s,records[1],PG[g[0]],EG[g[1]],g[2])
                       for g in gains] for s in states],dtype=float)
        px=np.asarray([[_physical_step(model,s0,s1) for s1 in states]
                       for s0 in states],dtype=float)
        cal=np.asarray([[_tcal(g0,g1) for g1 in gains] for g0 in gains],dtype=float)
        # Sum all |S|^2*|G|^2 joint two-epoch histories with one contraction.
        total=float(np.einsum('ij,ik,jl,kl->',a,px,cal,e1,optimize=True))
    if not math.isfinite(total) or not total>0:raise Refusal('S5 zero oracle evidence')
    return math.log(total)
