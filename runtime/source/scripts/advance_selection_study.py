"""Private study of a four-epoch synthetic sampler policy, with finite reference."""
from __future__ import annotations

import argparse
from itertools import product
import json
import math
from pathlib import Path
from statistics import mean, median
from time import perf_counter
import tracemalloc

import numpy as np

from ffbbp.advance_dynamic import Kernel, LAW, demo_model, infer, synthetic_epoch, validate
from ffbbp.common import BudgetExceeded, NumericInconclusive, Refusal, digest
from ffbbp.advance_selection import METRICS, SCHEMA, _check_profile, _scope, choose_sampler, designs, environment
from ffbbp.variable_group import epoch_likelihood
from ffbbp_research_reference.advance_dynamic_oracle import _population, batch_reference, differences


def finite_reference(model, epochs):
    """Sum the discrete model with exactly two O readings, without path truncation.

    Condition on the sequence of centroid sites and on the state at the
    first reading. The entire bivariate GP density is then a local factor
    at the second reading. Each row of the HMM recursion is one possible
    first-reading state. All transitions are from the finite B016 law.
    """
    gp = Kernel()
    validate(model, epochs, gp, 'SYNTHETIC_DEVELOPMENT')
    active = [i for i, ep in enumerate(epochs) if ep.o.status == 'ACTIVE']
    if model != demo_model(continuous=False) or len(active) != 2:
        raise Refusal('two-ordinal finite reference with two active O observations only')
    first, last = active
    n = len(epochs)
    tags = ('STAY', 'SPLIT', 'MERGE')
    root = tuple(model.group.transition_events(None))
    worlds = sorted({s for u, _, _ in root for s, _, _ in model.group.transition_events(u)})
    index = {s: i for i, s in enumerate(worlds)}
    k = len(index)
    init = np.zeros((3, k))
    trans = np.zeros((3, k, k))
    for world, tag, p in root:
        init[tags.index(tag), index[world]] += p
    for i, old in enumerate(worlds):
        for world, tag, p in model.group.transition_events(old):
            trans[tags.index(tag), i, index[world]] += p
    prior, T = init.sum(axis=0), trans.sum(axis=0)
    if abs(prior.sum()-1) > 1e-12 or max(abs(T.sum(axis=1)-1)) > 1e-12:
        raise NumericInconclusive('transition reference incomplete')
    paths = (prior > 0).astype(np.int64)
    for _ in range(1, n):
        paths = paths @ (T > 0)
    rate, pred, site = np.asarray([_population(model, s) for s in worlds]).T
    local = np.empty((n, k))
    for t, ep in enumerate(epochs):
        local[t] = [epoch_likelihood(model.group, s, ep.h, 'A') for s in worlds]
        if ep.c.status == 'ACTIVE':
            lam = rate * ep.c.exposure
            local[t] *= np.exp(-lam) * lam**ep.c.count / math.factorial(ep.c.count)
    times = [e.event_time for e in epochs]
    dtime2 = (np.subtract.outer(times, times) / gp.seconds)**2
    noise = np.diag([epochs[i].o.variance for i in active])
    states, events = np.zeros((n, k)), np.zeros((n, len(tags)))
    m, second = np.zeros(n), np.zeros((n, n))
    for xs in product(np.unique(site), repeat=n):
        G = gp.variance * np.exp(-.5 * (dtime2 + (np.subtract.outer(xs, xs)/gp.metres)**2))
        V = G[np.ix_(active, active)] + noise
        cross = G[:, active]
        gain = np.linalg.solve(V, cross.T).T
        cov = G - gain @ cross.T
        # The first reading's state indexes rows and the second's indexes columns.
        choices = np.flatnonzero(site == xs[first])
        residuals = np.stack(np.broadcast_arrays(
            epochs[first].o.reading - pred[choices, None],
            epochs[last].o.reading - pred[None, :]), axis=-1)
        q = np.sum((residuals @ np.linalg.inv(V)) * residuals, axis=-1)
        density = np.exp(-.5*q) / (2*math.pi*math.sqrt(np.linalg.det(V)))
        factors = [local[t] * (site == x) for t, x in enumerate(xs)]
        factors[first] = factors[first] * (choices[:, None] == np.arange(k))
        factors[last] = factors[last] * density
        alpha = [np.broadcast_to(prior * factors[0], density.shape)]
        for t in range(1, n):
            alpha.append((alpha[-1] @ T) * factors[t])
        beta = np.ones_like(density)
        for t in reversed(range(n)):
            joint = alpha[t] * beta
            states[t] += joint.sum(axis=0)
            if t == last:
                # Total covariance. Use the same joint mass for all GP moments.
                r = residuals.reshape(-1, 2)
                w = joint.ravel()
                m += gain @ (w @ r)
                second += w.sum()*cov + gain @ ((r.T*w) @ r) @ gain.T
            suffix = factors[t] * beta
            if t:
                events[t] += [np.sum((alpha[t-1] @ a) * suffix) for a in trans]
                beta = suffix @ T.T
            else:
                events[0] += init @ suffix.sum(axis=0)
    z = states[0].sum()
    if (not 0 < z < math.inf or not np.allclose(states.sum(axis=1)/z, 1, atol=1e-11, rtol=0)
            or not np.allclose(events.sum(axis=1)/z, 1, atol=1e-11, rtol=0)):
        raise NumericInconclusive('finite reference normalization failed')
    m /= z
    counts = np.asarray([len(s[2]) for s in worlds])
    fields = np.asarray([s[0] for s in worlds])
    joined = np.asarray([any(len(group) > 1 for group in s[3]) for s in worlds])
    rows = [dict(cardinality={str(i): float(w[counts == i].sum()) for i in range(3)},
                 field={str(i): float(w[fields == i].sum()) for i in range(2)},
                 group_events=dict(zip(tags, e.tolist())), p_joined=float(w[joined].sum()))
            for w, e in zip(states/z, events/z)]
    return dict(model_sha256=digest([LAW, model, gp]), observations_sha256=digest(epochs),
                paths=int(paths.sum()), log_evidence=math.log(z), smoothed=rows,
                gp_at_latent_centroids=dict(mean=m.tolist(),
                    covariance=(second/z - np.outer(m, m)).tolist()))


def fixtures():
    e = synthetic_epoch
    return {
        'calibration': {
            'intermittent': (
                e(0, marks=(1, 0), count=2, reading=.5),
                e(1, marks=None, count=0, reading=None),
                e(2, marks=(0,), count=1, reading=-.8, variance=.35),
                e(3, marks=(), count=None, reading=None)),
            'concentrated': (
                e(0, marks=(1, 1), count=3, reading=None),
                e(1, marks=(0, 1), count=5, reading=1.6, variance=.15),
                e(2, marks=(0,), count=2, reading=None),
                e(3, marks=(1, 1, 0), count=4, reading=1.4, variance=.1))},
        'held_out': {
            'reversal': (
                e(0, marks=(1, 1), count=5, reading=1.2, variance=.16),
                e(1, marks=(1,), count=2, reading=None),
                e(2, marks=(), count=0, reading=None),
                e(3, marks=(0,), count=0, reading=-.7, variance=.2)),
            'gap': (
                e(0, marks=(0,), count=2, reading=None),
                e(1, marks=None, count=1, reading=.7, variance=.4),
                e(2, marks=(1, 1), count=None, reading=1.1, variance=.3),
                e(3, marks=(1, 0), count=3, reading=None))},
    }


def stats(xs):
    return dict(mean=mean(xs), median=median(xs), p95=sorted(xs)[math.ceil(.95*len(xs))-1],
                maximum=max(xs))


def _measure_peak(fn, expected):
    tracemalloc.start()
    try:
        trial = fn()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    if digest(trial) != expected:
        raise NumericInconclusive('separate allocation repeat changed result')
    return peak


def benchmark(model, epochs, seeds):
    _scope(model, epochs, 'SYNTHETIC_DEVELOPMENT')
    configs = designs()
    oracle = finite_reference(model, epochs)
    oracle_hash = digest(oracle)
    oracle_times = []
    for _ in range(3):
        start = perf_counter()
        repeat = finite_reference(model, epochs)
        oracle_times.append(perf_counter()-start)
        if digest(repeat) != oracle_hash:
            raise NumericInconclusive('unstable finite reference')
    oracle_peak = _measure_peak(lambda: finite_reference(model, epochs), oracle_hash)
    warm = {k: infer(model, epochs, seed=seeds[0]-1, **cfg) for k, cfg in configs.items()}
    if warm['graph_default'] != infer(model, epochs, seed=seeds[0]-1):
        raise Refusal('configured graph differs from infer default')
    del warm
    trials = {k: [] for k in configs}
    order = list(configs)
    for i, seed in enumerate(seeds):
        r = i % len(order)
        for label in order[r:]+order[:r]:
            start = perf_counter()
            result = infer(model, epochs, seed=seed, **configs[label])
            duration = perf_counter()-start
            work = result['work']
            if work['target_evaluations'] != (2048 if label == 'bootstrap_512' else 4096):
                raise NumericInconclusive('wrong logical work')
            trials[label].append(dict(seed=seed, seconds=duration, errors=differences(result, oracle),
                physical_calls=work['physical_target_evaluations'], target_calls=work['target_evaluations'],
                result_sha256=digest(result), posterior_sha256=result['posterior_sha256']))
    summary = {}
    for label, rows in trials.items():
        for row in (rows[0], rows[-1]):
            row['peak_traced_bytes'] = _measure_peak(
                lambda: infer(model, epochs, seed=row['seed'], **configs[label]), row['result_sha256'])
        summary[label] = dict(seconds=stats([r['seconds'] for r in rows]),
            peak_traced_bytes=max(r.get('peak_traced_bytes', 0) for r in rows),
            errors={k: stats([r['errors'][k] for r in rows]) for k in METRICS})
    return dict(observations_sha256=digest(epochs), oracle=oracle, oracle_sha256=oracle_hash,
                reference_seconds=oracle_times, reference_peak_traced_bytes=oracle_peak,
                summary=summary, trials=trials)


def calibrate(cases):
    """Use only the calibration cases. Maxima across cases protect the smaller subgroup."""
    ids = sorted(r['observations_sha256'] for r in cases.values())
    sets = {tuple(r['seed'] for r in rows)
            for case in cases.values() for rows in case['trials'].values()}
    if len(sets) != 1:
        raise Refusal('unpaired design seeds')
    seeds = sets.pop()
    if len(set(seeds)) != len(seeds):
        raise Refusal('duplicate seeds')
    estimates = {}
    for label in designs():
        rows = [c['summary'][label] for c in cases.values()]
        estimates[label] = dict(p95_seconds=max(v['seconds']['p95'] for v in rows),
            peak_traced_bytes=max(v['peak_traced_bytes'] for v in rows),
            p95_error={k: max(v['errors'][k]['p95'] for v in rows) for k in METRICS})
    profile = dict(schema=SCHEMA, environment=environment(), calibration_ids=ids,
                   model_sha256=digest([LAW, demo_model(continuous=False), Kernel()]),
                   designs_sha256=digest(designs()), seeds_per_case=len(seeds), estimates=estimates)
    _check_profile(profile)
    return profile


def budgets():
    # Fixed before looking at held-out measurements. These are comparison
    # thresholds and scoring scales in each coordinate's own units.
    base = dict(max_p95_seconds=2., max_evaluations=4096, max_errors=dict(
        cardinality=.4, field=.4, group_events=.4, co_group=.4,
        gp_mean=.4, gp_covariance=.2, log_evidence=1.5))
    return dict(standard=dict(base, max_peak_bytes=8 << 20),
                compact=dict(base, max_peak_bytes=2 << 20),
                limited_work=dict(base, max_peak_bytes=8 << 20, max_evaluations=2048))


def run(seeds=8):
    if type(seeds) is not int or not 8 <= seeds <= 100 or tracemalloc.is_tracing():
        raise Refusal('use 8 to 100 paired seeds in a fresh process')
    model = demo_model(continuous=False)
    sample, limits = fixtures(), budgets()
    parity_epochs = (synthetic_epoch(0), synthetic_epoch(1, marks=(0,), count=0, reading=-.25))
    finite, explicit = finite_reference(model, parity_epochs), batch_reference(model, parity_epochs)
    # Adapt p_joined to the comparator's SMC row schema on this two-ordinal model.
    for entry in finite['smoothed']:
        entry['group_pairs'] = [dict(p_present_and_cogroup=entry['p_joined'])]
    parity = differences(finite, explicit)
    if finite['paths'] != explicit['paths'] or max(parity.values()) >= 1e-11:
        raise NumericInconclusive('two-epoch batch parity')
    calibration = {key: benchmark(model, eps, range(8101, 8101+seeds))
                   for key, eps in sample['calibration'].items()}
    profile = calibrate(calibration)
    anchor = digest(profile)
    # Choose for every held-out input before any held-out oracle, sampler or timing run.
    decisions = {}
    for name, eps in sample['held_out'].items():
        decisions[name] = {}
        for case, bounds in limits.items():
            try:
                decisions[name][case] = choose_sampler(
                    model, eps, profile=profile, expected_digest=anchor, **bounds)
            except BudgetExceeded as err:
                decisions[name][case] = dict(refused=str(err))
    validation = {}
    for name, eps in sample['held_out'].items():
        case = benchmark(model, eps, range(9101, 9101+seeds))
        for key, decision in decisions[name].items():
            if 'design' in decision:
                result = case['summary'][decision['design']]
                bounds = limits[key]
                decision['held_out_overruns'] = dict(
                    time=result['seconds']['p95'] > bounds['max_p95_seconds'],
                    memory=result['peak_traced_bytes'] > bounds['max_peak_bytes'],
                    errors=[k for k in METRICS if result['errors'][k]['p95'] > bounds['max_errors'][k]])
        validation[name] = case
    return dict(schema='PRIVATE_SELECTION_STUDY_V1', calibration=calibration, held_out=validation,
                two_epoch_batch_parity=parity, designs=designs(), profile=profile,
                profile_sha256=anchor, budgets=limits, decisions=decisions,
                limits=dict(release='DENY_FULL_RELEASE', synthetic_only=True, independent_study=False,
                    error_certified=False, hard_budget='logical target calls only',
                    peak='separate seeded tracemalloc repeats, partial process allocation scope'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', type=int, default=8)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error('Choose an unused path outside the checked tree')
    report = run(args.seeds)
    with args.output.open('x') as out:
        json.dump(report, out, sort_keys=True, allow_nan=False, separators=(',', ':'))
        out.write('\n')
