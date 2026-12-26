"""Direct analytic controls for the corrected finite-extent reference.

The source factor DAG does not exercise these three function bodies.
Use two epochs, two sensors, one state and no clutter so the life histories
can be integrated exactly without either production recursion.
"""
from decimal import Decimal, localcontext
import math

import pytest

from ffbbp import finite_extent_reference as extent
from ffbbp.common import Budget, Refusal, digest
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity


RARE = 2.0**-60
BIRTH = 2
LIKELIHOODS = (extent.likelihood_a, extent.likelihood_b)


def model(rate, survival):
    def sensor(intensity):
        return dict(return_rates=[[intensity]], mark_offsets=[[[0.]]],
                    measurement_covariance=[[.5]], clutter_rate=0.,
                    clutter_mean=[0.], clutter_covariance=[[1.]])

    return extent.FiniteExtentModel(dict(
        model_kind='FINITE_EXTENT_POISSON_GAUSSIAN_JANOSSY_V1', id='two-epoch-control',
        site_centers=[[0.]], extent_covariances=[[[.5]]], birth_intensity=[BIRTH],
        survival=[survival], transition=[[1.]], sensors={'A': sensor(rate), 'B': sensor(2*rate)}))


def event(t, key, *, status='ACTIVE', marked=False, origin=None):
    marks = ((0.,),) if marked else ()
    return GaussianSensorOpportunity(t, key, f'{t}/{key}', digest([t, key, status, marks]),
                                     t + .5, marks, status, raw_origin_sha256=origin)


def epochs(marked=False):
    return (
        GaussianPhysicalEpoch(0, 0., 1., (event(0, 'A'), event(0, 'B'))),
        GaussianPhysicalEpoch(1, 1., 2., (event(1, 'A', status='UNAVAILABLE'),
                                         event(1, 'B', marked=marked))),
    )


@pytest.mark.parametrize('rate', [0., RARE, .125])
def test_admit_active_rates_and_independent_hit_mass(rate):
    parts = extent._admit(model(rate, .5), epochs(True), Budget())
    assert parts['by_epoch'] == [[0, 1], [2]]
    assert parts['rates'].tolist() == [[3*rate], [2*rate]]
    assert parts['g'][0, 0] == pytest.approx(2*rate/math.sqrt(2*math.pi), rel=1e-15, abs=0)
    with localcontext() as ctx:
        ctx.prec = 80
        for t, intensity in enumerate([3*rate, 2*rate]):
            empty = (-Decimal(intensity)).exp()
            assert parts['q'][t, 0] == pytest.approx(float(empty), rel=1e-15)
            assert parts['hit'][t, 0] == pytest.approx(float(1-empty), rel=1e-15, abs=0)
            if rate == RARE:
                assert parts['q'][t, 0] == 1. and parts['hit'][t, 0] > 0.


@pytest.mark.parametrize('likelihood', LIKELIHOODS)
@pytest.mark.parametrize('survival', [0., .5, 1.])
@pytest.mark.parametrize('rate, marked', [(0., False), (RARE, False), (RARE, True),
                                          (.125, False), (.125, True)])
def test_two_epoch_closed_form(likelihood, survival, rate, marked):
    answer = likelihood(model(rate, survival), epochs(marked))
    # A birth at t=0 dies or survives. A birth at t=1 is exposed only
    # to B. For a mark at t=1 only the latter two histories contribute.
    with localcontext() as ctx:
        ctx.prec = 80
        s, r = Decimal(survival), Decimal(rate)
        q0, q01, q1 = (-3*r).exp(), (-5*r).exp(), (-2*r).exp()
        void = float(BIRTH*((1-s)*(1-q0) + s*(1-q01) + (1-q1)))
        block = float(BIRTH*2*r*(s*q01 + q1))/math.sqrt(2*math.pi)
    expected_log = -void
    if marked:
        assert answer['target_block_weights'] == {'1': pytest.approx(block, abs=0, rel=2e-15)}
        expected_log += math.log(block)
    else:
        assert answer['target_block_weights'] == {}
    assert answer['detected_object_void_intensity'] == pytest.approx(void, abs=0, rel=2e-15)
    assert answer['log_evidence'] == pytest.approx(expected_log, abs=0, rel=2e-15)


@pytest.mark.parametrize('likelihood', LIKELIHOODS)
def test_unavailable_epoch_is_neutral(likelihood):
    off = GaussianPhysicalEpoch(0, 0., 1., (event(0, 'A', status='UNAVAILABLE'),))
    answer = likelihood(model(.125, .5), [off])
    assert answer['opportunities'] == 0
    assert answer['detected_object_void_intensity'] == answer['log_evidence'] == 0.


@pytest.mark.parametrize('check', (extent._admit, *LIKELIHOODS))
def test_unknown_availability_and_reused_origin_are_refused(check):
    m = model(RARE, .5)
    unknown = event(0, 'A', status='UNKNOWN')
    with pytest.raises(Refusal, match='unknown availability'):
        check(m, [GaussianPhysicalEpoch(0, 0., 1., (unknown,))], Budget())
    same = tuple(event(0, key, origin=digest('shared')) for key in ('A', 'B'))
    with pytest.raises(Refusal, match='raw evidence counted twice'):
        check(m, [GaussianPhysicalEpoch(0, 0., 1., same)], Budget())
