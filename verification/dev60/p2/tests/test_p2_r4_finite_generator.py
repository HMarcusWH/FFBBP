import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dataclasses import replace
from fractions import Fraction as F
import pytest
from ffbbp_r4.fixtures import build_world
from ffbbp_r4.model import Opportunity,ModelError,ABSENT
from ffbbp_r4.reference_a import solve_a
from ffbbp_r4.reference_b import solve_b
from evaluation_only.independent_generator import draw_episode


@pytest.mark.parametrize('seed',[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15])
def test_generated_observation_is_bounded_and_without_truth(seed):
    w=build_world(labels=('A','B'),sensors=('s1','s2'))
    obs,truth=draw_episode(w,seed,((('s1','scheduled'),('s2','scheduled')),))
    assert len(obs)==len(truth)==1
    assert 'field' not in str(obs) and 'origin' not in str(obs)
    assert 'origin_labels_evaluator_only' in truth[0]
    # High clutter can generate >3 records, correctly rejected by bounded model.
    if all(len(o.marks)<=3 for o in obs[0]):
        a,b=solve_a(w,obs),solve_b(w,obs)
        assert a['paths']==b['paths']
    else:
        with pytest.raises(ModelError):solve_a(w,obs)


def test_evaluator_generates_births_deaths_and_missingness():
    w=build_world(labels=('A','B'),sensors=('s1',))
    counts={'missing':0,'detected':0,'alive':0,'born':0}
    for seed in range(100):
        obs,truth=draw_episode(w,seed,((('s1','scheduled'),), (('s1','scheduled'),)))
        counts['missing']+=sum(o.status=='scheduled_missing' for e in obs for o in e)
        counts['detected']+=sum(bool(o.marks) for e in obs for o in e)
        counts['alive']+=sum(x!=ABSENT for t in truth for x in t['states'])
        counts['born']+=sum(x==ABSENT and y!=ABSENT for x,y in zip(truth[0]['states'],truth[1]['states']))
    assert all(v>0 for v in counts.values())


def test_deterministic_seed_replay():
    w=build_world(labels=('A',),sensors=('s1',))
    req=((('s1','scheduled'),),(('s1','unavailable'),))
    assert draw_episode(w,123,req)==draw_episode(w,123,req)


def test_single_target_zero_clutter_scan_law_normalizes():
    w=build_world(labels=('A',),sensors=('s1',),fields=('quiet',),nuisances=('low',))
    sen=w.sensors[0];sen=replace(sen,clutter={'x':F(0),'y':F(0)})
    w=replace(w,sensors=(sen,)).validate()
    # FIXED physical field and target state, integrate normalized report outcome and
    # empty + one-return outcomes. Zero clutter => no unbounded counts.
    h='quiet';x=0
    from ffbbp_r4.reference_a import sensor_factor
    ms=[Opportunity('s1','scheduled_missing'),Opportunity('s1','observed',()),
        Opportunity('s1','observed',('x',)),Opportunity('s1','observed',('y',))]
    assert sum((sensor_factor(w,sen,o,h,'low',(x,)) for o in ms),F(0))==1
