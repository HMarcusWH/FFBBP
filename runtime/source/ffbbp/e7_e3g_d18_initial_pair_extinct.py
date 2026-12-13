"""D18: exact-rational continuous-Beta certificate of complete INITIAL-pair extinction.

Pinned B017/E3/G synthetic T2: exactly two births at t0, both die by t1,
zero additional births (ever-born cap two). Integrates all first-field choices,
all pair partitions, all birth sites/extents and all four initial Beta weights.
Second-epoch marked clutter likelihood is retained with selection/nuisance.
No surviving W transitions, no global posterior or physical-source claims.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
from .common import Refusal,digest
from .e7_e3g_d16_late_birth import _admit_late,_shapes,_joint_cell
from .e7_e3g_d17_complete_late_pair import _group_mass,_spatial_both,_q2_nodes,_snap_outward,_exp_certified
from .e7_e3g_d14_adaptive_stratum import _w_response,_rate,_pre_constants
from .e7_e3g_d_gaussian_interval import val,add,mul,div,_rat,_exp_real_bounds
from .e7_e3g_d4_two_epoch_reference import fixed_world_any_epoch_binary64_subcertificate
from .continuous_influence import _base_stub

SCHEMA='FFBBP_D18_COMPLETE_INITIAL_PAIR_EXTINCT_EXACT_BETA_CELLS_V1'

@lru_cache(maxsize=256)
def _p_zero_given_pair(site0:int,site1:int,together:bool,p0:Q,p1:Q,eta:Q):
    """Gibbs-normalized joint survivor law when next_id=2 forbids more births.

    Surviving both incurs exp(eta*[choose(2,2)+old-group-pair]), while
    other masks have no pair interaction. The common Pois(k=0) cancels.
    """
    if not (site0 in (0,1) and site1 in (0,1) and Q(0)<p0<Q(1) and Q(0)<p1<Q(1) and eta>=0):
        raise Refusal('D18 invalid two-parent structural contract')
    ee=_exp_real_bounds((2 if together else 1)*eta)
    a=(1-p0)*(1-p1)
    b=p0*(1-p1)+(1-p0)*p1
    c=p0*p1
    den=add(val(a+b),mul(val(c),ee))
    ans=div(val(a),den)
    if not Q(0)<ans[0]<=ans[1]<Q(1):raise Refusal('D18 valid positive extinction-row probability required')
    return ans


def _t0_pair_selected_likelihood(model,profile,response0,response1,sites,exts):
    """A SCHEDULED_MISSING, B observed empty; same nuisance sign A and B."""
    rho=_rat(profile.shared_state_probability)
    gain_return=_rat(model.field_return_gain)
    exp0=_exp_certified(gain_return*response0[0],gain_return*response0[1])
    exp1=_exp_certified(gain_return*response1[0],gain_return*response1[1])
    out=val(0)
    for sign,prior in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if prior==0:continue
        parts=[]
        for src in ('A','B'):
            ps=profile.sensors[src];obs=model.observation.sensors[src]
            count_gain=1+sign*_rat(ps.relative_count_gain)
            if count_gain<=0:raise Refusal('D18 positive shared nuisance required')
            t0=mul(val(count_gain*_rate(model,src,sites[0],exts[0])),exp0)
            t1=mul(val(count_gain*_rate(model,src,sites[1],exts[1])),exp1)
            total=add(val(count_gain*_rat(obs['clutter_rate'])),add(t0,t1))
            void=_exp_certified(-total[1],-total[0])
            pe,pn=_rat(ps.report_empty),_rat(ps.report_nonempty)
            if src=='A':
                # Selection law at A: 1-p_nonempty + (p_nonempty-p_empty)*Pois0.
                offset=val(1-pn)
                factor=add(offset,mul(val(pn-pe),void))
            else:factor=mul(val(pe),void)
            if factor[0]<0:raise Refusal('D18 negative selective-report factor')
            parts.append(factor)
        out=add(out,mul(val(prior),mul(parts[0],parts[1])))
    if out[0]<=0:raise Refusal('D18 strictly positive initial selected-Janossy required')
    return out


def _pinned_constants(model,profile,epochs):
    b=model.group.base
    # Reuse D16 exact empty-parent birth-law denominator; no B017 law change.
    from .e7_e3g_d16_late_birth import _pre
    pre=_pre(model,profile,epochs)
    group=_group_mass(model,pre)
    initial_field=tuple(map(_rat,b.field_initial))
    field_row_mass=tuple(sum(map(_rat,row),Q(0)) for row in b.field_transition)
    extent=pre['extent']
    survival=tuple(map(_rat,b.survival_by_site))
    eta=_rat(b.population_coupling)
    # This is the t1 EMPTY (A zero, B one Gaussian mark) selected likelihood.
    evidence=fixed_world_any_epoch_binary64_subcertificate(model,epochs[1],profile,((0,2,(),()),()))
    mark=(Q(evidence['true_fixed_binary_W_density_lower_exact']),Q(evidence['true_fixed_binary_W_density_upper_exact']))
    if not (Q(0)<mark[0]<=mark[1] and all(x>0 for x in field_row_mass)
        and all(x>0 for x in initial_field) and sum(initial_field,Q(0))>0):
        raise Refusal('D18 invalid field/empty-mark source normalization')
    # In source group_kernel(old with no live IDs), all three event weights
    # coalesce onto STAY; cannot multiply by a second group-event probability.
    if abs(sum(x for _,_,x in b.group_kernel(_base_stub(model.group,None),()))-1)>1e-12:
        raise Refusal('D18 empty-next group kernel not normalized')
    return pre,group,initial_field,field_row_mass,extent,survival,eta,mark


def _history_interval(model,profile,constants,box0,box1):
    pre,group,initial,fieldrow,extent,survival,eta,mark=constants
    acc=val(0)
    for field in (0,1):
        r0=_w_response(model,field,*box0);r1=_w_response(model,field,*box1)
        fieldcontrib=val(0)
        for together,group_p in ((False,group[0]),(True,group[1])):
            spatial=_spatial_both(model,r0,r1,together)
            groupcontrib=val(0)
            for index,sites in enumerate(product((0,1),repeat=2)):
                survive=_p_zero_given_pair(sites[0],sites[1],together,
                    survival[sites[0]],survival[sites[1]],eta)
                likelihood=val(0)
                for exts in product((0,1),repeat=2):
                    row_mass=extent[sites[0]][exts[0]]*extent[sites[1]][exts[1]]
                    obs=_t0_pair_selected_likelihood(model,profile,r0,r1,sites,exts)
                    likelihood=add(likelihood,mul(val(row_mass),obs))
                groupcontrib=add(groupcontrib,mul(spatial[index],mul(survive,likelihood)))
            fieldcontrib=add(fieldcontrib,mul(val(group_p),groupcontrib))
        acc=add(acc,mul(val(initial[field]*fieldrow[field]),fieldcontrib))
    return mul(mul(pre['ptwo'],mark),acc)


def certify_initial_pair_extinct(model,profile,epochs,*,grid=1,include_ideal_q2=False):
    if type(grid) is not int or grid not in (1,2,3):
        raise Refusal('D18 grid must be bounded 1..3')
    if type(include_ideal_q2) is not bool:raise Refusal('D18 Boolean q2 selector required')
    _admit_late(model,profile,epochs)
    constants=_pinned_constants(model,profile,epochs)
    shapes=_shapes(model)
    low=high=mass=Q(0)
    for choices in product(range(grid),repeat=4):
        weight,box=_joint_cell(shapes,choices,grid)
        interval=_history_interval(model,profile,constants,box[:4],box[4:])
        mass+=weight
        low+=_snap_outward(weight*interval[0]);high+=_snap_outward(weight*interval[1],True)
    if mass!=1 or not Q(0)<low<=high:
        raise Refusal('D18 incomplete Beta partition or invalid certified integral')
    ans={
      'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_INCOMPLETE_HISTORY_BUDGET',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([e.to_dict() for e in epochs]),
      'physical_history':'exactly two first-epoch births, both extinct, zero second-epoch births',
      'all_two_first_birth_field_group_site_extent_configs_certified_for_extinction':True,
      'second_epoch_survivors_present':False,'second_epoch_new_births':0,
      'field_support':2,'group_support':2,'site_pair_support':4,'extent_pair_support':4,
      'initial_Beta_coordinates':4,'grid':grid,'beta_cell_count':grid**4,
      'exact_initial_Beta_mass_total':str(mass),
      'continuous_density_lower_exact':str(low),'continuous_density_upper_exact':str(high),
      'continuous_density_lower_display':float(low),'continuous_density_upper_display':float(high),
      'two_survivors_or_mixed_survivor_newborn_histories_certified':False,
      'complete_continuous_W_q2_bias_or_posterior_certified':False,
      'physical_sensors_or_production_qualification_allowed':False,
      'mandatory_abstention':True}
    if include_ideal_q2:
        nodes=_q2_nodes(model);qlo=qhi=Q(0)
        for choices in product((0,1),repeat=4):
            box=tuple(x for k,c in enumerate(choices) for x in nodes[k%2][c])
            iv=_history_interval(model,profile,constants,box[:4],box[4:])
            qlo+=iv[0]/16;qhi+=iv[1]/16
        if not Q(0)<qlo<=qhi:raise Refusal('D18 exact finite q2 enclosure invalid')
        ans.update(ideal_q2_lower_exact=str(qlo),ideal_q2_upper_exact=str(qhi),
            continuous_vs_ideal_q2_history_only_error_upper_exact=str(max(qhi-low,high-qlo)))
    return ans
