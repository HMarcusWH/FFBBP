"""Real owner routing; no mathematical posterior fusion or fake native backend."""
from dataclasses import replace
from pathlib import Path
import copy, io, json, os, sqlite3, subprocess, sys, threading, urllib.request
import pytest
from ffbbp.common import Refusal, canonical, digest
from ffbbp.u08b_profile_broker import ProfileBroker, R8_PROFILE, CO_PROFILE, SCHEMA
from ffbbp.u08b_broker_wsgi import BrokerApplication
from ffbbp.u07_count_laws import CountFactor
from ffbbp.u07_operator_laws import OperatorFactor
from ffbbp.u07_joint_reference import COModel
from ffbbp.u08_co_journal import COJournal
ROOT = Path(__file__).resolve().parents[1]


def r8case(): return json.loads(next((ROOT/'research_cases').glob('R80_CASE_02_*')).read_text())
def comodel():
    return COModel((0.,), ((.2,),), ('rate',), (
        CountFactor(source_id='C', revision=0, axis=0, cell_id='cell', lower=2, upper=2),
        OperatorFactor(source_id='O', revision=0, linear=(.5,), quadratic=((.1,),), reading=.7, scale=1.2)))

def register(b, profile, key='create'):
    return b.register(profile, r8case() if profile == R8_PROFILE else comodel().spec(), key)['route_id']

def co_request(b, rid, key='edit', **changes):
    before = b.inspect(rid, CO_PROFILE)['native']['result']['functional_target']
    model = COModel.from_spec(before)
    f = replace(model.factors[0], revision=model.factors[0].revision+1, **(changes or {'lower':3, 'upper':3}))
    return {'key':key,'expected':b.token(rid,CO_PROFILE),'target_spec':replace(model,factors=(f,model.factors[1])).spec()}

def r8_request(b, rid, key='run', action='RUN', slot=None, payload=None):
    return {'key':key,'expected':b.token(rid,R8_PROFILE),'action':action,'slot':slot,'payload':payload}

@pytest.mark.parametrize('profile',[R8_PROFILE,CO_PROFILE])
def test_native_owner_registration_is_idempotent_across_restart(tmp_path,profile):
    b=ProfileBroker(tmp_path/'broker');r=register(b,profile)
    assert register(ProfileBroker(b.root),profile)==r
    assert b.token(r,profile)['profile_id']==profile
    assert b.token(r,profile)['native_digest']==digest(b.token(r,profile)['native'])

@pytest.mark.parametrize('profile',[R8_PROFILE,CO_PROFILE])
def test_actual_native_commit_idempotency_and_no_other_posterior(tmp_path,profile):
    b=ProfileBroker(tmp_path/'broker');r=register(b,profile)
    req=r8_request(b,r) if profile==R8_PROFILE else co_request(b,r)
    got=b.execute(r,profile,req)
    assert b.execute(r,profile,req)==got
    assert ProfileBroker(b.root).execute(r,profile,req)==got
    assert not got['cross_profile_fusion'] and not got['production_authorized']
    assert b.verify(r,profile)['native']


def test_both_profiles_coexist_no_profile_or_token_confusion(tmp_path):
    b=ProfileBroker(tmp_path/'broker');r=register(b,R8_PROFILE,'r8');c=register(b,CO_PROFILE,'co')
    initial_c=b.token(c,CO_PROFILE);rr=b.execute(r,R8_PROFILE,r8_request(b,r))
    assert b.token(c,CO_PROFILE)==initial_c
    req=co_request(b,c);req['expected']=b.token(r,R8_PROFILE)
    with pytest.raises(Refusal,match='TOKEN_ROUTE'):b.execute(c,CO_PROFILE,req)
    with pytest.raises(Refusal,match='PROFILE'):b.inspect(r,CO_PROFILE)
    b.execute(c,CO_PROFILE,co_request(b,c));assert b.inspect(r,R8_PROFILE)['native']['result']['posterior']['components']
    assert b.export(r,R8_PROFILE)['kind']=='R8_PRIVATE_SQLITE_EXPORT_DESCRIPTOR'
    assert b.export(c,CO_PROFILE)['kind']=='CO_FULL_TARGET_HISTORY_JSON'

@pytest.mark.parametrize('field',['route_id','profile_id','kind','native_digest','programme_release','production_authorized'])
def test_token_wrapper_substitution_rejected(tmp_path,field):
    b=ProfileBroker(tmp_path/'broker');r=register(b,CO_PROFILE);req=co_request(b,r)
    req['expected'][field]='FORGED'
    before=b.token(r,CO_PROFILE)
    with pytest.raises(Refusal):b.execute(r,CO_PROFILE,req)
    assert b.token(r,CO_PROFILE)==before


def test_wrong_request_type_and_unknown_fields_are_refused(tmp_path):
    b=ProfileBroker(tmp_path/'broker');r=register(b,CO_PROFILE)
    with pytest.raises(Refusal):b.execute(r,CO_PROFILE,{'prepared':{'production_authorized':True}})
    req=co_request(b,r);req['owner_path']='/tmp/not-an-owner'
    with pytest.raises(Refusal):b.execute(r,CO_PROFILE,req)


def test_create_key_does_not_allow_rebinding_model_or_profile(tmp_path):
    b=ProfileBroker(tmp_path/'broker');r=register(b,CO_PROFILE)
    with pytest.raises(Refusal):b.register(R8_PROFILE,r8case(),'create')
    m=replace(comodel(),mean=(.1,))
    with pytest.raises(Refusal):b.register(CO_PROFILE,m.spec(),'create')
    assert b.inspect(r,CO_PROFILE)['native']['generation']==0

@pytest.mark.parametrize('key',['../escape','','a'*97,'a\n',False])
def test_invalid_keys_refused(tmp_path,key):
    with pytest.raises(Refusal):ProfileBroker(tmp_path/'b').register(CO_PROFILE,comodel().spec(),key)

@pytest.mark.parametrize('route',['../../outside','route-xyz','',False])
def test_invalid_routes_refused(tmp_path,route):
    with pytest.raises(Refusal):ProfileBroker(tmp_path/'b').token(route,CO_PROFILE)


def test_foreign_catalog_private_root_and_symlink_refused(tmp_path):
    b=ProfileBroker(tmp_path/'b');r=register(b,CO_PROFILE)
    owner=b.owners/r;renamed=b.owners/'saved';owner.rename(renamed);owner.symlink_to(renamed,target_is_directory=True)
    with pytest.raises(ValueError):b.inspect(r,CO_PROFILE)
    public=tmp_path/'public';public.mkdir(mode=0o755)
    with pytest.raises(ValueError):ProfileBroker(public)
    foreign=tmp_path/'foreign';foreign.mkdir(mode=0o700)
    with sqlite3.connect(foreign/'routes.sqlite') as db:db.execute('CREATE TABLE other(x)')
    (foreign/'routes.sqlite').chmod(0o600)
    with pytest.raises(Refusal,match='FOREIGN'):ProfileBroker(foreign)


def test_catalog_native_owner_binding_is_checked(tmp_path):
    b=ProfileBroker(tmp_path/'b');r=register(b,CO_PROFILE)
    with sqlite3.connect(b.path) as db:db.execute("UPDATE routes SET native_id='R8'")
    with pytest.raises(Refusal):b.token(r,CO_PROFILE)

@pytest.mark.parametrize('point',['after_catalog_intent','after_native_admission'])
@pytest.mark.parametrize('profile',[R8_PROFILE,CO_PROFILE])
def test_real_process_death_registration_retry(tmp_path,point,profile):
    root=tmp_path/'b';initial=r8case() if profile==R8_PROFILE else comodel().spec()
    payload=tmp_path/'input.json';payload.write_bytes(canonical(initial))
    code='''import os,sys,json
from ffbbp.u08b_profile_broker import ProfileBroker
b=ProfileBroker(sys.argv[1]);b._checkpoint=lambda p:os._exit(73) if p==sys.argv[4] else None
b.register(sys.argv[2],json.load(open(sys.argv[3])),'create')
'''
    proc=subprocess.run([sys.executable,'-B','-c',code,str(root),profile,str(payload),point],capture_output=True,timeout=40)
    assert proc.returncode==73,proc.stderr.decode()
    b=ProfileBroker(root);r=b.register(profile,initial,'create')['route_id']
    assert b.token(r,profile)['kind']=='SOURCE_TOKEN'
    assert register(b,profile)==r

@pytest.mark.parametrize('profile',[R8_PROFILE,CO_PROFILE])
def test_lost_response_after_actual_native_commit_replays_once(tmp_path,profile):
    b=ProfileBroker(tmp_path/'b');r=register(b,profile)
    req=r8_request(b,r) if profile==R8_PROFILE else co_request(b,r)
    p=tmp_path/'request.json';p.write_bytes(canonical(req))
    code='''import os,sys,json
from ffbbp.u08b_profile_broker import ProfileBroker
b=ProfileBroker(sys.argv[1]);b._checkpoint=lambda p:os._exit(74) if p=='after_native_commit' else None
b.execute(sys.argv[2],sys.argv[3],json.load(open(sys.argv[4])))
'''
    proc=subprocess.run([sys.executable,'-B','-c',code,str(b.root),r,profile,str(p)],capture_output=True,timeout=60)
    assert proc.returncode==74,proc.stderr.decode()
    new=ProfileBroker(b.root);receipt=new.execute(r,profile,req);assert new.execute(r,profile,req)==receipt
    result=new.verify(r,profile)['native']
    assert (result['full_functional_snapshots_recomputed'] if profile==R8_PROFILE else result['verified_generations'])==(1 if profile==R8_PROFILE else 2)


def test_co_pending_recovery_cancel_and_stale_fence(tmp_path):
    b=ProfileBroker(tmp_path/'b');r=register(b,CO_PROFILE);req=co_request(b,r)
    owner=COJournal(b.owners/r);owner.reserve(req['key'],req['expected']['native'],req['target_spec'])
    b.cancel(r,CO_PROFILE,req['key'])
    with pytest.raises(Refusal):b.execute(r,CO_PROFILE,req)
    next_req=co_request(b,r,key='next');owner.reserve('next',next_req['expected']['native'],next_req['target_spec'])
    b.recover(r,CO_PROFILE);assert owner.token()['generation']==1
    assert b.execute(r,CO_PROFILE,next_req)['native']['generation']==1
    next_req['key']='stale'
    with pytest.raises(Refusal):b.execute(r,CO_PROFILE,next_req)


def test_r8_cancel_is_job_level_and_not_reinterpreted(tmp_path):
    b=ProfileBroker(tmp_path/'b');r=register(b,R8_PROFILE)
    with pytest.raises(Refusal):b.cancel(r,R8_PROFILE,'a-request')
    b.cancel(r,R8_PROFILE)
    with pytest.raises(ValueError):b.token(r,R8_PROFILE)


def test_loopback_input_guards(tmp_path):
    app=BrokerApplication(tmp_path/'b','A'*40)
    def call(raw=b'{}',auth='Bearer '+'A'*40,remote='127.0.0.1',path='/register'):
        status=[];env={'REMOTE_ADDR':remote,'HTTP_AUTHORIZATION':auth,'PATH_INFO':path,'REQUEST_METHOD':'POST',
         'CONTENT_LENGTH':str(len(raw)),'CONTENT_TYPE':'application/json','wsgi.input':io.BytesIO(raw)}
        result=b''.join(app(env,lambda s,h:status.append(s)));return status[0],json.loads(result)
    assert call(auth='')[0]=='401 Unauthorized'
    assert call(remote='192.0.2.3')[0]=='403 Forbidden'
    assert call(b'{"a":1,"a":2}')[0]=='409 Conflict'
    assert call(b'{"a":NaN}')[0]=='409 Conflict'
    assert call()[0]=='404 Not Found'


def test_real_http_co_journey_with_full_export(tmp_path):
    from wsgiref.simple_server import make_server,WSGIRequestHandler
    class Quiet(WSGIRequestHandler):
        def log_message(self,*args):pass
    root=tmp_path/'b';server=make_server('127.0.0.1',0,BrokerApplication(root,'B'*40),handler_class=Quiet)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    def call(path,body):
        req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}'+path,data=canonical(body),
              headers={'Authorization':'Bearer '+'B'*40,'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=20) as response:return json.load(response)
    try:
        r=call('/register',{'profile_id':CO_PROFILE,'initial':comodel().spec(),'key':'http'})['route_id']
        addr={'route_id':r,'profile_id':CO_PROFILE};b=ProfileBroker(root)
        call('/execute',{**addr,'request':co_request(b,r)})
        assert call('/verify',addr)['native']['verified_generations']==2
        assert len(call('/export',addr)['native']['snapshots'])==2
    finally:server.shutdown();thread.join(timeout=5);server.server_close()
