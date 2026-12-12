"""C4 inherited loopback auth and destructive read-only proof checks."""
from __future__ import annotations
import io,json,os,shutil,sqlite3
from pathlib import Path
import pytest
from ffbbp.p1_c4_supervisor import SupervisedSyntheticService
from ffbbp.p1_c3_wsgi import LocalAuthenticatedApp
from ffbbp.p1_c3_service import CLAIM
from tools.verify_p1_c4_independent import verify,ReviewError

TOKEN='A'*64

@pytest.fixture(scope='module')
def context(tmp_path_factory):
 p=tmp_path_factory.mktemp('c4-http');p.chmod(0o700)
 svc=SupervisedSyntheticService(p)
 return svc,LocalAuthenticatedApp(svc,TOKEN)

def call(app,method,path,body=None,auth=TOKEN,remote='127.0.0.1',host='127.0.0.1:8766'):
 data=b'' if body is None else json.dumps(body,sort_keys=True).encode('utf8')
 env={'REQUEST_METHOD':method,'PATH_INFO':path,'QUERY_STRING':'',
      'REMOTE_ADDR':remote,'HTTP_HOST':host,'CONTENT_TYPE':'application/json',
      'CONTENT_LENGTH':str(len(data)),'wsgi.input':io.BytesIO(data),
      'HTTP_AUTHORIZATION':'Bearer '+auth}
 responses=[]
 buf=b''.join(app(env,lambda s,h:responses.append((s,h))))
 return responses[0][0],json.loads(buf)

def test_loopback_profiles(context):
 _,app=context
 code,r=call(app,'GET','/v1/profiles')
 assert code.startswith('200') and r['real_source_permissions']==0

@pytest.mark.parametrize('auth,remote,host',[
 ('X'*64,'127.0.0.1','127.0.0.1'),(TOKEN,'192.0.2.1','127.0.0.1'),
 (TOKEN,'127.0.0.1','public.example')
])
def test_http_auth_denials(context,auth,remote,host):
 _,app=context
 code,r=call(app,'GET','/v1/profiles',auth=auth,remote=remote,host=host)
 assert code.startswith('403') and r['claim_ceiling']==CLAIM

def test_http_real_request_refused(context):
 s,app=context;q=s.make_request('deny-real','deny-real-idem');q['source_class']='REAL'
 code,r=call(app,'POST','/v1/jobs',q)
 assert code.startswith('409') and r['claim_ceiling']==CLAIM

def test_http_synthetic_native_worker_step(context):
 s,app=context
 q=s.make_request('http-c4','http-c4-create')
 code,r=call(app,'POST','/v1/jobs',q)
 assert code.startswith('201');jid=r['job_id']
 code,done=call(app,'POST',f'/v1/jobs/{jid}/advance',
           s.mutation_request(jid,'HG_INIT',0,'http-native','http-native-idem'))
 assert code.startswith('200') and done['generation']==1
 assert done['claim_ceiling']==CLAIM
 code,status=call(app,'GET',f'/v1/jobs/{jid}')
 assert code.startswith('200') and status['execution_profile'].startswith('P1_C4_')
 assert status['last_grant_state']=='SETTLED'
 code,ev=call(app,'GET',f'/v1/jobs/{jid}/evidence')
 assert code.startswith('200') and ev['audit_head_externally_anchored'] is False

@pytest.fixture(scope='module')
def independent_fixture(tmp_path_factory):
 p=tmp_path_factory.mktemp('c4-independent');p.chmod(0o700)
 service=SupervisedSyntheticService(p)
 job=service.submit(service.make_request('review-one','review-create'))['job_id']
 service.step(job,service.mutation_request(job,'HG_INIT',0,'review-step','review-step-idem'),'HG_INIT')
 source=Path(__file__).resolve().parents[1]
 return service,p,source

def clone(independent_fixture,tmp_path):
 _,src,source=independent_fixture
 p=tmp_path/'clone'
 shutil.copytree(src,p)
 return p,source

def test_independent_grant_native_positive(independent_fixture):
 s,p,src=independent_fixture
 record=verify(p,src,expected_c4_head=s.grants.head(),
               expected_c3_head=s.status(s.grants.rows()[0]['job_id'])['audit_head'])
 assert record['status']=='PASS_LOCAL_TRUSTED_SYNTHETIC_PROFILE_ONLY'
 assert record['settled_grants']==1
 assert record['c3_independent_review']['native_full_independent_review'] is True

def test_tampered_body_refused(independent_fixture,tmp_path):
 p,source=clone(independent_fixture,tmp_path)
 with sqlite3.connect(p/'c4_grants.sqlite') as db:
  db.execute("UPDATE audit SET body=? WHERE seq=1",('{"event":"FAKE"}',))
 with pytest.raises(ReviewError,match='BODY_HASH'):verify(p,source,native=False)

def test_rehashed_body_with_original_head_refused(independent_fixture,tmp_path):
 p,source=clone(independent_fixture,tmp_path)
 import hashlib
 s='{"event":"PREPARED"}';sh=hashlib.sha256(s.encode()).hexdigest()
 with sqlite3.connect(p/'c4_grants.sqlite') as db:
  db.execute('UPDATE audit SET body=?,body_sha=? WHERE seq=1',(s,sh))
 with pytest.raises(ReviewError,match='AUDIT_CHAIN_REHASH'):verify(p,source,native=False)

def test_forged_settled_source_without_generation_refused(independent_fixture,tmp_path):
 p,source=clone(independent_fixture,tmp_path)
 with sqlite3.connect(p/'jobs.sqlite') as db:
  db.execute('UPDATE jobs SET generation=0,spent_native_steps=0')
 with pytest.raises(ReviewError,match='NO_NATIVE_GENERATION'):verify(p,source,native=False)

def test_fake_full_release_profile_refused(independent_fixture,tmp_path):
 p,source=clone(independent_fixture,tmp_path)
 with sqlite3.connect(p/'c4_grants.sqlite') as db:
  db.execute("UPDATE meta SET value='FULL_RELEASE_ALLOWED' WHERE key='permission'")
 with pytest.raises(ReviewError,match='PROFILE_OR_LEDGER_CHANGED'):verify(p,source,native=False)

def test_profile_tamper_refused(independent_fixture,tmp_path):
 p,source=clone(independent_fixture,tmp_path)
 altered=tmp_path/'altered_source';(altered/'release').mkdir(parents=True)
 profile=json.loads((source/'release/P1_C4_LOCAL_HOST_PROFILE.json').read_text())
 profile['real_source_permissions']=1
 (altered/'release/P1_C4_LOCAL_HOST_PROFILE.json').write_text(json.dumps(profile))
 with pytest.raises(ReviewError,match='PROFILE_PROMOTION'):verify(p,altered,native=False)

def test_changed_expected_c3_head_fails(independent_fixture):
 _,p,src=independent_fixture
 with pytest.raises(Exception):verify(p,src,expected_c3_head='0'*64)

def test_changed_expected_c4_head_fails(independent_fixture):
 _,p,src=independent_fixture
 with pytest.raises(ReviewError,match='EXPECTED_OUT_OF_BAND_HEAD'):
  verify(p,src,expected_c4_head='0'*64,native=False)

def test_archive_not_external_attestation(independent_fixture):
 _,p,src=independent_fixture
 report=verify(p,src,native=False)
 assert report['out_of_band_grant_head_supplied'] is False
 assert report['out_of_band_c3_head_supplied'] is False
 assert report['real_source_permissions']==0
