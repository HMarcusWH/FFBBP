"""Scoped contract + independent rational recomputation for D24AZ.

No native W3/W4, unsigned source data or unsupported scientific accuracy.
"""
import copy
import json
import os
import sqlite3
import subprocess
import sys
from dataclasses import replace
from fractions import Fraction as Q
from itertools import product

import pytest

from ffbbp.d24ay_hgco_typed_pilot import SourceCase, SourceOpportunity, Refusal, example_model, example_factors, MODEL_ID, INDEPENDENCE
from ffbbp.d24az_revisioned_ledger import (
    DurablePosteriorOwner, FactorRevision, issue_synthetic_revision, parse_case,
    parse_proposal, stable_json, proposal_record, source_record, recompute,
)


def owner(path, lag=1):return DurablePosteriorOwner(path, max_lag_epochs=lag)


def run_standard(tmp_path, status='ACTIVE'):
    p=tmp_path/'journal.sqlite'; o=owner(p)
    commits=[issue_synthetic_revision('AB0',1,b_status=status),
             issue_synthetic_revision('C1',1),issue_synthetic_revision('O1',1)]
    for g,commit in enumerate(commits):o.commit(commit,expected_generation=g)
    return o,commits


def independent_oracle(records):
    """Independent source-law expression, not calling runtime's recompute path."""
    weights=[]; states=list(product((0,1), repeat=4))
    for h,g,c,o in states:
        w=Q(1+2*(h==g)+3*(h==c)+4*(g==o))
        for record in records:
            obs=record.source_case.blocks()[record.block_id]
            port=obs[0].port
            if port=='JOINT_SENSOR':
                total=Q(0)
                for u,prior_u in ((0,Q(2,5)),(1,Q(3,5))):
                    pp=prior_u
                    for op in obs:
                        if op.status=='UNAVAILABLE':continue
                        pp1=Q(2+h+g+u,8) if op.sensor=='A' else Q(1+g+o+u,8)
                        if op.status=='SCHEDULED_MISSING': pp*=Q(2+g+u,8)
                        elif op.marks==(Q(1),):pp*=pp1
                        elif op.marks==(Q(0),):pp*=(1-pp1)
                        else:pp*=Q(1,2)*(1-pp1)
                    total+=pp
                w*=total
            elif port=='EXPOSURE_COUNT':
                op=obs[0]
                if op.status=='UNAVAILABLE':factor=Q(1)
                elif op.status=='SCHEDULED_MISSING':factor=Q(1+c,4)
                elif op.exposure==0:factor=Q(1)
                else:
                    p=Q(1+2*c+h,8)
                    factor={0:(1-p)**2,1:2*p*(1-p),2:p*p}[int(op.marks[0])]
                w*=factor
            elif port=='INVERSE_OPERATOR':
                op=obs[0];p=Q(2+2*o+g+c,8)
                if op.status=='UNAVAILABLE': factor=Q(1)
                elif op.status=='SCHEDULED_MISSING': factor=Q(1+o,4)
                else:factor=p if op.marks==(Q(1),) else 1-p
                w*=factor
            else:raise AssertionError('unknown source law')
        weights.append(w)
    denom=sum(weights,Q(0));post=tuple(w/denom for w in weights)
    prior_denominator=sum((Q(1+2*(h==g)+3*(h==c)+4*(g==o)) for h,g,c,o in states),Q(0))
    return denom/prior_denominator,post


def reissue(record, *, updates=None, derived_roots=None):
    """Build intentionally changed but internally consistent source factor for red-team tests."""
    s=record.source_case
    items=[]
    for q in s.observations:
        vals=(updates or {}).get(q.sensor,{})
        items.append(replace(q,**vals))
    raw=SourceCase(MODEL_ID,s.source_revision,'SYNTHETIC_TEST_ONLY',tuple(items),
        tuple(s.derived_raw_roots if derived_roots is None else derived_roots),(),INDEPENDENCE)
    p=example_factors(example_model(),raw)[0]
    sealed=replace(raw,factor_commitments=((record.block_id,p.table_sha256),))
    p=example_factors(example_model(),sealed)[0]
    return replace(record,source_case=sealed,proposal=p)


@pytest.mark.parametrize('status',['ACTIVE','UNAVAILABLE','SCHEDULED_MISSING'])
def test_independent_rational_posterior(tmp_path,status):
    ledger,revs=run_standard(tmp_path,status)
    evidence,post=independent_oracle(revs)
    snap=ledger.verify()['snapshot']
    assert Q(snap['evidence'])==evidence
    assert tuple(Q(x) for x in snap['posterior'])==post
    assert sum(post)==1
    assert ledger.verify()['generation']==3


def test_corrected_source_revision_replaces_not_multiplies(tmp_path):
    ledger,revs=run_standard(tmp_path)
    prev=ledger.verify()['snapshot']['evidence']
    corrected=issue_synthetic_revision('AB0',2,b_status='UNAVAILABLE')
    result=ledger.commit(corrected,expected_generation=3)
    assert result['generation']==4
    assert result['snapshot']['evidence']!=prev
    assert Q(result['snapshot']['evidence'])==independent_oracle([corrected,revs[1],revs[2]])[0]
    assert result['snapshot']['active_blocks'][0]['revision']==2
    assert len(result['snapshot']['active_blocks'])==3
    assert owner(ledger.path).verify()==ledger.verify()
    conn=sqlite3.connect(ledger.path)
    assert conn.execute('SELECT count(*) FROM events').fetchone()[0]==4
    assert conn.execute('SELECT count(*) FROM active').fetchone()[0]==3
    conn.close()


def test_replay_last_good_value_revision_3(tmp_path):
    ledger,revs=run_standard(tmp_path)
    corrected=issue_synthetic_revision('AB0',2,b_status='UNAVAILABLE')
    ledger.commit(corrected,expected_generation=3)
    restored=issue_synthetic_revision('AB0',3,b_status='ACTIVE')
    result=ledger.commit(restored,expected_generation=4)
    assert Q(result['snapshot']['evidence'])==independent_oracle(revs)[0]
    assert result['generation']==5


def test_duplicate_retry_idempotent_after_owner_moves(tmp_path):
    ledger,revs=run_standard(tmp_path)
    old=ledger.verify()
    result=ledger.commit(revs[0],expected_generation=0)
    assert result['idempotent']
    assert result['generation']==old['generation']
    assert ledger.verify()==old


def test_conflicting_revision_refused(tmp_path):
    ledger,revs=run_standard(tmp_path)
    changed=issue_synthetic_revision('AB0',1,b_status='UNAVAILABLE')
    with pytest.raises(Refusal,match='same source revision'):ledger.commit(changed,expected_generation=3)
    with pytest.raises(Refusal,match='correction'):ledger.commit(issue_synthetic_revision('AB0',3),expected_generation=3)
    assert ledger.verify()['generation']==3


def test_stale_generation_refused(tmp_path):
    ledger,_=run_standard(tmp_path)
    with pytest.raises(Refusal,match='stale expected'):ledger.commit(issue_synthetic_revision('AB0',2),expected_generation=2)
    assert ledger.verify()['generation']==3


def test_shared_nuisance_factor_split_refused(tmp_path):
    db=owner(tmp_path/'j.db')
    db.commit(issue_synthetic_revision('AB0',1),expected_generation=0)
    altered=reissue(issue_synthetic_revision('C1',1),updates={'COUNT':{'shared_nuisance':'nuisance-epoch0','epoch':0}})
    altered=replace(altered,physical_time=Q(0))
    with pytest.raises(Refusal,match='shared co-timed nuisance'):db.commit(altered,expected_generation=1)
    assert db.verify()['generation']==1


def test_duplicated_raw_origin_from_derived_port_refused(tmp_path):
    db=owner(tmp_path/'j.db')
    db.commit(issue_synthetic_revision('AB0',1),expected_generation=0)
    derived=reissue(issue_synthetic_revision('C1',1),updates={'COUNT':{'raw_root':'camera-A0'}})
    with pytest.raises(Refusal,match='raw origin'):db.commit(derived,expected_generation=1)
    assert db.verify()['generation']==1


def test_cross_root_derived_parents_refused(tmp_path):
    illegal=issue_synthetic_revision('C1',1)
    illegal=replace(illegal,derived_edges=(('derived-crop',('camera-A0',)),))
    db=owner(tmp_path/'j.db')
    with pytest.raises(Refusal,match='DAG'):db.commit(illegal,expected_generation=0)
    assert db.verify()['generation']==0


def test_valid_local_derived_feature_does_not_add_evidence(tmp_path):
    x=issue_synthetic_revision('AB0',1,derived_edges=(('A-appearance',('camera-A0',)),
        ('A-pose',('camera-A0','A-appearance'))))
    db=owner(tmp_path/'j.db')
    result=db.commit(x,expected_generation=0)
    assert result['active_blocks']==1
    assert db.verify()['snapshot']['evidence']==str(independent_oracle([x])[0])


def test_derived_cycle_refused(tmp_path):
    x=issue_synthetic_revision('AB0',1)
    y=replace(x,derived_edges=(('crop',('pose',)),('pose',('crop',))))
    with pytest.raises(Refusal,match='DAG'):owner(tmp_path/'j.db').commit(y,expected_generation=0)


def test_nonpositive_total_evidence_refused_no_mutation(tmp_path):
    x=issue_synthetic_revision('AB0',1)
    bad=replace(x,proposal=replace(x.proposal,likelihoods=tuple(Q(0) for _ in x.proposal.likelihoods)))
    from ffbbp.d24ay_hgco_typed_pilot import SourceCase
    fake_source=replace(bad.source_case,factor_commitments=((bad.block_id,bad.proposal.table_sha256),))
    bad=replace(bad,source_case=fake_source,proposal=replace(bad.proposal,source_case_sha256=fake_source.case_sha256))
    db=owner(tmp_path/'j.db')
    with pytest.raises(Refusal,match='nonpositive total evidence'):db.commit(bad,expected_generation=0)
    assert db.verify()['generation']==0


def test_source_content_commitment_mutation_refused(tmp_path):
    x=issue_synthetic_revision('AB0',1)
    changed=replace(x,proposal=replace(x.proposal,likelihoods=(Q(1),)+x.proposal.likelihoods[1:]))
    with pytest.raises(Refusal,match='hash/type/port'):owner(tmp_path/'j.db').commit(changed,expected_generation=0)


def test_unsupported_worker_role_refused(tmp_path):
    x=replace(issue_synthetic_revision('AB0',1),worker_role='POSTERIOR_FROM_MODEL')
    with pytest.raises(Refusal,match='worker role'):owner(tmp_path/'j.db').commit(x,expected_generation=0)


def test_uncertain_clock_refused(tmp_path):
    x=replace(issue_synthetic_revision('AB0',1),clock_contract='UNIFORM_PLUS_MINUS_ONE')
    with pytest.raises(Refusal,match='UNCERTAIN_CLOCK_NOT_MARGINALIZED'):owner(tmp_path/'j.db').commit(x,expected_generation=0)


def test_epoch_clock_same_time_refusal(tmp_path):
    ledger=owner(tmp_path/'j.db')
    ledger.commit(issue_synthetic_revision('C1',1,physical_time=Q(1)),expected_generation=0)
    with pytest.raises(Refusal,match='co-epoch physical clock'):
        ledger.commit(issue_synthetic_revision('O1',1,physical_time=Q(2)),expected_generation=1)


def test_out_of_sequence_within_lag_allowed(tmp_path):
    db=owner(tmp_path/'j.db')
    db.commit(issue_synthetic_revision('C1',1),expected_generation=0)
    result=db.commit(issue_synthetic_revision('AB0',1),expected_generation=1)
    assert result['generation']==2
    assert Q(result['snapshot']['evidence'])==independent_oracle([
        issue_synthetic_revision('AB0',1),issue_synthetic_revision('C1',1)])[0]


def test_late_observation_beyond_lag_explicit_refusal(tmp_path):
    db=owner(tmp_path/'j.db',lag=0)
    db.commit(issue_synthetic_revision('O1',1),expected_generation=0)
    with pytest.raises(Refusal,match='bounded replay lag'):
        db.commit(issue_synthetic_revision('AB0',1),expected_generation=1)


def test_physical_time_reversal_refused(tmp_path):
    db=owner(tmp_path/'j.db')
    db.commit(issue_synthetic_revision('AB0',1,physical_time=Q(3)),expected_generation=0)
    with pytest.raises(Refusal,match='physical epoch order'):
        db.commit(issue_synthetic_revision('C1',1,physical_time=Q(2)),expected_generation=1)


def test_owner_model_digest_frozen(tmp_path):
    db=owner(tmp_path/'j.db')
    model=example_model()
    updated=list(model.prior);updated[0],updated[1]=updated[1],updated[0]
    alt=replace(model, prior=tuple(updated))
    with pytest.raises(Refusal,match='model/profile/policy identity'):
        DurablePosteriorOwner(db.path,model=alt)


def test_tamper_checkpoint_detected(tmp_path):
    db=owner(tmp_path/'j.db');db.commit(issue_synthetic_revision('AB0',1),expected_generation=0)
    con=sqlite3.connect(db.path)
    con.execute('UPDATE checkpoints SET snapshot=? WHERE generation=1',('stuff',));con.commit();con.close()
    with pytest.raises(Refusal,match='snapshot/posterior mismatch'):db.verify()


def test_tamper_event_detected(tmp_path):
    db=owner(tmp_path/'j.db');db.commit(issue_synthetic_revision('AB0',1),expected_generation=0)
    con=sqlite3.connect(db.path)
    con.execute('UPDATE events SET body=? WHERE generation=1',('{}',));con.commit();con.close()
    with pytest.raises(Refusal,match='event chain'):db.verify()


def test_json_roundtrip_revision_exact(tmp_path):
    x=issue_synthetic_revision('AB0',1)
    assert FactorRevision.from_record(json.loads(stable_json(x.record())))==x
    assert parse_case(source_record(x.source_case))==x.source_case
    assert parse_proposal(proposal_record(x.proposal))==x.proposal


def test_sqlite_atomic_rollback_raised_exception(tmp_path):
    db=owner(tmp_path/'j.db')
    def failure(step):
        if step=='AFTER_CHECKPOINT_BEFORE_COMMIT':raise RuntimeError('power fault')
    with pytest.raises(RuntimeError,match='power fault'):
        db.commit(issue_synthetic_revision('AB0',1),expected_generation=0,fault_hook=failure)
    assert owner(db.path).verify()['generation']==0


@pytest.mark.parametrize('phase,expected_gen',[
    ('AFTER_PREPARE',0),('AFTER_EVENT_AND_ACTIVE',0),
    ('AFTER_CHECKPOINT_BEFORE_COMMIT',0),('AFTER_COMMIT',1)])
def test_real_process_exit_crash_atomicity(tmp_path,phase,expected_gen):
    dbpath=tmp_path/'crash.db';owner(dbpath)
    code='''import os,sys
from ffbbp.d24az_revisioned_ledger import DurablePosteriorOwner,issue_synthetic_revision
p,phase=sys.argv[1:]
db=DurablePosteriorOwner(p)
def kill(where):
 if where==phase:os._exit(73)
db.commit(issue_synthetic_revision('AB0',1),expected_generation=0,fault_hook=kill)
'''
    env={**os.environ,'PYTHONPATH':os.pathsep.join([os.path.join(os.path.dirname(__file__),'..'),os.environ.get('PYTHONPATH','')])}
    proc=subprocess.run([sys.executable,'-c',code,str(dbpath),phase],env=env,capture_output=True,text=True,timeout=15)
    assert proc.returncode==73,(proc.stderr,phase)
    db=owner(dbpath)
    snap=db.verify()
    assert snap['generation']==expected_gen
    assert Q(snap['snapshot']['evidence'])==(independent_oracle([issue_synthetic_revision('AB0',1)])[0] if expected_gen else Q(1))
    if not expected_gen: db.commit(issue_synthetic_revision('AB0',1),expected_generation=0)
    else:assert db.commit(issue_synthetic_revision('AB0',1),expected_generation=0)['idempotent']
    assert owner(dbpath).verify()['generation']==1


def test_recovery_preserves_missing_vs_unavailable(tmp_path):
    results=[]
    for mode in ('ACTIVE','UNAVAILABLE','SCHEDULED_MISSING'):
        db=owner(tmp_path/(mode+'.db'))
        db.commit(issue_synthetic_revision('AB0',1,b_status=mode),expected_generation=0)
        results.append(Q(db.verify()['snapshot']['evidence']))
    assert len(set(results))==3


def test_reopen_with_changed_lag_profile_refused(tmp_path):
    db=owner(tmp_path/'j.db',lag=1)
    with pytest.raises(Refusal,match='policy identity'):
        owner(db.path,lag=5)
