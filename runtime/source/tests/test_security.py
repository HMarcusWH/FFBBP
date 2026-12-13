from dataclasses import replace
import json
import numpy as np
import pytest
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from ffbbp import example_model,Budget,Refusal
from ffbbp.observations import Scan
from ffbbp.security import CustodyKeys,source_signature,verify_signed
from ffbbp.store import EventStore
from ffbbp.runtime import LocalRuntime
from ffbbp.field import InferenceConfig
from ffbbp.api import create_app,token_digest
from ffbbp.privacy import PaillierPrivate,EncryptedRecallClient,EncryptedRecallServer,private_entity_sum

@pytest.fixture
def setup(tmp_path):
 keys=CustodyKeys.generate();store=EventStore(tmp_path/'events.sqlite',keys);origin=Ed25519PrivateKey.generate();pub=origin.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
 yield keys,store,origin,pub
 store.close()

def s(t=0):return Scan(t,float(t),'sensor',f's{t}',((.2,),))

def test_encryption_and_signatures(setup):
 keys,store,priv,pub=setup;blob=keys.seal({'x':'secret'},{'a':1});assert b'secret' not in blob
 assert keys.open(blob,{'a':1})=={'x':'secret'}
 with pytest.raises(Refusal):keys.open(blob,{'a':2})
 env=keys.signed({'x':2});assert verify_signed(env,keys.public_bytes())=={'x':2}
 env['payload']['x']=3
 with pytest.raises(Refusal):verify_signed(env,keys.public_bytes())

def test_append_replay_corrections(setup):
 _,store,priv,pub=setup
 assert store.ingest(s(1),source_signature(s(1),priv),pub)['status']=='ADMITTED'
 assert store.ingest(s(),source_signature(s(),priv),pub)['status']=='REPLAY_REQUIRED'
 assert store.ingest(s(),source_signature(s(),priv),pub)['status']=='DUPLICATE'
 fix=replace(s(),revision=1,marks=((.8,),));assert store.ingest(fix,source_signature(fix,priv),pub)['status']=='REPLAY_REQUIRED'
 assert store.scans()[0].marks==((.8,),);assert store.verify()['status']=='PASS'
 rt=LocalRuntime(example_model(),store,InferenceConfig(engine='finite'),Budget(max_hypotheses=None));run,receipt=rt.replay();assert rt.restore().result()==run['result']
 assert verify_signed(receipt,store.keys.public_bytes())['decision']['status']=='SOFT_ONLY'

def test_tampering_and_pinned_head(setup):
 _,store,priv,pub=setup;store.ingest(s(),source_signature(s(),priv),pub);head=store.head()
 store.ingest(s(1),source_signature(s(1),priv),pub)
 with pytest.raises(Refusal):store.verify(head)
 store.db.execute("UPDATE events SET epoch=4 WHERE seq=1")
 with pytest.raises(Refusal):store.verify()

def test_retention_no_silent_replay(setup):
 _,store,priv,pub=setup;store.ingest(s(),source_signature(s(),priv),pub);store.purge_before_epoch(1,'test retention policy')
 assert store.verify()['purged_records']==1
 with pytest.raises(Refusal):store.scans()
 store.db.execute("UPDATE events SET epoch=8 WHERE seq=1")
 with pytest.raises(Refusal):store.verify()

def test_stale_checkpoint(setup):
 _,store,priv,pub=setup;store.ingest(s(),source_signature(s(),priv),pub);store.checkpoint('x',{'state':1})
 store.ingest(s(1),source_signature(s(1),priv),pub)
 with pytest.raises(Refusal):store.load_checkpoint('x')

def test_api_auth_and_roles(setup):
 _,store,priv,pub=setup;runtime=LocalRuntime(example_model(),store,InferenceConfig(engine='finite'))
 creds={token_digest('input-secret'):{'role':'ingestor','sources':['sensor']},token_digest('analysis-secret'):{'role':'analyst'},token_digest('audit-secret'):{'role':'auditor'}}
 app=create_app(runtime,creds,{'sensor':pub});client=TestClient(app)
 assert client.get('/v1/health').status_code==200;assert client.get('/v1/audit').status_code==401
 body={'scan':s().to_dict(),'signature':source_signature(s(),priv)}
 assert client.post('/v1/scans',json=body,headers={'Authorization':'Bearer analysis-secret'}).status_code==403
 assert client.post('/v1/scans',json=body,headers={'Authorization':'Bearer input-secret'}).status_code==200
 r=client.post('/v1/analyze',json={},headers={'Authorization':'Bearer analysis-secret'});assert r.status_code==200,r.text
 assert r.json()['payload']['decision']['status']=='SOFT_ONLY';assert 'tracks' not in r.json()['payload']['result']
 assert client.get('/v1/audit',headers={'Authorization':'Bearer audit-secret'}).status_code==200

def test_api_payload_limit(setup):
 _,store,_,pub=setup;rt=LocalRuntime(example_model(),store)
 app=create_app(rt,{token_digest('secret'):{'role':'ingestor','sources':['sensor']}},{'sensor':pub},max_body=100)
 c=TestClient(app);assert c.post('/v1/scans',content='x'*101,headers={'Authorization':'Bearer secret'}).status_code==413

def test_entity_budget(setup):
 _,store,_,_=setup;r=private_entity_sum({'a':[1.,2.],'b':[-1.,0.]},1.,.3,.5,store,'cohort')
 assert r['epsilon_composed']==pytest.approx(.3)
 with pytest.raises(Refusal):private_entity_sum({'a':[1.]},1.,.3,.5,store,'cohort')

def test_real_encrypted_recall():
 key=PaillierPrivate.generate();client=EncryptedRecallClient(key,2)
 db=[[0.,0.],[1.,2.],[-1.,-.5]];server=EncryptedRecallServer(key.public,db)
 q=[.2,.1];query=client.query(q);response=server.evaluate(query);answer=client.decrypt_scores(response,3)
 distances=np.sum((np.array(db)-q)**2,axis=1);order=np.argsort(distances)
 assert answer['indices']==order.tolist();assert answer['squared_distances']==pytest.approx(distances[order],abs=1e-8)
 assert 'lam' not in vars(server.public)
 with pytest.raises(Refusal):server.evaluate(query)
 assert client.query(q)['ciphertext']!=query['ciphertext']

def test_key_permissions(tmp_path):
 p=tmp_path/'keys.json';k=CustodyKeys.generate();k.save(p);q=CustodyKeys.load(p);assert k.public_bytes()==q.public_bytes()
 with pytest.raises(Refusal):k.save(p)
 p.chmod(0o644)
 import os
 if os.name!='nt':
  with pytest.raises(Refusal):CustodyKeys.load(p)


def test_incremental_and_late_rewind(setup):
 _,store,priv,pub=setup;rt=LocalRuntime(example_model(),store,InferenceConfig(particles=10,seed=11),Budget(history_lag=2))
 for scan in [s(),s(1)]:
  store.ingest(scan,source_signature(scan,priv),pub);run,_=rt.incremental()
 assert run['execution_kind']=='APPEND_RESUME'
 full,_=rt.replay();assert full['result']==run['result']
 fixed=replace(s(),revision=1,marks=((-.7,),));store.ingest(fixed,source_signature(fixed,priv),pub)
 rewound,_=rt.incremental();assert rewound['execution_kind']=='FULL_REPLAY'
 full,_=rt.replay();assert full['result']==rewound['result']
