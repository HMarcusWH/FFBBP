import numpy as np
import pytest
from ffbbp import example_model,Budget,Refusal
from ffbbp.observations import Scan
from ffbbp.field import JointFilter,InferenceConfig,systematic
from ffbbp.reference import integrate_finite
from ffbbp.simulate import simulate

B=Budget(max_hypotheses=None,history_lag=None)

def data():return [Scan(0,0.,'s','a',((-.2,),)),Scan(1,1.,'s','b',((.4,),)),Scan(2,2.,'s','c',())]

def test_joint_exact_reference():
 m=example_model();ss=data();j=JointFilter(m,InferenceConfig(engine='finite'),B).run(ss);a=integrate_finite(m,ss,'A',B)
 assert j['log_evidence']==pytest.approx(a['log_evidence'],abs=1e-11)
 assert np.array(j['field']['mean'])==pytest.approx(np.array(a['field_mean']),abs=1e-11)
 assert j['status']=='ENUMERATED_FINITE_BINARY64'

def test_particle_checkpoint_exact_replay():
 m=example_model(finite=False);cfg=InferenceConfig(particles=16,seed=7,ess_fraction=1.,rejuvenation_steps=1)
 j=JointFilter(m,cfg,B);ss=data();j.update(ss[0]);j.update(ss[1]);q=JointFilter.from_state(m,j.state_dict());j.update(ss[2]);q.update(ss[2])
 assert j.state_dict()==q.state_dict();assert j.result()==q.result()

@pytest.mark.parametrize('seed',range(3))
def test_particle_evidence_close(seed):
 m=example_model();ss=data();a=integrate_finite(m,ss,'A',B)
 j=JointFilter(m,InferenceConfig(particles=400,seed=seed),B).run(ss)
 assert j['log_evidence']==pytest.approx(a['log_evidence'],abs=.16)
 assert np.max(np.abs(np.asarray(j['field']['mean'])-a['field_mean']))<.18

def test_simulation_no_oracle_leak():
 m=example_model();ss,truth=simulate(m,5,3);assert all('live_objects' not in s.to_dict() for s in ss)
 assert truth['oracle_only']
 j=JointFilter(m,InferenceConfig(particles=12,seed=8),Budget(history_lag=2)).run(ss)
 assert len(j['field']['mean'])==5

def test_resampling_unbiased_smoke():
 rng=np.random.default_rng(1);counts=np.zeros(3)
 for _ in range(3000):counts+=np.bincount(systematic([.1,.2,.7],rng),minlength=3)
 assert counts/counts.sum()==pytest.approx([.1,.2,.7],abs=.012)

def test_prior_refusal():
 with pytest.raises(Refusal):JointFilter(example_model(finite=False),InferenceConfig(engine='finite'))

def test_inference_dimension_four():
 m=example_model(D=4,M=2,K=2,finite=False);ss,_=simulate(m,5,4)
 j=JointFilter(m,InferenceConfig(particles=6),Budget(history_lag=2)).run(ss)
 assert len(j['tracking']['live_state_intensity'])==4
