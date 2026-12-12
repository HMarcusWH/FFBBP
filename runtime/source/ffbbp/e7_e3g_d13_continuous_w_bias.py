"""D13: conservative ideal-real T2 continuous-W versus finite-quadrature *marked*
Janossy density bound, with honest conditional-posterior refusal.

This is NOT an IEEE-754 certificate, NOT a pointwise bound on the continuous-W
posterior, and NOT an empirical detection result. It uses the original frozen
B017/E3/G source law and its preexisting source-conditional mathematical lemmas.
"""
from __future__ import annotations
from fractions import Fraction as Q
from math import isfinite
from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianProfile, SelectedGaussianEpoch
from .e7_e3g_d2_population_moments import certified_first_two_epoch_moments
from .e7_e3g_d_quantile_temporal import transport_radius_upper
from .e7_e3g_c_count_error import _janossy_source_uniform_bounds
from .e7_e3g_d4_two_epoch_reference import _admit, empty_population_path_evidence_floor
from .e7_e3g_d12_w_node_posterior import exact_mass_cap
from .e7_e3g_d11_mark_catalog import (
    PINNED_MODEL_SHA256, PINNED_PROFILE_SHA256, PINNED_OBSERVATIONS_SHA256,
)

SCHEMA='FFBBP_D13_T2_CONTINUOUS_W_MARKED_JANOSSY_IDEAL_QUADRATURE_BIAS_V1'


def _rat(x):
    if isinstance(x,Q): return x
    if type(x) is int: return Q(x)
    if type(x) is float and isfinite(x): return Q.from_float(x)
    raise Refusal('finite source coefficient required')


def _bounds(model, profile, epochs, q):
    if not isinstance(model,GaussianGroupBridgeModel) or not isinstance(profile,SelectedGaussianProfile):
        raise Refusal('source B017/E3G model and selected profile required')
    if not isinstance(epochs,tuple) or len(epochs)!=2 or any(not isinstance(x,SelectedGaussianEpoch) for x in epochs):
        raise Refusal('two typed source epochs required')
    if type(q) is not int or q not in (1,2,3):
        raise Refusal('D13 proof admits ideal quadrature q=1,2,3 only')
    _admit(model,profile,epochs,1) # validates scientific model/sources without invoking q>1 T2 executable filter
    signature=(model.model_digest,digest(profile.to_dict()),digest([e.to_dict() for e in epochs]))
    if signature!=(PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256):
        raise Refusal('D13 requires the frozen D11/D12 Gaussian-mark synthetic observation')
    b=model.group.base
    if b.max_live!=2 or b.max_ever_born!=2 or len(b.field_values)!=2 or any(len(v)!=2 for v in b.field_values):
        raise Refusal('D13 two-entity two-coordinate source model only')
    if len(profile.sensors)!=2 or model.observation.M!=1 or model.observation.E!=2:
        raise Refusal('D13 two scalar-Gaussian sensors/extents only')

    # Independently certified existing exact-Fraction population expectation envelopes;
    # the conditional S,k B016 kernel is normalized by its own source definition.
    moment=certified_first_two_epoch_moments(model,profile)
    EN0=Q(moment['E_N1_upper_exact']); EN1=Q(moment['E_N2_upper_exact'])
    if not Q(0)<EN0<=2 or not Q(0)<EN1<=2:
        raise Refusal('invalid source population-moment certification')
    R=transport_radius_upper(q)
    if not Q(0)<R<=Q(1,2): raise Refusal('unsupported Gauss-Legendre transport radius')
    fmax=tuple(max(abs(_rat(row[j])) for row in b.field_values) for j in range(2))
    gm=abs(_rat(b.field_motion_gain));gr=abs(_rat(model.field_return_gain))
    persistence=[]
    for j,(a,c) in enumerate(model.group.beta_initial):
        a,c,k=_rat(a),_rat(c),_rat(model.group.persistence[j])
        if a<=0 or c<=0 or k<0:raise Refusal('invalid Beta survivor law')
        persistence.append(k/(a+c+k))

    cd=[]
    for ep in epochs:
        s=tuple(sorted(profile.sensors))
        a,bb=(_janossy_source_uniform_bounds(model,ep,src) for src in s)
        C=a[0]*bb[0];D=a[1]*bb[0]+a[0]*bb[1]
        if not Q(0)<C<=10 or D<0:raise Refusal('invalid exact Gaussian/Poisson Janossy envelope')
        cd.append((C,D))
    (C0,D0),(C1,D1)=cd

    # Coupled prior expectation of coordinatewise continuous-versus-ideal-qW
    # discrepancies on histories still matched in their discrete G path:
    #   T0 <= R E[N0]
    #   T1 <= R (E[N1] + kappa/(a+b+kappa) E[N0]).
    # The survivor term is from first-order stochastic dominance and the
    # EXACT difference in Beta means under a common quantile U.
    A0=tuple(R*EN0*f for f in fmax)
    A1=tuple(R*(EN1+r*EN0)*f for f,r in zip(fmax,persistence))
    X0=sum(A0,Q(0));X1=sum(A1,Q(0))
    S0=gm*X0;S1=gm*X1
    J0=gr*D0*X0;J1=gr*D1*X1
    mass,field_cap,extent_cap=exact_mass_cap(model)
    raw=mass*(C0*C1*(S0+S1)+C1*J0+C0*J1)
    trivial=mass*C0*C1 # each nonnegative evidence/numerator lies in [0,M C0 C1]
    useful=min(raw,trivial)
    floor=Q(empty_population_path_evidence_floor(model,epochs,profile)['joint_evidence_density_lower_exact'])
    if floor<=0 or mass<=0 or raw<=0:raise Refusal('D13 invalid positive source likelihood envelope')
    posterior_admissible=useful<floor
    posterior=Q(2)*useful/(floor-useful) if posterior_admissible else None
    return {
        'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_NO_INFORMATIVE_CONTINUOUS_W_POSTERIOR_CERTIFICATE',
        'model_sha256':signature[0],'profile_sha256':signature[1],
        'observations_sha256':signature[2],
        'epochs':2,'order':q,'max_simultaneous_live_entities':2,
        'Beta_continuous_to_ideal_q_transport_radius_exact':str(R),
        'two_epoch_survivor_stochastic_order_mean_ratios_exact':list(map(str,persistence)),
        'population_EN0_upper_exact':str(EN0),'population_EN1_upper_exact':str(EN1),
        'source_field_coefficient_abs_max_exact':list(map(str,fmax)),
        'source_field_motion_gain_abs_exact':str(gm),
        'source_Gaussian_return_gain_abs_exact':str(gr),
        'pointwise_Janossy_C_D_by_epoch_exact':[[str(c),str(d)] for c,d in cd],
        'expected_field_weighted_continuous_vs_qW_errors_exact':[[str(x) for x in A0],[str(x) for x in A1]],
        'spatial_mismatch_budgets_exact':[str(S0),str(S1)],
        'Janossy_W_derivative_budgets_exact':[str(J0),str(J1)],
        'structural_mass_cap_exact':str(mass),
        'source_field_row_mass_cap_exact':str(field_cap),
        'source_extent_row_mass_cap_exact':str(extent_cap),
        'raw_T2_marked_evidence_and_any_terminal_categorical_numerator_ideal_q_bias_upper_exact':str(raw),
        'raw_T2_marked_evidence_and_any_terminal_categorical_numerator_ideal_q_bias_upper_display':float(raw),
        'trivial_nonnegative_density_upper_exact':str(trivial),
        'best_T2_marked_evidence_or_numerator_ideal_q_bias_upper_exact':str(useful),
        'best_T2_marked_evidence_or_numerator_ideal_q_bias_upper_display':float(useful),
        'nontrivial_beyond_simple_density_range':raw<trivial,
        'positive_exact_real_observation_evidence_lower_exact':str(floor),
        'posterior_error_bound_has_usable_denominator_margin':posterior_admissible,
        'conditional_categorical_posterior_bias_upper_exact':str(posterior) if posterior_admissible else None,
        'conditional_categorical_posterior_bias_status': 'CONDITIONED_THEOREM_WITH_MARGIN' if posterior_admissible else 'NOT_CERTIFIED_BOUND_EXCEEDS_EVIDENCE_FLOOR',
        'pointwise_density_scope':'One fixed two-epoch selected Poisson-Gaussian marked observation; all terminal categorical indicators',
        'ideal_Beta_quantiles_and_exact_real_source_coefficients':True,
        'finite_quadrature_not_source_rounded_output':True,
        'W_coordinate_probability_TV_bound':False,
        'source_reported_posterior_vs_continuous_W_certified':False,
        'external_sensor_calibration_or_causal_identification':False,
        'production_privacy_or_hard_classification_allowed':False,
    }


def continuous_w_marked_bias_bound(model,profile,epochs,q):
    return _bounds(model,profile,epochs,q)
