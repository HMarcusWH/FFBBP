"""D24K exact-real positive unimodal marked-Poisson factor enclosure.

At epoch 1, conditioned on a *single common* nuisance sign, site and extent,
A has no returned marks and B has one scalar mark. Both target intensities
share the exact same z=exp(g_return*r)>0. Thus the product of A's Poisson
void and B's one-mark Janossy has the form

       report_A*report_B*exp(-cA-cB)* exp(-K*z)*(C+D*z),

K=aA+aB>0, C=cB*Gaussian_clutter>0, D=aB*Gaussian_target>0.
Gaussian densities are enclosed independently but the true term is monotone
in C,D. For fixed positive coefficients the function is unimodal in z
because its derivative is exp(-Kz)[D-K(C+Dz)]. Hence its minimum on an
interval is at an endpoint and the maximum occurs at an endpoint or its
single stationary maximum z*=(1/K-C/D). Exact rationals and outward exp
arithmetic establish both bounds, without treating the shared nuisance
independently between sensors or altering their actual normalizer.
"""
from __future__ import annotations
from fractions import Fraction as Q
from .common import Refusal
from .e7_e3g_d_gaussian_interval import val,mul,add,outward,_rat,exp_interval,_exp_real_bounds,gaussian_density
from .e7_e3g_d14_adaptive_stratum import _rate, _w_response
from .e7_e3g_d15_survivor_bernstein import _moving_spatial,_t1_marked_likelihood

SCHEMA='FFBBP_D24K_SOURCE_JOINT_UNIMODAL_JANOSSY_V1'

def _at(K,C,D,z):
    if not (K>0 and C>0 and D>0 and z>0):raise Refusal('D24K unimodal positive constants required')
    e=_exp_real_bounds(-K*z)
    return ((C+D*z)*e[0],(C+D*z)*e[1])

def _one_sign_enclosure(model,profile,sign,response,site,extent):
    g=_rat(model.field_return_gain)
    if g<=0:raise Refusal('D24K pinned strictly positive field return gain required')
    rlo,rhi=response
    if not rlo<=rhi:raise Refusal('D24K invalid source response interval')
    zp=_exp_real_bounds(g*rlo);zq=_exp_real_bounds(g*rhi)
    zlo,zhi=zp[0],zq[1]
    a={};c={}
    for src in ('A','B'):
        prm=profile.sensors[src];law=model.observation.sensors[src]
        factor=Q(1)+sign*_rat(prm.relative_count_gain)
        if factor<=0:raise Refusal('D24K source nuisance count factor not positive')
        a[src]=factor*_rate(model,src,site,extent)
        c[src]=factor*_rat(law['clutter_rate'])
    K=a['A']+a['B']
    if not (K>0 and a['B']>0 and c['B']>0):raise Refusal('D24K invalid source target/clutter rates')
    prm=profile.sensors['B'];law=model.observation.sensors['B']
    mark=Q(1,4);bias=sign*_rat(prm.mark_bias[0])
    gc=gaussian_density(mark,_rat(law['clutter_mean'][0])+bias,
                        _rat(law['clutter_covariance'][0][0]))
    idx=site*model.observation.E+extent
    gt=gaussian_density(mark,_rat(law['means'][idx][0])+bias,
                        _rat(law['covariances'][idx][0][0]))
    C=(c['B']*gc[0],c['B']*gc[1]);D=(a['B']*gt[0],a['B']*gt[1])
    low=min(_at(K,C[0],D[0],zlo)[0],_at(K,C[0],D[0],zhi)[0])
    high=max(_at(K,C[1],D[1],zlo)[1],_at(K,C[1],D[1],zhi)[1])
    peak=Q(1)/K-C[1]/D[1]
    if zlo<=peak<=zhi:high=max(high,_at(K,C[1],D[1],peak)[1])
    void0=_exp_real_bounds(-c['A']-c['B'])
    report=_rat(profile.sensors['A'].report_empty)*_rat(prm.report_nonempty)
    return outward((report*void0[0]*low,report*void0[1]*high))

def joint_marked_likelihood(model,profile,response,site,extent):
    rho=_rat(profile.shared_state_probability)
    lo=hi=Q(0)
    for sign,p in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if not p:continue
        a,b=_one_sign_enclosure(model,profile,sign,response,site,extent)
        lo+=p*a;hi+=p*b
    original=_t1_marked_likelihood(model,profile,response,site,extent)
    result=outward((max(lo,original[0]),min(hi,original[1])))
    if not Q(0)<result[0]<=result[1]:raise Refusal('D24K unimodal Janossy enclosure incompatibility')
    return result

def second_epoch_joint_unimodal(model,profile,field,oldsite,oldextent,child0,child1):
    response=_w_response(model,field,*child0,*child1)
    ans=val(0)
    for site in (0,1):
        sp=_moving_spatial(model,response,oldsite,site)
        modes=val(0)
        for ext in (0,1):
            w=_rat(model.extent_transition_by_site[site][oldextent][ext])
            modes=add(modes,mul(val(w),joint_marked_likelihood(model,profile,response,site,ext)))
        ans=add(ans,mul(sp,modes))
    if ans[0]<=0:raise Refusal('D24K second epoch conditional mixture not positive')
    return ans
