"""Frozen S8-E synthetic study: local source integrity, no oracle-in-inference."""
import json,hashlib
from pathlib import Path
import pytest
from scripts.e7_s8_e_study import FILES,SOURCES,run
from scripts.e7_s8_e_synthetic_generator import PROFILES,FAMILIES,ASSUMED_PROFILE
ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence'/'e7_s8_e_frozen_joint_selection'

def test_all_seven_frozen_artifacts_replay_byte_identical():
    run(EVIDENCE,'replay')
    assert len(FILES)==7

def test_inference_does_not_contain_generation_truth():
    seal=json.loads((EVIDENCE/'INFERENCE_SEAL.json').read_text())
    infer=json.loads((EVIDENCE/'SEALED_INFERENCE.json').read_text())
    assert seal['oracle_never_read_during_inference']
    assert seal['inference_sha256']==hashlib.sha256((EVIDENCE/'SEALED_INFERENCE.json').read_bytes()).hexdigest()
    for record in infer['predictions']:
        assert 'true_gain' not in json.dumps(record)
        assert 'regime' not in json.dumps(record)
        assert 'mechanism_id' not in json.dumps(record)
        assert record['result']['decision'].startswith('ABSTAIN_')

def test_study_source_lock_matches_and_descriptive_not_power():
    p=json.loads((EVIDENCE/'FROZEN_PROTOCOL.json').read_text())
    for source in SOURCES:
        assert p['source_sha256'][source]==hashlib.sha256((ROOT/source).read_bytes()).hexdigest()
    s=json.loads((EVIDENCE/'FROZEN_DESCRIPTIVE_SCORE.json').read_text())
    assert s['worlds']==len(FAMILIES)*len(PROFILES)*2==56
    assert all(v['cases']==14 for v in s['regimes'].values())
    assert s['no_field_decisions_generated']
    assert s['S5_model_class_power_qualified'] is False
    assert s['real_physical_measurement_validation']=='NOT_RUN'
    assert s['selection_and_rho_assumed_profile_not_estimated']
    assert p['fixed_conditional_inference_profile']==ASSUMED_PROFILE
    assert s['regimes']['CORRELATED_MNAR']['reference_witness_missing_observations']>0
    assert s['regimes']['NO_CORRELATION_COMPLETE']['reference_witness_missing_observations']==0

def test_replay_detects_frozen_stage_tamper(tmp_path):
    for file in FILES:
        (tmp_path/file).write_bytes((EVIDENCE/file).read_bytes())
    obj=json.loads((tmp_path/'FROZEN_DESCRIPTIVE_SCORE.json').read_text());obj['worlds']=999
    (tmp_path/'FROZEN_DESCRIPTIVE_SCORE.json').write_text(json.dumps(obj))
    with pytest.raises(RuntimeError,match='FROZEN_REPLAY_MISMATCH'):run(tmp_path,'replay')

def test_refuses_overwrite_frozen_stages():
    with pytest.raises(RuntimeError,match='FROZEN_STUDY_EXISTS_REFUSE_MUTATION'):run(EVIDENCE,'all')
