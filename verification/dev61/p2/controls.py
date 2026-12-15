"""Small exact-law checks for the DEV61 R4 edition. All data are synthetic."""
from dataclasses import replace
from decimal import Decimal, Inexact, ROUND_UP, localcontext
from fractions import Fraction as F
import math

import pytest

from ffbbp.p2_r4_finite_h_gateway import PROFILE, SOURCE_ROLE, solve_reference
from ffbbp_r4.fixtures import build_world
from ffbbp_r4.model import ModelError, Opportunity
from ffbbp_r4.reference_a import solve_a
from ffbbp_r4.reference_b import solve_b


def world_for(missing, rate=F(0)):
    # With no detections, every observed mark must come from clutter.
    world = build_world(labels=('A',), sensors=('s1',), fields=('quiet',), nuisances=('low',))
    s = world.sensors[0]
    sensor = replace(s, missing={('quiet', 'low'): missing},
                     detect=dict.fromkeys(s.detect, F(0)), clutter={'x': rate, 'y': F(0)})
    return replace(world, sensors=(sensor,)).validate()


def gateway(world, epochs):
    return solve_reference(profile_id=PROFILE, source_role=SOURCE_ROLE, world=world,
                           epochs=epochs, include_full_joint_history=True)


MISSING = ((Opportunity('s1', 'scheduled_missing'),),)


def check(world, epochs, q, rate, prior):
    # Independent log difference, with 800 digits to retain the smallest
    # near-one displacement in this suite. Avoid huge exponentials.
    with localcontext() as ctx:
        ctx.prec = 800
        v = Decimal(rate.numerator) / Decimal(rate.denominator)
        expected = Decimal(q.numerator).ln() - Decimal(q.denominator).ln() - v
        display = float(q) if rate == 0 else (
            0.0 if v > 2000 else float(Decimal(q.numerator) * (-v).exp() / q.denominator))
    for fn in (solve_a, solve_b):
        answer = fn(world, epochs)
        assert answer['paths'] == prior
        assert answer['evidence_poly'] == q and answer['void_rate'] == rate
        assert answer['log_evidence'].hex() == float(expected).hex()
        assert math.isfinite(answer['log_evidence'])
        assert answer['evidence_float'] == display
    routed = gateway(world, epochs)
    assert routed['evidence_polynomial'] == q and routed['clutter_void_rate'] == rate
    assert routed['physical_path_posterior'] == prior
    assert sum(routed['joint_full_history'].values()) == 1
    assert not routed['real_source_admitted']


def _log10_bounds():
    # log(10) = 3 log(2) + log(5/4) = 6 atanh(1/3) + 2 atanh(1/9).
    # All coefficients are positive. Bound the remainder by a geometric sum.
    lo = tail = F(0)
    for z, weight in ((F(1, 3), 6), (F(1, 9), 2)):
        lo += weight * sum(z**i / i for i in range(1, 64, 2))
        tail += weight * z**65 / (65 * (1 - z*z))
    return lo, lo + tail


@pytest.mark.parametrize('exponent', [3, 300, 323, 324, 400, 10000])
def test_positive_evidence_at_all_scales(exponent):
    q = F(1, 10**exponent)
    world = world_for(q)
    lo, hi = _log10_bounds()
    result = solve_b(world, MISSING)['log_evidence']
    assert float(-exponent * hi) == result == float(-exponent * lo)
    check(world, MISSING, q, F(0), {(s,): world.initial_probability(s) for s in world.states()})


@pytest.mark.parametrize('exponent', [30, 300, 323, 400])
def test_near_one_retains_the_log(exponent):
    delta = F(1, 10**exponent)
    q = 1 - delta
    world = world_for(q)
    check(world, MISSING, q, F(0), {(s,): world.initial_probability(s) for s in world.states()})
    # Integrate 1/(1-t) on [0,delta]. Both rational bounds round alike.
    assert float(-delta / q) == solve_a(world, MISSING)['log_evidence'] == float(-delta)


@pytest.mark.parametrize('q', [F(1), F(3, 7), F(1, 2**1075), F(3, 2**1075)])
def test_exact_and_halfway_evidence(q):
    world = world_for(q)
    check(world, MISSING, q, F(0), {(s,): world.initial_probability(s) for s in world.states()})


def test_underflow_after_composition():
    q = F(1, 10**180)
    world = world_for(q)
    prior = {(s, t): world.initial_probability(s) * world.transition_probability(s, t)
             for s in world.states() for t in world.states()}
    check(world, MISSING * 2, q*q, F(0), prior)


def test_small_state_dependent_likelihood():
    world = build_world(labels=('A',), sensors=('s1',), nuisances=('low',))
    unit = F(1, 10**400)
    missing = {('quiet', 'low'): unit, ('active', 'low'): 3*unit}
    world = replace(world, sensors=(replace(world.sensors[0], missing=missing),))
    posterior = {(s,): world.initial_probability(s) * missing[s[0], 'low'] / (2*unit)
                 for s in world.states()}
    check(world, MISSING, 2*unit, F(0), posterior)


@pytest.mark.parametrize('rate,count', [(F(1, 3), 1), (F(749), 1), (F(10**140), 3),
                                         (F(1, 2**1075), 0)])
def test_report_includes_void_rate_before_rounding(rate, count):
    world = world_for(F(0), rate)
    epochs = ((Opportunity('s1', 'observed', ('x',)*count),),)
    q = rate**count / math.factorial(count)
    check(world, epochs, q, rate, {(s,): world.initial_probability(s) for s in world.states()})


@pytest.mark.parametrize('fn', [solve_a, solve_b, gateway])
def test_only_zero_likelihood_uses_zero_evidence_refusal(fn):
    with pytest.raises(ModelError, match='^ZERO_EVIDENCE_REFUSE$'):
        fn(world_for(F(0)), MISSING)
    with pytest.raises(ModelError, match='^EVIDENCE_LOG_OUT_OF_RANGE$'):
        fn(world_for(F(0), F(10**400)), ((Opportunity('s1', 'observed'),),))


def test_decimal_context_does_not_change_the_answer():
    world = world_for(F(1, 10**400))
    answer = solve_b(world, MISSING)
    with localcontext() as ctx:
        ctx.prec = 3
        ctx.rounding = ROUND_UP
        ctx.traps[Inexact] = True
        assert solve_a(world, MISSING)['log_evidence'] == answer['log_evidence']
        assert ctx.prec == 3 and ctx.traps[Inexact]

@pytest.mark.parametrize('digits', [30, 80, 160, 162])
def test_cancellation_between_log_and_rate(digits):
    from ffbbp_r4.evidence import displays

    t = F(1, 10**digits)
    # Alternating-series bounds for log(1+t) - t, including subnormals.
    lo = -t*t/2
    hi = lo + t**3/3
    value, log_value = displays(1 + t, t)
    assert float(lo).hex() == log_value.hex() == float(hi).hex()
    assert value == 1.0


def test_refuse_unresolved_midpoint_without_fabricating_zero():
    from ffbbp_r4.evidence import displays

    with localcontext() as ctx:
        # Put log(1/2) - V within 10**-1799 of a binary64 midpoint.
        ctx.prec = 1800
        rate = 1 + F(1, 2**53) - F(Decimal(2).ln())
    with pytest.raises(ModelError, match='^EVIDENCE_ROUNDING_BUDGET_EXCEEDED$'):
        displays(F(1, 2), rate)
