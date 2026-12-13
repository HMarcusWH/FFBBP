"""C4 real local subprocess and refusal/kill/recovery tests; no real sources."""
from __future__ import annotations
import json,os,signal,sqlite3,threading,time
from pathlib import Path
import pytest
from ffbbp.p1_c4_supervisor import SupervisedSyntheticService,Refusal,still_live,boot_id,proc_start
from ffbbp.p1_c3_service import CLAIM
from tools.verify_p1_c4_independent import verify,ReviewError

@pytest.fixture
def svc(tmp_path):
 root=tmp_path/'private';root.mkdir(mode=0o700);root.chmod(0o700)
 return SupervisedSyntheticService(root)

@pytest.fixture(scope='module')
def true_native(tmp_path_factory):
 p=tmp_path_factory.mktemp('c4-native');p.chmod(0o700)
 service=SupervisedSyntheticService(p)
 job=service.submit(service.make_request('native-submission','native-idempotency'))['job_id']
 req=service.mutation_request(job,'HG_INIT',0,'real-native-hg','real-hg-step')
 result=service.step(job,req,'HG_INIT')
 return service,job,req,result

def test_source_native_real_worker_and_replay(true_native):
 svc,job,req,result=true_native
 assert result['generation']==1 and result['state']=='ACTIVE'
 assert result['real_source_permissions']==0
 assert svc.status(job)['last_grant_state']=='SETTLED'
 assert svc.status(job)['last_worker_cpu_user_ns']>=0
 assert svc.status(job)['execution_profile'].startswith('P1_C4_')
 assert svc.status(job)['cgroup_enforced'] is False
 assert svc.replay(job)['status']=='INTERNAL_REPLAY_VERIFIED'

def test_idempotent_original_reply(true_native):
 s,job,q,r=true_native
 assert s.step(job,q,'HG_INIT')==r
 assert len(s.grants.rows(job))==1

def test_independent_verification_with_heads(true_native):
 s,j,_,_=true_native
 outcome=verify(s.store.root,Path(__file__).resolve().parents[1],
         expected_c4_head=s.grants.head(),expected_c3_head=s.status(j)['audit_head'])
 assert outcome['settled_grants']==1
 assert outcome['c3_independent_review']['native_full_independent_review'] is True
 assert outcome['full_release_allowed'] is False

def test_incorrect_audit_head_rejected(true_native):
 s,*_=true_native
 with pytest.raises(ReviewError,match='EXPECTED_OUT_OF_BAND_HEAD'):
  verify(s.store.root,Path(__file__).resolve().parents[1],
        expected_c4_head='0'*64,native=False)

def test_worker_stdout_not_claim_authority(true_native):
 s,j,_,_=true_native
 g=s.grants.rows(j)[0]
 p=s.store.root/'jobs'/j/f"c4_{g['grant_id']}.stdout"
 parsed=json.loads(p.read_text())
 assert parsed['native_only'] is True
 assert 'claim_ceiling' not in parsed

def test_empty_claim_and_real_source_refused(svc):
 assert svc.profiles()['real_source_permissions']==0
 q=svc.make_request('real-case','real-idem');q['source_class']='REAL'
 with pytest.raises(Refusal):svc.submit(q)

def test_cancel_queued_idempotent(svc):
 job=svc.submit(svc.make_request('cancel-queued','cancel-queued-idem'))['job_id']
 q={'schema':'FFBBP_P1_C3_MUTATION_REQUEST_V1','job_id':job,'request_id':'cancelq',
    'idempotency_key':'cancelq1','expected_generation':0}
 r=svc.cancel(job,q);assert r==svc.cancel(job,q)
 assert svc.status(job)['state']=='CANCELLED'

def test_c4_profile_not_external_security(svc):
 assert svc.host_profile['max_concurrency']==1
 assert 'cgroup_aggregate_cpu_or_memory_enforcement' in svc.host_profile['explicitly_not_provided']
 assert svc.host_profile['real_source_permissions']==0

def test_scrub_env(svc,monkeypatch):
 monkeypatch.setenv('P1_C3_LOCAL_BEARER_TOKEN','secret')
 monkeypatch.setenv('PYTHONPATH','insecurepath')
 e=svc._child_env()
 assert 'P1_C3_LOCAL_BEARER_TOKEN' not in e
 assert e['HOME']=='/nonexistent'
 assert e.get('PYTHONPATH') is None

def test_global_lock_enforced(svc):
 with svc._execution_lock():
  with pytest.raises(Refusal,match='CONCURRENCY_BUDGET_EXHAUSTED'):
   with svc._execution_lock():pass

def test_unreconciled_live_pid_refused(svc):
 job=svc.submit(svc.make_request('live','live-create'))['job_id']
 g=svc.grants.create(job,'HG_INIT',0,'f'*64)
 svc.grants.update(g,'RUNNING',fields={'worker_pid':os.getpid(),
     'worker_start':proc_start(os.getpid()),'boot_id':boot_id()})
 with pytest.raises(Refusal,match='LIVE_WORKER'):svc.recover(job)
 with pytest.raises(Refusal,match='LIVE_WORKER'):svc._ensure_no_orphans()
 # no signal is sent in this test

def test_bogus_pid_start_is_not_considered_alive(svc):
 g={'worker_pid':os.getpid(),'worker_start':'-1','boot_id':boot_id()}
 assert not still_live(g)

def test_stale_generation_denied_without_spawn(svc):
 job=svc.submit(svc.make_request('stale','stale-create'))['job_id']
 req=svc.mutation_request(job,'HG_INIT',1,'stale-r','stale-i')
 with pytest.raises(Refusal,match='STALE'):svc.step(job,req,'HG_INIT')
 assert len(svc.grants.rows())==0

def test_prepared_grant_requires_recovery(svc):
 job=svc.submit(svc.make_request('unresolved','unresolved-create'))['job_id']
 q=svc.mutation_request(job,'HG_INIT',0,'pending','pending-idem')
 from ffbbp.p1_c3_store import sha
 svc.store.reserve(job,step='HG_INIT',request_key=q['idempotency_key'],
   input_sha=sha(q),expected_generation=0)
 g=svc.grants.create(job,'HG_INIT',0,sha(q))
 with pytest.raises(Refusal,match='UNRECONCILED_GRANT'):
  svc._ensure_no_orphans()
 outcome=svc.recover(job)
 assert outcome['status']=='NO_NATIVE_COMMIT_RETRY_REQUIRED'
 assert svc.grants.rows(job)[0]['state']=='FAILED_NO_COMMIT'

def _sleeper_script(tmp_path):
 p=tmp_path/'sleeper.py'
 p.write_text('import time\ntime.sleep(20)\n')
 return p

def test_actual_timeout_kills_process_and_retries(svc,tmp_path):
 job=svc.submit(svc.make_request('timeout','timeout-create'))['job_id']
 svc.worker_script=_sleeper_script(tmp_path)
 svc.host_profile['max_wall_seconds_per_event']=0.12 # Test-only shorter budget; source file not edited
 q=svc.mutation_request(job,'HG_INIT',0,'timeout-request','timeout-idem')
 with pytest.raises(Refusal,match='WALL_BUDGET'):
  svc.step(job,q,'HG_INIT')
 assert svc.status(job)['generation']==0
 assert svc.status(job)['state']=='QUEUED'
 assert svc.grants.rows(job)[0]['state']=='FAILED_NO_COMMIT'
 assert svc.grants.rows(job)[0]['reason']=='TIMEOUT'

def test_actual_concurrent_cancel_kills_worker(svc,tmp_path):
 job=svc.submit(svc.make_request('cancel-running','cancel-running-create'))['job_id']
 svc.worker_script=_sleeper_script(tmp_path)
 q=svc.mutation_request(job,'HG_INIT',0,'long-request','long-idem')
 errors=[]
 def runner():
  try:svc.step(job,q,'HG_INIT')
  except Exception as e:errors.append(str(e))
 t=threading.Thread(target=runner,daemon=True);t.start()
 until=time.monotonic()+8
 while time.monotonic()<until:
  gs=svc.grants.rows(job)
  if gs and gs[0]['state']=='RUNNING':break
  time.sleep(.02)
 assert gs and gs[0]['state']=='RUNNING'
 c={'schema':'FFBBP_P1_C3_MUTATION_REQUEST_V1','job_id':job,'request_id':'cancel-run',
   'idempotency_key':'cancel-run-idem','expected_generation':0}
 svc.cancel(job,c)
 t.join(timeout=5)
 assert not t.is_alive()
 assert errors and ('CANCELLED' in errors[0] or 'WORKER' in errors[0])
 assert svc.status(job)['state']=='CANCELLED'
 assert svc.grants.rows(job)[0]['state']=='FAILED_NO_COMMIT'

def test_nonzero_exit_does_not_mint_result(svc,tmp_path):
 job=svc.submit(svc.make_request('exit-err','exit-err-create'))['job_id']
 p=tmp_path/'exit.py';p.write_text('raise SystemExit(21)\n')
 svc.worker_script=p
 q=svc.mutation_request(job,'HG_INIT',0,'exit-request','exit-idem')
 with pytest.raises(Refusal,match='NONZERO_EXIT'):svc.step(job,q,'HG_INIT')
 assert svc.status(job)['generation']==0
 assert svc.grants.rows(job)[0]['state']=='FAILED_NO_COMMIT'

@pytest.mark.parametrize('step,gen', [('C_INIT',0),('WITHDRAW_C',1),('HG_INIT',-1),('HG_INIT',7)])
def test_illegal_steps_refused(svc,step,gen):
 j=svc.submit(svc.make_request('illegal-'+step+str(gen),'illegal-key-'+step+str(gen)))['job_id']
 q=svc.mutation_request(j,step,gen,'bad','bad-'+step+str(gen))
 with pytest.raises(Refusal):svc.step(j,q,step)
 assert len(svc.grants.rows(j))==0
