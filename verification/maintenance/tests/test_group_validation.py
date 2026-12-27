"""Warm and cold transition caches obey the same world schema."""
from dataclasses import replace

import pytest

from ffbbp import interacting_group as group
from ffbbp import interacting_group_reference as alternate
from ffbbp import multisensor_group as multi
from ffbbp import variable_group as variable
from ffbbp.common import Refusal
from ffbbp.interacting_group_backward import ExactFiniteGroupTransitionDensity


@pytest.mark.parametrize('value', [False, 0.0])
def test_validate_even_on_cache_hits(value):
    model = group.demo_model()
    fixed = (0, (0, -1), ((0,),), (0, -1))
    invalid = (value, *fixed[1:])
    density = ExactFiniteGroupTransitionDensity(model)
    for operation in (model.transition_events, model.transitions, density.initial_event,
                      lambda x: alternate.independent_transition_events(model, x)):
        assert operation(fixed)
        with pytest.raises(Refusal):
            operation(invalid)
    varying = variable.demo_model()
    assert varying.population_kernel((0, 1, ((0, 0, 0),), ((0,),)))
    with pytest.raises(Refusal):
        varying.population_kernel((value, 1, ((0, 0, 0),), ((0,),)))


@pytest.mark.parametrize('member', [False, 0., -1])
def test_noninteger_or_negative_members_are_never_valid(member):
    assert multi.all_partitions((0,)) == (((0,),),)
    with pytest.raises(Refusal):
        multi.all_partitions((member,))
    with pytest.raises(Refusal):
        multi.canonical_partition(((member,),))


def test_empty_block_refused_before_ordering():
    with pytest.raises(Refusal):
        multi.canonical_partition(((0,), ()))


def test_cached_transition_maps_are_not_caller_mutable():
    model = group.demo_model()
    state = (0, (0, -1), ((0,),), (0, -1))
    density = ExactFiniteGroupTransitionDensity(model)
    for operation in (density.initial_event, lambda x: alternate.independent_transition_events(model, x)):
        first = operation(state)
        first.clear()
        assert operation(state)


@pytest.mark.parametrize('weights', [(1.,), (.5, .5), (.25,)*4])
def test_stay_split_merge_arity(weights):
    with pytest.raises(Refusal):
        replace(group.demo_model(), group_event_weights=weights)
    with pytest.raises(Refusal):
        replace(variable.demo_model(), group_event_weights=weights)


@pytest.mark.parametrize('weights', [(1.,), (.5, .25, .25)])
def test_binary_clutter_mix_arity(weights):
    with pytest.raises(Refusal):
        replace(group.demo_model().sensors[0], clutter_mix=weights)
