import os,sqlite3,copy,math,subprocess,sys,stat
from pathlib import Path
import pytest
from ffbbp.d24bb_clock_journal import ClockPosteriorOwner,Revision,Refusal,issue
from ffbbp.d24bb_registered_clock import CARDS,CARD_SHA,make_clock_source
from tools.verify_d24bb_independent import review as independent

@pytest.fixture
def owner(tmp_path):return ClockPosteriorOwner(tmp_path/'journal.sqlite')

def fill(owner,mode='ACTIVE'):
    for i,f in enumerate(('HG','C','O','CC')):
        owner.commit(issue(f,1,mode if f=='CC' else 'ACTIVE',kind=owner.kind),expected_generation=i)
    return owner.verify()

def test_partial_is_not_fake_joint_posterior(owner):
    for i,f in enumerate(('HG','C','O')):
        snap=owner.commit(issue(f,1),expected_generation=i)['snapshot']
        assert snap['status']=='PARTIAL_SOFT_ONLY' and 'result' not in snap
    out=owner.commit(issue('CC',1),expected_generation=3)['snapshot']
    assert out['status']=='JOINT_SYNTHETIC_SOFT_ONLY'
    assert math.isclose(out['result']['posterior_path_mass_sum'],1,abs_tol=1e-12)

def test_journal_correction_vs_independent_reread(owner):
    fill(owner)
    before=owner.verify()['snapshot']['result']['evidence_density']
    owner.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=4)
    after=owner.verify()
    assert before!=after['snapshot']['result']['evidence_density']
    native={f:issue(f,1).case for f in ('HG','C','O')}
    clock=issue('CC',2,'SCHEDULED_MISSING').case
    independent(native,clock,'SHARED_CLOCK',after['snapshot']['result'])
    assert ClockPosteriorOwner(owner.path).verify()==after

@pytest.mark.parametrize('kind',('SHARED_CLOCK','INDEPENDENT_CLOCK'))
def test_model_card_journal_cannot_switch_kind(tmp_path,kind):
    o=ClockPosteriorOwner(tmp_path/'profile.sqlite',kind=kind)
    fill(o)
    wrong='INDEPENDENT_CLOCK' if kind=='SHARED_CLOCK' else 'SHARED_CLOCK'
    with pytest.raises(Refusal):o.commit(issue('CC',2,kind=wrong),expected_generation=4)
    with pytest.raises(Refusal):ClockPosteriorOwner(o.path,kind=wrong)
    assert o.verify()['generation']==4

def test_stale_snapshot_fails_closed(owner):
    fill(owner)
    with pytest.raises(Refusal):owner.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=3)
    assert owner.verify()['generation']==4

def test_revision_skips_and_bad_supersession_refused(owner):
    fill(owner)
    with pytest.raises(Refusal):owner.commit(issue('CC',3),expected_generation=4)
    a=issue('CC',2)
    bad=Revision(a.family,a.revision,None,a.case,a.model_kind,a.model_card_digest,a.source_role,a.event_epoch)
    with pytest.raises(Refusal):owner.commit(bad,expected_generation=4)

def test_idempotent_same_revision_is_not_extra_evidence(owner):
    fill(owner)
    x=owner.verify()
    r=owner.commit(issue('CC',1),expected_generation=4)
    assert r['idempotent'] is True
    assert owner.verify()==x

def test_revised_same_revision_with_changed_data_refused(owner):
    fill(owner)
    a=issue('CC',1,reading=1.20)
    with pytest.raises(Refusal):owner.commit(a,expected_generation=4)

def test_source_revision_is_in_clock_source_payload(owner):
    fill(owner)
    wrong=issue('CC',2)
    changed=copy.deepcopy(wrong.case);changed['source_revision']=1
    with pytest.raises(Refusal):Revision(wrong.family,2,1,changed,wrong.model_kind,wrong.model_card_digest,wrong.source_role,wrong.event_epoch).validate()

def test_native_fixture_cannot_be_mutated_even_if_rehashed(owner):
    x=issue('C',1)
    body=copy.deepcopy(x.case);body['epochs'][0]['opportunities'][1]['count']=0
    with pytest.raises(Refusal):Revision('C',1,None,body,x.model_kind,x.model_card_digest,x.source_role,x.event_epoch).validate()

def test_unauthorized_source_role_refused(owner):
    r=issue('CC',1)
    bad=Revision(r.family,r.revision,r.supersedes,r.case,r.model_kind,r.model_card_digest,'REAL_SENSOR_PRIVILEGED',r.event_epoch)
    with pytest.raises(Refusal):owner.commit(bad,expected_generation=0)

def test_replay_lag_explicit_refusal(tmp_path):
    o=ClockPosteriorOwner(tmp_path/'lag.sqlite',max_lag_epochs=0)
    for i,f in enumerate(('HG','C','O')):o.commit(issue(f,1),expected_generation=i)
    with pytest.raises(Refusal):o.commit(issue('CC',1),expected_generation=3)
    assert o.verify()['generation']==3

def test_database_permissions_private_new_file(tmp_path):
    o=ClockPosteriorOwner(tmp_path/'private.sqlite')
    assert stat.S_IMODE(o.path.stat().st_mode)==0o600

def test_symlink_database_disallowed(tmp_path):
    db=tmp_path/'real.sqlite';db.touch();link=tmp_path/'link.sqlite';link.symlink_to(db)
    with pytest.raises(Refusal):ClockPosteriorOwner(link)

@pytest.mark.parametrize('point',('AFTER_PREPARE','AFTER_EVENT_AND_ACTIVE','AFTER_CHECKPOINT_BEFORE_COMMIT','AFTER_COMMIT'))
def test_subprocess_killed_between_transaction_boundaries_recovers(tmp_path,point):
    o=ClockPosteriorOwner(tmp_path/'exit.sqlite');fill(o)
    script=Path(__file__).resolve().parents[1]/'scripts/d24bb_fault_inject.py'
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]),'OPENBLAS_NUM_THREADS':'1'}
    res=subprocess.run([sys.executable,str(script),str(o.path),point],cwd=str(tmp_path),env=env,timeout=15)
    assert res.returncode==73
    recovered=ClockPosteriorOwner(o.path).verify()
    assert recovered['generation']==(5 if point=='AFTER_COMMIT' else 4)
    if point!='AFTER_COMMIT':
        o.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=4)
    assert ClockPosteriorOwner(o.path).verify()['generation']==5

def test_sqlite_meta_tampering_detected(owner):
    fill(owner)
    with sqlite3.connect(owner.path) as db:db.execute("UPDATE meta SET value='PRODUCTION' WHERE key='claim'")
    with pytest.raises(Refusal):owner.verify()

def test_sqlite_checkpoint_tampering_detected(owner):
    fill(owner)
    with sqlite3.connect(owner.path) as db:db.execute("UPDATE checkpoints SET snapshot='{}' WHERE generation=4")
    with pytest.raises(Refusal):owner.verify()

def test_sqlite_event_factor_tampering_detected(owner):
    fill(owner)
    with sqlite3.connect(owner.path) as db:db.execute("UPDATE events SET body='{}' WHERE generation=4")
    with pytest.raises(Refusal):owner.verify()

def test_sqlite_active_projection_tampering_detected(owner):
    fill(owner)
    with sqlite3.connect(owner.path) as db:db.execute("UPDATE active SET revision=57 WHERE family='CC'")
    with pytest.raises(Refusal):owner.verify()

def test_json_roundtrip_rejects_forged_case_commit(owner):
    x=issue('CC',1)
    rec=x.record();rec['case']['opportunities'][0]['marks']=[-1.5]
    with pytest.raises(Refusal):Revision.parse(rec)

def test_bad_replay_metadata_or_unknown_fields(owner):
    x=issue('CC',1)
    rec=x.record();rec['unregistered']='value'
    with pytest.raises(Refusal):Revision.parse(rec)

def test_synthetic_source_can_be_corrected_and_rereplayed_without_raw_replay_count(owner):
    fill(owner)
    out=owner.commit(issue('CC',2,'ACTIVE',reading=.45,count=2),expected_generation=4)
    assert out['snapshot']['source_revisions']=={'HG':1,'C':1,'O':1,'CC':2}
    assert out['snapshot']['result']['raw_roots_used_once']
    assert ClockPosteriorOwner(owner.path).verify()['generation']==5

def test_original_C_can_be_revised_after_clocked_data_is_seen(owner):
    fill(owner)
    x=owner.commit(issue('C',2,'SCHEDULED_MISSING'),expected_generation=4)
    assert x['snapshot']['source_revisions']['C']==2
    independent({f:issue(f,2 if f=='C' else 1,'SCHEDULED_MISSING' if f=='C' else 'ACTIVE').case for f in ('HG','C','O')},
          issue('CC',1).case,'SHARED_CLOCK',x['snapshot']['result'])

@pytest.mark.parametrize('family',('HG','C','O','CC'))
def test_only_one_factor_per_active_raw_source(owner,family):
    fill(owner)
    out=owner.commit(issue(family,2,'ACTIVE'),expected_generation=4)
    assert out['snapshot']['result']['raw_roots_used_once']
    assert out['snapshot']['source_revisions'][family]==2

@pytest.mark.parametrize('model',('SHARED_CLOCK','INDEPENDENT_CLOCK'))
def test_law_lock_is_separate_per_journal(tmp_path,model):
    db=ClockPosteriorOwner(tmp_path/(model+'.db'),kind=model)
    fill(db)
    assert db.verify()['snapshot']['result']['model_kind']==model
    assert db.verify()['snapshot']['model_card_digest']==CARD_SHA[model]
