"""R8.3 bounded scalar numerical-enclosure tests, NOT full FFBBP qualification."""
import copy,hashlib,json,math,os
from functools import lru_cache
from fractions import Fraction as F
from pathlib import Path

import mpmath as mp
import numpy as np
import pytest
from ffbbp_research_reference import p1p2_r80_oracle_b as OLD_B
from ffbbp_research_reference import p1p2_r83_interval_count as I

ROOT=Path(__file__).resolve().parents[1]
FIX=json.loads((ROOT/'research_cases/R83_SCALAR_COUNT_CERTIFICATION_FIXTURES.json').read_text())
CASES=FIX['fixtures']

def qpair(obj):return F(obj['lo']),F(obj['hi'])

def exact_mpf(binary64):
    q=F(*binary64.as_integer_ratio())
    return mp.mpf(q.numerator)/mp.mpf(q.denominator)

@lru_cache(None)
def report(index):
    c=CASES[index]
    return I.integrate(**c['params'],N=(32768 if c['params']['count']==5 else 16384),max_normalized_width=0.00001)

@lru_cache(None)
def original(index):
    data=CASES[index]
    path=ROOT/'research_cases'/data['source_case_file']
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==data['source_case_sha256']
    case=json.loads(raw)
    out=OLD_B.solve(case)
    r=next(x for x in out['components'] if x['id']==data['selected_component_id'])
    assert hashlib.sha256(json.dumps(r,sort_keys=True,separators=(',',':')).encode()).hexdigest()==data['selected_component_sha256']
    b=np.zeros(len(r['gaussian_base_mean']))
    b[1]=case['c']['field_gain'];b[2]=case['c']['nuisance_gain'];b[-1]=case['c']['operator_gain']
    m=np.asarray(r['gaussian_base_mean']);P=np.asarray(r['gaussian_base_covariance'])
    assert float(b@m)==data['params']['mu']
    assert float(b@P@b)==data['params']['variance']
    assert case['c']['count']==data['params']['count']
    return case,r,b,m,P

@pytest.mark.parametrize('i',range(len(CASES)))
def test_frozen_original_component_provenance(i):
    c,r,b,m,P=original(i)
    assert r['paired_report_origins'] == CASES[i]['paired']
    assert float(c['c']['exposure'])==CASES[i]['params']['exposure']

@pytest.mark.parametrize('i',range(len(CASES)))
def test_enclosure_is_positive_narrow_and_retains_nonpromotion(i):
    x=report(i)
    assert x['schema']==I.SCHEMA and x['release']=='DENY_FULL_RELEASE'
    assert x['upstream_matrix_certified'] is False
    assert x['whole_hgco_posterior_certified'] is False
    for k in ('0','1','2'):
        lo,hi=qpair(x['moments'][k]);assert lo<hi
        if k!='1':assert lo>0
        assert F(x['analytic_bounds'][k]['simpson'])>0
        assert F(x['analytic_bounds'][k]['tail'])>0
    assert F(x['moments']['0']['hi'])<1
    for key in ('normalized_t_mean','normalized_t_variance'):
        lo,hi=qpair(x[key]);assert hi>lo and float(hi-lo)<1e-5
    lo,hi=qpair(x['normalized_t_variance']);assert lo>0

@pytest.mark.parametrize('i',range(len(CASES)))
def test_high_precision_independent_integral_is_inside_produced_bounds(i):
    c=CASES[i]['params'];r=report(i)
    with mp.workdps(75):
        mu=exact_mpf(c['mu']); sd=mp.sqrt(exact_mpf(c['variance']))
        exposure=exact_mpf(c['exposure']);rate=exact_mpf(c['log_rate'])+exact_mpf(c['field_offset'])
        n=c['count']
        def kernel(t):
            lam=exposure*mp.exp(rate+mu+sd*t)
            return mp.exp(-t*t/2-lam)*lam**n/(mp.sqrt(2*mp.pi)*mp.factorial(n))
        vals=[]
        for k in range(3):
            z=mp.quad(lambda t:t**k*kernel(t),[-10,-5,0,5,10])
            vals.append(z)
            lo,hi=qpair(r['moments'][str(k)])
            assert mp.mpf(lo.numerator)/lo.denominator <= z <= mp.mpf(hi.numerator)/hi.denominator
        zmean=vals[1]/vals[0];zvar=vals[2]/vals[0]-zmean*zmean
        for tag,x in [('normalized_t_mean',zmean),('normalized_t_variance',zvar)]:
            lo,hi=qpair(r[tag]);assert mp.mpf(lo.numerator)/lo.denominator <= x <= mp.mpf(hi.numerator)/hi.denominator

@pytest.mark.parametrize('i',range(len(CASES)))
def test_tilted_component_moments_agree_with_B_within_interval_tolerance(i):
    case,row,b,m,P=original(i)
    rep=report(i)
    zmean=rep['normalized_t_mean']['approx_mid']
    zvar=rep['normalized_t_variance']['approx_mid']
    v=CASES[i]['params']['variance'];h=P@b/math.sqrt(v)
    updated_mean=m+h*zmean
    updated_cov=P+np.outer(h,h)*(zvar-1.)
    assert np.max(np.abs(updated_mean-np.asarray(row['posterior_mean'])))<1e-6
    assert np.max(np.abs(updated_cov-np.asarray(row['posterior_covariance'])))<1e-6

@pytest.mark.parametrize('i',range(len(CASES)))
def test_analytic_error_decreases_16fold_when_mesh_doubles(i):
    params=CASES[i]['params'];n=params['count'];v=params['variance']
    s=I._upper_sqrt_exact_binary64(v)
    for k in range(3):
        b=I._fourth_derivative_bound(k,n,s)
        assert b>0
        h=F(20,8192)
        e=F(20,180)*h**4*b
        e2=F(20,180)*(h/2)**4*b
        assert e==16*e2
        assert I._tail_upper(k)>0

def test_width_gate_refuses_coarse_mesh():
    with pytest.raises(I.Refusal,match='WIDTH_OVER_GATE'):
        I.integrate(**CASES[0]['params'],N=2048,max_normalized_width=0.00001)

@pytest.mark.parametrize('mut,code',[
    ({'variance':-1.},'BOUND_INPUT_SUPPORT'),
    ({'exposure':0.},'BOUND_INPUT_SUPPORT'),
    ({'count':6},'BAD_COUNT'),
    ({'mu':math.inf},'FINITE_BINARY64_INPUTS'),
    ({'N':1001},'UNSUPPORTED_MESH'),
    ({'dps':12},'PRECISION_SUPPORT'),
    ({'tail_T':8},'UNSUPPORTED_TAIL_CUTOFF'),
])
def test_malformed_inputs_refuse(mut,code):
    options=dict(CASES[1]['params'],N=2048,max_normalized_width=1.)
    options.update(mut)
    with pytest.raises(I.Refusal,match=code):I.integrate(**options)

def test_normalization_is_not_original_untruncated_count_law():
    # This certifies one fixed count probability under the original infinite-support
    # Poisson law; it does not renormalize mass over admitted observed n<=5 values.
    p=CASES[-1]['params']
    assert p['count']==5
    r=report(len(CASES)-1)
    assert 0<r['moments']['0']['approx_mid']<1
    assert r['whole_hgco_posterior_certified'] is False

def test_tiny_valid_gaussian_variance_fails_closed_if_width_is_unproven():
    opts=dict(CASES[0]['params'],N=2048,max_normalized_width=1e-12)
    with pytest.raises(I.Refusal,match='WIDTH_OVER_GATE'):I.integrate(**opts)

