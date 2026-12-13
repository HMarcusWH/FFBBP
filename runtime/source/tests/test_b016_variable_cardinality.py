"""B016 genuinely variable-cardinality interacting G population regressions."""
from dataclasses import replace,asdict
import math,random
from collections import defaultdict

import pytest

from ffbbp.common import BudgetExceeded,Refusal,NumericInconclusive,digest
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity
from ffbbp.variable_group import demo_model,VariableCardinalityGroupModel,epoch_likelihood
from ffbbp.variable_group_smc import VariableGTransitionSampler,VariableGParticleFilter
from ffbbp.variable_group_reference import full_history_oracle,forward_reference,tv_distance


def observation(t,marks=(),status='ACTIVE',revision=0):
    return ObservationOpportunity('A',f'A-{t}',status,tuple(marks),revision=revision,
        source_sha256=digest(['B016',t,marks,revision]))


def epoch(t,marks=(),status='ACTIVE'):
    return PhysicalEpoch(t,float(t),(observation(t,marks,status),))


def small():return demo_model(max_live=2,max_ever_born=2)


def test_true_variable_cardinality_and_monotonic_nonreused_birth_ids():
    m=demo_model(max_live=3,max_ever_born=5)
    states=m.transition_events(None)
    assert {len(s[2]) for s,e,p in states}>={0,1,2}
    old=(0,2,((1,0,1),),((1,),))
    m.validate_world(old)
    follow=m.transition_events(old,max_terms=100000)
    assert any(len(s[2])==2 and s[1]==3 for s,e,p in follow)
    assert all(0 not in {v[0] for v in s[2]} for s,e,p in follow)
    assert all(s[1]>=2 for s,e,p in follow)
    assert abs(math.fsum(p for s,e,p in follow)-1)<1e-11


def test_initial_poisson_truncation_is_exactly_normalized_at_zero_coupling():
    m=replace(small(),population_coupling=0.0)
    row=m.population_kernel(None)
    assert {s for s,k,p in row}=={()}
    lam=m.birth_rate
    denom=math.fsum(lam**j/math.factorial(j) for j in range(3))
    for survivors,k,p in row:
        assert p==pytest.approx((lam**k/math.factorial(k))/denom,rel=1e-13)
    assert math.fsum(p for s,k,p in row)==pytest.approx(1.,abs=1e-13)


def test_birth_and_survival_joint_interaction_odds():
    m=replace(small(),birth_rate=0.,survival_by_site=(.5,.5),population_coupling=.65)
    # No slots: both already born, two alive, no future births possible.
    old=(0,2,((0,0,0),(1,0,1)),((0,),(1,)))
    p={tuple(s):v for s,k,v in m.population_kernel(old)}
    odds=p[(0,1)]*p[()]/(p[(0,)]*p[(1,)])
    assert odds==pytest.approx(math.exp(.65),rel=1e-12)
    assert odds>1.5


def test_split_merge_zero_capacity_and_normalization():
    m=small();old=(0,2,((0,0,0),(1,1,1)),((0,1),))
    m.validate_world(old)
    events=m.group_kernel(old,(0,1))
    assert any(ev=='SPLIT' and grp==((0,),(1,)) for ev,grp,p in events)
    assert math.fsum(p for e,g,p in events)==pytest.approx(1.)
    other=replace(m,model_id='B016_SECOND')
    old2=(0,2,old[2],((0,),(1,)))
    assert any(ev=='MERGE' for ev,grp,p in other.group_kernel(old2,(0,1)))
    cap_row=m.population_kernel(old)
    assert all(k==0 for survivors,k,p in cap_row)


def test_joint_spatial_motion_has_nontrivial_pair_odds():
    m=small();ids=(0,1);modes=(0,1);group=((0,1),)
    probs=dict(m.spatial_kernel(None,ids,group,0,modes))
    odds=probs[(0,0)]*probs[(1,1)]/(probs[(0,1)]*probs[(1,0)])
    assert odds==pytest.approx(math.exp(2*m.group_motion_coupling))
    independent=replace(m,group_motion_coupling=0.)
    p2=dict(independent.spatial_kernel(None,ids,group,0,modes))
    assert p2[(0,0)]*p2[(1,1)]/(p2[(0,1)]*p2[(1,0)])==pytest.approx(1.)


@pytest.mark.parametrize('world_index',[0,1,2,5,14,27,37,53,73])
def test_independent_target_origin_enumeration_matches_count_pgf(world_index):
    m=small();states=m.transition_events(None)
    w=states[world_index%len(states)][0]
    for marks in [(),(0,),(1,),(0,0),(0,1),(1,1),(0,0,1)]:
        x=epoch(0,marks)
        assert epoch_likelihood(m,w,x,'A')==pytest.approx(epoch_likelihood(m,w,x,'B'),abs=1e-13)


def test_full_history_oracle_vs_forward_Dp_2_epochs():
    m=small();eps=(epoch(0,(0,)),epoch(1,(1,)))
    a=full_history_oracle(m,eps);b=forward_reference(m,eps)
    assert a['histories']>1000
    assert abs(a['log_evidence']-b['log_evidence'])<2e-13
    assert tv_distance(a['posterior'],b['posterior'])<3e-14
    assert all(abs(a['cardinality_posterior'][k]-v)<1e-13 for k,v in b['cardinality_posterior'].items())


def test_exact_sampler_initial_distribution_matches_enumeration():
    m=small();exact=defaultdict(float)
    for s,e,p in m.transition_events(None):exact[(s,e)]+=p
    samp=VariableGTransitionSampler(m,seed=17019)
    obs=defaultdict(int);N=24000
    for _ in range(N):
        s,e,c=samp.sample(None)
        assert c==pytest.approx(0.,abs=1e-15)
        obs[(s,e)]+=1
    tv=.5*sum(abs(obs[k]/N-p) for k,p in exact.items())
    assert tv<.045


def test_event_boost_p_over_q_correction_is_exact():
    m=small();old=(0,2,((0,0,0),(1,1,1)),((0,1),))
    p={e:math.fsum(v for s,name,v in m.transition_events(old) if name==e) for e in ('STAY','SPLIT','MERGE')}
    sampler=VariableGTransitionSampler(m,seed=17,event_boost=3.)
    # Event probability weighted back by P/Q, not raw biased event count.
    estimates=defaultdict(float);N=12000
    for _ in range(N):
        _,ev,logpq=sampler.sample(old)
        estimates[ev]+=math.exp(logpq)/N
    assert max(abs(estimates[k]-p[k]) for k in p)<.018


def test_b016_smc_matches_tiny_exact_count_posterior():
    m=small();eps=(epoch(0,(0,)),epoch(1,(1,)))
    exact=full_history_oracle(m,eps)
    filt=VariableGParticleFilter(m,particles=6500,seed=123,event_boost=1.,max_epochs=3)
    got=filt.run(eps)
    assert set(got['cardinality_posterior'])==set(exact['cardinality_posterior'])
    error=.5*sum(abs(got['cardinality_posterior'][k]-v) for k,v in exact['cardinality_posterior'].items())
    assert error<.045
    assert abs(got['log_evidence_estimate']-exact['log_evidence'])<.1
    assert len({r['next_birth_id'] for r in got['posterior_rows']})>1
    assert got['assurance']['unbounded_cardinality'] is False


def test_source_replay_atomicity_with_new_model():
    m=small();eps=(epoch(0,(0,)),epoch(1,(1,)))
    solver=VariableGParticleFilter(m,particles=100,seed=222)
    solver.run(eps);old=solver.result()
    replacement=ObservationOpportunity('A','A-0','ACTIVE',(1,),revision=1,
                                      source_sha256=digest(['newsource','revision']))
    with pytest.raises(Refusal):
        solver.correct('A','A-0',observation(0,(1,),revision=0))
    assert solver.result()==old
    assert solver.correct('A','A-0',replacement)
    corrected=(PhysicalEpoch(0,0.,(replacement,)),eps[1])
    fresh=VariableGParticleFilter(m,particles=100,seed=222).run(corrected)
    assert solver.posterior_rows()==fresh['posterior_rows']
    assert solver.log_evidence==fresh['log_evidence_estimate']
    assert solver.generation==1


def test_rejection_work_exhaustion_does_not_mutate_run():
    m=small()
    runner=VariableGParticleFilter(m,particles=60,seed=29,max_total_draws=1)
    with pytest.raises(BudgetExceeded):runner.update(epoch(0,(0,)))
    assert runner.epochs==[] and runner.particles==[] and runner.log_evidence==0.
    assert runner.sampler.spatial_draws==0


def test_birth_capacity_hard_rejection_and_strict_world_schema():
    m=small()
    with pytest.raises(Refusal):replace(m,max_live=9)
    with pytest.raises(Refusal):replace(m,max_ever_born=1)
    with pytest.raises(Refusal):replace(m,birth_rate=-1.)
    with pytest.raises(Refusal):m.validate_world((0,2,((0,0,0),(0,1,1)),((0,),)))
    with pytest.raises(Refusal):m.validate_world((0,2,((0,0,0),),((1,),)))
    reloaded=VariableCardinalityGroupModel.from_dict(asdict(m))
    assert reloaded==m


def test_wider_dynamic_population_three_epochs_without_exhaustive_enumeration():
    m=demo_model(max_live=6,max_ever_born=10)
    m=replace(m,model_id='B016_DYNAMIC_SCALE',birth_rate=1.4,population_coupling=.12,
              group_motion_coupling=.3,nongroup_motion_coupling=-.08,field_motion_gain=.1)
    f=VariableGParticleFilter(m,particles=170,seed=60,max_epochs=5,max_total_draws=200000)
    out=f.run((epoch(0,(0,)),epoch(1,()),epoch(2,(1,))))
    assert out['epochs']==3 and len(out['cardinality_posterior'])==7
    assert math.fsum(out['cardinality_posterior'].values())==pytest.approx(1.)
    assert any(r['next_birth_id']>=3 for r in out['posterior_rows'])
    assert all(r['next_birth_id']<=10 for r in out['posterior_rows'])
    assert out['assurance']['unbounded_cardinality'] is False


def test_sensor_unknown_and_same_source_duplicate_refusal():
    m=small();f=VariableGParticleFilter(m,particles=20)
    with pytest.raises(Refusal):f.update(epoch(0,(),'UNKNOWN'))
    f.update(epoch(0,()))
    duplicate=PhysicalEpoch(1,1.,(observation(0,()),))
    with pytest.raises(Refusal):f.update(duplicate)


def test_upper_bound_eight_living_entities_and_no_fake_slotted_rebirth():
    m=replace(demo_model(max_live=8,max_ever_born=16),model_id='B016_EIGHT_LIVE_STRESS',
              birth_rate=3.4,population_coupling=0.,group_motion_coupling=0.,
              nongroup_motion_coupling=0.,field_motion_gain=0.,survival_by_site=(.99,.99))
    eps=tuple(PhysicalEpoch(t,float(t),(ObservationOpportunity('A',f'cap-{t}',
                'INACTIVE',(),source_sha256=digest(['B016 cap stress',t])),)) for t in range(4))
    out=VariableGParticleFilter(m,particles=150,seed=200,max_epochs=4,max_total_draws=400000).run(eps)
    assert max(len(r['entities']) for r in out['posterior_rows'])==8
    assert all(len(r['entities'])<=8 and r['next_birth_id']<=16 for r in out['posterior_rows'])
    for r in out['posterior_rows']:
        indices=[e[0] for e in r['entities']]
        assert len(indices)==len(set(indices))
        assert all(i<r['next_birth_id'] for i in indices)
    assert sum(out['cardinality_posterior'].values())==pytest.approx(1.)
