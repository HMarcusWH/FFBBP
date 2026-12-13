"""E7-S1: bounded mathematical, source-partition and release-claim tests."""
import json
import math
from itertools import product
from pathlib import Path
import subprocess
import sys

import pytest
from ffbbp.common import Refusal
from ffbbp.e7_mechanism_reference import (
    FAMILIES, MEASURE, compare_bank, default_bank, emit_prob,
    forward_log_evidence, hidden_states, initial_distribution,
    transition_matrix, validate_observations,
)

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'scripts'/'verify_e7_frozen_science.py'


def obs(rows):return [{'epoch':i,'channels':list(y)} for i,y in enumerate(rows)]


def stage(tmp,which,part='SELECT',okay=True):
    cmd=[sys.executable,str(RUN),'--out',str(tmp),'--step',which,'--partition',part]
    cp=subprocess.run(cmd,capture_output=True,text=True,timeout=45)
    if okay:assert cp.returncode==0,cp.stderr
    else:assert cp.returncode!=0
    return cp


def test_mechanism_rows_and_priors_normalize():
    for m in default_bank():
        assert math.fsum(initial_distribution(m))==pytest.approx(1,abs=1e-14)
        assert all(math.fsum(r)==pytest.approx(1,abs=1e-14) for r in transition_matrix(m))
        assert len(hidden_states(m)) in (2,4,8)


def test_emissions_normalize_with_partial_missingness():
    for m in default_bank():
        for hidden in hidden_states(m):
            for mask in [(None,None),(None,0),(1,None),(1,0)]:
                live=[i for i,x in enumerate(mask) if x is not None]
                possibilities=[]
                for choices in product((0,1),repeat=len(live)):
                    row=[None,None]
                    for i,v in zip(live,choices):row[i]=v
                    possibilities.append(emit_prob(m,hidden,row))
                assert math.fsum(possibilities)==pytest.approx(1,abs=1e-13)


def test_all_observation_outcomes_normalize_complete_likelihood():
    for m in default_bank():
        ps=[math.exp(forward_log_evidence(m,obs(sequence)))
            for sequence in product(product((0,1),repeat=2),repeat=2)]
        assert math.fsum(ps)==pytest.approx(1,abs=1e-12)


def test_all_unavailable_not_negative_detection():
    e=obs([(None,None)]*4)
    for m in default_bank():assert forward_log_evidence(m,e)==pytest.approx(0,abs=1e-12)
    a=compare_bank(e)
    assert all(v['posterior_model_probability']==pytest.approx(1/7) for v in a['model_probabilities'].values())
    assert forward_log_evidence(default_bank()[0],obs([(0,0)]))<0


def test_aliases_are_complete_observation_law_equivalent():
    m1,m2=default_bank()[-2:]
    for t in range(1,4):
        for seq in product(product((0,1),repeat=2),repeat=t):
            records=obs(seq)
            assert forward_log_evidence(m1,records)==pytest.approx(forward_log_evidence(m2,records),abs=1e-14)
    out=compare_bank(obs([(1,0),(1,1),(0,0)]))
    assert out['structural_claims']['equivalent_alias_conditional_probability']==pytest.approx([.5,.5],abs=1e-14)
    assert out['structural_claims']['alias_label_if_equivalence_selected']=='NOT_IDENTIFIABLE'


def test_soft_class_total_does_not_count_aliased_field():
    r=compare_bank(obs([(1,1)]*8),holdout_start=5)
    assert r['reference_measure']==MEASURE
    p=r['model_probabilities']
    assert math.fsum(x['posterior_model_probability'] for x in p.values())==pytest.approx(1,abs=1e-13)
    assert r['structural_claims']['physical_field_response_class']==pytest.approx(
      p['physical_field']['posterior_model_probability']+p['field_plus_interaction']['posterior_model_probability'])
    assert math.isfinite(r['no_refit_heldout_log_predictive_density'])


def test_heldout_model_null_difference_is_literal_conditional_evidence():
    o=obs([(1,0),(1,1),(0,0),(1,None),(1,1),(0,1)])
    r=compare_bank(o,holdout_start=3)
    m=default_bank()[0]
    assert r['null_independent_heldout_log_predictive_density']==pytest.approx(
        forward_log_evidence(m,o)-forward_log_evidence(m,o[:3]))


def test_missing_unknown_and_untracked_source_metadata_refuse():
    with pytest.raises(Refusal):compare_bank(obs([(None,2)]))
    with pytest.raises(Refusal):compare_bank([{'epoch':1,'channels':[0,1]}])
    with pytest.raises(Refusal):compare_bank([{'epoch':0,'channels':[0,1],'ground_truth_model':'physical_field'}])
    with pytest.raises(Refusal):compare_bank(obs([(0,1)]*13))


def test_bank_and_priors_frozen_refusals():
    with pytest.raises(Refusal):compare_bank(obs([(0,1)]),bank=default_bank()[:-1])
    with pytest.raises(Refusal):compare_bank(obs([(0,1)]),priors=[.25]*7)
    with pytest.raises(Refusal):compare_bank(obs([(0,1)]),holdout_start=0)


def test_source_separated_freeze_and_heldout_pipeline(tmp_path):
    stage(tmp_path,'freeze')
    stage(tmp_path,'generate')
    rows=[json.loads(s) for s in (tmp_path/'SELECT_OBSERVATIONS_ONLY.jsonl').read_text().splitlines()]
    assert len(rows)==7*8
    assert all(set(row)=={'case_id','partition','source_sha256','observations'} for row in rows)
    assert len({row['case_id'] for row in rows})==len(rows)
    stage(tmp_path,'infer')
    seal=json.loads((tmp_path/'SELECT_INFERENCE_SEAL.json').read_text())
    assert seal['oracle_opened_for_inference'] is False
    stage(tmp_path,'score')
    s=json.loads((tmp_path/'SELECT_SCIENCE_SUMMARY.json').read_text())
    assert s['cases']==56
    assert all(v==8 for v in s['by_generating_family'].values())
    assert s['equivalent_pair_conditional_abstention']
    assert s['accuracy_gate']=='NO_SCIENTIFIC_POWER_GATE_PREDECLARED'
    stage(tmp_path,'infer',okay=False)  # cannot silently rerun on seen holdout


def test_frozen_protocol_mutation_rejected(tmp_path):
    stage(tmp_path,'freeze')
    file=tmp_path/'FROZEN_PROTOCOL.json'
    x=json.loads(file.read_text());x['soft_detection_probability_threshold']=.7
    file.write_text(json.dumps(x))
    stage(tmp_path,'generate',okay=False)


def test_precommitted_source_hash_rejected(tmp_path):
    stage(tmp_path,'freeze')
    file=tmp_path/'PROTOCOL_LOCK.json'
    x=json.loads(file.read_text());x['inference_source_sha256']='f'*64
    file.write_text(json.dumps(x))
    stage(tmp_path,'generate',okay=False)


def test_oracle_cannot_be_used_instead_of_observation_file(tmp_path):
    stage(tmp_path,'freeze');stage(tmp_path,'generate')
    obsfile=tmp_path/'SELECT_OBSERVATIONS_ONLY.jsonl'
    obsfile.write_text((tmp_path/'SELECT_ORACLE_RESTRICTED.jsonl').read_text())
    stage(tmp_path,'infer',okay=False)


def test_duplicate_or_missing_observation_sources_refuse(tmp_path):
    stage(tmp_path,'freeze');stage(tmp_path,'generate')
    p=tmp_path/'SELECT_OBSERVATIONS_ONLY.jsonl'
    p.write_text(p.read_text()+'{}\n')
    stage(tmp_path,'infer',okay=False)


def test_e7_cli_observation_only_parity(tmp_path):
    source=tmp_path/'obs.json';source.write_text(json.dumps(obs([(1,1),(None,1),(0,1),(1,0),(0,0),(1,0),(0,0),(1,1)])))
    target=tmp_path/'posterior.json'
    args=[sys.executable,'-m','ffbbp','e7-mechanism-compare','--observations-json',str(source),'--holdout-start','5','--out',str(target)]
    r=subprocess.run(args,capture_output=True,text=True,cwd=ROOT,timeout=30)
    assert r.returncode==0,r.stderr
    expected=compare_bank(json.loads(source.read_text()),holdout_start=5)
    assert json.loads(target.read_text())==expected
    assert expected['law_limits']['poisson_gaussian_multireturn'] is False


def test_independent_generator_prior_predictive_agreement():
    # Completely separately coded simulator; do not call inference transitions to sample.
    sys.path.insert(0,str(ROOT/'scripts'))
    from e7_independent_generator import sample_world
    for m in default_bank():
        event=obs([(1,1)])
        p=math.exp(forward_log_evidence(m,event))
        observed=sum(sample_world(m.to_dict(),seed*23011+71,epochs=1,dropout=0)[0][0]['channels']==[1,1]
                     for seed in range(2400))/2400
        assert abs(observed-p)<.052,(m.mechanism,p,observed)


def test_independent_complete_history_reference_all_mechanisms():
    from ffbbp.e7_complete_history_oracle import complete_history_log_evidence
    # Independent summation of complete histories, not forward recursion.
    paths=[obs([(0,0),(1,0),(1,1)]), obs([(None,0),(1,None),(0,1)]),
           obs([(None,None),(None,None),(None,None)])]
    for model in default_bank():
        for path in paths:
            exact=complete_history_log_evidence(model,path)
            dp=forward_log_evidence(model,path)
            assert exact==pytest.approx(dp,abs=2e-12),(model.mechanism,exact,dp)


def test_complete_history_reference_work_budget_refusal():
    from ffbbp.e7_complete_history_oracle import complete_history_log_evidence
    with pytest.raises(Refusal):complete_history_log_evidence(default_bank()[1],obs([(0,0)]*4))
    with pytest.raises(Refusal):complete_history_log_evidence(default_bank()[1],obs([(0,0)]*3),max_histories=2)
