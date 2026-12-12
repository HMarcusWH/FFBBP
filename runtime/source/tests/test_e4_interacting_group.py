"""E4 interacting-G-specific mathematical, adversarial and regression tests."""
from dataclasses import replace,asdict
from collections import Counter
from itertools import product
import copy
import math
import random

import pytest

from ffbbp.common import Refusal,BudgetExceeded,digest
from ffbbp.multisensor_group import ObservationOpportunity,PhysicalEpoch,SensorLaw
from ffbbp.interacting_group import (InteractingGroupModel,ExactInteractingGroupFilter,
                                     demo_model,epoch_likelihood,_candidate_merge,_candidate_split)
from ffbbp.interacting_group_reference import (independent_forward, independent_full_paths,
                                              independent_transition_events,
                                              independent_epoch_likelihood)


def op(source,t,marks=(),status='ACTIVE',revision=0,raw_id=None):
    return ObservationOpportunity(source,f'{source}-{t}',status,tuple(marks),revision=revision,
                                  source_sha256=digest(['E4',source,t,marks,revision]),raw_evidence_id=raw_id)


def epoch(t,a=(0,),b=(),status='ACTIVE'):
    return PhysicalEpoch(t,float(t),(op('A',t,a),op('B',t,b,status)))


def compare_marginals(a,b,tol=1e-11):
    assert abs(a['log_evidence']-b['log_evidence'])<tol
    p1=a['posterior'];p2=b['posterior']
    assert p1.keys()==p2.keys()
    assert max(abs(p1[x]-p2[x]) for x in p1)<tol


def test_initial_kernel_probability_and_valid_states():
    m=demo_model();events=m.transition_events(None)
    assert abs(sum(p for x,e,p in events)-1)<1e-12
    assert len(events)>100
    assert {e for _,e,_ in events}=={'MERGE','STAY'}
    for world,e,p in events:
        m.validate_world(world)
        assert p>=0


@pytest.mark.parametrize('sample',[0,1,2,5,11,23,55,81,99,137,169])
def test_independent_full_transition_kernel_rows(sample):
    m=demo_model();states=[x for x,p in m.transitions(None)]
    old=states[sample%len(states)]
    a={(s,e):p for s,e,p in m.transition_events(old)}
    b=independent_transition_events(m,old)
    assert a.keys()==b.keys()
    assert abs(sum(a.values())-1)<1e-11
    assert max(abs(a[k]-b[k]) for k in a)<1e-13


def test_independent_initial_transition_distribution():
    m=demo_model()
    a={(s,e):p for s,e,p in m.transition_events(None)}
    b=independent_transition_events(m,None)
    assert a.keys()==b.keys()
    assert max(abs(a[k]-b[k]) for k in a)<1e-13


def test_split_and_merge_are_explicit_and_normalized():
    m=demo_model()
    together=((0,1),);apart=((0,),(1,))
    s=m.group_event_kernel(together,(0,1));a=m.group_event_kernel(apart,(0,1))
    assert abs(sum(p for e,g,p in s)-1)<1e-12
    assert abs(sum(p for e,g,p in a)-1)<1e-12
    assert any(e=='SPLIT' and g==apart and p>0 for e,g,p in s)
    assert any(e=='MERGE' and g==together and p>0 for e,g,p in a)
    assert all(e!='MERGE' for e,g,p in s)
    assert all(e!='SPLIT' for e,g,p in a)
    assert _candidate_split(together)==(apart,)
    assert _candidate_merge(apart)==(together,)


def test_invalid_split_merge_events_route_to_stay_not_lost():
    m=demo_model()
    r=m.group_event_kernel((),())
    assert r==(('STAY',(),pytest.approx(1.)),)
    r=m.group_event_kernel((),(0,))
    assert r==(('STAY',((0,),),pytest.approx(1.)),)


def test_population_coupling_breaks_bernoulli_independence():
    m=demo_model();p=dict(m.existence_kernel(None))
    # At the first epoch with two absent slots, the odds ratio is exp(kappa).
    odds=p[(1,1)]*p[(0,0)]/(p[(1,0)]*p[(0,1)])
    assert odds==pytest.approx(math.exp(m.population_coupling),rel=1e-12)
    assert odds!=pytest.approx(1.,abs=1e-3)


def test_joint_motion_not_conditionally_factorizable():
    m=demo_model();old=(0,(0,0),((0,1),),(0,0))
    m.validate_world(old)
    p=dict(m._spatial_kernel(old,(1,1),((0,1),),0,(0,1)))
    odds=p[(0,0)]*p[(1,1)]/(p[(0,1)]*p[(1,0)])
    assert odds==pytest.approx(math.exp(2*m.group_motion_coupling),rel=1e-12)
    assert odds>1.3
    without=replace(m,group_motion_coupling=0.0)
    p2=dict(without._spatial_kernel(old,(1,1),((0,1),),0,(0,1)))
    odds2=p2[(0,0)]*p2[(1,1)]/(p2[(0,1)]*p2[(1,0)])
    assert odds2==pytest.approx(1.,abs=1e-12)


def test_overlapping_field_influences_independent_of_exclusive_group():
    m=demo_model();state=(0,(0,1),((0,),(1,)),(2,2))
    m.validate_world(state)
    assert all(x>0 for x in m.influence_options[2])
    assert len(state[2])==2
    assert m.effective_response(0,2)==pytest.approx(-.375)
    assert m.effective_response(0,2)!=m.effective_response(0,0)


@pytest.mark.parametrize('idx',[0,1,2,5,12,28,42,67,99,149,169])
def test_sensor_origin_enumeration_vs_independent_pgf(idx):
    m=demo_model();world=m.transitions(None)[idx%len(m.transitions(None))][0]
    for marks in [(),(0,),(1,),(0,0),(0,1),(1,1),(0,0,1)]:
        ep=PhysicalEpoch(0,0.,(op('A',0,marks),op('B',0,(),status='INACTIVE')))
        a=epoch_likelihood(m,world,ep,'A')
        b=epoch_likelihood(m,world,ep,'B')
        c=independent_epoch_likelihood(m,world,ep)
        assert a==pytest.approx(b,abs=1e-14)
        assert a==pytest.approx(c,abs=1e-14)


def test_full_observation_count_normalization_for_fixed_world():
    m=demo_model()
    world=next(s for s,p in m.transitions(None) if s[1]==(0,1))
    # Sums over all two-category count vectors approach 1 (Poisson tails negligible).
    p=0.
    for a in range(10):
        for b in range(10):
            ep=PhysicalEpoch(0,0.,(op('A',0,(0,)*a+(1,)*b),op('B',0,(),status='INACTIVE')))
            p+=epoch_likelihood(m,world,ep,'A')
    assert p==pytest.approx(1.,abs=2e-12)


def test_full_history_oracle_one_epoch():
    m=demo_model();e=epoch(0,(0,),(1,))
    f=ExactInteractingGroupFilter(m);f.run([e]);a={'log_evidence':f.log_evidence,'posterior':f.posterior}
    b=independent_forward(m,[e]);c=independent_full_paths(m,[e])
    compare_marginals(a,b);compare_marginals(a,c)


def test_full_history_oracle_two_epochs():
    m=demo_model();episodes=[epoch(0,(0,),()),epoch(1,(1,),(0,))]
    f=ExactInteractingGroupFilter(m);f.run(episodes)
    b=independent_forward(m,episodes)
    c=independent_full_paths(m,episodes,max_paths=100000)
    compare_marginals({'log_evidence':f.log_evidence,'posterior':f.posterior},b)
    compare_marginals({'log_evidence':f.log_evidence,'posterior':f.posterior},c)


def test_joint_forward_two_epoch_event_posterior_and_influence_marginals():
    m=demo_model();f=ExactInteractingGroupFilter(m)
    r=f.run([epoch(0,(0,),()),epoch(1,(1,),(0,))])
    assert r['posterior_worlds']>2
    assert abs(sum(r['field_posterior'].values())-1)<1e-10
    assert abs(sum(r['group_event_posterior'][0].values())-1)<1e-10
    assert abs(sum(r['group_event_posterior'][1].values())-1)<1e-10
    assert r['group_event_posterior'][1].get('SPLIT',0)>0
    assert r['group_event_posterior'][1].get('MERGE',0)>0
    assert all(0<r['overlapping_influence_probability'][eid]<1 for eid in m.entity_ids)
    for g in r['group_pairs']:
        assert g['p_exist_and_cogroup']<=g['p_both_exist']+1e-11
        assert g['p_cogroup_given_both'] is None or 0<=g['p_cogroup_given_both']<=1+1e-11
    assert r['claim']=='SOFT_ONLY'
    assert r['assurance']['conditional_PMBM_closure'] is False


def test_order_of_sensor_input_and_mark_order_no_effect():
    m=demo_model();a=op('A',0,(1,0));b=op('B',0,(1,0,1))
    e0=PhysicalEpoch(0,0.,(a,b));e1=PhysicalEpoch(0,0.,(b,a))
    assert e0==e1
    f=ExactInteractingGroupFilter(m);g=ExactInteractingGroupFilter(m)
    f.run([e0],algorithm='A');g.run([e1],algorithm='B')
    assert f.log_evidence==pytest.approx(g.log_evidence,abs=1e-12)
    assert f.posterior.keys()==g.posterior.keys()


def test_zero_target_population_reduces_to_independent_poisson_clutter():
    m=replace(demo_model(),birth_probability=(0.,0.))
    e=epoch(0,(0,1),(1,))
    a=ExactInteractingGroupFilter(m).run([e],algorithm='A')
    b=independent_forward(m,[e])
    expected=1.
    for source,marks in [('A',(0,1)),('B',(1,))]:
        law=m.sensor_map[source]
        for k in (0,1):
            count=Counter(marks)[k]
            rate=law.clutter_rate*law.clutter_mix[k]
            expected*=math.exp(-rate)*rate**count/math.factorial(count)
    assert math.exp(a['log_evidence'])==pytest.approx(expected,rel=1e-12)
    assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=1e-12)
    assert all(v==0 for v in a['entity_existence'].values())


def test_empty_active_vs_inactive_not_equivalent():
    m=demo_model()
    active=epoch(0,(),())
    inactive=epoch(0,(),(),status='INACTIVE')
    a=ExactInteractingGroupFilter(m).run([active])
    b=ExactInteractingGroupFilter(m).run([inactive])
    assert a['log_evidence']!=pytest.approx(b['log_evidence'])


def test_duplicate_raw_source_across_sensors_rejected():
    m=demo_model();a=op('A',0,(0,),raw_id='frame-0');b=op('B',0,(1,),raw_id='frame-0')
    with pytest.raises(Refusal,match='(shares a consumed raw source|conflicting duplicate source)'):
        ExactInteractingGroupFilter(m).run([PhysicalEpoch(0,0,(a,b))])


def test_duplicate_epoch_is_noop_not_double_likelihood():
    m=demo_model();f=ExactInteractingGroupFilter(m);e=epoch(0,(0,),())
    f.update(e);prior=f.log_evidence
    assert f.update(e)==1.
    assert f.log_evidence==prior
    assert len(f.epochs)==1


def test_atomic_failure_and_budget_refusal():
    m=demo_model();f=ExactInteractingGroupFilter(m,max_work=250)
    e=epoch(0,(0,),())
    f.update(e)
    before=(f.log_evidence,copy.deepcopy(f.posterior),copy.deepcopy(f.event_trace))
    with pytest.raises(BudgetExceeded):f.update(epoch(1,(0,),(1,)))
    assert (f.log_evidence,f.posterior,f.event_trace)==before
    assert len(f.epochs)==1


def test_unknown_and_unmodelled_sensor_refuse():
    m=demo_model()
    with pytest.raises(Refusal,match='coverage'):
        ExactInteractingGroupFilter(m).run([PhysicalEpoch(0,0.,(op('A',0,(0,)),))])
    with pytest.raises(Refusal):
        ExactInteractingGroupFilter(m).run([PhysicalEpoch(0,0.,(ObservationOpportunity('A','A0','UNKNOWN',(),source_sha256=digest('A0')),op('B',0,())) )])
    with pytest.raises(Refusal):
        ObservationOpportunity('A','A0','ACTIVE',(0,),source_sha256=digest('A0'),clock_uncertainty=.25)


def test_corrected_factor_full_replay_exact():
    m=demo_model();f=ExactInteractingGroupFilter(m)
    episodes=[epoch(0,(0,),()),epoch(1,(1,),())]
    f.run(episodes)
    repl=op('A',0,(1,),revision=1)
    assert f.correct('A','A-0',repl)
    baseline=ExactInteractingGroupFilter(m)
    baseline.run([PhysicalEpoch(0,0.,(repl,episodes[0].opportunities[1])),episodes[1]])
    assert f.log_evidence==pytest.approx(baseline.log_evidence,abs=1e-12)
    assert max(abs(f.posterior[k]-baseline.posterior[k]) for k in f.posterior)<1e-12
    assert f.generation==1
    assert len(f.revisions)==1
    assert not f.correct('A','A-0',repl)
    with pytest.raises(Refusal,match='stale'):f.correct('A','A-0',op('A',0,(0,),revision=0))


def test_corrected_factor_failed_replay_leaves_old_state():
    m=demo_model();f=ExactInteractingGroupFilter(m)
    f.run([epoch(0,(0,),()),epoch(1,(1,),())]);before=(f.log_evidence,copy.deepcopy(f.posterior),f.generation)
    with pytest.raises(Refusal):f.correct('A','A-0',op('B',0,(1,),revision=1))
    assert (f.log_evidence,f.posterior,f.generation)==before


def test_budget_refusal_initial_state_not_valid_evidence():
    m=demo_model();f=ExactInteractingGroupFilter(m,max_worlds=5)
    with pytest.raises(BudgetExceeded):f.run([epoch(0,(0,),())])
    assert not f.posterior and not f.epochs


def test_model_schema_guards_and_non_stochastic_matrix():
    m=demo_model();raw=asdict(m)
    assert InteractingGroupModel.from_dict(raw).model_digest==m.model_digest
    with pytest.raises(Refusal):InteractingGroupModel.from_dict({**raw,'new_field':1})
    with pytest.raises(Refusal):replace(m,field_transition=((.7,.7),(.2,.8)))
    with pytest.raises(Refusal):replace(m,influence_options=((1.,0.),(0.,1.)))
    with pytest.raises(Refusal):replace(m,group_event_weights=(1.,1.,1.))


def test_group_size_three_partition_event_normalization():
    m=replace(demo_model(),entity_ids=('e0','e1','e2'),birth_probability=(.3,.3,.3),survival_probability=(.8,.8,.8))
    partitions=[(),((0,),),((0,),(1,)),((0,1),),((0,1,2),),((0,),(1,),(2,))]
    for old in partitions:
        for live in ((0,1,2),(0,2),(1,),()):
            row=m.group_event_kernel(old,live)
            assert sum(p for e,g,p in row)==pytest.approx(1.,abs=1e-12)
            for event,group,p in row:
                assert sorted(x for b in group for x in b)==list(live)
                assert event in ('STAY','SPLIT','MERGE')


def test_no_fake_external_authorization_status():
    r=ExactInteractingGroupFilter(demo_model()).run([epoch(0,(0,),())])
    assert r['status']=='E4_EXACT_FINITE_JOINT_G_BINARY64'
    assert r['assurance']['production_authorized'] is False
    assert r['assurance']['external_validation'] is False
    assert r['assurance']['general_variable_cardinality'] is False


def test_three_entity_slot_nontrivial_joint_world_reference():
    m=demo_model()
    m=replace(m,entity_ids=('e0','e1','e2'),birth_probability=(.7,.7,.8),
              survival_probability=(.9,.9,.9),field_values=((.2,-.1),),
              field_initial=(1.,),field_transition=((1.,),),
              influence_options=((1.,0.),(.5,.5)),influence_initial=(.5,.5),
              influence_transition=((.8,.2),(.2,.8)))
    e=epoch(0,(1,),(0,))
    x=ExactInteractingGroupFilter(m,max_worlds=600,max_work=20000).run([e])
    b=independent_forward(m,[e],max_worlds=600,max_terms=20000)
    assert x['log_evidence']==pytest.approx(b['log_evidence'],abs=1e-12)
    assert x['posterior_worlds']>50
    assert len(x['group_pairs'])==3
    assert all(0<=p<=1 for p in x['overlapping_influence_probability'].values())


def test_total_mark_budget_is_hard_refusal():
    m=demo_model()
    e=epoch(0,(0,)*9,())
    with pytest.raises(BudgetExceeded,match='categorical marks budget'):
        ExactInteractingGroupFilter(m,max_marks=8).run([e])


def test_group_motion_interaction_still_active_given_shared_latent_field():
    m=demo_model()
    fixed_field=(0,(0,1),((0,1),),(0,0))
    m.validate_world(fixed_field)
    spatial=dict(m._spatial_kernel(fixed_field,(1,1),((0,1),),0,(0,0)))
    # Holding f, group, influence modes and past physical states constant does
    # NOT remove the cross-object interaction from the next-state distribution.
    p_x0_y0=spatial[(0,0)]+spatial[(0,1)]
    p_x1_y0=spatial[(0,0)]+spatial[(1,0)]
    assert abs(spatial[(0,0)]-p_x0_y0*p_x1_y0)>1e-3


def test_exact_mechanism_nonidentifiability_when_detection_zero():
    base=demo_model()
    zero_sensors=tuple(replace(s,detection_by_state=(0.,0.),field_gain=0.) for s in base.sensors)
    x=replace(base,sensors=zero_sensors,group_motion_coupling=-1.1,
              population_coupling=.7,field_motion_gain=.4)
    y=replace(base,sensors=zero_sensors,group_motion_coupling=1.4,
              population_coupling=-.6,field_motion_gain=-.8)
    observations=[epoch(0,(1,),()),epoch(1,(),(0,))]
    r0=ExactInteractingGroupFilter(x).run(observations)
    r1=ExactInteractingGroupFilter(y).run(observations)
    # The complete observation law is clutter-only; no likelihood statistic
    # can recover which group/movement story generated hidden states.
    assert r0['log_evidence']==pytest.approx(r1['log_evidence'],abs=1e-13)
    assert x.model_digest!=y.model_digest
    assert r0['assurance']['causal_identification'] is False


def test_source_correction_with_new_conflicting_raw_root_refuses_atomically():
    m=demo_model();f=ExactInteractingGroupFilter(m)
    f.run([epoch(0,(0,),()),epoch(1,(1,),())]);before=(f.log_evidence,copy.deepcopy(f.posterior),f.generation)
    replacement=op('A',0,(1,),revision=1,raw_id='B:B-0')
    with pytest.raises(Refusal):f.correct('A','A-0',replacement)
    assert (f.log_evidence,f.posterior,f.generation)==before


def test_source_epoch_evidence_factor_semantics():
    m=demo_model();filter=ExactInteractingGroupFilter(m)
    e0=epoch(0,(0,),())
    r=filter.run([e0]);assert r['factor_graph_digest']
    assert len(filter.evidence_factors)==2
    assert ('A','A-0') in filter.evidence_factors
    assert ('B','B-0') in filter.evidence_factors
    assert r['trace'][0]['transition_terms']>0
    assert r['trace'][0]['states']==r['posterior_worlds']
