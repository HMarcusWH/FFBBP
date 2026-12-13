"""N34 additive complete-retention checks, including destructive controls."""
from __future__ import annotations
import copy,json,os,sqlite3,subprocess,sys
from pathlib import Path
import pytest
from ffbbp import n29_variable_hgco as n29
from ffbbp import n31_governed_worker as n31
from ffbbp import n30_durable_replay as n30
from ffbbp.n33_broker_boundary import provision_keys,trust_root,source_correct,create_grant,broker_commit,sandbox_compute
from ffbbp.n32_trust_boundary import sign
from ffbbp.n34_atomic_commit import N34GovernedJournal,Refusal
from ffbbp_research_reference.n34_independent_commit_review import audit
from scripts.run_n31_governance_campaign import baseline

SOURCE_ROOT=Path(__file__).resolve().parent.parent

def make(tmp_path):
    key=provision_keys(tmp_path/'keys');root=trust_root(key)
    j=N34GovernedJournal.initialize(tmp_path/'journal.sqlite',baseline(),root,key.load('coordinator'))
    return key,root,j

def prepared_result(j,keys,job):
    p,m=j.compute_measured(job)
    _,tok=j.journal.snapshot()
    signed={'schema':'N31_SIGNED_WORKER_RESULT_V1','job_id':job,
        'generation':tok['generation'],'head':tok['head'],'prepared_sha256':n31.digest(p),
        'measurements':m,'claim':'SOFT_ONLY'}
    return p,m,signed,sign(keys.load('broker_attestation'),signed)

def commit_once(j,keys,job):
    p,m,w,sig=prepared_result(j,keys,job)
    return j.commit_result(job,p,m,w,sig)

def test_signed_activation_and_empty_journal(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        act=j.activation_receipt()
        assert act['body']['activation_generation']==1
        assert act['body']['external_independent_custody'] is False
        assert j.db.execute('SELECT count(*) FROM verified_receipts').fetchone()[0]==0
        assert j.db.execute('SELECT count(*) FROM n34_retained').fetchone()[0]==0
    finally:j.close()


def test_live_direct_broker_signature_full_binding_and_reopen(tmp_path):
    keys,root,j=make(tmp_path)
    activation=j.activation_receipt()
    try:
        source_correct(j,keys,'H:0:A','n34_h0_empty',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34first')
        result=commit_once(j,keys,'n34first')
        assert result['full_posterior_size']==26800 and result['claim']=='SOFT_ONLY'
        anchor=j.anchor()
    finally:j.close()
    r=audit(tmp_path/'journal.sqlite',root,anchor,activation)
    assert r['future_commits_checked']==1 and r['full_joint_coordinates_checked']==26800
    j=N34GovernedJournal(tmp_path/'journal.sqlite',root,keys.load('coordinator'),anchor)
    try:
        assert j.anchor()==anchor
        assert j.db.execute('SELECT count(*) FROM n34_retained').fetchone()[0]==1
    finally:j.close()


def test_second_source_revision_and_both_historical_commits(tmp_path):
    keys,root,j=make(tmp_path);activation=j.activation_receipt()
    try:
        source_correct(j,keys,'H:0:A','n34_h0_first',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34run1');commit_once(j,keys,'n34run1')
        source_correct(j,keys,'C:1:A','n34_c1_second',n29.make_op('C',1,'A',status='ACTIVE',event='SINGLE',mark=0.25,exposure=1.0))
        create_grant(j,keys,'n34run2');commit_once(j,keys,'n34run2')
        anchor=j.anchor()
    finally:j.close()
    r=audit(tmp_path/'journal.sqlite',root,anchor,activation)
    assert [x['generation'] for x in r['generations']]==[1,2]
    assert r['full_joint_coordinates_checked']==53600


def test_legacy_commit_unbound_by_new_guard(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        source_correct(j,keys,'H:0:A','n34_legacy',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34guard')
        p,m,w,s=prepared_result(j,keys,'n34guard')
        legacy=n31.GovernedJournal(tmp_path/'journal.sqlite',root)
        try:
            with pytest.raises(sqlite3.DatabaseError,match='N34_UNBOUND_VERIFIED_RECEIPT'):
                legacy.commit_result('n34guard',p,m,w,s)
        finally:legacy.close()
        assert j.db.execute('SELECT count(*) FROM verified_receipts').fetchone()[0]==0
        assert j.db.execute('SELECT count(*) FROM n34_retained').fetchone()[0]==0
        assert commit_once(j,keys,'n34guard')['result']=='PASS_SCOPED_ONLY'
    finally:j.close()


def test_atomically_rollback_after_both_rows_inserted(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        source_correct(j,keys,'H:0:A','n34_crash',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34crashjob')
        p,m,w,s=prepared_result(j,keys,'n34crashjob')
        before=j.anchor()
        with pytest.raises(Refusal,match='SIMULATED_CRASH'):
            j.commit_result('n34crashjob',p,m,w,s,crash_before_commit=True)
        assert j.db.execute('SELECT count(*) FROM verified_receipts').fetchone()[0]==0
        assert j.db.execute('SELECT count(*) FROM n34_retained').fetchone()[0]==0
        assert j.anchor()==before and j.verify()['jobs']['n34crashjob']['status']=='CLAIMED'
        j.close()
        j=N34GovernedJournal(tmp_path/'journal.sqlite',root,keys.load('coordinator'),before)
        assert j.commit_result('n34crashjob',p,m,w,s)['result']=='PASS_SCOPED_ONLY'
    finally:j.close()


def test_source_correction_invalidates_old_prepared(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        source_correct(j,keys,'H:0:A','n34_old',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34stale')
        p,m,w,s=prepared_result(j,keys,'n34stale')
        source_correct(j,keys,'C:1:A','n34_new',n29.make_op('C',1,'A',status='ACTIVE',event='EMPTY',exposure=1.0))
        with pytest.raises((n31.Refusal,n31.Stale)):j.commit_result('n34stale',p,m,w,s)
        assert j.db.execute('SELECT count(*) FROM verified_receipts').fetchone()[0]==0
    finally:j.close()


def test_wrong_coordinator_private_refused(tmp_path):
    keys,root,j=make(tmp_path);j.close()
    other=provision_keys(tmp_path/'other')
    with pytest.raises(Refusal,match='coordinator private key'):
        N34GovernedJournal(tmp_path/'journal.sqlite',root,other.load('coordinator'))


def test_wrong_signature_worker_refused(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        source_correct(j,keys,'H:0:A','n34_sig',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34bad_sig')
        p,m,w,s=prepared_result(j,keys,'n34bad_sig')
        with pytest.raises(n31.Refusal):j.commit_result('n34bad_sig',p,m,w,'0'*128)
        assert j.db.execute('SELECT count(*) FROM n34_retained').fetchone()[0]==0
    finally:j.close()


def test_changed_prepared_or_joint_refused(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        source_correct(j,keys,'H:0:A','n34_prepared',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34bad_prepared')
        p,m,w,s=prepared_result(j,keys,'n34bad_prepared')
        forged=copy.deepcopy(p);forged['joint_sha']='0'*64
        with pytest.raises(n31.Refusal):j.commit_result('n34bad_prepared',forged,m,w,s)
        assert j.db.execute('SELECT count(*) FROM n34_retained').fetchone()[0]==0
    finally:j.close()


@pytest.fixture(scope='module')
def signed_db(tmp_path_factory):
    p=tmp_path_factory.mktemp('n34_tamper')
    keys,root,j=make(p)
    activation=j.activation_receipt()
    try:
        source_correct(j,keys,'H:0:A','n34_for_mutations',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34forged')
        commit_once(j,keys,'n34forged')
        anchor=j.anchor()
    finally:j.close()
    return p/'journal.sqlite',root,anchor,activation


def clone_sqlite(src,dst):
    with sqlite3.connect('file:'+str(src)+'?mode=ro',uri=True) as a,sqlite3.connect(dst) as b:a.backup(b)

@pytest.mark.parametrize('mutation',[
 'coordinate_swap','remove_coordinate','replace_prepared','change_signed_binding',
 'change_receipt','remove_retained','remove_trigger','wrong_anchor','wrong_activation'])
def test_independent_verifier_detects_tampering(signed_db,tmp_path,mutation):
    src,root,anchor,activation=signed_db
    t=tmp_path/'forged.sqlite';clone_sqlite(src,t)
    with sqlite3.connect(t) as db:
        if mutation in ('coordinate_swap','remove_coordinate','replace_prepared','change_signed_binding','remove_retained'):
            db.execute('DROP TRIGGER n34_no_update_retained')
            db.execute('DROP TRIGGER n34_no_delete_retained')
        if mutation in ('coordinate_swap','remove_coordinate','replace_prepared'):
            old=db.execute('SELECT full_snapshot_json FROM n34_retained').fetchone()[0]
            snap=json.loads(old)
            if mutation=='coordinate_swap':
                # A mass-preserving swap; evidence, entry count and total mass unchanged.
                snap['joint'][0]['prob_hex'],snap['joint'][1]['prob_hex']=snap['joint'][1]['prob_hex'],snap['joint'][0]['prob_hex']
            elif mutation=='remove_coordinate':snap['joint'].pop()
            else:snap['prepared']['report']['joint_size']+=1
            db.execute('UPDATE n34_retained SET full_snapshot_json=?',(json.dumps(snap,sort_keys=True,separators=(',',':')),))
        elif mutation=='change_signed_binding':
            old=db.execute('SELECT binding_json FROM n34_retained').fetchone()[0]
            body=json.loads(old);body['independent_off_host_custody']=True
            db.execute('UPDATE n34_retained SET binding_json=?',(json.dumps(body,sort_keys=True,separators=(',',':')),))
        elif mutation=='change_receipt':
            db.execute('DROP TRIGGER n34_require_complete_receipt')
            db.execute('UPDATE verified_receipts SET joint_sha=?',('1'*64,))
        elif mutation=='remove_retained':db.execute('DELETE FROM n34_retained')
        elif mutation=='remove_trigger':db.execute('DROP TRIGGER n34_require_complete_receipt')
        db.commit()
    external_anchor=copy.deepcopy(anchor);external_activation=copy.deepcopy(activation)
    if mutation=='wrong_anchor':external_anchor['governance_head']='f'*64
    if mutation=='wrong_activation':external_activation['payload_sha256']='f'*64
    with pytest.raises((AssertionError,ValueError,KeyError,sqlite3.DatabaseError)):
        audit(t,root,external_anchor,external_activation)

@pytest.mark.skipif(sys.platform!='linux' or os.geteuid()!=0,reason='N33 Linux privileged runtime required')
def test_actual_n33_namespaced_worker_to_n34_atomic_commit(tmp_path):
    keys,root,j=make(tmp_path);activation=j.activation_receipt()
    try:
        source_correct(j,keys,'H:0:A','n34_real_sandbox',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34realworker')
        case,_=j.journal.snapshot()
        worker,kernel=sandbox_compute(case,SOURCE_ROOT,keys._path('sourcea'))
        result=broker_commit(j,keys,'n34realworker',worker,kernel)
        assert result['receipt']['schema']=='N34_ATOMIC_FULL_POSTERIOR_RECEIPT_V1'
        assert result['receipt']['full_posterior_size']==26800
        anchor=j.anchor()
    finally:j.close()
    assert audit(tmp_path/'journal.sqlite',root,anchor,activation)['full_joint_coordinates_checked']==26800


def test_reopen_unactivated_legacy_journal_refused(tmp_path):
    keys=provision_keys(tmp_path/'keys');root=trust_root(keys)
    plain=n31.GovernedJournal.initialize(tmp_path/'plain.sqlite',baseline(),root);plain.close()
    with pytest.raises(Refusal,match='unactivated'):
        N34GovernedJournal(tmp_path/'plain.sqlite',root,keys.load('coordinator'))


def test_failed_postcommit_independent_check_never_returns_pass(tmp_path,monkeypatch):
    keys,root,j=make(tmp_path);activation=j.activation_receipt()
    try:
        source_correct(j,keys,'H:0:A','n34_post_fail',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34post_fail')
        prepared,measured,worker,signature=prepared_result(j,keys,'n34post_fail')
        with monkeypatch.context() as m:
            def reviewer_unavailable(self,external_anchor=None):raise RuntimeError('review unavailable')
            m.setattr(N34GovernedJournal,'verify_independent',reviewer_unavailable)
            with pytest.raises(RuntimeError,match='review unavailable'):
                j.commit_result('n34post_fail',prepared,measured,worker,signature)
        # The journal transaction is durably committed, but no success can escape
        # the failed independent-review gate. On recovery, re-check full source.
        assert j.db.execute('SELECT COUNT(*) FROM n34_retained').fetchone()[0]==1
        assert j.db.execute('SELECT COUNT(*) FROM verified_receipts').fetchone()[0]==1
        anchor=j.anchor()
    finally:j.close()
    assert audit(tmp_path/'journal.sqlite',root,anchor,activation)['future_commits_checked']==1

@pytest.mark.skipif(sys.platform!='linux',reason='process-death test uses POSIX SQLite behavior')
def test_real_process_death_inside_sqlite_commit_is_atomic(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        source_correct(j,keys,'H:0:A','n34_process_crash',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'n34die_in_tx')
        p,m,w,sig=prepared_result(j,keys,'n34die_in_tx')
        before=j.anchor()
    finally:j.close()
    # A separate Python process terminates abruptly AFTER all three SQL writes
    # but BEFORE SQLite COMMIT. No unsafe fork from pytest's multithreaded host.
    inputs=tmp_path/'child_input.json'
    inputs.write_text(json.dumps({'root':root,'anchor':before,'prepared':p,
        'measurements':m,'worker':w,'signature':sig},sort_keys=True))
    code="""import os,json,sys
from pathlib import Path
from ffbbp.n33_broker_boundary import provision_keys
from ffbbp.n34_atomic_commit import N34GovernedJournal
folder=Path(sys.argv[1]);q=json.loads((folder/'child_input.json').read_text())
keys=provision_keys(folder/'keys')
j=N34GovernedJournal(folder/'journal.sqlite',q['root'],keys.load('coordinator'),q['anchor'])
original=j._append
def die_after_append(*args,**kwargs):
    original(*args,**kwargs)
    os._exit(77)
j._append=die_after_append
j.commit_result('n34die_in_tx',q['prepared'],q['measurements'],q['worker'],q['signature'])
os._exit(75)
"""
    dead=subprocess.run([sys.executable,'-c',code,str(tmp_path)],cwd=SOURCE_ROOT,
        env={**os.environ,'PYTHONPATH':str(SOURCE_ROOT)},capture_output=True,text=True,timeout=40)
    assert dead.returncode==77,dead.stderr[-1000:]
    restored=N34GovernedJournal(tmp_path/'journal.sqlite',root,keys.load('coordinator'),before)
    try:
        assert restored.db.execute('SELECT COUNT(*) FROM verified_receipts').fetchone()[0]==0
        assert restored.db.execute('SELECT COUNT(*) FROM n34_retained').fetchone()[0]==0
        assert not any(row[0]=='COMMIT' for row in restored.db.execute('SELECT kind FROM n31_governance_events'))
        assert restored.anchor()==before
        assert restored.commit_result('n34die_in_tx',p,m,w,sig)['result']=='PASS_SCOPED_ONLY'
    finally:restored.close()
