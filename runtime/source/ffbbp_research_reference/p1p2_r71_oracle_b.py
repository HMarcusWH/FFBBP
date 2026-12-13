"""R7.1 independent B oracle: record-first source placement and innovation-basis batch integration.

Does not import the R7.1 A enumerator, weights or filter. Physical-path labels
are formed during record assignment. Gaussian evidence is a batch covariance
calculation; the posterior uses separate precision algebra in independent
birth/process innovation coordinates, then maps back to physical trajectories.
"""
from __future__ import annotations

import math
import numpy as np
from ffbbp import p1p2_r71_contract as C


def _assign(case,bpath):
    marks=C.records(case)
    initial=() if bpath=='NONE' else (('B',bpath,()),)
    def walk(k,groups):
        if k==len(marks):
            yield groups
            return
        rec=marks[k]
        op=rec[0];epoch=C.EPOCH[op]
        # Clutter from this opportunity; never linked across records.
        yield from walk(k+1,groups+(('C','-',(rec,)),))
        # Existing Bernoulli can receive at most one mark per opportunity.
        for ix,(kind,path,recs) in enumerate(groups):
            if (kind=='B' and epoch in C.PATH_EPOCHS[path] and
                    all(p!=op for p,_ in recs)):
                updated=groups[:ix]+((kind,path,recs+(rec,)),)+groups[ix+1:]
                yield from walk(k+1,updated)
        # Each existing PPP cluster is one physical object with one mark per
        # sensor opportunity; linking across epochs does not add a state step.
        for ix,(kind,path,recs) in enumerate(groups):
            if kind=='P' and epoch in C.PATH_EPOCHS[path] and all(p!=op for p,_ in recs):
                updated=groups[:ix]+((kind,path,recs+(rec,)),)+groups[ix+1:]
                yield from walk(k+1,updated)
        # First observed return of a new PPP object; the object's *unobserved*
        # birth/survival history is part of its class rather than a hard label.
        for path in C.PPP_PATHS:
            if epoch in C.PATH_EPOCHS[path]:
                yield from walk(k+1,groups+(('P',path,(rec,)),))
    yield from walk(0,initial)


def _prob_detect(case,path,recs):
    if path=='NONE':return 1. if not recs else 0.
    if len({op for op,_ in recs})!=len(recs):return 0.
    selected={op for op,_ in recs}
    product=1.
    for op in C.OPPORTUNITIES:
        if C.EPOCH[op] not in C.PATH_EPOCHS[path]:
            if op in selected:return 0.
            continue
        o=case['opportunities'][op]
        p=o['detection_prob'] if o['status']=='ACTIVE' else 0.
        product*=p if op in selected else 1-p
    return product


def _prior_and_linear_map(case,groups,i,j):
    """Build independent innovations; all primitive coordinates have diagonal prior.

    Physical state X1 of a surviving target is a *single* A*X0 + F1 + Q draw.
    R7.1 reference A constructs a correlated physical prior directly instead.
    """
    p=case['parameters'];f0=case['field_states'][i];f1=case['field_states'][j]
    objects=sorted((g for g in groups if g[0] in ('B','P')),key=C.group_key)
    phys_names=['Z'];phys_mean=[0.]
    latent_variances=[p['shared_nuisance_sd']**2]
    maps=[[(0,1.)]]
    record_to_row={}
    for source,path,recs in objects:
        if path=='1':
            center=p['ppp_late_mean1']+p['field_birth_gain']*f1
            v=p['ppp_late_sd1']**2
            col=len(latent_variances);latent_variances.append(v)
            index=len(phys_mean)
            phys_mean.append(center)
            phys_names.append(f'{source}:{path}:{recs}:X1')
            maps.append([(col,1.)]);state_cols={1:index}
        else:
            center=(p['bernoulli_birth_mean0'] if source=='B' else p['ppp_birth_mean0'])+p['field_birth_gain']*f0
            v=(p['bernoulli_birth_sd0'] if source=='B' else p['ppp_birth_sd0'])**2
            col=len(latent_variances);latent_variances.append(v)
            index=len(phys_mean)
            phys_mean.append(center)
            phys_names.append(f'{source}:{path}:{recs}:X0')
            maps.append([(col,1.)]);state_cols={0:index}
            if path=='01':
                pcol=len(latent_variances);latent_variances.append(p['process_sd']**2)
                index1=len(phys_mean)
                phys_mean.append(p['process_a']*center+p['field_transition_gain']*f1)
                phys_names.append(f'{source}:{path}:{recs}:X1')
                maps.append([(col,p['process_a']),(pcol,1.)]);state_cols[1]=index1
        for record in recs:
            record_to_row[record]=state_cols[C.EPOCH[record[0]]]
    transform=np.zeros((len(phys_names),len(latent_variances)))
    for row,parts in enumerate(maps):
        for col,coef in parts:transform[row,col]=coef
    return phys_names,np.array(phys_mean),transform,np.array(latent_variances),record_to_row


def _compute(case,bpath,groups,fi0,fi1):
    q=case['parameters']
    fw=case['field_prior'][fi0]*case['field_transition'][fi0][fi1]
    if fw<=0:return None
    # Independent physical-history combinatorial factorization (no call to A or
    # common likelihood helper). The void term includes *detected* PPP paths
    # and all active clutter; empty/undetected PPP is retained as a process.
    masses={'0':q['ppp_initial_rate']*(1-q['ppp_survival_prob']),
            '01':q['ppp_initial_rate']*q['ppp_survival_prob'],
            '1':q['ppp_late_birth_rate']}
    logmass=math.log(fw)
    for path, lam in masses.items():
        logmass-=lam*(1-_prob_detect(case,path,()))
    for op in C.OPPORTUNITIES:
        if case['opportunities'][op]['status']=='ACTIVE':
            logmass-=case['opportunities'][op]['clutter_rate']
    bern={'NONE':1-q['bernoulli_existence'],
          '0':q['bernoulli_existence']*(1-q['bernoulli_survival_prob']),
          '01':q['bernoulli_existence']*q['bernoulli_survival_prob']}
    bgroups=[group for group in groups if group[0]=='B']
    if bpath=='NONE':
        if bgroups:return None
        bw=bern[bpath]
    else:
        if len(bgroups)!=1 or bgroups[0][1]!=bpath:return None
        bw=bern[bpath]*_prob_detect(case,bpath,bgroups[0][2])
    if bw<=0:return None
    logmass+=math.log(bw)
    for source,path,recs in groups:
        if source=='B':continue
        if source=='P':
            val=masses[path]*_prob_detect(case,path,recs)
            if val<=0:return None
            logmass+=math.log(val)
        elif source=='C':
            op,k=recs[0]
            sensor=case['opportunities'][op]
            if sensor['status']!='ACTIVE' or sensor['clutter_rate']<=0:return None
            logmass+=math.log(sensor['clutter_rate'])
            sd2=sensor['clutter_sd']**2
            y=case['observations'][op][k]
            logmass-=.5*(math.log(2*math.pi*sd2)+(y-sensor['clutter_mean'])**2/sd2)
        else:raise C.Refusal('R71_B_UNKNOWN_ORIGIN')
    coord_names,phys_mean,T,prior_variances,record_map=_prior_and_linear_map(case,groups,fi0,fi1)
    ordered=sorted(record_map)
    if ordered:
        H=np.zeros((len(ordered),len(phys_mean)))
        Ys=np.zeros(len(ordered))
        offsets=np.zeros(len(ordered))
        noise=np.zeros(len(ordered))
        for idx,(op,j) in enumerate(ordered):
            sensor=case['opportunities'][op]
            H[idx,0]=sensor['nuisance_gain']
            H[idx,record_map[(op,j)]]=sensor['state_gain']
            Ys[idx]=case['observations'][op][j]
            offsets[idx]=sensor['field_gain']*case['field_states'][fi0 if C.EPOCH[op]==0 else fi1]
            noise[idx]=sensor['mark_sd']**2
        M=H@T
        residual=Ys-offsets-H@phys_mean
        innovation=(M*prior_variances)@M.T+np.diag(noise)
        sign,det=np.linalg.slogdet(innovation)
        if sign<=0 or not np.isfinite(det):raise C.Refusal('R71_B_INNOVATION_MATRIX_INVALID')
        logmass-=.5*(len(ordered)*math.log(2*math.pi)+det+float(residual@np.linalg.solve(innovation,residual)))
        precision=np.diag(1/prior_variances)+M.T@(M/noise[:,None])
        latent_cov=np.linalg.solve(precision,np.eye(len(prior_variances)))
        latent_mean=latent_cov@(M.T@(residual/noise))
    else:
        latent_cov=np.diag(prior_variances)
        latent_mean=np.zeros(len(prior_variances))
    output_mean=phys_mean+T@latent_mean
    output_cov=T@latent_cov@T.T
    output_cov=(output_cov+output_cov.T)/2
    if not np.isfinite(output_cov).all() or np.linalg.eigvalsh(output_cov).min()<-1e-11:
        raise C.Refusal('R71_B_INVALID_PHYSICAL_COVARIANCE')
    return {
        'id':C.term_id(fi0,fi1,bpath,groups),
        'field_path':[fi0,fi1],'bernoulli_path':bpath,
        'groups':[[origin,path,[[op,k] for op,k in recs]]
                  for origin,path,recs in sorted(groups,key=C.group_key)],
        'coordinates':coord_names,'log_mass':float(logmass),
        'mean':output_mean.tolist(),'covariance':output_cov.tolist(),
        'detected_ppp_objects':sum(g[0]=='P' for g in groups),
        'bernoulli_exists':bpath!='NONE','bernoulli_alive_epoch1':bpath=='01'
    }


def solve(raw):
    case=C.validate(raw)
    results=[]
    for i in range(2):
        for j in range(2):
            for bpath in C.BERN_PATHS:
                for groups in _assign(case,bpath):
                    t=_compute(case,bpath,groups,i,j)
                    if t is not None:results.append(t)
    if not results:raise C.Refusal('R71_B_ZERO_SUPPORT')
    if len(results)>15000:raise C.Refusal('R71_B_COMPONENT_BUDGET')
    peak=max(x['log_mass'] for x in results)
    if not math.isfinite(peak) or peak<-700:raise C.Refusal('R71_B_TINY_EVIDENCE')
    relative=math.fsum(math.exp(x['log_mass']-peak) for x in results)
    logz=peak+math.log(relative)
    if not math.isfinite(logz) or logz < -700:raise C.Refusal('R71_B_EVIDENCE_PRECISION')
    for row in results:row['probability']=math.exp(row['log_mass']-logz)
    results.sort(key=lambda row:row['id'])
    if len(set(row['id'] for row in results))!=len(results):raise C.Refusal('R71_B_DUPLICATE_HYPOTHESES')
    return {
        'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,
        'model_identity':C.model_identity(case),
        'observation_identity':C.observation_identity(case),
        'algorithm':'B_RECORD_FIRST_SOURCE_PLACEMENT_BATCH_INNOVATIONS',
        'log_evidence_density':float(logz),'evidence_density':float(math.exp(logz)),
        'components':results,
        'undetected_ppp_path_rates':{path:mass*_prob_detect(case,path,()) for path,mass in
                                     {'0':case['parameters']['ppp_initial_rate']*(1-case['parameters']['ppp_survival_prob']),
                                      '01':case['parameters']['ppp_initial_rate']*case['parameters']['ppp_survival_prob'],
                                      '1':case['parameters']['ppp_late_birth_rate']}.items()},
        'physical_epochs':[0,1],'number_of_physical_transitions':1,
        'runtime_registered':False,'scientific_qualification':False,
        'programme_release':C.RELEASE
    }
