import copy,io,json,os,sqlite3,subprocess,sys
from pathlib import Path
import pytest
from ffbbp import p1p2_r81_transaction as J
from ffbbp.u04_service import CurrentService,Refusal,InjectedCrash
from ffbbp.u04_wsgi import App
ROOT=Path(__file__).resolve().parents[1]
def case(n=2):return json.loads(next((ROOT/'research_cases').glob(f'R80_CASE_{n:02d}_*')).read_text())
@pytest.fixture
def setup(tmp_path):
    d=tmp_path/'private';d.mkdir(mode=0o700);d.chmod(0o700)
    s=CurrentService(d);jid=s.submit(case(),'create')['job_id'];return s,jid

def run(s,jid):return s.execute(jid,'run',s.token(jid))

def test_full_eight_generation_journey(setup):
    s,jid=setup;run(s,jid)
    steps=[('CORRECT','E1_C',{'status':'ACTIVE','count':3}),
           ('WITHDRAW','E1_C',None),('RETURN','E1_C',{'status':'ACTIVE','count':2}),
           ('MARK_MISSING','E1_G',{'status':'SCHEDULED_MISSING','marks':None}),
           ('REPORT','E1_G',{'status':'ACTIVE','marks':[0.27]}),
           ('CORRECT','E1_H0',{'status':'ACTIVE','marks':[0.2]}),
           ('WITHDRAW','E1_O',None)]
    for i,(action,slot,payload) in enumerate(steps,1):
        r=s.execute(jid,f'event-{i}',s.token(jid),action,slot,payload)
        assert r['source_generation']==i and r['posterior_committed']
        s=CurrentService(s.root)
    r=s.inspect(jid)['result'];p=r['posterior'];assert p['components']
    for x in p['components']:assert 'functional_tilt' in x and 'gaussian_base_covariance' in x
    assert s.inspect(jid,0)['result']['claim']=='HISTORICAL_ONLY'
    assert s.verify(jid)['full_functional_snapshots_recomputed']==8
    e=s.export(jid);assert e['offline_review']['source_generations']==8
    with pytest.raises(Refusal,match='GENERATION_BUDGET'):
        s.execute(jid,'too-many',s.token(jid),'RETURN','E1_O',{'status':'ACTIVE','marks':[0.18,-0.07]})

@pytest.mark.parametrize('stage',['after_intent','after_source','after_prepare','after_native_commit','before_settlement'])
@pytest.mark.parametrize('mutation',[False,True])
def test_crash_boundary_recovery_exact_once(setup,stage,mutation):
    s,jid=setup
    if mutation:run(s,jid)
    token=s.token(jid);args=('CORRECT','E1_C',{'status':'ACTIVE','count':3}) if mutation else ('RUN',None,None)
    with pytest.raises(InjectedCrash):s.execute(jid,'fault',token,*args,crash_at=stage)
    assert s.inspect(jid)['result']['claim']=='ABSTAIN'
    s=CurrentService(s.root);r=s.recover(jid)
    assert r['state']=='IDLE' and r['source_generation']==int(mutation)
    repeated=s.execute(jid,'fault',token,*args);assert repeated==r
    assert s.verify(jid)['full_functional_snapshots_recomputed']==1+int(mutation)

@pytest.mark.parametrize('stage',['after_intent','after_source','after_prepare','after_native_commit'])
def test_cancellation_retains_native_evidence_without_claim(setup,stage):
    s,jid=setup;run(s,jid);token=s.token(jid)
    with pytest.raises(InjectedCrash):s.execute(jid,'cancel-race',token,'CORRECT','E1_C',{'status':'ACTIVE','count':3},crash_at=stage)
    s.cancel(jid);r=CurrentService(s.root).recover(jid)
    assert r['state']=='CANCELLED' and r['claim']=='ABSTAIN'
    assert s.inspect(jid)['result']['claim']=='ABSTAIN'
    assert r['source_generation']==(0 if stage=='after_intent' else 1)
    assert r['posterior_committed']==(stage in ('after_intent','after_native_commit'))
    with pytest.raises(Refusal):s.token(jid)

def test_idempotent_create_and_request(setup):
    s,jid=setup
    assert s.submit(case(),'create')['job_id']==jid
    c=case();c['c']['count']=3
    with pytest.raises(Refusal):s.submit(c,'create')
    t=s.token(jid);r=s.execute(jid,'once',t);assert s.execute(jid,'once',t)==r
    with pytest.raises(Refusal):s.execute(jid,'once',t,'CORRECT','E1_C',{'status':'ACTIVE','count':3})
    with pytest.raises(Refusal):s.execute(jid,'other',t)

def test_wrong_prepared_output_cannot_commit(setup,monkeypatch):
    s,jid=setup;t=s.token(jid)
    with s._owner(jid) as o:p=o.prepare(t)
    p['posterior_sha']='0'*64
    monkeypatch.setattr(s,'_prepare_worker',lambda *a:(p,{}))
    with pytest.raises(J.Refusal):s.execute(jid,'forged',t)
    with s._owner(jid) as o:assert not o.token()['current_posterior_committed']
    assert s.inspect(jid)['result']['claim']=='ABSTAIN'

def test_native_commit_not_bound_to_pending_request_quarantined(setup):
    s,jid=setup;t=s.token(jid)
    with pytest.raises(InjectedCrash):s.execute(jid,'pending',t,crash_at='after_intent')
    with s._owner(jid) as o:o.run(t)
    with pytest.raises(Refusal,match='UNBOUND_NATIVE_COMMIT'):s.recover(jid)
    assert s._job(jid)['status']=='QUARANTINED'
    with pytest.raises(Refusal):s.recover(jid)

def test_actual_coordinator_process_exit_after_native_commit(setup):
    s,jid=setup
    code="""import os,json,sys
from ffbbp.u04_service import CurrentService
s=CurrentService(sys.argv[1])
def crash(name,point):
 if name=='after_native_commit':os._exit(99)
s._crash=crash
s.execute(sys.argv[2],'process-crash',s.token(sys.argv[2]))
"""
    env=os.environ.copy();env.update(PYTHONPATH=str(ROOT),PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1')
    p=subprocess.run([sys.executable,'-B','-c',code,str(s.root),jid],env=env,cwd=ROOT,capture_output=True,timeout=20)
    assert p.returncode==99,(p.stdout,p.stderr)
    r=CurrentService(s.root).recover(jid);assert r['posterior_committed'] and r['source_generation']==0
    assert s.verify(jid)['full_functional_snapshots_recomputed']==1

@pytest.mark.parametrize('kind',['real_source','wrong_profile','root_alias','too_many_h','wrong_clock'])
def test_admission_refusals(tmp_path,kind):
    tmp_path.chmod(0o700);s=CurrentService(tmp_path);c=case()
    if kind=='real_source':c['source_class']='REAL'
    if kind=='wrong_profile':c['profile_id']='OLD'
    if kind=='root_alias':c['source_roots']['E1_O']=c['source_roots']['E1_C']
    if kind=='too_many_h':c=case(3)
    if kind=='wrong_clock':c['clock_model']='UNCERTAIN'
    with pytest.raises(ValueError):s.submit(c,'invalid')

def test_legacy_root_not_silently_migrated(tmp_path):
    tmp_path.chmod(0o700);(tmp_path/'jobs.sqlite').write_text('legacy')
    with pytest.raises(Refusal):CurrentService(tmp_path)

def test_private_root_required(tmp_path):
    tmp_path.chmod(0o755)
    with pytest.raises(ValueError):CurrentService(tmp_path)

def test_owner_symlink_refused(setup):
    s,jid=setup;p=s._path(jid);saved=p.with_suffix('.saved');p.rename(saved);p.symlink_to(saved)
    with pytest.raises(Refusal):s.inspect(jid)

def test_concurrency_fence(setup):
    s,jid=setup;t=s.token(jid)
    with s._lock():
        with pytest.raises(Refusal,match='CONCURRENCY'):s.execute(jid,'no',t)

def test_cancel_before_first_run(setup):
    s,jid=setup;t=s.token(jid);s.cancel(jid)
    with pytest.raises(Refusal):s.execute(jid,'no',t)
    assert not s.inspect(jid)['result']['posterior']

def test_pending_payload_tamper_refused(setup):
    s,jid=setup;t=s.token(jid)
    with pytest.raises(InjectedCrash):s.execute(jid,'pending',t,crash_at='after_intent')
    with sqlite3.connect(s.dbpath) as db:
        req=json.loads(db.execute('SELECT request_json FROM requests').fetchone()[0]);req['key']='substitute'
        db.execute('UPDATE requests SET request_json=?',(J.canonical(req).decode(),))
    with pytest.raises(Refusal,match='CONTENT_MISMATCH'):s.recover(jid)

def invoke(app,path,body=None,token='x'*32,remote='127.0.0.1'):
    data=json.dumps(body).encode() if body is not None else b'';statuses=[]
    env={'REMOTE_ADDR':remote,'HTTP_AUTHORIZATION':'Bearer '+token,'REQUEST_METHOD':'POST' if body is not None else 'GET',
         'PATH_INFO':path,'CONTENT_TYPE':'application/json','CONTENT_LENGTH':str(len(data)),'wsgi.input':io.BytesIO(data)}
    out=b''.join(app(env,lambda status,headers:statuses.append(status)))
    return statuses[0],json.loads(out)

@pytest.mark.parametrize('token,remote',[('bad','127.0.0.1'),('x'*32,'10.0.0.1'),('','127.0.0.1')])
def test_wsgi_auth_and_remote_refusal(setup,token,remote):
    s,_=setup;status,_=invoke(App(s,'x'*32),'/capabilities',token=token,remote=remote);assert status.startswith('401')

def test_wsgi_real_service_run(setup):
    s,jid=setup;app=App(s,'x'*32)
    status,t=invoke(app,f'/jobs/{jid}/token');assert status.startswith('200')
    status,r=invoke(app,f'/jobs/{jid}/run',{'key':'http-run','expected':t});assert status.startswith('200') and r['posterior_committed']
    status,r=invoke(app,f'/jobs/{jid}/inspect');assert r['result']['posterior']['components'][0]['functional_tilt']
    status,r=invoke(app,f'/jobs/{jid}/run',{'key':'again','expected':t});assert status.startswith('409')

def test_unknown_wsgi_route_not_callable(setup):
    s,jid=setup;status,r=invoke(App(s,'x'*32),f'/jobs/{jid}/_db',{});assert status.startswith('409')

@pytest.mark.parametrize('raw',[b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":Infinity}'])
def test_strict_json(raw):
    from ffbbp.u04_wsgi import strict_json
    with pytest.raises(ValueError):strict_json(raw)

def test_local_audit_tamper_refused(setup):
    s,jid=setup;run(s,jid);assert s.audit_check()['events']>=4
    with sqlite3.connect(s.dbpath) as db:db.execute("UPDATE audit SET event_json='{}' WHERE seq=1")
    with pytest.raises(Refusal,match='AUDIT'):s.verify(jid)
    with pytest.raises(Refusal,match='AUDIT'):s.export(jid)

def test_same_key_receipt_is_explicitly_historical_after_cancel(setup):
    s,jid=setup;t=s.token(jid);r=s.execute(jid,'run',t);s.cancel(jid)
    assert s.execute(jid,'run',t)==r
    assert r['response_scope']=='IMMUTABLE_REQUEST_RECEIPT_NOT_LIVE_JOB_STATE'
    assert s.inspect(jid)['result']['claim']=='ABSTAIN'

def test_cross_job_request_key_refused(setup):
    s,jid=setup;run(s,jid);other=s.submit(case(),'other')['job_id']
    with pytest.raises(Refusal,match='SUBSTITUTION'):s.execute(other,'run',s.token(other))

def test_worker_output_retains_tilt_not_only_moments(setup):
    s,jid=setup;r=run(s,jid)
    assert r['worker']['exit_code']==0 and r['worker']['process_group']
    assert not r['worker']['kernel_aggregate_enforcement'] and not r['numerical_enclosure_attached']
    p=s.inspect(jid)['result']['posterior']
    assert p['unconditional_gaussian_posterior_claim'] is False
    assert all(x['functional_tilt'] for x in p['components'])

def test_foreign_database_not_modified_on_open(tmp_path):
    import hashlib
    tmp_path.chmod(0o700);p=tmp_path/'u04_jobs.sqlite'
    with sqlite3.connect(p) as db:db.execute('CREATE TABLE foreign_content(x TEXT)');db.execute("INSERT INTO foreign_content VALUES ('preserve')")
    p.chmod(0o600);before=hashlib.sha256(p.read_bytes()).hexdigest()
    with pytest.raises(Refusal,match='FOREIGN_STORE'):CurrentService(tmp_path)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==before

def test_actual_loopback_http_bearer_and_owner(setup):
    import threading,urllib.request,urllib.error
    from wsgiref.simple_server import make_server,WSGIRequestHandler
    s,jid=setup
    class Quiet(WSGIRequestHandler):
        def log_message(self,*args):pass
    server=make_server('127.0.0.1',0,App(s,'x'*32),handler_class=Quiet)
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    url=f'http://127.0.0.1:{server.server_port}'
    def request(path,data=None,auth=True):
        headers={'Content-Type':'application/json'}
        if auth:headers['Authorization']='Bearer '+'x'*32
        r=urllib.request.Request(url+path,data=json.dumps(data).encode() if data is not None else None,headers=headers)
        with urllib.request.urlopen(r,timeout=20) as response:return json.load(response)
    try:
        with pytest.raises(urllib.error.HTTPError) as err:request('/capabilities',auth=False)
        assert err.value.code==401
        token=request(f'/jobs/{jid}/token')
        r=request(f'/jobs/{jid}/run',{'key':'live-http','expected':token})
        assert r['posterior_committed'] and r['programme_release']=='DENY_FULL_RELEASE'
        assert request(f'/jobs/{jid}/inspect')['result']['posterior']['components']
    finally:server.shutdown();server.server_close();t.join(timeout=3)
