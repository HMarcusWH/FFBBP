"""D12 strict scope/negative tests for survivor-W numerical perturbation.

No physical data, oracle truth, full posterior, or continuous W bias claims.
"""
from __future__ import annotations
import copy,json
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d12_w_node_posterior import compute_node_posterior_bound,exact_mass_cap

ROOT=Path(__file__).resolve().parents[1]/'evidence'

def _load():
    p=ROOT/'e7_e3g_d11_research'
    s=json.loads((p/'D11_105DIGIT_WITNESS_INPUT.json').read_text())
    d3=json.loads((ROOT/'e7_e3g_d3_research/SOURCE_SURVIVOR_Q2.json').read_text())
    d11=json.loads((p/'D11_REPORTED_CATEGORICAL_FIXED_W_CERTIFICATE.json').read_text())
    return (GaussianGroupBridgeModel.from_dict(s['model']),
            SelectedGaussianProfile.from_dict(s['profile']),
            tuple(SelectedGaussianEpoch.from_dict(v) for v in s['epochs']),d3,d11)

def test_certified_source_scenario_nonvacuous():
    x=compute_node_posterior_bound(*_load())
    assert x['claim']=='SOFT_ONLY' and x['decision'].startswith('ABSTAIN_')
    assert x['q']==2 and x['epochs']==2 and x['two_entity_cap']==2
    assert 0<x['FOUR_reported_source_coordinate_vs_ideal_exact_Gauss_nodes_bound_display']<2e-11
    assert x['continuous_W_integral_quadrature_bias_certified'] is False
    assert x['continuous_W_posterior_or_W_means_certified'] is False
    assert x['external_measured_sensor_calibration_and_named_person_attribution'] is False
    assert x['finite_quadrature_W_node_indices_coupled_not_W_state_TV'] is True


def test_source_float_W_q2_and_survivor_grid_certified():
    m,p,ep,d3,d11=_load()
    output=compute_node_posterior_bound(m,p,ep,d3,d11)
    assert F(output['source_beta_survivor_node_error_upper_exact'])==F(1,10**15)
    assert F(output['source_beta_parent_node_error_upper_exact'])<F(7,10**17)
    assert F(output['conditional_posterior_W_node_perturbation_error_upper_exact'])>0


def test_source_mass_is_not_silently_renormalized():
    m,*_= _load()
    mass,field,extent=exact_mass_cap(m)
    assert mass>1 and field>1 and extent>1
    assert mass==field**2*extent**4
    assert mass<F(1001,1000)


def test_missing_survivor_state_refuses():
    m,p,ep,d3,d11=_load();d3=copy.deepcopy(d3);d3['details'].pop()
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_duplicate_parent_child_index_refuses():
    m,p,ep,d3,d11=_load();d3=copy.deepcopy(d3);d3['details'][0]['child_node_index']=1
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_supposed_q2_weight_bias_refuses():
    m,p,ep,d3,d11=_load();d3=copy.deepcopy(d3)
    d3['raw_source_gauss_weight_budget']['combined_mass_and_weight_only_event_error_upper_exact']='1/1000000'
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_foreign_shape_report_refuses():
    m,p,ep,d3,d11=_load();d3=copy.deepcopy(d3);d3['profile_sha256']='wrong'
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_q3_incompatible_order_refuses():
    m,p,ep,d3,d11=_load();d3=copy.deepcopy(d3);d3['order']=3
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_oracle_unqualified_D11_refuses():
    m,p,ep,d3,d11=_load();d11=copy.deepcopy(d11);d11['original_pristine_D4_reported_outputs_verified_equal']=False
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_d11_foreign_observation_refuses():
    m,p,ep,d3,d11=_load();d11=copy.deepcopy(d11);d11['observations_sha256']='0000'
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_no_d11_posterior_marginal_fabrication():
    m,p,ep,d3,d11=_load();d11=copy.deepcopy(d11)
    d11['categorical_posterior_coordinates_verified']['W_mean']={
      'source_to_ideal_fixed_W_posterior_abs_error_upper_exact':'0'}
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_d3_overstated_parent_certification_refuses():
    m,p,ep,d3,d11=_load();d3=copy.deepcopy(d3)
    d3['supports_arbitrary_continuous_parent_W']=True
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_large_error_must_refuse():
    m,p,ep,d3,d11=_load();d3=copy.deepcopy(d3)
    d3['details'][0]['source_child_quantile_absolute_error_upper_exact']='1/10000000'
    d3['max_source_survivor_quantile_error_upper_exact']='1/10000000'
    with pytest.raises(Refusal):compute_node_posterior_bound(m,p,ep,d3,d11)


def test_ideal_W_bias_not_transferred():
    result=compute_node_posterior_bound(*_load())
    assert not any(k for k,v in result.items() if 'continuous_W' in k and v is True)
    assert F(result['two_epoch_W_node_evidence_and_terminal_event_numerator_absolute_error_upper_exact'])<F(1,10**12)
