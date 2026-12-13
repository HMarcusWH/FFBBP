"""N31 synthetic-only source/worker governance tests. Public test keys: NOT real auth."""
from __future__ import annotations
import copy,hashlib,json,os,selectors,signal,sqlite3,subprocess,sys,time
from pathlib import Path
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from ffbbp import n29_variable_hgco as n29
from ffbbp import n30_durable_replay as n30
from ffbbp import n31_governed_worker as g
from ffbbp_research_reference import n30_independent_offline
from ffbbp_research_reference.n31_independent_audit import independent_audit
from scripts import run_n31_governance_campaign as sample

@pytest.fixture
def governed(tmp_path):
    j=g.GovernedJournal.initialize(tmp_path/'signed.sqlite',sample.baseline(),sample.root())
    yield j
    j.close()

def edit(j,slot='H:0:A',source='A_synthetic',action='CORRECT',op=None,event_id='test-edit-001'):
    if op is None and action=='CORRECT':op=n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY')
    msg=sample.source_message(j,slot,action,op,event_id,source_id=source)
    k=sample.SOURCE_A if source=='A_synthetic' else sample.SOURCE_B
    return msg,g.sign_message(k,msg)

def job(j,jid='job-test-1',claimed=True):
    gr=sample.grant_to(j,jid)
    sample.submit_claim(j,gr,claim=claimed)
    return gr

def test_new_empty_governance_genesis_and_external_root(governed):
    a=governed.anchor();assert a['source_generation']==0 and a['governance_seq']==0
    assert governed.verify(a)['signed_sources']==0
    assert len(a['root_sha256'])==64 and len(a['governance_head'])==64

@pytest.mark.parametrize('changed',('claim','classification','coordinator_pub','model_sha256'))
def test_altered_external_public_root_refused(governed,changed):
    alt=sample.root();alt[changed]='OPERATIONAL' if changed=='claim' else 'PUBLIC' if changed=='classification' else '0'*64
    with pytest.raises((g.Refusal,g.Corrupt)):g.GovernedJournal(governed.journal.path,alt)

def test_valid_ed25519_source_commit_maps_exact_n30_journal(governed):
    msg,sig=edit(governed);tok=governed.accept_source(msg,sig)
    assert tok['source_generation']==1 and governed.verify()['signed_sources']==1
    assert governed.journal.snapshot()[0]['H'][0][0]['event']=='EMPTY'
    assert n30_independent_offline.replay(governed.journal.path,tok['source_head'])[0]==governed.journal.snapshot()[0]


def test_wrong_signer_cannot_update_registered_slot(governed):
    msg,sig=edit(governed)
    with pytest.raises(g.Refusal,match='signature'):governed.accept_source(msg,g.sign_message(sample.SOURCE_B,msg))
    assert governed.anchor()['source_generation']==0


def test_valid_signed_source_without_slot_scope_refused(governed):
    msg,sig=edit(governed,source='B_synthetic')
    with pytest.raises(g.Refusal,match='unauthorized'):governed.accept_source(msg,sig)


def test_changed_signed_payload_refused_without_source_transition(governed):
    msg,sig=edit(governed)
    msg['op']['event']='SINGLE';msg['op']['mark']=0.2
    with pytest.raises(g.Refusal,match='signature'):governed.accept_source(msg,sig)
    assert governed.anchor()['source_generation']==0


def test_extra_unsigned_source_claim_refused(governed):
    msg,sig=edit(governed)
    msg['production_permission']=True
    with pytest.raises(g.Refusal,match='authorization field'):governed.accept_source(msg,sig)


def test_clock_model_stale_generation_and_source_revision_refusal(governed):
    msg,sig=edit(governed)
    for field,bad in [('physical_time',12345.),('model_sha256','1'*64),('revision',99)]:
        other=copy.deepcopy(msg);other[field]=bad
        with pytest.raises((g.Stale,g.Refusal)):
            governed.accept_source(other,g.sign_message(sample.SOURCE_A,other))
    governed.accept_source(msg,sig)
    with pytest.raises(g.Stale):governed.accept_source(msg,sig)


def test_permission_separation_worker_signature_cannot_sign_raw_evidence(governed):
    msg,sig=edit(governed)
    with pytest.raises(g.Refusal):governed.accept_source(msg,g.sign_message(sample.WORKER,msg))


def test_new_source_invalidates_old_claimed_worker_durably(governed):
    job(governed);prepared,metrics=governed.compute_measured('job-test-1')
    msg,sig=edit(governed);governed.accept_source(msg,sig)
    assert governed.verify()['jobs']['job-test-1']['status']=='STALE'
    result={'schema':'N31_SIGNED_WORKER_RESULT_V1','job_id':'job-test-1','generation':prepared['generation'],'head':prepared['head'],
            'prepared_sha256':g.digest(prepared),'measurements':metrics,'claim':'SOFT_ONLY'}
    with pytest.raises(g.Stale):governed.commit_result('job-test-1',prepared,metrics,result,g.sign_message(sample.WORKER,result))
    a=governed.anchor();other=g.GovernedJournal(governed.journal.path,sample.root(),a)
    try:assert other.verify()['jobs']['job-test-1']['status']=='STALE'
    finally:other.close()


def test_coordinator_cancellation_survives_restart(governed):
    job(governed)
    sample.cancel(governed,'job-test-1')
    assert governed.verify()['jobs']['job-test-1']['status']=='CANCELLED'
    a=governed.anchor();j=g.GovernedJournal(governed.journal.path,sample.root(),a)
    try:assert j.verify()['jobs']['job-test-1']['status']=='CANCELLED'
    finally:j.close()


def test_worker_cannot_cancel_with_worker_signature(governed):
    job(governed)
    request={'schema':'N31_COORDINATOR_CANCEL_V1','job_id':'job-test-1','reason':'not-allowed'}
    with pytest.raises(g.Refusal):governed.cancel(request,g.sign_message(sample.WORKER,request))


def test_worker_cancel_after_completion_refused(governed):
    job(governed)
    sample.finish(governed,'job-test-1')
    with pytest.raises(g.Refusal):sample.cancel(governed,'job-test-1')


def test_signed_work_grant_wrong_role_rejected(governed):
    _,token=governed.journal.snapshot()
    grant={'schema':'N31_TYPED_WORKER_GRANT_V1','role':'HARD_ACTOR','grant_id':'job-evil',
           'model_sha256':n29.model_digest(),'worker_pub':sample.pub(sample.WORKER),'generation':token['generation'],'head':token['head'],
           'case_sha256':token['case_sha256'],'cpu_budget_ns':10**10,'wall_budget_ns':10**10,'rss_budget_kib':10**7,'expires_unix_ns':sample.EXPIRY_NS}
    with pytest.raises(g.Refusal):governed.grant(grant,g.sign_message(sample.COORD,grant))


def test_coordinator_signature_required_even_for_proper_grant(governed):
    _,t=governed.journal.snapshot()
    grant={'schema':'N31_TYPED_WORKER_GRANT_V1','role':'POSTERIOR_REPLAY','grant_id':'job-evil','model_sha256':n29.model_digest(),
           'worker_pub':sample.pub(sample.WORKER),'generation':t['generation'],'head':t['head'],'case_sha256':t['case_sha256'],
           'cpu_budget_ns':10**10,'wall_budget_ns':10**10,'rss_budget_kib':10**7,'expires_unix_ns':sample.EXPIRY_NS}
    with pytest.raises(g.Refusal):governed.grant(grant,g.sign_message(sample.WORKER,grant))


def test_expired_grant_refused(governed):
    _,t=governed.journal.snapshot()
    gr={'schema':'N31_TYPED_WORKER_GRANT_V1','role':'POSTERIOR_REPLAY','grant_id':'job-expired','model_sha256':n29.model_digest(),
        'worker_pub':sample.pub(sample.WORKER),'generation':t['generation'],'head':t['head'],'case_sha256':t['case_sha256'],
        'cpu_budget_ns':10**10,'wall_budget_ns':10**10,'rss_budget_kib':10**7,'expires_unix_ns':1}
    with pytest.raises(g.Refusal):governed.grant(gr,g.sign_message(sample.COORD,gr))


def test_unsigned_or_altered_worker_proposal_refused(governed):
    gr=sample.grant_to(governed,'job-proposal')
    msg={'schema':'N31_WORKER_PROPOSAL_V1','job_id':'job-proposal','grant_id':'job-proposal','role':'POSTERIOR_REPLAY',
         'generation':gr['generation'],'head':gr['head'],'case_sha256':gr['case_sha256']}
    with pytest.raises(g.Refusal):governed.submit(msg,g.sign_message(sample.UNTRUSTED,msg))
    modified={**msg,'role':'SOURCE_EDITOR'}
    with pytest.raises(g.Refusal):governed.submit(modified,g.sign_message(sample.WORKER,modified))


def test_source_proposal_cannot_replay_identical_job(governed):
    job(governed)
    with pytest.raises((g.Refusal,g.Corrupt,g.Stale)):
        sample.grant_to(governed,'job-test-1')


def test_duplicate_claim_refused(governed):
    gr=job(governed)
    c={'schema':'N31_WORKER_CLAIM_V1','job_id':gr['grant_id'],'grant_id':gr['grant_id'],'generation':gr['generation'],'head':gr['head'],'attempt':1}
    with pytest.raises(g.Stale):governed.claim(c,g.sign_message(sample.WORKER,c))


def test_signed_worker_resource_budget_exceeded_refused(governed):
    job(governed)
    p,m=governed.compute_measured('job-test-1')
    over={**m,'cpu_ns':200_000_000_001}
    result={'schema':'N31_SIGNED_WORKER_RESULT_V1','job_id':'job-test-1','generation':p['generation'],'head':p['head'],
            'prepared_sha256':g.digest(p),'measurements':over,'claim':'SOFT_ONLY'}
    with pytest.raises(g.Refusal,match='budget'):governed.commit_result('job-test-1',p,over,result,g.sign_message(sample.WORKER,result))
    assert governed.journal.latest_receipt() is None


def test_fake_result_fails_even_with_valid_worker_signature(governed):
    job(governed)
    p,m=governed.compute_measured('job-test-1')
    p['report']['evidence_density']*=1.01
    result={'schema':'N31_SIGNED_WORKER_RESULT_V1','job_id':'job-test-1','generation':p['generation'],'head':p['head'],
            'prepared_sha256':g.digest(p),'measurements':m,'claim':'SOFT_ONLY'}
    with pytest.raises(g.Refusal,match='forged'):governed.commit_result('job-test-1',p,m,result,g.sign_message(sample.WORKER,result))


def test_production_claim_promotion_in_worker_result_refused(governed):
    job(governed)
    p,m=governed.compute_measured('job-test-1')
    result={'schema':'N31_SIGNED_WORKER_RESULT_V1','job_id':'job-test-1','generation':p['generation'],'head':p['head'],
            'prepared_sha256':g.digest(p),'measurements':m,'claim':'OPERATIONAL'}
    with pytest.raises(g.Refusal):governed.commit_result('job-test-1',p,m,result,g.sign_message(sample.WORKER,result))


def test_committed_receipt_independent_offline_oracle(governed):
    job(governed);r=sample.finish(governed,'job-test-1')
    a=governed.anchor()
    out=independent_audit(governed.journal.path,sample.root(),a,review_all_posteriors=True)
    assert out['signed_verified_posterior_commits']==1 and out['past_independent_full_joint'][0]['oracle_result']=='PASS_SCOPED_ONLY'
    assert r['receipt_sha256']==governed.journal.latest_receipt()['receipt_sha256']


def test_direct_n30_unsigned_bypass_is_detected_by_n31(governed):
    t=governed.journal.snapshot()[1]
    governed.journal.apply('legacy-unguarded','H:0:A',1,'CORRECT',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'),t)
    with pytest.raises(g.Corrupt,match='unsigned'):governed.verify()


def test_governance_audit_chain_tamper_refused(governed):
    job(governed)
    governed.db.execute('UPDATE n31_governance_events SET body_json=? WHERE seq=1',('{}',))
    with pytest.raises((g.Corrupt,ValueError,KeyError)):governed.verify()


def test_database_rollback_requires_external_anchor(governed,tmp_path):
    snap=tmp_path/'snapshot.sqlite'
    with sqlite3.connect(snap) as dest:governed.db.backup(dest)
    prior=governed.anchor();job(governed)
    a=governed.anchor();assert a!=prior
    # A complete old snapshot is internally self-consistent, so only the external head catches it.
    rolled=g.GovernedJournal(snap,sample.root())
    try:
        assert rolled.anchor()==prior
        with pytest.raises(g.Corrupt,match='externally pinned'):rolled.verify(a)
    finally:rolled.close()


def test_source_signature_rehash_attack_refused(governed):
    msg,sig=edit(governed);governed.accept_source(msg,sig)
    import sqlite3
    row=governed.db.execute('SELECT body_json,previous_head FROM n31_governance_events WHERE seq=1').fetchone()
    record=json.loads(row[0]);record['message']['event_id']='forged-same-slot'
    forged_hash=g._gov_event_hash(1,'SOURCE',record,row[1])
    governed.db.execute('UPDATE n31_governance_events SET body_json=?,event_sha=? WHERE seq=1',(g.canonical(record),forged_hash))
    governed.db.execute('UPDATE n31_governance_meta SET head=? WHERE id=1',(forged_hash,))
    with pytest.raises((g.Corrupt,g.Refusal)):governed.verify()


def _wait_for_uncommitted(stream, timeout=10.0):
    """Read the small readiness marker with one deadline, including partial lines."""
    deadline = time.monotonic() + timeout
    received = b''
    with selectors.DefaultSelector() as selector:
        selector.register(stream, selectors.EVENT_READ)
        while b'\n' not in received:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not selector.select(remaining):
                raise TimeoutError('WAL writer did not reach its uncommitted handshake')
            part = os.read(stream.fileno(), 64 - len(received))
            if not part:
                raise RuntimeError('WAL writer exited before its uncommitted handshake')
            received += part
            if len(received) >= 64 and b'\n' not in received:
                raise RuntimeError('WAL writer handshake exceeded its size bound')
    if received != b'UNCOMMITTED\n':
        raise RuntimeError('WAL writer returned an unexpected handshake')


def test_wal_uncommitted_process_kill_keeps_previous_head(governed):
    old=governed.anchor()
    code='import sqlite3,sys,time; c=sqlite3.connect(sys.argv[1],isolation_level=None); c.execute("PRAGMA journal_mode=WAL"); c.execute("BEGIN IMMEDIATE"); c.execute("UPDATE n31_governance_meta SET head=? WHERE id=1",("0"*64,)); print("UNCOMMITTED",flush=True);time.sleep(30)'
    # Always reap the WAL writer and close both pipes, including on a failed handshake.
    with subprocess.Popen([sys.executable, '-c', code, str(governed.journal.path)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as child:
        try:
            _wait_for_uncommitted(child.stdout)
        finally:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=10)
    assert governed.anchor()==old
    reopen=g.GovernedJournal(governed.journal.path,sample.root(),old)
    reopen.close()


def test_source_arrival_is_one_use_likelihood(governed):
    msg,sig=edit(governed);governed.accept_source(msg,sig)
    _,t=governed.journal.snapshot()
    assert t['revisions']['H:0:A']==1
    with pytest.raises((g.Stale,g.Refusal)):governed.accept_source(msg,sig)
    case,_=governed.journal.snapshot()
    report,_=n29.run(case)
    assert len(report['factor_ledger'])==5


def test_competing_process_source_correction_single_winner(governed):
    msg,sig=edit(governed)
    job_src=f'''\nfrom ffbbp import n31_governed_worker as g\nfrom scripts.run_n31_governance_campaign import root\nimport json,sys\np=sys.argv[1];m=json.loads(sys.argv[2]);signature=sys.argv[3]\ntry:\n x=g.GovernedJournal(p,root());x.accept_source(m,signature);print('COMMITTED')\nexcept Exception as e:print('REFUSED',type(e).__name__)\n'''
    args=[sys.executable,'-c',job_src,str(governed.journal.path),g.canonical(msg),sig]
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parent.parent),'PYTHONDONTWRITEBYTECODE':'1'}
    a=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
    b=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
    oa,ea=a.communicate(timeout=50);ob,eb=b.communicate(timeout=50)
    assert a.returncode==0 and b.returncode==0,(ea,eb)
    assert sorted([oa.strip().split()[0],ob.strip().split()[0]])==['COMMITTED','REFUSED'],(oa,ob)
    assert governed.anchor()['source_generation']==1


def test_frozen_three_commit_campaign_independent_audit(tmp_path):
    sample.run(tmp_path)
    evidence=json.loads((tmp_path/'N31_EXTERNAL_HEAD_AND_ROOT.json').read_text())
    reviewed=independent_audit(tmp_path/'N31_SAMPLE_GOVERNED.sqlite',evidence['trust_root'],evidence['latest'])
    assert reviewed['audit_events']==23 and reviewed['signed_verified_posterior_commits']==3
    assert len(reviewed['past_independent_full_joint'])==3
    assert reviewed['jobs']['job-cancel-before']=='CANCELLED'
    assert reviewed['jobs']['job-stale-on-late-h0']=='STALE'


def test_raw_benchmark_truth_is_not_allowed_in_source_update(governed):
    msg,sig=edit(governed)
    msg['op']['evaluator_truth']=1
    with pytest.raises(g.Refusal):governed.accept_source(msg,g.sign_message(sample.SOURCE_A,msg))
