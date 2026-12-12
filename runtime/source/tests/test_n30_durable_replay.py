"""N30 targeted synthetic two-epoch correction/rollback/stale-result tests.

Not independent validation of real source calibration, distributed fault containment
or general B017 / unrestricted H/G/C/O mathematics.
"""
from __future__ import annotations
import copy,json,sqlite3
from pathlib import Path
import pytest
from ffbbp import n29_variable_hgco as n29
from ffbbp import n30_durable_replay as jmod
from ffbbp_research_reference import n30_independent_offline as independent

CASES=Path(__file__).resolve().parent.parent/'evidence/n29/N29_OBSERVATIONS_ONLY.json'

@pytest.fixture
def baseline():return copy.deepcopy(json.loads(CASES.read_text())['cases'][0])
@pytest.fixture
def journal(tmp_path,baseline):
    x=jmod.RevisionJournal.initialize(tmp_path/'replay.sqlite',baseline)
    yield x
    x.close()

def o(f,e,s,status='ACTIVE',**kwargs):return n29.make_op(f,e,s,status=status,**kwargs)

def test_initial_journal_is_exact_source_frozen_model(journal,baseline):
    case,t=journal.snapshot()
    assert case==baseline and t['generation']==0 and len(t['revisions'])==10
    assert jmod.JournalCorrupt and jmod.Refusal
    offline,anchor=independent.replay(journal.path,t['head'])
    assert offline==case and anchor['head']==t['head']


def test_expected_revision_and_future_source_observation(journal):
    _,t=journal.snapshot()
    op=o('H',1,'B',event='SINGLE',mark=.3)
    tok=journal.apply('insert-h1b','H:1:B',1,'INSERT',op,t)
    assert tok['generation']==1 and journal.snapshot()[0]['H'][1][1]['event']=='SINGLE'
    assert independent.replay(journal.path,tok['head'])[0]==journal.snapshot()[0]


def test_correct_prior_epoch_after_future_revision_and_restart(journal):
    _,t=journal.snapshot()
    t=journal.apply('edit-c1a','C:1:A',1,'CORRECT',o('C',1,'A',event='SINGLE',mark=.42,exposure=.9),t)
    t=journal.apply('edit-h0a','H:0:A',1,'CORRECT',o('H',0,'A',event='EMPTY'),t)
    assert t['generation']==2 and journal.snapshot()[0]['physical_times']==[100.,101.]
    journal.close()
    j2=jmod.RevisionJournal(journal.path)
    try:assert j2.snapshot()[1]==t and independent.replay(j2.path,t['head'])[0]==j2.snapshot()[0]
    finally:j2.close()


def test_withdraw_removes_nonlikelihood_derived_proposals(journal):
    case,t=journal.snapshot()
    assert case['derived_proposals'][0]['raw_origin_id']=='raw-H-1-A'
    tok=journal.apply('withdraw-h1a','H:1:A',1,'WITHDRAW',None,t)
    after=journal.snapshot()[0]
    assert after['H'][1][0]['status']=='UNAVAILABLE' and after['derived_proposals']==[]
    assert tok['case_sha256']==after['case_sha256']


def test_withdrawn_source_may_be_reinserted_at_next_revision(journal):
    _,t=journal.snapshot()
    t=journal.apply('withdraw-h0a','H:0:A',1,'WITHDRAW',None,t)
    t=journal.apply('restore-h0a','H:0:A',2,'INSERT',o('H',0,'A',event='SINGLE',mark=0.2),t)
    assert t['revisions']['H:0:A']==2


def test_other_components_co_timed_and_single_transition(journal):
    _,t=journal.snapshot()
    t=journal.apply('enter-o1b','O:1:B',1,'INSERT',o('O',1,'B',reading=-0.1),t)
    current=journal.snapshot()[0]
    report,_=n29.run(current)
    assert report['one_physical_transition'] and len(report['factor_ledger'])==5
    assert len([p for p in report['factor_ledger'] if p['family']=='O'])==1


def test_previous_tokens_are_stale_and_noop_denied(journal):
    case,t=journal.snapshot()
    op=o('C',1,'A',event='EMPTY',exposure=.9)
    tok=journal.apply('change-c1a','C:1:A',1,'CORRECT',op,t)
    with pytest.raises(jmod.StaleGeneration):journal.apply('late-update','C:0:A',1,'CORRECT',o('C',0,'A',event='EMPTY',exposure=.65),t)
    with pytest.raises(jmod.Refusal):journal.apply('again','C:1:A',2,'CORRECT',op,tok)
    assert journal.snapshot()[1]==tok


def test_same_source_event_id_replay_is_refused(journal):
    _,t=journal.snapshot()
    t=journal.apply('evt-same','H:0:A',1,'CORRECT',o('H',0,'A',event='EMPTY'),t)
    with pytest.raises(jmod.Refusal, match='duplicate event ID'):
        journal.apply('evt-same','H:0:A',2,'CORRECT',o('H',0,'A',event='SINGLE',mark=.1),t)


def test_gapped_revision_rejected(journal):
    _,t=journal.snapshot()
    with pytest.raises(jmod.Refusal, match='stale/gapped'):
        journal.apply('gap-evt','C:1:A',2,'CORRECT',o('C',1,'A',event='EMPTY',exposure=.9),t)


def test_insert_over_present_denied(journal):
    _,t=journal.snapshot()
    with pytest.raises(jmod.Refusal):journal.apply('insert-present','H:0:A',1,'INSERT',o('H',0,'A',event='EMPTY'),t)


def test_correct_absent_denied(journal):
    _,t=journal.snapshot()
    with pytest.raises(jmod.Refusal):journal.apply('correct-absent','H:1:B',1,'CORRECT',o('H',1,'B',event='EMPTY'),t)


def test_withdraw_absent_denied(journal):
    _,t=journal.snapshot()
    with pytest.raises(jmod.Refusal):journal.apply('withdraw-absent','H:1:B',1,'WITHDRAW',None,t)


def test_o_source_A_must_remain_active(journal):
    _,t=journal.snapshot()
    with pytest.raises(jmod.Refusal):journal.apply('withdraw-oA','O:1:A',1,'WITHDRAW',None,t)


def test_invalid_source_clock_and_family_rejected(journal):
    _,t=journal.snapshot()
    for slot in ('O:0:A','C:5:A','H:1:Q','X:1:A','H:1A'):
        with pytest.raises(jmod.Refusal):journal.apply('invalid-source','H:1:A' if False else slot,1,'CORRECT',None,t)
    assert journal.snapshot()[1]==t


def test_bad_sensor_root_rejected(journal):
    _,t=journal.snapshot()
    op=o('H',1,'B',event='SINGLE',mark=.3);op['raw_origin_id']='raw-H-0-A'
    with pytest.raises(jmod.Refusal):journal.apply('root-dup','H:1:B',1,'INSERT',op,t)


def test_unsupported_measurement_and_source_status_rejected(journal):
    _,t=journal.snapshot()
    edits=[('H:1:B',1,'INSERT',o('H',1,'B',event='SINGLE',mark=float('nan'))),
            ('C:1:A',1,'CORRECT',o('C',1,'A',event='EMPTY',exposure=-1)),
            ('C:1:A',1,'CORRECT',o('C',1,'A',status='SCHEDULED_MISSING',event='EMPTY',exposure=1)),
            ('O:1:B',1,'INSERT',o('O',1,'B',reading=1e50)),
            ('H:1:B',1,'INSERT',o('H',1,'B',event='INVALID',mark=None))]
    for i,(slot,rev,action,op) in enumerate(edits):
        with pytest.raises((jmod.Refusal,ValueError)):
            journal.apply('bad-'+str(i),slot,rev,action,op,t)
    assert journal.snapshot()[1]==t


def test_event_format_and_out_of_support_denied(journal):
    _,t=journal.snapshot()
    for event in ('','../evil','bad event','🔥'):
        with pytest.raises(jmod.Refusal):journal.apply(event,'H:1:B',1,'INSERT',o('H',1,'B',event='EMPTY'),t)


def test_simulated_crash_prior_to_commit_rolls_back(journal):
    _,t=journal.snapshot()
    with pytest.raises(jmod.Refusal, match='simulated crash'):
        journal.apply('crash-evt','H:0:A',1,'WITHDRAW',None,t,crash_before_commit=True)
    assert journal.snapshot()[1]==t
    assert independent.replay(journal.path,t['head'])[0]==journal.snapshot()[0]
    journal.close();restart=jmod.RevisionJournal(journal.path)
    try:assert restart.snapshot()[1]==t
    finally:restart.close()


def test_stale_worker_result_is_rejected(journal):
    _,t=journal.snapshot()
    prepared=journal.prepare_verified(t)
    journal.apply('change-later','H:0:A',1,'WITHDRAW',None,t)
    with pytest.raises(jmod.StaleGeneration):journal.commit_verified(prepared)
    assert journal.latest_receipt() is None


def test_receipt_without_new_generation_is_idempotent(journal):
    _,t=journal.snapshot();prepared=journal.prepare_verified(t)
    a=journal.commit_verified(prepared);b=journal.commit_verified(prepared)
    assert a==b and journal.latest_receipt()['receipt_sha256']==a['receipt_sha256']
    assert independent.check_full_posterior(journal.path,expected_head=t['head'])['result']=='PASS_SCOPED_ONLY'


def test_new_generation_invalidates_old_receipt_then_recomputes(journal):
    _,t=journal.snapshot();before=journal.commit_verified(journal.prepare_verified(t))
    t2=journal.apply('insert-hb','H:1:B',1,'INSERT',o('H',1,'B',event='SINGLE',mark=.4),t)
    assert journal.latest_receipt() is None
    report=journal.commit_verified(journal.prepare_verified(t2))
    assert report['receipt_sha256']!=before['receipt_sha256']
    assert journal.latest_receipt()['receipt_sha256']==report['receipt_sha256']


def test_forged_worker_output_rejected(journal):
    _,t=journal.snapshot();p=journal.prepare_verified(t)
    p['report']['evidence_density']*=1.001
    with pytest.raises(jmod.Refusal,match='forged'):journal.commit_verified(p)


def test_forged_oracle_review_rejected(journal):
    _,t=journal.snapshot();p=journal.prepare_verified(t)
    p['review']['result']='PASS_GLOBAL'
    with pytest.raises(jmod.Refusal,match='forged'):journal.commit_verified(p)


def test_claim_promotion_refused_at_source(journal):
    _,t=journal.snapshot()
    c,_=journal.snapshot();c['claim']='OPERATIONAL';c['case_sha256']=n29.digest({k:v for k,v in c.items() if k!='case_sha256'})
    with pytest.raises(n29.Refusal):n29.validate(c)


def test_oracle_truth_leakage_refused(journal):
    _,t=journal.snapshot();op=o('H',1,'B',event='EMPTY');op['oracle_truth']=[1,2]
    with pytest.raises(jmod.Refusal):journal.apply('leaky','H:1:B',1,'INSERT',op,t)


def test_modified_source_digest_fail_closed(journal,monkeypatch):
    monkeypatch.setattr(jmod,'N29_MODULE_SHA','0'*64)
    with pytest.raises(jmod.Refusal,match='source SHA'):journal.snapshot()


def test_tampered_payload_discovered_by_both_replayers(journal):
    _,t=journal.snapshot();t=journal.apply('edit-h0a','H:0:A',1,'WITHDRAW',None,t)
    journal.db.execute('UPDATE journal_events SET after_case_sha=? WHERE gen=1',('0'*64,))
    with pytest.raises(jmod.JournalCorrupt):journal.snapshot()
    with pytest.raises(AssertionError):independent.replay(journal.path)


def test_tampered_stored_head_rejected(journal):
    journal.db.execute('UPDATE journal_meta SET head=? WHERE id=1',('f'*64,))
    with pytest.raises(jmod.JournalCorrupt):journal.snapshot()
    with pytest.raises(AssertionError):independent.replay(journal.path)


def test_tampered_receipt_is_rejected(journal):
    _,t=journal.snapshot();journal.commit_verified(journal.prepare_verified(t))
    journal.db.execute('UPDATE verified_receipts SET joint_sha=? WHERE generation=0',('0'*64,))
    with pytest.raises(jmod.JournalCorrupt):journal.latest_receipt()
    with pytest.raises(AssertionError):independent.replay(journal.path)


def test_external_anchor_detects_stale_rolled_back_database(journal,tmp_path):
    _,t=journal.snapshot()
    backup=tmp_path/'anchor_backup.sqlite'
    with sqlite3.connect(backup) as other:journal.db.backup(other)
    updated=journal.apply('evt-revision','H:0:A',1,'WITHDRAW',None,t)
    journal.close()
    backup.replace(journal.path)
    reopened=jmod.RevisionJournal(journal.path)
    try:
        assert reopened.snapshot()[1]['head']==t['head']
        with pytest.raises(jmod.JournalCorrupt):reopened.verify_external_anchor(updated)
    finally:reopened.close()


def test_two_writers_generation_CAS(journal):
    other=jmod.RevisionJournal(journal.path)
    try:
        _,t=journal.snapshot()
        journal.apply('writer-first','H:0:A',1,'WITHDRAW',None,t)
        with pytest.raises(jmod.StaleGeneration):other.apply('writer-late','H:1:B',1,'INSERT',o('H',1,'B',event='EMPTY'),t)
    finally:other.close()


def test_offline_oracle_matches_live_after_replacement(journal):
    _,t=journal.snapshot()
    t=journal.apply('change-c1a','C:1:A',1,'CORRECT',o('C',1,'A',event='SINGLE',mark=.21,exposure=.9),t)
    case,tk=journal.snapshot();rep,joint=n29.run(case)
    res=independent.check_full_posterior(journal.path,rep,joint,tk['head'])
    assert res['result']=='PASS_SCOPED_ONLY' and res['max_joint_coordinate_difference']<1e-12


def test_process_termination_during_uncommitted_sqlite_write_rolls_back(journal):
    import subprocess,sys
    _,start=journal.snapshot()
    cmd=[sys.executable,'-c',
        'import sqlite3,os,sys; c=sqlite3.connect(sys.argv[1],isolation_level=None); '
        'c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA synchronous=FULL"); '
        'c.execute("BEGIN IMMEDIATE"); c.execute("UPDATE journal_meta SET gen=999 WHERE id=1"); os._exit(87)',str(journal.path)]
    rc=subprocess.run(cmd,timeout=12).returncode
    assert rc==87 and journal.snapshot()[1]==start
    journal.close();reopened=jmod.RevisionJournal(journal.path)
    try:assert reopened.snapshot()[1]==start
    finally:reopened.close()


def test_process_termination_after_durable_commit_recovers_new_source(journal):
    import subprocess,sys
    _,start=journal.snapshot()
    code='''import os,sys
from ffbbp import n30_durable_replay as j
from ffbbp import n29_variable_hgco as n
q=j.RevisionJournal(sys.argv[1]);case,t=q.snapshot()
q.apply('post-commit-kill','H:0:A',1,'WITHDRAW',None,t)
os._exit(88)
'''
    rc=subprocess.run([sys.executable,'-c',code,str(journal.path)],timeout=12).returncode
    assert rc==88
    journal.close();reopened=jmod.RevisionJournal(journal.path)
    try:
        c,t=reopened.snapshot();assert t['generation']==1 and c['H'][0][0]['status']=='UNAVAILABLE'
        assert independent.replay(reopened.path,t['head'])[0]==c
    finally:reopened.close()
