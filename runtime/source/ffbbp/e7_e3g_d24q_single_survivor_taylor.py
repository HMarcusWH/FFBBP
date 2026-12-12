"""D24Q: source-specific two-initial-birth/one-survivor conditional Beta bound.

Research-only B017 frozen 2-epoch synthetic history. This integrates the true
source D19 group, site, extent, survival selection, field and shared-nuisance
Janossy factors, replacing only D19's loose conditional-survivor expectation
with the certified-under-assumptions D24K exact Beta-moment Taylor enclosure.
No source model or selected observation is refitted or altered.

For field response R=c0 W0+c1 W1, Wj | parent ~ Beta(a_j+k_j parent,
 b_j+k_j(1-parent)), conditional independence of the two axes gives
 Var(R|parent)=sum_j c_j^2 Var(Wj|parent). Then
 |E[g(R)|parent]-g(E[R|parent])| <= (sup_R |g''(R)|)/2 Var(R|parent).
The returned expectation interval is intersected with the D19 original
positive full-support bound. It is not a full-joint/operational certificate.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from .common import Refusal,digest
from .e7_e3g_d16_late_birth import _admit_late,_shapes,_joint_cell
from .e7_e3g_d18_initial_pair_extinct import _pinned_constants,_t0_pair_selected_likelihood
from .e7_e3g_d19_initial_pair_single_survivor import _one_survivor_probability,_survivor_child_expectation
from .e7_e3g_d24j_pair_refinement import _spatial_both_d24j
from .e7_e3g_d24k_survivor_taylor import (_axis_beta_moments,_curvature_cert,second_epoch_joint_unimodal)
from .e7_e3g_d15_survivor_bernstein import _second_epoch_contribution
from .e7_e3g_d14_adaptive_stratum import _w_response
from .e7_e3g_d_gaussian_interval import val,mul,outward,_rat
from .e7_e3g_d17_complete_late_pair import _snap_outward
from .e7_e3g_d11_mark_catalog import PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256
from .continuous_influence import _base_stub

SCHEMA='FFBBP_D24Q_TWO_INITIAL_BIRTH_ONE_SURVIVOR_EXACT_BETA_TAYLOR_V1'
ZERO=Q(0);ONE=Q(1)

def certify_pair_one_survivor_d24q(model,profile,epochs,*,grid=2,curvature_slices=4):
    if type(grid) is not int or grid not in (1,2,3,4):raise Refusal('D24Q unsupported parent Beta grid')
    if type(curvature_slices) is not int or curvature_slices not in (2,4,8):
        raise Refusal('D24Q unsupported C2 source curvature grid')
    _admit_late(model,profile,epochs)
    if (model.model_digest,digest(profile.to_dict()),digest([e.to_dict() for e in epochs]))!=(PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D24Q immutable source identity mismatch')
    if ([e.status('A') for e in epochs]!=['SCHEDULED_MISSING','ACTIVE'] or
        [e.status('B') for e in epochs]!=['ACTIVE','ACTIVE'] or
        [op.marks for op in epochs[1].epoch.opportunities if op.sensor_id=='B']!=[((.25,),)]):
        raise Refusal('D24Q observation mask or marked source changed')
    pre,group,field0,_fieldmass,extent,survival,eta,_=_pinned_constants(model,profile,epochs)
    b=model.group.base
    fields=tuple(tuple(map(_rat,r)) for r in b.field_transition)
    shapes=_shapes(model)
    curvature={(f,s,e):_curvature_cert(model,profile,s,e,f,curvature_slices)
             for f in (0,1) for s in (0,1) for e in (0,1)}
    old_full={(f,s,e):_second_epoch_contribution(model,profile,f,s,e,(ZERO,ONE),(ZERO,ONE))
              for f,s,e in curvature}
    # A prior group's singleton group row is unambiguously STAY, as in D19.
    for together in (False,True):
        part=((0,1),) if together else ((0,),(1,))
        for survivor in (0,1):
            probe=(0,2,((0,0,(.4,.5)),(1,1,(.6,.3))),part)
            tr=b.group_kernel(_base_stub(model.group,probe),(survivor,))
            if len(tr)!=1 or tr[0][0]!='STAY' or tr[0][1]!=((survivor,),) or abs(tr[0][2]-1)>1e-12:
                raise Refusal('D24Q source singleton group row not preserved')
    @lru_cache(maxsize=8192)
    def second(f,s,e,mu):
        val0=_second_epoch_contribution(model,profile,f,s,e,mu[:2],mu[2:])
        val1=second_epoch_joint_unimodal(model,profile,f,s,e,mu[:2],mu[2:])
        return max(val0[0],val1[0]),min(val0[1],val1[1])
    lo=hi=probmass=ZERO;terms=0;intersections=0
    for axes in product(range(grid),repeat=4):
        cell,box=_joint_cell(shapes,axes,grid)
        probmass+=cell
        bounds=[(box[2*j],box[2*j+1]) for j in range(4)]
        for f0 in (0,1):
            r0=_w_response(model,f0,*box[:4]);r1=_w_response(model,f0,*box[4:])
            for together,gr in ((False,group[0]),(True,group[1])):
                rows=_spatial_both_d24j(model,r0,r1,together)
                for si,sites in enumerate(product((0,1),repeat=2)):
                    for e0 in product((0,1),repeat=2):
                        emass=extent[sites[0]][e0[0]]*extent[sites[1]][e0[1]]
                        t0=_t0_pair_selected_likelihood(model,profile,r0,r1,sites,e0)
                        prefix=mul(val(cell*field0[f0]*gr*emass),mul(rows[si],t0))
                        for survivor in (0,1):
                            pp=_one_survivor_probability(survival[sites[0]],survival[sites[1]],together,eta,survivor)
                            oldsite=sites[survivor];oldext=e0[survivor]
                            moms=[_axis_beta_moments(model,j,*bounds[2*survivor+j]) for j in (0,1)]
                            mu=tuple(x for m,v in moms for x in m)
                            for f1 in (0,1):
                                center=second(f1,oldsite,oldext,mu)
                                coeff=tuple(map(_rat,b.field_values[f1]))
                                variance=sum((coeff[j]**2*moms[j][1] for j in (0,1)),ZERO)
                                error=curvature[f1,oldsite,oldext]*variance/2
                                taylor=outward((center[0]-error,center[1]+error))
                                old=old_full[f1,oldsite,oldext]
                                bound=max(ZERO,taylor[0],old[0]),min(taylor[1],old[1])
                                if not 0<bound[0]<=bound[1]:raise Refusal('D24Q conditional survivor interval incompatible')
                                if bound!=old:intersections+=1
                                mass=mul(prefix,mul(pp,mul(val(fields[f0][f1]),bound)))
                                lo+=_snap_outward(mass[0],den=10**24)
                                hi+=_snap_outward(mass[1],True,den=10**24)
                                terms+=1
    if probmass!=ONE:raise Refusal('D24Q initial four-Beta mass not normalized')
    low=_snap_outward(lo*pre['ptwo'][0],den=10**24)
    high=_snap_outward(hi*pre['ptwo'][1],True,den=10**24)
    if not 0<low<=high:raise Refusal('D24Q nonpositive full history evidence')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
      'decision':'ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY',
      'history_key':'2_births_one_survive_no_late',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([e.to_dict() for e in epochs]),
      'grid':grid,'parent_cell_count':grid**4,'curvature_slices':curvature_slices,
      'parent_beta_probability_mass_exact':str(probmass),
      'conditional_beta_moments_and_variance':True,
      'source_C2_Taylor_Hessian':True,
      'normalized_pair_Gibbs_survival_selection':True,
      'original_first_group_site_extent_and_two_survivor_id_paths':True,
      'original_second_field_site_extent_shared_nuisance_Janossy':True,
      'sensor_A_t0_scheduled_missing_t1_empty_B_t0_empty_t1_mark025':True,
      'first_epoch_terms':terms,'taylor_intersections':intersections,
      'source_integrand_not_replaced':True,
      'full_joint_posterior_certified':False,'real_world_detection_qualified':False,
      'continuous_density_lower_exact':str(low),'continuous_density_upper_exact':str(high),
      'continuous_density_lower_display':float(low),'continuous_density_upper_display':float(high)}
