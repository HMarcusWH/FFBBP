"""D24U: one preregistered altered observation, no new q2 TV promotion."""
import copy,json
from pathlib import Path
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d24u_likelihood_transport import certify,COUNT,SCHEMA
from scripts.D24U_INDEPENDENT_FRACTION_CHECK import independently_check
ROOT=Path(__file__).resolve().parents[1]

def files():
    e=ROOT/'evidence'
    p=json.loads((e/'e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_text())
    q=json.loads((e/'e7_e3g_d24q_research/D24Q_TERMINAL_CERTIFICATE.json').read_text())
    c=json.loads((e/'e7_e3g_d24u_research/D24U_C07_HISTORY_AND_POSTERIOR_CERTIFICATE.json').read_text())
    return p,q,c

def test_source_bound_and_positive_all_histories():
    p,q,c=files();z=certify(p,q)
    assert z==c and z['schema']==SCHEMA and set(z['complete_disjoint_ten_history_evidence_enclosures'])==set(COUNT)
    assert F(z['total_evidence_lower_exact'])>0
    assert not z['new_source_specific_continuous_beta_numerical_quadrature_run']
    assert not z['new_TV_vs_q2_error_certified']

def test_source_free_rational_global_interval_verification():
    p,q,c=files();v=independently_check(p,q,c)
    assert v['independent_global_field_nuisance_count_bounds_checked']==18
    assert v['exact_history_recomposition_checked']==10
    assert v['full_new_TV_error_certified'] is False

def test_terminal_posterior_all_exact_and_pos():
    _,_,c=files()
    for k,v in c['terminal_posterior_count_enclosures'].items():
        assert k in ('0','1','2') and 0<F(v['lower_exact'])<=F(v['upper_exact'])<=1
    lo=F(c['total_evidence_lower_exact']);hi=F(c['total_evidence_upper_exact']);assert 0<lo<=hi

def test_preregistered_target_not_original():
    p,q,c=files();cases={c['id']:c for c in p['cases']}
    assert c['primary_case_id']=='C07_B1_empty'
    assert c['new_observation_sha256']==cases['C07_B1_empty']['observation_digest']
    assert c['old_observation_sha256']==q['observations_sha256']
    assert c['new_observation_sha256']!=c['old_observation_sha256']

def test_original_d24q_tv_not_imported():
    _,q,c=files()
    assert q['D24Q_tv_upper_display']==0.09322728229687988
    assert c['D24Q_tv_not_transferred'] is True
    assert c['new_source_finite_q2_binary64_allowance_derived'] is False
    assert c['new_finite_q2_reference_executed'] is False

@pytest.mark.parametrize('edit',[
    lambda p,q: q['all_histories']['0_births_0_late'].__setitem__('lower_exact','0'),
    lambda p,q: q.__setitem__('claim','OPERATIONAL'),
    lambda p,q: q.__setitem__('observations_sha256','a'*64),
    lambda p,q: p['cases'][7].__setitem__('id','C05_B1_scheduled_missing'),
    lambda p,q: p['cases'][7]['epochs'][1]['epoch']['opportunities'][1].__setitem__('status','UNAVAILABLE'),
    lambda p,q: p['cases'][7]['profile']['sensors']['B'].__setitem__('report_empty',0),
    lambda p,q: p.__setitem__('pre_execution_digest','b'*64),
    lambda p,q: p['cases'][0]['epochs'][0]['epoch']['opportunities'][1].__setitem__('marks',[[0.1]]),
])
def test_reject_tampered_authority_or_observation(edit):
    p,q,c=files();p=copy.deepcopy(p);q=copy.deepcopy(q);edit(p,q)
    with pytest.raises((Refusal,ValueError,KeyError,AssertionError)):certify(p,q)

@pytest.mark.parametrize('edit',[
    lambda c:c['complete_disjoint_ten_history_evidence_enclosures'].pop('0_births_0_late'),
    lambda c:c['terminal_posterior_count_enclosures']['0'].__setitem__('upper_exact','1'),
    lambda c:c['history_count_to_ratio_intervals']['1'].__setitem__('lower_exact','0'),
    lambda c:c.__setitem__('new_TV_vs_q2_error_certified',True),
    lambda c:c.__setitem__('comparison_complete_posterior_computed',True),
])
def test_independent_verifier_rejects_forged_result(edit):
    p,q,c=files();c=copy.deepcopy(c);edit(c)
    with pytest.raises((AssertionError,KeyError,ValueError)):independently_check(p,q,c)

def test_positive_mixture_ratio_theorem_fraction():
    # For arbitrary positive weights, min/max per-sign ratios enclose their mixture.
    for weights in [(F(1),F(2),F(3)),(F(1,4),F(5,8),F(3,16))]:
        ratios=(F(1,7),F(4,3),F(11,5))
        ratio=sum((w*r for w,r in zip(weights,ratios)),F())/sum(weights,F())
        assert min(ratios)<=ratio<=max(ratios)
