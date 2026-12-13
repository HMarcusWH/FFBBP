"""D11: four scoped categorical source posterior coordinates at fixed emitted W.

Composes D9/D10/D11 mathematical fixed-W error with a source-versus-exact
integer dyadic audit of the real D4 nested math.fsum computation. Requires
independent pristine D4 calculation to match the cached audit byte-exactly.
No posterior guarantee for unreported events, W means, continuum W integration,
physical observations, general tracking, or real group/actor identification.
"""
from fractions import Fraction as F
from .common import Refusal
from .e7_e3g_d11_mark_posterior_composition import SCHEMA as MARKED_SCHEMA
from .e7_e3g_d11_actual_accumulation import SCHEMA as ACTUAL_SCHEMA

SCHEMA='FFBBP_D11_FOUR_REPORTED_SOURCE_CATEGORICAL_POSTERIOR_FIXED_W_SCOPE_V1'


def certify_reported_coordinates(marked,actual,source_d4):
    if not all(isinstance(x,dict) for x in (marked,actual,source_d4)):
        raise Refusal('D11 three evidence objects required')
    if marked.get('schema')!=MARKED_SCHEMA or actual.get('schema')!=ACTUAL_SCHEMA or source_d4.get('schema')!='FFBBP_E7_E3G_D4_TWO_EPOCH_STREAMED_Q1_Q2_RESEARCH_V1':
        raise Refusal('D11 only frozen named mathematical/source implementations allowed')
    if any(x.get('model_sha256')!=marked.get('model_sha256') or x.get('profile_sha256')!=marked.get('profile_sha256') or x.get('observations_sha256')!=marked.get('observations_sha256') for x in (actual,source_d4)):
        raise Refusal('D11 mixed frozen sources')
    if source_d4.get('full_transition_arcs')!=1153156 or source_d4.get('first_world_count')!=1058 or actual.get('second_epoch_arcs')!=1153156:
        raise Refusal('D11 no complete frozen source T2 computation')
    if source_d4.get('decision')!='ABSTAIN_NUMERIC_ONLY_NOT_CERTIFIED' or source_d4.get('claim')!='SOFT_ONLY' or marked.get('full_source_numeric_posterior_certified') is not False:
        raise Refusal('D11 cannot change source claim')
    if source_d4.get('joint_T2_event_density_binary64')!=actual.get('source_numeric_evidence'):
        raise Refusal('D11 exact source output has not matched cached reference')
    nom={'alive':'posterior_live_binary64','two':'posterior_two_binary64',
         'grouped':'posterior_grouped_binary64','field1':'posterior_field1_binary64'}
    main_error=F(marked['combined_terminal_event_posterior_difference_upper_exact'])
    if not 0<main_error<F(1,10**7):raise Refusal('D11 invalid nontrivial mathematical error')
    bounds={};greatest=F(0)
    for name,key in nom.items():
        a=actual['source_posterior_coordinate_errors'][name]
        if source_d4.get(key)!=a['source_binary64_posterior']:
            raise Refusal('D11 source nested accumulation not byte-equal')
        err=F(a['source_binary64_exact_dyadic_factor_posterior_error_upper_exact'])
        if err<0 or err>F(1,10**10):raise Refusal('D11 excessive source fsum result error')
        bound=main_error+err
        greatest=max(greatest,bound)
        bounds[name]={'source_D4_posterior':source_d4[key],
            'posterior_source_rounding_abs_error_upper_exact':str(err),
            'source_to_ideal_fixed_W_posterior_abs_error_upper_exact':str(bound),
            'source_to_ideal_fixed_W_posterior_abs_error_upper_display':float(bound)}
    evidence_err=(F(marked['combined_unrounded_exact_sum_evidence_difference_upper_exact'])+
                  F(actual['source_binary64_nested_fsum_evidence_absolute_error_upper_exact']))
    return {'schema':SCHEMA,'claim':'SOFT_ONLY',
        'decision':'ABSTAIN_FINITE_W_QUADRATURE_BIAS_AND_PHYSICAL_SOURCES_NOT_CERTIFIED',
        'model_sha256':marked['model_sha256'],'profile_sha256':marked['profile_sha256'],
        'observations_sha256':marked['observations_sha256'],
        'original_pristine_D4_reported_outputs_verified_equal':True,
        'total_T2_q2_arcs':1153156,'source_first_states':1058,
        'categorical_posterior_coordinates_verified':bounds,
        'maximum_certified_source_to_ideal_fixed_W_categorical_posterior_abs_error_upper_exact':str(greatest),
        'maximum_certified_source_to_ideal_fixed_W_categorical_posterior_abs_error_upper_display':float(greatest),
        'source_actual_binary64_evidence_vs_ideal_fixed_W_absolute_error_upper_exact':str(evidence_err),
        'source_actual_binary64_evidence_vs_ideal_fixed_W_absolute_error_upper_display':float(evidence_err),
        'certificate_is_over_entire_terminal_event_posterior':False,
        'source_actual_math_fsum_error_for_four_coordinates_included':True,
        'emitted_binary_rational_W_nodes_fixed':True,
        'survivor_quantile_ideal_node_perturbation_included':False,
        'finite_quadrature_vs_continuous_W_bias_included':False,
        'source_W_conditional_means_certified':False,
        'empirical_source_calibration_or_named_actor_detection':False,
        'production_or_privacy_security_authorization':False}
