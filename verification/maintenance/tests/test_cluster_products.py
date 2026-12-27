"""One-mark likelihoods with nonrepresentable intermediate products."""
import math

import pytest

from ffbbp.common import NumericInconclusive, digest
from ffbbp import finite_extent_reference as finite
from ffbbp.finite_extent_pmbm import FiniteExtentClusterPMBM
from ffbbp.gaussian_model import GaussianModel, gaussian_example
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity
from ffbbp.gaussian_multireturn_pmbm import GaussianClusterPMBM
from ffbbp import gaussian_multireturn_reference as gaussian


EVENT = GaussianSensorOpportunity(0, 'A', 'a', digest('a'), .5, ((0.,),))
EPOCH = GaussianPhysicalEpoch(0, 0., 1., (EVENT,))


@pytest.mark.parametrize('beta,rate,variance,mean,clutter', [
    (1e50, 1e-300, 1., 11., 1e-277),     # rate * mark density underflows
    (1e-220, 1e-120, 1e-160, 0., 1e-260),  # beta * rate underflows
])
def test_one_mark_log_evidence_and_origin(beta, rate, variance, mean, clutter):
    model = GaussianModel(dict(
        gaussian_example(X=1).to_dict(), birth=[[beta]], birth_means=[[mean]],
        birth_covariances=[[[variance/2]]], observation_covariance=[[variance/2]],
        clutter_covariances=[[[1.]]], clutter_rate=clutter))
    profile = gaussian.PoissonReturnProfile({'a': rate})
    # Analytic scalar model, using logarithms independently of all three paths.
    log_target = math.log(beta) + math.log(rate) - rate - mean**2/(2*variance)
    log_target -= .5 * math.log(2*math.pi*variance)
    log_clutter = math.log(clutter) - .5 * math.log(2*math.pi)
    fraction = 1/(1+math.exp(log_clutter-log_target))
    log_evidence = log_target - math.log(fraction) + beta*math.expm1(-rate) - clutter
    for likelihood in gaussian.likelihood_a, gaussian.likelihood_b:
        result = likelihood(model, [EPOCH], [[0.]], profile)
        assert math.isclose(result['target_block_weights']['1'], math.exp(log_target), rel_tol=5e-13)
        assert result['log_evidence'] == pytest.approx(log_evidence, abs=1e-12)
    tracker = GaussianClusterPMBM(model, profile)
    tracker.update_batch(EPOCH, [0.])
    assert tracker.log_evidence == pytest.approx(log_evidence, abs=1e-12)
    assert len(tracker.hypotheses) == 2
    assert sum(h.weight for h in tracker.hypotheses if h.tracks) == pytest.approx(fraction, abs=1e-12)


@pytest.mark.parametrize('target', [True, False])
def test_positive_finite_intensity_outside_range_is_not_impossible(target):
    sensor = dict(return_rates=[[1e-300 if target else 1.]], mark_offsets=[[[0.]]],
                  measurement_covariance=[[.5]], clutter_rate=1. if target else 1e-300,
                  clutter_mean=[0. if target else 11.], clutter_covariance=[[1.]])
    model = finite.FiniteExtentModel(dict(
        model_kind=finite.FiniteExtentModel.model_kind, id='range',
        site_centers=[[11. if target else 0.]], extent_covariances=[[[.5]]],
        birth_intensity=[2.], survival=[.5], transition=[[1.]], sensors={'A': sensor}))
    for likelihood in finite.likelihood_a, finite.likelihood_b:
        with pytest.raises(NumericInconclusive, match='mark intensity'):
            likelihood(model, [EPOCH])
    tracker = FiniteExtentClusterPMBM(model)
    before = tracker.state_dict()
    with pytest.raises(NumericInconclusive, match='mark intensity'):
        tracker.update_batch(EPOCH)
    assert tracker.state_dict() == before


def test_true_zero_return_rate_still_selects_clutter():
    model = gaussian_example(X=1)
    tracker = GaussianClusterPMBM(model, gaussian.PoissonReturnProfile({'a': 0.}))
    tracker.update_batch(EPOCH, [0.])
    assert len(tracker.hypotheses) == 1
    assert not tracker.hypotheses[0].tracks
