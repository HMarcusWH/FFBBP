"""D24M frozen two-epoch mixed survivor/newborn C² source-contract tests."""
from __future__ import annotations
import json
from pathlib import Path
from dataclasses import replace
from fractions import Fraction as F
import pytest
from scripts.e7_e3g_d15_freeze import load
from scripts.e7_e3g_d24m_compose import compose
from scripts.e7_e3g_d24m_independent import check
from scripts.e7_e3g_d24m_independent_derivative import run as point_reference
from ffbbp.e7_e3g_d24m_mixed_taylor import (
    _mixed_site_derivatives,_mixed_second_derivative,mixed_curvature,
    certify_survivor_newborn_d24m)
from ffbbp.e7_e3g_d24j_mixed_births import _mixed_group_row
from ffbbp.e7_e3g_d24k_survivor_taylor import _axis_beta_moments
from ffbbp.e7_e3g_d17_complete_late_pair import _mark_constants
from ffbbp.e7_e3g_d_gaussian_interval import _rat
from ffbbp.common import Refusal

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'evidence/e7_e3g_d24m_research'
def source():return load(ROOT)
def parent():return json.loads((ROOT/'evidence/e7_e3g_d24l_research/D24L_TERMINAL_CERTIFICATE.json').read_text())
def stage():return json.loads((R/'D24M_P5_N5_SOURCE.json').read_text())
def certificate():return json.loads((R/'D24M_TERMINAL_CERTIFICATE.json').read_text())

@pytest.mark.parametrize('case',[(0,0,False),(1,1,True),(0,1,True),(1,0,False)])
def test_four_mixed_source_spatial_derivatives_cover_probability_and_zero_sums(case):
    field,oldsite,together=case;m,_,_=source()
    rows=_mixed_site_derivatives(m,oldsite,field,together,((F(-1,4),F(1,5)),(F(-1,6),F(1,3))))
    assert len(rows)==4
    assert sum((v[0][0] for v in rows),F())<=1<=sum((v[0][1] for v in rows),F())
    for k in (1,2):
        assert sum((v[k][0] for v in rows),F())<=0<=sum((v[k][1] for v in rows),F())

@pytest.mark.parametrize('field,oldsite,oldext',[(0,0,0),(0,1,1),(1,0,1),(1,1,0)])
def test_bounded_complete_source_curvature(field,oldsite,oldext):
    m,p,_=source();groups=_mixed_group_row(m);gauss=_mark_constants(m,p)
    cap=mixed_curvature(m,p,field,oldsite,oldext,groups,gauss,1)
    assert cap>0
    check=_mixed_second_derivative(m,p,field,oldsite,oldext,groups,
         ((F(0),F(0)),(F(1,10),F(1,10))),gauss)
    assert -cap<=check[0]<=check[1]<=cap

@pytest.mark.parametrize('axis',range(2))
def test_conditional_child_Beta_moments_source_exact(axis):
    m,_,_=source();a,b=map(_rat,m.group.beta_initial[axis]);k=_rat(m.group.persistence[axis]);s=a+b+k
    for lo,hi in ((F(0),F(1)),(F(1,4),F(1,2)),(F(3,4),F(1))):
        mu,var=_axis_beta_moments(m,axis,lo,hi)
        for w in (lo,(lo+hi)/2,hi):
            A=a+k*w;B=b+k*(1-w)
            assert mu[0]<=A/s<=mu[1] and var>=A*B/(s*s*(s+1))


def test_independent_mpmath_differentiation_of_frozen_source():
    assert point_reference()==4

@pytest.mark.parametrize('bad',[0,1,7,9,-1,2.0,True])
def test_fail_closed_invalid_parent_grid(bad):
    m,p,epochs=source()
    with pytest.raises(Refusal):certify_survivor_newborn_d24m(m,p,epochs,parent_grid=bad)

@pytest.mark.parametrize('bad',[0,1,7,9,-1,3.0,False])
def test_fail_closed_invalid_newborn_grid(bad):
    m,p,epochs=source()
    with pytest.raises(Refusal):certify_survivor_newborn_d24m(m,p,epochs,newborn_grid=bad)

@pytest.mark.parametrize('bad',[0,3,9,1.0])
def test_fail_closed_invalid_curvature_subdivision(bad):
    m,p,epochs=source()
    with pytest.raises(Refusal):certify_survivor_newborn_d24m(m,p,epochs,curvature_slices=bad)


def test_changed_source_coefficient_is_refused():
    m,p,epochs=source()
    with pytest.raises(Refusal):certify_survivor_newborn_d24m(replace(m,field_return_gain=0.26),p,epochs)


def test_frozen_exact_rational_ten_history_source_result():
    x=stage();p=parent();f=certificate()
    assert x['parent_grid']==5 and x['newborn_grid']==5
    assert x['exact_parent_Beta_mass']=='1' and x['exact_newborn_Beta_mass']=='1'
    assert x['discrete_prefix_terms']==10000 and x['second_epoch_terms_tightened']>0
    assert compose(p,x)==f
    ind=json.loads((R/'D24M_INDEPENDENT_CORNER_AUDIT.json').read_text())
    assert check(f,p)==ind
    assert f['other_nine_histories_unchanged'] and f['mandatory_abstention']

@pytest.mark.parametrize('field,bad',[('history_key','OTHER'),('model_sha256','wrong'),
 ('source_integrand_not_replaced',False),('mandatory_abstention',False),
 ('joint_marked_nuisance_Janossy_full_support',False),
 ('mixed_STAY_MERGE_and_four_site_Gibbs_normalized',False),
 ('complete_extent_field_site_group_factors',False),
 ('population_four_outcome_Gibbs_normalized',False),
 ('exact_newborn_Beta_mass','0.99'),('discrete_prefix_terms',0),
 ('observed_mask_A_missing_B_zero_A_zero_B_mark_025',False)])
def test_recomposer_refuses_synthetic_source_fraud(field,bad):
    c=stage();c[field]=bad
    with pytest.raises(ValueError):compose(parent(),c)


def test_recomposer_refuses_missing_or_conflicting_history():
    p=parent();p['all_histories'].pop('1_births_extinct_1_late')
    with pytest.raises(ValueError):compose(p,stage())
    x=stage();x['continuous_density_lower_exact']='5';x['continuous_density_upper_exact']='6'
    with pytest.raises(ValueError):compose(parent(),x)


def test_independent_auditor_refuses_q2_allowance_tamper_and_promotion():
    x=certificate();x['terminal_probabilities']['2']['D12_allowance_exact']='0'
    with pytest.raises(ValueError):check(x,parent())
    x=certificate();x['claim']='OPERATIONAL'
    with pytest.raises(ValueError):check(x,parent())


def test_scientific_claim_boundary_preserved():
    x=certificate();assert x['claim']=='SOFT_ONLY' and x['mandatory_abstention']
    assert x['historical_original_D9_archive_recovered'] is False
    assert x['full_joint_posterior_or_deployment_qualified'] is False
