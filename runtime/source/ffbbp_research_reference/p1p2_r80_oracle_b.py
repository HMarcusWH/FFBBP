"""R8.0 B independent record-first H origins, one *batch* G/O Gaussian update,
and a 104-node explicit mixture of conditional Gaussians for the C count tilt.

Does not import A's origin enumeration, sequential updates, or Poisson integral.
Shares source-identity/validation and numerical target with A.
"""
from __future__ import annotations
import math
import numpy as np
from numpy.polynomial.hermite import hermgauss
from ffbbp import p1p2_r80_contract as C
from ffbbp_research_reference import p1p2_r74_oracle_b as HB

_X,_W=hermgauss(104)

def _paired(r):
    pool=[]
    for kind,path,recs in r['groups']:
        if kind not in ('P','B') or path not in ('1','01') or not recs:continue
        name=f"{kind}:{path}:{tuple(map(tuple,recs))}:X1"
        try:idx=r['coordinates'].index(name)
        except ValueError:raise C.Refusal('R80_B_UNRESOLVED_PATH_COORDINATE')
        pool.append(idx)
    return pool[:2] if len(pool)>=2 else []

def _tilt_innovation_basis(m,P,c,paired):
    e=c['exposure'];n=c['count']
    if e==0:return m,P,0.
    b=np.zeros(len(m));b[1]=c['field_gain'];b[2]=c['nuisance_gain'];b[-1]=c['operator_gain']
    mu=float(b@m);v=float(b@P@b)
    offset=math.log(e)+c['log_rate']+c['pair_log_rate_gain']*int(paired)
    if v<1e-15:
        L=math.exp(offset+mu)
        return m,P,n*math.log(L)-L-math.lgamma(n+1)
    nodes=mu+math.sqrt(2*v)*_X
    lam=np.exp(np.clip(offset+nodes,-700,600))
    logs=n*(offset+nodes)-lam-math.lgamma(n+1)
    maximum=float(np.max(logs));weights=_W*np.exp(logs-maximum)/math.sqrt(math.pi)
    norm=float(np.sum(weights))
    if norm<=0:raise C.Refusal('R80_B_COUNT_INTEGRAL_NO_SUPPORT')
    p=weights/norm
    # Conditional Gaussian p(X|W=w) has a fixed conditional covariance; the
    # non-Gaussian field posterior is a mixture of these conditional Gaussians.
    k=P@b/v
    conditional=P-np.outer(k,k)*v
    conditional=(conditional+conditional.T)*.5
    conditional_means=m[None,:]+(nodes-mu)[:,None]*k[None,:]
    postmean=np.sum(p[:,None]*conditional_means,axis=0)
    delta=conditional_means-postmean[None,:]
    covariance=conditional+(p[:,None]*delta).T@delta
    covariance=(covariance+covariance.T)*.5
    if np.linalg.eigvalsh(covariance).min() < -1e-9:raise C.Refusal('R80_B_TILTED_COVARIANCE_NONPSD')
    return postmean,covariance,maximum+math.log(norm)

def solve(raw):
    case=C.validate(raw)
    h=HB.solve(case['h_case'])
    result=[]
    for r in h['components']:
        paired=_paired(r);o=case['o'];g=case['g'];c=case['c']
        names=list(r['coordinates'])+['Q_OPERATOR_E1'];n=len(names)
        mu=np.array(r['mean']+[o['operator_mean']],dtype=float)
        prior=np.zeros((n,n));prior[:n-1,:n-1]=r['covariance'];prior[n-1,n-1]=o['operator_sd']**2
        logterm=0.;rows=[];y=[];sigmas=[]
        if g['status']=='SCHEDULED_MISSING':logterm+=math.log(g['missing_prob'])
        if g['status']=='ACTIVE':
            q=g['report_prob_pair'] if paired else g['report_prob_unpaired']
            logterm+=math.log(1-g['missing_prob'])
            if g['marks']:
                logterm+=math.log(q)
                row=np.zeros(n);row[1]=g['field_gain'];row[2]=g['nuisance_gain']
                if paired:row[paired[0]]+=g['pair_gain'];row[paired[1]]-=g['pair_gain']
                rows.append(row);y.append(g['marks'][0]);sigmas.append(g['noise_sd']**2)
            else:logterm+=math.log(1-q)
        if o['status']=='SCHEDULED_MISSING':logterm+=math.log(o['missing_prob'])
        if o['status']=='ACTIVE':
            logterm+=math.log(1-o['missing_prob'])
            if o['marks']:
                logterm+=math.log(o['report_prob'])
                for j,val in enumerate(o['marks']):
                    row=np.zeros(n);row[1]=o['field_gain'][j];row[2]=o['nuisance_gain'][j]
                    row[4]=o['residual_gain'][j];row[-1]=o['operator_gain'][j]
                    rows.append(row);y.append(val);sigmas.append(o['noise_sd'][j]**2)
            else:logterm+=math.log(1-o['report_prob'])
        if rows:
            D=np.vstack(rows);noise=np.asarray(sigmas);rr=np.asarray(y)-D@mu
            S=D@prior@D.T+np.diag(noise)
            sign,ld=np.linalg.slogdet(S)
            if sign<=0:raise C.Refusal('R80_B_BAD_GAUSSIAN_EVIDENCE')
            logterm-=.5*(len(y)*math.log(2*math.pi)+ld+float(rr@np.linalg.solve(S,rr)))
            precision=np.linalg.inv(prior)+D.T@(D/noise[:,None])
            postcov=np.linalg.solve(precision,np.eye(n))
            postcov=(postcov+postcov.T)*.5
            postmean=mu+postcov@D.T@(rr/noise)
        else:postmean=mu;postcov=prior
        base_m=postmean.copy();base_P=postcov.copy()
        if c['status']=='SCHEDULED_MISSING':logterm+=math.log(c['missing_prob'])
        if c['status']=='ACTIVE':
            logterm+=math.log(1-c['missing_prob'])
            postmean,postcov,lg=_tilt_innovation_basis(postmean,postcov,c,bool(paired));logterm+=lg
        result.append({'id':r['id'],'groups':r['groups'],'bernoulli_path':r['bernoulli_path'],
                       'coordinates':names,'paired_report_origins':bool(paired),
                       'gaussian_base_mean':base_m.tolist(),
                       'gaussian_base_covariance':base_P.tolist(),
                       'posterior_mean':postmean.tolist(),'posterior_covariance':postcov.tolist(),
                       'log_mass':float(r['log_mass']+logterm)})
    # Independently normalize and aggregate common field/operator moments.
    top=max(row['log_mass'] for row in result)
    logz=top+math.log(math.fsum(math.exp(row['log_mass']-top) for row in result))
    if not math.isfinite(logz) or logz<-700:raise C.Refusal('R80_B_INVALID_EVIDENCE')
    result.sort(key=lambda z:z['id'])
    for row in result:row['probability']=math.exp(row['log_mass']-logz)
    common=[0,1,2,3,4]
    mm=np.zeros(6)
    for row in result:
        m=np.asarray(row['posterior_mean']);mm+=row['probability']*m[common+[-1]]
    vv=np.zeros((6,6))
    for row in result:
        m=np.asarray(row['posterior_mean']);P=np.asarray(row['posterior_covariance'])
        sel=common+[len(m)-1];d=m[sel]-mm
        vv+=row['probability']*(P[np.ix_(sel,sel)]+np.outer(d,d))
    return {'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,'model_identity':C.model_identity(case),
            'observation_identity':C.observation_identity(case),
            'algorithm':'B_RECORD_FIRST_BATCH_PRECISION_CONDITIONAL_GAUSSIAN_MIXTURE_104',
            'log_evidence_density':float(logz),'evidence_density':float(math.exp(logz)),
            'components':result,'common_coordinates':['F0','F1','Z','B0','B1','Q_OPERATOR_E1'],
            'common_posterior_mean':mm.tolist(),'common_posterior_covariance':vv.tolist(),
            'posterior_family':'FINITE_H_ORIGIN_MIXTURE_OF_GAUSSIAN_BASES_WITH_EXACT_POISSON_FIELD_TILT',
            'unconditional_gaussian_posterior_claim':False,'unconditional_independent_ppp_claim':False,
            'physically_calibrated':False,'runtime_registered':False,'programme_release':C.RELEASE}
