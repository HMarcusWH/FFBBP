"""D24K source law, C2 derivative, Beta, Janossy and posterior refusal checks."""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
import json,copy
import pytest
from scripts.e7_e3g_d15_freeze import load
from scripts.e7_e3g_d24k_compose import compose
from scripts.e7_e3g_d24k_independent import check
from scripts.e7_e3g_d24k_independent_curvature import (
  analytic_curvature_cap,analytic_second_epoch_second_derivative)
from ffbbp.e7_e3g_d24k_survivor_taylor import (
   _axis_beta_moments,_curvature_cert,_field_response_limits,second_epoch_jet,
   certify_one_survivor_d24k)
from ffbbp.e7_e3g_d24k_joint_mark import (joint_marked_likelihood,
   second_epoch_joint_unimodal,_one_sign_enclosure,_at)
from ffbbp.e7_e3g_d15_survivor_bernstein import (_t1_marked_likelihood,
    _second_epoch_contribution)
from ffbbp.common import Refusal

ROOT=Path(__file__).resolve().parents[1]

def source():return load(ROOT)
def parent():return json.loads((ROOT/'evidence/e7_e3g_d24j_research/D24J_SOURCE_BOUND_CERTIFICATE.json').read_text())
def sample():
 p=ROOT/'evidence/e7_e3g_d24k_research/D24K_SURVIVOR_GRID8_TAYLOR_JOINT.json'
 if p.exists():return json.loads(p.read_text())
 raise FileNotFoundError('D24K grid8 source stage missing: no placeholder passing result')

@pytest.mark.parametrize('r',[(F(-1),F(1)),(F(-1,5),F(1,5)),(F(1,10),F(1,10))])
@pytest.mark.parametrize('site,extent',[(0,0),(0,1),(1,0),(1,1)])
def test_unimodal_source_mark_janossy_nested(r,site,extent):
 m,p,_=source()
 a=joint_marked_likelihood(m,p,r,site,extent)
 b=_t1_marked_likelihood(m,p,r,site,extent)
 assert 0<a[0]<=a[1] and b[0]<=a[0]<=a[1]<=b[1]

@pytest.mark.parametrize('zlo,zhi',[(F(1,4),F(3)),(F(2),F(5,2))])
def test_unimodal_derivative_sign_unique_max(zlo,zhi):
 # For f(z)=exp(-Kz)(C+Dz), D-K(C+Dz) decreases strictly with z.
 K=F(2,5);C=F(1,8);D=F(1,3)
 peak=F(1)/K-C/D
 assert zlo<peak<zhi
 assert D-K*(C+D*zlo)>0>D-K*(C+D*zhi)
 left=_at(K,C,D,zlo);right=_at(K,C,D,zhi);middle=_at(K,C,D,peak)
 assert middle[0]>left[1] and middle[0]>right[1]

def test_independent_curvature_encloses_source_jet_caps():
 m,p,_=source()
 for f in (0,1):
  for s in (0,1):
   for e in (0,1):
    analytic=analytic_curvature_cap(m,p,s,e,f,8)
    forward=_curvature_cert(m,p,s,e,f,8)
    # Mathematically independent full-domain derivative enclosures.
    assert 0<analytic<=forward

@pytest.mark.parametrize('r', [F(-3,4),F(-1,4),F(0),F(1,4),F(3,4)])
def test_independent_analytic_dd_enclosed_by_point_jet(r):
 m,p,_=source()
 primary=second_epoch_jet(m,p,0,0,(r,r))[2]
 secondary=analytic_second_epoch_second_derivative(m,p,0,0,(r,r))
 assert max(primary[0],secondary[0])<=min(primary[1],secondary[1])

@pytest.mark.parametrize('f,s,e',[(0,0,0),(0,1,1),(1,0,1),(1,1,0)])
def test_joint_second_field_mixture_nested(f,s,e):
 m,p,_=source()
 child=((F(1,4),F(3,4)),(F(1,5),F(4,5)))
 a=second_epoch_joint_unimodal(m,p,f,s,e,*child)
 b=_second_epoch_contribution(m,p,f,s,e,*child)
 assert 0<a[0]<=a[1] and b[0]<=a[0]<=a[1]<=b[1]

@pytest.mark.parametrize('axis,lo,hi',[(0,F(0),F(1)),(1,F(1,4),F(3,4))])
def test_conditional_Beta_exact_mean_variance(axis,lo,hi):
 m,_,_=source();b=m.group.beta_initial[axis];k=F.from_float(m.group.persistence[axis])
 mean,varcap=_axis_beta_moments(m,axis,lo,hi)
 for w in (lo,(lo+hi)/2,hi):
  a=F.from_float(b[0])+k*w;beta=F.from_float(b[1])+k*(1-w)
  expected=a/(a+beta);var=a*beta/((a+beta)**2*(a+beta+1))
  assert mean[0]<=expected<=mean[1] and 0<=var<=varcap

def test_refuse_unsupported_survivor_grid():
 m,p,e=source()
 with pytest.raises(Refusal):certify_one_survivor_d24k(m,p,e,parent_grid=3)

def test_refuse_unsupported_malformed_curvature():
 m,p,e=source()
 with pytest.raises(Refusal):_curvature_cert(m,p,0,0,0,3)

def test_refuse_nonpositive_unimodal_factor():
 with pytest.raises(Refusal):_at(F(1),F(-1),F(2),F(1))

def test_source_stage_grid8_roundtrip_and_corner_verifier():
 case=sample();o=compose(parent(),case)
 assert o['strict_improvement'] and o['mandatory_abstention']
 assert o['other_nine_histories_unchanged']
 z=check(o,parent())
 assert z['history_and_joint_D12_vertices']==4096
 assert z['tv_upper_exact']==o['D24K_tv_upper_exact']

def test_parent_source_and_beta_range_refusal():
 case=sample();case['model_sha256']='evil'
 with pytest.raises(ValueError,match='mismatch'):compose(parent(),case)

def test_refuse_premature_claim_promotion():
 case=sample();case['mandatory_abstention']=False
 with pytest.raises(ValueError,match='unqualified'):compose(parent(),case)

def test_refuse_invented_source_beta_mass():
 case=sample();case['exact_Beta_initial_probability_mass']='0.999'
 with pytest.raises(ValueError,match='source-integral'):compose(parent(),case)

def test_refuse_false_observation_mask():
 case=sample();case['source_selected_A_scheduled_missing_B_zero_then_A_zero_B_mark_025']=False
 with pytest.raises(ValueError,match='source-integral'):compose(parent(),case)

def test_refuse_invalid_history_support():
 p=parent();p['ten_histories'].pop('0_births_2_late')
 with pytest.raises(ValueError,match='inventory'):compose(p,sample())

def test_refuse_incompatible_history_intervals():
 case=sample();case['continuous_density_lower_exact']='1';case['continuous_density_upper_exact']='2'
 with pytest.raises(ValueError,match='incompatible'):compose(parent(),case)

def test_refuse_deleted_D12_numeric_allowance():
 case=sample();p=parent();cert=compose(p,case)
 cert['terminal_probabilities']['1']['D12_allowance_exact']='0'
 with pytest.raises(ValueError,match='allowance'):check(cert,p)

def test_inherited_D24J_source_hash_unchanged_against_release_manifest():
 # Verify independently content-locked prior research, not a new D9 ancestry claim.
 previous=Path('/mnt/data/D24J_work/research_runtime')
 if not previous.exists():pytest.skip('original prior source not mounted in environment')
 for name in ('e7_e3g_d15_survivor_bernstein.py','e7_e3g_d24j_pair_refinement.py',
              'e7_e3g_d24j_mixed_births.py','e7_e3g_d24j_normalized_bounds.py'):
  assert sha256((ROOT/'ffbbp'/name).read_bytes()).digest()==sha256((previous/'ffbbp'/name).read_bytes()).digest()

def test_frozen_grid16_stage_and_independent_certificate():
 root=ROOT/'evidence/e7_e3g_d24k_research'
 case=json.loads((root/'D24K_SURVIVOR_GRID16_TAYLOR_JOINT.json').read_text())
 frozen=json.loads((root/'D24K_TERMINAL_CERTIFICATE.json').read_text())
 audit=json.loads((root/'D24K_INDEPENDENT_CORNER_AUDIT.json').read_text())
 assert case['parent_grid']==16 and case['initial_Beta_cell_count']==256
 assert compose(parent(),case)==frozen
 assert check(frozen,parent())==audit
 assert frozen['D24K_tv_upper_display']<parent()['D24J_tv_upper_display']
 assert not frozen['full_joint_field_group_site_extent_posterior_certified']
