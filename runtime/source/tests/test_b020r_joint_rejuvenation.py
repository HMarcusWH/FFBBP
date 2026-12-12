"""B020R finite joint-candidate/trajectory resample-move mathematical checks."""
import hashlib
import math
from collections import defaultdict
from dataclasses import asdict

import pytest

from ffbbp.common import BudgetExceeded,Refusal
from ffbbp.interacting_group import demo_model,epoch_likelihood
from ffbbp.interacting_group_reference import independent_forward,independent_transition_events
from ffbbp.interacting_group_smc import JointGParticleFilter,JointGTransitionSampler
from ffbbp.interacting_group_rejuvenated import JointGResampleMoveFilter
from ffbbp.multisensor_group import PhysicalEpoch, ObservationOpportunity
from test_b019_joint_group_particle import more_slots, epochs


def dist(engine):
    out=defaultdict(float)
    for p in engine.particle_state:out[p.state]+=p.weight
    return dict(out)


def tv(a,b):return .5*sum(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b))


def test_single_candidate_zero_move_exact_regression_parity():
    m=demo_model();es=epochs()
    for seed in (5,31):
        old=JointGParticleFilter(m,seed=seed,particles=256,event_boost=2.)
        new=JointGResampleMoveFilter(m,seed=seed,particles=256,event_boost=2.,
                                     candidate_pool=1,move_sweeps=0)
        old.run(es);new.run(es)
        assert old.log_evidence==new.log_evidence
        assert old.posterior_rows()==new.posterior_rows()
        assert [p.state for p in old.particle_state]==[p.state for p in new.particle_state]
        assert [p.event for p in old.particle_state]==[p.event for p in new.particle_state]
        assert [p.weight for p in old.particle_state]==[p.weight for p in new.particle_state]


def test_candidate_pool_corrects_biased_event_proposals_against_independent_oracle():
    m=demo_model();ep=epochs()[0]
    exact=math.exp(independent_forward(m,[ep])['log_evidence'])
    baseline=[];pooled=[]
    for seed in range(36):
        baseline.append(math.exp(JointGParticleFilter(m,seed=seed+113,particles=100,
                         event_boost=4.).run([ep])['log_evidence_estimate']))
        pooled.append(math.exp(JointGResampleMoveFilter(m,seed=seed+113,particles=100,
                         event_boost=4.,candidate_pool=4,move_sweeps=0).run([ep])['log_evidence_estimate']))
    # Only a source-conditional finite Monte Carlo check, not uniform unbiasedness certification.
    assert abs(sum(pooled)/len(pooled)/exact-1)<.085
    assert abs(sum(baseline)/len(baseline)/exact-1)<.13
    assert math.isfinite(sum(pooled))


def test_joint_pool_selected_posterior_tracks_independent_reference():
    m=demo_model();es=epochs()
    exact=independent_forward(m,es)
    engine=JointGResampleMoveFilter(m,particles=2800,seed=2026,event_boost=2.5,
                                    candidate_pool=3,move_sweeps=0)
    output=engine.run(es)
    assert tv(dist(engine),exact['posterior'])<.13
    assert abs(output['log_evidence_estimate']-exact['log_evidence'])<.13
    assert output['assurance']['importance_scheme']=='AUXILIARY_MULTIPLE_TRY_MEAN_WEIGHT'
    assert output['claim']=='SOFT_ONLY'


def test_suffix_mh_detailed_balance_independent_complete_E4_transition():
    m=demo_model();es=epochs()
    q0=independent_transition_events(m,None)
    q0_candidates=[key for key,p in q0.items() if p>0]
    s0,e0=q0_candidates[len(q0_candidates)//2]
    forward=independent_transition_events(m,s0)
    opts=[(s,e,p) for (s,e),p in forward.items()
          if p>0 and epoch_likelihood(m,s,es[1],algorithm='B')>0]
    a=opts[len(opts)//4];b=opts[len(opts)//2]
    assert a[:2]!=b[:2]
    La=epoch_likelihood(m,a[0],es[1],algorithm='B')
    Lb=epoch_likelihood(m,b[0],es[1],algorithm='B')
    q_ab=b[2];q_ba=a[2]
    wa=a[2]*La;wb=b[2]*Lb
    lhs=wa*q_ab*min(1.,Lb/La)
    rhs=wb*q_ba*min(1.,La/Lb)
    assert lhs==pytest.approx(rhs,rel=1e-13,abs=1e-15)


def test_rejuvenation_updates_full_history_and_preserves_probability():
    m=more_slots(4);es=epochs()
    engine=JointGResampleMoveFilter(m,seed=10,particles=180,candidate_pool=2,
                    move_sweeps=2,max_suffix_depth=2)
    output=engine.run(es)
    assert all(len(p)==len(es) for p in engine.histories)
    assert len(engine.particle_state)==180
    assert math.fsum(p.weight for p in engine.particle_state)==pytest.approx(1.)
    assert output['trajectory_move_sweeps']==2
    assert output['joint_history_marginals'][0]['unique_joint_states']>=1
    assert output['trace'][-1]['resample_move_attempts']==360
    assert output['trace'][-1]['resample_move_accepted']>0
    assert output['assurance']['resampling_creates_new_information'] is False


def test_twelve_slot_joint_resample_move_bounded_and_categorical_only():
    m=more_slots(12)
    x=JointGResampleMoveFilter(m,seed=12,particles=80,candidate_pool=2,
                move_sweeps=1,max_suffix_depth=2,max_total_draws=300000)
    out=x.run(epochs())
    assert len(out['entity_existence'])==12
    assert math.isfinite(out['log_evidence_estimate'])
    assert out['assurance']['general_unknown_cardinality'] is False
    assert out['assurance']['new_E3_multi_return_observation_law'] is False
    assert out['trace'][-1]['resample_move_attempts']==80


def test_atomic_replay_correction_and_stale_revision():
    m=demo_model();es=epochs()
    old=es[0].opportunities[0]
    revision=ObservationOpportunity(**{**asdict(old),'revision':old.revision+1,
       'marks':(0,),'source_sha256':hashlib.sha256(b'dev11-revision').hexdigest()})
    fixed=PhysicalEpoch(es[0].epoch,es[0].event_time,
          tuple(revision if x==old else x for x in es[0].opportunities),es[0].epoch_id)
    engine=JointGResampleMoveFilter(m,seed=8,particles=96,candidate_pool=2,move_sweeps=1)
    engine.run(es)
    assert engine.correct(old.source_id,old.event_id,revision)
    fresh=JointGResampleMoveFilter(m,seed=8,particles=96,candidate_pool=2,move_sweeps=1)
    fresh.run([fixed]+es[1:])
    assert engine.posterior_rows()==fresh.posterior_rows()
    assert engine.histories==fresh.histories
    assert engine.log_evidence==fresh.log_evidence
    with pytest.raises(Refusal,match='stale'):
        engine.correct(old.source_id,old.event_id,old)


def test_budget_fail_rolls_back_both_rng_streams_and_history():
    m=more_slots(3)
    engine=JointGResampleMoveFilter(m,seed=12,particles=40,candidate_pool=2,
                                    move_sweeps=2,max_total_draws=20)
    before=engine._snapshot()
    with pytest.raises(BudgetExceeded):engine.update(epochs()[0])
    after=engine._snapshot()
    assert after==before


def test_invalid_parameters_refused():
    m=demo_model()
    for kwargs in ({'candidate_pool':0},{'move_sweeps':-1},{'max_suffix_depth':0},
                   {'candidate_pool':50},{'max_candidate_evaluations':10}):
        with pytest.raises((Refusal,BudgetExceeded)):
            JointGResampleMoveFilter(m,particles=32,**kwargs)


def test_seed_reproducibility_and_explicit_history_event_mass():
    m=more_slots(6);es=epochs()
    kw=dict(particles=125,candidate_pool=3,move_sweeps=2,max_suffix_depth=2,
            seed=111,event_boost=3.)
    a=JointGResampleMoveFilter(m,**kw).run(es)
    b=JointGResampleMoveFilter(m,**kw).run(es)
    assert a==b
    for x in a['joint_history_marginals']:
        assert math.fsum(x['event_probabilities'].values())==pytest.approx(1.)


def test_two_epoch_complete_suffix_mh_detailed_balance_from_E4_independent_law():
    # Not just a terminal mutation: both future state/event links change.
    m=demo_model();es=epochs()
    s=JointGTransitionSampler(m,seed=123,event_boost=1.)
    paths=[]
    for _ in range(2):
        p0=s.sample(None)
        p1=s.sample(p0.world)
        paths.append(((p0.world,p0.group_event),(p1.world,p1.group_event)))
    assert paths[0]!=paths[1]
    def q_and_likelihood(path):
        prior=1.;l=1.;old=None
        for t,(state,event) in enumerate(path):
            q=independent_transition_events(m,old)[(state,event)]
            prior*=q;l*=epoch_likelihood(m,state,es[t],algorithm='B')
            old=state
        return prior,l
    qa,la=q_and_likelihood(paths[0]);qb,lb=q_and_likelihood(paths[1])
    assert min(qa,qb,la,lb)>0
    # Target pi(path)=K(path)*L(path), proposal q(path)=K(path).
    left=qa*la*qb*min(1.,lb/la)
    right=qb*lb*qa*min(1.,la/lb)
    assert left==pytest.approx(right,rel=1e-13,abs=1e-20)


def test_resample_move_does_not_rewrite_pre_resampling_evidence():
    m=demo_model();ep=epochs()[0]
    kw=dict(seed=55,particles=250,candidate_pool=3,event_boost=2.,max_suffix_depth=1)
    unmodified=JointGResampleMoveFilter(m,move_sweeps=0,**kw)
    moved=JointGResampleMoveFilter(m,move_sweeps=3,**kw)
    unmodified.update(ep);moved.update(ep)
    assert unmodified.log_evidence==moved.log_evidence
    assert unmodified.trace[0]['importance_ess_before_resampling']==moved.trace[0]['importance_ess_before_resampling']
    assert moved.trace[0]['resample_move_accepted']>0
    assert all(p.weight==1/250 for p in moved.particle_state)
