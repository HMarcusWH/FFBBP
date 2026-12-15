"""Bounded exact-rational joint-origin parity, negative cases and falsification controls."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dataclasses import replace
from fractions import Fraction as Q
from itertools import product
from collections import defaultdict
import pytest
from ffbbp_r4.fixtures import build_world, sample_episodes
from ffbbp_r4.model import ABSENT, Opportunity, ModelError
from ffbbp_r4.reference_a import solve_a, origin_marginals_a, observation_factor
from ffbbp_r4.reference_b import solve_b, scan_factor_b
from ffbbp_r4.origin_joint_a import (sensor_origin_coefficients_a,scan_origin_coefficients_a,
                                      epoch_joint_posterior_a,history_joint_posterior_a)
from ffbbp_r4.origin_joint_b import (sensor_origin_coefficients_b,scan_origin_coefficients_b,
                                      epoch_joint_posterior_b,history_joint_posterior_b)


def extended_world(labels=('A','B'),sensors=('s1',),nuisances=('low','high')):
    w=build_world(labels=labels,sensors=sensors,nuisances=nuisances)
    new=[]
    for sen in w.sensors:
        law={}
        for h,z,x in product(w.fields,w.nuisances,w.positions):
            for marks,weight in {():Q(1,4),('x',):Q(1,4),('y',):Q(1,8),
                                  ('x','x'):Q(1,8),('x','y'):Q(1,8),('y','y'):Q(1,8)}.items():
                law[h,z,x,marks]=weight
        new.append(replace(sen,extended=law))
    return replace(w,sensors=tuple(new)).validate()


@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('xs',[(ABSENT,ABSENT),(0,ABSENT),(ABSENT,1),(0,1),(1,1)])
@pytest.mark.parametrize('marks',[(),('x',),('x','x'),('x','y'),('x','x','y')])
def test_per_sensor_full_origin_partition_matches_independent_count_convolution(extended,xs,marks):
    w=extended_world() if extended else build_world(labels=('A','B'),sensors=('s1',))
    a=sensor_origin_coefficients_a(w,w.sensors[0],marks,'quiet','low',xs)
    b=sensor_origin_coefficients_b(w,w.sensors[0],marks,'quiet','low',xs)
    assert a==b
    if xs[0]==ABSENT:
        assert all(sig[0] is None for sig in a)
    else:
        assert all(sig[0] is not None for sig in a)


@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('state', [('quiet',(ABSENT,ABSENT)),('active',(0,ABSENT)),
                                   ('quiet',(0,1)),('active',(1,0))])
@pytest.mark.parametrize('mixed_status',[False,True])
def test_scan_joint_retains_shared_nuisance_and_reports(extended,state,mixed_status):
    w=extended_world(sensors=('s1','s2')) if extended else build_world(sensors=('s1','s2'))
    e=(Opportunity('s1','observed',('x','x')),
       Opportunity('s2','scheduled_missing' if mixed_status else 'observed',() if mixed_status else ('y',)))
    a=scan_origin_coefficients_a(w,e,state)
    b=scan_origin_coefficients_b(w,e,state)
    assert a==b
    assert sum(a.values(),Q(0))==observation_factor(w,e,state)==scan_factor_b(w,e,state)
    if mixed_status:
        assert all(len(k[1])==1 for k in a)
    else:
        assert all(len(k[1])==2 for k in a)


@pytest.mark.parametrize('case',list(sample_episodes()))
def test_full_epoch_state_z_origin_posterior_and_normalization(case):
    w=build_world()
    es=sample_episodes()[case]
    a=epoch_joint_posterior_a(w,es)
    b=epoch_joint_posterior_b(w,es)
    assert a==b
    for terms in a:
        assert sum(terms.values(),Q(0))==1
        assert all(p>0 for p in terms.values())


@pytest.mark.parametrize('marks',[(),('x',),('x','x'),('x','y'),('x','x','y')])
def test_extended_joint_epoch_parity(marks):
    w=extended_world()
    e=((Opportunity('s1','observed',marks),),)
    assert epoch_joint_posterior_a(w,e)==epoch_joint_posterior_b(w,e)


def _recover_record_marginal(world,episode,solution,joint):
    """Projection of full origin posterior to existing per-record marginals."""
    answer=[]
    for t,epoch in enumerate(episode):
        out=defaultdict(lambda:Q(0))
        for opp in epoch:
            if opp.status!='observed':continue
            for lab in world.labels:
                out['miss',opp.sensor,lab]=Q(0)
                for j in range(len(opp.marks)):out['assigned',opp.sensor,lab,j]=Q(0)
            for j in range(len(opp.marks)):out['clutter',opp.sensor,j]=Q(0)
        for (state,z,full_origin),p in joint[t].items():
            mapped=dict(full_origin)
            for opp in epoch:
                if opp.status!='observed':continue
                signature=mapped[opp.sensor]
                for lab,x,returned in zip(world.labels,state[1],signature):
                    if x==ABSENT:
                        assert returned is None
                        continue
                    assert returned is not None
                    if not returned:out['miss',opp.sensor,lab]+=p
                    for j,mark in enumerate(opp.marks):
                        out['assigned',opp.sensor,lab,j]+=p*returned.count(mark)/opp.marks.count(mark)
                for j in range(len(opp.marks)):
                    out['clutter',opp.sensor,j]+=p*(1-sum(
                        (Q(ret.count(opp.marks[j]),opp.marks.count(opp.marks[j]))
                         for ret in signature if ret is not None),Q(0)))
        answer.append(dict(out))
    return answer


@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('marks',[('x',),('x','x'),('x','y'),('x','x','y')])
def test_project_complete_origin_joint_back_to_frozen_record_marginals(extended,marks):
    w=extended_world() if extended else build_world(sensors=('s1',))
    episode=((Opportunity('s1','observed',marks),),)
    sol=solve_a(w,episode)
    j=epoch_joint_posterior_a(w,episode)
    assert _recover_record_marginal(w,episode,sol,j)==origin_marginals_a(w,episode,sol)


@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('epochs',[(('x',),), ((),('x',)), (('x',),('x',)), (('x','x'),)])
def test_complete_physical_history_z_origin_joint_parity_tiny_world(extended,epochs):
    w=extended_world(labels=('A',),sensors=('s1',),nuisances=('low',)) if extended else build_world(
         labels=('A',),sensors=('s1',),fields=('quiet',),nuisances=('low',))
    es=tuple((Opportunity('s1','observed',m),) for m in epochs)
    a=history_joint_posterior_a(w,es,max_entries=60000)
    b=history_joint_posterior_b(w,es,max_entries=60000)
    assert a==b
    assert sum(a.values(),Q(0))==1
    # Source path posterior remains exactly reconstructible from full joint.
    paths=defaultdict(lambda:Q(0))
    for (path,origin_path),p in a.items():paths[path]+=p
    assert dict(paths)==solve_a(w,es)['paths']


def test_global_same_epoch_nuisance_creates_cross_sensor_origin_dependency():
    w=build_world(sensors=('s1','s2'),labels=('A',))
    state=('active',(0,))
    e=(Opportunity('s1','observed',('x',)),Opportunity('s2','observed',('y',)))
    q=scan_origin_coefficients_a(w,e,state)
    t=sum(q.values(),Q(0))
    joint=defaultdict(lambda:Q(0)); marg1=defaultdict(lambda:Q(0));marg2=defaultdict(lambda:Q(0))
    for (z,origins),weight in q.items():
        i,j=origins
        joint[i[1],j[1]]+=weight/t
        marg1[i[1]]+=weight/t;marg2[j[1]]+=weight/t
    assert any(p!=marg1[a]*marg2[b] for (a,b),p in joint.items())
    assert q==scan_origin_coefficients_b(w,e,state)


def test_record_order_invariance_canonical_joint_origins():
    w=build_world()
    e=(Opportunity('s1','observed',('x','x','y')),Opportunity('s2','observed',('y',)))
    r=(Opportunity('s2','observed',('y',)),Opportunity('s1','observed',('y','x','x')))
    state=('quiet',(0,1))
    assert scan_origin_coefficients_a(w,e,state)==scan_origin_coefficients_a(w,r,state)
    assert scan_origin_coefficients_b(w,e,state)==scan_origin_coefficients_b(w,r,state)


def test_present_zero_return_separate_from_nonexistent_label():
    w=build_world(labels=('A','B'),sensors=('s1',))
    sen=w.sensors[0]; marks=()
    a=sensor_origin_coefficients_a(w,sen,marks,'quiet','low',(0,ABSENT))
    assert set(a)=={((),None)}
    b=sensor_origin_coefficients_b(w,sen,marks,'quiet','low',(ABSENT,0))
    assert set(b)=={(None,())}


@pytest.mark.parametrize('max_entries',[0,-1,1,2,3,False,True,1.5])
def test_joint_history_budget_fail_closed(max_entries):
    w=build_world(labels=('A',),sensors=('s1',),fields=('quiet',),nuisances=('low',))
    es=((Opportunity('s1','observed',('x',)),),)
    for func in (history_joint_posterior_a,history_joint_posterior_b):
        with pytest.raises(ModelError,match='BUDGET'):
            func(w,es,max_entries=max_entries)


def test_large_cross_epoch_support_uses_explicit_budget_refusal():
    w=build_world(labels=('A','B'),sensors=('s1','s2'))
    es=sample_episodes()['mixed']
    for func in (history_joint_posterior_a,history_joint_posterior_b):
        with pytest.raises(ModelError,match='JOINT_HISTORY_BUDGET_EXCEEDED'):
            func(w,es,max_entries=100)


def test_missing_unavailable_do_not_create_fake_origin():
    w=build_world(labels=('A',),sensors=('s1','s2'))
    e=(Opportunity('s1','scheduled_missing'),Opportunity('s2','unavailable'))
    for state in w.states():
        a=scan_origin_coefficients_a(w,e,state)
        b=scan_origin_coefficients_b(w,e,state)
        assert a==b
        assert all(origin==() for _,origin in a)


def test_three_epoch_complete_history_with_zero_only_sources():
    w=build_world(labels=('A',),sensors=('s1',),fields=('quiet',),nuisances=('low',))
    e=((Opportunity('s1','unavailable'),),)*3
    a=history_joint_posterior_a(w,e,max_entries=1000)
    b=history_joint_posterior_b(w,e,max_entries=1000)
    assert a==b and sum(a.values(),Q(0))==1


def test_zero_evidence_refused_by_both_joint_references():
    w=build_world(labels=('A',),sensors=('s1',),fields=('quiet',),nuisances=('low',))
    s=w.sensors[0]
    zero=replace(s,clutter={'x':Q(0),'y':Q(0)},detect={(h,z,p):Q(0) for h,z,p in s.detect})
    w=replace(w,sensors=(zero,)).validate()
    e=((Opportunity('s1','observed',('x',)),),)
    for func in (epoch_joint_posterior_a,epoch_joint_posterior_b,
                 history_joint_posterior_a,history_joint_posterior_b):
        with pytest.raises(ModelError,match='ZERO_EVIDENCE_REFUSE'):
            func(w,e)


def test_float_probability_rejected_not_coerced():
    w=build_world()
    s=w.sensors[0]
    invalid=replace(s,missing={('quiet','low'):0.1,**{k:v for k,v in s.missing.items() if k!=('quiet','low')}})
    with pytest.raises(ModelError):replace(w,sensors=(invalid,w.sensors[1])).validate()
