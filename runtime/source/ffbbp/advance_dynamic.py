"""Private bounded H/G/C/O research extension with a path-dependent Gaussian residual.

Every path retains the U05 interacting population and synthetic observation laws,
except that O = U05 mean + GP(t, centroid) + independent measurement noise.
Candidate graphs only guide a proposal. All weights use the same physical law.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from .common import BudgetExceeded, NumericInconclusive, Refusal, digest
from .continuous_influence import epoch_likelihood as h_cont
from .continuous_influence_smc import ContinuousTransitionSampler
from .multisensor_group import ObservationOpportunity, PhysicalEpoch
from .u05_joint import (CountOpportunity, JointEpoch, JointPopulationModel,
                        OperatorOpportunity, count_likelihood, demo_model)
from .u05_joint_smc import JointParticle, _summarize
from .u06b_u05_bridge import normalized_proposal_from_logits
from .variable_group import epoch_likelihood as h_disc
from .variable_group_smc import VariableGTransitionSampler

LAW = 'SYNTHETIC_U05_SPACE_TIME_GP_RESIDUAL_V1'
SNAPSHOT = 'DYNAMIC_SMC_SNAPSHOT_V2'
CHECKPOINT = 'DYNAMIC_SMC_PREFIX_V1'
MAX_CHECKPOINT_BYTES = 8 * 1024 * 1024
CACHE_LIMIT = 8192
_BLOCK = 64
_SETTINGS = frozenset(('kernel', 'method', 'particles', 'candidates', 'seed', 'move',
                       'max_evaluations', 'max_draws', 'native', 'role'))
METHODS = ('UNIFORM', 'TEMPORAL_GRAPH', 'LOCAL_LIKELIHOOD')


@dataclass(frozen=True)
class Kernel:
    variance: float = .32
    seconds: float = 1.8
    metres: float = .65

    def __post_init__(self):
        for v in asdict(self).values():
            if type(v) not in (int, float) or not math.isfinite(v) or not .01 <= v <= 10:
                raise Refusal('kernel scale outside [.01,10]')


def synthetic_epoch(t, *, marks=(1,), count=1, reading=.4, variance=.5, revision=0):
    """None denotes an unavailable opportunity. An empty tuple is an active empty H."""
    def meta(role, value):
        key = f'{role}-{t}'
        return dict(source_id=role, event_id=key, revision=revision,
                    raw_evidence_id='raw-'+key, source_sha256=digest([LAW, key, revision, value]))
    h = ObservationOpportunity(status='INACTIVE' if marks is None else 'ACTIVE',
                               marks=() if marks is None else marks, **meta('A', marks))
    c = CountOpportunity(status='UNAVAILABLE' if count is None else 'ACTIVE',
                         count=count, exposure=0. if count is None else .7, **meta('C', count))
    o = OperatorOpportunity(status='UNAVAILABLE' if reading is None else 'ACTIVE',
                            reading=reading, variance=None if reading is None else variance,
                            **meta('O', (reading, variance)))
    return JointEpoch(PhysicalEpoch(t, float(t), (h,)), c, o)


def validate(model, epochs, kernel, role):
    if type(role) is not str or role != 'SYNTHETIC_DEVELOPMENT' or type(kernel) is not Kernel:
        raise Refusal('synthetic development only')
    if type(model) is not JointPopulationModel or model.base.max_live > 3 or model.base.max_ever_born > 4:
        raise Refusal('bounded U05 model required')
    if model != demo_model(continuous=model.continuous, max_live=model.base.max_live,
                           max_ever_born=model.base.max_ever_born):
        raise Refusal('unrecognized physical model')
    if type(epochs) not in (list, tuple) or not 1 <= len(epochs) <= 4:
        raise BudgetExceeded('one to four ordered epochs')
    keys, raw, hashes, ids = set(), set(), set(), set()
    for t, e in enumerate(epochs):
        model.validate_epoch(e)
        if e.epoch != t or not 0 <= e.event_time <= 1e5 or (t and e.event_time <= epochs[t-1].event_time):
            raise Refusal('invalid epoch chronology')
        if e.h.epoch_id in ids or len(e.h.opportunities[0].marks) > 8:
            raise Refusal('duplicate epoch or mark budget')
        ids.add(e.h.epoch_id)
        if e.c.status == 'ACTIVE' and e.c.exposure < .05:
            if e.c.exposure != 0:
                raise Refusal('count exposure too small')
            if e.c.count != 0:
                raise NumericInconclusive('positive count at zero exposure')
        for op in e.opportunities:
            key = op.source_id, op.event_id
            if (not op.raw_evidence_id or key in keys or op.raw_evidence_id in raw
                    or op.source_sha256 in hashes):
                raise Refusal('missing or reused evidence origin')
            expected = 'synthetic-research-v1' if op.source_id == 'A' else 'u05-synthetic-fixed'
            if op.calibration_id != expected:
                raise Refusal('different calibration')
            keys.add(key)
            raw.add(op.raw_evidence_id)
            hashes.add(op.source_sha256)


def _point(world, ep):
    live = world[2]
    # Synthetic sites are at (0,0) and (1,0) metres. Sensor parks at origin when empty.
    return (float(ep.event_time), sum(v[1] for v in live)/len(live) if live else 0., 0.)


def _k(x, y, gp):
    return gp.variance * math.exp(-.5 * (((x[0]-y[0])/gp.seconds)**2
                                      + ((x[1]-y[1])/gp.metres)**2 + ((x[2]-y[2])/gp.metres)**2))


@lru_cache(maxsize=2048)
def _regression(train, noise, query, gp):
    """Reusable geometry only. No observation values or particle weights cached."""
    prior = np.array([[_k(x, y, gp) for y in query] for x in query])
    if not train:
        return np.zeros((len(query), 0)), prior
    gram = np.array([[_k(x, y, gp) for y in train] for x in train]) + np.diag(noise)
    cross = np.array([[_k(x, y, gp) for y in query] for x in train])
    try:
        L = np.linalg.cholesky(gram)
        tmp = np.linalg.solve(L, cross)
        gain = np.linalg.solve(L.T, tmp).T
    except np.linalg.LinAlgError as exc:
        raise NumericInconclusive('GP solve failed') from exc
    cov = prior - tmp.T @ tmp
    cov = .5*(cov + cov.T)
    if not np.isfinite(cov).all() or np.linalg.eigvalsh(cov).min() < -1e-10:
        raise NumericInconclusive('invalid GP covariance')
    return gain, cov


def _conditional(history, query, gp, native=False):
    train = tuple(row[0] for row in history)
    y = tuple(row[1] for row in history)
    noise = tuple(row[2] for row in history)
    gain, cov = _regression(train, noise, query, gp)
    means = gain @ np.array(y)
    if native and train:
        from .u06b_native_adapters import native_gpytorch_exact_regression
        result = native_gpytorch_exact_regression(
            train_points=train, train_values=y, noise_variances=noise, query_points=query,
            time_lengthscale_seconds=gp.seconds, spatial_lengthscale_meters=gp.metres,
            kernel_variance=gp.variance)
        nm, nc = np.asarray(result['latent_mean']), np.asarray(result['latent_covariance'])
        if (nm.shape != means.shape or nc.shape != cov.shape
                or not np.allclose(nm, means, atol=1e-7, rtol=0.)
                or not np.allclose(nc, cov, atol=1e-7, rtol=0.)):
            raise NumericInconclusive('native conditional parity failed')
        return nm, nc
    return means, cov


def _increment(model, ep, world, history, gp, native=False):
    h = (h_cont if model.continuous else h_disc)(model.group, world, ep.h, 'B')
    c = count_likelihood(model, world, ep.c)
    if not h > 0 or not c > 0:
        raise NumericInconclusive('nonpositive H or C likelihood')
    ll = math.log(h) + math.log(c)
    if ep.o.status != 'ACTIVE':
        return ll, history
    point = _point(world, ep)
    mean, cov = _conditional(history, (point,), gp, native)
    residual = ep.o.reading - model.operator_mean(world)
    var = float(cov[0, 0]) + ep.o.variance
    ll -= .5*(math.log(2*math.pi*var) + (residual - float(mean[0]))**2/var)
    if not math.isfinite(ll):
        raise NumericInconclusive('nonfinite GP predictive density')
    return ll, history + ((point, residual, ep.o.variance),)


def _graph_message(old, world, native=False):
    """One message-passing layer over current co-members and surviving temporal edges."""
    previous = {} if old is None else {i:s for i, s, _ in old[2]}
    sites = {i:s for i, s, _ in world[2]}
    edges = [(i, j, float(sites[i] == sites[j])) for block in world[3]
             for i in block for j in block if i != j]
    edges.extend((i, i, 1. if sites[i] == previous[i] else -1.) for i in sites if i in previous)
    if not edges:
        return 0.
    totals = [0.]*world[1]
    for _, dst, value in edges:
        totals[dst] += value
    if native:
        import torch
        from torch_geometric.utils import scatter
        result = scatter(torch.tensor([e[2] for e in edges], dtype=torch.float64),
                         torch.tensor([e[1] for e in edges], dtype=torch.long),
                         dim=0, dim_size=world[1], reduce='sum').tolist()
        if result != totals:
            raise NumericInconclusive('PyG temporal message parity failed')
        totals = result
    return sum(math.tanh(v) for v in totals) / len(sites)


def proposal(log_target, messages, method):
    """All methods score the same K target evaluations. q is strictly positive."""
    if (method not in METHODS or not 1 <= len(messages) == len(log_target) <= 8
            or any(not math.isfinite(v) for v in (*log_target, *messages))):
        raise Refusal('invalid candidate set')
    if method == 'UNIFORM':
        logits = [0.]*len(messages)
    elif method == 'TEMPORAL_GRAPH':
        logits = [.85*a + .28*b for a, b in zip(log_target, messages)]
    else:
        logits = list(log_target)
    return normalized_proposal_from_logits(logits, uniform_floor=.05)


@dataclass(frozen=True, slots=True)
class _Path:
    steps: tuple = ()
    gp_history: tuple = ()
    labels: tuple = ()


def _normal(logs):
    peak = max(logs)
    unscaled = [math.exp(v-peak) for v in logs]
    if not min(unscaled) > 0 or not math.isfinite(peak):
        raise NumericInconclusive('weight underflow or nonfinite evidence')
    total = math.fsum(unscaled)
    prob = [w/total for w in unscaled]
    if not min(prob) > 0:
        raise NumericInconclusive('normalized weights underflow')
    return prob, peak + math.log(total)


def _origins(model, epoch, particles, weights):
    """Marginalize unordered H marks over all possible sources, including clutter."""
    from itertools import product
    op = epoch.h.opportunities[0]
    if op.status != 'ACTIVE':
        return None
    sensor = model.group.sensor_map[op.source_id]
    counts = [op.marks.count(k) for k in (0, 1)]
    clutter = [sensor.clutter_rate*v for v in sensor.clutter_mix]
    n = model.base.max_ever_born
    mass = {}
    for particle, w in zip(particles, weights):
        mass[particle.state] = mass.get(particle.state, 0.)+w
    totals = np.zeros((n+1, 2))
    for world, w in mass.items():
        local = np.zeros_like(totals)
        z = 0.
        cells = [model.group.sensor_outcomes(world, v, sensor) for v in world[2]]
        for choices in product(*cells):
            detected = [(v[0], k) for v, (k, _) in zip(world[2], choices) if k >= 0]
            rem = [counts[k]-sum(c == k for _, c in detected) for k in (0,1)]
            if min(rem) < 0:
                continue
            # The common exp(-clutter_rate) factor cancels when conditioning.
            p = math.prod(prob for _, prob in choices)
            p *= math.prod(rate**r/math.factorial(r) for rate, r in zip(clutter, rem))
            z += p
            for i, k in detected:
                local[i,k] += p
            local[n] += p*np.asarray(rem)
        if z <= 0:
            raise NumericInconclusive('origin assignment normalization')
        totals += w*(local/z)
    if not np.allclose(totals.sum(axis=0), counts, atol=1e-10, rtol=0.):
        raise NumericInconclusive('unassigned H marks')
    return dict(observed_marks=counts, expected_clutter=totals[n].tolist(),
                by_birth_ordinal=totals[:n].tolist())


def _posterior_digest(paths, weights):
    """Stream the common canonical JSON array of (path steps, weight) rows."""
    # These rows contain only tuples and JSON scalars. No conversion of models
    # or arrays is needed. Strip just the two outer delimiters of each block.
    h = hashlib.sha256(b'[')
    for start in range(0, len(paths), _BLOCK):
        if start:
            h.update(b',')
        block = [(p.steps, w) for p, w in zip(paths[start:start+_BLOCK],
                                              weights[start:start+_BLOCK])]
        raw = json.dumps(block, sort_keys=True, separators=(',', ':'), allow_nan=False)
        h.update(raw[1:-1].encode('ascii'))
    h.update(b']')
    return h.hexdigest()


def _mixture_moments(epochs, gp, paths, weights, native):
    """Bounded vectorized mixture moments, preserving the original binary64 order."""
    n = len(epochs)
    size = min(_BLOCK, len(paths))
    means = np.empty((size+1, n))
    second = np.empty((size+1, n, n))
    means[0] = 0.
    second[0] = 0.
    for start in range(0, len(paths), size):
        count = min(size, len(paths)-start)
        for i in range(count):
            p = paths[start+i]
            query = tuple(_point(s, e) for (s, _), e in zip(p.steps, epochs))
            means[i+1], second[i+1] = _conditional(p.gp_history, query, gp, native)
        w = np.asarray(weights[start:start+count])
        mu = means[1:count+1]
        terms = second[1:count+1]
        terms += mu[:, :, None] * mu[:, None, :]
        terms *= w[:, None, None]
        mu *= w[:, None]
        # A tree reduction would change rounding. Carry the prior result into
        # row zero so every addition follows the original particle order.
        for values in (means[:count+1], second[:count+1]):
            np.add.accumulate(values, axis=0, out=values)
            values[0] = values[-1]
    return means[0], second[0] - np.outer(means[0], means[0])


def _summary(model, epochs, gp, paths, weights, logz, work, trace, solver, native):
    smooth = []
    for t, ep in enumerate(epochs):
        particles = [JointParticle(*p.steps[t], w, None) for p, w in zip(paths, weights)]
        row = _summarize(model, particles, weights, overlap_threshold=.5)
        row['epoch'] = t
        row['mark_origins'] = _origins(model, ep, particles, weights)
        row['distinct_ancestors'] = len({p.labels[t] for p in paths})
        smooth.append(row)
        del particles
    # Law of total covariance, including uncertainty across location histories.
    m, S = _mixture_moments(epochs, gp, paths, weights, native)
    if not np.isfinite(S).all() or np.linalg.eigvalsh(S).min() < -1e-9:
        raise NumericInconclusive('invalid mixture covariance')
    return dict(law=LAW, model_sha256=digest([LAW, model, gp]),
                observations_sha256=digest(epochs), solver=solver, kernel=asdict(gp),
                log_evidence=logz, trace=trace, smoothed=smooth,
                gp_at_latent_centroids=dict(mean=m.tolist(), covariance=S.tolist()),
                posterior_sha256=_posterior_digest(paths, weights),
                work=work, private=True, release='DENY_FULL_RELEASE',
                synthetic_only=True, physical_validation=False,
                certified_error=False, native_qualified=False,
                graph_is_evidence=False, approximation='BINARY64' if solver=='ENUMERATE' else 'SMC')


def enumerate_paths(model, epochs, *, kernel=Kernel(), max_paths=20000,
                    role='SYNTHETIC_DEVELOPMENT'):
    """Full two-step finite posterior with sequential GP innovations."""
    validate(model, epochs, kernel, role)
    if model.continuous or model.base.max_ever_born > 2 or len(epochs) > 2:
        raise Refusal('finite two-ordinal, two-epoch scope')
    if type(max_paths) is not int or not 1 <= max_paths <= 20000:
        raise BudgetExceeded('enumeration cap')
    paths, weights, logz, trace = [_Path()], [1.], 0., []
    for ep in epochs:
        children, logs = [], []
        for parent, w in zip(paths, weights):
            old = parent.steps[-1][0] if parent.steps else None
            support = tuple(model.group.transition_events(old, max_terms=2000))
            if not math.isclose(math.fsum(p for _, _, p in support), 1., rel_tol=0., abs_tol=1e-11):
                raise NumericInconclusive('incomplete transition law')
            for world, event, prior in support:
                if prior == 0:
                    continue
                if len(children) >= max_paths:
                    raise BudgetExceeded('history cap')
                l, h = _increment(model, ep, world, parent.gp_history, kernel)
                logs.append(math.log(w) + math.log(prior) + l)
                children.append(_Path(parent.steps + ((world, event),), h,
                                      parent.labels + (len(children),)))
        paths = children
        weights, inc = _normal(logs)
        del logs
        logz += inc
        trace.append(dict(epoch=ep.epoch, histories=len(paths), predictive_log=inc))
    return _summary(model, epochs, kernel, paths, weights, logz, dict(paths=len(paths)),
                    trace, 'ENUMERATE', False)


def _prefix_binding(model, prefix, settings):
    """Keep a checkpoint usable across suffix revisions, never across solver changes."""
    files = ('advance_dynamic', 'continuous_influence', 'continuous_influence_smc',
             'variable_group', 'variable_group_smc', 'u05_joint', 'u05_joint_smc',
             'u06b_u05_bridge', 'common', 'multisensor_group')
    source = {name: hashlib.sha256(Path(__file__).with_name(name+'.py').read_bytes()).hexdigest()
              for name in files}
    return digest([CHECKPOINT, LAW, model, prefix, settings, CACHE_LIMIT, source,
                   sys.implementation.name, sys.version_info[:3], np.__version__])


def _capture(model, prefix, settings, paths, weights, trace, rng, sampler, misses):
    # Descendants share their ancestors. Store each reachable node exactly once,
    # including the previous particle's index. GP residuals derive from those
    # nodes and the bound observations, so they need no separate copy.
    layers = [[None] * len(paths) for _ in prefix]
    for path in paths:
        for t, label in enumerate(path.labels):
            if layers[t][label] is None:
                layers[t][label] = (path.labels[t-1] if t else None, *path.steps[t])
    state = dict(schema=CHECKPOINT, binding=_prefix_binding(model, prefix, settings),
                 layers=layers, weights=weights, trace=trace, rng=rng.getstate(),
                 sampler_rng=sampler.rng.getstate(), misses=misses,
                 draws=sampler.spatial_draws, accepted=sampler.spatial_accepted,
                 scores=getattr(sampler, 'spatial_score_evaluations', sampler.spatial_draws))
    payload = json.dumps(state, separators=(',', ':'), allow_nan=False)
    if len(payload) > MAX_CHECKPOINT_BYTES:
        raise BudgetExceeded('prefix checkpoint size limit')
    return payload, hashlib.sha256(payload.encode('ascii')).hexdigest()


def _check(ok):
    if not ok:
        raise Refusal('invalid SMC prefix checkpoint')


def _tuples(value):
    return tuple(map(_tuples, value)) if type(value) is list else value


def _restore_paths(model, prefix, layers, particles):
    previous = []
    for t, (ep, layer) in enumerate(zip(prefix, layers)):
        _check(type(layer) is list and len(layer) == particles)
        current = [None] * particles
        for label, item in enumerate(layer):
            if item is None:
                continue
            parent_id, world, event = _tuples(item)
            if t:
                _check(type(parent_id) is int and 0 <= parent_id < particles)
                parent = previous[parent_id]
                _check(parent is not None)
            else:
                _check(parent_id is None)
                parent = _Path()
            _check(event in ('STAY', 'SPLIT', 'MERGE') and type(world) is tuple)
            history = parent.gp_history
            if ep.o.status == 'ACTIVE':
                # operator_mean also validates the world.
                residual = ep.o.reading - model.operator_mean(world)
                history += ((_point(world, ep), residual, ep.o.variance),)
            else:
                model.group.validate_world(world)
            current[label] = _Path(parent.steps + ((world, event),), history,
                                   parent.labels + (label,))
        previous = current
    _check(all(path is not None for path in previous))
    return previous


def _restore_rng(generator, state):
    version, words, gaussian = state
    _check(type(version) is int and version == random.Random.VERSION and gaussian is None
           and type(words) is list and len(words) == 625
           and all(type(n) is int and 0 <= n < 2**32 for n in words)
           and words[-1] <= 624 and any(words[:-1]))
    generator.setstate((version, tuple(words), gaussian))


def _resume_prefix(model, epochs, settings, resume, rng, sampler):
    position, payload, expected = resume
    _check(type(payload) is str and type(expected) is str)
    if len(payload) > MAX_CHECKPOINT_BYTES:
        raise BudgetExceeded('prefix checkpoint size limit')
    if not payload.isascii() or hashlib.sha256(payload.encode('ascii')).hexdigest() != expected:
        raise Refusal('prefix checkpoint digest mismatch')
    try:
        state = json.loads(payload)
        # Reject non-finite numbers, duplicate names and alternate encodings.
        _check(json.dumps(state, separators=(',', ':'), allow_nan=False) == payload)
        _check(type(state) is dict and set(state) == {
            'schema', 'binding', 'layers', 'weights', 'trace', 'rng', 'sampler_rng',
            'misses', 'draws', 'accepted', 'scores'})
        layers, weights, trace = state['layers'], state['weights'], state['trace']
        n = len(layers)
        _check(state['schema'] == CHECKPOINT and type(layers) is list and 1 <= n <= position)
        if state['binding'] != _prefix_binding(model, epochs[:n], settings):
            raise Refusal('checkpoint model, prefix, solver or settings mismatch')
        particles = settings['particles']
        calls = n * particles * (settings['candidates'] + int(settings['move']))
        misses, draws, accepted, scores = (state[k] for k in ('misses', 'draws', 'accepted', 'scores'))
        _check(all(type(x) is int for x in (misses, draws, accepted, scores))
               and n <= misses <= calls and 0 <= accepted <= calls
               and accepted <= scores <= draws <= settings['max_draws'])
        if model.continuous:
            _check(misses == calls)
            sampler.spatial_score_evaluations = scores
        else:
            _check(scores == draws and (CACHE_LIMIT > 0 or misses == calls))
        sampler.spatial_draws, sampler.spatial_accepted = draws, accepted
        _restore_rng(rng, state['rng'])
        _restore_rng(sampler.rng, state['sampler_rng'])
        _check(type(weights) is list and len(weights) == particles
               and all(type(w) is float and 0 < w <= 1 for w in weights)
               and abs(math.fsum(weights) - 1.) <= 1e-12)
        _check(type(trace) is list and len(trace) == n)
        logz = 0.
        for t, row in enumerate(trace):
            _check(type(row) is dict and set(row) == {
                'epoch', 'predictive_log', 'min_selection_mass', 'ess', 'move_acceptance'})
            _check(type(row['epoch']) is int and row['epoch'] == t and all(
                   type(row[k]) is float for k in ('predictive_log', 'min_selection_mass', 'ess'))
                   and math.isfinite(row['predictive_log']) and 0 < row['min_selection_mass'] <= 1
                   and .99 <= row['ess'] <= particles + 1e-8)
            _check(type(row['move_acceptance']) is float and 0 <= row['move_acceptance'] <= 1
                   if settings['move']
                   else row['move_acceptance'] is None)
            logz += row['predictive_log']
        _check(trace[-1]['ess'] == 1./math.fsum(w*w for w in weights))
        paths = _restore_paths(model, epochs[:n], layers, particles)
        return paths, weights, logz, trace, misses, calls - misses
    except Refusal:
        raise
    except (ValueError, KeyError, TypeError, IndexError, OverflowError, RecursionError) as exc:
        raise Refusal('malformed SMC prefix checkpoint') from exc


def infer(model, epochs, *, kernel=Kernel(), method='TEMPORAL_GRAPH', particles=256,
          candidates=3, seed=911, move=True, max_evaluations=200000, max_draws=1000000,
          native=False, role='SYNTHETIC_DEVELOPMENT', checkpoint_at=None):
    """Multiple-try SMC. Optionally retain a checkpoint after checkpoint_at epochs."""
    return _infer(model, epochs, kernel=kernel, method=method, particles=particles,
                  candidates=candidates, seed=seed, move=move, max_evaluations=max_evaluations,
                  max_draws=max_draws, native=native, role=role, checkpoint_at=checkpoint_at)


def _infer(model, epochs, *, kernel, method, particles, candidates, seed, move,
           max_evaluations, max_draws, native, role, checkpoint_at=None, resume=None):
    if isinstance(epochs, list):
        epochs = tuple(epochs)
    validate(model, epochs, kernel, role)
    if type(move) is not bool or type(native) is not bool or type(method) is not str or method not in METHODS:
        raise Refusal('method or execution mode')
    for n, low, high in ((particles, 8, 4096), (candidates, 1, 8), (seed, 0, 2**32-1),
                         (max_draws, 1, 2000000), (max_evaluations, 1, 200000)):
        if type(n) is not int or not low <= n <= high:
            raise BudgetExceeded('invalid work contract')
    required = particles*(candidates + int(move))*len(epochs)
    if required > max_evaluations:
        raise BudgetExceeded('candidate and move likelihood budget')
    if checkpoint_at is not None and (type(checkpoint_at) is not int
                                      or not 1 <= checkpoint_at < len(epochs)):
        raise Refusal('checkpoint requires a nonempty proper prefix')
    if native and (checkpoint_at is not None or resume is not None):
        raise Refusal('prefix checkpoints require the reference sampler')
    if native:
        from importlib.util import find_spec
        if any(find_spec(x) is None for x in ('torch', 'gpytorch', 'linear_operator', 'torch_geometric')):
            raise Refusal('requested native worker unavailable')
        if required > 1024:
            raise BudgetExceeded('native parity cap')
    sampler = (ContinuousTransitionSampler if model.continuous else VariableGTransitionSampler)(
        model.group, seed=seed, max_total_draws=max_draws)
    rng = random.Random(seed ^ 0x7F39BA11)
    settings = dict(kernel=asdict(kernel), method=method, particles=particles,
                    candidates=candidates, seed=seed, move=move, max_evaluations=max_evaluations,
                    max_draws=max_draws, native=native, role=role)
    # The epoch is part of every key, so all entries become unreachable to
    # future lookups after that epoch. Release them before resampling.
    @lru_cache(maxsize=0 if model.continuous or native else CACHE_LIMIT)
    def evaluate(t, state, history):
        return _increment(model, epochs[t], state, history, kernel, native)

    use_graph = method == 'TEMPORAL_GRAPH' and candidates > 1
    try:
        if resume is None:
            paths, weights, logz, trace, misses, hits = [_Path()], [1.], 0., [], 0, 0
        else:
            paths, weights, logz, trace, misses, hits = _resume_prefix(
                model, epochs, settings, resume, rng, sampler)
        for t in range(len(trace), len(epochs)):
            parents = rng.choices(paths, weights=weights, k=particles)
            children, logs, accept, floor = [], [], 0, 1.
            for parent in parents:
                old = parent.steps[-1][0] if parent.steps else None
                def draw():
                    s, ev, corr = sampler.sample(old)
                    if abs(corr) > 1e-12:
                        raise Refusal('proposal must draw from unmodified population transition')
                    ll, hist = evaluate(t, s, parent.gp_history)
                    return s, ev, ll, hist
                batch = [draw() for _ in range(candidates)]
                # With one candidate the proposal is identically 1. Keep the RNG draw.
                scores = ([_graph_message(old, x[0], native) for x in batch]
                          if use_graph else [0.] * candidates)
                q = proposal([x[2] for x in batch], scores, method)
                floor = min(floor, min(q))
                j = rng.choices(range(candidates), weights=q, k=1)[0]
                s, ev, ll, h = batch[j]
                # Conditional on the batch, averaging over j restores its uniform mean.
                logs.append(ll - math.log(candidates*q[j]))
                if move:
                    other, tag, trial, hh = draw()
                    if rng.random() < math.exp(min(0., trial-ll)):
                        s, ev, h = other, tag, hh
                        accept += 1
                children.append(_Path(parent.steps + ((s, ev),), h, parent.labels + (len(children),)))
            paths = children
            del parents
            cache = evaluate.cache_info()
            misses += cache.misses
            hits += cache.hits
            evaluate.cache_clear()
            weights, ltot = _normal(logs)
            del logs
            inc = ltot - math.log(particles)
            logz += inc
            trace.append(dict(epoch=t, predictive_log=inc, min_selection_mass=floor,
                              ess=1./math.fsum(w*w for w in weights),
                              move_acceptance=accept/particles if move else None))
            if t+1 == checkpoint_at:
                checkpoint, checkpoint_hash = _capture(
                    model, epochs[:t+1], settings, paths, weights, trace, rng, sampler,
                    misses)
    finally:
        evaluate.cache_clear()
    graph_slots = particles*candidates*len(epochs)
    if misses + hits != required:
        raise NumericInconclusive('target accounting mismatch')
    work = dict(target_evaluations=required, physical_target_evaluations=misses,
                target_cache_hits=hits, target_cache_capacity=cache.maxsize,
                graph_candidate_slots=graph_slots, graph_evaluations=graph_slots if use_graph else 0,
                spatial_draws=sampler.spatial_draws, particles=particles, candidates=candidates,
                spatial_score_evaluations=getattr(sampler, 'spatial_score_evaluations', sampler.spatial_draws),
                moves=move, seed=seed, native_requested=native)
    result = _summary(model, epochs, kernel, paths, weights, logz, work, trace, method, native)
    snapshot = dict(schema=SNAPSHOT, law=LAW, model_sha256=result['model_sha256'],
                    observations_sha256=result['observations_sha256'], settings=settings)
    result.update(revision_snapshot=snapshot, snapshot_sha256=digest(snapshot))
    if checkpoint_at is not None:
        result.update(checkpoint=checkpoint, checkpoint_sha256=checkpoint_hash)
    return result


def _restore(model, epochs, snapshot, expected_digest):
    if (type(snapshot) is not dict or set(snapshot) !=
            {'schema', 'law', 'model_sha256', 'observations_sha256', 'settings'}
            or snapshot['schema'] != SNAPSHOT or snapshot['law'] != LAW
            or type(expected_digest) is not str):
        raise Refusal('bound SMC snapshot required')
    config = snapshot['settings']
    if (type(config) is not dict or set(config) != _SETTINGS or type(config['kernel']) is not dict
            or set(config['kernel']) != {'variance', 'seconds', 'metres'}):
        raise Refusal('incomplete snapshot settings')
    settings = dict(config)
    settings['kernel'] = Kernel(**config['kernel'])
    validate(model, epochs, settings['kernel'], settings['role'])
    try:
        # Reconstruct the document from typed inputs. A trusted hash is
        # retained separately by the caller, never read from this document.
        bound = dict(schema=SNAPSHOT, law=LAW, model_sha256=digest([LAW, model, settings['kernel']]),
                     observations_sha256=digest(epochs), settings=settings)
        bound_digest, received_digest = digest(bound), digest(snapshot)
    except (ValueError, TypeError, OverflowError) as exc:
        raise Refusal('malformed SMC snapshot') from exc
    if bound_digest != expected_digest or received_digest != expected_digest:
        raise Refusal('source, model or settings do not match snapshot')
    return settings


def revise(model, epochs, *, expected_digest, position, replacement, snapshot=None,
           checkpoint=None, checkpoint_sha256=None, **overrides):
    """Replay the saved configuration after one observation revision.

    Pass revision_snapshot and its separately retained snapshot_sha256.
    An optional checkpoint must end before the correction. Retain its own
    checkpoint_sha256 separately. Work counters include the reused prefix.
    Legacy observations-only hashes cannot bind an inference configuration.
    """
    if overrides:
        raise Refusal('revisions must reuse the snapshot settings')
    if isinstance(epochs, list):
        epochs = tuple(epochs)
    settings = _restore(model, epochs, snapshot, expected_digest)
    if type(position) is not int or not 0 <= position < len(epochs):
        raise Refusal('invalid revision position')
    if type(replacement) is not JointEpoch:
        raise Refusal('replacement must be a joint epoch')
    before = epochs[position]
    if (before.epoch, before.event_time, before.h.epoch_id) != (
            replacement.epoch, replacement.event_time, replacement.h.epoch_id):
        raise Refusal('physical epoch moved')
    if len(before.opportunities) != len(replacement.opportunities) or before == replacement:
        raise Refusal('unchanged or malformed revision')
    for prev, new in zip(before.opportunities, replacement.opportunities):
        if prev == new:
            continue
        if (type(prev) != type(new) or new.revision != prev.revision+1
                or (prev.source_id, prev.event_id, prev.raw_evidence_id, prev.calibration_id)
                != (new.source_id, new.event_id, new.raw_evidence_id, new.calibration_id)
                or prev.source_sha256 == new.source_sha256):
            raise Refusal('invalid source lineage')
    updated = list(epochs)
    updated[position] = replacement
    if checkpoint is None and checkpoint_sha256 is None:
        return infer(model, updated, **settings)
    return _infer(model, updated, **settings, resume=(position, checkpoint, checkpoint_sha256))
