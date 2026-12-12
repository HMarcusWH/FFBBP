"""Third, separately organized R8.0 checks: direct 6D Gaussian conditioning
and adaptive scalar integration of a Poisson--lognormal count mixture.

No A/B joint-oracle import and no use of their Gaussian or quadrature code.
These are deliberately restricted *no-H-mark* analytic/adaptive witnesses.
"""
from __future__ import annotations
import math
import numpy as np
from scipy.integrate import quad
from ffbbp import p1p2_r80_contract as C


def null_h_evidence(raw):
    h=raw['h_case']
    if any(h['observations'][op] for op in C.H.OPPORTUNITIES if h['observations'][op] is not None):
        raise ValueError('WITNESS_REQUIRES_ZERO_H_MARKS')
    p=h['parameters']
    rates={'0':p['ppp_initial_rate']*(1-p['ppp_survival_prob']),
           '01':p['ppp_initial_rate']*p['ppp_survival_prob'],
           '1':p['ppp_late_birth_rate']}
    epochs={'0':(0,),'01':(0,1),'1':(1,)}
    def miss(path):
        if path=='NONE':return 1.
        product=1.
        for op in C.H.OPPORTUNITIES:
            if C.H.EPOCH[op] in epochs[path] and h['opportunities'][op]['status']=='ACTIVE':
                product*=1-h['opportunities'][op]['detection_prob']
        return product
    w={'NONE':1-p['bernoulli_existence'],
       '0':p['bernoulli_existence']*(1-p['bernoulli_survival_prob']),
       '01':p['bernoulli_existence']*p['bernoulli_survival_prob']}
    cvoid=sum(h['opportunities'][op]['clutter_rate'] for op in C.H.OPPORTUNITIES
              if h['opportunities'][op]['status']=='ACTIVE')
    return math.exp(-sum(v*(1-miss(k)) for k,v in rates.items())-cvoid)*sum(v*miss(k) for k,v in w.items())


def common_prior(raw):
    h=raw['h_case'];f=h['field'];p=h['parameters'];b=h['sensor_residual'];o=raw['o']
    fm=f['initial_mean'];a=f['transition_a']
    means=np.array([fm,a*fm+f['transition_offset'],0.,0.,0.,o['operator_mean']])
    V=np.zeros((6,6))
    V[0,0]=f['initial_sd']**2;V[0,1]=V[1,0]=a*V[0,0]
    V[1,1]=a*a*V[0,0]+f['transition_sd']**2
    V[2,2]=p['shared_nuisance_sd']**2
    V[3,3]=b['sd_epoch0']**2;V[4,4]=b['sd_epoch1']**2
    V[3,4]=V[4,3]=b['cross_epoch_rho']*b['sd_epoch0']*b['sd_epoch1']
    V[5,5]=o['operator_sd']**2
    return means,V


def gaussian_G_O_null_H(raw):
    case=C.validate(raw);g=case['g'];o=case['o'];c=case['c']
    if c['status']!='UNAVAILABLE' or g['status']!='ACTIVE' or len(g['marks'])!=1 or o['status']!='ACTIVE' or len(o['marks'])!=2:
        raise ValueError('WITNESS_G_O_REQUIRES_ACTIVE_MARKS_AND_C_UNAVAILABLE')
    m,P=common_prior(case)
    D=np.zeros((3,6));D[0,1]=g['field_gain'];D[0,2]=g['nuisance_gain']
    for i in (0,1):
        D[i+1,1]=o['field_gain'][i];D[i+1,2]=o['nuisance_gain'][i]
        D[i+1,4]=o['residual_gain'][i];D[i+1,5]=o['operator_gain'][i]
    v=np.array([g['marks'][0]]+o['marks'])
    noise=np.array([g['noise_sd']**2]+[z*z for z in o['noise_sd']])
    innovation=D@P@D.T+np.diag(noise)
    det=np.linalg.det(innovation)
    if det<=0:raise ValueError('BAD_GAUSSIAN_INNOVATION')
    inv=np.linalg.inv(innovation);r=v-D@m
    logpdf=-.5*(len(v)*math.log(2*math.pi)+math.log(det)+float(r@inv@r))
    K=P@D.T@inv
    postm=m+K@r
    postP=P-K@D@P
    postP=(postP+postP.T)*.5
    logfactor=math.log1p(-g['missing_prob'])+math.log(g['report_prob_unpaired'])
    logfactor+=math.log1p(-o['missing_prob'])+math.log(o['report_prob'])
    return {'log_evidence_density':math.log(null_h_evidence(case))+logfactor+logpdf,
            'mean':postm.tolist(),'covariance':postP.tolist(),
            'nonzero_conditional_G_O_correlation':float(innovation[0,1]),
            'backward_smoothing_F0_delta':float(postm[0]-m[0])}


def adaptive_count_only_null_H(raw):
    case=C.validate(raw);c=case['c'];g=case['g'];o=case['o']
    if (c['status']!='ACTIVE' or g['status']!='UNAVAILABLE' or o['status']!='UNAVAILABLE'):
        raise ValueError('WITNESS_C_ONLY_REQUIRED')
    m,P=common_prior(case)
    b=np.array([0.,c['field_gain'],c['nuisance_gain'],0.,0.,c['operator_gain']])
    mean=float(b@m);var=float(b@P@b)
    if var<=0:raise ValueError('WITNESS_REQUIRES_NONZERO_C_LATENT_VARIANCE')
    logoffset=math.log(c['exposure'])+c['log_rate']  # no detected H objects, so pair=false
    n=c['count']
    def kernel(z):
        w=mean+math.sqrt(var)*z
        lam=math.exp(logoffset+w)
        return math.exp(-.5*z*z)/math.sqrt(2*math.pi)*math.exp(-lam+n*math.log(lam)-math.lgamma(n+1))
    raw0=quad(kernel,-12.,12.,epsabs=2e-13,epsrel=2e-13,limit=300)[0]
    raw1=quad(lambda z:z*kernel(z),-12.,12.,epsabs=2e-13,epsrel=2e-13,limit=300)[0]
    raw2=quad(lambda z:z*z*kernel(z),-12.,12.,epsabs=2e-13,epsrel=2e-13,limit=300)[0]
    raw3=quad(lambda z:z**3*kernel(z),-12.,12.,epsabs=2e-13,epsrel=2e-13,limit=300)[0]
    if raw0<=0:raise ValueError('WITNESS_ZERO_EVIDENCE')
    zmean=raw1/raw0;zvar=raw2/raw0-zmean*zmean
    zthird=raw3/raw0-3*zmean*(raw2/raw0)+2*zmean**3
    pb=P@b/math.sqrt(var)
    postm=m+pb*zmean
    postP=P+np.outer(pb,pb)*(zvar-1)
    return {'log_evidence_density':math.log(null_h_evidence(case))+math.log1p(-c['missing_prob'])+math.log(raw0),
            'mean':postm.tolist(),'covariance':postP.tolist(),
            'latent_standardized_skewness':float(zthird/max(zvar,1e-12)**1.5),
            'adapative_integral_count_factor':float(raw0)}
