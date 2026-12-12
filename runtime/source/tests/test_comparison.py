from dataclasses import replace
import numpy as np
import pytest
from ffbbp import example_model,Budget,Refusal
from ffbbp.observations import Scan
from ffbbp.field import JointFilter,InferenceConfig
from ffbbp.comparison import model_bank,compare_models,heldout_predictive,observational_parameter_signature
from ffbbp.assurance import admit,FidelityController
from ffbbp.metrics import gospa,binomial_interval,brier


def data():return [Scan(0,0.,'s','a',((.2,),)),Scan(1,1.,'s','b',())]

def test_seven_real_models():
 bank=model_bank(example_model());assert len(bank)==7
 ss=data();r=compare_models(bank,ss,{m.id:1/7 for m in bank},InferenceConfig(particles=8,seed=5),Budget(max_hypotheses=8),workers=2)
 assert sum(x['posterior_bank_probability'] for x in r['ranking'])==pytest.approx(1)
 assert all(np.isfinite(x['log_evidence']) for x in r['ranking']);assert not r['causal_identification']
 d=admit(r['results'][0],ss,r);assert d['status']=='SOFT_ONLY';assert not d['hard_identity_authorized']

def test_confirm_not_refit():
 m=example_model();ss=data();train=[replace(ss[0],partition='TRAIN')];confirm=[replace(ss[1],partition='CONFIRM')]
 a=heldout_predictive(m,train,confirm,InferenceConfig(engine='finite'))
 assert a['frozen_model_digest']==m.digest
 with pytest.raises(Refusal):heldout_predictive(m,confirm,train)

def test_wrong_bank_priors_refused():
 b=model_bank(example_model())
 with pytest.raises(Refusal):compare_models(b,data(),{m.id:.1 for m in b})

def test_equivalent_fields():
 b=model_bank(example_model());s=b[1].to_dict();s['id']='same';s['field_prior']['initial']=[.1,.9]
 from ffbbp import Model
 assert observational_parameter_signature(b[1])==observational_parameter_signature(Model(s))

def test_gospa_and_coverage():
 assert gospa([[0.]],[[0.]])==0
 assert gospa([],[[0.]])==pytest.approx(2**.5)
 assert gospa([[0.]],[[3.]])==2
 assert binomial_interval(0,20)[0]==0;assert binomial_interval(20,20)[1]==1
 assert brier([.9,.2],[1,0])==pytest.approx(.025)

def test_hysteresis():
 f=FidelityController();assert f.observe(.1,.1)=='REFERENCE'
 assert f.observe(0.,1.)=='REFERENCE';assert f.observe(0.,1.)=='REFERENCE';assert f.observe(0.,1.)=='FAST'
