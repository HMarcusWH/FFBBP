import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fractions import Fraction as F
from dataclasses import replace
from itertools import product
import pytest
from ffbbp_r4.model import ABSENT,ModelError,Opportunity,Sensor,World
from ffbbp_r4.fixtures import build_world,sample_episodes
from ffbbp_r4.reference_a import solve_a,origin_marginals_a,observation_factor,assignment_terms
from ffbbp_r4.reference_b import solve_b,origin_marginals_b,scan_factor_b,multiset_probability_and_origins


@pytest.fixture(scope='module')
def world(): return build_world()


@pytest.mark.parametrize('scenario', list(sample_episodes()))
def test_complete_history_a_b_parity(scenario,world):
    e=sample_episodes()[scenario]
    a=solve_a(world,e);b=solve_b(world,e)
    assert a['evidence_poly']==b['evidence_poly']
    assert a['void_rate']==b['void_rate']
    assert set(a['paths'])==set(b['paths'])
    assert a['paths']==b['paths']
    for x,y in zip(a['smoothed'],b['smoothed']):
        assert {k:v for k,v in x.items() if v}=={k:v for k,v in y.items() if v}
    assert sum(a['paths'].values(),F(0))==1


@pytest.mark.parametrize('scenario',list(sample_episodes()))
def test_origin_exact_parity(scenario,world):
    es=sample_episodes()[scenario];a=solve_a(world,es);b=solve_b(world,es)
    u=origin_marginals_a(world,es,a)
    v=origin_marginals_b(world,es,b)
    for aa,bb,epoch in zip(u,v,es):
        assert aa==bb
        for opp in epoch:
            if opp.status!='observed':continue
            for j in range(len(opp.marks)):
                s=aa[('clutter',opp.sensor,j)]
                for lab in world.labels: s+=aa[('assigned',opp.sensor,lab,j)]
                assert s==1
                assert 0<=aa[('clutter',opp.sensor,j)]<=1


@pytest.mark.parametrize('marks',[(),('x',),('y',),('x','x'),('x','y'),('y','y'),('x','x','y')])
@pytest.mark.parametrize('xs',[(-1,-1),(0,-1),(-1,1),(0,1),(1,1)])
def test_conditional_sensor_multiset_parity(world,marks,xs):
    sen=world.sensor('s1'); h='quiet'; z='low'
    p=sum((w for _,w in assignment_terms(world,sen,marks,h,z,xs)),F(0))
    q,_=multiset_probability_and_origins(world,sen,marks,h,z,xs)
    assert p==q


@pytest.mark.parametrize('scenario',list(sample_episodes()))
def test_sensor_order_permutation_invariant(scenario,world):
    e=sample_episodes()[scenario]; rev=tuple(tuple(reversed(x)) for x in e)
    a=solve_a(world,e);b=solve_a(world,rev)
    assert a['paths']==b['paths']


@pytest.mark.parametrize('epoch_idx',[0,1])
@pytest.mark.parametrize('from_status,to_status', [('unavailable','scheduled_missing'),('observed','scheduled_missing')])
def test_missingness_matters(epoch_idx,from_status,to_status,world):
    base=[list(x) for x in sample_episodes()['empty']]
    base[epoch_idx][0]=Opportunity('s1',from_status,())
    x=solve_a(world,tuple(map(tuple,base)))
    base[epoch_idx][0]=Opportunity('s1',to_status,())
    y=solve_a(world,tuple(map(tuple,base)))
    assert x['evidence_poly']!=y['evidence_poly']


def test_void_vs_unavailable(world):
    s=(('s1',),)
    empty=((Opportunity('s1','observed',()),),)
    unavail=((Opportunity('s1','unavailable'),),)
    a,b=solve_a(world,empty),solve_a(world,unavail)
    assert a['void_rate']>0 and b['void_rate']==0
    assert b['evidence_poly']==1
    assert a['evidence_poly'] != b['evidence_poly']


def test_common_nuisance_not_marginal_product(world):
    e=(Opportunity('s1','observed',()),Opportunity('s2','observed',('x',)))
    state=('active',(0,1));h,xs=state
    joint=observation_factor(world,e,state)
    independent=F(1)
    for opp in e: independent*=observation_factor(world,(opp,),state)
    assert joint!=independent
    assert joint==scan_factor_b(world,e,state)


@pytest.mark.parametrize('labels',[('A',),('A','B')])
@pytest.mark.parametrize('fields',[('quiet',),('quiet','active')])
@pytest.mark.parametrize('nuisances',[('low',),('low','high')])
def test_field_and_population_scopes(labels,fields,nuisances):
    w=build_world(labels=labels,fields=fields,nuisances=nuisances,sensors=('s1',))
    e=((Opportunity('s1','observed',('x',)),),)
    a,b=solve_a(w,e),solve_b(w,e)
    assert a['paths']==b['paths']
    assert len(a['paths'])>0


@pytest.mark.parametrize('status', ['invalid','missing','outage','scheduledmissing'])
def test_illegal_status_refuses(world,status):
    with pytest.raises(ModelError):solve_a(world,((Opportunity('s1',status),),))

@pytest.mark.parametrize('status', ['scheduled_missing','unavailable'])
def test_illegal_mark_on_unobserved_refuses(world,status):
    with pytest.raises(ModelError):solve_b(world,((Opportunity('s1',status,('x',)),),))


def test_duplicate_sensor_opportunity_refuses(world):
    with pytest.raises(ModelError):solve_a(world,((Opportunity('s1','observed'),Opportunity('s1','observed')),))


def test_unknown_mark_refuses(world):
    with pytest.raises(ModelError):solve_a(world,((Opportunity('s1','observed',('not-in-alphabet',)),),))


def test_unknown_sensor_refuses(world):
    with pytest.raises(ModelError):solve_a(world,((Opportunity('other','observed'),),))


def test_unsupported_cardinality_refuses(world):
    with pytest.raises(ModelError):solve_a(world,((Opportunity('s1','observed',('x',)*4),),))


def test_unsupported_epoch_count_refuses(world):
    with pytest.raises(ModelError):solve_a(world,((),)*4)


def test_negative_clutter_refuses(world):
    s=world.sensors[0]; bad=replace(s,clutter={'x':F(-1),'y':F(0)})
    with pytest.raises(ModelError):replace(world,sensors=(bad,world.sensors[1])).validate()


def test_missing_model_law_refuses(world):
    s=world.sensors[0]; bad=replace(s,missing={('quiet','low'):F(2)})
    with pytest.raises((ModelError,KeyError)):replace(world,sensors=(bad,world.sensors[1])).validate()


def test_normalization_refuses(world):
    with pytest.raises(ModelError):replace(world,field_prior={'quiet':F(1),'active':F(1)}).validate()


def test_impossible_return_for_zero_object_zero_clutter():
    w=build_world(labels=('A',),sensors=('s1',))
    sen=w.sensors[0]
    zero=replace(sen,clutter={k:F(0) for k in sen.clutter})
    w=replace(w,sensors=(zero,)).validate()
    h,z='quiet','low'
    r,_=multiset_probability_and_origins(w,zero,('x',),h,z,(ABSENT,))
    assert r==0
    r,_=multiset_probability_and_origins(w,zero,(),h,z,(ABSENT,))
    assert r==1


def test_no_birth_and_no_survival_normalized():
    w=build_world(labels=('A',),sensors=('s1',))
    transition=dict(w.transition)
    for a,b in product(w.fields,repeat=2):
        transition['A',a,b,ABSENT,ABSENT]=F(1)
        transition['A',a,b,ABSENT,0]=F(0)
        transition['A',a,b,ABSENT,1]=F(0)
    w=replace(w,transition=transition).validate()
    e=((Opportunity('s1','unavailable'),),(Opportunity('s1','unavailable'),))
    a,b=solve_a(w,e),solve_b(w,e)
    assert a['paths']==b['paths']
    assert a['evidence_poly']==1


def test_posterior_smoothing_future_information(world):
    e=sample_episodes()['mixed'];a=solve_a(world,e)
    assert a['filtered'][0]!=a['smoothed'][0]


def test_zero_evidence_fail_closed():
    w=build_world(labels=('A',),sensors=('s1',),fields=('quiet',),nuisances=('low',))
    sen=w.sensors[0]
    zero=replace(sen,clutter={'x':F(0),'y':F(0)},detect={(h,z,p):F(0) for (h,z,p) in sen.detect})
    w=replace(w,sensors=(zero,)).validate()
    e=((Opportunity('s1','observed',('x',)),),)
    with pytest.raises(ModelError,match='ZERO_EVIDENCE_REFUSE'):solve_a(w,e)
    with pytest.raises(ModelError,match='ZERO_EVIDENCE_REFUSE'):solve_b(w,e)


def test_all_unavailable_neutral_evidence(world):
    e=((Opportunity('s1','unavailable'),Opportunity('s2','unavailable')),
       (Opportunity('s1','unavailable'),Opportunity('s2','unavailable')))
    a,b=solve_a(world,e),solve_b(world,e)
    assert a['evidence_poly']==b['evidence_poly']==1
    assert a['void_rate']==b['void_rate']==0
    assert a['paths']==b['paths']


def test_repeated_mark_record_symmetry(world):
    e=((Opportunity('s1','observed',('x','x')),),)
    o=origin_marginals_a(world,e,solve_a(world,e))[0]
    for lab in world.labels:assert o['assigned','s1',lab,0]==o['assigned','s1',lab,1]
    assert o['clutter','s1',0]==o['clutter','s1',1]


def test_target_not_fabricated_when_absent(world):
    e=((Opportunity('s1','observed',('x',)),),)
    w=solve_b(world,e)
    for state,p in w['smoothed'][0].items():
        assert p>=0
    o=origin_marginals_b(world,e,w)[0]
    assert 0<=o['clutter','s1',0]<=1
