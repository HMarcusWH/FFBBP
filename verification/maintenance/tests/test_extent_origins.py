"""Finite-extent origin weights must include the PPP path before rounding."""
from fractions import Fraction
import math

import pytest

from ffbbp.common import NumericInconclusive, digest
from ffbbp.finite_extent_pmbm import FiniteExtentClusterPMBM
from ffbbp.finite_extent_reference import FiniteExtentModel, likelihood_a, likelihood_b
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity


def case(center, *, birth=20., rate=10., clutter=2.5e-323):
    sensor = dict(return_rates=[[rate]], mark_offsets=[[[0.]]],
                  measurement_covariance=[[.5]], clutter_rate=clutter,
                  clutter_mean=[0.], clutter_covariance=[[1.]])
    model = FiniteExtentModel(dict(
        model_kind=FiniteExtentModel.model_kind, id='four-opportunities',
        site_centers=[[center]], extent_covariances=[[[.5]]],
        birth_intensity=[birth], survival=[.5], transition=[[1.]],
        sensors={name: sensor for name in 'ABCD'}))
    ops = tuple(GaussianSensorOpportunity(0, name, name.lower(), digest(name), .5,
                                          ((0.,),) if name == 'A' else ()) for name in 'ABCD')
    return model, GaussianPhysicalEpoch(0, 0., 1., ops)


def test_positive_origin_survives_intermediate_underflow():
    model, epoch = case(37.6)
    # The mark has positive density. The path multiplier alone is below
    # half the smallest subnormal. The complete term rounds to seven units.
    mark = 10. * math.exp(-.5 * 37.6**2) / math.sqrt(2 * math.pi)
    multiplier = Fraction(mark) * Fraction(math.exp(-40.))
    assert float(multiplier) == 0.
    target = float(20 * multiplier)
    clutter = 2.5e-323 / math.sqrt(2 * math.pi)
    assert Fraction(target) / Fraction(clutter) == Fraction(7, 2)
    tracker = FiniteExtentClusterPMBM(model)
    tracker.update_batch(epoch)
    summary = tracker.summary()
    assert summary['expected_detected_history_count'] == 7/9
    for likelihood in likelihood_a, likelihood_b:
        result = likelihood(model, [epoch])
        assert result['target_block_weights']['1'] == target
        assert result['log_evidence'] == tracker.log_evidence
    replay = tracker.verify_checkpoint(model, tracker.checkpoint())
    assert replay.state_dict() == tracker.state_dict()


@pytest.mark.parametrize('center,birth', [(37.7, 20.), (0., 5e-324)])
def test_positive_origin_outside_range_refuses_atomically(center, birth):
    # The first case loses a target term, the second loses a live PPP path.
    model, epoch = case(center, birth=birth, clutter=1.)
    tracker = FiniteExtentClusterPMBM(model)
    before = tracker.state_dict()
    with pytest.raises(NumericInconclusive):
        tracker.update_batch(epoch)
    assert tracker.state_dict() == before


def test_structural_zero_is_still_supported():
    model, epoch = case(0., rate=0., clutter=1.)
    tracker = FiniteExtentClusterPMBM(model)
    tracker.update_batch(epoch)
    assert tracker.summary()['expected_detected_history_count'] == 0.
    assert tracker.summary()['ppp_live_mass'] == 20.


@pytest.mark.parametrize('evaluate', [likelihood_a, likelihood_b])
def test_unrepresentable_positive_block_cannot_be_ignored(evaluate):
    model, epoch = case(37.7, clutter=1.)
    with pytest.raises(NumericInconclusive):
        evaluate(model, [epoch])


@pytest.mark.parametrize('evaluate', [likelihood_a, likelihood_b])
def test_zero_target_rate_is_a_structural_zero(evaluate):
    model, epoch = case(0., rate=0., clutter=1.)
    result = evaluate(model, [epoch])
    assert result['target_block_weights']['1'] == 0.
