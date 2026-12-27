"""Small analytic controls for finite-state group marks and membership."""
from dataclasses import replace
import math

import pytest

from ffbbp import continuous_influence as continuous
from ffbbp import continuous_influence_reference as quadrature
from ffbbp import interacting_group as group
from ffbbp import interacting_group_reference as alternate
from ffbbp import interacting_group_smoothing_reference as smoother
from ffbbp import multisensor_group as multi
from ffbbp import variable_group as variable
from ffbbp.common import NumericInconclusive
from ffbbp.multisensor_group import ObservationOpportunity, PhysicalEpoch, SensorLaw


def synthetic():
    # One certain target. Either field strongly favors a mark of one.
    fields = tuple((v, 0.) for v in (40., 41.))
    sensor = SensorLaw('A', (.5,), (.5,), math.exp(-40), (1., 0.), 1.)
    model = group.InteractingGroupModel(
        ('x',), fields, (.5, .5), ((1., 0.), (0., 1.)), 1, (1.,), (1.,),
        (1.,), ((1.,),), ((1., 0.), (.5, .5)), (1., 0.), ((1., 0.), (0., 1.)), (sensor,))
    obs = ObservationOpportunity('A', 'id', 'ACTIVE', (0,), source_sha256='1'*64)
    return model, PhysicalEpoch(0, 0., (obs,))


def likelihood(v):
    # The observed zero is a detection with no clutter or a miss with one clutter.
    rate = math.exp(-40)
    return .5 * math.exp(-rate) * (1/(1+math.exp(v)) + rate)


def test_one_zero_changes_both_filter_and_smoothed_posterior():
    model, epoch = synthetic()
    expected = likelihood(40)/(likelihood(40) + likelihood(41))
    for algorithm in ('A', 'B'):
        report = group.ExactInteractingGroupFilter(model).run([epoch], algorithm=algorithm)
        assert report['field_posterior']['0'] == pytest.approx(expected, rel=1e-14)
    for check in (smoother.exact_forward_backward, smoother.exhaustive_full_history):
        states = check(model, [epoch])['states'][0]
        assert sum(p for s, p in states.items() if s[0] == 0) == pytest.approx(expected, rel=1e-14)


def finite_model(model):
    return multi.FiniteGroupFieldModel(
        model.entity_ids, model.field_values, model.field_initial, model.field_transition,
        1, (.5,), (1.,), (.5,), model.motion_transition, ((1., 0.),), model.sensors,
        birth_field_gain=1., survival_field_gain=1.)


@pytest.mark.parametrize('previous', [None, (0, (0,), ((0,),))])
def test_shifted_birth_and_survival_retain_absence(previous):
    model, _ = synthetic()
    weights = finite_model(model).transitions(previous)
    q = 1/(1+math.exp(40))
    assert weights.get((0, (-1,), ()), 0.) == pytest.approx(q*(.5 if previous is None else 1.), rel=1e-14, abs=0)


@pytest.mark.parametrize('field', [0, 1])
def test_both_origin_algorithms_and_independent_emissions(field):
    model, epoch = synthetic()
    expected = pytest.approx(likelihood(40+field), rel=1e-14, abs=0)
    fixed = (field, (0,), ((0,),), (0,))
    assert alternate.independent_epoch_likelihood(model, fixed, epoch) == expected
    varying = replace(variable.demo_model(), site_count=1, field_values=model.field_values,
                      birth_site=(1.,), motion_transition=model.motion_transition,
                      survival_by_site=(1.,), sensors=model.sensors)
    base = replace(continuous.demo_model().base, site_count=1, birth_site=(1.,),
                   field_values=tuple((2*v, 0.) for v, _ in model.field_values),
                   motion_transition=model.motion_transition, survival_by_site=(1.,), sensors=model.sensors)
    real = replace(continuous.demo_model(), base=base)
    w = (.5, .5)
    assert quadrature._obs_prob(real, field, 0, w, epoch) == expected
    for algorithm in ('A', 'B'):
        assert group.epoch_likelihood(model, fixed, epoch, algorithm) == expected
        assert multi.epoch_likelihood(finite_model(model), fixed[:3], epoch, algorithm) == expected
        assert variable.epoch_likelihood(varying, (field, 1, ((0, 0, 0),), ((0,),)), epoch, algorithm) == expected
        assert continuous.epoch_likelihood(real, (field, 1, ((0, 0, w),), ((0,),)), epoch, algorithm) == expected


def test_structural_zeros_and_unrepresentable_positive_outcomes():
    model, _ = synthetic()
    state = (0, (0,), ((0,),), (0,))
    sensor = replace(model.sensors[0], field_gain=100.)
    for mark in (0., 1.):
        certain = replace(sensor, mark_one_by_state=(mark,))
        assert model.sensor_outcomes(state, 0, certain) == ((-1, .5), (0, .5*(1-mark)), (1, .5*mark))
    assert model.sensor_outcomes(state, 0, replace(sensor, detection_by_state=(0.,))) == ((-1, 1.), (0, 0.), (1, 0.))
    with pytest.raises(NumericInconclusive):
        model.sensor_outcomes(state, 0, sensor)
