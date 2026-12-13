"""Independent deterministic Gauss-Jacobi marginal reference for B017.

ONLY exact on discrete state *enumeration*; the continuous W integral is
numerically quadrature-approximated. Supports <=1 ever-born ordinal, <=2 epochs.
The probability law is rederived directly from one-cap Poisson, survival,
Beta density, logistic marks and one-body Gibbs site normalizer. No use of the
B017 particle transition sampler, B017 likelihood A/B, or transition_density.
Compare increasing orders: convergence is evidence, NOT a rigorous bound.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
import math
from scipy.special import roots_jacobi
from .common import Refusal,BudgetExceeded,NumericInconclusive
from .continuous_influence import ContinuousInfluenceGroupModel
from .multisensor_group import PhysicalEpoch

@lru_cache(maxsize=80000)
def _beta_rule(a:float,b:float,order:int):
    x,v=roots_jacobi(order,b-1.,a-1.)
    z=math.fsum(map(float,v))
    if not z>0:raise NumericInconclusive('B017 quadrature normalization')
    return tuple(((float(xi)+1.)/2.,float(vi)/z) for xi,vi in zip(x,v))


def _rate_poisson(n,rate):
    if n<0:return 0.
    if rate==0:return float(n==0)
    return math.exp(-rate+n*math.log(rate)-math.lgamma(n+1))


def _mark_prob(base,field,w,sensor,site):
    p=sensor.mark_one_by_state[site]
    if p==0 or p==1:return p
    dot=base.field_values[field][0]*w[0]+base.field_values[field][1]*w[1]
    logit=math.log(p/(1-p))+sensor.field_gain*dot
    return 1./(1+math.exp(-logit)) if logit>=0 else math.exp(logit)/(1+math.exp(logit))


def _obs_prob(model,field,site,w,epoch):
    # Independent sensor opportunities conditioned on complete latent state;
    # no target -> clutter only. This is a distinct one-target origin mixture.
    product=1.
    for op in epoch.opportunities:
        if op.status=='UNKNOWN':raise Refusal('B017 quadrature refuses UNKNOWN')
        if op.status=='INACTIVE':continue
        sensor=model.sensor_map[op.source_id]
        a=op.marks.count(0);b=op.marks.count(1)
        c0=sensor.clutter_rate*sensor.clutter_mix[0]
        c1=sensor.clutter_rate*sensor.clutter_mix[1]
        clutter=_rate_poisson(a,c0)*_rate_poisson(b,c1)
        if site is None:
            product*=clutter;continue
        detection=sensor.detection_by_state[site]
        mark_one=_mark_prob(model.base,field,w,sensor,site)
        factor=(1-detection)*clutter
        factor+=detection*((1-mark_one)*_rate_poisson(a-1,c0)*_rate_poisson(b,c1)+
                           mark_one*_rate_poisson(a,c0)*_rate_poisson(b-1,c1))
        product*=factor
    return product


def _sites(model,field,w,previous_site=None):
    b=model.base
    base=b.birth_site if previous_site is None else b.motion_transition[previous_site]
    strength=b.field_motion_gain*(b.field_values[field][0]*w[0]+b.field_values[field][1]*w[1])
    terms=[v*math.exp(strength*(2*i/max(1,b.site_count-1)-1)) for i,v in enumerate(base)]
    denom=math.fsum(terms)
    if denom<=0 or not math.isfinite(denom):raise NumericInconclusive('B017 independent site normalizer')
    return tuple(v/denom for v in terms)


@dataclass
class _Accumulator:
    z:float
    presence:float
    mw0:float
    mw1:float
    mw00:float
    mw11:float
    mww:float
    overlap:float
    fields:list
    terms:int
    budget:int

    def add(self,weight,field,w,threshold):
        if weight<0 or not math.isfinite(weight):raise NumericInconclusive('B017 bad quadrature contribution')
        self.terms+=1
        if self.terms>self.budget:raise BudgetExceeded('B017 quadrature term budget')
        self.z+=weight;self.fields[field]+=weight
        if w is not None:
            self.presence+=weight
            self.mw0+=weight*w[0];self.mw1+=weight*w[1]
            self.mw00+=weight*w[0]*w[0];self.mw11+=weight*w[1]*w[1]
            self.mww+=weight*w[0]*w[1]
            if w[0]>threshold and w[1]>threshold:self.overlap+=weight


def quadrature_reference(model:ContinuousInfluenceGroupModel,epochs,*,order=10,
                         overlap_threshold=.5,max_terms=3000000):
    """Time-varying posterior W moments and evidence on the 1-entity tiny model.

    Numerically integrates continuous W by independently constructed Gauss-
    Jacobi nodes. For 2 epochs W is integrated at BOTH times using a genuine
    Markov Beta conditional distribution, not a fictitious iid W prior.
    """
    if not isinstance(model,ContinuousInfluenceGroupModel):raise Refusal('B017 reference model')
    eps=tuple(epochs);b=model.base
    if b.max_live!=1 or b.max_ever_born!=1 or not 1<=len(eps)<=2:
        raise Refusal('B017 tiny continuous reference: one birth ordinal and <=2 epochs only')
    if type(order) is not int or not 2<=order<=28:raise Refusal('B017 quadrature order 2..28')
    if type(max_terms) is not int or max_terms<1:raise Refusal('B017 quadrature work')
    if not 0<overlap_threshold<1:raise Refusal('B017 overlap threshold')
    for t,ep in enumerate(eps):
        if not isinstance(ep,PhysicalEpoch) or ep.epoch!=t or {o.source_id for o in ep.opportunities}!=set(model.sensor_map):
            raise Refusal('B017 mismatched physical opportunities')
    z=_Accumulator(0.,0.,0.,0.,0.,0.,0.,0.,[0.]*len(b.field_values),0,max_terms)
    def weights(initial=True,old=None):
        a=[]
        for j in (0,1):
            alpha,beta=model.beta_initial[j]
            if not initial:
                alpha+=model.persistence[j]*old[j]
                beta+=model.persistence[j]*(1-old[j])
            a.append(_beta_rule(alpha,beta,order))
        for (w0,p0) in a[0]:
            for (w1,p1) in a[1]:yield (w0,w1),p0*p1

    birth_prob=b.birth_rate/(1+b.birth_rate)
    absent=1/(1+b.birth_rate)
    for f0,prf0 in enumerate(b.field_initial):
        if prf0==0:continue
        # Branch 0: population absent at the first scan. It can enter in the
        # second scan if one exists (same monotone ID=0).
        zero_obs=_obs_prob(model,f0,None,None,eps[0])
        if len(eps)==1:
            z.add(prf0*absent*zero_obs,f0,None,overlap_threshold)
        else:
            for f1,pfield in enumerate(b.field_transition[f0]):
                if pfield==0:continue
                zero_pre=prf0*absent*pfield*zero_obs
                z.add(zero_pre*absent*_obs_prob(model,f1,None,None,eps[1]),
                      f1,None,overlap_threshold)
                for w1,pw1 in weights():
                    ps1=_sites(model,f1,w1)
                    for site1,site_prob in enumerate(ps1):
                        z.add(zero_pre*birth_prob*pw1*site_prob*
                              _obs_prob(model,f1,site1,w1,eps[1]),f1,w1,overlap_threshold)
        # Branch 1: first entity born and observed/missed at t=0.
        for w0,pw0 in weights():
            sites0=_sites(model,f0,w0)
            for site0,site_prob0 in enumerate(sites0):
                prefix=prf0*birth_prob*pw0*site_prob0*_obs_prob(model,f0,site0,w0,eps[0])
                if len(eps)==1:
                    z.add(prefix,f0,w0,overlap_threshold)
                    continue
                for f1,pfield in enumerate(b.field_transition[f0]):
                    if pfield==0:continue
                    p_survive=b.survival_by_site[site0]
                    z.add(prefix*pfield*(1-p_survive)*_obs_prob(model,f1,None,None,eps[1]),
                          f1,None,overlap_threshold)
                    if p_survive==0:continue
                    for w1,pw1 in weights(initial=False,old=w0):
                        sites1=_sites(model,f1,w1,site0)
                        for site1,site_prob1 in enumerate(sites1):
                            z.add(prefix*pfield*p_survive*pw1*site_prob1*
                                  _obs_prob(model,f1,site1,w1,eps[1]),f1,w1,overlap_threshold)
    if not z.z>0 or not math.isfinite(z.z):raise NumericInconclusive('B017 zero/invalid quadrature evidence')
    presence=z.presence/z.z
    if z.presence:
        means=[z.mw0/z.presence,z.mw1/z.presence]
        var=[max(0.,z.mw00/z.presence-means[0]**2),max(0.,z.mw11/z.presence-means[1]**2)]
        cov=z.mww/z.presence-means[0]*means[1]
        overlap=z.overlap/z.presence
    else:means=var=[None,None];cov=overlap=None
    return {'method':'INDEPENDENT_GAUSS_JACOBI_CONTINUOUS_INTEGRATION',
        'scope':'ONE_BIRTH_ORDINAL_ONE_TO_TWO_EPOCHS',
        'not_certified_interval':True,'quadrature_order':order,
        'evaluated_terms':z.terms,'log_evidence':math.log(z.z),
        'cardinality_posterior':{'0':1-presence,'1':presence},
        'field_posterior':{str(j):v/z.z for j,v in enumerate(z.fields)},
        'influence_posterior_given_present':{'mean_given_present':means,
            'variance_given_present':var,'covariance_given_present':cov,
            'p_both_influences_above_threshold_given_present':overlap},
        'p_present':presence,'overlap_threshold':overlap_threshold}
