"""Small regressions for Gaussian source identity, horizon and numeric support."""
from fractions import Fraction
import math

import numpy as np
import pytest

from ffbbp.common import NumericInconclusive, Refusal, digest
from ffbbp.gaussian_model import GaussianModel, gaussian_example
from ffbbp.gaussian_multisensor_pmbm import GaussianMultiSensorPMBM
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch as Epoch
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity as Sensor
from ffbbp.gaussian_multireturn_pmbm import GaussianClusterPMBM
from ffbbp.gaussian_multireturn_reference import PoissonReturnProfile, likelihood_a, likelihood_b
from ffbbp.kalman import filter_smooth
from ffbbp.observations import Scan
from ffbbp.u06_graph_proposal_contract import compose_error_chain, corrected_graph_proposal


def test_duplicate_ids_rejected_before_assimilating_two_sensors():
    model = gaussian_example(X=1)
    sensors = tuple(Sensor(0, k, 'same', digest(k), .5, ((0.,),)) for k in ('A','B'))
    pm = GaussianMultiSensorPMBM(model)
    before = pm.state_dict()
    with pytest.raises(Refusal):
        pm.update_batch(Epoch(0, 0., 1., sensors), [0.])
    assert pm.state_dict() == before


@pytest.mark.parametrize('which', ['id', 'root'])
def test_unavailable_opportunity_retains_identity_across_epochs(which):
    pm = GaussianMultiSensorPMBM(gaussian_example(X=1))
    first = Sensor(0, 'A', 'a', digest('a'), .5, status='UNAVAILABLE')
    pm.update_batch(Epoch(0, 0., 1., (first,)), [0.])
    second = Sensor(1, 'A', 'a' if which=='id' else 'b',
                    digest('a' if which=='root' else 'b'), 1.5)
    before = pm.state_dict()
    with pytest.raises(Refusal):
        pm.update_batch(Epoch(1, 1., 2., (second,)), [0.])
    assert pm.state_dict() == before


def test_explicit_multiepoch_birth_schedule_allows_prefix_only_during_updates():
    spec = gaussian_example(X=1).to_dict()
    spec.update(birth=[[.25], [.5]], clutter_rate=0.)
    model = GaussianModel(spec)
    epochs = [Epoch(t, float(t), t+1., (Sensor(t, 'A', str(t), digest(t), t+.5),))
              for t in (0, 1)]
    profile = PoissonReturnProfile({'0': 1., '1': 1.})
    fields = [[0.], [0.]]
    answer = GaussianClusterPMBM(model, profile).run_epochs(epochs, fields)
    for fn in likelihood_a, likelihood_b:
        ref = fn(model, epochs, fields, profile)
        assert answer['log_evidence'] == pytest.approx(ref['log_evidence'], abs=1e-12)
    truncated = PoissonReturnProfile({'0': 1.})
    with pytest.raises(Refusal):
        GaussianClusterPMBM(model, truncated).run_epochs(epochs[:1], fields[:1])
    with pytest.raises(Refusal):
        likelihood_a(model, epochs[:1], fields[:1], truncated)


def test_positive_likelihood_cannot_disappear_in_graph_proposal():
    p, likelihood = [.25, .75], [math.ulp(0.)]*2
    with pytest.raises(Refusal, match='drops target support'):
        corrected_graph_proposal(p, likelihood, [0.,1.])
    with pytest.raises(NumericInconclusive):
        corrected_graph_proposal(p, likelihood, [.5,.5])
    assert corrected_graph_proposal(p, [0., 1.], [0., 1.])['posterior'] == [0., 1.]


def test_supplied_error_bounds_are_added_outward():
    links = [dict(source=str(i), destination=str(i+1), metric='TV', target='T',
                  certified=True, upper=x) for i,x in enumerate((.1,.4))]
    bound = compose_error_chain(links, metric='TV', target='T')['upper']
    exact = Fraction(.1) + Fraction(.4)
    assert Fraction(math.nextafter(bound, -math.inf)) < exact <= Fraction(bound)


@pytest.mark.parametrize('extra', [((-2e-14,0.),(0.,-2e-14)), ((1.,1e-9),(0.,1.))])
def test_extra_noise_covariance_has_no_absolute_negative_allowance(extra):
    with pytest.raises(Refusal):
        Scan(0, 0., 's', 'a', ((0.,0.),), extra_covariance=extra)
    with pytest.raises(Refusal):
        Sensor(0, 's', 'a', digest('a'), .5, ((0.,0.),), extra_covariance=extra)


@pytest.mark.parametrize('bad', ['cov0', 'R', 'Q'])
def test_unsupported_kalman_covariance_is_refused(bad):
    args = dict(y=[[0.]], A=[[1.]], Q=[[0.]], H=[[1.]], R=[[2.]], mean0=[0.], cov0=[[2.]])
    args[bad] = [[-1.]]
    with pytest.raises(Refusal):
        filter_smooth(**args)


def test_kalman_zero_process_noise_and_missing_observation():
    result = filter_smooth([[np.nan],[3.]], [[1.]], [[0.]], [[1.]], [[2.]], [0.], [[1.]])
    np.testing.assert_allclose(result['mean'], [[1.], [1.]])
    np.testing.assert_allclose(result['covariance'], [[[2/3]], [[2/3]]])
