"""E7-S2 math, epistemic limits, strict source roles, frozen-protocol tests."""
import itertools,json,math,subprocess,sys
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_mechanism_reference import default_bank,forward_log_evidence
from ffbbp.e7_s2_probe import (
    PROBE_GAIN,ENV_GAIN,MEASURE_S2,emission,model_log_evidence,
    compare_s2,validate_s2,check_normalization,
)
from ffbbp.e7_s2_history_oracle import histories

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'scripts'/'e7_s2_study.py'
GEN=ROOT/'scripts'/'e7_s2_independent_generator.py'

def records(rows):
    return [{'epoch':i,'channels':list(y),'physical_probes':list(p),'environment_probe':v}
       for i,(y,p,v) in enumerate(rows)]

def test_emission_normalized_all_models_hidden_states():
    for model in default_bank():assert check_normalization(model)


def test_missing_returns_likelihood_one():
    rows=records([((None,None),(None,None),None)]*4)
    for model in default_bank():
        assert abs(model_log_evidence(model,rows))<1e-13
    result=compare_s2(rows,holdout_start=2)
    assert result['physical_field_class_probability']==pytest.approx(2/7,abs=1e-13)
    assert result['equivalent_alias_union_probability']==pytest.approx(2/7,abs=1e-13)
    assert result['heldout_mixture_log_score']==pytest.approx(0,abs=1e-13)


def test_strict_shape_and_oracle_info_refused():
    x=records([((1,0),(0,1),1)])
    invalid=[[],x+[{'epoch':1,'channels':[1,0],'physical_probes':[1,0],'environment_probe':1,'oracle_truth':1}],
       [dict(x[0],oracle_truth='physical_field')],
       [dict(x[0],environment_probe='unknown')],
       [dict(x[0],physical_probes=[False,1])],
       [dict(x[0],epoch=3)],
       [dict(x[0],channels=[0])],
       [dict(x[0],physical_probes=[None,None,None])]]
    for bad in invalid:
        with pytest.raises(Refusal):validate_s2(bad)


def test_original_sensor_only_reduces_exactly_to_frozen_s1():
    full=records([((1,0),(None,None),None),((0,1),(None,None),None),((1,None),(None,None),None)])
    old=[{'epoch':v['epoch'],'channels':v['channels']} for v in full]
    for model in default_bank():
        assert model_log_evidence(model,full)==pytest.approx(forward_log_evidence(model,old),abs=1e-13)


def test_alias_identification_is_mathematically_impossible():
    samples=[records([((1,0),(1,0),1),((0,None),(1,1),0),((1,1),(0,None),None)]),
       records([((None,None),(None,None),1)]*2)]
    for data in samples:
        a=compare_s2(data,holdout_start=1)
        assert a['alias_conditional_probabilities']==pytest.approx([.5,.5],abs=1e-13)
        assert a['causal_label_for_equivalent_pair']=='NOT_IDENTIFIABLE'
        assert a['model_log_evidence']['equiv_field']==pytest.approx(a['model_log_evidence']['equiv_sensor'],abs=1e-13)


def test_conditional_probabilities_have_common_measure():
    data=records([((1,0),(1,1),1),((0,0),(1,0),0)])
    x=compare_s2(data,holdout_start=1)
    assert x['reference_measure']==MEASURE_S2
    assert math.fsum(x['posterior_model_probability'].values())==pytest.approx(1,abs=1e-12)
    assert x['physical_field_class_probability']==pytest.approx(
       x['posterior_model_probability']['physical_field']+x['posterior_model_probability']['field_plus_interaction'])
    assert math.isfinite(x['heldout_mixture_log_score'])


def test_oracle_independently_enumerates_complete_hidden_histories():
    seeds=[records([((1,0),(1,0),1)]),records([((None,1),(0,1),0),((1,1),(None,0),1)]),
           records([((1,None),(0,1),0),((1,0),(1,1),1),((0,0),(0,None),None)])]
    for model in default_bank():
        for sample in seeds:
            assert histories(model,sample,PROBE_GAIN,ENV_GAIN)==pytest.approx(model_log_evidence(model,sample),abs=2e-12)


def test_alternative_complete_history_budget_refusal():
    rows=records([((1,1),(1,1),1)]*4)
    with pytest.raises(Refusal):histories(default_bank()[1],rows,PROBE_GAIN,ENV_GAIN)


def test_nonzero_probe_selection_is_observation_not_identity():
    model=default_bank()[1]
    x=records([((1,0),(0,1),1)])
    v=compare_s2(x)
    assert v['probes_are_noisy_measurements_not_oracle_truth']
    assert v['unqualified_E3G_and_real_domain']
    assert 0<v['physical_field_class_probability']<1


def test_probe_source_missingness_is_not_empty_or_zero():
    model=default_bank()[1]
    offline=records([((None,None),(None,None),None)])
    observed_zeros=records([((0,0),(0,0),0)])
    assert abs(model_log_evidence(model,offline))<1e-13
    assert model_log_evidence(model,observed_zeros)<-1.


def test_sampled_generator_is_separate_and_noisy():
    sys.path.insert(0,str(ROOT/'scripts'))
    from e7_s2_independent_generator import sample_world
    a,h=sample_world(default_bank()[1].to_dict(),712,epochs=12,channel_dropout=.10,probe_dropout=.06,probe_gain=PROBE_GAIN,environment_gain=ENV_GAIN)
    assert len(a)==len(h)==12
    assert all(set(x)=={'epoch','channels','physical_probes','environment_probe'} for x in a)
    assert all('latent_state' not in x for x in a)
    assert any(x['environment_probe'] is not None for x in a)
    assert b'ffbbp.e7_s2_probe' not in GEN.read_bytes()


def test_random_generator_matches_one_epoch_complete_observation_distribution():
    sys.path.insert(0,str(ROOT/'scripts'))
    from e7_s2_independent_generator import sample_world
    mod=default_bank()[1]
    distribution={}
    for y in itertools.product((0,1),repeat=5):
        x=records([((y[0],y[1]),(y[2],y[3]),y[4])])
        distribution[y]=math.exp(model_log_evidence(mod,x))
    assert math.fsum(distribution.values())==pytest.approx(1,abs=1e-12)
    obs={}
    for i in range(24000):
        row,_=sample_world(mod.to_dict(),i+7510,epochs=1,channel_dropout=0.,probe_dropout=0.,probe_gain=PROBE_GAIN,environment_gain=ENV_GAIN,environment_dropout=0.)
        x=row[0]
        k=tuple(x['channels']+x['physical_probes']+[x['environment_probe']])
        obs[k]=obs.get(k,0)+1
    tv=.5*math.fsum(abs(obs.get(k,0)/24000-v) for k,v in distribution.items())
    assert tv<.045


def test_no_future_refit_in_holdout_log_score():
    m=default_bank()[1]
    data=records([((1,0),(1,1),1),((1,1),(1,0),0),((0,1),(1,0),1)])
    full=compare_s2(data,holdout_start=2)
    prefix=compare_s2(data[:2])
    from scipy.special import logsumexp
    lp=math.log(1/7)
    expect=logsumexp([lp+full['model_log_evidence'][f] for f in full['model_log_evidence']])-logsumexp([lp+prefix['model_log_evidence'][f] for f in prefix['model_log_evidence']])
    assert full['heldout_mixture_log_score']==pytest.approx(expect,abs=1e-12)


def test_cli_without_oracle(tmp_path):
    inp=tmp_path/'data.json';output=tmp_path/'posterior.json'
    inp.write_text(json.dumps(records([((1,0),(0,1),1),((0,1),(1,0),0)])))
    p=subprocess.run([sys.executable,'-m','ffbbp','e7-s2-probe-compare', '--observations-json',str(inp),
       '--holdout-start','1','--out',str(output)],cwd=ROOT,capture_output=True,text=True,timeout=20)
    assert p.returncode==0,p.stderr
    assert json.loads(output.read_text())['claim']=='SOFT_ONLY'


def test_protocol_declares_new_source_law_and_reserves_audit():
    sys.path.insert(0,str(ROOT/'scripts'))
    import e7_s2_study as study
    p=study.spec()
    assert p['epochs']==20
    assert p['partitions']['CONFIRM']['per_family']==128
    assert p['partitions']['AUDIT']['per_family']==32
    assert p['threshold']==.85
    assert p['claims']['E3_G_continuous_solver_validated'] is False


def test_frozen_stages_fail_closed_on_modified_source_or_reuse(tmp_path):
    sys.path.insert(0,str(ROOT/'scripts'))
    import e7_s2_study as study
    # Run the complete development phase under its own temporary source names.
    # This test does not open S1 CONFIRM and does not score S2 CONFIRM.
    study.develop(tmp_path)
    lock=study.freeze(tmp_path)
    assert lock['external_trusted_timestamp'] is False
    # AUDIT cannot be generated from this interface.
    with pytest.raises(RuntimeError):study.generate(tmp_path,'AUDIT')
    # Unauthorized edit to the lock is caught before any data use.
    z=tmp_path/'PROTOCOL_LOCK.json';raw=z.read_text()
    tam=json.loads(raw);tam['source_sha256']['s2_law']='0'*64;z.write_text(json.dumps(tam))
    with pytest.raises(RuntimeError):study.check(tmp_path)
    z.write_text(raw)
    assert study.check(tmp_path)==study.spec()
    # Actual confirmation data produced after lock, with completely separate truth.
    summary=study.generate(tmp_path,'CONFIRM')
    assert summary['cases']==896
    assert study.check(tmp_path)==study.spec()
    with pytest.raises(RuntimeError):study.generate(tmp_path,'CONFIRM')
    # No oracle field in observation rows.
    assert all('true_family' not in r for r in study.readrows(tmp_path/'CONFIRM_OBSERVATIONS_ONLY.jsonl'))
    # No confirmation scoring in tests: preserve oracle until actual study stage.


def test_frozen_e7_s2_evidence_keeps_s1_unaltered():
    sys.path.insert(0,str(ROOT/'scripts'))
    import e7_s2_study as study
    folder=ROOT/'evidence'/'e7_s2_science'
    p=study.check(folder)
    assert p['external_timestamp']=='NONE'
    assert p['audit_status']=='RESERVED_NOT_RUN'
    d=json.loads((folder/'SELECT_DEVELOPMENT.json').read_text())
    assert d['confirmation_generated'] is False
    assert not (folder/'AUDIT_OBSERVATIONS_ONLY.jsonl').exists()
    summary=json.loads((folder/'CONFIRM_SCIENCE_SUMMARY.json').read_text())
    assert summary['S1_negative_result_immutable'] is True
    assert summary['E7_external_scientific_qualification'] is False
    assert summary['cases']==896
    assert sum(summary['per_family'].values())==896
    assert summary['rates']['positive']==256
    assert summary['rates']['negative']==640
    # The original S1 negative is historical evidence, NOT retrained or relabeled.
    old=json.loads((ROOT/'evidence'/'e7_frozen_science'/'CONFIRM_SCIENCE_SUMMARY.json').read_text())
    assert old['field_response_sensitivity_descriptive_wilson_95']['events']==0
    assert old['field_response_sensitivity_descriptive_wilson_95']['n']==128


def test_frozen_confirmation_observation_only_recomputation():
    sys.path.insert(0,str(ROOT/'scripts'))
    import e7_s2_study as study
    sealed=ROOT/'evidence'/'e7_s2_science'
    pr=study.check(sealed)
    obs=study.readrows(sealed/'CONFIRM_OBSERVATIONS_ONLY.jsonl')
    inference=study.readrows(sealed/'CONFIRM_INFERENCE_ONLY.jsonl')
    byid={r['case_id']:r for r in inference}
    assert len(obs)==len(byid)==896
    for row in obs[:21]:
        pred=study.one_result(row['observations'],pr)
        assert pred==byid[row['case_id']]['inference']
        assert row['source_digest']==study.sha(row['observations'])
    assert (sealed/'CONFIRM_INFERENCE_SEAL.json').is_file()
    assert not (sealed/'AUDIT_SCORING_ORACLE_ONLY.jsonl').exists()
