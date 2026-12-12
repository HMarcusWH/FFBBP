"""D24L source-specific two-survivor reference and fail-closed validation."""
from __future__ import annotations
from fractions import Fraction as Q
from pathlib import Path
from dataclasses import replace
from itertools import product
import copy,json, pytest
from scripts.e7_e3g_d15_freeze import load
from scripts.e7_e3g_d24l_compose import compose
from scripts.e7_e3g_d24l_independent import check
from scripts.e7_e3g_d24l_independent_derivative import run as independent_derivative_run
from ffbbp.e7_e3g_d24l_pair_taylor import (
    _sq,_full_mark_derivatives,_spatial_derivatives,
    _second_pair_derivatives,source_curvature,certify_two_survivors_d24l)
from ffbbp.e7_e3g_d17_complete_late_pair import _double_mark,_mark_constants,_exp_certified
from ffbbp.e7_e3g_d24k_survivor_taylor import _axis_beta_moments
from ffbbp.e7_e3g_d14_adaptive_stratum import _w_response
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d_gaussian_interval import _rat

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'evidence/e7_e3g_d24l_research'
def source():return load(ROOT)
def parent():return json.loads((ROOT/'evidence/e7_e3g_d24k_research/D24K_TERMINAL_CERTIFICATE.json').read_text())
def stage():return json.loads((R/'D24L_PAIR_G3_C2.json').read_text())
def certificate():return json.loads((R/'D24L_TERMINAL_CERTIFICATE.json').read_text())

@pytest.mark.parametrize('a,b,want',[(Q(-2),Q(2),(Q(0),Q(4))),
   (Q(1,2),Q(3,2),(Q(1,4),Q(9,4))),
   (Q(-3),Q(-1),(Q(1),Q(9)))])
def test_positive_interval_square(a,b,want):
    x=_sq((a,b))
    assert x[0]<=want[0]<=want[1]<=x[1]

@pytest.mark.parametrize('axis',range(2))
def test_conditional_beta_moments_exact_over_parent_box(axis):
    m,_,_=source()
    for lo,hi in ((Q(0),Q(1)),(Q(1,4),Q(1,2)),(Q(3,4),Q(1))):
        bounds,variance=_axis_beta_moments(m,axis,lo,hi)
        a,b=map(_rat,m.group.beta_initial[axis]);k=_rat(m.group.persistence[axis]);S=a+b+k
        for w in (lo,(lo+hi)/2,hi):
            A=a+k*w;B=b+k*(1-w)
            assert bounds[0]<=A/S<=bounds[1]
            assert 0<=A*B/(S*S*(S+1))<=variance

@pytest.mark.parametrize('axis',range(2))
def test_d24l_four_site_derivative_row_enclosed(axis):
    m,p,_=source()
    vals=_spatial_derivatives(m,(0,1),False,((Q(-1,5),Q(1,5)),(Q(1,10),Q(1,2))),axis)
    assert len(vals)==4
    assert sum((q[0][0] for q in vals),Q())<=1<=sum((q[0][1] for q in vals),Q())
    assert sum((q[1][0] for q in vals),Q())<=0<=sum((q[1][1] for q in vals),Q())
    assert sum((q[2][0] for q in vals),Q())<=0<=sum((q[2][1] for q in vals),Q())

@pytest.mark.parametrize('axis',range(2))
@pytest.mark.parametrize('sites,modes',[((0,0),(0,0)),((0,1),(1,0)),((1,1),(1,1))])
def test_joint_one_sign_source_mark_derivative_value(axis,sites,modes):
    m,p,_=source(); gauss=_mark_constants(m,p)
    r0=(Q(-1,4),Q(1,4));r1=(Q(-1,5),Q(2,5))
    original=_double_mark(m,p,(r0,r1),sites,modes,
        (_exp_certified(_rat(m.field_return_gain)*r0[0],_rat(m.field_return_gain)*r0[1]),
         _exp_certified(_rat(m.field_return_gain)*r1[0],_rat(m.field_return_gain)*r1[1])),gauss)
    f,f1,f2=_full_mark_derivatives(m,p,sites,modes,(r0,r1),gauss,axis)
    assert 0<max(f[0],original[0])<=min(f[1],original[1])
    assert f1[0]<=f1[1] and f2[0]<=f2[1]

@pytest.mark.parametrize('axis',range(2))
def test_two_survivor_source_full_hessian_bounded(axis):
    m,p,_=source();gauss=_mark_constants(m,p)
    r0,r1=(Q(-1,3),Q(1,3)),(Q(-1,4),Q(1,4))
    interval=_second_pair_derivatives(m,p,0,(0,1),(1,0),True,(r0,r1),gauss,axis)
    assert interval[0]<=interval[1]
    cap=source_curvature(m,p,0,(0,1),(1,0),True,gauss,2)[axis]
    assert cap>0

@pytest.mark.parametrize('axis',range(2))
def test_independently_differentiated_high_precision_points(axis):
    # Separate mpmath expression: groups, four-site normalizer, extent, mark,
    # two correlated target exponentials and one common nuisance sign.
    assert independent_derivative_run()==6

@pytest.mark.parametrize('bad',[-1,0,1,5,6])
def test_fail_closed_invalid_source_parent_grid(bad):
    m,p,e=source()
    with pytest.raises(Refusal):certify_two_survivors_d24l(m,p,e,parent_grid=bad)

@pytest.mark.parametrize('bad',[0,3,5,9])
def test_fail_closed_invalid_curvature_grid(bad):
    m,p,e=source()
    with pytest.raises(Refusal):certify_two_survivors_d24l(m,p,e,curvature_slices=bad)

def test_fail_closed_changed_source_model():
    m,p,e=source()
    altered=replace(m,field_return_gain=0.26)
    with pytest.raises(Refusal):certify_two_survivors_d24l(altered,p,e)

def test_frozen_full_81_cell_exact_rational_certificate():
    x=stage();p=parent();f=certificate();i=json.loads((R/'D24L_INDEPENDENT_CORNER_AUDIT.json').read_text())
    assert x['parent_grid']==3 and x['parent_cell_count']==81
    assert x['exact_parent_Beta_mass']=='1' and x['number_of_first_epoch_and_next_field_terms']==10368
    assert compose(p,x)==f and check(f,p)==i
    assert f['D24L_tv_upper_display']<0.20
    assert f['other_nine_histories_unchanged']

@pytest.mark.parametrize('field,value',[('model_sha256','altered'),('mandatory_abstention',False),
 ('history_key','false'),('curvature_slices',0),('exact_parent_Beta_mass','0.99'),
 ('joint_two_response_second_order_taylor',False),('one_shared_nuisance_sign_per_epoch',False),
 ('first_and_second_group_site_extent_mixtures_complete',False),
 ('four_site_source_Gibbs_positive_normalizers',False),
 ('source_integrand_not_replaced',False)])
def test_refuse_tampered_source_history(field,value):
    bad=stage();bad[field]=value
    with pytest.raises(ValueError):compose(parent(),bad)

def test_refuse_missing_disjoint_history():
    bad=parent();bad['all_histories'].pop('0_births_2_late')
    with pytest.raises(ValueError):compose(bad,stage())

def test_refuse_incompatible_likelihood_intersection():
    bad=stage();bad['continuous_density_lower_exact']='1';bad['continuous_density_upper_exact']='2'
    with pytest.raises(ValueError):compose(parent(),bad)

def test_refuse_numerical_quantile_tamper():
    x=certificate();x['terminal_probabilities']['2']['D12_allowance_exact']='0'
    with pytest.raises(ValueError):check(x,parent())

def test_refuse_numerical_claim_promotion():
    x=certificate();x['claim']='OPERATIONAL'
    with pytest.raises(ValueError):check(x,parent())

def test_frozen_negative_scientific_boundaries():
    x=certificate();assert x['claim']=='SOFT_ONLY' and x['mandatory_abstention']
    assert x['historical_original_D9_archive_recovered'] is False
    assert x['full_joint_posterior_or_deployment_qualified'] is False
