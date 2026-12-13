"""Two independent analytic-Gaussian Janossy reference constructions.

A uses state-only Kalman recursions for each positive observation block, then sums
first-detection/birth possibilities. B constructs full prior trajectory Gaussian
covariances, explicitly sums physical death times, and marginalizes observed
coordinates in one dense Gaussian operation. Neither calls GaussianPMBM.
"""
from __future__ import annotations
import math
import numpy as np
from scipy.linalg import block_diag
from .common import Budget,WorkMeter,Refusal
from .observations import validate_sequence
from .reference import legal_masks,assemble


def inputs(model,scans,fields):
    validate_sequence(scans,model)
    if np.shape(fields)!=(len(scans),model.K):raise Refusal('Gaussian reference field shape')
    p=[model.parameters(t,f,s.active,s.detection_scale,s.clutter_scale) for t,(s,f) in enumerate(zip(scans,fields))]
    pts=[(t,j,y) for t,s in enumerate(scans) for j,y in enumerate(s.marks)]
    cl=[model.clutter_density(y,p[t]['clutter_rate'],scans[t].extra_covariance) for t,_,y in pts]
    R=[model.observation_covariance+(np.asarray(s.extra_covariance) if s.extra_covariance is not None else 0.) for s in scans]
    return p,pts,cl,R


def likelihood_a(model,scans,fields,budget=Budget()):
    p,pts,cl,R=inputs(model,scans,fields);T=len(scans);H=model.observation_matrix;meter=WorkMeter(budget.max_reference_terms,budget.timeout_seconds)
    und=0.;positive=0.
    for t in range(T):
        und=(und*p[t]['survival'] if t else 0.)+float(sum(p[t]['beta']));positive+=und*p[t]['detection'];und*=1-p[t]['detection']
    tail=[1.]*T
    for t in range(T-2,-1,-1):tail[t]=1-p[t+1]['survival']+p[t+1]['survival']*(1-p[t+1]['detection'])*tail[t+1]
    weights={}
    for mask,idx in legal_masks(pts,meter):
        observed={pts[i][0]:np.asarray(pts[i][2]) for i in idx};first=min(observed);last=max(observed);total=0.
        for b in range(first+1):
            for c,beta in enumerate(p[b]['beta']):
                mu=p[b]['birth_means'][c].copy();C=model.birth_covariances[c].copy();w=float(beta)
                for t in range(b,last+1):
                    meter.tick()
                    if t>b:
                        mu=p[t]['A']@mu+p[t]['u'];C=p[t]['A']@C@p[t]['A'].T+model.process_covariance;w*=p[t]['survival']
                    if t in observed:
                        residual=observed[t]-H@mu-p[t]['observation_offset'];S=H@C@H.T+R[t]
                        w*=p[t]['detection']*model.density(residual,np.zeros(model.M),S)
                        gain=np.linalg.solve(S,H@C).T;mu=mu+gain@residual;C=C-gain@S@gain.T;C=(C+C.T)/2
                    else:w*=1-p[t]['detection']
                total+=w*tail[last]
        weights[mask]=total
    return assemble(weights,cl,positive+sum(v['clutter_rate'] for v in p),meter)


def likelihood_b(model,scans,fields,budget=Budget()):
    p,pts,cl,R=inputs(model,scans,fields);T=len(scans);X=model.X;H=model.observation_matrix;meter=WorkMeter(budget.max_reference_terms,budget.timeout_seconds)
    masks=list(legal_masks(pts,meter));weights={mask:0. for mask,_ in masks};positive=0.
    for b in range(T):
        for c,beta in enumerate(p[b]['beta']):
            mu=p[b]['birth_means'][c].copy();C=model.birth_covariances[c].copy();intensity=float(beta)
            for end in range(b,T):
                meter.tick()
                if end>b:
                    A=p[end]['A'];cross=C[:,-X:]@A.T
                    C=np.block([[C,cross],[cross.T,A@C[-X:,-X:]@A.T+model.process_covariance]])
                    mu=np.concatenate([mu,A@mu[-X:]+p[end]['u']]);intensity*=p[end]['survival']
                physical=intensity*(1-p[end+1]['survival'] if end<T-1 else 1.)
                positive+=physical*(1-math.prod(1-p[t]['detection'] for t in range(b,end+1)))
                for mask,idx in masks:
                    meter.tick();times=[pts[i][0] for i in idx]
                    if min(times)<b or max(times)>end:continue
                    probability=physical*math.prod(p[t]['detection'] if t in times else 1-p[t]['detection'] for t in range(b,end+1))
                    HH=np.zeros((len(idx)*model.M,len(mu)));yy=[];offset=[]
                    for j,i in enumerate(idx):
                        t=pts[i][0];HH[j*model.M:(j+1)*model.M,(t-b)*X:(t-b+1)*X]=H;yy.extend(pts[i][2]);offset.extend(p[t]['observation_offset'])
                    S=HH@C@HH.T+block_diag(*[R[t] for t in times]);mm=HH@mu+offset
                    weights[mask]+=probability*model.density(np.asarray(yy),mm,S)
    return assemble(weights,cl,positive+sum(v['clutter_rate'] for v in p),meter)
