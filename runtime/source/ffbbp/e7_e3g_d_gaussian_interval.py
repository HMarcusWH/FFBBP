"""Restricted FFBBP E7/E3G-D exact-rational a-posteriori source Janossy audit.

For one FIXED first-epoch G world with source-provided binary64 W, 1D Gaussian
marks (0..2 per sensor), and the original two-source selected Poisson/Gaussian
measurement catalog, compute exact-real likelihood enclosures and compare the
specific binary64 selected_epoch_likelihood output. This DOES NOT certify
numerical transition_row probabilities, betaincinv survivor shapes, source
population integration, posterior ratios, external sensors, or arbitrary PDF.

Interval arithmetic uses exact Fraction, provable alternating arctan bounds for
pi (Machin identity), nonnegative Taylor with tail for exp and integer-square-
root rational brackets. No float or mpmath is used for the interval operations.
"""
from __future__ import annotations
from functools import lru_cache
from fractions import Fraction as F
from itertools import product
from math import factorial, isfinite
import numpy as np

from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import (SelectedGaussianProfile,
    SelectedGaussianEpoch, selected_epoch_likelihood, _validated)
from .e7_e3g_d_quantile_temporal import _exact_binary, _sqrt_bounds, _source_model


def _rat(x):
    """Exact binary rational of a Python or NumPy float64; no float math."""
    if isinstance(x,F):return x
    if isinstance(x,np.float64):return F.from_float(float(x))
    return _exact_binary(x)


def val(x):
    v=_rat(x)
    return (v,v)


_S=10**48

def outward(a):
    """Exact directed rational enclosure on a fixed 48-digit decimal grid."""
    lo,hi=a
    l=(lo.numerator*_S)//lo.denominator
    h=-((-hi.numerator*_S)//hi.denominator)
    assert F(l,_S)<=lo<=hi<=F(h,_S)
    return F(l,_S),F(h,_S)


def add(a,b):return outward((a[0]+b[0],a[1]+b[1]))
def sub(a,b):return outward((a[0]-b[1],a[1]-b[0]))
def mul(a,b):
    c=tuple(x*y for x,y in product(a,b))
    return outward((min(c),max(c)))
def reciprocal(a):
    if a[0]<=0: raise Refusal('interval denominator not strictly positive')
    return 1/a[1],1/a[0]
def div(a,b):return mul(a,reciprocal(b))

@lru_cache(maxsize=1)
def pi_bracket():
    """Exact 16 atan(1/5)-4 atan(1/239) with alternating-series bounds."""
    def atan_bounds(den,terms):
        x=F(1,den)
        s=sum(((-1)**k*x**(2*k+1)/F(2*k+1) for k in range(terms)),F(0))
        nxt=(-1)**terms*x**(2*terms+1)/F(2*terms+1)
        return min(s,s+nxt),max(s,s+nxt)
    l5,u5=atan_bounds(5,42)
    l239,u239=atan_bounds(239,16)
    lower,upper=16*l5-4*u239,16*u5-4*l239
    assert F(3)<lower<upper<F(22,7)
    return lower,upper

@lru_cache(maxsize=256)
def _exp_nonnegative_bounds(x,terms=40):
    """Rational e^x interval via positive Taylor and geometric tail."""
    if not isinstance(x,F) or x<0 or x>24:
        raise Refusal('positive exp exponent exceeds restricted local certificate domain')
    n=max(1,(2*x.numerator + x.denominator-1)//x.denominator)
    z=x/n
    assert 0<=z<=F(1,2)
    s=sum((z**k/F(factorial(k)) for k in range(terms+1)),F(0))
    tail=z**(terms+1)/F(factorial(terms+1)) / (1-z/F(terms+2))
    return outward((s**n,(s+tail)**n))

def _exp_real_bounds(x):
    if x>=0:return _exp_nonnegative_bounds(x)
    lo,hi=_exp_nonnegative_bounds(-x)
    return outward((1/hi,1/lo))


def exp_interval(iv):
    return _exp_real_bounds(iv[0])[0],_exp_real_bounds(iv[1])[1]

@lru_cache(maxsize=256)
def gaussian_density(x,mean,variance):
    """Exact real 1D Gaussian density interval for *binary-rational* inputs."""
    x=(x if isinstance(x,F) else _rat(x))
    mean=(mean if isinstance(mean,F) else _rat(mean))
    v=(variance if isinstance(variance,F) else _rat(variance))
    if v<=0 or v>1000:raise Refusal('1D source Gaussian positive bounded variance')
    z=-(x-mean)**2/(2*v)
    if -z>24:raise Refusal('Gaussian tail beyond source interval budget')
    loexp,hiexp=_exp_real_bounds(z)
    pl,pu=pi_bracket()
    den_lo=_sqrt_bounds(2*pl*v,50)[0]
    den_hi=_sqrt_bounds(2*pu*v,50)[1]
    if den_lo<=0:raise Refusal('bad Gaussian normalization')
    return outward((loexp/den_hi,hiexp/den_lo))


def _world_rational_target_rates(model,world,sensor,sign,prm):
    catalog=model.observation.sensors[sensor]
    g=F(1)+sign*_rat(prm.relative_count_gain)
    if g<=0:raise Refusal('sensor intensity scaling must be strictly positive')
    field=world[0][0]
    components=[(g*_rat(catalog['clutter_rate']),
                 catalog['clutter_mean'][0],catalog['clutter_covariance'][0][0])]
    ex=dict(world[1])
    for i,site,w in world[0][2]:
        z=site*model.observation.E+ex[i]
        rate0=_rat(catalog['rates'][z])
        response=sum((_rat(a)*_rat(b)
                        for a,b in zip(model.group.base.field_values[field],w)),F(0))
        exponent=_rat(model.field_return_gain)*response
        iv=mul(val(g*rate0),_exp_real_bounds(exponent)) if rate0>0 else val(F(0))
        components.append((iv,catalog['means'][z][0],catalog['covariances'][z][0][0]))
    return components


def _single_sensor_interval(model,world,op,selected,prm,sign):
    status=selected.status(op.sensor_id)
    if status=='UNAVAILABLE':return val(F(1))
    if status not in ('ACTIVE','SCHEDULED_MISSING'):
        raise Refusal('unrecognized selected source status')
    comp=_world_rational_target_rates(model,world,op.sensor_id,sign,prm)
    intensity=val(F(0))
    for r,_,_ in comp:intensity=add(intensity,val(r) if isinstance(r,F) else r)
    if intensity[0]<0 or intensity[1]>24:raise Refusal('raw count exceeds certified exp budget')
    q0=exp_interval((-intensity[1],-intensity[0]))
    r0=_rat(prm.report_empty)
    rp=_rat(prm.report_nonempty)
    if status=='SCHEDULED_MISSING':
        # (1-r+) + (r+-r0) * e^{-Lambda}
        return add(val(F(1)-rp),mul(val(rp-r0),q0))
    n=len(op.marks)
    if n>2:raise Refusal('restricted at most two returned Gaussian marks per source')
    report=r0 if n==0 else rp
    out=mul(val(report),q0)
    if n==0:return out
    for mark in op.marks:
        if len(mark)!=1:raise Refusal('scalar mark required')
        intensity_at_mark=val(F(0))
        for r,mean,v in comp:
            mu=_rat(mean)+sign*_rat(prm.mark_bias[0])
            gf=gaussian_density(mark[0],mu,v)
            intensity_at_mark=add(intensity_at_mark,mul(val(r) if isinstance(r,F) else r,gf))
        out=mul(out,intensity_at_mark)
    return out


def fixed_world_selected_janossy_interval(model,profile,epoch,world):
    """Proved exact-real conditional Janossy value and source binary64 error.

    The intermediate rates and Gaussian values use exact binary-rational source
    coefficients and directed rational enclosures. The one-epoch G world,
    including W, is supplied as an explicit known model state (not a hidden
    inferred posterior); no physical truth is supplied or asserted.
    """
    _source_model(model,profile)
    if not isinstance(epoch,SelectedGaussianEpoch):raise Refusal('selected physical epoch required')
    model.validate_world(world)
    if epoch.epoch.epoch != 0:raise Refusal('first epoch only for fixed-world numerical audit')
    _validated(model,epoch,profile)
    ops={a.sensor_id:a for a in epoch.epoch.opportunities}
    if len(ops)!=2 or sum(len(op.marks) for op in ops.values())>3:
        raise Refusal('bounded two-sensor fixed Gaussian record only')
    rho=_rat(profile.shared_state_probability)
    result=val(F(0))
    for sign,p in ((0,F(1)-rho),(-1,rho/2),(1,rho/2)):
        if not p:continue
        part=val(F(1))
        for src,prm in profile.sensors.items():
            part=mul(part,_single_sensor_interval(model,world,ops[src],epoch,prm,sign))
        result=add(result,mul(val(p),part))
    if result[0]<0 or result[1]<result[0]:raise Refusal('invalid nonnegative Janossy interval')
    source=float(selected_epoch_likelihood(model,world,epoch,profile,'A'))
    if not isfinite(source) or source<0:raise Refusal('invalid source Janossy float')
    exact=F.from_float(source)
    err=max(abs(exact-result[0]),abs(exact-result[1]))
    return {
        'schema':'FFBBP_E7_E3G_D_T1_FIXED_G_SELECTED_JANOSSY_BINARY64_SUBCERTIFICATE_V1',
        'claim':'SOFT_ONLY','source_model_sha256':model.model_digest,
        'observation_sha256':digest(epoch.to_dict()),'profile_sha256':digest(profile.to_dict()),
        'source_janossy_binary64_float':source,
        'ideal_fixed_world_janossy_lower_exact':str(result[0]),
        'ideal_fixed_world_janossy_upper_exact':str(result[1]),
        'source_absolute_error_upper_exact':str(err),
        'source_absolute_error_upper_display':float(err),
        'source_float_inside_true_value_enclosure':result[0]<=exact<=result[1],
        'exact_real_rational_exp_gaussian_pi_interval':True,
        'initial_world_probability_or_betaincinv_error_included':False,
        'entire_integrated_T1_or_T2_posterior_numerical_error_certified':False,
        'decision':'ABSTAIN_SOFT_ONLY_CONDITIONAL_NUMERIC_POINT_NOT_FULL_INTEGRAL'
    }
