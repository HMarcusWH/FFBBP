"""D24U additional exact-rational q2 a posteriori tests, no general TV claim."""
from pathlib import Path
from fractions import Fraction as F
import json,copy
import pytest
from scripts.D24U_Q2_A_POSTERIORI_COMPOSE import compose
from scripts.D24U_INDEPENDENT_Q2_AUDIT import independently_verify
ROOT=Path(__file__).resolve().parents[1]

def items():
    e=ROOT/'evidence'
    ps=(e/'e7_e3g_d24q_research/D24Q_TERMINAL_CERTIFICATE.json',
        e/'e7_e3g_d24u_research/D24U_C07_HISTORY_AND_POSTERIOR_CERTIFICATE.json',
        e/'e7_e3g_d24u_research/D24U_C07_Q2_NUMERIC_DIAGNOSTIC.json',
        e/'e7_e3g_d24u_research/D24U_C07_Q2_A_POSTERIORI_ERROR_CERTIFICATE.json')
    return tuple(json.loads(p.read_text()) for p in ps)

def test_source_recomposition_exact_agrees():
    old,new,q2,cert=items()
    assert compose(old,new,q2)==cert
    assert cert['new_case_continuous_vs_reported_source_q2_TV_upper_display']<0.5
    assert cert['new_case_source_binary64_to_ideal_q2_a_posteriori_TV_upper_display']<0.5
    assert cert['new_case_direct_source_operation_roundoff_budget_derived'] is False

def test_independent_q2_exact():
    a=items()
    z=independently_verify(*a)
    assert z['new_ideal_q2_posterior_coordinates_checked']==3
    assert z['complete_source_q2_arcs']==1153156
    assert z['not_direct_operation_roundoff_proof'] is True

def test_reported_category_simplex_exact_fraction():
    _,_,_,a=items()
    p={k:F(v) for k,v in a['reported_binary64_categorical_rationals'].items()}
    assert set(p)=={'0','1','2'} and sum(p.values(),F())==1
    assert all(0<=x<=1 for x in p.values())

def test_observation_counted_only_as_c07():
    old,new,q2,c=items()
    assert q2['observations_sha256']==new['new_observation_sha256']==c['new_observation_sha256']
    assert q2['model_sha256']==old['model_sha256'] and q2['profile_sha256']==old['profile_sha256']
    assert q2['source_float_error_enclosure'] is False

@pytest.mark.parametrize('mutate',[
    lambda a:a[2].__setitem__('diagnostic_case_id','C05_B1_scheduled_missing'),
    lambda a:a[2].__setitem__('posterior_live_binary64',0.9),
    lambda a:a[2].__setitem__('full_transition_arcs',1153155),
    lambda a:a[1].__setitem__('new_TV_vs_q2_error_certified',True),
    lambda a:a[3].__setitem__('new_case_continuous_vs_reported_source_q2_TV_upper_exact','0'),
    lambda a:a[3].__setitem__('new_case_direct_source_operation_roundoff_budget_derived',True),
    lambda a:a[0]['terminal_probabilities']['1'].__setitem__('D12_allowance_exact','1'),
])
def test_bad_claim_or_changed_q2_refused(mutate):
    z=list(copy.deepcopy(items()));mutate(z)
    with pytest.raises((ValueError,AssertionError,KeyError)):
        independently_verify(*z)
