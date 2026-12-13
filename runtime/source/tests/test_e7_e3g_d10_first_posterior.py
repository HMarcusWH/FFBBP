"""D10 source-pinned q2 first epoch + transition-only posterior tests."""
import json
from pathlib import Path
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d10_first_epoch_certificate import audit_first_epoch,WORLD_COUNT
from ffbbp.e7_e3g_d10_transition_only_posterior import combine_transition_only
from ffbbp.e7_e3g_d9_product_ledger import TOTAL_SECOND_ARCS

ROOT=Path(__file__).resolve().parents[1]

def setup():
    j=json.loads((ROOT/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
    return (GaussianGroupBridgeModel.from_dict(j['model']),
            SelectedGaussianProfile.from_dict(j['profile']),
            tuple(SelectedGaussianEpoch.from_dict(x) for x in j['epochs']))

def ledgers():
    d=ROOT/'evidence'
    return (json.loads((d/'e7_e3g_d8_research/D8_FULL_SPATIAL_COVERAGE.json').read_text()),
            json.loads((d/'e7_e3g_d9_research/D9_COMPLETE_T2_FIXED_W_SUBCERTIFICATE.json').read_text()))

@pytest.fixture(scope='module')
def first():
    m,p,e=setup();return audit_first_epoch(m,p,e)

def test_all_initial_worlds_and_strata(first):
    assert first['source_first_epoch_states']==WORLD_COUNT
    assert first['first_epoch_unique_worlds']==WORLD_COUNT
    assert len(first['witnesses'])==10
    assert {x[1] for x in first['original_model_categorical_strata']}=={0,1,2}

def test_fraction_bound(first):
    assert 0<F(first['first_epoch_initial_probability_L1_error_upper_exact'])<F(1,10**12)
    assert 0<F(first['max_one_initial_probability_absolute_error_upper_exact'])<F(1,10**14)
    assert first['literal_source_binary_coefficient_mass_exactly_one'] is False
    # Exact binary-rational coefficient sums MUST NOT be silently renormalized.
    assert F(first['ideal_first_epoch_total_mass_lower_exact'])>1

def test_source_first_epoch_witnesses(first):
    for w in first['witnesses']:
        assert len(w['ideal_interval_exact'])==2
        assert F(w['ideal_interval_exact'][0])<=F(w['ideal_interval_exact'][1])
        err=max(abs(F.from_float(w['emitted'])-F(q)) for q in w['ideal_interval_exact'])
        assert err==F(w['abs_error_upper_exact'])

def test_posterior_transition_only(first):
    m,p,e=setup();d8,d9=ledgers()
    z=combine_transition_only(m,p,e,first,d8,d9)
    assert z['claim']=='SOFT_ONLY'
    assert F(z['terminal_event_posterior_transition_only_error_upper_exact'])<F(1,10**9)
    assert z['source_actual_float_Janossy_error_included'] is False
    assert z['full_source_numeric_posterior_certified'] is False
    assert z['terminal_event_posterior_transition_only_error_upper_display']>0

def test_refuses_missing_initial_coverage(first):
    m,p,e=setup();d8,d9=ledgers();x=dict(first);x['source_first_epoch_states']=1057
    with pytest.raises(Refusal):combine_transition_only(m,p,e,x,d8,d9)

def test_refuses_mixed_model(first):
    m,p,e=setup();d8,d9=ledgers();x=dict(first);x['model_sha256']='0'*64
    with pytest.raises(Refusal):combine_transition_only(m,p,e,x,d8,d9)

def test_refuses_unproven_promotion(first):
    m,p,e=setup();d8,d9=ledgers();x=dict(first);x['marked_likelihood_rounding_bounded']=True
    with pytest.raises(Refusal):combine_transition_only(m,p,e,x,d8,d9)

def test_refuses_d9_false_certificate(first):
    m,p,e=setup();d8,d9=ledgers();x=dict(d9);x['source_gaussian_mark_likelihood_and_evidence_summation_included']=True
    with pytest.raises(Refusal):combine_transition_only(m,p,e,first,d8,x)

def test_refuses_d9_short_bank(first):
    m,p,e=setup();d8,d9=ledgers();x=dict(d9);x['transition_arc_count']=TOTAL_SECOND_ARCS-1
    with pytest.raises(Refusal):combine_transition_only(m,p,e,first,d8,x)

def test_source_free_checks(first):
    import importlib.util
    s1=ROOT/'scripts/e7_e3g_d10_independent_decimal.py'
    s2=ROOT/'scripts/e7_e3g_d10_independent_algebra.py'
    for file in (s1,s2):
        spec=importlib.util.spec_from_file_location(file.stem,file)
        md=importlib.util.module_from_spec(spec);spec.loader.exec_module(md)
        assert all('ffbbp' not in str(x) for x in md.__dict__.keys())
    m,p,e=setup();d8,d9=ledgers();r=combine_transition_only(m,p,e,first,d8,d9)
    assert md.independently_rederive(r)['full_numeric_posterior_certified'] is False

def test_scenario_scope_inherited_quadrature_refusal():
    from ffbbp.e7_e3g_population_quadrature import filter_population
    from ffbbp.common import Refusal
    m,p,e=setup()
    with pytest.raises(Refusal):filter_population(m,e,p,order=2)
