"""P1-N29 source/epoch/factor integration against live N34 transaction owner."""
from __future__ import annotations
import copy,json,sqlite3,time,os,subprocess,sys
from pathlib import Path
import pytest

from ffbbp import n29_variable_hgco as n29
from ffbbp import n31_governed_worker as n31
from ffbbp.n33_broker_boundary import provision_keys,trust_root,source_correct,create_grant,broker_commit,sandbox_compute
from ffbbp.n32_trust_boundary import sign
from ffbbp.n34_atomic_commit import N34GovernedJournal
from ffbbp.p1_n29_contract_bridge import P1N29GovernedJournal,Refusal,project_case,_model_profile
from ffbbp_research_reference.p1_n29_independent_contract_review import audit,ReviewFailure
from scripts.run_n31_governance_campaign import baseline


def make(tmp_path):
    key=provision_keys(tmp_path/'keys');root=trust_root(key)
    j=P1N29GovernedJournal.initialize(tmp_path/'j.sqlite',baseline(),root,key.load('coordinator'))
    return key,root,j

def manual_source(j,key,slot,action,op,eid='p1_event_001',*,revision=None,model_id=None):
    _,tok=j.journal.snapshot()
    m={'schema':'N31_SOURCE_EVENT_V1','source_id':'sourcea','model_sha256':model_id or n29.model_digest(),
       'event_id':eid,'slot':slot,'revision':tok['revisions'][slot]+1 if revision is None else revision,
       'action':action,'op':op,'physical_time':float(100+int(slot.split(':')[1])),
       'expected_generation':tok['generation'],'expected_head':tok['head']}
    return m,sign(key.load('sourcea'),m)

def local_commit(j,key,jid):
    create_grant(j,key,jid)
    p,m=j.compute_measured(jid)
    _,tok=j.journal.snapshot()
    result={'schema':'N31_SIGNED_WORKER_RESULT_V1','job_id':jid,'generation':tok['generation'],
      'head':tok['head'],'prepared_sha256':n31.digest(p),'measurements':m,'claim':'SOFT_ONLY'}
    return j.commit_result(jid,p,m,result,sign(key.load('broker_attestation'),result))


def test_strict_projection_is_non_probabilistic_one_posterior():
    case=baseline();n29.validate(case)
    t={'generation':0,'head':'0'*64,'case_sha256':case['case_sha256'],'model_sha256':n29.model_digest()}
    p=project_case(case,t)
    assert p['model_sha256']==n29.model_digest() and p['claim']=='SOFT_ONLY'
    assert p['real_world_qualified'] is False and p['complete_n29_posterior_only'] is True
    assert len(p['epochs'])==2 and sum(len(e['opportunities']) for e in p['epochs'])==10
    roots={r for f in p['factors'] for r in f['raw_event_ids']}
    assert len(roots)==len(set(roots))
    assert len(p['factors'])<=5 and all(f['joint_dependency_id'].startswith('N29_ONE_JOINT_EPOCH_') for f in p['factors'])
    assert _model_profile().admission_status=='SCOPED_SYNTHETIC_REFERENCE'


def test_signed_p1_activation_reopens_with_no_source_events(tmp_path):
    keys,root,j=make(tmp_path)
    assert j.activation_p1()['body']['external_independent_custody'] is False
    assert j.verify_p1()['source_generations_checked']==0
    anchor=j.anchor();j.close()
    reopen=P1N29GovernedJournal(tmp_path/'j.sqlite',root,keys.load('coordinator'),anchor)
    assert reopen.verify_p1()['source_generations_checked']==0
    reopen.close()


def test_correction_recomputes_factor_ledger_preserves_status(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        source_correct(j,keys,'H:0:A','p1_H0_empty',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        c,t=j.journal.snapshot();p=project_case(c,t)
        raw='raw-H-0-A'
        assert len([o for o in p['epochs'][0]['opportunities'] if o['opportunity_id']=='H:0:A' and o['status']=='ACTIVE_EMPTY'])==1
        assert sum(raw in f['raw_event_ids'] for f in p['factors'])==1
        assert j.db.execute('SELECT COUNT(*) FROM p1_n29_contracts').fetchone()[0]==1
        assert j.verify_p1()['generations'][0]['replay']=='PASS'
    finally:j.close()


def test_scheduled_missing_is_reporting_likelihood_not_unavailable(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        case,_=j.journal.snapshot();old=next(x for x in case['H'][1] if x['sensor']=='A')
        status=old['status']
        st='CORRECT' if status!='UNAVAILABLE' else 'INSERT'
        m,s=manual_source(j,keys,'H:1:A',st,n29.make_op('H',1,'A',status='SCHEDULED_MISSING'), 'p1_sched_001')
        j.accept_source(m,s)
        case,tok=j.journal.snapshot();p=project_case(case,tok)
        op=next(x for x in p['epochs'][1]['opportunities'] if x['opportunity_id']=='H:1:A')
        assert op['status']=='SCHEDULED_MISSING' and op['raw_event_id']=='raw-H-1-A'
        assert sum(op['raw_event_id'] in f['raw_event_ids'] for f in p['factors'])==1
        assert j.verify_p1()['source_generations_checked']==1
    finally:j.close()


def test_source_correction_and_complete_N34_commit_then_reopen(tmp_path):
    keys,root,j=make(tmp_path);p1a=j.activation_p1()
    try:
        source_correct(j,keys,'H:0:A','p1_committed_H0',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        receipt=local_commit(j,keys,'p1_job_commit')
        assert receipt['full_posterior_size']==26800 and receipt['result']=='PASS_SCOPED_ONLY'
        anchor=j.anchor()
    finally:j.close()
    out=audit(tmp_path/'j.sqlite',root,anchor,p1a)
    assert out['source_generations_checked']==1
    reopen=P1N29GovernedJournal(tmp_path/'j.sqlite',root,keys.load('coordinator'),anchor)
    try:assert reopen.verify_p1()['generations'][0]['replay']=='PASS'
    finally:reopen.close()


def test_two_signed_generations_with_C_mark_and_replay(tmp_path):
    keys,root,j=make(tmp_path);activation=j.activation_p1()
    try:
        source_correct(j,keys,'H:0:A','p1_multi_H0',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        local_commit(j,keys,'p1_job_1')
        source_correct(j,keys,'C:1:A','p1_multi_C1',n29.make_op('C',1,'A',status='ACTIVE',event='SINGLE',mark=0.25,exposure=1.0))
        local_commit(j,keys,'p1_job_2')
        anchor=j.anchor()
    finally:j.close()
    r=audit(tmp_path/'j.sqlite',root,anchor,activation)
    assert [x['generation'] for x in r['generations']]==[1,2]


def test_old_N31_entrypoint_forbidden_after_P1_activation(tmp_path):
    keys,root,j=make(tmp_path)
    legacy=N34GovernedJournal(tmp_path/'j.sqlite',root,keys.load('coordinator'))
    try:
        m,s=manual_source(j,keys,'H:0:A','CORRECT',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'),'p1_bypass')
        with pytest.raises(sqlite3.DatabaseError,match='P1_UNBOUND_SOURCE_EVENT'):
            legacy.accept_source(m,s)
        assert j.journal.snapshot()[1]['generation']==0
        assert j.db.execute('SELECT COUNT(*) FROM p1_n29_contracts').fetchone()[0]==0
        assert j.accept_source(m,s)['source_generation']==1
    finally:legacy.close();j.close()


def test_stale_source_generation_and_revision_refused(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        m,s=manual_source(j,keys,'H:0:A','CORRECT',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'),'p1_first')
        j.accept_source(m,s)
        with pytest.raises(n31.Stale):j.accept_source(m,s)
        m2,s2=manual_source(j,keys,'C:1:A','CORRECT',n29.make_op('C',1,'A',status='ACTIVE',event='EMPTY',exposure=1.0),'p1_gap',revision=42)
        with pytest.raises(n31.Stale):j.accept_source(m2,s2)
        assert j.journal.snapshot()[1]['generation']==1
    finally:j.close()


def test_old_pending_job_invalidated_by_corrected_source(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        source_correct(j,keys,'H:0:A','p1_prejob',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'p1_stale_job')
        source_correct(j,keys,'C:1:A','p1_afterjob',n29.make_op('C',1,'A',status='ACTIVE',event='EMPTY',exposure=1.0))
        assert j.verify()['jobs']['p1_stale_job']['status']=='STALE'
        assert j.verify_p1()['source_generations_checked']==2
    finally:j.close()


def test_unsupported_time_model_and_profile_rejected(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        m,s=manual_source(j,keys,'H:0:A','CORRECT',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'),'p1_wrong_model',model_id='0'*64)
        with pytest.raises(n31.Stale):j.accept_source(m,s)
        case,tok=j.journal.snapshot()
        case['physical_times']=[100.1,101.0]
        with pytest.raises(Refusal,match='CLOCK'):
            project_case(case,tok)
        assert j.db.execute('SELECT COUNT(*) FROM journal_events').fetchone()[0]==0
    finally:j.close()


def test_unavailable_censored_marked_distinctions(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        source_correct(j,keys,'H:0:A','p1_empty_before_censor',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        source_correct(j,keys,'H:0:A','p1_censored',n29.make_op('H',0,'A',status='ACTIVE',event='OVERFLOW_2PLUS'))
        p=project_case(*j.journal.snapshot())
        a=next(x for x in p['epochs'][0]['opportunities'] if x['opportunity_id']=='H:0:A')
        assert a['status']=='ACTIVE_CENSORED' and a['censored_lower_bound']==2
        source_correct(j,keys,'C:1:A','p1_marked',n29.make_op('C',1,'A',status='ACTIVE',event='SINGLE',mark=-0.5,exposure=1.25))
        p=project_case(*j.journal.snapshot())
        c=next(x for x in p['epochs'][1]['opportunities'] if x['opportunity_id']=='C:1:A')
        assert c['status']=='ACTIVE_MARKED' and c['exposure']=='5/4'
        assert j.verify_p1()['source_generations_checked']==3
    finally:j.close()


@pytest.mark.parametrize('mutation',['projection_bytes','projection_sha','signed_identity','remove_contract','drop_guard'])
def test_offline_review_refuses_db_tampering(tmp_path,mutation):
    keys,root,j=make(tmp_path);activation=j.activation_p1()
    try:
        source_correct(j,keys,'H:0:A','p1_mut_target',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        anchor=j.anchor()
    finally:j.close()
    path=tmp_path/'j.sqlite'
    with sqlite3.connect(path) as c:
        if mutation!='drop_guard':
            c.execute('DROP TRIGGER p1_n29_no_update_contract')
            c.execute('DROP TRIGGER p1_n29_no_delete_contract')
        if mutation=='projection_bytes':
            row=c.execute('SELECT projection_json FROM p1_n29_contracts').fetchone()[0]
            changed=json.loads(row);changed['claim']='REAL_WORLD'
            c.execute('UPDATE p1_n29_contracts SET projection_json=?',(json.dumps(changed,sort_keys=True,separators=(',',':')),))
        elif mutation=='projection_sha':
            c.execute('UPDATE p1_n29_contracts SET projection_sha=?',('f'*64,))
        elif mutation=='signed_identity':
            row=c.execute('SELECT signing_body_json FROM p1_n29_contracts').fetchone()[0]
            body=json.loads(row);body['external_independent_custody']=True
            c.execute('UPDATE p1_n29_contracts SET signing_body_json=?',(json.dumps(body,sort_keys=True,separators=(',',':')),))
        elif mutation=='remove_contract':c.execute('DELETE FROM p1_n29_contracts')
        elif mutation=='drop_guard':c.execute('DROP TRIGGER p1_n29_require_source_contract')
        c.commit()
    with pytest.raises((ReviewFailure,AssertionError,ValueError,sqlite3.DatabaseError)):
        audit(path,root,anchor,activation,verify_n34=False)


def test_withdrawal_removes_derived_probe_and_factor_without_new_law(tmp_path):
    keys,root,j=make(tmp_path)
    try:
        case,_=j.journal.snapshot()
        assert case['derived_proposals'] and case['derived_proposals'][0]['raw_origin_id']=='raw-H-1-A'
        m,s=manual_source(j,keys,'H:1:A','WITHDRAW',None,'p1_remove_h1a')
        j.accept_source(m,s)
        case,tok=j.journal.snapshot();out=project_case(case,tok)
        assert case['derived_proposals']==[]
        h1=next(x for x in out['epochs'][1]['opportunities'] if x['opportunity_id']=='H:1:A')
        assert h1['status']=='UNAVAILABLE' and h1['raw_event_id'] is None
        assert not any(f['factor_id']=='N29:H:1' for f in out['factors'])
        assert len(out['epochs'])==2 and out['claim']=='SOFT_ONLY'
        assert j.verify_p1()['source_generations_checked']==1
    finally:j.close()


def test_transaction_exception_rolls_back_contract_and_source_and_governance(tmp_path,monkeypatch):
    keys,root,j=make(tmp_path)
    try:
        m,s=manual_source(j,keys,'H:0:A','CORRECT',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'),'p1_atomic_error')
        before=j.anchor()
        original=j._append
        def break_after_gov(kind,body):
            result=original(kind,body)
            if kind=='SOURCE':raise RuntimeError('INJECT_AFTER_GOVERNANCE_BEFORE_COMMIT')
            return result
        with monkeypatch.context() as mp:
            mp.setattr(j,'_append',break_after_gov)
            with pytest.raises(RuntimeError,match='INJECT_AFTER_GOVERNANCE'):
                j.accept_source(m,s)
        assert j.anchor()==before
        assert j.db.execute('SELECT COUNT(*) FROM p1_n29_contracts').fetchone()[0]==0
        assert j.db.execute('SELECT COUNT(*) FROM journal_events').fetchone()[0]==0
        assert j.db.execute('SELECT COUNT(*) FROM n31_governance_events').fetchone()[0]==0
        assert j.accept_source(m,s)['source_generation']==1
    finally:j.close()


@pytest.mark.skipif(sys.platform!='linux',reason='process-death test requires POSIX SQLite')
def test_real_process_death_before_source_commit_preserves_atomicity(tmp_path):
    keys,root,j=make(tmp_path)
    before=j.anchor();j.close()
    child='''
import os,sys
from pathlib import Path
from ffbbp.p1_n29_contract_bridge import P1N29GovernedJournal
from ffbbp.n33_broker_boundary import provision_keys,trust_root
from ffbbp import n29_variable_hgco as n29
from ffbbp.n32_trust_boundary import sign
p=Path(sys.argv[1]);keys=provision_keys(p/'keys');root=trust_root(keys)
j=P1N29GovernedJournal(p/'j.sqlite',root,keys.load('coordinator'))
_,tok=j.journal.snapshot()
m={'schema':'N31_SOURCE_EVENT_V1','source_id':'sourcea','model_sha256':n29.model_digest(),
 'event_id':'p1_child_dead','slot':'H:0:A','revision':tok['revisions']['H:0:A']+1,
 'action':'CORRECT','op':n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'),
 'physical_time':100.0,'expected_generation':tok['generation'],'expected_head':tok['head']}
original=j._append

def die_after_insert(kind,body):
    ret=original(kind,body)
    if kind=='SOURCE':os._exit(89)
    return ret
j._append=die_after_insert
j.accept_source(m,sign(keys.load('sourcea'),m))
'''
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parent.parent),
         'PYTHONDONTWRITEBYTECODE':'1'}
    r=subprocess.run([sys.executable,'-c',child,str(tmp_path)],env=env,capture_output=True,text=True,timeout=35)
    assert r.returncode==89,(r.stdout,r.stderr)
    j=P1N29GovernedJournal(tmp_path/'j.sqlite',root,keys.load('coordinator'),before)
    try:
        assert j.anchor()==before
        assert j.db.execute('SELECT COUNT(*) FROM journal_events').fetchone()[0]==0
        assert j.db.execute('SELECT COUNT(*) FROM p1_n29_contracts').fetchone()[0]==0
        assert j.db.execute('SELECT COUNT(*) FROM n31_governance_events').fetchone()[0]==0
        m,s=manual_source(j,keys,'H:0:A','CORRECT',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'),'p1_child_dead')
        assert j.accept_source(m,s)['source_generation']==1
    finally:j.close()



@pytest.mark.skipif(sys.platform!='linux' or os.geteuid()!=0,reason='privileged Linux namespace harness required')
def test_real_N33_worker_to_N34_commit_under_P1_contract(tmp_path):
    keys,root,j=make(tmp_path);activation=j.activation_p1()
    try:
        source_correct(j,keys,'H:0:A','p1_sandbox_h0',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
        create_grant(j,keys,'p1_sandbox_job')
        case,tok=j.journal.snapshot()
        worker,kernel=sandbox_compute(case,Path(__file__).resolve().parent.parent,keys._path('sourcea'))
        result=broker_commit(j,keys,'p1_sandbox_job',worker,kernel)
        assert result['receipt']['result']=='PASS_SCOPED_ONLY'
        assert result['receipt']['full_posterior_size']==26800
        anchor=j.anchor()
    finally:j.close()
    r=audit(tmp_path/'j.sqlite',root,anchor,activation)
    assert r['source_generations_checked']==1
    assert r['generations'][0]['factor_groups']>=1


def test_no_activation_migration_without_explicit_gate(tmp_path):
    keys=provision_keys(tmp_path/'keys');root=trust_root(keys)
    plain=N34GovernedJournal.initialize(tmp_path/'j.sqlite',baseline(),root,keys.load('coordinator'))
    plain.close()
    with pytest.raises(Refusal,match='NOT_ACTIVATED'):
        P1N29GovernedJournal(tmp_path/'j.sqlite',root,keys.load('coordinator'))
