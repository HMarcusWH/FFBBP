"""W2/W3 limited C05/C06/C07 factor ancestry & status nonalias; no posterior claims."""
import copy,json
from dataclasses import replace
from pathlib import Path
import pytest
from ffbbp.common import Refusal,digest
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch
from ffbbp.w2w3_selected_case_pilot import _assert_case,joint_factor_graph,conditional_probe,CASE_VALUES
from scripts.W2W3_RUN_PREREG_C05_C06_C07 import run
ROOT=Path(__file__).resolve().parents[1]
PROTO=json.loads((ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_text())
CASES={x['id']:x for x in PROTO['cases'] if x['id'] in CASE_VALUES}
convert=lambda x:tuple(convert(y) for y in x) if isinstance(x,list) else x
WORLDS=tuple(convert(w) for w in PROTO['reference_worlds'][:2])

@pytest.mark.parametrize('case_id,expected',[('C05_B1_scheduled_missing','SCHEDULED_MISSING'),('C06_B1_unavailable_unscheduled','UNAVAILABLE'),('C07_B1_empty','ACTIVE')])
def test_frozen_C05_C06_C07_opportunity_statuses(case_id,expected):
    m,p,epochs=_assert_case(CASES[case_id])
    assert [ep.epoch.epoch for ep in epochs]==[0,1]
    assert epochs[1].status('A')=='ACTIVE' and epochs[1].status('B')==expected
    graph,rows=joint_factor_graph(m,p,epochs)
    assert len(graph.factors)==2 and all(row['model_transition_count_increment']==t for t,row in enumerate(rows))
    assert rows[1]['source_roots']==(1 if case_id=='C06_B1_unavailable_unscheduled' else 2)
    assert all(row['joint_factor'] for row in rows)
    assert len({op.event_time for op in epochs[1].epoch.opportunities})==1

@pytest.mark.parametrize('case_id',list(CASE_VALUES))
def test_conditional_comparisons_not_posterior(case_id):
    r=conditional_probe(CASES[case_id],WORLDS)
    assert len(r['conditional_world_epoch_checks'])==4
    assert all(x['A_B_match'] for x in r['conditional_world_epoch_checks'])
    assert r['mandatory_abstention'] is True and r['H_G_integrated_general_posterior_qualified'] is False
    assert r['complete_history_posterior_or_TV_certified'] is False
    assert r['shared_nuisance_marginalized_once_per_epoch'] is True


def test_prereg_source_stage_byte_replay():
    actual=run()
    frozen=json.loads((ROOT/'evidence/w2w3_selected_case_pilot/W2W3_C05_C06_C07_CONDITIONAL_PROBES.json').read_text())
    assert actual==frozen and actual['source_A_B_checks']==12
    assert actual['scheduled_missing_vs_unscheduled_vs_active_empty_distinct'] is True
    assert actual['original_first_epoch_unchanged'] is True

@pytest.mark.parametrize('k,v',[('model_digest','f'*64),('profile_digest','bad'),('observation_digest','bad'),('change_value',[1,'B','wrong']),('id','not-a-case')])
def test_wrong_source_or_kind_fails(k,v):
    c=copy.deepcopy(CASES['C06_B1_unavailable_unscheduled']);c[k]=v
    with pytest.raises(Refusal):_assert_case(c)


def test_c06_unavailable_cannot_be_treated_as_negative_return():
    c=copy.deepcopy(CASES['C06_B1_unavailable_unscheduled'])
    t1=c['epochs'][1]
    op=next(x for x in t1['epoch']['opportunities'] if x['sensor_id']=='B')
    op['status']='ACTIVE'
    c['observation_digest']=digest(c['epochs'])
    with pytest.raises(Refusal,match='reporting law changed'):_assert_case(c)


def test_duplicate_raw_origin_across_physical_epochs_is_refused():
    m,p,e=_assert_case(CASES['C07_B1_empty'])
    orig=e[0].epoch.opportunities[0].raw_origin_sha256
    later=list(e[1].epoch.opportunities)
    later[0]=replace(later[0],raw_origin_sha256=orig)
    newepoch=replace(e[1],epoch=replace(e[1].epoch,opportunities=tuple(later)))
    with pytest.raises(Refusal):joint_factor_graph(m,p,(e[0],newepoch))


def test_forbidden_eval_partition_rejected():
    c=copy.deepcopy(CASES['C07_B1_empty'])
    c['epochs'][1]['epoch']['opportunities'][0]['partition']='AUDIT'
    c['observation_digest']=digest(c['epochs'])
    with pytest.raises(Refusal,match='EXPERIMENT'):_assert_case(c)


def test_duplicate_factor_is_idempotent_and_no_hard_claim():
    m,p,e=_assert_case(CASES['C05_B1_scheduled_missing'])
    g,_=joint_factor_graph(m,p,e)
    n=next(iter(g.factors))
    assert g.admit_factor(n,model_digest=m.model_digest,epoch=g.factors[n]['epoch']) is False
    r=conditional_probe(CASES['C05_B1_scheduled_missing'],WORLDS)
    assert r['operational_or_actor_identification_authority'] is False
