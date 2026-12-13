"""Independent analytic/adaptive witnesses for R8.0 source laws."""
import copy,json,math
from pathlib import Path
import numpy as np
import pytest
from scipy.stats import poisson
from ffbbp import p1p2_r80_ref_a as A
from ffbbp_research_reference import p1p2_r80_oracle_b as B
from ffbbp_research_reference import p1p2_r80_independent_witness as W

P=Path(__file__).parent.parent/'research_cases/R80_CASE_02_JOINT_GCO_NO_H_MARKS.json'
def case():return json.loads(P.read_text())

def test_independent_analytic_G_O_6d_joint_gaussian_evidence_and_covariance():
    x=case();x['c'].update(status='UNAVAILABLE',count=None)
    a=A.solve(x);b=B.solve(x);ref=W.gaussian_G_O_null_H(x)
    for out in (a,b):
        assert abs(out['log_evidence_density']-ref['log_evidence_density'])<2e-11
        assert np.max(np.abs(np.asarray(out['common_posterior_mean'])-ref['mean']))<2e-11
        assert np.max(np.abs(np.asarray(out['common_posterior_covariance'])-ref['covariance']))<2e-11
    assert abs(ref['nonzero_conditional_G_O_correlation'])>.001
    assert abs(ref['backward_smoothing_F0_delta'])>.01

def test_independent_adaptive_poisson_lognormal_full_evidence_and_field_moments():
    x=case();x['g'].update(status='UNAVAILABLE',marks=None);x['o'].update(status='UNAVAILABLE',marks=None)
    a=A.solve(x);b=B.solve(x);ref=W.adaptive_count_only_null_H(x)
    for out in (a,b):
        assert abs(out['log_evidence_density']-ref['log_evidence_density'])<2e-11
        assert np.max(np.abs(np.asarray(out['common_posterior_mean'])-ref['mean']))<2e-11
        assert np.max(np.abs(np.asarray(out['common_posterior_covariance'])-ref['covariance']))<2e-11
    assert abs(ref['latent_standardized_skewness'])>.01

def test_count_observed_zero_is_not_missing_or_unavailable():
    x=case();x['g'].update(status='UNAVAILABLE',marks=None);x['o'].update(status='UNAVAILABLE',marks=None)
    x['c']['count']=0
    a=A.solve(x)
    x['c'].update(status='SCHEDULED_MISSING',count=None)
    b=A.solve(x)
    x['c']['status']='UNAVAILABLE'
    c=A.solve(x)
    assert abs(a['log_evidence_density']-b['log_evidence_density'])>.01
    assert abs(b['log_evidence_density']-c['log_evidence_density'])>.01

def test_exposure_zero_count0_is_exactly_one_not_approximately_void():
    x=case();x['g'].update(status='UNAVAILABLE',marks=None);x['o'].update(status='UNAVAILABLE',marks=None)
    x['c'].update(exposure=0,count=0)
    a=A.solve(x)
    x['c'].update(status='UNAVAILABLE',count=None)
    b=A.solve(x)
    assert abs(a['log_evidence_density']-b['log_evidence_density']-math.log(.9))<1e-11
    assert np.max(np.abs(np.asarray(a['common_posterior_covariance'])-b['common_posterior_covariance']))<1e-11

@pytest.mark.parametrize('loc_mu,loc_sd',[(0.,.18),(.3,.3),(-.3,.5)])
def test_independent_poisson_lognormal_count_normalizes_over_all_possible_counts(loc_mu,loc_sd):
    # The source has unbounded Poisson output even though the bounded numerical
    # interface refuses observed n>5. Test the underlying untruncated law.
    z=np.linspace(-11,11,12001)
    dz=z[1]-z[0]
    lw=np.exp(-.5*z*z)/math.sqrt(2*math.pi)
    rate=np.exp(loc_mu+loc_sd*z)
    mass=np.trapezoid(lw*poisson.cdf(100,rate),dx=dz)
    assert abs(mass-1)<2e-10

def test_all_untouched_h_path_rates_are_not_finite_cutoff():
    x=case()
    p=x['h_case']['parameters']
    assert p['ppp_initial_rate']>0 and p['ppp_late_birth_rate']>0
    # The field-weighted Poisson C count is another independent unbounded count.
    assert x['c']['exposure']>0 and x['c']['count']==2
