"""S8C adversarial tests: negative detection and strict epistemic boundaries."""
import base64,copy,hashlib,json,subprocess,sys
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_s8_c_dependency_drift import audit_s8c,compare_s8c,two_sided_conditional_fisher
from scripts.e7_s8_c_synthetic_generator import synthetic_case
ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def cases():
    return {name:synthetic_case('FOCUSED_'+name,name) for name in (
       'INDEPENDENT_COMPLETE','CORRELATED_WITNESS','WITHIN_EPOCH_DRIFT',
       'MISSING_WITNESS','TAMPERED_WITNESS_SIGNATURE','SIGNED_COLLUDING_FALSE',
       'SELECTED_OUTCOME_MISSING')}

def run(case):
    return audit_s8c(case['records'],case['signed_source'],case['source_trust'],case['signed_witness'],case['witness_trust'])

def test_valid_conditional_no_promotion(cases):
    y=run(cases['INDEPENDENT_COMPLETE'][0]);assert y['status']=='NOT_REJECTED_CONDITIONAL'
    assert y['tests']==24 and y['correlation_flags']==y['drift_flags']==0
    assert not y['physical_truth_certified'] and not y['real_witness_independence_certified']
    z=compare_s8c(**{'records':cases['INDEPENDENT_COMPLETE'][0]['records'],
       'dossier':cases['INDEPENDENT_COMPLETE'][0]['signed_source'],
       'trust':cases['INDEPENDENT_COMPLETE'][0]['source_trust'],
       'witness':cases['INDEPENDENT_COMPLETE'][0]['signed_witness'],
       'witness_trust':cases['INDEPENDENT_COMPLETE'][0]['witness_trust']})
    assert z['claim']=='SOFT_ONLY' and not z['field_detection_improved']

def test_dependence_is_falsified(cases):
    y=run(cases['CORRELATED_WITNESS'][0]);assert y['correlation_flags']>0
    assert y['status'].startswith('ABSTAIN_')

def test_within_epoch_drift_is_falsified(cases):
    y=run(cases['WITHIN_EPOCH_DRIFT'][0]);assert y['drift_flags']>0
    assert y['status'].startswith('ABSTAIN_')

def test_missing_witness_fails_closed(cases):
    y=run(cases['MISSING_WITNESS'][0]);assert y['status']=='ABSTAIN_UNSUPPORTED_PAIRED_COVERAGE'
    x=copy.deepcopy(cases['INDEPENDENT_COMPLETE'][0]);x['signed_witness']=None
    assert run(x)['status']=='ABSTAIN_MISSING_PINNED_WITNESS'

def test_tampered_witness_never_passes(cases):
    with pytest.raises(Refusal,match='signature'):
        run(cases['TAMPERED_WITNESS_SIGNATURE'][0])

def test_signed_false_collusion_is_not_certified(cases):
    c,truth=cases['SIGNED_COLLUDING_FALSE']
    y=run(c);assert y['status']=='NOT_REJECTED_CONDITIONAL'
    assert truth['actual_sensor_correctness']=='0.4_FAKE_RECORD_ORACLE_ONLY'
    assert y['physical_truth_certified'] is False

def test_upstream_selected_missing_never_admitted(cases):
    y=run(cases['SELECTED_OUTCOME_MISSING'][0]);assert y['status']=='ABSTAIN_S8B_SOURCE_NOT_ADMITTED'
    assert y['source_reason']=='ABSTAIN_MISSING_OR_SELECTED_CALIBRATION_TRIALS'

def test_wrong_witness_root_refused(cases):
    c=copy.deepcopy(cases['INDEPENDENT_COMPLETE'][0]);c['witness_trust']['s8b_trust_sha256']='0'*64
    with pytest.raises(Refusal,match='bind'):run(c)

def test_no_signer_role_reuse(cases):
    c=copy.deepcopy(cases['INDEPENDENT_COMPLETE'][0]);c['witness_trust']['witness_public_key_hex']=c['source_trust']['roles']['collector']['public_key_hex']
    with pytest.raises(Refusal,match='reuse'):run(c)

def test_bad_witness_digest_refused(cases):
    c=copy.deepcopy(cases['INDEPENDENT_COMPLETE'][0]);c['signed_witness']['captures_sha256']='0'*64
    with pytest.raises(Refusal,match='digest'):run(c)

def test_bad_witness_declared_flags_refuse_or_abstain(cases):
    c=copy.deepcopy(cases['INDEPENDENT_COMPLETE'][0]);c['signed_witness']['design']['independent_physical_witness_declared']=False
    with pytest.raises(Refusal,match='signature'):run(c)

def test_malformed_payload_refused(cases):
    c=copy.deepcopy(cases['INDEPENDENT_COMPLETE'][0]);c['signed_witness']['oracle_truth']='secret'
    with pytest.raises(Refusal,match='strict'):run(c)

def test_exact_contingency_boundaries():
    assert two_sided_conditional_fisher(20,10,10,5)==1
    assert two_sided_conditional_fisher(100,50,50,50)<1e-10
    with pytest.raises(Refusal):two_sided_conditional_fisher(20,3,4,10)

def test_missing_paired_block_refused(cases):
    c=copy.deepcopy(cases['INDEPENDENT_COMPLETE'][0]);c['signed_witness']['blocks'].pop()
    with pytest.raises(Refusal,match='signature'):run(c)

def test_paired_test_rate_is_bonferroni_correct(cases):
    y=run(cases['INDEPENDENT_COMPLETE'][0]);assert y['per_test_alpha']==.05/24
    assert 24==len(y['witness_diagnostics'])
    assert {d['kind'] for d in y['witness_diagnostics']}=={'PAIR_CONDITIONAL_INDEPENDENCE','HALF_EPOCH_STABILITY'}

def test_no_source_even_with_witness(cases):
    c=copy.deepcopy(cases['INDEPENDENT_COMPLETE'][0]);c['signed_source']=None
    assert run(c)['status']=='ABSTAIN_S8B_SOURCE_NOT_ADMITTED'

def test_trial_mask_fixed_no_negative_promotion(cases):
    c=copy.deepcopy(cases['INDEPENDENT_COMPLETE'][0])
    c['signed_witness']['blocks'][0]['observed_b64']='AA'+c['signed_witness']['blocks'][0]['observed_b64'][2:]
    with pytest.raises(Refusal,match='signature'):run(c)

def test_cli_roundtrip(cases,tmp_path):
    c=cases['INDEPENDENT_COMPLETE'][0]
    args=[]
    for name,obj in [('observations',c['records']),('signed_source',c['signed_source']),('trust',c['source_trust']),('witness',c['signed_witness']),('witness_trust',c['witness_trust'])]:
        file=tmp_path/(name+'.json');file.write_text(json.dumps(obj));args.extend(['--'+name.replace('_','-')+'-json',str(file)])
    dest=tmp_path/'result.json'
    p=subprocess.run([sys.executable,'-m','ffbbp','e7-s8-dependency-drift',*args,'--out',str(dest)],cwd=ROOT,capture_output=True,text=True,timeout=50)
    assert p.returncode==0,p.stderr
    r=json.loads(dest.read_text());assert r['claim']=='SOFT_ONLY' and r['s8c_diagnostic']['status']=='NOT_REJECTED_CONDITIONAL'

@pytest.mark.parametrize('regime',['INDEPENDENT_COMPLETE','CORRELATED_WITNESS','WITHIN_EPOCH_DRIFT','MISSING_WITNESS','SIGNED_COLLUDING_FALSE','SELECTED_OUTCOME_MISSING'])
def test_each_generated_case_has_no_oracle_in_dossier(cases,regime):
    c,oracle=cases[regime]
    assert 'actual_sensor_correctness' not in json.dumps(c)
    assert oracle['physical_truth_externally_verified'] is False
