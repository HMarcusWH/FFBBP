"""P1 D24BD scoped synthetic admission, worker, signed posterior, and refusal tests."""
from __future__ import annotations
import copy,json,os,sqlite3,subprocess,sys
from pathlib import Path
import pytest
from ffbbp import d24bd_admission as adm,d24bc_signed_journal as jr,d24bc_source_authority as src
from ffbbp.p1_d24bd_reviewed_owner import P1D24BDReviewedOwner,PROFILE_ID,Refusal
from ffbbp.p1_registered_profiles_v3 import register,open_owner,Refusal as GateRefusal
from ffbbp.p1_d24bc_continuous_owner import P1D24BCContinuousOwner
from tools.verify_p1_d24bd_independent import verify,Refusal as AuditRefusal

@pytest.fixture
def keys():
    policy=adm.fixture_policy();return policy,adm.digest(policy)

def issue(fam,rev=1,**kwargs):
    return jr.issue(fam,rev,signer=src.test_signer_only() if fam=='CC' else None,**kwargs)

def owner(tmp_path,keys):
    policy,dig=keys
    return open_owner(PROFILE_ID,tmp_path/'candidate.sqlite',create=True,policy=policy,expected_policy_sha256=dig)

def populate(tmp_path,keys):
    o=owner(tmp_path,keys)
    for idx,f in enumerate(jr.FAMILIES):
        r=issue(f);o.commit(r,adm.fixture_reviews(r),expected_generation=idx)
    return o

def test_profile_is_separate_same_math_and_default_refuses_real(keys,tmp_path):
    p,sha=keys
    a=register();assert PROFILE_ID in a
    c=a[PROFILE_ID]
    assert c['underlying_math_profile_id']=='D24BC_SHARED_CONTINUOUS_GAUSSIAN_TIME_HGCO_V1'
    assert c['real_rights_admitted'] is False and c['not_a_new_likelihood']
    assert c['empirically_calibrated_clock'] is False and c['not_full_host_or_worker_isolation']
    with pytest.raises(GateRefusal):open_owner(PROFILE_ID,tmp_path/'missing.sqlite',create=True)
    with pytest.raises(GateRefusal):open_owner(PROFILE_ID,tmp_path/'fake.sqlite',create=True,
       policy=p,expected_policy_sha256=sha,trust_root={'N29':'x'})
    with pytest.raises(GateRefusal):open_owner('UNKNOWN',tmp_path/'fake.sqlite',create=True)
    other=copy.deepcopy(p);other['real_world_admission']=True
    with pytest.raises((Refusal,adm.Refusal)):P1D24BDReviewedOwner(tmp_path/'real.sqlite',other,expected_policy_sha256=adm.digest(other))
    with pytest.raises((Refusal,adm.Refusal)):P1D24BDReviewedOwner(tmp_path/'wrong.sqlite',p,expected_policy_sha256='0'*64)


def test_four_source_dual_review_and_complete_joint(tmp_path,keys):
    o=populate(tmp_path,keys);p,d=keys
    read=verify(o.path,p,d)
    assert read['generations']==4
    assert read['source_review_signatures_checked']==5
    assert read['guarded_native_proposals_recomputed']==2
    assert read['full_joint_coordinates_recomputed']==10000
    assert read['max_abs_coordinate_difference']<3e-14
    assert o.verify_bd()['generation']==4
    with sqlite3.connect(o.path) as db:
        events=db.execute('SELECT count(*) FROM events').fetchone()[0]
        rows=db.execute('SELECT count(*) FROM p1_d24bd_reviews').fetchone()[0]
        bindings=db.execute('SELECT count(*) FROM p1_d24bc_binding').fetchone()[0]
        assert events==rows==bindings==4


def test_two_signed_corrections_and_reopen(tmp_path,keys):
    o=populate(tmp_path,keys);p,d=keys
    a=issue('CC',2,b_status='SCHEDULED_MISSING',a_time=.62)
    o.commit(a,adm.fixture_reviews(a),expected_generation=4)
    b=issue('C',2,b_status='UNAVAILABLE')
    o.commit(b,adm.fixture_reviews(b),expected_generation=5)
    reopened=open_owner(PROFILE_ID,o.path,policy=p,expected_policy_sha256=d)
    v=verify(reopened.path,p,d)
    assert v['generations']==6 and v['full_joint_coordinates_recomputed']==30000
    assert v['source_review_signatures_checked']==8
    assert v['guarded_native_proposals_recomputed']==3
    with sqlite3.connect(o.path) as db:
        chk=db.execute('SELECT snapshot FROM checkpoints WHERE generation=6').fetchone()[0]
        assert json.loads(chk)['source_revisions']=={'C':2,'CC':2,'HG':1,'O':1}
    with pytest.raises(Refusal):o.commit(issue('CC',3),adm.fixture_reviews(issue('CC',3)),expected_generation=4)


def test_invalid_rights_or_clock_review_rejected_before_commit(tmp_path,keys):
    o=owner(tmp_path,keys)
    a=issue('HG');reviews=adm.fixture_reviews(a)
    invalid=copy.deepcopy(reviews);invalid['rights']['signature_hex']='00'*64
    with pytest.raises((Refusal,adm.Refusal)):
        o.commit(a,invalid,expected_generation=0)
    b=issue('CC');rr=adm.fixture_reviews(b)
    invalid=copy.deepcopy(rr);invalid['clock']=None
    with pytest.raises((Refusal,adm.Refusal)):
        o.commit(b,invalid,expected_generation=0)
    assert o.verify_bd()['generation']==0


def test_idempotence_bound_to_exact_review_signature(tmp_path,keys):
    o=owner(tmp_path,keys);r=issue('HG');reviews=adm.fixture_reviews(r)
    o.commit(r,reviews,expected_generation=0)
    assert o.commit(r,reviews,expected_generation=1)['idempotent'] is True
    fake=copy.deepcopy(reviews);fake['rights']['signature_hex']='ff'*64
    with pytest.raises((Refusal,adm.Refusal)):o.commit(r,fake,expected_generation=1)
    assert o.verify_bd()['generation']==1


def test_legacy_writer_bypass_blocked_before_commit(tmp_path,keys):
    o=owner(tmp_path,keys)
    old=P1D24BCContinuousOwner(o.path,trust_registry=src.test_trust_registry())
    with pytest.raises(sqlite3.IntegrityError):old.commit(issue('HG'),expected_generation=0)
    assert o.verify_bd()['generation']==0


@pytest.mark.parametrize('phase',('AFTER_PREPARE','AFTER_EVENT','AFTER_P1_BINDING','AFTER_DUAL_REVIEW','AFTER_CHECKPOINT'))
def test_each_precommit_fault_rolls_back_every_table(tmp_path,keys,phase):
    o=owner(tmp_path,keys);r=issue('HG')
    def fail(point):
        if phase==point:raise RuntimeError('injected '+point)
    with pytest.raises(RuntimeError):o.commit(r,adm.fixture_reviews(r),expected_generation=0,fail_at=fail)
    assert o.verify_bd()['generation']==0
    with sqlite3.connect(o.path) as db:
        for table in ('events','p1_d24bc_binding','p1_d24bd_reviews'):
            assert db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]==0
        assert db.execute('SELECT COUNT(*) FROM checkpoints').fetchone()[0]==1
    # A clean retry can commit after process-local failure.
    o.commit(r,adm.fixture_reviews(r),expected_generation=0)
    assert o.verify_bd()['generation']==1


def test_after_committed_but_independent_reviewer_fails_no_verified_success(tmp_path,keys,monkeypatch):
    o=owner(tmp_path,keys);r=issue('HG')
    def reject(*a,**k):raise AuditRefusal('independent verifier unavailable')
    from tools import verify_p1_d24bd_independent as independent
    monkeypatch.setattr(independent,'verify',reject)
    with pytest.raises(AuditRefusal):o.commit(r,adm.fixture_reviews(r),expected_generation=0)
    monkeypatch.undo()
    assert o.verify_bd()['generation']==1
    assert verify(o.path,*keys)['generations']==1


def test_wrong_revision_kind_and_review_policy_refused(tmp_path,keys):
    o=owner(tmp_path,keys);r=issue('HG')
    o.commit(r,adm.fixture_reviews(r),expected_generation=0)
    fake=issue('CC',2,kind='INDEPENDENT_CONTINUOUS_TIME')
    with pytest.raises(Refusal):o.commit(fake,adm.fixture_reviews(fake),expected_generation=1)
    with pytest.raises(Refusal):o.commit(issue('C',2),adm.fixture_reviews(issue('C',2)),expected_generation=1)
    with pytest.raises(Refusal):o.commit(issue('C'),adm.fixture_reviews(issue('C')),expected_generation=0)


@pytest.mark.parametrize('column,value',(
  ('review_json','{}'),('review_sha','0'*64),('policy_sha','f'*64),
  ('worker_json','{}'),('event_body_sha','f'*64)))
def test_rehashed_database_review_tamper_fails_independent(tmp_path,keys,column,value):
    o=owner(tmp_path,keys);r=issue('C');o.commit(r,adm.fixture_reviews(r),expected_generation=0)
    with sqlite3.connect(o.path) as db:
        # Database-owner attack, not a user-level update: remove immutable trigger then tamper.
        db.execute('DROP TRIGGER bd_immutable_p1_d24bd_reviews_update')
        db.execute(f'UPDATE p1_d24bd_reviews SET {column}=? WHERE generation=1',(value,))
        if column=='review_json':db.execute('UPDATE p1_d24bd_reviews SET review_sha=? WHERE generation=1',(__import__('hashlib').sha256(value.encode()).hexdigest(),))
        if column=='worker_json':db.execute('UPDATE p1_d24bd_reviews SET worker_sha=? WHERE generation=1',(__import__('hashlib').sha256(value.encode()).hexdigest(),))
    with pytest.raises((Refusal,AuditRefusal,ValueError,KeyError,TypeError)):
        verify(o.path,*keys,full=False)


def test_absent_sandbox_worker_never_falls_back(tmp_path,keys,monkeypatch):
    from ffbbp import d24bd_worker_guard as w
    o=owner(tmp_path,keys)
    def down(*a,**k):raise w.Refusal('guard unavailable')
    monkeypatch.setattr(w,'guarded_factor',down)
    r=issue('C')
    with pytest.raises((Refusal,w.Refusal)):o.commit(r,adm.fixture_reviews(r),expected_generation=0)
    assert o.verify_bd()['generation']==0


def test_real_subprocess_death_mid_transaction(tmp_path,keys):
    o=owner(tmp_path,keys);p,d=keys
    helper=Path(__file__).resolve().parents[1]/'scripts/p1_d24bd_abort_worker.py'
    task=subprocess.run([sys.executable,str(helper),str(o.path),'AFTER_DUAL_REVIEW'],timeout=60,
                        capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1'})
    assert task.returncode==77,task.stderr.decode()[:400]
    assert open_owner(PROFILE_ID,o.path,policy=p,expected_policy_sha256=d).verify_bd()['generation']==0
    with sqlite3.connect(o.path) as db:
        assert db.execute('SELECT count(*) FROM p1_d24bd_reviews').fetchone()[0]==0


def test_os_syscall_deny_probe_and_c_o_guard_independent(tmp_path):
    from ffbbp import d24bd_worker_guard as w,d24ba_native_joint as base
    probes=w.probe_guard()
    assert set(probes['probes'])=={'read','stat','socket','spawn','write'}
    assert all(x=='EPERM' for x in probes['probes'].values())
    for fam in ('C','O'):
        got=w.guarded_factor(fam,base.native_case(fam))
        assert got['native_reference_checked'] is True
        assert got['security_scope']=='LIMITED_KERNEL_SYSCALL_DENIAL_ONLY'
