"""D24BT Phase3 scoped tests; original history cannot be promoted."""
from __future__ import annotations
from fractions import Fraction as Q
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
import hashlib,json,math
import pytest
from ffbbp.d24bt_phase3_controlled_logbeta import (
  Refusal,log_positive,log_gamma_positive,logbeta_interval,
  outward_binary64,uniform_width_certificate,check_owner)
from ffbbp.d24bt_phase3_case_witnesses import CASES,certificate,serialize

ROOT=Path(__file__).resolve().parent.parent


def _reviewer():
    path=ROOT/'tools/verify_d24bt_phase3_independent.py'
    spec=spec_from_file_location('d24bt_phase3_independent_audit',path)
    mod=module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

@pytest.mark.parametrize('case',CASES)
def test_exact_evidence_regenerated(case):
    p=ROOT/'evidence/d24bt_phase3'/f'{case}.D24BT_PHASE3_CERT.json'
    assert serialize(certificate(ROOT,case))==p.read_bytes()

@pytest.mark.parametrize('case',CASES)
def test_separate_reviewer_regenerated(case):
    checker=_reviewer()
    p=ROOT/'evidence/d24bt_phase3'/f'{case}.D24BT_PHASE3_CERT.json'
    r=ROOT/'evidence/d24bt_phase3'/f'{case}.D24BT_PHASE3_INDEPENDENT_REVIEW.json'
    expect=json.dumps(checker.review(ROOT,case,p),indent=2,sort_keys=True)+'\n'
    assert expect.encode()==r.read_bytes()


def test_analytical_uniform_width_guarantee():
    w=uniform_width_certificate()
    assert Q(0)<w['logbeta_width_upper']<Q(1,2**100)
    assert Q(0)<w['gamma_width_upper']<Q(1,2**100)
    assert w['declared_logbeta_width_cap']==Q(1,2**100)

@pytest.mark.parametrize('q',[
    Q(2),Q(5,2),Q(13),Q(16),Q(23,8),Q.from_float(10.1),
])
def test_gamma_intervals_cover_native_samples_without_claim_of_native_uniformity(q):
    lo,hi=log_gamma_positive(q)
    assert lo<hi and hi-lo<uniform_width_certificate()['gamma_width_upper']
    # Sampling is a gross sanity check only; not native gamma error certification.
    observed=Q.from_float(math.lgamma(float(q)))
    assert abs(observed-(lo+hi)/2)<Q(1,10**10)

@pytest.mark.parametrize('v',[
    math.nextafter(0.0,math.inf),0.1,0.25,0.5,
    math.nextafter(1.0,0.0),
])
def test_log_edges_allow_subnormal_and_nextbelow_one(v):
    x=Q.from_float(v)
    for p in (x,1-x):
        lo,hi=log_positive(p)
        assert lo<=hi
        assert abs(Q.from_float(math.log(float(p)))-(lo+hi)/2)<Q(1,10**10)

@pytest.mark.parametrize('x,a,b',[
    (0.1,2.0,3.0),
    (0.5,2.5,9.0),
    (math.nextafter(0.0,math.inf),2.0,11.0),
    (math.nextafter(1.0,0.0),8.0,4.5),
])
def test_controlled_binary64_brackets(x,a,b):
    lo,hi=logbeta_interval(x,a,b)
    a64,b64=outward_binary64(lo,hi)
    assert Q.from_float(a64)<=lo<hi<=Q.from_float(b64)
    assert hi-lo<Q(1,2**100)

@pytest.mark.parametrize('x,a,b',[
    (0.0,2.0,2.0),(1.0,2.0,2.0),
    (float('nan'),2.0,2.0),(float('inf'),2.0,2.0),
    (0.5,1.9,2.0),(0.5,2.0,15.0),(0.5,0.2,2.0),
    (0.5,True,2.0),(0.5,2.0,float('nan')),
])
def test_invalid_density_input_refused(x,a,b):
    with pytest.raises((Refusal,TypeError,ValueError)):
        logbeta_interval(x,a,b)

@pytest.mark.parametrize('invalid',[-1,0,Q(1,2**1075),Q(2**129)])
def test_invalid_log_input_refused(invalid):
    with pytest.raises(Refusal):log_positive(invalid)


def test_invalid_gamma_input_refused():
    with pytest.raises(Refusal):log_gamma_positive(Q(17))
    with pytest.raises(Refusal):log_gamma_positive(Q(1))


def test_mutated_original_source_refused(tmp_path):
    p=tmp_path/'ffbbp';p.mkdir()
    (p/'continuous_influence.py').write_bytes((ROOT/'ffbbp/continuous_influence.py').read_bytes()+b'# altered\n')
    with pytest.raises(Refusal):check_owner(tmp_path)


def test_unsupported_original_case_refused():
    with pytest.raises(Refusal):certificate(ROOT,'C07_B1_active_empty')

@pytest.mark.parametrize('mutation',[
    ('claim','FULL_NATIVE_VERIFIED'),
    ('classification','PUBLIC'),
    ('source_native_original_history_gate','PASS'),
    ('original_B001_B068_new_full_acceptances',1),
    ('source_native_math_lgamma_log_log1p_rounding_qualified',True),
    ('source_native_inverse_Beta_quantiles_qualified',True),
    ('source_native_exp_spatial_Janossy_and_fsum_qualified',True),
    ('source_native_full_history_rounding_error_bound_proved',True),
    ('original_error_floor_and_all_history_recomposed',True),
    ('real_data_or_operational_authority',True),
    ('proved_uniform_logbeta_width_cap_exact','0'),
])
def test_separate_checker_refuses_unsupported_promotion(tmp_path,mutation):
    checker=_reviewer()
    case=CASES[0]
    obj=json.loads((ROOT/'evidence/d24bt_phase3'/f'{case}.D24BT_PHASE3_CERT.json').read_bytes())
    obj[mutation[0]]=mutation[1]
    p=tmp_path/'forgery.json';p.write_text(json.dumps(obj))
    with pytest.raises(checker.Reject):checker.review(ROOT,case,p)

@pytest.mark.parametrize('mutation',[
    ('selected_axis_samples',11),('dyadic_interval_denominator_power',128),
])
def test_separate_checker_refuses_malformed_numerics(tmp_path,mutation):
    checker=_reviewer();case=CASES[1]
    obj=json.loads((ROOT/'evidence/d24bt_phase3'/f'{case}.D24BT_PHASE3_CERT.json').read_bytes())
    obj[mutation[0]]=mutation[1]
    p=tmp_path/'forgery.json';p.write_text(json.dumps(obj))
    with pytest.raises(checker.Reject):checker.review(ROOT,case,p)


def test_source_bitwise_unchanged_and_private():
    assert check_owner(ROOT)=='ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc'
    obj=json.loads((ROOT/'evidence/d24bt_phase3'/f'{CASES[0]}.D24BT_PHASE3_CERT.json').read_bytes())
    assert obj['source_native_original_history_gate']=='NUMERIC_INCONCLUSIVE'
    assert not obj['source_native_full_history_rounding_error_bound_proved']
