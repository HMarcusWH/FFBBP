"""S7-D stratified frozen synthetic horizon study custody and negative outcomes."""
import importlib.util
import hashlib
import json
from pathlib import Path
import shutil
import pytest

ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/'evidence'/'e7_s7_d_frozen_horizon'


def load(name):return json.loads((EVID/name).read_text())

def sha(name):return hashlib.sha256((EVID/name).read_bytes()).hexdigest()

@pytest.fixture(scope='module')
def study():
    spec=importlib.util.spec_from_file_location('frozen_e7_d_study',ROOT/'scripts'/'e7_s7_d_study.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def test_freeze_before_cohort_source_hashes(study):
    lock=study.protocol(EVID)
    assert lock['study']['horizons']==[8,16]
    assert lock['study']['cases_per_family_horizon']==16
    assert lock['study']['decision_threshold']==.85
    assert len(lock['source_hashes'])==8


def test_source_sealed_public_vs_truth_separately():
    public=load('PUBLIC_OBSERVATIONS.json');oracle=load('ORACLE_SCORING_ONLY.json')
    assert len(public)==len(oracle)==224
    assert [p['case_id'] for p in public]==[o['case_id'] for o in oracle]
    assert all(set(p)=={'case_id','horizon','observations'} for p in public)
    assert all('oracle' not in json.dumps(p).lower() and 'true_family' not in json.dumps(p).lower() for p in public)
    assert all(o['truth']['true_family'] for o in oracle)


def test_no_case_ids_expose_true_mechanism():
    assert all(x['case_id'].startswith('case_') for x in load('PUBLIC_OBSERVATIONS.json'))


def test_hashes_sealed_and_partitions_exact():
    gen=load('GENERATION_RECEIPT.json');seal=load('INFERENCE_SEAL.json')
    assert gen['public_sha256']==sha('PUBLIC_OBSERVATIONS.json')
    assert gen['oracle_sha256']==sha('ORACLE_SCORING_ONLY.json')
    assert seal['inference_sha256']==sha('SEALED_INFERENCE.json')
    assert seal['observations_sha256']==sha('PUBLIC_OBSERVATIONS.json')
    assert seal['oracle_opened_by_inference'] is False


def test_selection_and_heldout_no_IID_certification():
    result=load('SEALED_SYNTHETIC_HORIZON_SCORE.json')
    assert result['positive_world_denominators_FIXED_QUOTA_NOT_IID_RISK_CERT']
    assert result['no_horizon_or_threshold_retraining']
    assert result['no_ood_sensitivity_guarantee']
    assert result['claim']=='SOFT_ONLY'


def test_two_horizon_denominators_and_unfavorable_results():
    result=load('SEALED_SYNTHETIC_HORIZON_SCORE.json')['by_horizon']
    assert result['8']['cases']==result['16']['cases']==112
    assert result['8']['positive']==result['16']['positive']==32
    assert result['8']['nonfield']==result['16']['nonfield']==80
    assert (result['8']['tp'],result['8']['fp'],result['8']['definite'],result['8']['wrong_definite'])==(1,1,29,3)
    assert (result['16']['tp'],result['16']['fp'],result['16']['definite'],result['16']['wrong_definite'])==(4,0,46,2)


def test_stratification_is_not_external_iid(study):
    score=load('SEALED_SYNTHETIC_HORIZON_SCORE.json')
    for horizon in ('8','16'):
        for name,record in score['by_horizon'][horizon]['by_family'].items():
            assert record['n']==16
    assert study.N_PER_FAMILY==16


def test_repeat_generate_refuses_new_cohort(study):
    with pytest.raises(RuntimeError,match='never regenerate'):
        study.generate(EVID)


def test_observation_tamper_before_inference_refused(study,tmp_path):
    for name in ('FROZEN_PROTOCOL.json','GENERATION_RECEIPT.json','PUBLIC_OBSERVATIONS.json'):
        shutil.copyfile(EVID/name,tmp_path/name)
    with (tmp_path/'PUBLIC_OBSERVATIONS.json').open('ab') as f:f.write(b' ')
    with pytest.raises(RuntimeError,match='observations changed'):
        study.infer(tmp_path)


def test_inference_tamper_before_scoring_refused(study,tmp_path):
    for name in ('FROZEN_PROTOCOL.json','GENERATION_RECEIPT.json','PUBLIC_OBSERVATIONS.json','ORACLE_SCORING_ONLY.json',
                 'SEALED_INFERENCE.json','INFERENCE_SEAL.json'):
        shutil.copyfile(EVID/name,tmp_path/name)
    with (tmp_path/'SEALED_INFERENCE.json').open('ab') as f:f.write(b' ')
    with pytest.raises(RuntimeError,match='inference modified'):
        study.score(tmp_path)


def test_protocol_lock_fails_closed_on_schema_change(study,tmp_path):
    x=load('FROZEN_PROTOCOL.json');x['study']['decision_threshold']=.8
    (tmp_path/'FROZEN_PROTOCOL.json').write_text(json.dumps(x))
    with pytest.raises(RuntimeError,match='settings not frozen'):
        study.protocol(tmp_path)
