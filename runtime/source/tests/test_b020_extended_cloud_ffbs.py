"""B020 backward genealogy repair — finite law parity, work refusals, replay."""
from dataclasses import asdict
from itertools import product
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path

import pytest

from ffbbp.common import Refusal, BudgetExceeded
from ffbbp.interacting_group import demo_model
from ffbbp.interacting_group_smc import ScalableInteractingGroupModel
from ffbbp.interacting_group_backward import ExactFiniteGroupTransitionDensity
from ffbbp.interacting_group_smoothing import JointGHistorySmoother
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity


def epochs():
    f=Path(__file__).resolve().parents[1]/'examples/e4_interacting_groups/epochs.json'
    return [PhysicalEpoch.from_dict(x) for x in json.loads(f.read_text())]


def extended_model(n):
    d=asdict(demo_model())
    d['entity_ids']=tuple('e'+str(i) for i in range(n))
    d['birth_probability']=(.55,)*n
    d['survival_probability']=(.85,)*n
    d['population_coupling']=.02
    d['group_motion_coupling']=.04
    d['nongroup_motion_coupling']=-.03
    return ScalableInteractingGroupModel.from_dict(d)


def dist_rows(epoch):
    return {(r['field'],tuple(r['site_states']),tuple(tuple(v) for v in r['groups']),tuple(r['influence_modes'])):
            r['probability'] for r in epoch['state_posterior']}


def test_conditional_extended_density_matches_independent_e4_all_initial_branches():
    m=demo_model();eval=ExactFiniteGroupTransitionDensity(m)
    ref=m.transition_events(None)
    assert ref
    for state,event,p in ref:
        assert eval.event_probabilities(None,state)[event]==pytest.approx(p,abs=1e-12)
    assert sum(e[event] for state,event,p in ref for e in [eval.event_probabilities(None,state)])==pytest.approx(1.,abs=1e-11)


def test_density_matches_nonfactorized_transition_after_existing_group():
    m=demo_model();eval=ExactFiniteGroupTransitionDensity(m)
    s=next(x for x,e,p in m.transition_events(None) if len(x[2])==1 and len(x[2][0])==2 and p>0)
    rows=m.transition_events(s)
    assert any(event=='SPLIT' for _,event,_ in rows)
    for i in range(0,len(rows),max(1,len(rows)//50)):
        state,event,p=rows[i]
        assert eval.event_probabilities(s,state).get(event,0.)==pytest.approx(p,abs=1e-12)
    assert eval.diagnostics()['joint_site_normalizer_assignments']>0


def test_four_slot_exact_initial_and_splitting_full_probability_mass():
    d=asdict(demo_model());n=4
    d.update(entity_ids=tuple('e'+str(i) for i in range(n)),
             field_values=((.2,.5),),field_initial=(1.,),field_transition=((1.,),),
             birth_probability=(1.,)*n,survival_probability=(1.,)*n,
             influence_options=((1.,0.),(.6,.6)),influence_initial=(.5,.5),
             influence_transition=((.7,.3),(.3,.7)))
    m=ScalableInteractingGroupModel.from_dict(d)
    for old in (None,(0,(0,0,0,0),((0,1,2,3),),(0,0,0,0))):
        dens=ExactFiniteGroupTransitionDensity(m)
        partitions=m.group_event_kernel(() if old is None else old[2],tuple(range(n)))
        total=0.
        for label,part,_ in partitions:
            for influence in product(range(2),repeat=n):
                for sites in product(range(2),repeat=n):
                    total+=dens.event_probabilities(old,(0,sites,part,influence)).get(label,0.)
        assert total==pytest.approx(1.,abs=3e-10)
        if old is not None:
            assert any(label=='SPLIT' for label,_,_ in partitions)


def test_new_ffbs_matches_existing_3_slot_exact_transition_ffbsm():
    m=demo_model();es=epochs()
    old=JointGHistorySmoother(m,particles=800,seed=18,event_boost=2.5,
                    smoothing_mode='EXACT_OVERLAP_FFBS',history_path_draws=0).run(es)['smoothing']
    new=JointGHistorySmoother(m,particles=800,seed=18,event_boost=2.5,
                    smoothing_mode='EXTENDED_CLOUD_FFBS',history_path_draws=0).run(es)['smoothing']
    for a,b in zip(old['epochs'],new['epochs']):
        da,db=dist_rows(a),dist_rows(b)
        assert set(da)==set(db)
        assert max(abs(da[k]-db[k]) for k in da)<5e-13
        assert max(abs(a['event_posterior'][k]-b['event_posterior'][k]) for k in ('STAY','SPLIT','MERGE'))<5e-13


@pytest.mark.parametrize('n,particles',[(4,180),(6,160),(8,120),(12,55)])
def test_backward_cloud_prevents_terminal_ancestry_support_collapse(n,particles):
    m=extended_model(n)
    result=JointGHistorySmoother(m,particles=particles,seed=33,
             smoothing_mode='EXTENDED_CLOUD_FFBS',history_path_draws=25,
             max_backward_transition_terms=5000000,
             max_backward_population_masks=6000000,
             max_backward_site_assignments=6000000).run(epochs())
    sm=result['smoothing'];first=sm['epochs'][0]
    assert sm['method']=='EXTENDED_CLOUD_FFBS'
    assert first['diagnostics']['backward_supported_worlds']>first['diagnostics']['genealogical_worlds']
    assert len(first['entity_existence'])==n
    assert len(sm['top_joint_histories'])>0
    assert sm['joint_path_representation']=='EMPIRICAL_CLOUD_EXACT_TRANSITION_FFBSm_AND_SEEDED_FFBSi'
    assert not sm['assurance']['global_error_certificate']
    for row in sm['epochs']:
        assert sum(r['probability'] for r in row['state_posterior'])==pytest.approx(1.,abs=1e-10)
        assert sum(row['event_posterior'].values())==pytest.approx(1.,abs=1e-10)
    assert sm['normalizer_work']['population_mask_normalizer_terms']>0
    assert sm['normalizer_work']['joint_site_normalizer_assignments']>0


def test_extended_two_epoch_terminal_filter_unchanged_and_repeat_deterministic():
    m=extended_model(5);es=epochs()
    s=JointGHistorySmoother(m,particles=160,seed=555,
                            smoothing_mode='EXTENDED_CLOUD_FFBS',history_path_draws=30)
    s.run(es)
    before=(s.log_evidence,list(s.particle_state),s.sampler.rng.getstate())
    a=s.smooth();b=s.smooth()
    assert a==b
    assert before==(s.log_evidence,list(s.particle_state),s.sampler.rng.getstate())
    terminal=defaultdict(float)
    for p in s.particle_state:terminal[p.state]+=p.weight
    end=dist_rows(a['epochs'][-1])
    assert set(end)==set(terminal)
    assert all(abs(v-terminal[k])<1e-11 for k,v in end.items())


def test_extended_budget_refusal_does_not_mutate_filter():
    m=extended_model(6);es=epochs()
    s=JointGHistorySmoother(m,particles=100,seed=5,
                            smoothing_mode='EXTENDED_CLOUD_FFBS',history_path_draws=10,
                            max_backward_transition_terms=1)
    s.update(es[0]);s.update(es[1])
    snap=(list(s.particle_state),s.log_evidence,s.sampler.rng.getstate(),list(s.epochs))
    with pytest.raises(BudgetExceeded,match='pair-transition'):
        s.smooth()
    assert snap==(list(s.particle_state),s.log_evidence,s.sampler.rng.getstate(),list(s.epochs))
    s2=JointGHistorySmoother(m,particles=100,seed=5,
                            smoothing_mode='EXTENDED_CLOUD_FFBS',history_path_draws=10,
                            max_backward_site_assignments=1)
    s2.update(es[0]);s2.update(es[1])
    with pytest.raises(BudgetExceeded,match='joint-site'):
        s2.smooth()


def test_extended_replay_matches_fresh_and_refuses_stale_revisions():
    m=extended_model(4);es=epochs()
    s=JointGHistorySmoother(m,particles=140,seed=55,
             smoothing_mode='EXTENDED_CLOUD_FFBS',history_path_draws=14)
    s.run(es)
    old=es[0].opportunities[0]
    data=asdict(old)
    data.update(revision=old.revision+1,marks=(0,),source_sha256=hashlib.sha256(b'new source').hexdigest())
    new=ObservationOpportunity(**data)
    assert s.correct(old.source_id,old.event_id,new)
    revised=PhysicalEpoch(es[0].epoch,es[0].event_time,
        tuple(new if o==old else o for o in es[0].opportunities),es[0].epoch_id)
    direct=JointGHistorySmoother(m,particles=140,seed=55,
             smoothing_mode='EXTENDED_CLOUD_FFBS',history_path_draws=14).run([revised]+es[1:])
    assert s.smooth()==direct['smoothing']
    with pytest.raises(Refusal,match='stale'):
        s.correct(old.source_id,old.event_id,old)
