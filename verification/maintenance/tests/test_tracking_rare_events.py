"""Small analytic controls for rare origins and positive-history intensities."""
import math

import pytest

from ffbbp import Budget, Model, example_model
from ffbbp.common import Refusal, ZeroLikelihood, digest
from ffbbp.field import JointFilter, InferenceConfig, make_filter
from ffbbp.finite_extent_pmbm import FiniteExtentClusterPMBM
from ffbbp.finite_extent_reference import FiniteExtentModel
from ffbbp.gaussian_model import GaussianModel, gaussian_example
from ffbbp.gaussian_multisensor_pmbm import GaussianMultiSensorPMBM
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity
from ffbbp.gaussian_multireturn_pmbm import GaussianClusterPMBM
from ffbbp.gaussian_multireturn_reference import PoissonReturnProfile
from ffbbp import gaussian_multisensor_reference as multisensor
from ffbbp import gaussian_multireturn_reference as multireturn
from ffbbp import finite_extent_reference as extent
from ffbbp.observations import Scan
from ffbbp.reference import integrate_finite


BUDGET = Budget(max_hypotheses=None, history_lag=None)
SCANS = [Scan(0, 0., 's', 'a', ((0.,),)), Scan(1, 1., 's', 'b', ())]
CLUTTER = 1e-18
LOG_CLUTTER_ONLY = math.log(CLUTTER) - .5*math.log(2*math.pi) - 1. - 2*CLUTTER


def model(gaussian, *, birth=1., detection=1., clutter=CLUTTER, two=True):
    base = gaussian_example(X=1, finite=True) if gaussian else example_model(D=1)
    spec = base.to_dict()
    spec.update(birth=[[birth], [0.]] if two else [[birth]], birth_response=[[0.]],
                clutter_rate=clutter, clutter_covariances=[[[1.]]],
                field_prior=dict(kind='finite_markov', values=[[0.], [1.]],
                                 initial=[.5, .5], transition=[[1., 0.], [0., 1.]]))
    if gaussian:
        spec.update(detection=detection, detection_response=[0.], survival=1.,
                    birth_covariances=[[[.5]]], observation_covariance=[[.5]], field_response=[[5.]])
        return GaussianModel(spec)
    spec.update(detection=[detection], detection_response=[[0.]], survival=[1.],
                means=[[0.]], covariances=[[[1.]]], field_response=[[[5.]]])
    return Model(spec)


def opportunity(key, marks=()):
    return GaussianSensorOpportunity(0, key, key, digest(key), .5, marks)


@pytest.mark.parametrize('gaussian', [False, True])
def test_certain_survival_and_empty_second_scan_force_clutter(gaussian):
    # Detection at t=0 followed by an empty t=1 is impossible for a true
    # target. Clutter has positive support and leaves both fields equiprobable.
    m = model(gaussian)
    joint = JointFilter(m, InferenceConfig(engine='finite'), BUDGET)
    joint.update(SCANS[0])
    saved = joint.state_dict()
    restarted = JointFilter.from_state(m, saved)
    for engine in joint, restarted:
        engine.update(SCANS[1])
        answer = engine.result()
        assert answer['log_evidence'] == pytest.approx(LOG_CLUTTER_ONLY, abs=1e-12)
        assert answer['field']['mean'][0][0] == pytest.approx(.5, abs=1e-12)
        assert answer['tracking']['expected_live_count'] == 0.
    assert joint.result() == restarted.result()
    for algorithm in 'AB':
        ref = integrate_finite(m, SCANS, algorithm, BUDGET)
        assert ref['log_evidence'] == pytest.approx(LOG_CLUTTER_ONLY, abs=1e-12)
    del saved['particles'][0]['filter']['hypotheses'][0]['tracks'][0]['absence']
    with pytest.raises(Refusal):
        JointFilter.from_state(m, saved)


@pytest.mark.parametrize('gaussian', [False, True])
def test_structural_zero_is_still_impossible(gaussian):
    filt = make_filter(model(gaussian, clutter=0.), BUDGET)
    filt.update(SCANS[0], [0.])
    with pytest.raises(ZeroLikelihood):
        filt.update(SCANS[1], [0.])


def test_same_epoch_two_sensors_force_clutter():
    m = model(True, two=False)
    epoch = GaussianPhysicalEpoch(0, 0., 1., (opportunity('a', ((0.,),)), opportunity('b')))
    pm = GaussianMultiSensorPMBM(m, BUDGET)
    pm.update_batch(epoch, [0.])
    assert pm.log_evidence == pytest.approx(LOG_CLUTTER_ONLY, abs=1e-12)
    assert pm.summary()['expected_live_count'] == 0.


@pytest.mark.parametrize('gaussian', [False, True])
@pytest.mark.parametrize('detection', [0., 1e-18, 1e-12, 1.])
def test_rare_first_detection_void(gaussian, detection):
    beta = 1./detection if detection else 1.
    m = model(gaussian, birth=beta, detection=detection, clutter=0., two=False)
    for algorithm in 'AB':
        ref = integrate_finite(m, [Scan(0, 0., 's', 'a', ())], algorithm, BUDGET)
        assert ref['log_evidence'] == pytest.approx(-beta*detection, abs=1e-12)


def test_point_and_cluster_void_preserve_tiny_positive_probability():
    m = model(True, birth=1e18, detection=1e-18, clutter=0., two=False)
    epoch = GaussianPhysicalEpoch(0, 0., 1., (opportunity('a'), opportunity('b')))
    profile = PoissonReturnProfile({'a': 1e-18, 'b': 1e-18})
    for fn in multisensor.likelihood_a, multisensor.likelihood_b:
        assert fn(m, [epoch], [[0.]])['log_evidence'] == pytest.approx(-2., abs=1e-12)
    for fn in multireturn.likelihood_a, multireturn.likelihood_b:
        assert fn(m, [epoch], [[0.]], profile)['log_evidence'] == pytest.approx(-2., abs=1e-12)
    # Checking the update is sufficient. Do not materialize a PMF of length 10^18.
    pm = GaussianClusterPMBM(m, profile, BUDGET)
    pm.update_batch(epoch, [0.])
    assert pm.log_evidence == pytest.approx(-2., abs=1e-12)


def test_finite_extent_first_detection_matches_compound_poisson_formula():
    sensor = dict(return_rates=[[1e-18]], mark_offsets=[[[0.]]],
                  measurement_covariance=[[.1]], clutter_rate=0., clutter_mean=[0.],
                  clutter_covariance=[[1.]])
    m = FiniteExtentModel(dict(model_kind='FINITE_EXTENT_POISSON_GAUSSIAN_JANOSSY_V1',
                               id='tiny-rate', site_centers=[[0.]], extent_covariances=[[[.1]]],
                               birth_intensity=[2.], survival=[.9], transition=[[1.]], sensors={'a': sensor}))
    epoch = GaussianPhysicalEpoch(0, 0., 1., (opportunity('a'),))
    expected = 2.*math.expm1(-1e-18)
    for fn in extent.likelihood_a, extent.likelihood_b:
        assert fn(m, [epoch])['log_evidence'] == pytest.approx(expected, abs=1e-30)
    pm = FiniteExtentClusterPMBM(m, BUDGET)
    assert pm.run_epochs([epoch])['log_evidence'] == pytest.approx(expected, abs=1e-30)


@pytest.mark.parametrize('gaussian', [False, True])
def test_positive_mark_product_underflow_cannot_remove_a_field_path(gaussian):
    from ffbbp.common import NumericInconclusive

    m = model(gaussian, birth=1e-300, clutter=0., two=False)
    spec = m.to_dict()
    spec['field_response'] = [[11.]] if gaussian else [[[11.]]]
    spec['field_prior']['initial'] = [1., 1e-28]
    joint = JointFilter(type(m)(spec), InferenceConfig(engine='finite'), BUDGET)
    before = joint.state_dict()
    # Analytic posterior mean 1e-28 / (1e-28 + exp(-60.5)) is about 0.01848.
    # Dropping the underflowed path as a true zero gives the wrong answer 1.
    with pytest.raises(NumericInconclusive, match='mass product'):
        joint.update(Scan(0, 0., 's', 'a', ((11.,),)))
    assert joint.state_dict() == before
