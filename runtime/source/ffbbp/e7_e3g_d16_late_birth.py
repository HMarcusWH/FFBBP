"""D16 partial-history exact-real certificates for LATE physical births.

Complete H_L: N(t0)=0, Nnew(t1)=1; integrates new-born W_1~initial Beta.
Restricted H_D: N(t0)=0, Nnew(t1)=2, f0=f1=0, separate groups,
  birth sites=(0,0), extent modes=(0,0); integrates both new-born Beta Ws.

Exact source binary-rational inputs; exact normalized Gibbs-Poisson first/second
birth kernels, exact initial Beta cell masses and outward rational exp/Gaussian
intervals. No survivor law, no full evidence/posterior or operational claims.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from .common import Refusal,digest
from .continuous_influence import _base_stub
from .e7_e3g_d14_adaptive_stratum import (_validate,_w_response,_spatial,_rate,
    _half_integer_beta_cdf_polynomial,_cell_weight_mass,_rat,_exp_real_bounds,
    val,add,sub,mul,div,exp_interval)
from .e7_e3g_d15_survivor_bernstein import _t1_marked_likelihood
from .e7_e3g_d4_two_epoch_reference import fixed_world_any_epoch_binary64_subcertificate
from .e7_e3g_d_gaussian_interval import gaussian_density
from .e7_e3g_d_quantile_temporal import ideal_gauss_node_interval,exact_inverse_beta_bracket
from .e7_e3g_d11_mark_catalog import (PINNED_MODEL_SHA256,
    PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256)

SCHEMA='FFBBP_D16_EXACT_BETA_LATE_NEWBORN_PARTIAL_HISTORIES_V1'


def _admit_late(model,profile,epochs):
    _validate(model,profile,epochs)
    if (model.model_digest,digest(profile.to_dict()),digest([e.to_dict() for e in epochs])) != (
        PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D16 source/observation identity mismatch')
    if any(op.marks for op in epochs[1].epoch.opportunities if op.sensor_id=='A') or [op.marks for op in epochs[1].epoch.opportunities if op.sensor_id=='B']!=[((.25,),)]:
        raise Refusal('D16 fixed second-epoch B one-mark record only')
    # D14's monotone source softmax proof uses strictly positive initial rates.
    b=model.group.base
    if not all(x>0 for x in b.birth_site) or not all(x>0 for x in b.group_event_weights):
        raise Refusal('D16 strictly positive spatial and group mass')


def _pre(model,profile,epochs):
    b=model.group.base
    lam=_rat(b.birth_rate)
    ex=_exp_real_bounds(_rat(b.population_coupling))
    den=add(val(1+lam),mul(val(lam*lam/2),ex))
    pn=div(val(1),den)
    po=div(val(lam),den)
    pt=div(mul(val(lam*lam/2),ex),den)
    # Two independent population steps: the old state at t1 is empty again.
    # Product of normalized birth probabilities: t0=0, then t1=1 or =2.
    t0= fixed_world_any_epoch_binary64_subcertificate(model,epochs[0],profile,((0,0,(),()),()))
    empty=(Q(t0['true_fixed_binary_W_density_lower_exact']),Q(t0['true_fixed_binary_W_density_upper_exact']))
    if min(empty)<=0 or not (pn[0]>0 and po[0]>0 and pt[0]>0):
        raise Refusal('D16 source birth/empty report positivity lost')
    field=tuple(sum((_rat(b.field_initial[f0])*_rat(b.field_transition[f0][f1]) for f0 in (0,1)),Q(0))
        for f1 in (0,1))
    fieldrestricted=_rat(b.field_initial[0])*_rat(b.field_transition[0][0])
    extent=tuple(tuple(_rat(x) for x in row) for row in model.extent_initial_by_site)
    if not all(x>0 for row in extent for x in row) or not all(x>0 for x in field):
        raise Refusal('D16 source field/extents strictly positive required')
    events=b.group_kernel(_base_stub(model.group,None),(0,1))
    stay=[p for e,g,p in events if (e,g)==('STAY',((0,),(1,)))]
    if len(stay)!=1 or stay[0]<=0:raise Refusal('D16 separate-STAY group event absent')
    # Mathematical exact-real coefficient from stored binary64 group weights,
    # never treat the binary64 _softmax of a group row as exact real.
    g=(_rat(b.group_event_weights[0])+_rat(b.group_event_weights[1]))/sum((_rat(x) for x in b.group_event_weights),Q(0))
    if abs(g-_rat(stay[0]))>Q(1,10**12):
        raise Refusal('D16 frozen group kernel incompatible')
    return {'pnone':pn,'pone':po,'ptwo':pt,'empty':empty,'field':field,
        'restricted_field':fieldrestricted,'extent':extent,'stay_group':g}


def _single_integrand(model,profile,pre,bounds):
    acc=val(0)
    for f1 in (0,1):
        r=_w_response(model,f1,*bounds)
        part=val(0)
        for site in (0,1):
            sp=_spatial(model,r,site)
            for ext in (0,1):
                e=_rat(pre['extent'][site][ext])
                L=_t1_marked_likelihood(model,profile,r,site,ext)
                part=add(part,mul(sp,mul(val(e),L)))
        acc=add(acc,mul(val(pre['field'][f1]),part))
    return mul(mul(pre['pnone'],pre['pone']),mul(pre['empty'],acc))


def _two_birth_spatial_00(model,r0,r1):
    b=model.group.base;h=_rat(b.field_motion_gain)
    n=_rat(b.nongroup_motion_coupling)
    rows=[]
    for s0,s1 in product((0,1),repeat=2):
        # No past sites; source pair site coupling is NONgroup when STAY separate.
        q0=(-1 if s0==0 else 1)*h
        q1=(-1 if s1==0 else 1)*h
        il=(q0*(r0[0] if q0>=0 else r0[1])+q1*(r1[0] if q1>=0 else r1[1])+(n if s0==s1 else 0))
        ih=(q0*(r0[1] if q0>=0 else r0[0])+q1*(r1[1] if q1>=0 else r1[0])+(n if s0==s1 else 0))
        rows.append(mul(val(_rat(b.birth_site[s0])*_rat(b.birth_site[s1])),exp_interval((il,ih))))
    denom=val(0)
    for v in rows:denom=add(denom,v)
    result=div(rows[0],denom)
    if not (Q(0)<result[0]<=result[1]<Q(1)):
        raise Refusal('D16 two-entity Gibbs probability not strictly interior')
    return result


def _two_newborn_marked_likelihood(model,profile,r0,r1):
    """Two physical target intensities, exactly ONE shared sign per epoch."""
    rho=_rat(profile.shared_state_probability);out=val(0)
    for sign,prob in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if not prob:continue
        products=[]
        for src in ('A','B'):
            prm=profile.sensors[src];law=model.observation.sensors[src]
            gain=1+sign*_rat(prm.relative_count_gain)
            if gain<=0:raise Refusal('D16 nuisance intensity gain must stay positive')
            clutter=gain*_rat(law['clutter_rate'])
            targets=[]
            for r in (r0,r1):
                targets.append(mul(val(gain*_rate(model,src,0,0)),
                    exp_interval((_rat(model.field_return_gain)*r[0],_rat(model.field_return_gain)*r[1]))))
            alltarget=add(targets[0],targets[1]);total=add(val(clutter),alltarget)
            void=exp_interval((-total[1],-total[0]))
            if src=='A':
                factor=mul(val(_rat(prm.report_empty)),void)
            else:
                mark=Q(1,4);bias=sign*_rat(prm.mark_bias[0])
                gc=gaussian_density(mark,_rat(law['clutter_mean'][0])+bias,
                    _rat(law['clutter_covariance'][0][0]))
                gt=gaussian_density(mark,_rat(law['means'][0][0])+bias,
                    _rat(law['covariances'][0][0][0]))
                mix=add(mul(val(clutter),gc),mul(alltarget,gt))
                factor=mul(val(_rat(prm.report_nonempty)),mul(void,mix))
            products.append(factor)
        out=add(out,mul(val(prob),mul(products[0],products[1])))
    if out[0]<=0:raise Refusal('D16 two-target marked Janossy not positive')
    return out


def _two_restricted_integrand(model,profile,pre,bounds0,bounds1):
    r0=_w_response(model,0,*bounds0)
    r1=_w_response(model,0,*bounds1)
    sp=_two_birth_spatial_00(model,r0,r1)
    l=_two_newborn_marked_likelihood(model,profile,r0,r1)
    ext=pre['extent'][0][0]
    fixed=val(pre['restricted_field']*pre['stay_group']*ext*ext)
    return mul(mul(pre['pnone'],pre['ptwo']),mul(pre['empty'],mul(fixed,mul(sp,l))))


def _shapes(model):return tuple(_half_integer_beta_cdf_polynomial(*x) for x in model.group.beta_initial)


def _joint_cell(shapes,indices,den):
    if len(indices)%2:raise Refusal('Beta coordinates must be paired')
    cellmass=Q(1);wh=[]
    for j,k in enumerate(indices):
        lo=Q(k,den);hi=Q(k+1,den)
        p=_cell_weight_mass(shapes[j%2],lo,hi)
        if p<=0:raise Refusal('D16 nonpositive exact Beta cell probability')
        cellmass*=p
        wh.extend((lo*lo,hi*hi))
    return cellmass,tuple(wh)


def _ideal_gauss_q2(model,profile,pre,two):
    rows=[]
    for a,b in model.group.beta_initial:
        vals=[]
        for i in (0,1):
            u=ideal_gauss_node_interval(2,i)
            vals.append(exact_inverse_beta_bracket(a,b,u[0],u[1],steps=88))
        rows.append(tuple(vals))
    total=val(0)
    for choices in product((0,1),repeat=4 if two else 2):
        boxes=tuple(z for k,c in enumerate(choices) for z in rows[k%2][c])
        if two:
            iv=_two_restricted_integrand(model,profile,pre,boxes[:4],boxes[4:])
        else:iv=_single_integrand(model,profile,pre,boxes)
        total=add(total,mul(val(Q(1,2**len(choices))),iv))
    return total


def certify_late_birth_histories(model,profile,epochs,*,single_grid=4,two_grid=1):
    """Finite exact-rational y=sqrt(W) product-cell integration certificate.

    Parent model assumptions source-pinned. For late-born entities W~Beta(initial)
    independently, *not* the survivor Beta process.
    """
    if type(single_grid) is not int or single_grid not in (1,2,4,8,16):
        raise Refusal('D16 bounded single-newborn y-grid 1,2,4,8,16')
    if type(two_grid) is not int or two_grid not in (1,2,3,4):
        raise Refusal('D16 bounded two-newborn y-grid 1..4')
    _admit_late(model,profile,epochs)
    pre=_pre(model,profile,epochs)
    shapes=_shapes(model)
    lo=hi=mass=Q(0)
    for indices in product(range(single_grid),repeat=2):
        p,box=_joint_cell(shapes,indices,single_grid)
        ans=mul(val(p),_single_integrand(model,profile,pre,box))
        lo+=ans[0];hi+=ans[1];mass+=p
    if mass!=1 or not 0<lo<=hi:raise Refusal('D16 exact one-newborn Beta mass enclosure failed')
    lo2=hi2=mass2=Q(0)
    for indices in product(range(two_grid),repeat=4):
        p,box=_joint_cell(shapes,indices,two_grid)
        ans=mul(val(p),_two_restricted_integrand(model,profile,pre,box[:4],box[4:]))
        lo2+=ans[0];hi2+=ans[1];mass2+=p
    if mass2!=1 or not 0<lo2<=hi2:raise Refusal('D16 exact two-newborn Beta product mass enclosure failed')
    q1=_ideal_gauss_q2(model,profile,pre,False)
    q2=_ideal_gauss_q2(model,profile,pre,True)
    er1=max(abs(q1[1]-lo),abs(hi-q1[0]))
    er2=max(abs(q2[1]-lo2),abs(hi2-q2[0]))
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_PARTIAL_HISTORY_ONLY',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([e.to_dict() for e in epochs]),
      'single_newborn_complete_history':'zero t0 births; exactly one birth t1, no survivors',
      'two_newborn_restricted_history':'zero t0 births; exactly two t1 births; f0=f1=0; STAY separate groups; sites=(0,0); extent=(0,0)',
      'single_grid':single_grid,'two_grid':two_grid,
      'single_cell_count':single_grid**2,'two_cell_count':two_grid**4,
      'single_initial_Beta_product_mass_exact':str(mass),'two_initial_Beta_product_mass_exact':str(mass2),
      'single_continuous_W_density_lower_exact':str(lo),'single_continuous_W_density_upper_exact':str(hi),
      'two_restricted_continuous_W_density_lower_exact':str(lo2),'two_restricted_continuous_W_density_upper_exact':str(hi2),
      'single_lower_display':float(lo),'single_upper_display':float(hi),
      'two_restricted_lower_display':float(lo2),'two_restricted_upper_display':float(hi2),
      'ideal_q2_single_lower_exact':str(q1[0]),'ideal_q2_single_upper_exact':str(q1[1]),
      'ideal_q2_two_restricted_lower_exact':str(q2[0]),'ideal_q2_two_restricted_upper_exact':str(q2[1]),
      'single_continuous_vs_ideal_q2_error_upper_exact':str(er1),
      'two_restricted_continuous_vs_ideal_q2_error_upper_exact':str(er2),
      'all_other_histories_nonnegative':True,'newborn_Beta_coordinates_integrated_exact_cell_probability':True,
      'surviving_pair_or_all_two_newborn_states_certified':False,
      'all_remaining_histories_or_full_bias_certified':False,
      'full_source_posterior_certified':False,'real_world_source_or_deployment_qualified':False,
      'mandatory_abstention':True}
