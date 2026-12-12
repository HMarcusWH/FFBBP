"""D15 source-pinned one-survivor complete-history tests and refusal tests."""
import json
from pathlib import Path
from fractions import Fraction as Q
from dataclasses import replace
import pytest
from ffbbp.common import Refusal,digest
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch,selected_epoch_likelihood
from ffbbp.e7_e3g_d15_survivor_bernstein import (
 certified_one_survivor,_bernstein_polynomial,_poly_parent_beta_integral,
 _axis_joint_mass,_t1_marked_likelihood,_survival_no_birth,_rational_sqrt_upper,
)
from ffbbp.e7_e3g_d_quantile_temporal import _half_integer_beta_cdf_polynomial
from ffbbp.e7_e3g_d11_mark_catalog import PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256
ROOT=Path(__file__).resolve().parent.parent

@pytest.fixture(scope='module')
def fixture():
 a=json.loads((ROOT/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 return (GaussianGroupBridgeModel.from_dict(a['model']),SelectedGaussianProfile.from_dict(a['profile']),
 tuple(SelectedGaussianEpoch.from_dict(v) for v in a['epochs']))

def test_frozen_lineage_and_positive_survivor_pop(fixture):
 m,p,ep=fixture
 assert (m.model_digest,digest(p.to_dict()),digest([v.to_dict() for v in ep]))==(PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256)
 for a in _survival_no_birth(m):assert Q(0)<a[0]<=a[1]<1

def test_positive_exact_Beta_binomial_polynomials_and_Vandermonde(fixture):
 m,_,_=fixture
 for j in (0,1):
  for n in (1,2,3,4):
   family=[_bernstein_polynomial(*m.group.beta_initial[j],m.group.persistence[j],n,k) for k in range(n+1)]
   for w in (Q(0),Q(1,5),Q(1,2),Q(4,5),Q(1)):
    values=[sum((x*w**z for z,x in enumerate(poly)),Q(0)) for poly in family]
    assert min(values)>=0 and sum(values,Q(0))==1

def test_parent_exact_truncated_Beta_binomial_joint_mass(fixture):
 m,_,_=fixture
 for j in (0,1):
  shape=_half_integer_beta_cdf_polynomial(*m.group.beta_initial[j])
  for den in (1,2,4):
   total=Q(0)
   for t in range(den):
    y0,y1=Q(t,den),Q(t+1,den)
    masses,prior=_axis_joint_mass(m,j,y0,y1,3)
    assert prior>0 and sum(masses,Q(0))==prior
    assert masses[0]>0 and masses[-1]>0
    total+=prior
   assert total==1

def test_explicit_integral_matches_parent_Beta_prior(fixture):
 m,_,_=fixture
 for j in (0,1):
  shape=_half_integer_beta_cdf_polynomial(*m.group.beta_initial[j])
  assert _poly_parent_beta_integral((Q(1),),shape,Q(0),Q(1))==1
  assert _poly_parent_beta_integral((Q(0),Q(1)),shape,Q(0),Q(1))==Q(m.group.beta_initial[j][0])/Q(sum(m.group.beta_initial[j]))

def test_survivor_one_mark_likelihood_matches_real_source_to_float_tolerance(fixture):
 m,p,ep=fixture
 for field in (0,1):
  for site in (0,1):
   for extent in (0,1):
    w=(.25,.75)
    r=sum(Q.from_float(a)*Q.from_float(v) for a,v in zip(m.group.base.field_values[field],w))
    iv=_t1_marked_likelihood(m,p,(r,r),site,extent)
    world=((field,1,((0,site,w),),((0,),)),((0,extent),))
    source=selected_epoch_likelihood(m,world,ep[1],p,'A')
    assert abs(source-float((iv[0]+iv[1])/2))<1e-13
    assert 0<iv[0]<iv[1]

def test_survivor_complete_partial_history_enclosure_and_abstention(fixture):
 m,p,ep=fixture
 v=certified_one_survivor(m,p,ep,parent_grid=1,bernstein_degree=1)
 lo,hi=Q(v['continuous_W_survivor_stratum_density_lower_exact']),Q(v['continuous_W_survivor_stratum_density_upper_exact'])
 assert Q(0)<lo<hi<Q(1,10)
 assert v['survivor_beta_shapes_nonpolynomial_covered_by_exact_conditional_Beta_binomial_moments']
 assert v['full_continuous_W_posterior_or_full_quadrature_bias_certified'] is False
 assert v['source_binary64_or_physical_calibration_certified'] is False
 assert v['mandatory_abstention'] and v['claim']=='SOFT_ONLY' and v['decision'].startswith('ABSTAIN')
 assert Q(v['full_evidence_lower_from_three_disjoint_histories_exact'])==lo+Q(v['inherited_zero_birth_evidence_lower_exact'])+Q(v['D14_disjoint_extinct_history_lower_at_16_leaves_exact'])
 assert Q(v['Bernstein_conditional_joint_mass_per_axis_exact'][0])==1

def test_tighter_parent_grid_uses_positive_support_and_monotone_enclosure(fixture):
 m,p,ep=fixture
 v1=certified_one_survivor(m,p,ep,parent_grid=1,bernstein_degree=1)
 v2=certified_one_survivor(m,p,ep,parent_grid=2,bernstein_degree=1)
 assert Q(v1['continuous_W_survivor_stratum_density_lower_exact'])<=Q(v2['continuous_W_survivor_stratum_density_lower_exact'])
 assert Q(v2['continuous_W_survivor_stratum_density_upper_exact'])<=Q(v1['continuous_W_survivor_stratum_density_upper_exact'])
 assert v2['full_evidence_lower_from_three_disjoint_histories_display']>v1['full_evidence_lower_from_three_disjoint_histories_display']

def test_source_has_exact_unconditional_binomial_coupling_bound():
 # Jensen bound E|X-K/n|<=sqrt(E(X(1-X))/n)<=1/(2sqrt n),
 # rigorously bracketed by integer-arithmetic sqrt, never math.sqrt.
 for n in (1,2,4,9,16):
  s=_rational_sqrt_upper(Q(1,n))/2
  assert s*s>=Q(1,4*n)
  assert s>0

def test_refuse_wrong_budget_types_or_values(fixture):
 m,p,ep=fixture
 for v in (0,3,5,9,True,2.,-1):
  with pytest.raises(Refusal):certified_one_survivor(m,p,ep,parent_grid=v)
 for v in (0,3,5,17,True,2.,-1):
  with pytest.raises(Refusal):certified_one_survivor(m,p,ep,bernstein_degree=v)

def test_refuse_altered_model_profile_or_observations(fixture):
 m,p,ep=fixture
 with pytest.raises(Refusal):certified_one_survivor(replace(m,field_return_gain=.31),p,ep)
 altered=SelectedGaussianProfile.from_dict({**p.to_dict(),'shared_state_probability':.61})
 with pytest.raises(Refusal):certified_one_survivor(m,altered,ep)
 with pytest.raises(Refusal):certified_one_survivor(m,p,ep[::-1])
 with pytest.raises(Refusal):certified_one_survivor(m,p,ep[:1])

def test_unsupported_oracle_and_posterior_promotion_refused(fixture):
 m,p,ep=fixture
 with pytest.raises(TypeError):certified_one_survivor(m,p,ep,physical_entity_identity='oracle')
 with pytest.raises(TypeError):certified_one_survivor(m,p,ep,allow_production=True)

def test_conditional_Beta_moment_tail_enclosure_tightens_supported_history(fixture):
 m,p,ep=fixture
 a=certified_one_survivor(m,p,ep,parent_grid=2,bernstein_degree=1)
 b=certified_one_survivor(m,p,ep,parent_grid=2,bernstein_degree=1,moment_radius=Q(1,3))
 assert Q(b['continuous_W_survivor_stratum_density_lower_exact'])>=Q(a['continuous_W_survivor_stratum_density_lower_exact'])
 assert Q(b['continuous_W_survivor_stratum_density_upper_exact'])<=Q(a['continuous_W_survivor_stratum_density_upper_exact'])
 assert Q(b['conditional_Beta_Chebyshev_budget']['smallest_certified_child_inner_probability_exact'])>0
 assert b['full_continuous_W_posterior_or_full_quadrature_bias_certified'] is False

def test_source_free_high_precision_parent_child_moment_witnesses(fixture):
 import decimal
 from ffbbp.e7_e3g_d15_survivor_bernstein import _axis_joint_mass
 m,p,ep=fixture
 path=ROOT/'evidence/e7_e3g_d15_research/D15_INDEPENDENT_BETA_MOMENTS.json'
 if not path.is_file(): pytest.skip('freeze independent numerical witness absent until evidence generated')
 data=json.loads(path.read_text())
 assert data['schema']=='FFBBP_D15_SOURCE_FREE_PARENT_CHILD_BETA_MOMENT_NUMERICAL_DIAGNOSTIC_V1'
 assert data['exact_rational_certificate_from_this_diagnostic'] is False
 for case in data['source_free_integrals']:
  a=Q(decimal.Decimal(case['y0']));b=Q(decimal.Decimal(case['y1']))
  # supported exact source partitions only: y=0,1/2,1
  assert a in (0,Q(1,2)) and b in (Q(1,2),1)
  masses,_=_axis_joint_mass(m,case['axis'],a,b,case['degree'])
  numeric=Q(decimal.Decimal(case['numeric_joint_beta_binomial_moment']))
  assert abs(numeric-masses[case['index']])<Q(1,10**65)

def test_refuse_unapproved_Beta_moment_radius(fixture):
 m,p,ep=fixture
 for radius in (Q(0),Q(1,5),Q(1,2),.333333333333,True):
  with pytest.raises(Refusal):certified_one_survivor(m,p,ep,parent_grid=1,bernstein_degree=1,moment_radius=radius)
