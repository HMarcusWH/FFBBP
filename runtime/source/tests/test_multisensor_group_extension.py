"""New, independent E1/E3/E4/E6 extension gates; not legacy tests."""
from dataclasses import replace
from collections import Counter
from fractions import Fraction
from itertools import product
import copy
import json
import math
import random

import pytest

from ffbbp.common import Refusal, BudgetExceeded, digest
from ffbbp.model import example_model
from ffbbp.field import JointFilter, InferenceConfig
from ffbbp.observations import Scan,validate_sequence
from ffbbp.multisensor_group import (
    ObservationOpportunity as O, PhysicalEpoch as E, SensorLaw,
    ExactGroupFieldFilter as Filter, FiniteGroupFieldModel as Model,
    all_partitions, canonical_partition, demo_model,likelihood_A,likelihood_B,epoch_likelihood
)
from ffbbp.finite_quotient import check_quotient
from ffbbp.work_control import WorkProposal, WorkGrant, BudgetLedger, verify_journal, execute_with_grant


def opp(source='camera_a',event='a0',marks=(1,),status='ACTIVE',revision=0,**kwargs):
    return O(source,event,status,tuple(marks),revision=revision,source_sha256=digest(['synthetic',source,event,marks,status,revision]),**kwargs)


def epoch(t,*,a=(1,),b=(0,),b_status='ACTIVE'):
    return E(t,float(t),(opp('camera_a',f'a{t}',a),opp('camera_b',f'b{t}',b,b_status)))


def test_legacy_scan_guard_refuses_same_time_before_transition():
    model=example_model()
    scans=[Scan(0,0.,'camera_a','a',((.2,),)),Scan(1,0.,'camera_b','b',((.4,),))]
    with pytest.raises(Refusal,match='same-time'):
        validate_sequence(scans,model)
    filt=JointFilter(model,InferenceConfig(engine='finite',particles=4))
    filt.update(scans[0])
    baseline=(filt.log_evidence,len(filt.scans))
    with pytest.raises(Refusal,match='same-time'):
        filt.update(scans[1])
    assert (filt.log_evidence,len(filt.scans))==baseline


def test_legacy_uncertain_cross_source_alignment_refused_without_single_source_regression():
    model=example_model()
    one_source=[Scan(0,0.,'camera_a','a',((.2,),),clock_uncertainty=.2),
                Scan(1,1.,'camera_a','b',((.4,),),clock_uncertainty=.2)]
    validate_sequence(one_source,model)  # Metadata retained, no time likelihood inferred.
    ambiguous=[one_source[0],Scan(1,.3,'camera_b','b',((.4,),),clock_uncertainty=.2)]
    with pytest.raises(Refusal,match='cross-source'):
        validate_sequence(ambiguous,model)
    filt=JointFilter(model,InferenceConfig(engine='finite',particles=4))
    filt.update(one_source[0])
    with pytest.raises(Refusal,match='cross-source'):
        filt.update(ambiguous[1])


def test_two_sensor_opportunities_share_one_physical_epoch():
    model=demo_model()
    ref=Filter(model)
    e=epoch(0,a=(1,0),b=(0,1))
    evidence=ref.update(e)
    assert evidence>0 and len(ref.epochs)==1
    assert ref.trace[0]['factor_count']==2
    assert sum(ref.result()['field_posterior'].values())==pytest.approx(1)
    assert sum(ref.result()['group_probabilities'].values())==pytest.approx(1)
    assert ref.result()['sensor_opportunities']==2
    assert ref.result()['status']=='FINITE_JOINT_ENUMERATION_BINARY64'
    assert ref.result()['assurance']['operational_authorization'] is False


def test_inactive_sensor_does_not_contribute_likelihood():
    model=demo_model()
    active_only=Filter(model)
    with_inactive=Filter(model)
    # Both runs have explicitly absent B; changing only B's event key does
    # not create a measurement factor, while explicit availability is retained.
    baseline=E(0,0.,(opp('camera_a','a0',(1,)),opp('camera_b','b0',(),status='INACTIVE')))
    mixed=E(0,0.,(opp('camera_a','a0',(1,)),opp('camera_b','b1',(),status='INACTIVE')))
    a=active_only.update(baseline)
    b=with_inactive.update(mixed)
    assert a==pytest.approx(b,rel=1e-13)
    assert active_only.posterior==pytest.approx(with_inactive.posterior,rel=1e-13)


def test_active_empty_sensor_is_observational_information():
    model=demo_model()
    active_empty=Filter(model).run([E(0,0.,(opp('camera_a','a0',(),status='INACTIVE'),opp('camera_b','b0',())))])
    inactive=Filter(model).run([E(0,0.,(opp('camera_a','a0',(),status='INACTIVE'),opp('camera_b','b0',(),status='INACTIVE')))])
    assert active_empty['log_evidence']<inactive['log_evidence']
    assert active_empty['entity_existence']!=inactive['entity_existence']


def test_unknown_availability_fails_closed_without_partial_commit():
    f=Filter(demo_model())
    with pytest.raises(Refusal,match='UNKNOWN'):
        f.update(E(0,0.,(opp('camera_a','a0',(),status='UNKNOWN'),opp('camera_b','b0',(),status='INACTIVE'))))
    assert len(f.epochs)==0 and not f.posterior and not f.factors


@pytest.mark.parametrize('member_count,expected',[(1,1),(2,2),(3,5)])
def test_partition_enumeration_and_canonicalization(member_count,expected):
    assert len(all_partitions(tuple(range(member_count))))==expected
    for p in all_partitions(tuple(range(member_count))):
        assert canonical_partition(p)==p


def test_overlapping_exclusive_group_membership_refused():
    with pytest.raises(Refusal,match='overlaps'):
        canonical_partition(((0,1),(1,2)))


def test_dynamic_group_kernel_normalizes_split_merge_and_motion():
    m=demo_model(entity_count=3)
    for old in all_partitions((0,1,2)):
        for states in product((-1,0,1),repeat=3):
            row=m.group_kernel(old,states)
            assert sum(row.values())==pytest.approx(1,abs=1e-12)
            assert all(v>0 for v in row.values())
    start=((0,1,2),)
    assert ((0,), (1,2)) in m.group_kernel(start,(0,0,0))
    assert ((0,1,2),) in m.group_kernel(((0,), (1,), (2,)),(0,0,0))


def test_physical_group_field_transitions_are_normalized():
    m=demo_model(entity_count=3)
    first=m.transitions(None)
    assert sum(first.values())==pytest.approx(1,abs=1e-12)
    for state in first:
        row=m.transitions(state)
        assert sum(row.values())==pytest.approx(1,abs=1e-12)
        assert all(w>=0 for w in row.values())


def test_two_independent_sensor_likelihood_algorithms_agree():
    m=demo_model(entity_count=3)
    rng=random.Random(20261012)
    worlds=list(m.transitions(None))
    samples=[worlds[i] for i in rng.sample(range(len(worlds)),30)]
    for world in samples:
        for sensor in m.sensors:
            for marks in ((),(0,),(1,),(0,0),(0,1),(1,1),(1,1,1)):
                a=likelihood_A(m,world,sensor,marks)
                b=likelihood_B(m,world,sensor,marks)
                assert a==pytest.approx(b,rel=2e-13,abs=1e-16)


def test_sensor_reordering_is_invariant_under_explicit_independence():
    m=demo_model()
    a=opp('camera_a','a0',(0,1))
    b=opp('camera_b','b0',(0,1))
    f=Filter(m).run([E(0,0.,(a,b))])
    g=Filter(m).run([E(0,0.,(b,a))])
    assert f['log_evidence']==pytest.approx(g['log_evidence'],abs=1e-14)


def test_categorical_count_sensor_law_total_mass_near_one():
    m=demo_model(entity_count=2)
    world=next(s for s in m.transitions(None) if s[1]==(0,1))
    law=m.sensors[0]
    # Finite truncation of infinite Poisson clutter support has negligible tail.
    total=0.
    for n0 in range(9):
        for n1 in range(9):total+=likelihood_A(m,world,law,(0,)*n0+(1,)*n1)
    assert total==pytest.approx(1,abs=1e-10)


def test_two_and_three_epoch_streaming_agrees_with_independent_sensor_oracle():
    m=demo_model(entity_count=3)
    epochs=[epoch(0,a=(1,0),b=(1,)),epoch(1,a=(1,),b=()),epoch(2,a=(0,),b=(1,0))]
    a=Filter(m).run(epochs,algorithm='A')
    b=Filter(m).run(epochs,algorithm='B')
    assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=1e-12)
    assert a['entity_existence']==pytest.approx(b['entity_existence'],rel=1e-12)
    for row0,row1 in zip(a['pairwise_group'],b['pairwise_group']):
        assert row0['p_exist_and_cogroup']==pytest.approx(row1['p_exist_and_cogroup'],abs=1e-12)
    assert a['posterior_states']==142
    assert len(a['pairwise_group'])==3


def test_uncertainty_of_existence_retained_in_cogroup_result():
    m=demo_model()
    r=Filter(m).run([epoch(0)])
    row=r['pairwise_group'][0]
    assert row['p_exist_and_cogroup'] < row['p_both_exist']
    assert row['p_cogroup_given_both_exist']==pytest.approx(row['p_exist_and_cogroup']/row['p_both_exist'])
    assert 0<=row['p_exist_and_cogroup']<=row['p_both_exist']<=1


def test_duplicate_opportunity_and_unknown_sensor_rejected():
    a=opp('camera_a','a0',(1,)); b=opp('camera_a','a1',(1,))
    with pytest.raises(Refusal,match='multiple exposures'):
        E(0,0.,(a,b))
    with pytest.raises(Refusal,match='unsupported'):
        Filter(demo_model()).update(E(0,0.,(opp('camera_a','a0',(1,)),opp('unknown','x',(1,)))))


def test_correlated_sensor_law_must_be_explicit():
    with pytest.raises(Refusal,match='shared'):
        opp(independence='UNKNOWN_DEPENDENCE')
    with pytest.raises(Refusal,match='time uncertainty'):
        opp(clock_uncertainty=.2)


def test_revision_replay_exactly_matches_offline_recompute():
    m=demo_model()
    baseline=Filter(m);initial=[epoch(i,a=(1,),b=(0,)) for i in range(3)]
    baseline.run(initial)
    replacement=opp('camera_b','b1',(1,1),revision=1)
    assert baseline.correct(source_id='camera_b',event_id='b1',replacement=replacement,lag=2)
    offline=[initial[0],E(1,1.,(initial[1].opportunities[0],replacement)),initial[2]]
    comparison=Filter(m).run(offline)
    assert baseline.log_evidence==pytest.approx(comparison['log_evidence'],abs=1e-12)
    assert baseline.result()['group_probabilities']==pytest.approx(comparison['group_probabilities'],rel=1e-12)
    assert baseline.generation==1
    assert not baseline.correct(source_id='camera_b',event_id='b1',replacement=replacement,lag=2)
    with pytest.raises(Refusal,match='revision'):
        baseline.correct(source_id='camera_b',event_id='b1',replacement=opp('camera_b','b1',(),revision=0))


def test_correction_lag_guard_preserves_state():
    m=demo_model();f=Filter(m);f.run([epoch(i) for i in range(4)])
    current=(f.log_evidence,f.generation,len(f.epochs))
    with pytest.raises(Refusal,match='lag'):
        f.correct(source_id='camera_a',event_id='a0',replacement=opp('camera_a','a0',(0,),revision=1),lag=1)
    assert (f.log_evidence,f.generation,len(f.epochs))==current


def test_out_of_order_epoch_refusal_preserves_previous_posterior():
    f=Filter(demo_model());f.update(epoch(0))
    snapshot=f.posterior.copy();evidence=f.log_evidence
    with pytest.raises(Refusal,match='out-of-order'):
        f.update(epoch(2))
    assert f.posterior==snapshot and f.log_evidence==evidence
    with pytest.raises(Refusal,match='time must advance'):
        f.update(E(1,0.,(opp('camera_a','a1',(0,)),opp('camera_b','b1',(),status='INACTIVE'))))


def test_same_source_event_collision_fails_closed():
    f=Filter(demo_model());f.update(epoch(0))
    with pytest.raises(Refusal,match='duplicate'):
        f.update(E(1,1.,(opp('camera_a','a0',(0,)),opp('camera_b','b1',(),status='INACTIVE'))))


def test_budget_refusal_is_transactional():
    f=Filter(demo_model(entity_count=3),max_transitions=5)
    with pytest.raises(BudgetExceeded): f.update(epoch(0))
    assert not f.posterior and not f.epochs and f.log_evidence==0


def test_multicoordinate_field_influence_not_exclusive_group_membership():
    m=demo_model();assert len(m.field_values[0])==2
    assert m.response_weights[0][0]>0 and m.response_weights[0][1]>0
    r=Filter(m).run([epoch(0)])
    assert sum(r['field_posterior'].values())==pytest.approx(1)
    assert sum(r['group_probabilities'].values())==pytest.approx(1)


def make_work(factor_digests=('2'*64,),generation=0,cpu_budget=1000.,profile='finite-reference-cpu-v1'):
    return WorkProposal('EPOCH_EXACT','a'*64,'b'*64,'c'*64,generation,'d'*64,profile,
                        'world_transitions',50000,cpu_budget,0.,64_000_000,5000.,tuple(factor_digests))


def test_allfather_style_resource_grant_and_independent_replay():
    ledger=BudgetLedger(cpu_total_ms=1100.,source_lock_digest='f'*64)
    proposal=make_work(cpu_budget=1000.)
    grant=ledger.admit(proposal)
    r=execute_with_grant(ledger,grant,lambda: Filter(demo_model()).run([epoch(0)]))
    assert r['authority']=='COMPUTE_RESULT_ONLY' and r['scientific_claim_authorized'] is False
    assert r['output']['assurance']['operational_authorization'] is False
    assert ledger.snapshot()['reserved']==0
    assert verify_journal(ledger.journal)['valid']
    with pytest.raises(Refusal,match='not active'):
        ledger.settle(grant,measured_cpu_ms=.1)


def test_concurrent_budget_reservations_fail_closed():
    ledger=BudgetLedger(cpu_total_ms=30.,source_lock_digest='e'*64)
    p=make_work(cpu_budget=25.)
    g=ledger.admit(p)
    with pytest.raises(BudgetExceeded):ledger.admit(make_work(cpu_budget=25.))
    ledger.settle(g,measured_cpu_ms=20.)
    assert verify_journal(ledger.journal)['valid']


def test_work_grant_source_generation_fence_and_tampering():
    ledger=BudgetLedger(cpu_total_ms=50.,source_lock_digest='f'*64)
    grant=ledger.admit(make_work(cpu_budget=30.))
    ledger.supersede()
    with pytest.raises(Refusal,match='not active'):
        execute_with_grant(ledger,grant,lambda: 1)
    with pytest.raises(Refusal,match='stale generation'):
        ledger.admit(make_work(cpu_budget=1.))
    fresh=ledger.admit(make_work(cpu_budget=5.,generation=1))
    ledger.settle(fresh,measured_cpu_ms=2.)
    assert verify_journal(ledger.journal)['valid']
    altered=copy.deepcopy(ledger.journal);altered[-1]['actual_cpu_ms']=999.
    assert not verify_journal(altered)['valid']


def test_work_proposal_validation_typed_native_units():
    with pytest.raises(Refusal,match='unregistered'):
        replace(make_work(),native_unit='uci_nodes')
    with pytest.raises(Refusal,match='nonnegative'):
        replace(make_work(),cpu_budget_ms=float('nan'))
    with pytest.raises(Refusal,match='duplicate factor'):
        replace(make_work(),factor_digests=('a'*64,'a'*64))


def test_work_overrun_fails_closed_and_is_receipted():
    ledger=BudgetLedger(cpu_total_ms=50.,source_lock_digest='f'*64)
    grant=ledger.admit(make_work(cpu_budget=1.))
    with pytest.raises(BudgetExceeded,match='overrun'):
        ledger.settle(grant,measured_cpu_ms=2.)
    report=verify_journal(ledger.journal)
    assert report['valid'] and ledger.journal[-1]['disposition']=='OVER_BUDGET'


def test_exact_perm_kernel_intertwining_suffices_when_observations_equal():
    states=('a','b','c','d')
    # a,b and c,d can be compressed: same aggregate exit law and same emission.
    kernel={s:{'a':Fraction(1,4),'b':Fraction(1,4),'c':Fraction(1,4),'d':Fraction(1,4)} for s in states}
    obs={s:{'red':Fraction(1,2),'blue':Fraction(1,2)} for s in states}
    quotient=dict(zip(states,('X','X','Y','Y')))
    check=check_quotient(states,kernel,obs,quotient)
    assert check['joint_observation_transition_preservation']
    assert check['baseline']['reduced_transition_if_valid']['X']=={'X':'1/2','Y':'1/2'}


def test_perm_quotient_observation_witness_blocks_reduction():
    states=(0,1)
    K={0:{0:Fraction(3,4),1:Fraction(1,4)},1:{0:Fraction(1,4),1:Fraction(3,4)}}
    observations={0:{'yes':Fraction(1,4),'no':Fraction(3,4)},1:{'yes':Fraction(3,4),'no':Fraction(1,4)}}
    check=check_quotient(states,K,observations,{0:'collapsed',1:'collapsed'})
    assert not check['joint_observation_transition_preservation']
    assert any(w['type']=='observation' for w in check['baseline']['witnesses'])


def test_perm_quotient_intervention_can_break_baseline_compatibility():
    states=('a','b')
    Q={'a':'one','b':'one'}
    kernel={s:{'a':Fraction(1,2),'b':Fraction(1,2)} for s in states}
    obs={s:{'0':Fraction(1)} for s in states}
    changed={'a':{'a':Fraction(1),'b':Fraction(0)},'b':{'a':Fraction(0),'b':Fraction(1)}}
    # On the trivial one-state quotient this intervention still intertwines.
    assert check_quotient(states,kernel,obs,Q,interventions={'move':changed})['joint_observation_transition_preservation']
    # But intervene on the observation channel: a previously sufficient compression fails.
    changed_obs={'a':{'0':Fraction(1)},'b':{'0':Fraction(1,2),'1':Fraction(1,2)}}
    assert not check_quotient(states,kernel,changed_obs,Q)['joint_observation_transition_preservation']


def test_two_independent_evidence_algorithms_on_newly_simulated_worlds():
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
    from independent_synth import generate
    model=demo_model(entity_count=3)
    for seed in range(20):
        episodes,oracle=generate(model,seed,horizon=2,outage_epochs=({(1,'camera_b')} if seed%3==0 else set()))
        assert len(oracle)==2 and len(episodes)==2
        a=Filter(model).run(episodes,algorithm='A')
        b=Filter(model).run(episodes,algorithm='B')
        assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=2e-12)
        assert sum(a['group_probabilities'].values())==pytest.approx(1,abs=1e-11)


def test_two_sensor_binary_known_state_exact_rational_witness():
    m=Model(entity_ids=('a',),field_values=((0.,),),field_initial=(1.,),field_transition=((1.,),),
            state_count=2,birth_probability=(1.,),birth_state=(.5,.5),survival_probability=(1.,),
            motion_transition=((.8,.2),(.2,.8)),response_weights=((0.,),),
            sensors=(SensorLaw('camera_a',(1.,1.),(.1,.9),0.,(.5,.5)),
                     SensorLaw('camera_b',(1.,1.),(.1,.9),0.,(.5,.5))))
    r=Filter(m);evidence=r.update(E(0,0.,(opp('camera_a','a0',(1,)),opp('camera_b','b0',(1,)))))
    posterior_one=sum(p for (field,states,group),p in r.posterior.items() if states==(1,))
    assert evidence==pytest.approx(Fraction(41,100),abs=1e-15)
    assert posterior_one==pytest.approx(Fraction(81,82),abs=1e-15)
    # The previous flattening performs an incorrect extra Markov transition:
    first=[.5*.1,.5*.9];z=sum(first);q=[v/z for v in first]
    predictive=[q[0]*.8+q[1]*.2,q[0]*.2+q[1]*.8]
    wrong=z*(predictive[0]*.1+predictive[1]*.9)
    assert wrong==pytest.approx(Fraction(173,500),abs=1e-15)
    assert abs(wrong-evidence)>.06


def test_unlisted_sensor_cannot_disappear_without_availability_evidence():
    m=demo_model()
    with pytest.raises(Refusal,match='configured sensors'):
        Filter(m).update(E(0,0.,(opp('camera_a','a0',(1,)),)))


def test_placeholder_hash_refused():
    with pytest.raises(Refusal,match='placeholder'):
        O('camera_a','a0','ACTIVE',(1,),source_sha256='0'*64)


def test_controlled_epoch_end_to_end_same_as_independent_serial_owner():
    from ffbbp.controlled_epoch import controlled_exact_run
    model=demo_model(entity_count=3)
    episodes=[epoch(0),epoch(1,a=(0,1),b=(1,)),epoch(2)]
    ledger=BudgetLedger(cpu_total_ms=1500.,source_lock_digest='e'*64)
    wrapped=controlled_exact_run(model,episodes,ledger,cpu_budget_ms=1400.,max_transitions=250000)
    serial=Filter(model).run(episodes)
    assert wrapped['status']=='SOFT_ONLY'
    assert wrapped['posterior']['log_evidence']==pytest.approx(serial['log_evidence'],rel=1e-14)
    assert wrapped['posterior']['group_probabilities']==pytest.approx(serial['group_probabilities'],rel=1e-14)
    assert wrapped['execution_receipt']['journal_verified'] is True
    assert wrapped['execution_receipt']['claim_authority'] is False
    assert len(wrapped['posterior']['factor_lineage'])==6
    assert not wrapped['posterior']['assurance']['operational_authorization']


def test_cli_epoch_demo_and_serialized_replay(tmp_path):
    from ffbbp.cli import main
    from pathlib import Path
    initial=tmp_path/'evidence-A';other=tmp_path/'evidence-B'
    assert main(['epoch-demo','--entities','3','--epochs','3','--out',str(initial)])==0
    assert main(['epoch-infer','--model',str(initial/'model.json'),'--epochs-json',str(initial/'epochs.json'),
                 '--algorithm','B','--out',str(other)])==0
    a=json.loads((initial/'posterior.json').read_text())
    b=json.loads((other/'posterior.json').read_text())
    assert a['input_digest']==b['input_digest']
    assert a['model_digest']==b['model_digest']
    assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=1e-12)
    assert a['group_probabilities']==pytest.approx(b['group_probabilities'],abs=1e-12)
    assert len(a['factor_lineage'])==6


def test_group_motion_interaction_influences_joint_dynamics():
    m=demo_model(entity_count=2)
    old=(0,1)
    grouped=((0,1),)
    separate=((0,), (1,))
    move_together=dict(m._slot_options(0,old,grouped,0))
    move_separate=dict(m._slot_options(0,old,separate,0))
    assert move_together[1]>move_separate[1]


def test_independent_world_transition_with_no_sensor_information_matches_closed_form():
    m=Model(entity_ids=('a',),field_values=((0.,),),field_initial=(1.,),field_transition=((1.,),),
            state_count=1,birth_probability=(.3,),birth_state=(1.,),survival_probability=(.8,),
            motion_transition=((1.,),),response_weights=((0.,),),
            sensors=(SensorLaw('camera_a',(1.,),(.5,),0.,(.5,.5)),))
    epochs=[E(t,float(t),(opp('camera_a',f'a{t}',(),status='INACTIVE'),)) for t in range(2)]
    r=Filter(m)
    assert r.update(epochs[0])==pytest.approx(1.,abs=1e-14)
    assert r.result()['entity_existence']['a']==pytest.approx(.3,abs=1e-14)
    assert r.update(epochs[1])==pytest.approx(1.,abs=1e-14)
    assert r.result()['entity_existence']['a']==pytest.approx(.3*.8+.7*.3,abs=1e-14)


def test_group_and_field_ablation_bank_normalized_no_auto_causal_claim():
    from ffbbp.finite_model_bank import compare_ablation_bank
    m=demo_model()
    e=[epoch(0),epoch(1)]
    a=compare_ablation_bank(m,e,algorithm='A')
    b=compare_ablation_bank(m,e,algorithm='B')
    assert a['status']=='FINITE_SOFT_MODEL_COMPARISON_BINARY64'
    assert set(a['models'])=={'COUPLED','NO_FIELD_RESPONSE','NO_DIRECT_GROUP_MOTION','NO_FIELD_OR_DIRECT_GROUP_MOTION'}
    assert sum(v['posterior_model_probability'] for v in a['models'].values())==pytest.approx(1)
    for k in a['models']:
        assert a['models'][k]['log_evidence']==pytest.approx(b['models'][k]['log_evidence'],abs=1e-12)
    assert a['assurance']['causal_identification'] is False
    assert a['assurance']['scientific_false_alarm_calibration'] is False


def test_untrusted_worker_cannot_change_scientific_claim_authority():
    from ffbbp.work_control import WorkProposal, WorkGrant
    p=make_work()
    with pytest.raises(Refusal,match='claim'):
        WorkGrant(p,1,1,'f'*64,authority='CERTIFY_FIELD_EXISTS')


def test_identical_retransmission_is_idempotent_no_second_factor():
    m=demo_model();f=Filter(m);e=epoch(0)
    z=f.update(e);before=(f.log_evidence,len(f.trace),len(f.factors))
    assert f.update(e)==1.0
    assert (f.log_evidence,len(f.trace),len(f.factors))==before
    with pytest.raises(Refusal,match='versioned replay'):
        f.update(E(0,0.,(opp('camera_a','a0',(0,)),opp('camera_b','b0',(0,)))))
