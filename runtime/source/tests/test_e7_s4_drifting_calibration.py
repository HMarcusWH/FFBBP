"""E7-S4 time-varying gain reference and bounded study source-firewall tests."""
import json,math,subprocess,sys
from itertools import product
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_mechanism_reference import default_bank
from ffbbp.e7_s4_drifting_calibration import (
    calibration_transition,compare_s4,validate_s4,calibration_reference_guard,
    reference_probability,GRID,GRID_PRIOR,likelihoods,MIN_REFERENCE_BY_INSTRUMENT)
from ffbbp.e7_s4_history_oracle import reference_evidence
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from e7_s4_independent_generator import sample_world
import e7_s4_study as study


def data(n=2,absent=False):
    return [{'epoch':t,'channels':[None,None] if absent else [t%2,1],
             'physical_probes':[None,None] if absent else [t%2,1],
             'environment_probe':None if absent else 1,
             'calibration_checks':{'physical_probe':[None,None] if absent else [0,1],
                                    'environment_probe':[None,None] if absent else [0,1]}}
            for t in range(n)]


def test_joint_gain_transition_rows_normalized():
    t=calibration_transition()
    assert t.shape==(9,9)
    assert all(sum(a)==pytest.approx(1,abs=1e-14) for a in t)
    assert min(t.flat)>=0
    assert sum(GRID_PRIOR)==pytest.approx(1,abs=1e-14)


def test_full_reference_mark_likelihood_normalized():
    for pg,eg in GRID:
        assert sum(reference_probability(((a,b),(c,d)),pg,eg) for a,b,c,d in product((0,1),repeat=4))==pytest.approx(1,abs=1e-13)


def test_one_epoch_full_nine_bit_measure_normalizes():
    # 2+2+1 live observation marks, 2+2 independent reference marks.
    model=default_bank()[1]
    z=0
    for bits in product((0,1),repeat=9):
        record=[{'epoch':0,'channels':list(bits[:2]),'physical_probes':list(bits[2:4]),
            'environment_probe':bits[4],
            'calibration_checks':{'physical_probe':list(bits[5:7]),'environment_probe':list(bits[7:9])}}]
        z+=math.exp(likelihoods(record)[0][1])
    assert z==pytest.approx(1,abs=2e-11)


def test_independent_complete_hidden_history_all_mechanisms_two_epochs():
    obs,truth=sample_world(default_bank()[1].to_dict(),13612,epochs=2,reference_dropout=.1)
    result=compare_s4(obs,holdout_start=1)
    for model in default_bank():
        ref=reference_evidence(model,obs)
        assert ref==pytest.approx(result['model_log_marginal_evidence'][model.mechanism],abs=5e-12)


def test_world_level_gain_is_not_wrongly_treated_as_global():
    obs=data(4)
    drifting=compare_s4(obs)['model_log_marginal_evidence']['physical_field']
    constant=compare_s4(obs,p_stay=1.,e_stay=1.)['model_log_marginal_evidence']['physical_field']
    assert drifting!=pytest.approx(constant,abs=1e-8)


def test_all_unavailable_integrates_to_one_but_abstains():
    res=compare_s4(data(4,absent=True),holdout_start=2)
    assert all(x==pytest.approx(0,abs=1e-11) for x in res['model_log_marginal_evidence'].values())
    assert res['physical_field_class_probability']==pytest.approx(2/7,abs=1e-12)
    assert res['heldout_mixture_log_score']==pytest.approx(0,abs=1e-12)
    assert res['selective_decision']=='ABSTAIN_REFERENCE_UNAVAILABLE'


def test_active_zero_is_not_missing():
    a=compare_s4(data(4,absent=True))
    b=data(4,absent=True)
    b[0]['channels'][0]=0
    c=compare_s4(b)
    assert a['model_log_marginal_evidence']!=c['model_log_marginal_evidence']


def test_oos_reference_tails_and_abstention():
    b=data(20)
    for r in b:
        r['calibration_checks']['physical_probe']=[1,0]
        r['calibration_checks']['environment_probe']=[1,0]
    res=compare_s4(b)
    assert res['reference_guard']['status']=='ABSTAIN_REFERENCE_OUT_OF_SUPPORT'
    assert min(res['reference_guard']['conservative_lower_tail_probability'])<.01
    assert res['selective_decision']=='ABSTAIN_REFERENCE_OUT_OF_SUPPORT'


def test_reference_insufficiency_never_detects_even_for_strong_field_likelihood():
    r=data(12)
    for row in r:
        row['calibration_checks']['environment_probe']=[None,None]
    res=compare_s4(r)
    assert res['selective_decision']=='ABSTAIN_REFERENCE_UNAVAILABLE'


def test_observation_source_strict_no_truth_and_no_invalid_marks():
    bad=[[],[dict(data(1)[0],true_family='physical_field')],
         [dict(data(1)[0],calibration_checks={'physical_probe':[0,True],'environment_probe':[0,1]})],
         [dict(data(1)[0],calibration_checks={'physical_probe':None,'environment_probe':[0,1]})],
         [dict(data(1)[0],calibration_checks={'physical_probe':[0,1]})]]
    for r in bad:
        with pytest.raises(Refusal):compare_s4(r)


def test_invalid_markov_and_budget_refuses():
    for p in (-.1,1.1,float('nan')):
        with pytest.raises(Refusal):calibration_transition(p,.8)
    with pytest.raises(Refusal):reference_evidence(default_bank()[1],data(2),max_histories=10)
    with pytest.raises(Refusal):reference_evidence(default_bank()[1],data(3))


def test_generator_truth_has_oracle_calibration_trajectory_not_source():
    obs,oracle=sample_world(default_bank()[1].to_dict(),116,epochs=20)
    assert len(oracle['true_gain_trajectory'])==20
    assert len(obs)==20
    assert all(set(x)=={'epoch','channels','physical_probes','environment_probe','calibration_checks'} for x in obs)
    assert 'true_family' not in json.dumps(obs)
    assert 'true_probe_gain' not in json.dumps(obs)
    assert 'ffbbp.' not in (ROOT/'scripts/e7_s4_independent_generator.py').read_text()


def test_model_alias_remains_nonidentified():
    o=compare_s4(data(6))
    assert o['equivalent_alias_conditional']==pytest.approx([.5,.5],abs=1e-13)
    assert o['equivalent_alias_attribution']=='NOT_IDENTIFIABLE'


def test_cli_parses_observation_only(tmp_path):
    inp=tmp_path/'input.json';dst=tmp_path/'output.json'
    inp.write_text(json.dumps(data(4)))
    run=subprocess.run([sys.executable,'-m','ffbbp','e7-s4-drifting-calibration-compare',
        '--observations-json',str(inp),'--holdout-start','2','--out',str(dst)],
        cwd=ROOT,text=True,capture_output=True,timeout=40)
    assert run.returncode==0,run.stderr
    out=json.loads(dst.read_text())
    assert out['gain_transitions']['evolving_not_global']
    assert out['calibration_standards_external_authenticity_established'] is False


def test_study_protocol_lock_enforces_source_and_no_audit(tmp_path):
    pr=study.spec()
    assert pr['AUDIT']=='RESERVED_NOT_RUN'
    assert pr['partitions']['CONFIRM']['per_family']==64
    study.put(tmp_path/'SELECT_DEVELOPMENT.json',{'candidate_protocol_sha256':study.sha(pr),'status':'TEST_ONLY'})
    study.freeze(tmp_path)
    assert study.check(tmp_path)==pr
    x=json.loads((tmp_path/'PROTOCOL_LOCK.json').read_text());x['source_hashes']['s4_inference']='0'*64
    (tmp_path/'PROTOCOL_LOCK.json').write_text(json.dumps(x))
    with pytest.raises(RuntimeError):study.check(tmp_path)
    with pytest.raises(RuntimeError):study.freeze(tmp_path)


def test_source_oracle_cases_score_and_missing_refusal():
    pr=study.spec()
    obs,oracle=study.generate_cases('TRAIN',1,pr)
    prediction=study.predict_rows(obs,pr,'TRAIN')
    scored=study.score_rows(obs,oracle,prediction,pr)
    assert len(scored)==7
    assert study.summarize(scored,pr)['guarded']['positive_total']==2
    with pytest.raises(RuntimeError):study.score_rows(obs,oracle[:-1],prediction,pr)


def test_mismatched_oracle_seed_does_not_permit_silent_scoring():
    pr=study.spec()
    obs,oracle=study.generate_cases('TRAIN',1,pr)
    prediction=study.predict_rows(obs,pr,'TRAIN')
    oracle[0]['source_digest']='x'
    with pytest.raises(RuntimeError):study.score_rows(obs,oracle,prediction,pr)
