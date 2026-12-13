"""D24BN focused scientific/negative tests. Tests never promote global float or TV claims."""
from __future__ import annotations
from fractions import Fraction as Q
from pathlib import Path
from tempfile import TemporaryDirectory
import json,math,shutil
import pytest

from ffbbp.d24bn_multi_origin_float_audit import (
    CASES,CLAIM,Refusal,execute_case,log_call_enclosure,dyadic_outer,sqrt_enclosure,
    make_world,obs_interval,source_pin,err)
from tools.verify_d24bn_independent import check_one,Reject,BOUNDS,SOURCE_SHA,log_reference
from ffbbp.d24bj_survivor_origin_audit import source_inputs

ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/d24bn_multi_origin'

def _obj(case):return json.loads((CERT/f'{case}.D24BN_CERT.json').read_text())

@pytest.mark.parametrize('case',CASES)
def test_case_identity_and_source_pins(case):
    obj=_obj(case)
    assert obj['case']==case and obj['claim']==CLAIM
    assert obj['source_owner_sha256']==SOURCE_SHA==source_pin(ROOT)
    assert obj['frozen_count_TV_upper_unchanged']==BOUNDS[case]
    assert len(obj['original_two_target_one_mark_or_empty_conditional'])==16
    assert len(obj['separate_synthetic_two_mark_conditional'])==16
    assert obj['new_count_TV_certificate'] is False
    assert obj['whole_original_history_integral_certified'] is False

@pytest.mark.parametrize('case',CASES)
def test_independent_certificate_reviewer(case):
    out=check_one(ROOT,CERT,case)
    assert out['independent_two_target_original_cases']==16
    assert out['independent_synthetic_two_return_cases']==16
    assert out['native_source_calls_reproduced'] is True
    assert out['whole_history_rounding_or_TV_certified'] is False

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('world',list(range(16)))
def test_original_observed_2_target_conditionals(case,world):
    o=_obj(case)['original_two_target_one_mark_or_empty_conditional'][world]
    assert o['likelihood_type']=='original' and o['full_integrated_history'] is False
    assert Q(o['real_lower'])>0 and Q(o['real_lower'])<=Q(o['real_upper'])
    val=float.fromhex(o['source_native_binary64_hex'])
    error=max(abs(Q.from_float(val)-Q(o['real_lower'])),abs(Q.from_float(val)-Q(o['real_upper'])))
    assert str(error)==o['combined_native_vs_exactreal_abs_error_upper']
    assert str(error/Q(o['real_lower']))==o['combined_native_vs_exactreal_relative_error_upper']

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('world',list(range(16)))
def test_synthetic_2_target_2_return_conditionals(case,world):
    o=_obj(case)['separate_synthetic_two_mark_conditional'][world]
    assert o['likelihood_type']=='synthetic' and o['full_integrated_history'] is False
    assert Q(o['real_lower'])>0 and Q(o['real_lower'])<=Q(o['real_upper'])
    assert _obj(case)['synthetic_two_mark_not_original_observation'] is True
    assert float.fromhex(o['source_native_binary64_hex'])>0

@pytest.mark.parametrize('case',CASES)
def test_transcendentals_original_binary64_call_inputs(case):
    z=_obj(case)['math_log_log1p_lgamma_native_argument_probes']
    assert {'log','log1p','lgamma'}=={x['function'] for x in z}
    for v in z:
        x=float.fromhex(v['argument_hex']);native=float.fromhex(v['native_result_hex'])
        assert getattr(math,v['function'])(x).hex()==v['native_result_hex']
        independent=log_reference(v['function'],Q.from_float(x))
        lo,hi=Q(v['exact_real_lower']),Q(v['exact_real_upper'])
        assert lo<=independent[0]<=independent[1]<=hi
        error=max(abs(Q.from_float(native)-lo),abs(Q.from_float(native)-hi))
        assert str(error)==v['absolute_error_upper']

@pytest.mark.parametrize('shape',[(5,8),(Q(9,2),8),(13,1),(Q(25,2),1)])
def test_proven_special_gamma_and_logs(shape):
    x=Q(shape[0]);a,b=dyadic_outer(log_call_enclosure('lgamma',x))
    c,d=log_reference('lgamma',x)
    assert a<=c<=d<=b

@pytest.mark.parametrize('x',[Q(1,2),Q(1,4),Q(3,7),Q(8),Q(1,100),Q(100)])
def test_positive_log_brackets(x):
    l,h=dyadic_outer(log_call_enclosure('log',x))
    u,v=log_reference('log',x)
    assert l<=u<=v<=h

@pytest.mark.parametrize('x',[Q(1,4),Q(9,4),Q(7,3),Q(1,100)])
def test_numpy_scalar_sqrt_brackets(x):
    a,b=sqrt_enclosure(x)
    assert a*a<=x<=b*b and a>0

@pytest.mark.parametrize('bad,exc',[('lgamma_bad',Refusal),('logbad',Refusal),('sqrtbad',Refusal)])
def test_bad_transcendental_inputs_refuse(bad,exc):
    if bad=='lgamma_bad':
        with pytest.raises(exc):log_call_enclosure('lgamma',Q(37,10))
    if bad=='logbad':
        with pytest.raises(exc):log_call_enclosure('log',Q(0))
    if bad=='sqrtbad':
        with pytest.raises(exc):sqrt_enclosure(Q(0))

@pytest.mark.parametrize('key,value',[
 ('new_count_TV_certificate',True),('general_python_scipy_libm_instruction_rounding_proved',True),
 ('one_percent_accuracy_certified',True),('external_source_rights_or_operational_authority',True),
 ('full_continuous_vs_atomic_W_TV_small',True),('whole_original_history_integral_certified',True),
 ('synthetic_two_mark_not_original_observation',False),
 ('frozen_count_TV_upper_unchanged','0.01'),('new_original_B001_B068_full_acceptances',1)
])
def test_forged_scope_rejected_before_numerical_work(tmp_path,key,value):
    case=CASES[0];z=_obj(case);z[key]=value
    (tmp_path/f'{case}.D24BN_CERT.json').write_text(json.dumps(z))
    with pytest.raises((Reject,KeyError,ValueError)):
        check_one(ROOT,tmp_path,case)

def test_modified_source_digest_rejected(tmp_path):
    case=CASES[0];z=_obj(case)
    z['source_owner_sha256']['ffbbp/continuous_influence.py']='0'*64
    (tmp_path/f'{case}.D24BN_CERT.json').write_text(json.dumps(z))
    with pytest.raises(Reject):check_one(ROOT,tmp_path,case)

def test_missing_native_probes_rejected(tmp_path):
    case=CASES[0];z=_obj(case)
    z['math_log_log1p_lgamma_native_argument_probes']=[]
    (tmp_path/f'{case}.D24BN_CERT.json').write_text(json.dumps(z))
    with pytest.raises(Reject):check_one(ROOT,tmp_path,case)

def test_wrong_original_vs_synthetic_evidence_rejected(tmp_path):
    case=CASES[1];z=_obj(case)
    z['separate_synthetic_two_mark_conditional'][0]['likelihood_type']='original'
    (tmp_path/f'{case}.D24BN_CERT.json').write_text(json.dumps(z))
    with pytest.raises(Reject):check_one(ROOT,tmp_path,case)

def test_original_frozen_observation_matrices():
    for case in CASES:
        model,pr,epochs=source_inputs(ROOT,case)
        ep=epochs[1]
        rows={o.sensor_id:(ep.status(o.sensor_id),o.marks) for o in ep.epoch.opportunities}
        assert rows['A']==('ACTIVE',())
        if case==CASES[0]:assert rows['B']==('UNAVAILABLE',())
        else:assert rows['B']==('ACTIVE',((-0.25,),))

def test_source_derived_two_entity_world_legal():
    model,_,_=source_inputs(ROOT,CASES[0])
    for f,sa,sb,m in __import__('itertools').product((0,1),repeat=4):
        assert model.validate_world(make_world(f,sa,sb,m)) is None
