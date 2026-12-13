"""D24BM bounded executable rounding audit: tests and explicit refusals."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
import json, math, shutil, copy
import pytest
from ffbbp.d24bm_executable_rounding_audit import (audit,CASES,PINS,Refusal,frac,interval_error,source_evidence)
from tools.verify_d24bm_independent import review

ROOT=Path(__file__).resolve().parents[1]
CERTS=ROOT/'evidence/d24bm_rounding'

@pytest.fixture(scope='module')
def issued():
    return {c:json.loads((CERTS/f'{c}.D24BM_CERT.json').read_bytes()) for c in CASES}

@pytest.fixture(scope='module')
def accepted():
    return {c:json.loads((CERTS/f'{c}.INDEPENDENT_REVIEW.json').read_bytes()) for c in CASES}

@pytest.mark.parametrize('case',CASES)
def test_producer_deterministic_cert(case,issued):
    assert audit(ROOT,case)==issued[case]

@pytest.mark.parametrize('case',CASES)
def test_readonly_reviewer_deterministic(case,accepted):
    assert review(ROOT,case,CERTS)==accepted[case]

@pytest.mark.parametrize('case',CASES)
def test_ancestor_identity_is_exact(case):
    p,r,h=source_evidence(ROOT,case)
    assert p['case']==r['case']==h['case_id']==case

@pytest.mark.parametrize('case',CASES)
def test_rounding_claim_boundaries(case,issued):
    q=issued[case]
    assert q['new_Wfree_count_TV_certificate'] is False
    assert q['full_executable_instruction_DAG_certified'] is False
    assert q['full_survivor_or_multi_origin_complete_history_error_transport_certified'] is False
    assert q['original_B001_B068_new_full_acceptances']==0
    assert q['prior_D24BL_Wfree_count_TV_bound_unchanged']==PINS[case]['bound']
    assert q['input_binary64_minus_target_one_third_exact']=='-1/54043195528445952'

@pytest.mark.parametrize('case',CASES)
def test_exponent_probes_unique_full(case,issued):
    q=issued[case];assert q['exp_probes_count']==12
    assert len(set(x['argument_hex'] for x in q['local_math_exp_probes']))==12

@pytest.mark.parametrize('case',CASES)
def test_paths_full_cross(case,issued):
    assert len(issued[case]['local_original_survivor_paths'])==16
    assert {tuple(e[k] for k in ('f0','f1','site0','site1')) for e in issued[case]['local_original_survivor_paths']}=={
        (a,b,c,d) for a in range(2) for b in range(2) for c in range(2) for d in range(2)}

@pytest.mark.parametrize('case,idx',[(c,i) for c in CASES for i in range(16)])
def test_every_path_rational_error_budget(case,idx,issued,accepted):
    x=issued[case]['local_original_survivor_paths'][idx]
    lo,hi=map(F,(x['real_lower_exact'],x['real_upper_exact']))
    native=float.fromhex(x['native_float_hex'])
    lower,upper,rel=interval_error(native,lo,hi)
    assert lower==F(x['original_source_binary64_minus_exact_target_abs_min'])
    assert upper==F(x['original_source_binary64_minus_exact_target_abs_max'])
    assert rel==F(x['relative_abs_max_exact'])
    assert F(x['independent_reference_abs_max'])<=upper
    assert float(rel)<2e-15

@pytest.mark.parametrize('case,idx',[(c,i) for c in CASES for i in range(12)])
def test_every_exp_dyadic_input_enclosure(case,idx,issued):
    x=issued[case]['local_math_exp_probes'][idx]
    native=float.fromhex(x['native_exp_hex']);arg=float.fromhex(x['argument_hex'])
    assert math.exp(arg).hex()==native.hex()
    lo,hi=map(F,(x['exact_real_exp_lower'],x['exact_real_exp_upper']))
    _,up,rel=interval_error(native,lo,hi)
    assert up==F(x['absolute_error_upper'])
    assert rel==F(x['relative_error_upper'])
    assert F(x['error_upper_ulps'])==up/F.from_float(math.ulp(native))
    assert F(x['error_upper_ulps'])<F(1,2)  # local, measured rigorous interval only

@pytest.mark.parametrize('case',CASES)
def test_parent_file_tamper_rejected(case,tmp_path):
    for suffix,filename in [('bj_cert','D24BJ_CERT'),('bj_review','INDEPENDENT_REVIEW')]:
        src=ROOT/f'evidence/d24bj_survivor_origin/{case}.{filename}.json'
        dst=tmp_path/src.relative_to(ROOT);dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(src.read_bytes())
    src=ROOT/f'evidence/d24bl_full_history/{case}.D24BL_CERT.json'
    dst=tmp_path/src.relative_to(ROOT);dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(src.read_bytes())
    with open(dst,'ab') as f:f.write(b' ')
    with pytest.raises(Refusal):source_evidence(tmp_path,case)

@pytest.mark.parametrize('field,value',[
    ('new_Wfree_count_TV_certificate',True),
    ('original_B001_B068_new_full_acceptances',1),
    ('full_executable_instruction_DAG_certified',True),
    ('real_source_authority_or_operational_claim',True),
])
def test_forged_claims_rejected(tmp_path,issued,field,value):
    name=CASES[0];bad=copy.deepcopy(issued[name]);bad[field]=value
    (tmp_path/f'{name}.D24BM_CERT.json').write_text(json.dumps(bad))
    with pytest.raises(Refusal):review(ROOT,name,tmp_path)

def test_forged_native_float_hex_rejected(tmp_path,issued):
    name=CASES[0];bad=copy.deepcopy(issued[name]);old=bad['local_original_survivor_paths'][0]
    x=float.fromhex(old['native_float_hex']);old['native_float_hex']=math.nextafter(x,math.inf).hex()
    (tmp_path/f'{name}.D24BM_CERT.json').write_text(json.dumps(bad))
    with pytest.raises(Refusal):review(ROOT,name,tmp_path)

def test_forged_absolute_error_rejected(tmp_path,issued):
    name=CASES[0];bad=copy.deepcopy(issued[name]);bad['local_original_survivor_paths'][0]['original_source_binary64_minus_exact_target_abs_max']='0'
    (tmp_path/f'{name}.D24BM_CERT.json').write_text(json.dumps(bad))
    with pytest.raises(Refusal):review(ROOT,name,tmp_path)

def test_forged_exp_bound_rejected(tmp_path,issued):
    name=CASES[0];bad=copy.deepcopy(issued[name]);bad['local_math_exp_probes'][1]['exact_real_exp_lower']='999'
    (tmp_path/f'{name}.D24BM_CERT.json').write_text(json.dumps(bad))
    with pytest.raises(Refusal):review(ROOT,name,tmp_path)

def test_dropped_exp_probe_rejected(tmp_path,issued):
    name=CASES[0];bad=copy.deepcopy(issued[name]);bad['local_math_exp_probes'].pop()
    (tmp_path/f'{name}.D24BM_CERT.json').write_text(json.dumps(bad))
    with pytest.raises(Refusal):review(ROOT,name,tmp_path)

def test_wrong_history_ten_histories_bound_rejected(tmp_path,issued):
    name=CASES[0];bad=copy.deepcopy(issued[name]);bad['prior_D24BL_Wfree_count_TV_bound_unchanged']='0.001'
    (tmp_path/f'{name}.D24BM_CERT.json').write_text(json.dumps(bad))
    with pytest.raises(Refusal):review(ROOT,name,tmp_path)

def test_invalid_error_interval_refused():
    with pytest.raises(Refusal):interval_error(float('nan'),F(1),F(2))
    with pytest.raises(Refusal):interval_error(1.,F(-1),F(2))
    with pytest.raises(Refusal):interval_error(1.,F(3),F(2))
