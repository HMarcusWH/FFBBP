"""E3/G two-epoch independent oracle and durable G source replay acceptance."""
from __future__ import annotations
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import copy,json,math,sqlite3
import pytest
from ffbbp.common import digest,Refusal,BudgetExceeded
from ffbbp.gaussian_group_bridge import demo_model,log_epoch_likelihood
from ffbbp.gaussian_group_bridge_smc import GaussianGroupBridgeSMC
from ffbbp.gaussian_group_bridge_temporal_reference import two_epoch_one_ordinal_reference
from ffbbp.gaussian_group_bridge_durable import DurableGaussianGroupSession
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity,GaussianPhysicalEpoch


def model(n=1):return demo_model(max_live=n,max_ever_born=n)
def op(t,src,marks=(),status='ACTIVE',revision=0,raw=None):
    origin=raw or digest(['physical',t,src])
    return GaussianSensorOpportunity(t,src,f'event-{t}-{src}',digest(['byte-source',t,src,revision]),
        t+.5,tuple((float(y),) for y in marks),status,revision=revision,
        raw_origin_sha256=origin)
def epochs(a=(.1,),b=(),c=(.3,),d=(),status0='ACTIVE',status1='ACTIVE'):
    return [GaussianPhysicalEpoch(t,float(t),float(t+1),tuple(ops)) for t,ops in enumerate(
          [(op(0,'A',a,status0),op(0,'B',b)),(op(1,'A',c,status1),op(1,'B',d))])]


def test_temporal_quadrature_horizon_and_scope():
    m=model();e=epochs()
    q=two_epoch_one_ordinal_reference(m,e,order=4)
    assert q['method'].startswith('INDEPENDENT_TWO_EPOCH')
    assert abs(sum(q['field_epoch0'].values())-1)<1e-11
    assert abs(sum(q['field_epoch1'].values())-1)<1e-11
    assert 0<q['p_present_epoch1']<1
    assert 0<q['p_survived_epoch0_to_epoch1']<=q['p_present_epoch0']
    assert q['certified_interval'] is False
    with pytest.raises(Refusal):two_epoch_one_ordinal_reference(model(2),e)
    with pytest.raises(Refusal):two_epoch_one_ordinal_reference(m,e[:1])
    with pytest.raises(Refusal):two_epoch_one_ordinal_reference(m,e,order=0)
    with pytest.raises(BudgetExceeded):two_epoch_one_ordinal_reference(m,e,order=4,max_terms=10)


@pytest.mark.parametrize('marks',[((),(),(),()),((.15,),(),(.21,),()),
 ((.15,.3),(-.1,),(-.7,.5),()),((),(),(),()),((1.8,),(-.2,),(),(.3,))])
def test_temporal_quadrature_order_convergence(marks):
    m=model();a,b,c,d=marks
    e=epochs(a,b,c,d)
    q3=two_epoch_one_ordinal_reference(m,e,order=3)
    q5=two_epoch_one_ordinal_reference(m,e,order=5)
    assert abs(q3['log_evidence']-q5['log_evidence'])<1.5e-4
    assert abs(q3['p_present_epoch1']-q5['p_present_epoch1'])<.0002
    for j in ('p_present_epoch0','p_survived_epoch0_to_epoch1'):
        assert abs(q3[j]-q5[j])<.0003


def test_temporal_future_evidence_changes_first_epoch_posterior():
    m=model();a=epochs(a=(.0,.0),c=(),d=())
    b=epochs(a=(.0,.0),c=(1.7,1.75),d=(1.3,))
    r1=two_epoch_one_ordinal_reference(m,a,order=5)
    r2=two_epoch_one_ordinal_reference(m,b,order=5)
    assert abs(r1['p_present_epoch0']-r2['p_present_epoch0'])>.001
    assert abs(sum(r1['field_epoch0'].values())-1)<1e-10


def test_temporal_one_to_two_epoch_particle_comparison():
    m=model();e=epochs((.2,),(),(.25,.6),(-.1,))
    q=two_epoch_one_ordinal_reference(m,e,order=6)
    run=GaussianGroupBridgeSMC(m,particles=3500,seed=118,max_total_draws=200000).run(e)
    assert abs(run['log_evidence_estimate']-q['log_evidence'])<.17
    assert abs(run['cardinality_posterior']['1']-q['p_present_epoch1'])<.09
    assert abs(run['field_posterior']['0']-q['field_epoch1']['0'])<.09
    w=run['continuous_influence_posteriors']['0']['mean_given_present']
    assert max(abs(a-b) for a,b in zip(w,q['w_epoch1_mean_given_present']))<.09
    assert abs(run['extent_posteriors']['0']['extent_mode_given_present']['0']-q['extent_epoch1_given_present']['0'])<.09


def test_temporal_refuses_duplicate_raw_origin_and_clock():
    m=model();e=epochs()
    old=e[1].opportunities[1]
    modified=replace(old,raw_origin_sha256=e[0].opportunities[0].raw_origin_sha256)
    with pytest.raises(Refusal):two_epoch_one_ordinal_reference(m,[e[0],replace(e[1],opportunities=(e[1].opportunities[0],modified))])
    with pytest.raises(Refusal):two_epoch_one_ordinal_reference(m,[e[0],replace(e[1],time_start=.7)])


def test_durable_out_of_order_and_replay_invariance(tmp_path):
    m=model();e=epochs((.2,.15),(),(.4,),(.3,))
    def run(path,ordering):
        with DurableGaussianGroupSession(path,m,[(0,1),(1,2)],particles=85,seed=51) as journal:
            for seq,i in enumerate(ordering):
                journal.apply(e[i//2].opportunities[i%2],expected_generation=seq)
            assert journal.verify(deep=True)['sources']==4
            return journal.latest(),journal.verify(deep=True)
    chronological,rec=run(tmp_path/'chronological.sqlite',[0,1,2,3])
    shuffled,rec2=run(tmp_path/'shuffled.sqlite',[3,0,2,1])
    assert chronological['posterior']==shuffled['posterior']
    assert chronological['particle_cloud']==shuffled['particle_cloud']
    assert chronological['source_ledger_digest']==shuffled['source_ledger_digest']
    assert rec['journal_head']!=rec2['journal_head']


def test_durable_absent_vs_explicit_unavailable_not_missing_as_empty(tmp_path):
    m=model()
    with DurableGaussianGroupSession(tmp_path/'j.sqlite',m,[(0,1),(1,2)],particles=80,seed=1) as session:
        initial=session._run({})
        assert initial['observed_source_factors']==0
        assert len(initial['absent_no_record'])==4
        zero_source=op(0,'A',(),status='ACTIVE')
        active=session.apply(zero_source,expected_generation=0)
        assert abs(active['posterior']['log_evidence_estimate']-initial['posterior']['log_evidence_estimate'])>.03
        absent_b=session.latest()['absent_no_record']
        assert any(x['epoch']==0 and x['sensor_id']=='B' for x in absent_b)
        explicit=op(0,'B',(),status='UNAVAILABLE')
        changed=session.apply(explicit,expected_generation=1)
        assert changed['posterior']['log_evidence_estimate']==pytest.approx(active['posterior']['log_evidence_estimate'],abs=1e-13)
        latest=session.latest()
        assert len(latest['explicit_source_unavailable'])==1
        assert len(latest['absent_no_record'])==2
        assert latest['observed_source_factors']==2


def test_durable_revisions_cas_and_atomic_rollback(tmp_path):
    m=model()
    with DurableGaussianGroupSession(tmp_path/'j.sqlite',m,[(0,1),(1,2)],particles=65,seed=111) as session:
        first=op(0,'A',(.2,))
        init=session.apply(first,expected_generation=0)
        revision=op(0,'A',(.9,.4),revision=1)
        with pytest.raises(Refusal):session.apply(revision,expected_generation=0,expected_revision=0)
        with pytest.raises(Refusal):session.apply(revision,expected_generation=1,expected_revision=None)
        with pytest.raises(RuntimeError):session.apply(revision,expected_generation=1,expected_revision=0,fail_after_write=True)
        assert session.verify()['generation']==1
        assert session.latest()['posterior']==init['posterior']
        corrected=session.apply(revision,expected_generation=1,expected_revision=0)
        assert corrected['generation']==2
        assert session.verify()['sources']==1
        with pytest.raises(Refusal):session.apply(revision,expected_generation=2,expected_revision=1)
        with pytest.raises(Refusal):session.apply(op(0,'A',(.3,),revision=2,raw=digest(['bad-root'])),expected_generation=2,expected_revision=1)


def test_durable_disallows_double_counting_raw_source_across_sensors(tmp_path):
    m=model()
    with DurableGaussianGroupSession(tmp_path/'j.sqlite',m,[(0,1),(1,2)],particles=40) as session:
        a=op(0,'A',(.1,))
        session.apply(a,expected_generation=0)
        with pytest.raises(Refusal):session.apply(op(0,'B',(.2,),raw=a.raw_origin_sha256),expected_generation=1)
        assert session.verify()['generation']==1


def test_durable_source_clock_profile_and_partition_refusals(tmp_path):
    m=model()
    with DurableGaussianGroupSession(tmp_path/'j.sqlite',m,[(0,1),(1,2)],particles=30) as session:
        with pytest.raises(Refusal):session.apply(replace(op(0,'A'),status='UNKNOWN'),expected_generation=0)
        with pytest.raises(Refusal):session.apply(replace(op(0,'A'),partition='CONFIRM'),expected_generation=0)
        with pytest.raises(Refusal):session.apply(replace(op(0,'A'),clock_lower=-.1),expected_generation=0)
        with pytest.raises(Refusal):session.apply(replace(op(0,'A'),clutter_scale=.5),expected_generation=0)
        with pytest.raises(Refusal):session.apply(replace(op(0,'A'),sensor_id='UNREGISTERED'),expected_generation=0)
        assert session.verify()['generation']==0


def test_durable_tamper_of_journal_or_snapshot_detected(tmp_path):
    m=model();path=tmp_path/'j.sqlite'
    with DurableGaussianGroupSession(path,m,[(0,1)],particles=35) as session:
        session.apply(op(0,'A',(.1,)),expected_generation=0)
        session.db.execute('UPDATE operation_log SET snapshot=? WHERE seq=1',('{}',))
        with pytest.raises(Refusal):session.verify()
    # Database compromised locally: receipts do not authenticate its source.


def test_durable_tamper_of_factor_head_detected(tmp_path):
    m=model();path=tmp_path/'j.sqlite'
    with DurableGaussianGroupSession(path,m,[(0,1)],particles=30) as session:
        session.apply(op(0,'A',(.1,)),expected_generation=0)
        session.db.execute('UPDATE factor_head SET source_digest=?',('0'*64,))
        with pytest.raises(Refusal):session.verify()


def test_durable_model_identity_and_restart(tmp_path):
    path=tmp_path/'j.sqlite';m=model()
    with DurableGaussianGroupSession(path,m,[(0,1),(1,2)],particles=40,seed=2) as journal:
        journal.apply(op(1,'B',(.3,)),expected_generation=0)
        snap=journal.latest()
    with DurableGaussianGroupSession(path,m,[(0,1),(1,2)],particles=40,seed=2) as reopened:
        assert reopened.verify(deep=True)['generation']==1
        assert reopened.latest()==snap
        snapshot=reopened.backup(tmp_path/'backup.sqlite')
        assert snapshot['status'].startswith('BACKUP_WRITTEN')
    with DurableGaussianGroupSession(tmp_path/'backup.sqlite',m,[(0,1),(1,2)],particles=40,seed=2) as backed:
        assert backed.latest()==snap
    with pytest.raises(Refusal):DurableGaussianGroupSession(path,m,[(0,1),(1,2)],particles=41,seed=2)
    with pytest.raises(Refusal):DurableGaussianGroupSession(path,model(2),[(0,1),(1,2)],particles=40,seed=2)


def test_durable_finite_work_refusal_no_partial_commit(tmp_path):
    m=model();path=tmp_path/'j.sqlite'
    with DurableGaussianGroupSession(path,m,[(0,1)],particles=40,max_marks=1) as session:
        with pytest.raises(BudgetExceeded):session.apply(op(0,'A',(.1,.2)),expected_generation=0)
        assert session.verify()['generation']==0


def test_durable_snapshot_contains_joint_particles_not_just_marginals(tmp_path):
    m=model(2)
    with DurableGaussianGroupSession(tmp_path/'j.sqlite',m,[(0,1),(1,2)],particles=45,seed=9) as session:
        session.apply(op(0,'A',(.2,.15)),expected_generation=0)
        state=session.latest()
        assert len(state['particle_cloud'])==45
        assert all(0<=p['weight']<=1 for p in state['particle_cloud'])
        assert sum(p['weight'] for p in state['particle_cloud'])==pytest.approx(1.,abs=1e-12)
        assert state['posterior']['claim']=='SOFT_ONLY'
        assert state['full_joint_target_claim']=='SMC_REPRESENTED_PARTICLES_NOT_EXACT'


def test_durable_corrections_change_late_evidence_without_extra_epoch(tmp_path):
    m=model();e=epochs()
    with DurableGaussianGroupSession(tmp_path/'j.sqlite',m,[(0,1),(1,2)],particles=100,seed=15) as journal:
        a=journal.apply(e[1].opportunities[0],expected_generation=0)
        b=journal.apply(e[0].opportunities[0],expected_generation=1)
        corrected=journal.apply(replace(e[0].opportunities[0],revision=1,marks=((.9,),)),expected_generation=2,expected_revision=0)
        assert corrected['posterior']['physical_epochs']==2
        assert corrected['posterior']['log_evidence_estimate']!=b['posterior']['log_evidence_estimate']
        assert journal.verify()['generation']==3


def test_durable_rejects_untrusted_session_schema(tmp_path):
    m=model()
    with pytest.raises(Refusal):DurableGaussianGroupSession(tmp_path/'p.sqlite',m,[(1,0)])
    with pytest.raises(Refusal):DurableGaussianGroupSession(tmp_path/'p.sqlite',m,[(0,1),(0.5,2)])
    with pytest.raises(Refusal):DurableGaussianGroupSession(tmp_path/'p.sqlite',m,[(0,1)],partition='AUDIT')


def test_two_epoch_all_unavailable_oracle_normalizes_full_prior():
    m=model()
    e=epochs(a=(),b=(),c=(),d=(),status0='UNAVAILABLE',status1='UNAVAILABLE')
    e=[GaussianPhysicalEpoch(x.epoch,x.time_start,x.time_end,tuple(
        replace(op,status='UNAVAILABLE',marks=()) for op in x.opportunities)) for x in e]
    q=two_epoch_one_ordinal_reference(m,e,order=6)
    assert q['log_evidence']==pytest.approx(0.,abs=1e-12)
    assert 0<q['p_present_epoch0']<1 and 0<q['p_present_epoch1']<1


def test_concurrent_sqlite_writers_must_fence_stale_generation(tmp_path):
    m=model();p=tmp_path/'shared.sqlite';settings={'particles':35,'seed':99}
    with DurableGaussianGroupSession(p,m,[(0,1),(1,2)],**settings) as a:
        with DurableGaussianGroupSession(p,m,[(0,1),(1,2)],**settings) as b:
            a.apply(op(0,'A',(.2,)),expected_generation=0)
            with pytest.raises(Refusal):b.apply(op(1,'B',(.35,)),expected_generation=0)
            b.apply(op(1,'B',(.35,)),expected_generation=1)
            assert a.verify()['generation']==2
            assert b.verify()['generation']==2


def test_source_revision_unavailable_to_active_is_a_new_factor(tmp_path):
    m=model()
    with DurableGaussianGroupSession(tmp_path/'j.sqlite',m,[(0,1)],particles=45,seed=77) as journal:
        initial=op(0,'A',(),status='UNAVAILABLE')
        p0=journal.apply(initial,expected_generation=0)
        corrected=replace(initial,status='ACTIVE',marks=((.2,),),revision=1,
                          source_sha256=digest(['new byte version']))
        p1=journal.apply(corrected,expected_generation=1,expected_revision=0)
        assert p1['posterior']['log_evidence_estimate']!=p0['posterior']['log_evidence_estimate']
        assert journal.verify()['generation']==2


def test_corrupt_frozen_sqlite_session_identity_refuses(tmp_path):
    m=model();p=tmp_path/'source.sqlite'
    with DurableGaussianGroupSession(p,m,[(0,1)],particles=35,seed=11) as journal:
        journal.apply(op(0,'A',(.5,)),expected_generation=0)
        journal.db.execute("UPDATE session_identity SET content='{}'")
        with pytest.raises(Refusal):journal.verify()
    with pytest.raises(Refusal):DurableGaussianGroupSession(p,m,[(0,1)],particles=35,seed=11)


def test_durable_four_epoch_coupled_group_and_extent_replay(tmp_path):
    m=demo_model(max_live=3,max_ever_born=4)
    windows=[(float(t),float(t+1)) for t in range(4)]
    with DurableGaussianGroupSession(tmp_path/'four.sqlite',m,windows,particles=72,seed=314) as session:
        for j,t in enumerate((3,0,2,1)):
            session.apply(op(t,'A',(.13*t,.4*t)),expected_generation=j)
        snap=session.latest()
        assert snap['posterior']['physical_epochs']==4
        assert len(snap['particle_cloud'])==72
        assert snap['posterior']['assurance']['E3_conditional_PMBM_closure'] is False
        assert len(snap['absent_no_record'])==4
        assert session.verify(deep=True)['sources']==4
