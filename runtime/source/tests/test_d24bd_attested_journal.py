"""Atomic review+factor replay and independent check of source scope."""
from __future__ import annotations
import copy,os,sqlite3,subprocess,sys,json
from pathlib import Path
import pytest
from ffbbp import d24bd_attested_journal as j,d24bd_admission as a
from ffbbp import d24bc_source_authority as source,d24bc_signed_journal as bc
from tools.verify_d24bd_independent import verify as external, Refusal as ReviewerRefusal

@pytest.fixture
def policy():return a.fixture_policy()
@pytest.fixture
def digest(policy):return a.digest(policy)

def make_owner(path,policy,sha,kind='SHARED_CONTINUOUS_TIME'):
    return j.ReviewedPosteriorOwner(path,policy,expected_policy_sha256=sha,kind=kind)

def issue(f,rev=1,kind='SHARED_CONTINUOUS_TIME',**opt):
    return bc.issue(f,rev,kind=kind,signer=source.test_signer_only() if f=='CC' else None,**opt)

def fill(o,kind='SHARED_CONTINUOUS_TIME'):
    for i,f in enumerate(bc.FAMILIES):
        r=issue(f,1,kind)
        o.commit(r,a.fixture_reviews(r),expected_generation=i)
    return o

@pytest.mark.parametrize('kind',('SHARED_CONTINUOUS_TIME','INDEPENDENT_CONTINUOUS_TIME'))
def test_one_joint_owner_writes_attested_revisions_atomically(tmp_path,policy,digest,kind):
    path=tmp_path/'db.sqlite';o=fill(make_owner(path,policy,digest,kind),kind)
    v=o.verify()
    assert v['generation']==4
    assert v['checkpoint']['real_world_admitted'] is False
    assert v['checkpoint']['operational_permission'] is False
    assert set(v['checkpoint']['posterior']['source_revisions'])==set(bc.FAMILIES)
    assert external(path,policy,digest,kind)['full_final_math_reviews']==1


def test_correction_replaces_likelihood_and_restores_identically(tmp_path,policy,digest):
    path=tmp_path/'db.sqlite';o=fill(make_owner(path,policy,digest))
    old=o.verify()['checkpoint']['posterior']['result']['evidence_density']
    r=issue('CC',2,a_time=.69)
    new=o.commit(r,a.fixture_reviews(r),expected_generation=4)
    assert old!=new['checkpoint']['posterior']['result']['evidence_density']
    assert new['checkpoint']['posterior']['source_revisions']['CC']==2
    assert make_owner(path,policy,digest).verify()['checkpoint']==new['checkpoint']
    assert external(path,policy,digest,o.kind)['generation_count']==5


def test_idempotence_no_new_posterior_when_exact_same_revision_and_review(tmp_path,policy,digest):
    o=make_owner(tmp_path/'j.sqlite',policy,digest)
    r=issue('HG');v=a.fixture_reviews(r)
    assert o.commit(r,v,expected_generation=0)['generation']==1
    assert o.commit(r,v,expected_generation=1)['idempotent'] is True
    assert o.verify()['generation']==1


def test_changed_review_signature_on_same_revision_is_conflict(tmp_path,policy,digest):
    o=make_owner(tmp_path/'j.sqlite',policy,digest)
    r=issue('HG');o.commit(r,a.fixture_reviews(r),expected_generation=0)
    forged=a.fixture_reviews(r);forged['rights']['signature_hex']='ee'*64
    with pytest.raises(j.Refusal):o.commit(r,forged,expected_generation=1)


def test_sealed_policy_cannot_be_replaced_after_restart(tmp_path,policy,digest):
    path=tmp_path/'j.sqlite';o=make_owner(path,policy,digest)
    o.commit(issue('HG'),a.fixture_reviews(issue('HG')),expected_generation=0)
    policy2=copy.deepcopy(policy);policy2['real_world_admission']=True
    with pytest.raises(j.Refusal):make_owner(path,policy2,a.digest(policy2))
    with pytest.raises(j.Refusal):make_owner(path,policy,'0'*64)

@pytest.mark.parametrize('mutate',('event_sha','tip','event_body','snapshot_sha','snapshot_body','policy_meta'))
def test_database_replay_detects_tamper(tmp_path,policy,digest,mutate):
    path=tmp_path/'db.sqlite';o=make_owner(path,policy,digest)
    o.commit(issue('HG'),a.fixture_reviews(issue('HG')),expected_generation=0)
    with sqlite3.connect(path) as conn:
        if mutate=='event_sha':conn.execute("UPDATE events SET event_sha='dead' WHERE i=1")
        elif mutate=='tip':conn.execute("UPDATE events SET tip='dead' WHERE i=1")
        elif mutate=='event_body':conn.execute("UPDATE events SET event='{}' WHERE i=1")
        elif mutate=='snapshot_sha':conn.execute("UPDATE snapshots SET snapshot_sha='dead' WHERE i=1")
        elif mutate=='snapshot_body':conn.execute("UPDATE snapshots SET snapshot='{}' WHERE i=1")
        else:conn.execute("UPDATE meta SET v='fake' WHERE k='policy_sha256'")
        conn.commit()
    with pytest.raises(j.Refusal):o.verify()
    with pytest.raises((j.Refusal,ReviewerRefusal,ValueError,KeyError)):
        external(path,policy,digest,o.kind)

@pytest.mark.parametrize('phase',('AFTER_PREPARE','AFTER_EVENT','AFTER_CHECKPOINT','AFTER_COMMIT'))
def test_real_process_abort_yields_complete_or_no_generation(tmp_path,policy,digest,phase):
    path=tmp_path/'db.sqlite';fill(make_owner(path,policy,digest))
    script=Path(__file__).parents[1]/'scripts'/'d24bd_fault_inject.py'
    p=subprocess.run([sys.executable,str(script),str(path),phase],timeout=45,capture_output=True)
    assert p.returncode==77,p.stderr.decode()[:300]
    new=make_owner(path,policy,digest)
    assert new.verify()['generation']==(5 if phase=='AFTER_COMMIT' else 4)
    assert external(path,policy,digest,new.kind)['full_final_math_reviews']==1

@pytest.mark.parametrize('wrong',('stale','wrong_revision','wrong_lag','wrong_model'))
def test_commit_rejects_out_of_policy_source_transaction(tmp_path,policy,digest,wrong):
    o=fill(make_owner(tmp_path/'db.sqlite',policy,digest))
    if wrong=='stale':
        r=issue('CC',2)
        with pytest.raises(j.Refusal):o.commit(r,a.fixture_reviews(r),expected_generation=3)
    elif wrong=='wrong_revision':
        r=issue('CC',3)
        with pytest.raises(j.Refusal):o.commit(r,a.fixture_reviews(r),expected_generation=4)
    elif wrong=='wrong_lag':
        # A separate zero-lag journal admits epoch-1 blocks before O (epoch 2),
        # then must refuse a delayed epoch-1 correction after O is committed.
        strict=j.ReviewedPosteriorOwner(tmp_path/'strict.db',policy,
                         expected_policy_sha256=digest,max_lag_epochs=0)
        for idx,f in enumerate(('HG','C','CC','O')):
            current=issue(f,1)
            strict.commit(current,a.fixture_reviews(current),expected_generation=idx)
        r=issue('HG',2)
        with pytest.raises(j.Refusal):strict.commit(r,a.fixture_reviews(r),expected_generation=4)
    else:
        r=issue('CC',2,kind='INDEPENDENT_CONTINUOUS_TIME')
        with pytest.raises(j.Refusal):o.commit(r,a.fixture_reviews(r),expected_generation=4)


def test_missing_journal_parent_and_symlink_fail_closed(tmp_path,policy,digest):
    with pytest.raises(j.Refusal):make_owner(tmp_path/'missing'/'db',policy,digest)
    p=tmp_path/'source';p.write_text('x')
    alias=tmp_path/'link';alias.symlink_to(p)
    with pytest.raises(j.Refusal):make_owner(alias,policy,digest)


def test_extra_rights_claim_disallowed_on_restart(tmp_path,policy,digest):
    path=tmp_path/'db.sqlite';o=fill(make_owner(path,policy,digest))
    with sqlite3.connect(path) as db:
        body=json.loads(db.execute('SELECT event FROM events WHERE i=4').fetchone()[0]);
        body['reviews']['rights']['payload']['real_world_rights_approved']=True
        encoded=j.stable(body)
        db.execute('UPDATE events SET event=?,event_sha=? WHERE i=4',(encoded,j.sha_text(encoded)))
        db.commit()
    with pytest.raises(j.Refusal):make_owner(path,policy,digest)
