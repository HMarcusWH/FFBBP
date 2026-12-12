"""D8 additive exhaustive first-parent spatial-factor audit (frozen 2-entity q2).

Certifies emitted IEEE754 spatial conditional probabilities versus interval-true
real Gibbs softmax formulas for *every* q2-reachable first parent, conditional
on each emitted W coordinate as an exact binary rational. Deliberately does NOT
certify complete source-composed transition arcs, all marked Gaussian factors,
quantile/continuous-W errors, full evidence arithmetic, or posterior ratios.

Source model, D6 rational reference and D7 individual factor checker are
inherited byte-for-byte. Strict separate research output: SOFT_ONLY / ABSTAIN.
"""
from __future__ import annotations
import hashlib, math
from collections import defaultdict
from fractions import Fraction as F
from .common import Refusal, digest
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d4_two_epoch_reference import _admit, fixed_world_any_epoch_binary64_subcertificate
from .e7_e3g_d6_structural_factor_certificate import (
    _spatial_reference,_max_probability_error,CERTIFIED_A_POSTERIORI_TOLERANCE)
from .e7_e3g_d7_second_epoch_certificate import (
    PINNED_MODEL_SHA256, PINNED_PROFILE_SHA256,
    _full_transition_interval_at_source_W,_source_spatial_row)

SCHEMA = 'FFBBP_E7_E3G_D8_ALL_FIRST_PARENT_SPATIAL_SHARD_V1'
WORLD_COUNT = 1058
TOTAL_ARCS = 1153156
SCOPE = 'SOURCE_FIXED_BINARY_RATIONAL_W_T2_Q2_ONLY'


def _frac(f:float)->F:
    if not isinstance(f,(int,float)) or not math.isfinite(float(f)):
        raise Refusal('D8 nonfinite/non-scalar source probability')
    return F.from_float(float(f))


def _kernel_mass_caps(model, first):
    """Exact binary-rational source factor mass caps, with an explicit proof role.

    The bounds apply to a hypothetical exact-product kernel where the spatial
    distribution is changed but all other source-emitted factors are fixed.
    They do NOT bound rounding in source transition_row's product or += steps.
    """
    b=model.group.base
    field_mass=max(sum((_frac(z) for z in row),F(0)) for row in b.field_transition)
    pop_mass=F(0);group_mass=F(0)
    seen_shapes=set()
    for old,_ in first:
        st=(old[0][1],tuple((i,s) for i,s,_ in old[0][2]),old[0][3])
        if st in seen_shapes: continue
        seen_shapes.add(st)
        from .continuous_influence import _base_stub
        stub=_base_stub(model.group,old[0])
        for keep,births,p in b.population_kernel(stub):
            ids=tuple(sorted(keep+tuple(range(old[0][1],old[0][1]+births))))
            group_mass=max(group_mass,sum((_frac(v) for ev,g,v in b.group_kernel(stub,ids)),F(0)))
        pop_mass=max(pop_mass,sum((_frac(p) for k,nb,p in b.population_kernel(stub)),F(0)))
    extent_rows=list(model.extent_initial_by_site)
    extent_rows.extend(row for site in model.extent_transition_by_site for row in site)
    extent_mass=max(sum((_frac(z) for z in row),F(0)) for row in extent_rows)
    if min(field_mass,pop_mass,group_mass,extent_mass)<=0:
        raise Refusal('D8 structural/extent mass bound cannot be established')
    # All binary q2 W masses are exactly 1/4 per live entity, and each W
    # outcome set is a finite normalized probability distribution.
    return {
        'structural_shapes':len(seen_shapes),
        'field_mass_upper_exact':str(field_mass),
        'population_mass_upper_exact':str(pop_mass),
        'group_event_mass_upper_exact':str(group_mass),
        'conditional_extent_mass_upper_exact':str(extent_mass),
        'nonspatial_exact_product_mass_cap':str(field_mass*pop_mass*group_mass*extent_mass**2),
    }


def _picks(row):
    """Three distinct deterministic child entries per parent, not cherry-picked by likelihood."""
    j=(0,len(row)//2,len(row)-1)
    if len(set(j))!=3:raise Refusal('D8 too few legal T2 child entries')
    return j


def audit_shard(model,profile,epochs,*,start:int,stop:int,max_parents_per_shard=128):
    _admit(model,profile,epochs,2)
    if model.model_digest!=PINNED_MODEL_SHA256 or digest(profile.to_dict())!=PINNED_PROFILE_SHA256:
        raise Refusal('D8 is source-pinned to the exact Phase B/D7 model/profile')
    if any(type(v) is not int for v in (start,stop,max_parents_per_shard)) or not (
        0<=start<stop<=WORLD_COUNT and stop-start<=max_parents_per_shard<=128):
        raise Refusal('D8 requires contiguous complete bounded shard 1..128 first parents')
    first=transition_row(model,None,2)
    if len(first)!=WORLD_COUNT:raise Refusal('D8 initial quadrature grid is not the frozen 1058 states')
    maximum_scalar=F(0);maximum_spatial_l1=F(0);maximum_spatial_mass=F(0)
    maximum_arc=F(0);maximum_janossy=F(0)
    parent_records=[];spatial_rows=site_entries=arcs=trans_checks=mark_checks=0
    selected_categories=set();two_entity_rows=0
    for index in range(start,stop):
        parent,root_prob=first[index]
        row=transition_row(model,parent,2)
        arcs+=len(row)
        spatial={}
        for child,p in row:
            core=child[0]
            ids=tuple(v[0] for v in core[2]);ws=tuple(v[2] for v in core[2])
            spatial.setdefault((ids,core[3],core[0],ws),child)
        current_l1=F(0);current_mass=F(0)
        for (ids,groups,field,ws),child in spatial.items():
            source=dict(_source_spatial_row(model,parent,child))
            reference=_spatial_reference(model.group.base,parent[0],ids,groups,field,ws)
            if set(source)!=set(reference):raise Refusal('D8 uncovered/inconsistent spatial support')
            mass=sum((_frac(z) for z in source.values()),F(0))
            maximum_spatial_mass=max(maximum_spatial_mass,abs(mass-1))
            current_mass=max(current_mass,abs(mass-1))
            error=F(0)
            for key,value in source.items():
                er=_max_probability_error(value,reference[key])
                error+=er
                maximum_scalar=max(maximum_scalar,er)
                site_entries+=1
            if len(ids)==2:two_entity_rows+=1
            maximum_spatial_l1=max(maximum_spatial_l1,error)
            current_l1=max(current_l1,error)
            spatial_rows+=1
        for j in _picks(row):
            child,source_p=row[j]
            lo,hi=_full_transition_interval_at_source_W(model,parent,child)
            emitted=_frac(source_p)
            er=max(abs(emitted-lo),abs(emitted-hi))
            if er>CERTIFIED_A_POSTERIORI_TOLERANCE:raise Refusal('D8 full selected source transition out of rational interval')
            maximum_arc=max(maximum_arc,er);trans_checks+=1
            cr=fixed_world_any_epoch_binary64_subcertificate(model,epochs[1],profile,child)
            merr=F(cr['source_absolute_error_upper_exact'])
            if merr>CERTIFIED_A_POSTERIORI_TOLERANCE:raise Refusal('D8 selected Gaussian/Poisson Janossy not certified')
            maximum_janossy=max(maximum_janossy,merr);mark_checks+=1
            count=len(child[0][2]);grp=any(len(g)>1 for g in child[0][3]);
            selected_categories.add((child[0][0],count,grp))
        parent_records.append({
           'index':index, 'field':parent[0][0],
           'first_live_count':len(parent[0][2]),
           'first_grouped':any(len(g)>1 for g in parent[0][3]),
           'second_arc_count':len(row),
           'distinct_spatial_rows':len(spatial),
           'max_spatial_row_l1_display':float(current_l1),
           'max_spatial_row_mass_deviation_display':float(current_mass),
           'root_probability_binary64':root_prob,
        })
    return {
       'schema':SCHEMA,'scope':SCOPE,'claim':'SOFT_ONLY',
       'decision':'ABSTAIN_FULL_TRANSITION_AND_MARKED_POSTERIOR_ERROR_UNCERTIFIED',
       'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
       'observations_sha256':digest([e.to_dict() for e in epochs]),
       'first_total_states':WORLD_COUNT,
       'first_parent_start':start,'first_parent_stop_exclusive':stop,
       'parents_checked':stop-start,
       'T2_transition_arcs_enumerated':arcs,
       'all_distinct_T2_spatial_rows_certified_for_these_parents':spatial_rows,
       'T2_spatial_source_probabilities_certified':site_entries,
       'two_live_entity_spatial_rows':two_entity_rows,
       'selected_full_transition_probability_checks':trans_checks,
       'selected_T2_Gaussian_Poisson_Janossy_checks':mark_checks,
       'selected_child_structural_categories':sorted([list(x) for x in selected_categories]),
       'max_spatial_single_probability_error_upper_exact':str(maximum_scalar),
       'max_spatial_row_L1_error_upper_exact':str(maximum_spatial_l1),
       'max_spatial_row_mass_deviation_exact':str(maximum_spatial_mass),
       'max_selected_transition_abs_error_at_emitted_W_exact':str(maximum_arc),
       'max_selected_janossy_abs_error_at_emitted_W_exact':str(maximum_janossy),
       'parents':parent_records,
       'all_1153156_complete_transitions_numerically_certified':False,
       'all_Gaussian_Poisson_Janossy_terms_certified':False,
       'survivor_quantile_perturbations_propagated':False,
       'full_t2_evidence_or_posterior_error_bound':False,
       'continuous_W_janossy_posterior_error_bound':False,
       'physically_validated_field_mechanism':False,
    }


def merge_shards(parts,model,profile,epochs):
    """Fail-closed coverage merge, not arithmetic-certification promotion."""
    _admit(model,profile,epochs,2)
    if not isinstance(parts,list) or not parts:raise Refusal('D8 no shards provided')
    ordered=sorted(parts,key=lambda x:x.get('first_parent_start',-1))
    needed=0;maxes={k:F(0) for k in (
        'max_spatial_single_probability_error_upper_exact',
        'max_spatial_row_L1_error_upper_exact',
        'max_spatial_row_mass_deviation_exact',
        'max_selected_transition_abs_error_at_emitted_W_exact',
        'max_selected_janossy_abs_error_at_emitted_W_exact')}
    totals={k:0 for k in ('parents_checked','T2_transition_arcs_enumerated',
        'all_distinct_T2_spatial_rows_certified_for_these_parents',
        'T2_spatial_source_probabilities_certified','two_live_entity_spatial_rows',
        'selected_full_transition_probability_checks','selected_T2_Gaussian_Poisson_Janossy_checks')}
    classes=set()
    for part in ordered:
        if not isinstance(part,dict) or part.get('schema')!=SCHEMA or part.get('scope')!=SCOPE:
            raise Refusal('D8 foreign shard or scope')
        if part.get('model_sha256')!=model.model_digest or part.get('profile_sha256')!=digest(profile.to_dict()) or part.get('observations_sha256')!=digest([x.to_dict() for x in epochs]):
            raise Refusal('D8 shard source/model identity mismatch')
        if part.get('first_parent_start')!=needed or part.get('first_parent_stop_exclusive',-1)>WORLD_COUNT:
            raise Refusal('D8 overlapping or missing first-parent indices')
        if part.get('parents_checked')!=part['first_parent_stop_exclusive']-needed:
            raise Refusal('D8 parent coverage count mismatch')
        if len(part.get('parents',[]))!=part['parents_checked'] or any(
           p['index']!=k for k,p in enumerate(part['parents'],needed)):
            raise Refusal('D8 missing or duplicated parent trace')
        if part.get('selected_full_transition_probability_checks')!=3*part['parents_checked'] or part.get('selected_T2_Gaussian_Poisson_Janossy_checks')!=3*part['parents_checked']:
            raise Refusal('D8 selected factor checks incomplete')
        if part.get('all_1153156_complete_transitions_numerically_certified') is not False or part.get('full_t2_evidence_or_posterior_error_bound') is not False:
            raise Refusal('D8 may not upgrade a non-certified component')
        for k in totals:totals[k]+=part[k]
        for k in maxes:maxes[k]=max(maxes[k],F(part[k]))
        for c in part['selected_child_structural_categories']:classes.add(tuple(c))
        needed=part['first_parent_stop_exclusive']
    if needed!=WORLD_COUNT or totals['parents_checked']!=WORLD_COUNT or totals['T2_transition_arcs_enumerated']!=TOTAL_ARCS:
        raise Refusal('D8 all 1058 parents and 1153156 source arcs must be represented')
    root=transition_row(model,None,2)
    if len(root)!=WORLD_COUNT:raise Refusal('D8 source root changed since shards')
    cap=_kernel_mass_caps(model,root)
    # Stochastic-composition lemma: replacing each spatial source conditional
    # by the corresponding ideal conditional in an otherwise EXACT-PRODUCT
    # source-factor model changes the T2 unnormalised row in L1 at most:
    # max_spatial_L1 * field_max_mass * pop_max_mass * group_max_mass
    # * extent_max_mass^2. Conditional site dependence of extents is absorbed
    # by max over all permitted source extent rows.  The q2 W weights are
    # exactly 1/4 and normalized per living entity.
    component_replacement=maxes['max_spatial_row_L1_error_upper_exact']*F(cap['nonspatial_exact_product_mass_cap'])
    return {'schema':'FFBBP_E7_E3G_D8_FULL_FIRST_PARENT_SPATIAL_COVERAGE_V1',
       'claim':'SOFT_ONLY','decision':'ABSTAIN_COMPONENT_SWAP_IS_NOT_POSTERIOR_CERTIFICATION',
       'parent_release_D7_sha256':'65efb790c6578da330600096c1a31628c11e1e7dfdeac65f44ef8be356101e1c',
       'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
       'observations_sha256':digest([e.to_dict() for e in epochs]),
       'shards':[(p['first_parent_start'],p['first_parent_stop_exclusive']) for p in ordered],
       'source_T2_grid_enumerated_unpruned':True,
       'all_reachable_first_parents_spatial_conditionals_enclosed_at_emitted_W':True,
       **totals,**maxes_as_str(maxes),
       'source_binary_rational_nonspatial_mass_caps':cap,
       'ideal_exact_product_spatial_replacement_T2_row_L1_error_upper_exact':str(component_replacement),
       'ideal_exact_product_spatial_replacement_T2_row_L1_error_upper_display':float(component_replacement),
       'quantile_source_error_included':False,
       'source_float_products_and_collision_summations_error_included':False,
       'source_full_Gaussian_Poisson_likelihood_error_included':False,
       'all_1153156_source_transition_arcs_arithmetic_certified':False,
       'evidence_numerators_denominator_ratio_certified':False,
       'continuous_W_quadrature_bias_certified':False,
       'real_world_group_or_field_classification_authorized':False}


def maxes_as_str(maxes):return {k:str(v) for k,v in maxes.items()}
