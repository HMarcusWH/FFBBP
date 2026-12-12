"""D13 scoped mathematical coupling and strict non-promotion checks."""
from __future__ import annotations
import copy,json
from pathlib import Path
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d13_continuous_w_bias import continuous_w_marked_bias_bound
from ffbbp.e7_e3g_d_quantile_temporal import transport_radius_upper
from ffbbp.e7_e3g_d2_population_moments import certified_first_two_epoch_moments

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'evidence/e7_e3g_d13_research'

def src():
    o=json.loads((ROOT/'evidence/e7_e3g_d11_research/D11_105DIGIT_WITNESS_INPUT.json').read_text())
    return o

def objects(o=None):
    o=src() if o is None else o
    return (GaussianGroupBridgeModel.from_dict(o['model']),
      SelectedGaussianProfile.from_dict(o['profile']),
      tuple(SelectedGaussianEpoch.from_dict(ep) for ep in o['epochs']))

@pytest.mark.parametrize('q', [1,2,3])
def test_frozen_mathematical_scope(q):
    m,p,ep=objects();r=continuous_w_marked_bias_bound(m,p,ep,q)
    frozen=json.loads((DATA/f'D13_IDEAL_T2_MARKED_Q{q}.json').read_text())
    assert r==frozen
    assert r['claim']=='SOFT_ONLY' and r['decision'].startswith('ABSTAIN')
    assert r['source_reported_posterior_vs_continuous_W_certified'] is False
    assert r['W_coordinate_probability_TV_bound'] is False
    assert r['posterior_error_bound_has_usable_denominator_margin'] is False
    assert r['conditional_categorical_posterior_bias_upper_exact'] is None
    assert r['finite_quadrature_not_source_rounded_output'] is True


def test_strict_q_order_and_pointwise_difference():
    rec=[]
    for q in (1,2,3):rec.append(json.loads((DATA/f'D13_IDEAL_T2_MARKED_Q{q}.json').read_text()))
    raw=[F(v['raw_T2_marked_evidence_and_any_terminal_categorical_numerator_ideal_q_bias_upper_exact']) for v in rec]
    assert raw[0]>raw[1]>raw[2]>0
    assert rec[0]['nontrivial_beyond_simple_density_range'] is False
    assert rec[1]['nontrivial_beyond_simple_density_range'] is True
    assert rec[2]['nontrivial_beyond_simple_density_range'] is True
    assert rec[0]['best_T2_marked_evidence_or_numerator_ideal_q_bias_upper_exact']==rec[0]['trivial_nonnegative_density_upper_exact']
    assert F(rec[1]['best_T2_marked_evidence_or_numerator_ideal_q_bias_upper_exact']) > F(rec[1]['positive_exact_real_observation_evidence_lower_exact'])


def test_rational_square_root_transport():
    r=transport_radius_upper(2)
    assert r*r>F(1,12) and (r-F(1,10**45))**2<F(1,12)
    assert transport_radius_upper(1)==F(1,2)
    assert transport_radius_upper(3)==F(2,9)


def test_moment_authority_locked():
    m,p,ep=objects();mom=certified_first_two_epoch_moments(m,p)
    disk=json.loads((ROOT/'evidence/e7_e3g_d2_research/MOMENTS_B016_B017_TWO_EPOCH.json').read_text())
    assert F(mom['E_N1_upper_exact'])==F(disk['E_N1_upper_exact'])
    assert F(mom['E_N2_upper_exact'])==F(disk['E_N2_upper_exact'])
    assert mom['all_legal_first_epoch_states_considered']

@pytest.mark.parametrize('badq',[0,4,2.0,True,None,-1])
def test_bad_quadrature_refused(badq):
    with pytest.raises(Refusal):continuous_w_marked_bias_bound(*objects(),badq)


def test_wrong_model_refused():
    o=src();o['model']['field_return_gain']=0.26
    with pytest.raises(Refusal):continuous_w_marked_bias_bound(*objects(o),2)


def test_wrong_profile_refused():
    o=src();o['profile']['shared_state_probability']=0.11
    with pytest.raises(Refusal):continuous_w_marked_bias_bound(*objects(o),2)


def test_wrong_observation_refused():
    o=src()
    # Mutate a real source semantic value without changing the schema.
    o['epochs'][1]['epoch']['opportunities'][0]['event_time']+=0.001
    with pytest.raises(Refusal):continuous_w_marked_bias_bound(*objects(o),2)


def test_wrong_horizon_refused():
    m,p,ep=objects()
    with pytest.raises(Refusal):continuous_w_marked_bias_bound(m,p,ep[:1],2)


def test_bad_untyped_inputs_refused():
    m,p,ep=objects()
    with pytest.raises(Refusal):continuous_w_marked_bias_bound('model',p,ep,2)
    with pytest.raises(Refusal):continuous_w_marked_bias_bound(m,'profile',ep,2)
    with pytest.raises(Refusal):continuous_w_marked_bias_bound(m,p,list(ep),2)


def test_independent_fraction_agreement_and_frozen_flags():
    a=json.loads((DATA/'D13_INDEPENDENT_FRACTION.json').read_text())
    assert a['independent_D13_module_imported'] is False
    for q in (1,2,3):
        frozen=json.loads((DATA/f'D13_IDEAL_T2_MARKED_Q{q}.json').read_text())
        b=a['orders'][str(q)]
        assert F(frozen['raw_T2_marked_evidence_and_any_terminal_categorical_numerator_ideal_q_bias_upper_exact'])==F(b['raw_exact'])
        assert F(frozen['best_T2_marked_evidence_or_numerator_ideal_q_bias_upper_exact'])==F(b['best_exact'])
        assert not b['posterior_margin']
    assert a['continuous_W_posterior_error_certified'] is False


def test_no_laundered_q3_exec_or_physical_claim():
    q3=json.loads((DATA/'D13_IDEAL_T2_MARKED_Q3.json').read_text())
    assert q3['order']==3 and not q3['production_privacy_or_hard_classification_allowed']
    assert not q3['external_sensor_calibration_or_causal_identification']
    assert q3['ideal_Beta_quantiles_and_exact_real_source_coefficients']
    assert q3['finite_quadrature_not_source_rounded_output']
