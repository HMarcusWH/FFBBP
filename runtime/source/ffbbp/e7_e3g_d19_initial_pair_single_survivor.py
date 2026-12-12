"""D19: exact-real, continuous-Beta enclosure of COMPLETE initial-pair/single-survivor stratum.

Two first-epoch births, exactly one survives into epoch 2, zero new births.
All fields, first group partitions, sites, initial/transition extents, both
survivor identities, 4D newborn Beta and conditional 2D survivor Beta covered.
Rational first-Beta cell masses + conditional Beta mean/variance Chebyshev.
This is not a global posterior, real-world source, or q2-bias certificate.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from .common import Refusal,digest
from .e7_e3g_d16_late_birth import _admit_late,_shapes,_joint_cell
from .e7_e3g_d17_complete_late_pair import _group_mass,_spatial_both,_snap_outward
from .e7_e3g_d18_initial_pair_extinct import _pinned_constants,_t0_pair_selected_likelihood
from .e7_e3g_d15_survivor_bernstein import _second_epoch_contribution,_conditional_moment_box
from .e7_e3g_d14_adaptive_stratum import _w_response
from .e7_e3g_d_gaussian_interval import val,add,mul,div,_rat,_exp_real_bounds
from .continuous_influence import _base_stub

SCHEMA='FFBBP_D19_COMPLETE_INITIAL_PAIR_EXACTLY_ONE_SURVIVOR_CONDITIONAL_BETA_V1'

@lru_cache(maxsize=64)
def _one_survivor_probability(p0:Q,p1:Q,together:bool,eta:Q, survivor_id:int):
    """Joint B016 Gibbs normalization, not independent Bernoulli conditioning."""
    if survivor_id not in (0,1) or not (0<p0<1 and 0<p1<1 and eta>=0):
        raise Refusal('D19 invalid one-survivor population support')
    pair=mul(val(p0*p1),_exp_real_bounds((2 if together else 1)*eta))
    den=add(val((1-p0)*(1-p1)+p0*(1-p1)+(1-p0)*p1),pair)
    numerator=(p0*(1-p1) if survivor_id==0 else (1-p0)*p1)
    ans=div(val(numerator),den)
    if not 0<ans[0]<=ans[1]<1:raise Refusal('D19 invalid survivor event interval')
    return ans


def _survivor_child_expectation(model,profile,field,site,extent,parentbox0,parentbox1,radius):
    """Condition on survivor's two parent coordinates; enclose actual Beta child.

    By conditional Beta moment formulas, P(X_child lies in a rational rectangle)
    >= pmin from Chebyshev + union bound. The complementary probability is
    handled with exact-real full-support likelihood bounds.
    """
    full=_second_epoch_contribution(model,profile,field,site,extent,
        (Q(0),Q(1)),(Q(0),Q(1)))
    if radius is None:return full,Q(0)
    child0,tail0,_=_conditional_moment_box(model,0,parentbox0[0],parentbox0[1],radius)
    child1,tail1,_=_conditional_moment_box(model,1,parentbox1[0],parentbox1[1],radius)
    pmin=max(Q(0),Q(1)-tail0-tail1)
    inner=_second_epoch_contribution(model,profile,field,site,extent,child0,child1)
    lo=full[0]+pmin*max(Q(0),inner[0]-full[0])
    hi=full[1]-pmin*max(Q(0),full[1]-inner[1])
    if not 0<=lo<=hi:raise Refusal('D19 conditional Beta moment box incompatible')
    return (lo,hi),pmin


def certify_initial_pair_one_survivor(model,profile,epochs,*,grid=1,moment_radius=None):
    """All paths in N0=2,N1=1,k1=0; only quadrature-free mathematical bounds.

    Birth Beta marginals have exact polynomial CDF in sqrt(W); conditional
    second-epoch survivor Beta CDF is NOT represented as a polynomial.
    """
    if type(grid) is not int or grid not in (1,2,3):
        raise Refusal('D19 bounded four-axis Beta partition grid 1..3')
    if moment_radius not in (None,Q(1,3),Q(2,5)):
        raise Refusal('D19 only audited rational Chebyshev radii allowed')
    _admit_late(model,profile,epochs)
    pre,group,field0,field_mass,extent,survival,eta,_=_pinned_constants(model,profile,epochs)
    b=model.group.base;fieldtr=tuple(tuple(map(_rat,row)) for row in b.field_transition)
    shapes=_shapes(model)
    total_lo=total_hi=total_mass=Q(0)
    min_child_mass=Q(1);max_child_mass=Q(0)
    n_first_worlds=0
    # Preserve exact source group-kernel singleton normalization. No double-count.
    for together in (False,True):
        oldpart=((0,1),) if together else ((0,),(1,))
        for surviving in (0,1):
            core=(0,2,((0,0,(0.4,0.5)),(1,1,(0.6,0.3))),oldpart)
            row=b.group_kernel(_base_stub(model.group,core),(surviving,))
            if len(row)!=1 or row[0][0]!='STAY' or row[0][1]!=((surviving,),) or abs(row[0][2]-1)>1e-12:
                raise Refusal('D19 singleton group transition has unexpected support or mass')
    for choices in product(range(grid),repeat=4):
        cellmass,coords=_joint_cell(shapes,choices,grid)
        total_mass+=cellmass
        boxes=[(coords[2*j],coords[2*j+1]) for j in range(4)]
        resp={f:(_w_response(model,f,*coords[:4]),_w_response(model,f,*coords[4:])) for f in (0,1)}
        # Child intervals depend on surviving parent, site, old extent, field.
        child_cache={}
        for survivor in (0,1):
            for next_field in (0,1):
                for oldsite in (0,1):
                    for oldext in (0,1):
                        iv,pmin=_survivor_child_expectation(model,profile,next_field,oldsite,oldext,
                           boxes[2*survivor],boxes[2*survivor+1],moment_radius)
                        child_cache[survivor,next_field,oldsite,oldext]=iv
                        min_child_mass=min(min_child_mass,pmin)
                        max_child_mass=max(max_child_mass,pmin)
        for first_field in (0,1):
            r0,r1=resp[first_field]
            for together,gp in ((False,group[0]),(True,group[1])):
                spatial=_spatial_both(model,r0,r1,together)
                for sitesindex,sites in enumerate(product((0,1),repeat=2)):
                    sp=spatial[sitesindex]
                    for exts in product((0,1),repeat=2):
                        mode_mass=extent[sites[0]][exts[0]]*extent[sites[1]][exts[1]]
                        observed=_t0_pair_selected_likelihood(model,profile,r0,r1,sites,exts)
                        common=mul(val(cellmass*field0[first_field]*gp*mode_mass),mul(sp,observed))
                        for survivor in (0,1):
                            pop=_one_survivor_probability(survival[sites[0]],survival[sites[1]],together,eta,survivor)
                            for next_field in (0,1):
                                child=child_cache[survivor,next_field,sites[survivor],exts[survivor]]
                                part=mul(common,mul(pop,mul(val(fieldtr[first_field][next_field]),child)))
                                total_lo+=_snap_outward(part[0],den=10**30)
                                total_hi+=_snap_outward(part[1],upper=True,den=10**30)
                                n_first_worlds+=1
    if total_mass!=1 or not 0<total_lo<=total_hi:
        raise Refusal('D19 invalid Beta partition / complete-history interval')
    total_lo=_snap_outward(total_lo*pre['ptwo'][0],den=10**30)
    total_hi=_snap_outward(total_hi*pre['ptwo'][1],upper=True,den=10**30)
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_OTHER_INITIAL_PAIR_HISTORY_CLASSES_OPEN',
     'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
     'observations_sha256':digest([e.to_dict() for e in epochs]),
     'history':'two initial births, exactly one survivor at t1, zero second births (ever-born cap)',
     'all_first_field_group_site_extent_survivor_id_next_field_motion_and_transition_extent':True,
     'initial_Beta_coordinates':4,'nonpolynomial_survivor_Beta_coordinates':2,
     'grid':grid,'cell_count':grid**4,'moment_radius_exact':str(moment_radius) if moment_radius else None,
     'exact_birth_Beta_partition_mass':str(total_mass),'path_contribution_terms':n_first_worlds,
     'conditional_child_mass_lower_exact':str(min_child_mass),
     'conditional_child_mass_upper_exact':str(max_child_mass),
     'continuous_density_lower_exact':str(total_lo),'continuous_density_upper_exact':str(total_hi),
     'continuous_density_lower_display':float(total_lo),'continuous_density_upper_display':float(total_hi),
     'two_survivor_or_mixed_newborn_histories_certified':False,
     'full_continuous_W_posterior_or_q2_bias_certified':False,
     'real_world_source_or_deployment_qualified':False,'mandatory_abstention':True}
