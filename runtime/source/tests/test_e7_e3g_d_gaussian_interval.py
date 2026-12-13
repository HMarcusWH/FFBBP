"""Exact rational fixed-world Gaussian / selected Poisson source-float tests.
No integrated posterior or general source floating-point guarantees are implied.
"""
from fractions import Fraction as F
from pathlib import Path
import json, math
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_d_gaussian_interval import (
    pi_bracket,gaussian_density,exp_interval,fixed_world_selected_janossy_interval,outward
)
ROOT=Path(__file__).resolve().parents[1]

def inputs(order=2):
    s=json.loads((ROOT/'evidence/e7_e3g_c_count_bounds'/f'SCENARIO_JANOSSY_TWO_Q{order}.json').read_text())
    return GaussianGroupBridgeModel.from_dict(s['model']),SelectedGaussianProfile.from_dict(s['profile']),SelectedGaussianEpoch.from_dict(s['epoch'])


def worlds(m,order):
    row=transition_row(m,None,order)
    return [next(w for w,p in row if len(w[0][2])==i) for i in (0,1,2)]


def test_pi_machin_interval_and_width():
    low,hi=pi_bracket()
    assert 3<low<hi<F(22,7)
    assert hi-low<F(1,10**40)
    # an independently calculated mpmath value is a diagnostic, not the proof.
    import mpmath as mp
    with mp.workdps(80):
        approx=F(str(mp.pi))
    assert low<approx<hi

@pytest.mark.parametrize('x',[-6,-.4,0,.7,5])
def test_rational_exp_intervals_contain_high_precision_diagnostic(x):
    import mpmath as mp
    iv=exp_interval((F(str(x)),F(str(x))))
    with mp.workdps(80):
        approx=F(str(mp.exp(mp.mpf(str(x)))))
    assert iv[0]<=approx<=iv[1]
    assert iv[1]-iv[0]<F(1,10**20)

@pytest.mark.parametrize('x,mu,v',[(0,.1,.07),(.15,.2,.6),(-1,0,2.5)])
def test_exact_rational_gaussian_enclosure(x,mu,v):
    import mpmath as mp
    lo,hi=gaussian_density(x,mu,v)
    with mp.workdps(80):
        def exact_fp(y):
            r=F.from_float(float(y))
            return mp.mpf(r.numerator)/mp.mpf(r.denominator)
        X,Mu,V=map(exact_fp,(x,mu,v))
        prob=mp.exp(-(X-Mu)**2/(2*V))/mp.sqrt(2*mp.pi*V)
        approx=F(str(prob))
    # mpmath value is not a proof of enclosure; rational Machin/Taylor is.
    assert lo<approx<hi
    assert hi-lo<F(1,10**20)

@pytest.mark.parametrize('order',[2,3])
@pytest.mark.parametrize('entities',[0,1,2])
def test_source_fixed_world_janossy_absolute_error_is_a_posteriori_bounded(order,entities):
    m,p,e=inputs(order)
    w=worlds(m,order)[entities]
    x=fixed_world_selected_janossy_interval(m,p,e,w)
    assert x['claim']=='SOFT_ONLY'
    assert x['exact_real_rational_exp_gaussian_pi_interval'] is True
    assert x['source_absolute_error_upper_display']<1e-13
    assert x['initial_world_probability_or_betaincinv_error_included'] is False
    assert x['entire_integrated_T1_or_T2_posterior_numerical_error_certified'] is False
    lo,hi=F(x['ideal_fixed_world_janossy_lower_exact']),F(x['ideal_fixed_world_janossy_upper_exact'])
    got=F.from_float(x['source_janossy_binary64_float'])
    assert 0<=lo<=hi
    assert max(abs(got-lo),abs(got-hi))==F(x['source_absolute_error_upper_exact'])


def test_fixed_world_unavailable_differs_from_scheduled_missing():
    from dataclasses import replace
    from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch
    m,p,e=inputs()
    w=worlds(m,2)[1]
    missing=fixed_world_selected_janossy_interval(m,p,e,w)
    unavailable=SelectedGaussianEpoch(e.epoch,scheduled_missing_sensors=())
    a=fixed_world_selected_janossy_interval(m,p,unavailable,w)
    assert missing['source_janossy_binary64_float']!=a['source_janossy_binary64_float']


def test_pointwise_invalid_tail_refused():
    with pytest.raises(Refusal):gaussian_density(1000,0,0.1)
    with pytest.raises(Refusal):gaussian_density(0,0,0)


def test_output_strict_bound_and_truth_not_transferred():
    m,p,e=inputs();world=worlds(m,2)[2]
    r=fixed_world_selected_janossy_interval(m,p,e,world)
    assert r['decision'].startswith('ABSTAIN')
    assert not r['entire_integrated_T1_or_T2_posterior_numerical_error_certified']
