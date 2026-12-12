"""D24L conditional two-survivor Beta moment Taylor enclosure.

Frozen E7↔E3G synthetic B017, source-preserving. This implements bounded
*diagonal* Hessians of the complete two-survivor epoch-1 Gibbs/Janossy
mixture with two responses. The two conditional survivor responses are
independent given the four source parent Beta coordinates. Exact conditional
means/variances and one-dimensional Taylor conditioning yield

 |E[f(R0,R1)|parents]-f(E[R0],E[R1])|
 <= 1/2 M00 Var(R0) + 1/2 M11 Var(R1).

Mjj are interval-rational upper bounds on the full mixture's second
partial derivatives. The shared nuisance is summed within each mark term
AFTER both sensors, group/site/extent transition rows remain in the mixture,
and the source population/first epoch integrals are inherited unchanged.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
from .common import Refusal,digest
from .e7_e3g_d_gaussian_interval import val,add,sub,mul,exp_interval,outward,_rat
from .e7_e3g_d17_complete_late_pair import _mark_constants,_exp_certified,_snap_outward
from .e7_e3g_d20_initial_pair_double_survivor import _group_row,_extent_row_mass,_t0_pair_selected_likelihood
from .e7_e3g_d24j_pair_refinement import (_both_survive_d24j,_spatial_both_d24j,
    _second_pair_full_mixture_d24j)
from .e7_e3g_d24j_normalized_bounds import positive_normalized_row
from .e7_e3g_d24k_survivor_taylor import _axis_beta_moments,_field_response_limits
from .e7_e3g_d18_initial_pair_extinct import _pinned_constants
from .e7_e3g_d14_adaptive_stratum import _w_response
from .e7_e3g_d16_late_birth import _admit_late,_shapes,_joint_cell
from .e7_e3g_d11_mark_catalog import PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256
from .e7_e3g_d24j_pair_refinement import _second_pair_spatial_d24j

SCHEMA='FFBBP_D24L_TWO_SURVIVORS_JOINT_SOURCE_SECOND_ORDER_BETA_V1'


def _sq(a):
    lo,hi=a
    if lo<=0<=hi:return outward((Q(0),max(lo*lo,hi*hi)))
    return outward((min(lo*lo,hi*hi),max(lo*lo,hi*hi)))


def _full_mark_derivatives(model,profile,sites,modes,rs,gauss,axis):
    """(J,J_j,J_jj): exact same one-shared-sign Janossy as source D17.

    For each source sign: exp(-cA-cB-K0*z0-K1*z1)*(C+D0*z0+D1*z1).
    Derivatives are analytically differentiated in R_axis, not 2D fitted.
    Gaussian density bounds are inherited, constant across response.
    """
    rg=_rat(model.field_return_gain)
    if not rg>0:raise Refusal('D24L requires frozen positive return-gain')
    z=tuple(_exp_certified(rg*r[0],rg*r[1]) for r in rs)
    rho=_rat(profile.shared_state_probability)
    a0=a1=a2=val(0)
    for sign,prob in ((0,Q(1)-rho),(-1,rho/2),(1,rho/2)):
        if prob==0:continue
        k=[Q(0),Q(0)]; d=[val(0),val(0)];c=val(0);clutter=Q(0)
        for sensor in ('A','B'):
            prm=profile.sensors[sensor];law=model.observation.sensors[sensor]
            gain=Q(1)+sign*_rat(prm.relative_count_gain)
            if gain<=0:raise Refusal('D24L source common-nuisance gain not positive')
            clutter+=gain*_rat(law['clutter_rate'])
            for j,(site,ext) in enumerate(zip(sites,modes)):
                k[j]+=gain*_rat(law['rates'][site*model.observation.E+ext])
                if sensor=='B':
                    d[j]=mul(val(gain*_rat(law['rates'][site*model.observation.E+ext])),gauss[(sign,site,ext)])
            if sensor=='B':
                c=mul(val(gain*_rat(law['clutter_rate'])),gauss[(sign,'clutter')])
        if any(x<=0 for x in k) or c[0]<=0 or any(x[0]<=0 for x in d):
            raise Refusal('D24L positive source Poisson coefficients lost')
        E=add(mul(val(k[0]),z[0]),mul(val(k[1]),z[1]))
        H=add(c,add(mul(d[0],z[0]),mul(d[1],z[1])))
        # shared nuisance mixture is evaluated ONCE jointly across sensors
        fac=mul(val(prob*_rat(profile.sensors['A'].report_empty)*
                  _rat(profile.sensors['B'].report_nonempty)),
                exp_interval((-clutter-E[1],-clutter-E[0])))
        zd=z[axis]; kd=k[axis]; dd=d[axis]
        T=sub(dd,mul(val(kd),H))
        S=add(mul(zd,T),mul(_sq(zd),sub(mul(val(kd*kd),H),mul(val(2*kd),dd))))
        a0=add(a0,mul(fac,H))
        a1=add(a1,mul(fac,mul(val(rg),mul(zd,T))))
        a2=add(a2,mul(fac,mul(val(rg*rg),S)))
    if a0[0]<=0:raise Refusal('D24L source full mark nonpositive')
    return a0,a1,a2


def _spatial_derivatives(model,oldsites,together,rs,axis):
    """Exact source Gibbs site row and analytic diagonal softmax derivatives.

    log weight's slope a_s in response coordinate axis is ±h. Thus
    p'_s=p_s(a_s-e), p''_s=2*p_s*e*(e-a_s),
    where e=Σ_s p_s a_s. This cancellation respects the denominator.
    """
    row=_second_pair_spatial_d24j(model,oldsites,together,0,rs[0],rs[1])
    h=_rat(model.group.base.field_motion_gain)
    if h<=0:raise Refusal('D24L frozen positive motion gain required')
    if len(row)!=4:raise Refusal('D24L complete four-site row required')
    ss=list(product((0,1),repeat=2))
    plus=add(row[ss.index((0,1))],row[ss.index((1,1))]) if axis==1 else add(row[ss.index((1,0))],row[ss.index((1,1))])
    minus=add(row[ss.index((0,0))],row[ss.index((1,0))]) if axis==1 else add(row[ss.index((0,0))],row[ss.index((0,1))])
    plus=(max(plus[0],Q(1)-minus[1],Q(0)),min(plus[1],Q(1)-minus[0],Q(1)))
    if plus[0]>plus[1]:raise Refusal('D24L site complement inconsistent')
    e=mul(val(h),sub(mul(val(2),plus),val(1)))
    out=[]
    for sites,p in zip(ss,row):
        a=h if sites[axis] else -h
        d=mul(p,sub(val(a),e))
        dd=mul(val(2),mul(p,mul(e,sub(e,val(a)))))
        out.append((p,d,dd))
    return tuple(out)


def _second_pair_derivatives(model,profile,field,oldsites,oldext,together,rs,gauss,axis):
    """Rational interval diagonal Hessian of full group/site/extent/Janossy mixture."""
    group=_group_row(model,together)
    ext=model.extent_transition_by_site
    observations={}
    for sites in product((0,1),repeat=2):
        obs=[val(0),val(0),val(0)]
        for modes in product((0,1),repeat=2):
            weight=_rat(ext[sites[0]][oldext[0]][modes[0]])*_rat(ext[sites[1]][oldext[1]][modes[1]])
            js=_full_mark_derivatives(model,profile,sites,modes,rs,gauss,axis)
            for i in range(3):obs[i]=add(obs[i],mul(val(weight),js[i]))
        observations[sites]=tuple(obs)
    second=val(0)
    for (event,groups),w in group.items():
        ng=groups==((0,1),)
        sitesprob=_spatial_derivatives(model,oldsites,ng,rs,axis)
        group2=val(0)
        for sites,(p,p1,p2) in zip(product((0,1),repeat=2),sitesprob):
            o,o1,o2=observations[sites]
            term=add(add(mul(p2,o),mul(val(2),mul(p1,o1))),mul(p,o2))
            group2=add(group2,term)
        second=add(second,mul(val(w),group2))
    return second


def _response_bounds(field,model):
    return _field_response_limits(model,field)


def source_curvature(model,profile,field,oldsites,oldext,together,gauss,subdivisions=2):
    if type(subdivisions) is not int or subdivisions not in (1,2,4,8):
        raise Refusal('D24L unsupported rational curvature grid')
    L,H=_response_bounds(field,model)
    maxj=[Q(0),Q(0)]
    for i,j in product(range(subdivisions),repeat=2):
        r0=(L+(H-L)*i/subdivisions,L+(H-L)*(i+1)/subdivisions)
        r1=(L+(H-L)*j/subdivisions,L+(H-L)*(j+1)/subdivisions)
        for axis in (0,1):
            x=_second_pair_derivatives(model,profile,field,oldsites,oldext,together,(r0,r1),gauss,axis)
            maxj[axis]=max(maxj[axis],abs(x[0]),abs(x[1]))
    if not all(x>0 for x in maxj):raise Refusal('D24L null derivative bound')
    return tuple(maxj)


def certify_two_survivors_d24l(model,profile,epochs,*,parent_grid=2,curvature_slices=2):
    if type(parent_grid) is not int or parent_grid not in (2,3,4):
        raise Refusal('D24L unsupported 4-coordinate exact parent grid')
    if type(curvature_slices) is not int or curvature_slices not in (1,2,4,8):
        raise Refusal('D24L curvature subgrid unsupported')
    _admit_late(model,profile,epochs)
    if (model.model_digest,digest(profile.to_dict()),digest([e.to_dict() for e in epochs]))!=(
        PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D24L frozen source identity mismatch')
    if ([x.status('A') for x in epochs]!=['SCHEDULED_MISSING','ACTIVE'] or
        [x.status('B') for x in epochs]!=['ACTIVE','ACTIVE'] or
        [op.marks for op in epochs[1].epoch.opportunities if op.sensor_id=='B']!=[((.25,),)]):
        raise Refusal('D24L observed/scheduled missing mask or mark changed')
    pre,group,field0,fieldrow,extent,survival,eta,_mark=_pinned_constants(model,profile,epochs)
    base=model.group.base; gauss=_mark_constants(model,profile)
    shapes=_shapes(model)
    curvature={(f,s,e,t):source_curvature(model,profile,f,s,e,t,gauss,curvature_slices)
        for f in (0,1) for s in product((0,1),repeat=2)
        for e in product((0,1),repeat=2) for t in (False,True)}
    # Preserving the D24J full-child-support positivity and exact group/site/extent mixture.
    full={(f,s,e,t):_second_pair_full_mixture_d24j(model,profile,f,s,e,t,(Q(0),Q(1))*4,gauss)
        for f,s,e,t in curvature}
    low=high=probmass=Q(0);terms=0;tight=0
    cache={}
    def mean_enclosure(f,s,e,t,means):
        key=f,s,e,t,means
        if key not in cache:
            cache[key]=_second_pair_full_mixture_d24j(model,profile,f,s,e,t,means,gauss)
        return cache[key]
    for indices in product(range(parent_grid),repeat=4):
        weight,box=_joint_cell(shapes,indices,parent_grid)
        probmass+=weight
        first=(box[:4],box[4:])
        child_mu=[];child_var=[]
        for j in range(4):
            mi,vr=_axis_beta_moments(model,j%2,box[2*j],box[2*j+1])
            child_mu.extend(mi);child_var.append(vr)
        means=tuple(child_mu)
        for f0 in (0,1):
            r0=_w_response(model,f0,*first[0]);r1=_w_response(model,f0,*first[1])
            for together,gprob in ((False,group[0]),(True,group[1])):
                spatial=_spatial_both_d24j(model,r0,r1,together)
                for si,sites in enumerate(product((0,1),repeat=2)):
                    pp=_both_survive_d24j(survival[sites[0]],survival[sites[1]],together,eta)
                    for oldext in product((0,1),repeat=2):
                        t0obs=_t0_pair_selected_likelihood(model,profile,r0,r1,sites,oldext)
                        emass=extent[sites[0]][oldext[0]]*extent[sites[1]][oldext[1]]
                        pref=mul(val(weight*field0[f0]*gprob*emass),
                                 mul(spatial[si],mul(pp,t0obs)))
                        for f1 in (0,1):
                            mu=mean_enclosure(f1,sites,oldext,together,means)
                            coeff=tuple(map(_rat,base.field_values[f1]))
                            vr0=sum((coeff[j]**2*child_var[j] for j in range(2)),Q(0))
                            vr1=sum((coeff[j]**2*child_var[j+2] for j in range(2)),Q(0))
                            cc=curvature[(f1,sites,oldext,together)]
                            err=(cc[0]*vr0+cc[1]*vr1)/2
                            taylor=outward((mu[0]-err,mu[1]+err))
                            old=full[(f1,sites,oldext,together)]
                            bound=(max(Q(0),taylor[0],old[0]),min(taylor[1],old[1]))
                            if not Q(0)<bound[0]<=bound[1]:
                                raise Refusal('D24L conditional joint survivor Beta contradiction')
                            if bound!=old:tight+=1
                            tr=_rat(base.field_transition[f0][f1])
                            term=mul(pref,mul(val(tr),bound))
                            low+=_snap_outward(term[0],den=10**24)
                            high+=_snap_outward(term[1],True,den=10**24)
                            terms+=1
    if probmass!=1:raise Refusal('D24L exact initial parent Beta cell masses not normalized')
    lo=_snap_outward(low*pre['ptwo'][0],den=10**24)
    hi=_snap_outward(high*pre['ptwo'][1],True,den=10**24)
    if not 0<lo<=hi:raise Refusal('D24L full class density invalid')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
            'decision':'ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY',
            'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
            'observations_sha256':digest([e.to_dict() for e in epochs]),
            'history_key':'2_births_two_survive_no_late',
            'parent_grid':parent_grid,'parent_cell_count':parent_grid**4,
            'exact_parent_Beta_mass':str(probmass), 'curvature_slices':curvature_slices,
            'conditional_survivor_Beta_exact_means_variance':True,
            'joint_two_response_second_order_taylor':True,
            'four_site_source_Gibbs_positive_normalizers':True,
            'first_and_second_group_site_extent_mixtures_complete':True,
            'one_shared_nuisance_sign_per_epoch':True,
            'observed_mask_A_missing_B_zero_A_zero_B_mark_025':True,
            'number_of_first_epoch_and_next_field_terms':terms,
            'conditional_second_epoch_terms_tightened':tight,
            'distinct_child_mean_mixtures':len(cache),
            'source_integrand_not_replaced':True,
            'curvature_suprema_exact':{f'{f}_{s}_{e}_{int(t)}':tuple(map(str,v)) for (f,s,e,t),v in curvature.items()},
            'continuous_density_lower_exact':str(lo),'continuous_density_upper_exact':str(hi),
            'continuous_density_lower_display':float(lo),'continuous_density_upper_display':float(hi),
            'full_joint_field_group_site_extent_posterior_certified':False,
            'real_world_actor_detection_qualified':False}
