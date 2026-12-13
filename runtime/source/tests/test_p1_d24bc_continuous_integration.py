"""D24BC synthetic clock integration, fatal correctness refusals and recovery tests."""
from __future__ import annotations
import copy,json,math,os,sqlite3,subprocess,sys
from hashlib import sha256
from pathlib import Path
import pytest
from ffbbp import d24bc_source_authority as auth
from ffbbp import d24bc_signed_journal as old
from ffbbp import d24bc_continuous_clock as c
from ffbbp import d24ba_native_joint as base
from ffbbp.p1_d24bc_continuous_owner import P1D24BCContinuousOwner,Refusal,KIND,PROFILE_ID,model_profile
from ffbbp.p1_registered_profiles_v2 import open_owner,register,Refusal as GateRefusal
from tools.verify_p1_d24bc_independent import verify,Refusal as IndependentRefusal

FAMS=('HG','C','O','CC')

def event(fam,revision,**kw):
    return old.issue(fam,revision,signer=auth.test_signer_only() if fam=='CC' else None,**kw)

def populated(tmp_path):
    db=tmp_path/'clock.sqlite';o=open_owner(PROFILE_ID,db,create=True,trust_registry=auth.test_trust_registry())
    receipts=[]
    for i,fam in enumerate(FAMS):
        receipts.append(o.commit(event(fam,1),expected_generation=i))
    return o,receipts

def test_model_card_and_independent_clock_law_separation():
    p=model_profile();assert p.admission_status=='SCOPED_SYNTHETIC_REFERENCE'
    assert p.clock_law_id.startswith('D24BC_T_UNIFORM_0_2')
    assert PROFILE_ID in register()
    assert register()[PROFILE_ID]['real_clock_calibration_admitted'] is False
    assert 'D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1' in register()
    with pytest.raises(GateRefusal):open_owner('D24BC_AND_D24BB_MIXED',Path('/nonexistent'),create=True)

def test_complete_first_signed_posterior_and_time_semantics(tmp_path):
    o,receipts=populated(tmp_path)
    assert receipts[-1]['independent_review']['full_joint_coordinates_recomputed']==10000
    r=verify(o.path,KIND,o.trust)
    assert r['complete_generations']==1
    assert r['full_joint_coordinates_recomputed']==10000
    assert r['max_abs_coordinate_difference']<1e-13
    with sqlite3.connect(o.path) as db:
        p=json.loads(db.execute('SELECT projection_json FROM p1_d24bc_binding WHERE generation=4').fetchone()[0])
        j=json.loads(db.execute('SELECT full_joint_json FROM p1_d24bc_binding WHERE generation=4').fetchone()[0])
    assert p['physical_transition_epoch_ids']==[0,1]
    assert p['O_reported_t2_conditions_on_S1']
    assert p['t_integrated_before_path_normalization']
    assert p['continuous_T_is_not_a_physical_transition']
    assert p['clock_source']['time_support']==[0,2]
    assert p['clock_source']['shared_true_time']
    assert {x['status'] for x in p['native_opportunities']}>={'ACTIVE_EMPTY','ACTIVE_MARKED','SCHEDULED_MISSING'}
    assert len(p['factor_ledger'])==6
    assert j['coordinate_count']==10000
    assert j['not_full_continuous_T_posterior'] is True
    assert len(j['clock_bin_posterior_float64_hex'])==2
    assert all(x['epoch_id'] in (0,1) for x in p['factor_ledger'])
    assert p['cc_factor_epoch_id_is_administrative_only']

def test_two_corrections_and_stale_refusal(tmp_path):
    o,_=populated(tmp_path)
    old_e=o.verify_p1()['snapshot']['result']['evidence_density']
    o.commit(event('CC',2,b_status='SCHEDULED_MISSING',a_time=.66),expected_generation=4)
    o.commit(event('C',2,b_status='UNAVAILABLE'),expected_generation=5)
    after=o.verify_p1()
    assert after['generation']==6
    assert after['snapshot']['result']['evidence_density']!=old_e
    rr=verify(o.path,KIND,o.trust)
    assert rr['generations']==6 and rr['complete_generations']==3
    assert rr['full_joint_coordinates_recomputed']==30000
    with sqlite3.connect(o.path) as db:
        p=json.loads(db.execute('SELECT projection_json FROM p1_d24bc_binding WHERE generation=6').fetchone()[0])
    assert any(x['status']=='UNAVAILABLE' and x['channel_id']=='C' for x in p['native_opportunities'])
    assert p['clock_source']['B_scheduled_missing_has_reporting_likelihood']
    assert p['clock_source']['reports'][1]['timestamp_float64_hex'] is None
    again=open_owner(PROFILE_ID,o.path,trust_registry=auth.test_trust_registry())
    assert again.verify_p1()['generation']==6
    with pytest.raises(Refusal):o.commit(event('CC',3,a_time=.91),expected_generation=4)

def test_discrete_rival_differs_for_active_b():
    x=auth.sign_source(auth.create_unsigned_source(),signer=auth.test_signer_only())
    native={f:base.native_case(f,'ACTIVE') for f in base.FAMILIES}
    shared,_=c.calculate(native,x,kind=KIND,trust_registry=auth.test_trust_registry())
    ind,_=c.calculate(native,x,kind='INDEPENDENT_CONTINUOUS_TIME',trust_registry=auth.test_trust_registry())
    assert not math.isclose(shared['evidence_density'],ind['evidence_density'],rel_tol=1e-5)
    assert shared['real_timestamp_calibrated'] is False

def test_wrong_model_and_trust_never_silently_convert(tmp_path):
    with pytest.raises((GateRefusal,Refusal)):
        open_owner(PROFILE_ID,tmp_path/'forbidden.sqlite',create=True,trust_registry=auth.test_trust_registry(),trust_root={'N29':'x'})
    with pytest.raises(Refusal):P1D24BCContinuousOwner(tmp_path/'wrong.sqlite',kind='INDEPENDENT_CONTINUOUS_TIME',trust_registry=auth.test_trust_registry())
    with pytest.raises(GateRefusal):open_owner(PROFILE_ID,tmp_path/'no-key.sqlite',create=True)
    o,_=populated(tmp_path)
    with pytest.raises(Refusal):o.commit(event('CC',2,kind='INDEPENDENT_CONTINUOUS_TIME'),expected_generation=4)
    with pytest.raises((Refusal,old.Refusal)):
        P1D24BCContinuousOwner(o.path,trust_registry={auth.TEST_KEY_ID:'00'*32})
    with pytest.raises(GateRefusal):open_owner('D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1',o.path,trust_registry=auth.test_trust_registry())

def test_old_writer_cannot_bypass_p1_binding(tmp_path):
    o,_=populated(tmp_path)
    legacy=old.SignedPosteriorOwner(o.path,trust_registry=auth.test_trust_registry())
    with pytest.raises((sqlite3.IntegrityError,Refusal,old.Refusal)):
        legacy.commit(event('CC',2,b_status='SCHEDULED_MISSING'),expected_generation=4)
    assert o.verify_p1()['generation']==4
    path=tmp_path/'legacy_only.sqlite'
    old.SignedPosteriorOwner(path,trust_registry=auth.test_trust_registry())
    with pytest.raises(Refusal):P1D24BCContinuousOwner(path,trust_registry=auth.test_trust_registry())

def test_idempotent_exact_revision_and_conflict(tmp_path):
    o,_=populated(tmp_path)
    assert o.commit(event('CC',1),expected_generation=4)['idempotent']
    with pytest.raises(Refusal):o.commit(event('CC',1,a_time=.82),expected_generation=4)
    assert o.verify_p1()['generation']==4

@pytest.mark.parametrize('phase',('AFTER_PREPARE','AFTER_EVENT','AFTER_P1_BINDING_BEFORE_CHECKPOINT','AFTER_CHECKPOINT_BEFORE_COMMIT'))
def test_precommit_exception_rollback_and_retry(tmp_path,phase):
    o,_=populated(tmp_path)
    def fail(where):
        if where==phase:raise RuntimeError('intentional')
    with pytest.raises(RuntimeError):o.commit(event('CC',2,a_time=.62),expected_generation=4,fail_at=fail)
    with sqlite3.connect(o.path) as db:
        assert db.execute('SELECT COUNT(*) FROM events').fetchone()[0]==4
        assert db.execute('SELECT COUNT(*) FROM p1_d24bc_binding').fetchone()[0]==4
        assert db.execute('SELECT COUNT(*) FROM checkpoints').fetchone()[0]==5
    o.commit(event('CC',2,a_time=.62),expected_generation=4)
    assert o.verify_p1()['generation']==5

def test_sig_mutation_even_with_recomputed_source_digest_fails(tmp_path):
    o,_=populated(tmp_path)
    src=auth.create_unsigned_source(revision=2,a_time=.7)
    src['opportunities'][0]['timestamp']=.9
    src['source_sha256']=auth.digest({k:v for k,v in src.items() if k!='source_sha256'})
    e=event('CC',2)
    payload=copy.deepcopy(e.case)
    payload['unsigned_source']=src
    r=old.Revision('CC',2,1,payload,KIND,c.MODEL_SHA[KIND],auth.ROLE,1)
    with pytest.raises(auth.Refusal):o.commit(r,expected_generation=4)

def test_physical_clock_bad_measure_and_source_rights_refused(tmp_path):
    o,_=populated(tmp_path)
    src=auth.create_unsigned_source(revision=2)
    src['real_world_source_admitted']=True
    src['source_sha256']=auth.digest({k:v for k,v in src.items() if k!='source_sha256'})
    with pytest.raises(auth.Refusal):auth.validate_unsigned(src)
    with pytest.raises(auth.Refusal):auth.make_calibration(sigma_a=.0)

def test_immutable_table_trigger_rejects_mutation(tmp_path):
    o,_=populated(tmp_path)
    with sqlite3.connect(o.path) as db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute('UPDATE p1_d24bc_binding SET projection_sha=? WHERE generation=4',('0'*64,))
    assert verify(o.path,KIND,o.trust)['complete_generations']==1

def test_forged_joint_rehashed_still_rejected(tmp_path):
    o,_=populated(tmp_path)
    with sqlite3.connect(o.path) as db:
        db.execute('DROP TRIGGER p1_d24bc_no_update')
        raw=db.execute('SELECT full_joint_json FROM p1_d24bc_binding WHERE generation=4').fetchone()[0]
        full=json.loads(raw);full['coordinates'][0]['probability_binary64_hex']=(.05).hex()
        forged=json.dumps(full,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
        db.execute('UPDATE p1_d24bc_binding SET full_joint_json=?,full_joint_sha=? WHERE generation=4',
                   (forged,sha256(forged.encode()).hexdigest()))
    with pytest.raises((IndependentRefusal,Refusal)):
        verify(o.path,KIND,o.trust)
    with pytest.raises(Refusal):o.verify_p1()

def test_forged_factors_rehashed_still_rejected(tmp_path):
    o,_=populated(tmp_path)
    with sqlite3.connect(o.path) as db:
        db.execute('DROP TRIGGER p1_d24bc_no_update')
        raw=db.execute('SELECT projection_json FROM p1_d24bc_binding WHERE generation=4').fetchone()[0]
        p=json.loads(raw);p['factor_commitment']='0'*64
        forged=json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
        db.execute('UPDATE p1_d24bc_binding SET projection_json=?,projection_sha=? WHERE generation=4',
                   (forged,sha256(forged.encode()).hexdigest()))
    with pytest.raises(IndependentRefusal):verify(o.path,KIND,o.trust)

def test_actual_process_death_rolls_back_staged_commit(tmp_path):
    o,_=populated(tmp_path)
    source='''
import os
from ffbbp.p1_d24bc_continuous_owner import P1D24BCContinuousOwner
from ffbbp.d24bc_source_authority import test_trust_registry,test_signer_only
from ffbbp.d24bc_signed_journal import issue
owner=P1D24BCContinuousOwner(os.environ['TEST_DB'],trust_registry=test_trust_registry())
def kill(where):
 if where=='AFTER_CHECKPOINT_BEFORE_COMMIT':os._exit(78)
owner.commit(issue('CC',2,signer=test_signer_only(),a_time=.84),expected_generation=4,fail_at=kill)
'''
    env={**os.environ,'TEST_DB':str(o.path),'PYTHONPATH':str(Path(__file__).parent.parent),
         'PYTHONDONTWRITEBYTECODE':'1'}
    result=subprocess.run([sys.executable,'-c',source],env=env,capture_output=True,text=True,timeout=60)
    assert result.returncode==78,result.stderr
    with sqlite3.connect(o.path) as db:
        assert db.execute('SELECT COUNT(*) FROM events').fetchone()[0]==4
        assert db.execute('SELECT COUNT(*) FROM p1_d24bc_binding').fetchone()[0]==4
        assert db.execute('SELECT COUNT(*) FROM checkpoints').fetchone()[0]==5
    reopened=P1D24BCContinuousOwner(o.path,trust_registry=auth.test_trust_registry())
    assert verify(o.path,KIND,o.trust)['complete_generations']==1
    reopened.commit(event('CC',2,a_time=.84),expected_generation=4)
    assert verify(o.path,KIND,o.trust)['complete_generations']==2

def test_pinned_model_source_must_match(monkeypatch):
    from ffbbp import p1_d24bc_continuous_owner as m
    monkeypatch.setitem(m.PINS,'d24bc_continuous_clock.py','0'*64)
    with pytest.raises(Refusal):m.model_profile()
