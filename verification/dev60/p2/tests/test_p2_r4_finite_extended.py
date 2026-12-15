import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import pytest
from ffbbp_r4.fixtures import build_world
from ffbbp_r4.model import ABSENT,Opportunity,ModelError
from ffbbp_r4.reference_a import solve_a,origin_marginals_a,assignment_terms
from ffbbp_r4.reference_b import solve_b,origin_marginals_b,multiset_probability_and_origins


def extended_world():
    w=build_world(labels=('A','B'),sensors=('s1',))
    s=w.sensors[0];law={}
    # Object can return 0, 1 or 2 measurements. The 2-identical-mark branch
    # exercises the multiset-counting measure and its nontrivial 2! factor.
    for h,z,x in product(w.fields,w.nuisances,w.positions):
        weights={():F(1,4),('x',):F(1,4),('y',):F(1,8),('x','x'):F(1,8),('x','y'):F(1,8),('y','y'):F(1,8)}
        for marks,p in weights.items():law[h,z,x,marks]=p
    return replace(w,sensors=(replace(s,extended=law),)).validate()


@pytest.mark.parametrize('marks',[(),('x',),('y',),('x','x'),('x','y'),('y','y'),('x','x','y')])
@pytest.mark.parametrize('xs',[(-1,-1),(0,-1),(-1,1),(0,1),(1,1)])
def test_extended_mark_count_and_index_partition_match(marks,xs):
    w=extended_world();s=w.sensors[0]
    a=sum((p for _,p in assignment_terms(w,s,marks,'quiet','low',xs)),F(0))
    b,_=multiset_probability_and_origins(w,s,marks,'quiet','low',xs)
    assert a==b


@pytest.mark.parametrize('marks',[(),('x',),('x','x'),('x','y'),('y','y')])
def test_extended_posterior_and_origins_match(marks):
    w=extended_world()
    es=((Opportunity('s1','observed',marks),),)
    a,b=solve_a(w,es),solve_b(w,es)
    assert a['paths']==b['paths']
    assert origin_marginals_a(w,es,a)==origin_marginals_b(w,es,b)


def test_two_identical_returns_have_unit_mass_in_zero_clutter_deterministic_target():
    w=extended_world();s=w.sensors[0];law={}
    for h,z,x in product(w.fields,w.nuisances,w.positions):law[h,z,x,('x','x')]=F(1)
    s=replace(s,extended=law,clutter={'x':F(0),'y':F(0)})
    w=replace(w,sensors=(s,)).validate()
    a=sum((p for _,p in assignment_terms(w,s,('x','x'),'quiet','low',(0,ABSENT))),F(0))
    b,_=multiset_probability_and_origins(w,s,('x','x'),'quiet','low',(0,ABSENT))
    assert a==b==1


def test_two_targets_cannot_emit_four_returns_when_cap_is_three():
    w=extended_world();s=w.sensors[0]
    with pytest.raises(ModelError):solve_a(w,((Opportunity('s1','observed',('x',)*4),),))


def test_extended_law_not_normalized_refused():
    w=extended_world();s=w.sensors[0];bad=dict(s.extended)
    bad['quiet','low',0,('x','x')]=F(2)
    with pytest.raises(ModelError):replace(w,sensors=(replace(s,extended=bad),)).validate()


def test_extended_same_mark_origin_symmetry():
    w=extended_world();es=((Opportunity('s1','observed',('x','x')),),)
    m=origin_marginals_a(w,es,solve_a(w,es))[0]
    for lab in w.labels:assert m['assigned','s1',lab,0]==m['assigned','s1',lab,1]
