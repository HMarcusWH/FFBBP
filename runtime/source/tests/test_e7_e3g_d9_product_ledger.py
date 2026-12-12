"""D9 research checks: source-emitted-factor arithmetic only, no posterior promotion."""
from pathlib import Path
import json
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch,SelectedGaussianProfile
from ffbbp.e7_e3g_d9_product_ledger import (
    GAMMA6,U,MIN_FACTOR,frac,audit_span,merge,_source_group_map,SCHEMA)

ROOT=Path(__file__).resolve().parents[1]

def source():
    x=json.loads((ROOT/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
    return (GaussianGroupBridgeModel.from_dict(x['model']),
            SelectedGaussianProfile.from_dict(x['profile']),
            tuple(SelectedGaussianEpoch.from_dict(y) for y in x['epochs']))


def test_binary_gamma6_exact():
    assert U==F(1,2**53)
    assert GAMMA6==F(3,4503599627370493)
    assert F(0)<GAMMA6<F(1,10**14)

def test_source_first_parent_scope():
    m,p,e=source();a=audit_span(m,p,e,0,1)
    assert a['arcs_checked']==1058 and a['expected_legal_arcs']==1058
    assert F(a['max_relative_source_vs_exact_product'])<=GAMMA6
    assert len(a['arithmetic_witnesses'])==4
    assert F(a['min_source_factor_exact'])>=MIN_FACTOR
    assert a['complete_evidence_and_posterior_accumulation_covered'] is False


def test_surviving_parent_scope():
    m,p,e=source();a=audit_span(m,p,e,512,513)
    assert a['arcs_checked']>100 and a['all_arc_product_rounding_bound_at_emitted_factors'] is True


def test_shard_merge_missing_or_untruth_raises():
    m,p,e=source();a=audit_span(m,p,e,0,1)
    with pytest.raises(Refusal):merge([a],m,p,e)
    b=dict(a);b['complete_evidence_and_posterior_accumulation_covered']=True
    with pytest.raises(Refusal):merge([b],m,p,e)


def test_silent_event_collision_refused():
    class M:
        def group_kernel(self,old,ids):
            return (('STAY',((0,),),.5),('MERGE',((0,),),.5))
    with pytest.raises(Refusal):_source_group_map(M(),None,(0,))

@pytest.mark.parametrize('wrong',[0.0,-1.0,float('nan'),float('inf')])
def test_scalar_refusal(wrong):
    with pytest.raises(Refusal):frac(wrong)


def test_witnesses_exactly_reproduce_at_emitted_factors():
    m,p,e=source();a=audit_span(m,p,e,0,1)
    for w in a['arithmetic_witnesses']:
        product=F(1)
        for x in w['emitted_factors_binary64']:product*=F.from_float(x)
        assert product==F(w['exact_factor_product'])
        assert abs(F.from_float(w['source_binary64'])-product)==F(w['source_absolute_error'])


def test_d9_has_no_new_authority():
    m,p,e=source();z=audit_span(m,p,e,0,1)
    for flag in ('floating_w_quantile_perturbation_covered',
        'underlying_population_group_spatial_likelihood_transcendental_errors_covered',
        'marked_two_epoch_gaussian_poisson_likelihood_covered',
        'complete_evidence_and_posterior_accumulation_covered',
        'continuous_W_integration_bias_covered'):
        assert z[flag] is False


def test_conditional_composition_exact_rational_and_no_promotion():
    from ffbbp.e7_e3g_d9_component_composition import combine
    d=ROOT/'evidence';d6=json.loads((d/'e7_e3g_d6_research/D6_ALL_STRUCTURAL_GRID_Q2.json').read_text())
    d8=json.loads((d/'e7_e3g_d8_research/D8_FULL_SPATIAL_COVERAGE.json').read_text())
    full=d/'e7_e3g_d9_research/D9_COMPLETE_EMITTED_FACTOR_PRODUCT_LEDGER.json'
    if not full.exists():pytest.skip('full D9 stage not frozen before tests')
    d9=json.loads(full.read_text());x=combine(d6,d8,d9)
    assert x['transition_arc_count']==1153156
    assert F(x['total_T2_row_L1_at_emitted_W_upper_exact'])<F(1,10**12)
    assert x['source_gaussian_mark_likelihood_and_evidence_summation_included'] is False
    bad=dict(d9);bad['all_gaussian_poisson_mark_likelihood_error_included']=True
    with pytest.raises(Refusal):combine(d6,d8,bad)


def test_composition_refuses_mixed_evidence():
    from ffbbp.e7_e3g_d9_component_composition import combine
    d=ROOT/'evidence';d6=json.loads((d/'e7_e3g_d6_research/D6_ALL_STRUCTURAL_GRID_Q2.json').read_text())
    d8=json.loads((d/'e7_e3g_d8_research/D8_FULL_SPATIAL_COVERAGE.json').read_text())
    full=d/'e7_e3g_d9_research/D9_COMPLETE_EMITTED_FACTOR_PRODUCT_LEDGER.json'
    if not full.exists():pytest.skip('full D9 stage not frozen before tests')
    d9=json.loads(full.read_text());bad=dict(d8);bad['observations_sha256']='0'*64
    with pytest.raises(Refusal):combine(d6,bad,d9)
