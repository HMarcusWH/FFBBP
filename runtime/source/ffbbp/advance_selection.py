"""Opt-in synthetic sampler admission against a trusted calibration profile.

Latency, traced memory and errors are empirical admission criteria. The
evaluation budget is enforced by the sampler. No online route retries.
"""
from __future__ import annotations

from sys import float_info
import os
import platform

import numpy as np

from .advance_dynamic import Kernel, LAW, demo_model, infer, validate
from .common import BudgetExceeded, Refusal, digest

METRICS = ('cardinality', 'field', 'co_group', 'group_events',
           'gp_mean', 'gp_covariance', 'log_evidence')
SCHEMA = 'SYNTHETIC_4E_TWO_READING_SELECTION_V1'


def designs():
    return {
        'graph_default': dict(method='TEMPORAL_GRAPH', particles=256, candidates=3, move=True),
        'bootstrap_512': dict(method='UNIFORM', particles=512, candidates=1, move=False),
        'bootstrap_1024': dict(method='UNIFORM', particles=1024, candidates=1, move=False),
    }


def environment():
    return dict(python=platform.python_version(), numpy=np.__version__,
                machine=platform.machine(), system=platform.system(),
                threads={k: os.getenv(k) for k in
                         ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')})


def _number(x, *, zero=False):
    return type(x) in (float, int) and (x >= 0 if zero else x > 0) and x <= float_info.max


def _metrics(values, *, zero=False):
    return (type(values) is dict and set(values) == set(METRICS)
            and all(_number(v, zero=zero) for v in values.values()))


def _scope(model, epochs, role):
    validate(model, epochs, Kernel(), role)
    if (model != demo_model(continuous=False) or len(epochs) != 4
            or sum(e.o.status == 'ACTIVE' for e in epochs) != 2):
        raise Refusal('policy requires discrete two-ordinal model, four epochs and two readings')
    for t, e in enumerate(epochs):
        if (e.event_time != t or len(e.h.opportunities[0].marks) > 3
                or e.c.status not in ('ACTIVE', 'UNAVAILABLE')
                or e.o.status not in ('ACTIVE', 'UNAVAILABLE')
                or (e.c.count is not None and (e.c.exposure != .7 or e.c.count > 5))
                or (e.o.reading is not None and
                    (not -.8 <= e.o.reading <= 1.6 or not .1 <= e.o.variance <= .5))):
            raise Refusal('outside synthetic selection profile')


def _ids(ids):
    return (type(ids) is list and 2 <= len(ids) <= 100
            and all(type(v) is str and len(v) == 64
                    and all(c in '0123456789abcdef' for c in v) for v in ids)
            and len(ids) == len(set(ids)))


def _check_profile(profile):
    if (type(profile) is not dict or set(profile) != {
            'schema', 'environment', 'model_sha256', 'designs_sha256',
            'calibration_ids', 'seeds_per_case', 'estimates'}
            or profile['schema'] != SCHEMA or profile['environment'] != environment()
            or profile['model_sha256'] != digest([LAW, demo_model(continuous=False), Kernel()])
            or profile['designs_sha256'] != digest(designs()) or not _ids(profile['calibration_ids'])
            or type(profile['seeds_per_case']) is not int or not 8 <= profile['seeds_per_case'] <= 100
            or type(profile['estimates']) is not dict or set(profile['estimates']) != set(designs())):
        raise Refusal('wrong or incomplete calibration profile')
    for row in profile['estimates'].values():
        if (type(row) is not dict or set(row) != {'p95_seconds', 'peak_traced_bytes', 'p95_error'}
                or type(row['peak_traced_bytes']) is not int or not 1 <= row['peak_traced_bytes'] < 2**63
                or not _number(row['p95_seconds']) or not _metrics(row['p95_error'], zero=True)):
            raise Refusal('invalid calibration estimate')


def choose_sampler(model, epochs, *, profile, expected_digest, max_p95_seconds,
                   max_peak_bytes, max_errors, max_evaluations, role='SYNTHETIC_DEVELOPMENT'):
    """Minimize the largest normalized calibration p95 error among admitted designs."""
    _scope(model, epochs, role)
    if (type(max_evaluations) is not int or not 1 <= max_evaluations <= 200000
            or not _number(max_p95_seconds) or type(max_peak_bytes) is not int
            or not 1 <= max_peak_bytes < 2**63
            or not _metrics(max_errors)):
        raise Refusal('all logical and calibration budgets are required')
    _check_profile(profile)
    if type(expected_digest) is not str or digest(profile) != expected_digest:
        raise Refusal('profile digest mismatch')
    source = digest(epochs)
    if source in profile['calibration_ids']:
        raise Refusal('calibration history cannot be scored as new data')
    feasible = []
    configs = designs()
    for label, config in configs.items():
        row = profile['estimates'][label]
        work = len(epochs) * config['particles'] * (config['candidates'] + int(config['move']))
        if (work > max_evaluations or row['p95_seconds'] > max_p95_seconds
                or row['peak_traced_bytes'] > max_peak_bytes
                or any(row['p95_error'][k] > max_errors[k] for k in METRICS)):
            continue
        score = max(row['p95_error'][k] / max_errors[k] for k in METRICS)
        feasible.append((score, row['p95_seconds'], row['peak_traced_bytes'], label, work))
    if not feasible:
        raise BudgetExceeded('no calibrated design satisfies every limit')
    loss, time, peak, name, calls = min(feasible)
    return dict(design=name, settings=configs[name], target_evaluations=calls,
                profile_sha256=expected_digest, observations_sha256=source,
                budget=dict(max_p95_seconds=max_p95_seconds, max_peak_bytes=max_peak_bytes,
                            max_evaluations=max_evaluations, max_errors=dict(max_errors)),
                estimated_p95_seconds=time, observed_peak_traced_bytes=peak,
                worst_normalized_error=loss, certified_error=False,
                synthetic_only=True, release='DENY_FULL_RELEASE')


def infer_selected(model, epochs, *, seed, **policy):
    """Run a single admitted choice, preserving the original sampler result and snapshot."""
    if type(epochs) is list:
        epochs = tuple(epochs)
    decision = choose_sampler(model, epochs, **policy)
    result = infer(model, epochs, seed=seed, max_evaluations=policy['max_evaluations'],
                   **decision['settings'])
    if (result['work']['target_evaluations'] != decision['target_evaluations']
            or result['observations_sha256'] != decision['observations_sha256']):
        raise Refusal('selected run differs from admitted configuration')
    return dict(decision=decision, result=result)
