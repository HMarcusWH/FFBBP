"""D5: exact-real source mathematical bounds; not a source float q2 certificate."""
import copy
import json
import math
import random
from fractions import Fraction as F
from pathlib import Path

import pytest

from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import (
    SelectedGaussianProfile, SelectedGaussianEpoch, selected_epoch_likelihood)
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_d5_envelopes import (
    exact_source_observation_upper, posterior_zero_birth_event_envelope,
    structural_cardinality_evidence_upper, sharpened_zero_birth_posterior_envelope,
    finite_partition_interval_posterior, _exact_population_unnormalized_rows,
    _count_conditioned_epoch_upper,
)

BASE=Path(__file__).resolve().parents[1]
P0=BASE/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'
P1=BASE/'evidence/e7_e3g_d4_research/SCENARIO_T2_Q2_ONE_MARK_SYNTHETIC.json'


def load(path=P0):
    s=json.loads(path.read_text())
    m=GaussianGroupBridgeModel.from_dict(s['model'])
    p=SelectedGaussianProfile.from_dict(s['profile'])
    e=tuple(SelectedGaussianEpoch.from_dict(t) for t in s['epochs'])
    return m,e,p


@pytest.mark.parametrize('path,minimum',[(P0,F(18,100)),(P1,F(1,100))])
def test_source_real_nonvacuous_zero_birth_posterior_minimum(path,minimum):
    m,e,p=load(path)
    r=sharpened_zero_birth_posterior_envelope(m,e,p)
    low=F(r['zero_birth_two_epoch_posterior_lower_exact'])
    up=F(r['all_world_evidence_upper_exact'])
    assert 0<minimum<low<1
    assert 0<F(r['zero_birth_joint_numerator_lower_exact'])<=up
    assert F(r['at_least_one_birth_posterior_upper_exact'])+low==1
    assert r['claim']=='SOFT_ONLY' and r['decision'].startswith('ABSTAIN')
    assert r['ideal_continuous_W_and_normalized_q_grid_covered']
    assert r['rounded_source_two_epoch_q2_posterior_error_certified']==False
    assert r['source_transition_binary64_all_arcs_certified']==False
    assert r['physical_sources_calibrated']==False


@pytest.mark.parametrize('path', [P0,P1])
def test_count_envelope_stronger_than_model_free_upper(path):
    m,e,p=load(path)
    a=posterior_zero_birth_event_envelope(m,e,p)
    b=sharpened_zero_birth_posterior_envelope(m,e,p)
    assert F(b['all_world_evidence_upper_exact'])<F(a['all_world_evidence_upper_exact'])
    assert F(b['zero_birth_two_epoch_posterior_lower_exact'])>F(a['zero_birth_two_epoch_posterior_lower_exact'])
    assert len(b['structural_count_upper']['first_epoch_count_contribution_envelopes'])==3
    assert len(b['measurement_upper']['source_factors'])==4


@pytest.mark.parametrize('path,qreport',[(P0,'SOURCE_T2_Q2.json'),(P1,'SOURCE_T2_Q2_MARKED.json')])
def test_q2_numeric_inside_structural_source_model_envelope_is_only_diagnostic(path,qreport):
    m,e,p=load(path)
    r=sharpened_zero_birth_posterior_envelope(m,e,p)
    report=json.loads((BASE/'evidence/e7_e3g_d4_research'/qreport).read_text())
    observed=F.from_float(report['numeric_T2']['joint_T2_event_density_binary64'])
    assert observed<F(r['all_world_evidence_upper_exact'])
    assert observed>F(r['zero_birth_joint_numerator_lower_exact'])
    assert r['rounded_source_two_epoch_q2_posterior_error_certified'] is False


def test_shared_sign_exact_probabilities_once_and_missing_not_unavailable():
    m,e,p=load()
    expected_rho=F.from_float(p.shared_state_probability)
    assert (F(1)-expected_rho)+expected_rho/2+expected_rho/2==1
    assert e[0].status('A')=='SCHEDULED_MISSING' and e[0].status('B')=='ACTIVE'
    assert F(exact_source_observation_upper(m,e,p)['source_factors'][0]['upper_exact'])<1
    assert _count_conditioned_epoch_upper(m,e[0],p,0)!=F(1)


def test_count_n_bound_dominates_sampled_source_world_likelihoods_both_epochs():
    m,e,p=load(P1)
    initial=transition_row(m,None,2)
    for ep in e:
        bounds={n:_count_conditioned_epoch_upper(m,ep,p,n) for n in (0,1,2)}
        for world,weight in initial[::37]:
            n=len(world[0][2]);lik=selected_epoch_likelihood(m,world,ep,p,'A')
            assert lik>=0 and F.from_float(lik)<bounds[n]


def test_structural_prior_rows_consistent_with_frozen_B016_count_probabilities():
    m,e,p=load();b=m.group.base
    old_options=[((),(),0),((0,),((0,),),1),((1,),((0,),),1),
             ((0,1),((0,),(1,)),2),((1,0),((0,1),),2)]
    for sites,groups,next_id in old_options:
        old=None if next_id==0 else (0,next_id,tuple((i,s,0) for i,s in enumerate(sites)),groups)
        expected=b.population_kernel(old)
        rows=_exact_population_unnormalized_rows(b,sites,groups,next_id)
        den_lo=sum(lo for n,lo,hi in rows);den_hi=sum(hi for n,lo,hi in rows)
        for n in (0,1,2):
            low=sum(lo for k,lo,hi in rows if k==n)/den_hi
            high=sum(hi for k,lo,hi in rows if k==n)/den_lo
            value=math.fsum(prob for surv,k,prob in expected if len(surv)+k==n)
            # These tight exact-real mathematical brackets are NOT source-binary64
            # enclosures. A rounded float can lie just outside by one ulp.
            v=F.from_float(value)
            discrepancy=max(F(0),low-v,v-high)
            assert discrepancy<F(1,10**12)


def test_toy_exact_partition_posterior_contains_all_rational_worlds():
    rng=random.Random(77881)
    for _ in range(55):
        exact=[];rows=[]
        for i in range(5):
            weight=F(rng.randint(0,30),100)
            slack=F(rng.randint(0,10),1000)
            event=i%2==0
            exact.append((event,weight))
            rows.append({'id':f'world_{i}','event':event,
                         'lower':str(max(F(0),weight-slack)),
                         'upper':str(weight+slack)})
        if sum(w for event,w in exact)==0:continue
        t=finite_partition_interval_posterior(rows,expected_count=5)
        posterior=sum(w for ev,w in exact if ev)/sum(w for ev,w in exact)
        assert F(t['lower_exact'])<=posterior<=F(t['upper_exact'])
        assert not t['source_all_1153156_arcs_have_bounds']


@pytest.mark.parametrize('malformation', ['missing','duplicate','badbool','negative','reversed','extra','zero','few'])
def test_interval_ledger_fail_closed(malformation):
    rows=[{'id':'a','event':True,'lower':'1/4','upper':'1/3'},
          {'id':'b','event':False,'lower':'1/6','upper':'1/2'}]
    if malformation=='missing':rows[0].pop('upper')
    elif malformation=='duplicate':rows[1]['id']='a'
    elif malformation=='badbool':rows[1]['event']=1
    elif malformation=='negative':rows[0]['lower']='-2'
    elif malformation=='reversed':rows[0]['lower']='2'
    elif malformation=='extra':rows[0]['oracle_truth']=True
    elif malformation=='zero':rows=[{'id':'a','event':False,'lower':'0','upper':'1'}]
    elif malformation=='few':rows=rows[:1]
    with pytest.raises(Refusal):finite_partition_interval_posterior(rows,expected_count=2)


def test_bounded_poisson_denominator_and_exact_refusal_on_unsupported_marks():
    s=json.loads(P1.read_text())
    s['epochs'][0]['epoch']['opportunities'][1]['marks']=[[.25],[.35],[.45]]
    m=GaussianGroupBridgeModel.from_dict(s['model'])
    e=tuple(SelectedGaussianEpoch.from_dict(ep) for ep in s['epochs'])
    p=SelectedGaussianProfile.from_dict(s['profile'])
    with pytest.raises(Refusal):structural_cardinality_evidence_upper(m,e,p)


def test_original_two_entity_q2_research_refusal_never_changed():
    from ffbbp.e7_e3g_population_quadrature import filter_population
    m,e,p=load()
    with pytest.raises(Refusal):filter_population(m,e,p,2)


def test_observation_only_public_surface_matches_structural_proof():
    from ffbbp.e7_e3g_d5_envelopes import from_observation_only_scenario
    for pth in (P0,P1):
        sc=json.loads(pth.read_text())
        assert from_observation_only_scenario(sc)['model_sha256']==load(pth)[0].model_digest


@pytest.mark.parametrize('bad', [
    'oracle_hidden_path','true_field_labels','unknown_calibration','source_authenticity_verified'
])
def test_d5_rejects_oracle_and_false_calibration_fields(bad):
    from ffbbp.e7_e3g_d5_envelopes import from_observation_only_scenario
    s=json.loads(P0.read_text());s[bad]=True
    with pytest.raises(Refusal):from_observation_only_scenario(s)


def test_no_auto_quadrature_or_production_reclassification():
    from ffbbp.e7_e3g_d5_envelopes import from_observation_only_scenario
    s=json.loads(P0.read_text())
    s['quadrature_order']=3
    r=from_observation_only_scenario(s)
    assert r['claim']=='SOFT_ONLY' and r['decision'].startswith('ABSTAIN')
    assert not r['rounded_source_two_epoch_q2_posterior_error_certified']
    s['quadrature_order']=4
    with pytest.raises(Refusal):from_observation_only_scenario(s)
