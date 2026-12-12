from __future__ import annotations
import copy,os,sqlite3,subprocess,sys,tempfile
from pathlib import Path
import pytest
from ffbbp import d24bc_source_authority as a,d24bc_signed_journal as j,d24bc_continuous_clock as c
from tools.verify_d24bc_journal_readonly import verify as independent,Refusal as ReviewRefusal

@pytest.fixture
def owner(tmp_path):return j.SignedPosteriorOwner(tmp_path/'events.sqlite',trust_registry=a.test_trust_registry())

def fill(o,kind='SHARED_CONTINUOUS_TIME'):
    for i,f in enumerate(j.FAMILIES):o.commit(j.issue(f,1,kind=kind,signer=a.test_signer_only() if f=='CC' else None),expected_generation=i)
    return o

def test_partial_to_full_and_recover(tmp_path):
    p=tmp_path/'journal.sqlite';o=j.SignedPosteriorOwner(p,trust_registry=a.test_trust_registry())
    for i,f in enumerate(j.FAMILIES):
        r=o.commit(j.issue(f,1,signer=a.test_signer_only() if f=='CC' else None),expected_generation=i)
        if i<3:assert r['snapshot']['status']=='PARTIAL_SOFT_ONLY'
    assert r['snapshot']['status']=='JOINT_SYNTHETIC_SOFT_ONLY'
    assert independent(p,o.kind,o.trust)['full_joint_reviews']==1
    again=j.SignedPosteriorOwner(p,trust_registry=a.test_trust_registry())
    assert again.verify()['snapshot']==r['snapshot']

def test_revision_replaces_old_likelihood_and_is_idempotent(tmp_path):
    p=tmp_path/'j.sqlite';o=fill(j.SignedPosteriorOwner(p,trust_registry=a.test_trust_registry()))
    old=o.verify()['snapshot']['result']['evidence_density']
    event=j.issue('CC',2,signer=a.test_signer_only(),b_status='SCHEDULED_MISSING',a_time=.78)
    new=o.commit(event,expected_generation=4)['snapshot']['result']['evidence_density']
    assert new!=old
    assert o.commit(event,expected_generation=5)['idempotent'] is True
    assert o.verify()['generation']==5
    assert independent(p,o.kind,o.trust)['full_joint_reviews']==2

def test_delayed_correction_is_deterministic_offline(tmp_path):
    o=fill(j.SignedPosteriorOwner(tmp_path/'j.sqlite',trust_registry=a.test_trust_registry()))
    o.commit(j.issue('CC',2,signer=a.test_signer_only(),a_time=.62),expected_generation=4)
    o.commit(j.issue('C',2,b_status='UNAVAILABLE'),expected_generation=5)
    result=o.verify()['snapshot']
    assert result['source_revisions']=={'CC':2,'C':2,'HG':1,'O':1}
    assert independent(o.path,o.kind,o.trust)['full_joint_reviews']==3

def test_change_rights_and_tampered_signed_body_refused(owner):
    r=j.issue('CC',1,signer=a.test_signer_only())
    altered=copy.deepcopy(r.case);altered['unsigned_source']['rights_claim']='CALIBRATED_REAL'
    with pytest.raises(j.Refusal):owner.commit(j.Revision(r.family,r.revision,r.supersedes,altered,r.kind,r.model_digest,r.source_role,r.event_epoch),expected_generation=0)

def test_repeated_same_revision_different_data_refused(owner):
    e=j.issue('CC',1,signer=a.test_signer_only())
    owner.commit(e,expected_generation=0)
    r=j.issue('CC',1,signer=a.test_signer_only(),a_time=.9)
    with pytest.raises(j.Refusal):owner.commit(r,expected_generation=1)

def test_stale_generation_refused(owner):
    owner.commit(j.issue('HG',1),expected_generation=0)
    with pytest.raises(j.Refusal):owner.commit(j.issue('C',1),expected_generation=0)

def test_model_and_trust_immutability(tmp_path):
    path=tmp_path/'j.sqlite'
    o=j.SignedPosteriorOwner(path,trust_registry=a.test_trust_registry())
    o.commit(j.issue('HG',1),expected_generation=0)
    with pytest.raises(j.Refusal):j.SignedPosteriorOwner(path,kind='INDEPENDENT_CONTINUOUS_TIME',trust_registry=a.test_trust_registry())
    trust={a.TEST_KEY_ID:'11'*32}
    with pytest.raises(j.Refusal):j.SignedPosteriorOwner(path,trust_registry=trust)

def test_revisions_separate_same_raw_origin_across_generation(owner):
    fill(owner)
    first=owner.verify()['snapshot']['result']['source_payload_sha256']
    owner.commit(j.issue('CC',2,signer=a.test_signer_only(),a_time=.7),expected_generation=4)
    assert owner.verify()['snapshot']['result']['source_payload_sha256']!=first

def test_integrity_refuses_checkpoint_corruption(tmp_path):
    p=tmp_path/'j.sqlite';o=fill(j.SignedPosteriorOwner(p,trust_registry=a.test_trust_registry()))
    with sqlite3.connect(p) as db:
        db.execute("UPDATE checkpoints SET snapshot_sha='0' WHERE generation=4");db.commit()
    with pytest.raises(j.Refusal):o.verify()
    with pytest.raises((ReviewRefusal,j.Refusal)):independent(p,o.kind,o.trust)

def test_integrity_refuses_event_mutation(tmp_path):
    p=tmp_path/'j.sqlite';o=fill(j.SignedPosteriorOwner(p,trust_registry=a.test_trust_registry()))
    with sqlite3.connect(p) as db:
        db.execute("UPDATE events SET body_sha='0' WHERE generation=2");db.commit()
    with pytest.raises(j.Refusal):o.verify()
    with pytest.raises((ReviewRefusal,j.Refusal)):independent(p,o.kind,o.trust)

@pytest.mark.parametrize('boundary',('AFTER_PREPARE','AFTER_EVENT','AFTER_CHECKPOINT','AFTER_COMMIT'))
def test_subprocess_hard_exit_atomicity(tmp_path,boundary):
    path=tmp_path/'j.sqlite';o=fill(j.SignedPosteriorOwner(path,trust_registry=a.test_trust_registry()))
    script=Path(__file__).parents[1]/'scripts'/'d24bc_fault_inject.py'
    pr=subprocess.run([sys.executable,str(script),str(path),o.kind,boundary],timeout=35,
                      stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    assert pr.returncode==73,pr.stderr.decode()
    restored=j.SignedPosteriorOwner(path,trust_registry=a.test_trust_registry())
    v=restored.verify();expected=5 if boundary=='AFTER_COMMIT' else 4
    assert v['generation']==expected
    assert independent(path,o.kind,o.trust)['generations']==expected

@pytest.mark.parametrize('kind',c.KINDS)
def test_both_models_six_revision_independently_replayed(tmp_path,kind):
    p=tmp_path/'db.sqlite';o=fill(j.SignedPosteriorOwner(p,kind=kind,trust_registry=a.test_trust_registry()),kind)
    o.commit(j.issue('CC',2,kind=kind,signer=a.test_signer_only(),b_status='SCHEDULED_MISSING',a_time=.55),expected_generation=4)
    o.commit(j.issue('C',2,kind=kind,b_status='UNAVAILABLE'),expected_generation=5)
    assert independent(p,kind,o.trust)['full_joint_reviews']==3

@pytest.mark.parametrize('phase',('AFTER_PREPARE','AFTER_EVENT','AFTER_CHECKPOINT'))
def test_exception_rolls_back_transaction(tmp_path,phase):
    o=fill(j.SignedPosteriorOwner(tmp_path/'db.sqlite',trust_registry=a.test_trust_registry()))
    def blow(where):
        if where==phase:raise RuntimeError('intentional fault')
    with pytest.raises(RuntimeError):o.commit(j.issue('CC',2,signer=a.test_signer_only(),a_time=.91),expected_generation=4,fail_at=blow)
    assert o.verify()['generation']==4
