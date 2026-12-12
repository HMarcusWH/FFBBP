"""B020 smoothing: prospective correctness, ancestry, exact overlap, refusals."""
import hashlib
import math
from collections import defaultdict
from dataclasses import asdict

import pytest

from ffbbp.common import Refusal,BudgetExceeded
from ffbbp.interacting_group import demo_model
from ffbbp.interacting_group_smc import ScalableInteractingGroupModel,JointGParticleFilter
from ffbbp.interacting_group_smoothing import JointGHistorySmoother
from ffbbp.interacting_group_smoothing_reference import exact_forward_backward,exhaustive_full_history
from ffbbp.multisensor_group import ObservationOpportunity,PhysicalEpoch


def observations():
    import json
    from pathlib import Path
    path=Path(__file__).resolve().parents[1]/'examples/e4_interacting_groups/epochs.json'
    return [PhysicalEpoch.from_dict(e) for e in json.loads(path.read_text())]


def observations_three():
    es=observations()
    ops=[]
    for op in es[-1].opportunities:
        entry=asdict(op)
        entry['event_id']=op.source_id+'-epoch-2'
        entry['source_sha256']=hashlib.sha256(entry['event_id'].encode()).hexdigest()
        entry['marks']=(0,) if op.source_id=='A' else (1,)
        ops.append(ObservationOpportunity(**entry))
    return es+[PhysicalEpoch(2,2.,tuple(ops),'physical_epoch:2')]


def fixed_n(n):
    m=asdict(demo_model());m['entity_ids']=tuple('e'+str(i) for i in range(n))
    m['birth_probability']=(.55,)*n;m['survival_probability']=(.85,)*n
    m['population_coupling']=.02;m['group_motion_coupling']=.04
    m['nongroup_motion_coupling']=-.03
    return ScalableInteractingGroupModel.from_dict(m)


def extract(epoch):
    d={}
    for r in epoch['state_posterior']:
        state=(r['field'],tuple(r['site_states']),tuple(tuple(q) for q in r['groups']),tuple(r['influence_modes']))
        d[state]=r['probability']
    return d


def tv(a,b):
    return .5*sum(abs(a.get(s,0.)-b.get(s,0.)) for s in set(a)|set(b))


def compact_model():
    # Still a true nonfactorizing interacting-group law, but small enough for
    # complete history summation rather than only forward/backward recursion.
    d=asdict(demo_model())
    d.update(field_values=((.2,.7),),field_initial=(1.,),field_transition=((1.,),),
             influence_options=((1.,0.),(.6,.6)),influence_initial=(.4,.6),
             influence_transition=((.7,.3),(.2,.8)),birth_probability=(.7,.65),
             survival_probability=(.8,.75),group_event_weights=(.35,.3,.35),
             population_coupling=.2,group_motion_coupling=.6,nongroup_motion_coupling=-.2)
    return ScalableInteractingGroupModel.from_dict(d)


def test_ancestral_retains_complete_joint_event_and_state_path_without_changing_filter():
    m=demo_model();es=observations()
    s=JointGHistorySmoother(m,particles=1000,seed=5,event_boost=2.5)
    out=s.run(es)
    assert len(s.particle_layers)==len(es)
    assert out['claim']=='SOFT_ONLY'
    assert out['smoothing']['method']=='ANCESTRAL'
    assert out['assurance']['full_history_smoothing']
    assert not out['assurance']['exact_joint_history_posterior']
    assert len(out['smoothing']['epochs'])==len(es)
    assert out['smoothing']['total_joint_path_support']<=s.particle_count
    assert 0<=out['smoothing']['unreported_joint_path_mass']<=1
    for t,e in enumerate(out['smoothing']['epochs']):
        assert sum(r['probability'] for r in e['state_posterior'])==pytest.approx(1,abs=1e-10)
        assert sum(e['event_posterior'].values())==pytest.approx(1,abs=1e-10)
        assert 0<e['diagnostics']['ancestral_effective_sample_size']<=s.particle_count+1e-6
    before=(list(s.particle_state),s.sampler.rng.getstate(),s.log_evidence)
    assert out['smoothing']==s.smooth()
    assert before==(list(s.particle_state),s.sampler.rng.getstate(),s.log_evidence)
    f=JointGParticleFilter(m,particles=1000,seed=5,event_boost=2.5).run(es)
    assert out['posterior_rows']==f['posterior_rows']


def test_first_epoch_and_future_update_change_early_smoothed_beliefs():
    m=demo_model();es=observations_three()
    s=JointGHistorySmoother(m,particles=2500,seed=71)
    s.update(es[0]);first=s.smooth()
    assert tv(extract(first['epochs'][0]), extract({'state_posterior':s.posterior_rows()})) < 1e-12
    s.update(es[1]);s.update(es[2]);later=s.smooth()
    assert tv(extract(first['epochs'][0]),extract(later['epochs'][0]))>.005
    assert s.trace[-1]['epoch']==2


def test_exact_overlap_ffbsm_matches_independent_reference_and_returns_joint_paths():
    m=demo_model();es=observations()
    ref=exact_forward_backward(m,es)
    s=JointGHistorySmoother(m,particles=5500,seed=17,event_boost=2.,
              smoothing_mode='EXACT_OVERLAP_FFBS',history_path_draws=500)
    output=s.run(es)
    sm=output['smoothing']
    assert sm['method']=='EXACT_OVERLAP_FFBS'
    assert sm['exact_E4_backward_transition']
    assert sm['total_joint_path_samples']==500
    assert sm['distinct_sampled_joint_histories']>0
    assert sm['backward_transition_terms']>0
    assert not sm['assurance']['path_space_posterior_exact']
    for t,row in enumerate(sm['sampled_event_frequencies']):
        assert sum(row.values())==pytest.approx(1,abs=1e-10)
        assert all(abs(v-sm['epochs'][t]['event_posterior'][name])<.09 for name,v in row.items())
    for t,epoch in enumerate(sm['epochs']):
        assert tv(extract(epoch),ref['states'][t])<.13
        assert all(abs(epoch['event_posterior'][e]-ref['events'][t].get(e,0.))<.11
                   for e in ('STAY','SPLIT','MERGE'))
    assert sm==s.smooth() # repeatably seeded, no RNG mutation


def test_finite_compact_brute_path_matches_separate_forward_backward():
    m=compact_model();es=observations()[:2]
    ref=exact_forward_backward(m,es)
    brute=exhaustive_full_history(m,es,max_paths=150000)
    assert brute['history_paths']>0
    assert abs(brute['log_evidence']-ref['log_evidence'])<1e-11
    for t in range(len(es)):
        assert tv(ref['states'][t],brute['states'][t])<1e-10
        for name in ('STAY','SPLIT','MERGE'):
            assert brute['events'][t].get(name,0.)==pytest.approx(ref['events'][t].get(name,0.),abs=1e-10)
    s=JointGHistorySmoother(m,particles=4200,seed=25,smoothing_mode='EXACT_OVERLAP_FFBS',
                            history_path_draws=350)
    approximate=s.run(es)['smoothing']
    for t in range(len(es)):
        assert tv(extract(approximate['epochs'][t]),brute['states'][t])<.09


def test_12_slot_ancestral_smoothing_has_diagnostic_and_no_fake_general_backward_kernel():
    m=fixed_n(12);es=observations()[:2]
    s=JointGHistorySmoother(m,particles=250,seed=33,max_total_draws=300000)
    out=s.run(es)
    assert len(out['smoothing']['epochs'][0]['entity_existence'])==12
    assert out['smoothing']['epochs'][0]['method']=='ANCESTRAL'
    assert not out['smoothing']['exact_E4_backward_transition']
    assert out['smoothing']['epochs'][0]['diagnostics']['unique_ancestors']<=250
    with pytest.raises(Refusal,match='1..3'):
        JointGHistorySmoother(m,smoothing_mode='EXACT_OVERLAP_FFBS')


def test_fail_closed_backward_budget_and_model_support():
    m=demo_model();es=observations()[:2]
    s=JointGHistorySmoother(m,particles=300,seed=3,smoothing_mode='EXACT_OVERLAP_FFBS',
                             max_backward_transition_terms=1)
    for ep in es:s.update(ep)
    before=(s.log_evidence,list(s.particle_state),s.sampler.rng.getstate())
    with pytest.raises(BudgetExceeded,match='backward transition term budget'):
        s.smooth()
    assert before==(s.log_evidence,list(s.particle_state),s.sampler.rng.getstate())
    with pytest.raises(Refusal,match='smoothing mode'):
        JointGHistorySmoother(m,smoothing_mode='fake')
    with pytest.raises(Refusal,match='history path draws'):
        JointGHistorySmoother(m,history_path_draws=-1)


def test_correction_rebuilds_all_future_layers_and_rejects_stale():
    m=demo_model();es=observations_three()
    s=JointGHistorySmoother(m,particles=400,seed=19)
    s.run(es)
    first=es[0].opportunities[0]
    replacement=ObservationOpportunity(**{**asdict(first),'revision':first.revision+1,
                     'source_sha256':hashlib.sha256(b'B020 correction').hexdigest(),
                     'marks':(0,)})
    assert s.correct(first.source_id,first.event_id,replacement)
    revised=PhysicalEpoch(es[0].epoch,es[0].event_time,
              tuple(replacement if x==first else x for x in es[0].opportunities),es[0].epoch_id)
    fresh=JointGHistorySmoother(m,particles=400,seed=19)
    direct=fresh.run([revised]+es[1:])
    assert s.posterior_rows()==fresh.posterior_rows()
    assert s.smooth()==direct['smoothing']
    assert s.generation==1
    assert len(s.particle_layers)==3
    with pytest.raises(Refusal,match='stale'):
        s.correct(first.source_id,first.event_id,first)
    assert s.generation==1


def test_no_duplicate_layers_when_same_scan_replayed():
    es=observations()
    s=JointGHistorySmoother(demo_model(),particles=50,seed=7)
    s.update(es[0]);before=s.smooth()
    assert s.update(es[0])==1.
    assert s.smooth()==before
    assert len(s.particle_layers)==1


def test_three_epoch_group_history_and_split_merge_events_survive_retroactive_smoothing():
    m=compact_model();es=observations_three()
    # Both the reference and B020 must allocate genuine probability to a
    # split on the third epoch after the earlier merge opportunity.
    ref=exact_forward_backward(m,es,max_terms=600000)
    assert ref['events'][2].get('SPLIT',0.)>0
    assert ref['events'][1].get('MERGE',0.)>0
    solver=JointGHistorySmoother(m,particles=3000,seed=188,
                      smoothing_mode='EXACT_OVERLAP_FFBS',history_path_draws=350)
    sm=solver.run(es)['smoothing']
    assert len(sm['epochs'])==3
    assert sm['epochs'][2]['event_posterior']['SPLIT']>0
    assert sm['epochs'][1]['event_posterior']['MERGE']>0
    for t in range(3):
        assert tv(extract(sm['epochs'][t]),ref['states'][t])<.14
    # Group structure remains an exclusive partition, not independent
    # thresholded pairwise links.
    for ep in sm['epochs']:
        assert sum(v['probability'] for v in ep['exclusive_group_partition_posterior'])==pytest.approx(1,abs=1e-10)
        assert any(len(v['blocks'])>0 for v in ep['exclusive_group_partition_posterior'])
