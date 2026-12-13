"""Native exponent finite-q2 conditional source certificate and refusals."""
import json
from pathlib import Path
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_native_exp15 import produce,preflight,w_closure,rational_exp,serialize
from tools.verify_b017_native_exp15_independent import check,exp_independent

ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/b017_native_exp15/NATIVE_EXP15_RATE_ENCLOSURE.json'
REVIEW=ROOT/'evidence/b017_native_exp15/NATIVE_EXP15_INDEPENDENT_REVIEW.json'

@pytest.fixture(scope='module')
def cert():return produce(ROOT)

def test_parent_source_lock_and_both_cases(cert):
    assert cert['claim']=='SOFT_ONLY'
    assert cert['finite_q2_first_world_count']==1058
    assert cert['distinct_q2_initial_weight_pairs']==4
    assert cert['distinct_q2_survivor_weight_pairs']==16
    assert cert['distinct_q2_combined_weight_pairs']==20
    assert cert['field_site_extent_sensor_w_crossproduct_count']==320
    assert cert['full_original_native_runtime_error_certified'] is False

def test_all_rows_have_proved_rational_rate_enclosure(cert):
    for row in cert['rows']:
        lo,hi=F(row['exact_real_return_rate_lower']),F(row['exact_real_return_rate_upper'])
        observed=F.from_float(float.fromhex(row['source_issued_target_rate_hex']))
        assert lo<=hi
        assert F(row['source_rate_absolute_error_upper'])==max(abs(observed-lo),abs(observed-hi))

def test_bound_magnitude_and_no_continuum_promotion(cert):
    assert F(0)<F(cert['max_complete_gaussian_field_rate_abs_error_upper'])<F(3,10**16)
    assert F(0)<F(cert['max_complete_gaussian_field_rate_relative_error_upper'])<F(2,10**16)
    assert 'BETAINCINV_NODE_INPUT_ERROR' in cert['unqualified']
    assert cert['terminal_count_tv_phase14_unmodified'] is True

def test_replay_byte_identical_to_frozen_release(cert):
    assert serialize(cert)==CERT.read_bytes()

def test_independent_MPFR_reviewer_recomputes_finite_universe():
    x=check(ROOT,CERT)
    d=json.loads(REVIEW.read_text())
    assert x==d
    assert x['directed_MPFR_exp_crosschecks']==320
    assert x['result']=='PASS_SCOPED_ONLY' and x['full_native_error_certified'] is False

@pytest.mark.parametrize('arg',[F(0),F(1,8),F(-1,8),F(1),F(-2)])
def test_taylor_two_independent_rational_exp_enclosures_agree(arg):
    a,b=rational_exp(arg)
    c,d=exp_independent(arg)
    assert max(a,c)<=min(b,d)
    assert a>0 and b>=a

def test_bad_original_source_hash_refused(tmp_path):
    p=tmp_path/'ffbbp/gaussian_group_bridge.py'
    p.parent.mkdir(parents=True)
    p.write_text('forged')
    with pytest.raises(Refusal):preflight(tmp_path)

def test_unsupported_exp_domain_refused():
    with pytest.raises(Refusal):rational_exp(F(7))

def test_invalid_claim_refused(tmp_path):
    d=json.loads(CERT.read_text());d['claim']='OPERATIONAL'
    p=tmp_path/'claim.json';p.write_bytes(serialize(d))
    with pytest.raises(Refusal):check(ROOT,p)

def test_omitted_source_rate_refused(tmp_path):
    d=json.loads(CERT.read_text());d['rows'].pop()
    p=tmp_path/'rows.json';p.write_bytes(serialize(d))
    with pytest.raises(Refusal):check(ROOT,p)

def test_forged_small_error_bound_refused(tmp_path):
    d=json.loads(CERT.read_text());d['rows'][0]['source_rate_absolute_error_upper']='0'
    p=tmp_path/'error.json';p.write_bytes(serialize(d))
    with pytest.raises(Refusal):check(ROOT,p)

def test_artificial_beta_node_refused(tmp_path):
    d=json.loads(CERT.read_text());d['rows'][0]['w_hex']=['0x1.0000000000000p-1','0x1.0000000000000p-1']
    p=tmp_path/'W.json';p.write_bytes(serialize(d))
    with pytest.raises(Refusal):check(ROOT,p)

def test_duplicate_record_refused(tmp_path):
    d=json.loads(CERT.read_text());d['rows'][0]=dict(d['rows'][1])
    p=tmp_path/'dupe.json';p.write_bytes(serialize(d))
    with pytest.raises(Refusal):check(ROOT,p)

def test_unsupported_promotion_flag_refused(tmp_path):
    d=json.loads(CERT.read_text());d['full_original_native_runtime_error_certified']=True
    p=tmp_path/'promote.json';p.write_bytes(serialize(d))
    with pytest.raises(Refusal):check(ROOT,p)
