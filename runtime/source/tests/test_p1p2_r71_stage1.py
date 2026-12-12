"""R7.1 genuinely new two-epoch reference tests, not inherited P2-R15 acceptance."""
from __future__ import annotations
import copy
import inspect
import itertools
import json
import math
from pathlib import Path
import numpy as np
import pytest

from ffbbp import p1p2_r71_contract as C
from ffbbp import p1p2_r71_ref_a as A
from ffbbp_research_reference import p1p2_r71_oracle_b as B
from scripts.p1p2_r71_stage1 import compare

ROOT=Path(__file__).resolve().parent.parent
CASES=sorted((ROOT/'research_cases').glob('R71_CASE_*.json'))
assert len(CASES)==10


def case(name='A_CROSS_EPOCH_FOUR_OPPORTUNITIES'):
    return json.loads(next(x for x in CASES if name in x.stem).read_text())


@pytest.mark.parametrize('path',CASES,ids=lambda p:p.stem)
def test_independently_enumerated_full_posterior_evidence_and_covariance(path):
    report=compare(json.loads(path.read_text()))
    assert report['status']=='PASS_SCOPED_R71_REFERENCE_A_B'
    assert max(report['full_component_errors'].values())<2e-11
    assert report['absolute_log_evidence_difference']<2e-11
    assert report['programme_release']=='DENY_FULL_RELEASE'
    assert report['runtime_registered'] is False
    assert report['scientific_qualification'] is False
    assert report['one_physical_prediction_between_two_epochs'] is True


@pytest.mark.parametrize('path',CASES,ids=lambda p:p.stem)
def test_component_identity_gaussian_covariance_and_normalization(path):
    c=json.loads(path.read_text());aa=A.solve(c);bb=B.solve(c)
    for result in (aa,bb):
        assert result['profile_id']==C.PROFILE_ID
        assert result['number_of_physical_transitions']==1
        assert result['physical_epochs']==[0,1]
        assert result['programme_release']=='DENY_FULL_RELEASE'
        ids=[x['id'] for x in result['components']]
        assert ids==sorted(ids) and len(set(ids))==len(ids)
        assert sum(x['probability'] for x in result['components'])==pytest.approx(1.,abs=3e-13)
        for comp in result['components']:
            n=len(comp['mean'])
            cov=np.asarray(comp['covariance']);assert cov.shape==(n,n)
            assert comp['coordinates'][0]=='Z'
            assert float(np.max(np.abs(cov-cov.T))) < 2e-12
            assert float(np.linalg.eigvalsh(cov).min())>-1e-11
            assert math.isfinite(comp['log_mass'])
            assert 0 <= comp['probability']<=1
            assert C.group_key(tuple(['P','01',()]))
    assert [c['id'] for c in aa['components']]==[c['id'] for c in bb['components']]


@pytest.mark.parametrize('path',CASES,ids=lambda p:p.stem)
def test_field_origin_bernoulli_and_undetected_PPP_summary_mass(path):
    c=json.loads(path.read_text());r=compare(c);s=r['posterior_summary']
    assert sum(sum(row) for row in s['field_path_probabilities'])==pytest.approx(1.,abs=3e-13)
    assert sum(s['field_epoch0_probabilities'])==pytest.approx(1.,abs=3e-13)
    assert sum(s['field_epoch1_probabilities'])==pytest.approx(1.,abs=3e-13)
    assert 0<=s['bernoulli_alive_epoch1']<=s['bernoulli_existence_epoch0']+1e-14
    assert s['shared_nuisance_variance']>=0
    for rec,origin in s['record_origin_probabilities'].items():
        assert sum(origin.values())==pytest.approx(1.,abs=5e-13),rec
    for path,rate in s['undetected_ppp_path_rates'].items():
        assert rate==pytest.approx(C.undetected_rate_by_path(c)[path],abs=1e-14)


@pytest.mark.parametrize('count',[
    (0,0,0,0),(1,0,0,0),(1,1,0,0),(1,0,1,0),
    (0,0,1,1),(1,1,1,1),(2,0,0,1),(0,2,0,0),
    (0,0,0,2),(0,1,0,1),(2,0,0,0)
])
def test_independent_count_PGFL_vs_Janossy_origin_partition_factorials(count):
    c=case()
    c['observations']={op:[.0]*n for op,n in zip(C.OPPORTUNITIES,count)}
    C.validate(c)
    terms=A._hypotheses(c)
    w=math.fsum(C.class_masses(c,groups,bpath) for bpath,groups in terms)
    p=math.exp(C.void_term(c))*w/math.prod(math.factorial(n) for n in count)
    assert p==pytest.approx(C.count_pgf_coefficient(c,count),rel=3e-13,abs=2e-14)


def test_all_active_empty_evidence_equals_count_zero_coefficient():
    c=case('D_ALL_ACTIVE_EMPTY');r=A.solve(c)
    assert r['evidence_density']==pytest.approx(C.count_pgf_coefficient(c,(0,0,0,0)),rel=5e-13)


def test_unavailable_is_not_active_empty_and_is_not_an_undocumented_miss():
    c=case('E_EPOCH0_UNAVAILABLE')
    alt=copy.deepcopy(c)
    for op in ('E0_H0','E0_H1'):
        alt['opportunities'][op]['status']='ACTIVE'
        alt['observations'][op]=[]
    assert A.solve(c)['evidence_density']>A.solve(alt)['evidence_density']
    assert C.model_identity(c)!=C.model_identity(alt)


def test_zero_detection_all_observed_marks_must_be_clutter():
    c=case('G_ZERO_DETECTION');r=A.solve(c)
    assert all(t['detected_ppp_objects']==0 for t in r['components'])
    assert all(all(g[0] not in ('P','B') or len(g[2])==0 for g in t['groups']) for t in r['components'])
    assert r['undetected_ppp_path_rates']['01']>0


def test_prior_PPP_is_not_capped_at_observed_count():
    c=case('D_ALL_ACTIVE_EMPTY')
    d=C.undetected_rate_by_path(c)
    assert d['0']>0 and d['01']>0 and d['1']>0
    assert sum(d.values())>0
    # Reporting zero observations does not mean the unobserved PPP is empty.
    r=A.solve(c)
    assert r['undetected_ppp_path_rates']==d
    assert len(r['components'])==12


def test_one_transition_for_two_simultaneous_epoch1_sensor_marks():
    c=case('H_BERNOULLI_BACKWARD_SMOOTHING')
    r=A.solve(c)
    assert len(r['components'])==4
    for t in r['components']:
        assert t['bernoulli_path']=='01'
        assert len(t['coordinates'])==3
        assert sum('X1' in x for x in t['coordinates'])==1
        assert sum('X0' in x for x in t['coordinates'])==1
        assert len([g for g in t['groups'] if g[0]=='B'])==1


def test_analytic_two_sensor_dynamic_bernoulli_evidence_and_backward_smoothing():
    c=case('H_BERNOULLI_BACKWARD_SMOOTHING')
    p=c['parameters']; y=np.array(c['observations']['E1_H0']+c['observations']['E1_H1'])
    h=np.array([c['opportunities'][o]['state_gain'] for o in ('E1_H0','E1_H1')])
    l=np.array([c['opportunities'][o]['nuisance_gain'] for o in ('E1_H0','E1_H1')])
    g=np.array([c['opportunities'][o]['field_gain'] for o in ('E1_H0','E1_H1')])
    noise=np.array([c['opportunities'][o]['mark_sd']**2 for o in ('E1_H0','E1_H1')])
    variance0=p['bernoulli_birth_sd0']**2
    variance1=p['process_a']**2*variance0+p['process_sd']**2
    mat=np.diag(noise)+variance1*np.outer(h,h)+p['shared_nuisance_sd']**2*np.outer(l,l)
    logdet=np.linalg.slogdet(mat)[1]
    predicted=0.
    aa=A.solve(c);bb=B.solve(c)
    for t in aa['components']:
        i,j=t['field_path'];f0=c['field_states'][i];f1=c['field_states'][j]
        mean0=p['bernoulli_birth_mean0']+p['field_birth_gain']*f0
        mean1=p['process_a']*mean0+p['field_transition_gain']*f1
        mu=mean1*h+f1*g
        res=y-mu
        val=math.exp(-.5*(2*math.log(2*math.pi)+logdet+res@np.linalg.solve(mat,res)))
        pw=c['field_prior'][i]*c['field_transition'][i][j]
        predicted+=pw*val
        expected_smooth=mean0+p['process_a']*variance0*(h@np.linalg.solve(mat,res))
        assert t['mean'][1]==pytest.approx(expected_smooth,abs=5e-13)
        assert abs(expected_smooth-mean0)>1e-4
    assert aa['evidence_density']==pytest.approx(predicted,rel=6e-13)
    assert bb['evidence_density']==pytest.approx(predicted,rel=6e-13)


def test_positive_cross_epoch_single_object_posterior_probability():
    c=case(); r=compare(c)
    link=r['posterior_summary']['cross_epoch_same_object_probabilities']
    assert link
    assert any(val>1e-3 for val in link.values())
    assert all(0<=val<=1 for val in link.values())


def test_late_birth_and_early_death_paths_are_present_without_fake_epoch():
    c=case();r=A.solve(c)
    assert any(any(g[0]=='P' and g[1]=='1' for g in t['groups']) for t in r['components'])
    assert any(any(g[0]=='P' and g[1]=='0' for g in t['groups']) for t in r['components'])
    assert any(any(g[0]=='P' and g[1]=='01' for g in t['groups']) for t in r['components'])
    assert all(g[1]=='-' or C.compatible(g[1],g[2]) for t in r['components'] for g in t['groups'])


def test_two_sensor_shared_nuisance_generates_nonzero_covariance_between_distinct_objects():
    c=case();r=A.solve(c)
    matches=[]
    for t in r['components']:
        # Distinct PPP groups with one mark each from different sensors/epochs.
        if sum(g[0]=='P' for g in t['groups'])>=2:
            p_groups=[g for g in t['groups'] if g[0]=='P']
            if len(p_groups)>=2:
                coords=t['coordinates'];pidx=[i for i,s in enumerate(coords) if s.startswith('P:')]
                if len(pidx)>=2:
                    cov=np.array(t['covariance']);
                    for a,b in itertools.combinations(pidx,2):
                        if coords[a].split(':')[2]!=coords[b].split(':')[2] and abs(cov[a,b])>1e-6:
                            matches.append(cov[a,b]);break
    assert matches


def test_zero_shared_nuisance_loading_removes_cross_object_covariance():
    c=case()
    for op in C.OPPORTUNITIES:c['opportunities'][op]['nuisance_gain']=0.
    r=A.solve(c)
    for t in r['components']:
        if t['mean']:
            assert abs(t['mean'][0])<1e-12
            assert t['covariance'][0][0]==pytest.approx(c['parameters']['shared_nuisance_sd']**2,abs=1e-13)
            assert all(abs(x)<1e-12 for x in t['covariance'][0][1:])


def test_both_field_transition_rows_normalized_prior_path_probability():
    c=case('D_ALL_ACTIVE_EMPTY'); r=A.solve(c)
    probs=np.zeros((2,2))
    for comp in r['components']:
        i,j=comp['field_path'];probs[i,j]+=comp['probability']
    expected=np.array(c['field_prior'])[:,None]*np.array(c['field_transition'])
    # Without marks the count/miss law is independent of field indices.
    assert np.max(np.abs(probs-expected))<2e-14


def test_field_transition_is_not_replaced_by_two_independent_marginals():
    c=case('I_LOCKED_FIELD_REGIME');r=A.solve(c)
    assert all(row['field_path'][0]==row['field_path'][1] for row in r['components'])
    assert len(r['components'])>2


def test_active_mark_order_relabeling_changes_ids_not_evidence():
    c=case('B_SAME_OPPORTUNITY_TWO_RETURNS')
    y=copy.deepcopy(c);y['observations']['E0_H0'].reverse()
    assert A.solve(c)['evidence_density']==pytest.approx(A.solve(y)['evidence_density'],rel=2e-13)
    assert C.observation_identity(c)!=C.observation_identity(y)


def test_synthetic_profile_not_in_frozen_R5_dispatch():
    from ffbbp import p1p2_r5_dispatch as R5
    with pytest.raises(R5.Refusal,match='R5_UNREGISTERED_PROFILE'):
        R5.profile(C.PROFILE_ID)
    assert {x['profile_id'] for x in R5.capabilities()['profiles']}=={R5.R1_PROFILE,R5.R4_PROFILE}


def test_no_reference_imports_other_reference_and_no_runtime_promotion():
    assert 'p1p2_r71_oracle_b' not in inspect.getsource(A)
    assert 'p1p2_r71_ref_a' not in inspect.getsource(B)
    for c in (case(),case('D_ALL_ACTIVE_EMPTY')):
        for mod in (A,B):
            r=mod.solve(c)
            assert r['runtime_registered'] is False
            assert r['scientific_qualification'] is False
            assert r['programme_release']=='DENY_FULL_RELEASE'


@pytest.mark.parametrize('mutation,code',[
    (lambda x:x.update(schema='WRONG'),'UNSUPPORTED_PROFILE'),
    (lambda x:x.update(profile_id='WRONG'),'UNSUPPORTED_PROFILE'),
    (lambda x:x.update(model_id='WRONG'),'UNSUPPORTED_PROFILE'),
    (lambda x:x.update(source_class='REAL'),'UNSUPPORTED_PROFILE'),
    (lambda x:x.update(physical_epochs=[0,0,1]),'UNSUPPORTED_PROFILE'),
    (lambda x:x.update(clock_model='UNCERTAIN'),'UNSUPPORTED_PROFILE'),
    (lambda x:x.update(field_states=[.2,.2]),'FIELD_GAUGE_DEGENERACY'),
    (lambda x:x.update(field_states=[float('nan'),.4]),'BAD_NUMBER'),
    (lambda x:x.update(field_prior=[.5,.6]),'FIELD_PRIOR_NOT_NORMALIZED'),
    (lambda x:x.update(field_prior=[-.1,1.1]),'PARAMETER_OUT_OF_SUPPORT'),
    (lambda x:x.update(field_transition=[[.5,.6],[.4,.6]]),'FIELD_TRANSITION_NOT_NORMALIZED'),
    (lambda x:x.update(field_transition=[[.5,-.1],[.4,.6]]),'PARAMETER_OUT_OF_SUPPORT'),
    (lambda x:x['parameters'].update(ppp_survival_prob=1.2),'PARAMETER_OUT_OF_SUPPORT'),
    (lambda x:x['parameters'].update(shared_nuisance_sd=-.1),'PARAMETER_OUT_OF_SUPPORT'),
    (lambda x:x['parameters'].update(process_a=float('inf')),'BAD_NUMBER'),
    (lambda x:x['parameters'].update(unknown=1),'PARAMETER_SCHEMA'),
    (lambda x:x['opportunities']['E0_H0'].update(status='CENSORED'),'OPPORTUNITY_STATUS'),
    (lambda x:x['opportunities']['E0_H0'].update(mark_sd=0),'PARAMETER_OUT_OF_SUPPORT'),
    (lambda x:x['opportunities']['E0_H0'].update(correlated_residual_covariance=.2),'OPPORTUNITY_SCHEMA'),
    (lambda x:x['opportunities']['E1_H1'].update(detection_prob=-.1),'PARAMETER_OUT_OF_SUPPORT'),
    (lambda x:x['observations'].update(E0_H0=[0.,0.,0.]),'ACTIVE_MARK_LIMIT'),
    (lambda x:x['observations'].update(E1_H1=[0.,0.]),'TOTAL_OBSERVATION_BUDGET'),
    (lambda x:x['observations'].update(E0_H0=None),'ACTIVE_MARK_LIMIT'),
    (lambda x:x['observations'].update(E0_H0=[float('nan')]),'BAD_NUMBER'),
    (lambda x:x.update(unrecognized=True),'CASE_SCHEMA_FIELDS'),
])
def test_unsupported_measurement_law_or_contract_refused(mutation,code):
    c=case();mutation(c)
    with pytest.raises(C.Refusal,match='R71_.*'+code):C.validate(c)


@pytest.mark.parametrize('count',[(0,0,0,0),(1,1,1,1),(1,0,1,0)])
def test_PGFL_count_probability_is_nonnegative_and_bounded(count):
    c=case();p=C.count_pgf_coefficient(c,count)
    assert math.isfinite(p) and 0<=p<=1


def test_PGFL_mass_over_small_count_box_is_below_one():
    c=case()
    p=sum(C.count_pgf_coefficient(c,coords) for coords in itertools.product(range(4),repeat=4))
    assert 0.5 < p < 1.00000000001


def test_source_and_observation_hashes_are_distinct_and_sensible():
    c=case();a=copy.deepcopy(c);a['observations']['E0_H0'][0]+=.01
    assert C.model_identity(c)==C.model_identity(a)
    assert C.observation_identity(c)!=C.observation_identity(a)
    b=copy.deepcopy(c);b['parameters']['ppp_survival_prob']+=.01
    assert C.model_identity(c)!=C.model_identity(b)


def test_count_query_and_incomplete_partition_refuse():
    c=case()
    for v in [(-1,0,0,0),(0,0,0,5),(0.,0,0,0),(0,0,0)]:
        with pytest.raises(C.Refusal):C.count_pgf_coefficient(c,v)
    with pytest.raises(C.Refusal,match='ORIGIN_PARTITION_INCOMPLETE'):
        C.class_masses(c,[], 'NONE')
    with pytest.raises(C.Refusal,match='OVERLAPPING_ORIGINS'):
        C.class_masses(c,[('C','-',(('E0_H0',0),)),('C','-',(('E0_H0',0),))],'NONE')


@pytest.mark.parametrize('seed',range(24),ids=lambda x:f'static_seed_{20261107+x}')
def test_precommitted_bounded_randomized_law_overlap(seed):
    rng=np.random.default_rng(20261107+seed)
    c=case()
    q=c['parameters']
    q['ppp_initial_rate']=float(rng.uniform(0,1.4))
    q['ppp_late_birth_rate']=float(rng.uniform(0,1.4))
    q['ppp_survival_prob']=float(rng.uniform(.05,.95))
    q['bernoulli_existence']=float(rng.uniform(.05,.95))
    q['bernoulli_survival_prob']=float(rng.uniform(.05,.95))
    q['process_a']=float(rng.uniform(-1.25,1.25))
    q['process_sd']=float(rng.uniform(.1,.7))
    q['shared_nuisance_sd']=float(rng.uniform(.15,1.4))
    q['field_birth_gain']=float(rng.uniform(-1.1,1.1))
    q['field_transition_gain']=float(rng.uniform(-1.1,1.1))
    pr=float(rng.uniform(.1,.9));c['field_prior']=[pr,1-pr]
    for ix in range(2):
        p=float(rng.uniform(.1,.9));c['field_transition'][ix]=[p,1-p]
    for op in C.OPPORTUNITIES:
        s=c['opportunities'][op]
        s['detection_prob']=float(rng.uniform(.05,.95))
        s['clutter_rate']=float(rng.uniform(.02,.9))
        s['clutter_sd']=float(rng.uniform(.25,1.8))
        s['mark_sd']=float(rng.uniform(.10,.9))
        s['state_gain']=float(rng.uniform(-1.4,1.4))
        s['field_gain']=float(rng.uniform(-1.2,1.2))
        s['nuisance_gain']=float(rng.uniform(-1.4,1.4))
        s['status']='ACTIVE' if rng.random()<.8 else 'UNAVAILABLE'
        c['observations'][op]=([float(rng.uniform(-1.1,1.1))] if rng.random()<.65 else []) if s['status']=='ACTIVE' else None
    r=compare(c)
    assert r['full_component_count']>0
    assert r['absolute_log_evidence_difference']<2e-11
    assert max(r['full_component_errors'].values())<2e-11
