"""D9 add-only composition of D6 structural, D8 spatial, D9 arithmetic bounds.

Bound is row L1 of source *emitted q2 transition probabilities* versus an
exact-product, exact-real population/group/Gibbs-spatial formula AT THE SOURCE
EMITTED W. Field/extent scalar inputs stay exact binary rationals. It neither
bounds inverse-Beta node displacement nor any selected Gaussian Janossy term,
or any two-epoch posterior. No operator can promote to a physical claim.
"""
from __future__ import annotations
from fractions import Fraction as F
from .common import Refusal
from .e7_e3g_d9_product_ledger import TOTAL_SECOND_ARCS,WORLD_COUNT,GAMMA6

def combine(d6,d8,d9):
    if (d6.get('schema')!='FFBBP_E7_E3G_D6_DISCRETE_SOURCE_ARITHMETIC_AUDIT_V1' or
        d8.get('schema')!='FFBBP_E7_E3G_D8_FULL_FIRST_PARENT_SPATIAL_COVERAGE_V1' or
        d9.get('schema')!='FFBBP_E7_E3G_D9_COMPLETE_T2_EMITTED_FACTOR_PRODUCT_LEDGER_V1'):
        raise Refusal('D9 incorrect mathematical certificate input lineage')
    if not(d9.get('all_T2_source_arcs_verified')==TOTAL_SECOND_ARCS and
           d9.get('all_T2_first_parents')==WORLD_COUNT and
           d8.get('T2_transition_arcs_enumerated')==TOTAL_SECOND_ARCS and
           d8.get('all_reachable_first_parents_spatial_conditionals_enclosed_at_emitted_W') is True and
           d6.get('source_population_rows_certified',0)>=12 and
           d6.get('source_group_event_rows_certified',0)>=46):
        raise Refusal('D9 cannot compose insufficient coverage')
    m=d9.get('model_sha256');profile=d9.get('profile_sha256')
    if (m!=d8.get('model_sha256') or m!=d6.get('source_model_sha256') or
        profile!=d8.get('profile_sha256') or profile!=d6.get('profile_sha256') or
        d8.get('observations_sha256')!=d9.get('observations_sha256') or
        F(d9['max_relative_source_product_error'])>GAMMA6):
        raise Refusal('D9 cross-family model identity or floating bound mismatch')
    if any(d9.get(k) is not False for k in ('source_transcendental_error_included',
             'inverse_beta_quantile_error_included','all_gaussian_poisson_mark_likelihood_error_included',
             'two_epoch_posterior_accumulation_error_included')):
        raise Refusal('D9 cannot promote missing scientific certificate')
    caps=d8['source_binary_rational_nonspatial_mass_caps']
    f=F(caps['field_mass_upper_exact'])
    g=F(caps['group_event_mass_upper_exact'])
    ext=F(caps['conditional_extent_mass_upper_exact'])
    sp=1+F(d8['max_spatial_row_mass_deviation_exact'])
    pp_err=F(d6['max_population_row_L1_upper_exact'])
    gg_err=F(d6['max_group_row_L1_upper_exact'])
    sp_err=F(d8['max_spatial_row_L1_error_upper_exact'])
    prod_err=F(d9['max_row_L1_source_product_error'])
    if not all(0<x<2 for x in [f,g,ext,sp]):raise Refusal('D9 invalid positive component mass cap')
    if not all(0<=x<F(1,10**10) for x in [pp_err,gg_err,sp_err,prod_err]):
        raise Refusal('D9 component error outside declared narrow scope')
    # Triangle inequality, telescoping conditional substitutions. The source
    # field/extent rows are kept at their exact binary-rational coefficient
    # values; imperfect row normalization is controlled by their mass caps.
    pop_delta=pp_err*f*g*sp*ext**2
    group_delta=gg_err*f*sp*ext**2
    spatial_delta=sp_err*f*ext**2
    overall=prod_err+pop_delta+group_delta+spatial_delta
    if overall>=F(1,10**10):raise Refusal('D9 cannot claim a narrow fixed-W transition bound')
    return {'schema':'FFBBP_E7_E3G_D9_COMPLETE_T2_FIXED_EMITTED_W_SOURCE_TRANSITION_SUBCERTIFICATE_V1',
      'claim':'SOFT_ONLY','decision':'ABSTAIN_FULL_MARKED_POSTERIOR_NOT_CERTIFIED',
      'model_sha256':m,'profile_sha256':profile,'observations_sha256':d9['observations_sha256'],
      'first_parent_count':WORLD_COUNT,'transition_arc_count':TOTAL_SECOND_ARCS,
      'source_binary64_rounding_vs_exact_emitted_factor_row_L1_upper_exact':str(prod_err),
      'source_population_to_exact_real_row_component_upper_exact':str(pop_delta),
      'source_group_to_exact_real_row_component_upper_exact':str(group_delta),
      'source_spatial_to_exact_real_row_component_upper_exact':str(spatial_delta),
      'total_T2_row_L1_at_emitted_W_upper_exact':str(overall),
      'total_T2_row_L1_at_emitted_W_upper_display':float(overall),
      'q2_quadrature_mass_exact_under_assumptions':True,
      'ideal_source_field_and_extent_coefficients_interpreted_as_exact_binary_rationals':True,
      'source_emitted_float_W_treated_as_fixed_exact_binary_rationals':True,
      'normal_binary64_round_to_nearest_premise':True,
      'inverse_beta_ideal_W_node_perturbation_included':False,
      'first_epoch_source_arc_rounding_included':False,
      'source_gaussian_mark_likelihood_and_evidence_summation_included':False,
      'continuous_W_two_epoch_posterior_bound_included':False,
      'source_authenticity_or_real_mechanism_detection_established':False}
