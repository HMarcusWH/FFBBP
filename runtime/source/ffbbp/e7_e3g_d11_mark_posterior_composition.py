"""D11: exact-rational composition of marked-likelihood arithmetic perturbation.

SOURCE model and emitted W fixed. Complete per-world source-emitted Janossy
floats are treated as *exact binary rationals* in hypothetical exact sums.
D9/D10 conditional transition-rational errors and D11 conditional likelihood
rounding errors then bound all terminal-event posterior ratios. The actual
math.fsum source posterior, W inverse-Beta error and continuum bias remain OUT.
"""
from fractions import Fraction as F
from .common import Refusal
from .e7_e3g_d11_mark_catalog import SCHEMA_MERGED, PINNED_MODEL_SHA256, PINNED_PROFILE_SHA256, PINNED_OBSERVATIONS_SHA256, PARENT_STATES,ARCS
from .e7_e3g_d10_transition_only_posterior import SCHEMA as D10_SCHEMA

SCHEMA='FFBBP_D11_COMPLETE_MARK_ARITHMETIC_T2_Q2_MATHEMATICAL_POSTERIOR_SUBCERTIFICATE_V1'


def compose(mark,first,d10):
    if not isinstance(mark,dict) or mark.get('schema')!=SCHEMA_MERGED or mark.get('claim')!='SOFT_ONLY' or mark.get('decision')!='ABSTAIN' or mark.get('all_source_emission_signatures_covered') is not True:
        raise Refusal('D11 complete mark coverage required')
    if mark.get('canonical_count_per_epoch')!=[306,6642] or mark.get('binary64_order_signature_count_per_epoch')!=[546,10914] or mark.get('parents')!=PARENT_STATES or mark.get('arcs')!=ARCS:
        raise Refusal('D11 marks incomplete, input profile changed, or source-order variants lost')
    if not isinstance(first,dict) or first.get('schema')!='FFBBP_E7_E3G_D10_COMPLETE_FIRST_EPOCH_SOURCE_ARITHMETIC_V1' or not isinstance(d10,dict) or d10.get('schema')!=D10_SCHEMA:
        raise Refusal('D11 correct inherited D10 evidence required')
    for x in (mark,first,d10):
        if x.get('model_sha256')!=PINNED_MODEL_SHA256 or x.get('profile_sha256')!=PINNED_PROFILE_SHA256:
            raise Refusal('D11 mixed model/profile')
    if mark.get('observations_sha256')!=PINNED_OBSERVATIONS_SHA256 or d10.get('observations_sha256')!=PINNED_OBSERVATIONS_SHA256:
        raise Refusal('D11 mismatched observation experiment')
    if any(mark.get(k) is not False for k in ('actual_binary64_evidence_fsum_rounding_included','inverse_beta_node_perturbation_included','continuous_W_integration_bias_included','full_source_posterior_certified')):
        raise Refusal('D11 cannot promote unproved numeric/physical claims')
    if any(d10.get(k) is not False for k in ('source_actual_float_Janossy_error_included','source_actual_float_evidence_fsum_error_included','inverse_Beta_node_perturbations_included','finite_quadrature_vs_continuous_W_bias_included','full_source_numeric_posterior_certified')):
        raise Refusal('D11 D10 may not have overwritten its historical claim boundary')
    eps0,eps1=map(F,mark['maximum_source_likelihood_absolute_error_exact_per_epoch'])
    U0=F(d10['first_exact_real_likelihood_maximum_exact'])
    U1=F(d10['second_exact_real_likelihood_maximum_exact'])
    m0=F(first['source_first_epoch_binary_rational_mass_exact'])
    mk=F(d10['source_second_epoch_row_mass_upper_exact'])
    trans=F(d10['joint_two_epoch_unnormalized_evidence_error_upper_exact'])
    floor=F(d10['ideal_zero_birth_evidence_denominator_lower_exact'])
    if not all((F(0)<=x<F(1,10**9) for x in (eps0,eps1))) or not (F(0)<m0<2 and 1<=mk<2 and 0<U0<10 and 0<U1<10 and 0<trans<floor):
        raise Refusal('D11 missing strict positive finite error/evidence budget')
    # For source emitted likelihood Lhat and source W-fixed exact-real L:
    # |Lhat0 Lhat1-L0L1| <= eps0 (U1+eps1) + U0 eps1.
    # Sum against source-positive prior and transitions with total mass <=m0 mk.
    marked=m0*mk*(eps0*(U1+eps1)+U0*eps1)
    total=trans+marked
    if not 0<total<floor:raise Refusal('D11 no posterior denominator certification')
    ratio=min(F(1),2*total/(floor-total))
    return {'schema':SCHEMA,'claim':'SOFT_ONLY',
        'decision':'ABSTAIN_ACTUAL_FSUM_AND_INVERSE_BETA_AND_CONTINUOUS_BIAS_NOT_CERTIFIED',
        'model_sha256':PINNED_MODEL_SHA256,'profile_sha256':PINNED_PROFILE_SHA256,'observations_sha256':PINNED_OBSERVATIONS_SHA256,
        'complete_q2_T2_mark_signature_coverage':True,
        'first_and_second_epoch_mark_numeric_error_upper_exact':[str(eps0),str(eps1)],
        'ideal_exact_real_likelihood_envelopes':[str(U0),str(U1)],
        'source_emitted_prior_mass_exact':str(m0),'source_second_epoch_row_mass_upper_exact':str(mk),
        'inherited_transition_only_evidence_difference_upper_exact':str(trans),
        'additional_all_worlds_mark_likelihood_numeric_difference_upper_exact':str(marked),
        'additional_all_worlds_mark_likelihood_numeric_difference_upper_display':float(marked),
        'combined_unrounded_exact_sum_evidence_difference_upper_exact':str(total),
        'combined_unrounded_exact_sum_evidence_difference_upper_display':float(total),
        'positive_ideal_evidence_denominator_lower_exact':str(floor),
        'combined_terminal_event_posterior_difference_upper_exact':str(ratio),
        'combined_terminal_event_posterior_difference_upper_display':float(ratio),
        'theorem_scope':'source-emitted positive q2 weights+Janossy binary64 scalars treated exactly in unrounded sums vs ideal-real formulas at same W nodes',
        'actual_source_math_fsum_and_multiply_accumulation_certified':False,
        'survivor_inverse_beta_node_perturbation_included':False,
        'finite_quadrature_vs_continuous_W_error_included':False,
        'physically_calibrated_source_or_operational_authority':False,
        'full_source_numeric_posterior_certified':False}
