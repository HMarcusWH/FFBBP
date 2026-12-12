"""Independent E1/E3 durable-commit, correction and replay regressions."""
from dataclasses import asdict, replace
import copy
import json
import math
import sqlite3
from pathlib import Path

import numpy as np
import pytest

from ffbbp.common import Budget, Refusal, BudgetExceeded, digest, canonical
from ffbbp.gaussian_model import gaussian_example, GaussianModel
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity as Opportunity, GaussianPhysicalEpoch
from ffbbp.gaussian_multireturn_reference import PoissonReturnProfile, likelihood_a, likelihood_b
from ffbbp.gaussian_multireturn_pmbm import GaussianClusterPMBM
from ffbbp.gaussian_cluster_durable import DurableGaussianClusterSession as Session, SCHEMA
from ffbbp.temporal_sensor_nuisance import FiniteMarkovSensorBias


def op(eid='a0', epoch=0, sensor='A', marks=((0.1,),), *, origin=None, **kwargs):
    d=dict(epoch=epoch, sensor_id=sensor, event_id=eid,
           source_sha256=digest(['original-bytes',eid,marks]),
           event_time=epoch+0.5, marks=marks)
    if origin is not None: d['raw_origin_sha256']=origin
    d.update(kwargs)
    return Opportunity(**d)


def make(tmp_path,**kw):
    m=kw.pop('model',gaussian_example())
    r=kw.pop('returns',PoissonReturnProfile({'a0':.6,'b0':.9,'a1':.7,'b1':.35}))
    fields=kw.pop('fields',[[0.],[0.]])
    windows=kw.pop('windows',[(0,1),(1,2)])
    return Session(tmp_path/'journal.sqlite',m,r,fields,windows,**kw)


def pair(m,records,r,fields):
    groups={0:[],1:[]}
    for e in records:groups[e.epoch].append(e)
    epochs=tuple(GaussianPhysicalEpoch(t,float(t),float(t+1),tuple(groups[t])) for t in (0,1))
    keys={o.event_id for o in records if o.status=='ACTIVE'}
    profile=PoissonReturnProfile({k:v for k,v in r.mean_returns_by_event.items() if k in keys},
                                 {k:v for k,v in r.field_log_slopes_by_event.items() if k in keys})
    b=Budget(max_hypotheses=None,history_lag=None)
    filt=GaussianClusterPMBM(m,profile,b)
    filt.run_epochs(epochs,fields)
    return filt,likelihood_a(m,epochs,fields,profile,b),likelihood_b(m,epochs,fields,profile,b)


def test_empty_store_no_fabricated_posterior(tmp_path):
    with make(tmp_path) as s:
        assert s.verify()==dict(status='PASS_EMPTY',schema=SCHEMA,operations=0,generation=0,head='0'*64,
                                evidence_factors=0,physical_epochs=2,recomputed_each_prefix=False,
                                independent_A_B_PMBM=False,source_authenticated=False,scientific_claim='SOFT_ONLY')
        with pytest.raises(Refusal,match='no committed'):s.result()


def test_first_commit_atomic_posterior_and_reopen(tmp_path):
    x=op('a0',marks=((.1,),(.4,)))
    with make(tmp_path) as s:
        receipt=s.upsert(x,expected_generation=0)
        assert receipt['status']=='COMMITTED'
        assert receipt['source_authenticated'] is False
        state=s.result()['posterior']
        assert state['active_factor_count']==1
        assert state['scientific_claim']=='SOFT_ONLY'
        f,a,b=pair(s.model,[x],s.returns,s.fields)
        assert state['log_evidence']==pytest.approx(a['log_evidence'],abs=1e-12)
        assert state['log_evidence']==pytest.approx(b['log_evidence'],abs=1e-12)
        assert state['conditional_posterior_state_digest']==digest(f.state_dict())
        assert s.verify(deep=True)['independent_A_B_PMBM'] is True
    with make(tmp_path) as again:
        assert again.verify(deep=True)['status']=='PASS'
        assert again.result()['posterior']==state


def test_second_sensor_at_same_epoch_one_physical_transition(tmp_path):
    x=op('a0',marks=((.1,),(.2,)))
    y=op('b0',sensor='B',marks=((-0.1,),))
    with make(tmp_path) as s:
        s.upsert(x,expected_generation=0)
        s.upsert(y,expected_generation=1)
        state=s.result()['posterior']
        assert state['generation']==2
        assert state['active_factor_count']==2
        assert len(state['posterior_summary']['ledger'])==2 if 'ledger' in state['posterior_summary'] else True
        assert state['independent_evidence']['PMBM']==pytest.approx(state['independent_evidence']['B'],abs=1e-11)


def test_late_observation_replays_to_same_posterior_as_chronological(tmp_path):
    early=op('a0',marks=((.1,),))
    later=op('a1',epoch=1,marks=((.3,),))
    with make(tmp_path/'late') as delayed:
        delayed.upsert(later,expected_generation=0)
        r=delayed.upsert(early,expected_generation=1)
        assert r['earliest_affected_epoch']==0
        assert r['full_horizon_reanalysis'] is True
        late=delayed.result()['posterior']
    with make(tmp_path/'order') as ordered:
        ordered.upsert(early,expected_generation=0)
        ordered.upsert(later,expected_generation=1)
        ontime=ordered.result()['posterior']
    assert ontime==late


def test_correction_commits_new_revision_and_replayed_posterior(tmp_path):
    x=op('a0',marks=((.1,),))
    corrected=replace(x,revision=1,marks=((.8,),),source_sha256=digest('corrected-source-bytes'))
    with make(tmp_path) as s:
        s.upsert(x,expected_generation=0)
        first=s.result()['posterior']['log_evidence']
        q=s.upsert(corrected,expected_generation=1,expected_revision=0)
        assert q['earliest_affected_epoch']==0
        assert s.result()['posterior']['generation']==2
        assert s.result()['posterior']['log_evidence']!=first
        assert s.verify(deep=True)['evidence_factors']==1
        with pytest.raises(Refusal,match='stale|revision'):
            s.upsert(replace(corrected,revision=2),expected_generation=1,expected_revision=1)
    with make(tmp_path) as restored:
        assert restored.verify(deep=True)['operations']==2


def test_correct_physical_epoch_can_change_with_recorded_time(tmp_path):
    x=op('a0',epoch=0)
    moved=replace(x,epoch=1,event_time=1.5,clock_lower=1.5,clock_upper=1.5,revision=1)
    with make(tmp_path) as s:
        s.upsert(x,expected_generation=0)
        change=s.upsert(moved,expected_generation=1,expected_revision=0)
        assert change['earliest_affected_epoch']==0
        assert s.verify(deep=True)['status']=='PASS'


def test_strict_cas_and_idempotent_retry(tmp_path):
    x=op('a0')
    with make(tmp_path) as s:
        first=s.upsert(x,expected_generation=0)
        retry=s.upsert(x,expected_generation=1,expected_revision=0)
        assert retry['status']=='IDEMPOTENT_NO_CHANGE'
        assert retry['head']==first['head']
        assert s.verify()['operations']==1
        with pytest.raises(Refusal,match='stale'):s.upsert(x,expected_generation=0,expected_revision=0)
        with pytest.raises(Refusal,match='revision'):
            s.upsert(replace(x,revision=2),expected_generation=1,expected_revision=0)
        with pytest.raises(Refusal,match='stale'):
            s.upsert(replace(x,revision=1),expected_generation=1,expected_revision=5)


@pytest.mark.parametrize('fault',('BEFORE_INSERT','AFTER_INSERT','BEFORE_COMMIT'))
def test_failure_injection_rolls_back_all_three_surfaces(tmp_path,fault):
    x=op('a0')
    with make(tmp_path) as s:
        s.upsert(x,expected_generation=0)
        orig=s.result()
        y=op('a1',epoch=1)
        with pytest.raises(RuntimeError,match='INJECTED'):
            s.upsert(y,expected_generation=1,fault_at=fault)
        assert s.result()==orig
        assert s.verify(deep=True)['operations']==1
    with make(tmp_path) as reopened:
        assert reopened.verify(deep=True)['operations']==1
        reopened.upsert(y,expected_generation=1)
        assert reopened.verify(deep=True)['generation']==2


def test_duplicate_raw_source_shared_features_refused_atomically(tmp_path):
    root=digest('one-video-frame')
    x=op('a0',origin=root)
    y=op('b0',sensor='B',origin=root)
    with make(tmp_path) as s:
        s.upsert(x,expected_generation=0)
        prior=s.result()
        with pytest.raises(Refusal,match='shares a consumed raw source'):
            s.upsert(y,expected_generation=1)
        assert s.result()==prior
        assert s.verify(deep=True)['operations']==1


def test_same_source_digest_without_explicit_raw_origin_is_refused(tmp_path):
    x=op('a0'); y=replace(op('b0',sensor='B'),source_sha256=x.source_sha256)
    with make(tmp_path) as s:
        s.upsert(x,expected_generation=0)
        with pytest.raises(Refusal,match='raw source'):
            s.upsert(y,expected_generation=1)


def test_active_empty_is_not_unavailable_or_absent(tmp_path):
    active=op('a0',marks=())
    unavail=replace(active,status='UNAVAILABLE')
    with make(tmp_path/'active') as s:
        s.upsert(active,expected_generation=0)
        aa=s.result()['posterior']
        assert aa['active_factor_count']==1
        assert aa['log_evidence']<0
    with make(tmp_path/'off') as s:
        s.upsert(unavail,expected_generation=0)
        off=s.result()['posterior']
        assert off['active_factor_count']==0
        assert off['log_evidence']==pytest.approx(0.,abs=1e-12)


def test_new_event_only_updates_with_declared_frozen_rate(tmp_path):
    with make(tmp_path) as s:
        with pytest.raises(Refusal,match='frozen return-rate'):
            s.upsert(op('unexpected'),expected_generation=0)
        assert s.verify()['operations']==0


def test_unknown_and_audit_and_mixed_partition_refused(tmp_path):
    with make(tmp_path) as s:
        for value in (op('a0',status='UNKNOWN',marks=()),
                      op('a0',partition='AUDIT'),op('a0',partition='CONFIRM')):
            with pytest.raises(Refusal):s.upsert(value,expected_generation=0)
        assert s.verify()['status']=='PASS_EMPTY'


def test_explicit_confirm_only_session(tmp_path):
    x=op('a0',partition='CONFIRM')
    with make(tmp_path,partition='CONFIRM') as s:
        s.upsert(x,expected_generation=0)
        assert s.verify()['status']=='PASS'
    with pytest.raises(Refusal,match='mismatch'):
        make(tmp_path,partition='EXPERIMENT')


def test_clock_ambiguity_or_out_of_epoch_refused(tmp_path):
    with make(tmp_path) as s:
        x=op('a0',clock_lower=-0.1)
        with pytest.raises(Refusal,match='clock'):s.upsert(x,expected_generation=0)
        x=op('a0',event_time=.9,clock_upper=1.2)
        with pytest.raises(Refusal,match='clock'):s.upsert(x,expected_generation=0)


def test_same_sensor_same_epoch_new_opportunity_refused(tmp_path):
    with make(tmp_path,returns=PoissonReturnProfile({'a0':.7,'a0-copy':.5})) as s:
        s.upsert(op('a0',sensor='A'),expected_generation=0)
        with pytest.raises(Refusal,match='one opportunity'):
            s.upsert(op('a0-copy',sensor='A'),expected_generation=1)


def test_session_identity_binds_fields_and_return_rate_and_budget(tmp_path):
    with make(tmp_path) as s:s.upsert(op('a0'),expected_generation=0)
    with pytest.raises(Refusal,match='mismatch'):make(tmp_path,fields=[[.1],[0.]])
    with pytest.raises(Refusal,match='mismatch'):
        make(tmp_path,returns=PoissonReturnProfile({'a0':.9,'b0':.9,'a1':.7,'b1':.35}))
    with pytest.raises(Refusal,match='untruncated'):
        make(tmp_path,budget=Budget(max_hypotheses=2))


def test_two_database_writers_serialize_and_reject_stale_generation(tmp_path):
    with make(tmp_path) as first,make(tmp_path) as second:
        first.upsert(op('a0'),expected_generation=0)
        with pytest.raises(Refusal,match='stale'):
            second.upsert(op('a1',epoch=1),expected_generation=0)
        second.upsert(op('a1',epoch=1),expected_generation=1)
        assert first.verify()['generation']==2


def test_budget_refusal_cannot_commit_partial_posterior(tmp_path):
    e=op('a0',marks=tuple((float(k)/10,) for k in range(7)))
    with make(tmp_path) as s:
        with pytest.raises(BudgetExceeded):s.upsert(e,expected_generation=0)
        assert s.verify()['status']=='PASS_EMPTY'


def test_log_operation_ceiling_protects_bounded_replay(tmp_path):
    with make(tmp_path,max_operations=1) as s:
        s.upsert(op('a0'),expected_generation=0)
        with pytest.raises(Refusal,match='log full'):
            s.upsert(op('a1',epoch=1),expected_generation=1)
        assert s.verify()['operations']==1


def test_malformed_journal_noncanonical_json_rejected(tmp_path):
    with make(tmp_path) as s:
        s.upsert(op('a0'),expected_generation=0)
        s.db.execute("UPDATE operation_log SET payload=? WHERE seq=1",('{"a": 1}',))
        with pytest.raises(Refusal,match='canonically'):
            s.verify()


def test_hashed_but_forged_posterior_detected_by_independent_replay(tmp_path):
    with make(tmp_path) as s:
        s.upsert(op('a0'),expected_generation=0)
        row=s._rows()[0]
        seq,kind,payload,prior,entry,gen,gd,snapshot_json,sd=row
        snap=json.loads(snapshot_json);snap['log_evidence']+=.123
        forged_digest=digest(snap)
        forged_entry=digest({'schema':SCHEMA,'seq':seq,'kind':kind,'prior':prior,
                             'payload':json.loads(payload),'generation':gen,
                             'graph_digest':gd,'snapshot_digest':forged_digest,
                             'session_identity_digest':digest(s.identity)})
        s.db.execute('UPDATE operation_log SET snapshot=?,snapshot_digest=?,entry_hash=? WHERE seq=1',
                     (canonical(snap).decode(),forged_digest,forged_entry))
        assert s.verify(deep=False)['status']=='PASS'
        with pytest.raises(Refusal,match='independently recomputed'):
            s.verify(deep=True)


def test_independent_replay_detects_forged_earlier_snapshot_even_if_final_untouched(tmp_path):
    with make(tmp_path) as s:
        s.upsert(op('a0'),expected_generation=0)
        s.upsert(op('a1',epoch=1),expected_generation=1)
        stored=s.result()
        # This local integrity corruption can be detected even when the final
        # posterior row remains unchanged. No forged status is accepted.
        s.db.execute("UPDATE operation_log SET snapshot_digest=? WHERE seq=1",('f'*64,))
        with pytest.raises(Refusal):s.verify(deep=True)


def test_revision_reuses_same_raw_origin_without_two_live_factors(tmp_path):
    root=digest('same-physical-source')
    a=op('a0',origin=root)
    b=replace(a,revision=1,marks=((.4,),),source_sha256=digest('reprocessed-image'))
    with make(tmp_path) as s:
        s.upsert(a,expected_generation=0)
        s.upsert(b,expected_generation=1,expected_revision=0)
        assert s.verify()['evidence_factors']==1


def test_event_inactive_then_active_requires_explicit_source_revision(tmp_path):
    a=op('a0',status='UNAVAILABLE',marks=())
    b=replace(a,revision=1,status='ACTIVE',marks=((.3,),))
    with make(tmp_path) as s:
        s.upsert(a,expected_generation=0)
        s.upsert(b,expected_generation=1,expected_revision=0)
        assert s.result()['posterior']['active_factor_count']==1


def test_reject_unregistered_source_id_bytes_and_malformed_data(tmp_path):
    with make(tmp_path) as s:
        with pytest.raises(Refusal):s._admit({}, {'bad':'payload'},0)
        assert s.verify()['operations']==0


def test_nuisance_marginal_preserves_earlier_posterior_on_late_arrival(tmp_path):
    nuisance=FiniteMarkovSensorBias(
        initial=(.6,.4),transition=((.95,.05),(.1,.9)),
        sensor_bias_by_state={'A':((0.,),(.3,)),'B':((0.,),(-.2,))})
    e1=op('a1',epoch=1,marks=((.1,),))
    e0=op('a0',epoch=0,marks=((.2,),))
    # This also checks that unused sensor B is NOT treated as an active-empty
    # measurement while its nuisance coordinate is marginalized away.
    with make(tmp_path,nuisance=nuisance) as s:
        s.upsert(e1,expected_generation=0)
        first=s.result()['posterior']
        assert first['posterior_kind']=='FINITE_NUISANCE_PATH_MIXTURE_OF_GAUSSIAN_CLUSTER_PMBM'
        s.upsert(e0,expected_generation=1)
        final=s.result()['posterior']
        assert final['represented_nuisance_paths']==4
        assert all(abs(sum(x)-1.)<1e-10 for x in final['nuisance_state_posterior'])
        assert max(final['independent_evidence'].values())-min(final['independent_evidence'].values())<1e-10
        assert s.verify(deep=True)['independent_A_B_PMBM']


def test_nuisance_with_no_active_opportunities_returns_prior_marginals(tmp_path):
    nuisance=FiniteMarkovSensorBias(initial=(.75,.25),transition=((.8,.2),(.1,.9)),
                                    sensor_bias_by_state={'A':((0.,),(.2,))})
    with make(tmp_path,nuisance=nuisance) as s:
        s.upsert(op('a0',status='UNAVAILABLE',marks=()),expected_generation=0)
        out=s.result()['posterior']
        assert out['log_evidence']==pytest.approx(0.,abs=1e-12)
        assert out['nuisance_state_posterior'][0]==pytest.approx([.75,.25])
        assert out['nuisance_state_posterior'][1]==pytest.approx([.625,.375])


def test_active_nuisance_sensor_not_in_frozen_bias_registry_refused(tmp_path):
    nuisance=FiniteMarkovSensorBias(initial=(1.,),transition=((1.,),),sensor_bias_by_state={'B':((0.,),)})
    with make(tmp_path,nuisance=nuisance) as s:
        with pytest.raises(Refusal,match='missing'):
            s.upsert(op('a0'),expected_generation=0)
        assert s.verify()['operations']==0


def test_cli_infer_verify_and_reopen(tmp_path, capsys):
    from ffbbp.cli import main
    base=tmp_path/'fixture';base.mkdir()
    values={
        'model':gaussian_example().to_dict(),
        'return-profile':PoissonReturnProfile({'a0':.8,'b0':.6,'a1':.3}).to_dict(),
        'field-path':[[0.],[0.]],
        'windows-json':[[0.,1.],[1.,2.]],
        'operations-json':[
            {'opportunity':asdict(op('a1',epoch=1)), 'expected_generation':0,'expected_revision':None},
            {'opportunity':asdict(op('a0',marks=((.1,),(.2,)))), 'expected_generation':1,'expected_revision':None},
            {'opportunity':asdict(op('b0',sensor='B',marks=((-0.3,),))), 'expected_generation':2,'expected_revision':None},
        ],
    }
    for k,v in values.items():(base/(k+'.json')).write_text(json.dumps(v))
    common=['--model',str(base/'model.json'), '--return-profile',str(base/'return-profile.json'),
            '--field-path',str(base/'field-path.json'),'--windows-json',str(base/'windows-json.json'),
            '--database',str(base/'journal.sqlite'),'--out',str(base/'out')]
    assert main(['gaussian-cluster-ledger-infer',*common,'--operations-json',str(base/'operations-json.json')])==0
    payload=json.loads((base/'out'/'durable_posterior.json').read_text())
    assert payload['posterior']['active_factor_count']==3
    assert payload['durability']['generation']==3
    assert main(['gaussian-cluster-ledger-verify',*common])==0
    receipt=json.loads((base/'out'/'durable_verification.json').read_text())
    assert receipt['independent_A_B_PMBM'] and receipt['operations']==3
    assert receipt['source_authenticated'] is False


def test_cli_rejects_stale_generation_without_committing(tmp_path,capsys):
    from ffbbp.cli import main
    base=tmp_path/'fixture';base.mkdir()
    values={'model':gaussian_example().to_dict(),
            'return-profile':PoissonReturnProfile({'a0':.6,'a1':.5}).to_dict(),
            'field-path':[[0.],[0.]],'windows-json':[[0.,1.],[1.,2.]],
            'operations-json':[
                {'opportunity':asdict(op('a0')),'expected_generation':0,'expected_revision':None},
                {'opportunity':asdict(op('a1',epoch=1)),'expected_generation':0,'expected_revision':None}]}
    for k,v in values.items():(base/(k+'.json')).write_text(json.dumps(v))
    common=['--model',str(base/'model.json'),'--return-profile',str(base/'return-profile.json'),
            '--field-path',str(base/'field-path.json'),'--windows-json',str(base/'windows-json.json'),
            '--database',str(base/'journal.sqlite'),'--out',str(base/'out')]
    assert main(['gaussian-cluster-ledger-infer',*common,'--operations-json',str(base/'operations-json.json')])==2
    assert 'stale' in capsys.readouterr().err
    assert main(['gaussian-cluster-ledger-verify',*common])==0
    assert json.loads((base/'out'/'durable_verification.json').read_text())['operations']==1


def test_durable_four_mark_default_cap_refuses_fifth_without_partial_commit(tmp_path):
    with make(tmp_path) as s:
        x=op('a0',marks=((.1,),(.2,),(.3,),(.4,)))
        s.upsert(x,expected_generation=0)
        previous=s.result(deep=True)
        with pytest.raises(BudgetExceeded,match='mark budget'):
            s.upsert(op('a1',epoch=1,marks=((.2,),)),expected_generation=1)
        assert s.result(deep=True)==previous


def test_nuisance_path_partition_budget_refuses_without_partial_commit(tmp_path):
    nuisance=FiniteMarkovSensorBias(initial=(.5,.5),transition=((.8,.2),(.2,.8)),
                                    sensor_bias_by_state={'A':((0.,),(.1,))})
    r=PoissonReturnProfile({'a0':.5,'a1':.5,'b0':.5})
    with make(tmp_path,returns=r,nuisance=nuisance,windows=[(0,1),(1,2),(2,3)],
              fields=[[0.],[0.],[0.]]) as s:
        with pytest.raises(BudgetExceeded,match='nuisance-path'):
            s.upsert(op('a0',marks=((.1,),(.2,),(.3,),(.4,))),expected_generation=0)
        assert s.verify()['status']=='PASS_EMPTY'


def test_reader_snapshot_is_bound_to_verified_head_during_concurrent_commit(tmp_path):
    first=op('a0'); second=op('a1',epoch=1)
    with make(tmp_path) as reader, make(tmp_path) as writer:
        reader.upsert(first,expected_generation=0)
        original_verify=reader.verify
        triggered=[]
        def verify_then_writer_commits(*args,**kwargs):
            receipt=original_verify(*args,**kwargs)
            if not triggered:
                triggered.append(True)
                writer.upsert(second,expected_generation=1)
            return receipt
        reader.verify=verify_then_writer_commits
        # Reader transaction pins the old committed state even though WAL
        # permits the other writer to complete between verify() and _rows().
        answer=reader.result(deep=True)
        assert answer['durability']['generation']==1
        assert answer['posterior']['generation']==1
        reader.verify=original_verify
        assert reader.verify(deep=True)['generation']==2
        assert reader.result(deep=True)['posterior']['generation']==2
