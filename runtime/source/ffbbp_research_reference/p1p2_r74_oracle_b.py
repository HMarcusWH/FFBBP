"""R7.4 independent B: record-first origin enumeration and Gaussian innovation-basis batch oracle.

The Janossy partition and Bernoulli/status weights are computed independently of A.
The Gaussian model uses unit independent innovations and one batch precision update,
not A's direct physical covariance or Joseph sequential recursion.
"""
from __future__ import annotations

import math
import numpy as np
from ffbbp import p1p2_r74_contract as C


def _assign(case,bpath):
    records=C.records(case)
    initial=() if bpath=='NONE' else (('B',bpath,()),)
    def walk(i,groups):
        if i==len(records):
            yield groups
            return
        rec=records[i]
        op=rec[0];epoch=C.EPOCH[op]
        # One clutter point, no sharing.
        yield from walk(i+1,groups+(('C','-',(rec,)),))
        # Append to an existing physical origin, respecting at most one
        # target mark per physical source per observation opportunity.
        for j,(kind,path,rs) in enumerate(groups):
            if kind in ('P','B') and epoch in C.PATH_EPOCHS[path] and all(r[0]!=op for r in rs):
                revised=groups[:j]+((kind,path,rs+(rec,)),)+groups[j+1:]
                yield from walk(i+1,revised)
        # A new, previously undetected PPP physical history becomes observed.
        for path in C.PPP_PATHS:
            if epoch in C.PATH_EPOCHS[path]:
                yield from walk(i+1,groups+(('P',path,(rec,)),))
    yield from walk(0,initial)


def _det(case,path,recs):
    if path=='NONE':return 1. if not recs else 0.
    if len({op for op,_ in recs})!=len(recs):return 0.
    chosen={op for op,_ in recs}
    v=1.
    for op in C.OPPORTUNITIES:
        if C.EPOCH[op] not in C.PATH_EPOCHS[path]:
            if op in chosen:return 0.
            continue
        sens=case['opportunities'][op]
        p=float(sens['detection_prob']) if sens['status']=='ACTIVE' else 0.
        v*=p if op in chosen else 1-p
    return v


def _independent_prior(case,groups):
    """Physical coordinates = means + T @ unit independent innovations.

    Basis: F0 innovation, F1 transition innovation, Z, B0 innovation,
    B1 conditional innovation, then target independent births/process noises.
    Correlations emerge from the linear map, unlike A's physical covariance.
    """
    f=case['field'];r=case['sensor_residual'];p=case['parameters']
    basis=['Uf0','Uf1','Uz','Ub0','Ub1']
    L=np.zeros((5,5))
    L[0,0]=f['initial_sd']
    L[1,0]=f['transition_a']*f['initial_sd']
    L[1,1]=f['transition_sd']
    L[2,2]=p['shared_nuisance_sd']
    L[3,3]=r['sd_epoch0']
    L[4,3]=r['sd_epoch1']*r['cross_epoch_rho']
    L[4,4]=r['sd_epoch1']*math.sqrt(1-r['cross_epoch_rho']**2)
    mf0=f['initial_mean'];mf1=f['transition_a']*mf0+f['transition_offset']
    names=['F0','F1','Z','B0','B1']
    means=[mf0,mf1,0.,0.,0.]
    obj=sorted((g for g in groups if g[0] in ('P','B')),key=C.group_key)
    record_map={}
    rows=[L[j].copy() for j in range(5)]
    # Build an expandable innovation matrix, each new noise gets a unique column.
    for source,path,recs in obj:
        start=len(means)
        if path=='1':
            names.append(f'{source}:{path}:{recs}:X1')
            means.append(p['ppp_late_mean1']+p['field_birth_gain']*mf1)
            row=p['field_birth_gain']*rows[1].copy()
            rows.append(row)
            for z in range(len(rows)):rows[z]=np.pad(rows[z],(0,1))
            rows[-1][-1]=p['ppp_late_sd1']
            state={1:start}
        else:
            mean0=p['bernoulli_birth_mean0'] if source=='B' else p['ppp_birth_mean0']
            sd0=p['bernoulli_birth_sd0'] if source=='B' else p['ppp_birth_sd0']
            names.append(f'{source}:{path}:{recs}:X0')
            means.append(mean0+p['field_birth_gain']*mf0)
            row=p['field_birth_gain']*rows[0].copy()
            rows.append(row)
            for z in range(len(rows)):rows[z]=np.pad(rows[z],(0,1))
            rows[-1][-1]=sd0
            state={0:start}
            if path=='01':
                a=p['process_a'];h=p['field_transition_gain']
                names.append(f'{source}:{path}:{recs}:X1')
                means.append(a*(mean0+p['field_birth_gain']*mf0)+h*mf1)
                row=a*rows[-1]+h*rows[1]
                rows.append(row.copy())
                for z in range(len(rows)):rows[z]=np.pad(rows[z],(0,1))
                rows[-1][-1]=p['process_sd']
                state[1]=len(means)-1
        for rec in recs:
            record_map[rec]=state[C.EPOCH[rec[0]]]
    T=np.vstack(rows)
    return names,np.array(means,dtype=float),T,record_map


def _one(case,bp,groups):
    p=case['parameters']
    fw={'0':p['ppp_initial_rate']*(1-p['ppp_survival_prob']),
        '01':p['ppp_initial_rate']*p['ppp_survival_prob'],
        '1':p['ppp_late_birth_rate']}
    # The normalized Janossy void is the sum of all detected-path PPP
    # intensities and all active clutter Poisson rates; undetected
    # PPP trajectories remain analytically integrated, not truncated.
    logw=-sum(lam*(1-_det(case,path,())) for path,lam in fw.items())
    logw-=sum(case['opportunities'][op]['clutter_rate'] for op in C.OPPORTUNITIES
              if case['opportunities'][op]['status']=='ACTIVE')
    bw={'NONE':1-p['bernoulli_existence'],
        '0':p['bernoulli_existence']*(1-p['bernoulli_survival_prob']),
        '01':p['bernoulli_existence']*p['bernoulli_survival_prob']}
    bgroup=[g for g in groups if g[0]=='B']
    if bp=='NONE':
        if bgroup:return None
        bern_w=bw[bp]
    else:
        if len(bgroup)!=1 or bgroup[0][1]!=bp:return None
        bern_w=bw[bp]*_det(case,bp,bgroup[0][2])
    if bern_w<=0:return None
    logw+=math.log(bern_w)
    for kind,path,recs in groups:
        if kind=='B':continue
        if kind=='P':
            w=fw[path]*_det(case,path,recs)
            if w<=0:return None
            logw+=math.log(w)
        elif kind=='C':
            op,k=recs[0];s=case['opportunities'][op]
            if s['status']!='ACTIVE' or s['clutter_rate']<=0:return None
            logw+=math.log(s['clutter_rate'])
            var=s['clutter_sd']**2;y=case['observations'][op][k]
            logw-=.5*(math.log(2*math.pi*var)+(y-s['clutter_mean'])**2/var)
        else:raise C.Refusal('R74_B_INVALID_ORIGIN_KIND')
    names,means,T,which=_independent_prior(case,groups)
    ordered=sorted(which)
    if ordered:
        H=np.zeros((len(ordered),len(means)))
        y=np.zeros(len(ordered));noise=np.zeros(len(ordered))
        for j,(op,k) in enumerate(ordered):
            s=case['opportunities'][op];epoch=C.EPOCH[op]
            H[j,epoch]=s['field_gain']
            H[j,2]=s['nuisance_gain']
            H[j,3+epoch]=s['residual_gain']
            H[j,which[(op,k)]]=s['state_gain']
            y[j]=case['observations'][op][k]
            noise[j]=s['mark_sd']**2
        M=H@T
        resid=y-H@means
        S=M@M.T+np.diag(noise)
        sign,ld=np.linalg.slogdet(S)
        if sign<=0 or not np.isfinite(ld):raise C.Refusal('R74_B_NONPOSITIVE_INNOVATION_MATRIX')
        logw-=.5*(len(y)*math.log(2*math.pi)+ld+float(resid@np.linalg.solve(S,resid)))
        prec=np.eye(T.shape[1])+M.T@(M/noise[:,None])
        latent_cov=np.linalg.solve(prec,np.eye(T.shape[1]))
        latent_mean=latent_cov@(M.T@(resid/noise))
    else:
        latent_cov=np.eye(T.shape[1]);latent_mean=np.zeros(T.shape[1])
    postmean=means+T@latent_mean
    postcov=T@latent_cov@T.T
    postcov=(postcov+postcov.T)*.5
    if not np.isfinite(postcov).all() or np.linalg.eigvalsh(postcov).min() < -1e-10:
        raise C.Refusal('R74_B_NONPSD_POSTERIOR')
    return {'id':C.term_id(bp,groups),'bernoulli_path':bp,
            'groups':[[kind,path,[[op,k] for op,k in recs]]
                      for kind,path,recs in sorted(groups,key=C.group_key)],
            'coordinates':names,'log_mass':float(logw),
            'mean':postmean.tolist(),'covariance':postcov.tolist(),
            'detected_ppp_objects':sum(g[0]=='P' for g in groups),
            'bernoulli_exists':bp!='NONE','bernoulli_alive_epoch1':bp=='01'}


def solve(raw):
    case=C.validate(raw)
    rows=[]
    for bp in C.BERN_PATHS:
        for groups in _assign(case,bp):
            r=_one(case,bp,groups)
            if r is not None:rows.append(r)
    if not rows or len(rows)>15000:raise C.Refusal('R74_B_POSTERIOR_SUPPORT_OR_BUDGET')
    top=max(t['log_mass'] for t in rows)
    if not math.isfinite(top) or top < -700:raise C.Refusal('R74_B_NUMERICAL_SUPPORT')
    logz=top+math.log(math.fsum(math.exp(t['log_mass']-top) for t in rows))
    if not math.isfinite(logz) or logz<-700:raise C.Refusal('R74_B_TINY_EVIDENCE')
    for r in rows:r['probability']=math.exp(r['log_mass']-logz)
    rows.sort(key=lambda r:r['id'])
    if len(set(row['id'] for row in rows))!=len(rows):raise C.Refusal('R74_B_DUPLICATE_ORIGIN')
    mean=np.zeros(5)
    for row in rows:mean+=row['probability']*np.asarray(row['mean'][:5])
    covariance=np.zeros((5,5))
    for row in rows:
        d=np.asarray(row['mean'][:5])-mean
        covariance+=row['probability']*(np.asarray(row['covariance'])[:5,:5]+np.outer(d,d))
    covariance=(covariance+covariance.T)*.5
    return {'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,
            'model_identity':C.model_identity(case),'observation_identity':C.observation_identity(case),
            'algorithm':'B_RECORD_FIRST_INDEPENDENT_INNOVATION_BATCH_PRECISION',
            'log_evidence_density':float(logz),'evidence_density':float(math.exp(logz)),
            'components':rows,'common_coordinates':['F0','F1','Z','B0','B1'],
            'common_posterior_mean':mean.tolist(),
            'common_posterior_covariance':covariance.tolist(),
            'undetected_ppp_conditional_path_rates':{
                '0':case['parameters']['ppp_initial_rate']*(1-case['parameters']['ppp_survival_prob'])*_det(case,'0',()),
                '01':case['parameters']['ppp_initial_rate']*case['parameters']['ppp_survival_prob']*_det(case,'01',()),
                '1':case['parameters']['ppp_late_birth_rate']*_det(case,'1',())},
            'unconditional_undetected_PPP_claim':False,
            'physical_epochs':[0,1],'number_of_physical_transitions':1,
            'field_representation':'CONTINUOUS_GAUSSIAN_MARKOV_TWO_EPOCH',
            'sensor_residual_representation':C.COVARIANCE_SCOPE,
            'numeric_scope':C.NUMERIC_SCOPE,'runtime_registered':False,
            'scientific_qualification':False,'programme_release':C.RELEASE}
