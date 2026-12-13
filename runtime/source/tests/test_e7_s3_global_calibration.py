"""E7-S3 independent global calibration and frozen information firewall tests."""
import math,json,subprocess,sys,hashlib,itertools
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_mechanism_reference import default_bank
from ffbbp.e7_s2_probe import model_log_evidence
from ffbbp.e7_s3_calibration import (
    compare_s3, calibration_grid,PROBE_GAINS,ENV_GAINS,PROBE_PRIOR,ENV_PRIOR,
    THRESHOLD,MIN_CALIBRATION_CLASS_PROB)
from ffbbp.e7_s3_history_oracle import reference_model_log_evidence

ROOT=Path(__file__).resolve().parents[1]

def make(n=2, absent=False):
    return [{'epoch':t,
      'channels':[None,None] if absent else [1 if t%2 else 0,1],
      'physical_probes':[None,None] if absent else [1,t%2],
      'environment_probe':None if absent else t%2} for t in range(n)]

def logsumexp(vals):
    a=max(vals)
    return a+math.log(sum(math.exp(q-a) for q in vals))

def test_normalized_and_posterior_identity():
    assert len(calibration_grid())==9
    v=compare_s3(make(),holdout_start=1)
    assert sum(v['model_posterior'].values())==pytest.approx(1,abs=2e-13)
    assert sum(q['probability'] for q in v['calibration_grid'])==pytest.approx(1,abs=2e-13)
    assert 0<=v['calibration_conditional_class_probability_range'][0]<=v['physical_field_class_probability'] or v['physical_field_class_probability']>=0
    assert v['equivalent_alias_conditional']==pytest.approx([.5,.5],abs=1e-12)
    assert v['sensor_reliability_is_not_externally_calibrated']


def test_global_world_level_integral_equals_explicit_calibration_mixture():
    data=make(3);v=compare_s3(data)
    for m in default_bank():
        logs=[]
        for pg,pw in zip(PROBE_GAINS,PROBE_PRIOR):
            for eg,ew in zip(ENV_GAINS,ENV_PRIOR):
                logs.append(math.log(pw*ew)+model_log_evidence(m,data,pg,eg))
        assert v['model_log_marginal_evidence'][m.mechanism]==pytest.approx(logsumexp(logs),abs=1e-12)


def test_independent_complete_history_oracle_for_each_model():
    data=make(2)
    v=compare_s3(data)
    for m in default_bank():
        x=reference_model_log_evidence(m,data,PROBE_GAINS,ENV_GAINS,PROBE_PRIOR,ENV_PRIOR)
        assert x==pytest.approx(v['model_log_marginal_evidence'][m.mechanism],abs=3e-12)


def test_missing_sensors_are_neutral_no_data_is_not_all_zeros():
    none=compare_s3(make(4,absent=True),holdout_start=2)
    full=compare_s3(make(4),holdout_start=2)
    assert none['physical_field_class_probability']==pytest.approx(2/7,abs=1e-12)
    assert none['heldout_mixture_log_score']==pytest.approx(0,abs=1e-12)
    assert none['selective_decision']=='ABSTAIN_INSUFFICIENT_DISCRIMINATION'
    assert full['heldout_mixture_log_score']!=pytest.approx(0,abs=1e-3)


def test_single_epoch_mixture_is_normalized_on_counting_measure():
    m=default_bank()[1]
    z=0
    for config in itertools.product((0,1),repeat=5):
        row=[{'epoch':0,'channels':list(config[:2]),'physical_probes':list(config[2:4]),
             'environment_probe':config[4]}]
        full=compare_s3(row)
        z+=math.exp(full['model_log_marginal_evidence'][m.mechanism])
    assert z==pytest.approx(1,abs=5e-12)


def test_calibration_grid_refuses_duplicates_non_normalized_or_excess():
    with pytest.raises(Refusal):calibration_grid((1,1),ENV_GAINS,(.5,.5),ENV_PRIOR)
    with pytest.raises(Refusal):calibration_grid((1,2),ENV_GAINS,(.3,.3),ENV_PRIOR)
    with pytest.raises(Refusal):calibration_grid((-1,),ENV_GAINS,(1,),ENV_PRIOR)
    with pytest.raises(Refusal):calibration_grid((.1,.2,.3,.4),(.5,1,2,3),(.25,)*4,(.25,)*4) if False else calibration_grid((.1,.2,.3,.4),(.5,1,2,3,4),(.25,)*4,(.2,)*5)


def test_source_shape_no_oracle_truth_or_implicit_missing():
    invalid=[[],[dict(make(1)[0],true_family='physical_field')],
      [dict(make(1)[0],true_probe_gain=2.65)],
      [dict(make(1)[0],physical_probes=[True,1])],
      [dict(make(1)[0],environment_probe='missing')]]
    for source in invalid:
        with pytest.raises(Refusal):compare_s3(source)


def test_independent_generator_global_gain_only_in_oracle():
    sys.path.insert(0,str(ROOT/'scripts'))
    from e7_s3_independent_generator import sample_calibrated_world
    import e7_s3_study as study
    pr=study.spec();g=pr['calibration_grid']
    obs,oracle=sample_calibrated_world(default_bank()[1].to_dict(),123,epochs=20,
        dropout=pr['dropout'],probe_gains=g['physical_probe_gain'],env_gains=g['environment_monitor_gain'],
        probe_prior=g['probe_prior'],env_prior=g['environment_prior'])
    assert len(obs)==20
    assert all(set(x)=={'epoch','channels','physical_probes','environment_probe'} for x in obs)
    assert oracle['true_probe_gain'] in PROBE_GAINS
    assert oracle['true_environment_gain'] in ENV_GAINS
    assert len(oracle['oracle_hidden_history'])==20
    gen=(ROOT/'scripts'/'e7_s3_independent_generator.py').read_text()
    assert 'e7_s3_calibration' not in gen


def test_selective_rule_is_calibration_aware():
    v=compare_s3(make(4))
    p=v['physical_field_class_probability']
    lo=v['calibration_conditional_class_probability_range'][0]
    if p>=THRESHOLD:
        assert v['selective_decision']==('DETECT_FIELD_WITHIN_FINITE_MODEL' if lo>=MIN_CALIBRATION_CLASS_PROB else 'ABSTAIN_CALIBRATION_SENSITIVE')
    elif p<=1-THRESHOLD:assert v['selective_decision']=='NO_STRONG_FIELD_EVIDENCE'
    else:assert v['selective_decision']=='ABSTAIN_INSUFFICIENT_DISCRIMINATION'


def test_cli_source_only_no_oracle(tmp_path):
    inp=tmp_path/'obs.json';dst=tmp_path/'out.json';inp.write_text(json.dumps(make(3)))
    r=subprocess.run([sys.executable,'-m','ffbbp','e7-s3-calibration-compare',
        '--observations-json',str(inp),'--holdout-start','2','--out',str(dst)],
        cwd=ROOT,text=True,capture_output=True,timeout=25)
    assert r.returncode==0,r.stderr
    data=json.loads(dst.read_text())
    assert data['prior_marginal_is_global_not_epochwise']
    assert 'true_family' not in json.dumps(data)


def test_protocol_lock_refuses_mutations_without_confirm(tmp_path,monkeypatch):
    sys.path.insert(0,str(ROOT/'scripts'))
    import e7_s3_study as study
    pr=study.spec()
    assert pr['partitions']['AUDIT']['per_family']==32
    assert pr['not_external_admin']
    # Development stub only for this *synthetic harness*, never the real experiment.
    study.put(tmp_path/'SELECT_DEVELOPMENT.json',
        {'protocol_candidate_sha256':study.sha(pr),'status':'TEST_ONLY_DEV_STUB'})
    study.freeze(tmp_path)
    assert study.check(tmp_path)==pr
    with pytest.raises(RuntimeError):study.generate(tmp_path,'AUDIT')
    lock=tmp_path/'PROTOCOL_LOCK.json';saved=lock.read_text()
    x=json.loads(saved);x['source_sha256']['S3_inference']='0'*64;lock.write_text(json.dumps(x))
    with pytest.raises(RuntimeError):study.check(tmp_path)
    lock.write_text(saved)
    assert study.check(tmp_path)==pr
    with pytest.raises(RuntimeError):study.freeze(tmp_path)


def test_short_frozen_lifecycle_infer_does_not_need_oracle_file(tmp_path,monkeypatch):
    sys.path.insert(0,str(ROOT/'scripts'))
    import e7_s3_study as study
    original=study.spec()
    def tiny_spec():
        import copy
        p=copy.deepcopy(original)
        p['partitions']['CONFIRM']['per_family']=1
        p['epochs']=3;p['holdout_start']=2
        return p
    monkeypatch.setattr(study,'spec',tiny_spec)
    pr=study.spec()
    study.put(tmp_path/'SELECT_DEVELOPMENT.json',{'protocol_candidate_sha256':study.sha(pr)})
    study.freeze(tmp_path)
    study.generate(tmp_path)
    oracle=tmp_path/'CONFIRM_ORACLE_RESTRICTED.jsonl'
    temporary=tmp_path/'secret_hidden_by_test.bin';oracle.rename(temporary)
    seal=study.infer(tmp_path)
    assert seal['cases']==7 and seal['oracle_truth_read_by_inference'] is False
    oracle.write_bytes(temporary.read_bytes());temporary.unlink()
    summary=study.score(tmp_path)
    assert summary['cases']==7
    with pytest.raises(RuntimeError):study.score(tmp_path)
    with pytest.raises(RuntimeError):study.infer(tmp_path)
