"""R7.5 source-specific fourth-profile integration and refusal verification.

Source/algorithmic independence is bounded; no independent custodian, real
measurement, operational action, or full release qualification follows.
"""
from __future__ import annotations
import copy
from hashlib import sha256
import json
import math
from pathlib import Path
import sqlite3

import pytest
import numpy as np
from ffbbp import p1p2_r75_transaction as J
from ffbbp import p1p2_r75_dispatch as D
from ffbbp import p1p2_r72_dispatch as D72
from ffbbp import p1p2_r5_dispatch as R5
from ffbbp import p1p2_r74_contract as C
from ffbbp import p1p2_r74_ref_a as A
from ffbbp_research_reference import p1p2_r74_oracle_b as B
from ffbbp_research_reference import p1p2_r75_offline as OFF

ROOT=Path(__file__).parent.parent


def case(letter='D'):
    return json.loads(next((ROOT/'research_cases').glob('R74_CASE_'+letter+'_*.json')).read_text())


def old_case(profile):
    if profile==R5.R1_PROFILE:
        path=ROOT/'research_cases/CASE_A.json'
    elif profile==R5.R4_PROFILE:
        path=ROOT/'research_cases/R4_CASE_A.json'
    else:
        path=ROOT/'research_cases/R71_CASE_D_ALL_ACTIVE_EMPTY.json'
    return json.loads(path.read_text())


def start(tmp_path,letter='D',use_facade=False):
    p=tmp_path/'r75.sqlite'
    if use_facade:
        return D.Broker.initialize(p,case(letter),D.PROFILE_H)
    return J.Transaction.initialize(p,case(letter))


def change(path,sql,args=(),drop=None):
    with sqlite3.connect(path) as db:
        if drop:
            db.execute('DROP TRIGGER '+drop)
        db.execute(sql,args)
        db.commit()


def test_registry_exactly_four_distinct_profile_identities():
    caps=D.capabilities();old=D72.capabilities()
    assert caps['schema']==D.SCHEMA
    assert len(caps['profiles'])==4
    assert caps['profiles'][:3]==old['profiles']
    assert len({x['profile_id'] for x in caps['profiles']})==4
    assert caps['profiles'][3]['profile_id']==C.PROFILE_ID
    assert caps['profiles'][3]['registry_identity_sha256']==J.profile_identity()
    assert caps['profiles'][3]['journal_schema']==J.SCHEMA
    assert caps['profiles'][3]['continuous_dynamic_gaussian_field'] is True
    assert caps['profiles'][3]['common_nuisance_and_correlated_sensor_residuals'] is True
    assert caps['cross_profile_fusion'] is False
    assert caps['operational_authorization'] is False
    assert caps['programme_release']=='DENY_FULL_RELEASE'


def test_source_sha_math_lock_independent():
    J.math_lock()
    assert J.profile_identity()==OFF.profile_sha()
    assert J.guard_fingerprint()==OFF.EXPECTED_GUARD_SHA
    for rel,h in J.MATH_SOURCE_SHA256.items():
        assert sha256((ROOT/rel).read_bytes()).hexdigest()==h==OFF.MATH_HASHES[rel]


@pytest.mark.parametrize('letter',list('ABCDEFGHIJ'))
def test_valid_r74_profiles_source_identified(letter):
    c=case(letter)
    assert C.validate(c)==c
    assert C.model_identity(c)
    assert C.observation_identity(c)
    assert c['profile_id']==D.PROFILE_H


@pytest.mark.parametrize('field,value', [
    ('source_class','REAL'),('schema','R71'),('profile_id','R1'),
    ('model_id','OTHER'),('clock_model','UNCERTAIN_SENSOR_TIMES'),
    ('physical_epochs',[0,0]),('sensor_residual',None),('field',None)
])
def test_new_profile_invalid_source_refused_before_sqlite(tmp_path,field,value):
    c=case();c[field]=value
    with pytest.raises((C.Refusal,J.Refusal,TypeError)):
        D.Broker.initialize(tmp_path/'no.sqlite',c,D.PROFILE_H)
    assert not (tmp_path/'no.sqlite').exists()


@pytest.mark.parametrize('bad', ['UNKNOWN',C.PROFILE_ID+'suffix',None,''])
def test_unknown_profile_refused(tmp_path,bad):
    with pytest.raises(D.Refusal):
        D.Broker.initialize(tmp_path/'never.sqlite',case(),bad)
    assert not (tmp_path/'never.sqlite').exists()


@pytest.mark.parametrize('profile',[R5.R1_PROFILE,R5.R4_PROFILE,D72.PROFILE_H])
def test_prior_profiles_still_owned_by_original_journals(tmp_path,profile):
    p=tmp_path/'old.sqlite';b=D.Broker.initialize(p,old_case(profile),profile)
    try:
        assert b.profile_id==profile
        assert b.status()['claim']=='ABSTAIN'
        assert b.token()['r75_profile_id']==profile
        assert b.journal_schema!=J.SCHEMA
        assert b.anchor()['programme_release']=='DENY_FULL_RELEASE'
    finally:b.close()
    b=D.Broker.open(p,profile)
    try:assert b.profile_id==profile
    finally:b.close()
    with pytest.raises(D.Refusal,match='CROSS_PROFILE'):
        D.Broker.open(p,D.PROFILE_H)


def test_r74_refused_by_frozen_r72_and_r5(tmp_path):
    c=case()
    with pytest.raises(Exception):D72.Broker.initialize(tmp_path/'old.sqlite',c,D72.PROFILE_H)
    with pytest.raises(Exception):R5.Broker.initialize(tmp_path/'older.sqlite',c,C.PROFILE_ID)
    assert not (tmp_path/'old.sqlite').exists()
    assert not (tmp_path/'older.sqlite').exists()


def test_initial_source_has_no_unearned_posterior(tmp_path):
    b=start(tmp_path,use_facade=True)
    try:
        assert b.token()['initial_posterior_committed'] is False
        assert b.status()['claim']=='ABSTAIN'
        assert b.inspect()['result']['status']=='SOURCE_PENDING_RECOMPUTE'
        assert b.inspect()['result']['posterior'] is None
        assert b.status()['native_status']['source_factor_count']==4
        assert b.anchor()['current_receipt_sha256'] is None
        with pytest.raises(J.Refusal):b.native.correct(b.native.token(),'before','E0_H0','CORRECT',{'status':'ACTIVE','marks':[0.1]})
    finally:b.close()


def test_sqlite_guards_prevent_preinitial_event_and_mutation(tmp_path):
    b=start(tmp_path)
    try:
        with sqlite3.connect(b.path) as db:
            assert dict(db.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' AND name LIKE 'r75_guard_%'"))==J.TRIGGERS
            with pytest.raises(sqlite3.IntegrityError,match='CURRENT_FULL_POSTERIOR_REQUIRED'):
                db.execute('INSERT INTO source_events VALUES (?,?,?,?)',(1,'fake','{}','0'*64))
            db.rollback()
        assert b.token()['source_generation']==0
    finally:b.close()


def test_first_full_commit_and_offline_complete_covariance(tmp_path):
    b=start(tmp_path,use_facade=True)
    try:
        prepared=b.native.prepare(b.native.token())
        assert prepared['component_count']==3
        p=J.decode_posterior(prepared['posterior_blob'],prepared['posterior_sha'],prepared['component_count'])
        assert p['common_coordinates']==['F0','F1','Z','B0','B1']
        assert np.array(p['common_posterior_covariance']).shape==(5,5)
        receipt=b.native.commit(prepared,b.native.token())
        assert receipt['source_gen']==0
        assert b.inspect()['result']['status']=='COMMITTED_CURRENT_SYNTHETIC'
        audit=b.verify(b.anchor())['independent_offline_review']
        assert audit['fully_recomputed_snapshots']==1
        assert audit['source_factor_rows']==4
        assert audit['snapshots'][0]['full_mixture_checked'] is True
        assert audit['snapshots'][0]['complete_covariance_checked'] is True
        assert audit['programme_release']==J.RELEASE
    finally:b.close()


@pytest.mark.parametrize('key',['posterior_blob','posterior_sha','component_count','source_factors',
                                 'review','prepared_digest','source_head','case_sha256','model_identity'])
def test_prepared_payload_tamper_refused_atomically(tmp_path,key):
    b=start(tmp_path)
    try:
        token=b.token();prepared=b.prepare(token);bad=copy.deepcopy(prepared)
        if key=='posterior_blob':bad[key]=bad[key][:-2]+b'no'
        elif key=='component_count':bad[key]+=1
        elif key=='source_factors':bad[key][0]['factor_role']='FAKE_DERIVED'
        elif key=='review':bad[key]['maximum_component_errors']['common_full_covariance']=100
        else:bad[key]='0'*64
        with pytest.raises(J.Refusal,match='PREPARED_FULL_POSTERIOR_OR_FACTORS_CHANGED'):
            b.commit(bad,token)
        assert b.token()['initial_posterior_committed'] is False
    finally:b.close()


def test_stale_and_atomic_crash_rollback(tmp_path):
    b=start(tmp_path)
    try:
        old=b.token();p=b.prepare(old)
        with pytest.raises(J.Stale):b.commit(p,{**old,'source_head':'0'*64})
        with pytest.raises(J.Refusal,match='TEST_CRASH_ROLLBACK'):
            b.commit(p,old,crash_before_commit=True)
        assert b.token()==old
        b.run(old)
        with pytest.raises(J.Stale):b.prepare(old)
        with pytest.raises(J.Refusal,match='CURRENT_POSTERIOR_ALREADY_COMMITTED'):
            b.prepare(b.token())
    finally:b.close()


def test_correction_withdrawal_return_and_complete_offline_replay(tmp_path):
    b=start(tmp_path,'A',use_facade=True)
    try:
        counts=[]
        counts.append(b.run(b.token())['native_receipt']['component_count'])
        events=[('correction',1,'H0','CORRECT',{'status':'ACTIVE','marks':[0.28]}),
                ('withdrawal',0,'H1','WITHDRAW',None),
                ('return-empty',0,'H1','RETURN',{'status':'ACTIVE','marks':[]})]
        for idx,(eid,epoch,sensor,action,payload) in enumerate(events,1):
            token=b.correct(b.token(),eid,'H',epoch,sensor,action,payload)
            assert token['source_generation']==idx
            assert token['current_posterior_committed'] is False
            assert b.status()['claim']=='ABSTAIN'
            assert b.inspect()['result']['status']=='SOURCE_PENDING_RECOMPUTE'
            assert b.inspect(0)['result']['status']=='SUPERSEDED_NOT_CURRENT'
            counts.append(b.run(token)['native_receipt']['component_count'])
        assert counts==[842,842,172,172]
        assert b.inspect()['result']['source_factors'][1]['mark_count']==0
        audit=b.verify(b.anchor())['independent_offline_review']
        assert audit['fully_recomputed_snapshots']==4
        assert audit['source_factor_rows']==16
        assert audit['maximum_complete_posterior_components']==842
        assert audit['max_component_difference']<J.NUMERIC_TOL
        assert all(x['complete_covariance_checked'] for x in audit['snapshots'])
    finally:b.close()


@pytest.mark.parametrize('family,epoch,sensor', [('O',1,'H0'),('H',3,'H0'),('H',0,'Bad'),('H',True,'H1')])
def test_cross_family_or_unsupported_clock_refuses(tmp_path,family,epoch,sensor):
    b=start(tmp_path,use_facade=True)
    try:
        b.run(b.token());old=b.token()
        with pytest.raises(D.Refusal,match='SCOPE'):
            b.correct(old,'invalid',family,epoch,sensor,'CORRECT',{'status':'ACTIVE','marks':[0.1]})
        assert b.token()==old
    finally:b.close()


@pytest.mark.parametrize('action,payload,slot', [
    ('WITHDRAW',{'status':'UNAVAILABLE','marks':None},'E0_H0'),
    ('CORRECT',{'status':'UNAVAILABLE','marks':None},'E0_H0'),
    ('RETURN',{'status':'ACTIVE','marks':[0.12]},'E0_H0'),
    ('CORRECT',{'status':'ACTIVE','marks':[0.08]},'E0_H0'),
    ('CORRECT',{'status':'ACTIVE','marks':[200]},'E0_H0'),
    ('CORRECT',{'status':'ACTIVE','marks':[float('nan')]},'E0_H0'),
    ('CORRECT',{'status':'ACTIVE','marks':[0.1],'oracle_truth':True},'E0_H0'),
])
def test_illegal_source_event_payload_refused(tmp_path,action,payload,slot):
    b=start(tmp_path,'A')
    try:
        b.run(b.token());old=b.token()
        with pytest.raises((J.Refusal,C.Refusal,ValueError,TypeError)):
            b.correct(old,'bad',slot,action,payload)
        assert b.token()==old
    finally:b.close()


@pytest.mark.parametrize('event_id', ['space id','','A'*101,'../evil','é','\n'])
def test_invalid_event_ids_fail_closed(tmp_path,event_id):
    b=start(tmp_path)
    try:
        b.run(b.token());old=b.token()
        with pytest.raises(J.Refusal):
            b.correct(old,event_id,'E0_H0','CORRECT',{'status':'ACTIVE','marks':[.3]})
        assert b.token()==old
    finally:b.close()


def test_duplicate_event_id_and_uncommitted_followup_refused(tmp_path):
    b=start(tmp_path)
    try:
        b.run(b.token())
        old=b.token();pending=b.correct(old,'once','E0_H0','CORRECT',{'status':'ACTIVE','marks':[0.32]})
        with pytest.raises(J.Refusal):b.correct(pending,'twice','E1_H0','WITHDRAW',None)
        with pytest.raises(J.Stale):b.run(old)
        b.run(pending)
        with pytest.raises(J.Refusal):
            b.correct(b.token(),'once','E1_H0','CORRECT',{'status':'ACTIVE','marks':[0.14]})
    finally:b.close()


def test_case_source_not_model_can_be_corrected_without_field_refit(tmp_path):
    b=start(tmp_path,'A')
    try:
        b.run(b.token());g0=b.inspect(0)
        old_model=g0['posterior']['model_identity']
        token=b.correct(b.token(),'new-mark','E1_H0','CORRECT',{'status':'ACTIVE','marks':[.31]})
        b.run(token);g1=b.inspect(1)
        assert g1['posterior']['model_identity']==old_model
        assert g1['posterior']['observation_identity']!=g0['posterior']['observation_identity']
        assert g1['source_factors'][0]['factor_id']==g0['source_factors'][0]['factor_id']
        assert g1['source_factors'][2]['factor_id']!=g0['source_factors'][2]['factor_id']
        assert b.inspect(0)['status']=='SUPERSEDED_NOT_CURRENT'
        assert b.inspect()['status']=='COMMITTED_CURRENT_SYNTHETIC'
    finally:b.close()


def test_source_factor_insertion_immutability_after_commit(tmp_path):
    b=start(tmp_path)
    try:
        b.run(b.token())
        with sqlite3.connect(b.path) as db:
            for table,update in (
                ('joint_snapshots','UPDATE joint_snapshots SET component_count=99 WHERE source_gen=0'),
                ('source_factor_versions',"UPDATE source_factor_versions SET factor_json='{}' WHERE source_gen=0"),
                ('journal_identity',"UPDATE journal_identity SET profile_sha='0' WHERE id=1")
            ):
                if table=='journal_identity':
                    db.execute(update);db.commit()
                    with pytest.raises(J.Corrupt):J.state(b.db)
                    break
                with pytest.raises(sqlite3.IntegrityError):db.execute(update)
                db.rollback()
    finally:b.close()


def test_independent_offline_rejects_tampered_gaussian_even_if_hash_recomputed(tmp_path):
    b=start(tmp_path)
    try:
        b.run(b.token());base=b.verify(b.anchor())
        row=b.db.execute('SELECT posterior_blob,posterior_sha,component_count FROM joint_snapshots WHERE source_gen=0').fetchone()
        p=J.decode_posterior(*row);p['components'][0]['covariance'][0][1]+=.25
        z,sha,n=J.serialize_posterior(p)
        with sqlite3.connect(b.path) as db:
            db.execute('DROP TRIGGER r75_guard_snap_update')
            db.execute('UPDATE joint_snapshots SET posterior_blob=?, posterior_sha=? WHERE source_gen=0',(z,sha))
            db.commit()
        with pytest.raises((OFF.Refusal,J.Corrupt)):
            b.verify(b.anchor())
    finally:b.close()


def test_old_profile_db_rejected_as_new_without_writes(tmp_path):
    p=tmp_path/'legacy.sqlite'
    b=D.Broker.initialize(p,old_case(D72.PROFILE_H),D72.PROFILE_H);b.close()
    with pytest.raises(D.Refusal,match='CROSS_PROFILE'):
        D.Broker.open(p,D.PROFILE_H)
    reopened=D.Broker.open(p,D72.PROFILE_H)
    try:assert reopened.status()['claim']=='ABSTAIN'
    finally:reopened.close()


def test_cross_profile_forged_token_and_anchor_refused(tmp_path):
    b=start(tmp_path,use_facade=True)
    try:
        token=b.token()
        with pytest.raises(D.Stale):b.run({**token,'r75_profile_id':D72.PROFILE_H})
        with pytest.raises(D.Stale):b.run({**token,'r75_registry_identity_sha256':'0'*64})
        b.run(token)
        with pytest.raises(D.Refusal):b.verify({**b.anchor(),'r75_profile_id':D72.PROFILE_H})
        with pytest.raises(OFF.Refusal):b.native.verify({**b.native.anchor(),'case_sha256':'0'*64})
    finally:b.close()


def test_reopen_and_separately_recomputed_current_and_superseded(tmp_path):
    b=start(tmp_path)
    try:
        b.run(b.token());t=b.correct(b.token(),'mark','E1_H0','CORRECT',{'status':'ACTIVE','marks':[.22]})
        assert b.inspect(0)['claim']=='HISTORICAL_ONLY'
    finally:b.close()
    b=J.Transaction(tmp_path/'r75.sqlite')
    try:
        assert b.inspect()['claim']=='ABSTAIN'
        b.run(b.token())
        v=b.verify(b.anchor())
        assert v['fully_recomputed_snapshots']==2
        assert v['source_factor_rows']==8
    finally:b.close()


def test_independent_parity_checks_field_and_residual_block_not_just_evidence():
    c=case('D');a=A.solve(c);b=B.solve(c)
    check=J.independent_parity(a,b);assert check['component_count']==3
    for key in ('common_posterior_mean','common_posterior_covariance'):
        bad=copy.deepcopy(b)
        if key=='common_posterior_mean':bad[key][0]+=.02
        else:bad[key][0][1]+=.02
        with pytest.raises(J.Refusal):J.independent_parity(a,bad)
    bad=copy.deepcopy(b);bad['unconditional_undetected_PPP_claim']=True
    with pytest.raises(J.Refusal):J.independent_parity(a,bad)
    bad=copy.deepcopy(b);bad['components'][0]['covariance'][0][1]+=.02
    with pytest.raises(J.Refusal):J.independent_parity(a,bad)


def test_total_replay_no_hard_collapse_claim(tmp_path):
    b=start(tmp_path,use_facade=True)
    try:
        b.run(b.token());a=b.verify(b.anchor())['independent_offline_review']
        assert not a['external_administration'] and not a['independent_scientific_qualification']
        assert a['programme_release']==D.RELEASE
        assert b.inspect()['result']['claim']=='SOFT_ONLY'
        assert 'COLLAPSE_ALLOWED' not in str(a)
    finally:b.close()


def test_operator_cli_capabilities_registry_and_no_promotions():
    import subprocess,sys
    result=subprocess.run([sys.executable,'-B','scripts/p1p2_r75_cli.py','capabilities'],
        cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20)
    assert result.returncode==0
    out=json.loads(result.stdout)
    assert len(out['profiles'])==4
    assert out['profiles'][-1]['profile_id']==C.PROFILE_ID
    assert out['programme_release']=='DENY_FULL_RELEASE'
    assert out['real_source_admission'] is False


def test_deterministic_demo_plan_is_frozen_and_not_real():
    plan=json.loads((ROOT/'research_cases/R75_FOUR_GENERATION_CONTINUOUS_FIELD_PLAN.json').read_text())
    assert plan['source_class']=='SYNTHETIC_ONLY'
    assert plan['programme_release']=='DENY_FULL_RELEASE'
    assert [x['action'] for x in plan['events']]==['CORRECT','WITHDRAW','RETURN']
    assert plan['events'][-1]['payload']=={'status':'ACTIVE','marks':[]}
    assert plan['case']=='research_cases/R74_CASE_A_CROSS_EPOCH_FOUR_OPPORTUNITIES.json'
