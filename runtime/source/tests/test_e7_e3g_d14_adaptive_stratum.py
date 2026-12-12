"""D14 source-pinned partial-history integration tests, no posterior promotion."""
import json
from pathlib import Path
from fractions import Fraction as Q
from dataclasses import replace
import pytest

from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d14_adaptive_stratum import (
 source_pinned_one_birth_extinct_interval,source_pinned_adaptive_stratum,
 _cell_weight_mass,_ideal_q2_stratum,_pre_constants,_validate,
)
from ffbbp.e7_e3g_d_quantile_temporal import _half_integer_beta_cdf_polynomial
from ffbbp.e7_e3g_d11_mark_catalog import PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256

ROOT=Path(__file__).resolve().parent.parent

@pytest.fixture(scope='module')
def frozen():
 s=json.loads((ROOT/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 m=GaussianGroupBridgeModel.from_dict(s['model']);p=SelectedGaussianProfile.from_dict(s['profile'])
 ep=tuple(SelectedGaussianEpoch.from_dict(e) for e in s['epochs'])
 return m,p,ep

def test_original_model_profile_observation_pins(frozen):
 m,p,e=frozen
 from ffbbp.common import digest
 assert (m.model_digest,digest(p.to_dict()),digest([x.to_dict() for x in e])) == (PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256,PINNED_OBSERVATIONS_SHA256)
 _validate(m,p,e)

def test_exact_polynomial_beta_partition_mass(frozen):
 m,_,_=frozen
 for a,b in m.group.beta_initial:
  poly=_half_integer_beta_cdf_polynomial(a,b)
  for n in (1,2,4,8):
   mass=sum((_cell_weight_mass(poly,Q(i,n),Q(i+1,n)) for i in range(n)),Q(0))
   assert mass==1

def test_nonvacuous_enclosure_and_error_scope(frozen):
 m,p,e=frozen
 x=source_pinned_one_birth_extinct_interval(m,p,e,den=2)
 assert Q(0)<Q(x['continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_lower_exact'])
 assert x['decision']=='ABSTAIN_PARTIAL_HISTORY_ONLY'
 assert x['continuous_vs_ideal_q2_one_history_absolute_error_upper_display']>0
 assert x['complete_evidence_density_lower_from_this_stratum_exact']==x['continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_lower_exact']
 assert x['full_finite_q2_quadrature_bias_certified'] is False
 assert x['posterior_claim_allowed'] is False

def test_adaptive_refinement_and_two_disjoint_evidence_histories(frozen):
 m,p,e=frozen
 low=source_pinned_adaptive_stratum(m,p,e,4)
 high=source_pinned_adaptive_stratum(m,p,e,16)
 def L(x):return Q(x['continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_lower_exact'])
 def H(x):return Q(x['continuous_W_two_epoch_exactly_one_first_birth_then_extinct_no_second_birth_density_upper_exact'])
 assert L(low)<=L(high)<=H(high)<=H(low)
 assert Q(high['exact_beta_probability_partition_sum'])==1
 assert high['certified_final_leaf_count']==16
 assert Q(high['improved_global_evidence_lower_from_TWO_DISJOINT_HISTORIES_exact']) ==Q(high['inherited_independent_zero_birth_evidence_floor_exact'])+L(high)
 assert Q(high['continuous_vs_ideal_q2_one_history_absolute_error_upper_exact'])<Q(1,10**4)
 assert high['full_continuous_W_vs_q2_bias_certified'] is False
 assert high['complete_evidence_error_or_conditional_posterior_certified'] is False

def test_reject_nonexact_budget(frozen):
 m,p,e=frozen
 for budget in (0,3,12,513,-4,4.0,True):
  with pytest.raises(Refusal):source_pinned_adaptive_stratum(m,p,e,budget)
 for den in (0,3,128,True):
  with pytest.raises(Refusal):source_pinned_one_birth_extinct_interval(m,p,e,den)

def test_reject_wrong_epoch_profile_model(frozen):
 m,p,e=frozen
 with pytest.raises(Refusal):source_pinned_adaptive_stratum(m,p,(e[1],e[0]),1)
 with pytest.raises(Refusal):source_pinned_adaptive_stratum(m,p,e[:1],1)
 p2=SelectedGaussianProfile.from_dict({**p.to_dict(),'shared_state_probability':.5})
 with pytest.raises(Refusal):source_pinned_adaptive_stratum(m,p2,e,1)
 from dataclasses import replace
 m2=replace(m,field_return_gain=.2)
 with pytest.raises(Refusal):source_pinned_adaptive_stratum(m2,p,e,1)

def test_no_arbitrary_reality_oracle_inputs(frozen):
 m,p,e=frozen
 with pytest.raises(TypeError):source_pinned_adaptive_stratum(m,p,e,1,physical_ground_truth=True)
 with pytest.raises(TypeError):source_pinned_one_birth_extinct_interval(m,p,e,2,detector_threshold=0.8)
