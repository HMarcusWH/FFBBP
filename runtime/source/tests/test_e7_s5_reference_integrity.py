"""E7-S5 joint source-uncertainty/witness finite likelihood and selective benchmark."""
from __future__ import annotations
import json,math,subprocess,sys
from itertools import product
from pathlib import Path
import pytest
import numpy as np
from ffbbp.common import Refusal
from ffbbp.e7_mechanism_reference import default_bank
from ffbbp.e7_s5_reference_integrity import (
    GRID,PRIOR,gain_integrity_transition,reference_and_witness_probability,
    validate_s5,compare_s5,likelihoods,MIN_REFERENCES,MIN_WITNESSES)
from ffbbp.e7_s5_history_oracle import reference_evidence
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from e7_s5_independent_generator import sample_world
import e7_s5_study as study


def data(n=2,absent=False):
    return [{'epoch':t,'channels':[None,None] if absent else [0,1],
             'physical_probes':[None,None] if absent else [0,1],
             'environment_probe':None if absent else t%2,
             'calibration_checks':{'physical_probe':[None,None] if absent else [0,1],
                                    'environment_probe':[None,None] if absent else [0,1]},
             'reference_audits':{'physical_probe':[None,None] if absent else [0,1],
                                  'environment_probe':[None,None] if absent else [0,1]}}
             for t in range(n)]


def test_calibration_integrity_transition_normalized_and_nonnegative():
    m=gain_integrity_transition()
    assert m.shape==(18,18)
    assert np.min(m)>=0
    assert np.max(abs(m.sum(axis=1)-1))<1e-14
    assert sum(PRIOR)==pytest.approx(1,abs=1e-13)
    with pytest.raises(Refusal):gain_integrity_transition(float('nan'),.8)


def test_joint_reference_witness_mark_law_normalized_for_corrupt_and_trusted():
    for pg,eg,z in (GRID[0],GRID[1],GRID[13],GRID[-1]):
        total=0.
        for bits in product((0,1),repeat=8):
            r=((bits[0],bits[1]),(bits[2],bits[3]))
            a=((bits[4],bits[5]),(bits[6],bits[7]))
            total+=reference_and_witness_probability(r,a,pg,eg,z)
        assert total==pytest.approx(1,abs=4e-14)


def test_marginal_observation_law_all_unavailable_yields_one():
    res=compare_s5(data(3,absent=True),holdout_start=2)
    assert all(abs(v)<1e-13 for v in res['mechanism_log_evidence'].values())
    assert res['physical_field_class_probability']==pytest.approx(2/7,abs=1e-12)
    assert res['heldout_mixture_log_score']==pytest.approx(0,abs=1e-12)
    assert res['selective_decision']=='ABSTAIN_INSUFFICIENT_INDEPENDENT_REFERENCE'


def test_active_zero_is_not_missing():
    r=data(3,absent=True)
    z=compare_s5(r)['mechanism_log_evidence']
    r[0]['channels'][0]=0
    assert compare_s5(r)['mechanism_log_evidence']!=z


def test_source_schema_oracle_rejected_and_missing_explicit():
    r=data(1)
    for bad in ([dict(r[0],true_family='physical_field')],
                [dict(r[0],reference_audits={'physical_probe':[0,1]})],
                [dict(r[0],reference_audits={'physical_probe':[True,1],'environment_probe':[0,1]})],
                [dict(r[0],calibration_checks={'physical_probe':None,'environment_probe':[0,1]})]):
        with pytest.raises(Refusal):compare_s5(bad)
    with pytest.raises(Refusal):compare_s5([])


def test_independent_complete_history_all_seven_mechanisms():
    obs,oracle=sample_world(default_bank()[1].to_dict(),1164,epochs=2)
    out=compare_s5(obs,holdout_start=1)
    for model in default_bank():
        assert reference_evidence(model,obs)==pytest.approx(
            out['mechanism_log_evidence'][model.mechanism],abs=8e-12)


def test_reference_evidence_respects_resource_budget():
    with pytest.raises(Refusal):reference_evidence(default_bank()[1],data(2),max_histories=10)
    with pytest.raises(Refusal):reference_evidence(default_bank()[1],data(3))


def test_reference_witness_link_does_not_factor_when_label_uncertain():
    pg,eg,z=GRID[1]
    # Conditional on trust=corrupt and nominal=0, reference instrument and
    # witness must be correlated through unknown actual standard.
    r=((1,None),(None,None))
    hi=((1,None),(None,None));lo=((0,None),(None,None))
    a=reference_and_witness_probability(r,hi,pg,eg,z)
    b=reference_and_witness_probability(r,lo,pg,eg,z)
    assert a!=pytest.approx(b,abs=1e-5)


def test_frozen_alias_pair_remains_unidentifiable():
    r=compare_s5(data(5))
    assert r['equivalent_alias_conditional']==pytest.approx([.5,.5],abs=1e-12)
    assert r['equivalent_alias_attribution']=='NOT_IDENTIFIABLE'


def test_refusal_for_no_witness_even_if_reference_marks_exist():
    r=data(8)
    for row in r:row['reference_audits']={'physical_probe':[None,None],'environment_probe':[None,None]}
    assert compare_s5(r)['selective_decision']=='ABSTAIN_INSUFFICIENT_INDEPENDENT_REFERENCE'


def test_reference_inference_can_signal_corrupted_standards():
    r=data(18)
    for row in r:
        row['calibration_checks']={'physical_probe':[1,0],'environment_probe':[1,0]}
        row['reference_audits']={'physical_probe':[1,0],'environment_probe':[1,0]}
    val=compare_s5(r)
    assert val['reference_guard']['reference_only_last_corrupt_probability']>=0
    assert val['reference_guard']['status'] in ('ABSTAIN_REFERENCE_INTEGRITY_AMBIGUOUS','ABSTAIN_CALIBRATION_AT_SUPPORT_BOUNDARY','NOT_REJECTED_FINITE_REFERENCE_MODEL')
    assert val['calibration_support_bounded'] is True


def test_generator_independence_and_hidden_truth():
    o,t=sample_world(default_bank()[1].to_dict(),144,epochs=16)
    assert len(o)==len(t['latent_states_oracle_only'])==16
    assert all(set(x)=={'epoch','channels','physical_probes','environment_probe','calibration_checks','reference_audits'} for x in o)
    assert 'true_family' not in json.dumps(o)
    assert 'ffbbp.' not in (ROOT/'scripts/e7_s5_independent_generator.py').read_text()


def test_cli_only_accepts_observations(tmp_path):
    source=tmp_path/'source.json';dest=tmp_path/'out.json'
    source.write_text(json.dumps(data(4)))
    z=subprocess.run([sys.executable,'-m','ffbbp','e7-s5-reference-integrity-compare',
        '--observations-json',str(source),'--holdout-start','2','--out',str(dest)],
        cwd=ROOT,capture_output=True,text=True,timeout=30)
    assert z.returncode==0,z.stderr
    obj=json.loads(dest.read_text())
    assert obj['claim']=='SOFT_ONLY' and obj['reference_witness_fidelity_externally_certified'] is False


def test_study_protocol_before_confirm_and_local_hash_lock(tmp_path):
    pr=study.spec()
    assert pr['AUDIT']=='RESERVED_UNEXECUTED'
    assert pr['partitions']['CONFIRM']['per_family']==64
    study.put(tmp_path/'SELECT_DEVELOPMENT.json',{'candidate_protocol_sha256':study.sha(pr)})
    study.freeze(tmp_path)
    assert study.check(tmp_path)==pr
    lock=json.loads((tmp_path/'PROTOCOL_LOCK.json').read_text());lock['source_hashes']['s5_inference']='f'*64
    (tmp_path/'PROTOCOL_LOCK.json').write_text(json.dumps(lock))
    with pytest.raises(RuntimeError):study.check(tmp_path)
    with pytest.raises(RuntimeError):study.freeze(tmp_path)


def test_study_inference_oracle_wall():
    pr=study.spec()
    pub,secret=study.generate_cases('TRAIN',1,pr)
    preds=study.predict_rows(pub,pr,'TRAIN')
    scored=study.score_rows(pub,secret,preds,pr)
    assert len(scored)==7
    report=study.summarize(scored,pr)
    assert report['guarded']['positive_total']==2
    assert report['decided_worlds']+report['abstained_worlds']==len(scored)
    with pytest.raises(RuntimeError):study.score_rows(pub,secret[:-1],preds,pr)
    with pytest.raises(RuntimeError):study.predict_rows([dict(pub[0],oracle=secret[0])],pr,'TRAIN')


def test_study_source_oracle_hash_tampering_refused():
    pr=study.spec()
    obs,hidden=study.generate_cases('TRAIN',1,pr)
    preds=study.predict_rows(obs,pr,'TRAIN')
    hidden[0]['source_digest']='0'*64
    with pytest.raises(RuntimeError):study.score_rows(obs,hidden,preds,pr)


def test_stress_data_keeps_truth_outside_inference():
    pr=study.spec()
    for regime in pr['stress']['regimes']:
        o,t=study.generate_cases('STRESS_'+regime,1,pr,regime=regime)
        assert len(study.predict_rows(o[:1],pr,'STRESS_'+regime))==1
        assert all('oracle' not in x for x in o)
        assert t[0]['oracle']['regime']==regime


def test_independent_reference_cannot_be_called_unbounded():
    with pytest.raises(Refusal):reference_evidence(default_bank()[0],data(2),max_histories=3)
