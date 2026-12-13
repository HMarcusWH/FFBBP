"""D22: rigorous global continuous-Beta vs ideal q=2 CARDINALITY error.

Strict composition of the source-frozen D21 exhaustive exact-continuous-W
structural-history intervals and D12 certified binary64-source-vs-ideal-q2
reported coordinate errors, both for the SAME D11 synthetic marked T2 record.

All arithmetic in this module is rational. The theorem covers the three
FINAL-LIVE-CARDINALITY probabilities and their induced ternary total-variation
metric, as well as the pointwise evidence density. It does NOT cover a full
field/group/trajectory posterior, a general q=2 convergence rate, physical
sources, or other observations. SOFT_ONLY; mandatory ABSTAIN.
"""
from __future__ import annotations
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path
from .common import Refusal

SCHEMA = 'FFBBP_D22_GLOBAL_EXACT_CONTINUOUS_BETA_VS_IDEAL_Q2_TERMINAL_CARDINALITY_V1'
PINNED = (
    'cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6',
    '4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32',
    '23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6',
)
HISTORY_N = {
    '0_births_0_late':0, '0_births_1_late':1, '0_births_2_late':2,
    '1_births_extinct_no_late':0, '1_births_survive_no_late':1,
    '1_births_extinct_1_late':1, '1_births_survive_1_late':2,
    '2_births_extinct_no_late':0, '2_births_one_survive_no_late':1,
    '2_births_two_survive_no_late':2,
}


def _f(x):
    if isinstance(x, F): return x
    if isinstance(x, str): return F(x)
    if type(x) is float: return F.from_float(x)  # exact IEEE source report
    if type(x) is int: return F(x)
    raise Refusal('D22 unsupported non-rational input')


def _check(cond, msg):
    if not cond:raise Refusal('D22 '+msg)


def _sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for blk in iter(lambda: f.read(1<<20), b''):h.update(blk)
    return h.hexdigest()


def _locked(root,stage,name):
    root=Path(root)
    base=root/f'evidence/e7_e3g_d{stage}_research'
    p=base/name
    lock=json.loads((base/f'D{stage}_FROZEN_CONTENT_HASHES.json').read_text())
    if stage==11:
        info=lock.get('files',{}).get(name,{})
        expected=info.get('sha256')
        _check(info.get('bytes')==p.stat().st_size, 'D11 source size changed')
    else:expected=lock.get('sha256_by_name',{}).get(name)
    _check(expected is not None and _sha(p)==expected, f'D{stage} frozen {name} hash invalid')
    return json.loads(p.read_text()),expected


def _ids(d):
    return tuple(d.get(k) for k in ('model_sha256','profile_sha256','observations_sha256'))


def _signed_interval(l,u,source,eps):
    """True exact posterior minus ideal-q2 posterior signed interval."""
    _check(0<=l<=u<=1 and 0<=eps<F(1,1000000), 'posterior interval or numeric budget out of scope')
    _check(0<=source-eps<=source+eps<=1, 'ideal q2 categorical probability unbounded')
    lower=l-source-eps
    upper=u-source+eps
    _check(lower<=upper, 'signed interval inverted')
    return lower,upper,max(abs(lower),abs(upper))


def certify(root):
    """Reproduce the theorem using only SHA-locked D11/D12/D21 evidence.

    D21 supplies rigorous ENVELOPES of ten disjoint continuous-Beta history
    contributions. D12 supplies a source-to-IDEAL finite q=2 error bound for
    the source-reported 'alive' and 'two' events. The original source and exact
    continuous model use the same pinned rationalized coefficients/record.
    """
    root=Path(root)
    d11,h11=_locked(root,11,'D11_REPORTED_CATEGORICAL_FIXED_W_CERTIFICATE.json')
    src,hsrc=_locked(root,11,'D11_UNMODIFIED_SOURCE_D4_SECOND_MARK.json')
    d12,h12=_locked(root,12,'D12_NODE_AND_REPORTED_POSTERIOR_CERTIFICATE.json')
    d21,h21=_locked(root,21,'D21_COMPLETE_PARTITION.json')
    parity,hparity=_locked(root,21,'D21_SOURCE_Q2_STRUCTURAL_SUM.json')
    _check(all(_ids(d)==PINNED for d in (d11,src,d12,d21,parity)), 'frozen source identity mismatch')
    _check(d11.get('schema')=='FFBBP_D11_FOUR_REPORTED_SOURCE_CATEGORICAL_POSTERIOR_FIXED_W_SCOPE_V1' and
           d11.get('total_T2_q2_arcs')==1153156 and
           d11.get('original_pristine_D4_reported_outputs_verified_equal') is True and
           d11.get('certificate_is_over_entire_terminal_event_posterior') is False,
           'D11 scope or source parity invalid')
    _check(d12.get('schema')=='FFBBP_D12_TWO_EPOCH_SOURCE_TO_IDEAL_W_NODE_QUANTILE_PERTURBATION_V1' and
           d12.get('q')==2 and d12.get('epochs')==2 and
           d12.get('binary64_source_vs_ideal_full_finite_grid_four_categorical_reports') is True and
           d12.get('continuous_W_integral_quadrature_bias_certified') is False,
           'D12 numeric certificate does not match')
    _check(d21.get('schema')=='FFBBP_D21_EXHAUSTIVE_CAPPED_T2_STRUCTURAL_HISTORY_FRACTION_BOUNDS_V1' and
           d21.get('complete_structural_history_partition_proven') is True and
           d21.get('full_posterior_distribution_or_q2_bias_certified') is False and
           d21.get('mandatory_abstention') is True,
           'D21 exact continuous Beta certificate invalid')
    _check(parity.get('schema')=='FFBBP_D21_SOURCE_FROZEN_Q2_TEN_CLASS_EXHAUSTIVE_ACCOUNTING_V1' and
           parity.get('whole_frozen_q2_source_inference_structural_paths_accounted_for') is True and
           parity.get('does_not_certify_continuous_W_vs_q2_error') is True and
           parity.get('original_q2_transition_arcs')==1153156 and
           parity.get('absolute_binary64_sum_difference')==0.0,
           'D21 ten-class source accounting is incomplete')
    for d in (d11,src,d12,d21,parity):
        _check(d.get('claim')=='SOFT_ONLY','prior scientific status changed')
    # Independently reconstruct D21 exact-rational per-cardinality mass
    # envelopes rather than accepting any precomputed posterior fractions.
    hist=d21.get('ten_exhaustive_disjoint_structural_classes')
    _check(isinstance(hist,dict) and set(hist)==set(HISTORY_N), 'ten source history classes changed')
    by={i:[F(0),F(0)] for i in range(3)}
    for key,live in HISTORY_N.items():
        entry=hist[key]
        _check(entry.get('live')==live, 'history/cardinality partition changed')
        lo,hi=_f(entry['lower_exact']),_f(entry['upper_exact'])
        _check(F(0)<lo<=hi, 'unqualified history mass interval')
        by[live][0]+=lo;by[live][1]+=hi
    zlo=sum((v[0] for v in by.values()),F(0))
    zhi=sum((v[1] for v in by.values()),F(0))
    _check(F(0)<zlo<=zhi and
           zlo==_f(d21['full_evidence_density_lower_exact']) and
           zhi==_f(d21['full_evidence_density_upper_exact']),
           'D21 full evidence mass accounting inconsistent')
    p_bounds={}
    for live in range(3):
        low,up=by[live]
        o_low=sum((by[j][0] for j in range(3) if j!=live),F(0))
        o_up=sum((by[j][1] for j in range(3) if j!=live),F(0))
        p_lo=low/(low+o_up);p_hi=up/(up+o_low)
        parent=d21['event_posteriors_conditional_on_exact_continuous_W_model']['N2_live_'+str(live)]
        _check(p_lo==_f(parent['lower_exact']) and p_hi==_f(parent['upper_exact']),
               'D21 continuous exact-model probability interval mismatch')
        p_bounds[live]=(p_lo,p_hi)
    _check(1-p_bounds[0][1]==_f(d21['P_at_least_one_alive_lower_exact']) and
           1-p_bounds[0][0]==_f(d21['P_at_least_one_alive_upper_exact']),
           'D21 at-least-one bound disagrees with complement')
    # D11 recorded outputs are actual binary64; represent them exactly, not
    # via decimal string approximations or a newly rounded subtraction.
    coords=d11['categorical_posterior_coordinates_verified']
    _check(set(coords)=={'alive','two','grouped','field1'}, 'unsupported reported posterior list')
    a=_f(coords['alive']['source_D4_posterior'])
    two=_f(coords['two']['source_D4_posterior'])
    _check(F(0)<two<a<F(1) and
           a==_f(src['posterior_live_binary64']) and
           two==_f(src['posterior_two_binary64']),
           'actual q2 source coordinate identity changed')
    e=_f(d12['FOUR_reported_source_coordinate_vs_ideal_exact_Gauss_nodes_bound_exact'])
    _check(F(0)<e<F(1,10**8),'D12 q2 source-to-ideal error not admissible')
    _check(_f(d12['inherited_D11_reported_categorical_source_float_fixed_W_error_upper_exact'])>=
           max(_f(coords[j]['source_to_ideal_fixed_W_posterior_abs_error_upper_exact']) for j in coords),
           'D12 arithmetic error does not dominate D11 four coordinates')
    _check(e==_f(d12['conditional_posterior_W_node_perturbation_error_upper_exact'])+
                _f(d12['inherited_D11_reported_categorical_source_float_fixed_W_error_upper_exact']),
           'D12 numerical composition is not the sum of certified components')
    q={0:F(1)-a,1:a-two,2:two}
    signed={};global_bounds={}
    for live in range(3):
        eps=e*(2 if live==1 else 1)
        lo,hi,absbound=_signed_interval(*p_bounds[live],q[live],eps)
        _check(absbound<F(1), 'vacuous global q2 cardinality error bound')
        signed[live]={'source_q2_exact':str(q[live]),
          'source_q2_display':float(q[live]),
          'exact_continuous_W_probability_lower_exact':str(p_bounds[live][0]),
          'exact_continuous_W_probability_upper_exact':str(p_bounds[live][1]),
          'source_vs_ideal_q2_error_budget_exact':str(eps),
          'true_minus_ideal_q2_signed_lower_exact':str(lo),
          'true_minus_ideal_q2_signed_upper_exact':str(hi),
          'true_minus_ideal_q2_signed_lower_display':float(lo),
          'true_minus_ideal_q2_signed_upper_display':float(hi),
          'continuous_vs_ideal_q2_absolute_error_upper_exact':str(absbound),
          'continuous_vs_ideal_q2_absolute_error_upper_display':float(absbound)}
        global_bounds[live]=absbound
    # A difference of two ternary probability vectors sums to zero. Hence
    # total-variation = max absolute coordinate difference for THREE labels.
    tv=max(global_bounds.values())
    _check(tv<F(1,2), 'D22 ternary total-variation bound is not informative')
    alive_lo,alive_hi,alive_err=_signed_interval(1-p_bounds[0][1],1-p_bounds[0][0],a,e)
    _check(alive_err==global_bounds[0], 'live/empty duality violated')
    # Separate pointwise evidence-density comparison, using the upstream D11
    # evidence rounding and D12 inverse-Beta node propagation. The source's
    # D11 q2 evidence and D21 ten-class source diagnostic MUST agree exactly.
    zs=_f(src['joint_T2_event_density_binary64'])
    _check(zs==_f(parity['original_d11_full_second_mark_q2_density_binary64']) and
           zs==_f(parity['independent_ten_class_q2_density_binary64']),
           'D11/D21 q2 evidence does not agree')
    ez=_f(d11['source_actual_binary64_evidence_vs_ideal_fixed_W_absolute_error_upper_exact'])+\
       _f(d12['two_epoch_W_node_evidence_and_terminal_event_numerator_absolute_error_upper_exact'])
    _check(F(0)<ez<zs, 'ideal q2 evidence not positively bounded')
    z_signed=(zlo-zs-ez,zhi-zs+ez)
    z_err=max(abs(z_signed[0]),abs(z_signed[1]))
    _check(z_err<zhi, 'continuous vs q2 evidence result vacuous')
    return {
      'schema':SCHEMA,'claim':'SOFT_ONLY',
      'decision':'ABSTAIN_ALL_FIELD_GROUP_TRAJECTORY_GENERAL_RECORD_OR_PHYSICAL_QUALIFICATION',
      'model_sha256':PINNED[0],'profile_sha256':PINNED[1],
      'observations_sha256':PINNED[2],
      'upstream_frozen_sha256':{
         'D11_source':hsrc,'D11_arithmetic':h11,'D12_numeric_and_nodes':h12,
         'D21_exact_continuous_partition':h21,'D21_source_ten_class_accounting':hparity},
      'quadrature_order':2,'epochs':2,'max_live':2,
      'all_ten_disjoint_structural_history_classes_covered':True,
      'source_D4_unmodified_full_1153156_arc_reference_matched':True,
      'D11_and_D12_source_numeric_errors_included':True,
      'D21_exact_continuous_Beta_structural_mass_enclosures_included':True,
      'D12_source_to_ideal_q2_reported_coordinate_error_exact':str(e),
      'three_terminal_cardinality_events':{'N2_live_'+str(k):signed[k] for k in range(3)},
      'at_least_one_alive':{
        'source_q2_exact':str(a),
        'source_q2_display':float(a),
        'continuous_minus_ideal_q2_signed_lower_exact':str(alive_lo),
        'continuous_minus_ideal_q2_signed_upper_exact':str(alive_hi),
        'continuous_minus_ideal_q2_error_upper_exact':str(alive_err),
        'continuous_minus_ideal_q2_error_upper_display':float(alive_err)},
      'three_category_total_variation_error_upper_exact':str(tv),
      'three_category_total_variation_error_upper_display':float(tv),
      'tv_three_labels_identity':'For signed mass-zero 3-vectors: TV=maximum absolute coordinate discrepancy',
      'full_continuous_W_evidence_density_interval_exact':[str(zlo),str(zhi)],
      'source_q2_evidence_density_binary_rational_exact':str(zs),
      'source_to_ideal_q2_evidence_error_budget_exact':str(ez),
      'continuous_minus_ideal_q2_evidence_density_signed_interval_exact':[str(v) for v in z_signed],
      'continuous_vs_ideal_q2_evidence_density_absolute_error_upper_exact':str(z_err),
      'continuous_vs_ideal_q2_evidence_density_absolute_error_upper_display':float(z_err),
      'continuous_W_to_finite_ideal_q2_terminal_cardinality_error_certified':True,
      'general_continuous_W_to_finite_q2_nonlinear_or_trajectory_posterior_certified':False,
      'source_q2_means_field_group_trajectory_posterior_certified':False,
      'external_sensor_calibration_actor_attribution_or_production_permission':False,
      'original_dev39_source_modified':False,'dev40_promoted':False,
      'mandatory_abstention':True,
    }
