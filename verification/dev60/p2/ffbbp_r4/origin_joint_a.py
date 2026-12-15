"""Reference A joint latent-nuisance and origin inference, exact rational.

The origin signature is a *mark multiset for every labelled potential target*
for each observed sensor. ``None`` denotes an absent target; the empty tuple
``()`` denotes a present target which returned zero measurements. Clutter counts
are uniquely determined by subtracting these multisets from the observed marks.
These are unlabeled mark-count origins, not independently distinguishable record
identities; the underlying A likelihood uses record-index injections with correct
factorial accounting. Sensor observations at one physical epoch share ONE z.

This is a bounded enumeration reference, NOT general PMBM recursion, scientific
qualification, or an operational source / identity assertion.
"""
from __future__ import annotations
from collections import defaultdict
from fractions import Fraction as Q
from itertools import product
from math import prod
from .model import ABSENT, ModelError, prob, validate_opportunities
from .reference_a import solve_a, observation_factor, assignment_terms


def sensor_origin_coefficients_a(world, sensor, marks, h, z, xs):
    """Map labelled target multiset returns -> void-excluded Janossy coefficient."""
    out = defaultdict(lambda: Q(0))
    for assignment, mass in assignment_terms(world, sensor, marks, h, z, xs):
        signature = []
        for label, x in zip(world.labels, xs):
            if x == ABSENT:
                signature.append(None)
                continue
            indices = assignment[label]
            if indices is None:
                signature.append(())
            elif isinstance(indices, int):
                signature.append((marks[indices],))
            else:
                signature.append(tuple(sorted(marks[j] for j in indices)))
        out[tuple(signature)] += mass
    return dict(out)


def scan_origin_coefficients_a(world, epoch, state):
    """Unnormalized joint p(z, origin-key, reported scan | physical state).

    The output factors out only the state-independent Poisson clutter void.
    Key: (shared_nuisance, ((sensor_name, label_returns_tuple), ...)).
    """
    h, xs = state
    if not world.state_valid(state):
        raise ModelError('INVALID_PHYSICAL_STATE')
    result = defaultdict(lambda: Q(0))
    for z, pz in world.nuisance_prior.items():
        scalar = prob(pz)
        observed = []
        for opp in sorted(epoch, key=lambda p: p.sensor):
            sensor = world.sensor(opp.sensor)
            if opp.status == 'unavailable':
                continue
            m = prob(sensor.missing[h,z])
            if opp.status == 'scheduled_missing':
                scalar *= m
            elif opp.status == 'observed':
                scalar *= 1 - m
                observed.append((opp.sensor, sensor_origin_coefficients_a(
                    world, sensor, opp.marks, h, z, xs)))
            else:
                raise ModelError('INVALID_OPPORTUNITY_STATUS')
        if scalar == 0:
            continue
        # Recursively build the cross-sensor origin product CONDITIONAL ON z.
        partial = {(): scalar}
        for sensor_name, marginal in observed:
            expanded = defaultdict(lambda: Q(0))
            for prefix, prior_mass in partial.items():
                for signature, weight in marginal.items():
                    if weight:
                        expanded[prefix + ((sensor_name,signature),)] += prior_mass*weight
            partial = dict(expanded)
        for origins, w in partial.items():
            if w:
                result[(z, origins)] += w
    return dict(result)


def epoch_joint_posterior_a(world, epochs):
    """One joint p(physical state, z, all same-epoch origins | all scans) per epoch."""
    solution = solve_a(world,epochs)
    answer = []
    for t, epoch in enumerate(epochs):
        posterior = defaultdict(lambda: Q(0))
        for state, smooth_mass in solution['smoothed'][t].items():
            if not smooth_mass:
                continue
            normalizer = observation_factor(world, epoch, state)
            if normalizer <= 0:
                raise ModelError('POSITIVE_STATE_ZERO_SCAN_MASS_REFUSE')
            for (z, origins), w in scan_origin_coefficients_a(world,epoch,state).items():
                posterior[(state, z, origins)] += smooth_mass*w/normalizer
        if sum(posterior.values(),Q(0)) != 1:
            raise ModelError('JOINT_EPOCH_NORMALIZATION_REFUSE')
        answer.append(dict(posterior))
    return tuple(answer)


def history_joint_posterior_a(world, epochs, max_entries=20000):
    """Fully materialized p(path, z_0:T, origins_0:T | Y) for a *tiny* world.

    Returns nothing unless the entire support fits the declared budget and its
    full rational probability mass sums to 1. Never return a truncated, silently
    renormalized physical/origin distribution.
    """
    if type(max_entries) is not int or max_entries < 1:
        raise ModelError('INVALID_JOINT_HISTORY_BUDGET')
    solution = solve_a(world, epochs)
    cache = {}
    support = 0
    for path, path_p in solution['paths'].items():
        if not path_p:
            continue
        normalized = []
        for t,state in enumerate(path):
            key=(t,state)
            if key not in cache:
                denom = observation_factor(world,epochs[t],state)
                if denom<=0:
                    raise ModelError('POSITIVE_PATH_ZERO_SCAN_MASS_REFUSE')
                terms = scan_origin_coefficients_a(world,epochs[t],state)
                if sum(terms.values(),Q(0))!=denom:
                    raise ModelError('ORIGIN_PARTITION_MASS_REFUSE')
                cache[key] = tuple((k,v/denom) for k,v in terms.items() if v)
            normalized.append(cache[key])
        n=prod(len(c) for c in normalized)
        support+=n
        if support>max_entries:
            raise ModelError('JOINT_HISTORY_BUDGET_EXCEEDED')
    joint={}
    for path,path_p in solution['paths'].items():
        if not path_p:continue
        all_epoch_choices=(cache[t,state] for t,state in enumerate(path))
        for entries in product(*all_epoch_choices):
            suffix=tuple(key for key,weight in entries)
            p=path_p*prod((weight for key,weight in entries),start=Q(1))
            if p: joint[(path,suffix)] = p
    if len(joint)>max_entries or sum(joint.values(),Q(0))!=1:
        raise ModelError('JOINT_HISTORY_NORMALIZATION_REFUSE')
    return joint
