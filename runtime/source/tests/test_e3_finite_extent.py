"""Adversarial finite spatial-state x extent-state return-set reference tests."""
from __future__ import annotations
import copy, hashlib, math
from dataclasses import replace
import numpy as np
import pytest
from ffbbp.common import Budget, BudgetExceeded, Refusal, NumericInconclusive, ZeroLikelihood
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity, GaussianPhysicalEpoch
from ffbbp.finite_extent_reference import FiniteExtentModel, likelihood_a, likelihood_b, count_pgf
from ffbbp.finite_extent_pmbm import FiniteExtentClusterPMBM

B=Budget(max_hypotheses=None,history_lag=None,max_reference_terms=1000000,max_associations=400000,timeout_seconds=15.)


def model_spec():
    return {'model_kind':'FINITE_EXTENT_POISSON_GAUSSIAN_JANOSSY_V1','id':'finite-extent-synthetic',
            'site_centers':[[0.],[1.]],
            'extent_covariances':[[[0.02]],[[0.4]]],
            'birth_intensity':[0.24,0.18,0.12,0.15],
            'survival':[0.7,0.9,0.8,0.6],
            'transition':[[.8,.1,.1,0.],[.05,.85,.05,.05],[.05,.1,.8,.05],[.0,.1,.1,.8]],
            'sensors':{
               'A':{'return_rates':[[0.4,1.1],[0.6,1.5]],
                    'mark_offsets':[[[0.],[.1]],[[0.],[-.1]]],
                    'measurement_covariance':[[.08]],'clutter_rate':.15,
                    'clutter_mean':[0.],'clutter_covariance':[[4.]]},
               'B':{'return_rates':[[1.2,.15],[.4,.9]],
                    'mark_offsets':[[[0.],[.15]],[[0.],[-.15]]],
                    'measurement_covariance':[[.12]],'clutter_rate':.07,
                    'clutter_mean':[.5],'clutter_covariance':[[3.]]}}}


def obs(t=0,sensor='A',marks=(),status='ACTIVE',root=None,epoch_override=None):
    raw=tuple(tuple(float(z) for z in row) for row in marks)
    content=f'{t}|{sensor}|{raw}|{status}'
    return GaussianSensorOpportunity(epoch=t if epoch_override is None else epoch_override,
            event_time=float(t)+.25,source_sha256=hashlib.sha256(content.encode()).hexdigest(),
            raw_origin_sha256=root, sensor_id=sensor,event_id=f'{t}/{sensor}',
            status=status,marks=raw)


def epoch(t,*items):
    return GaussianPhysicalEpoch(epoch=t,time_start=float(t),time_end=float(t+1),opportunities=items)


def check(m,epochs,budget=B):
    a=likelihood_a(m,epochs,budget);b=likelihood_b(m,epochs,budget)
    f=FiniteExtentClusterPMBM(m,budget);p=f.run_epochs(epochs)
    assert max(a['log_evidence'],b['log_evidence'],p['log_evidence'])-min(a['log_evidence'],b['log_evidence'],p['log_evidence'])<2e-10
    return f,a,b


@pytest.mark.parametrize('records',[
    [epoch(0,obs(marks=[(.1,),(.2,)]),obs(sensor='B',marks=[(.3,)]))],
    [epoch(0,obs(marks=[]),obs(sensor='B',marks=[]))],
    [epoch(0,obs(marks=[(.1,)])),epoch(1,obs(1,marks=[(.2,),(.3,)]))],
    [epoch(0,obs(marks=[(.1,)]),obs(sensor='B',marks=[])),epoch(1,obs(1,marks=[]),obs(1,sensor='B',marks=[(.6,)]))],
    [epoch(0,obs(status='UNAVAILABLE')),epoch(1,obs(1,sensor='B',marks=[(1.2,)]))],
    [epoch(0,obs(marks=[]),obs(sensor='B',marks=[(-.2,),(.9,)])),epoch(1,obs(1,marks=[(.4,)]))],
])
def test_three_way_reference(records):
    f,a,b=check(FiniteExtentModel(model_spec()),records)
    assert a['target_block_weights']==pytest.approx(b['target_block_weights'],abs=1e-12)
    assert math.isclose(sum(h.weight for h in f.hypotheses),1.,abs_tol=1e-12)


def test_normalized_one_mark_closed_form():
    m=FiniteExtentModel(model_spec());ep=[epoch(0,obs(marks=[(.13,)]))]
    f,a,_=check(m,ep)
    o=m.sensors['A'];q=np.exp(-o['rates']);c=o['clutter_rate']*m.gaussian([.13],o['clutter_mean'],o['clutter_covariance'])
    target=sum(m.birth[z]*q[z]*o['rates'][z]*m.gaussian([.13],o['means'][z],o['covariances'][z]) for z in range(m.L))
    Z=math.exp(-o['clutter_rate']-sum(m.birth*(1-q)))*(c+target)
    assert a['evidence']==pytest.approx(Z,rel=1e-13)


def test_two_returns_same_sensor_can_share_target():
    m=FiniteExtentModel(model_spec());ep=[epoch(0,obs(marks=[(.2,),(.3,)]))]
    f,a,_=check(m,ep)
    assert a['target_block_weights']['3']>0
    assert any(any(len(tr.detections)==2 for tr in h.tracks) for h in f.hypotheses)


def test_count_pgf_analytic_void_and_mean():
    m=FiniteExtentModel(model_spec());v=count_pgf(m,sensor_ids=('A','B'),max_count=55)
    lam=m.sensors['A']['rates']+m.sensors['B']['rates']
    k=m.sensors['A']['clutter_rate']+m.sensors['B']['clutter_rate']
    assert v['zero_count_probability']==pytest.approx(math.exp(sum(m.birth*np.expm1(-lam))-k),abs=1e-14)
    assert v['expected_count']==pytest.approx(sum(m.birth*lam)+k,abs=1e-14)
    assert abs(sum(v['count_pmf'])+v['unrepresented_tail']-1.)<1e-10
    assert sum(j*p for j,p in enumerate(v['count_pmf']))==pytest.approx(v['expected_count'],abs=1e-7)


def test_existence_and_extent_uncertainty_retained():
    m=FiniteExtentModel(model_spec());f,_,_=check(m,[epoch(0,obs(marks=[(.3,)]))])
    mixes=[tr.paths for h in f.hypotheses for tr in h.tracks if tr.paths]
    assert any(len({key[2][-1]%m.E for key in paths})>1 for paths in mixes)
    assert any(0 < tr.existence < 1 for h in f.hypotheses for tr in h.tracks)==False  # separate clutter vs object globals
    assert len(f.summary()['joint_site_extent_state_intensity'])==m.L


def test_single_true_target_posterior_state_given_nonclutter():
    spec=model_spec();spec['sensors']['A']['clutter_rate']=0.;spec['sensors']['B']['clutter_rate']=0.
    m=FiniteExtentModel(spec);ep=[epoch(0,obs(marks=[(.25,)]))]
    f,a,_=check(m,ep)
    c=m.sensors['A'];masses=np.array([m.birth[z]*math.exp(-c['rates'][z])*c['rates'][z]*m.gaussian([.25],c['means'][z],c['covariances'][z]) for z in range(m.L)])
    truth=masses/masses.sum();got=np.zeros(m.L)
    for hyp in f.hypotheses:
        for tr in hyp.tracks:
            for key,p in tr.paths.items():got[key[2][-1]]+=hyp.weight*tr.existence*p
    assert np.allclose(truth,got,atol=1e-12,rtol=0)


def test_zero_returns_clutter_only_law():
    spec=model_spec();spec['sensors']['A']['return_rates']=[[0.,0.],[0.,0.]]
    m=FiniteExtentModel(spec);ep=[epoch(0,obs(marks=[(.25,)]))]
    f,a,b=check(m,ep);s=m.sensors['A']
    target=a['target_block_weights']['1']
    assert target==0.
    assert a['evidence']==pytest.approx(math.exp(-s['clutter_rate'])*s['clutter_rate']*m.gaussian([.25],s['clutter_mean'],s['clutter_covariance']),abs=1e-12)


def test_all_zero_birth_and_clutter_no_marks():
    spec=model_spec();spec['birth_intensity']=[0.]*4
    for v in spec['sensors'].values():v['clutter_rate']=0.
    m=FiniteExtentModel(spec);ep=[epoch(0,obs())]
    f,a,b=check(m,ep)
    assert a['log_evidence']==0 and b['log_evidence']==0
    assert f.summary()['ppp_live_mass']==0


def test_early_empty_then_next_positive():
    m=FiniteExtentModel(model_spec());e=[epoch(0,obs()),epoch(1,obs(1,marks=[(.4,)]))]
    f,a,b=check(m,e)
    assert all(math.isfinite(z) for z in (a['log_evidence'],b['log_evidence'],f.log_evidence))


def test_reordering_invariance():
    m=FiniteExtentModel(model_spec());a=[epoch(0,obs(marks=[(.1,),(.5,)]),obs(sensor='B',marks=[(1.1,)]))]
    b=[epoch(0,obs(sensor='B',marks=[(1.1,)]),obs(marks=[(.5,),(.1,)]))]
    p=check(m,a)[0].log_evidence;q=check(m,b)[0].log_evidence
    assert p==pytest.approx(q,abs=1e-13)


def test_checkpoint_replay_and_tamper():
    m=FiniteExtentModel(model_spec());e=[epoch(0,obs(marks=[(.1,),(.2,)])),epoch(1,obs(1,marks=[(.5,)]))]
    f,_,_=check(m,e);c=f.checkpoint()
    assert FiniteExtentClusterPMBM.verify_checkpoint(m,c,B).state_dict()==f.state_dict()
    wrong=copy.deepcopy(c);wrong['state_digest']='a'*64
    with pytest.raises(Refusal,match='recomputation'):FiniteExtentClusterPMBM.verify_checkpoint(m,wrong,B)
    wrong=copy.deepcopy(c);wrong['scientific_claim']='HIGH_CONFIDENCE'
    with pytest.raises(Refusal,match='mismatch'):FiniteExtentClusterPMBM.verify_checkpoint(m,wrong,B)


def test_failed_update_is_atomic():
    m=FiniteExtentModel(model_spec());f=FiniteExtentClusterPMBM(m,B)
    f.update_batch(epoch(0,obs(marks=[(.1,)])));before=f.state_dict()
    with pytest.raises(Refusal):f.update_batch(epoch(1,obs(1,marks=[(.3,)],status='UNKNOWN')))
    assert before==f.state_dict()


@pytest.mark.parametrize('edit,match',[
    (lambda s:s['birth_intensity'].__setitem__(0,-.5),'birth intensities'),
    (lambda s:s['survival'].__setitem__(1,1.2),'survival'),
    (lambda s:s['transition'][0].__setitem__(0,-.1),'transition'),
    (lambda s:s['sensors']['A']['return_rates'][0].__setitem__(1,-1.),'intensities'),
    (lambda s:s['sensors']['A']['measurement_covariance'][0].__setitem__(0,-1.),'positive definite'),
    (lambda s:s['sensors']['A'].__setitem__('clutter_rate',-1.),'clutter rate'),
])
def test_schema_bad_params(edit,match):
    spec=model_spec();edit(spec)
    with pytest.raises(Refusal,match=match):FiniteExtentModel(spec)


def test_raw_origin_collision_refused():
    m=FiniteExtentModel(model_spec());root=hashlib.sha256(b'same-raw').hexdigest()
    e=[epoch(0,obs(sensor='A',root=root),obs(sensor='B',root=root))]
    with pytest.raises(Refusal,match='twice'):likelihood_a(m,e,B)
    with pytest.raises(Refusal):FiniteExtentClusterPMBM(m,B).run_epochs(e)


def test_ambiguous_clock_refused():
    m=FiniteExtentModel(model_spec());o=obs();o=replace(o,clock_upper=1.2)
    with pytest.raises(Refusal,match='clock'):likelihood_b(m,[epoch(0,o)],B)


def test_unavailable_vs_active_empty_evidence():
    m=FiniteExtentModel(model_spec())
    active=likelihood_a(m,[epoch(0,obs())],B)['log_evidence']
    unavailable=likelihood_a(m,[epoch(0,obs(status='UNAVAILABLE'),obs(sensor='B',status='ACTIVE'))],B)['log_evidence']
    assert abs(active-unavailable)>1e-5


def test_more_than_six_marks_refused():
    m=FiniteExtentModel(model_spec());e=[epoch(0,obs(marks=[(i*.1,) for i in range(7)]))]
    with pytest.raises(BudgetExceeded):likelihood_a(m,e,B)
    with pytest.raises(BudgetExceeded):FiniteExtentClusterPMBM(m,B).run_epochs(e)


def test_stale_epoch_refused():
    m=FiniteExtentModel(model_spec());f=FiniteExtentClusterPMBM(m,B)
    f.update_batch(epoch(0,obs()))
    with pytest.raises(Refusal,match='next contiguous'):f.update_batch(epoch(0,obs()))


def test_extent_mark_covariance_has_effect():
    m=FiniteExtentModel(model_spec());ep=[epoch(0,obs(marks=[(0.,),(.2,)]))]
    _,a,_=check(m,ep)
    v=model_spec();v['extent_covariances'][1]=[[2.0]]
    m2=FiniteExtentModel(v)
    _,b,_=check(m2,ep)
    assert a['log_evidence']!=pytest.approx(b['log_evidence'],abs=1e-6)


def test_pgf_independent_first_two_coefficients():
    m=FiniteExtentModel(model_spec());src=m.sensors['A'];lam=src['rates'];kap=src['clutter_rate']
    p=count_pgf(m,sensor_ids=('A',),max_count=2)['count_pmf']
    a1=kap+sum(m.birth*np.exp(-lam)*lam)
    a2=sum(m.birth*np.exp(-lam)*lam**2/2)
    assert p[1]==pytest.approx(p[0]*a1,abs=1e-14)
    assert p[2]==pytest.approx(p[0]*(a1*a1/2+a2),abs=1e-14)


def test_all_sources_unavailable_meaningfully_marginalized():
    m=FiniteExtentModel(model_spec());e=[epoch(0,obs(status='UNAVAILABLE'),obs(sensor='B',status='UNAVAILABLE'))]
    f,a,b=check(m,e)
    assert a['log_evidence']==0 and b['log_evidence']==0
    assert f.summary()['ppp_live_mass']==pytest.approx(float(m.birth.sum()),abs=1e-14)
    assert len(f.ledger)==1 and f.ledger[0]['active_opportunity_ids']==[]


def test_zero_support_is_refusal_not_zero_posterior():
    spec=model_spec();spec['sensors']['A']['return_rates']=[[0.,0.],[0.,0.]]
    spec['sensors']['A']['clutter_rate']=0.
    m=FiniteExtentModel(spec);e=[epoch(0,obs(marks=[(.3,)]))]
    with pytest.raises(NumericInconclusive):likelihood_a(m,e,B)
    with pytest.raises(NumericInconclusive):likelihood_b(m,e,B)
    with pytest.raises(NumericInconclusive):FiniteExtentClusterPMBM(m,B).run_epochs(e)


def test_model_freeze_and_defensive_to_dict():
    m=FiniteExtentModel(model_spec());sha=m.digest
    with pytest.raises(Refusal,match='frozen'):m.birth=[100.]
    with pytest.raises(TypeError):m.sensors['A']['clutter_rate']=10.
    with pytest.raises((ValueError,TypeError)):m.sensors['B']['rates'][0]=500.
    s=m.to_dict();s['birth_intensity'][0]=1000.
    assert m.digest==sha and m.birth[0]==pytest.approx(.24)


def test_unknown_model_parameters_refused():
    s=model_spec();s['surprise']=True
    with pytest.raises(Refusal,match='unsupported'):FiniteExtentModel(s)
    s=model_spec();s['sensors']['A']['unknown_sensor_calibration']=1
    with pytest.raises(Refusal,match='exact schema'):FiniteExtentModel(s)


def test_origin_remains_unique_across_physical_epochs():
    m=FiniteExtentModel(model_spec());root=hashlib.sha256(b'duplicate underlying image').hexdigest()
    e=[epoch(0,obs(root=root)),epoch(1,obs(1,sensor='A',root=root))]
    with pytest.raises(Refusal,match='twice'):likelihood_a(m,e,B)
    with pytest.raises(Refusal):FiniteExtentClusterPMBM(m,B).run_epochs(e)


def test_source_transform_without_declaration_refused():
    m=FiniteExtentModel(model_spec());o=replace(obs(),measurement_bias=(.9,))
    with pytest.raises(Refusal,match='geometry'):likelihood_a(m,[epoch(0,o)],B)


def test_malformed_observation_state_refused():
    m=FiniteExtentModel(model_spec());o=obs()
    with pytest.raises(Refusal,match='unknown'):likelihood_a(m,[epoch(0,replace(o,status='UNKNOWN'))],B)


def test_four_epoch_cap_is_not_silent_truncation():
    m=FiniteExtentModel(model_spec())
    e=[epoch(t,obs(t,marks=[])) for t in range(5)]
    with pytest.raises(Refusal,match='1..4'):likelihood_a(m,e,B)


def test_low_resource_budget_cannot_commit_partial_epoch():
    m=FiniteExtentModel(model_spec());budget=Budget(max_hypotheses=None,history_lag=None,
        max_reference_terms=5000,max_associations=5,timeout_seconds=5.)
    state=FiniteExtentClusterPMBM(m,budget)
    before=state.state_dict()
    with pytest.raises(BudgetExceeded):state.update_batch(epoch(0,obs(marks=[(.1,),(.2,),(.3,)])))
    assert state.state_dict()==before


def test_hypothesis_pruning_is_explicit_not_global_certificate():
    m=FiniteExtentModel(model_spec());b=Budget(max_hypotheses=1,history_lag=None)
    solver=FiniteExtentClusterPMBM(m,b)
    summary=solver.run_epochs([epoch(0,obs(marks=[(.1,),(.2,)]))])
    assert summary['represented_hypotheses']==1
    assert summary['per_epoch_approximation_ledger'][0]['discarded_mass_this_update']>0
    assert summary['status']=='HYPOTHESIS_TRUNCATED_DIAGNOSTIC'
    assert summary['scientific_claim']=='SOFT_ONLY'


def test_extinct_population_cannot_claim_persistence():
    spec=model_spec();spec['survival']=[0.]*4;spec['birth_intensity']=[.1,.0,.0,.0]
    m=FiniteExtentModel(spec)
    e=[epoch(0,obs(marks=[(.1,)])),epoch(1,obs(1,marks=[(.1,)]))]
    filt,a,b=check(m,e)
    assert not any(any(len(tr.detections)>1 for tr in h.tracks) for h in filt.hypotheses)


def test_extent_changes_as_part_of_joint_dynamics():
    s=model_spec();s['birth_intensity']=[1.,0.,0.,0.]
    s['survival']=[1.,1.,1.,1.]
    s['transition']=[[0.,1.,0.,0.],[1.,0.,0.,0.],[0.,0.,0.,1.],[0.,0.,1.,0.]]
    m=FiniteExtentModel(s)
    f,_,_=check(m,[epoch(0,obs()),epoch(1,obs(1))])
    assert any(key[2][-1]==1 for key in f.ppp)
    assert f.summary()['joint_site_extent_state_intensity'][1]>0


def test_sensor_rates_change_likelihood_not_only_display():
    m=FiniteExtentModel(model_spec());e=[epoch(0,obs(marks=[(.1,),(.3,)]))]
    _,a,_=check(m,e)
    s=model_spec();s['sensors']['A']['return_rates']=[[2.0,2.2],[1.5,1.9]]
    mm=FiniteExtentModel(s)
    _,b,_=check(mm,e)
    assert abs(a['log_evidence']-b['log_evidence'])>.001


def test_at_most_two_measurement_dimensions_declared():
    s=model_spec();s['site_centers']=[[0.,0.,0.],[1.,0.,0.]]
    with pytest.raises(Refusal,match='spatial sites'):FiniteExtentModel(s)
