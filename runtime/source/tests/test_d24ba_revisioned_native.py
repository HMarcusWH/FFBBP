from __future__ import annotations
from dataclasses import replace
from copy import deepcopy
from pathlib import Path
import os,sqlite3,subprocess,sys,json,tempfile
import pytest
from ffbbp.d24ba_revisioned_native import NativeRevision,NativePosteriorOwner,Refusal,issue,snapshot,MODEL_DIGEST,ROLE,CLOCK
from ffbbp.d24ba_native_joint import calculate,native_case,MEASURES
from tools.verify_d24ba_independent import review

@pytest.fixture
def owner(tmp_path):return NativePosteriorOwner(tmp_path/'db.sqlite3')

def complete(owner,modes=('ACTIVE','ACTIVE','ACTIVE')):
    out=[]
    for i,(family,mode) in enumerate(zip(('HG','C','O'),modes)):
        out.append(owner.commit(issue(family,1,mode),expected_generation=i))
    return out

def test_initial_prior_declines_joint_posterior(owner):
    x=owner.verify()
    assert x['generation']==0 and x['snapshot']['status']=='PARTIAL_SOFT_ONLY'
    assert sorted(x['snapshot']['missing'])==['C','HG','O']

def test_three_native_sources_produce_one_joint_posterior(owner):
    xs=complete(owner)
    assert [x['snapshot']['status'] for x in xs]==['PARTIAL_SOFT_ONLY','PARTIAL_SOFT_ONLY','JOINT_SYNTHETIC_SOFT_ONLY']
    b={f:native_case(f,'ACTIVE') for f in ('HG','C','O')}
    assert xs[-1]['snapshot']['result']==calculate(b,return_joint=False).report
    assert review(b,xs[-1]['snapshot']['result'])
    assert owner.verify()['snapshot']==xs[-1]['snapshot']

def test_source_correction_replaces_likelihood_not_double_counts(owner):
    complete(owner)
    r=owner.commit(issue('HG',2,'UNAVAILABLE'),expected_generation=3)
    b={'HG':native_case('HG','UNAVAILABLE'),'C':native_case('C'),'O':native_case('O')}
    assert r['snapshot']['result']==calculate(b,return_joint=False).report
    assert review(b,r['snapshot']['result'])
    assert r['generation']==4
    assert owner.verify()['generation']==4

def test_all_three_families_correction_and_independent_replay(owner):
    complete(owner,('UNAVAILABLE','ACTIVE','SCHEDULED_MISSING'))
    corr=[('O','ACTIVE'),('C','UNAVAILABLE'),('HG','ACTIVE')]
    modes={'HG':'UNAVAILABLE','C':'ACTIVE','O':'SCHEDULED_MISSING'}
    for i,(f,mode) in enumerate(corr,4):
        modes[f]=mode
        r=owner.commit(issue(f,2,mode),expected_generation=i-1)
        b={fam:native_case(fam,modes[fam]) for fam in ('HG','C','O')}
        review(b,r['snapshot']['result'])
    assert owner.verify()['generation']==6
    reopened=NativePosteriorOwner(owner.path)
    assert reopened.verify()==owner.verify()

def test_idempotent_retry_does_not_duplicate_raw_evidence(owner):
    event=issue('HG',1,'UNAVAILABLE')
    r=owner.commit(event,expected_generation=0)
    idem=owner.commit(event,expected_generation=0)
    assert idem['idempotent'] and idem['generation']==1
    assert owner.verify()['generation']==1

def test_same_revision_conflict_rejected(owner):
    owner.commit(issue('C',1,'ACTIVE'),expected_generation=0)
    with pytest.raises(Refusal):owner.commit(issue('C',1,'UNAVAILABLE'),expected_generation=1)

def test_stale_generation_and_skipped_revision_rejected(owner):
    owner.commit(issue('HG',1),expected_generation=0)
    with pytest.raises(Refusal):owner.commit(issue('C',1),expected_generation=0)
    with pytest.raises(Refusal):owner.commit(issue('HG',3),expected_generation=1)

def test_noncanonical_supersedes_rejected(owner):
    owner.commit(issue('HG',1),expected_generation=0)
    with pytest.raises(Refusal):owner.commit(replace(issue('HG',2),supersedes=None),expected_generation=1)

def test_clock_uncertainty_refused(owner):
    with pytest.raises(Refusal):owner.commit(replace(issue('C',1),clock_contract='GAUSSIAN_JITTER_ESTIMATE'),expected_generation=0)

def test_worker_oracle_or_empirical_source_role_refused(owner):
    with pytest.raises(Refusal):owner.commit(replace(issue('O',1),role='ORACLE_READ_ALL'),expected_generation=0)
    with pytest.raises(Refusal):owner.commit(replace(issue('O',1),role='PRODUCTION_PERMITTED'),expected_generation=0)

def test_provenance_model_digest_base_measure_refused(owner):
    for mutation in ({'model_digest':'not-a-model'}, {'base_measure':'DISCRETE_BINARY'}, {'event_epoch':0}):
        with pytest.raises(Refusal):owner.commit(replace(issue('C',1),**mutation),expected_generation=0)

def test_fake_source_contents_even_with_digest_recalculated_refused(owner):
    x=issue('HG',1)
    y=deepcopy(x.case)
    y['epochs'][1]['opportunities'][0]['marks']=[-0.20]
    from ffbbp_research_reference import w3_joint_tiny as W
    y['case_sha256']=W.source_case_digest({k:v for k,v in y.items() if k!='case_sha256'})
    with pytest.raises(Refusal):owner.commit(replace(x,case=y),expected_generation=0)

def test_corrupted_checkpoint_fail_closed(owner):
    complete(owner)
    con=sqlite3.connect(owner.path)
    con.execute("UPDATE checkpoints SET snapshot='{}' WHERE generation=3")
    con.commit();con.close()
    with pytest.raises(Refusal):owner.verify()

def test_corrupted_event_chain_fail_closed(owner):
    complete(owner)
    con=sqlite3.connect(owner.path)
    con.execute("UPDATE events SET body_sha='deadbeef' WHERE generation=2")
    con.commit();con.close()
    with pytest.raises(Refusal):NativePosteriorOwner(owner.path)

def test_corrupted_active_projection_fail_closed(owner):
    complete(owner)
    con=sqlite3.connect(owner.path)
    con.execute("UPDATE active SET revision=20 WHERE family='O'")
    con.commit();con.close()
    with pytest.raises(Refusal):owner.verify()

@pytest.mark.parametrize('point',['AFTER_PREPARE','AFTER_EVENT_AND_ACTIVE','AFTER_CHECKPOINT_BEFORE_COMMIT'])
def test_exception_causes_full_rollback(point,owner):
    owner.commit(issue('HG',1),expected_generation=0)
    def fault(x):
        if x==point:raise RuntimeError('injected failure')
    with pytest.raises(RuntimeError):owner.commit(issue('C',1),expected_generation=1,fault_hook=fault)
    assert owner.verify()['generation']==1
    assert owner.verify()['active_families']==['HG']

def test_exception_after_commit_may_already_be_durable(owner):
    with pytest.raises(RuntimeError):
        owner.commit(issue('HG',1),expected_generation=0,fault_hook=lambda x: (_ for _ in ()).throw(RuntimeError('post-commit crash')) if x=='AFTER_COMMIT' else None)
    assert NativePosteriorOwner(owner.path).verify()['generation']==1

def test_separately_versioned_family_source_revisions_no_implicit_posterior_score_multiplication():
    a=issue('HG',1);b=issue('C',1);c=issue('O',1)
    assert a.record()['source_sha256']!=b.record()['source_sha256']!=c.record()['source_sha256']
    assert {a.base_measure,b.base_measure,c.base_measure}==set(MEASURES.values())
    assert a.record()['case']['source_class']=='SYNTHETIC_TEST_ONLY'
    assert NativeRevision.parse(a.record())==a

def test_bad_event_encoding_refused():
    bad=issue('O',1).record();bad['case']['source_sha256']='NOT_THE_SOURCE'
    with pytest.raises(Refusal):NativeRevision.parse(bad)

@pytest.mark.parametrize('fault_point', ['AFTER_EVENT_AND_ACTIVE','AFTER_CHECKPOINT_BEFORE_COMMIT','AFTER_COMMIT'])
def test_real_process_exit_atomic_journal(fault_point,tmp_path):
    db=tmp_path/(fault_point+'.db')
    subprocess_code='''
from ffbbp.d24ba_revisioned_native import NativePosteriorOwner,issue
import os,sys
p=NativePosteriorOwner(sys.argv[1]);p.commit(issue('HG',1),expected_generation=0,
  fault_hook=lambda x:os._exit(93) if x==sys.argv[2] else None)
'''
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]),'OPENBLAS_NUM_THREADS':'1'}
    rc=subprocess.run([sys.executable,'-c',subprocess_code,str(db),fault_point],env=env,timeout=20)
    assert rc.returncode==93
    recovered=NativePosteriorOwner(db)
    expected=1 if fault_point=='AFTER_COMMIT' else 0
    assert recovered.verify()['generation']==expected
    if expected==0:
        assert recovered.commit(issue('HG',1),expected_generation=0)['generation']==1

def test_late_revision_outside_one_epoch_replay_refused(owner):
    owner.commit(issue('HG',1),expected_generation=0)
    # This specific frozen source has corrections at 1 and O at 2; an O
    # correction cannot be backdated to epoch 0 with the wrong source clock.
    with pytest.raises(Refusal):owner.commit(replace(issue('O',1),event_epoch=0),expected_generation=1)
