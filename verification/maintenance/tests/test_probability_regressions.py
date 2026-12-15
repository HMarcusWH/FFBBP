"""Numerical counterexamples and exact small-instance controls."""
import math
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import random

import pytest

from ffbbp.certificates import prior_pruning_tv, finite_kernel_path_tv
from ffbbp.common import NumericInconclusive
from ffbbp.u07_operator_laws import OperatorFactor, student_log_interval
from ffbbp.u07_count_laws import cox_count_moments, logpmf, logpmf_relative_zero, log_count_interval


@pytest.mark.parametrize('sign', (1,-1))
def test_selected_cauchy_interval(sign):
    a=1e154
    lo, hi, left, right=(a, 2*a, a, None) if sign>0 else (-2*a, -a, None, -a)
    f=OperatorFactor("tail",0,(0.,),((0.,),),event="INTERVAL",reading=None,df=1.,
                     lower=lo, upper=hi, selected_lower=left, selected_upper=right)
    exact=1-math.atan(1/(2*a))/math.atan(1/a)
    assert math.isclose(math.exp(f.log_likelihood((0.,))),exact,rel_tol=1e-12)


def test_one_sided_cauchy_tail_at_largest_scale():
    a=1e300
    exact=math.atan(1/a)/math.pi
    assert math.isclose(math.exp(student_log_interval(a,None,0.,1.,1.)),exact,rel_tol=1e-12)


def test_tiny_likelihood_nontrivial_pruning():
    tiny=2.**-1074
    assert prior_pruning_tv(.25,tiny,tiny)==.25
    assert prior_pruning_tv(2.**-700,2.**-700,2.**-700)==2.**-700
    assert 0<prior_pruning_tv(tiny,tiny,1.)<=tiny


def test_disjoint_transition_with_tiny_positive_probability():
    p=2.**-55
    K=[[.5,.25,.25,0.]]*4
    L=[[.5,.25-p,.25,p]]*4
    assert sum(map(F,L[0]))==1
    assert finite_kernel_path_tv(K,L,1)['path_tv_upper']>=p
    # The event of ever hitting state 4 attains the coupling bound.
    r=finite_kernel_path_tv(K,L,2**55)
    with localcontext() as c:
        c.prec=100
        expected=D(1)-(D(1)-D(p))**(2**55)
        assert expected<=D(r['path_tv_upper'])<expected+D('1e-15')


def test_kernel_encloses_exact_fraction_formula():
    rng=random.Random(67)
    for _ in range(120):
        p,q=[F(rng.randrange(2**30),2**30) for _ in range(2)]
        K=[[float(p),float(1-p)]]*2
        L=[[float(q),float(1-q)]]*2
        n=rng.randrange(1,32)
        r=finite_kernel_path_tv(K,L,n)
        assert F(r['path_tv_upper'])>=1-(1-abs(p-q))**n
        assert F(r['one_step_uniform_tv'])>=abs(p-q)


def test_cox_rare_mean_large_variance():
    mu,S=cox_count_moments([-725.],[[700.]],[1.])
    assert math.isclose(mu[0],math.exp(-375),rel_tol=1e-12)
    assert math.isclose(S[0,0],math.exp(-375)+math.exp(-50),rel_tol=1e-12)


def test_cox_effort_must_precede_exponential_underflow():
    mu,S=cox_count_moments([-745.],[[0.]],[1e305])
    assert math.isclose(mu[0],math.exp(math.log(1e305)-745),rel_tol=1e-12)
    assert S[0,0]==mu[0]


def test_cox_symmetric_large_rate_variance_and_zero_effort():
    mu,S=cox_count_moments([-725.,-725.,1000.],[[700.,699.,0.],[699.,700.,0.],[0.,0.,1.]],[1.,1.,0.])
    assert math.isclose(S[0,1],math.exp(-51.),rel_tol=1e-12)
    assert S[0,1]==S[1,0] and mu[2]==S[2,2]==0.


@pytest.mark.parametrize('k',(0,1,2))
def test_gamma_poisson_ratio_overflow(k):
    mu=1e308
    r=.05
    # P0=(r/(mu+r))^r, Pn/P(n-1)=(n+r-1)*mu/(n*(mu+r)).
    with localcontext() as ctx:
        ctx.prec=80
        m,s=D(mu),D(r)
        p0=(s/(m+s))**s
        p=p0
        for n in range(1,k+1):
            p*=(s+n-1)*m/(n*(m+s))
        assert math.isclose(logpmf(k,mu,r),float(p.ln()),abs_tol=1e-12,rel_tol=0.)
        assert math.isclose(logpmf_relative_zero(k,mu,r),float((p/p0).ln()),abs_tol=1e-12,rel_tol=0.)
        assert math.isclose(log_count_interval(k,k,mu,r),float(p.ln()),abs_tol=1e-12,rel_tol=0.)
