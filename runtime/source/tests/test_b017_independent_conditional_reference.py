"""B017 original-model conditional reference: no native source kernel used in computation."""
from pathlib import Path
from collections import defaultdict
from math import fsum,isclose
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_independent_conditional_reference import (
    case_from_frozen_protocol, reconstructed_row, independent_epoch_likelihood,
    conditional_joint, _epoch_components, PROTOCOL_SHA, MODEL_DIGEST, CASE_DIGESTS)
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood

PROTOCOL=Path(__file__).resolve().parents[1]/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'

@pytest.fixture(scope='module')
def case_c06():
    return case_from_frozen_protocol(PROTOCOL,'C06_B1_unavailable_unscheduled')

@pytest.fixture(scope='module')
def case_c08():
    return case_from_frozen_protocol(PROTOCOL,'C08_B1_shift_minus025')

@pytest.fixture(scope='module')
def initial(case_c06):
    m,_,_=case_c06
    return transition_row(m,None,2)

def close(a,b):
    assert isclose(a,b,rel_tol=8e-13,abs_tol=1e-15),(a,b)

def compare_rows(a,b):
    assert set(a)==set(b)
    assert len(a)==len(b)
    assert all(p>0 for p in a.values())
    assert sum(a.values())==pytest.approx(1,abs=1e-12)
    for s in a:close(a[s],b[s])

def test_frozen_case_source_pins_and_nonalias(case_c06,case_c08):
    m,p,eps=case_c06
    assert m.model_digest == MODEL_DIGEST
    assert [e.status('B') for e in eps]==['ACTIVE','UNAVAILABLE']
    assert [e.status('B') for e in case_c08[2]]==['ACTIVE','ACTIVE']
    assert case_c08[2][1].epoch.opportunities[1].marks==((-0.25,),)
    with pytest.raises(Refusal):case_from_frozen_protocol(PROTOCOL,'C05_B1_scheduled_missing')

def test_independent_initial_prior_complete(case_c06):
    m,_,_=case_c06
    # This compares independent enumeration for all 1058 initial original-model states.
    from_source=dict(transition_row(m,None,2))
    compare_rows(reconstructed_row(m,None),from_source)
    assert len(from_source)==1058

@pytest.mark.parametrize('parent_index',[0,1,-1])
def test_independent_original_conditional_transitions(case_c06,initial,parent_index):
    m,_,_=case_c06
    parent=initial[parent_index][0]
    compare_rows(reconstructed_row(m,parent),dict(transition_row(m,parent,2)))
    assert len(reconstructed_row(m,parent)) in (1058,1090)

@pytest.mark.parametrize('case_name',['C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'])
def test_independent_observation_laws_for_sampled_real_source_states(case_name,initial):
    m,p,eps=case_from_frozen_protocol(PROTOCOL,case_name)
    for idx in (0,1,-1):
        w=initial[idx][0]
        for epoch in eps:
            close(independent_epoch_likelihood(m,p,epoch,w),selected_epoch_likelihood(m,w,epoch,p,'B'))

@pytest.mark.parametrize('case_name',['C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'])
def test_independent_conditional_joint_and_source_reference(case_name,initial):
    m,p,epochs=case_from_frozen_protocol(PROTOCOL,case_name)
    parent=initial[-1][0]  # frozen original B017 two-entity prior support
    out=conditional_joint(m,p,epochs,parent)
    assert out['conditional_children']==1090
    assert out['full_source_initial_prior_integrated'] is False
    assert out['complete_continuous_beta_error_certified'] is False
    assert out['sampled_or_simplified_generating_law'] is False
    assert sum(out['terminal_count'].values())==pytest.approx(1,abs=2e-12)
    assert sum(out['terminal_nuisance'].values())==pytest.approx(1,abs=2e-12)
    assert sum(out['terminal_origin'].values())==pytest.approx(1,abs=2e-12)
    if case_name.startswith('C08'):
        assert len(out['terminal_origin'])>=3
        assert any('ENTITY_' in key for key in out['terminal_origin'])
        assert any('CLUTTER' in key for key in out['terminal_origin'])
    else:
        assert len(out['terminal_origin'])==1
    # Separately structured source enumeration and Janossy B, independently from oracle.
    source_row=transition_row(m,parent,2)
    l0=selected_epoch_likelihood(m,parent,epochs[0],p,'B')
    terms=[];counts=defaultdict(float)
    for child,tr in source_row:
        mass=tr*selected_epoch_likelihood(m,child,epochs[1],p,'B')
        terms.append(mass)
        counts[len(child[0][2])]+=mass
    source_evidence=l0*fsum(terms)
    close(out['conditional_evidence'],source_evidence)
    for k,v in counts.items():close(out['terminal_count'][str(k)],v/fsum(terms))

def test_mutated_frozen_source_refused(tmp_path):
    raw=PROTOCOL.read_bytes()
    p=tmp_path/'modified.json';p.write_bytes(raw+b'\n')
    with pytest.raises(Refusal,match='D24R bytes'):
        case_from_frozen_protocol(p,'C06_B1_unavailable_unscheduled')

@pytest.mark.parametrize('case_name',['C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'])
def test_independent_full_original_B017_finite_q2(case_name):
    import json
    from fractions import Fraction
    from ffbbp.b017_independent_conditional_reference import full_frozen_finite_q2_joint
    m,p,epochs=case_from_frozen_protocol(PROTOCOL,case_name)
    o=full_frozen_finite_q2_joint(m,p,epochs)
    assert o['transition_arcs']==1153156
    assert o['initial_states']==1058
    assert o['full_original_two_epoch_finite_q2_support']
    assert o['q2_nodes_numeric_error_certified'] is False
    assert o['complete_continuous_beta_error_certified'] is False
    assert sum(o['terminal_count'].values())==pytest.approx(1,abs=2e-10)
    root=Path(__file__).resolve().parents[1]
    if case_name.startswith('C06'):
        benchmark=json.loads((root/'evidence/w0w6_research_delta/W3_B017_C06_FINITE_Q2_NATIVE_JOINT_PATH_POSTERIOR.json').read_text())
        assert o['source_model_evidence']==pytest.approx(benchmark['posterior_event_density'],rel=2e-10)
        for label,num in benchmark['terminal_count'].items():
            assert o['terminal_count'][label]==pytest.approx(num,rel=2e-10,abs=5e-12)
        for label,num in benchmark['joint_posterior_group_field_t1'].items():
            assert o['terminal_group_field'][label]==pytest.approx(num,rel=2e-10,abs=5e-12)
    else:
        benchmark=json.loads((root/'evidence/w0w6_research_delta/D24AD3_C08_FULL_TEN_HISTORY_MARKED_FINITE_Q2_EMITTED_FACTORS.json').read_text())
        for label,exact in benchmark['terminal_count_source_emitted_factor_exact'].items():
            assert o['terminal_count'][label]==pytest.approx(float(Fraction(exact)),rel=2e-10,abs=5e-12)
        assert len(o['terminal_origin'])>=3
