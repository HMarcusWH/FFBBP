"""D7: scoped a-posteriori rational enclosures for actual second-epoch G factors.

Uses ORIGINAL B017/E3G source transition_row and selected Janossy, but independently
reconstructs the exact-real kernels for their *emitted binary64 W coordinates*.
This is source-input-specific, not a global source float ledger, not a guarantee
for inverse-Beta ideal parent inputs, continuous-W integration or a posterior.
Always SOFT_ONLY/ABSTAIN, never an operational inference output.
"""
from __future__ import annotations
from fractions import Fraction as F
from collections import defaultdict
from .common import Refusal, digest
from .continuous_influence import _base_stub
from .e7_e3g_population_quadrature import transition_row, beta_quantiles
from .e7_e3g_d4_two_epoch_reference import _admit, fixed_world_any_epoch_binary64_subcertificate
from .e7_e3g_d6_structural_factor_certificate import (
    _population_reference, _group_reference, _spatial_reference,
    _max_probability_error, CERTIFIED_A_POSTERIORI_TOLERANCE,
)

SCHEMA = 'FFBBP_E7_E3G_D7_SELECTED_T2_SOURCE_FACTOR_CERTIFICATE_V1'
PINNED_MODEL_SHA256='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PINNED_PROFILE_SHA256='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'


def _category(w):
    core=w[0]
    return (core[0], len(core[2]), any(len(g)>1 for g in core[3]))


def selected_first_parents(first):
    """First source state of each (field, cardinality, grouped) family: eight strata."""
    found={}
    for j,(world,p) in enumerate(first):
        found.setdefault(_category(world),(j,world))
    if len(found)!=8:
        raise Refusal('D7 frozen profile must have eight nonempty root strata')
    return [found[k] for k in sorted(found)]


def selected_second_worlds(row):
    """Two deterministic representatives from each nonempty T2 state stratum."""
    grouped=defaultdict(list)
    for j,(world,p) in enumerate(row):grouped[_category(world)].append((j,world,p))
    if len(grouped)!=8:raise Refusal('D7 expected eight second-epoch state strata')
    result=[]
    for cat in sorted(grouped):
        rows=grouped[cat]
        result.extend(rows[:1]+rows[-1:] if len(rows)>1 else rows)
    return result


def _source_spatial_row(model,old,world):
    core=world[0]; ids=tuple(ent[0] for ent in core[2]); weights=tuple(ent[2] for ent in core[2])
    return model.group.spatial_kernel(old[0],ids,core[3],core[0],weights)


def _full_transition_interval_at_source_W(model,old,new,*,pop_reference=None,spatial_reference=None):
    """Exact-real probability of one q2 transition at emitted W, including merged events.

    This treats q2 GL weights exactly 1/2 in the mathematically defined
    quantile quadrature, *but treats every emitted W as a fixed exact binary
    rational*, not as a certified exact inverse-Beta node. Source's candidate
    world already carries extents; no history truncation or conditional MAP.
    """
    b=model.group.base
    core=new[0];oldcore=old[0]
    ids=tuple(x[0] for x in core[2]);ws=tuple(x[2] for x in core[2])
    keep=tuple(i for i,s,w in oldcore[2] if i in ids)
    births=core[1]-oldcore[1]
    if births<0 or births>2 or ids!=tuple(sorted(keep+tuple(range(oldcore[1],oldcore[1]+births)))):
        raise Refusal('D7 invalid birth/survivor identity')
    pr=(pop_reference if pop_reference is not None else _population_reference(b,_base_stub(model.group,oldcore)))
    if (keep,births) not in pr:raise Refusal('D7 missing legal population event')
    gr=_group_reference(b,_base_stub(model.group,oldcore),ids)
    g=sum((p for (ev,groups),p in gr.items() if groups==core[3]),F(0))
    if g<=0:raise Refusal('D7 missing legal group partition')
    if pop_reference is None: pop_reference=pr
    # The source's q2 GL probability is exactly 1/4 per 2D entity draw.
    # Check that each emitted W actually corresponds to a source Beta node.
    mass=F(1)
    for i,w in zip(ids,ws):
        candidates=beta_quantiles(model,old,i,2)
        matches=[p for v,p in candidates if tuple(v)==tuple(w)]
        if len(matches)!=1 or F.from_float(matches[0])!=F(1,4):
            raise Refusal('D7 child influence is not an admitted q2 source node')
        mass*=F(1,4)
    frow=b.field_transition[oldcore[0]]
    f=F.from_float(float(frow[core[0]]))
    if f<=0:raise Refusal('D7 field transition unsupported')
    # Existing site-specific extent rows are directly supplied exact binary
    # numbers, but their real normalization is a *source-model assumption*.
    extent=F(1)
    for (_i,mode),row in zip(new[1],model.extent_rows(old,core)):
        if not 0<=mode<len(row):raise Refusal('D7 invalid extent')
        extent*=F.from_float(float(row[mode]))
    if extent<=0:raise Refusal('D7 source extent has no positive support')
    sr=(spatial_reference if spatial_reference is not None else
        _spatial_reference(b,oldcore,ids,core[3],core[0],ws))
    sites=tuple(ent[1] for ent in core[2])
    if sites not in sr:raise Refusal('D7 source site unsupported')
    factor=f*g*mass*extent
    pop=pr[(keep,births)]
    return factor*pop[0]*sr[sites][0],factor*pop[1]*sr[sites][1]


def certified_second_epoch_factors(model,profile,epochs,*,max_parents=8,
                                   selected_arcs_per_parent=14,
                                   numerical_error_cap=F(1,10**12)):
    """Audit all T2 spatial conditionals for chosen parent strata, selected
    complete q2 transition arcs, and selected full Gaussian/Poisson Janossy.

    NOTE: this intentionally does NOT evaluate the full 1,153,156 arcs.
    The input record is an observation-only synthetic *model fixture*.
    """
    _admit(model,profile,epochs,2)
    if model.model_digest!=PINNED_MODEL_SHA256 or digest(profile.to_dict())!=PINNED_PROFILE_SHA256:
        raise Refusal('D7 only certifies the frozen source model and selected-sensor parameters')
    if numerical_error_cap != CERTIFIED_A_POSTERIORI_TOLERANCE:
        raise Refusal('D7 numerical refusal limit is fixed to inherited source tolerance')
    if type(max_parents) is not int or max_parents!=8 or type(selected_arcs_per_parent) is not int or selected_arcs_per_parent!=14:
        raise Refusal('D7 frozen eight-strata/14-arcs-per-parent scope only')
    first=transition_row(model,None,2)
    if len(first)!=1058:raise Refusal('D7 frozen first-epoch q2 source grid changed')
    rows=[]; max_sp_scalar=F(0);max_sp_l1=F(0);max_sp_mass=F(0)
    max_arc=F(0);max_mark=F(0)
    spatial_rows=spatial_outputs=arcs=mark_checks=0
    field_exact_input_row_deviation=F(0)
    extent_exact_input_row_deviation=F(0)
    two_entity_rows=0;survivor_parents=0
    witness_records=[]
    for first_idx,old in selected_first_parents(first):
        row=transition_row(model,old,2)
        selected=selected_second_worlds(row)
        if len(selected)!=14:raise Refusal('D7 each selected parent requires 14 complete arc examples')
        if len(old[0][2]):survivor_parents+=1
        # Every conditional spatial row in this selected parent's complete T2
        # transition *support* is checked, not merely 16 sampled rows.
        spatial={}
        for world,tr in row:
            core=world[0]
            ids=tuple(v[0] for v in core[2]);ws=tuple(v[2] for v in core[2])
            key=(ids,core[3],core[0],ws)
            spatial.setdefault(key,world)
        per_parent=0
        for (ids,groups,field,ws),world in spatial.items():
            src=dict(_source_spatial_row(model,old,world))
            ref=_spatial_reference(model.group.base,old[0],ids,groups,field,ws)
            if set(src)!=set(ref):raise Refusal('D7 second spatial support disagreement')
            l1=F(0);mass=sum((F.from_float(float(v)) for v in src.values()),F(0))
            max_sp_mass=max(max_sp_mass,abs(mass-1))
            if len(ids)==2:two_entity_rows+=1
            for sites,p in src.items():
                err=_max_probability_error(p,ref[sites])
                max_sp_scalar=max(max_sp_scalar,err)
                l1+=err;spatial_outputs+=1
            max_sp_l1=max(max_sp_l1,l1);spatial_rows+=1;per_parent+=1
        fieldrow=model.group.base.field_transition[old[0][0]]
        field_exact_input_row_deviation=max(field_exact_input_row_deviation,
             abs(sum((F.from_float(float(x)) for x in fieldrow),F(0))-1))
        pop_ref=_population_reference(model.group.base,_base_stub(model.group,old[0]))
        per_arc=0
        for pick_idx,(child_idx,new,prob) in enumerate(selected):
            core=new[0]
            ids=tuple(v[0] for v in core[2]);ws=tuple(v[2] for v in core[2])
            for extent_row in model.extent_rows(old,core):
                extent_exact_input_row_deviation=max(extent_exact_input_row_deviation,
                    abs(sum((F.from_float(float(z)) for z in extent_row),F(0))-1))
            refsp=_spatial_reference(model.group.base,old[0],ids,core[3],core[0],ws)
            low,high=_full_transition_interval_at_source_W(model,old,new,
                pop_reference=pop_ref,spatial_reference=refsp)
            exact=F.from_float(float(prob))
            err=max(abs(exact-low),abs(exact-high))
            if err>numerical_error_cap:raise Refusal('D7 source T2 transition weight outside admitted rational envelope')
            max_arc=max(max_arc,err);arcs+=1;per_arc+=1
            cert=fixed_world_any_epoch_binary64_subcertificate(model,epochs[1],profile,new)
            mark_err=F(cert['source_absolute_error_upper_exact'])
            if mark_err>numerical_error_cap:raise Refusal('D7 second selected likelihood outside admitted source arithmetic envelope')
            max_mark=max(max_mark,mark_err);mark_checks+=1
            if pick_idx in (2,6,13):  # Three witness families from EACH of 8 parent strata.
                source_spatial=dict(_source_spatial_row(model,old,new))
                sites=tuple(v[1] for v in core[2])
                witness_records.append({'parent_index':first_idx,'child_index':child_idx,
                    'parent_world':old,'world':new,
                    'source_transition_binary64':prob,
                    'source_spatial_binary64':source_spatial[sites],
                    'spatial_exact_real_interval':[str(refsp[sites][0]),str(refsp[sites][1])],
                    'transition_ideal_at_float_W_interval':[str(low),str(high)],
                    'source_transition_error_upper_exact':str(err),
                    'source_janossy_binary64':cert['source_binary64_float'],
                    'source_janossy_exact_real_interval':[
                        cert['true_fixed_binary_W_density_lower_exact'],
                        cert['true_fixed_binary_W_density_upper_exact']],
                    'source_janossy_error_upper_exact':str(mark_err)})
        if per_arc!=14:raise Refusal('D7 selected parent lost an arc')
        rows.append({'parent_index':first_idx,
                     'field':old[0][0],'first_live_count':len(old[0][2]),
                     'first_grouped':any(len(g)>1 for g in old[0][3]),
                     'full_T2_row_states_enumerated_for_selection':len(row),
                     'all_T2_spatial_conditional_rows_for_this_parent_certified':per_parent,
                     'selected_transition_and_janossy_arcs':per_arc})
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_ALL_ARC_AND_CONTINUUM_ERROR_UNCERTIFIED',
       'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
       'observations_sha256':digest([e.to_dict() for e in epochs]),
       'quadrature_order':2,'physical_epochs':2,
       'first_epoch_grid_states':len(first),'representative_parent_strata':len(rows),
       'representative_parent_selection':rows,
       'nonempty_parent_worlds':survivor_parents,
       'all_conditional_spatial_rows_for_these_parents':spatial_rows,
       'two_live_entity_second_spatial_rows':two_entity_rows,
       'second_spatial_probability_entries':spatial_outputs,
       'max_second_spatial_single_probability_abs_error_upper_exact':str(max_sp_scalar),
       'max_second_spatial_row_L1_upper_exact':str(max_sp_l1),
       'max_second_spatial_row_mass_discrepancy_exact':str(max_sp_mass),
       'max_field_row_mass_deviation_of_literal_binary_coefficients_exact':str(field_exact_input_row_deviation),
       'max_extent_row_mass_deviation_of_literal_binary_coefficients_exact':str(extent_exact_input_row_deviation),
       'selected_q2_T2_transition_weights_certified':arcs,
       'max_selected_transition_abs_error_at_emitted_W_exact':str(max_arc),
       'selected_q2_T2_source_janossy_values_certified':mark_checks,
       'max_selected_second_epoch_janossy_abs_error_exact':str(max_mark),
       'witnesses':witness_records,
       'exact_real_kernels_treat_source_W_as_binary_rational':True,
       'q2_Gauss_weights_ideal_exact_for_emitted_child_W':True,
       'source_input_numerical_exp_log_gaussian_errors_a_posteriori_bounded':True,
       'source_survivor_quantile_error_propagated_through_all_selected_arcs':False,
       'all_first_epoch_parents_covered':False,
       'all_T2_1153156_source_transition_arcs_audited':False,
       'all_second_epoch_source_janossy_arcs_audited':False,
       'Gaussian_mark_profile_physically_calibrated':False,
       'complete_q2_T2_evidence_or_posterior_error_bound':False,
       'continuous_W_integration_bias_certified':False}
