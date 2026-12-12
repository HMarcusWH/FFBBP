"""R7.1 reference A: Bernoulli-physical-history-first and PPP Janossy partitions.

Independent of reference B: label-first recursion over disjoint mark origins,
Gaussian trajectory blocks, sequential scalar innovations and Joseph updates.
The same-epoch sensors never invoke an additional transition.
"""
from __future__ import annotations

import itertools
import math
import numpy as np

from ffbbp import p1p2_r71_contract as C


def _bern_origins(all_records, path):
    if path == 'NONE':
        yield ()
        return
    for k in range(len(all_records)+1):
        for subset in itertools.combinations(all_records,k):
            if C.compatible(path,subset):
                yield subset


def _ppp_assignments(case, remaining):
    if not remaining:
        yield ()
        return
    anchor=remaining[0]
    # Physical-origin clutter (must be exactly one record).
    for tail in _ppp_assignments(case,remaining[1:]):
        yield (('C','-',(anchor,)),)+tail
    # An unbounded PPP is analytically marginalized into distinct positive-
    # observation clusters; no prior population cutoff is imposed.
    for path in C.PPP_PATHS:
        tail=remaining[1:]
        for k in range(len(tail)+1):
            for subset in itertools.combinations(tail,k):
                cluster=tuple(sorted((anchor,)+subset))
                if not C.compatible(path,cluster):
                    continue
                other=tuple(x for x in tail if x not in subset)
                for remainder in _ppp_assignments(case,other):
                    yield (('P',path,cluster),)+remainder


def _hypotheses(case):
    all_records=C.records(case)
    for bpath in C.BERN_PATHS:
        for assigned in _bern_origins(all_records,bpath):
            bgroup=() if bpath=='NONE' else (('B',bpath,assigned),)
            remaining=tuple(record for record in all_records if record not in assigned)
            for parts in _ppp_assignments(case,remaining):
                yield bpath,bgroup+parts


def _prior_physical(case,groups,fi0,fi1):
    par=case['parameters']
    states=case['field_states']
    f0=float(states[fi0]); f1=float(states[fi1])
    obj=sorted((g for g in groups if g[0] in ('B','P')),key=C.group_key)
    names=['Z']
    means=[0.]
    blocks=[]
    obj_coords=[]
    for origin,path,recs in obj:
        if path=='1':
            bmean=par['ppp_late_mean1']+par['field_birth_gain']*f1
            bvar=par['ppp_late_sd1']**2
            start=len(means);means.append(bmean)
            names.append(f'{origin}:{path}:{recs}:X1')
            blocks.append((start,np.array([[bvar]])))
            obj_coords.append({1:start})
        else:
            is_b=origin=='B'
            mean0=(par['bernoulli_birth_mean0'] if is_b else par['ppp_birth_mean0'])+par['field_birth_gain']*f0
            var0=(par['bernoulli_birth_sd0'] if is_b else par['ppp_birth_sd0'])**2
            start=len(means);means.append(mean0)
            names.append(f'{origin}:{path}:{recs}:X0')
            if path=='01':
                a=par['process_a']
                means.append(a*mean0+par['field_transition_gain']*f1)
                names.append(f'{origin}:{path}:{recs}:X1')
                block=np.array([[var0,a*var0],[a*var0,a*a*var0+par['process_sd']**2]])
                blocks.append((start,block))
                obj_coords.append({0:start,1:start+1})
            else:
                blocks.append((start,np.array([[var0]])))
                obj_coords.append({0:start})
    n=len(means)
    covariance=np.zeros((n,n),dtype=float)
    covariance[0,0]=par['shared_nuisance_sd']**2
    for start,block in blocks:
        k=block.shape[0]
        covariance[start:start+k,start:start+k]=block
    record_to_state={record:obj_coords[idx][C.EPOCH[record[0]]]
                     for idx,(_,_,recs) in enumerate(obj) for record in recs}
    return names,np.array(means,dtype=float),covariance,record_to_state


def _get(case,bpath,groups,fi0,fi1):
    par=case['parameters']
    field_prior=case['field_prior'][fi0]*case['field_transition'][fi0][fi1]
    if field_prior<=0:
        return None
    pathmass=C.bern_weights(case)[bpath]
    bparts=[g for g in groups if g[0]=='B']
    if bparts:
        if len(bparts)!=1 or bparts[0][1]!=bpath:raise AssertionError('Bad B group')
        bdet=bparts[0][2]
    else:bdet=()
    pathmass*=C.pattern(case,bpath,bdet)
    if pathmass<=0:return None
    logmass=C.void_term(case)+math.log(field_prior)+math.log(pathmass)
    rates=C.rates(case)
    for src,path,recs in groups:
        if src=='P':
            mass=rates[path]*C.pattern(case,path,recs)
            if mass<=0:return None
            logmass+=math.log(mass)
        elif src=='C':
            op,i=recs[0]
            sensor=case['opportunities'][op]
            if sensor['status']!='ACTIVE' or sensor['clutter_rate']<=0:return None
            logmass+=math.log(sensor['clutter_rate'])
            logmass+=C.gaussian_log_density(case['observations'][op][i],
                                                sensor['clutter_mean'],sensor['clutter_sd']**2)
    names,mean,P,record_to_state=_prior_physical(case,groups,fi0,fi1)
    N=len(mean)
    eye=np.eye(N)
    for record in sorted(record_to_state):
        op,idx=record
        sensor=case['opportunities'][op]
        target=np.zeros(N)
        target[0]=sensor['nuisance_gain']
        target[record_to_state[record]]=sensor['state_gain']
        offset=sensor['field_gain']*case['field_states'][fi0 if C.EPOCH[op]==0 else fi1]
        residual=case['observations'][op][idx]-offset-float(target@mean)
        noise=sensor['mark_sd']**2
        innovation=float(target@P@target+noise)
        if innovation<=0 or not math.isfinite(innovation):raise C.Refusal('R71_A_GAUSSIAN_INNOVATION_INVALID')
        logmass+=C.gaussian_log_density(residual,0.,innovation)
        kalman=P@target/innovation
        mean+=kalman*residual
        J=eye-np.outer(kalman,target)
        P=J@P@J.T+noise*np.outer(kalman,kalman)
        P=(P+P.T)/2
    if not np.isfinite(P).all() or np.linalg.eigvalsh(P).min() < -1e-11:
        raise C.Refusal('R71_A_GAUSSIAN_COVARIANCE_INVALID')
    return {
        'id':C.term_id(fi0,fi1,bpath,groups),'field_path':[fi0,fi1],
        'bernoulli_path':bpath,
        'groups':[[origin,path,[[op,i] for op,i in records]]
                  for origin,path,records in sorted(groups,key=C.group_key)],
        'coordinates':names,
        'log_mass':float(logmass),'mean':mean.tolist(),'covariance':P.tolist(),
        'detected_ppp_objects':sum(g[0]=='P' for g in groups),
        'bernoulli_exists':bpath!='NONE',
        'bernoulli_alive_epoch1':bpath=='01'
    }


def solve(raw):
    case=C.validate(raw)
    components=[]
    for bpath,groups in _hypotheses(case):
        for i in range(2):
            for j in range(2):
                t=_get(case,bpath,groups,i,j)
                if t is not None:components.append(t)
    if not components:raise C.Refusal('R71_A_ZERO_SUPPORT')
    if len(components)>15000:raise C.Refusal('R71_A_COMPONENT_BUDGET')
    upper=max(t['log_mass'] for t in components)
    if not math.isfinite(upper) or upper < -700:raise C.Refusal('R71_A_TINY_EVIDENCE')
    logz=upper+math.log(math.fsum(math.exp(t['log_mass']-upper) for t in components))
    if not math.isfinite(logz) or logz < -700:raise C.Refusal('R71_A_EVIDENCE_PRECISION')
    for comp in components:comp['probability']=math.exp(comp['log_mass']-logz)
    components.sort(key=lambda row:row['id'])
    if len(set(t['id'] for t in components))!=len(components):raise C.Refusal('R71_A_DUPLICATE_HYPOTHESES')
    return {
        'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,
        'model_identity':C.model_identity(case),
        'observation_identity':C.observation_identity(case),
        'algorithm':'A_PHYSICAL_HISTORY_BERNOULLI_FIRST_SEQUENTIAL_JOSEPH',
        'log_evidence_density':float(logz),'evidence_density':float(math.exp(logz)),
        'components':components,
        'undetected_ppp_path_rates':C.undetected_rate_by_path(case),
        'physical_epochs':[0,1],'number_of_physical_transitions':1,
        'runtime_registered':False,'scientific_qualification':False,
        'programme_release':C.RELEASE
    }
