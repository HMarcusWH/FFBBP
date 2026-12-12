"""D24BS private exact-rational finite-kernel perturbation transport.

This is NOT a bound on the complete original native executable.  It bounds
only the difference from substituting its finite two-old-entity mask+group
outputs into an otherwise EXACT source-law two-epoch inference model.
All continuous W integration is handled by a uniform original-source global
likelihood envelope and normalized birth/conditional Beta source kernels.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
from hashlib import sha256
import json
from decimal import Decimal,localcontext
from ffbbp.d24bj_survivor_origin_audit import source_inputs, CASES, Refusal
from ffbbp.d24ar_global_envelope import row_defect_enclosure, _source_pop_first_bounds, f

SCHEMA='FFBBP_D24BS_HYBRID_FINITE_K2_GLOBAL_SOURCE_TRANSPORT_V1'
FROZEN={
'C06_B1_unavailable_unscheduled':{
 'AR':'b3aec42fe64ac38148d100fb1ea71323372e4d01086c4477c26ea7ada1ff5231',
 'BR':'e3afdc9ee6c2f0aa1d54631fafd66f863dc7cc52b41135e03ffebd75c247f6ae',
 'BQ':'117e3b616eb78630d151dfc6ccd2114a1ed2e8519960fac634dc60806dc74175'},
'C08_B1_shift_minus025':{
 'AR':'6ccef8d6f6fc48661d926e44b0061ae1ff0c20a57d565188a466fe32866ef75c',
 'BR':'737fdf550aeaf6d8c92025767a17c6f61e9dd2a8b1989398ea3824864ed54b3f',
 'BQ':'d5bd800d262ae39a806a4769d15a73ed03cac6c0dc8bd7ca35cfd1c61247bda0'},
}
TV={'C06_B1_unavailable_unscheduled':'0.14050131440316804',
    'C08_B1_shift_minus025':'0.2997277341396577'}

def frac(x):
    if type(x) is str or type(x) is int:return Q(x)
    if isinstance(x,Q):return x
    raise Refusal('only canonical rational inputs admitted')

def decimal(q):
    q=Q(q)
    with localcontext() as ctx:
        ctx.prec=48
        return str(Decimal(q.numerator)/Decimal(q.denominator))

def pinned(root,case):
    root=Path(root)
    if case not in CASES or case not in FROZEN:raise Refusal('frozen source case mismatch')
    paths={'AR':root/'evidence/d24ar_global_envelope'/f'{case}.D24AR_GLOBAL.json',
           'BR':root/'evidence/d24br_finite_gate'/f'{case}.D24BR_CERT.json',
           'BQ':root/'evidence/d24bq_sixteenth_history'/f'{case}.D24BQ_CERT.json'}
    out={}
    for key,path in paths.items():
        if not path.is_file() or path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=FROZEN[case][key]:
            raise Refusal('frozen source evidence bytes changed: '+key)
        out[key]=json.loads(path.read_bytes())
    if out['AR'].get('case_id')!=case or out['BR'].get('case')!=case or out['BQ'].get('case')!=case:
        raise Refusal('mixed source case IDs')
    if out['BR'].get('complete_site_pair_group_field_contexts')!=16 or len(out['BR'].get('rows',[]))!=16:
        raise Refusal('finite source contexts not exhaustive')
    if out['AR'].get('source_meaning')!='UNNORMALIZED_EXACT_DYADIC_FACTOR_LAW_GLOBAL_CONDITIONAL_MEASURE':
        raise Refusal('original source law tag absent')
    if out['BQ'].get('numerical_native_observed_history_gate')!='NUMERIC_INCONCLUSIVE':
        raise Refusal('original native numerical no-go removed')
    if out['BQ'].get('original_B001_B068_new_full_acceptances')!=0:
        raise Refusal('original task accepted without proof')
    return out

def certify(root,case):
    root=Path(root);par=pinned(root,case)
    model,profile,epochs=source_inputs(root,case)
    base=model.group.base
    if (base.max_ever_born,base.max_live,base.max_births_per_epoch,base.site_count)!=(2,2,2,2):
        raise Refusal('unsupported source cap')
    group_raw=sum((f(x) for x in base.group_event_weights),Q(0))
    if group_raw!=Q(18014398509481985,18014398509481984):raise Refusal('source raw group row sum not preserved')
    lowraw,upraw,defects=row_defect_enclosure(model)
    prior_record=par['AR']['unrounded_raw_prior_mass_enclosure']
    if frac(prior_record['upper_raw_total_mass'])!=upraw or frac(prior_record['lower_raw_total_mass'])!=lowraw:
        raise Refusal('source pre-population total raw envelope mismatch')
    birth2_hi=_source_pop_first_bounds(base)[2][1]
    if not 0<birth2_hi<1:raise Refusal('capped newborn probability not positive')
    upper_epochs=[frac(row['bounds'][1]) for row in par['AR']['epoch_observation_envelopes']]
    if len(upper_epochs)!=2 or not all(z>0 for z in upper_epochs):
        raise Refusal('source original epoch likelihood uniform bound invalid')
    epsilon=frac(par['BR']['max_native_joint_finite_subset_deviation_upper_exact'])
    if not 0<epsilon<Q(1,10**12):raise Refusal('finite subset discrepancy source bound missing')
    if not all(row['native_mask_group_sup_subset_error_upper_exact'] is not None and
               frac(row['native_mask_group_sup_subset_error_upper_exact'])<=epsilon
               for row in par['BR']['rows']):raise Refusal('source row bound not exhaustive')
    # At epoch0 original birth2 transition, normalized spatial & Beta kernels,
    # first group raw weight, and finite extent rows are bounded by
    # raw_total_mass_up / second_group_raw_sum. The second mask+group
    # factor is *excluded* before applying epsilon, to avoid double count.
    source_preceding_mass_upper=upraw/group_raw*birth2_hi
    original_emission_upper=upper_epochs[0]*upper_epochs[1]
    delta=epsilon*source_preceding_mass_upper*original_emission_upper
    evidence_floor=frac(par['BQ']['common_evidence_floor_exact'])
    if not 0<delta<evidence_floor:raise Refusal('cannot normalize finite-only hybrid perturbation')
    # Layer-cake: sup_{subsets} |sum (native-exact) |<=epsilon implies
    # absolute error <= epsilon*max(response) for ANY nonnegative bounded
    # continuous-state response. If exact evidence Z>=evidence_floor,
    # normalized TV <= 2 delta/Z, provided hybrid weights remain positive.
    tv_budget=2*delta/evidence_floor
    if not 0<tv_budget<Q(1,1000):raise Refusal('non-informative finite-only error budget')
    current=frac(par['BQ']['new_count_TV_upper_exact'])
    # Supplementary HYBRID comparison (NOT an original native guarantee).
    hybrid_upper=current+tv_budget
    if not all(z['terminal_count'] in (0,1,2) for z in par['BQ']['ten_history_intervals']):
        raise Refusal('count projection altered')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','case':case,
      'frozen_source_certificate_SHA256':FROZEN[case],
      'finite_contexts_per_case':16,'survival_masks_per_context':4,'mask_group_outcomes_per_context':5,
      'original_2_birth_cap_exhausted_at_second_epoch':True,
      'source_first_birth_k2_probability_upper_exact':str(birth2_hi),
      'source_first_group_raw_row_mass_exact':str(group_raw),
      'source_all_raw_finite_prior_before_second_group_upper_exact':str(source_preceding_mass_upper),
      'original_shared_nuisance_two_epoch_emission_upper_exact':[str(z) for z in upper_epochs],
      'uniform_nonnegative_response_cap_exact':str(original_emission_upper),
      'native_finite_mask_group_sup_subset_error_upper_exact':str(epsilon),
      'complete_original_continuous_weight_support_covered_for_this_finite_factor':True,
      'unchanged_other_factors_must_be_mathematically_exact_in_hybrid':True,
      'absolute_unnormalized_two_epoch_k2_finite_only_hybrid_error_upper_exact':str(delta),
      'original_source_conditional_positive_evidence_floor_exact':str(evidence_floor),
      'hybrid_count_posterior_TV_from_math_upper_exact':str(tv_budget),
      'hybrid_count_posterior_TV_from_math_upper_decimal':decimal(tv_budget),
      'previous_original_exactreal_source_conditional_Wfree_count_TV_upper_exact':str(current),
      'conditional_hybrid_only_count_TV_vs_finite_q2_upper_exact':str(hybrid_upper),
      'conditional_hybrid_only_count_TV_vs_finite_q2_upper_decimal':decimal(hybrid_upper),
      'original_C06_C08_conditional_count_TV_ceilings_NOT_changed':True,
      'full_two_survivor_original_physical_history_integrated_and_reproved':False,
      'source_global_epoch_envelope_primitives_reproved_instructionwise':False,
      'full_source_native_IEEElibm_SciPy_weight_factor_rounding_proved':False,
      'original_native_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
      'full_continuous_to_atomic_W_TV_small_proved':False,
      'one_percent_accuracy_proved':False,'original_B001_B068_new_full_acceptances':0,
      'no_real_source_rights_actor_identification_causality_or_operational_authority':True,
      'github_or_lean_used':False,
      'mathematical_proof_note':'Finite 5-outcome signed measure discrepancy controls all bounded nonnegative responses by exact layer-cake; normalized TV <=2delta/Zmath, only for hybrid replacement of finite factor with all other source factors exact.'}
