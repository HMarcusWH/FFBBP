"""Source-pinned bounded C06/C08 witness generation for D24BT Phase3.

Samples are explicit diagnostics only. A uniform *replacement enclosure width*
comes from the independent analytic bound in d24bt_phase3_controlled_logbeta,
NOT from fitting the observed native float sample errors.
"""
from __future__ import annotations
import json, math
from pathlib import Path
from fractions import Fraction as Q
from hashlib import sha256
from ffbbp.d24bt_phase3_controlled_logbeta import (
    Refusal,check_owner,uniform_width_certificate,logbeta_interval,
    outward_binary64,real_binary64,BITS,CLAIM,
)
from ffbbp.d24bj_survivor_origin_audit import source_inputs
from ffbbp.continuous_influence import _beta_logpdf

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
PINNED_PHASE2='4c056d3585c466aa1108662321d683eb6000508b6826e7627d8e939ae7d475c0'
PINNED_D24BO='ae3bee37af39881a868e9ad11bad70b512cc6a5613c4d56273d3195e244487dc'
PROTO_HASH='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
TV={'C06_B1_unavailable_unscheduled':'0.14050131440316804',
    'C08_B1_shift_minus025':'0.2997277341396577'}
SAMPLE_INPUTS=(
    # Old (w1,w2), child (w1,w2), included ex ante, not picked by native error.
    ((1/3,1/4),(1/4,1/4)),
    ((0.1,0.9),(0.3,0.7)),
    ((1/2,1/2),(1/2,1/2)),
    ((math.nextafter(0.0,math.inf),math.nextafter(1.0,0.0)),
     (math.nextafter(0.0,math.inf),math.nextafter(1.0,0.0))),
    ((7/8,1/8),(1/8,7/8)),
)

def frozen(root,case):
    root=Path(root)
    if case not in CASES:raise Refusal('not a preregistered original C06/C08 case')
    pins={'ffbbp/continuous_influence.py':check_owner(root)}
    for name,digest in (('ffbbp/d24bt_phase2_beta_shape_transport.py',PINNED_PHASE2),
                        ('ffbbp/d24bo_uniform_beta_gamma.py',PINNED_D24BO),
                        ('evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',PROTO_HASH)):
        p=root/name
        if not p.is_file() or p.is_symlink() or sha256(p.read_bytes()).hexdigest()!=digest:
            raise Refusal('missing or altered frozen ancestor '+name)
        pins[name]=digest
    model,pr,epochs=source_inputs(root,case)
    bs=model.group
    if tuple(tuple(Q.from_float(v) for v in pair) for pair in bs.beta_initial)!=((Q(2),Q(2)),(Q(5,2),Q(2))):
        raise Refusal('changed original Beta prior')
    if tuple(Q.from_float(v) for v in bs.persistence)!=(Q(9),Q(8)):
        raise Refusal('changed original persistence')
    if len(epochs)!=2 or bs.base.max_ever_born!=2 or bs.base.max_live!=2:
        raise Refusal('not the bounded original two-survivor law')
    return model,pins

def _units(v):
    z=v*(1<<BITS)
    if z.denominator!=1:raise Refusal('not a normalized dyadic endpoint')
    return str(z.numerator)

def _sample(model,old_w,new_w):
    old=(0,2,((0,0,tuple(old_w)),(1,0,tuple(old_w))),((0,1),))
    model.group.validate_world(old)
    shapes=model.group.influence_shapes(old,0)
    rows=[]
    for j,(x,(a,b)) in enumerate(zip(new_w,shapes)):
        low,high=logbeta_interval(float(x),float(a),float(b))
        lo64,hi64=outward_binary64(low,high)
        native=_beta_logpdf(float(x),float(a),float(b))
        if not math.isfinite(native):raise Refusal('nonfinite native diagnostic sample')
        source_native=real_binary64(native)
        dist=max(abs(source_native-low),abs(source_native-high))
        rows.append({
          'axis':j,'old_parent_binary64_hex':old_w[j].hex(),
          'child_binary64_hex':new_w[j].hex(),
          'source_shape_a_hex':a.hex(),'source_shape_b_hex':b.hex(),
          'source_sum_native_binary64_hex':(a+b).hex(),
          'real_logbeta_interval_lower_dyadic_2_160':_units(low),
          'real_logbeta_interval_upper_dyadic_2_160':_units(high),
          'outward_binary64_logbeta_bracket_hex':[lo64.hex(),hi64.hex()],
          'native_original_logbeta_diagnostic_hex':native.hex(),
          'native_sample_absolute_error_upper_exact':str(dist),
          'native_sample_inside_controlled_enclosure':low<=source_native<=high,
          'uniform_native_math_lgamma_log1p_error_proved':False})
    return {'parent_binary64_hex':[w.hex() for w in old_w],
            'child_binary64_hex':[w.hex() for w in new_w],
            'axes':rows}

def certificate(root,case):
    model,pins=frozen(root,case)
    u=uniform_width_certificate()
    rows=[_sample(model,p,c) for p,c in SAMPLE_INPUTS]
    outputs={
      'schema':'FFBBP_D24BT_PHASE3_CONTROLLED_LOGBETA_UNIFORM_INTERVAL_V1',
      'case':case,'claim':'SOFT_ONLY','classification':'PRIVATE',
      'source_native_original_history_gate':'NUMERIC_INCONCLUSIVE',
      'original_B001_B068_new_full_acceptances':0,
      'controlled_reference_kind':'EXACT_RATIONAL_REAL_EVALUATION_OF_ALREADY_NATIVE_BINARY64_OPERANDS',
      'source_owners_sha256':pins,
      'native_input_beta_shape_initial':[['2','2'],['5/2','2']],
      'native_source_persistence':['9','8'],
      'bounded_input_contract':{'x':'interior_binary64_0<x<1',
         'a_b_aPlusb':'binary64_2_to_16_inclusive',
         'source_coefficients':'native_binary64_(a-1)_(b-1)',
         'source_sum':'native_binary64_a_plus_b',
         'positive_ln':'exact_binary64_rational_argument_in_[2^-1074,2^128]'},
      'series_terms':{'log_atanh':64,'Machin_pi_arctan':40,'Stirling_Binet_terms':9,'Gamma_recurrence_shift':64},
      'dyadic_interval_denominator_power':BITS,
      'proved_uniform_logbeta_real_enclosure_width_upper_exact':str(u['logbeta_width_upper']),
      'proved_uniform_logbeta_width_cap_exact':str(u['declared_logbeta_width_cap']),
      'proved_uniform_gamma_real_enclosure_width_upper_exact':str(u['gamma_width_upper']),
      'selected_sample_count':len(rows),'selected_axis_samples':sum(len(z['axes']) for z in rows),
      'samples':rows,
      'unchanged_original_Wfree_count_TV_upper':TV[case],
      'source_native_math_lgamma_log_log1p_rounding_qualified':False,
      'source_native_inverse_Beta_quantiles_qualified':False,
      'source_native_exp_spatial_Janossy_and_fsum_qualified':False,
      'source_native_full_history_rounding_error_bound_proved':False,
      'original_error_floor_and_all_history_recomposed':False,
      'real_data_or_operational_authority':False}
    return outputs

def serialize(obj):return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
