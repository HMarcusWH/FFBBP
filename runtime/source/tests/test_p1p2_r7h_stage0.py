"""R7.0 frozen H-only law: mathematical references, null/hostile and claim refusals.

These tests do not count as original F003/R5/R6A tests, or as independent
scientific qualification of a general trajectory-PMBM implementation.
"""
import copy
import inspect
import json
import math
from pathlib import Path
import numpy as np
import pytest
from ffbbp import p1p2_r7h_contract as C
from ffbbp import p1p2_r7h_ref_a as A
from ffbbp_research_reference import p1p2_r7h_oracle_b as B
from scripts.p1p2_r7h_stage0 import compare

ROOT=Path(__file__).resolve().parent.parent
CASES=sorted((ROOT/'research_cases').glob('R7H_CASE_*.json'))
assert len(CASES)==6


def case(name='A_SHARED_TWO_SENSOR_2x2'):
    return json.loads(next(f for f in CASES if name in f.name).read_text())


@pytest.mark.parametrize('case_path',CASES,ids=lambda p:p.stem)
def test_independent_A_B_full_origin_and_covariance(case_path):
    c=json.loads(case_path.read_text())
    report=compare(c)
    assert report['status']=='PASS_SCOPED_REFERENCE_A_B'
    assert report['abs_log_evidence_difference']<2e-11
    assert report['errors']['covariance']<2e-11
    assert report['errors']['mean']<2e-11
    assert report['errors']['component_probability']<2e-11
    assert not report['runtime_registered']
    assert report['programme_release']=='DENY_FULL_RELEASE'
    for row in report['posterior_summary']['record_origins'].values():
        assert sum(row.values())==pytest.approx(1.,abs=3e-13)
    assert sum(report['posterior_summary']['field_probs'])==pytest.approx(1.,abs=3e-13)


@pytest.mark.parametrize('case_path',CASES,ids=lambda p:p.stem)
def test_A_B_component_identity_unique_and_normalized(case_path):
    c=json.loads(case_path.read_text()); a=A.solve(c); b=B.solve(c)
    for r in (a,b):
        ids=[x['id'] for x in r['components']]
        assert ids==sorted(ids)
        assert len(ids)==len(set(ids))
        assert sum(z['probability'] for z in r['components'])==pytest.approx(1.,abs=3e-13)
        for z in r['components']:
            assert 0<=z['probability']<=1
            cov=np.array(z['covariance']);assert cov.shape==(len(z['mean']),)*2
            assert np.max(np.abs(cov-cov.T))<2e-13
            assert np.linalg.eigvalsh(cov).min()>-1e-12
            assert 0<=z['bernoulli_existence_conditional']<=1
    assert {x['id'] for x in a['components']}=={x['id'] for x in b['components']}


def test_actual_cross_sensor_shared_nuisance_alters_distinct_object_covariance():
    c=case();a=A.solve(c)
    terms=[t for t in a['components'] if len(t['mean'])>=3 and
           any(g[0]=='P' and len(g[1])==1 and g[1][0][0]==0 for g in t['groups']) and
           any(g[0]=='P' and len(g[1])==1 and g[1][0][0]==1 for g in t['groups'])]
    assert terms
    assert any(abs(t['covariance'][1][2])>1e-6 for t in terms)
    assert abs(compare(c)['posterior_summary']['shared_nuisance_mean'])>0.01


def test_two_sensor_bernoulli_analytic_gaussian_evidence_witness():
    c=case();p=c['parameters']
    p['ppp_rate']=0.;p['bernoulli_existence']=1.
    for s in ('H0','H1'):
        c['sensors'][s]['detection_prob']=1.
        c['sensors'][s]['clutter_rate']=0.
    c['observations']={'H0':[0.2],'H1':[-0.4]}
    a=A.solve(c);b=B.solve(c)
    assert len(a['components'])==2
    Y=np.array([0.2,-0.4])
    H=np.array([c['sensors'][s]['state_gain'] for s in C.SENSORS])
    L=np.array([c['sensors'][s]['nuisance_gain'] for s in C.SENSORS])
    G=np.array([c['sensors'][s]['field_gain'] for s in C.SENSORS])
    D=np.array([c['sensors'][s]['mark_sd']**2 for s in C.SENSORS])
    cov=np.diag(D)+p['bernoulli_state_sd']**2*np.outer(H,H)+p['shared_nuisance_sd']**2*np.outer(L,L)
    expected=0.
    for f in c['field_prior']:
        m=H*p['bernoulli_state_mean']+G*f['value']
        d=Y-m
        expected+=f['prob']*math.exp(-.5*(2*math.log(2*math.pi)+
                   np.linalg.slogdet(cov)[1]+d@np.linalg.solve(cov,d)))
    assert a['evidence_density']==pytest.approx(expected,rel=2e-13)
    assert b['evidence_density']==pytest.approx(expected,rel=2e-13)


def test_count_PGFL_exact_empty_and_one_each():
    c=case();d=C.opportunity_rates(c)
    q0=d['kappa'][0]+d['lambda']*d['q10']
    q1=d['kappa'][1]+d['lambda']*d['q01']
    t=d['lambda']*d['q11']
    E=math.exp(-q0-q1-t)
    b0=d['bernoulli_no_report_mass']
    assert C.count_probability(c,0,0)==pytest.approx(E*b0)
    assert C.count_probability(c,1,0)==pytest.approx(E*(b0*q0+d['r']*d['q10']))
    assert C.count_probability(c,0,1)==pytest.approx(E*(b0*q1+d['r']*d['q01']))
    expected=E*(b0*(q0*q1+t)+d['r']*d['q10']*q1+d['r']*d['q01']*q0+d['r']*d['q11'])
    assert C.count_probability(c,1,1)==pytest.approx(expected)
    assert A.solve(case('D_BOTH_ACTIVE_EMPTY'))['evidence_density']==pytest.approx(C.count_probability(c,0,0),rel=2e-13)


@pytest.mark.parametrize('case_name',['A_SHARED_TWO_SENSOR_2x2','B_ACTIVE_EMPTY','C_UNAVAILABLE','E_CLUTTER_ONLY','F_ZERO_DETECTION'])
def test_count_PGFL_total_probability_mass(case_name):
    c=case(case_name)
    s=sum(C.count_probability(c,i,j) for i in range(14) for j in range(14))
    assert s==pytest.approx(1.,abs=2e-11)


def test_marked_density_integrates_to_one_point_count_coefficient():
    scipy=pytest.importorskip('scipy.integrate')
    c=case('B_ACTIVE_EMPTY')
    def f(y):
        c['observations']['H0']=[float(y)]
        return A.solve(c)['evidence_density']
    integral,err=scipy.quad(f,-15.,15.,epsabs=2e-10,epsrel=2e-10,limit=120)
    assert abs(integral-C.count_probability(c,1,0))<1e-9
    assert err<1e-8


def test_active_empty_contributes_a_real_negative_observation_factor():
    missing=case('C_UNAVAILABLE');empty=case('B_ACTIVE_EMPTY')
    assert missing['observations']['H1'] is None and empty['observations']['H1']==[]
    assert A.solve(missing)['evidence_density']>A.solve(empty)['evidence_density']
    assert C.opportunity_rates(missing)['p'][1]==0
    assert C.opportunity_rates(missing)['kappa'][1]==0


def test_shared_field_weights_are_prior_for_double_empty_case():
    c=case('D_BOTH_ACTIVE_EMPTY');v=compare(c)['posterior_summary']
    assert v['field_probs']==pytest.approx([0.4,0.6],abs=1e-13)
    assert v['shared_nuisance_mean']==pytest.approx(0.,abs=1e-14)
    assert v['shared_nuisance_var']==pytest.approx(c['parameters']['shared_nuisance_sd']**2,abs=1e-13)


def test_only_ppp_undetected_intensity_remains_fixed_under_constant_p():
    c=case();d=C.opportunity_rates(c)
    assert A.solve(c)['undetected_ppp_mean_count']==pytest.approx(d['lambda']*d['q00'])
    assert B.solve(c)['undetected_ppp_mean_count']==pytest.approx(d['lambda']*d['q00'])


def test_no_invented_bernoulli_existence_if_r_is_zero():
    c=case('E_CLUTTER_ONLY')
    out=compare(c)['posterior_summary']
    assert out['bernoulli_existence_posterior']==0.
    assert out['expected_detected_ppp_objects']==0.


def test_model_lock_changes_only_with_model_and_opportunity_spec():
    c=case();x=copy.deepcopy(c);x['observations']['H0'][0]+=0.01
    assert C.model_identity(x)==C.model_identity(c)
    assert C.observation_identity(x)!=C.observation_identity(c)
    x=copy.deepcopy(c);x['parameters']['shared_nuisance_sd']+=0.01
    assert C.model_identity(x)!=C.model_identity(c)
    assert C.observation_identity(x)!=C.observation_identity(c)


def test_replay_is_deterministic_without_stateful_update():
    c=case(); assert A.solve(c)==A.solve(copy.deepcopy(c))
    assert B.solve(c)==B.solve(copy.deepcopy(c))
    assert compare(c)==compare(copy.deepcopy(c))


def test_true_zero_support_refused_without_dividing_by_zero():
    c=case('D_BOTH_ACTIVE_EMPTY')
    c['parameters']['ppp_rate']=0.;c['parameters']['bernoulli_existence']=1.
    for s in C.SENSORS:
        c['sensors'][s]['detection_prob']=1.;c['sensors'][s]['clutter_rate']=0.
    for f in [A.solve,B.solve,compare]:
        with pytest.raises(C.Refusal,match='ZERO_SUPPORT_EVIDENCE'):f(c)


@pytest.mark.parametrize('attack,code',[
    ('unknown_extra', 'CASE_SCHEMA_FIELDS'),
    ('real_source', 'UNSUPPORTED_MODEL_OR_TIME_PROFILE'),
    ('two_epochs', 'UNSUPPORTED_MODEL_OR_TIME_PROFILE'),
    ('bad_clock', 'UNSUPPORTED_MODEL_OR_TIME_PROFILE'),
    ('unavailable_empty', 'UNAVAILABLE_IS_NOT_ACTIVE_EMPTY'),
    ('active_none', 'ACTIVE_MARKS_NOT_BOUNDED'),
    ('NaN', 'NONFINITE_OR_NONNUMERIC'),
    ('infinite', 'NONFINITE_OR_NONNUMERIC'),
    ('negative_clutter', 'OUT_OF_SUPPORT'),
    ('invalid_detection', 'OUT_OF_SUPPORT'),
    ('negative_sd', 'OUT_OF_SUPPORT'),
    ('uncorrelated_correlation_claim', 'SENSOR_SCHEMA'),
    ('three_marks', 'ACTIVE_MARKS_NOT_BOUNDED'),
    ('non_normalized_field', 'FIELD_PRIOR_NOT_NORMALIZED'),
    ('unknown_sensor', 'OPPORTUNITY_SCHEMA'),
    ('bad_model_id', 'UNSUPPORTED_MODEL_OR_TIME_PROFILE'),
])
def test_fail_closed_attack_cases(attack,code):
    c=case()
    if attack=='unknown_extra':c['mystery_truth_label']={}
    elif attack=='real_source':c['source_class']='REAL'
    elif attack=='two_epochs':c['physical_epochs']=[0,1]
    elif attack=='bad_clock':c['clock_model']='UNCERTAIN_GAUSSIAN_CLOCK'
    elif attack=='unavailable_empty':c['sensors']['H1']['status']='UNAVAILABLE';c['observations']['H1']=[]
    elif attack=='active_none':c['observations']['H1']=None
    elif attack=='NaN':c['parameters']['ppp_rate']=float('nan')
    elif attack=='infinite':c['parameters']['ppp_rate']=float('inf')
    elif attack=='negative_clutter':c['sensors']['H0']['clutter_rate']=-1.
    elif attack=='invalid_detection':c['sensors']['H0']['detection_prob']=1.01
    elif attack=='negative_sd':c['parameters']['shared_nuisance_sd']=0.
    elif attack=='uncorrelated_correlation_claim':c['sensors']['H0']['residual_cross_correlation']=0.4
    elif attack=='three_marks':c['observations']['H0']=[0.1,0.2,0.3]
    elif attack=='non_normalized_field':c['field_prior'][0]['prob']=0.3
    elif attack=='unknown_sensor':c['sensors']['H2']=c['sensors']['H1']
    elif attack=='bad_model_id':c['model_id']='H_GENERAL_REAL'
    with pytest.raises(C.Refusal,match=code):C.validate(c)
    with pytest.raises(C.Refusal,match=code):A.solve(c)
    with pytest.raises(C.Refusal,match=code):B.solve(c)


def test_unregistered_in_R5_dispatch_and_R6A_not_mutated():
    from ffbbp import p1p2_r5_dispatch as R5
    from ffbbp import p1p2_r6a_continuity as R6A
    assert not hasattr(R6A,'R7_PROFILE')
    with pytest.raises(R5.Refusal,match='UNREGISTERED_PROFILE'):R5.profile(C.PROFILE_ID)
    assert set(R5._PROFILE_TABLE)=={R5.R1_PROFILE,R5.R4_PROFILE}


def test_distinct_algorithms_do_not_import_each_other():
    b=inspect.getsource(B)
    a=inspect.getsource(A)
    assert 'from ffbbp import p1p2_r7h_ref_a' not in b
    assert 'from ffbbp_research_reference import p1p2_r7h_oracle_b' not in a
    assert 'Joseph' in a and 'precision' in b


def test_count_query_and_float_bool_refused():
    c=case()
    for args in [(-1,0),(0,-1),(21,0),(0,21),(0.5,1),(True,1)]:
        with pytest.raises(C.Refusal):C.count_probability(c,*args)
    c['sensors']['H0']['detection_prob']=True
    with pytest.raises(C.Refusal):C.validate(c)


@pytest.mark.parametrize('n0,n1',[(0,0),(1,0),(0,1),(1,1),(2,0),(0,2),(2,1),(1,2),(2,2)])
def test_janossy_base_measure_factorial_by_independent_count_PGFL(n0,n1):
    # Ref B's source-placement partitions are evaluated with all Gaussian
    # PDFs integrated out. For an unordered marked set, the Janossy integral
    # is n0! n1! times the count probability, not the count probability itself.
    c=case()
    c['observations']={'H0':[0.]*n0,'H1':[0.]*n1}
    d=C.opportunity_rates(c)
    sum_origin=0.
    for groups in B._partitions(c):
        bw=d['bernoulli_no_report_mass']
        for typ,pts in groups:
            if typ=='B':
                bw=d['r']*(d['q11'] if len(pts)==2 else
                          d['q10'] if pts[0][0]==0 else d['q01'])
        w=bw
        for typ,pts in groups:
            if typ=='C':w*=d['kappa'][pts[0][0]]
            if typ=='P':w*=d['lambda']*(d['q11'] if len(pts)==2 else
                          d['q10'] if pts[0][0]==0 else d['q01'])
        sum_origin+=w
    left=math.exp(d['void_exponent'])*sum_origin
    right=math.factorial(n0)*math.factorial(n1)*C.count_probability(c,n0,n1)
    assert left==pytest.approx(right,rel=2e-13,abs=1e-13)


@pytest.mark.parametrize('sensor',['H0','H1'])
def test_measurement_index_permutation_preserves_set_evidence_and_field(sensor):
    c=case()
    before=compare(c)
    c['observations'][sensor].reverse()
    after=compare(c)
    assert before['evidence_density']==pytest.approx(after['evidence_density'],rel=1e-13)
    for key in ('field_probs','shared_nuisance_mean','shared_nuisance_var',
                'field_nuisance_covariance','bernoulli_existence_posterior'):
        assert before['posterior_summary'][key]==pytest.approx(after['posterior_summary'][key],abs=1e-12)
