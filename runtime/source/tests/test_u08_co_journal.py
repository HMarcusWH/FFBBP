"""Durable full C/O target, actual crash boundaries, source typing and HTTP journey."""
from pathlib import Path
from dataclasses import replace
import copy,io,json,os,sqlite3,subprocess,sys,threading,urllib.request,urllib.error
import pytest
from ffbbp.common import Refusal,digest,canonical
from ffbbp.u07_count_laws import CountFactor
from ffbbp.u07_operator_laws import OperatorFactor
from ffbbp.u07_joint_reference import COModel,RevisionedCOReference
from ffbbp.u08_co_journal import COJournal,verify_export,SCHEMA
from ffbbp.u08_co_wsgi import COApplication

def model():
    return COModel((0.,),((.2,),),('rate',),(
      CountFactor(source_id='C',revision=0,axis=0,cell_id='cell',lower=2,upper=2),
      OperatorFactor(source_id='O',revision=0,linear=(.5,),quadratic=((.1,),),reading=.7,scale=1.2)))
def owner(tmp_path):return COJournal.initialize(tmp_path/'owner',model())
def target(o,**kw):
    m=COModel.from_spec(o.inspect()['result']['functional_target']);f=replace(m.factors[0],revision=m.factors[0].revision+1,**kw)
    return replace(m,factors=(f,m.factors[1])).spec()

def test_persisted_initial_full_target_and_source_identity(tmp_path):
    o=owner(tmp_path);q=COJournal(o.root);assert q.token()==o.token();assert q.inspect()==o.inspect()
    assert q.inspect()['result']['functional_target']==model().spec()
    assert verify_export(q.export(),q.token())['verified_generations']==1

def test_count_operator_journey_and_unchanged_reference_parity(tmp_path):
    o=owner(tmp_path);ref=RevisionedCOReference(model())
    changes=[{'lower':3,'upper':3},{'status':'WITHDRAWN','lower':None,'upper':None},{'status':'OBSERVED','lower':3,'upper':3}]
    for n,c in enumerate(changes,1):
        spec=target(o,**c);proposed=COModel.from_spec(spec);t=o.token()
        o.reserve('r'+str(n),t,spec);p=o.prepare('r'+str(n));r=o.commit(p)
        expected=ref.replace('C',proposed.factors[0],expected_source_digest=ref.model.source_digest)
        assert o.inspect()['result']==expected['result'];assert r==o.commit(p)
        o=COJournal(o.root)
    m=COModel.from_spec(o.inspect()['result']['functional_target']);f=replace(m.factors[1],revision=1,reading=.2)
    spec=replace(m,factors=(m.factors[0],f)).spec();o.reserve('operator',o.token(),spec);o.commit(o.prepare('operator'))
    ref.replace('O',f,expected_source_digest=ref.model.source_digest)
    assert o.inspect()['result']==ref.export()['result'];assert verify_export(o.export(),o.token())['verified_generations']==5
    assert o.inspect(0)['result']['functional_target']==model().spec()

def test_idempotency_and_stale_token_not_double_evidence(tmp_path):
    o=owner(tmp_path);t=o.token();spec=target(o,lower=3,upper=3)
    assert o.reserve('a',t,spec)==o.reserve('a',t,spec)
    with pytest.raises(Refusal):o.reserve('a',t,target(o,lower=4,upper=4))
    o.commit(o.prepare('a'))
    with pytest.raises(Refusal):o.reserve('b',t,spec)
    assert o.token()['generation']==1

@pytest.mark.parametrize('mutation',['mean','covariance','source_class','model_id','calibration','revision_skip','same_revision','two_sources','remove_factor'])
def test_unadmitted_model_or_revision_mutation_refused(tmp_path,mutation):
    o=owner(tmp_path);spec=target(o,lower=3,upper=3)
    if mutation=='mean':spec['mean'][0]=.2
    elif mutation=='covariance':spec['covariance'][0][0]=.3
    elif mutation=='source_class':spec['source_class']='REAL_CALIBRATED'
    elif mutation=='model_id':spec['model_id']='R8'
    elif mutation=='calibration':spec['factors'][0]['parameters']['exposure']=2.
    elif mutation=='revision_skip':spec['factors'][0]['parameters']['revision']=2
    elif mutation=='same_revision':spec['factors'][0]['parameters']['revision']=0
    elif mutation=='two_sources':spec['factors'][1]['parameters'].update(revision=1,reading=.2)
    else:spec['factors'].pop()
    t=o.token()
    with pytest.raises(Refusal):o.reserve('bad',t,spec)
    assert t==o.token()

def test_cancel_recovered_pending_and_late_result_fenced(tmp_path):
    o=owner(tmp_path);t=o.token();o.reserve('a',t,target(o,lower=3,upper=3));p=o.prepare('a')
    q=COJournal(o.root);q.cancel('a');assert q.token()==t
    with pytest.raises(Refusal):q.commit(p)
    q.reserve('b',t,target(q,lower=4,upper=4));q.commit(q.prepare('b'));assert q.token()['generation']==1

@pytest.mark.parametrize('mutation',['mean','scope','source','key','policy','owner','digest'])
def test_forged_prepared_output_rejected_even_self_rehashed(tmp_path,mutation):
    o=owner(tmp_path);t=o.token();o.reserve('a',t,target(o,lower=3,upper=3));p=o.prepare('a')
    if mutation=='mean':p['result']['numerical_summary']['posterior_mean_estimate'][0]+=1
    elif mutation=='scope':p['result']['scope']['production_authorized']=True
    elif mutation=='source':p['result']['source_digest']='0'*64
    elif mutation=='key':p['request_key']='unknown'
    elif mutation=='policy':p['policy_digest']='0'*64
    elif mutation=='owner':p['owner_identity']='0'*64
    p['result_digest']=digest(p['result']) if mutation!='digest' else '0'*64
    with pytest.raises(Refusal):o.commit(p)
    assert o.token()==t

def test_refused_numerical_update_leaves_committed_owner_unchanged(tmp_path):
    m=model();m=replace(m,factors=(replace(m.factors[0],exposure=0,lower=0,upper=0),m.factors[1]))
    o=COJournal.initialize(tmp_path/'owner',m);t=o.token();o.reserve('zero',t,target(o,lower=1,upper=1))
    with pytest.raises(Refusal):o.prepare('zero')
    assert o.token()==t;o.cancel('zero')

@pytest.mark.parametrize('point',['before_commit','after_commit'])
def test_actual_process_death_before_or_after_atomic_commit(tmp_path,point):
    o=owner(tmp_path);spec=target(o,lower=3,upper=3);o.reserve('a',o.token(),spec);p=o.prepare('a')
    prepared=tmp_path/'prepared.json';prepared.write_bytes(canonical(p))
    code='''import os,json,sys
from ffbbp.u08_co_journal import COJournal
o=COJournal(sys.argv[1])
o._checkpoint=lambda n: os._exit(71) if n==sys.argv[3] else None
o.commit(json.load(open(sys.argv[2])))
'''
    run=subprocess.run([sys.executable,'-B','-c',code,str(o.root),str(prepared),point],capture_output=True,timeout=20)
    assert run.returncode==71,run.stderr.decode()
    q=COJournal(o.root);assert q.token()['generation']==(0 if point=='before_commit' else 1)
    r=q.commit(p);assert q.token()['generation']==1 and r==q.commit(p)
    assert verify_export(q.export(),q.token())['verified_generations']==2

@pytest.mark.parametrize('mutation',['anchor','summary','chain','policy','source'])
def test_offline_verifier_rejects_export_tampering(tmp_path,mutation):
    o=owner(tmp_path);x=o.export();anchor=o.token()
    if mutation=='anchor':x['anchor']['head']='0'*64
    elif mutation=='policy':x['policy']['high_order']=80
    elif mutation=='chain':x['snapshots'][0]['head']='0'*64
    else:
        r=json.loads(x['snapshots'][0]['result_json'])
        if mutation=='summary':r['numerical_summary']['posterior_mean_estimate'][0]+=1
        else:r['functional_target']['factors'][0]['parameters']['upper']=3
        x['snapshots'][0]['result_json']=canonical(r).decode()
    with pytest.raises(Refusal):verify_export(x,anchor)

def test_foreign_database_and_insecure_root_refused(tmp_path):
    d=tmp_path/'bad';d.mkdir(mode=0o700);db=d/'u08_co.sqlite'
    with sqlite3.connect(db) as c:c.execute('CREATE TABLE nope(id)')
    db.chmod(0o600)
    with pytest.raises(Refusal):COJournal(d)
    d2=tmp_path/'public';d2.mkdir(mode=0o755)
    with pytest.raises(Refusal):COJournal.initialize(d2,model())

def test_snapshot_mutation_detected_before_next_request(tmp_path):
    o=owner(tmp_path)
    with sqlite3.connect(o.path) as d:d.execute("UPDATE snapshots SET head='forged' WHERE generation=0")
    with pytest.raises(Refusal):COJournal(o.root)

@pytest.mark.parametrize('key',['','../x','x\n','a'*97,False])
def test_invalid_keys(tmp_path,key):
    o=owner(tmp_path)
    with pytest.raises(Refusal):o.reserve(key,o.token(),target(o,lower=3,upper=3))

def test_loopback_wsgi_authentication_and_request_schema(tmp_path):
    o=owner(tmp_path);app=COApplication(o.root,'a'*40)
    def call(remote='127.0.0.1',auth='Bearer '+'a'*40,path='/current',verb='GET',body=b''):
        status=[];env={'REMOTE_ADDR':remote,'HTTP_AUTHORIZATION':auth,'PATH_INFO':path,'REQUEST_METHOD':verb,
                       'CONTENT_LENGTH':str(len(body)),'CONTENT_TYPE':'application/json','wsgi.input':io.BytesIO(body)}
        out=b''.join(app(env,lambda s,h:status.append(s)));return status[0],json.loads(out)
    assert call()[0]=='200 OK';assert call(remote='8.8.8.8')[0]=='403 Forbidden';assert call(auth='')[0]=='401 Unauthorized'
    assert call(path='/requests',verb='POST',body=b'{"bad":1}')[0]=='404 Not Found'
    assert call(path='/requests',verb='POST',body=b'{"key":NaN}')[0]=='409 Conflict'

def test_actual_authenticated_loopback_http_journey(tmp_path):
    from wsgiref.simple_server import make_server,WSGIRequestHandler
    class Quiet(WSGIRequestHandler):
        def log_message(self,*args):pass
    o=owner(tmp_path);secret='b'*48
    server=make_server('127.0.0.1',0,COApplication(o.root,secret),handler_class=Quiet)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    url=f'http://127.0.0.1:{server.server_port}'
    def request(path,body=None):
        req=urllib.request.Request(url+path,data=None if body is None else canonical(body),headers={'Authorization':'Bearer '+secret,'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=10) as r:return json.load(r)
    try:
        assert request('/capabilities')['profile_id']==model().model_id
        current=request('/current');request('/requests',{'key':'http','expected':current['token'],'target_spec':target(o,lower=3,upper=3)})
        prepared=request('/prepare',{'key':'http'});request('/commit',{'prepared':prepared})
        export=request('/export');assert verify_export(export,o.token())['verified_generations']==2
    finally:server.shutdown();thread.join(timeout=3);server.server_close()
