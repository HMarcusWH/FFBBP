"""Source, raw-root, full-posterior, cross-model and fail-closed controls."""
from __future__ import annotations
from pathlib import Path
import copy,json,os,sqlite3,subprocess,sys,math
import pytest
from ffbbp.d24bb_clock_journal import issue,ClockPosteriorOwner
from ffbbp.d24bb_registered_clock import calculate,make_clock_source
from ffbbp.p1_d24bb_clock_owner import P1D24BBClockOwner,Refusal,model_profile
from ffbbp.p1_profile_gateway import (open_owner,register,PROFILE_CARDS,
    Refusal as GatewayRefusal)
from tools.verify_p1_d24bb_cold import verify,Refusal as AuditRefusal

FAMS=('HG','C','O','CC')

def make(tmp_path):
    db=tmp_path/'d24bb.db';owner=open_owner('D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1',db,create=True)
    receipts=[]
    for i,fam in enumerate(FAMS):
        receipts.append(owner.commit(issue(fam,1),expected_generation=i))
    return owner,receipts


def test_first_complete_joint_and_independent_full_oracle(tmp_path):
    owner,receipts=make(tmp_path)
    assert receipts[-1]['verification']['coordinates']==10000
    result=verify(owner.path)
    assert result['complete_generations']==1 and result['events_reviewed']==4
    assert result['complete_coordinates_checked']==10000
    assert result['max_absolute_coordinate_difference']<5e-14
    with sqlite3.connect(owner.path) as c:
        p=json.loads(c.execute('SELECT projection_json FROM p1_d24bb_binding WHERE generation=4').fetchone()[0])
    assert p['physical_transition_epoch_ids']==[0,1]
    assert p['O_reported_t2_conditions_on_state_epoch']==1
    assert p['clocked_t_half_does_not_create_a_transition']
    assert p['cross_epoch_clock_factor']['integrated_at_path_level_before_normalization']
    assert len(p['native_opportunities'])==10
    assert {x['status'] for x in p['native_opportunities']}>={'ACTIVE_EMPTY','ACTIVE_MARKED','SCHEDULED_MISSING'}
    assert len(p['factors'])==5
    assert owner.verify_p1()['full_joint_coordinate_count']==10000
    assert model_profile().admission_status=='SCOPED_SYNTHETIC_REFERENCE'


def test_shared_clock_vs_independent_model_not_equivalent(tmp_path):
    owner,_=make(tmp_path)
    with sqlite3.connect(owner.path) as c:
        events=[json.loads(row[0]) for row in c.execute('SELECT body FROM events ORDER BY generation')]
    by={e['family']:e['case'] for e in events}
    native={f:by[f] for f in ('HG','C','O')}
    shared,_=calculate(native,by['CC'],'SHARED_CLOCK')
    independent,_=calculate(native,by['CC'],'INDEPENDENT_CLOCK')
    assert not math.isclose(shared['evidence_density'],independent['evidence_density'],rel_tol=1e-5)
    assert shared['clock_model_calibrated_with_real_timestamp_data'] is False
    with pytest.raises((Refusal,GatewayRefusal)):
        open_owner('D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1',tmp_path/'other.db',create=True,
                   trust_root={'fake':'N29'})
    with pytest.raises(Refusal):P1D24BBClockOwner(tmp_path/'different.db',kind='INDEPENDENT_CLOCK')


def test_two_source_corrections_replay_and_supersession(tmp_path):
    owner,_=make(tmp_path)
    old=owner.verify_p1()['snapshot']['result']['evidence_density']
    owner.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=4)
    owner.commit(issue('C',2,'UNAVAILABLE'),expected_generation=5)
    result=verify(owner.path)
    assert result['events_reviewed']==6 and result['complete_generations']==3
    assert result['complete_coordinates_checked']==30000
    assert owner.verify_p1()['generation']==6
    assert owner.verify_p1()['snapshot']['result']['evidence_density']!=old
    reopened=open_owner('D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1',owner.path)
    assert reopened.verify_p1()['generation']==6
    with sqlite3.connect(owner.path) as c:
        p=json.loads(c.execute('SELECT projection_json FROM p1_d24bb_binding WHERE generation=6').fetchone()[0])
    assert any(x['channel_id']=='C' and x['status']=='UNAVAILABLE' for x in p['native_opportunities'])
    assert all(x['raw_event_id'] is None for x in p['native_opportunities'] if x['status']=='UNAVAILABLE')

@pytest.mark.parametrize('name',('AFTER_PREPARE','AFTER_P1_BINDING_BEFORE_CHECKPOINT','AFTER_CHECKPOINT_BEFORE_COMMIT'))
def test_transaction_rollback_and_retry(tmp_path,name):
    owner,_=make(tmp_path)
    def fail(at):
        if at==name:raise RuntimeError('INJECTED_FAILURE')
    with pytest.raises(RuntimeError):
        owner.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=4,fail_at=fail)
    with sqlite3.connect(owner.path) as c:
        assert c.execute('SELECT COUNT(*) FROM p1_d24bb_binding').fetchone()[0]==4
        assert c.execute('SELECT COUNT(*) FROM events').fetchone()[0]==4
        assert c.execute('SELECT COUNT(*) FROM checkpoints').fetchone()[0]==5
    assert owner.verify_p1()['generation']==4
    owner.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=4)
    assert verify(owner.path)['complete_generations']==2


def test_stale_source_and_idempotent_exact_revision(tmp_path):
    owner,receipts=make(tmp_path)
    old=owner.commit(issue('CC',1),expected_generation=4)
    assert old['idempotent']
    with pytest.raises(Refusal):owner.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=3)
    assert owner.verify_p1()['generation']==4
    with pytest.raises(Refusal):owner.commit(issue('CC',3,'SCHEDULED_MISSING'),expected_generation=4)
    assert owner.verify_p1()['generation']==4


def test_unregistered_source_and_wrong_family(tmp_path):
    owner,_=make(tmp_path)
    with pytest.raises((ValueError,Refusal)):
        owner.commit(issue('CC',2,exposure_a=float('nan')),expected_generation=4)
    with pytest.raises(GatewayRefusal):open_owner('N29_D24BB_MIXED_POSTERIOR',tmp_path/'bad',create=True)
    with pytest.raises(GatewayRefusal):open_owner('D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1',owner.path,baseline={'N29':True})
    assert register()['D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1']['clock']=='DISCRETE_LATENT_EPOCH_SHARED_2_5_3_5'


def test_legacy_writer_cannot_skip_full_contract(tmp_path):
    owner,_=make(tmp_path)
    legacy=ClockPosteriorOwner(owner.path)
    with pytest.raises((sqlite3.IntegrityError,Refusal,ValueError)):
        legacy.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=4)
    assert owner.verify_p1()['generation']==4
    # Existing legacy-only journal cannot be implicitly claimed as P1-bound.
    path=tmp_path/'legacy.db';ClockPosteriorOwner(path)
    with pytest.raises(Refusal):P1D24BBClockOwner(path)


def test_guarded_mutation_of_binding_row(tmp_path):
    owner,_=make(tmp_path)
    with sqlite3.connect(owner.path) as c:
        with pytest.raises(sqlite3.IntegrityError):
            c.execute('UPDATE p1_d24bb_binding SET projection_sha=? WHERE generation=4',('0'*64,))
    assert verify(owner.path)['complete_generations']==1


def test_forged_full_joint_even_with_recomputed_hash_rejected(tmp_path):
    owner,_=make(tmp_path)
    with sqlite3.connect(owner.path) as c:
        c.execute('DROP TRIGGER p1_d24bb_no_update')
        row=c.execute('SELECT full_joint_json FROM p1_d24bb_binding WHERE generation=4').fetchone()[0]
        data=json.loads(row)
        data['coordinates'][0]['probability_binary64_hex']=float(0.01).hex()
        new=json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
        from hashlib import sha256
        c.execute('UPDATE p1_d24bb_binding SET full_joint_json=?,full_joint_sha=? WHERE generation=4',
                  (new,sha256(new.encode()).hexdigest()))
    with pytest.raises((AuditRefusal,Refusal)):verify(owner.path)
    with pytest.raises(Refusal):owner.verify_p1()


def test_forged_clock_source_status_binding_rejected(tmp_path):
    owner,_=make(tmp_path)
    with sqlite3.connect(owner.path) as c:
        c.execute('DROP TRIGGER p1_d24bb_no_update')
        p=json.loads(c.execute('SELECT projection_json FROM p1_d24bb_binding WHERE generation=4').fetchone()[0])
        p['clocked_opportunities'][1]['status']='UNAVAILABLE'
        new=json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
        from hashlib import sha256
        c.execute('UPDATE p1_d24bb_binding SET projection_json=?,projection_sha=? WHERE generation=4',
                  (new,sha256(new.encode()).hexdigest()))
    with pytest.raises(AuditRefusal):verify(owner.path)


def test_no_time_or_source_conflation(tmp_path):
    owner,_=make(tmp_path)
    with sqlite3.connect(owner.path) as c:
        p=json.loads(c.execute('SELECT projection_json FROM p1_d24bb_binding WHERE generation=4').fetchone()[0])
    assert p['cross_epoch_clock_factor']['clock_support']==[0,1]
    assert p['clocked_opportunities'][0]['recorded_time']==0.5
    assert {x['epoch_id'] for x in p['epochs']}=={0,1}
    assert {x['epoch_id'] for x in p['native_opportunities']}=={0,1}
    assert not any('clocked' in x['channel_id'].lower() for x in p['native_opportunities'])


def test_process_death_before_commit_recoverable(tmp_path):
    owner,_=make(tmp_path)
    helper='''
import os
from ffbbp.p1_d24bb_clock_owner import P1D24BBClockOwner
from ffbbp.d24bb_clock_journal import issue
o=P1D24BBClockOwner(os.environ['DB'])
def kill(where):
 if where=='AFTER_CHECKPOINT_BEFORE_COMMIT':os._exit(71)
o.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=4,fail_at=kill)
'''
    env={**os.environ,'DB':str(owner.path),'PYTHONPATH':str(Path(__file__).parent.parent),
         'PYTHONDONTWRITEBYTECODE':'1'}
    p=subprocess.run([sys.executable,'-c',helper],env=env,capture_output=True,text=True,timeout=15)
    assert p.returncode==71,p.stderr
    with sqlite3.connect(owner.path) as c:
        assert c.execute('SELECT COUNT(*) FROM events').fetchone()[0]==4
        assert c.execute('SELECT COUNT(*) FROM p1_d24bb_binding').fetchone()[0]==4
        assert c.execute('SELECT COUNT(*) FROM checkpoints').fetchone()[0]==5
    recovered=P1D24BBClockOwner(owner.path)
    assert verify(recovered.path)['complete_generations']==1
    recovered.commit(issue('CC',2,'SCHEDULED_MISSING'),expected_generation=4)
    assert verify(recovered.path)['complete_generations']==2

def test_model_source_pin_prevents_silent_dependency_switch(monkeypatch):
    from ffbbp import p1_d24bb_clock_owner as m
    monkeypatch.setitem(m.MODULE_PINS,'d24bb_registered_clock.py','0'*64)
    with pytest.raises(Refusal):m.model_profile()


def test_forged_factor_commitment_even_with_consistent_row_hash(tmp_path):
    owner,_=make(tmp_path)
    with sqlite3.connect(owner.path) as c:
        c.execute('DROP TRIGGER p1_d24bb_no_update')
        p=json.loads(c.execute('SELECT projection_json FROM p1_d24bb_binding WHERE generation=4').fetchone()[0])
        p['factor_commitment']='0'*64
        new=json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
        from hashlib import sha256
        c.execute('UPDATE p1_d24bb_binding SET projection_json=?,projection_sha=? WHERE generation=4',
                  (new,sha256(new.encode()).hexdigest()))
    with pytest.raises(AuditRefusal):verify(owner.path)
