"""D24BP finite controlled reference and fail-closed posterior admission tests."""
from pathlib import Path
from fractions import Fraction as F
from copy import deepcopy
import json,math
import pytest
from ffbbp.d24bp_controlled_beta import (
    CASES,TV,SCHEMA,CLAIM,source_check,controlled_case,binary64_outward_bounds,
    _log_beta_binary64_operands,Refusal,WEIGHT_PAIRS,CHILD_PAIRS)
from tools.verify_d24bp_independent import review,Refusal as IndependentRefusal

ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/'evidence/d24bp_controlled_beta'
def cert(case):return json.loads((EVID/(case+'.D24BP_CERT.json')).read_bytes())
def chosen(row):return tuple(map(lambda x:float.fromhex(x),row['old_weights_hex']))

@pytest.mark.parametrize('case',CASES)
def test_registration(case):
    c=cert(case)
    assert c['schema']==SCHEMA and c['claim']==CLAIM
    assert c['source_pointwise_survivor_samples']==10 and len(c['rows'])==10
    assert c['source_conditional_Wfree_count_TV_unchanged']==TV[case]
    assert c['all_B001_B068_fully_accepted'] is False

@pytest.mark.parametrize('case',CASES)
def test_independently_verified_source_certificate(case):
    r=review(ROOT,EVID/(case+'.D24BP_CERT.json'))
    assert r['independently_enclosed_survivor_joint_points']==10
    assert r['controlled_binary64_bounds_checked']==10
    assert r['native_results_outside_controlled_bounds']==10
    assert F(r['native_max_distance_from_controlled_bounds_ulps_exact'])>=54
    assert r['independent_lower_margin_nonnegative'] is True
    assert r['integrated_history_numerical_error_proved'] is False

@pytest.mark.parametrize('case',CASES)
def test_byte_identical_case_replay(case):assert controlled_case(ROOT,case)==cert(case)

@pytest.mark.parametrize('case',CASES)
def test_source_digest_pinned(case):
    _,source_pins=source_check(ROOT,case)
    assert source_pins==cert(case)['frozen_source_hashes']

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('i',range(10))
def test_joint_density_real_within_directed_output(case,i):
    row=cert(case)['rows'][i]
    lo,hi=map(F,row['controlled_joint_density_interval'])
    a,b=map(lambda v:F.from_float(float.fromhex(v)),row['controlled_directed_binary64_density_bounds_hex'])
    assert 0<a<=lo<=hi<=b
    assert math.isfinite(float.fromhex(row['native_joint_density_hex']))
    assert row['native_rounding_global_qualified'] is False

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('i',range(10))
def test_controlled_joint_log_and_native_gap(case,i):
    row=cert(case)['rows'][i]
    l,h=map(F,row['controlled_joint_log_interval'])
    d0,d1=map(F,row['controlled_joint_density_interval'])
    n=F.from_float(float.fromhex(row['native_joint_density_hex']))
    assert l<h and 0<d0<d1
    assert F(row['native_joint_density_absolute_error_upper'])>=max(abs(n-d0),abs(n-d1))

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('i',range(10))
@pytest.mark.parametrize('axis',range(2))
def test_component_native_bits_and_source_operands(case,i,axis):
    ax=cert(case)['rows'][i]['axes'][axis]
    a,b,c=map(float.fromhex,ax['source_native_shapes_hex'])
    al,ah=map(F,ax['source_math_log_interval'])
    native=F.from_float(float.fromhex(ax['source_native_logpdf_hex']))
    assert 2<=a<=16 and 2<=b<=16 and c==a+b
    assert F(ax['ideal_unrounded_shape_sum_minus_native_sum_exact'])==F.from_float(a)+F.from_float(b)-F.from_float(c)
    assert F(ax['source_native_a_minus_unrounded_formula_exact']).denominator>0
    assert F(ax['source_native_b_minus_unrounded_formula_exact']).denominator>0
    assert F(ax['source_native_math_absolute_error_upper'])>=max(abs(native-al),abs(native-ah))

@pytest.mark.parametrize('case',CASES)
def test_source_rounding_discrepancy_separately_recorded(case):
    c=cert(case)
    xs=[F(ax['ideal_unrounded_shape_sum_minus_native_sum_exact']) for row in c['rows'] for ax in row['axes']]
    assert any(q!=0 for q in xs)
    assert any(q==0 for q in xs)

@pytest.mark.parametrize('case',CASES)
def test_reject_scope_upgrades(case,tmp_path):
    c=cert(case)
    for name in ('uniform_original_python_libm_rounding_certified','integrated_observed_history_rounding_certified',
                 'original_history_error_budget_improved','all_B001_B068_fully_accepted','real_source_or_operational_authority'):
        hacked=deepcopy(c);hacked[name]=True
        p=tmp_path/'hacked.json';p.write_text(json.dumps(hacked))
        with pytest.raises(IndependentRefusal):review(ROOT,p)

@pytest.mark.parametrize('case',CASES)
def test_reject_forced_accuracy(case,tmp_path):
    c=cert(case);c['source_conditional_Wfree_count_TV_unchanged']='0.01'
    p=tmp_path/'hacked.json';p.write_text(json.dumps(c))
    with pytest.raises(IndependentRefusal):review(ROOT,p)

@pytest.mark.parametrize('case',CASES)
def test_reject_missing_observed_likelihood_identity(case,tmp_path):
    c=cert(case);c['frozen_source_hashes']['ffbbp/continuous_influence.py']='0'*64
    p=tmp_path/'hacked.json';p.write_text(json.dumps(c))
    with pytest.raises(IndependentRefusal):review(ROOT,p)

@pytest.mark.parametrize('case',CASES)
def test_reject_forged_directed_output(case,tmp_path):
    c=cert(case);c['rows'][0]['controlled_directed_binary64_density_bounds_hex']=['0x1.0p+3','0x1.0p+3']
    p=tmp_path/'hacked.json';p.write_text(json.dumps(c))
    with pytest.raises(IndependentRefusal):review(ROOT,p)

@pytest.mark.parametrize('case',CASES)
def test_integrated_history_gate_stays_refused(case):
    gate=json.loads((EVID/'D24BP_INTEGRATION_GATE.json').read_text())
    assert gate['case_status'][case]=='NUMERIC_INCONCLUSIVE'
    assert gate['full_original_2epoch_history_integral_with_source_executable_rounding_certified'] is False
    assert gate['previous_count_TV_upper_unchanged'][case]==TV[case]

@pytest.mark.parametrize('args',[(F(1),F(0)),(F(10**400),F(10**401))])
def test_directed_float_refusal(args):
    with pytest.raises(Refusal):binary64_outward_bounds(*args)

@pytest.mark.parametrize('bad',[(0.,5.,8.),(1.,5.,8.),(-.1,5.,8.),(.5,1.,8.),(.5,5.,0.)])
def test_invalid_beta_operands_refuse(bad):
    with pytest.raises(Refusal):_log_beta_binary64_operands(*bad)

@pytest.mark.parametrize('case',('NONEXISTENT','C06-invalid'))
def test_unknown_source_case_refuse(case):
    with pytest.raises(Refusal):source_check(ROOT,case)
