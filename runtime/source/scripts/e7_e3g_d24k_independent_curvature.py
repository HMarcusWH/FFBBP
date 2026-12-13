"""Independently structured exact-rational source C2 derivative bound for D24K.

Not an implementation of forward jets. The scalar B=one-mark Janossy
conditional on one shared nuisance sign and a site+extent has the analytic form
Q(r)=report_A*report_B*exp(-c_A-c_B) exp(-T(r)) (C+D exp(g*r)),
T(r)=(a_A+a_B) exp(g*r), C=c_B*Gaussian_clutter,
D=a_B*Gaussian_target. Differentiate Q twice analytically; differentiate the
source two-site Gibbs logistic separately and form (p Q)''.

For the frozen positive count coefficients, every interval operation is a
rational outward enclosure, and the actual mark Gaussian densities are
computed by the inherited exact-real rational routine. This cross-check is
independent from D24K's jet propagation, not independent of inherited
exp/Gaussian source numerical lemmas.
"""
from __future__ import annotations
from fractions import Fraction as F
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d_gaussian_interval import val,add,sub,mul,div,exp_interval,gaussian_density,_rat
from ffbbp.e7_e3g_d14_adaptive_stratum import _rate


def _analytic_q2(model,profile,site,extent,riv):
    rho=_rat(profile.shared_state_probability)
    g=_rat(model.field_return_gain)
    if g<0:raise Refusal('D24K analytic certificate requires frozen nonnegative return gain')
    z=exp_interval((g*riv[0],g*riv[1]))
    total=[val(0),val(0),val(0)]
    for sign,weight in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if not weight:continue
        a={};c={}
        for src in ('A','B'):
            prm=profile.sensors[src];law=model.observation.sensors[src]
            gain=F(1)+sign*_rat(prm.relative_count_gain)
            if gain<=0:raise Refusal('D24K analytic invalid nuisance sign count factor')
            a[src]=gain*_rate(model,src,site,extent)
            c[src]=gain*_rat(law['clutter_rate'])
        prm=profile.sensors['B'];law=model.observation.sensors['B']
        mark=F(1,4); bias=sign*_rat(prm.mark_bias[0])
        ga=gaussian_density(mark,_rat(law['clutter_mean'][0])+bias,
                            _rat(law['clutter_covariance'][0][0]))
        idx=site*model.observation.E+extent
        gt=gaussian_density(mark,_rat(law['means'][idx][0])+bias,
                            _rat(law['covariances'][idx][0][0]))
        T=mul(val(a['A']+a['B']),z)
        D=mul(val(a['B']),gt)
        P=mul(D,z)
        M=add(mul(val(c['B']),ga),P)
        evoid=exp_interval((-c['A']-c['B']-T[1],-c['A']-c['B']-T[0]))
        report=_rat(profile.sensors['A'].report_empty)*_rat(profile.sensors['B'].report_nonempty)
        weight=weight*report
        q=mul(val(weight),mul(evoid,M))
        dq=mul(val(weight*g),mul(evoid,sub(P,mul(T,M))))
        dd=mul(val(weight*g*g),mul(evoid,
               add(mul(sub(mul(T,T),T),M),mul(sub(val(1),mul(val(2),T)),P))))
        for k,v in enumerate((q,dq,dd)):total[k]=add(total[k],v)
    return tuple(total)


def analytic_second_epoch_second_derivative(model,profile,oldsite,oldextent,riv):
    b=model.group.base;h=_rat(b.field_motion_gain)
    c0=_rat(b.motion_transition[oldsite][0]);c1=_rat(b.motion_transition[oldsite][1])
    if not (h>=0 and c0>0 and c1>0):raise Refusal('D24K invalid source motion softmax')
    exp_arg=(-2*h*riv[1],-2*h*riv[0]); expiv=exp_interval(exp_arg)
    p1=div(val(1),add(val(1),mul(val(c0/c1),expiv)))
    p1prime=mul(val(2*h),mul(p1,sub(val(1),p1)))
    p1second=mul(val(4*h*h),mul(mul(p1,sub(val(1),p1)),sub(val(1),mul(val(2),p1))))
    result=val(0)
    for site in (0,1):
        p=p1 if site==1 else sub(val(1),p1)
        pd=p1prime if site==1 else (-p1prime[1],-p1prime[0])
        pdd=p1second if site==1 else (-p1second[1],-p1second[0])
        for extent in (0,1):
            q,qd,qdd=_analytic_q2(model,profile,site,extent,riv)
            w=_rat(model.extent_transition_by_site[site][oldextent][extent])
            piece=add(add(mul(pdd,q),mul(val(2),mul(pd,qd))),mul(p,qdd))
            result=add(result,mul(val(w),piece))
    return result


def analytic_curvature_cap(model,profile,oldsite,oldextent,field,subintervals):
    if type(subintervals) is not int or subintervals not in (1,2,4,8,16):
        raise Refusal('D24K independent curvature segment count invalid')
    c=tuple(map(_rat,model.group.base.field_values[field]))
    l=sum((min(F(0),z) for z in c),F(0));u=sum((max(F(0),z) for z in c),F(0))
    cap=F(0)
    for i in range(subintervals):
        lo=l+(u-l)*i/subintervals;hi=l+(u-l)*(i+1)/subintervals
        dd=analytic_second_epoch_second_derivative(model,profile,oldsite,oldextent,(lo,hi))
        cap=max(cap,abs(dd[0]),abs(dd[1]))
    return cap
