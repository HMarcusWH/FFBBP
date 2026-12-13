from fractions import Fraction
import numpy as np
import pytest
from ffbbp import Refusal,example_model,Budget
from ffbbp.certificates import posterior_box,prior_pruning_tv,finite_kernel_path_tv,exact_joint_quotient,BoundedTestMartingale
from ffbbp.calibration import fit_affine_sensor,fit_model_scales
from ffbbp.field import InferenceConfig
from ffbbp.observations import Scan

@pytest.mark.parametrize('seed',range(5))
def test_posterior_bound(seed):
 r=np.random.default_rng(seed);lo=r.uniform(.01,.5,5);hi=lo+r.uniform(0,.3,5);b=posterior_box(lo,hi)
 for _ in range(100):
  u=r.uniform(lo,hi);p=u/u.sum();assert np.all(p>=np.array(b['lower'])-1e-14);assert np.all(p<=np.array(b['upper'])+1e-14)

def test_zero_denominator_refused():
 with pytest.raises(Refusal):posterior_box([0.,0.],[1.,2.])
 assert prior_pruning_tv(.01,2.,.2)==pytest.approx(.1)

def test_joint_quotient():
 # Both original states have the same future observational law after lumping.
 j=[[[['1/2','0'],['0','1/2']],[['1/2','0'],['0','1/2']]]]
 q=exact_joint_quotient(j,[0,0]);assert q['quotient_states']==1
 # Different observation probabilities require splitting even with same total transition row.
 j2=[[[['1','0'],['0','0']],[['0','0'],['1','0']]]]
 q=exact_joint_quotient(j2,[0,0]);assert q['quotient_states']==2

def test_kernel_tv():
 r=finite_kernel_path_tv([[1.,0.],[0.,1.]],[[.9,.1],[.1,.9]],3)
 assert r['path_tv_upper']==pytest.approx(1-.9**3)

def test_martingale_premise_not_promoted():
 m=BoundedTestMartingale();r=m.update(.2);assert not r['null_conditional_mean_premise_checked']
 with pytest.raises(Refusal):m.update(2.)

def test_affine_training():
 r=[{'id':str(i),'partition':'TRAIN','raw':[float(i)],'calibrated_target':[2.*i+1]} for i in range(8)]
 c=fit_affine_sensor(r);assert c['matrix'][0][0]==pytest.approx(2.);assert c['offset'][0]==pytest.approx(1.)
 r[-1]['partition']='CONFIRM'
 with pytest.raises(Refusal):fit_affine_sensor(r)

def test_model_train_boundary_and_fit():
 m=example_model();s=[Scan(0,0.,'s','a',((.2,),),partition='CONFIRM')]
 with pytest.raises(Refusal):fit_model_scales(m,s)
 from dataclasses import replace
 train=[replace(s[0],partition='TRAIN')]
 fit,report=fit_model_scales(m,train,InferenceConfig(engine='finite'),Budget(max_hypotheses=None),max_iterations=40)
 assert fit.digest!=m.digest;assert report['optimizer_success'];assert not report['confirmation_evidence']
