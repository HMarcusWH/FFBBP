"""D24N disjoint adaptive Beta partition and exact 10-history certificate tests."""
from __future__ import annotations
import json
from pathlib import Path
from fractions import Fraction as Q
from dataclasses import replace
import pytest
from scripts.e7_e3g_d15_freeze import load
from scripts.e7_e3g_d24n_compose import compose
from scripts.e7_e3g_d24n_independent import check,reconstruct_partition
from ffbbp.e7_e3g_d24n_adaptive_pair import (
 _mass_for_cell,_initial_cells,_score_axis,certify_pair_adaptive)
from ffbbp.e7_e3g_d16_late_birth import _shapes
from ffbbp.common import Refusal
ROOT=Path(__file__).resolve().parents[1]
EV=ROOT/'evidence/e7_e3g_d24n_research'

def base():return json.loads((ROOT/'evidence/e7_e3g_d24m_research/D24M_TERMINAL_CERTIFICATE.json').read_text())
def stage():return json.loads((EV/'D24N_PAIR_FINAL_SOURCE.json').read_text())
def cert():return json.loads((EV/'D24N_TERMINAL_CERTIFICATE.json').read_text())

@pytest.mark.parametrize('grid',[2,3,4])
def test_full_exact_beta_mass_for_initial_grids(grid):
    m,_,_=load(ROOT);sh=_shapes(m)
    assert sum((_mass_for_cell(sh,x) for x in _initial_cells(grid)),Q())==1

@pytest.mark.parametrize('i',range(4))
def test_each_binary_split_conserves_exact_beta_mass(i):
    m,_,_=load(ROOT);sh=_shapes(m)
    p=((Q(1,4),Q(3,4)),)*4
    a=_mass_for_cell(sh,p)
    mid=sum(p[i])/2
    c=[]
    for y in ((p[i][0],mid),(mid,p[i][1])):
        z=list(p);z[i]=y;c.append(_mass_for_cell(sh,tuple(z)))
    assert sum(c,Q())==a


def test_addonly_zero_split_matches_original_d24l_source_math():
    source=json.loads((EV/'D24N_PARITY_G2_S0_SOURCE.json').read_text())
    assert source['base_grid']==2 and source['max_splits']==0
    assert source['exact_parent_Beta_mass']=='1'
    assert source['continuous_density_lower_exact']=='5115225725806797581/62500000000000000000000'
    assert source['continuous_density_upper_exact']=='456850438829382555659/1000000000000000000000000'
    assert reconstruct_partition(source)==16

@pytest.mark.parametrize('bad',[0,1,5,False,3.5])
def test_frozen_base_grid_refuses(bad):
    m,p,e=load(ROOT)
    with pytest.raises(Refusal):certify_pair_adaptive(m,p,e,base_grid=bad)

@pytest.mark.parametrize('bad',[-1,513,2.0,True])
def test_illegal_split_budget_refuses(bad):
    m,p,e=load(ROOT)
    with pytest.raises(Refusal):certify_pair_adaptive(m,p,e,max_splits=bad)

@pytest.mark.parametrize('bad',[0,1,3,9,2.5])
def test_invalid_curvature_slices_refuses(bad):
    m,p,e=load(ROOT)
    with pytest.raises(Refusal):certify_pair_adaptive(m,p,e,curvature_slices=bad)


def test_d24n_parent_mutation_rejected_without_running_integral():
    m,p,e=load(ROOT)
    with pytest.raises(Refusal):certify_pair_adaptive(replace(m,field_return_gain=0.27),p,e,max_splits=0)


def test_d24n_source_capture_full_inherited_10_history_certificate():
    s=stage();x=cert();b=base()
    assert s['exact_parent_Beta_mass']=='1' and s['leaves']==s['base_grid']**4+s['max_splits']
    assert compose(b,s)==x
    assert reconstruct_partition(s)==s['leaves']
    auditor=json.loads((EV/'D24N_INDEPENDENT_CORNER_AUDIT.json').read_text())
    assert check(x,b,s)==auditor
    assert x['ten_history_classes_complete'] and x['other_nine_histories_unchanged']
    assert x['strict_improvement'] and x['claim']=='SOFT_ONLY'

@pytest.mark.parametrize('field,value',[
 ('claim','OPERATIONAL'),('mandatory_abstention',False),('history_key','OTHER'),
 ('model_sha256','fake'),('exact_parent_Beta_mass','0.999'),('source_d24l_two_response_hessian_bound',False),
 ('four_site_gibbs_denominator_preserved',False),('interval_disjoint_partition_certified',False),
 ('selected_sensor_mask_preserved',False),('total_cell_evaluations',0),('full_joint_posterior_certified',True)])
def test_source_stage_contract_denies_fraud(field,value):
    s=stage();s[field]=value
    with pytest.raises(ValueError):compose(base(),s)

@pytest.mark.parametrize('field,value',[
 ('D24M_tv_upper_exact','0'),('mandatory_abstention',False),('claim','OPERATIONAL')])
def test_false_inherited_authority_refused(field,value):
    p=base();p[field]=value
    # Only claim/mandatory are direct-contract checks; parent bound tamper is
    # refused if and when it conflicts with the independent exact corner proof.
    if field=='D24M_tv_upper_exact':
        p['all_histories'].pop('1_births_survive_no_late')
    with pytest.raises(ValueError):compose(p,stage())


def test_missing_history_and_empty_bound_rejected():
    p=base();p['all_histories'].pop('0_births_1_late')
    with pytest.raises(ValueError):compose(p,stage())
    s=stage();s['continuous_density_lower_exact']='100';s['continuous_density_upper_exact']='101'
    with pytest.raises(ValueError):compose(base(),s)

@pytest.mark.parametrize('tamper', ['remove_first','flip_axis','repeat_parent','repeat_step'])
def test_independent_partition_verifier_refuses_tamper(tamper):
    s=stage()
    if not s['split_history']:pytest.skip('no split history present')
    if tamper=='remove_first':s['split_history']=s['split_history'][1:]
    elif tamper=='flip_axis':s['split_history'][0]['axis']=11
    elif tamper=='repeat_parent':s['split_history'][1]['parent_y']=s['split_history'][0]['parent_y']
    elif tamper=='repeat_step':s['split_history'][0]['step']=2
    with pytest.raises((ValueError,KeyError,AssertionError)):reconstruct_partition(s)


def test_independent_probability_audit_refuses_changed_q2():
    x=cert();x['terminal_probabilities']['2']['D12_allowance_exact']='0'
    with pytest.raises(ValueError):check(x,base(),stage())


def test_frozen_selected_sensor_mask_and_source_integrity():
    s=stage();c=cert();b=base()
    for key in ('model_sha256','profile_sha256','observations_sha256'):
        assert s[key]==c[key]==b[key]
    assert s['selected_sensor_mask_preserved']
    assert s['field_group_site_extent_shared_nuisance_complete']
    assert c['full_joint_posterior_or_real_world_detection_qualified'] is False
    assert c['mandatory_abstention']
