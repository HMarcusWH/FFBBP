"""Fresh E1/E3 gates: durable atomic finite replay, factor ancestry, common sensor nuisance."""
import copy
import json
import math
import sqlite3
import subprocess
import sys
import threading
from dataclasses import asdict,replace
from itertools import product

import pytest

from ffbbp.common import Refusal,NumericInconclusive,digest,canonical
from ffbbp.evidence_graph import EvidenceNode,EvidenceGraph,graph_for_epochs
from ffbbp.multisensor_group import (
    demo_model,SensorLaw,FiniteSharedSensorNuisance,PhysicalEpoch,ObservationOpportunity,
    ExactGroupFieldFilter,epoch_likelihood,likelihood_A,likelihood_B
)
from ffbbp.durable_epoch import DurableEpochSession


def obs(source,epoch,value=(1,),revision=0,raw=None,status='ACTIVE'):
    return ObservationOpportunity(source,f'{source}_{epoch}',status,tuple(value),revision,
        digest(['independent_fixture',source,epoch,value,revision,status]),
        raw_evidence_id=raw)


def epochs(count=3):
    return [PhysicalEpoch(t,float(t),(
       obs('camera_a',t,((0,1,1) if t==0 else (1,))),
       obs('camera_b',t,((1,0) if t==0 else (0,))))) for t in range(count)]


def nuisance_epochs(count=3):
    return [PhysicalEpoch(t,float(t), (obs('camera_a',t,(t%2,)),obs('camera_b',t,((1+t)%2,)))) for t in range(count)]


def common_profile():
    def laws(p):
        return (SensorLaw('camera_a',(.8,.8),(p,p),.0,(.5,.5)),
                SensorLaw('camera_b',(.9,.9),(p,p),.0,(.5,.5)))
    return FiniteSharedSensorNuisance((.4,.6),(laws(.93),laws(.07)))


def test_dag_duplicate_derived_siblings_cannot_double_count():
    g=EvidenceGraph()
    assert g.add(EvidenceNode('raw0','SOURCE',digest('original frame')))
    assert g.add(EvidenceNode('embedding','DERIVED',digest('encoder output'),('raw0',)))
    assert g.add(EvidenceNode('pose','DERIVED',digest('pose output'),('raw0',)))
    assert g.add(EvidenceNode('f1','FACTOR',digest('p1'),('embedding',),likelihood_semantics='CALIBRATED_A'))
    assert g.add(EvidenceNode('f2','FACTOR',digest('p2'),('pose',),likelihood_semantics='CALIBRATED_B'))
    assert g.admit_factor('f1',model_digest=digest('m'),epoch=0)
    assert not g.admit_factor('f1',model_digest=digest('m'),epoch=0)
    with pytest.raises(Refusal,match='shares a consumed raw source'):
        g.admit_factor('f2',model_digest=digest('m'),epoch=0)
    assert len(g.factors)==1


def test_dag_joint_feature_uses_both_raw_inputs_once():
    g=EvidenceGraph()
    for n in ('raw_a','raw_b'):
        g.add(EvidenceNode(n,'SOURCE',digest(n)))
    g.add(EvidenceNode('joined','DERIVED',digest('features'),('raw_a','raw_b')))
    g.add(EvidenceNode('factor_join','FACTOR',digest('joint law'),('joined',),likelihood_semantics='JOINT_LIKELIHOOD'))
    g.add(EvidenceNode('factor_a','FACTOR',digest('a law'),('raw_a',),likelihood_semantics='UNJUSTIFIED_REPEAT'))
    assert g.roots('factor_join')==frozenset(('raw_a','raw_b'))
    assert g.admit_factor('factor_join',model_digest=digest('m'),epoch=2)
    with pytest.raises(Refusal,match='shares a consumed raw source'):
        g.admit_factor('factor_a',model_digest=digest('m'),epoch=2)


def test_dag_source_order_partition_and_oracle_fail_closed():
    g=EvidenceGraph()
    with pytest.raises(Refusal,match='missing/forward'):
        g.add(EvidenceNode('orphan','DERIVED',digest('x'),('missing',)))
    g.add(EvidenceNode('train','SOURCE',digest('x'),partition='TRAIN'))
    with pytest.raises(Refusal,match='cross-partition'):
        g.add(EvidenceNode('confirm_data','DERIVED',digest('x'),('train',),partition='CONFIRM'))
    with pytest.raises(Refusal,match='AUDIT/oracle'):
        EvidenceNode('oracle','FACTOR',digest('y'),('train',),partition='AUDIT',likelihood_semantics='BAD')
    with pytest.raises(Refusal,match='cyclic/duplicate'):
        EvidenceNode('recursive','DERIVED',digest('x'),('recursive',))


def test_dag_conflicting_node_and_factor_model_identity():
    g=EvidenceGraph()
    s=EvidenceNode('frame','SOURCE',digest('a'))
    g.add(s)
    assert g.add(s) is False
    with pytest.raises(Refusal,match='conflicting duplicate'):
        g.add(replace(s,content_digest=digest('changed')))
    g.add(EvidenceNode('factor','FACTOR',digest('z'),('frame',),likelihood_semantics='P'))
    g.admit_factor('factor',model_digest=digest('model'),epoch=0)
    with pytest.raises(Refusal,match='factor identity'):
        g.admit_factor('factor',model_digest=digest('other'),epoch=1)


def test_shared_raw_image_two_sensors_cannot_be_treated_as_two_independent_factors():
    e=PhysicalEpoch(0,0.,(obs('camera_a',0,(1,),raw='shared_image_01'),
                          obs('camera_b',0,(0,),raw='shared_image_01')))
    with pytest.raises(Refusal,match='conflicting duplicate|shares a consumed raw source'):
        graph_for_epochs([e],demo_model().model_digest)


def test_distinct_raw_sensors_have_deterministic_graph_hash():
    seq=epochs(2)
    a=graph_for_epochs(seq,demo_model().model_digest)
    b=graph_for_epochs(seq,demo_model().model_digest)
    assert a.graph_digest==b.graph_digest and len(a.factors)==4
    assert len(a.nodes)==8


def test_common_nuisance_is_normalized_and_a_b_parity():
    m=demo_model()
    mix=common_profile()
    state=next(s for s in m.transitions(None) if sum(x>=0 for x in s[1])==1)
    for n0,n1,n2,n3 in product(range(2),repeat=4):
        e=PhysicalEpoch(0,0.,(obs('camera_a',0,(0,)*n0+(1,)*n1),
                                obs('camera_b',0,(0,)*n2+(1,)*n3)))
        a=epoch_likelihood(m,state,e,'A',mix)
        b=epoch_likelihood(m,state,e,'B',mix)
        assert a==pytest.approx(b,abs=1e-15)
    total=0.
    # Exactly one alive target, zero clutter: per sensor at most one return.
    for n0,n1,n2,n3 in product(range(2),repeat=4):
        if n0+n1>1 or n2+n3>1:continue
        e=PhysicalEpoch(0,0.,(obs('camera_a',0,(0,)*n0+(1,)*n1),
                                obs('camera_b',0,(0,)*n2+(1,)*n3)))
        total+=epoch_likelihood(m,state,e,'A',mix)
    assert total==pytest.approx(1.,abs=1e-13)


def test_common_nuisance_does_not_equal_product_of_unconditional_sensor_marginals():
    m=demo_model();mix=common_profile()
    state=next(s for s in m.transitions(None) if sum(x>=0 for x in s[1])==1)
    e=PhysicalEpoch(0,0.,(obs('camera_a',0,(1,)),obs('camera_b',0,(1,))))
    joint=epoch_likelihood(m,state,e,nuisance_profile=mix)
    marginals=[]
    for sensor in ('camera_a','camera_b'):
        marginals.append(sum(w*likelihood_A(m,state,next(l for l in comp if l.source_id==sensor),(1,))
                             for w,comp in zip(mix.weights,mix.components)))
    assert joint>math.prod(marginals)+0.02  # shared nuisance creates positive dependence


def test_nuisance_sensor_unavailable_marginalizes_and_empty_active_informs():
    m=demo_model();mix=common_profile()
    state=next(s for s in m.transitions(None) if sum(x>=0 for x in s[1])==1)
    a=obs('camera_a',0,(0,))
    b=obs('camera_b',0,(),status='INACTIVE')
    e=PhysicalEpoch(0,0.,(a,b))
    expected=sum(w*likelihood_A(m,state,next(x for x in comp if x.source_id=='camera_a'),a.marks)
                 for w,comp in zip(mix.weights,mix.components))
    assert epoch_likelihood(m,state,e,nuisance_profile=mix)==pytest.approx(expected)
    b_active=replace(b,status='ACTIVE',source_sha256=digest('new'))
    assert epoch_likelihood(m,state,PhysicalEpoch(0,0.,(a,b_active)),nuisance_profile=mix)!=pytest.approx(expected)


def test_nuisance_weights_sensor_ids_and_unknown_refuse():
    m=demo_model();x=common_profile()
    with pytest.raises(Refusal,match='sum to one'):
        FiniteSharedSensorNuisance((.5,.6),x.components)
    with pytest.raises(Refusal,match='identical sensor sources'):
        replace(x,components=(x.components[0],(x.components[1][0],replace(x.components[1][1],source_id='unknown'))))
    with pytest.raises(Refusal,match='UNKNOWN'):
        e=PhysicalEpoch(0,0.,(obs('camera_a',0,(),status='UNKNOWN'),obs('camera_b',0,(1,))))
        epoch_likelihood(m,next(iter(m.transitions(None))),e,nuisance_profile=x)


def test_nuisance_group_filter_a_b_matches_over_three_epochs():
    m=demo_model();x=common_profile();seq=nuisance_epochs(3)
    a=ExactGroupFieldFilter(m,nuisance_profile=x).run(seq,algorithm='A')
    b=ExactGroupFieldFilter(m,nuisance_profile=x).run(seq,algorithm='B')
    assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=1e-12)
    assert a['model_digest']!=m.model_digest
    assert a['nuisance_profile_digest']==x.profile_digest
    assert a['field_posterior']==pytest.approx(b['field_posterior'],abs=1e-12)


def test_durable_append_restart_and_exact_replay(tmp_path):
    m=demo_model();db=tmp_path/'session.sqlite';seq=epochs(3)
    with DurableEpochSession(db,m) as session:
        assert session.verify()['status']=='PASS_EMPTY'
        for e in seq:assert session.append(e)['status']=='COMMITTED'
        previous=session.result()['posterior']
        assert session.verify(deep=True,independent_reference=True)['admitted_likelihood_factors']==6
    with DurableEpochSession(db,m) as reopened:
        current=reopened.result()['posterior']
        assert current==previous
        assert reopened.append(seq[2])['status']=='DUPLICATE'
        assert reopened.verify(deep=True,independent_reference=True)['operations']==3
    assert current['log_evidence']==pytest.approx(ExactGroupFieldFilter(m).run(seq)['log_evidence'])


def test_durable_source_revision_replay_matches_independent_offline(tmp_path):
    m=demo_model();seq=epochs(3);db=tmp_path/'e.db'
    with DurableEpochSession(db,m) as s:
        for e in seq:s.append(e)
        old=seq[1].opportunities[0]
        replacement=replace(old,marks=(0,0,0),revision=1,source_sha256=digest('replacement'))
        committed=s.correct(epoch_index=1,source_id=old.source_id,event_id=old.event_id,
                            replacement=replacement,lag=2,expected_old_factor_digest=old.factor_digest)
        assert committed['generation']==1
        with pytest.raises(Refusal,match='stale correction'):
            s.correct(epoch_index=1,source_id=old.source_id,event_id=old.event_id,
                      replacement=replace(replacement,revision=2),lag=2,expected_old_factor_digest=old.factor_digest)
        expected=list(seq)
        e=expected[1];expected[1]=PhysicalEpoch(e.epoch,e.event_time,(replacement,e.opportunities[1]))
        other=ExactGroupFieldFilter(m).run(expected)
        result=s.result()['posterior']
        assert result['log_evidence']==pytest.approx(other['log_evidence'],abs=1e-12)
        assert s.verify(deep=True,independent_reference=True)['operations']==4
    with DurableEpochSession(db,m) as recovered:
        assert recovered.result()['posterior']==result


def test_durable_lag_conflict_stale_sequence_and_generation(tmp_path):
    m=demo_model();seq=epochs(3)
    with DurableEpochSession(tmp_path/'s.db',m) as s:
        for e in seq:s.append(e)
        before=s.verify()
        old=seq[0].opportunities[0];repl=replace(old,revision=1,marks=(0,))
        with pytest.raises(Refusal,match='lag'):
            s.correct(epoch_index=0,source_id=old.source_id,event_id=old.event_id,replacement=repl,lag=1)
        with pytest.raises(Refusal,match='changed prior epoch'):
            s.append(PhysicalEpoch(0,0.,(replace(seq[0].opportunities[0],marks=()),seq[0].opportunities[1])))
        with pytest.raises(Refusal,match='skip'):
            s.append(PhysicalEpoch(4,4.,seq[0].opportunities))
        assert s.verify()==before


@pytest.mark.parametrize('failure_point',['BEFORE_INSERT','AFTER_INSERT'])
def test_durable_transaction_rolls_back_injected_failure(tmp_path,failure_point):
    m=demo_model();db=tmp_path/'session.db';seq=epochs(2)
    with DurableEpochSession(db,m) as s:
        s.append(seq[0]);before=s.verify(deep=True)
        with pytest.raises(RuntimeError,match='INJECTED'):
            s.append(seq[1],fault_at=failure_point)
        assert s.verify(deep=True)==before
    with DurableEpochSession(db,m) as s:
        assert s.verify(deep=True)==before
        assert s.append(seq[1])['status']=='COMMITTED'


def test_durable_model_or_nuisance_swap_rejected(tmp_path):
    m=demo_model();db=tmp_path/'session.db'
    with DurableEpochSession(db,m) as s:s.append(epochs(1)[0])
    with pytest.raises(Refusal,match='identity mismatch'):
        DurableEpochSession(db,m,nuisance_profile=common_profile())
    with pytest.raises(Refusal,match='identity mismatch'):
        DurableEpochSession(db,m,algorithm='B')


def test_durable_factor_ancestry_violation_never_commits(tmp_path):
    e=PhysicalEpoch(0,0.,(obs('camera_a',0,(1,),raw='same_origin'),
                          obs('camera_b',0,(0,),raw='same_origin')))
    with DurableEpochSession(tmp_path/'s.db',demo_model()) as s:
        with pytest.raises(Refusal,match='conflicting duplicate|shares a consumed raw source'):
            s.append(e)
        assert s.verify()['status']=='PASS_EMPTY'


def test_durable_stored_posterior_tamper_rejected(tmp_path):
    db=tmp_path/'session.db';m=demo_model()
    with DurableEpochSession(db,m) as s:s.append(epochs(1)[0])
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE operation_log SET posterior='{}' WHERE seq=1")
    with DurableEpochSession(db,m) as s:
        with pytest.raises(Refusal,match='digest mismatch'):
            s.verify(deep=True)


def test_durable_forged_but_incorrect_result_rejected_by_independent_replay(tmp_path):
    db=tmp_path/'session.db';m=demo_model()
    with DurableEpochSession(db,m) as s:s.append(epochs(1)[0])
    with sqlite3.connect(db) as conn:
        row=conn.execute('SELECT seq,kind,payload,prev_hash,posterior,graph_digest,generation FROM operation_log').fetchone()
        seq,kind,payload_txt,prior,result_txt,graph_digest,gen=row
        result=json.loads(result_txt)
        result['log_evidence']+=0.1
        rh=digest(result)
        entry=digest({'seq':seq,'kind':kind,'payload':json.loads(payload_txt),'prior':prior,
                      'posterior_hash':rh,'factor_graph_digest':graph_digest,
                      'model_digest':m.model_digest,'generation':gen})
        conn.execute('UPDATE operation_log SET posterior=?,posterior_hash=?,entry_hash=? WHERE seq=1',
                     (canonical(result).decode(),rh,entry))
    with DurableEpochSession(db,m) as s:
        assert s.verify(deep=False)['status']=='PASS'
        with pytest.raises(Refusal,match='disagrees with fresh replay'):
            s.verify(deep=True)


def test_zero_evidence_refuses_without_partial_commit(tmp_path):
    from dataclasses import replace
    m=demo_model()
    no_target=replace(m,birth_probability=(0.,0.),sensors=tuple(replace(s,clutter_rate=0.) for s in m.sensors))
    with DurableEpochSession(tmp_path/'none.db',no_target) as session:
        with pytest.raises(NumericInconclusive,match='zero'):
            session.append(epochs(1)[0])
        assert session.verify()['status']=='PASS_EMPTY'


def test_two_writers_cannot_commit_the_same_factor_twice(tmp_path):
    db=tmp_path/'concurrent.sqlite';m=demo_model();e=epochs(1)[0]
    with DurableEpochSession(db,m):pass
    statuses=[];errors=[]
    def writer():
        try:
            with DurableEpochSession(db,m) as s:statuses.append(s.append(e)['status'])
        except Exception as exc:errors.append(str(exc))
    workers=[threading.Thread(target=writer) for _ in range(2)]
    for t in workers:t.start()
    for t in workers:t.join()
    assert errors==[]
    assert sorted(statuses)==['COMMITTED','DUPLICATE']
    with DurableEpochSession(db,m) as s:assert s.verify(deep=True)['operations']==1


def test_cli_durable_infer_verify_and_idempotent_retry(tmp_path):
    m=demo_model();seq=epochs(2)
    modelpath=tmp_path/'m.json';epath=tmp_path/'e.json';db=tmp_path/'db.sqlite';out=tmp_path/'out'
    modelpath.write_text(json.dumps(asdict(m)));epath.write_text(json.dumps([asdict(e) for e in seq]))
    cmd=[sys.executable,'-m','ffbbp','epoch-ledger-infer','--model',str(modelpath),
         '--epochs-json',str(epath),'--database',str(db),'--out',str(out)]
    for i in range(2):
        subprocess.run(cmd,check=True,capture_output=True,text=True)
        receipts=json.loads((out/'durable_result.json').read_text())['receipts']
        assert set(x['status'] for x in receipts)==({'COMMITTED'} if i==0 else {'DUPLICATE'})
    r=subprocess.run([sys.executable,'-m','ffbbp','epoch-ledger-verify',
                     '--model',str(modelpath),'--database',str(db),'--out',str(out)],
                     check=True,capture_output=True,text=True)
    assert json.loads(r.stdout)['status']=='PASS'
    assert json.loads((out/'durable_verification.json').read_text())['epochs']==2


def test_durable_nuisance_correction_and_restart(tmp_path):
    m=demo_model();mix=common_profile();seq=nuisance_epochs(2);db=tmp_path/'mix.db'
    with DurableEpochSession(db,m,nuisance_profile=mix) as s:
        for e in seq:s.append(e)
        a=s.result()['posterior']
        assert a['nuisance_profile_digest']==mix.profile_digest
        assert s.verify(deep=True,independent_reference=True)['independent_reference']
    with DurableEpochSession(db,m,nuisance_profile=mix) as s:
        assert s.result()['posterior']==a


def test_frozen_train_model_can_be_used_for_multiple_confirm_observations():
    g=EvidenceGraph()
    g.add(EvidenceNode('fit_input','SOURCE',digest('training rows'),partition='TRAIN'))
    g.add(EvidenceNode('frozen_model','MODEL_FIT',digest('trained model'),('fit_input',),partition='TRAIN'))
    for t in range(2):
        g.add(EvidenceNode(f'confirm_source_{t}','SOURCE',digest(['confirm',t]),partition='CONFIRM'))
        g.add(EvidenceNode(f'confirm_factor_{t}','FACTOR',digest(['factor',t]),
            (f'confirm_source_{t}','frozen_model'),partition='CONFIRM',likelihood_semantics='CALIBRATED'))
        assert g.admit_factor(f'confirm_factor_{t}',model_digest=digest('locked model'),epoch=t)
    assert len(g.factors)==2
    assert g.roots('confirm_factor_0')==frozenset(('confirm_source_0',))
    assert g.roots('confirm_factor_0',include_fitted_model_training=True)==frozenset(('fit_input','confirm_source_0'))
    with pytest.raises(Refusal,match='fitted-model parameters'):
        EvidenceNode('badfit','MODEL_FIT',digest('bad'),('confirm_source_0',),partition='CONFIRM')


def test_plain_joint_filter_enforces_shared_image_factor_rule_before_commit():
    f=ExactGroupFieldFilter(demo_model());initial=epochs(1)[0]
    f.update(initial)
    baseline=(f.log_evidence, f.dependency_graph_digest, f.posterior.copy())
    bad=PhysicalEpoch(1,1.,(obs('camera_a',1,(1,),raw='shared_reused_image'),
                            obs('camera_b',1,(0,),raw='shared_reused_image')))
    with pytest.raises(Refusal,match='conflicting duplicate|shares a consumed raw source'):
        f.update(bad)
    assert (f.log_evidence,f.dependency_graph_digest,f.posterior)==baseline


def test_plain_filter_tracks_dependency_graph_after_revision_correction():
    m=demo_model();f=ExactGroupFieldFilter(m);seq=epochs(2)
    f.run(seq)
    original=f.dependency_graph_digest
    old=seq[1].opportunities[0]
    changed=replace(old,revision=1,marks=(0,0),source_sha256=digest('change'))
    assert f.correct(source_id=old.source_id,event_id=old.event_id,replacement=changed,lag=1)
    assert f.dependency_graph_digest!=original
    assert f.result()['factor_dependency_graph_digest']==f.dependency_graph_digest
    assert len(f.factors)==4
