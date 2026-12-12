"""R7.4 reference A: Bernoulli-first physical Janossy + full-Gaussian Joseph filter.

No imports from the independent record-first reference B. Explicit physical-state
covariance contains continuous F0/F1 cross-epoch coupling and residual B0/B1.
Same-time multi-sensor observations are measurements, not physical transitions.
"""
from __future__ import annotations

import itertools
import math
import numpy as np
from ffbbp import p1p2_r74_contract as C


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
    for tail in _ppp_assignments(case,remaining[1:]):
        yield (('C','-',(anchor,)),)+tail
    for path in C.PPP_PATHS:
        tail=remaining[1:]
        for k in range(len(tail)+1):
            for subset in itertools.combinations(tail,k):
                cluster=tuple(sorted((anchor,)+subset))
                if not C.compatible(path,cluster):
                    continue
                other=tuple(x for x in tail if x not in subset)
                for rest in _ppp_assignments(case,other):
                    yield (('P',path,cluster),)+rest


def _hypotheses(case):
    all_records=C.records(case)
    for bp in C.BERN_PATHS:
        for assigned in _bern_origins(all_records,bp):
            bgroup=() if bp=='NONE' else (('B',bp,assigned),)
            remaining=tuple(r for r in all_records if r not in assigned)
            for parts in _ppp_assignments(case,remaining):
                yield bp,bgroup+parts


def _physical_prior(case,groups):
    """Direct physical covariance; NOT an independent-innovations construction.

    Gaussian coordinates: F0,F1,Z,B0,B1, followed by every detected
    object's physical state(s). Each object's state is a linear field response
    plus an independent birth/process residual, with cross-object correlations
    induced by F. Sensor residual B persists across target marks.
    """
    f=case['field'];r=case['sensor_residual'];p=case['parameters']
    mf0=float(f['initial_mean'])
    mf1=float(f['transition_a'])*mf0+float(f['transition_offset'])
    vf0=f['initial_sd']**2
    covf=np.array([[vf0,f['transition_a']*vf0],
                   [f['transition_a']*vf0,f['transition_a']**2*vf0+f['transition_sd']**2]],dtype=float)
    covb=np.array([[r['sd_epoch0']**2,r['cross_epoch_rho']*r['sd_epoch0']*r['sd_epoch1']],
                   [r['cross_epoch_rho']*r['sd_epoch0']*r['sd_epoch1'],r['sd_epoch1']**2]],dtype=float)
    objs=sorted((g for g in groups if g[0] in ('B','P')),key=C.group_key)
    names=['F0','F1','Z','B0','B1']
    means=[mf0,mf1,0.,0.,0.]
    lin=[]
    noise=[]
    record_map={}
    for origin,path,recs in objs:
        if path=='1':
            coeff=np.array([0.,p['field_birth_gain']]);
            ix=len(means)
            means.append(p['ppp_late_mean1']+p['field_birth_gain']*mf1)
            names.append(f'{origin}:{path}:{recs}:X1')
            lin.append(coeff)
            noise.append((ix,ix,p['ppp_late_sd1']**2))
            rec_indices={1:ix}
        else:
            birth_mu=p['bernoulli_birth_mean0'] if origin=='B' else p['ppp_birth_mean0']
            birth_var=(p['bernoulli_birth_sd0'] if origin=='B' else p['ppp_birth_sd0'])**2
            g=p['field_birth_gain'];a=p['process_a'];h=p['field_transition_gain']
            ix=len(means)
            means.append(birth_mu+g*mf0)
            names.append(f'{origin}:{path}:{recs}:X0')
            lin.append(np.array([g,0.]))
            noise.append((ix,ix,birth_var))
            rec_indices={0:ix}
            if path=='01':
                jx=len(means)
                means.append(a*(birth_mu+g*mf0)+h*mf1)
                names.append(f'{origin}:{path}:{recs}:X1')
                lin.append(np.array([a*g,h]))
                noise.append((ix,jx,a*birth_var))
                noise.append((jx,jx,a*a*birth_var+p['process_sd']**2))
                rec_indices[1]=jx
        for record in recs:
            record_map[record]=rec_indices[C.EPOCH[record[0]]]
    n=len(means)
    P=np.zeros((n,n))
    P[:2,:2]=covf
    P[2,2]=p['shared_nuisance_sd']**2
    P[3:5,3:5]=covb
    if lin:
        L=np.vstack(lin)
        P[:2,5:]=covf@L.T
        P[5:,:2]=P[:2,5:].T
        P[5:,5:]=L@covf@L.T
    for a,b,val in noise:
        P[a,b]+=val
        if a!=b:P[b,a]+=val
    return names,np.array(means,dtype=float),P,record_map


def _component(case,bpath,groups):
    bpw=C.bern_weights(case)[bpath]
    bern=[g for g in groups if g[0]=='B']
    bdet=bern[0][2] if bern else ()
    if (bpath=='NONE' and bern) or (bpath!='NONE' and (len(bern)!=1 or bern[0][1]!=bpath)):
        return None
    bw=bpw*C.pattern(case,bpath,bdet)
    if bw<=0:return None
    logw=C.void_term(case)+math.log(bw)
    rates=C.rates(case)
    for kind,path,recs in groups:
        if kind=='P':
            w=rates[path]*C.pattern(case,path,recs)
            if w<=0:return None
            logw+=math.log(w)
        elif kind=='C':
            op,j=recs[0]
            sensor=case['opportunities'][op]
            if sensor['status']!='ACTIVE' or sensor['clutter_rate']<=0:return None
            logw+=math.log(sensor['clutter_rate'])
            logw+=C.gaussian_log_density(case['observations'][op][j],sensor['clutter_mean'],sensor['clutter_sd']**2)
    names,mean,P,which=_physical_prior(case,groups)
    N=len(mean);eye=np.eye(N)
    for rec in sorted(which):
        op,k=rec;s=case['opportunities'][op];epoch=C.EPOCH[op]
        h=np.zeros(N)
        h[epoch]=s['field_gain']
        h[2]=s['nuisance_gain']
        h[3+epoch]=s['residual_gain']
        h[which[rec]]=s['state_gain']
        noise=s['mark_sd']**2
        residual=case['observations'][op][k]-h@mean
        innovation=float(h@P@h+noise)
        if innovation<=0 or not math.isfinite(innovation):
            raise C.Refusal('R74_A_NONPOSITIVE_INNOVATION')
        logw+=C.gaussian_log_density(residual,0.,innovation)
        gain=P@h/innovation
        mean=mean+gain*residual
        J=eye-np.outer(gain,h)
        P=J@P@J.T+noise*np.outer(gain,gain)
        P=(P+P.T)*.5
    if not np.isfinite(P).all() or np.linalg.eigvalsh(P).min() < -1e-10:
        raise C.Refusal('R74_A_NONPSD_POSTERIOR')
    return {
        'id':C.term_id(bpath,groups),'bernoulli_path':bpath,
        'groups':[[kind,path,[[op,k] for op,k in recs]]
                  for kind,path,recs in sorted(groups,key=C.group_key)],
        'coordinates':names,'log_mass':float(logw),
        'mean':mean.tolist(),'covariance':P.tolist(),
        'detected_ppp_objects':sum(g[0]=='P' for g in groups),
        'bernoulli_exists':bpath!='NONE','bernoulli_alive_epoch1':bpath=='01'
    }


def _mixture(rows):
    """Law-of-total-covariance for the common continuous field/nuisance block."""
    mean=np.zeros(5)
    for item in rows:
        mean+=item['probability']*np.array(item['mean'][:5])
    cov=np.zeros((5,5))
    for item in rows:
        m=np.array(item['mean'][:5]);P=np.array(item['covariance'])[:5,:5]
        d=m-mean
        cov+=item['probability']*(P+np.outer(d,d))
    return mean.tolist(),((cov+cov.T)*.5).tolist()


def solve(raw):
    c=C.validate(raw)
    rows=[]
    for bp,groups in _hypotheses(c):
        part=_component(c,bp,groups)
        if part is not None:rows.append(part)
    if not rows or len(rows)>15000:raise C.Refusal('R74_A_POSTERIOR_SUPPORT_OR_BUDGET')
    peak=max(t['log_mass'] for t in rows)
    if not math.isfinite(peak) or peak < -700:raise C.Refusal('R74_A_NUMERICAL_SUPPORT')
    logz=peak+math.log(math.fsum(math.exp(t['log_mass']-peak) for t in rows))
    if not math.isfinite(logz) or logz < -700:raise C.Refusal('R74_A_TINY_EVIDENCE')
    for item in rows:item['probability']=math.exp(item['log_mass']-logz)
    rows.sort(key=lambda r:r['id'])
    if len({row['id'] for row in rows})!=len(rows):raise C.Refusal('R74_A_DUPLICATE_ORIGIN')
    m,V=_mixture(rows)
    return {'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,
            'model_identity':C.model_identity(c),'observation_identity':C.observation_identity(c),
            'algorithm':'A_BERNOULLI_FIRST_DIRECT_PHYSICAL_COVARIANCE_SEQUENTIAL_JOSEPH',
            'log_evidence_density':logz,'evidence_density':math.exp(logz),
            'components':rows,'common_coordinates':['F0','F1','Z','B0','B1'],
            'common_posterior_mean':m,'common_posterior_covariance':V,
            'undetected_ppp_conditional_path_rates':C.undetected_rate_by_path(c),
            'unconditional_undetected_PPP_claim':False,
            'physical_epochs':[0,1],'number_of_physical_transitions':1,
            'field_representation':'CONTINUOUS_GAUSSIAN_MARKOV_TWO_EPOCH',
            'sensor_residual_representation':C.COVARIANCE_SCOPE,
            'numeric_scope':C.NUMERIC_SCOPE,'runtime_registered':False,
            'scientific_qualification':False,'programme_release':C.RELEASE}
