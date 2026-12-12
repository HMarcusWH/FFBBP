"""D12: rigorous *node-rounding* bridge for the source-frozen T2 q=2 G law.

This module couples the same quadrature *indices* in two finite paths:
source binary64 inverse-Beta W nodes and exact-real inverse-Beta W nodes,
including the survivor Beta shape dependence on the ideal parent node.

The joint model is the original B017 population/groups/field/Gibbs motion and
E7/E3G-A selected Poisson-Gaussian Janossy law, conditioned on the source model
parameters (binary-rational coefficients). Only the FOUR D11 categorical reports
and only the D11 T2 second-mark synthetic scenario are in scope.

A0/B017 original software, Gaussian source physics, external calibration and
finite-q versus continuous-W error are NOT certified. SOFT_ONLY / ABSTAIN.
"""
from __future__ import annotations
from fractions import Fraction as F
from math import isfinite
from .common import Refusal, digest
from .e7_e3g_d4_two_epoch_reference import _admit, empty_population_path_evidence_floor
from .e7_e3g_c_count_error import _janossy_source_uniform_bounds
from .e7_e3g_d11_mark_catalog import (
    PINNED_MODEL_SHA256, PINNED_PROFILE_SHA256, PINNED_OBSERVATIONS_SHA256,
)

SCHEMA = 'FFBBP_D12_TWO_EPOCH_SOURCE_TO_IDEAL_W_NODE_QUANTILE_PERTURBATION_V1'
_ALLOWED_COORDS = ('alive', 'two', 'grouped', 'field1')
_D3_SCHEMA = 'FFBBP_E7_E3G_D3_SURVIVOR_BETA_SOURCE_SUBCERTIFICATE_V1'
_D11_SCHEMA = 'FFBBP_D11_FOUR_REPORTED_SOURCE_CATEGORICAL_POSTERIOR_FIXED_W_SCOPE_V1'


def _r(x):
    if isinstance(x,F):return x
    if type(x) in (int,float) and isfinite(float(x)):
        return F.from_float(float(x)) if isinstance(x,float) else F(x)
    raise Refusal('finite source binary rational required')


def exact_mass_cap(model):
    """Upper joint field/extent *mass*, not a claim of exact binary-row normalization.

    The B016 population and group kernels, exact-real normalized Gibbs spatial
    conditionals, and ideal q2 node weights are assumed normalized. Two
    independent source-stored field rows and up to four extent rows occur
    across two epochs (2 live each epoch). We use their maximum exact binary
    row sum to bound total unnormalized structural mass.
    """
    b=model.group.base
    field_rows=[b.field_initial,*b.field_transition]
    extent_rows=[*model.extent_initial_by_site]
    for block in model.extent_transition_by_site:extent_rows.extend(block)
    if b.max_live!=2 or b.max_ever_born!=2 or b.site_count!=2 or len(field_rows)!=3:
        raise Refusal('D12 pinned 2-live/2-ordinal 2-site field model only')
    fr=max(sum((_r(x) for x in row),F(0)) for row in field_rows)
    er=max(sum((_r(x) for x in row),F(0)) for row in extent_rows)
    if not 0<fr<F(11,10) or not 0<er<F(11,10):
        raise Refusal('field/extent source coefficients are not normalized closely enough')
    return fr**2*er**4,fr,er


def compute_node_posterior_bound(model,profile,epochs,d3,d11):
    """Proved *conditional* model-coupling and posterior-ratio upper bounds.

    Let e0,e1 bound |W_source - W_ideal| coordinatewise on the two
    quadrature epochs (D3 includes parent-dependent Beta shapes and float
    roundoff). On matching structural histories, Gibbs spatial TV per W_ij
    is <= |motion * field_j|*|dW_ij|; the two-source pointwise Janossy
    derivative per W_ij is <= |return * field_j|*(D_A*C_B+D_B*C_A),
    with phase-C exact positive rational C,D bounds.

    A sequential coupling of all discrete G states plus the SAME quadrature
    indices bounds probability of a spatial mismatch by S0+S1; conditional
    likelihood differences on the matched paths have total bound C1*J0 +
    C0*J1. The exact structural source coefficient row mass may exceed 1
    slightly, so use the explicit exact-rational full-horizon mass cap.

    delta bounds BOTH any categorical terminal indicator numerator and
    evidence difference (pointwise Janossy, not density-TV). The unchanged
    W-independent, nonnegative no-birth path supplies denominator floor z.
    The symmetric ratio bound 2*delta/(z-delta) is conservative. Add the
    previous D11 source-vs-ideal-at-EMITTED-W float arithmetic bound for each
    of the FOUR frozen reported coordinates. No other outputs are licensed.
    """
    if not isinstance(epochs,tuple) or len(epochs)!=2:_raise('two source epochs required')
    _admit(model,profile,epochs,2)
    identity=(model.model_digest,digest(profile.to_dict()),digest([e.to_dict() for e in epochs]))
    if identity!=(PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D12 must use source-locked D11 second-mark scenario')
    if d3.get('schema')!=_D3_SCHEMA or d3.get('order')!=2 or d3.get('source_model_sha256')!=identity[0] or d3.get('profile_sha256')!=identity[1]:
        raise Refusal('D12 needs the D3 order-two source Beta certificate')
    if (d3.get('certified_enumerated_survivor_node_count')!=8 or
        d3.get('inherited_source_shape_and_grid_parity') is not True or
        d3.get('supports_arbitrary_continuous_parent_W') is not False):
        raise Refusal('D3 enumerated parent/survivor node evidence incomplete or overclaimed')
    details=d3.get('details')
    if not isinstance(details,list) or len(details)!=8 or sorted(
        (v.get('coordinate'),v.get('parent_node_index'),v.get('child_node_index')) for v in details
    )!=[(j,p,c) for j in range(2) for p in range(2) for c in range(2)]:
        raise Refusal('D3 child/parent Beta grid lacks full coordinate coverage')
    e0=max(F(r['parent_source_absolute_error_upper_exact']) for r in details)
    e1=max(F(r['source_child_quantile_absolute_error_upper_exact']) for r in details)
    if (e0<=0 or e1<=0 or e0>F(1,10**12) or e1>F(1,10**12) or
        e1!=F(d3['max_source_survivor_quantile_error_upper_exact'])):
        raise Refusal('D12 Beta source numeric error scope out of range')
    weight=d3.get('raw_source_gauss_weight_budget')
    if (not isinstance(weight,dict) or weight.get('order')!=2 or
        F(weight.get('one_coordinate_source_weight_sum_exact','0'))!=1 or
        F(weight.get('combined_mass_and_weight_only_event_error_upper_exact','1'))!=0):
        raise Refusal('nonzero q2 quadrature weight error needs separate propagation')
    if (d11.get('schema')!=_D11_SCHEMA or d11.get('model_sha256')!=identity[0] or
        d11.get('profile_sha256')!=identity[1] or d11.get('observations_sha256')!=identity[2] or
        d11.get('total_T2_q2_arcs')!=1153156 or
        d11.get('emitted_binary_rational_W_nodes_fixed') is not True or
        d11.get('finite_quadrature_vs_continuous_W_bias_included') is not False or
        d11.get('original_pristine_D4_reported_outputs_verified_equal') is not True):
        raise Refusal('D11 fixed-emitted-W posterior subcertificate wrong scope')
    coords=d11.get('categorical_posterior_coordinates_verified')
    if not isinstance(coords,dict) or set(coords)!=set(_ALLOWED_COORDS):
        raise Refusal('D11 only four named source-report posterior coordinates supported')
    prev=F(0)
    for c in _ALLOWED_COORDS:
        bound=F(coords[c]['source_to_ideal_fixed_W_posterior_abs_error_upper_exact'])
        if bound<=0 or bound>F(1,10**8):raise Refusal('invalid D11 source arithmetic bound')
        prev=max(prev,bound)
    source_sites=model.group.base
    maxfield=sum((max(abs(_r(row[j])) for row in source_sites.field_values) for j in range(2)),F(0))
    motion=abs(_r(source_sites.field_motion_gain));rate=abs(_r(model.field_return_gain))
    if maxfield<=0 or motion<=0 or rate<=0 or model.observation.M!=1 or len(profile.sensors)!=2:
        raise Refusal('unsupported non-Gaussian or zero-coefficient research model')
    mass,fr,er=exact_mass_cap(model)
    obs=[]
    for ep in epochs:
        pair=tuple(_janossy_source_uniform_bounds(model,ep,src) for src in sorted(profile.sensors))
        C=pair[0][0]*pair[1][0]
        D=pair[0][1]*pair[1][0]+pair[0][0]*pair[1][1]
        if not 0<C<=10 or D<0:raise Refusal('inadequate pointwise Janossy bounds')
        obs.append((C,D,pair))
    # Charge both possible live entities, across both W coordinates; all draws
    # are coupled with their same q2 node indices (not by TV on W itself).
    eps=(e0,e1)
    S=tuple(F(source_sites.max_live)*maxfield*motion*x for x in eps)
    J=tuple(F(source_sites.max_live)*maxfield*rate*x*o[1] for x,o in zip(eps,obs))
    C0,C1=obs[0][0],obs[1][0]
    raw=C0*C1*(S[0]+S[1])+C1*J[0]+C0*J[1]
    delta=mass*raw
    floor_data=empty_population_path_evidence_floor(model,epochs,profile)
    floor=F(floor_data['joint_evidence_density_lower_exact'])
    if not 0<delta<floor:raise Refusal('D12 no positive denominator after W-node perturbation')
    q_post=min(F(1),2*delta/(floor-delta))
    comb=q_post+prev
    if comb>=1:raise Refusal('D12 composed categorical bound vacuous; refuse promotion')
    return {
        'schema':SCHEMA,'claim':'SOFT_ONLY',
        'decision':'ABSTAIN_CONTINUOUS_W_QUADRATURE_BIAS_AND_REAL_SENSOR_PROVENANCE',
        'model_sha256':identity[0],'profile_sha256':identity[1],
        'observations_sha256':identity[2],'q':2,'epochs':2,'two_entity_cap':2,
        'D3_survivor_node_certificate_required':True,
        'D11_source_fixed_W_categorical_certificate_required':True,
        'source_beta_parent_node_error_upper_exact':str(e0),
        'source_beta_survivor_node_error_upper_exact':str(e1),
        'field_absolute_maximum_sum_exact':str(maxfield),
        'spatial_motion_gain_exact':str(motion),
        'Gaussian_Poisson_return_gain_exact':str(rate),
        'per_epoch_Janossy_C_D':[
            {'C_exact':str(C),'D_exact':str(D),'source_pairs_C_D':[[str(v) for v in z] for z in pair]}
            for C,D,pair in obs],
        'structural_mass_cap_exact':str(mass),
        'source_field_row_mass_cap_exact':str(fr),
        'source_extent_row_mass_cap_exact':str(er),
        'per_epoch_spatial_TV_mismatch_bound_exact':[str(x) for x in S],
        'per_epoch_marked_Janossy_W_Lipschitz_bound_exact':[str(x) for x in J],
        'two_epoch_W_node_evidence_and_terminal_event_numerator_absolute_error_upper_exact':str(delta),
        'two_epoch_W_node_evidence_and_terminal_event_numerator_absolute_error_upper_display':float(delta),
        'unchanged_exact_real_zero_birth_evidence_lower_exact':str(floor),
        'conditional_posterior_W_node_perturbation_error_upper_exact':str(q_post),
        'conditional_posterior_W_node_perturbation_error_upper_display':float(q_post),
        'inherited_D11_reported_categorical_source_float_fixed_W_error_upper_exact':str(prev),
        'FOUR_reported_source_coordinate_vs_ideal_exact_Gauss_nodes_bound_exact':str(comb),
        'FOUR_reported_source_coordinate_vs_ideal_exact_Gauss_nodes_bound_display':float(comb),
        'compositional_theorem':'D11 source-float fixed-W bound + 2*delta_W/(z_min-delta_W); quantile nodes and survivor parent shape included',
        'ideal_real_model_coefficients_are_exact_binary_rational':True,
        'finite_quadrature_W_node_indices_coupled_not_W_state_TV':True,
        'binary64_source_vs_ideal_full_finite_grid_four_categorical_reports':True,
        'continuous_W_integral_quadrature_bias_certified':False,
        'continuous_W_posterior_or_W_means_certified':False,
        'unbounded_G_or_all_observation_records_certified':False,
        'external_measured_sensor_calibration_and_named_person_attribution':False,
        'general_SOTA_or_production_permission':False,
    }


def _raise(message):raise Refusal(message)
