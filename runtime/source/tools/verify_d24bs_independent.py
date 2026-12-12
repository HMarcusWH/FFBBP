"""D24BS independent finite hybrid transport reviewer.

Recomputes D24BR source finite subset error with its independent 192-bit
implementation; independently constructs source prior-row and k2 probability
bounds, and checks the original whole-domain bound by exact Fraction algebra.
Does not import D24BS producer.  Reuses inherited D24AR global sensor
likelihood envelopes as explicit scientific premises, not a new source proof.
"""
from __future__ import annotations
from fractions import Fraction as R
from decimal import Decimal, localcontext
from itertools import product
from pathlib import Path
from hashlib import sha256
import json, math
from ffbbp.d24bj_survivor_origin_audit import source_inputs
from ffbbp.d24bh_zero_birth_factor_audit import exp_positive
from tools.verify_d24br_finite_gate import check as independent_finite_check

CASE_NAMES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
SCHEMA='FFBBP_D24BS_INDEPENDENT_FINITE_GLOBAL_TV_TRANSPORT_V1'
# The independent checker has its own frozen identity allowlist; it does not
# accept a self-consistent rewrite of both source evidence and certificate.
EXPECTED_SOURCE_DIGESTS={
'C06_B1_unavailable_unscheduled':{
 'AR':'b3aec42fe64ac38148d100fb1ea71323372e4d01086c4477c26ea7ada1ff5231',
 'BR':'e3afdc9ee6c2f0aa1d54631fafd66f863dc7cc52b41135e03ffebd75c247f6ae',
 'BQ':'117e3b616eb78630d151dfc6ccd2114a1ed2e8519960fac634dc60806dc74175'},
'C08_B1_shift_minus025':{
 'AR':'6ccef8d6f6fc48661d926e44b0061ae1ff0c20a57d565188a466fe32866ef75c',
 'BR':'737fdf550aeaf6d8c92025767a17c6f61e9dd2a8b1989398ea3824864ed54b3f',
 'BQ':'d5bd800d262ae39a806a4769d15a73ed03cac6c0dc8bd7ca35cfd1c61247bda0'},
}

class Refused(ValueError):pass

def f(x):
    if type(x) is float and math.isfinite(x):return R.from_float(x)
    if type(x) is int:return R(x)
    raise Refused('invalid source numeric input')

def exact_str(x):
    return str(R(x))

def independent(root:Path,case:str,cert_path:Path):
    root=Path(root);cert_path=Path(cert_path)
    if case not in CASE_NAMES:raise Refused('unfrozen case')
    doc=json.loads(cert_path.read_bytes())
    if doc.get('schema')!='FFBBP_D24BS_HYBRID_FINITE_K2_GLOBAL_SOURCE_TRANSPORT_V1' or doc.get('case')!=case:
        raise Refused('wrong scientific object')
    if (doc.get('claim'),doc.get('classification'))!=('SOFT_ONLY','PRIVATE'):
        raise Refused('private scoped status corrupted')
    flags={'complete_original_continuous_weight_support_covered_for_this_finite_factor':True,
       'unchanged_other_factors_must_be_mathematically_exact_in_hybrid':True,
       'original_C06_C08_conditional_count_TV_ceilings_NOT_changed':True,
       'full_two_survivor_original_physical_history_integrated_and_reproved':False,
       'source_global_epoch_envelope_primitives_reproved_instructionwise':False,
       'full_source_native_IEEElibm_SciPy_weight_factor_rounding_proved':False,
       'full_continuous_to_atomic_W_TV_small_proved':False,
       'one_percent_accuracy_proved':False,
       'no_real_source_rights_actor_identification_causality_or_operational_authority':True,
       'github_or_lean_used':False}
    if any(doc.get(k) is not v for k,v in flags.items()) or doc.get('original_B001_B068_new_full_acceptances')!=0 or doc.get('original_native_history_numeric_gate')!='NUMERIC_INCONCLUSIVE':
        raise Refused('forged stronger native/scientific claim')
    pins=doc.get('frozen_source_certificate_SHA256')
    rel={'AR':f'evidence/d24ar_global_envelope/{case}.D24AR_GLOBAL.json',
         'BR':f'evidence/d24br_finite_gate/{case}.D24BR_CERT.json',
         'BQ':f'evidence/d24bq_sixteenth_history/{case}.D24BQ_CERT.json'}
    source={}
    for stage,name in rel.items():
        p=root/name
        if (p.is_symlink() or not p.is_file() or
            pins.get(stage)!=sha256(p.read_bytes()).hexdigest() or
            pins.get(stage)!=EXPECTED_SOURCE_DIGESTS[case][stage]):
            raise Refused('inherited source evidence changed: '+stage)
        source[stage]=json.loads(p.read_bytes())
    actual_independent=independent_finite_check(root,case,root/rel['BR'])
    eps_ind=R(actual_independent['max_independent_native_joint_subset_discrepancy_upper_exact'])
    eps_prod=R(doc['native_finite_mask_group_sup_subset_error_upper_exact'])
    if not 0<eps_ind<=eps_prod:raise Refused('finite 5-outcome epsilon not certified')
    model,prof,epochs=source_inputs(root,case)
    b=model.group.base
    if (b.max_live,b.max_ever_born,b.max_births_per_epoch)!=(2,2,2):raise Refused('birth cap changed')
    priors=list(map(f,b.field_initial))
    field_rows=[[f(x) for x in row] for row in b.field_transition]
    a,b_group,c=list(map(f,b.group_event_weights))
    raw_group=a+b_group+c
    if raw_group!=R(doc['source_first_group_raw_row_mass_exact']) or raw_group!=R(18014398509481985,18014398509481984):
        raise Refused('source group row incorrectly normalized')
    extrows=[sum((f(x) for x in row),R(0)) for row in model.extent_initial_by_site]
    extrows.extend(sum((f(x) for x in row),R(0)) for state in model.extent_transition_by_site for row in state)
    Emax=max(R(1),*extrows)
    # Independent source prior mass upper excluding second finite mask+group:
    pre=sum(priors,R(0))*max(map(sum,field_rows))*raw_group*Emax**4
    # Monotone k=2 original capped Gibbs birth mass, with independent 192-bit exp enclosure.
    rate=f(b.birth_rate);gamma=f(b.population_coupling)
    el,eh=exp_positive(gamma,192).rational()
    term=rate**2/R(2)
    k2upper=term*eh/(1+rate+term*eh)
    if k2upper>R(doc['source_first_birth_k2_probability_upper_exact']):raise Refused('source initial k2 upper excludes independent bound')
    expected_pre=pre*R(doc['source_first_birth_k2_probability_upper_exact'])
    if expected_pre!=R(doc['source_all_raw_finite_prior_before_second_group_upper_exact']):
        raise Refused('source finite-row cap transport miscomputed')
    gg=source['AR']
    # Shared inherited analytic global observer envelope: pinned, not re-proved here.
    e=[R(row['bounds'][1]) for row in gg['epoch_observation_envelopes']]
    if len(e)!=2 or not 0<e[0]*e[1]:raise Refused('unqualified source emission cap')
    if list(map(str,e))!=doc['original_shared_nuisance_two_epoch_emission_upper_exact'] or R(doc['uniform_nonnegative_response_cap_exact'])!=e[0]*e[1]:
        raise Refused('source observation envelope no longer pinned')
    Z=R(source['BQ']['common_evidence_floor_exact'])
    if Z!=R(doc['original_source_conditional_positive_evidence_floor_exact']) or Z<=0:
        raise Refused('no matching positive source evidence denominator')
    delta_ind=pre*k2upper*e[0]*e[1]*eps_ind
    delta_pub=R(doc['absolute_unnormalized_two_epoch_k2_finite_only_hybrid_error_upper_exact'])
    if delta_pub != R(doc['source_all_raw_finite_prior_before_second_group_upper_exact'])*e[0]*e[1]*eps_prod:
        raise Refused('producer input error transport formula falsified')
    if not 0<delta_ind<=delta_pub<Z:raise Refused('uncertified global hybrid error')
    p_tv=R(doc['hybrid_count_posterior_TV_from_math_upper_exact'])
    if p_tv!=2*delta_pub/Z:raise Refused('posterior error quotient forged')
    orig=R(source['BQ']['new_count_TV_upper_exact'])
    if R(doc['previous_original_exactreal_source_conditional_Wfree_count_TV_upper_exact'])!=orig:
        raise Refused('parent count-TV certificate rewritten')
    if R(doc['conditional_hybrid_only_count_TV_vs_finite_q2_upper_exact'])!=orig+p_tv:
        raise Refused('hybrid triangle quotient incorrect')
    if not 0<p_tv<R(1,1000):raise Refused('source bound not discriminating')
    return {'schema':SCHEMA,'case':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
       'independent_full_original_two_target_finite_subsets_checked':True,
       'original_source_frozen_continuous_weight_domain':True,
       'independent_k2_initial_population_bound_192bit':str(k2upper),
       'independent_finite_mask_group_sup_subset_error_exact':str(eps_ind),
       'independent_prior_raw_envelope_pre_second_finite_event':str(pre),
       'independent_absolute_global_hybrid_error_exact':str(delta_ind),
       'producer_absolute_hybrid_error_upper_exact':str(delta_pub),
       'independent_bound_within_producer':delta_ind<=delta_pub,
       'verified_normalized_upper_exact':str(p_tv),
       'frozen_exactreal_Wfree_count_TV_upper_unchanged':str(orig),
       'original_native_runtime_history_rounding_proved':False,
       'all_original_source_global_epoch_interval_primitives_independently_reproved':False,
       'other_source_factors_must_be_exact_in_hybrid':True,
       'original_B001_B068_full_task_acceptances':0,
       'real_source_or_operational_authority':False,
       'source_finite_outcome_support':5,
       'proof':'Exact finite signed-set bound yields nonnegative response perturbation <=eps*M via level sets; upstream original source prior cap includes every W after normalized Beta kernels, and two-epoch original Janossy global bound is source-pinned; for positive evidence Z, normalized count TV<=2 delta/Z.'}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--cert-dir',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    for case in CASE_NAMES:
        x=independent(Path(a.source),case,Path(a.cert_dir)/f'{case}.D24BS_CERT.json')
        (out/f'{case}.D24BS_INDEPENDENT_REVIEW.json').write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
        print('INDEPENDENT_PASS',case,flush=True)
