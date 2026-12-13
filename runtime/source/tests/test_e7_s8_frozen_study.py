"""Source-frozen S8A study custody and refusal controls; no outcome promotion."""
import importlib.util,hashlib,json,shutil,sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/'evidence'/'e7_s8_a_frozen_synthetic'
sys.path.insert(0,str(ROOT/'scripts'))

def read(name):return json.loads((EVID/name).read_text())
def digest(name):return hashlib.sha256((EVID/name).read_bytes()).hexdigest()
@pytest.fixture(scope='module')
def study():
    spec=importlib.util.spec_from_file_location('e7_s8_study',ROOT/'scripts'/'e7_s8_study.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def test_frozen_source_and_four_regimes(study):
    p=study.lock(EVID)
    s=p['settings']
    assert len(p['source_hashes'])==9
    assert s['epochs']==8 and s['calibration_trials_per_sensor_epoch']==8000
    assert s['cases_per_family_regime']==4
    assert len(s['families'])==7 and len(s['regimes'])==4
    assert s['no_post_generation_tuning'] and not s['external_authenticity']

def test_acquisition_and_seal_hashes():
    a=read('ACQUISITION_RECEIPT.json');i=read('INFERENCE_SEAL.json')
    assert a['public_source_sha256']==digest('PUBLIC_OBSERVATIONS.json')
    assert a['public_calibration_sha256']==digest('PUBLIC_CALIBRATION_COUNTS.json')
    assert a['oracle_sha256']==digest('ORACLE_ONLY_FOR_SCORING.json')
    assert i['inference_sha256']==digest('SEALED_INFERENCE.json')
    assert i['oracle_loaded_during_inference'] is False

def test_independent_calibrator_is_source_separated_and_no_import():
    t=(ROOT/'scripts'/'e7_s8_independent_calibrator.py').read_text()
    assert 'from ffbbp' not in t and 'from e7_s5_' not in t

def test_no_hidden_regime_or_true_gain_in_public_inference():
    public=read('PUBLIC_OBSERVATIONS.json')
    calibration=read('PUBLIC_CALIBRATION_COUNTS.json')
    inference=read('SEALED_INFERENCE.json')
    assert len(public)==len(calibration)==len(inference)==112
    assert {r['case_id'] for r in public}=={r['case_id'] for r in calibration}
    for r in calibration:
        evidence=r['calibration_evidence']
        assert len(evidence['blocks'])==16
        assert all(a['trials']==8000 for a in evidence['blocks'])
        assert 'true_gain' not in json.dumps(evidence) and 'true_family' not in json.dumps(evidence)
    for r in inference:
        assert 'true_family' not in json.dumps(r) and 'true_gain' not in json.dumps(r)

def test_frozen_results_and_nonclaims():
    score=read('SEALED_S8_STUDY_SCORES.json')
    assert score['claim']=='SOFT_ONLY'
    assert score['fixed_quota_no_IID_mixture_risk_bound']
    assert not score['no_external_label_authentication'] is False
    assert score['by_regime']['VERY_WEAK_BELOW_SUPPORT']['calibration_support_abstentions']==28
    assert score['by_regime']['VERY_WEAK_BELOW_SUPPORT']['original_definite']==10
    assert score['by_regime']['VERY_WEAK_BELOW_SUPPORT']['original_errors']==3
    assert score['by_regime']['VERY_WEAK_BELOW_SUPPORT']['s8_definite']==0
    assert score['by_regime']['IN_SUPPORT']['calibration_support_abstentions']==0
    assert score['by_regime']['CORRELATED_WITNESS_OOD']['calibration_support_abstentions']==0

def test_all_families_and_regime_quota():
    for reg,record in read('SEALED_S8_STUDY_SCORES.json')['by_regime'].items():
        assert record['worlds']==28 and record['field_pos']==8
        assert len(record['families'])==7
        assert all(v['n']==4 for v in record['families'].values())

def test_regeneration_and_reinference_refused(study):
    with pytest.raises(RuntimeError,match='overwrite sealed'):
        study.generate(EVID)
    with pytest.raises(RuntimeError,match='overwrite sealed'):
        study.infer(EVID)

def test_source_mutation_after_freeze_refused(study,tmp_path):
    a=read('FROZEN_PROTOCOL.json')
    a['settings']['calibration_trials_per_sensor_epoch']=100
    (tmp_path/'FROZEN_PROTOCOL.json').write_text(json.dumps(a))
    with pytest.raises(RuntimeError,match='source or protocol modified'):
        study.lock(tmp_path)

def test_public_modification_before_inference_refused(study,tmp_path):
    for name in ('FROZEN_PROTOCOL.json','PUBLIC_OBSERVATIONS.json','PUBLIC_CALIBRATION_COUNTS.json','ACQUISITION_RECEIPT.json'):
        shutil.copyfile(EVID/name,tmp_path/name)
    with (tmp_path/'PUBLIC_CALIBRATION_COUNTS.json').open('a') as f:f.write(' ')
    with pytest.raises(RuntimeError,match='modified observation/calibration'):
        study.infer(tmp_path)

def test_sealed_inference_modification_before_oracle_refused(study,tmp_path):
    for name in ('FROZEN_PROTOCOL.json','PUBLIC_OBSERVATIONS.json','PUBLIC_CALIBRATION_COUNTS.json',
                 'ACQUISITION_RECEIPT.json','ORACLE_ONLY_FOR_SCORING.json','SEALED_INFERENCE.json','INFERENCE_SEAL.json'):
        shutil.copyfile(EVID/name,tmp_path/name)
    with (tmp_path/'SEALED_INFERENCE.json').open('a') as f:f.write(' ')
    with pytest.raises(RuntimeError,match='stale/altered'):
        study.score(tmp_path)
