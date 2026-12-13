"""Independent checks of new bounded continuous-mark E3 laws.

This is in-model mathematical/computational verification only; no claim that
real sensor detection scores are calibrated or that arbitrary PMBM closure holds.
"""
from __future__ import annotations
from dataclasses import replace
import hashlib,json,math
import numpy as np
import pytest
from ffbbp.common import Budget, Refusal, BudgetExceeded, digest
from ffbbp.gaussian_model import GaussianModel,gaussian_example
from ffbbp.gaussian_multisensor_reference import (
 GaussianSensorOpportunity as O,GaussianPhysicalEpoch as E,
 likelihood_a,likelihood_b,clock_mixture_evidence,finite_field_marginal)
from ffbbp.gaussian_multisensor_pmbm import GaussianMultiSensorPMBM
from ffbbp.gaussian_event_replay import GaussianEpochReanalysis

LIMIT=Budget(max_hypotheses=None, history_lag=None, max_reference_terms=300000,timeout_seconds=12)

def sensor(t,s,marks=(),**over):
    params=dict(epoch=t,sensor_id=s,event_id=f'ev{t}-{s}',source_sha256=digest(['raw',t,s,marks]),event_time=t+.5,
                marks=tuple(tuple(float(y) for y in row) for row in marks))
    params.update(over)
    return O(**params)

def episodes(rows):
    return tuple(E(i,float(i),float(i+1),tuple(row)) for i,row in enumerate(rows))

def parity(model,rows,fields,budget=LIMIT):
    eps=episodes(rows)
    a=likelihood_a(model,eps,fields,budget)
    b=likelihood_b(model,eps,fields,budget)
    p=GaussianMultiSensorPMBM(model,budget)
    p.run_epochs(eps,fields)
    assert abs(a['log_evidence']-b['log_evidence'])<1e-9
    assert abs(a['log_evidence']-p.log_evidence)<1e-9
    return a,b,p


def test_same_epoch_both_sensors_and_one_prediction():
    m=gaussian_example();f=np.array([[-.2],[.3]])
    a,b,p=parity(m,[[sensor(0,'A',[(-.2,)]),sensor(0,'B',[(.4,)])],[sensor(1,'A',[(.1,)]),sensor(1,'B')]],f)
    assert a['target_block_weights'].get('3',0)>0  # same object, both sensors at t=0 is legal
    assert sum(1 for x in p.ledger if x['stage']=='PHYSICAL_PREDICTION_ONCE')==2
    assert sum(1 for x in p.ledger if x['stage']=='POINT_SENSOR_UPDATE_NO_PREDICTION')==4
    assert p.summary()['expected_live_count']>0


def test_same_sensor_twice_is_not_one_target():
    m=gaussian_example();f=np.zeros((1,1))
    a,b,p=parity(m,[[sensor(0,'A',[(.1,),(.2,)])]],f)
    assert '3' not in a['target_block_weights']
    assert len(a['target_block_weights'])==2


def test_direct_hand_closed_gaussian_joint_density():
    m0=gaussian_example(X=2,M=1)
    spec=m0.to_dict();spec['id']='manual-gaussian-joint'
    spec['birth']=[[.4]];spec['clutter_rate']=0.;spec['detection']=1.;spec['detection_response']=[0.]
    spec['birth_response']=[[0.]];spec['field_response']=[[0.]]
    spec['birth_mean_response']=[[[0.],[0.]]]
    spec['survival_response']=[0.];spec['motion_field_forcing']=[[0.],[0.]]
    m=GaussianModel(spec)
    # One single physical Gaussian X with two independent noisy channels.
    s1=sensor(0,'A',[(.2,)],measurement_matrix=((1.,0.),),extra_covariance=((.15,),))
    s2=sensor(0,'B',[(-.1,)],measurement_matrix=((0.,1.),),extra_covariance=((.25,),))
    y=np.array([.2,-.1]);C=m.birth_covariances[0]
    HH=np.array([[1.,0.],[0.,1.]])
    R=np.diag([.1+.15,.1+.25])
    density=m.density(y,HH@m.birth_means[0],HH@C@HH.T+R)
    expected=math.log(.4)-.4+math.log(density)
    a,b,p=parity(m,[[s1,s2]],np.zeros((1,1)))
    assert a['log_evidence']==pytest.approx(expected,rel=0,abs=1e-11)
    assert a['target_block_weights']['3']==pytest.approx(.4*density)
    assert a['target_block_weights']['1']==pytest.approx(0)


def test_active_empty_versus_unavailable_is_informative():
    m=gaussian_example();f=np.zeros((1,1))
    active=sensor(0,'A')
    off=replace(active,status='UNAVAILABLE')
    empty=likelihood_a(m,episodes([[active]]),f,LIMIT)
    no=likelihood_a(m,episodes([[off]]),f,LIMIT)
    assert no['log_evidence']==pytest.approx(0,abs=1e-14)
    assert empty['log_evidence']<0
    assert GaussianMultiSensorPMBM(m,LIMIT).run_epochs(episodes([[off]]),f)['log_evidence']==pytest.approx(0)


def test_evidence_order_and_mark_order_invariant():
    m=gaussian_example();f=np.array([[.12],[-.14]])
    a=sensor(0,'A',[(.3,),(.1,)])
    b=sensor(0,'B',[(.5,)])
    c=sensor(1,'A',[(.1,)])
    left=parity(m,[[a,b],[c]],f)[0]
    right=parity(m,[[b,replace(a,marks=((.1,),(.3,)))],[c]],f)[0]
    assert left['log_evidence']==pytest.approx(right['log_evidence'],abs=1e-12)


def test_finite_field_marginal_three_independent_routes():
    m=gaussian_example(finite=True)
    ep=episodes([[sensor(0,'A',[(.2,)]),sensor(0,'B',[(.3,)])],[sensor(1,'B',[]) ]])
    a=finite_field_marginal(m,ep,algorithm='A',budget=LIMIT)
    b=finite_field_marginal(m,ep,algorithm='B',budget=LIMIT)
    p=finite_field_marginal(m,ep,algorithm='PMBM',budget=LIMIT)
    assert a['field_paths']==b['field_paths']==p['field_paths']==4
    assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=1e-10)
    assert a['log_evidence']==pytest.approx(p['log_evidence'],abs=1e-10)
    assert np.array(a['field_covariance']).shape==(2,1,1)


def test_explicit_joint_clock_hypotheses_not_midpoint_assignment():
    m=gaussian_example();f=np.array([[-.4],[.8]])
    base=O(epoch=0,sensor_id='A',event_id='floating-event',source_sha256=digest('ambiguous-source'),
           event_time=1.0,clock_lower=.75,clock_upper=1.25,marks=((.2,),))
    e0=episodes([[base],[]])
    e1=episodes([[],[replace(base,epoch=1)]])
    with pytest.raises(Refusal):likelihood_a(m,e0,f,LIMIT)
    z0=likelihood_a(m,e0,f,LIMIT,clock_mode='EXPLICIT_HYPOTHESIS')['log_evidence']
    z1=likelihood_a(m,e1,f,LIMIT,clock_mode='EXPLICIT_HYPOTHESIS')['log_evidence']
    result=clock_mixture_evidence(m,[(.3,e0),(.7,e1)],f,budget=LIMIT)
    result_b=clock_mixture_evidence(m,[(.3,e0),(.7,e1)],f,budget=LIMIT,algorithm='B')
    expected=math.log(.3*math.exp(z0)+.7*math.exp(z1))
    assert result['log_evidence']==pytest.approx(expected,abs=1e-12)
    assert result_b['log_evidence']==pytest.approx(expected,abs=1e-12)
    assert sum(result['posterior_clock_weights'])==pytest.approx(1.,abs=1e-13)
    assert result['prior_clock_weights']==[.3,.7]
    with pytest.raises(Refusal):clock_mixture_evidence(m,[(.2,e0),(.7,e1)],f,budget=LIMIT)


def test_unknown_nonindependent_duplicate_bad_covariance_refused():
    m=gaussian_example();f=np.zeros((1,1))
    o=sensor(0,'A',[(.2,)])
    with pytest.raises(Refusal):likelihood_a(m,episodes([[replace(o,status='UNKNOWN')]]),f)
    with pytest.raises(Refusal):likelihood_a(m,episodes([[o,replace(o,sensor_id='B',event_id='B')]]),f)
    with pytest.raises(Refusal):O.from_dict(dict(o.__dict__,independence='MYSTERY'))
    with pytest.raises(Refusal):sensor(0,'B',[(.2,)],extra_covariance=((-5.,),))
    with pytest.raises(Refusal):likelihood_a(m,episodes([[o]]),np.zeros((2,1)))
    with pytest.raises(Refusal):likelihood_a(m,episodes([[replace(o,event_time=1.,clock_lower=.8,clock_upper=1.2)]]),f)


def test_zero_birth_zero_clutter_and_no_detection():
    m0=gaussian_example()
    spec=m0.to_dict();spec['id']='zero-birth'
    spec['birth']=[[0.]];spec['clutter_rate']=0.
    m=GaussianModel(spec)
    a,b,p=parity(m,[[sensor(0,'A')]],np.zeros((1,1)))
    assert a['log_evidence']==pytest.approx(0)
    m0=gaussian_example();spec=m0.to_dict();spec['id']='zero-detection';spec['detection']=0.
    md=GaussianModel(spec)
    a,b,p=parity(md,[[sensor(0,'A')]],np.zeros((1,1)))
    assert a['log_evidence']==pytest.approx(-md.clutter_rate)


def test_manual_clock_revision_and_late_replay(tmp_path):
    m=gaussian_example();fields=[[-.2],[.2]]
    oo=[sensor(1,'A',[(.1,)]),sensor(0,'B',[(.2,)]),sensor(0,'A',[(-.2,)])]
    s=GaussianEpochReanalysis(m,fields,((0.,1.),(1.,2.)),budget=LIMIT)
    for o in oo:s.commit(o,expected_generation=s.generation)
    want=likelihood_a(m,episodes([[oo[1],oo[2]],[oo[0]]]),np.array(fields),LIMIT)
    assert s.result()['log_evidence']==pytest.approx(want['log_evidence'],abs=1e-12)
    assert s.history[1]['late_or_correction'] is True
    snap=s.checkpoint();original=s.result()
    with pytest.raises(Refusal):s.commit(sensor(0,'C'),expected_generation=0)
    with pytest.raises(Refusal):s.commit(replace(oo[2],revision=2),expected_generation=3,expected_revision=0)
    assert s.checkpoint()==snap
    updated=replace(oo[2],revision=1,marks=((.6,),),source_sha256=digest('corrected-frame'))
    s.commit(updated,expected_generation=3,expected_revision=0)
    assert s.result()['log_evidence']!=original['log_evidence']
    file=tmp_path/'ledger.json';s.save(file)
    trusted=hashlib.sha256(file.read_bytes()).hexdigest()
    restored=GaussianEpochReanalysis.load(file,m,trusted_digest=trusted)
    assert restored.checkpoint()==s.checkpoint()
    assert restored.commit(updated,expected_generation=restored.generation)['disposition']=='IDEMPOTENT_NO_CHANGE'
    with pytest.raises(Refusal):GaussianEpochReanalysis.load(file,m,trusted_digest='0'*64)
    doc=json.loads(file.read_text());doc['payload']['current']['log_evidence']+=1
    doc['digest']=digest(doc['payload']);file.write_text(json.dumps(doc))
    with pytest.raises(Refusal,match='recomputation'):GaussianEpochReanalysis.load(file,m)


def test_refusal_does_not_partially_mutate_gaussian_filter():
    m=gaussian_example();f=np.zeros(1);o=sensor(0,'A',[(.1,)])
    batch=episodes([[o]])[0];p=GaussianMultiSensorPMBM(m,LIMIT)
    before=p.state_dict()
    with pytest.raises(Refusal):p.update_batch(E(0,0.,1.,(o,replace(o,sensor_id='B',event_id='B',source_sha256=digest('bad-other-source'),status='UNKNOWN'))),f)
    assert p.state_dict()==before
    p.update_batch(batch,f)
    snap=p.state_dict()
    with pytest.raises(Refusal):p.update_batch(E(1,1.,2.,(replace(o,epoch=1,event_id='retry'),)),f)
    assert p.state_dict()==snap


def test_low_budget_and_independent_refusal_atomicity():
    m=gaussian_example();f=np.zeros((1,1))
    o=sensor(0,'A',[(.1,),(.2,)])
    s=GaussianEpochReanalysis(m,f,((0.,1.),),budget=Budget(max_reference_terms=1,max_hypotheses=None,history_lag=None))
    with pytest.raises((Refusal,BudgetExceeded)):
        s.commit(o,expected_generation=0)
    assert s.events=={} and s.current is None and s.generation==0


def test_two_features_same_underlying_raw_origin_refused():
    m=gaussian_example();f=np.zeros((1,1))
    raw=digest('same-image-or-raw-stream')
    x=sensor(0,'A',[(.1,)],raw_origin_sha256=raw)
    y=sensor(0,'B',[(.2,)],raw_origin_sha256=raw)
    with pytest.raises(Refusal,match='duplicate'):
        likelihood_a(m,episodes([[x,y]]),f)
    with pytest.raises(Refusal,match='duplicate'):
        GaussianMultiSensorPMBM(m,LIMIT).run_epochs(episodes([[x,y]]),f)


@pytest.mark.parametrize('seed',range(16))
def test_one_sensor_epoch_parity_with_original_gaussian_pmbm(seed):
    from ffbbp.gaussian_pmbm import GaussianPMBM
    from ffbbp.observations import Scan
    rng=np.random.default_rng(seed)
    m=gaussian_example();fields=rng.normal(size=(2,1))
    rows=[tuple(((float(rng.normal()),),)) if rng.random()<.7 else tuple() for _ in range(2)]
    es=episodes([[sensor(t,'single',rows[t],event_time=t+.5)] for t in range(2)])
    original=GaussianPMBM(m,LIMIT)
    new=GaussianMultiSensorPMBM(m,LIMIT)
    for t in range(2):
        original.update(Scan(t,t+.5,'single',f'ev{t}-single',rows[t]),fields[t])
        new.update_batch(es[t],fields[t])
    assert original.log_evidence==pytest.approx(new.log_evidence,abs=1e-11)
    assert original.summary()['expected_live_count']==pytest.approx(new.summary()['expected_live_count'],abs=1e-10)


def test_atomic_pmmb_second_sensor_failure(monkeypatch):
    m=gaussian_example();p=GaussianMultiSensorPMBM(m,LIMIT)
    batch=episodes([[sensor(0,'A',[(.1,)]),sensor(0,'B',[(.2,)])]])[0]
    state=p.state_dict()
    fn=GaussianMultiSensorPMBM._measure_one_opportunity
    def crash(self,op, law):
        if op.sensor_id=='B':raise Refusal('injected sensor failure')
        return fn(self,op,law)
    monkeypatch.setattr(GaussianMultiSensorPMBM,'_measure_one_opportunity',crash)
    with pytest.raises(Refusal,match='injected'):
        p.update_batch(batch,np.zeros(1))
    assert p.state_dict()==state
