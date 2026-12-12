"""R5 two-law dispatch, unchanged native posterior commits and offline validation.

Tests are synthetic operator-contract checks, not real-world scientific
qualification, independent custodial administration, or arbitrary H/G/C/O proof.
"""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from types import SimpleNamespace

import pytest
from ffbbp import p1p2_r5_dispatch as r5
from ffbbp import p1p2_r1_shared_reporting as r1
from ffbbp import p1p2_r4_calibration as r4
from ffbbp_research_reference import p1p2_r5_offline_router as audit
from scripts import p1p2_r5_cli as cli

ROOT=Path(__file__).resolve().parent.parent
CASE_PATHS={r5.R1_PROFILE:ROOT/'research_cases/CASE_A.json',
            r5.R4_PROFILE:ROOT/'research_cases/R4_CASE_A.json'}
PROFILES=(r5.R1_PROFILE,r5.R4_PROFILE)


def case(p):return json.loads(CASE_PATHS[p].read_text())


def copy_db(src,dst):
    a=sqlite3.connect(str(src));b=sqlite3.connect(str(dst))
    try:a.backup(b)
    finally:a.close();b.close()


def test_exact_two_frozen_distinct_registered_laws():
    c=r5.capabilities()
    assert c['programme_release']=='DENY_FULL_RELEASE'
    assert len(c['profiles'])==2
    p1,p4=(r5.profile(x) for x in PROFILES)
    assert p1.model_sha256!=p4.model_sha256
    assert p1.native_profile_sha256!=p4.native_profile_sha256
    assert p1.transaction_schema!=p4.transaction_schema
    assert p1.regime_variable=='D_REPORTING' and p1.shared_likelihoods==('H','C')
    assert p4.regime_variable=='K_CALIBRATION' and p4.shared_likelihoods==('H','O')
    assert p1.model.model_contract()!=p4.model.model_contract()
    assert p1.identity=='d3b59e660a9d9497121bd5daa2286922a950ed6ba9bf9ff2b2cab8444b01b4e9'
    assert p4.identity=='4a638fd6b47c50330289e85e3b7d5e0d6842d040d1dafd2e35814e6f8b4c6029'


@pytest.mark.parametrize('bad',[None,0,True,'R1','R4','UNKNOWN','p1p2_r4_calibration',''])
def test_unregistered_dynamic_profile_refused(bad):
    with pytest.raises(r5.Refusal,match='R5_UNREGISTERED_PROFILE'):
        r5.profile(bad)


@pytest.mark.parametrize('profile_id',PROFILES)
def test_native_source_case_hash_and_profile_identity(profile_id):
    spec=r5.profile(profile_id);c=case(profile_id)
    spec.model.validate(c)
    assert c['model_id']==spec.model_id
    assert c['model_sha256']==spec.model_sha256
    assert spec.model.profile().identity==spec.native_profile_sha256
    assert c['rights']=='SYNTHETIC_ONLY'


@pytest.mark.parametrize('profile_id',PROFILES)
def test_cross_profile_init_refused_without_creating_db(profile_id,tmp_path):
    alternative=r5.R4_PROFILE if profile_id==r5.R1_PROFILE else r5.R1_PROFILE
    path=tmp_path/'wrong.sqlite'
    with pytest.raises(r5.Refusal,match='R5_CASE_MODEL_PROFILE_MISMATCH'):
        r5.Broker.initialize(path,case(profile_id),alternative)
    assert not path.exists()


@pytest.mark.parametrize('profile_id',PROFILES)
@pytest.mark.parametrize('field,bad',[('rights','UNVERIFIED'),('source_class','REAL_SOURCE'),
                                       ('claim','OPERATIONAL'),('partition','CONFIRM'),
                                       ('physical_times',[100.,100.])])
def test_synthetic_only_role_and_clock_admission_refuses(profile_id,field,bad,tmp_path):
    spec=r5.profile(profile_id);c=case(profile_id)
    c[field]=bad
    c['case_sha256']=spec.model.sha({k:v for k,v in c.items() if k!='case_sha256'})
    with pytest.raises(Exception):r5.Broker.initialize(tmp_path/'bad.sqlite',c,profile_id)
    assert not (tmp_path/'bad.sqlite').exists()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_unverified_database_denies_scientific_claim(tmp_path,profile_id):
    b=r5.Broker.initialize(tmp_path/'state.sqlite',case(profile_id),profile_id)
    try:
        a=b.status()
        assert a['result']['status']=='SOURCE_REVISION_UNVERIFIED'
        assert a['claim']=='ABSTAIN' and a['programme_release']=='DENY_FULL_RELEASE'
        assert a['source']['r5_profile_id']==profile_id
        assert b.anchor()['current_receipt_sha256'] is None
    finally:b.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_cross_profile_journal_open_refused(tmp_path,profile_id):
    p=tmp_path/'cross.sqlite';b=r5.Broker.initialize(p,case(profile_id),profile_id);b.close()
    wrong=r5.R4_PROFILE if profile_id==r5.R1_PROFILE else r5.R1_PROFILE
    with pytest.raises(r5.Refusal,match='R5_PROFILE_JOURNAL_CROSS_USE'):
        r5.Broker.open(p,wrong)
    assert r5.Broker.open(p).spec.profile_id==profile_id
    x=r5.Broker.open(p);x.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_cross_profile_metadata_corruption_fails_closed(tmp_path,profile_id):
    p=tmp_path/'changed.sqlite';b=r5.Broker.initialize(p,case(profile_id),profile_id);b.close()
    c=sqlite3.connect(p)
    try:c.execute("UPDATE source_meta SET model_sha='"+'0'*64+"' WHERE id=1");c.commit()
    finally:c.close()
    with pytest.raises(r5.Refusal,match='R5_UNKNOWN_OR_FORGED_JOURNAL_MODEL'):
        r5.Broker.open(p)


@pytest.mark.parametrize('profile_id',PROFILES)
def test_wrong_native_case_schema_refused(profile_id,tmp_path):
    c=case(profile_id)
    c['schema']='FFBBP_P1P2_R5_FAKE_CASE'
    spec=r5.profile(profile_id)
    c['case_sha256']=spec.model.sha({k:v for k,v in c.items() if k!='case_sha256'})
    with pytest.raises(Exception):r5.Broker.initialize(tmp_path/'fake.sqlite',c,profile_id)


@pytest.mark.parametrize('profile_id',PROFILES)
def test_strict_stale_profile_and_schema_tokens_before_inference(profile_id,tmp_path):
    p=tmp_path/'token.sqlite';b=r5.Broker.initialize(p,case(profile_id),profile_id)
    try:
        tok=b.token()
        with pytest.raises(r5.Stale,match='R5_WRONG_PROFILE_TOKEN'):
            b.run({**tok,'r5_profile_id':'OTHER'})
        with pytest.raises(r5.Stale,match='R5_WRONG_PROFILE_TOKEN'):
            b.run({**tok,'r5_registry_identity_sha256':'0'*64})
        with pytest.raises(r5.Stale,match='R5_STALE_SOURCE_TOKEN'):
            b.run({**tok,'source_head':'1'*64})
        with pytest.raises(r5.Stale,match='R5_TOKEN_SCHEMA_OR_PROFILE_MISMATCH'):
            b.run({k:v for k,v in tok.items() if k!='r5_profile_id'})
        assert b.status()['result']['claim']=='ABSTAIN'
    finally:b.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_correct_refuses_invalid_action_with_pinned_token(profile_id,tmp_path):
    b=r5.Broker.initialize(tmp_path/'evt.sqlite',case(profile_id),profile_id)
    try:
        with pytest.raises(r5.Refusal,match='R5_INVALID_ACTION'):
            b.correct(b.token(),'invalid','H',1,'A','CHANGE',{})
        assert b.token()['source_generation']==0
    finally:b.close()


@pytest.fixture(scope='module',params=PROFILES)
def two_snapshot_journey(request,tmp_path_factory):
    profile_id=request.param
    case_a=case(profile_id)
    path=tmp_path_factory.mktemp('p1p2_r5_'+('r1' if profile_id==r5.R1_PROFILE else 'r4'))/'journal.sqlite'
    b=r5.Broker.initialize(path,case_a,profile_id)
    try:
        pre=b.status()
        assert pre['claim']=='ABSTAIN'
        first=b.run(b.token())
        initial=b.inspect()['result']
        assert initial['status']=='COMMITTED_CURRENT_SYNTHETIC'
        change=copy.deepcopy(case_a['H'][1][0]);change['mark']=float(change['mark'])+.13
        old_token=b.token()
        new=b.correct(old_token,'R5_H1_A_CORRECTION_'+('r1' if profile_id==r5.R1_PROFILE else 'r4'),
                      'H',1,'A','CORRECT',change)
        after_correction=b.inspect()['result']
        assert after_correction['claim']=='ABSTAIN'
        assert b.inspect(0)['result']['status']=='SUPERSEDED_NOT_CURRENT'
        second=b.run(new)
        anchor=b.anchor()
        source=b.token()
        current=b.inspect()['result']
        assert current['status']=='COMMITTED_CURRENT_SYNTHETIC'
    finally:b.close()
    return {'profile_id':profile_id,'db':path,'anchor':anchor,'source':source,
            'first':first,'second':second,'initial':initial,'current':current}


def test_both_profiles_two_complete_287296_coordinate_commits(two_snapshot_journey):
    j=two_snapshot_journey
    a,b=j['first']['native_receipt'],j['second']['native_receipt']
    assert a['joint_rows']==b['joint_rows']==287296
    assert a['joint_sha']!=b['joint_sha']
    assert a['source_gen']==0 and b['source_gen']==1
    assert a['programme_release']==b['programme_release']=='DENY_FULL_RELEASE'
    assert j['current']['case_sha256']!=j['initial']['case_sha256']
    assert j['current']['result']['one_physical_transition'] is True
    assert j['current']['result']['causal_attribution']=='ABSTAIN'
    assert j['current']['result']['real_source_admission']=='DENIED'
    assert j['current']['result']['full_programme_release']=='DENY_FULL_RELEASE'


def test_independent_two_profile_complete_offline_joint_recomputation(two_snapshot_journey):
    j=two_snapshot_journey
    report=audit.verify_database(j['db'],j['anchor'],j['profile_id'])
    assert report['profile_id']==j['profile_id']
    assert report['full_discrete_joint_snapshots_independently_recomputed']==2
    assert report['full_discrete_coordinates_recomputed']==574592
    assert report['source_generation']==1
    assert report['programme_release']=='DENY_FULL_RELEASE'
    assert report['independently_administered_custody'] is False


def test_reporter_preserves_distinct_coupling_mechanism(two_snapshot_journey):
    j=two_snapshot_journey
    v=j['current']['result']; c=v['marginals']
    if j['profile_id']==r5.R1_PROFILE:
        assert 'D1:0' in c and 'K1:0' not in c
        assert v['independent_physical_calibration'] is False
    else:
        assert 'K1:0' in c and 'D1:0' not in c
        assert v['physical_calibration_verified'] is False
    assert len(v['operator_mixture_components']) in (4,8)


def test_wrong_profile_and_external_anchor_refused_during_readonly_review(two_snapshot_journey):
    j=two_snapshot_journey;a=j['anchor']
    other=r5.R4_PROFILE if j['profile_id']==r5.R1_PROFILE else r5.R1_PROFILE
    with pytest.raises(audit.Refusal,match='R5_EXPECTED_ANCHOR_PROFILE_IDENTITY'):
        audit.verify_database(j['db'],a,other)
    with pytest.raises(audit.Refusal,match='R5_EXPECTED_ANCHOR_PROFILE_IDENTITY'):
        audit.verify_database(j['db'],{**a,'r5_registry_identity_sha256':'0'*64},j['profile_id'])
    with pytest.raises(audit.Refusal,match='R5_NATIVE_OFFLINE_JOINT_VERIFICATION_REFUSED'):
        audit.verify_database(j['db'],{**a,'source_head':'0'*64},j['profile_id'])


def test_stale_token_after_revision_and_historical_view(two_snapshot_journey):
    j=two_snapshot_journey
    b=r5.Broker.open(j['db'],j['profile_id'])
    try:
        tok=b.token()
        with pytest.raises(r5.Stale,match='R5_STALE_SOURCE_TOKEN'):
            b.correct({**tok,'source_generation':0},'bad','H',1,'A','CORRECT',{},)
        assert b.inspect(0)['result']['claim']=='HISTORICAL_ONLY'
        assert b.inspect()['result']['claim']=='SOFT_ONLY'
    finally:b.close()


def test_tampered_sqlite_posterior_refused_readonly(two_snapshot_journey,tmp_path):
    j=two_snapshot_journey;clone=tmp_path/'tampered.sqlite';copy_db(j['db'],clone)
    c=sqlite3.connect(clone)
    try:
        c.execute('UPDATE joint_snapshots SET result_json=? WHERE source_gen=0',('{}',));c.commit()
    finally:c.close()
    with pytest.raises(audit.Refusal,match='R5_NATIVE_OFFLINE_JOINT_VERIFICATION_REFUSED'):
        audit.verify_database(clone,j['anchor'],j['profile_id'])


def test_cli_profiles_and_status_without_implicit_model_switch(two_snapshot_journey,tmp_path):
    j=two_snapshot_journey
    p=ROOT/'scripts/p1p2_r5_cli.py'
    cp=subprocess.run([sys.executable,str(p),'status','--db',str(j['db']),
                      '--profile',j['profile_id']],capture_output=True,text=True,timeout=35,
                      env={'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1'})
    assert cp.returncode==0,cp.stderr
    data=json.loads(cp.stdout)
    assert data['profile_id']==j['profile_id']
    assert data['result']['claim']=='SOFT_ONLY'
    wrong=r5.R1_PROFILE if j['profile_id']==r5.R4_PROFILE else r5.R4_PROFILE
    cp=subprocess.run([sys.executable,str(p),'status','--db',str(j['db']),
                      '--profile',wrong],capture_output=True,text=True,timeout=35,
                      env={'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1'})
    assert cp.returncode==2 and 'R5_PROFILE_JOURNAL_CROSS_USE' in cp.stderr


def test_cli_verify_with_external_local_head(two_snapshot_journey,tmp_path):
    j=two_snapshot_journey
    anchor=tmp_path/'anchor.json'
    anchor.write_text(json.dumps(j['anchor']))
    args=SimpleNamespace(operation='verify',db=str(j['db']),profile=j['profile_id'],anchor=str(anchor))
    data=cli.execute(args)
    assert data['full_discrete_coordinates_recomputed']==574592
    assert data['real_source_qualified'] is False
