"""D24O exact-Beta joint survivor/newborn constraints and denial tests.

The recorded coarse stage is a preserved NONIMPROVEMENT: it must not be
misrepresented as success of the TV<=0.10 objective.
"""
from __future__ import annotations
from dataclasses import replace
from fractions import Fraction as Q
from pathlib import Path
import json
import pytest
from functools import reduce
from itertools import product
from scripts.e7_e3g_d15_freeze import load
from scripts.e7_e3g_d24o_compose import compose
from scripts.e7_e3g_d24o_independent import partition,check
from scripts.e7_e3g_d24o_independent_derivative import run as independent_derivatives
from ffbbp.e7_e3g_d24o_newborn_taylor import newborn_cell_moments,mixed_newborn_site_derivatives
from ffbbp.e7_e3g_d24o_adaptive_mixed import _axes,_beta_mass,_prepare,_score_axis
from ffbbp.e7_e3g_d16_late_birth import _shapes
from ffbbp.e7_e3g_d_gaussian_interval import _rat
from ffbbp.common import Refusal
ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence/e7_e3g_d24o_research'

def data():return load(ROOT)
def parent():return json.loads((ROOT/'evidence/e7_e3g_d24n_research/D24N_TERMINAL_CERTIFICATE.json').read_text())
def sourcepilot():return json.loads((E/'D24O_COARSE_SOURCE_PILOT.json').read_text())
def certificate():return json.loads((E/'D24O_COARSE_CERTIFICATE.json').read_text())

@pytest.mark.parametrize('grid',[2,3,4,5])
def test_independent_beta_cell_mass_for_four_axes(grid):
    m,_,_=data();shape=_shapes(m)
    cells=list(_axes(grid))
    assert len(cells)==grid**4
    assert sum((_beta_mass(shape,a) for a in cells),Q())==1

@pytest.mark.parametrize('grid,axis',[ (g,a) for g in (2,3) for a in range(4)])
def test_exact_beta_halves_conserve_weight(grid,axis):
    m,_,_=data();shape=_shapes(m)
    c=next(_axes(grid));a,b=c[axis];v=(a+b)/2
    children=[]
    for segment in ((a,v),(v,b)):
        d=list(c);d[axis]=segment;children.append(tuple(d))
    assert sum((_beta_mass(shape,x) for x in children),Q())==_beta_mass(shape,c)

@pytest.mark.parametrize('axis,grid',[(i,g) for i in (0,1) for g in (2,3,4)])
def test_exact_newborn_conditioned_moments_recombine_to_unconditional(axis,grid):
    m,_,_=data();alpha,beta=tuple(map(_rat,m.group.beta_initial[axis]))
    S=alpha+beta;ex=alpha/S;ex2=alpha*(alpha+1)/(S*(S+1))
    mean=second=mass=Q()
    for k in range(grid):
        p,mu,var=newborn_cell_moments(m,axis,Q(k,grid),Q(k+1,grid))
        mean+=p*mu;second+=p*(var+mu*mu);mass+=p
    assert mass==1 and mean==ex and second==ex2

@pytest.mark.parametrize('axis,values',[(0,(Q(0),Q(0))),(1,(Q(2,3),Q(1,3))),(2,(Q(0),Q(1))),
  (0,(Q(-1),Q(1))),(1,(Q(1),Q(2))), (True,(Q(0),Q(1)))])
def test_invalid_newborn_exact_moments_fail_closed(axis,values):
    m,_,_=data()
    with pytest.raises(Refusal):newborn_cell_moments(m,axis,*values)

@pytest.mark.parametrize('field,oldsite,together',[(0,0,True),(1,1,False),(1,0,True),(0,1,False)])
def test_complete_four_site_newborn_derivative_probability_sum(field,oldsite,together):
    m,_,_=data()
    result=mixed_newborn_site_derivatives(m,oldsite,field,together,((Q(-1,4),Q(1,2)),(Q(-1,3),Q(1,4))))
    assert len(result)==4
    for k,target in ((0,Q(1)),(1,Q()),(2,Q())):
        assert sum((v[k][0] for v in result),Q())<=target<=sum((v[k][1] for v in result),Q())

def test_independent_high_precision_complete_marked_derivatives():
    assert independent_derivatives()==4

def test_frozen_source_identity_and_no_loss_of_missingness():
    m,p,ep=data()
    _prepare(m,p,ep,1)
    assert ep[0].status('A')=='SCHEDULED_MISSING'
    assert ep[0].status('B')=='ACTIVE'
    with pytest.raises(Refusal):_prepare(replace(m,field_return_gain=0.99),p,ep,1)

def test_coarse_full_source_pilot_correctly_reports_no_improvement():
    stage=sourcepilot();p=parent();c=certificate()
    assert stage['exact_initial_parent_newborn_Beta_mass']=='1'
    assert stage['local_newborn_curvature'] is False
    assert stage['joint_newborn_taylor'] is True
    assert compose(p,stage)==c
    assert c['strict_improvement'] is False and c['TV_le_0_10_certified'] is False
    assert partition(stage)==16
    ind=check(p,stage,c)
    assert ind['total_history_numerical_checks']==4096

def test_recomposer_rejects_nonimprovement_if_claimed_certified_improvement():
    with pytest.raises(ValueError):compose(parent(),sourcepilot(),require_improvement=True)

@pytest.mark.parametrize('field,bad',[
    ('model_sha256','fake'),('mandatory_abstention',False),('history_key','0_births_0_late'),
    ('source_four_site_group_Gibbs_normalized',False),('source_newborn_C2_likelihood_derivative_bound',False),
    ('joint_newborn_taylor','yes'),('complete_partition_intersection_only',False),
    ('exact_initial_parent_newborn_Beta_mass','0.99'),('full_joint_posterior_qualified',True),
    ('observations_sha256','fake'),('leaf_count',30),('partition_sha256','fake')])
def test_recomposer_refuses_mutation_or_promotion(field,bad):
    stage=sourcepilot();stage[field]=bad
    with pytest.raises(ValueError):compose(parent(),stage)

@pytest.mark.parametrize('case', ['repeat','bad_axis','missing','mass','parent_count'])
def test_independent_partition_auditor_rejects_corruption(case):
    stage=sourcepilot()
    if case=='repeat':stage['split_history']=[{'step':1,'axis':0,'parent_y':[['0','1/2']]*4},
                                             {'step':2,'axis':0,'parent_y':[['0','1/2']]*4}]
    elif case=='bad_axis':stage['split_history']=[{'step':1,'axis':-1,'parent_y':[['0','1/2']]*4}]
    elif case=='missing':stage['leaf_count']+=1
    elif case=='mass':stage['exact_initial_parent_newborn_Beta_mass']='1/2'
    elif case=='parent_count':stage['base_grid']=1
    with pytest.raises((ValueError,KeyError)):partition(stage)

def test_independent_rejects_q2_falsification():
    c=certificate();c['terminal_probabilities']['2']['D12_allowance_exact']='0'
    with pytest.raises(ValueError):check(parent(),sourcepilot(),c)

def test_independent_rejects_claim_promotion():
    c=certificate();c['claim']='OPERATIONAL'
    with pytest.raises(ValueError):check(parent(),sourcepilot(),c)
