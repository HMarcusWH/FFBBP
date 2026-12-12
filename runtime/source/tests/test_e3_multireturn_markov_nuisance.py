"""Separate tests for the bounded multi-return law and finite temporal nuisance."""
from __future__ import annotations
from dataclasses import replace
import math
import numpy as np
import pytest
from ffbbp.common import Budget,Refusal,BudgetExceeded,NumericInconclusive,digest
from ffbbp.gaussian_model import GaussianModel,gaussian_example
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity as O,GaussianPhysicalEpoch as E
from ffbbp.gaussian_multireturn_reference import (
 PoissonReturnProfile as P,likelihood_a,likelihood_b,detected_target_count_posterior)
from ffbbp.temporal_sensor_nuisance import FiniteMarkovSensorBias as N,nuisance_marginal
from ffbbp.multireturn_count_pgf import count_pmf_prefix,integrated_janossy_count_pmf

BUDGET=Budget(max_hypotheses=None,history_lag=None,max_reference_terms=250000,timeout_seconds=15)

def op(t,s,marks=(),**kwargs):
    d=dict(epoch=t,sensor_id=s,event_id=f'{t}/{s}',source_sha256=digest(['raw',t,s]),
           event_time=t+.5,marks=tuple(tuple(float(v) for v in row) for row in marks))
    d.update(kwargs)
    return O(**d)

def ep(rows):
    return tuple(E(t,float(t),float(t+1),tuple(row)) for t,row in enumerate(rows))

def refs(m,e,f,profile):
    a=likelihood_a(m,e,f,profile,BUDGET)
    b=likelihood_b(m,e,f,profile,BUDGET)
    assert math.isfinite(a['log_evidence'])
    assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=2e-10)
    assert a['total_positive_history_and_clutter_intensity']==pytest.approx(
        b['total_positive_history_and_clutter_intensity'],abs=1e-11)
    assert a['target_block_weights']==pytest.approx(b['target_block_weights'],abs=1e-11)
    return a,b


def test_same_sensor_two_marks_can_share_target():
    m=gaussian_example();e=ep([[op(0,'camera',[(.1,),(.2,)])]])
    a,b=refs(m,e,np.zeros((1,1)),P({'0/camera':1.2}))
    assert a['target_block_weights']['3']>0
    count=detected_target_count_posterior(a)
    assert sum(count['probability_detected_target_count'])==pytest.approx(1.,abs=1e-12)
    assert 0<count['probability_detected_target_count'][1]<1
    assert count['includes_undetected_targets'] is False


def test_zero_return_mean_produces_clutter_only_likelihood():
    m=gaussian_example();e=ep([[op(0,'a',[(.1,),(.2,)])]])
    a,b=refs(m,e,np.zeros((1,1)),P({'0/a':0.}))
    assert a['target_block_weights']['3']==0.
    assert math.isfinite(a['log_evidence'])
    assert detected_target_count_posterior(a)['mean_detected_target_count']==pytest.approx(0.)


def test_active_empty_is_real_evidence_unavailable_not():
    m=gaussian_example();o=op(0,'a')
    a,b=refs(m,ep([[o]]),np.zeros((1,1)),P({'0/a':.8}))
    off=replace(o,status='UNAVAILABLE')
    c,d=refs(m,ep([[off]]),np.zeros((1,1)),P({}))
    assert c['log_evidence']==pytest.approx(0.,abs=1e-13)
    assert a['log_evidence']<0.


def test_empty_case_closed_form_from_compound_poisson():
    m=gaussian_example();s=m.to_dict();s['id']='empty-compound-count';s['birth']=[[.6]];s['clutter_rate']=.35
    s['birth_response']=[[0.]]
    model=GaussianModel(s)
    r=.85;f=np.zeros((1,1))
    a,b=refs(model,ep([[op(0,'a')]]),f,P({'0/a':r}))
    exact=-.6*(-math.expm1(-r))-.35
    assert a['log_evidence']==pytest.approx(exact,abs=1e-12)


def test_two_marks_hand_calculated_nontrivial_gaussian_and_two_targets():
    basic=gaussian_example();s=basic.to_dict();s['id']='two-marks-hand-derived'
    s['birth']=[[.4]];s['birth_response']=[[0.]];s['clutter_rate']=0.;s['field_response']=[[0.]]
    s['birth_mean_response']=[[[0.],[0.]]]
    m=GaussianModel(s)
    y1,y2=.2,-.1;lam=1.1
    x=op(0,'a',[(y1,),(y2,)])
    a,b=refs(m,ep([[x]]),np.zeros((1,1)),P({'0/a':lam}))
    H=m.observation_matrix;cov=m.birth_covariances[0]
    y=np.array([y1,y2])
    one=m.density(np.array([y1]),H@m.birth_means[0],H@cov@H.T+m.observation_covariance)
    two=m.density(np.array([y2]),H@m.birth_means[0],H@cov@H.T+m.observation_covariance)
    hh=np.vstack((H,H));R=np.diag([.1,.1])
    joint=m.density(y,hh@m.birth_means[0],hh@cov@hh.T+R)
    factor=.4*math.exp(-lam)
    expected_block=factor*lam*lam*joint
    expected_single1=factor*lam*one
    expected_single2=factor*lam*two
    expected=math.exp(-.4*(1-math.exp(-lam)))*(expected_block+expected_single1*expected_single2)
    assert a['target_block_weights']['3']==pytest.approx(expected_block,abs=1e-13)
    assert a['evidence']==pytest.approx(expected,rel=1e-13)


def test_repeated_epochs_multiple_sensor_field_dependent_rates_and_correlated_state():
    m=gaussian_example();e=ep([[op(0,'a',[(.1,),(.2,)]),op(0,'b',[(-.3,)])],
                                [op(1,'a',[(.3,)]),op(1,'b')]])
    f=np.array([[-.4],[.5]])
    p=P({'0/a':1.2,'0/b':.8,'1/a':.6,'1/b':.1},{'0/a':(.25,),'1/a':(-.3,)})
    a,b=refs(m,e,f,p)
    assert a['target_block_weights'].get('7',0)>0 # same target may make multiple same-time returns
    assert a['observed_returns']==4


def test_sensor_and_mark_order_canonical():
    m=gaussian_example();a=op(0,'A',[(.2,),(-.1,)]);b=op(0,'B',[(.3,)])
    profile=P({'0/A':.9,'0/B':.5});f=np.zeros((1,1))
    left=refs(m,ep([[a,b]]),f,profile)[0]
    right=refs(m,ep([[b,replace(a,marks=((- .1,),(.2,)))]]),f,profile)[0]
    assert left['log_evidence']==pytest.approx(right['log_evidence'],abs=1e-14)


def test_observation_source_dependencies_no_double_counting():
    m=gaussian_example();shared=digest('same_raw_image')
    a=op(0,'A',[(.1,)],raw_origin_sha256=shared)
    b=op(0,'B',[(.2,)],raw_origin_sha256=shared)
    with pytest.raises(Refusal,match='duplicate'):
        likelihood_a(m,ep([[a,b]]),np.zeros((1,1)),P({'0/A':1.,'0/B':1.}))


@pytest.mark.parametrize('rates',[[float('nan')],[float('inf')],[-1],[101]])
def test_bad_return_rate_refused(rates):
    with pytest.raises(Refusal):P({'0/a':rates[0]})


def test_invalid_registry_detection_scale_status_and_shape_refused():
    m=gaussian_example();f=np.zeros((1,1));o=op(0,'a')
    with pytest.raises(Refusal):likelihood_a(m,ep([[o]]),f,P({'bad':.3}))
    with pytest.raises(Refusal):likelihood_a(m,ep([[o]]),f,P({}))
    with pytest.raises(Refusal):likelihood_a(m,ep([[replace(o,detection_scale=.3)]]),f,P({'0/a':1.}))
    with pytest.raises(Refusal):likelihood_a(m,ep([[replace(o,status='UNKNOWN')]]),f,P({'0/a':1.}))
    with pytest.raises(Refusal):likelihood_a(m,ep([[o]]),f,P({'0/a':1.},{'0/a':(.1,.2)}))
    with pytest.raises(Refusal):P.from_dict({'profile_kind':'MYSTERY','mean_returns_by_event':{'0/a':1.}})


def test_multi_return_law_not_original_point_detection_probability():
    m0=gaussian_example();s=m0.to_dict();s['id']='zero-bernoulli-detection';s['detection']=0.;s['detection_response']=[0.]
    m=GaussianModel(s);e=ep([[op(0,'a',[(0.2,)])]])
    a,b=refs(m,e,np.zeros((1,1)),P({'0/a':.8}))
    assert a['target_block_weights']['1']>0


def test_work_budget_and_overcap_refused():
    m=gaussian_example();e=ep([[op(0,'a',[(float(i)/10.,) for i in range(7)])]])
    with pytest.raises(BudgetExceeded):likelihood_a(m,e,np.zeros((1,1)),P({'0/a':1.}))
    e=ep([[op(0,'a',[(.1,),(.2,)])]])
    with pytest.raises(BudgetExceeded):likelihood_b(m,e,np.zeros((1,1)),P({'0/a':1.}),Budget(max_reference_terms=1))


@pytest.mark.parametrize('seed',range(14))
def test_analytic_count_pgf_independent_recursion_and_partition(seed):
    rng=np.random.default_rng(seed)
    beta=float(rng.uniform(0,2));lam=float(rng.uniform(0,3));kappa=float(rng.uniform(0,1))
    p=count_pmf_prefix(beta,lam,kappa,8)
    q=integrated_janossy_count_pmf(beta,lam,kappa,8)
    assert max(abs(x-y) for x,y in zip(p,q))<2e-13
    assert 0<sum(p)<=1+1e-13


def test_nuisance_markov_A_B_parity_and_nontrivial_temporal_dependence():
    m=gaussian_example()
    e=ep([[op(0,'A',[(.1,)]),op(0,'B',[(.15,)])],
          [op(1,'A',[(.2,)]),op(1,'B',[(.18,)])]])
    profile=P({'0/A':1.,'0/B':.8,'1/A':1.,'1/B':.8})
    sticky=N((.5,.5),((.99,.01),(.01,.99)),{'A':((-.6,),(.6,)),'B':((-.5,),(.5,))})
    indep=N((.5,.5),((.5,.5),(.5,.5)),{'A':((-.6,),(.6,)),'B':((-.5,),(.5,))})
    f=np.zeros((2,1))
    a=nuisance_marginal(m,e,f,profile,sticky,algorithm='A',budget=BUDGET)
    b=nuisance_marginal(m,e,f,profile,sticky,algorithm='B',budget=BUDGET)
    c=nuisance_marginal(m,e,f,profile,indep,algorithm='A',budget=BUDGET)
    assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=3e-11)
    assert max(abs(a['nuisance_state_posterior'][t][k]-b['nuisance_state_posterior'][t][k]) for t in range(2) for k in range(2))<1e-10
    assert abs(a['log_evidence']-c['log_evidence'])>1e-4
    assert all(sum(row)==pytest.approx(1.,abs=1e-12) for row in a['nuisance_state_posterior'])


def test_nuisance_independent_closed_form_clutter_only():
    initial=gaussian_example();s=initial.to_dict();s['id']='nuisance-clutter-manual';s['birth']=[[0.]];s['clutter_rate']=.7
    m=GaussianModel(s)
    e=ep([[op(0,'A',[(.1,)])],[op(1,'A',[(-.2,)])]])
    f=np.zeros((2,1));p=P({'0/A':.4,'1/A':.4})
    ni=N((.3,.7),((.8,.2),(.4,.6)),{'A':((-.3,),(.35,))})
    calc=nuisance_marginal(m,e,f,p,ni,algorithm='A',budget=BUDGET)
    manual=0.
    for a in (0,1):
        for b in (0,1):
            prob=ni.initial[a]*ni.transition[a][b]
            p0=m.clutter_density(np.array([.1-ni.sensor_bias_by_state['A'][a][0]]),.7)
            p1=m.clutter_density(np.array([-.2-ni.sensor_bias_by_state['A'][b][0]]),.7)
            manual+=prob*math.exp(-1.4)*p0*p1
    assert calc['log_evidence']==pytest.approx(math.log(manual),abs=1e-12)


@pytest.mark.parametrize('bad',[
 {'initial':[.7,.2], 'transition':[[1,0],[0,1]],'sensor_bias_by_state':{'A':[[0],[1]]}},
 {'initial':[.5,.5], 'transition':[[.3,.3],[0,1]],'sensor_bias_by_state':{'A':[[0],[1]]}},
 {'initial':[.5,.5], 'transition':[[1,0],[0,1]],'sensor_bias_by_state':{'A':[[0]]}},
 {'initial':[.5,.5], 'transition':[[1,0],[0,1]],'sensor_bias_by_state':{'A':[[0],[float('nan')]]}}
])
def test_malformed_nuisance_refused(bad):
    with pytest.raises(Refusal):N.from_dict(bad)


def test_missing_nuisance_sensor_and_path_budget_refused():
    m=gaussian_example();e=ep([[op(0,'A')]])
    p=P({'0/A':1.});f=np.zeros((1,1))
    n=N((.5,.5),((1.,0.),(0.,1.)),{'B':((0.,),(.1,))})
    with pytest.raises(Refusal):nuisance_marginal(m,e,f,p,n,budget=BUDGET)
    n=N((.5,.5),((1.,0.),(0.,1.)),{'A':((0.,),(.1,))})
    with pytest.raises(BudgetExceeded):nuisance_marginal(m,e,f,p,n,
         budget=Budget(max_field_paths=1))


def test_nuisance_rate_and_output_never_hard_authority():
    m=gaussian_example();e=ep([[op(0,'A')]])
    p=P({'0/A':1.});n=N((1.,),((1.,),),{'A':((.1,),)})
    res=nuisance_marginal(m,e,np.zeros((1,1)),p,n,budget=BUDGET)
    assert res['scientific_claim']=='SOFT_ONLY'
    assert 'mechanism_identified' not in res
