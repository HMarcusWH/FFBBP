"""Source-law Phase D exact arithmetic / mathematical contract checks.
Passing tests are NOT operational sensor, posterior or full numeric certificates.
"""
import copy
import json
import math
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile
from ffbbp.e7_e3g_population_quadrature import beta_quantiles, unit_gauss
from ffbbp.e7_e3g_d_quantile_temporal import (
    _cdf_at_y, _half_integer_beta_cdf_polynomial, _sqrt_bounds,
    ideal_gauss_node_interval, exact_inverse_beta_bracket,
    first_epoch_source_quantile_audit, ideal_two_epoch_coarsened_TV_bound,
    transport_radius_upper, WEIGHTS
)
ROOT=Path(__file__).resolve().parents[1]
SCEN=json.loads((ROOT/'evidence/e7_e3g_c_count_bounds/SCENARIO_TWO_Q3.json').read_text())

def model():return GaussianGroupBridgeModel.from_dict(SCEN['model'])
def profile():return SelectedGaussianProfile.from_dict(SCEN['profile'])
def sch():return ({'A':'SCHEDULED','B':'SCHEDULED'},)*2

@pytest.mark.parametrize('f',[F(3), F(1,3),F(3,5),F(1,2),F(100,37)])
def test_exact_sqrt_brackets(f):
    lo,hi=_sqrt_bounds(f,28)
    assert lo*lo<=f<=hi*hi
    assert hi-lo==F(1,10**28)


def test_exact_beta_polynomials_identity():
    for a,b,expected in [(2.,2., F(5,32)),(2.5,2.,F(23,256))]:
        # y=1/2 and x=y^2=1/4.
        assert _cdf_at_y(F(1,2),_half_integer_beta_cdf_polynomial(a,b))==expected
    assert _cdf_at_y(F(0),_half_integer_beta_cdf_polynomial(2.5,2.))==0
    assert _cdf_at_y(F(1),_half_integer_beta_cdf_polynomial(2.5,2.))==1

@pytest.mark.parametrize('q',[1,2,3])
def test_weight_and_node_interval_structure(q):
    assert sum(WEIGHTS[q])==1
    assert all(w>0 for w in WEIGHTS[q])
    cumulative=F(0)
    for i,w in enumerate(WEIGHTS[q]):
        lo,hi=ideal_gauss_node_interval(q,i)
        assert 0<lo<=hi<1
        assert cumulative<lo and hi<cumulative+w
        cumulative+=w
        # independently confirm actual source probability coordinate lies very near ideal bracket
        x=F.from_float(unit_gauss(q)[0][i]);assert max(abs(x-lo),abs(x-hi))<F(1,10**12)


def test_tighter_transport_radius_than_phase_c_weight_upper():
    assert transport_radius_upper(1)==F(1,2)
    assert transport_radius_upper(3)==F(2,9)
    assert transport_radius_upper(2)>F(288675,10**6)
    assert transport_radius_upper(2)<F(289,1000)
    assert all(transport_radius_upper(q)<max(WEIGHTS[q]) for q in (1,2,3))

@pytest.mark.parametrize('q',[1,2,3])
def test_rational_inverse_cdf_certifies_source_float_initial_shapes(q):
    m,p=model(),profile()
    report=first_epoch_source_quantile_audit(m,p,q)
    assert report['node_count']==2*q
    assert report['actual_binary64_inverse_beta_at_these_T1_inputs_a_posteriori_bounded']
    assert not report['generic_survivor_shapes_or_entire_source_numeric_likelihood_certified']
    assert F(report['max_source_quantile_absolute_error_upper_exact'])<F(1,10**12)
    direct=beta_quantiles(m,None,0,q)
    # Cross-check quantiles the actual Phase B transition_row puts on the W grid.
    coord0={x[0][0] for x in direct};coord1={x[0][1] for x in direct}
    assert coord0=={z['source_scipy_quantile_float'] for z in report['details'] if z['coordinate']==0}
    assert coord1=={z['source_scipy_quantile_float'] for z in report['details'] if z['coordinate']==1}
    for row in report['details']:
        lo,hi=F(row['ideal_beta_quantile_lower_exact']),F(row['ideal_beta_quantile_upper_exact'])
        src=F.from_float(row['source_scipy_quantile_float'])
        assert lo <= hi
        assert max(abs(src-lo),abs(src-hi))==F(row['source_quantile_absolute_error_upper_exact'])
        assert F(row['source_probability_node_error_upper_exact'])<F(1,10**12)
        assert F(row['source_weight_error_exact'])<F(1,10**12)

@pytest.mark.parametrize('q',[1,2,3])
def test_two_epoch_TV_binding_frozen_actual_B017_initial_shapes(q):
    r=ideal_two_epoch_coarsened_TV_bound(model(),profile(),q,sch())
    assert r['epochs']==2 and r['claim']=='SOFT_ONLY'
    assert r['survivor_mean_transport_ratios_exact']==['9/13','16/25']
    assert r['decision'].startswith('ABSTAIN')
    assert not r['source_binary64_floating_and_full_mark_Janossy_error_certified']
    assert not r['T2_q_higher_order_two_entity_filter_executable']
    assert not r['T2_posterior_denominator_and_operational_group_detection_qualified']
    if q==3:
        assert F(r['legendre_transport_radius_upper_fraction'])==F(2,9)
        assert F(r['joint_T2_total_variation_upper_exact'])<F(803,1000)
        assert F(r['joint_T2_total_variation_upper_exact'])>F(802,1000)
        assert r['is_nonvacuous']
    else:
        assert F(r['joint_T2_total_variation_upper_exact'])==1
        assert not r['is_nonvacuous']


def test_null_observation_scheduling_is_distinct_from_missing():
    m,p=model(),profile()
    allpresent=ideal_two_epoch_coarsened_TV_bound(m,p,3,sch())
    absent={'A':'UNAVAILABLE','B':'UNAVAILABLE'}
    no_sensors=ideal_two_epoch_coarsened_TV_bound(m,p,3,(absent,absent))
    assert F(no_sensors['joint_T2_total_variation_upper_exact'])<F(allpresent['joint_T2_total_variation_upper_exact'])
    assert not no_sensors['source_binary64_floating_and_full_mark_Janossy_error_certified']

@pytest.mark.parametrize('bad',[True,0,4,1.5,None,'3',-2])
def test_orders_fail_closed(bad):
    with pytest.raises(Refusal):first_epoch_source_quantile_audit(model(),profile(),bad)
    with pytest.raises(Refusal):ideal_two_epoch_coarsened_TV_bound(model(),profile(),bad,sch())

@pytest.mark.parametrize('bad',[
    [], ({'A':'SCHEDULED','B':'SCHEDULED'},),
    ({'A':'SCHEDULED'},{'A':'SCHEDULED','B':'SCHEDULED'}),
    ({'A':'SCHEDULED','B':'MISSING'}, {'A':'SCHEDULED','B':'SCHEDULED'}),
    ({'A':True,'B':'SCHEDULED'}, {'A':'SCHEDULED','B':'SCHEDULED'})
])
def test_temporal_schedule_refuses_inconsistent_or_invalid(bad):
    with pytest.raises(Refusal):ideal_two_epoch_coarsened_TV_bound(model(),profile(),3,bad)


def test_unsupported_non_polynomial_beta_birth_refuses_numerical_certificate():
    s=copy.deepcopy(SCEN);s['model']['group']['beta_initial'][0]=[2.13,2.]
    m=GaussianGroupBridgeModel.from_dict(s['model'])
    with pytest.raises(Refusal):first_epoch_source_quantile_audit(m,profile(),3)
    # Temporal ideal source TV lemma does NOT rely on polynomial Beta shape.
    r=ideal_two_epoch_coarsened_TV_bound(m,profile(),3,sch())
    assert r['claim']=='SOFT_ONLY'


def test_survivor_mean_transport_constant_exact_B017():
    m=model().group
    for j,(a,b) in enumerate(m.beta_initial):
        k=m.persistence[j]
        for w,v in ((0.12,0.84),(0.0,1.0),(0.25,0.3)):
            s1=(a+k*w)/(a+b+k); s2=(a+k*v)/(a+b+k)
            assert math.isclose(abs(s1-s2),k/(a+b+k)*abs(w-v),abs_tol=2e-15)


def test_no_source_parent_semantics_weakened_by_delta():
    # We deliberately do NOT patch Phase B _bounded_model/transition_row.
    from ffbbp.e7_e3g_population_quadrature import _bounded_model
    from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch
    # original cap is visibly retained in implementation and refuses T2 q3 two-entity
    assert _bounded_model.__module__=='ffbbp.e7_e3g_population_quadrature'
    import inspect
    assert "b.max_live==2 and order!=1" in inspect.getsource(_bounded_model)
