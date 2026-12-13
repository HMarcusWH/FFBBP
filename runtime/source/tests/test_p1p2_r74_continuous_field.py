"""R7.4 bounded mathematical implementation tests; NOT scientific qualification."""
from __future__ import annotations
import copy
import itertools
import json
import math
from pathlib import Path
import numpy as np
import pytest
from ffbbp import p1p2_r74_contract as C
from ffbbp import p1p2_r74_ref_a as A
from ffbbp_research_reference import p1p2_r74_oracle_b as B
from ffbbp_research_reference import p1p2_r74_analytic_witness as W
from scripts.p1p2_r74_compare import compare

ROOT=Path(__file__).parent.parent
CASES=sorted((ROOT/'research_cases').glob('R74_CASE_*.json'))
assert len(CASES)==10


def case(key='A_CROSS_EPOCH_FOUR_OPPORTUNITIES'):
    return json.loads(next(p for p in CASES if key in p.stem).read_text())


@pytest.mark.parametrize('p',CASES,ids=lambda x:x.stem)
def test_full_origin_gaussian_A_B_independent_evidence_and_moments(p):
    result=compare(json.loads(p.read_text()))
    assert result['status']=='PASS_SCOPED_R74_A_B_FULL_JOINT_REPRESENTED_POSTERIOR'
    assert result['absolute_log_evidence_difference']<2e-11
    assert max(result['max_differences'].values())<2e-11
    assert max(result['common_posterior_differences'].values())<2e-11
    assert result['field_representation']=='CONTINUOUS_GAUSSIAN_MARKOV_TWO_EPOCH'
    assert not result['runtime_registered'] and not result['science_qualified']
    assert result['programme_release']=='DENY_FULL_RELEASE'


@pytest.mark.parametrize('p',CASES,ids=lambda x:x.stem)
def test_full_gaussian_components_numerically_valid_and_source_typed(p):
    c=json.loads(p.read_text());aa=A.solve(c);bb=B.solve(c)
    for a in (aa,bb):
        assert a['model_identity']==C.model_identity(c)
        assert a['observation_identity']==C.observation_identity(c)
        assert a['common_coordinates']==['F0','F1','Z','B0','B1']
        assert a['physical_epochs']==[0,1]
        assert a['number_of_physical_transitions']==1
        assert a['unconditional_undetected_PPP_claim'] is False
        assert a['programme_release']=='DENY_FULL_RELEASE'
        assert len(a['components'])==len({x['id'] for x in a['components']})
        assert math.fsum(x['probability'] for x in a['components'])==pytest.approx(1.,abs=2e-13)
        for x in a['components']:
            co=np.asarray(x['covariance']);n=len(x['mean'])
            assert co.shape==(n,n)
            assert x['coordinates'][:5]==['F0','F1','Z','B0','B1']
            assert np.max(abs(co-co.T))<1e-11
            assert np.linalg.eigvalsh(co).min()>-1e-10
            assert math.isfinite(x['log_mass'])
            assert 0<=x['probability']<=1
        v=np.asarray(a['common_posterior_covariance'])
        assert v.shape==(5,5) and np.linalg.eigvalsh(v).min()>-1e-10
    assert [x['id'] for x in aa['components']]==[x['id'] for x in bb['components']]


@pytest.mark.parametrize('query',[(0,0,0,0),(1,0,0,0),(1,1,0,0),(1,0,1,0),
    (0,0,1,1),(1,1,1,1),(2,0,0,1),(0,2,0,0),(0,0,0,2),(0,1,0,1),(2,0,0,0)])
def test_count_pgf_equals_janossy_origin_sum_divided_by_factorials(query):
    c=case();c['observations']={op:[0.]*num for op,num in zip(C.OPPORTUNITIES,query)}
    C.validate(c)
    weights=math.fsum(C.class_masses(c,groups,bp) for bp,groups in A._hypotheses(c))
    mass=math.exp(C.void_term(c))*weights/math.prod(math.factorial(n) for n in query)
    assert mass==pytest.approx(C.count_pgf_coefficient(c,query),abs=2e-14,rel=5e-13)


def test_exact_no_data_probability_equals_count_pgf_zero():
    c=case('D_ALL_ACTIVE_EMPTY')
    assert A.solve(c)['evidence_density']==pytest.approx(C.count_pgf_coefficient(c,(0,0,0,0)),rel=3e-13)


def test_analytic_bivariate_correlated_sensor_law_and_backward_smoothing():
    c=case('H_BERNOULLI_BACKWARD_SMOOTHING')
    witness=W.solve(c);a=A.solve(c);b=B.solve(c)
    assert len(a['components'])==len(b['components'])==1
    assert a['evidence_density']==pytest.approx(witness['evidence_density'],abs=5e-13)
    assert b['evidence_density']==pytest.approx(witness['evidence_density'],abs=5e-13)
    assert a['components'][0]['mean'][5]==pytest.approx(witness['smoothed_epoch0_x_mean'],abs=5e-13)
    assert abs(witness['smoothed_epoch0_x_mean']-witness['prior_epoch0_x_mean'])>1e-3
    assert witness['residual_sensor_only_cross_covariance']!=0
    assert abs(witness['simultaneous_sensor_mark_covariance'][0][1])>0.1


def test_correlated_residual_likelihood_differs_from_product_of_sensor_marginals():
    c=case('H_BERNOULLI_BACKWARD_SMOOTHING');w=W.solve(c)
    S=np.array(w['simultaneous_sensor_mark_covariance'])
    assert abs(S[0,1])>1e-3
    # Independent sensor factorization would use a diagonal covariance and is
    # wrong when the same source creates two correlated marks.
    wrong_cov=np.diag(np.diag(S))
    assert np.linalg.det(S)!=pytest.approx(np.linalg.det(wrong_cov),rel=1e-4)


def test_preintegrated_residual_sensor_cross_covariance_within_epoch_and_across_epochs():
    c=case();p=c['sensor_residual'];gain0=c['opportunities']['E0_H0']['residual_gain']
    gain1=c['opportunities']['E0_H1']['residual_gain']
    assert gain0*gain1*p['sd_epoch0']**2!=0
    cross=c['opportunities']['E1_H0']['residual_gain']*gain0*p['cross_epoch_rho']*p['sd_epoch0']*p['sd_epoch1']
    assert abs(cross)>0
    names,mu,V,_=A._physical_prior(c,())
    assert names[:5]==['F0','F1','Z','B0','B1']
    assert V[3,4]==pytest.approx(p['cross_epoch_rho']*p['sd_epoch0']*p['sd_epoch1'])
    assert V[0,1]==pytest.approx(c['field']['transition_a']*c['field']['initial_sd']**2)


def test_both_algorithms_include_field_dependent_cross_object_covariance():
    c=case();groups=(('P','0',(('E0_H0',0),)),('P','01',(('E1_H0',0),)))
    names,mu,V,_=A._physical_prior(c,groups)
    # X of different targets is correlated *after* Gaussian field integration.
    assert len(names)==8 and V[5,6]!=0
    name_b,mean_b,T,_=B._independent_prior(c,groups)
    assert names==name_b
    assert np.allclose(mu,mean_b,atol=2e-13)
    assert np.allclose(V,T@T.T,atol=2e-13)


def test_same_epoch_sensor_mark_does_not_insert_an_extra_state_prediction():
    c=case('H_BERNOULLI_BACKWARD_SMOOTHING')
    for r in (A.solve(c),B.solve(c)):
        comp=r['components'][0]
        assert sum(name.endswith('X0') for name in comp['coordinates'])==1
        assert sum(name.endswith('X1') for name in comp['coordinates'])==1
        assert r['number_of_physical_transitions']==1


def test_empty_vs_unavailable_have_distinct_likelihoods():
    c=case('E_EPOCH0_UNAVAILABLE')
    alt=copy.deepcopy(c)
    for op in ('E0_H0','E0_H1'):
        alt['opportunities'][op]['status']='ACTIVE'
        alt['observations'][op]=[]
    assert C.model_identity(c)!=C.model_identity(alt)
    assert A.solve(c)['evidence_density']>A.solve(alt)['evidence_density']


def test_undetected_ppp_is_not_a_finite_population_cap():
    c=case('D_ALL_ACTIVE_EMPTY');r=A.solve(c)
    assert sum(r['undetected_ppp_conditional_path_rates'].values())>0
    assert r['unconditional_undetected_PPP_claim'] is False


def test_zero_detection_observations_can_only_be_clutter():
    c=case('G_ZERO_DETECTION');r=A.solve(c)
    assert all(x['detected_ppp_objects']==0 for x in r['components'])
    assert all(all(g[0]=='C' or not g[2] for g in x['groups']) for x in r['components'])


def test_posterior_field_smoothing_through_future_sensor_measurements():
    c=case('H_BERNOULLI_BACKWARD_SMOOTHING');a=A.solve(c)
    assert abs(a['common_posterior_mean'][0]-c['field']['initial_mean'])>1e-4
    assert a['common_posterior_covariance'][0][1]!=0


def test_immutable_contract_not_registered_in_inherited_three_profile_facade():
    from ffbbp import p1p2_r72_dispatch as D
    assert C.PROFILE_ID not in str(D.profile_registry() if hasattr(D,'profile_registry') else D.__dict__)
    c=case()
    assert not A.solve(c)['runtime_registered']


@pytest.mark.parametrize('bad_name,mutate',[
    ('wrong_schema',lambda x:x.__setitem__('schema','FFBBP_P1P2_R71_TWO_EPOCH_CONDITIONAL_GAUSSIAN_H_V1')),
    ('fake_source',lambda x:x.__setitem__('source_class','REAL')),
    ('missing_covariance',lambda x:x.pop('sensor_residual')),
    ('negative_field_sd',lambda x:x['field'].__setitem__('initial_sd',-1)),
    ('zero_field_transition_noise',lambda x:x['field'].__setitem__('transition_sd',0)),
    ('rho_outside_support',lambda x:x['sensor_residual'].__setitem__('cross_epoch_rho',1.0)),
    ('zero_residual_sd',lambda x:x['sensor_residual'].__setitem__('sd_epoch1',0)),
    ('nonfinite_gain',lambda x:x['opportunities']['E0_H0'].__setitem__('residual_gain',float('nan'))),
    ('unexpected_source_key',lambda x:x['opportunities']['E0_H0'].__setitem__('truth_label','secret')),
    ('unavailable_with_empty',lambda x:(x['opportunities']['E0_H0'].__setitem__('status','UNAVAILABLE'),x['observations'].__setitem__('E0_H0',[]))),
    ('too_many_marks',lambda x:x['observations'].__setitem__('E0_H0',[0,0,0])),
    ('fake_physical_epoch',lambda x:x.__setitem__('physical_epochs',[0,1,2])),
    ('fake_clock',lambda x:x.__setitem__('clock_model','UNCERTAIN_PHYSICAL_TIME')),
])
def test_fail_closed_bad_model_or_observation_support(bad_name,mutate):
    c=case();mutate(c)
    with pytest.raises(C.Refusal):C.validate(c)


@pytest.mark.parametrize('seed',range(24))
def test_randomized_predeclared_analytic_overlap_A_B(seed):
    rng=np.random.default_rng(793_001+seed)
    c=case()
    f=c['field'];f['initial_mean']=float(rng.uniform(-1,1))
    f['initial_sd']=float(rng.uniform(.2,1.2))
    f['transition_a']=float(rng.uniform(-.8,1.1))
    f['transition_offset']=float(rng.uniform(-.6,.6))
    f['transition_sd']=float(rng.uniform(.12,.9))
    r=c['sensor_residual'];r['sd_epoch0']=float(rng.uniform(.1,.8))
    r['sd_epoch1']=float(rng.uniform(.1,.8))
    r['cross_epoch_rho']=float(rng.uniform(-.85,.85))
    c['parameters']['field_birth_gain']=float(rng.uniform(-.6,.6))
    c['parameters']['field_transition_gain']=float(rng.uniform(-.6,.6))
    for op in C.OPPORTUNITIES:
        c['opportunities'][op]['residual_gain']=float(rng.uniform(-1.5,1.5))
    rr=compare(c)
    assert rr['absolute_log_evidence_difference']<2e-11
    assert max(rr['max_differences'].values())<2e-11
