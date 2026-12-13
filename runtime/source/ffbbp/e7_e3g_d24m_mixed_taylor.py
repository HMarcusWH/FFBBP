"""D24M source-bound survivor+newborn, conditional Beta C² enclosure.

Only parent ID0 has a conditional child Beta at epoch 1. ID1 is a genuine
independent fresh initial-Beta newborn, integrated by exact positive cell mass.
For fixed parents and newborn, E[g(R_old,R_new)] differs from
 g(E[R_old],R_new) by at most sup|∂² g / ∂r_old²| Var(R_old)/2.
The full mixture g contains both STAY/MERGE group possibilities, four Gibbs
spatial assignments with denominator dependency, all extents, and the complete
common-sign two-sensor Poisson/Gaussian marked Janossy. No surrogate used.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from .common import Refusal, digest
from .e7_e3g_d_gaussian_interval import val,add,sub,mul,outward,_rat
from .e7_e3g_d17_complete_late_pair import _mark_constants,_snap_outward
from .e7_e3g_d24l_pair_taylor import _full_mark_derivatives
from .e7_e3g_d24k_survivor_taylor import _axis_beta_moments,_field_response_limits
from .e7_e3g_d24j_mixed_births import (_mixed_pair_spatial,
    _mixed_group_row,_mixed_population,_survive_newborn_second_mixture)
from .e7_e3g_d16_late_birth import _admit_late,_pre,_shapes,_joint_cell
from .e7_e3g_d14_adaptive_stratum import _w_response,_spatial,_t0_likelihood
from .e7_e3g_d11_mark_catalog import (PINNED_MODEL_SHA256,
    PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256)

SCHEMA='FFBBP_D24M_MIXED_SURVIVOR_NEWBORN_SOURCE_SECOND_ORDER_BETA_V1'


def _mixed_site_derivatives(model,oldsite,f1,together,rs):
    """Exact normalized four-site Gibbs row with 1st/2nd r_old derivative.

    Since log w(site) = const + a_site*r_old + b_site*r_new,
    p' = p*(a-mean_a), p''=2*p*mean_a*(mean_a-a). The positive
    normalized interval row does not assume independence among weights.
    """
    sites=list(product((0,1),repeat=2))
    row=_mixed_pair_spatial(model,oldsite,f1,together,rs[0],rs[1])
    if len(row)!=4:raise Refusal('D24M four spatial source outcomes required')
    h=_rat(model.group.base.field_motion_gain)
    if h<=0:raise Refusal('D24M positive Gibbs response gain required')
    plus=add(row[2],row[3]);minus=add(row[0],row[1])
    plus=(max(Q(0),plus[0],Q(1)-minus[1]),min(Q(1),plus[1],Q(1)-minus[0]))
    if not Q(0)<=plus[0]<=plus[1]<=1:raise Refusal('D24M normalized spatial complement failed')
    mean_a=mul(val(h),sub(mul(val(2),plus),val(1)))
    out=[]
    for (s0,_),p in zip(sites,row):
        a=h if s0 else -h
        out.append((p,mul(p,sub(val(a),mean_a)),
                    mul(val(2),mul(p,mul(mean_a,sub(mean_a,val(a)))))))
    return tuple(out)


def _mixed_second_derivative(model,profile,f1,oldsite,oldext,groups,rs,gauss):
    """Second derivative of full marked, extent and mixed-group likelihood.

    Joint two-target mark derivatives are D24L's independently-tested analytic
    source derivatives; mode 1 has initial extent row rather than survivor row.
    """
    site_obs={}
    for sites in product((0,1),repeat=2):
        acc=[val(0),val(0),val(0)]
        for modes in product((0,1),repeat=2):
            prob=(_rat(model.extent_transition_by_site[sites[0]][oldext][modes[0]])*
                  _rat(model.extent_initial_by_site[sites[1]][modes[1]]))
            j=_full_mark_derivatives(model,profile,sites,modes,rs,gauss,0)
            for k in range(3):acc[k]=add(acc[k],mul(val(prob),j[k]))
        site_obs[sites]=tuple(acc)
    res=val(0)
    for (event,part),gp in groups.items():
        together=part==((0,1),)
        row=_mixed_site_derivatives(model,oldsite,f1,together,rs)
        term=val(0)
        for sites,(p,p1,p2) in zip(product((0,1),repeat=2),row):
            a,a1,a2=site_obs[sites]
            term=add(term,add(add(mul(p2,a),mul(val(2),mul(p1,a1))),mul(p,a2)))
        res=add(res,mul(val(gp),term))
    return res


def mixed_curvature(model,profile,f1,oldsite,oldext,groups,gauss,subdivisions=2,
                    newborn_range=None):
    """Uniform rational sup of |g_rr| on child/newborn full source response support."""
    if type(subdivisions) is not int or subdivisions not in (1,2,4,8):
        raise Refusal('D24M unsupported exact rational curvature subdivision')
    L0,U0=_field_response_limits(model,f1)
    if newborn_range is None: L1,U1=L0,U0
    else: L1,U1=newborn_range
    if not L0<U0 or not L1<=U1 or L1<L0 or U1>U0:
        raise Refusal('D24M response curvature interval invalid')
    cap=Q(0)
    for a,b in product(range(subdivisions),repeat=2):
        r0=(L0+(U0-L0)*a/subdivisions,L0+(U0-L0)*(a+1)/subdivisions)
        r1=(L1+(U1-L1)*b/subdivisions,L1+(U1-L1)*(b+1)/subdivisions)
        v=_mixed_second_derivative(model,profile,f1,oldsite,oldext,groups,(r0,r1),gauss)
        cap=max(cap,abs(v[0]),abs(v[1]))
    if cap<=0:raise Refusal('D24M null curvature envelope')
    return cap


def certify_survivor_newborn_d24m(model,profile,epochs,*,parent_grid=2,newborn_grid=2,
                                    curvature_slices=2, local_newborn_curvature=False):
    if type(parent_grid) is not int or parent_grid not in (2,3,4,5,6,8):
        raise Refusal('D24M unsupported exact parent Beta partition')
    if type(newborn_grid) is not int or newborn_grid not in (2,3,4,5,6,8):
        raise Refusal('D24M unsupported exact newborn Beta partition')
    if type(local_newborn_curvature) is not bool:raise Refusal('D24M bounded curvature option must be bool')
    if type(curvature_slices) is not int or curvature_slices not in (1,2,4,8):
        raise Refusal('D24M bounded curvature grid invalid')
    _admit_late(model,profile,epochs)
    if (model.model_digest,digest(profile.to_dict()),digest([x.to_dict() for x in epochs]))!=( 
        PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D24M frozen source identity changed')
    if ([x.status('A') for x in epochs]!=['SCHEDULED_MISSING','ACTIVE'] or
        [x.status('B') for x in epochs]!=['ACTIVE','ACTIVE'] or
        [o.marks for o in epochs[1].epoch.opportunities if o.sensor_id=='B']!=[((.25,),)]):
        raise Refusal('D24M sensor mask/mark not frozen')
    b=model.group.base;pre=_pre(model,profile,epochs);shape=_shapes(model)
    group=_mixed_group_row(model);gauss=_mark_constants(model,profile)
    field0=tuple(map(_rat,b.field_initial));fieldtr=tuple(tuple(map(_rat,row)) for row in b.field_transition)
    ext=tuple(tuple(map(_rat,row)) for row in model.extent_initial_by_site)
    pop=tuple(_mixed_population(_rat(p),_rat(b.birth_rate),_rat(b.population_coupling)) for p in b.survival_by_site)
    initial=[_joint_cell(shape,idx,parent_grid) for idx in product(range(parent_grid),repeat=2)]
    newborns=[_joint_cell(shape,idx,newborn_grid) for idx in product(range(newborn_grid),repeat=2)]
    if sum((w for w,_ in initial),Q())!=1 or sum((w for w,_ in newborns),Q())!=1:
        raise Refusal('D24M source Beta parent/newborn mass missing or duplicated')
    global_curv={(f,s,e):mixed_curvature(model,profile,f,s,e,group,gauss,curvature_slices)
                 for f in (0,1) for s in (0,1) for e in (0,1)}
    fullcache={};mean_cache={};local_caps={}
    low=high=Q(0);terms=0;tight=0
    for parent_mass,parent in initial:
        mus=[];vrs=[]
        for axis in (0,1):
            m,var=_axis_beta_moments(model,axis,parent[2*axis],parent[2*axis+1])
            mus.append(m);vrs.append(var)
        for newborn_mass,newborn in newborns:
            combined_mass=parent_mass*newborn_mass
            for f0 in (0,1):
                initial_response=_w_response(model,f0,*parent)
                for s0 in (0,1):
                    spatial=_spatial(model,initial_response,s0)
                    for e0 in (0,1):
                        initial_like=_t0_likelihood(model,profile,initial_response,s0,e0)
                        prefix=mul(val(combined_mass*field0[f0]*ext[s0][e0]),mul(spatial,initial_like))
                        for f1 in (0,1):
                            key=(f1,s0,e0,newborn)
                            if key not in fullcache:
                                fullcache[key]=_survive_newborn_second_mixture(model,profile,group,f1,s0,e0,
                                                                             (Q(0),Q(1))*2,newborn,gauss)
                            old=fullcache[key]
                            mu_key=(f1,s0,e0,newborn,tuple(mus))
                            if mu_key not in mean_cache:
                                mean_cache[mu_key]=_survive_newborn_second_mixture(model,profile,group,f1,s0,e0,
                                                                                   tuple(v for b in mus for v in b),newborn,gauss)
                            mv=mean_cache[mu_key]
                            c=tuple(map(_rat,b.field_values[f1]))
                            response_var=sum((c[axis]**2*vrs[axis] for axis in (0,1)),Q())
                            curvature=global_curv[f1,s0,e0]
                            if local_newborn_curvature:
                                local_key=f1,s0,e0,newborn
                                if local_key not in local_caps:
                                    rr=_w_response(model,f1,*newborn)
                                    local_caps[local_key]=mixed_curvature(model,profile,f1,s0,e0,group,gauss,
                                                                          curvature_slices,rr)
                                curvature=min(curvature,local_caps[local_key])
                            err=curvature*response_var/2
                            taylor=outward((mv[0]-err,mv[1]+err))
                            bound=(max(Q(0),old[0],taylor[0]),min(old[1],taylor[1]))
                            if not Q(0)<bound[0]<=bound[1]:
                                raise Refusal('D24M mutually inconsistent source Taylor/full-support enclosures')
                            if bound!=old:tight+=1
                            tr=fieldtr[f0][f1]
                            term=mul(prefix,mul(pop[s0]['survive_newborn'],mul(val(tr),bound)))
                            low+=_snap_outward(term[0],den=10**30)
                            high+=_snap_outward(term[1],True,den=10**30)
                            terms+=1
    lo=_snap_outward(low*pre['pone'][0],den=10**30)
    hi=_snap_outward(high*pre['pone'][1],True,den=10**30)
    if not Q(0)<lo<=hi:raise Refusal('D24M full history evidence nonpositive')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
        'decision':'ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([x.to_dict() for x in epochs]),
        'history_key':'1_births_survive_1_late','parent_grid':parent_grid,'newborn_grid':newborn_grid,
        'exact_parent_Beta_cell_count':len(initial),'exact_newborn_Beta_cell_count':len(newborns),
        'exact_parent_Beta_mass':'1','exact_newborn_Beta_mass':'1',
        'conditional_survivor_Beta_means_variances_exact':True,
        'genuine_newborn_initial_Beta_integrated':True,
        'joint_marked_nuisance_Janossy_full_support':True,
        'population_four_outcome_Gibbs_normalized':True,
        'mixed_STAY_MERGE_and_four_site_Gibbs_normalized':True,
        'complete_extent_field_site_group_factors':True,
        'source_integrand_not_replaced':True,
        'one_shared_nuisance_sign_per_epoch':True,
        'observed_mask_A_missing_B_zero_A_zero_B_mark_025':True,
        'curvature_slices':curvature_slices,'local_newborn_curvature':local_newborn_curvature,
        'global_curvature':{str(k):str(v) for k,v in global_curv.items()},
        'local_curvature_count':len(local_caps),
        'discrete_prefix_terms':terms,'second_epoch_terms_tightened':tight,
        'distinct_full_support_mixtures':len(fullcache),'distinct_mean_mixtures':len(mean_cache),
        'continuous_density_lower_exact':str(lo),'continuous_density_upper_exact':str(hi),
        'continuous_density_lower_display':float(lo),'continuous_density_upper_display':float(hi),
        'full_joint_posterior_or_deployment_qualified':False,
        'real_world_actor_detection_qualified':False}
