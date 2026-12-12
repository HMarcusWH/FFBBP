"""B019 exact-transition SMC tests and explicitly scoped Monte Carlo checks."""
import hashlib
import math
from dataclasses import asdict
from collections import defaultdict
import pytest

from ffbbp.common import Refusal,BudgetExceeded
from ffbbp.interacting_group import demo_model,InteractingGroupModel,ExactInteractingGroupFilter
from ffbbp.interacting_group_reference import independent_transition_events,independent_forward
from ffbbp.interacting_group_smc import (ScalableInteractingGroupModel,
                                        JointGTransitionSampler,JointGParticleFilter)
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity


def more_slots(n=8,**overrides):
    x=asdict(demo_model())
    x['entity_ids']=tuple(f'slot{i}' for i in range(n))
    x['birth_probability']=(0.47,)*n
    x['survival_probability']=(0.79,)*n
    x.update(population_coupling=0.02,group_motion_coupling=0.025,
             nongroup_motion_coupling=-0.035)
    x.update(overrides)
    return ScalableInteractingGroupModel.from_dict(x)


def epochs():
    from pathlib import Path
    import json
    root=Path(__file__).resolve().parents[1]
    return [PhysicalEpoch.from_dict(x) for x in json.loads((root/'examples/e4_interacting_groups/epochs.json').read_text())]


def empirical_distribution(draws):
    z=defaultdict(float)
    for d in draws:z[(d.world,d.group_event)]+=1/len(draws)
    return dict(z)


def total_variation(a,b):
    return .5*sum(abs(a.get(x,0.)-b.get(x,0.)) for x in set(a)|set(b))


@pytest.mark.parametrize('seed', [3,7,21])
def test_true_transition_draw_matches_independent_E4_exact(seed):
    m=demo_model();sampler=JointGTransitionSampler(m,seed=seed,event_boost=1.)
    exact=independent_transition_events(m,None)
    drawn=empirical_distribution([sampler.sample(None) for _ in range(25000)])
    assert total_variation(drawn,exact)<.085
    assert sum(drawn.values())==pytest.approx(1.,abs=3e-12)
    assert sampler.accepted_population==25000
    assert sampler.accepted_site==25000


def test_tilted_event_proposal_and_exact_importance_ratio():
    m=more_slots(3)
    old=(0,(0,1,1),((0,1,2),),(2,2,2))
    m.validate_world(old)
    ref=independent_transition_events(m,old)
    exact_group=defaultdict(float)
    for (_,event),prob in ref.items():exact_group[event]+=prob
    s=JointGTransitionSampler(m,seed=9901,event_boost=5.)
    weighted=defaultdict(float)
    weighted_one=0.
    N=35000
    for _ in range(N):
        d=s.sample(old)
        corr=math.exp(d.log_p_over_q)
        weighted[d.group_event]+=corr/N
        weighted_one+=corr/N
    assert weighted_one==pytest.approx(1.,abs=.035)
    for k in ('STAY','SPLIT','MERGE'):
        assert weighted[k]==pytest.approx(exact_group[k],abs=.035)
    assert exact_group['SPLIT']>0


def test_explicit_merge_and_split_support_with_e4_partitions():
    m=ScalableInteractingGroupModel.from_dict({**asdict(demo_model()),
              'entity_ids':('a','b','c'),
              'birth_probability':(.7,.7,.7),
              'survival_probability':(.85,.85,.85),
              'group_event_weights':(0.,1.,0.)})
    samp=JointGTransitionSampler(m,seed=12)
    for _ in range(20):
        p,event,corr=samp._group((0,(0,0,0),((0,1,2),),(0,0,0)),(0,1,2))
        assert event=='SPLIT' and len(p)==2 and corr==pytest.approx(0.)
    q=ScalableInteractingGroupModel.from_dict({**asdict(m),
                                              'group_event_weights':(0.,0.,1.)})
    ss=JointGTransitionSampler(q,seed=12)
    p,event,corr=ss._group((0,(0,0,0),((0,),(1,),(2,)),(0,0,0)),(0,1,2))
    assert event=='MERGE' and len(p)==2 and corr==pytest.approx(0.)


def test_fixed_small_world_exact_posterior_parity_in_tolerance():
    m=demo_model();es=epochs()
    ref=independent_forward(m,es)
    for seed in (9,15,22):
        smc=JointGParticleFilter(m,seed=seed,particles=4000,event_boost=2.5)
        x=smc.run(es)
        probs={}
        for p in smc.particle_state:probs[p.state]=probs.get(p.state,0.)+p.weight
        assert total_variation(probs,ref['posterior'])<.13
        assert abs(x['log_evidence_estimate']-ref['log_evidence'])<.15
        assert abs(sum(z['probability'] for z in x['posterior_rows'])-1)<1e-10
        assert x['claim']=='SOFT_ONLY'
        assert not x['assurance']['finite_sample_global_error_certificate']


def test_extended_population_12_slots_no_transition_grid():
    m=more_slots(12)
    with pytest.raises(Refusal,match='direct joint sampling'):
        m.transition_events(None)
    solver=JointGParticleFilter(m,particles=500,seed=42,max_total_draws=100000)
    result=solver.run(epochs())
    assert result['status']=='B019_FINITE_G_JOINT_PARTICLE_APPROXIMATION'
    assert len(result['entity_existence'])==12
    assert len(result['group_pairs'])==66
    assert all(0<=v<=1 for v in result['entity_existence'].values())
    assert math.isfinite(result['log_evidence_estimate'])
    assert 1<=result['posterior_worlds']<=500
    assert all(t['ess']>0 for t in result['trace'])
    assert not result['assurance']['unbounded_cardinality']


def test_correction_equals_full_seed_replay_and_detects_stale():
    m=demo_model();es=epochs()
    first=es[0].opportunities[0]
    revision=ObservationOpportunity(**{**asdict(first), 'revision':first.revision+1,
                  'marks':(0,), 'source_sha256':hashlib.sha256(b'B019 corrected').hexdigest()})
    changed=PhysicalEpoch(es[0].epoch,es[0].event_time,tuple(revision if x==first else x for x in es[0].opportunities),es[0].epoch_id)
    filter1=JointGParticleFilter(m,particles=512,seed=6,event_boost=2)
    filter1.run(es)
    assert filter1.correct(first.source_id,first.event_id,revision)
    plain=JointGParticleFilter(m,particles=512,seed=6,event_boost=2)
    plain.run([changed]+es[1:])
    assert filter1.log_evidence==plain.log_evidence
    assert filter1.posterior_rows()==plain.posterior_rows()
    assert filter1.graph_digest==plain.graph_digest
    with pytest.raises(Refusal,match='stale'):
        filter1.correct(first.source_id,first.event_id,first)


def test_transaction_rolls_rng_and_particles_back_on_failed_draw():
    m=more_slots(3,population_coupling=5.,birth_probability=(.01,)*3,
                 survival_probability=(.01,)*3)
    # The large positive interaction is rare under the independent q0 mask.
    smc=JointGParticleFilter(m,particles=4,seed=4,max_stage_draws=1)
    before=smc.sampler.rng.getstate()
    with pytest.raises(BudgetExceeded,match='rejection'):
        smc.update(epochs()[0])
    assert smc.sampler.rng.getstate()==before
    assert smc.sampler.draws==0 and not smc.particle_state and not smc.epochs


def test_source_guard_and_no_second_transition_for_same_epoch():
    m=demo_model();es=epochs()
    smc=JointGParticleFilter(m,particles=128,seed=8)
    smc.update(es[0]);current=smc.log_evidence
    assert smc.update(es[0])==1.
    assert smc.log_evidence==current and len(smc.epochs)==1
    malformed=PhysicalEpoch(1,1.,es[0].opportunities)
    with pytest.raises(Refusal,match='duplicate physical source'):
        smc.update(malformed)
    assert len(smc.epochs)==1


def test_E4_fixed_cap_unchanged_and_b019_seed_reproducibility():
    m=more_slots(6)
    with pytest.raises(Refusal,match='1-3 fixed'):
        InteractingGroupModel(**asdict(m))
    a=JointGParticleFilter(m,particles=400,seed=999,event_boost=1.5).run(epochs())
    b=JointGParticleFilter(m,particles=400,seed=999,event_boost=1.5).run(epochs())
    assert a==b


def test_proposal_refuses_impossible_budget_and_boost():
    m=demo_model()
    with pytest.raises(Refusal):JointGTransitionSampler(m,event_boost=0)
    with pytest.raises(Refusal):JointGTransitionSampler(m,max_total_draws=0)
    with pytest.raises(Refusal):JointGParticleFilter(m,particles=0)
    with pytest.raises(BudgetExceeded):
        JointGParticleFilter(m,particles=64,seed=7,max_total_draws=10).update(epochs()[0])


def test_initial_evidence_is_unbiased_in_repeated_in_model_finite_trials():
    m=demo_model();ep=epochs()[0]
    exact=math.exp(independent_forward(m,[ep])['log_evidence'])
    estimates=[]
    for seed in range(45):
        value=JointGParticleFilter(m,seed=seed+777,particles=400,event_boost=3).run([ep])
        estimates.append(math.exp(value['log_evidence_estimate']))
    # Empirical check on this fixed synthetic model, not a general coverage bound.
    assert abs(sum(estimates)/len(estimates)-exact)/exact<.065


def test_zero_interaction_population_and_site_accept_first_draw():
    m=ScalableInteractingGroupModel.from_dict({**asdict(demo_model()),
        'population_coupling':0.,'group_motion_coupling':0.,'nongroup_motion_coupling':0.})
    s=JointGTransitionSampler(m,seed=71)
    for _ in range(150):s.sample(None)
    assert s.population_draws==150 and s.accepted_population==150
    assert s.site_draws==150 and s.accepted_site==150


def test_nonfactorizing_joint_motion_matches_E4_conditional_and_odds():
    m=ScalableInteractingGroupModel.from_dict({**asdict(demo_model()),
           'group_motion_coupling':1.4,'nongroup_motion_coupling':0.})
    old=(0,(0,0),((0,1),),(2,2))
    mask=(1,1);group=((0,1),);field=0;inf=(2,2)
    exact=dict(m._spatial_kernel(old,mask,group,field,inf))
    N=25000;s=JointGTransitionSampler(m,seed=987)
    draws=defaultdict(float)
    for _ in range(N):draws[s._sites(old,mask,group,field,inf)]+=1/N
    assert total_variation(draws,exact)<.025
    configs={(a,b):draws[(a,b)] for a in (0,1) for b in (0,1)}
    odds=(configs[(0,0)]*configs[(1,1)])/(configs[(0,1)]*configs[(1,0)])
    assert math.log(odds)==pytest.approx(2*m.group_motion_coupling,abs=.15)


def test_complete_nontrivial_group_tilt_corrects_entire_joint_transition():
    m=demo_model();old=(0,(0,1),((0,),(1,)),(2,2))
    ref=independent_transition_events(m,old)
    smp=JointGTransitionSampler(m,seed=409,event_boost=7.)
    N=30000;estimated=defaultdict(float)
    for _ in range(N):
        d=smp.sample(old)
        estimated[(d.world,d.group_event)]+=math.exp(d.log_p_over_q)/N
    assert total_variation(estimated,ref)<.075
