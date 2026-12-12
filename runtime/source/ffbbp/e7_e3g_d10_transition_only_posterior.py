"""D10: exact-rational evidence / posterior sensitivity to TRANSITION arithmetic.

We compare two purely mathematical finite-grid distributions with the SAME
source-emitted W nodes and EXACT-REAL selected Gaussian/Poisson likelihoods:
  (1) source-emitted binary64 prior/transition probabilities read as rationals;
  (2) exact-real B017 birth/population/group/Gibbs formulas with source float
      field/extent coefficients interpreted as rationals.
D10 does not bound source floating Gaussian likelihoods, source fsum posterior
accumulation, inverse-Beta errors, or continuous-W quadrature bias.
"""
from __future__ import annotations
from fractions import Fraction as F
from .common import Refusal, digest
from .e7_e3g_d4_two_epoch_reference import _admit,empty_population_path_evidence_floor
from .e7_e3g_d5_envelopes import exact_source_observation_upper
from .e7_e3g_d9_product_ledger import TOTAL_SECOND_ARCS,WORLD_COUNT

SCHEMA='FFBBP_E7_E3G_D10_TWO_EPOCH_TRANSITION_ONLY_EVIDENCE_SENSITIVITY_V1'


def combine_transition_only(model,profile,epochs,first,d8,d9_fixed):
    _admit(model,profile,epochs,2)
    if (first.get('schema')!='FFBBP_E7_E3G_D10_COMPLETE_FIRST_EPOCH_SOURCE_ARITHMETIC_V1' or
        d8.get('schema')!='FFBBP_E7_E3G_D8_FULL_FIRST_PARENT_SPATIAL_COVERAGE_V1' or
        d9_fixed.get('schema')!='FFBBP_E7_E3G_D9_COMPLETE_T2_FIXED_EMITTED_W_SOURCE_TRANSITION_SUBCERTIFICATE_V1'):
        raise Refusal('D10 refuses foreign first or second epoch certificate')
    m=model.model_digest;p=digest(profile.to_dict())
    if any(r.get('model_sha256')!=m or r.get('profile_sha256')!=p for r in (first,d8,d9_fixed)):
        raise Refusal('D10 mixed model/profile identities')
    if (first.get('source_first_epoch_states')!=WORLD_COUNT or
        d9_fixed.get('first_parent_count')!=WORLD_COUNT or
        d9_fixed.get('transition_arc_count')!=TOTAL_SECOND_ARCS or
        d8.get('all_reachable_first_parents_spatial_conditionals_enclosed_at_emitted_W') is not True):
        raise Refusal('D10 incomplete model transition coverage')
    if not first.get('source_support_complete_for_q2'):
        raise Refusal('D10 incomplete initial grid')
    forbidden=('beta_quantile_rounding_or_continuous_W_bias_bounded',
               'marked_likelihood_rounding_bounded','posterior_source_accumulation_rounding_bounded')
    if any(first.get(k) is not False for k in forbidden):
        raise Refusal('D10 source first certificate illegitimately promotes missing parts')
    if d9_fixed.get('inverse_beta_ideal_W_node_perturbation_included') is not False or d9_fixed.get('source_gaussian_mark_likelihood_and_evidence_summation_included') is not False:
        raise Refusal('D10 D9 certificate violates expected scope')
    e0=F(first['first_epoch_initial_probability_L1_error_upper_exact'])
    e1=F(d9_fixed['total_T2_row_L1_at_emitted_W_upper_exact'])
    uppermass=F(first['ideal_first_epoch_total_mass_upper_exact'])
    if not 0<=e0<F(1,10**10) or not 0<=e1<F(1,10**10) or not 0<uppermass<2:
        raise Refusal('D10 invalid numeric-transition error cap')
    caps=d8['source_binary_rational_nonspatial_mass_caps']
    c=F(caps['field_mass_upper_exact'])*F(caps['population_mass_upper_exact'])*F(caps['group_event_mass_upper_exact'])*F(caps['conditional_extent_mass_upper_exact'])**2
    c*=1+F(d8['max_spatial_row_mass_deviation_exact'])
    c+=F(d9_fixed['source_binary64_rounding_vs_exact_emitted_factor_row_L1_upper_exact'])
    if not 1<=c<2:raise Refusal('D10 second-source row mass cap failed')
    upper=exact_source_observation_upper(model,epochs,profile)
    sensor_factors=upper['source_factors']
    if len(sensor_factors)!=4:raise Refusal('D10 expects exactly two sensors/epoch')
    L0=L1=F(1)
    for f in sensor_factors:
        k=int(f['epoch']);r=F(f['upper_exact'])
        if r<=0:raise Refusal('D10 nonpositive full-world observation upper')
        if k==0:L0*=r
        elif k==1:L1*=r
        else:raise Refusal('D10 unexpected sensor epoch')
    if L0*L1!=F(upper['joint_evidence_density_upper_exact']):
        raise Refusal('D10 sensor envelope factorization discrepancy')
    delta=L0*L1*(e0*c+uppermass*e1)
    floor=F(empty_population_path_evidence_floor(model,epochs,profile)['joint_evidence_density_lower_exact'])
    if not 0<delta<floor:
        raise Refusal('D10 no positive denominator after transition perturbation')
    # For every bounded terminal-event indicator, same unnormalized measure
    # error <= delta, and |Z1-Z2|<=delta. Bayes ratio <=2delta/(floor-delta).
    P=min(F(1),2*delta/(floor-delta))
    return {'schema':SCHEMA,'claim':'SOFT_ONLY',
       'decision':'ABSTAIN_ACTUAL_FLOAT_MARKS_W_AND_CONTINUOUS_BIAS_UNCERTIFIED',
       'model_sha256':m,'profile_sha256':p,
       'observations_sha256':digest([e.to_dict() for e in epochs]),
       'first_epoch_L1_error_exact':str(e0),
       'second_epoch_uniform_row_L1_error_exact':str(e1),
       'first_source_to_ideal_mass_upper_exact':str(uppermass),
       'source_second_epoch_row_mass_upper_exact':str(c),
       'first_exact_real_likelihood_maximum_exact':str(L0),
       'second_exact_real_likelihood_maximum_exact':str(L1),
       'joint_two_epoch_unnormalized_evidence_error_upper_exact':str(delta),
       'joint_two_epoch_unnormalized_evidence_error_upper_display':float(delta),
       'ideal_zero_birth_evidence_denominator_lower_exact':str(floor),
       'minimum_transition_only_source_measure_evidence_exact':str(floor-delta),
       'terminal_event_posterior_transition_only_error_upper_exact':str(P),
       'terminal_event_posterior_transition_only_error_upper_display':float(P),
       'exact_ratio_lemma':'2delta/(ideal_evidence_floor-delta)',
       'shared_exact_real_selected_Gaussian_Poisson_likelihood_assumed':True,
       'source_emitted_binary_rational_W_nodes_fixed_exactly':True,
       'source_emitted_binary64_probabilities_compared_as_exact_rationals':True,
       'source_actual_float_Janossy_error_included':False,
       'source_actual_float_evidence_fsum_error_included':False,
       'inverse_Beta_node_perturbations_included':False,
       'finite_quadrature_vs_continuous_W_bias_included':False,
       'real_sensor_calibration_or_named_actor_identification':False,
       'full_source_numeric_posterior_certified':False}
