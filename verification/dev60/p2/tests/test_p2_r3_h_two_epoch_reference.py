"""Bounded P2-R3 two-epoch H mathematical and hostile controls."""
from __future__ import annotations
from copy import deepcopy
import json
import math
from pathlib import Path
import pytest

from ffbbp.p2_r3_h_two_epoch_reference import (
    PROFILE,CLAIM_CEILING,HTwoEpochRefusal,two_epoch_reference)

FIXTURES=json.loads(Path(__file__).resolve().parents[1].joinpath('release/P2_R3_H_FROZEN_CASES.json').read_text())
CASES=FIXTURES['cases']

def case_for(mode):
    return deepcopy(next(row['case'] for row in CASES if row['scenario']==mode))

@pytest.mark.parametrize('row',CASES,ids=[x['id'] for x in CASES])
def test_frozen_complete_soft_histories_and_janossy(row):
    r=two_epoch_reference(row['case'])
    assert r['profile']==PROFILE and r['claim_ceiling']==CLAIM_CEILING
    assert r['physical_epochs']==2 and r['state_transitions']==1
    assert r['case_sha256']
    assert r['component_count']==len(r['components']) and 1<=r['component_count']<=100
    assert sum(r['history_probabilities'].values())==pytest.approx(1,abs=2e-13)
    assert r['janossy_density']==pytest.approx(math.exp(r['log_evidence']),rel=3e-14)
    assert set(r['history_probabilities'])=={'00','01','10','11'}
    assert sum(c['probability'] for c in r['components'])==pytest.approx(1.,abs=2e-13)
    assert set(r['smoothing'])=={'epoch0','epoch1'}
    for ep in range(2):
        sm=r['smoothing']['epoch'+str(ep)]
        assert sm['existence_probability']==pytest.approx(sum(v for k,v in r['history_probabilities'].items() if k[ep]=='1'),abs=2e-13)
        if sm['conditional_mean'] is not None:assert sm['conditional_variance']>=0
    for probs in r['soft_origin_probabilities'].values():
        assert set(probs)=={'CLUTTER','TARGET'}
        assert sum(probs.values())==pytest.approx(1.,abs=1e-12)
    assert not any(k in r for k in ('hard_identity','hard_association','real_source_authorized'))


def test_no_opportunities_returns_prior_mixture_and_evidence_one():
    c=case_for('ALL_UNAVAILABLE');r=two_epoch_reference(c)
    assert r['janossy_density']==pytest.approx(1.,abs=1e-13)
    for h,p in r['prior_history_probabilities'].items():assert r['history_probabilities'][h]==pytest.approx(p,abs=1e-13)
    assert r['soft_origin_probabilities']=={}
    assert r['poisson_clutter_void_exponent']==0


def test_genuinely_empty_differs_from_unavailable():
    c=case_for('OBSERVED_EMPTY');a=two_epoch_reference(c)
    d=deepcopy(c)
    for s in d['opportunities']:s['status']='UNAVAILABLE'
    b=two_epoch_reference(d)
    assert a['log_evidence']<b['log_evidence']
    assert b['janossy_density']==pytest.approx(1.,abs=1e-12)
    assert a['opportunity_statuses']!=b['opportunity_statuses']


def test_zero_born_population_uses_only_poisson_clutter_and_no_fabricated_state():
    c=case_for('CLUTTER_ONLY');r=two_epoch_reference(c)
    assert r['history_probabilities']=={'00':1.,'01':0.,'10':0.,'11':0.}
    assert r['smoothing']['epoch0']['conditional_mean'] is None
    assert r['smoothing']['epoch1']['conditional_mean'] is None
    value=math.exp(-sum(o['clutter_rate'] for o in c['opportunities']))
    for s in c['opportunities']:
        for y in s['marks']:
            value*=s['clutter_rate']*math.exp(-.5*(y-s['clutter_mean'])**2/s['clutter_variance'])/math.sqrt(2*math.pi*s['clutter_variance'])
    assert r['janossy_density']==pytest.approx(value,rel=1e-12)
    assert all(v['TARGET']==0. for v in r['soft_origin_probabilities'].values())


def test_same_time_sensors_are_only_one_state_transition_between_epochs():
    c=case_for('CERTAIN_SURVIVOR')
    for s in c['opportunities']:
        s['clutter_rate']=0.;s['detection']=1.
    c['model']['bias_variance']=0.
    r=two_epoch_reference(c)
    assert r['component_count']==1
    assert r['history_probabilities']['11']==1.
    # Independent two-epoch Kalman filter + RTS smoother (one transition):
    m=c['model'];mean0=m['x0_mean'];var0=m['x0_variance']
    for s in c['opportunities'][:2]:
        y=s['marks'][0];h=s['h'];R=s['noise_variance'];z=y-s['offset']
        gain=var0*h/(h*h*var0+R)
        mean0+=gain*(z-h*mean0);var0*=(1-gain*h)
    predmean=m['transition_a']*mean0+m['transition_offset']
    predvar=m['transition_a']**2*var0+m['process_variance']
    mean1=predmean;var1=predvar
    for s in c['opportunities'][2:]:
        y=s['marks'][0];h=s['h'];R=s['noise_variance'];z=y-s['offset']
        gain=var1*h/(h*h*var1+R)
        mean1+=gain*(z-h*mean1);var1*=(1-gain*h)
    gain_s=var0*m['transition_a']/predvar
    smoothmean0=mean0+gain_s*(mean1-predmean)
    smoothvar0=var0+gain_s**2*(var1-predvar)
    for ep,mean,var in [(0,smoothmean0,smoothvar0),(1,mean1,var1)]:
        sm=r['smoothing']['epoch'+str(ep)]
        assert sm['conditional_mean']==pytest.approx(mean,abs=1e-10)
        assert sm['conditional_variance']==pytest.approx(var,abs=1e-10)


def test_common_bias_is_shared_across_both_epochs_not_four_independent_errors():
    c=case_for('CERTAIN_SURVIVOR')
    for s in c['opportunities']:
        s['clutter_rate']=0.;s['detection']=1.;s['marks']=[1.8]
    c['model']['bias_variance']=1.3
    a=two_epoch_reference(c)
    c['model']['bias_variance']=0.
    b=two_epoch_reference(c)
    assert abs(a['log_evidence']-b['log_evidence'])>.005
    assert a['smoothing']['epoch0']['conditional_variance']>0


def test_mark_count_support_is_janossy_evaluation_not_hidden_renormalization():
    c=case_for('MULTIPLE_SENSOR_MARKS');r=two_epoch_reference(c)
    assert any(len(s['marks'])==2 for s in c['opportunities'])
    assert 'FULL_PPP' in r['janossy_support']
    assert len(r['soft_origin_probabilities'])==sum(len(s['marks']) for s in c['opportunities'])


@pytest.mark.parametrize('mutation,phrase',[
    (lambda x:x.update(provenance='REAL'),'wrong model'),
    (lambda x:x.update(profile='P2R2_H_POINT_TWO_SENSOR_SHARED_BIAS_V1'),'wrong model'),
    (lambda x:x.update(selection_law='UNKNOWN_INFORMATIVE'),'wrong model'),
    (lambda x:x.update(physical_epoch_times=[0.,0.]),'wrong model'),
    (lambda x:x['model'].update(initial_exist=1.5),'bounded'),
    (lambda x:x['model'].update(initial_exist=True),'finite'),
    (lambda x:x['model'].update(process_variance=0.),'bounded'),
    (lambda x:x['model'].update(bias_variance=-1.),'bounded'),
    (lambda x:x['model'].update(x0_mean=float('nan')),'finite'),
    (lambda x:x['opportunities'][0].update(epoch=1),'sensor index'),
    (lambda x:x['opportunities'][1].update(sensor_id='A'),'sensor index'),
    (lambda x:x['opportunities'][2].update(event_time=0.),'sensor index'),
    (lambda x:x['opportunities'][1].update(status='SCHEDULED_MISSING'),'unavailable/missing'),
    (lambda x:x['opportunities'][0].update(status='UNAVAILABLE'),'unavailable/missing'),
    (lambda x:x['opportunities'][2].update(detection=-.1),'bounded'),
    (lambda x:x['opportunities'][0].update(noise_variance=0.),'bounded'),
    (lambda x:x['opportunities'][0].update(source_sha256='0'*64),'canonical nonzero'),
    (lambda x:x['opportunities'][1].update(source_sha256=x['opportunities'][0]['source_sha256']),'repeated'),
    (lambda x:x['opportunities'][0].update(marks=[1.,2.,3.]),'at most two'),
    (lambda x:x['opportunities'][0].update(marks=['not-real']),'finite'),
    (lambda x:x['opportunities'][0].update(extra='hidden_truth'),'exact fields'),
    (lambda x:x.update(external_identity='hard'),'exact fields'),
])
def test_refuse_bad_source_law_clock_role_and_cardinality(mutation,phrase):
    c=case_for('FOUR_SENSOR')
    mutation(c)
    with pytest.raises(HTwoEpochRefusal,match=phrase):two_epoch_reference(c)


def test_zero_supported_janossy_evidence_fails_closed():
    c=case_for('FOUR_SENSOR')
    c['model']['initial_exist']=0.;c['model']['late_birth']=0.
    for s in c['opportunities']:
        s['clutter_rate']=0.
    with pytest.raises(HTwoEpochRefusal,match='zero or nonfinite'):
        two_epoch_reference(c)


def test_late_birth_uses_its_own_gaussian_prior_not_a_fabricated_history():
    c=case_for('LATE_ONLY')
    c['model'].update(initial_exist=0.,late_birth=1.,x1_birth_mean=2.,
                      x0_mean=-4.,transition_a=-1.,transition_offset=-2.)
    for s in c['opportunities']:
        if s['epoch']==1:
            s['detection']=1.;s['clutter_rate']=0.;s['marks']=[1.]
    r=two_epoch_reference(c)
    assert r['history_probabilities']=={'00':0.,'01':1.,'10':0.,'11':0.}
    assert r['smoothing']['epoch0']['conditional_mean'] is None
    assert r['smoothing']['epoch1']['conditional_mean'] is not None
    assert r['smoothing']['epoch1']['conditional_variance']>0.


def test_janossy_set_measure_count_expansion_is_normalized_with_unbounded_clutter():
    """Integrate each Gaussian mark density (=1) with the Janossy 1/n! measure.

    For each sensor, N=Bernoulli(p_detect)+Poisson(kappa) if alive,
    else N=Poisson(kappa). Summing 0..2 is <=1 because the underlying PPP
    permits >2 clutter marks even though this microreference only evaluates
    Janossy densities for at most two. Crucially, no illicit re-normalization.
    """
    for scenario in ('FOUR_SENSOR','OBSERVED_EMPTY','CLUTTER_ONLY','ALL_UNAVAILABLE'):
        c=case_for(scenario); m=c['model'];r=m['initial_exist'];s=m['survival'];b=m['late_birth']
        histories={'00':(1-r)*(1-b),'01':(1-r)*b,'10':r*(1-s),'11':r*s}
        assert sum(histories.values())==pytest.approx(1.,abs=1e-14)
        observed_support_mass=0.
        for hist,weight in histories.items():
            per_hist=weight
            for op in c['opportunities']:
                if op['status']!='ACTIVE':continue
                k=op['clutter_rate'];p=op['detection'] if hist[op['epoch']]=='1' else 0.
                # Separate Bernoulli target + unbounded PPP clutter count convolution.
                probs=[math.exp(-k)*((1-p)*k**n/math.factorial(n)+
                          (p*k**(n-1)/math.factorial(n-1) if n>=1 else 0.))
                       for n in range(3)]
                assert all(x>=0 for x in probs)
                assert sum(probs)<=1.+1e-14
                per_hist*=sum(probs)
            observed_support_mass+=per_hist
        assert 0<observed_support_mass<=1.+1e-13
        if scenario=='ALL_UNAVAILABLE':
            assert observed_support_mass==pytest.approx(1.,abs=1e-14)


def test_no_new_source_or_sensor_given_claims_may_change_existing_prior_law():
    c=case_for('ALL_UNAVAILABLE')
    baseline=two_epoch_reference(c)
    # No real observations: the prior existence/survival law must not depend
    # on arbitrary h, offset, observation noise or time-independent b.
    for opportunity in c['opportunities']:
        opportunity['h']=3.;opportunity['offset']=-7.;opportunity['noise_variance']=11.
        opportunity['clutter_rate']=2.7
    c['model']['bias_variance']=4.
    changed=two_epoch_reference(c)
    assert changed['history_probabilities']==baseline['history_probabilities']
    assert changed['janossy_density']==pytest.approx(1.,abs=1e-14)
