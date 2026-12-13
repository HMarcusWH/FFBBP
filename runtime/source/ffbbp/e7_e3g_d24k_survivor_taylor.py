"""D24K: source-pinned conditional-Beta survivor evidence via 2nd-order Taylor bounds.

This is a NEW add-only, small-scope mathematical construction. It maintains
B017's actual conditional independent two-axis survivor Beta Markov law and
original exact-real two-epoch A-missing/B-zero, A-zero/B-mark Janossy, with the
same within-epoch shared 3-state nuisance, field, site, extent, and population
mixtures as D15. It uses exact conditional means and variance (rather than
approximating the actual child Beta by discrete nodes) and a rigorously bounded
C^2 derivative of the source one-survivor second-epoch likelihood.

For any C^2 g on the whole child response range, conditional on parent W,
 E[g(R)|W] = g(E[R|W]) + epsilon,
 |epsilon| <= (sup|g''|)/2 * Var(R|W).
Each parent cell uses uniform exact-rational mean and variance envelopes.
The second derivative uses rational interval forward jets over all fixed
source nuisance/extent/site paths; every positive normalizer is retained.
No operational or general posterior inference claim is licensed.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from .common import Refusal,digest
from .e7_e3g_d14_adaptive_stratum import (_validate,_w_response,
    _half_integer_beta_cdf_polynomial,_cell_weight_mass, _rat)
from .e7_e3g_d15_survivor_bernstein import (
    _survival_no_birth,_first_epoch_component,_second_epoch_contribution)
from .e7_e3g_d14_adaptive_stratum import _pre_constants, _rate
from .e7_e3g_d_gaussian_interval import (val,add,sub,mul,div,exp_interval,
    gaussian_density,outward)
from .e7_e3g_d24k_joint_mark import second_epoch_joint_unimodal
from .e7_e3g_d11_mark_catalog import (PINNED_MODEL_SHA256,
    PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256)

SCHEMA='FFBBP_D24K_SECOND_ORDER_SOURCE_SURVIVOR_BETA_V1'

# J=(I[f],I[f'],I[f'']) as directed rational intervals.
def j0(a):
    return (val(a),val(0),val(0))
def jiv(a):
    return (a,val(0),val(0))
def jx(a):
    return (a,val(1),val(0))
def ja(a,b):
    return tuple(add(x,y) for x,y in zip(a,b))
def jn(a):
    return tuple((-x[1],-x[0]) for x in a)
def js(a,b):
    return ja(a,jn(b))
def jm(a,b):
    return (mul(a[0],b[0]),add(mul(a[1],b[0]),mul(a[0],b[1])),
            add(add(mul(a[2],b[0]),mul(val(2),mul(a[1],b[1]))),mul(a[0],b[2])))
def jc(a,c):
    return jm(a,j0(c))
def jr(a):
    if a[0][0]<=0:raise Refusal('D24K positive jet divisor required')
    y0=div(val(1),a[0]); y1=mul(val(-1),mul(a[1],mul(y0,y0)))
    y2=mul(sub(mul(val(2),mul(a[1],a[1])),mul(a[0],a[2])),
           mul(y0,mul(y0,y0)))
    return (y0,y1,y2)
def je(a):
    y=exp_interval(a[0])
    return (y,mul(y,a[1]),mul(y,add(mul(a[1],a[1]),a[2])))

def _jet_t1_mark(model,profile,rr,site,extent):
    """Exactly same three nuisance alternatives and A0/B1 Janossy factors as D15."""
    rho=_rat(profile.shared_state_probability)
    total=j0(0)
    for sign,prob in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if not prob:continue
        factors=[]
        for src in ('A','B'):
            prm=profile.sensors[src];law=model.observation.sensors[src]
            gain=Q(1)+sign*_rat(prm.relative_count_gain)
            if gain<=0:raise Refusal('D24K nonpositive source nuisance gain')
            coeff=gain*_rate(model,src,site,extent)
            target=jc(je(jc(rr,_rat(model.field_return_gain))),coeff)
            clutter=gain*_rat(law['clutter_rate'])
            void=je(jn(ja(j0(clutter),target)))
            if src=='A':
                factor=jc(void,_rat(prm.report_empty))
            else:
                mark=Q(1,4)
                bias=sign*_rat(prm.mark_bias[0])
                gc=gaussian_density(mark,_rat(law['clutter_mean'][0])+bias,
                                    _rat(law['clutter_covariance'][0][0]))
                idx=site*model.observation.E+extent
                gt=gaussian_density(mark,_rat(law['means'][idx][0])+bias,
                                    _rat(law['covariances'][idx][0][0]))
                mi=ja(jc(jiv(gc),clutter),jm(target,jiv(gt)))
                factor=jc(jm(void,mi),_rat(prm.report_nonempty))
            factors.append(factor)
        total=ja(total,jc(jm(factors[0],factors[1]),prob))
    if total[0][0]<=0:raise Refusal('D24K second Janossy positivity lost')
    return total

def second_epoch_jet(model,profile,oldsite,oldextent,response):
    """Source _second_epoch_contribution as one-variable C^2 interval jet."""
    rr=jx(response)
    b=model.group.base
    c0=_rat(b.motion_transition[oldsite][0]);c1=_rat(b.motion_transition[oldsite][1])
    h=_rat(b.field_motion_gain)
    if not (c0>0 and c1>0):raise Refusal('D24K invalid source motion row')
    # P(new site=1) = 1 / (1+(c0/c1)*exp(-2*h*r)), source law.
    p1=jr(ja(j0(1),jc(je(jc(rr,-2*h)),c0/c1)))
    p0=js(j0(1),p1)
    total=j0(0)
    for site,sp in ((0,p0),(1,p1)):
        modes=j0(0)
        for extent in (0,1):
            ex=_rat(model.extent_transition_by_site[site][oldextent][extent])
            if ex<=0:raise Refusal('D24K extent support lost')
            modes=ja(modes,jc(_jet_t1_mark(model,profile,rr,site,extent),ex))
        total=ja(total,jm(sp,modes))
    if total[0][0]<=0:raise Refusal('D24K second source mixture positivity lost')
    return total


def _field_response_limits(model,f):
    coeff=tuple(map(_rat,model.group.base.field_values[f]))
    return sum((min(Q(0),x) for x in coeff),Q(0)),sum((max(Q(0),x) for x in coeff),Q(0))

def _curvature_cert(model,profile,oldsite,oldextent,f,subintervals):
    if type(subintervals) is not int or subintervals not in (1,2,4,8,16):
        raise Refusal('D24K unsupported bounded curvature subdivision')
    low,high=_field_response_limits(model,f)
    cap=Q(0)
    for i in range(subintervals):
        a=low+(high-low)*i/subintervals
        z=low+(high-low)*(i+1)/subintervals
        jet=second_epoch_jet(model,profile,oldsite,oldextent,(a,z))
        cap=max(cap,abs(jet[2][0]),abs(jet[2][1]))
    if cap<=0:raise Refusal('D24K invalid nonpositive derivative cap')
    return cap

def _axis_beta_moments(model,axis,lo,hi):
    a,b=_rat(model.group.beta_initial[axis][0]),_rat(model.group.beta_initial[axis][1])
    k=_rat(model.group.persistence[axis])
    if not(a>0 and b>0 and k>=0 and Q(0)<=lo<hi<=Q(1)):
        raise Refusal('D24K invalid parent Beta support')
    S=a+b+k
    amin=a+k*lo;amax=a+k*hi
    peak=min(amax,max(amin,S/2))
    return (amin/S,amax/S),peak*(S-peak)/(S*S*(S+1))


def certify_one_survivor_d24k(model,profile,epochs,*,parent_grid=8,curvature_slices=8,use_joint_mark=True):
    if type(use_joint_mark) is not bool:raise Refusal('D24K joint marked likelihood mode must be Boolean')
    if type(parent_grid) is not int or parent_grid not in (2,4,8,16,32):
        raise Refusal('D24K invalid exact initial-Beta grid')
    _validate(model,profile,epochs)
    if (model.model_digest,digest(profile.to_dict()),digest([x.to_dict() for x in epochs]))!=( 
          PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D24K frozen identities mismatch')
    # Original D15 selected A missing/B zero then A zero/B scalar mark 0.25.
    if ([x.status('A') for x in epochs] != ['SCHEDULED_MISSING','ACTIVE'] or
        [x.status('B') for x in epochs] != ['ACTIVE','ACTIVE'] or
        [op.marks for op in epochs[1].epoch.opportunities if op.sensor_id=='B']!=[((.25,),)]):
        raise Refusal('D24K selected observation mask and Gaussian mark changed')
    birth,_death,_unused,_fieldmass,extent=_pre_constants(model,profile,epochs)
    survive=_survival_no_birth(model)
    base=model.group.base
    field0=tuple(map(_rat,base.field_initial))
    fieldtr=tuple(tuple(map(_rat,row)) for row in base.field_transition)
    shapes=tuple(_half_integer_beta_cdf_polynomial(*p) for p in model.group.beta_initial)
    curvature={(f,site,ext):_curvature_cert(model,profile,site,ext,f,curvature_slices)
       for f in (0,1) for site in (0,1) for ext in (0,1)}
    def conditional_second(f,s,e,c0,c1):
        old=_second_epoch_contribution(model,profile,f,s,e,c0,c1)
        if not use_joint_mark:return old
        new=second_epoch_joint_unimodal(model,profile,f,s,e,c0,c1)
        lo=max(old[0],new[0]);hi=min(old[1],new[1])
        if not Q(0)<lo<=hi:raise Refusal('D24K joint Janossy alternative incompatible')
        return lo,hi
    full={(f,s,e):conditional_second(f,s,e,(Q(0),Q(1)),(Q(0),Q(1)))
       for f,s,e in curvature}
    low=high=Q(0)
    probmass=Q(0);checked=0;strict_tight=0
    for i in range(parent_grid):
        a0=Q(i,parent_grid);b0=Q(i+1,parent_grid)
        for j in range(parent_grid):
            a1=Q(j,parent_grid);b1=Q(j+1,parent_grid)
            cell=_cell_weight_mass(shapes[0],a0,b0)*_cell_weight_mass(shapes[1],a1,b1)
            probmass+=cell
            w0=(a0*a0,b0*b0);w1=(a1*a1,b1*b1)
            means=[];variances=[]
            for ax,w in enumerate((w0,w1)):
                mu,v=_axis_beta_moments(model,ax,*w)
                means.append(mu);variances.append(v)
            for f0 in (0,1):
                for oldsite in (0,1):
                    for oldext in (0,1):
                        prefix=mul(val(cell*field0[f0]*_rat(extent[oldsite][oldext])),
                               mul(survive[oldsite],_first_epoch_component(model,profile,f0,oldsite,oldext,
                               w0[0],w0[1],w1[0],w1[1])))
                        for f1 in (0,1):
                            coeff=tuple(map(_rat,base.field_values[f1]))
                            gmu=conditional_second(f1,oldsite,oldext,*means)
                            vresp=sum((coeff[z]**2*variances[z] for z in (0,1)),Q(0))
                            dev=curvature[(f1,oldsite,oldext)]*vresp/2
                            taylor=outward((gmu[0]-dev,gmu[1]+dev))
                            inherited=full[(f1,oldsite,oldext)]
                            pair=max(Q(0),taylor[0],inherited[0]),min(taylor[1],inherited[1])
                            if not 0<pair[0]<=pair[1]:
                                raise Refusal('D24K second order conditional Beta enclosure incompatible')
                            if pair!=inherited:strict_tight+=1
                            term=mul(prefix,mul(val(fieldtr[f0][f1]),pair))
                            low+=term[0];high+=term[1];checked+=1
    if probmass!=1:raise Refusal('D24K initial two-axis Beta partition fails exact mass=1')
    lo,hi=outward((low*birth[0],high*birth[1]))
    if not 0<lo<=hi:raise Refusal('D24K whole survivor history enclosure invalid')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL',
            'mandatory_abstention':True,'model_sha256':model.model_digest,
            'profile_sha256':digest(profile.to_dict()),
            'observations_sha256':digest([x.to_dict() for x in epochs]),
            'history_key':'1_births_survive_no_late','parent_grid':parent_grid,
            'initial_Beta_cell_count':parent_grid**2,'exact_Beta_initial_probability_mass':str(probmass),
            'curvature_response_slices':curvature_slices,'joint_mark_unimodal':use_joint_mark,
            'exact_conditional_parent_Beta_mean_and_variance':True,
            'unmodified_nonpolynomial_source_child_Beta':True,
            'second_derivative_encloses_complete_field_site_extent_and_shared_nuisance_likelihood':True,
            'second_epoch_taylor_terms_strictly_tightened':strict_tight,
            'evaluated_discrete_field_site_extent_next_field_terms':checked,
            'second_epoch_curvature_upper_by_case_exact':{f'{f}{s}{e}':str(v) for (f,s,e),v in curvature.items()},
            'source_selected_A_scheduled_missing_B_zero_then_A_zero_B_mark_025':True,
            'continuous_density_lower_exact':str(lo),'continuous_density_upper_exact':str(hi),
            'continuous_density_lower_display':float(lo),'continuous_density_upper_display':float(hi),
            'history_only_no_full_joint_posterior':True,
            'source_model_or_observation_modified':False,
            'external_actor_inference_qualified':False}
