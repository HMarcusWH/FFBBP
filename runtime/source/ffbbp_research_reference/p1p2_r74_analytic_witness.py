"""Standalone bivariate analytic Gaussian reference for a single certain Bernoulli target.

No imports of A/B; the witness derives cross-sensor residual covariance and
backward smoothing of X0 directly from scalar independent physical laws.
Input is a *restricted* R74 configuration: no PPP, no clutter, fixed survivor,
only two simultaneous epoch-1 marks, epoch-0 source opportunities unavailable.
"""
from __future__ import annotations
import math
import numpy as np
from ffbbp import p1p2_r74_contract as C


def solve(raw):
    c=C.validate(raw)
    p=c['parameters'];f=c['field'];r=c['sensor_residual']
    if not (p['ppp_initial_rate']==0 and p['ppp_late_birth_rate']==0 and
            p['bernoulli_existence']==1 and p['bernoulli_survival_prob']==1 and
            all((c['opportunities'][op]['status']=='UNAVAILABLE' and c['observations'][op] is None) or
                (c['opportunities'][op]['status']=='ACTIVE' and c['observations'][op]==[] and
                 c['opportunities'][op]['detection_prob']==0 and c['opportunities'][op]['clutter_rate']==0)
                for op in ('E0_H0','E0_H1')) and
            all(c['opportunities'][op]['status']=='ACTIVE' and
                c['opportunities'][op]['detection_prob']==1 and
                c['opportunities'][op]['clutter_rate']==0 and
                len(c['observations'][op])==1 for op in ('E1_H0','E1_H1'))):
        raise C.Refusal('R74_ANALYTIC_WITNESS_UNSUPPORTED_CASE')
    m0=f['initial_mean'];m1=f['transition_a']*m0+f['transition_offset']
    v0=f['initial_sd']**2;cov01=f['transition_a']*v0
    v1=f['transition_a']**2*v0+f['transition_sd']**2
    g=p['field_birth_gain'];a=p['process_a'];h=p['field_transition_gain']
    mu_x0=p['bernoulli_birth_mean0']+g*m0
    v_x0=g*g*v0+p['bernoulli_birth_sd0']**2
    cov_x0f1=g*cov01
    mu_x1=a*mu_x0+h*m1
    cov_x1f1=a*g*cov01+h*v1
    var_x1=(a*g)**2*v0+h*h*v1+2*a*g*h*cov01+a*a*p['bernoulli_birth_sd0']**2+p['process_sd']**2
    cov_x0x1=a*v_x0+h*cov_x0f1
    ops=['E1_H0','E1_H1']; y=np.array([c['observations'][op][0] for op in ops])
    H=np.array([c['opportunities'][op]['state_gain'] for op in ops])
    G=np.array([c['opportunities'][op]['field_gain'] for op in ops])
    N=np.array([c['opportunities'][op]['nuisance_gain'] for op in ops])
    R=np.array([c['opportunities'][op]['residual_gain'] for op in ops])
    noise=np.array([c['opportunities'][op]['mark_sd']**2 for op in ops])
    mu=H*mu_x1+G*m1
    S=np.diag(noise)+var_x1*np.outer(H,H)+v1*np.outer(G,G)+cov_x1f1*(np.outer(H,G)+np.outer(G,H))
    S+=p['shared_nuisance_sd']**2*np.outer(N,N)+r['sd_epoch1']**2*np.outer(R,R)
    residual=y-mu
    sign,logdet=np.linalg.slogdet(S)
    if sign<=0:raise C.Refusal('R74_ANALYTIC_COVARIANCE_INVALID')
    evidence=math.exp(-.5*(2*math.log(2*math.pi)+logdet+residual@np.linalg.solve(S,residual)))
    cx0y=H*cov_x0x1+G*cov_x0f1
    smooth_x0=mu_x0+cx0y@np.linalg.solve(S,residual)
    return {'evidence_density':float(evidence),'smoothed_epoch0_x_mean':float(smooth_x0),
            'prior_epoch0_x_mean':float(mu_x0),
            'simultaneous_sensor_mark_covariance':S.tolist(),
            'residual_sensor_only_cross_covariance':float(R[0]*R[1]*r['sd_epoch1']**2),
            'algorithm':'SCALAR_COVARIANCE_DIRECT_BIVARIATE_MOMENT_WITNESS',
            'scope':'ONE_CERTAIN_SURVIVING_BERNOULLI_TWO_EPOCH1_SENSOR_MARKS',
            'programme_release':C.RELEASE}
