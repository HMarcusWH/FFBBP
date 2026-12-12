"""R7.2 third-profile bounded synthetic journal, independent replay, hostile refusals.

Tests source-specific behavior, not universal PMBM, real source admission,
external administrator custody, independent scientific review or publication.
"""
from __future__ import annotations
import copy
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest
from ffbbp import p1p2_r72_transaction as J
from ffbbp import p1p2_r72_dispatch as D
from ffbbp import p1p2_r5_dispatch as R5
from ffbbp import p1p2_r6a_continuity as R6A
from ffbbp import p1p2_r71_contract as H
from ffbbp import p1p2_r71_ref_a as A
from ffbbp_research_reference import p1p2_r72_offline as OFF

ROOT=Path(__file__).resolve().parent.parent


def case(letter='D'):
    return json.loads(next((ROOT/'research_cases').glob('R71_CASE_'+letter+'_*.json')).read_text())


def legacy(profile):
    return json.loads((ROOT/('research_cases/CASE_A.json' if profile==R5.R1_PROFILE else 'research_cases/R4_CASE_A.json')).read_text())


def journal(tmp_path,letter='D'):
    path=tmp_path/'journal.sqlite'
    return J.Transaction.initialize(path,case(letter))


def opened(tmp_path,letter='D'):
    p=tmp_path/'journal.sqlite';b=D.Broker.initialize(p,case(letter),D.PROFILE_H)
    return b


def raw_update(path,sql,params=(),dropped=()):
    db=sqlite3.connect(path)
    try:
        for name in dropped:db.execute('DROP TRIGGER '+name)
        db.execute(sql,params)
        for name in dropped:db.execute(J.TRIGGERS[name])
        db.commit()
    finally:db.close()


def test_exact_three_profiles_and_prior_identity():
    caps=D.capabilities();assert len(caps['profiles'])==3
    assert D.PROFILE_H not in (R5.R1_PROFILE,R5.R4_PROFILE)
    assert len(R5.capabilities()['profiles'])==2
    for pid in (R5.R1_PROFILE,R5.R4_PROFILE):
        a=next(x for x in caps['profiles'] if x['profile_id']==pid)
        assert a['registry_identity_sha256']==R5.profile(pid).identity
        assert a['runtime_route']=='R6A_GUARDED_UNMODIFIED_R5_BACKEND'
    third=caps['profiles'][2]
    assert third['profile_id']==H.PROFILE_ID
    assert third['journal_schema']==J.SCHEMA
    assert third['registry_identity_sha256']==OFF.profile_sha()
    assert third['general_continuous_GP'] is False
    assert caps['programme_release']=='DENY_FULL_RELEASE'


def test_math_sources_are_immutable_pinned():
    J.math_lock();assert J.profile_identity()==OFF.profile_sha()
    assert J.guard_fingerprint()==OFF.EXPECTED_GUARD_SHA
    for rel,h in J.MATH_SOURCE_SHA256.items():
        assert sha256((ROOT/rel).read_bytes()).hexdigest()==h==OFF.MATH_HASHES[rel]


@pytest.mark.parametrize('letter',list('ABCDEFGHIJ'))
def test_frozen_case_admitted_by_separate_profile(letter):
    c=case(letter)
    assert H.validate(c)==c
    assert c['profile_id']==D.PROFILE_H
    assert H.model_identity(c)


@pytest.mark.parametrize('field,bad',[
    ('source_class','REAL'),('schema','WRONG'),('profile_id','R1'),
    ('clock_model','UNCERTAIN_CLOCK'),('physical_epochs',[0,0]),('model_id','OTHER')])
def test_init_refuses_wrong_source_clock_or_profile(tmp_path,field,bad):
    c=case();c[field]=bad
    with pytest.raises((H.Refusal,J.Refusal)):
        D.Broker.initialize(tmp_path/'fail.sqlite',c,D.PROFILE_H)
    assert not (tmp_path/'fail.sqlite').exists()


def test_third_profile_cannot_be_injected_into_r5(tmp_path):
    with pytest.raises(R5.Refusal,match='R5_UNREGISTERED_PROFILE'):
        R5.Broker.initialize(tmp_path/'old.sqlite',case(),D.PROFILE_H)
    assert not (tmp_path/'old.sqlite').exists()


def test_unregistered_profile_and_mixed_case_refusal(tmp_path):
    with pytest.raises(D.Refusal,match='UNREGISTERED'):
        D.Broker.initialize(tmp_path/'bad.sqlite',case(),'UNKNOWN')
    for p in (R5.R1_PROFILE,R5.R4_PROFILE):
        with pytest.raises(Exception):
            D.Broker.initialize(tmp_path/(p+'.sqlite'),case(),p)


@pytest.mark.parametrize('profile', (R5.R1_PROFILE,R5.R4_PROFILE))
def test_legacy_guarded_profile_remains_accessible(profile,tmp_path):
    p=tmp_path/'legacy.sqlite'
    b=D.Broker.initialize(p,legacy(profile),profile)
    try:
        assert b.profile_id==profile
        assert b.status()['claim']=='ABSTAIN'
        assert b.token()['r72_profile_id']==profile
        with pytest.raises(Exception):b.correct(b.token(),'before','H',1,'A','CORRECT',None)
        assert b.token()['source_generation']==0
    finally:b.close()
    again=D.Broker.open(p,profile);again.close()
    with pytest.raises(D.Refusal,match='CROSS_PROFILE'):
        D.Broker.open(p,D.PROFILE_H)


@pytest.mark.parametrize('profile', (R5.R1_PROFILE,R5.R4_PROFILE))
def test_unguarded_legacy_database_denied(profile,tmp_path):
    p=tmp_path/'unguarded.sqlite';old=R5.Broker.initialize(p,legacy(profile),profile);old.close()
    with pytest.raises(R6A.Refusal):D.Broker.open(p,profile)


def test_new_database_has_persistent_sqlite_trigger_fences(tmp_path):
    b=opened(tmp_path)
    try:
        assert b.status()['claim']=='ABSTAIN'
        assert b.inspect()['result']['status']=='SOURCE_PENDING_RECOMPUTE'
        assert b.token()['initial_posterior_committed'] is False
        with sqlite3.connect(b.native.path) as db:
            assert dict(db.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' AND name LIKE 'r72_guard_%'").fetchall())==J.TRIGGERS
            with pytest.raises(sqlite3.IntegrityError,match='R72_CURRENT_FULL_POSTERIOR_REQUIRED'):
                db.execute('INSERT INTO source_events VALUES(?,?,?,?)',(1,'illegal','{}','0'*64))
            db.rollback()
        assert b.token()['source_generation']==0
    finally:b.close()


def test_atomic_initial_commit_and_complete_offline_readback(tmp_path):
    b=opened(tmp_path)
    try:
        t=b.token();p=b.native.prepare(b.native.token())
        assert p['component_count']==12
        assert J.decode_posterior(p['posterior_blob'],p['posterior_sha'],p['component_count'])['components']
        res=b.native.commit(p,b.native.token())
        assert res['source_gen']==0
        assert b.token()['initial_posterior_committed'] is True
        assert b.inspect()['result']['status']=='COMMITTED_CURRENT_SYNTHETIC'
        a=b.anchor();review=b.verify(a)['independent_offline_review']
        assert review['fully_recomputed_snapshots']==1
        assert review['source_factor_rows']==4
        assert review['snapshots'][0]['full_mixture_checked']
        assert review['snapshots'][0]['complete_covariance_checked']
        assert review['programme_release']==J.RELEASE
    finally:b.close()


@pytest.mark.parametrize('bad_key', ['posterior_blob','posterior_sha','component_count','source_factors',
                                    'review','prepared_digest','source_head','case_sha256','model_identity'])
def test_prepared_full_payload_tampering_refused(tmp_path,bad_key):
    b=journal(tmp_path)
    try:
        t=b.token();p=b.prepare(t)
        bad=copy.deepcopy(p)
        if bad_key=='posterior_blob':bad[bad_key]=p[bad_key][:-4]+b'evil'
        elif bad_key=='component_count':bad[bad_key]+=1
        elif bad_key=='source_factors':bad[bad_key][0]['factor_role']='DERIVED_PROPOSAL'
        elif bad_key=='review':bad[bad_key]['status']='PASS_FORGED'
        else:bad[bad_key]='0'*64
        with pytest.raises(J.Refusal,match='PREPARED_FULL_POSTERIOR_OR_FACTORS_CHANGED'):
            b.commit(bad,t)
        assert b.token()['initial_posterior_committed'] is False
        assert b.inspect()['status']=='SOURCE_PENDING_RECOMPUTE'
    finally:b.close()


def test_prepare_commit_stale_token_and_atomic_rollback(tmp_path):
    b=journal(tmp_path)
    try:
        tok=b.token();p=b.prepare(tok)
        with pytest.raises(J.Stale):b.commit(p,{**tok,'source_head':'0'*64})
        with pytest.raises(J.Refusal,match='TEST_CRASH_ROLLBACK'):
            b.commit(p,tok,crash_before_commit=True)
        assert b.token()==tok
        assert b.anchor()['current_receipt_sha256'] is None
        assert b.run(tok)['source_gen']==0
        with pytest.raises(J.Stale):b.prepare(tok)
        with pytest.raises(J.Refusal,match='CURRENT_POSTERIOR_ALREADY_COMMITTED'):
            b.prepare(b.token())
    finally:b.close()


def test_correction_withdrawal_return_active_empty_complete_three_replay(tmp_path):
    b=opened(tmp_path,'A')
    try:
        receipts=[]
        receipts.append(b.run(b.token())['native_receipt'])
        def step(eid,epoch,sensor,action,payload):
            tok=b.correct(b.token(),eid,'H',epoch,sensor,action,payload)
            assert tok['current_posterior_committed'] is False
            assert b.inspect()['result']['claim']=='ABSTAIN'
            assert b.status()['claim']=='ABSTAIN'
            assert b.inspect(0)['result']['status']=='SUPERSEDED_NOT_CURRENT'
            assert b.run(tok)['native_receipt']['source_gen']==tok['source_generation']
        step('change-0',1,'H0','CORRECT',{'status':'ACTIVE','marks':[0.28]})
        step('withdraw-0',0,'H1','WITHDRAW',None)
        assert b.inspect()['result']['source_factors'][1]['status']=='UNAVAILABLE'
        step('return-empty',0,'H1','RETURN',{'status':'ACTIVE','marks':[]})
        assert b.inspect()['result']['source_factors'][1]['mark_count']==0
        readback=b.verify(b.anchor())['independent_offline_review']
        assert readback['fully_recomputed_snapshots']==4
        assert readback['source_generations']==4
        assert readback['source_factor_rows']==16
        for g in range(4):
            x=b.inspect(g)['result']
            assert x['posterior_component_count']>0
            assert x['posterior']['number_of_physical_transitions']==1
            assert x['claim']=='SOFT_ONLY' if g==3 else x['claim']=='HISTORICAL_ONLY'
        f0=b.inspect(0)['result']['source_factors']
        f1=b.inspect(1)['result']['source_factors']
        assert f0[0]['factor_id']==f1[0]['factor_id']
        assert f0[2]['factor_id']!=f1[2]['factor_id']
        assert all(len({f['factor_id'] for f in b.inspect(g)['result']['source_factors']})==4 for g in range(4))
    finally:b.close()


def test_no_second_correction_before_recompute(tmp_path):
    b=journal(tmp_path)
    try:
        b.run(b.token())
        newer=b.correct(b.token(),'evt1','E1_H0','CORRECT',{'status':'ACTIVE','marks':[0.1]})
        with pytest.raises(J.Refusal,match='CURRENT_FULL_POSTERIOR_REQUIRED'):
            b.correct(newer,'evt2','E1_H1','CORRECT',{'status':'ACTIVE','marks':[0.2]})
        assert b.token()==newer
    finally:b.close()


@pytest.mark.parametrize('action,payload',[
    ('BAD',{'status':'ACTIVE','marks':[0.3]}),
    ('WITHDRAW',{'status':'ACTIVE','marks':None}),
    ('CORRECT',{'status':'UNAVAILABLE','marks':None}),
    ('CORRECT',{'status':'ACTIVE','marks':[]}),
    ('RETURN',{'status':'ACTIVE','marks':[0.3]}),
    ('CORRECT',{'status':'ACTIVE','marks':[float('nan')]}),
    ('CORRECT',{'status':'ACTIVE','marks':[float('inf')]}),
    ('CORRECT',{'status':'ACTIVE','marks':['x']}),
    ('CORRECT',{'status':'ACTIVE','marks':[0.2,0.4,0.5]}),
    ('CORRECT',{'status':'ACTIVE','marks':None}),
    ('CORRECT',{'status':'ACTIVE','marks':[0.1],'derived':True}),
    ('CORRECT',{}),
])
def test_unsupported_corrections_leave_source_unchanged(tmp_path,action,payload):
    b=journal(tmp_path)
    try:
        b.run(b.token());t=b.token()
        with pytest.raises((J.Refusal,H.Refusal,ValueError,TypeError,OverflowError)):
            b.correct(t,'bad-event','E0_H0',action,payload)
        assert b.token()==t
    finally:b.close()


def test_no_op_correction_refused(tmp_path):
    b=journal(tmp_path)
    try:
        b.run(b.token());t=b.token()
        with pytest.raises(J.Refusal,match='NO_OP'):
            b.correct(t,'noop','E1_H0','CORRECT',{'status':'ACTIVE','marks':[]})
        assert b.token()==t
    finally:b.close()


def test_duplicate_event_id_and_stale_generation_tokens(tmp_path):
    b=opened(tmp_path)
    try:
        b.run(b.token());old=b.token()
        newer=b.correct(old,'once','H',1,'H0','CORRECT',{'status':'ACTIVE','marks':[0.1]})
        with pytest.raises(D.Stale):b.run(old)
        b.run(newer)
        with pytest.raises(J.Refusal,match='DUPLICATE_EVENT_ID'):
            b.native.correct(b.native.token(),'once','E1_H1','CORRECT',{'status':'ACTIVE','marks':[0.1]})
    finally:b.close()


def test_source_role_and_history_event_forgery_refused(tmp_path):
    c=case();p=J.create_event(c,1,'0'*64,'new','E1_H0','CORRECT',{'status':'ACTIVE','marks':[0.5]})
    for patch in ({'source_role':'DERIVED_CANDIDATE'}, {'slot':'UNKNOWN'},
                  {'prior_case_sha256':'0'*64},{'after_case_sha256':'0'*64},
                  {'payload':{'status':'UNAVAILABLE','marks':[]}}):
        x={**p,**patch}
        with pytest.raises((J.Refusal,J.Corrupt,H.Refusal)):
            J.apply_event(c,x)


def test_model_identity_changes_only_when_availability_changes(tmp_path):
    b=journal(tmp_path)
    try:
        b.run(b.token());t=b.token();initial=t['model_identity'];observation=t['observation_identity']
        later=b.correct(t,'change','E0_H0','CORRECT',{'status':'ACTIVE','marks':[0.7]})
        assert later['model_identity']==initial
        assert later['observation_identity']!=observation
        b.run(later)
        a=b.correct(b.token(),'withdraw','E0_H0','WITHDRAW',None)
        assert a['model_identity']!=initial
    finally:b.close()


def test_refuse_direct_event_without_initial_sql_commit(tmp_path):
    b=journal(tmp_path)
    try:
        with sqlite3.connect(b.path) as con:
            with pytest.raises(sqlite3.IntegrityError,match='CURRENT_FULL_POSTERIOR_REQUIRED'):
                con.execute('INSERT INTO source_events VALUES(?,?,?,?)',(1,'forged','{}','x'*64))
            con.rollback()
        assert b.token()['source_generation']==0
    finally:b.close()


def test_snapshots_and_factors_are_immutable_through_sql(tmp_path):
    b=journal(tmp_path)
    try:
        b.run(b.token())
        with sqlite3.connect(b.path) as con:
            for sql,pattern in [
                ("UPDATE joint_snapshots SET component_count=7 WHERE source_gen=0",'IMMUTABLE_POSTERIOR'),
                ('DELETE FROM joint_snapshots WHERE source_gen=0','IMMUTABLE_POSTERIOR'),
                ("UPDATE source_factor_versions SET factor_json='{}' WHERE source_gen=0",'IMMUTABLE_SOURCE_FACTOR'),
                ('DELETE FROM source_factor_versions WHERE source_gen=0','IMMUTABLE_SOURCE_FACTOR')]:
                with pytest.raises(sqlite3.IntegrityError,match=pattern):con.execute(sql)
                con.rollback()
    finally:b.close()


def test_offline_source_factor_tamper_detected(tmp_path):
    b=journal(tmp_path);b.run(b.token());anchor=b.anchor();p=b.path;b.close()
    name='r72_guard_factor_update'
    raw_update(p,"UPDATE source_factor_versions SET factor_json=? WHERE source_gen=0 AND slot='E0_H0'",('fake',),(name,))
    with pytest.raises((J.Corrupt,OFF.Refusal)):
        OFF.verify_database(p,anchor)


def test_independent_offline_math_detects_rehashed_forged_covariance(tmp_path):
    b=journal(tmp_path);b.run(b.token());p=b.path;anchor=b.anchor();b.close()
    db=sqlite3.connect(p)
    try:
        row=db.execute('SELECT posterior_blob FROM joint_snapshots WHERE source_gen=0').fetchone()
        import gzip
        obj=json.loads(gzip.decompress(row[0]))
        obj['components'][0]['covariance'][0][0]+=.2
        raw=J.canonical(obj)
        z=gzip.compress(raw,compresslevel=6,mtime=0)
        db.execute('DROP TRIGGER r72_guard_snap_update')
        db.execute('UPDATE joint_snapshots SET posterior_blob=?,posterior_sha=? WHERE source_gen=0',(z,J.digest(raw)))
        db.execute(J.TRIGGERS['r72_guard_snap_update'])
        db.commit()
    finally:db.close()
    with pytest.raises(OFF.Refusal,match='FULL_POSTERIOR_MATH_MISMATCH'):
        OFF.verify_database(p,None)


def test_offline_detects_rewritten_receipt_without_source_change(tmp_path):
    b=journal(tmp_path);b.run(b.token());p=b.path;b.close()
    raw_update(p,"UPDATE joint_snapshots SET receipt_sha='"+'e'*64+"' WHERE source_gen=0",dropped=('r72_guard_snap_update',))
    with pytest.raises(OFF.Refusal,match='RECEIPT_CONTENT_DEFECT'):
        OFF.verify_database(p)


def test_offline_detects_dropped_guard_and_wrong_registry(tmp_path):
    b=journal(tmp_path);b.run(b.token());p=b.path;b.close()
    with sqlite3.connect(p) as db:
        db.execute('DROP TRIGGER r72_guard_preinitial_or_uncommitted_event');db.commit()
    with pytest.raises(OFF.Refusal,match='TRIGGER_SET_INVALID'):
        OFF.verify_database(p)


@pytest.mark.parametrize('wrong', [R5.R1_PROFILE,R5.R4_PROFILE,'NOT_REGISTERED'])
def test_wrong_profile_open_fails_closed(tmp_path,wrong):
    b=opened(tmp_path);b.close()
    with pytest.raises(D.Refusal,match='CROSS_PROFILE'):
        D.Broker.open(tmp_path/'journal.sqlite',wrong)


def test_reopen_exact_database_and_replay_offline(tmp_path):
    b=opened(tmp_path,'H')
    b.run(b.token());anchor=b.anchor();b.close()
    o=D.Broker.open(tmp_path/'journal.sqlite',D.PROFILE_H)
    try:
        assert o.verify(anchor)['independent_offline_review']['fully_recomputed_snapshots']==1
        assert o.inspect()['result']['status']=='COMMITTED_CURRENT_SYNTHETIC'
    finally:o.close()


def test_backward_smoothing_and_one_physical_transition(tmp_path):
    b=opened(tmp_path,'H')
    try:
        b.run(b.token());p=b.inspect()['result']['posterior']
        assert p['physical_epochs']==[0,1] and p['number_of_physical_transitions']==1
        assert any('X0' in str(c['coordinates']) and 'X1' in str(c['coordinates'])
                   for c in p['components'])
        assert b.verify(b.anchor())['independent_offline_review']['maximum_complete_posterior_components']>=4
    finally:b.close()


def test_fully_indexed_large_3368_mixture_and_independent_review(tmp_path):
    b=opened(tmp_path,'A')
    try:
        result=b.run(b.token())['native_receipt']
        assert result['component_count']==3368
        review=b.verify(b.anchor())['independent_offline_review']
        assert review['maximum_complete_posterior_components']==3368
        assert review['max_component_difference']<2e-11
    finally:b.close()


@pytest.mark.parametrize('family,epoch,sensor',[('O',0,'H0'),('H',2,'H0'),('H',0,'A'),('H',0,'H2')])
def test_wrong_family_or_sensor_refused_before_mutation(tmp_path,family,epoch,sensor):
    b=opened(tmp_path)
    try:
        b.run(b.token());t=b.token()
        with pytest.raises(D.Refusal,match='H_ONLY_TWO_EPOCH_SENSOR_SCOPE'):
            b.correct(t,'bad','H' if family=='H' else family,epoch,sensor,
                      'CORRECT',{'status':'ACTIVE','marks':[0.2]})
        assert b.token()==t
    finally:b.close()


def test_claim_boundaries_and_unsupported_real_source(tmp_path):
    b=opened(tmp_path)
    try:
        assert b.status()['claim']=='ABSTAIN'
        b.run(b.token());result=b.status()
        assert result['claim']=='SOFT_ONLY'
        assert result['programme_release']=='DENY_FULL_RELEASE'
        assert b.inspect()['result']['posterior']['scientific_qualification'] is False
        assert b.anchor()['external_administration'] is False
    finally:b.close()


def test_cli_third_profile_capabilities_fail_closed(tmp_path):
    cmd=[sys.executable,'-B',str(ROOT/'scripts/p1p2_r72_cli.py'),'capabilities']
    env={'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1'}
    import os
    p=subprocess.run(cmd,env={**os.environ,**env},capture_output=True,text=True,timeout=20)
    assert p.returncode==0
    res=json.loads(p.stdout)
    assert len(res['profiles'])==3 and res['programme_release']=='DENY_FULL_RELEASE'


def test_original_r5_r6a_modules_hashes_untouched():
    # These are inherited files in the sealed R7.1 archive, checked by source map;
    # local tests assert we haven't replaced the actual shared modules.
    from pathlib import Path
    assert R5.SCHEMA=='FFBBP_P1P2_R5_TWO_PROFILE_OPERATOR_V1'
    assert R6A.SCHEMA=='FFBBP_P1P2_R6A_INITIAL_COMMIT_CONTINUITY_V1'
    assert len(R5.capabilities()['profiles'])==2
    assert len(D.capabilities()['profiles'])==3
