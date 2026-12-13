"""R6A continuity guard: SQLite-transaction-enforced pre-initial correction refusal.

Private finite synthetic scope. These tests do not qualify external custody or
arbitrary concurrent callers/admins/physical sensors.
"""
import copy
import json
from pathlib import Path
import sqlite3
import pytest
from ffbbp import p1p2_r5_dispatch as r5
from ffbbp import p1p2_r6a_continuity as r6

ROOT=Path(__file__).resolve().parent.parent
PROFILES={r5.R1_PROFILE:'research_cases/CASE_A.json',
          r5.R4_PROFILE:'research_cases/R4_CASE_A.json'}


def observed(p):
    return json.loads((ROOT/PROFILES[p]).read_text())


def changed(case):
    payload=copy.deepcopy(case['H'][1][0]);payload['mark']=float(payload['mark'])+0.13
    return payload


def raw_native_token(tok):return {k:v for k,v in tok.items() if not k.startswith('r6a_')}


@pytest.mark.parametrize('profile_id',PROFILES)
def test_new_database_has_versioned_persistent_guard(profile_id,tmp_path):
    db=tmp_path/'new.sqlite';b=r6.Broker.initialize(db,observed(profile_id),profile_id)
    try:
        x=b.status()
        assert x['r6a_continuity_guard']['initial_posterior_committed'] is False
        assert x['r6a_continuity_guard']['source_generation']==0
        assert x['r6a_continuity_guard']['guard_fingerprint']==r6.guard_fingerprint()
        assert x['result']['claim']=='ABSTAIN'
        assert r6.Broker.open(db,profile_id).spec.profile_id==profile_id
        con=sqlite3.connect(db)
        try:
            assert len(con.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'r6a_guard_%'").fetchall())==3
        finally:con.close()
    finally:b.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_preinitial_correction_refused_without_state_change(profile_id,tmp_path):
    db=tmp_path/'preinitial.sqlite';c=observed(profile_id)
    b=r6.Broker.initialize(db,c,profile_id)
    try:
        tok=b.token()
        with pytest.raises(r6.Refusal,match='R6A_INITIAL_POSTERIOR_REQUIRED'):
            b.correct(tok,'R6A_BAD_PREINITIAL','H',1,'A','CORRECT',changed(c))
        assert b.token()==tok
        con=sqlite3.connect(db)
        try:
            assert con.execute('SELECT count(*) FROM source_events').fetchone()[0]==0
            assert con.execute('SELECT source_gen FROM source_meta WHERE id=1').fetchone()[0]==0
            assert con.execute('SELECT count(*) FROM joint_snapshots').fetchone()[0]==0
        finally:con.close()
    finally:b.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_old_native_operator_cannot_bypass_persistent_guard(profile_id,tmp_path):
    db=tmp_path/'bypass.sqlite';c=observed(profile_id)
    b=r6.Broker.initialize(db,c,profile_id);tok=b.token();b.close()
    old=r5.Broker.open(db,profile_id)
    try:
        with pytest.raises(sqlite3.IntegrityError,match='R6A_INITIAL_POSTERIOR_REQUIRED'):
            old.correct(raw_native_token(tok),'R6A_OLD_CLIENT_BAD','H',1,'A','CORRECT',changed(c))
        assert old.token()['source_generation']==0
    finally:old.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_legacy_unenrolled_journal_denied_without_adoption(profile_id,tmp_path):
    db=tmp_path/'legacy.sqlite';old=r5.Broker.initialize(db,observed(profile_id),profile_id);old.close()
    with pytest.raises(r6.Refusal,match='R6A_GUARD_OR_DATABASE_MALFORMED'):
        r6.Broker.open(db,profile_id)
    c=sqlite3.connect(db)
    try:assert not c.execute("SELECT name FROM sqlite_master WHERE name LIKE 'r6a_guard_%'").fetchone()
    finally:c.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_guard_ddl_tamper_denied(profile_id,tmp_path):
    db=tmp_path/'ddl.sqlite';b=r6.Broker.initialize(db,observed(profile_id),profile_id);b.close()
    c=sqlite3.connect(db)
    try:c.execute('DROP TRIGGER r6a_guard_preinitial_source_event');c.commit()
    finally:c.close()
    with pytest.raises(r6.Refusal,match='R6A_GUARD_TRIGGER_MISSING_OR_MODIFIED'):
        r6.Broker.open(db,profile_id)


@pytest.mark.parametrize('profile_id',PROFILES)
def test_guard_registry_profile_tamper_denied(profile_id,tmp_path):
    db=tmp_path/'model.sqlite';b=r6.Broker.initialize(db,observed(profile_id),profile_id);b.close()
    c=sqlite3.connect(db)
    try:c.execute("UPDATE r6a_guard_identity SET registry_sha256=? WHERE id=1",('0'*64,));c.commit()
    finally:c.close()
    with pytest.raises(r6.Refusal,match='R6A_GUARD_IDENTITY_MISMATCH'):
        r6.Broker.open(db,profile_id)


@pytest.mark.parametrize('profile_id',PROFILES)
def test_wrong_r6_token_rejected_without_source_event(profile_id,tmp_path):
    db=tmp_path/'wrong_token.sqlite';b=r6.Broker.initialize(db,observed(profile_id),profile_id)
    try:
        t=b.token()
        for bad in ({**t,'r6a_schema':'UNKNOWN'},
                    {**t,'r6a_guard_fingerprint':'1'*64},
                    {**t,'source_head':'2'*64},
                    {k:v for k,v in t.items() if k!='r6a_schema'}):
            with pytest.raises(r6.Stale):b.correct(bad,'R6A_BAD_TOKEN','H',1,'A','CORRECT',changed(observed(profile_id)))
        assert b.token()==t
    finally:b.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_cannot_reinitialize_over_existing_database(profile_id,tmp_path):
    db=tmp_path/'original.sqlite';b=r6.Broker.initialize(db,observed(profile_id),profile_id);b.close()
    with pytest.raises(r6.Refusal,match='R6A_DATABASE_EXISTS'):
        r6.Broker.initialize(db,observed(profile_id),profile_id)


@pytest.mark.parametrize('profile_id',PROFILES)
def test_db_enrollment_does_not_change_native_model_identity(profile_id,tmp_path):
    db=tmp_path/'unchanged_law.sqlite';b=r6.Broker.initialize(db,observed(profile_id),profile_id)
    try:
        assert b.spec.model.model_digest()==r5.profile(profile_id).model_sha256
        assert b.spec.native_profile_sha256==r5.profile(profile_id).native_profile_sha256
        assert b.spec.transaction_schema==r5.profile(profile_id).transaction_schema
        assert b.status()['programme_release']=='DENY_FULL_RELEASE'
    finally:b.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_initial_commit_immutable_against_update_or_delete(profile_id,tmp_path):
    # Full native reference computation is retained as its own expensive test.
    db=tmp_path/'immutable.sqlite';b=r6.Broker.initialize(db,observed(profile_id),profile_id)
    try:
        a=b.run(b.token())
        assert a['native_receipt']['source_gen']==0
        c=sqlite3.connect(db)
        try:
            with pytest.raises(sqlite3.IntegrityError,match='R6A_INITIAL_POSTERIOR_IMMUTABLE'):
                c.execute("UPDATE joint_snapshots SET result_json=? WHERE source_gen=0",('{}',))
            c.rollback()
            with pytest.raises(sqlite3.IntegrityError,match='R6A_INITIAL_POSTERIOR_IMMUTABLE'):
                c.execute('DELETE FROM joint_snapshots WHERE source_gen=0')
            c.rollback()
        finally:c.close()
        assert b.inspect()['result']['status']=='COMMITTED_CURRENT_SYNTHETIC'
    finally:b.close()


@pytest.mark.parametrize('profile_id',PROFILES)
def test_post_initial_correction_and_full_independent_offline_review(profile_id,tmp_path):
    db=tmp_path/'complete.sqlite';c=observed(profile_id);b=r6.Broker.initialize(db,c,profile_id)
    try:
        a=b.run(b.token())
        assert a['native_receipt']['joint_rows']==287296
        newer=b.correct(b.token(),'R6A_CORRECTION_AFTER_COMMIT','H',1,'A','CORRECT',changed(c))
        assert newer['source_generation']==1
        assert b.inspect()['result']['claim']=='ABSTAIN'
        z=b.run(newer)
        assert z['native_receipt']['source_gen']==1
        assert z['native_receipt']['joint_rows']==287296
        review=b.verify(b.anchor())
        assert review['r6a_guard_checked'] is True
        assert review['full_discrete_coordinates_recomputed']==574592
        assert review['programme_release']=='DENY_FULL_RELEASE'
        assert review['independent_custody'] is False
    finally:b.close()
