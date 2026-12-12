"""Independent sealed-witness verifier mutation and source/proposal refusal tests."""
from __future__ import annotations
from pathlib import Path
from copy import deepcopy
import json,pytest
from tools.verify_d24ba_bundle import check,Refusal
from tools.verify_d24ba_independent import review

WITNESS=Path(__file__).parents[1]/'evidence/d24ba_native_joint/D24BA_FROZEN_COMMON_LAW_WITNESS.json'

@pytest.fixture
def witness():return json.loads(WITNESS.read_text())

def verify_tmp(d,tmp_path):
    p=tmp_path/'forged.json';p.write_text(json.dumps(d,sort_keys=True))
    return check(p)

def test_complete_d24ba_sealed_scoped_witness():
    result=check(WITNESS)
    assert result['status']=='PASS_SCOPED_D24BA_INDEPENDENT_REFERENCES_ONLY'
    assert result['revisioned_events']==6
    assert len(result['scenarios_independently_matched'])==27
    assert result['worker_proposal_cases']==['C','O']

@pytest.mark.parametrize('modify',[
    lambda d:d['scenarios'][1]['producer'].update(evidence_density=d['scenarios'][1]['producer']['evidence_density']*1.2),
    lambda d:d['scenarios'][4]['producer']['X_posterior_mean'].__setitem__(0,10.),
    lambda d:d['revisioned_events'][2].update(journal_tip='injected'),
    lambda d:d['revisioned_events'][3]['event_record'].update(model_digest='outside-model'),
    lambda d:d['revisioned_events'][5]['snapshot']['result']['posterior_marginals'].update(F1_HIGH=1.),
    lambda d:d['worker_proposal_bridge']['workers']['C']['values']['epoch_count_factors'][0].__setitem__(0,20.),
    lambda d:d['worker_proposal_bridge']['workers']['O']['values']['conditional_gaussians']['1:0']['covariance'][0].__setitem__(0,100.),
    lambda d:d['worker_proposal_bridge']['workers']['O'].update(posterior_permission=True),
    lambda d:d.update(no_full_68_task_acceptance=False),
    lambda d:d.update(worker_process_not_security_sandbox=False),
    lambda d:d.update(model_digest='unknown-source'),
    lambda d:d.update(parent_B017_C06_C08_count_TV_unchanged=[0,0]),
])
def test_hostile_modified_witness_refused(modify,witness,tmp_path):
    modify(witness)
    with pytest.raises((Refusal,ValueError,TypeError,KeyError,IndexError,AssertionError)):
        verify_tmp(witness,tmp_path)

def test_correction_changes_active_source_only_not_historical_events(witness):
    records=witness['revisioned_events']
    assert [r['family'] for r in records]==['HG','C','O','O','C','HG']
    assert [r['revision'] for r in records]==[1,1,1,2,2,2]
    assert [r['generation'] for r in records]==list(range(1,7))
    assert records[4]['snapshot']['source_revisions']['C']['revision']==2
    assert records[4]['snapshot']['source_revisions']['HG']['revision']==1
    assert records[5]['snapshot']['source_revisions']['HG']['revision']==2

def test_held_out_mixed_status_witness_tamper_not_admitted(witness,tmp_path):
    witness['scenarios'][3]['bundle']['HG']['epochs'][1]['opportunities'][1]['status']='UNAVAILABLE'
    with pytest.raises((Refusal,ValueError)):
        verify_tmp(witness,tmp_path)
