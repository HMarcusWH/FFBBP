"""P1/P2-R3 local synthetic source-to-posterior transaction and hostile tests.

All source N29/P1/P2-R1 tests are inherited unchanged. The experimental cases
are fixed original CASE_A/CASE_B; no external claims are admitted.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import pytest
from ffbbp import p1p2_r3_transaction as tx
from ffbbp import p1p2_r1_shared_reporting as model
from ffbbp_research_reference import p1p2_r3_offline as review

CASES=Path(__file__).resolve().parent.parent/'research_cases'

def case_a():return json.loads((CASES/'CASE_A.json').read_text())
def case_b():return json.loads((CASES/'CASE_B.json').read_text())

def changed_mark(case):
    op=deepcopy(case['H'][1][0]);op['mark']=-.20
    return op

def clone(src,dst):
    # sqlite backup is consistent with WAL and preserves an independently copied
    # journal snapshot. Tests never alter the parent scenario DB.
    a=sqlite3.connect(str(src));b=sqlite3.connect(str(dst))
    try:a.backup(b)
    finally:a.close();b.close()

@pytest.fixture(scope='module')
def prepared_demo(tmp_path_factory):
    folder=tmp_path_factory.mktemp('p1p2_r3')
    db=folder/'state.sqlite'
    x=tx.Transaction.initialize(db,case_a())
    try:
        first=x.run(x.snapshot()[1])
        old=x.inspect(); assert old['status']=='COMMITTED_CURRENT_SYNTHETIC'
        token=x.correct('first-mark-correction','H',1,'A','CORRECT',changed_mark(case_a()),x.snapshot()[1])
        assert x.inspect()['claim']=='ABSTAIN'
        assert x.inspect(0)['status']=='SUPERSEDED_NOT_CURRENT'
        second=x.run(token)
        anchor=x.anchor()
    finally:x.close()
    return {'db':db,'anchor':anchor,'first':first,'second':second,'folder':folder}

def test_original_reconstructed_math_and_both_case_source_locks():
    for c in (case_a(),case_b()):
        model.validate(c);assert review.strict_case(c)
        assert c['model_sha256']==review.MODEL_SHA
        assert c['case_sha256']==review.digest({k:v for k,v in c.items() if k!='case_sha256'})

def test_source_admission_rejects_real_origin_even_with_rehashed_case():
    bad=case_a();bad['source_class']='REAL_OBSERVATION'
    bad['case_sha256']=model.sha({k:v for k,v in bad.items() if k!='case_sha256'})
    with pytest.raises(Exception):tx.source_descriptor(bad)
    with pytest.raises(review.Refusal):review.strict_case(bad)

def test_operator_starts_unverified_no_fabricated_claim(tmp_path):
    t=tx.Transaction.initialize(tmp_path/'unverified.sqlite',case_a())
    try:
        assert t.inspect()['status']=='SOURCE_REVISION_UNVERIFIED'
        assert t.inspect()['claim']=='ABSTAIN'
        assert t.anchor()['current_receipt_sha256'] is None
    finally:t.close()

def test_transaction_performs_two_complete_full_joint_commits(prepared_demo):
    a,b=prepared_demo['first'],prepared_demo['second']
    assert a['joint_rows']==b['joint_rows']==287296
    assert a['joint_sha']!=b['joint_sha']
    assert a['source_gen']==0 and b['source_gen']==1
    assert a['receipt_sha256']!=b['receipt_sha256']
    assert a['programme_release']==b['programme_release']=='DENY_FULL_RELEASE'

def test_readonly_oracle_reconstructs_all_574592_joint_coordinates(prepared_demo):
    x=review.verify_database(prepared_demo['db'],prepared_demo['anchor'])
    assert x['full_discrete_joint_snapshots_independently_recomputed']==2
    assert all(z['joint_rows']==287296 for z in x['snapshots'])
    assert all(z['max_full_coordinate_abs_error']<2e-12 for z in x['snapshots'])
    assert x['external_administrator_authenticated'] is False

def test_current_claim_is_still_scoped_and_historical_is_superseded(prepared_demo):
    t=tx.Transaction(prepared_demo['db'])
    try:
        assert t.inspect(1)['status']=='COMMITTED_CURRENT_SYNTHETIC'
        old=t.inspect(0)
        assert old['status']=='SUPERSEDED_NOT_CURRENT' and old['claim']=='HISTORICAL_ONLY'
        assert t.inspect()['result']['real_source_admission']=='DENIED'
        assert t.inspect()['result']['causal_attribution']=='ABSTAIN'
    finally:t.close()

def test_explicit_external_anchor_wrong_head_refused(prepared_demo):
    bad=deepcopy(prepared_demo['anchor']);bad['source_head']='0'*64
    with pytest.raises(review.Refusal,match='EXTERNAL_ANCHOR_MISMATCH'):
        review.verify_database(prepared_demo['db'],bad)

@pytest.mark.parametrize('family,epoch,sensor,action,payload,needle',[
    ('H',9,'A','CORRECT',None,'UNSUPPORTED_OBSERVATION_SLOT'),
    ('O',0,'A','CORRECT',None,'UNSUPPORTED_OBSERVATION_SLOT'),
    ('C',1,'Q','CORRECT',None,'UNSUPPORTED_OBSERVATION_SLOT'),
    ('H',1,'A','DELETE',{},'INVALID_EVENT_ACTION'),
    ('H',1,'A','CORRECT',{},'INVALID_OP_PAYLOAD'),
    ('H',1,'A','CORRECT',None,'MISSING_CORRECTION_PAYLOAD'),
])
def test_invalid_event_slot_and_action_refused(family,epoch,sensor,action,payload,needle):
    c=case_a()
    with pytest.raises((tx.Refusal,KeyError),match=needle):
        tx.make_event(c,1,'head','valid-id',family,epoch,sensor,action,payload)

@pytest.mark.parametrize('change',[
    lambda x:x.update({'sensor':'B'}),
    lambda x:x.update({'mark':float('nan')}),
    lambda x:x.update({'status':'UNAVAILABLE'}),
    lambda x:x.update({'event':'OVERFLOW_2PLUS','mark':0.1}),
    lambda x:x.update({'raw_origin_id':'raw-C-1-A'}),
])
def test_wrong_role_numerical_and_raw_correction_refused(change):
    c=case_a();p=changed_mark(c);change(p)
    with pytest.raises((tx.Refusal,model.Refusal,Exception)):
        tx.make_event(c,1,'head','valid-id','H',1,'A','CORRECT',p)

def test_noop_correction_rejected():
    c=case_a()
    with pytest.raises(tx.Refusal,match='NO_OP_SOURCE_EVENT'):
        tx.make_event(c,1,'head','valid-id','H',1,'A','CORRECT',c['H'][1][0])

@pytest.mark.parametrize('eid',['','../oops','abc xyz','a'*101])
def test_malformed_event_id_rejected(eid):
    with pytest.raises(tx.Refusal,match='INVALID_EVENT_ID'):
        tx.make_event(case_a(),1,'head',eid,'H',1,'A','CORRECT',changed_mark(case_a()))

def test_idempotency_stale_and_noop_source_guard(prepared_demo,tmp_path):
    db=tmp_path/'copy.sqlite';clone(prepared_demo['db'],db)
    t=tx.Transaction(db)
    try:
        expected=t.snapshot()[1]
        with pytest.raises(tx.Stale):
            t.correct('next','H',1,'A','CORRECT',case_a()['H'][1][0],{**expected,'source_head':'0'*64})
        with pytest.raises(tx.Refusal,match='NO_OP_SOURCE_EVENT'):
            t.correct('noop','H',1,'A','CORRECT',changed_mark(case_a()),expected)
        old=c_before=t.snapshot()[1]
        t.correct('withdraw','C',0,'A','WITHDRAW',None,old)
        assert t.snapshot()[1]['source_generation']==2
        assert t.inspect()['status']=='SOURCE_REVISION_UNVERIFIED'
        assert t.inspect(1)['status']=='SUPERSEDED_NOT_CURRENT'
        with pytest.raises(tx.Stale):t.correct('late','H',1,'A','CORRECT',case_a()['H'][1][0],old)
    finally:t.close()

def test_full_withdraw_return_not_misread_as_empty(prepared_demo,tmp_path):
    db=tmp_path/'copy.sqlite';clone(prepared_demo['db'],db)
    t=tx.Transaction(db)
    try:
        start=t.snapshot()[1]
        g=t.correct('withdraw-A','C',0,'A','WITHDRAW',None,start)
        actual,_=t.snapshot()
        assert actual['C'][0][0]['status']=='UNAVAILABLE' and actual['C'][0][0]['exposure']==0.0
        g=t.correct('return-A','C',0,'A','RETURN',case_a()['C'][0][0],g)
        actual,_=t.snapshot()
        assert actual['C'][0][0]['status']=='ACTIVE' and actual['C'][0][0]['event']=='EMPTY'
        assert g['source_generation']==3
    finally:t.close()

def test_concurrent_writer_stale_source_fencing(prepared_demo,tmp_path):
    db=tmp_path/'copy.sqlite';clone(prepared_demo['db'],db)
    a=tx.Transaction(db);b=tx.Transaction(db)
    try:
        previous=b.snapshot()[1]
        a.correct('withdraw','C',0,'A','WITHDRAW',None,a.snapshot()[1])
        with pytest.raises(tx.Stale):
            b.correct('late','H',1,'A','CORRECT',case_a()['H'][1][0],previous)
    finally:a.close();b.close()

def test_crash_after_prepare_before_commit_rolls_back(tmp_path):
    t=tx.Transaction.initialize(tmp_path/'txn.sqlite',case_a())
    try:
        t0=t.snapshot()[1]
        prepared=t.prepare(t0)
        with pytest.raises(tx.Refusal,match='SIMULATED_CRASH_ROLLBACK'):
            t.commit(prepared,crash_before_commit=True)
        assert t.inspect()['status']=='SOURCE_REVISION_UNVERIFIED'
        t.commit(prepared)
        assert t.inspect()['status']=='COMMITTED_CURRENT_SYNTHETIC'
    finally:t.close()

def test_modified_prepared_posterior_rejected_atomically(tmp_path):
    t=tx.Transaction.initialize(tmp_path/'txn.sqlite',case_a())
    try:
        original=t.prepare(t.snapshot()[1]);bad=dict(original)
        bad['report']=deepcopy(original['report']);bad['report']['operator_mixture_components'][0]['weight']+=.001
        with pytest.raises(tx.Refusal,match='PREPARED_FULL_JOINT_CHANGED'):
            t.commit(bad)
        assert t.inspect()['status']=='SOURCE_REVISION_UNVERIFIED'
        assert t.snapshot()[1]['source_generation']==0
        t.commit(original)
        assert t.inspect()['status']=='COMMITTED_CURRENT_SYNTHETIC'
    finally:t.close()

def test_stale_prepared_result_never_commits_after_source_event(tmp_path):
    t=tx.Transaction.initialize(tmp_path/'txn.sqlite',case_a())
    try:
        pending=t.prepare(t.snapshot()[1])
        t.correct('change','H',1,'A','CORRECT',changed_mark(case_a()),t.snapshot()[1])
        with pytest.raises(tx.Stale,match='STALE_PREPARED_POSTERIOR'):t.commit(pending)
        assert t.inspect()['status']=='SOURCE_REVISION_UNVERIFIED'
    finally:t.close()

def test_readonly_verifier_detects_forged_scientific_claim(prepared_demo,tmp_path):
    db=tmp_path/'attack.sqlite';clone(prepared_demo['db'],db)
    con=sqlite3.connect(db)
    row=con.execute('SELECT result_json FROM joint_snapshots WHERE source_gen=1').fetchone()[0]
    bad=json.loads(row);bad['claim']='OPERATIONAL'
    con.execute('UPDATE joint_snapshots SET result_json=? WHERE source_gen=1',(tx.json_bytes(bad).decode(),))
    con.commit();con.close()
    with pytest.raises(review.Refusal,match='POSTERIOR_CLAIM_PROMOTION'):
        review.verify_database(db,prepared_demo['anchor'])

def test_readonly_verifier_detects_wrong_posterior_bytes(prepared_demo,tmp_path):
    db=tmp_path/'attack.sqlite';clone(prepared_demo['db'],db)
    con=sqlite3.connect(db)
    row=con.execute('SELECT joint_gzip FROM joint_snapshots WHERE source_gen=1').fetchone()[0]
    con.execute('UPDATE joint_snapshots SET joint_gzip=? WHERE source_gen=1',(bytes([row[0]^1])+row[1:],))
    con.commit();con.close()
    with pytest.raises(review.Refusal,match='JOINT_DECODE_FAILURE|JOINT_SOURCE_DIGEST'):
        review.verify_database(db,prepared_demo['anchor'])

def test_readonly_verifier_detects_deleted_history(prepared_demo,tmp_path):
    db=tmp_path/'attack.sqlite';clone(prepared_demo['db'],db)
    con=sqlite3.connect(db);con.execute('DELETE FROM joint_snapshots WHERE source_gen=0');con.commit();con.close()
    with pytest.raises(review.Refusal):review.verify_database(db,prepared_demo['anchor'])

def test_readonly_verifier_detects_tampered_event(prepared_demo,tmp_path):
    db=tmp_path/'attack.sqlite';clone(prepared_demo['db'],db)
    con=sqlite3.connect(db)
    row=con.execute('SELECT body_json FROM source_events WHERE generation=1').fetchone()[0]
    e=json.loads(row);e['payload']['mark']=-.333
    con.execute('UPDATE source_events SET body_json=? WHERE generation=1',(tx.json_bytes(e).decode(),))
    con.commit();con.close()
    with pytest.raises(review.Refusal,match='EVENT_CHAIN'):
        review.verify_database(db,prepared_demo['anchor'])

@pytest.mark.parametrize('bad',('REAL_WORLD_IDENTIFICATION','OPERATIONAL','CAUSAL_PROVEN'))
def test_out_of_scope_claims_are_not_admitted(bad):
    c=case_a();c['claim']=bad;c['case_sha256']=model.sha({k:v for k,v in c.items() if k!='case_sha256'})
    with pytest.raises(Exception):tx.canonical_case(c)
