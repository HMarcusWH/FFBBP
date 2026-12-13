"""D24BA finite W3/W4 source-consistent common-law tests (no field validation)."""
from __future__ import annotations
from copy import deepcopy
from itertools import product
import math
import pytest
import numpy as np

from ffbbp.d24ba_native_joint import (calculate,native_case,inspect_bundle,gaussian_conditional,
  MODEL,MODEL_DIGEST,PROFILE,Refusal,digest,check_source_pins)
from ffbbp_research_reference import w3_joint_tiny as W,w4_count_family as C,w4_operator_family as O
from tools.verify_d24ba_independent import review,certified_source,Refusal as OracleRefusal

FAMILIES=('HG','C','O')

def bundle(h='UNAVAILABLE',c='UNAVAILABLE',o='UNAVAILABLE'):
    return {'HG':native_case('HG',h),'C':native_case('C',c),'O':native_case('O',o)}

@pytest.mark.parametrize('mode',['ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'])
def test_complete_native_joint_against_independent_reverse_oracle(mode):
    src=bundle(mode,mode,mode)
    r=calculate(src)
    check=review(src,r.report)
    assert len(r.joint)==10000
    assert math.isclose(r.report['evidence_density'],check['evidence_density'],rel_tol=1e-11)
    assert abs(sum(r.joint.values())-1)<1e-12
    assert r.report['claim'].startswith('PRIVATE_SOFT_ONLY_')

@pytest.mark.parametrize('h,c,o',list(product(('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'),repeat=3)))
def test_cross_family_modes_joint_oracle(h,c,o):
    src=bundle(h,c,o)
    out=calculate(src).report
    check=review(src,out)
    assert abs(out['evidence_density']-check['evidence_density'])<1e-14

@pytest.mark.parametrize('family',FAMILIES)
def test_native_source_pin_is_immutable_and_exact(family):
    check_source_pins()
    assert inspect_bundle(bundle())
    assert len(MODEL_DIGEST)==64
    assert MODEL_DIGEST==digest(PROFILE)

def test_source_convention_declares_no_multiplication_of_specialist_posteriors():
    r=calculate(bundle()).report
    assert r['prior_counted_once'] is True
    assert r['standalone_native_W3_W4_posteriors_not_multiplied'] is True
    assert r['native_W3_W4_original_model_bayesian_equivalence_claim'] is False
    assert r['clock_uncertainty_integrated'] is False
    assert r['continuous_O_not_discretized'] is True
    assert r['raw_roots_used_once'] is True

def test_native_count_poisson_mark_and_reporting_port_exact_single_state():
    epochs=C.validate(C.frozen('ACTIVE'))
    state=W.STATES[89]
    z=1 if state[1]==1 else 0
    for e in epochs:
        for p in e.values():
            value=C.factor(z,state[5],p)
            assert value>0
            assert math.isfinite(value)
            # Independently evaluate native conditional source equations (not
            # a W4 posterior multiplication).
            base,effect,bias,std=C.SENSOR[p['sensor']]
            if p['status']=='UNAVAILABLE':expected=1.
            else:
                lam=p['exposure']*base*math.exp((.35 if z==1 else -.2)*effect+.08*state[5])
                if p['status']=='SCHEDULED_MISSING':expected=.1+.1*math.exp(-lam)
                else:
                    y=p['marks'];n=p['count']
                    expected=(.8 if n==0 else .9)*math.exp(-lam)*lam**n/math.factorial(n)
                    expected*=math.prod(math.exp(-.5*((v-(bias+(.35 if z else -.30)+.03*state[5]))/std)**2)/(std*math.sqrt(2*math.pi)) for v in y)
            assert math.isclose(value,expected,rel_tol=2e-14,abs_tol=1e-15)

@pytest.mark.parametrize('mode',['UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'])
def test_O_continuous_conditional_matches_independent_precision_reference(mode):
    src=O.build(mode);native=O.check(src)
    for f in (-1,1):
        for g in (0,1):
            evidence,mu,cov=gaussian_conditional(native,f,g)
            # Source-native 2D Gaussian conjugacy, conditional prior *replaces*
            # standalone W4 prior mean only; covariance/base density retained.
            H=np.stack([O.H[s] for s in ('A','B') if native[s]['status']=='ACTIVE'])
            y=np.array([native[s]['reading'] for s in ('A','B') if native[s]['status']=='ACTIVE'])
            shift=np.array([.2*f,.1*f+.07*g])
            mean=O.MEAN0+shift
            S=np.diag([O.VAR[s] for s in ('A','B') if native[s]['status']=='ACTIVE'])+.09*np.ones((len(y),len(y)))
            Pstar=np.linalg.inv(np.linalg.inv(O.COV0)+H.T@np.linalg.inv(S)@H)
            mustar=Pstar@(np.linalg.inv(O.COV0)@mean+H.T@np.linalg.inv(S)@y)
            vals=np.linalg.eigvalsh(cov)
            assert vals.min()>0
            assert np.allclose(mu,mustar,atol=1e-12)
            assert np.allclose(cov,Pstar,atol=1e-12)
            base=H@O.COV0@H.T+S
            sel=math.prod(.12 if native[s]['status']=='SCHEDULED_MISSING' else .88 for s in ('A','B') if native[s]['status']!='UNAVAILABLE')
            assert math.isclose(evidence,sel*O.evidence_nd(y,H@mean,base),rel_tol=2e-13)

@pytest.mark.parametrize('mode',['UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'])
def test_one_gaussian_posterior_mixture_normalizes_continuous_mass(mode):
    r=calculate(bundle(mode,mode,mode)).report
    weights=r['terminal_field_group_masses']
    assert abs(sum(weights.values())-1)<1e-12
    cov=np.array(r['X_posterior_covariance']);mean=np.array(r['X_posterior_mean'])
    assert len(mean)==2 and cov.shape==(2,2)
    assert np.linalg.eigvalsh(cov).min()>0
    assert abs(r['complete_continuous_gaussian_mixture_integral']-1)<1e-12

@pytest.mark.parametrize('family,mutation',[
 ('HG',lambda x:x['epochs'][1]['opportunities'][0].update(marks=[999.])),
 ('C',lambda x:x['epochs'][1]['opportunities'][0].update(exposure=-1.)),
 ('O',lambda x:x['opportunities'][0].update(reading=999.)),
])
def test_bad_source_refused_even_if_posterior_producing_role_asserts_valid(family,mutation):
    b=bundle();mutation(b[family]);
    with pytest.raises(Refusal):calculate(b)
    with pytest.raises(OracleRefusal):review(b)

def test_nonnative_model_profile_and_wrong_clock_refused():
    b=bundle();b['C']['model_id']='UNSUPPORTED'
    with pytest.raises(Refusal):calculate(b)
    b=bundle();b['HG']['epochs'][0]['time']=99.
    with pytest.raises(Refusal):calculate(b)

def test_counterfeit_changed_source_digest_refused_both_paths():
    b=bundle();b['O']['opportunities'][0]['reading']=30.
    b['O']['source_sha256']=O.digest({k:v for k,v in b['O'].items() if k!='source_sha256'})
    with pytest.raises(Refusal):calculate(b)
    with pytest.raises(OracleRefusal):review(b)

def test_unavailable_vs_scheduled_missing_vs_true_observed_zero_distinct_C_and_HG():
    state=W.STATES[45]
    hg_modes=[W.build_case(m) for m in ('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE')]
    c_modes=[C.frozen(m) for m in ('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE')]
    hf=[];cf=[]
    for h,c in zip(hg_modes,c_modes):
        hrow=W.check_case(h)[1];crow=C.validate(c)[1]
        hf.append(sum(v for _,v in W.epoch_factor(state,hrow)))
        cf.append(C.factor(1 if state[1]==1 else 0,state[5],crow['B']))
    assert hf[0]!=hf[1] and hf[1]!=hf[2]
    assert cf[0]==1 and cf[1]!=1 and cf[2]!=1 and cf[1]!=cf[2]

def test_native_HG_transition_plus_origin_construction_normalized():
    assert W.assert_kernels_normalized()
    assert C.analytic_count_normalization(1.3)==pytest.approx(1)
    assert O.prior_and_likelihood_normalized()

def test_no_shared_raw_roots_multiple_times_and_disjoint_family_admission():
    rows=inspect_bundle(bundle())[-1]
    roots=[p['root'] for p in rows if p['root'] is not None]
    assert len(roots)==len(set(roots))
    b=bundle();b['O']=b['HG']
    with pytest.raises(Refusal):inspect_bundle(b)
