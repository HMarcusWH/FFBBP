"""Prove original B068 bypass cannot become a final release authorization."""
from pathlib import Path
import copy,json
import pytest
from tools import p0_release_coverage_guard as g
ROOT=Path(__file__).resolve().parents[1] /'release'
@pytest.fixture
def artifacts():
    raw=(ROOT/'FULL_BACKLOG_CANONICAL.json').read_bytes()
    return json.loads(raw),raw,json.loads((ROOT/'P0_ACCEPTANCE_REGISTER.json').read_text())

def test_current_unqualified_state_denied(artifacts):
    b,raw,r=artifacts
    report=g.check(b,raw,r)
    assert report['result']=='DENY_FULL_RELEASE'
    assert len(report['incomplete_tasks'])==74
    assert len(report['incomplete_e_gates'])==10
    assert len(report['incomplete_m_obligations'])==14
    assert len(report['known_historical_B068_missing_ancestors'])==14

def test_complete_graph_covers_every_original_and_supplemental_task(artifacts):
    b,raw,r=artifacts
    assert len(g.structural(b,raw)[0])==68
    assert len(g.structural(b,raw)[1])==6
    assert 'F005' in g._closure(b['dependency_graphs']['integrated_proposed'],'B068')

def test_deleted_task_register_fails_hard(artifacts):
    b,raw,r=artifacts;r['tasks'].pop('B009')
    with pytest.raises(g.ContractInvalid):g.check(b,raw,r)

def test_claiming_b068_alone_does_not_authorize_release(artifacts):
    b,raw,r=artifacts;r['tasks']['B068'].update({'status':'RELEASE_ACCEPTED','accepted_in':'forged',
      'independent_reviewer':'forged','implementation_evidence':['a'],'qualification_evidence':['b']})
    assert g.check(b,raw,r)['result']=='DENY_FULL_RELEASE'

def test_scope_disposition_cannot_replace_scientific_acceptance(artifacts):
    b,raw,r=artifacts;r['profiles']['C_OVERDISPERSED_LGCP']['scope_decision']='OUT_OF_SCOPE'
    assert 'C_OVERDISPERSED_LGCP' in g.check(b,raw,r)['unqualified_or_unresolved_profiles']

def test_all73_claims_without_independent_evidence_denied(artifacts):
    b,raw,r=artifacts
    for x in r['tasks'].values():x['status']='RELEASE_ACCEPTED'
    assert g.check(b,raw,r)['result']=='DENY_FULL_RELEASE'

def test_artifact_hash_lock_rejects_modified_backlog(artifacts):
    b,raw,r=artifacts
    with pytest.raises(g.ContractInvalid):g.check(b,raw+b' ',r)

def test_synthetic_all_complete_is_only_structural_condition(artifacts):
    b,raw,r=artifacts
    for k,x in r['tasks'].items():x.update(status='RELEASE_ACCEPTED',accepted_in='synthetic-test',
       independent_reviewer='synthetic-other-reviewer',implementation_evidence=['synthetic-implementation'],qualification_evidence=['synthetic-evidence'])
    for x in r['architecture_gates'].values():x.update(status='RELEASE_ACCEPTED',evidence=['synthetic-evidence'])
    for x in r['mathematical_obligations'].values():x.update(status='RELEASE_ACCEPTED',evidence=['synthetic-evidence'])
    for x in r['profiles'].values():x['status']='RELEASE_ACCEPTED'
    a=g.check(b,raw,r)
    assert a['result']=='ALLOW_STRUCTURAL_RELEASE_COVERAGE_ONLY' and not a['is_scientific_certification']
