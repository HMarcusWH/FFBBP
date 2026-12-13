"""Independent conditional finite Janossy constructions A and B.

A: forward first-detection PPP + subset-conditioned forward/backward recursion.
B: full physical birth/death/state histories + explicit detection patterns.
Neither calls the streaming PMBM implementation. Binary64 exhaustive references
are NOT interval certificates; B16's separate MPFR scope remains unchanged.
"""
from __future__ import annotations
import math,itertools
from functools import lru_cache
import numpy as np
from scipy.special import logsumexp
from .common import Budget,WorkMeter,Refusal,NumericInconclusive
from .observations import validate_sequence


def components(model,scans,fields):
    validate_sequence(scans,model)
    if np.shape(fields)!=(len(scans),model.K):raise Refusal('field path shape')
    params=[model.parameters(t,f,s.active,s.detection_scale,s.clutter_scale) for t,(f,s) in enumerate(zip(fields,scans))]
    points=[(t,j,y) for t,s in enumerate(scans) for j,y in enumerate(s.marks)]
    emissions=[model.emission(y,params[t][4],scans[t].extra_covariance) for t,j,y in points]
    clutter=[model.clutter_density(y,params[t][5],scans[t].extra_covariance) for t,j,y in points]
    return params,points,emissions,clutter


def legal_masks(points,meter):
    for mask in range(1,1<<len(points)):
        meter.tick();idx=[i for i in range(len(points)) if mask>>i&1]
        if len({points[i][0] for i in idx})==len(idx):yield mask,idx


def assemble(weights,clutter,void,meter):
    n=len(clutter)
    combined=dict(weights)
    for i,c in enumerate(clutter):combined[1<<i]=combined.get(1<<i,0.)+c
    @lru_cache(None)
    def rec(mask):
        meter.tick()
        if mask==0:return 0.
        bit=mask&-mask;sub=mask;terms=[]
        while sub:
            if sub&bit and combined.get(sub,0)>0:terms.append(math.log(combined[sub])+rec(mask^sub))
            sub=(sub-1)&mask
        return float(logsumexp(terms)) if terms else -math.inf
    logz=-float(void)+rec((1<<n)-1)
    if not math.isfinite(logz):raise NumericInconclusive('zero/nonfinite conditional evidence')
    return {'log_evidence':logz,'evidence':math.exp(logz),'total_positive_history_and_clutter_intensity':float(void),
            'target_block_weights':{str(k):float(v) for k,v in weights.items()},'status':'EXHAUSTIVE_FINITE_BINARY64','work':meter.used}


def likelihood_a(model,scans,fields,budget=Budget()):
    p,pts,g,cl=components(model,scans,fields);T=len(scans)
    meter=WorkMeter(budget.max_reference_terms,budget.timeout_seconds)
    und=np.zeros(model.D);positive=0.
    for t in range(T):
        beta,surv,Q,det,_,_=p[t]
        und=beta+(und*surv)@Q if t else beta.copy()
        positive+=float(und@det);und*=1-det
    # Probability of no detections after t, conditional on being alive at t.
    tail=[np.ones(model.D) for _ in range(T)]
    for t in range(T-2,-1,-1):
        _,surv,Q,det,_,_=p[t+1]
        tail[t]=(1-surv)+surv*(Q@((1-det)*tail[t+1]))
    weights={}
    for mask,idx in legal_masks(pts,meter):
        times={pts[i][0]:i for i in idx};first=min(times);last=max(times);total=0.
        for birth in range(first+1):
            v=p[birth][0].copy()
            for t in range(birth,last+1):
                meter.tick()
                if t>birth:v=(v*p[t][1])@p[t][2]
                det=p[t][3]
                v*=det*g[times[t]] if t in times else 1-det
            total+=float(v@tail[last])
        weights[mask]=total
    return assemble(weights,cl,positive+sum(x[5] for x in p),meter)


def physical_paths(p,D,meter):
    T=len(p)
    def extend(b,path,intensity):
        meter.tick();t=b+len(path)-1;x=path[-1]
        if t==T-1:yield b,path,intensity;return
        survival=p[t+1][1][x]
        if survival<1:yield b,path,intensity*(1-survival)
        if survival>0:
            for y,q in enumerate(p[t+1][2][x]):
                if q>0:yield from extend(b,path+(y,),intensity*survival*q)
    for b in range(T):
        for x in range(D):
            if p[b][0][x]>0:yield from extend(b,(x,),float(p[b][0][x]))


def likelihood_b(model,scans,fields,budget=Budget()):
    p,pts,g,cl=components(model,scans,fields)
    meter=WorkMeter(budget.max_reference_terms,budget.timeout_seconds)
    masks=list(legal_masks(pts,meter));weights={m:0. for m,_ in masks};positive=0.
    for birth,path,intensity in physical_paths(p,model.D,meter):
        d=[p[birth+i][3][x] for i,x in enumerate(path)]
        positive+=intensity*(1-math.prod(1-z for z in d))
        for mask,idx in masks:
            meter.tick();times={pts[i][0]:i for i in idx}
            if any(t<birth or t>=birth+len(path) for t in times):continue
            w=intensity
            for i,x in enumerate(path):
                t=birth+i
                w*=d[i]*g[times[t]][x] if t in times else 1-d[i]
            weights[mask]+=w
    return assemble(weights,cl,positive+sum(x[5] for x in p),meter)


def finite_paths(model,T,budget=Budget()):
    p=model.field_prior
    if p['kind']!='finite_markov':raise Refusal('finite integration requires finite field')
    v=np.asarray(p['values']);S=len(v)
    if S**T>budget.max_field_paths:raise Refusal('finite field path budget exceeded')
    for idx in itertools.product(range(S),repeat=T):
        w=float(p['initial'][idx[0]])
        for t in range(1,T):w*=p['transition'][idx[t-1]][idx[t]]
        if w>0:yield v[list(idx)],w


def integrate_finite(model,scans,algorithm='A',budget=Budget()):
    if getattr(model,'object_space','finite')=='continuous_gaussian':
        from .gaussian_reference import likelihood_a as ga,likelihood_b as gb
        fn=ga if algorithm=='A' else gb if algorithm=='B' else None
    else:fn=likelihood_a if algorithm=='A' else likelihood_b if algorithm=='B' else None
    if fn is None:raise Refusal('unknown reference algorithm')
    fields=[];logs=[]
    for f,w in finite_paths(model,len(scans),budget):
        fields.append(f);logs.append(math.log(w)+fn(model,scans,f,budget)['log_evidence'])
    z=float(logsumexp(logs));weights=np.exp(np.asarray(logs)-z);F=np.asarray(fields)
    mean=np.einsum('n,ntk->tk',weights,F)
    cov=np.einsum('n,ntk,ntl->tkl',weights,F-mean,F-mean)
    return {'status':'EXHAUSTIVE_FINITE_BINARY64','log_evidence':z,'field_mean':mean.tolist(),'field_covariance':cov.tolist(),'field_paths':len(fields),'model_digest':model.digest}
