"""Loopback WSGI auth, strict input and route boundaries."""
from __future__ import annotations
import io,json
import pytest
from ffbbp.p1_c3_service import SyntheticService,CLAIM
from ffbbp.p1_c3_wsgi import LocalAuthenticatedApp

TOKEN='R'*64
@pytest.fixture(scope='module')
def context(tmp_path_factory):
 root=tmp_path_factory.mktemp('c3http');root.chmod(0o700)
 service=SyntheticService(root);return service,LocalAuthenticatedApp(service,TOKEN)


def call(app,method,path,body=None,auth=TOKEN,remote='127.0.0.1',host='127.0.0.1:8765',headers=None,ctype='application/json'):
 if body is None:blob=b''
 elif isinstance(body,bytes):blob=body
 else:blob=json.dumps(body,allow_nan=False).encode()
 env={'REQUEST_METHOD':method,'PATH_INFO':path,'QUERY_STRING':'',
      'REMOTE_ADDR':remote,'HTTP_HOST':host,'CONTENT_TYPE':ctype,
      'CONTENT_LENGTH':str(len(blob)),'wsgi.input':io.BytesIO(blob),
      'HTTP_AUTHORIZATION':'Bearer '+auth}
 if headers:env.update(headers)
 status=[]
 result=app(env,lambda s,h:status.append(s))
 return status[0],json.loads(b''.join(result))


def test_unauthorized_is_refused(context):
 s,app=context
 for token in ('incorrect'*6,'','a'*50):
  code,data=call(app,'GET','/v1/profiles',auth=token)
  assert code.startswith('403') and data['claim_ceiling']==CLAIM

@pytest.mark.parametrize('remote,host,headers',[
 ('8.8.8.8','127.0.0.1',None),('192.0.2.1','localhost',None),
 ('127.0.0.1','evil.example',None),
 ('127.0.0.1','localhost',{'HTTP_X_FORWARDED_FOR':'127.0.0.1'}),
 ('127.0.0.1','localhost',{'HTTP_FORWARDED':'for=127.0.0.1'}),
])
def test_no_reverse_proxy_or_remote(context,remote,host,headers):
 _,app=context;code,data=call(app,'GET','/v1/profiles',remote=remote,host=host,headers=headers)
 assert code.startswith('403')


def test_auth_valid_profiles(context):
 _,app=context;code,data=call(app,'GET','/v1/profiles')
 assert code.startswith('200') and len(data['runnable'])==1
 assert data['real_source_permissions']==0

@pytest.mark.parametrize('body',[
 b'{"schema":1,"schema":2}', b'{"x":NaN}',b'{"x":Infinity}',
 b'{"x":-Infinity}', b'{not json}',b'[]',
])
def test_malformed_json_refused(context,body):
 _,app=context;code,data=call(app,'POST','/v1/jobs',body=body)
 assert not code.startswith('200') and not code.startswith('201')
 assert data['claim_ceiling']==CLAIM


def test_wrong_content_type_and_large_body(context):
 _,app=context
 code,_=call(app,'POST','/v1/jobs',body=b'{}',ctype='text/plain');assert code.startswith('409')
 code,_=call(app,'POST','/v1/jobs',body=b' '*8193);assert code.startswith('409')

@pytest.mark.parametrize('path',[
 '/v1/jobs/../admin','/v1/jobs//admin','/v1/jobs/%2e%2e',
 '/v1/real-source-upload','/v1/actors','/v1/jobs/job-123/release'
])
def test_unimplemented_routes_and_unsafe_paths(context,path):
 _,app=context;code,data=call(app,'GET',path)
 assert code.startswith(('400','404')) and data['claim_ceiling']==CLAIM


def test_http_submit_and_one_authenticated_native_step(context):
 s,app=context
 q=s.make_request('http-submit','http-create')
 code,created=call(app,'POST','/v1/jobs',q)
 assert code.startswith('201');j=created['job_id']
 code,again=call(app,'POST','/v1/jobs',q)
 assert code.startswith('200') and again['job_id']==j
 code,data=call(app,'POST',f'/v1/jobs/{j}/advance',
      s.mutation_request(j,'HG_INIT',0,'http-first','http-step-1'))
 assert code.startswith('200') and data['generation']==1
 code,status=call(app,'GET',f'/v1/jobs/{j}')
 assert status['generation']==1 and status['state']=='ACTIVE'
 code,claim=call(app,'GET',f'/v1/jobs/{j}/claims')
 assert claim['status']=='SOFT_ONLY_ABSTAIN'
 code,ev=call(app,'GET',f'/v1/jobs/{j}/evidence')
 assert ev['audit_head_externally_anchored'] is False
 code,replay=call(app,'GET',f'/v1/jobs/{j}/replay')
 assert replay['status']=='INTERNAL_REPLAY_VERIFIED'
 code,posterior=call(app,'GET',f'/v1/jobs/{j}/posterior')
 assert code.startswith('409') and posterior['reason']=='C3_COMPLETE_SOURCE_FAMILIES_REQUIRED'


def test_unauthorized_cannot_mutate_existing_job(context):
 s,app=context
 j=s.submit(s.make_request('auth-mutation','auth-mutation-create'))['job_id']
 req=s.mutation_request(j,'HG_INIT',0,'auth-req','auth-req-idem')
 code,_=call(app,'POST',f'/v1/jobs/{j}/advance',req,auth='X'*64)
 assert code.startswith('403') and s.status(j)['generation']==0
