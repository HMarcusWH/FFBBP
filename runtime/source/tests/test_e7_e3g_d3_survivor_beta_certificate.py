"""Phase D3 rational incomplete-Beta and source-specific survivor-grid tests.

Tests show scoped source behavior, not exact general two-epoch posterior accuracy.
"""
import copy
import json
from fractions import Fraction as F
from pathlib import Path
import pytest
import mpmath as mp
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile
from ffbbp.e7_e3g_d3_survivor_beta_certificate import (
    rational_regularized_beta_bracket, survivor_source_quantile_audit,
    source_legendre_weight_budget, _isource_unnormalized_small_x,
    _ln_ge_one_le_two, _log_rational_bracket,
    _exp_negative_fraction_bracket, _rational_power_bracket,
)
ROOT=Path(__file__).resolve().parents[1]
SCEN=json.loads((ROOT/'evidence/e7_e3g_c_count_bounds/SCENARIO_TWO_Q3.json').read_text())

def m():return GaussianGroupBridgeModel.from_dict(SCEN['model'])
def p():return SelectedGaussianProfile.from_dict(SCEN['profile'])

@pytest.mark.parametrize('x', [F(1),F(3,2),F(2)])
def test_exact_log_bracket_10_40(x):
    low,high=_ln_ge_one_le_two(x)
    mp.mp.dps=100
    z=mp.mpf(x.numerator)/x.denominator
    true=mp.log(z)
    assert mp.mpf(low.numerator)/low.denominator<=true<=mp.mpf(high.numerator)/high.denominator

@pytest.mark.parametrize('x',[F(1,2),F(1,16),F(17,129)])
def test_negative_log_bracket(x):
    low,high=_log_rational_bracket(x)
    mp.mp.dps=100
    true=mp.log(mp.mpf(x.numerator)/x.denominator)
    assert mp.mpf(low.numerator)/low.denominator<=true<=mp.mpf(high.numerator)/high.denominator

@pytest.mark.parametrize('x',[F(-1,2),F(-11),F(-77)])
def test_exp_taylor_reduction_interval(x):
    low,high=_exp_negative_fraction_bracket(x)
    mp.mp.dps=100
    true=mp.exp(mp.mpf(x.numerator)/x.denominator)
    assert mp.mpf(low.numerator)/low.denominator<=true<=mp.mpf(high.numerator)/high.denominator

@pytest.mark.parametrize('x,a',[(F(1,2),F(5,2)),(F(1,3),F(183,40)),(F(1,4),F(11))])
def test_rational_power_enclosure(x,a):
    low,high=_rational_power_bracket(x,a)
    mp.mp.dps=110
    true=(mp.mpf(x.numerator)/x.denominator)**(mp.mpf(a.numerator)/a.denominator)
    assert mp.mpf(low.numerator)/low.denominator<=true<=mp.mpf(high.numerator)/high.denominator

@pytest.mark.parametrize('x,a,b,exact',[
    (F(1,4),F(2),F(2),F(5,32)),
    (F(1,4),F(5,2),F(2),F(23,256)),
    (F(1,2),F(2),F(2),F(1,2)),
])
def test_beta_closed_form_cases(x,a,b,exact):
    lower,upper=rational_regularized_beta_bracket(x,a,b)
    assert lower<=exact<=upper and upper-lower<F(1,10**24)

@pytest.mark.parametrize('x,a,b',[
    (F(2,5),F(17,4),F(31,4)),(F(3,4),F(23,4),F(37,4)),
    (F(1,3),F(314159,100000),F(61189,10000)),
    (F(9,20),F(45,7),F(201,20)),
])
def test_beta_nonpolynomial_fraction_series_audit(x,a,b):
    lo,hi=rational_regularized_beta_bracket(x,a,b)
    mp.mp.dps=110
    true=mp.betainc(mp.mpf(a.numerator)/a.denominator,
                    mp.mpf(b.numerator)/b.denominator,
                    0,mp.mpf(x.numerator)/x.denominator,regularized=True)
    assert mp.mpf(lo.numerator)/lo.denominator<=true<=mp.mpf(hi.numerator)/hi.denominator
    assert hi-lo<F(1,10**16)
    # Complement identity evaluated via separate certified rational intervals.
    cl,ch=rational_regularized_beta_bracket(1-x,b,a)
    assert lo+cl<=1<=hi+ch

@pytest.mark.parametrize('q,count',[ (1,2),(2,8),(3,18) ])
def test_actual_two_epoch_source_survivor_quantile_inputs_certified(q,count):
    r=survivor_source_quantile_audit(m(),p(),q,tolerance=F(1,10**15))
    assert r['order']==q and r['certified_enumerated_survivor_node_count']==count
    assert r['claim']=='SOFT_ONLY' and r['decision'].startswith('ABSTAIN')
    assert r['inherited_source_shape_and_grid_parity']
    assert F(r['max_source_survivor_quantile_error_upper_exact']) <=F(1,10**15)
    assert F(r['max_source_survivor_shape_roundoff_upper_exact']) <F(1,10**13)
    assert not r['complete_T2_q_greater_than_1_two_entity_filter_executed']
    assert not r['conditional_posterior_denominator_certified']
    for row in r['details']:
        lo=F(row['ideal_child_quantile_lower_exact'])
        hi=F(row['ideal_child_quantile_upper_exact'])
        src=F.from_float(row['source_child_quantile_float'])
        assert lo<src<hi
        assert max(src-lo,hi-src)==F(row['source_child_quantile_absolute_error_upper_exact'])
    budget=r['raw_source_gauss_weight_budget']
    if q==3:
        assert F(budget['one_coordinate_source_weight_sum_exact'])==1+F(1,2**53)
        assert F(budget['combined_mass_and_weight_only_event_error_upper_exact']) <F(2,10**15)
    else:
        assert F(budget['one_coordinate_source_weight_sum_exact'])==1

@pytest.mark.parametrize('bad',[-1,0,4,1.5,'2',None,True])
def test_unsupported_gauss_weight_orders_refuse(bad):
    with pytest.raises(Refusal):source_legendre_weight_budget(bad)

@pytest.mark.parametrize('shape',[F(9,10),F(25),F(0)])
def test_beta_shape_outside_audited_bounds_refuses(shape):
    with pytest.raises(Refusal):rational_regularized_beta_bracket(F(1,3),shape,F(2))

@pytest.mark.parametrize('x',[F(-1,100),F(101,100)])
def test_invalid_cdf_domain_refuses(x):
    with pytest.raises(Refusal):rational_regularized_beta_bracket(x,F(2),F(3))

def test_rounded_source_quantile_corruption_not_silently_certified(monkeypatch):
    import ffbbp.e7_e3g_d3_survivor_beta_certificate as d3
    monkeypatch.setattr(d3,'betaincinv', lambda *args:0.01)
    with pytest.raises(Refusal):d3.survivor_source_quantile_audit(m(),p(),2,tolerance=F(1,10**15))

def test_model_out_of_first_epoch_polynomial_scope_refuses():
    import ffbbp.e7_e3g_d3_survivor_beta_certificate as d3
    s=copy.deepcopy(SCEN);s['model']['group']['beta_initial'][0]=[2.13,2.]
    with pytest.raises(Refusal):d3.survivor_source_quantile_audit(
        GaussianGroupBridgeModel.from_dict(s['model']),p(),3)

def test_inherited_two_entity_T2_q_greater_than_one_refusal_untouched():
    from ffbbp.e7_e3g_population_quadrature import _bounded_model
    from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch
    phase_b=json.loads((ROOT/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json').read_text())
    assert GaussianGroupBridgeModel.from_dict(phase_b['model']).model_digest==m().model_digest
    epoch=tuple(SelectedGaussianEpoch.from_dict(ep) for ep in phase_b['epochs'])
    # The numerical subcertificate does not bypass this original Phase-B limit.
    with pytest.raises(Refusal, match='two-entity'):
        _bounded_model(m(),p(),epoch,3)
