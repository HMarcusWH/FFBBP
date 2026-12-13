"""R8.0 A: inherited Bernoulli-first H-origin oracle + sequential G/O Joseph +
Poisson likelihood tilt of the *entire* continuous-field posterior.

The tilted posterior is NOT Gaussian. The stored Gaussian base and the scalar
Poisson tilt together represent its density; mean/cov are exact tilt integrals
up to the declared numerical quadrature, never a Gaussian closure claim.
"""
from __future__ import annotations
import math
import numpy as np
from numpy.polynomial.hermite import hermgauss
from ffbbp import p1p2_r74_ref_a as HA, p1p2_r80_contract as C

_NODES,_WEIGHTS=hermgauss(56)
_LOG2PI=math.log(2*math.pi)

def _source_rows(r):
    coords=r['coordinates'];chosen=[]
    for typ,path,records in r['groups']:
        if typ=='C' or not records or path not in ('01','1'):continue
        key=f"{typ}:{path}:{tuple((op,k) for op,k in records)}:X1"
        if key not in coords:raise C.Refusal('R80_A_MISSING_PHYSICAL_COORDINATE')
        chosen.append(coords.index(key))
    return chosen[:2] if len(chosen)>=2 else []

def _assimilate(m,P,linear,value,var):
    s=float(linear@P@linear+var)
    if not math.isfinite(s) or s<=0:raise C.Refusal('R80_A_GAUSSIAN_INNOVATION')
    r=value-float(linear@m);K=P@linear/s
    nm=m+K*r;E=np.eye(len(m))-np.outer(K,linear)
    NP=E@P@E.T+var*np.outer(K,K)
    NP=(NP+NP.T)*0.5
    return nm,NP,-0.5*(_LOG2PI+math.log(s)+r*r/s)

def _count_tilt(m,P,family,paired):
    n=family['count'];e=family['exposure']
    if e==0:return m,P,0.0
    b=np.zeros(len(m));b[1]=family['field_gain'];b[2]=family['nuisance_gain'];b[-1]=family['operator_gain']
    v=float(b@P@b);mu=float(b@m)
    offset=math.log(e)+family['log_rate']+family['pair_log_rate_gain']*int(paired)
    if v<1e-15:
        rate=math.exp(offset+mu)
        return m,P,n*math.log(rate)-rate-math.lgamma(n+1)
    w=mu+math.sqrt(2*v)*_NODES
    rate=np.exp(np.clip(offset+w,-700,600))
    ll=-rate+n*(offset+w)-math.lgamma(n+1)
    peak=float(np.max(ll))
    z=_WEIGHTS*np.exp(ll-peak)/math.sqrt(math.pi)
    total=float(np.sum(z))
    if total<=0:raise C.Refusal('R80_A_NO_C_QUADRATURE_SUPPORT')
    pr=z/total;d=w-mu
    dm=float(np.sum(pr*d));vd=float(np.sum(pr*d*d)-dm*dm)
    if vd<-1e-9:raise C.Refusal('R80_A_BAD_TILTED_VARIANCE')
    pb=P@b
    nm=m+(pb/v)*dm
    NP=P+np.outer(pb,pb)*(max(vd,0.)-v)/(v*v)
    NP=(NP+NP.T)*.5
    if np.linalg.eigvalsh(NP).min() < -1e-9:raise C.Refusal('R80_A_TILTED_COVARIANCE_NONPSD')
    return nm,NP,peak+math.log(total)

def solve(raw):
    case=C.validate(raw);h=HA.solve(case['h_case']);out=[]
    for r in h['components']:
        co=list(r['coordinates'])+['Q_OPERATOR_E1'];n=len(co)
        m=np.asarray(list(r['mean'])+[case['o']['operator_mean']],dtype=float)
        P=np.zeros((n,n));P[:-1,:-1]=r['covariance'];P[-1,-1]=case['o']['operator_sd']**2
        paired=_source_rows(r);g=case['g'];o=case['o'];cf=case['c']
        loglike=0.0
        if g['status']=='SCHEDULED_MISSING':loglike+=math.log(g['missing_prob'])
        elif g['status']=='ACTIVE':
            loglike+=math.log1p(-g['missing_prob'])
            p=g['report_prob_pair'] if paired else g['report_prob_unpaired']
            if not g['marks']:loglike+=math.log1p(-p)
            else:
                loglike+=math.log(p)
                row=np.zeros(n);row[1]=g['field_gain'];row[2]=g['nuisance_gain']
                if paired:
                    row[paired[0]]+=g['pair_gain'];row[paired[1]]-=g['pair_gain']
                m,P,lg=_assimilate(m,P,row,g['marks'][0],g['noise_sd']**2);loglike+=lg
        if o['status']=='SCHEDULED_MISSING':loglike+=math.log(o['missing_prob'])
        elif o['status']=='ACTIVE':
            loglike+=math.log1p(-o['missing_prob'])
            if not o['marks']:loglike+=math.log1p(-o['report_prob'])
            else:
                loglike+=math.log(o['report_prob'])
                for j,y in enumerate(o['marks']):
                    row=np.zeros(n);row[1]=o['field_gain'][j];row[2]=o['nuisance_gain'][j]
                    row[4]=o['residual_gain'][j];row[-1]=o['operator_gain'][j]
                    m,P,lg=_assimilate(m,P,row,y,o['noise_sd'][j]**2);loglike+=lg
        # Preserve the Gaussian *base* after H/G/O. The C posterior is non-Gaussian.
        base_m=m.copy();base_P=P.copy()
        if cf['status']=='SCHEDULED_MISSING':loglike+=math.log(cf['missing_prob'])
        elif cf['status']=='ACTIVE':
            loglike+=math.log1p(-cf['missing_prob'])
            m,P,lg=_count_tilt(m,P,cf,bool(paired));loglike+=lg
        out.append({'id':r['id'],'groups':r['groups'],'bernoulli_path':r['bernoulli_path'],
                    'coordinates':co,'paired_report_origins':bool(paired),
                    'gaussian_base_mean':base_m.tolist(),
                    'gaussian_base_covariance':base_P.tolist(),
                    'posterior_mean':m.tolist(),'posterior_covariance':P.tolist(),
                    'log_mass':float(r['log_mass']+loglike)})
    return _final(case,out,'A_BERNOULLI_FIRST_JOSEPH_G_O_SCALAR_POISSON_TILT_56')

def _final(case,rows,algorithm):
    if not rows:raise C.Refusal('R80_EMPTY_COMPONENTS')
    top=max(t['log_mass'] for t in rows)
    if not math.isfinite(top):raise C.Refusal('R80_NONFINITE_MASS')
    total=math.fsum(math.exp(t['log_mass']-top) for t in rows)
    logz=top+math.log(total)
    if not math.isfinite(logz) or logz<-700:raise C.Refusal('R80_UNDERFLOW_EVIDENCE')
    for r in rows:r['probability']=math.exp(r['log_mass']-logz)
    rows.sort(key=lambda a:a['id'])
    mm=np.zeros(6)
    for r in rows:mm+=r['probability']*np.asarray(r['posterior_mean'][:5]+[r['posterior_mean'][-1]])
    vv=np.zeros((6,6));indices=lambda n:[0,1,2,3,4,n-1]
    for r in rows:
        ns=len(r['posterior_mean']);sub=np.asarray(r['posterior_covariance'])[np.ix_(indices(ns),indices(ns))]
        d=np.asarray(r['posterior_mean'][:5]+[r['posterior_mean'][-1]])-mm
        vv+=r['probability']*(sub+np.outer(d,d))
    return {'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,'model_identity':C.model_identity(case),
            'observation_identity':C.observation_identity(case),'algorithm':algorithm,
            'log_evidence_density':float(logz),'evidence_density':float(math.exp(logz)),
            'components':rows,'common_coordinates':['F0','F1','Z','B0','B1','Q_OPERATOR_E1'],
            'common_posterior_mean':mm.tolist(),'common_posterior_covariance':vv.tolist(),
            'posterior_family':'FINITE_H_ORIGIN_MIXTURE_OF_GAUSSIAN_BASES_WITH_EXACT_POISSON_FIELD_TILT',
            'unconditional_gaussian_posterior_claim':False,'unconditional_independent_ppp_claim':False,
            'physically_calibrated':False,'runtime_registered':False,'programme_release':C.RELEASE}
