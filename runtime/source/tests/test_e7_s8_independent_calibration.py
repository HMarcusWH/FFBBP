"""S8 independent calibration-support falsifier tests (synthetic, not real sensors)."""
from __future__ import annotations
import copy,json,math,subprocess,sys
from pathlib import Path
import pytest
from scipy.stats import binom
from ffbbp.common import Refusal
from ffbbp.e7_s8_independent_calibration import (
    SCHEMA, Q_MIN, upper_cp, audit_calibration, compare_s8)
from ffbbp.e7_mechanism_reference import default_bank,sha
from ffbbp.e7_s5_reference_integrity import compare_s5

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture
def records():
    return [{'epoch':t,'channels':[None,None],
             'physical_probes':[None,None],'environment_probe':None,
             'calibration_checks':{'physical_probe':[None,None], 'environment_probe':[None,None]},
             'reference_audits':{'physical_probe':[None,None],'environment_probe':[None,None]}}
            for t in range(2)]

def cal(records,k=4000,n=8000):
    return {'schema':SCHEMA,'mode':'SIMULATED_SEPARATE_KNOWN_STIMULUS',
        'observations_sha256':sha(records), 'calibration_source_id':'separate-standard-device',
        'observation_sensor_ids':{'physical_probe':'probe-sensor-A',
                                  'environment_probe':'environment-sensor-B'},
        'design':{'known_true_stimulus_independently_declared':True,
                  'fixed_trial_schedule':True,'iid_within_epoch_blocks_declared':True,
                  'constant_gain_within_epoch_block_declared':True,
                  'calibration_selection_known':True},
        'blocks':[{'epoch':t,'sensor':s,'correct':k,'trials':n}
                  for t in range(len(records)) for s in ('physical_probe','environment_probe')]}

def test_minimal_qmin_matches_declared_S5_gain():
    assert Q_MIN['physical_probe']==pytest.approx(1/(1+math.exp(-.15)))
    assert Q_MIN['environment_probe']==pytest.approx(1/(1+math.exp(-.12)))

def test_cp_numerical_tail_identity():
    for k,n,alpha in ((4000,8000,.0125),(5000,8000,.05/8),(0,5000,.01),(90,100,.1)):
        u=upper_cp(k,n,alpha)
        assert binom.cdf(k,n,u)==pytest.approx(alpha,abs=1e-8)

def test_cp_invalid_rejected():
    for k,n,a in ((-1,100,.01),(101,100,.01),(1,0,.01),(True,100,.01),
                  (2,100,0),(2,100,1),(2,100,float('nan'))):
        with pytest.raises(Refusal):upper_cp(k,n,a)

def test_missing_calibration_does_not_assume_reliability(records):
    x=audit_calibration(records,None)
    assert x['status']=='ABSTAIN_NO_INDEPENDENT_CALIBRATION'
    assert not x['sensor_in_support_certified']

def test_synthetic_weak_gain_outside_support_flagged(records):
    x=audit_calibration(records,cal(records))
    assert x['status']=='ABSTAIN_BELOW_SUPPORTED_CALIBRATION'
    assert len(x['out_of_support_blocks'])==4
    assert x['cp_familywise_nominal_alpha']==.05
    assert all(y['cp_upper']<y['s5_minimum_success'] for y in x['blocks'])
    assert not x['external_authenticity_certified']

def test_strong_gain_not_rejected_is_not_certificate(records):
    x=audit_calibration(records,cal(records,k=6000))
    assert x['status']=='NOT_REJECTED_CONDITIONAL'
    assert not x['sensor_in_support_certified']
    assert x['passing_does_not_certify_correct_gain']

def test_boundary_gain_can_be_not_rejected(records):
    x=audit_calibration(records,cal(records,k=4300))
    assert x['status']=='NOT_REJECTED_CONDITIONAL'

def test_missing_time_block_abstains(records):
    a=cal(records);a['blocks'].pop()
    x=audit_calibration(records,a)
    assert x['status']=='ABSTAIN_CALIBRATION_TIME_COVERAGE'

def test_small_blocks_abstain_not_support(records):
    x=audit_calibration(records,cal(records,k=500,n=900))
    assert x['status']=='ABSTAIN_CALIBRATION_SAMPLE_TOO_SMALL'

def test_unsupported_independence_or_selection_abstains(records):
    a=cal(records);a['design']['calibration_selection_known']=False
    x=audit_calibration(records,a)
    assert x['status']=='ABSTAIN_UNSUPPORTED_CALIBRATION_ASSUMPTIONS'

def test_no_instrument_self_certification(records):
    a=cal(records);a['calibration_source_id']='probe-sensor-A'
    with pytest.raises(Refusal,match='source must differ'):
        audit_calibration(records,a)

def test_oracle_injection_refused(records):
    a=cal(records);a['oracle_family']='physical_field'
    with pytest.raises(Refusal,match='strict'):
        audit_calibration(records,a)

def test_source_digest_mismatch_refused(records):
    a=cal(records);a['observations_sha256']='0'*64
    with pytest.raises(Refusal,match='digest mismatch'):
        audit_calibration(records,a)

def test_duplicate_epoch_block_refused(records):
    a=cal(records);a['blocks'][1]=dict(a['blocks'][0])
    with pytest.raises(Refusal,match='duplicate'):
        audit_calibration(records,a)

def test_bad_counts_and_types_refused(records):
    for change in ({'correct':9000},{'correct':-1},{'correct':False},{'trials':8001.3}):
        a=cal(records);a['blocks'][0].update(change)
        with pytest.raises(Refusal):audit_calibration(records,a)

def test_unmodified_posterior_and_abstention(records):
    old=compare_s5(records)
    o=compare_s8(records,cal(records,k=4000))
    assert o['physical_field_class_probability']==old['physical_field_class_probability']
    assert o['s8_conditional_decision']=='ABSTAIN_BELOW_SUPPORTED_CALIBRATION'
    assert o['claim']=='SOFT_ONLY'
    assert o['E3G_Gaussian_mechanism_claim']=='NOT_QUALIFIED'

def test_full_calibration_does_not_change_original_s6_decision(records):
    o=compare_s8(records,cal(records,k=6000))
    assert o['s8_conditional_decision']==o['unmodified_s6_decision']
    assert o['calibration']['status']=='NOT_REJECTED_CONDITIONAL'

def test_declared_external_still_unverified(records):
    a=cal(records,k=6000);a['mode']='DECLARED_EXTERNAL_UNVERIFIED'
    o=compare_s8(records,a)
    assert not o['calibration']['external_authenticity_certified']
    assert o['no_real_sensor_certification']

def test_invalid_policy_rejected(records):
    with pytest.raises(Refusal):compare_s8(records,cal(records),candidate_id='BAD_CANDIDATE')

def test_cli_rejects_oracle_and_outputs_only_observed_fields(records,tmp_path):
    path=tmp_path/'obs.json';path.write_text(json.dumps(records))
    calfile=tmp_path/'cal.json';calfile.write_text(json.dumps(cal(records)))
    out=tmp_path/'result.json'
    p=subprocess.run([sys.executable,'-m','ffbbp','e7-s8-calibration-support',
            '--observations-json',str(path),'--independent-calibration-json',str(calfile),
            '--out',str(out)],cwd=ROOT,capture_output=True,text=True)
    assert p.returncode==0,p.stderr
    data=json.loads(out.read_text())
    assert data['s8_conditional_decision']=='ABSTAIN_BELOW_SUPPORTED_CALIBRATION'
    assert 'oracle' not in data
    poison=copy.deepcopy(cal(records));poison['true_family']='physical_field'
    calfile.write_text(json.dumps(poison))
    p=subprocess.run([sys.executable,'-m','ffbbp','e7-s8-calibration-support',
            '--observations-json',str(path),'--independent-calibration-json',str(calfile),
            '--out',str(out)],cwd=ROOT,capture_output=True,text=True)
    assert p.returncode!=0
