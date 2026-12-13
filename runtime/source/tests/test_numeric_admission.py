from dataclasses import replace
import copy
import numpy as np
import pytest
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from ffbbp.common import NumericInconclusive,Refusal,Budget
from ffbbp.model import Model,example_model
from ffbbp.gaussian_model import gaussian_example
from ffbbp.field import JointFilter,InferenceConfig
from ffbbp.observations import Scan
from ffbbp.security import CustodyKeys,source_signature
from ffbbp.store import EventStore
from ffbbp.runtime import LocalRuntime
from ffbbp.api import create_app,token_digest
from ffbbp.privacy import private_entity_sum,PaillierPrivate,EncryptedRecallClient,EncryptedRecallServer

@pytest.mark.parametrize('model',[example_model(),gaussian_example()])
def test_density_underflow_not_zero_support(model):
 with pytest.raises(NumericInconclusive):model.density([1e5],np.zeros(1),np.eye(1))

@pytest.mark.parametrize('model',[example_model(),gaussian_example()])
def test_failed_update_restores_input_and_rng(model):
 j=JointFilter(model,InferenceConfig(particles=4,seed=18));before=copy.deepcopy(j.state_dict())
 bad=Scan(0,0.,'s','s0',((1e9,),))
 with pytest.raises(NumericInconclusive):j.update(bad)
 assert j.state_dict()==before
 good=replace(bad,marks=((.1,),));j.update(good)
 other=JointFilter(model,InferenceConfig(particles=4,seed=18));other.update(good)
 assert j.result()==other.result()

def test_logistic_saturation_is_refusal():
 spec=example_model().to_dict();spec['detection_response']=[[10000.],[10000.]];m=Model(spec)
 with pytest.raises(NumericInconclusive):m.parameters(0,[1.])

def test_api_object_and_mark_budgets(tmp_path):
 keys=CustodyKeys.generate();st=EventStore(tmp_path/'events.db',keys);priv=Ed25519PrivateKey.generate();pub=priv.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
 app=create_app(LocalRuntime(example_model(),st),{token_digest('test'):{'role':'ingestor','sources':['s']}},{'s':pub},max_marks_per_scan=2)
 c=TestClient(app);h={'Authorization':'Bearer test'}
 assert c.post('/v1/scans',json=[],headers=h).status_code==400
 scan=Scan(0,0.,'s','e',((1.,),(2.,),(3.,)))
 assert c.post('/v1/scans',json={'scan':scan.to_dict(),'signature':source_signature(scan,priv)},headers=h).status_code==422
 assert st.head()['seq']==0;st.close()

def test_empty_public_dimension_private_sum(tmp_path,monkeypatch):
 st=EventStore(tmp_path/'e.db',CustodyKeys.generate())
 # Exercise the largest finite-float U value: no log(0) endpoint.
 monkeypatch.setattr('ffbbp.privacy.secrets.randbelow',lambda n:n-1)
 out=private_entity_sum({},1.,.2,1.,st,'q',dimension=2)
 assert np.all(np.isfinite(out['value']));assert out['floating_sampling_audit'] is False
 st.close()

def test_encrypted_response_bound_to_outstanding_nonce():
 k=PaillierPrivate.generate();c=EncryptedRecallClient(k,1);s=EncryptedRecallServer(k.public,[[0.],[1.]])
 q=c.query([.2]);r=s.evaluate(q)
 with pytest.raises(Refusal):c.decrypt_scores({**r,'nonce':'wrong'},1)
 assert c.decrypt_scores(r,1)['indices']==[0]
 with pytest.raises(Refusal):c.decrypt_scores(r,1)

@pytest.mark.parametrize('model',[example_model(),gaussian_example()])
def test_immutable_numpy_backing_and_prior(model):
 # Cannot make a declared frozen parameter writeable through NumPy's flags API.
 with pytest.raises(ValueError):model.birth.flags.writeable=True
 prior=model.field_prior;prior['kind']='tampered'
 assert model.field_prior['kind']!='tampered'
 config=model.to_dict();config['id']='tampered'
 assert model.to_dict()['id']!='tampered'

@pytest.mark.parametrize('model',[example_model(),gaussian_example()])
def test_track_budget_refuses_atomically(model):
 from ffbbp.common import BudgetExceeded
 j=JointFilter(model,InferenceConfig(particles=4),Budget(max_tracks=1));before=j.state_dict()
 with pytest.raises(BudgetExceeded):j.update(Scan(0,0.,'s','s0',((.1,),(.2,))))
 assert j.state_dict()==before

def test_rejuvenation_failure_rolls_back_committed_update(monkeypatch):
 from ffbbp.common import BudgetExceeded
 j=JointFilter(example_model(finite=False),InferenceConfig(particles=8,seed=55,ess_fraction=1.,rejuvenation_steps=1))
 before=j.state_dict()
 def fail():raise BudgetExceeded('injected rejuvenation budget failure')
 monkeypatch.setattr(j,'_rejuvenate',fail)
 with pytest.raises(BudgetExceeded):j.update(Scan(0,0.,'s','s0',((.1,),)))
 assert j.state_dict()==before
